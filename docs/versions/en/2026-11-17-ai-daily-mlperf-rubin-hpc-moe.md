---
title: "AI Daily: MLPerf adds 397B GRPO, Rubin HPC debuts, and Ascend inference updates cover MoE and KV transfers"
permalink: /en/2026/11/17/ai-daily-mlperf-rubin-hpc-moe/v1/
date: 2026-11-17T05:37:00+08:00
summary: "MLPerf begins measuring large-model post-training for tool use, Rubin HPC targets scientific simulation, and open inference projects tackle quantization correctness, KV movement and device memory capacity."
section: daily
label: "AI news"
tags: [MLPerf, Rubin, MoE, vLLM, Ascend]
demo: false
sources:
  - title: "MLCommons: MLPerf Training v6.1"
    url: "https://mlcommons.org/2026/11/mlperf-training-v6-1-results/"
  - title: "NVIDIA: Rubin HPC"
    url: "https://blogs.nvidia.com/blog/rubin-hpc/"
  - title: "OpenAI: Science at the Frontier"
    url: "https://openai.com/index/science-at-the-frontier/"
  - title: "SGLang: Ascend MoE roadmap"
    url: "https://github.com/sgl-project/sglang/issues/50795"
  - title: "SGLang: Compensation fix for integer W4A8 MoE"
    url: "https://github.com/sgl-project/sglang/pull/40880"
  - title: "vLLM: Mooncake array submission API"
    url: "https://github.com/vllm-project/vllm/pull/67656"
  - title: "vLLM-Ascend: DCP on both the prefill and decode sides"
    url: "https://github.com/vllm-project/vllm-ascend/pull/21622"
  - title: "vLLM-Ascend: Qwen PLE weight offload"
    url: "https://github.com/vllm-project/vllm-ascend/pull/21751"
translated_on: "2026-12-03"
source_sha256: ff9cf7b25dce1d7a146ac264993bf876f651d00b997dd8644992e55fcc40e459
layout: post
lang: en
version_of: /en/2026/11/17/ai-daily-mlperf-rubin-hpc-moe/
alternate: /2026/11/17/ai-daily-mlperf-rubin-hpc-moe/v1/
---

Reporting cutoff: **November 17, 05:37 Beijing time**. Where an official site supplies only a date, we retain that date. PR times are converted to Beijing time.

## 1. MLPerf Training v6.1 adds GRPO post-training for a 397B model

