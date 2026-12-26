---
title: "The router matched nearly 10,000 tokens. Why did only 4,096 get restored?"
date: 2026-12-12T05:30:00+08:00
summary: "A B200 comparison from an SGLang contributor shows the resume boundary of a hybrid cache: full-history pages, sliding windows, and recurrent state must line up at the same position before decoding can continue from there."
last_modified_at: "2026-12-22"
section: explainer
label: "Inference systems"
tags: [SGLang, KV cache, Inference, Hybrid attention]
demo: false
permalink: /en/2026/12/12/sglang-hybrid-kv-resume-boundaries/
translated_on: "2026-12-22"
source_sha256: "71d45c7f4e5be7a9fb6eea6aae80f4c6236dab709d1161aa0c87ad920e1d540c"
sources:
  - title: "SGLang #57141: confirming peer hybrid state and falling back"
    url: "https://github.com/sgl-project/sglang/pull/57141"
  - title: "SGLang #56835: merged peer trailing-state support"
    url: "https://github.com/sgl-project/sglang/pull/56835"
  - title: "SGLang #57150: rebootstrap draft for retracted sparse KV"
    url: "https://github.com/sgl-project/sglang/pull/57150"
---

The router found hints for 78 cache pages. At 128 tokens per page, that is 9,984 tokens. The stock version reused none of them. The draft version reused 4,096.

GPU compute was not the problem, and the router did not misidentify the text. It recognized the shared history pages, but it had no way to know whether the peer held the state needed to keep computing from that position. The numbers below come from a public set of B200 experiments by an SGLang contributor.

![Data flow from a router hint through trailing-state confirmation to a recoverable boundary]({{ '/assets/en/diagrams/sglang-hybrid-kv-resume-boundaries.svg' | relative_url }})

## 1. One prefix, up to three ledgers

In a hybrid model, different layers need different things to resume at position j:

- **Full attention needs history.** All the K/V that must be kept before j has to be readable contiguously. A hole in the early pages cannot be filled by pages that come later.
- **Sliding-window attention (SWA) needs the most recent window ending at j.** It does not need the whole window history, but if part of that window is missing, j is not a valid resume point.
- **Mamba-style recurrence needs a state snapshot at j.** What gets stored is the state after recurring up to that point. An arbitrary earlier page cannot stand in for it; it is not a general-purpose K/V block.

A model only has to satisfy the state pools it actually has. The B200 case below uses SWA; the author covers an earlier Mamba boundary with a separate functional test.

That is why taking the minimum of each pool's "longest position found" is wrong. Say pool A can resume at pages {32, 70} and pool B at {32, 60}. The minimum of the two maxima is 60, but the only boundary both actually share is 32. The SGLang draft separates contiguous full history from trailing windows per pool in the storage query layer, computes the common recoverable boundary, and then aligns it across parallel participants.

Three things need to be kept apart here: the router hint saying a fetch is worth trying, the remote pages actually landing in local DRAM, and how much the device ends up consuming.

## 2. The change lands at the "do you have it?" step

[#56835](https://github.com/sgl-project/sglang/pull/56835), merged December 10, lets a KVCR peer restore trailing state from hints instead of only trusting local DRAM. The cost: if a hint covers only history pages and the suggested endpoint lacks trailing state, the entire prefetch can be thrown away.

[Draft #57141](https://github.com/sgl-project/sglang/pull/57141), opened December 11 (I read the `ab7d5ce` implementation), moves the check earlier, into `batch_exists_v2`:

1. **Check the slice most likely to help first.** From the end of the optimistic longest prefix, pull the required window into local DRAM and record what actually arrived. Full-history pages are not moved at this stage.
2. **If the tail is missing but the peer responds normally, look earlier.** Probing backward is bounded by the storage batch size and the local pool size. If the first round stalls, it does not burn a second wait window.
3. **Resume from the common usable position.** If there is a shorter common boundary, fetch the matching data and recompute the suffix. If there is none, treat it as a miss.

The strong check does not cover every path. When the window is too large for the budget, the old optimistic logic still applies. The re-query that negotiates a lease after shortening the prefix does not probe again. Claims held during probing are released, so the data can still be evicted afterward. In practice you still need to verify how much was really read and how much the device consumed.

## 3. Same change: 19 ms faster in one case, 23 ms slower in the other

Setup: two TP4 B200 replicas, Muse-Spark NVFP4, 128 tokens per page, Dynamo routing plus KVCR. Same image; only the storage implementation was swapped. Each case ran 3 times. The table shows median peer time to first token (TTFT), with the range in parentheses. In the full-hit case, the first run was also the first request after startup.

| Case | Stock: reused / TTFT | Draft: reused / TTFT |
| --- | ---: | ---: |
| Peer has complete state at 16,384 | 16,384 / 124 ms (122–137) | 16,384 / 147 ms (142–193) |
| Hint reaches 78 pages, but no trailing state there | 0 / 322 ms (319–342) | 4,096 / 303 ms (299–324) |

Look at the second row. The writer actually left SWA windows at pages 32 and 128. The new request has 10,096 old tokens followed by 3,000 new ones. The page-128 snapshot is past the real shared prefix and cannot be used; the fallback is page 32, or 4,096 tokens.

The author reports that in all three runs, the output after fallback matched the writer replica's output for the same input. That validates this one input end to end; full numerical parity on the cold path needs its own test.

The first row is the price: a full hit pays for an extra confirmation read, and TTFT goes from 124 ms to 147 ms. The author did not report the effect on p99 for concurrent requests. The previously merged PR saw more first-time cross-replica restores in two other AgentX replays, but its p90 TTFT confidence interval includes zero, so it cannot carry a tail-latency claim for the new draft.

For budgeting, a simple model helps. Treat the two median differences as costs: each full cross-replica hit pays 23 ms more, and each request that would otherwise have been recomputed from scratch saves 19 ms once recovered. If a service had only these two request types and every instance showed the same difference, missing-tail cases would need to exceed 23/(23+19) ≈ 55% for average cost to go down. Medians from three runs are not a production mean, and they should not set a feature-flag threshold. What the arithmetic tells you is which request mix to measure, and why the best post-recovery number alone is not enough.

## 4. Acceptance testing has to reach "which token does the device resume from"

Fix the model, precision, requests, and routing, and replay at least five cases:

- local full hit;
- peer full hit;
- peer can only fall back to an earlier state;
- no common state;
- a timeout or eviction during probing.

For each run, trace the chain: **hinted length → verified boundary → bytes actually restored → prefix length consumed by the device → suffix recomputed**. Record head K/V, window or recurrent state, metadata, and re-reads separately. Measure p99 inter-token latency for a separate batch of requests at the same time. Use a cold run as the correctness baseline, and keep token-by-token comparison under deterministic settings separate from distribution or task evaluation under random sampling.

I would put requests that were already running in Decode and then got retracted under cache pressure in a category of their own. The concurrent [#57150 draft](https://github.com/sgl-project/sglang/pull/57150) targets one disaggregated sparse-KV path on Ascend: the main KV sits in a P/D host pool, so it cannot reuse the CPU snapshot path that reads device MLA buffers. The draft frees the pages and has the original Prefill worker rebuild them. The author only ran an isolated CPU test; end-to-end concurrent device runs have not been validated yet. A rebuild restores service; it is not a cache hit. It is a different scenario from the B200 peer prefetch above, and the numbers should not be lumped together.

Further reading: [Three correctness checks after a KV cache hit]({{ '/en/2026/11/26/ascend-kv-hit-correctness-gates/' | relative_url }}). This article covers how to pick a boundary before restoring; that one covers how to verify after restoring.
