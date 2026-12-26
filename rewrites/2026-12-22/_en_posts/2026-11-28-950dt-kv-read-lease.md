---
layout: post
title: "Why Did a Million-Token KV Hit Still Time Out on 950DT?"
date: 2026-11-28T05:29:00+08:00
last_modified_at: "2026-12-22"
summary: "In GLM-5.3 HiSparse external-cache recovery, 256 MiB batches cut the longest single GET from 40.30 s to 1.39 s while the full read stayed near 40 s. Three experiments from #23442 separate lease headroom, transfer time, and request completion."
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
permalink: /en/2026/11/28/950dt-kv-read-lease/
translated_on: "2026-12-22"
source_sha256: "8e064e93cef576baf4e1ac5bb356857d4d6893a6e4eb5076bb27d91d58bebcab"
---

An external KV hit is only half the job—the engine still has to pull the data back. A set of vLLM Ascend runs on 950DT tripped right there: when GLM-5.3 reused a historical prefix close to one million tokens, a single device-side batch read ran past MemCache’s 10-second read lease and the request returned HTTP 500. [#23442](https://github.com/vllm-project/vllm-ascend/pull/23442), merged on November 27, splits that read across multiple calls, which cuts the longest single operation. Raising the lease to 60 seconds in an SDK comparison makes the trade-off obvious: batched or not, the full round still takes roughly 40 seconds.

## 1. The read lease broke, not hit detection

The runs use HiSparse on a single eight-card 950DT host with TP8 and colocated prefill and decode (background in [#21924](https://github.com/vllm-project/vllm-ascend/pull/21924)). External-pool recovery for GLM-5.3 carries two streams: C8 Indexer data headed to device and Source data headed to host. Because their destinations differ, their numbers belong in separate tables; either table captures only one slice of recovery.

MemCache enforces a read lease on both kinds of batch GET. Host GETs already respected a 256 MiB byte budget per batch, while device GETs skipped that rule. Near one million tokens, a single rank packed 8,183 device keys into one GET, hit lease expiration, and failed with SDK error `-3106`. Watching prefix hit rate alone paints that request as a healthy cache hit even though it died halfway through recovery.

The [merged commit](https://github.com/vllm-project/vllm-ascend/commit/84894c1de06566d3571b0ada71f6760f0fa33cdd) applies the same 256 MiB budget to this registered HiSparse read path while preserving per-batch SDK status. It groups whole keys, so a single over-budget key goes out intact. In practice, 256 MiB governs routine batching and leaves oversized individual keys untouched in size and latency. Production monitoring should track the largest single key right alongside the batch cap.

## 2. Three experiments, one question each

| Experiment | Conditions | What it answers |
| --- | --- | --- |
| 10-second lease SDK diagnosis | 8 ranks; single batch vs. split batches | Single-batch reads failed on all 8 ranks and split reads passed, confirming the read-lease timeout |
| 60-second lease SDK comparison | 8,183 synthetic keys/rank; 3 rounds per scheme in alternating order | Lets the original single batch finish so longest single GET and full-round wall time can be compared |
| Model-level external prefix replay | W4A4C8 MXFP4, MTP3, Decode Graph; test tree also carried a separate Resident DMA change | Verifies external-prefix recovery and request completion on that checkout; client TTFT and concurrency curves remain to be measured |

In the authors’ [60-second lease comparison](https://github.com/vllm-project/vllm-ascend/pull/23442), device and host ran as two separate tests: each device rank read 10.04 GiB of logical data, and each host rank read 50.55 GiB. Full-round wall time runs from the first rank issuing its first GET until the last rank finishes its final GET.

| Destination | Batching policy | Calls per rank | Median full round | Longest GET |
| --- | ---: | ---: | ---: | ---: |
| Device | Single batch | 1 | 40.18 s | 40.30 s |
| Device | 256 MiB | 41 | 40.28 s | 1.39 s |
| Device | 512 MiB | 21 | 39.59 s | 2.51 s |
| Device | 1 GiB | 11 | 39.65 s | 4.74 s |
| Host | Single batch | 1 | 41.49 s | 41.84 s |
| Host | 256 MiB | 205 | 41.56 s | 0.52 s |

Splitting device reads into 256 MiB batches cut the longest single GET by roughly 29x (40.30 seconds down to 1.39 seconds), while the full-round median ticked up 0.10 seconds (40.28 seconds vs. 40.18 seconds). Widening the budget to 512 MiB versus 256 MiB shaved only 0.69 seconds off the full round while adding 1.12 seconds to the longest call. In these controlled rounds with no competing traffic, what 256 MiB actually buys is lease headroom. The 1.39-second figure is just the sample maximum, so production P99 still needs concurrent load testing. Host and device wall times came from separate runs; rolling them into total recovery time requires accounting for their dependencies and overlap.

Model-level replay checked three input lengths—16,384, 131,072, and 1,047,552 tokens—all with zero local prefix hits. The largest request pulled 1,047,424 tokens from external storage, computed a 128-token tail locally, and generated 1,024 tokens. One code detail matters here: the authors’ model test tree also included the [Resident DMA change from #23336](https://github.com/vllm-project/vllm-ascend/pull/23336) (closed without merging), whereas the [HiSparse backend at the #23442 commit](https://github.com/vllm-project/vllm-ascend/blob/84894c1de06566d3571b0ada71f6760f0fa33cdd/vllm_ascend/hisparse/backend.py#L198) already has a separate explicit H2D recovery path. Judge mainline H2D support from the backend code itself; this million-token replay specifically exercised the combined checkout carrying #23336, so release images need their own run against the exact code shipped.

## 3. Model recovery with three stopwatches

The first stopwatch tracks the per-call lease. Call `t_call` the exposed duration of a single batch; what matters in production is whether the slowest call across every rank and batch beats the lease. Taking the mean `total call time / call count` smooths away hot ranks, congestion, and oversized keys. Against a 10-second lease, the controlled sample topped out at 1.39 seconds. On real traffic, I recommend logging call tail latency, timeout rate, and retry volume broken down by size bucket.

The second stopwatch tracks the critical path of full-prefix recovery. Account separately for device Indexer, host Source, subsequent copies, and waits, then compute the critical path from actual dependencies. For a single serial read stream, `data volume / effective bandwidth + batch count × fixed overhead` gives a rough baseline, provided bandwidth comes from measurements at matching concurrency and on the same path. Byte counts in the SDK comparison measure logical read payloads, which sit at a different layer from exclusive link traffic or network port bandwidth. Whenever a request waits for all ranks to finish, the slowest rank sets the clock.

The third stopwatch tracks time to first token (TTFT). Clients experience the critical path formed by queueing, lookup and recovery, uncached tail prefill, and first-token generation plus transmission. Even when every GET clears the lease comfortably, full recovery can still lose to local recomputation; if recovery overlaps with compute, compare the exposed time on each side. The #23442 tests settle the first stopwatch and leave SDK samples for the second, while the third waits on end-to-end TTFT numbers.

## 4. What to test next

| Question to verify | Minimum comparison |
| --- | --- |
| Does the same batch budget hold under concurrency? | Fix image and model, sweep concurrency and length; track host/device P99, largest single key, `-3106` errors, retries, and completion rate separately |
| Does an external hit actually save time? | Replay the same request sequence under cold prefill, forced external recovery, and local hot hit; record client TTFT, recovery wall time, queueing, and locally recomputed tokens on one clock |
| Can requests finish correctly after a failure? | Clear local cache while keeping the external pool and log per-rank status; verify token/logprob parity against a reference run after failure, retry, or fallback |
| Which link deserves an upgrade first? | Align host Source/H2D and device Indexer timelines, measure how much each hides behind overlap, and pinpoint which one drives client tail latency |

If I could add just one metric next to hit rate, it would be **the rate of requests that hit externally and finish correctly within the first-token SLO**. Log full recomputation successes, external recovery successes, and fallbacks after failed external recovery in separate buckets—otherwise you cannot tell whether to tighten per-call tails, add aggregate read bandwidth, or skip recovery and recompute selected requests locally.

Further reading: [Correctness checks after an Ascend KV hit](/LLMNews/en/2026/11/26/ascend-kv-hit-correctness-gates/) · [GPU-attached SSDs: LLM scenarios and sizing](/LLMNews/en/2026/11/24/gpu-ssd-llm-storage-sizing/).
