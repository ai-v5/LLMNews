---
title: "SGLang 1.0: Is inference stuck in a queue, tokenization, or memory?"
date: 2026-12-06T05:34:00+08:00
summary: "Three independent changes protect prefixes under load, shorten time to first token, and let otherwise oversized experts stream from SSD."
section: explainer
label: "Inference Systems"
tags: ["SGLang","Serving","KV Cache","MoE"]
demo: false
permalink: /en/2026/12/06/sglang-1-0-inference-bottlenecks/v1/
translated_on: "2026-12-06"
source_sha256: fbd2fed98d34fd85ec17c2b68ae1ec815b2aec8514a9a3c00606d90b2f801ca5
sources:
  - title: "SGLang v1.0.0 release notes"
    url: "https://github.com/sgl-project/sglang/releases/tag/v1.0.0"
  - title: "P/D waiting-prefix refresh PR #46812"
    url: "https://github.com/sgl-project/sglang/pull/46812"
  - title: "Segmented fast tokenization PR #48928"
    url: "https://github.com/sgl-project/sglang/pull/48928"
  - title: "Disk expert tier PR #49195"
    url: "https://github.com/sgl-project/sglang/pull/49195"
  - title: "Expert-cache files PR #48642"
    url: "https://github.com/sgl-project/sglang/pull/48642"
layout: post
lang: en
version_of: /en/2026/12/06/sglang-1-0-inference-bottlenecks/
alternate: /2026/12/06/sglang-1-0-inference-bottlenecks/v1/
---

SGLang 1.0 highlights three bottlenecks that do not show up in GPU kernel timings: a queued request loses its cached prefix, tokenization takes too long before GPU work begins, or the model's experts cannot fit in memory at all. **These changes improve congestion recovery, time to first token, and deployment capacity, respectively. The 59%, 49%, and 14 tok/s figures do not come from one benchmark.**

