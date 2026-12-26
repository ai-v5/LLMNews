---
title: "How Lightning CP moves long-context traffic inside FlashAttention"
date: 2026-12-04T05:34:00+08:00
summary: "Trace Ulysses, KV all-gather, and pass-Q through one attention layer, and put the eight-B200 1.39× result in context."
section: explainer
label: "Systems research"
tags: ["Context parallelism", "FlashAttention", "NVLink"]
demo: false
permalink: /en/2026/12/04/lightning-context-parallel-flashattention-nvlink/v1/
translated_on: "2026-12-04"
source_sha256: ee5c2550e77bdac0538bf826e83a1e9c9a763416c5f61719c85ea47371e7ef8a
sources:
  - title: "Lightning Context Parallel v1"
    url: "https://arxiv.org/html/2612.04363v1"
  - title: "arXiv December 3 public listing"
    url: "https://arxiv.org/list/cs.DC/recent"
  - title: "Lightning CP project page"
    url: "https://a-r-r-o-w.github.io/lightning-context-parallel/"
layout: post
lang: en
version_of: /en/2026/12/04/lightning-context-parallel-flashattention-nvlink/
alternate: /2026/12/04/lightning-context-parallel-flashattention-nvlink/v1/
---

**Cutoff: December 4, 2026, 05:30 Beijing time.** [Version 1](https://arxiv.org/html/2612.04363v1) was submitted at 18:59:56 UTC on December 2 and appears in the [December 3 public arXiv listing](https://arxiv.org/list/cs.DC/recent). The B200 figures are reported by the authors, not independently reproduced here.

Sharding a long sequence across GPUs helps each GPU hold less, but a query Q often needs keys K and values V from elsewhere. The question becomes: When does the next tile arrive, and can attention start immediately? Lightning CP changes that handoff by letting compute begin before the full exchange finishes.

## Choose what moves, then when it moves

| Method | What crosses GPUs | What each GPU computes |
| --- | --- | --- |
| Ulysses | Exchange Q/K/V to redistribute tokens by attention head; return finished O | Assigned heads across the sequence they require |
| KV all-gather | Keep Q and output local; distribute the K/V blocks | Local Q over the full K/V |
| Pass-Q | Leave cached K/V in place, send small blocks of new Q, and return partial O and LSE | All received Q over this GPU’s K/V; return the partial result to the Q owner |
| Ulysses × pass-Q | Shard cached KV by head within each group and send the relevant Q across groups; deliver new K/V to the corresponding group members | Partial attention over one group’s KV for a subset of heads, then merge across groups |

O is the attention output; LSE is the log of the sum of exponentials used for normalization. The paper also implements Ulysses × KV all-gather: redistribute Q within the group and receive matching KV heads across groups. Each output tile has already attended over all the necessary KV and needs no further softmax merge.

**A shared fusion mechanism does not imply the same transfer volume.** In Table 1’s eight-GPU BF16 video-streaming shape with 3,600 new Q and 43,200 KV positions, KV all-gather receives 774 MB per GPU versus 65 MB for pass-Q, an 11.9× difference. On the bidirectional shape with 32,760 tokens, pass-Q instead receives 592 MB and Ulysses only 147 MB. Select based on the new-query-to-cached-KV ratio, head layout, and cost of returning partial outputs.

## Pass-Q sends queries and returns the information needed to merge probabilities

![Pass-Q data flow: distribute Q, write back partial O and LSE, merge at the owner]({{ '/assets/en/lightning-cp-pass-q.svg' | relative_url }})

1. **Send tiles.** A communication warp claims a tile using a shared work counter, writes it over NVLink to peer symmetric memory, and publishes an arrival flag. The receiver waits for the flag before loading the tile.
2. **Compute as blocks arrive.** Attention warps use the ready blocks with local KV. A small group of new queries does not require copying the long history.
3. **Write back.** Each GPU saw only part of the softmax denominator. It writes the local normalized O and its LSE to a reserved slot on the Q owner.
4. **Merge.** If the two local LSE values are L₀ and L₁, set m = max(L₀, L₁), wⱼ = exp(Lⱼ − m). The output is (w₀O₀ + w₁O₁) / (w₀ + w₁). If the two exponential sums are 3 and 1, the output is ¾O₀ + ¼O₁ instead of a simple average. This is mathematical equivalence, not necessarily bitwise equality under a changed floating-point order.

Two implementation details matter. A running thread block must not spin waiting for a fixed sender that cannot launch because the SM is occupied. The paper lets active communication warps claim blocks dynamically. Also, GPUs can finish at different times. Alternating between two sets of buffers lets a GPU reuse a slot once the next call’s peer traffic establishes that the earlier peer work has finished. Bounded KV all-gather buffers have additional slot-reclamation and head-ordering rules. See [paper §§4.5–4.6](https://arxiv.org/html/2612.04363v1#S4).

## What does the 1.39× number measure?

| Scope | Authors’ result |
| --- | --- |
| Kernels, all tested shapes, geometric mean versus the fastest baseline for each shape | 2 / 4 / 8 B200s: 1.12× / 1.23× / 1.39× |
| Eight-GPU kernels: bidirectional / streaming / causal prefill / chunked prefill | 1.25× / 1.58× / 1.20× / 1.50× |
| Transformer forward latency for LLM prefill | 4%–17% lower |

The comparison spans 13 open-source CP libraries, not one fixed NCCL baseline. The authors checked numerical correctness against single-GPU attention before timing. Table 1 uses a measured 570 GB/s peak SM-to-peer store rate to estimate link time from received bytes; that quotient is not fused end-to-end time. For an illustration, if the kernel is 35% of forward time, a 1.39× local speedup with the rest fixed gives 1 / (0.65 + 0.35/1.39) = 1.109× overall, or about 9.8% lower latency. This example is not an additional experimental result.

## What to try in practice

Start with chunked prefill and long caches inside one NVLink domain. Record query count, cached KV length, and per-GPU link traffic. Compare Ulysses, KV all-gather, and pass-Q on the same shapes. Then disable fusion while holding data layout fixed to separate copy savings from tile-level overlap. Measure the slowest rank, queueing, P99 TTFT, and link usage when TP and EP share the fabric.

Do not extrapolate directly to RoCE across nodes: symmetric-memory access, transfer granularity, synchronization, congestion, and overlap all change, and the backward pass has different gradient communication. The evidence supports a narrower conclusion: **when attention already works in tiles, scheduling communication, layout, and compute together can avoid whole-collective waits and extra copies.** It does not set training MFU, cross-node speedup, or production goodput.
