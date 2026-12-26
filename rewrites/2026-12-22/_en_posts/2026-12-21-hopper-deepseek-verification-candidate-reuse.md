---
title: "Four layers share candidate blocks, but each scores them on its own"
date: 2026-12-21T05:30:00+08:00
summary: "Inside DeepSeek-V4.1-Flash verification on H200: how candidate blocks are reused, where the 30% serving gain comes from, and how much KV capacity GPU Engram costs."
last_modified_at: "2026-12-22"
section: explainer
label: "Speculative decoding and inference"
tags: [DeepSeek, H200, DSpark, SGLang]
demo: false
sources:
  - title: "SGLang #59930"
    url: "https://github.com/sgl-project/sglang/pull/59930"
  - title: "SGLang #57808"
    url: "https://github.com/sgl-project/sglang/pull/57808"
  - title: "SGLang #54934"
    url: "https://github.com/sgl-project/sglang/pull/54934"
permalink: /en/2026/12/21/hopper-deepseek-verification-candidate-reuse/
translated_on: "2026-12-22"
source_sha256: "be5967d498cab5ed89c56e22a865702bc04fc15efe749e6414a8ed53b0857ba5"
---

In each DeepSeek-V4.1-Flash verification round, four layers visit the same set of candidate blocks. The new H200 implementation has them **organize candidate positions once while still scoring separately**—what's shared is the column list, not the computation. A more practical finding concerns deployment: in the author's long-session benchmark, the full set of optimizations delivers about 30% more throughput, but the last step—moving Engram onto the GPU—adds only **0.59%** while cutting per-rank KV capacity by **37.2%**. For long-session serving, that trade isn't worth it.

## Share the column list, score per layer

![Candidate-block union shared, per-layer visible scores, per-layer top-k]({{ '/assets/en/hopper-deepseek-verification-candidate-reuse.svg' | relative_url }})

DSpark proposes candidate tokens, and the main model processes several verification rows together. The indexer must find visible candidate blocks for those rows across a long context. Taking the union of blocks used by each row yields one shared column table for the round.

The key in [SGLang #59930](https://github.com/sgl-project/sglang/pull/59930) and the earlier [candidate-union proposal](https://github.com/sgl-project/sglang/pull/57808) is the table's lifecycle. The first consumer compacts the columns and initializes the workspace; later consumers take the same columns, write their own visible scores from their layer's query and row mask, then run their own top-k. The score buffer is shared only as reused memory—each layer naturally scores the same column differently, and different verification rows in one request can see different ranges. Graph replay must also read the current on-device length rather than the maximum captured length.

## 73.62% is a kernel gain; the system gain is separate

At **128K / 192K / 240K** context with six verification rows per request, the four masked ratio-1 consumers cut combined GPU time by **73.62%** (geometric mean of per-shape median ratios). At short context the gain disappears: with a 128K graph capacity and only 8K in use, ratio-1 saves just **1.66%** and ratio-2 runs **4.96%** slower (ratio-2 is not this Flash model's masked configuration).

For an end-to-end sense of scale: if this work were 10% of the critical path, saving 73.62% of it leaves total time at 92.64%, a throughput ceiling of about **1.08×**. If it already overlaps with other work, the gain is smaller still. Before rollout, plot curves separately for short context, long context and length-skewed batches.

## Who gets credit for the system speedup

The same author ran 200 synthetic long sessions on one 8×H200 node:

| Configuration | Output tok/s | P95 TTFT | Change from previous |
|---|---:|---:|---|
| SGLang main | 8,534.27 | 5.035 s | Baseline |
| Three indexer changes plus mHC | 9,519.12 | 4.300 s | +11.54%, several changes combined |
| New MegaMoE, CPU Engram | 11,348.72 | 3.273 s | +19.22%, new dependency |
| GPU Engram configuration | 11,415.27 | 3.308 s | +0.59%, static memory fraction also changed |

The biggest contributor is MegaMoE, which packs expert dispatch, compute and combine into a tighter execution path. It uses [FP8 activations with MXFP4 weights on Hopper](https://github.com/sgl-project/sglang/pull/54934): weights are stored as MXFP4 while matmuls run in FP8, and it requires the newer DeepGEMM build the PR specifies, which the default image doesn't ship yet.

On the load side, the simulator is a closed loop with waits: each session starts with about 128K of history, then uses fixed content and fixed output lengths, so generated text does not drive the next turn. For reference, vLLM with two four-GPU engines reaches 9,479.83 tok/s with a P95 TTFT of just **2.477 s**—lower throughput, half the first-token latency, a different trade-off.

## The real cost of GPU Engram: KV capacity

The CPU Engram configuration uses a static memory fraction of **0.80**; the GPU configuration raises it to **0.84** and turns lookups into NVLink peer reads. Per-rank KV capacity falls from **31,092,480 to 19,516,160 token slots**. Slot count doesn't map linearly to concurrency: users may share prefixes, mixed KV groups may run out first, and sticky routing can fill one card early. The author did not run a placement-only ablation at equal memory fraction.

A threshold calculation helps: if useful output is simplified to "throughput × acceptable share," GPU Engram loses its advantage once the relative acceptable share drops by more than **0.58%** (11,348.72 ÷ 11,415.27). What matters is the number of tasks that meet TTFT, streaming latency and correctness **together** under the same quality and output constraints.

On accuracy, the visible FP4 index scores the author compared match bit for bit. Full-service GSM8K correct answers move from **12,763 / 13,190** to **12,754 / 13,190**, within statistical noise, but runs that exhaust the output budget rise from **28 to 48**—the long-tail output shape has shifted.

If I were rolling this out, I would first set a long-session baseline with CPU Engram plus the new kernels, then switch only Engram placement at the same snapshot, schedule and memory budget, and only after that compare tuning across budgets. Replay should sweep context buckets and KV occupancy and keep real task outputs, tool waits, evictions and reloads. If GPU Engram only wins when memory is plentiful, reserve it for that traffic.
