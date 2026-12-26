---
title: "The router found nearly 10,000 tokens. Why could it restore only 4,096?"
date: 2026-12-12T05:30:00+08:00
summary: "An SGLang B200 test shows what a hybrid cache needs to resume: history pages, windows, and recurrent state must agree on the same boundary."
section: explainer
label: "Inference systems"
tags: [SGLang, KV cache, Inference, Hybrid attention]
demo: false
permalink: /en/2026/12/12/sglang-hybrid-kv-resume-boundaries/
translated_on: '2026-12-26'
source_sha256: 03ae313322eefd6dcaa4e1c04919c9d2f08ad9b5ed3b0c8ea5dfb0124ed6b133
sources:
  - title: "SGLang #57141: confirming peer hybrid state and falling back"
    url: "https://github.com/sgl-project/sglang/pull/57141"
  - title: "SGLang #56835: merged peer trailing-state support"
    url: "https://github.com/sgl-project/sglang/pull/56835"
  - title: "SGLang #57150: rebootstrap draft for retracted sparse KV"
    url: "https://github.com/sgl-project/sglang/pull/57150"
editorial_version: v2
last_modified_at: '2026-12-26'
---


The router found hints for 78 cache pages. At 128 tokens per page, that is 9,984 tokens. One version reused none of them; a second reused **4,096 tokens**. The router recognized the history, but it did not know whether the peer held **the state needed to resume there**. This is a public B200 test reported by an SGLang contributor, not an independent replication.

![Data flow from a router hint through trailing-state confirmation to a recoverable boundary]({{ '/assets/en/diagrams/sglang-hybrid-kv-resume-boundaries.svg' | relative_url }})

## 1. One prefix, up to three ledgers

**Full attention needs history.** The required earlier K/V must be readable contiguously; later pages cannot fill an earlier hole. **Sliding-window attention (SWA) needs the most recent window ending at the resume position.** It does not need the entire history of the window pool, but missing window data can make that boundary unusable. **Mamba-like recurrence needs a state checkpoint at the resume position.** That evolving state cannot be replaced by an arbitrary earlier K/V page. Each model needs only its actual pools. The B200 example below illustrates SWA; an earlier Mamba boundary is covered by a separate functional test in the PR.

Taking the minimum of each pool's longest usable point is insufficient. If pool A permits boundaries at pages {32, 70} and pool B at {32, 60}, the minimum of the two maxima is 60, but the latest common boundary is 32. The draft distinguishes contiguous history from trailing windows, intersects recoverable boundaries, and aligns the result across participating ranks. A **hint that can be tried**, **bytes confirmed in local DRAM**, and **state actually consumed by the device** remain different events.

## 2. The change starts at the existence check

[SGLang #56835](https://github.com/sgl-project/sglang/pull/56835), merged December 10, let KVCR replicas restore trailing state from a peer rather than only counting state in local DRAM. But if a hint covered history pages without the required state at its endpoint, the entire hybrid prefetch could still be discarded. [Draft #57141](https://github.com/sgl-project/sglang/pull/57141), opened December 11, moves part of the check into `batch_exists_v2` (implementation reviewed at `ab7d5ce`):

1. **Check the slice most likely to help first.** From the end of the optimistic longest prefix, pull the required window into local DRAM and record what actually arrived. The full-history payload is not fetched in this check.
2. **Look earlier if the tail is missing and the peer is responding.** The probe is limited by the storage batch and local pool budget; a stalled first pull does not incur a second wait window.
3. **Resume at a common boundary.** Restore the shorter jointly usable prefix and recompute the suffix, or treat it as a miss if no joint boundary exists.

Not all paths get the new verification. A window larger than the budget still uses the optimistic behavior, and the re-query that leases a shorter agreed prefix does not probe again. Probe claims get released, so pages can still be evicted later. Actual reads and device consumption matter.

## 3. Same change: 19 ms faster in one case, 23 ms slower in the other

The author ran Muse-Spark NVFP4 on two B200 TP4 replicas with 128 tokens per page, Dynamo routing, and KVCR, swapping the storage implementation in the same image. Each case ran three times. The table shows median peer time to first token (TTFT), with the range in parentheses. In the full-hit case, the first run was also the first request after startup.

| Case | Stock: reused tokens / TTFT | Draft: reused tokens / TTFT |
| --- | ---: | ---: |
| Peer has complete state at 16,384 | 16,384 / 124 ms (122–137) | 16,384 / 147 ms (142–193) |
| Hint covers 78 pages; trailing state is absent there | 0 / 322 ms (319–342) | 4,096 / 303 ms (299–324) |

In the second row, the writer left SWA windows at pages 32 and 128. The new request shares 10,096 tokens and adds a different 3,000-token suffix. **Page 128 is beyond the actual shared prefix. Page 32 is the usable fallback.** The author reports that fallback outputs matched the writer's outputs on the same input in all three runs. That is not comprehensive numerical parity with a cold run. The full hit incurs an extra confirmation read, and no bystander p99 is reported. The earlier merged PR observed more first-visit peer restores in two different AgentX replays, but its p90 TTFT confidence intervals included zero; those replays do not validate tail latency for the new draft.

For a budget illustration only, suppose this service had just those two request types, each paying the same 23 ms full-hit penalty or saving 19 ms on recovery. Missing-tail cases would have to exceed **23/(23+19) ≈ 55%** for the toy average to improve. **Medians from three trials are not production means or rollout thresholds.** The arithmetic shows why the request mix matters and why the best recovered hit is not enough.

## 4. Measure the token where the device actually resumes

Fix the model, precision, requests, and routing, and replay at least five cases:

- local full hit;
- peer full hit;
- peer can only fall back to an earlier state;
- no common state;
- a timeout or eviction during probing.

For each run, trace the chain: **hinted length → verified boundary → bytes actually restored → prefix length consumed by the device → suffix recomputed**. Record head K/V, window or recurrent state, metadata, and re-reads separately. Measure p99 inter-token latency for a separate batch of requests at the same time. Use a cold run as the correctness baseline, and keep token-by-token comparison under deterministic settings separate from distribution or task evaluation under random sampling.

A Decode request already running when it is retracted under pressure is a different case. [Draft #57150](https://github.com/sgl-project/sglang/pull/57150) addresses one disaggregated sparse-KV path on Ascend: main KV lives in a P/D host pool rather than the device MLA buffers expected by the CPU snapshot path. The draft frees the pages and has the original Prefill worker rebuild them. The author reports an isolated CPU test, not an end-to-end concurrent device test. **Rebuilding resumes service without counting as a cache hit.** Keep it separate from the B200 peer-prefetch experiments.

Related: [Three correctness checks after a KV cache hit]({{ '/en/2026/11/26/ascend-kv-hit-correctness-gates/' | relative_url }}). This article focuses on choosing a boundary before restore; the earlier article checks what happens after restore.

Public source cutoff: December 12, 2026, 05:30 Beijing time. Draft status and measurements refer to the public revisions cited above; results were not independently reproduced.
