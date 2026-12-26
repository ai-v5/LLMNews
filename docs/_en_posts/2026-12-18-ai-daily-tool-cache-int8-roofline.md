---
title: "AI Daily | Caching tool constraints, auditing INT8, and calibrating decode"
summary: "SGLang caching, Ascend quantization and expert counting, Megatron test isolation, and one-point calibration for serving estimates."
label: "AI News"
tags: [Inference systems, Operators, Training systems]
date: 2026-12-18T05:30:00+08:00
section: daily
demo: false
permalink: /en/2026/12/18/ai-daily-tool-cache-int8-roofline/
translated_on: '2026-12-26'
source_sha256: de0be424e251dfd2f3447f2b4ac734b645dabc9c3541973a1ed476887928e21b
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
editorial_version: v2
last_modified_at: '2026-12-26'
---

Tool constraints can be cached, and quantization needs an independent reference. Today closes at 05:30 Beijing time on December 18, 2026, primarily covering the preceding 24 hours; measurements come from project authors or the paper, with no independent reruns here. Package availability must be checked separately from code merges.

## 1. SGLang reuses tool constraints across agent turns

Two caching changes in SGLang, merged December 17, cover structured tool constraints and EBNF grammars. In the authors’ 177-tool case, strict constraint work fell from **16.26 ms to 0.98 ms**, or **21.64 ms to 6.97 ms** including message processing. The separate GLM grammar build and cache-hit took **4.579 ms and 0.222 ms** respectively; these distinct stage timings cannot be added or treated as TTFT gains. Track agent serving’s cold compilation, cache hits and per-token constraint work separately, especially as tool sets vary across sessions. Sources: [structured constraints](https://github.com/sgl-project/sglang/pull/47018), [EBNF](https://github.com/sgl-project/sglang/pull/58976).

## 2. Ascend A3 rounding needs an independent reference even with bitwise agreement

Bitwise agreement between Triton and torch_npu can hide incorrect rounding: on December 17, vLLM Ascend merged a Qwen4 sparse attention (QSA) INT8 fix into v0.35.0rc source. The reported FP32 quotient moved from **63.5** to **63.499996**, changing the rounded integer from **64** to **63**. Compare integer codes against the CPU with the FP32 scale actually used in device encoding, then check the scale generation and packing independently. For 4,096 rows the authors report **3.0%–28.8%** overhead on five operators; service-level regression and improved task accuracy still need paired measurements. Sources: [RC change](https://github.com/vllm-project/vllm-ascend/pull/26830), [issue](https://github.com/vllm-project/vllm-ascend/issues/26748).

## 3. Ascend 950 expert counting improves by 17×; AllGather needs separate timing

The December 17 vLLM Ascend merge changes scatter-based MoE load counts to a histogram: on one device at 20,480 rows, top-10 and all valid routes, counting fell from **644.50 µs to 37.61 µs**. The separate run on **eight Ascend 950s** with Qwen3.5-397B-A17B W4A8, concurrency 4, 64K input and one-token output shows mean TTFT falling **3.40%** and input throughput rising **3.52%**, with no expert migration. Time counting, communication and migration individually before deciding anything about the network. Source: [EPLB change and benchmark tables](https://github.com/vllm-project/vllm-ascend/pull/26254).

## 4. Megatron isolates recompilation budgets to compare numerical paths

Test isolation matters in Gated DeltaNet: a fix merged December 17 describes earlier tests exhausting the default **eight** recompilations, leaving SBHD compiled and THD running eager; authors observed a GB200 difference of **1 BF16 ULP**. The patch resets the Dynamo cache at class scope and delays the local assertion until both collective-bearing forwards finish, preventing one rank from exiting early and stranding others. It controls the test harness; training throughput is outside its scope. Source: [Megatron test change](https://github.com/NVIDIA/Megatron-LM/pull/10759).

## 5. ServeRoofline's one-point calibration has to transfer across loads

ServeRoofline’s arXiv v1 evaluates empirical regression alongside a simplified decode latency model, with Table 6’s **45 held-out runs** omitting each GPU/model pair’s calibration measurement. Median absolute relative error for decode TPOT was **63.0%** with the InferenceX-only correction, **17.6%** with the bare model and **5.5%** with per-pair one-point scaling; two MI350X configurations still had errors around 20%, so the improvement varies by device. For capacity planning, use a second load measurement to check transfer of the scale factor; P99, disaggregated serving and agent tails require other experiments. Source: [paper v1, Table 6](https://arxiv.org/html/2612.25078v1).
