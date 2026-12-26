---
title: "How Chitu reaches 1,321 tokens/s on Ascend 950DT"
date: 2026-12-16T22:10:00+08:00
summary: "Dissecting Qingcheng's three eight-device low-latency decode optimizations, separating the 843 tokens/s synthetic replay from real generation, and tracing the thread through Chitu and KernelMan."
section: explainer
label: "Inference systems"
tags: [Ascend, DeepSeek, Chitu, AgentX]
demo: false
last_modified_at: "2026-12-22"
permalink: /en/2026/12/16/chitu-950dt-deepseek-low-latency/
translated_on: "2026-12-22"
source_sha256: "c7459dbacc826eca3ed57390eaed68a34dcc62846cbdb4eda6ce1e819b11eb6f"
sources:
  - title: "Chitu 950DT image and experiments"
    url: "https://github.com/thu-pacman/chitu/blob/public-main/docs/zh/LOW_LATENCY_INFER_ON_950.md"
  - title: "Launch coverage and benchmark table"
    url: "https://mp.weixin.qq.com/s?__biz=MzA3MzI4MjgzMw==&mid=2651080768&idx=1&sn=14f7d9ba9ce2e2abde68f0630247962a"
  - title: "AgentX 1.0.7 release"
    url: "https://pypi.org/project/agentx-harness/1.0.7/"
  - title: "Chitu repository and timeline"
    url: "https://github.com/thu-pacman/chitu"
  - title: "CANN Bench 2 paper"
    url: "https://arxiv.org/html/2612.04382v1"
  - title: "Sugon scaleX40 announcement"
    url: "https://www.sugon.com/product/storage/news_detail/3087?cate_p_id="
---

## Bottom line

On a single 8× Ascend 950DT server running DeepSeek-V4.1-Flash, Qingcheng.ai posted two sets of single-stream decode numbers: **1,055–1,321 tokens/s** across four real prompts, and roughly **843 output tokens/s per user** on AgentX trace replay with speculative acceptance pinned at 0.502. The first set reflects generation speed on high-acceptance prompts. The second locks acceptance to measure the server's decode ceiling under that assumption; to see whether the agent actually completes tasks, you have to turn the knob off and run them for real. What is public today is a standalone Apptainer binary image, launch docs, and partial test settings, with no public record of these kernels merging into Chitu mainline and no pin tying the numbers to the 1214 checkpoint.

The real engineering story is how each decode round gets shorter: keep FP4 weights packed and shift format conversion to the smaller activations; split every expert across all eight devices and rotate channel assignments to kill alignment padding; then fold local compute, cross-device reductions, and sampling handoffs into fused kernels. That targets low concurrency and tiny batches. Before sizing a multi-tenant deployment around it, get a concurrency curve at matched quality and latency targets.

## 1. Two kinds of speed

| Experiment | Disclosed settings | Result | Note |
| --- | --- | ---: | --- |
| Single prompt: recite four classical prose pieces | Unbatched, thinking off; temperature=1, top_p=1 | 4.25/5 accepted; 1,321 tokens/s | Highest of the four cases, high-acceptance recitation |
| Single prompt: reproduce four long poems | Same | 3.75/5; 1,191 tokens/s | One sample on the real sampling path |
| Single prompt: write ten Python algorithm templates | Same | 3.60/5; 1,156 tokens/s | Coding prompt, speed only |
| Single prompt: tabulate three classes of commands | Same | 3.20/5; 1,055 tokens/s | Still above 1,000 tokens/s at lower acceptance |
| AgentX Harness 1.0.7 | `semianalysis_cc_traces_weka_062126`, concurrency setting 1, fixed acceptance 0.502 | Mean user output 843.01; effective decode 843.51, active decode 846.80 tokens/s; ITL mean 1.19 ms, P99 1.58 ms | Synthetic decode throughput on trace replay |

