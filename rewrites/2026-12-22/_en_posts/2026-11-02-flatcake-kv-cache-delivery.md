---
permalink: /en/2026/11/02/flatcake-kv-cache-delivery/
title: "KV cache hit, still slow to first token? FlatCake rebuilds storage and retrieval"
date: 2026-11-02T21:10:00+08:00
summary: "FlatCake puts host DRAM and NVMe SSDs on equal footing as peer KV cache media, pairing session-scoped layout, retrieval scheduling, and direct I/O for long-context serving. Cached KV only saves compute when it reaches the accelerator before prefill needs it."
last_modified_at: "2026-12-22"
section: explainer
label: "Inference systems"
tags: [inference, KV cache, storage, agents]
demo: false
sources:
  - title: "FlatCake: A Flat KVCache Storage Architecture for LLM Serving"
    url: "https://arxiv.org/abs/2610.38355"
  - title: "FlatCake full paper (arXiv v1)"
    url: "https://arxiv.org/html/2610.38355v1"
translated_on: "2026-12-22"
source_sha256: "339df9b45be9af774d1e4a558d84787bdc18a3a404d884706ef2b5fd3440cf7a"
---

## What happened

On October 28, 2026, researchers posted [FlatCake: A Flat KVCache Storage Architecture for LLM Serving](https://arxiv.org/abs/2610.38355) on arXiv. It tackles a practical bottleneck in long-context and multi-turn agent serving: the KV cache is sitting in storage, yet retrieval runs too late to feed the current prefill.

Conventional tiered caches place host DRAM ahead of NVMe SSDs. Data lands in DRAM first, gets evicted down to SSD, and rides back to the compute side on reuse. Once several long sessions run concurrently, even a single session carries a large KV working set; host-memory staging, fragmented SSD layouts, and retrieval queues all push up time to first token (TTFT).

FlatCake flattens the hierarchy and manages host DRAM and NVMe SSDs as peer media ([Section 3 of the paper](https://arxiv.org/html/2610.38355v1) details the design). DRAM stays in the stack, split by role when KV data is created rather than serving as a mandatory hop for everything. Four changes anchor the design:

- Pick the target medium at KV creation time.
- Lay out SSD data by session range and model layer to coalesce reads.
- Split request scheduling by storage medium.
- Stream SSD data through GPUDirect Storage into a bounded GPU memory window in step with layer-by-layer execution.

The authors evaluated the system on an eight-GPU NVIDIA B200 server running DeepSeek-V4-Flash against a production Claude Code request trace, using Mooncake as the baseline. Each system ran with the same KV cache budget of 1 TiB host DRAM and 4 TiB SSD. At the highest tested load, the [experimental setup and results](https://arxiv.org/html/2610.38355v1) report:

- Average TTFT drops from 12.24 seconds with Mooncake to 7.57 seconds—4.67 seconds shaved off (about 38%), a noticeable speedup for interactive long-session workloads.
- Delivered cache-hit rate climbs from about 64% to about 94%, roughly 30 percentage points higher, as more cached blocks actually arrive before compute needs them.
- Total token throughput reaches about 1.6× the baseline. The paper tracks total token throughput, a distinct metric from output token throughput.

## Our analysis

For long-context serving, the metric that counts is delivered hits, not resident hits. A cached block saves recomputation only if it arrives where the accelerator can read it before the layer needs it. Long retrieval queues, missed prefetches, or fragmented SSD layouts keep raw capacity from turning into lower TTFT.

From an engineering standpoint, three threads stand out:

- **Model layout and retrieval together.** Peak SSD bandwidth tells only part of the story. Put effective contiguous read size per retrieval, read amplification, queue concurrency, and end-to-end storage-to-accelerator latency side by side.
- **Separate resident hits from delivered hits.** I would track four buckets independently—data present, prefetch succeeded, arrived on time, and recompute actually avoided—and read them alongside mean and tail TTFT.
- **Match media and scheduling to the workload.** Multi-turn agents, one-shot long documents, and short requests reuse KV very differently. Whether flat peer management beats a tiered cache depends on target request distribution, concurrency, hardware topology, and cost constraints; a single hit-rate number leaves that question open.

For Ascend and supernode inference systems, the design raises two concrete questions: can the path across host memory, SSDs, and accelerators deliver efficient segmented direct transfers and hide them behind compute, and when multiple devices retrieve at once, does the bottleneck hit storage, the host interconnect, or the accelerator receive window first?

If you want to evaluate this approach on your own traffic, I would lock the model, context length, request trace, and cache capacity, then compare recomputation, host-memory caching, and SSD retrieval across delivered hit rate, effective bandwidth, read amplification, TTFT, and total cost. Confirm that KV retrieval actually bottlenecks your target workload before reshaping the storage layout.
