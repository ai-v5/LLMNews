---
title: "AI Daily: Ergo’s PCIe cliff and eight fewer Qwen4 drafter shards"
date: 2026-12-19T05:32:00+08:00
summary: "Five engineering updates on Ergo TP reductions, Qwen4 MTP loading, shard-cache consistency, expert paging, and Intel XPU."
section: daily
label: "AI Daily"
tags: [Systems, Open Source]
demo: false
permalink: /en/2026/12/19/ai-daily-ergo-pcie-weightcache-xpu/
translated_on: '2026-12-26'
source_sha256: 1189b42a9cbc136334fbc1fb5e0bc86a8896a5aab2da8e9b339ea6238da1ff30
sources:
  - title: "Qwen4 drafter loader"
    url: "https://github.com/vllm-project/vllm/pull/74647"
  - title: "SGLang WeightCache"
    url: "https://github.com/sgl-project/sglang/pull/57978"
  - title: "Ergo MI350P"
    url: "https://github.com/vllm-project/vllm/pull/75554"
  - title: "SGLang decayed LFU"
    url: "https://github.com/sgl-project/sglang/pull/59364"
  - title: "Mistral 5 Nano XPU"
    url: "https://github.com/vllm-project/vllm/pull/75567"
editorial_version: v2
last_modified_at: '2026-12-26'
---

Evidence cutoff: December 19, 05:32 Beijing time (UTC+8); reports from the preceding 24 hours supply all measurements.

## 1. Qwen4 MTP reads only the drafter's shards

Merged December 18 at 12:13 Beijing time. A model-specific filter lets the Qwen4 MTP drafter bypass weight shards containing only target-model experts and kept three of eleven shards in a production index. With TP8 + EP and EP filtering on CephFS, the reported drafter loading time fell **188→50.2 seconds**. The 1,613-second run disabled EP filtering, changing the baseline. Mainline tests ran on CPU only; timing comes from an equivalent v0.34.0 patch and measures drafter loading alone, leaving full startup and serving throughput untested.

[Primary source](https://github.com/vllm-project/vllm/pull/74647).

## 2. SGLang coordinates snapshot loading across ranks

Merged December 18 at 15:10. Ranks mapping cached weights and loading from disk may enter different collectives. The coordinator checks settings and snapshot IDs before transfer, validates loads, and publishes only after every shard exports. In their two-H200 TP2 Qwen3-0.6B test, the authors matched 48 greedy tokens across three prompts with direct loading and both IPC paths: the checks cover startup correctness rather than startup speed, and the new communication stays off the inference path.

[Primary source](https://github.com/sgl-project/sglang/pull/57978).

## 3. Ergo's PCIe bottleneck emerges at larger batches

Opened December 18 at 17:47; pending merge at cutoff. Ergo's fused TP reduction takes advantage of xGMI, but larger batches incurred slow remote writes on PCIe-only MI350P. The authors kept two other patches fixed for a test of 8×MI350P, TP8 + EP8, DSpark k=6 (synthetic acceptance length 3.96), 8k input and 1k output; switching above eight rows to stock reduction moved output throughput at concurrency 8/16 from **163.8→376.7 / 161.8→467.1 tok/s**, with little change at concurrency 1. These three-run means cover one topology and workload; native acceptance and production goodput remain untested.

[Primary source](https://github.com/vllm-project/vllm/pull/75554).

## 4. SGLang's expert pager gives newer access counts more weight

Opened December 18 at 18:06; pending merge at cutoff. An optional paging policy discounts older access counts instead of evicting purely by recency. In the authors' offline replay of 3,900 DeepSeek-V4-Flash request traces spanning 45 settings, a 16-step half-life reduced page-ins by about **5%** on average versus LRU. Replay counts leave end-to-end latency open; default policy selection needs transferred bytes, copy/compute overlap and tail behavior under traffic shifts.

[Primary source](https://github.com/sgl-project/sglang/pull/59364).

## 5. A proposed Intel XPU port brings Mistral 5 Nano's operations to Triton

Opened December 18 at 18:41; pending merge at cutoff. The proposed Intel XPU path covers Nano's quantization configuration and MoE activation, plus fused wide-residual operations in Triton. Authors report working vLLM default graphs, with MTP still unusable and Triton launch configurations untuned. This establishes port coverage; assess matched CUDA or ROCm speeds, startup, graph execution, speculation and quality separately.

[Primary source](https://github.com/vllm-project/vllm/pull/75567).
