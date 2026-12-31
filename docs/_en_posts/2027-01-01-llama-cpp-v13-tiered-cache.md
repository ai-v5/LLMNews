---
title: "llama.cpp v1.3: VRAM Gives Way to Working-Set Scheduling"
date: 2027-01-01T07:30:00+08:00
summary: "v1.3.0 places MoE experts, sparse KV, prompt prefixes, and request preemption under one resource manager for tiered single-node inference."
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
editorial_version: v2
permalink: /en/2027/01/01/llama-cpp-v13-tiered-cache/
translated_on: "2027-01-01"
source_sha256: "72da587fae3f20b1d906703a754004579b6bf2f019f7c46a1886ae5fb2bd17e0"
---

llama.cpp v1.3.0 moves the central inference question from model fit to **state placement**. MoE weights, sparse KV, prompt state, and request preemption now sit inside one server-side resource manager: what stays on the GPU, what drops to host memory or disk, and when the scheduler restores it?

Released at 14:33 UTC on December 31, 2026, the version adds GLM-5.4 and MiniCPM-o 5.5 support plus disk-backed MoE cache, BF16 activations, sparse-KV offload, persistent prompt cache, shared-prefix/preemption scheduling, and `llama serve`. The analysis below follows the release and public docs; measured performance remains workload-specific.

## MoE experts form three working-set tiers

The MoE cache docs split the path into GPU cache, host memory, and model files. Hot experts stay on the GPU, a larger set sits in host memory, and the remainder is read on demand. `--moe-cache-mib` controls the device tier, `--moe-cache-host-mib` the host tier, and `--moe-cache-fit` derives unspecified settings from free memory and CPU resources.

This is a working-set design. Small-batch decode and speculative decoding have more to gain from hot experts; large batches still upload the experts required for the batch. Some CPU buffers cannot be read back and therefore cannot be cached, while host-memory pressure can make mmap faults and page-cache locks the real scheduler bottleneck.

## Sparse KV trades VRAM for movement

The v1.3 API adds sparse-KV offload, with the public header describing a host-mapped file for K/V in sparse-attention layers. A model can retain full history while each calculation touches only part of it, leaving the GPU to hold the active set and host memory or files to hold the remainder.

Every miss adds indexing, prefetch, and host-to-device traffic. A low-concurrency request that faults often can lose the space saving to PCIe, NUMA, or filesystem latency; high concurrency needs prefetch to overlap with compute. The release gives no common hit-rate, bandwidth, or P99 result, so production telemetry should include KV hits, migration bytes, prefill/decode latency, and tail timeouts.

## KV preemption becomes admission logic

Unified-KV preemption lets a full cache pause and recompute a request, while shared-prefix paths reuse a slot for matching prefixes. Disk prompt cache adds minimum-token and size controls plus `0600` file permissions. Cache state now governs admission, recovery, and security along with allocation.

Agent traffic makes this visible. A long tool call can hold a slot while short requests wait; prefix reuse saves prefill, and preemption buys capacity with recomputation. The acceptance set should include cache hits, recomputed tokens, TTFT P95/P99, TPOT, concurrency utilization, and cost per useful output token. Mean throughput is only one slice.

## Ascend needs topology-aware policy

HBM, DDR, host pools, and NVMe provide a natural mapping, yet `--moe-cache-fit` does not define an NPU design. The missing work is working-set prediction, cross-NUMA and cross-NPU prefetch, overlap with A2A, and admission rules that protect P99 during cache misses.

Track expert heat and KV heat separately: expert heat drives weight tiering; KV heat drives context leases and preemption. Long-context sparse attention also needs indexer cost, migration bytes, and per-layer reuse windows in the GoalContract. llama.cpp supplies the control shape; real links supply the model.

## State lifetime is the new optimization target

v1.3.0 points toward optimizing the **lifetime of tiered state** rather than an isolated kernel. MoE weights, KV, prompt prefixes, and request slots share a memory budget, so a local win can move hit rate and tail latency elsewhere. The release exposes mechanisms and interfaces; model shape, topology, concurrency, and I/O decide the boundary. A useful next step is a single performance model for both cache hits and migration cost.

Source: [llama.cpp v1.3.0 release](https://github.com/ggml-org/llama.cpp/releases); [MoE cache docs](https://github.com/ggml-org/llama.cpp/blob/master/docs/moe-cache.md); [server docs](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md); [public API](https://github.com/ggml-org/llama.cpp/blob/master/include/llama.h).
