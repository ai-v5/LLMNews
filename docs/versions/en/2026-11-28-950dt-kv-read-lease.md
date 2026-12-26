---
layout: post
title: "Why Did a Million-Token KV Cache Hit Still Time Out on 950DT?"
date: 2026-11-28T05:29:00+08:00
last_modified_at: "2026-11-28"
summary: "In GLM-5.3 HiSparse external-cache recovery, 256 MiB batches reduced the longest GET from 40.30 to 1.39 seconds, while the full read still took around 40 seconds. Three experiments distinguish lease behavior, transfer time and request completion."
section: explainer
label: "Inference systems explained"
tags: [Ascend, GLM, KV cache, Long context, vLLM, Storage]
demo: false
sources:
  - title: "vLLM Ascend #23442: fix, hardware regression tests and SDK comparison"
    url: "https://github.com/vllm-project/vllm-ascend/pull/23442"
  - title: "Pinned revision 84894c1: splitting GETs into batches"
    url: "https://github.com/vllm-project/vllm-ascend/commit/84894c1de06566d3571b0ada71f6760f0fa33cdd"
  - title: "HiSparse external pool integration #21924"
    url: "https://github.com/vllm-project/vllm-ascend/pull/21924"
permalink: /en/2026/11/28/950dt-kv-read-lease/v1/
translated_on: "2026-12-03"
source_sha256: d9d4d6a52932f5aedcf77705a15935107ea850315edc0fb399c874bf302cb92e
lang: en
version_of: /en/2026/11/28/950dt-kv-read-lease/
alternate: /2026/11/28/950dt-kv-read-lease/v1/
---