The four natural-prompt rows come from the [image README](https://github.com/thu-pacman/chitu/blob/public-main/docs/zh/LOW_LATENCY_INFER_ON_950.md); the AgentX numbers come from the benchmark table and replay instructions in the [launch coverage](https://mp.weixin.qq.com/s?__biz=MzA3MzI4MjgzMw==&mid=2651080768&idx=1&sn=14f7d9ba9ce2e2abde68f0630247962a). Time to the second token averaged 4.47 ms with a 5.01 ms P99, so TTFT has to be measured separately—the report also states plainly that prefill was not optimized in this build. Keep user throughput, inter-token latency, first-token wait, and end-to-end task time separate, since each divides by a different denominator. One more caveat on the harness: its concurrency setting governs sessions or request trees, so child requests inside a tree can still overlap; see the [AgentX methodology](https://github.com/SemiAnalysisAI/agentx-harness/blob/master/docs/benchmark-modes/semianalysis-agentx-faq.md) and the [pinned release](https://pypi.org/project/agentx-harness/1.0.7/).

Fixing acceptance to control variables makes sense. Real traces keep the workload shape, yet anonymized text may lose the original task's hit pattern, so simulated acceptance gives you a clean baseline. The trade-off is that locking the mean locks neither the accepted-length distribution nor model semantics. [InferenceX Golden AL](https://github.com/SemiAnalysisAI/InferenceX/blob/main/inferencex-e2e/infx/golden_al_distribution/README.md) defines separate baselines per model and speculation setup; the [vLLM recipe](https://github.com/vllm-project/recipes/blob/main/models/deepseek-ai/DeepSeek-V4.1-Flash.yaml) lists five-token DSpark with a 3.51 golden length. Counting five drafts plus one target token per round gives `1 + 5 × 0.502 = 3.51`, an exact match. The [Golden YAML](https://github.com/SemiAnalysisAI/InferenceX/blob/main/inferencex-e2e/infx/golden_al_distribution/deepseek-v4.1-flash__dspark__native__probabilistic-block.yaml) also separates K=5 thinking-on/high (3.51) from thinking-off (4.07), so the image's actual distribution, verifier logic, and leaderboard alignment still need direct verification. The README is blunt about the knob: it ignores EOS and produces wrong outputs, so keep it off for real tasks.

A quick back-calculation reveals the cadence. Assuming the table's accepted length excludes the extra target token, `(accepted length + 1) / output rate` gives **3.97, 3.99, 3.98, and 3.98 ms** per round across the four prompts, and `3.51 / 843.01 ≈ 4.16 ms/round` for AgentX. Numbers that tight point straight at the mechanism: high tokens/s comes from emitting several tokens in one shot, with roughly 4 ms of wall time per round. The implied 0.76 ms is just the amortized average across tokens released together; actual single forward passes and per-chunk waits need a profiler. The release notes also claim 2.6× over DeepInfer and 5.3× over vLLM-Ascend. Ranking the three engines takes matched versions, weights, sampling, caching, and per-request logs—and [DeepInfer's public Ascend deployment config](https://github.com/deepseek-ai/DeepInfer) differs from the baseline used here.

## 2. Where a decode round saves time

![Decode dataflow: activation decomposition, weight sharding, fused execution and verification]({{ '/assets/en/chitu-950dt-decode-flow.svg' | relative_url }})

### Keep FP4 weights packed and shift conversion to activations

At low concurrency, huge expert matrices get hauled in just to feed a handful of tokens. The baseline path expands MXFP4 weights up to FP8 before entering the matrix unit. [DeepGEMM-Ascend](https://github.com/deepseek-ai/DeepGEMM-Ascend/blob/main/README.md) exposes an FP8×FP4 interface, though an API signature and the Cube unit's internal input precision are two different things. Qingcheng flips the move: leave the weights packed and split MXFP8 activations into six scaled FP4 components. Cube multiplies the same packed weights against each component, and Vector accumulates the partial results in FP32. Dropping the scale symbols, that is `W·x = Σ_i W·x_i`. The post uses 1.625 to show the components summing back exactly, proving the activation split recovers the input; whole-network outputs, reduction order, and sampling bitwise consistency still have to be checked end to end. Because weight tiles are reused and prefetched, six component passes do not multiply elapsed time by six—though per-branch instruction counts, active cycles, and HBM counters remain undisclosed.

The trade pays off when the weight traffic and dequantization work you avoid beats the unhidden cost of extra Cube math, Vector merges, and new synchronization. Both paths can read packed weights from HBM, so the savings come mainly from layout reshuffling and on-chip movement; HBM read bytes may not drop by half. Small batches easily clear that bar. As batches widen, each weight fetch already feeds more tokens, amortizing bandwidth until compute becomes the ceiling again. I would log actual HBM bytes read, Cube/Vector active time, and collective waits separately for each round—compute MBU and MFU from measured bytes and achieved throughput instead of backing them out from total parameters times precision or peak FP4 FLOPs.

### Eight-way TP: rotate the work, not the weights

Under standard EP placement, a single request hitting only six routed experts can pile data movement and compute onto a few devices. Qingcheng shards every expert's intermediate channels across all eight devices so the whole box pulls together. That runs straight into an alignment snag: a 2,304-channel expert divides into 288 channels per device, yet the disclosed Down projection alignment is 64. Padding each slice to 320 turns 2,304 useful channels into 2,560 billed channels—**11.1%** wasted compute.

The fix is neat: pair devices up, give each 256 private channels, and replicate a shared 64-channel chunk on both. On one expert, card A runs 320 and card B runs 256; on the next expert, they swap. Across six experts each card gets three heavy slices and three light ones. Per expert, a pair computes 576 useful channels instead of 640 padded ones, cutting 10%. Work assignment rotates while weights stay put. The bill is replicated weight memory and the usual cross-device reduction. That math covers only the affected expert slices—account for shared experts and full-model peak memory separately, and test mixed-batch balance under real routing and scheduling.

### Fusion: pull inter-layer waits inside the kernel

| Disclosed fusion | Dataflow | Next metrics to break out |
| --- | --- | --- |
| MoE + TP communication | Expert projections, activations, and local weighted merge sum across eight devices inside one kernel | Per-layer time and reduction tail wait (traffic still happens) |
| Attention reuse layers | Carry over sparse indices, combining norm, Q projection, sliding-window KV writes, and sparse attention | KV hit rate, index reads, long-context tail (reuse layers only) |
| Attention output + communication | Run both local output projections back to back, then reduce across devices | Eliminated intermediate syncs and bytes (final sum remains) |
| Sharded-vocabulary sampling | Compute and filter local logit shards, then exchange the data needed to sample | Sampling and stop-condition accuracy (no full logits, cross-device traffic remains) |

These four items come from the release write-up rather than a source audit, and no per-item ablation apportions 843 or 1,321 across them. Still, the direction is right: tackle small kernels, inter-device waits, and HBM round trips together to shave fixed overhead at tiny batches.

## 3. How it fits into Qingcheng's roadmap

| Public milestone | Problem it solved | Link to this release |
| --- | --- | --- |
| Mar–Apr 2025, Chitu v0.1.0–0.3.0 | Online FP8→BF16 and FP4→FP8/BF16 so existing hardware could run weights; CPU/GPU offload eased memory limits | Focused on format compatibility then; now keeps weights packed where FP4 matrix compute exists |
| Jun–Dec 2025, v0.3.5–0.5.0 | Ascend 910B support, broader hardware coverage, and cluster deployment | Shows the public engine's porting path; no public record yet of this image's kernels landing in mainline |
| Jul 2026, v0.6.0 | Multi-node, multi-instance, and P/D disaggregation via `chitu.run` | Handles placement and KV handoff across nodes—a separate axis from shortening single-node decode rounds |
| 2026, CANN Bench / KernelMan | Model proposes kernels; harness compiles, verifies, times on device, and feeds results back | Broadens shape and schedule coverage; operator leaderboards sit a layer below serving speed |
| Dec 2026, 950DT image | Demonstrates low-concurrency decode on a fixed eight-device host | Ships a runnable binary entry point; mainline merge, concurrent serving, and soak stability still need verification |

The timeline draws from the [Chitu repository](https://github.com/thu-pacman/chitu) and [Qingcheng's early open-source announcement](https://www.qc-ai.cn/news/te7upl2wkvqrey3703yl6c4x). Nearby sits related work from Tsinghua's PACMAN lab: [FastDecode](https://arxiv.org/abs/2403.11421) offloads memory-bound KV attention to distributed CPUs, and [FasterMoE](https://pacman.cs.tsinghua.edu.cn/~zjd/projects/fastermoe/) targets MoE scheduling and compute-communication overlap. They share the same systems instincts, though both are academic projects and sit apart from the code and numbers in this image.

Two other industry threads appeared in the same window. [Sugon's scaleX40 announcement](https://www.sugon.com/product/storage/news_detail/3087?cate_p_id=) reports Chitu running Kimi K3.1 Pro on roughly 85K input tokens at matched TTFT thresholds, reaching **20.26M input tokens/min**—claimed about 19% ahead of an unnamed baseline. That is long-prompt input throughput, in a completely different dimension from single-user decode speed on 950DT. Chitu's roadmap also lists [heterogeneous clusters for cost](https://mp.weixin.qq.com/s/0EYaYTapomicdG_f0jQDJg), splitting P and D across different hardware, where success hinges on KV format, transfer, and matching supply on both sides; published figures still leave too much out to rebuild full-stack cost. The [Chitu CLI](https://github.com/thu-pacman/chitu/blob/public-main/docs/en/CLI.md#argument-multi_instpd_disaggregationkv_transfer_backend) already exposes independent P/D parallelism and Mooncake/NCCL transfer flags, though exact deployment logs from those two vendor runs are what tell you how they were actually configured.

Those three lines solve separate problems—generation smoothness, long-input digestion, and mixed-hardware cost—so you cannot multiply their headlines together. At the other extreme, [DeepInfer's speculative-decoding FAQ](https://github.com/deepseek-ai/DeepInfer/blob/main/doc/inference_deployment_qa.md#speculative-decoding) compares fixed versus dynamic verification on EP64/DP64: at 16, 60, and 96 concurrent sequences per rank, estimated throughput shifts by −1.5%, +5.4%, and +11.0%. That is a clear reminder for the eight-device design: verification policy has to scale with batch size.

The cleanest description of KernelMan is **a closed-loop hardware kernel search**: propose a candidate, compile, validate across shapes, time on device, and iterate. [CANN Bench 2](https://arxiv.org/html/2612.04382v1) uses tiered tests and hardware-anchored scoring to weed out implementations tuned only for public examples, while end-to-end stability, contention, and porting cost still have to be tested inside a live service. The team's leaderboard claim is a point-in-time snapshot, and its share of the serving gain remains unseparated. The next disclosures worth asking for are pinned kernel interfaces, test shapes and error tolerances, plus ablations toggling fusion and comparing against hand-written baselines.

## 4. Two experiments to run before sizing a deployment

1. **Replay first, then real tasks.** The image is an aarch64 SIF packing CANN 9.2.2; its README assumes 8×96 GB, specified drivers, host communication libraries, and separately mounted weights. Pin image hash, weight revision, driver, harness, and trace versions up front. Reproduce the 0.502 replay while capturing raw request logs and the accepted-length distribution, then disable synthetic acceptance and run fixed tasks on the same checkpoint to verify accuracy, tool outcomes, long-sequence stop conditions, and natural acceptance. The `20261211` date stamp in the image cannot distinguish the 1017 and 1214 weights; recording the weight hash settles it cleanly.
2. **Sweep from C1 to the capacity knee.** Test short versus long requests, cold versus warm caches, concurrency, and arrival rates separately. Split out queuing, TTFT, first and subsequent stream chunks, P99 ITL, tool latency, retries, and full-task completion. On identical hardware and weights, run three ablations before comparing replica layouts or schedulers: MTP on/off, baseline versus six-component math, and fusion on/off. On the hardware side, log eight-device HBM usage and read bytes, power draw, and link utilization. Compare setups using **verified tasks completed within TTFT/ITL targets per node-hour**; single-user tokens/s measures interactive feel, whereas multi-tenant capacity lives on the concurrency bill.

This release is a strong starting point for validating a low-latency service tier. Whether the same machinery holds up at high concurrency, lower acceptance, or long agent sessions boils down to three variables: verification rounds avoided, weight reads already amortized, and cross-device tail waits. Answer those three with full-request measurements first, then lock in node and bandwidth budgets.
