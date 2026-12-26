---
permalink: /en/2026/11/02/flatcake-kv-cache-delivery/v1/
title: "Why can the first token still be slow after a KV cache hit? FlatCake revisits storage and retrieval"
date: 2026-11-02T21:10:00+08:00
summary: "FlatCake treats host DRAM and NVMe SSDs as peer KV cache media. Its session layout, retrieval scheduler and direct I/O address a long-context inference problem. Data in the cache only helps if it reaches the accelerator in time."
section: explainer
label: "Inference systems"
tags: [inference, KV cache, storage, agents]
demo: false
sources:
  - title: "FlatCake: A Flat KVCache Storage Architecture for LLM Serving"
    url: "https://arxiv.org/abs/2610.38355"
  - title: "FlatCake full paper (arXiv v1)"
    url: "https://arxiv.org/html/2610.38355v1"
translated_on: "2026-12-03"
source_sha256: 224d2358dd6052e2306fca9097b9df21dbcf5a719c7d2ee97373ced8a5600678
layout: post
lang: en
version_of: /en/2026/11/02/flatcake-kv-cache-delivery/
alternate: /2026/11/02/flatcake-kv-cache-delivery/v1/
---

## What happened

On October 28, 2026, researchers posted [FlatCake: A Flat KVCache Storage Architecture for LLM Serving](https://arxiv.org/abs/2610.38355) on arXiv. The paper examines a problem with long-context and multiround agent requests. Even if a storage system holds the KV cache, the data may arrive too late for reuse during the current prefill.

Conventional tiered systems typically put host DRAM ahead of NVMe SSDs. Data enters DRAM, moves to SSD according to an eviction policy and returns to the compute side when needed. According to the paper, when multiple long sessions run concurrently, even one session can have a large KV working set. Staging in host memory, fragmented SSD data and retrieval queues can all affect time to first token.

FlatCake manages host DRAM and SSDs as peers. It chooses the medium when KV data is created, organizes SSD data by session range and layer to coalesce reads, schedules requests according to the medium, and uses GPUDirect Storage to stream SSD data into a bounded window of GPU memory in step with layer-by-layer computation. DRAM remains part of the design. [Section 3 of the paper](https://arxiv.org/html/2610.38355v1) gives the details.

In one experiment, the authors replayed a production Claude Code request trace using DeepSeek-V4-Flash on a server with eight NVIDIA B200s. All systems had the same KV cache budget of 1 TiB of host DRAM and 4 TiB of SSD storage. At the highest tested load, the authors report that FlatCake reduced average time to first token from 12.24 seconds with Mooncake to 7.57 seconds, a reduction of about 38%. Total token throughput was about 1.6 times the baseline, and the delivered cache-hit rate was about 94%, versus about 64% for Mooncake. The [experimental setup and results](https://arxiv.org/html/2610.38355v1) report total token throughput, which differs from output token throughput.

These figures come from the authors’ tests with a specific hardware configuration, model, trace and baseline. We have not independently reproduced them, and the gains may differ on other systems.

## Our analysis

**Count hits that arrive in time to be used.** In a long-context service, a cached block saves computation on the current request only if it reaches an accessible location before that computation needs it. Long retrieval queues, failed prefetches or scattered data can prevent even a large storage capacity from improving time to first token.

Three questions follow for inference system design.

- **Model layout and retrieval together.** Alongside peak SSD bandwidth, measure effective contiguous read size per retrieval, read amplification, concurrency in the queue and end-to-end time from storage to accelerator.
- **Count resident and delivered hits separately.** Record how often data is present, prefetch succeeds, data arrives on time and computation is actually avoided. Examine both mean and tail time to first token (TTFT). This breakdown is our engineering recommendation. The paper makes no performance guarantee for all deployments.
- **Match media and scheduling to the workload.** Multiround agents, one-off long documents and short requests have different reuse patterns. Compare peer management with a tiered cache under the target request distribution, concurrency, hardware topology and cost constraints. A single hit rate is insufficient to choose between them.

For Ascend and supernode inference systems, the paper raises two further questions. Can the path between host memory, SSDs and accelerators support efficient direct transfers in segments and hide transfers behind computation? When multiple devices retrieve data concurrently, do storage, the host interconnect or receive windows on the accelerators become bottlenecks? These are questions prompted by the design. The paper does not establish the capabilities or performance of current Ascend products.

An evaluation could fix the model, context length, request trace and cache capacity, compare recomputation, host memory caching and SSD retrieval, and measure delivered hit rate, effective bandwidth, read amplification, TTFT and total cost. First establish whether KV retrieval constrains the target workload, then decide whether to change the storage layout.