**After an external KV hit, the inference engine still has to retrieve the data.** A set of vLLM Ascend 950DT tests shows what can happen during retrieval. When GLM-5.3 reused a prefix of nearly one million tokens, a device-side batch read exceeded MemCache’s 10-second read lease and the request returned HTTP 500. [#23442](https://github.com/vllm-project/vllm-ascend/pull/23442), merged on November 27, splits the read across calls, reducing **the longest single operation**. For comparison, SDK tests with a 60-second lease still took about 40 seconds for the full read before and after splitting.

This analysis uses public PRs, a pinned commit and author tests available by **05:29 Beijing time on 2026-11-28**. We did not reproduce the runs on hardware.

## 1. The read lease expired after hit detection succeeded

The case uses HiSparse on one eight-card 950DT host, TP8, with prefill and decode deployed together. External-pool recovery for GLM-5.3 handles two types of data: **C8 Indexer data going to device** and **Source data going to host**. Their destinations differ. A throughput table for one cannot characterize full model recovery. [Path background in #21924](https://github.com/vllm-project/vllm-ascend/pull/21924)

MemCache uses a read lease for both types of batch GET. Host GETs already used a 256 MiB byte budget per batch. Device GETs did not. Near one million tokens, one rank passed 8,183 device keys to a single GET. The call failed after the lease expired, with SDK error `-3106`. Prefix hit rate alone can classify the cache as available while hiding a recovery failure.

The [merged code](https://github.com/vllm-project/vllm-ascend/commit/84894c1de06566d3571b0ada71f6760f0fa33cdd) applies the same byte budget to this registered HiSparse read path and retains per-batch SDK status. It groups whole keys and leaves an individual over-budget key intact. **256 MiB is a normal batching budget, not an absolute bound on transfer size or latency.** Production monitoring therefore needs the largest individual key alongside the batch limit.

## 2. Three experiments answer three questions

| Evidence | Conditions | What it establishes |
| --- | --- | --- |
| SDK diagnosis with 10-second lease | Eight ranks, single batch vs split batches | Single-batch reads failed on all eight ranks. Split reads succeeded, directly testing this lease issue |
| SDK comparison with 60-second lease | 8,183 synthetic keys/rank, three rounds per scheme, alternating order | Lets the original single batch finish for comparison of longest individual GET and full-round wall time |
| Model-level external prefix replay | W4A4C8 MXFP4, MTP3, Decode Graph. Test tree also included an independent Resident DMA change | Shows request completion and external-prefix recovery for that checkout. Provides no client TTFT or concurrency-capacity curve |

In the authors’ [60-second lease comparison](https://github.com/vllm-project/vllm-ascend/pull/23442), a device rank performed 10.04 GiB of logical reads. Host reads were 50.55 GiB/rank in a separate test. Full-round timing runs from the first rank’s first GET to the last rank’s final GET completion.

| Destination | Single batch / budget | Calls per rank | Median full round | Longest GET |
| --- | ---: | ---: | ---: | ---: |
| Device | Single batch | 1 | 40.18 s | 40.30 s |
| Device | 256 MiB | 41 | 40.28 s | 1.39 s |
| Device | 512 MiB | 21 | 39.59 s | 2.51 s |
| Device | 1 GiB | 11 | 39.65 s | 4.74 s |
| Host | Single batch | 1 | 41.49 s | 41.84 s |
| Host | 256 MiB | 205 | 41.56 s | 0.52 s |

With 256 MiB device batches, the longest individual call fell by about a factor of **29**, while the full-round median rose **0.10 seconds**. The larger 512 MiB batch saved only 0.69 seconds per round in these data and added 1.12 seconds to the longest individual call. In these rounds without additional competing requests, the main gain at 256 MiB was lease headroom. Sample maxima cannot guarantee production P99. The independently measured host and device wall times cannot simply be added.

Model replay tested input lengths of 16,384, 131,072 and 1,047,552 tokens. The largest request restored **1,047,424 tokens** externally, computed a **128-token** tail locally and generated **1,024 tokens**. None of the three replays hit a local prefix. The authors’ model test tree also included the [Resident DMA change from #23336](https://github.com/vllm-project/vllm-ascend/pull/23336), which was closed without merging. The [HiSparse backend at the #23442 commit](https://github.com/vllm-project/vllm-ascend/blob/84894c1de06566d3571b0ada71f6760f0fa33cdd/vllm_ascend/hisparse/backend.py#L198) contains a separate explicit H2D recovery path. The closure of #23336 does not establish that mainline lacks H2D, and a combined checkout test cannot certify a released image for million-token acceptance.

## 3. Three clocks for modeling recovery

**First: the lease on a single operation.** Let `t_call` be the exposed duration of one batch. The question is whether the slowest call across ranks and batches finishes within the lease. Substituting `total call time / call count` hides hot ranks, congestion and large keys. For a 10-second lease, 1.39 seconds is the observed maximum in this controlled test. Under real load, record call tails by size bucket, timeout rates and retry traffic.

**Second: the critical path for restoring the full prefix.** Account separately for device Indexer, host Source, subsequent transfers and waits, then use actual dependencies to find the critical path. For one serial read stream, a starting estimate is `data volume / effective bandwidth + batch count × fixed overhead`, using bandwidth measured at the same concurrency and on the same path. The SDK byte counts are logical read payloads, distinct from exclusive link traffic or port bandwidth. A request waiting for multiple ranks requires the slowest rank as well as the mean.

**Third: time to the user’s first token.** The client sees the critical path through queueing, lookup and recovery, prefill of the uncached tail, and first-token generation and transmission. Even if every individual read meets the lease, recovery can be slower than local recomputation. Where recovery and compute overlap, compare each path’s exposed time. The evidence resolves the first question and supplies SDK samples for the second. **The net effect on the third remains unknown.**

## 4. What to test next

| Question | Minimum comparison |
| --- | --- |
| Does the same batch budget hold under concurrency? | Fix image and model, sweep concurrency and length. Record host/device P99, largest key, -3106 errors, retries and completion rates separately |
| Does an external hit save time? | Replay the same request order with cold prefill, forced external recovery and a local hot hit. Use one clock for client TTFT, recovery wall time and queueing, and record locally recomputed tokens |
| Can requests finish correctly after failure? | Clear local cache while preserving the external pool. Record per-rank status and compare tokens/logprobs with a reference run after failure, retry or fallback |
| Which link merits an upgrade? | Align host Source/H2D and device Indexer timelines, measure how much each hides through overlap, then identify which sets client tail latency |

If I could add one metric beside hit rate, it would be **the rate of requests that hit externally and complete correctly within the first-token SLO**. Count full recomputation successes, external recovery successes and fallbacks after failed external recovery separately. That tells you whether to reduce per-call tail latency, improve total read bandwidth or recompute selected requests locally.

Further reading: [Correctness checks after an Ascend KV hit](/LLMNews/en/2026/11/26/ascend-kv-hit-correctness-gates/) · [GPU-attached SSDs: LLM scenarios and sizing](/LLMNews/en/2026/11/24/gpu-ssd-llm-storage-sizing/).
