---
title: "Why can a session miss the cache on the same engine? SGLang's sticky DP routing proposal"
date: 2026-11-13T05:33:00+08:00
summary: "An unmerged scheduling patch exposes the locality boundary in multi-turn inference: an engine is not a cache domain, and more hits do not always mean faster responses."
last_modified_at: "2026-12-22"
section: explainer
label: "Inference systems"
tags: ["SGLang", "Inference", "Prefix cache", "Scheduling", "Data parallelism"]
demo: false
sources:
  - title: "SGLang PR #50180"
    url: "https://github.com/sgl-project/sglang/pull/50180"
  - title: "DP controller at the revision analyzed"
    url: "https://github.com/sgl-project/sglang/blob/419c827ef355eee022f34b843ded0e498d096e1c/python/sglang/srt/managers/data_parallel_controller.py"
  - title: "Unit tests at the corresponding revision"
    url: "https://github.com/sgl-project/sglang/blob/419c827ef355eee022f34b843ded0e498d096e1c/test/registered/unit/managers/test_data_parallel_controller.py"
permalink: /en/2026/11/13/sglang-session-routing-cache/
translated_on: "2026-12-22"
source_sha256: "8f22b44d5f4ba2ed40eb0304921739a5a75f3de71d1fb4390d25f054d5d6ceee"
---

## Routing boundaries must match cache boundaries

When a multi-turn conversation keeps recomputing history from the previous turn, KV cache capacity may not be the culprit. The routing may be sending the request to a different cache domain inside the same engine.

