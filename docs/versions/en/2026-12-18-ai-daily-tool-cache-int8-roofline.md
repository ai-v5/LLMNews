---
title: "AI Daily | Caching tool constraints, auditing INT8, and calibrating decode"
summary: "SGLang caching, Ascend quantization and expert counting, Megatron test isolation, and one-point calibration for serving estimates."
label: "AI News"
tags: [Inference systems, Operators, Training systems]
date: 2026-12-18T05:30:00+08:00
section: daily
demo: false
permalink: /en/2026/12/18/ai-daily-tool-cache-int8-roofline/v1/
translated_on: "2026-12-18"
source_sha256: eb72e7aef87b5dc91f9f23e9c12c4689d25e0e5e5ad011d39bd3ba9863952b07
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
layout: post
lang: en
version_of: /en/2026/12/18/ai-daily-tool-cache-int8-roofline/
alternate: /2026/12/18/ai-daily-tool-cache-int8-roofline/v1/
---

This edition closes at 05:30 Beijing time on December 18, 2026 and primarily covers the preceding 24 hours. Measurements come from the project authors or paper; we did not independently rerun them. A source merge is not a package release.

## 1. SGLang caches tool constraints rather than rebuilding them every turn

On December 17, SGLang merged separate changes to cache structured tool constraints and EBNF grammars. In the authors’ 177-tool case, strict constraint handling fell from **16.26 ms to 0.98 ms**; a broader measurement including message processing fell from **21.64 ms to 6.97 ms**. The separate GLM grammar build and hit timings were **4.579 ms and 0.222 ms**. These timings cover different stages; do not add them or report them as TTFT gains. For agent serving, track cold compilation, cache hits, and per-token constraint work separately, especially when the tool set varies across sessions. Sources: [structured constraints](https://github.com/sgl-project/sglang/pull/47018), [EBNF](https://github.com/sgl-project/sglang/pull/58976).

## 2. On Ascend A3, exact agreement can hide a shared rounding error

On December 17, vLLM Ascend merged a Qwen4 sparse attention (QSA) INT8 rounding fix into its v0.35.0rc source branch. In the reported example, an FP32 quotient drifting from **63.5** to **63.499996** changes the rounded integer from **64** to **63**. Triton and torch_npu can make the same error, so bitwise agreement is insufficient. Compare integer codes with a CPU reference using the FP32 scale actually used to encode, then check scale generation and packing separately. At 4,096 rows, the authors report **3.0%–28.8%** overhead across five operators. This is not a service-level regression estimate, and no paired result demonstrates better task accuracy. Sources: [RC change](https://github.com/vllm-project/vllm-ascend/pull/26830), [issue](https://github.com/vllm-project/vllm-ascend/issues/26748).

## 3. Ascend 950 speeds up expert counting, not AllGather, by 17×

The vLLM Ascend change merged December 17 replaces scatter-based MoE load counting with a histogram. For 20,480 rows, top-10 and all routes valid on one device, counting dropped from **644.50 µs to 37.61 µs**. In a separate run on **eight Ascend 950s** with Qwen3.5-397B-A17B W4A8, concurrency 4, 64K input and a one-token output, mean TTFT dropped **3.40%** and input throughput rose **3.52%**. No expert migration occurred in that case. Measure counting, communication and migration separately before drawing a network conclusion. Source: [EPLB change and benchmark tables](https://github.com/vllm-project/vllm-ascend/pull/26254).

## 4. Megatron: Test order changed the execution path and confounded a numerical comparison

A Gated DeltaNet test fix merged December 17 reports how earlier tests consumed the default budget of **eight** recompilations. One side used a compiled SBHD path while THD ran eager. The reported GB200 difference was **1 BF16 ULP**. The patch resets the Dynamo cache at class scope and waits for both collective-bearing forwards to finish before making the local assertion, so one rank cannot exit the test early and strand peers. This adds controls to the test harness, not training throughput. Source: [Megatron test change](https://github.com/NVIDIA/Megatron-LM/pull/10759).

## 5. ServeRoofline: Calibrate at one measured point and test whether the correction transfers

ServeRoofline’s arXiv v1 studies empirical regression alongside a simplified model of decode latency. Table 6 reports **45 held-out runs**, excluding the calibration point for each GPU/model pair. Median absolute relative error for decode TPOT was **63.0%** for the correction fit only on InferenceX, **17.6%** for the bare model, and **5.5%** after a one-point scale correction per pair. This is not a blanket cross-device result: two MI350X configurations still showed errors of about 20%. For capacity planning, take a second measurement at a different load to check whether the scale factor transfers. The experiment does not characterize P99, disaggregated serving or agent tails. Source: [paper v1, Table 6](https://arxiv.org/html/2612.25078v1).
