---
title: "llama.cpp v1.3: MoE and KV Caches Become Tiered Scheduling"
date: 2027-01-01T07:30:00+08:00
summary: "llama.cpp v1.3.0 advances MoE weight caching, sparse KV offload, prompt persistence, and KV preemption together, turning single-node inference into a working-set management problem."
section: explainer
label: "Inference Systems / KV Cache"
tags: [llama.cpp, MoE, KV Cache, Inference Systems, Scheduling]
demo: false
sources:
  - title: "llama.cpp v1.3.0 release"
    url: "https://github.com/ggml-org/llama.cpp/releases"
  - title: "llama.cpp MoE cache documentation"
    url: "https://github.com/ggml-org/llama.cpp/blob/master/docs/moe-cache.md"
  - title: "llama.cpp server documentation"
    url: "https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md"
  - title: "llama.cpp public API"
    url: "https://github.com/ggml-org/llama.cpp/blob/master/include/llama.h"
layout: post
lang: en
version_of: /en/2027/01/01/llama-cpp-v13-tiered-cache/
permalink: /en/2027/01/01/llama-cpp-v13-tiered-cache/v1/
alternate: /2027/01/01/llama-cpp-v13-tiered-cache/v1/
translated_on: "2027-01-01"
source_sha256: "16f8bc180c2a56511c5a84d2b26cf0ad085f80121f92928859dea9fdef5f8e65"
---

The most important part of llama.cpp v1.3.0 is not the model count. It puts **MoE weights, sparse KV, prompt state, and request preemption** under one server-side resource manager. Single-node inference is moving from “can the model fit in VRAM?” to “which state stays on the GPU, which state drops to host memory or disk, and when should the scheduler bring it back?”

The release shipped at 14:33 UTC on December 31, 2026. Its public notes list GLM-5.4 and MiniCPM-o 5.5 support, disk-backed MoE cache, BF16 activations, sparse-KV offload, persistent prompt cache, shared-prefix/preemption scheduling, and `llama serve`. This article reads the mechanisms in the release and public docs; end-to-end performance still depends on the workload.

## MoE experts become a three-tier working set

MoE inference activates only a few experts per token, while the service still manages the complete expert pool. The MoE cache docs describe GPU cache, a host-memory tier, and model files: hot experts stay on the GPU, more experts sit in host memory, and the rest are read on demand. `--moe-cache-mib` controls the device tier, `--moe-cache-host-mib` the host tier, and `--moe-cache-fit` fills in unspecified choices from free memory and CPU resources.

This targets the working set. Small-batch decode and speculative decoding are more likely to benefit from hot experts; large batches still upload the experts they need. The docs also warn that some CPU buffers cannot be read back, so those layers cannot enter the cache. Under host-memory pressure, mmap page faults and page-cache locks can turn file access into the scheduling bottleneck.

## Sparse KV shifts pressure onto the link

v1.3 adds sparse-KV offload parameters, and the public header describes placing K/V for sparse-attention layers in a host-mapped file. Sparse-attention models can retain the full history while touching only part of it for a given calculation; the GPU holds the active working set while host memory or files hold the rest.

The trade-off is explicit: indexing, prefetch, and host-to-device traffic enter the step. A low-concurrency request that faults often can lose the space benefit to PCIe, NUMA, or filesystem latency; high concurrency needs prefetch to overlap with earlier compute. The release publishes no common hit-rate, bandwidth, or P99 result, so deployments should record KV hits, migration bytes, prefill/decode latency, and tail timeouts.

## KV preemption joins admission control

The server adds unified-KV preemption and shared-prefix behavior. When KV is full, a request can pause and recompute; requests with the same prefix can reuse an existing slot. Disk prompt cache also exposes a minimum token count, a capacity limit, and `0600` file permissions. Cache state now participates in admission, preemption, recovery, and security rather than living only inside an allocator.

Agent traffic magnifies the effect. A long tool call can hold a conversation slot while short requests queue; prefix reuse saves prefill, while preemption adds recomputation. Acceptance should cover cache hits, recomputed tokens, TTFT P95/P99, TPOT, concurrency utilization, and cost per useful output token. Average throughput covers only part of this system.

## Ascend still needs one more systems layer

The design maps naturally to HBM, DDR, host-memory pools, and NVMe, but `--moe-cache-fit` is not an NPU architecture. Hardware work still has to cover working-set prediction, cross-NUMA and cross-NPU prefetch, overlap with A2A, and admission policies that protect P99 on cache misses.

Expert heat and KV heat deserve separate counters: the first drives weight tiering, the second drives context leases and preemption. Long-context sparse attention also needs indexer cost, KV migration bytes, and per-layer reuse windows inside the GoalContract. llama.cpp exposes the direction; real link measurements make it predictable.

## The real object is state lifetime

v1.3.0 signals a move from single-kernel optimization toward the **lifetime of tiered state**. MoE weights, KV, prompt prefixes, and request slots share a memory budget, so a local optimization moves hit rates and tail latency elsewhere. The public release gives mechanisms and interfaces; model shape, topology, concurrency, and I/O still set the boundary. The next useful step is one performance model that includes both cache hits and migration cost.

Source: [llama.cpp v1.3.0 release](https://github.com/ggml-org/llama.cpp/releases); [MoE cache docs](https://github.com/ggml-org/llama.cpp/blob/master/docs/moe-cache.md); [server docs](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md); [public API](https://github.com/ggml-org/llama.cpp/blob/master/include/llama.h).
