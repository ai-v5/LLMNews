---
title: "AI Daily: MLPerf adds 397B GRPO, Rubin HPC debuts, and Ascend inference updates cover MoE and KV transfers"
permalink: /en/2026/11/17/ai-daily-mlperf-rubin-hpc-moe/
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
translated_on: '2026-12-26'
source_sha256: 46f9059709e0b0ebeeb005b6982ba8bb62001faf8dd507a8897d81127c091a27
editorial_version: v2
last_modified_at: '2026-12-26'
---


Reporting cutoff: **November 17, 05:37 Beijing time**. Where an official site supplies only a date, we retain that date. PR times are converted to Beijing time.

## 1. MLPerf Training v6.1 adds GRPO post-training for a 397B model

**November 16.** MLCommons published training results with two new workloads: DLRMv4-HSTU, an attention-based recommender using Yambda data, and GRPO post-training of Qwen3.5-397B for software engineering capabilities including tool use. The round drew 153 system submissions and 250 test results, with NVIDIA Rubin and Google TPUv7 (Ironwood) appearing for the first time. [MLCommons announcement](https://mlcommons.org/2026/11/mlperf-training-v6-1-results/) · [Results table](https://results.mlcommons.org/training)

**Why it matters.** GRPO brings generation, training updates and task evaluation into the performance equation. Pretraining MFU alone cannot predict post-training efficiency. When reading the table, I would line up workload, target criteria, accelerator count, and system availability category before comparing completion times.

## 2. NVIDIA unveils Rubin HPC for scientific computing

**November 16.** At SC26, NVIDIA unveiled Rubin HPC, listing over 50,000 CUDA cores per GPU, acceleration for sparse data movement, and seventh-generation NVLink. NVIDIA expects availability in **2028**. Its targets are simulation, engineering and analytics. It is not currently an orderable general-purpose training SKU. [NVIDIA announcement](https://blogs.nvidia.com/blog/rubin-hpc/)

When a scientific agent calls a simulation solver in a tight loop, bottlenecks can land in sparse memory access, data movement, and cross-GPU synchronization rather than token generation. CUDA core counts cannot be converted directly into LLM training speed. Measurements of the target solver are the relevant evidence.

## 3. OpenAI publishes a pilot study of researchers using ChatGPT

**November 16.** OpenAI published an analysis covering 1,819 pilot researchers and over 580,000 scientific messages. A further survey drew 251 respondents. Respondents estimated that comparable work without AI would take about 1.9 times as long. This is a self-reported estimate, without a randomized comparison or measured hours saved. [OpenAI report](https://openai.com/index/science-at-the-frontier/)

**Why it matters.** The study identifies real uses such as reading literature, writing code and examining evidence. Usage and self-assessment alone cannot establish faster scientific discovery. A useful measure would include the whole task, verification and rework included.

## 4. SGLang Ascend MoE separates quantization formats and merges an integer W4A8 fix

**The roadmap appeared November 16 at 22:20. The fix merged November 17 at 04:19.** The roadmap distinguishes integer INT4/INT8 from MXFP. For MXFP W4A4, offline ModelSlim is listed as merged, while online quantization is in progress. A separate merged integer W4A8 change limits each MoE TP rank to the compensation term for its own K shard. Earlier 910B2 smoke comparisons at TP8/EP1 and TP16/EP1 supported that diagnosis. They did not measure full-model accuracy or throughput at the final commit. [Roadmap](https://github.com/sgl-project/sglang/issues/50795) · [Fix PR](https://github.com/sgl-project/sglang/pull/40880)

**Why it matters.** W4A8 specifies bit widths. On Ascend deployments, check format, where quantization runs, backend, and the TP/EP combination separately. The roadmap's A5 MegaMoE depends on A3 work. Evaluation of 950 DeepEP V2.5 is proposed, with delivery still unconfirmed.

## 5. vLLM Mooncake submits KV transfer descriptors as arrays

Merged November 16 at 20:40, vLLM's new submission interface passes contiguous arrays straight to Mooncake engines that support the new API, cutting Python list boxing and per-element conversion. One bulk copy remains. Older engines can use the previous interface. The author reports **10.4%–17.7%** higher KV-transfer bandwidth in a synthetic prefill/decode experiment with Qwen3-32B on eight H20s. This measures the tested transfer path. It does not imply the same increase in physical link bandwidth or model throughput. [vLLM PR](https://github.com/vllm-project/vllm/pull/67656)

When pre-submission CPU overhead holds transfers up, I would time descriptor construction, submission, and the transfer itself separately—usually faster than reaching for a faster interconnect. Today's separate Mooncake Pull piece covers failure recovery, a different experiment from this normal-path optimization.

## 6. vLLM-Ascend Mooncake Push supports different DCP layouts on P and D

Merged November 16 at 21:23, the PR lets the Push path map ready token ranges across each side's shards and block tables. The author conducted a limited DeepSeek V3.1 test on 16 A3s, with TP8/DCP4 on P and TP8/DCP2 on D. The runtime also contained compatibility changes outside the PR. No throughput comparison isolates this change, and the test does not establish support for this combination in DeepSeek V4.1 Engram. [vLLM-Ascend PR](https://github.com/vllm-project/vllm-ascend/pull/21622)

**Why it matters.** P and D can choose context-parallel layouts independently without matching them solely to permit a transfer. Choosing a layout still calls for concurrent-load measurements of KV movement and tail latency, and correctness checks across block layouts.

## 7. Qwen PLE tables can offload to host memory, shared per TP shard

**Merged November 16 at 23:32.** vLLM-Ascend places Qwen PLE's BF16 table in CANN-registered host memory and uses Triton UVA for on-demand lookup. Eligible processes on the same node share a single TP shard. **47.684 GiB** is the author's calculated table size per worker. It is not a measured difference in peak device memory before and after offload. The author did not redeploy the final cleanup fix in the device smoke-test environment. [vLLM-Ascend PR](https://github.com/vllm-project/vllm-ascend/pull/21751)

Offloading resident weights spends host capacity and access latency to buy back device memory headroom. Beyond counting how much extra KV fits, compare tail latency, host memory footprint, and failure cleanup under realistic access locality.
