---
title: "Why Halving a Cache Checkpoint Can Cut Hits"
date: 2026-12-15T05:30:00+08:00
summary: "An AscendStore GDN low-rank checkpoint prototype made reads faster, but CPU encoding and queueing on the write side kept snapshots from reaching the next request in time."
last_modified_at: "2026-12-22"
section: explainer
label: "Inference systems"
tags: [AscendStore, GDN, Cache]
demo: false
permalink: /en/2026/12/15/gdn-checkpoint-compression-publication/
translated_on: "2026-12-22"
source_sha256: "67380f469b214c9c30f33e73a562e56f8d64a547ec7982f9fa5504af93111bf7"
sources:
  - title: "AscendStore low-rank compression RFC #26042"
    url: "https://github.com/vllm-project/vllm-ascend/issues/26042"
  - title: "Original Gated DeltaNet paper"
    url: "https://arxiv.org/abs/2412.06464"
  - title: "AscendStore bulk boundary-state IO #24533"
    url: "https://github.com/vllm-project/vllm-ascend/pull/24533"
---

A compressed checkpoint saves read bytes, but what decides hits is whether the writer can publish it in time. In vLLM Ascend's December 14 [RFC #26042](https://github.com/vllm-project/vllm-ascend/issues/26042), the two-device read dropped from 112.31 MiB to 56.06 MiB. Yet once the authors fed measured CPU encoding times back into the same 1 GiB replay, hits at the 1,792-token boundary fell from 4,674 with raw storage to 695. Cheaper compression does not automatically mean more hits. All numbers come from the authors' prototype experiments and offline replay; the feature has not been merged and there is no production data.

## Why does a restore need more than KV?

Take the hybrid model Qwen3.6-35B-A3B. Full-attention layers read historical K/V. Gated DeltaNet (GDN) layers instead fold the processed prefix into a recurrent matrix per head. That matrix is the concrete state at one boundary and has no one-to-one mapping to tokens, which makes it fundamentally different from a KV page. To resume after token 1,792, the attention pages, the convolution history, and the recurrent state at that point must all be ready together. Under TP2 both shards are required; neither can stand in for the other.

![Publish and restore paths: keep attention KV and convolution history raw; factor only the recurrent matrix.]({{ '/assets/en/diagrams/gdn-checkpoint-compression-publication.svg' | relative_url }})

The GDN model itself is untouched. The writer runs a truncated SVD on each head's 128×128 FP32 matrix, keeps eight directions, splits the square roots of the singular values across both sides, and stores two BF16 factors of 128×8 and 8×128. The reader multiplies the two small matrices back into a dense one on the NPU and then takes the existing recurrent path.

Per-head storage drops from 128²×4 = 65,536 B to 2×128×8×2 = 4,096 B, exactly 1/16 (metadata excluded). But attention KV and convolution history are stored as-is, so the full read only halves. What gets compressed is the checkpoint in external storage: the recurrent matrix resident on the NPU stays the same size, and the layer's compute stays dense rather than switching to low-rank math.

## At the same boundary and with the same input, what got faster?

Setup: two Ascend 950PR NPUs, TP2, BF16 model, eager mode, concurrency 1, MTP with three draft tokens, bulk reads from local Memcache over host_shm. After warmup each arm ran 48 interleaved times; the reader used a fixed 2,048-token input, cleared local prefix state, and kept the external cache pool. The before/after comparison uses the same 1,792 boundary. The 1,152 row is an early-boundary fallback control and should be left out when computing the compression gain.

| Arm | Aggregate TP2 GET | SDK GET P95 | Both devices ready P95 | First token P95 |
| --- | ---: | ---: | ---: | ---: |
| Raw, 1,152 tokens | 87.56 MiB | 16.07 ms | 17.91 ms | 216.79 ms |
| Raw, 1,792 tokens | 112.31 MiB | 17.70 ms | 19.15 ms | 218.37 ms |
| Rank 8, 1,792 tokens | 56.06 MiB | 11.65 ms | 14.30 ms | 215.12 ms |

At the 1,792 boundary, 60 MiB of recurrent state became 3.75 MiB of factors; the 49.5 MiB of attention KV and roughly 2.81 MiB of convolution history still had to be read in full. NPU reconstruction plus writeback took 1.24 ms at P95, and P95 time until both ranks were ready shrank by about 4.9 ms.

At first token, the gain blurs. The two P95 point estimates differ by 3.25 ms, while the authors' paired bootstrap 95% interval is −7.62 to +11.37 ms, which crosses zero. Also, per-stage P95s are marginal percentiles; subtracting them yields numbers that correspond to no real request's latency breakdown.

Compression is lossy. On the short example the first eight greedy tokens matched. Across 12 two-turn synthetic conversations at 8K and 16K, both raw and rank 8 answered 24/24 retrieval questions, but the logits already differed; in an earlier sweep rank 4 diverged at the second token. Whether repeated restores across turns, long-form generation, or tool calls stay equivalent is a question the current evidence cannot answer.

## Why can more capacity produce fewer hits?

The replay covered 35,639 requests. Looking only at the Tool/Agent subset and the 1,792 boundary under a 1 GiB budget, the three schemes scored:

- Raw at both boundaries: 4,674 hits;
- Rank 8 plus an earlier raw fallback, assuming free encoding: 7,465 hits;
- The same, with measured CPU encoding time: 695 hits.

All three come from offline replay; none has run against live traffic. The cause sits on the write side. Across 14 TP2 writes, median CPU SVD plus packing time on the slower rank was 1.11 s, and the modeled enqueue-to-publication P95 reached 8.95 s. A small object takes less space, but while it sits in the queue the reader cannot see it at all.

Replay scope: 192 single-request latency samples, an assumed 10 ms per PUT, and accounting for write queues and pinned buffers. Only two boundaries were simulated, and continuous batching and accelerator queueing were not modeled. At 1, 2, and 4 GiB budgets alike, no consistent end-to-end first-token P95 gain appeared.

The comparison can be written as one expression:

**Boundary availability = completion time of the slowest shard's (write-queue wait + encoding + PUT) + publication barrier**

Only when this time lands before the reader needs the checkpoint can the capacity advantage pay off. "Slowest" here means the maximum over each shard's whole path; summing per-stage P95s will not give it. Count the tokens the cache pool appears to match separately from the tokens a real restore actually saved from recomputation.

## What would justify a rollout?

- **Fix the controls before adding compression.** Under the same total byte budget, run three arms: raw single-boundary, raw dual-boundary, and rank 8 with a raw fallback. Count shared KV once, and charge source matrices and unpublished buffers to the budget too. Replay the same arrival trace under both low and bursty concurrency.
- **Make late compressed records skippable.** Gate admission on queue length, age of the oldest write, and pinned bytes. When an earlier restorable raw boundary exists, never make the user wait for a late compressed object. Tag shard format and version explicitly, and publish only once every required object is present. Inject missing shards, missing convolution state, and eviction mid-read to confirm the system never resumes from a partial state.
- **Accept on requests, not objects.** Trace each request: queueing, all shards readable, device writeback, first token. Keep fixed-continuation logprobs and multi-turn task success rates as well. Moving encoding onto the device might shorten the queue but can compete with prefill for compute; validate goodput, P95/P99, and compute interference under the same arrival load, because SVD kernel speed alone is not enough.

My take: get raw fallback and the all-shard publication barrier solid first, then look for prefixes that are "hot enough, yet not needed again right away" and worth compressing. The 1.11 s CPU encoding path should not be adopted as the default as-is. The RFC's value is that it puts the often-hidden read-side gain and the frequently larger write-side cost into one set of metrics and accounts for them separately.