**November 16.** MLCommons published training results with two new workloads: DLRMv4-HSTU, an attention-based recommender using Yambda data, and GRPO post-training of Qwen3.5-397B for software engineering capabilities including tool use. The round had 153 system submissions and 250 test results, with NVIDIA Rubin and Google TPUv7 (Ironwood) appearing for the first time. [MLCommons announcement](https://mlcommons.org/2026/11/mlperf-training-v6-1-results/) · [Results table](https://results.mlcommons.org/training)

**Why it matters.** GRPO brings generation, training updates and task evaluation into the performance equation. Pretraining MFU alone cannot predict post-training efficiency. Match the workload, target criteria, accelerator count and system availability category before comparing completion times.

## 2. NVIDIA unveils Rubin HPC for scientific computing

**November 16.** At SC26, NVIDIA unveiled Rubin HPC, listing over 50,000 CUDA cores per GPU, acceleration for sparse data movement, and seventh-generation NVLink. NVIDIA expects availability in **2028**. Its targets are simulation, engineering and analytics. It is not currently an orderable general-purpose training SKU. [NVIDIA announcement](https://blogs.nvidia.com/blog/rubin-hpc/)

**Why it matters.** A scientific agent repeatedly calling a simulation solver can bottleneck on sparse memory access, data movement or cross-GPU synchronization rather than token generation. CUDA core counts cannot be converted directly into LLM training speed. Measurements of the target solver are the relevant evidence.

## 3. OpenAI publishes a pilot study of researchers using ChatGPT

**November 16.** OpenAI published an analysis covering 1,819 pilot researchers and over 580,000 scientific messages. A further survey drew 251 respondents. They estimated that comparable work without AI would have taken about 1.9 times as long. This is a self-reported estimate, without a randomized comparison or measured hours saved. [OpenAI report](https://openai.com/index/science-at-the-frontier/)

**Why it matters.** The study identifies real uses such as reading literature, writing code and examining evidence. Usage and self-assessment alone cannot establish faster scientific discovery. A useful measure would include the whole task, verification and rework included.

## 4. SGLang Ascend MoE separates quantization formats and merges an integer W4A8 fix

**The roadmap appeared November 16 at 22:20. The fix merged November 17 at 04:19.** The roadmap distinguishes integer INT4/INT8 from MXFP. For MXFP W4A4, offline ModelSlim is listed as merged, while online quantization is in progress. A separate merged integer W4A8 change limits each MoE TP rank to the compensation term for its own K shard. Earlier 910B2 smoke comparisons at TP8/EP1 and TP16/EP1 supported that diagnosis. They did not measure full-model accuracy or throughput at the final commit. [Roadmap](https://github.com/sgl-project/sglang/issues/50795) · [Fix PR](https://github.com/sgl-project/sglang/pull/40880)

**Why it matters.** W4A8 specifies bit widths. Format, where quantization occurs, backend and TP/EP combination each require checking. The roadmap's A5 MegaMoE depends on A3 work. Evaluation of 950 DeepEP V2.5 is proposed, with delivery still unconfirmed.

## 5. vLLM Mooncake submits KV transfer descriptors as arrays

**Merged November 16 at 20:40.** With a Mooncake engine supporting the new API, vLLM directly submits contiguous arrays, reducing Python list boxing and per-element conversion. One bulk copy remains. Older engines can use the previous interface. The author reports **10.4%–17.7%** higher KV-transfer bandwidth in a synthetic prefill/decode experiment with Qwen3-32B on eight H20s. This measures the tested transfer path. It does not imply the same increase in physical link bandwidth or model throughput. [vLLM PR](https://github.com/vllm-project/vllm/pull/67656)

**Why it matters.** When pre-submission CPU work is the bottleneck, separately timing descriptor construction, submission and data movement can locate the problem faster than upgrading the interconnect. Today's separate Mooncake Pull analysis covers failure recovery, a different experiment from this normal-path optimization.

## 6. vLLM-Ascend Mooncake Push supports different prefill and decode DCP layouts

**Merged November 16 at 21:23.** The Push path maps ready token ranges to the shards and block tables on the prefill (P) and decode (D) sides. The author conducted a limited DeepSeek V3.1 test on 16 A3s, with TP8/DCP4 on P and TP8/DCP2 on D. The runtime also contained compatibility changes outside the PR. No throughput comparison isolates this change, and the test does not establish support for this combination in DeepSeek V4.1 Engram. [vLLM-Ascend PR](https://github.com/vllm-project/vllm-ascend/pull/21622)

**Why it matters.** P and D can choose context-parallel layouts independently without matching them solely to permit a transfer. Choosing a layout still calls for concurrent-load measurements of KV movement and tail latency, and correctness checks across block layouts.

## 7. Qwen PLE tables can reside in host memory and be shared by TP shard

**Merged November 16 at 23:32.** vLLM-Ascend places Qwen PLE's BF16 table in CANN-registered host memory and uses Triton UVA for on-demand lookup. Eligible processes on the same node share a single TP shard. **47.684 GiB** is the author's calculated table size per worker. It is not a measured difference in peak device memory before and after offload. The author did not redeploy the final cleanup fix in the device smoke-test environment. [vLLM-Ascend PR](https://github.com/vllm-project/vllm-ascend/pull/21751)

**Why it matters.** Offloading resident weights trades device capacity for host capacity and access cost. Alongside the extra room for KV, compare tail latency, host memory usage and failure cleanup under realistic access locality.
