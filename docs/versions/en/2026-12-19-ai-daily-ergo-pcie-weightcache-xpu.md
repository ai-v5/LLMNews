---
title: "AI Daily: Ergo’s PCIe cliff and eight fewer Qwen4 drafter shards"
date: 2026-12-19T05:32:00+08:00
summary: "Five engineering updates on Ergo TP reductions, Qwen4 MTP loading, shard-cache consistency, expert paging, and Intel XPU."
section: daily
label: "AI Daily"
tags: [Systems, Open Source]
demo: false
permalink: /en/2026/12/19/ai-daily-ergo-pcie-weightcache-xpu/v1/
translated_on: "2026-12-19"
source_sha256: 1edd9ffa6c51930653a4d069f4c76e0537d0dfbf62c97d5ebd6c38ad578f9edd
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
layout: post
lang: en
version_of: /en/2026/12/19/ai-daily-ergo-pcie-weightcache-xpu/
alternate: /2026/12/19/ai-daily-ergo-pcie-weightcache-xpu/v1/
---

Evidence cutoff: December 19, 05:32 Beijing time (UTC+8). Covers the preceding 24 hours; measurements below are the authors’ reports.

## 1. Qwen4 MTP skips target-only shards

**Merged December 18 at 12:13 Beijing time.** The Qwen4 MTP drafter does not need to open weight shards that contain only target-model experts. A model-specific filter kept three of eleven shards in a production index. With TP8 + EP and EP filtering enabled on CephFS, the authors report roughly **188→50.2 seconds** for the drafter load. The 1,613-second run without EP filtering is not the matched baseline. Mainline validation was CPU-only; the timing used an equivalent v0.34.0 patch, not full startup or serving throughput.

[Primary source](https://github.com/vllm-project/vllm/pull/74647).

## 2. SGLang reaches agreement before loading a snapshot

**Merged December 18 at 15:10.** If one rank maps cached weights while another loads from disk, they can enter different collectives. The coordinator checks settings and snapshot IDs before transfer, validates all loads, and publishes only after all shards export successfully. In the authors’ two-H200 TP2 test of Qwen3-0.6B, 48 greedy tokens across three prompts matched direct load and both IPC paths. This tests startup correctness, **not faster startup**; the new communication is off the inference path.

[Primary source](https://github.com/sgl-project/sglang/pull/57978).

## 3. Ergo’s xGMI-friendly kernel can struggle on PCIe

**Opened December 18 at 17:47; not merged at cutoff.** An Ergo fused TP reduction tuned for xGMI incurred slow remote writes on PCIe-only MI350P at larger batches. On 8×MI350P with TP8 + EP8, DSpark k=6 (synthetic acceptance length 3.96), 8k input and 1k output, the authors held two other patches fixed. Using stock reduction above eight rows raised output throughput at concurrency 8/16 from **163.8→376.7 / 161.8→467.1 tok/s**, with little change at concurrency 1. These are three-run means for one topology and workload, not native acceptance or production goodput.

[Primary source](https://github.com/vllm-project/vllm/pull/75554).

## 4. SGLang tries frequency-aware expert paging

**Opened December 18 at 18:06; not merged at cutoff.** The optional expert paging policy counts access frequency but discounts older hits, instead of evicting solely by recency. In the authors’ offline replay of 3,900 DeepSeek-V4-Flash request traces across 45 settings, a 16-step half-life cut page-ins by about **5%** on average versus LRU. That is a replay event count, not end-to-end latency. A default decision still needs transferred bytes, copy/compute overlap, and tail behavior when traffic shifts.

[Primary source](https://github.com/sgl-project/sglang/pull/59364).

## 5. Mistral 5 Nano gets an Intel XPU port proposal

**Opened December 18 at 18:41; not merged at cutoff.** The proposed Intel XPU path adds Nano’s quantization configuration and MoE activation, and fuses wide-residual operations in Triton. The authors report running with vLLM’s default graphs, but MTP is not usable and Triton launch configurations remain untuned. This is port coverage, not a matched speed comparison with CUDA or ROCm. Treat startup, graph execution, speculation, and output quality as separate checks.

[Primary source](https://github.com/vllm-project/vllm/pull/75567).
