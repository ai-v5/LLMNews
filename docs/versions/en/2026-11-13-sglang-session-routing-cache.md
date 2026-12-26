---
title: "Why can a session miss the cache on the same engine? SGLang’s proposal for sticky DP routing"
date: 2026-11-13T05:33:00+08:00
summary: "An unmerged scheduling patch reveals where locality really ends in multi-turn inference. A single engine may contain several cache domains, and a higher hit rate alone cannot predict user latency."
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
permalink: /en/2026/11/13/sglang-session-routing-cache/v1/
translated_on: "2026-12-03"
source_sha256: f1a1c233102c402c0fcc02b847e662fdaaff07cf52ca19a798d28f3477d35cf4
layout: post
lang: en
version_of: /en/2026/11/13/sglang-session-routing-cache/
alternate: /2026/11/13/sglang-session-routing-cache/v1/
---

## Routing must follow the cache boundary

A new turn can recompute conversation history already processed in the last turn even when the KV cache has enough capacity. **The request may have landed in a different cache domain inside the same engine.**

SGLang [PR #50180](https://github.com/sgl-project/sglang/pull/50180), made public on November 12, proposes keeping each session key on the same rank inside the DP controller. It is a proposal, still unreleased. It changes neither the model, the attention algorithm nor inter-device communication. Its significance is that the scheduler can make decisions for a session that will keep generating requests, beyond handling each request individually.

**Sources and status.** Our selection window was 21:33 November 11 through 21:33 November 12, 2026 UTC. The PR was opened at 20:33:15 UTC on November 12 and its metadata was last updated at 21:07:30. We examined head `419c827ef355eee022f34b843ded0e498d096e1c`. At the prepublication check it was still open and unmerged. We did not repeat the hardware experiment.

## 1. Where locality breaks between two routing layers

Consider this deployment:

```text
Multi-turn session
   ↓ Ingress pins the session to engine A
Engine A's DP controller
   ├─ DP rank 0: independent cache domain
   ├─ DP rank 1: independent cache domain
   └─ Other ranks
```

Ingress knows the engine, while reusable history resides on a particular rank. If the engine rotates ranks on every request, affinity ends before the request reaches the cache. Each layer makes a reasonable choice in isolation, but their decisions work against each other.

Here rank refers to the logical domain of DP scheduling and caching. A rank need not correspond to a dedicated GPU. TP, DP attention and other settings together determine the execution topology. **For performance modeling, map cache residency and request dispatch before counting cards.**

## 2. What the patch actually implements

The proposed switch is `--load-balance-method follow_routing_key`. The OpenAI interface receives the key through the `X-SMG-Routing-Key` header, while `/generate` takes `routing_key` in the request body.

The pinned [controller code](https://github.com/sgl-project/sglang/blob/419c827ef355eee022f34b843ded0e498d096e1c/python/sglang/srt/managers/data_parallel_controller.py#L915-L930) applies these rules in order:

1. Honor an explicitly specified external DP rank first.
2. If the routing key maps to an active rank, keep sending requests there and update the request budget.
3. For a new key or an inactive former rank, choose again by request-count load.
4. Route keyless requests by request count without establishing a mapping.

The map holds 65,536 entries, stores hashes of the keys and refreshes the order of recent use on a hit. It neither transports KV nor indexes caches globally across ranks. Eviction or rank failure can cost cache locality on reassignment, but a request can still find an execution path.

One important detail is that **current load does not override an existing session's affinity**. The [test](https://github.com/sgl-project/sglang/blob/419c827ef355eee022f34b843ded0e498d096e1c/test/registered/unit/managers/test_data_parallel_controller.py) explicitly keeps a session on its existing rank even when that rank is the busiest. This is an understandable priority rule. It makes no claim to jointly optimize cache locality and load.

## 3. What the author's experiment shows

The [PR experiment](https://github.com/sgl-project/sglang/pull/50180) used four H200s, Qwen3.6-35B-A3B-FP8, TP4/DP4 and DP attention. There were 64 concurrent sessions of eight turns each. They shared a 300-word system prompt. Each turn added 220 words, then used greedy decoding to generate 64 tokens and appended the response to the history. The figures are the author's measurements:

| Policy | Cached fraction of prompt tokens, turns 2–8 | Whole-run time |
|---|---:|---:|
| Round robin | 54.1% | 43.8 seconds |
| Request count | 52.4% | 51.9 seconds |
| Session-key affinity | 83.6% | 34.5 seconds |

Against round robin, elapsed time fell by about 21.2%, equivalent to a run-rate ratio of about 1.27×. These numbers describe neither a 21.2% reduction in every request's latency nor a 27% increase in GPU compute capacity. Without repeated-run distributions, tail latencies and different mixes of session lengths, there is no basis for claiming a universal benefit.

## 4. Why more hits do not guarantee faster responses

The following is our analytical model. The PR does not supply this formula. Compare two paths for the same request:

- Stay on the original rank: queue time plus remaining work after reuse of the prefix.
- Move to a less busy rank: shorter queue time plus recomputation on a cache miss.

The decision can be expressed as:

```text
Staying on the original rank pays off ⇔ recomputation time saved > additional queue time
```

If the system can move KV across domains, add transfer, format conversion and synchronization costs to the right-hand side or to the alternative path. This proposal performs no such transfers. Potential gains from a fast interconnect do not count as realized gains.

This also explains why fewest requests may perform poorly. One cache miss on a long history can cost far more than several short requests. Request count is a proxy for cost. Even token count is imperfect because cached prefix tokens and new tokens have different costs.

Session affinity can fail too. A few long sessions can generate sustained load, other jobs can evict a rank's cache, or a session can return after a long pause. The mapping can survive after the cache has gone. **The router's memory of a session and the cache's retention of the history are independent states.**

## 5. Engineering follow-up goes beyond changing a default

For multi-turn agents and long-context services, exercise the following matrix rather than relying solely on uniform-length chat loops:

| Dimension | Signal to observe |
|---|---|
| Mixed short and long sessions, hot sessions | Queue imbalance between ranks, p95/p99 time to first token |
| Varying KV capacity and eviction pressure | Fraction of mapping hits that miss the prefix cache |
| Session pauses, rank failures and restarts | Recovery cost after reassignment and bursts of recomputation |
| Continuous batching and mixed output lengths | Whether total throughput and per-session response time both improve |
| A DP-aware gateway | Agreement between routing layers and expected behavior of explicit rank overrides |

A more advanced architecture could treat affinity as a preference, moving only when the original rank's excess wait exceeds the estimated recompute cost. This is a direction we propose, **beyond the current patch**. It needs reliable cache residency signals, queue estimates and a stable cost model. That complexity entails maintenance and correctness costs of its own.

## 6. What the red CI status means

A red mark in a PR description alone cannot establish that a code test failed. On the current head, the [Base](https://github.com/sgl-project/sglang/actions/runs/43306943535), [Extra](https://github.com/sgl-project/sglang/actions/runs/43306943135) and [AMD](https://github.com/sgl-project/sglang/actions/runs/43306943230) workflows failed at the `Require run-ci label (optional)` gate. Most subsequent tests were skipped, and the aggregate job failed as a consequence.

Public CI therefore **does not establish a complete pass**. Nor does it show a GPU test finding a defect in the scheduling logic. Record the author's reported local unit-test pass separately from the public tests that never ran. The performance table is also not explicitly tied to the precise head after the last force-push. We treat it as the author's experiment on the proposal, without independent performance certification of the final commit.

## Final judgment

The most important lesson from this small patch is a deployment question: **Do my ingress routing, internal scheduling and KV cache all use the same locality boundary?**

This question applies to GPU and NPU inference alike. The public experiment used only H200s and supplies no evidence of an Ascend implementation or benefit. Identifying where state resides before choosing how to schedule it often gets closer to the bottleneck than starting with inter-device bandwidth or adding another cache layer.
