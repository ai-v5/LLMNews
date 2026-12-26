---
title: "AI Daily: Ergo slows down on PCIe, and the Qwen4 drafter reads eight fewer shards"
date: 2026-12-19T05:32:00+08:00
summary: "Five engineering updates with public code and validation: Ergo TP reductions, Qwen4 MTP loading, shard-cache consistency, expert paging, and Intel XPU support."
last_modified_at: "2026-12-22"
section: daily
label: "AI Daily"
tags: [Systems, Open Source]
demo: false
permalink: /en/2026/12/19/ai-daily-ergo-pcie-weightcache-xpu/
translated_on: "2026-12-22"
source_sha256: "279cb788d020b8e1ef6cf5020237bc2855836a7961a14882ff69f6490dcfbbd1"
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
---

This issue covers five updates from the 24 hours before 05:32 Beijing time (UTC+8) on December 19. All performance numbers come from the PR authors.

## 1. Qwen4 MTP: the drafter reads only the shards it needs

**Merged December 18 at 12:13 Beijing time.** At startup, the Qwen4 MTP drafter has no use for weight shards that hold only target-model experts. vLLM added a model-specific filter; on one production index it keeps 3 of 11 shards.

The authors ran a comparison on CephFS with TP8 + EP and EP filtering enabled. Drafter loading dropped from roughly **188 seconds to 50.2 seconds**. The 188 seconds is the matched baseline; a separate 1,613-second figure was measured with EP filtering off, which is a different configuration. Mainline was merged on CPU unit tests, and the timings come from an equivalent patch on v0.34.0. The savings are in the drafter load step; full startup and serving throughput are a separate question.

[Primary source](https://github.com/vllm-project/vllm/pull/74647).

## 2. SGLang: if the snapshots disagree, no rank moves on

**Merged December 18 at 15:10.** During multi-GPU startup, if one rank maps weights from the cache while another rereads them from disk, the two can end up in different collectives. The new coordinator checks load settings and snapshot IDs before transfer, aggregates validation after loading, and publishes only once every shard has exported successfully.

The authors ran Qwen3-0.6B at TP2 on two H200s. Across three prompts, 48 greedy tokens matched exactly between direct load and both IPC paths. The change targets startup consistency; **startup speed is unchanged**. The added communication happens only at startup, never on the inference path.

[Primary source](https://github.com/sgl-project/sglang/pull/57978).

## 3. Ergo: a kernel tuned for fast interconnects slows down on PCIe

**Opened December 18 at 17:47; not merged at press time.** One of Ergo's fused TP reduction paths was tuned for xGMI. On PCIe-only MI350P, remote writes get very slow once batches grow.

The authors' ablation setup: 8×MI350P, TP8 + EP8, DSpark k=6 (synthetic acceptance length 3.96), 8k input / 1k output. With two other patches held fixed, they routed anything above eight rows to the stock reduction. Output throughput at concurrency 8 rose from **163.8 to 376.7 tok/s**, and at concurrency 16 from **161.8 to 467.1 tok/s**. Concurrency 1 barely moved.

These are three-run means on one topology and one workload. The acceptance length is synthetic; native DSpark acceptance and production goodput need their own measurements.

[Primary source](https://github.com/vllm-project/vllm/pull/75554).

## 4. SGLang: expert caching starts to weigh frequency

**Opened December 18 at 18:06; not merged at press time.** Expert paging evicts by recency (LRU) by default. The new optional policy also counts access frequency and decays older hits by step.

The authors replayed 3,900 DeepSeek-V4-Flash request routes from the same model offline, across 45 settings. With a 16-step half-life, page-ins fell by about **5%** on average versus LRU. That 5% is a page-in count from offline replay; end-to-end latency has not been measured. Making it the default would take three more pieces of data: actual bytes transferred, copy/compute overlap, and tail behavior when traffic shifts.

[Primary source](https://github.com/sgl-project/sglang/pull/59364).

## 5. Mistral 5 Nano: an Intel XPU port proposal

**Opened December 18 at 18:41; not merged at press time.** The vLLM Intel XPU draft adds Nano's quantization configuration and MoE activation, and fuses the wide-residual operations in Triton.

The authors report that Nano now runs with default graph execution, but MTP does not work yet and the Triton configurations are untuned. This step widens port coverage; a speed comparison with CUDA/ROCm will need matched testing. For acceptance, I would split startup, graph execution, speculative decoding, and output quality into four separate checks.

[Primary source](https://github.com/vllm-project/vllm/pull/75567).
