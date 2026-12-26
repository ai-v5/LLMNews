---
title: "AI Daily | Cache tool constraints, and two INT8 implementations can be wrong together"
summary: "SGLang caches tool constraints, Ascend fixes INT8 rounding and speeds up expert counting, Megatron isolates test state, and ServeRoofline calibrates serving estimates from one point."
last_modified_at: "2026-12-22"
label: "AI News"
tags: [Inference systems, Operators, Training systems]
date: 2026-12-18T05:30:00+08:00
section: daily
demo: false
permalink: /en/2026/12/18/ai-daily-tool-cache-int8-roofline/
translated_on: "2026-12-22"
source_sha256: "264ce07396cf033d241d5643e4f282ce65be0a7a6714fb2f85eaee3d9e6602c3"
sources:
  - title: "SGLang schema"
    url: "https://github.com/sgl-project/sglang/pull/47018"
  - title: "SGLang EBNF"
    url: "https://github.com/sgl-project/sglang/pull/58976"
  - title: "QSA INT8"
    url: "https://github.com/vllm-project/vllm-ascend/pull/26830"
  - title: "A3 rounding evidence"
    url: "https://github.com/vllm-project/vllm-ascend/issues/26748"
  - title: "Ascend EPLB"
    url: "https://github.com/vllm-project/vllm-ascend/pull/26254"
  - title: "Megatron GDN"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/10759"
  - title: "ServeRoofline v1"
    url: "https://arxiv.org/html/2612.25078v1"
---

This edition closes at 05:30 Beijing time on December 18, 2026 and mainly covers the preceding 24 hours. All performance numbers are as reported by the project authors or the paper. "Merged" here means merged into source; a package release is a separate event.

## 1. SGLang: agents send a long tool list every turn, and the constraints no longer need rebuilding each time

On December 17, SGLang merged two changes: one caches structured tool constraints, the other caches EBNF grammars.

In the authors' 177-tool case, constraint handling for strict tool calls fell from **16.26 ms to 0.98 ms**. Counting message processing and related work, the same measurement fell from **21.64 ms to 6.97 ms**. On the EBNF side, rebuilding the GLM grammar takes **4.579 ms**, while a cache hit takes only **0.222 ms**.

These are local timings of different stages. Read each on its own; neither is a TTFT number. For agent serving, I would monitor cold compilation, cache hits and per-token constraint work as three separate metrics. This matters most when the tool set changes from session to session, because the hit rate decides whether you pay 16 ms or 1 ms.

Sources: [structured constraints](https://github.com/sgl-project/sglang/pull/47018), [EBNF](https://github.com/sgl-project/sglang/pull/58976).

## 2. Ascend A3: two implementations can match bit for bit and still round wrong together

On December 17, vLLM Ascend merged an INT8 rounding fix for Qwen4 sparse attention (QSA) into its v0.35.0rc source branch.

The reported example is a textbook case: an FP32 quotient that should be **63.5** comes out as **63.499996**, and the final integer drops from **64** to **63**. Triton and torch_npu drift the same way, so bitwise agreement between them shows they are consistent, not that they are correct.

The recommended check: take the FP32 scale the device actually uses for encoding, compute reference integer codes on the CPU and compare against those. Test scale generation and packing separately.

On cost, the authors measured five individual operators at 4,096 rows and saw **3.0%–28.8%** more time. That is operator-level overhead; the change at the service level needs its own measurement. There is also no paired data yet on whether task accuracy improves.

Sources: [release-candidate branch change](https://github.com/vllm-project/vllm-ascend/pull/26830), [issue](https://github.com/vllm-project/vllm-ascend/issues/26748).

## 3. Ascend 950: the 17× speedup is in expert counting and has nothing to do with AllGather

The vLLM Ascend change merged on December 17 replaces scatter-style accumulation in MoE expert load counting with a histogram.

On one device, with 20,480 rows, top-10 and all routes valid, counting time fell from **644.50 µs to 37.61 µs**.

The end-to-end numbers come from a different run: **eight Ascend 950s**, Qwen3.5-397B-A17B W4A8, concurrency 4, 64K input and a single output token. Mean TTFT dropped **3.40%** and input throughput rose **3.52%**. No expert migration happened in that run.

A 17× faster kernel turning into just over 3% end to end is itself the useful signal. Before touching the network, split out counting, communication and migration time and see where the time actually goes.

Source: [EPLB change and tables](https://github.com/vllm-project/vllm-ascend/pull/26254).

## 4. Megatron: test order changed the execution path and skewed a numerical comparison

The Gated DeltaNet test fix merged on December 17 documents an easy trap to fall into.

Earlier tests used up the default budget of **eight** recompilations. As a result, one side ran the compiled SBHD layout path while the other ran the THD path in eager mode. The authors saw a **1 BF16 ULP** difference on GB200, but what was really being compared was two different execution paths.

The patch does two things. It resets the Dynamo cache per test class. It also moves the local assertion until after both forward passes with collectives have run, so one rank cannot exit early and leave its peers hanging.

The value of this change is in the test harness: it adds two missing controls and leaves training speed untouched.

Source: [Megatron test fix](https://github.com/NVIDIA/Megatron-LM/pull/10759).

## 5. ServeRoofline: calibrate on one measured point, then check whether the scale transfers

ServeRoofline's arXiv v1 puts empirical regression and a simplified decode performance model through the same evaluation.

Table 6 of the paper uses **45 held-out tests**, excluding the one point per GPU/model pair used for calibration. Median absolute relative error on decode TPOT:

- Corrector fit only on InferenceX: **63.0%**
- Simplified model without correction: **17.6%**
- One-point scale calibration per pair: **5.5%**

How well single-point calibration works depends on the device. On MI350X, the two configurations in the experiment still showed errors of around 20%.

For capacity planning, I recommend taking a second load point to check that the calibrated scale still holds. The experiment evaluates decode TPOT; P99, disaggregated serving and tail latency for agent requests need separate evaluation.

Source: [paper v1, Table 6](https://arxiv.org/html/2612.25078v1).
