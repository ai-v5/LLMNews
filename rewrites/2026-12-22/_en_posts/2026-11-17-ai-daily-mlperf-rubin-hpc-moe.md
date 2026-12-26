---
title: "AI Daily: MLPerf adds 397B GRPO, Rubin HPC debuts, and Ascend inference fills in MoE and KV paths"
permalink: /en/2026/11/17/ai-daily-mlperf-rubin-hpc-moe/
date: 2026-11-17T05:37:00+08:00
summary: "MLPerf begins covering large-model post-training for tool use, Rubin HPC targets scientific simulation, and open inference updates focus on quantization correctness, KV movement, and device memory capacity."
last_modified_at: "2026-12-22"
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
translated_on: "2026-12-22"
source_sha256: "c97295815d4c1a4ce8e9150553dc7f64ff62f650f0339233bcac23f9173820ef"
---

Today breaks down into three threads: MLPerf pulls post-training into its formal benchmark suite, NVIDIA unveils Rubin HPC for future scientific computing, and SGLang, vLLM, and vLLM-Ascend focus on quantization fixes, lower CPU transfer overhead, and freeing device memory. Official announcements keep their original site dates; PR timestamps are in Beijing time.

## 1. MLPerf Training v6.1 adds GRPO post-training for a 397B model

MLPerf now benchmarks post-training, which leaves pretraining MFU short as a single proxy for efficiency. On November 16, MLCommons released Training v6.1 with two new workloads: DLRMv4-HSTU, an attention-based recommender using Yambda data, and GRPO post-training on Qwen3.5-397B covering software engineering skills such as tool use. The round drew 153 system submissions and 250 test results, with NVIDIA Rubin and Google TPUv7 (Ironwood) appearing for the first time. [MLCommons announcement](https://mlcommons.org/2026/11/mlperf-training-v6-1-results/) · [Results table](https://results.mlcommons.org/training)

GRPO puts generation, training updates, and task evaluation inside the same performance path, creating a very different bottleneck profile from pure pretraining. When reading the table, I would line up workload, target criteria, accelerator count, and system availability category before comparing completion times.

## 2. NVIDIA unveils Rubin HPC for scientific computing

Rubin HPC targets simulation, engineering, and analytics on a long-horizon specialty track—availability is targeted for 2028, separate from general-purpose training SKUs you can order today. At SC26 on November 16, NVIDIA listed its headline specs: over 50,000 CUDA cores per GPU, acceleration for sparse data movement, and seventh-generation NVLink. [NVIDIA announcement](https://blogs.nvidia.com/blog/rubin-hpc/)

When a scientific agent calls a simulation solver in a tight loop, bottlenecks can land in sparse memory access, data movement, and cross-GPU synchronization rather than token generation. CUDA core count and LLM training speed sit on different scales; for now, judge the chip by measured runs on your target solver.

## 3. OpenAI publishes a pilot study of researchers using ChatGPT

The real value of this study is flagging where AI already sees sustained use inside research workflows. On November 16, OpenAI released an analysis of 1,819 pilot researchers and over 580,000 scientific messages, alongside a survey with 251 respondents. Respondents estimated that comparable work without AI would take about 1.9 times as long. Those numbers come from self-reported survey estimates without a randomized control, so actual hours saved still need direct measurement. [OpenAI report](https://openai.com/index/science-at-the-frontier/)

Reading literature, writing code, and reviewing evidence already show real usage, yet call volume and self-assessments leave open whether scientific discovery moves faster. Measure end-to-end task time instead, including verification and rework.

## 4. SGLang Ascend MoE separates quantization formats and merges an integer W4A8 fix

SGLang straightened out its Ascend MoE quantization sheet and merged a TP-shard compensation fix alongside it. The roadmap posted November 16 at 22:20 breaks integer INT4/INT8 out from MXFP; under MXFP W4A4, offline ModelSlim is merged while online quantization continues. The integer W4A8 fix, merged November 17 at 04:19, ensures each MoE TP rank accumulates only the compensation term for its own K shard. The diagnosis rested on earlier 910B2 smoke comparisons at TP8/EP1 and TP16/EP1; full-model accuracy and throughput await testing at the final commit. [Roadmap](https://github.com/sgl-project/sglang/issues/50795) · [Fix PR](https://github.com/sgl-project/sglang/pull/40880)

W4A8 only names bit widths. On Ascend deployments, check format, where quantization runs, backend, and the TP/EP combination separately. Track maturity per roadmap item as well: A5 MegaMoE depends on earlier A3 work, and 950 DeepEP V2.5 remains a proposed evaluation item rather than shipped capability.

## 5. vLLM Mooncake submits KV transfer descriptors as arrays

Before blaming the fabric for slow KV transfers, check whether descriptor building on the CPU is eating the budget. Merged November 16 at 20:40, vLLM's new submission interface passes contiguous arrays straight to Mooncake engines that support the new API, cutting Python list boxing and per-element conversion. One bulk copy stays in the path, and older engines keep the previous interface. The author reports 10.4%–17.7% higher KV-transfer bandwidth on a synthetic Qwen3-32B PD experiment with eight H20s—a double-digit gain on the transfer path from dropping per-item conversion. That figure tracks the transfer metric in those synthetic runs; physical link bandwidth and end-to-end model throughput need separate measurement. [vLLM PR](https://github.com/vllm-project/vllm/pull/67656)

When pre-submission CPU overhead holds transfers up, I would time descriptor construction, submission, and the transfer itself separately—usually faster than reaching for a faster interconnect. Today's separate Mooncake Pull piece covers failure recovery, a different experiment from this normal-path optimization.

## 6. vLLM-Ascend Mooncake Push supports different DCP layouts on P and D

Prefill and decode can now pick the context-parallel layouts that suit them best instead of locking into the same one just to move KV cache. Merged November 16 at 21:23, the PR lets the Push path map ready token ranges across each side's shards and block tables. The author ran limited validation on 16 A3s with DeepSeek V3.1, pairing TP8/DCP4 on P with TP8/DCP2 on D, in an environment that also carried compatibility changes outside the PR. So far this covers a small functional run; isolated throughput comparisons are still missing, and support for this combination on DeepSeek V4.1 Engram remains unconfirmed. [vLLM-Ascend PR](https://github.com/vllm-project/vllm-ascend/pull/21622)

Decoupling P and D layouts widens the deployment tuning space, though before choosing it in production, test KV movement, tail latency under high concurrency, and correctness across differing block layouts.

## 7. Qwen PLE tables can offload to host memory, shared per TP shard

This is a pragmatic trade of host RAM for device memory. Merged November 16 at 23:32, vLLM-Ascend puts Qwen PLE's BF16 table into CANN-registered host memory and queries it on demand over Triton UVA; eligible processes on the same node share a single TP shard. By the author's calculation, each worker's table is 47.684 GiB; the actual peak device-memory delta before and after offload still needs measurement. The final cleanup fix has yet to be redeployed in the author's device smoke-test environment. [vLLM-Ascend PR](https://github.com/vllm-project/vllm-ascend/pull/21751)

Offloading resident weights spends host capacity and access latency to buy back device memory headroom. Beyond counting how much extra KV fits, compare tail latency, host memory footprint, and failure cleanup under realistic access locality.