Reporting cutoff: December 6, 05:34 Beijing time. [The 1.0.0 release](https://github.com/sgl-project/sglang/releases/tag/v1.0.0) went public on December 5 at 06:25 Beijing time. The underlying changes merged before that release. The results below are from the maintainers and PR authors; we did not rerun them.

![Three SGLang paths: refreshing queued prefixes, segmented CPU tokenization, and restoring SSD-backed expert weights]({{ '/assets/en/sglang-1-0-inference-bottlenecks.svg' | relative_url }})

## 1. P/D disaggregation: why can a busy decode pool slow prefill down?

In this implementation, requests on prefill workers first wait for decode to reserve the resources that will receive their KV. Only then do they reach subsequent prefill scheduling. The normal waiting queue refreshed the LRU timestamps of existing prefixes, but the bootstrap queue did not. This created a feedback loop under load: **full decode pool → longer bootstrap waits → same-session prefixes evicted from the GPU → more restores from external cache → slower prefill supply.** Routing a request back to its prior worker does not guarantee the prefix is still resident. The fix touches device-cache entries for the additional queue during the existing scheduling refresh. It changes eviction order without allocating cache or reading external storage in the refresh itself. [PR #46812](https://github.com/sgl-project/sglang/pull/46812)

| Measurement | Original path | With refresh |
|---|---:|---:|
| Bootstrap entries per prefill rank, P50 / P90 | 320 / 402 | 178 / 254 |
| Prompt tokens served by device radix cache | 20.5% | 73% |
| Prompt tokens served by Mooncake L3 | 74% | 22% |
| Time to first token, P50 / P90 | 60 / 147 s | 31.5 / 59.8 s |
| Throughput relative to that baseline | 1.00× | 1.59× |

Scope: GB300, FP4 DeepSeek-V4.1-Flash, nine DEP2 prefill workers and one DEP16 decode worker, 7,480 sessions, a 20-minute replay, Mooncake L3, simulated speculative acceptance length of 3.51, and relaxed frontend admission limits. The healthy control instead had ten DEP2 prefill workers, 6,400 sessions, and default admission. Its queue P90 was just four; throughput changed by −2.5% and P90 interactivity by +1.8%, which the author regarded as essentially flat. These configurations do not identify an exact session threshold. The issue is whether queue dwell time outlasts prefix residency when the live working set approaches cache capacity. Even after the fix, the congested test's P90 time to first token remained close to a minute, not proof of a production SLO.

## 2. Segmented tokenization: a faster first token, not faster generation

DeepSeek's model-specific prompt encoder previously bypassed the fast tokenizer option. The segmented path splits on special-token boundaries, encodes text spans on the fast path, and joins the same token IDs. If recombination changes the token sequence, both the model input and cache keys can change; the author reports parity checks passed on identical inputs. [PR #48928](https://github.com/sgl-project/sglang/pull/48928)

| Concurrency | Original mean TTFT | Segmented mean TTFT |
|---:|---:|---:|
| 4 | 250.88 ms | 132.11 ms |
| 8 | 226.85 ms | 116.47 ms |
| 16 | 267.77 ms | 146.39 ms |
| 32 | 301.83 ms | 156.75 ms |
| 64 | 369.51 ms | 236.06 ms |

The test used four B300s, TP4, and AgentX, one 15-minute run per level after warmup, with simulated acceptance length fixed at 3.51. Mean TTFT fell by 36.11%–48.66%, while output throughput stayed within ±1% of baseline. At concurrency eight, the 110.38 ms saved is the difference across the entire path to the first token, not a directly measured CPU-tokenization duration. The more prefill work a hot prefix saves, the more visible tokenization, queueing and data movement become. Instrument request entry, tokenization completion, scheduler admission, GPU prefill, and first-token delivery separately.

## 3. Paged Experts: the SSD adds weight capacity, not KV capacity

The previous design kept experts in pinned host memory and copied them as needed into a limited number of GPU expert slots. The new path creates disk files for each layer's experts while keeping only a subset in pinned host rows. MoE routing determines which experts the layer needs. A host hit goes straight to a GPU slot; a disk-only expert is first read to a pinned row and then copied to a slot. In captured decode, the host read thread can run alongside host-hit copies, but the layer still waits for missing experts. The files already hold immutable weights, so eviction does not require write-back. This is neither GDS directly into HBM nor SSD offload for prefix KV. [Disk expert tier #49195](https://github.com/sgl-project/sglang/pull/49195) · [Cache files #48642](https://github.com/sgl-project/sglang/pull/48642)

| DeepSeek-V4-Flash-0731, author's configuration | Result |
|---|---|
| Checkpoint / expert files | 167 GB / 137.1 GiB, different objects and units |
| Device / host | RTX 5070 Ti 16 GB / 62 GB RAM |
| Experts kept in host memory per layer | 71 / 256, not the measured hit rate |
| Decode / TTFT on a natural prompt of about 1.5K tokens | 13.8–14.1 tok/s / 8.5 s |
| First load_model including file creation / subsequent load | 288.9 s / 81–82 s |

This host previously could not fit the experts required by that path, so there was no working tok/s baseline. Device hits do not use the SSD either. To size the path, start with **distinct disk-only experts per layer per step × bytes per expert**, then measure SSD queueing, page-cache behavior, host-to-GPU bandwidth, and the wait exposed to the layer. Sequential drive bandwidth alone does not predict decode speed. A larger batch may route to a more diverse set of experts and require more distinct reads.

## 4. Validate the upgrade without changing the release, frontend, and tuning together

The [release migration notes](https://github.com/sgl-project/sglang/releases/tag/v1.0.0#upgrading-from-05) describe the replacement of the old gateway with sgl-router, the experimental Rust HTTP frontend remaining off by default, removal of some old options, and separate permissions for administrative interfaces. My recommendation is to keep the model, KV type, routing policy, and replay traffic fixed, validate the version with the existing frontend, then test the router or experimental frontend independently. Include at least three tests:

1. **Bursty, high-reuse traffic:** sweep the P/D ratio and admission, capturing queueing on both sides, device/L3 hits, restore bytes, and P90/P99 TTFT. Distinguish congestion recovery from a healthy-load gain.
2. **Hot and cold long prefixes:** check token ID parity; record CPU ingress and GPU time separately. Hold output interactivity to a target so that improving first-token latency does not slow subsequent tokens.
3. **A model that does not fit on one device:** test cold start, warm start, and sustained decode, logging per-step disk misses, read latency, and timeouts. Compare qualified throughput under the same SLO to quantify capacity gains.

**Bottom line:** 1.0 does not make every workload faster. It exposes three independently measurable levers. Locate the time or capacity constraint before changing the scheduler, CPU preprocessing, or storage tier.
