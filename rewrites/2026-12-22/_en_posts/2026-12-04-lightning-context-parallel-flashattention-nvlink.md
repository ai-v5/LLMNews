---
title: "Packing NVLink Traffic Into FlashAttention: Breaking Down Lightning CP’s 1.39× Speedup"
date: 2026-12-04T05:34:00+08:00
summary: "Trace Ulysses, KV all-gather, and pass-Q across one attention layer to see where the eight-B200 1.39× gain comes from and where its boundaries lie."
last_modified_at: "2026-12-22"
section: explainer
label: "Systems research"
tags: ["Context parallelism", "FlashAttention", "NVLink"]
demo: false
permalink: /en/2026/12/04/lightning-context-parallel-flashattention-nvlink/
translated_on: "2026-12-22"
source_sha256: "9f80c8b1c34a0f01ff27cc7c4d54055ac08a0b5a5705a1d3476cc321643e6c28"
sources:
  - title: "Lightning Context Parallel v1"
    url: "https://arxiv.org/html/2612.04363v1"
  - title: "arXiv December 3 public listing"
    url: "https://arxiv.org/list/cs.DC/recent"
  - title: "Lightning CP project page"
    url: "https://a-r-r-o-w.github.io/lightning-context-parallel/"
---

Once a long context is sharded across GPUs, each card stores only part of the sequence, so the bottleneck shifts from memory capacity to handoff timing: a query Q often needs keys K and values V held elsewhere, and waiting overhead depends on when the next tile arrives and whether compute can start right away. Lightning CP fuses NVLink transfers into FlashAttention so compute warps avoid idling through a full collective before starting work. [Version 1](https://arxiv.org/html/2612.04363v1) was submitted at 18:59:56 UTC on December 2 and appears in the [December 3 public arXiv listing](https://arxiv.org/list/cs.DC/recent); all performance figures below come from the authors’ B200 runs.

## What moves often matters more than how it overlaps

Even with the same kernel-fusion mechanism, picking the wrong parallelism layout can leave transfer volume off by an order of magnitude. The paper covers four main data flows:

| Method | Data crossing GPUs | What each GPU computes |
| --- | --- | --- |
| Ulysses | Exchange Q/K/V to redistribute tokens by attention head; return finished O | Assigned attention heads across the sequence they require |
| KV all-gather | Keep Q and output local; send K/V blocks to every GPU that needs them | Local Q over the full K/V |
| Pass-Q | Leave cached K/V in place and send only small blocks of new Q; return partial O and LSE | All received Q over local K/V, returning results to the Q owner |
| Ulysses × pass-Q | Shard KV by head within each group and send matching Q across groups; deliver new K/V to the corresponding group slots | Partial attention over a subset of heads and one group’s KV, then merge across groups |

O is the attention output, and LSE is the log of the sum of exponentials used for normalization. The paper also implements Ulysses × KV all-gather: redistribute Q within each group and pull matching KV heads from other groups. Each output tile has already seen all required KV, eliminating the extra softmax merge.

Table 1’s eight-GPU BF16 numbers make the gap stark. On the video-streaming shape (3,600 new Q and 43,200 KV per step), KV all-gather receives 774 MB per GPU versus 65 MB for pass-Q, an 11.9× gap. Switch to the bidirectional 32,760-token shape and pass-Q needs 592 MB per GPU, while Ulysses takes only 147 MB. Three factors drive the choice: the ratio of new Q to cached KV, head layout, and the cost of returning partial outputs.

## Pass-Q pipeline: send small Q tiles, merge partial outputs

![Pass-Q data flow: distribute Q, write back partial O and LSE, merge at the owner]({{ '/assets/en/lightning-cp-pass-q.svg' | relative_url }})

1. **Send tiles.** Communication warps claim outgoing tiles from a shared work counter and write them over NVLink into peer symmetric memory. Once a tile lands, the sender raises a flag; the receiver waits for that flag before reading.
2. **Compute as tiles arrive.** Attention warps pair ready tiles directly with local KV. Long KV histories stay put instead of being copied for every small batch of new queries.
3. **Write back.** Because each GPU sees only part of the softmax denominator, it writes its locally normalized O and LSE back into a reserved slot on the Q owner.
4. **Merge.** For local LSE values L₀ and L₁ on GPUs 0 and 1, set m = max(L₀, L₁) and wⱼ = exp(Lⱼ − m). The merged output is (w₀O₀ + w₁O₁) / (w₀ + w₁). When the two exponential sums are 3 and 1, the result is ¾O₀ + ¼O₁, weighted by probability mass. This is mathematically equivalent to full attention, with normal rounding differences from reordered floating-point accumulation.

Getting transfers into the kernel is only half the job; proving data arrives and slots recycle safely is the other half. In [§§4.5–4.6](https://arxiv.org/html/2612.04363v1#S4), the paper addresses two subtle constraints. First, to prevent an active thread block holding an SM from waiting on a fixed sender that has not been scheduled yet, running communication warps claim tiles dynamically. Second, because GPUs can finish at different times, consecutive calls alternate between two buffer sets and rely on peer traffic from the next round to confirm the previous round completed before reusing a slot. Bounded KV all-gather buffers impose additional slot-reclamation and head-ordering rules.

## Putting the 1.39× speedup in perspective

| Scope | Authors’ result |
| --- | --- |
| Kernels (all tested shapes, geometric mean vs. the fastest baseline per shape) | 2 / 4 / 8 B200s: 1.12× / 1.23× / 1.39× |
| Eight-GPU kernels (bidirectional / streaming / causal prefill / chunked prefill) | 1.25× / 1.58× / 1.20× / 1.50× |
| LLM prefill (Transformer forward latency) | 4%–17% lower |

The baseline pool spans 13 open-source CP libraries selected by the authors, comparing each shape against the fastest library in that set for broader coverage than a single fixed NCCL implementation. Before timing, the authors verified numerical correctness against single-GPU attention.

Table 1’s 570 GB/s figure is the measured peak SM-to-peer write rate. Dividing received bytes per GPU by that rate yields a link-time reference for gauging transfer overhead on its own.

Kernel gains shrink noticeably at the end-to-end model level. As an illustrative estimate, if the attention kernel takes 35% of forward time, a 1.39× local speedup with everything else unchanged yields 1 / (0.65 + 0.35/1.39) = 1.109× overall, or about 9.8% lower latency, which sits inside the reported 4%–17% band.

## How I would validate this in practice

I would test this approach first on **chunked prefill with long caches inside a single NVLink domain**:

1. Log new Q count, cached KV length, and per-GPU link traffic while running Ulysses, KV all-gather, and pass-Q on identical shapes.
2. Keep data layout fixed and disable fusion to separate copy savings from tile-level overlap.
3. Alongside mean latency, record the slowest rank, queueing, P99 TTFT, and link utilization when TP and EP share the fabric.

These gains come from forward attention within one NVLink domain. On multi-node RoCE, symmetric-memory access, transfer granularity, synchronization semantics, routing congestion, and overlap headroom all shift, and backward gradient communication follows a different pattern; cross-node speedup, training MFU, and production goodput each need fresh measurement in their target environment. The core takeaway is straightforward: when attention already operates on fine-grained tiles, scheduling communication, layout, and compute in one tile pipeline eliminates whole-collective waits and redundant transfers.
