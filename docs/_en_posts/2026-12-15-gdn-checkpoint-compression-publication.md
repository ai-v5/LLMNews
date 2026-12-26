---
title: "Why Halving a Cache Checkpoint Can Cut Hits"
date: 2026-12-15T05:30:00+08:00
summary: "An AscendStore GDN prototype cut read volume, but CPU encoding and queueing kept snapshots from reaching the next request in time."
section: explainer
label: "Inference systems"
tags: [AscendStore, GDN, Cache]
demo: false
permalink: /en/2026/12/15/gdn-checkpoint-compression-publication/
translated_on: '2026-12-26'
source_sha256: bdc50ee7e81e6cd5d51e2fda048a416d8400b45b812e05d2e6cc19adeff50e1e
sources:
  - title: "AscendStore low-rank compression RFC #26042"
    url: "https://github.com/vllm-project/vllm-ascend/issues/26042"
  - title: "Original Gated DeltaNet paper"
    url: "https://arxiv.org/abs/2412.06464"
  - title: "AscendStore bulk boundary-state IO #24533"
    url: "https://github.com/vllm-project/vllm-ascend/pull/24533"
editorial_version: v2
last_modified_at: '2026-12-26'
---


Sources checked: December 15, 2026, 05:30 Beijing time (UTC+8).

The prototype cut a two-device cache read from 112.31 MiB to 56.06 MiB. Whether it could publish the compressed state before the next request mattered more. When the authors put measured CPU encoding times into the same 1 GiB replay, hits at the 1,792-token boundary fell from 4,674 with raw storage to 695. **Smaller checkpoints did not translate into more usable hits.** The source is vLLM Ascend's December 14 [RFC #26042](https://github.com/vllm-project/vllm-ascend/issues/26042). These are author-reported prototype results and offline replay estimates, not our reproduction, a merged feature, or production results.

## Why does a restore need more than KV?

In the hybrid Qwen3.6-35B-A3B model, full attention reads historical K/V. Gated DeltaNet (GDN) layers instead fold the processed prefix into a recurrent matrix per head. That matrix is **the state at a particular boundary**, not a KV page indexed by token. To resume after token 1,792, the attention pages, the convolution history, and the recurrent state at that point must all be ready together. Under TP2 both shards are required; neither can stand in for the other.

![Publish and restore paths: keep attention KV and convolution history raw; factor only the recurrent matrix.]({{ '/assets/en/diagrams/gdn-checkpoint-compression-publication.svg' | relative_url }})

The model is unchanged. The writer runs a truncated SVD on each head's 128×128 FP32 matrix, keeps eight directions, splits the square roots of the singular values across both sides, and stores two BF16 factors of 128×8 and 8×128. The reader multiplies the two small matrices back into a dense one on the NPU and then takes the existing recurrent path. Per-head storage drops from 128²×4 = 65,536 B to 2×128×8×2 = 4,096 B, exactly **1/16**, excluding metadata. Attention KV and convolution history are unchanged, so the whole read is about half as large. **This compresses the external checkpoint. It neither shrinks the live NPU state nor replaces the layer with low-rank computation.**

## At the same boundary and with the same input, what got faster?

Setup: two Ascend 950PR NPUs, TP2, BF16 model, eager mode, concurrency 1, MTP with three draft tokens, bulk reads from local Memcache over host_shm. The authors interleaved 48 steady-state requests per arm after warmup, with identical 2,048-token reader inputs, cleared local prefix state, and retained the external pool. The compression comparison uses the same 1,792 boundary; the 1,152 row is an earlier fallback, not the compression baseline.

| Arm | Aggregate TP2 GET | SDK GET P95 | Both devices ready P95 | First token P95 |
| --- | ---: | ---: | ---: | ---: |
| Raw, 1,152 tokens | 87.56 MiB | 16.07 ms | 17.91 ms | 216.79 ms |
| Raw, 1,792 tokens | 112.31 MiB | 17.70 ms | 19.15 ms | 218.37 ms |
| Rank 8, 1,792 tokens | 56.06 MiB | 11.65 ms | 14.30 ms | 215.12 ms |

At 1,792, 60 MiB of recurrent state became 3.75 MiB of factors. The 49.5 MiB of attention KV and about 2.81 MiB of convolution history stayed unchanged. NPU reconstruction plus writeback took 1.24 ms at P95, and P95 time until both ranks were ready shrank by about 4.9 ms. The two first-token P95 point estimates differ by 3.25 ms, but the authors' paired bootstrap 95% interval of **−7.62 to +11.37 ms** crosses zero. Subtracting marginal percentiles across stages is not a per-request latency breakdown.

Compression is lossy. On the short example the first eight greedy tokens matched. Both formats answered 24/24 synthetic retrieval questions across 12 two-turn conversations at 8K and 16K, but logits differed; rank 4 diverged on the second token in an earlier sweep. That does not establish parity for repeated restores, long-form output, or tool calls.

## Why can more capacity produce fewer hits?

The replay covered 35,639 requests. For the Tool/Agent subset at 1 GiB, the 1,792 boundary had 4,674 hits with raw checkpoints at both boundaries, 7,465 with rank 8 and an earlier raw fallback assuming free encoding, and only 695 once measured CPU encoding cost was included. **These are offline replay outcomes, not live traffic counts.** Across 14 TP2 writes, median CPU SVD and packing time on the slower rank was 1.11 s; estimated enqueue-to-publication P95 reached 8.95 s. A small object takes less space, but it remains invisible while queued. The replay used 192 single-request latency samples and assumed 10 ms per PUT, accounted for write queues and pinned buffers, modeled only two boundaries, and omitted continuous batching and accelerator queueing. At 1, 2, and 4 GiB budgets alike, no consistent end-to-end first-token P95 gain appeared.

A useful model is: **boundary availability is the latest shard completion after queueing, encoding, and PUT, plus the publication barrier**. Availability must precede the reader's need for the checkpoint before storage savings can help. Take the maximum over whole shard paths; do not add stage P95s. Record apparent prefix matches separately from tokens actually saved by restoring them.

## What would justify a rollout?

- **Choose the controls first.** At equal total memory, compare raw single-boundary, raw dual-boundary, and rank 8 with a raw fallback. Count shared KV once, and charge source matrices and unpublished buffers to the budget too. Replay identical arrivals under both light and bursty load.
- **Make late compression optional.** Bound queue depth, oldest write age, and pinned bytes before admitting work. Fall back to an earlier raw boundary without waiting for a late compressed object. Identify shard formats and versions explicitly and publish only once all required objects are available. Inject missing shards, missing convolution history, and eviction during reads to verify that incomplete states cannot be consumed.
- **Measure requests, not objects.** Trace queue entry, full-shard availability, device writeback, and first token per request. Compare fixed-suffix log probabilities and multi-turn task completion. Moving encoding onto the device might shorten the queue but can compete with prefill for compute; validate goodput, P95/P99, and compute interference under the same arrival load, because SVD kernel speed alone is not enough.

Our read: build raw fallback and the all-shard publication barrier first. Then test compression on prefixes that are reused often enough and not needed immediately. **The 1.11 s CPU path should not become the default as-is.** The RFC is useful because it measures the read-side savings and the often larger write-side cost separately.