SGLang [PR #50180](https://github.com/sgl-project/sglang/pull/50180), opened publicly on November 12, is still an open proposal. It leaves the model, attention algorithm, and inter-device communication untouched, adding only a policy in the DP controller that pins ranks by session key. The diff is small, yet the idea hits home: move the scheduler one step past looking at a single request and start making decisions around a session that will keep sending traffic.

The PR was opened at 20:33:15 UTC on November 12, 2026, inside the selection window from 21:33 UTC on November 11 to 21:33 UTC on November 12. Its metadata was last updated at 21:07:30 UTC, and it remained open at review time. The code analysis below tracks commit `419c827ef355eee022f34b843ded0e498d096e1c`.

## 1. Where locality breaks between two routing layers

Take a common deployment layout:

```text
Multi-turn session
   ↓ Ingress pins the session to engine A
Engine A's DP controller
   ├─ DP rank 0: independent cache domain
   ├─ DP rank 1: independent cache domain
   └─ Other ranks
```

Ingress only knows "engine A," while the reusable history lives on one specific rank. If the engine still rotates across ranks on every request, the stickiness ingress worked to preserve snaps the moment traffic enters the engine. Both layers make reasonable choices on their own, yet together they undo each other.

Here, a rank is the logical domain for DP scheduling and caching; TP, DP attention, and other settings together define the physical execution topology, so a rank may not map one-to-one to a GPU. When modeling performance, I would map cache residency and request dispatch before counting cards.

## 2. What the patch actually changes

The proposed flag is `--load-balance-method follow_routing_key`. OpenAI-compatible endpoints pass the key via the `X-SMG-Routing-Key` header, while `/generate` reads `routing_key` from the request body.

In the [controller code](https://github.com/sgl-project/sglang/blob/419c827ef355eee022f34b843ded0e498d096e1c/python/sglang/srt/managers/data_parallel_controller.py#L915-L930) at that commit, dispatch runs in four steps:

1. If an external DP rank is explicitly set, honor it immediately.
2. If the request carries a routing key whose mapped rank is still active, keep sending it there and update the request budget.
3. If the key is new or the old rank is inactive, pick a rank again by request-count load.
4. Route keyless requests by request count without storing a mapping.

The backing map holds 65,536 entries, stores hashed keys, and refreshes recency on hits. Its sole job is picking where requests land; it moves no KV cache and keeps no global cross-rank cache index. Once an entry is evicted or a rank dies, the request gets reassigned—locality may take a hit, but the execution path stays intact.

One design choice stands out: as long as a session's existing rank is still active, high current load never overrides the mapping. The corresponding [unit test](https://github.com/sgl-project/sglang/blob/419c827ef355eee022f34b843ded0e498d096e1c/test/registered/unit/managers/test_data_parallel_controller.py) explicitly covers keeping a request on its original rank even when that rank is already the busiest. The author picked a clear, predictable priority rule that puts cache affinity ahead of instantaneous load.

## 3. What the author's experiment shows

The [PR experiment](https://github.com/sgl-project/sglang/pull/50180) ran on four H200s with Qwen3.6-35B-A3B-FP8, TP4/DP4, and DP attention. It drove 64 concurrent sessions across eight turns each: a shared 300-word system prompt, 220 new words per turn, and 64 tokens generated with greedy decoding and appended back into the history. Here are the figures reported in the PR:

| Policy | Cached fraction of prompt tokens, turns 2–8 | Whole-run time |
|---|---:|---:|
| Round robin | 54.1% | 43.8 s |
| Request count | 52.4% | 51.9 s |
| Session-key affinity | 83.6% | 34.5 s |

Compared with round robin, total elapsed time dropped by about 21.2%, equivalent to a run-rate speedup of roughly 1.27×. That number measures batch completion time for uniform-length concurrent turns: skipping repeated prefix work on turns 2–8 finishes the batch sooner, while per-request latency drops may vary from 21.2% and raw GPU compute did not rise by 27%. Predicting production gains still needs variance across repeated runs, tail latency, and mixed session lengths.

## 4. Why more hits do not always mean faster responses

In our simplified analytical model, a single request faces two paths:

- Stay on the original rank: queue wait plus remaining compute after reusing the prefix.
- Move to a less busy rank: shorter queue wait plus recomputation from the cache miss.

Whether staying pays off comes down to one inequality:

```text
Staying on the original rank pays off ⇔ recomputation time saved > additional queue time
```

If a system supports moving KV across domains, transfer, format conversion, and synchronization costs belong on the right side or in the alternative path. PR #50180 cuts recomputation purely through routing affinity while leaving KV in place, so cross-card transfer potential over a fast interconnect sits outside what it delivers.

This model also explains why fewest-requests came in last in the table (51.9 s, slower than round robin). One cache-missing request with a long history can cost far more than several short ones. Request count is a rough proxy for cost; even token count distorts reality because cached prefix tokens and new tokens have very different compute costs.

On the flip side, rigid affinity breaks down in its own ways. A few long sessions can saturate one rank, other jobs can evict a rank's cache, a session can wake up after a long idle stretch, or the routing map can retain a binding long after the underlying cache is gone. Whether the router remembers a session and whether the cache still holds its history are two independent states.

## 5. What to test before rollout, and where to go next

For multi-turn agents and long-context services, run the test matrix below instead of sticking to uniform-length chat loops:

| Dimension | Signal to observe |
|---|---|
| Mixed short and long sessions, hot sessions | Queue skew across ranks, p95/p99 time to first token |
| Varying KV capacity and eviction pressure | Fraction of mapping hits that miss the prefix cache |
| Session pauses, rank failures, and restarts | Recovery cost after reassignment and recomputation bursts |
| Continuous batching and mixed output lengths | Whether total throughput and per-session latency improve together |
| Pairing with a DP-aware gateway | Consistency across routing layers and explicit rank override behavior |

Looking deeper at architecture, my suggested next step is turning affinity from a hard constraint into a soft preference: migrate a request only when the extra wait on its home rank outweighs the estimated recompute cost. That goes beyond the current patch. Building it requires reliable cache-residency signals, queue estimates, and a stable cost model—along with the maintenance and correctness overhead those pieces bring.

## 6. Reading the red CI checks

Do not see red Xs on the PR and assume the code is broken. Checking the [Base](https://github.com/sgl-project/sglang/actions/runs/43306943535), [Extra](https://github.com/sgl-project/sglang/actions/runs/43306943135), and [AMD](https://github.com/sgl-project/sglang/actions/runs/43306943230) workflows for the current head shows every failure landing at the `Require run-ci label (optional)` gate. Main test suites were skipped, and the summary job turned red as a result.

So the state is straightforward: the author reports local unit tests passing, while public GPU CI has not run yet. On top of that, the performance table is not tied to the exact head after the final force-push. Tracking this PR cleanly means logging local verification, experiment reports, and public CI separately.

## Final judgment

The real takeaway from this small patch is one question to ask during every deployment review: **Do my ingress routing, internal scheduling, and KV cache line up on the same locality boundary?**

GPU and NPU inference stacks both face that question. The public benchmark ran on H200s, so Ascend compatibility and gains need separate testing. Either way, the debugging order stays the same: find out where state actually lives before deciding how to schedule, which usually gets you closer to the real bottleneck than starting with inter-device bandwidth or adding another cache tier.
