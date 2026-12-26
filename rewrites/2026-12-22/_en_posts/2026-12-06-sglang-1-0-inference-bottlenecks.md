---
title: "SGLang 1.0: Is inference stuck in a queue, tokenization, or memory?"
date: 2026-12-06T05:34:00+08:00
summary: "Three independent changes target scheduling, CPU preprocessing, and storage: keeping prefixes alive in queues, cutting TTFT with fast tokenization, and running oversized models from SSD."
last_modified_at: "2026-12-22"
section: explainer
label: "Inference Systems"
tags: ["SGLang","Serving","KV Cache","MoE"]
demo: false
permalink: /en/2026/12/06/sglang-1-0-inference-bottlenecks/
translated_on: "2026-12-22"
source_sha256: "4431de6f8bc535b6c16105ddc30d5639042e3e4e73dbafe452d3b10a40237261"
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
---

The most useful changes in SGLang 1.0 sit outside GPU kernel timings: queued requests losing their cached prefixes, CPU tokenization slowing down the path into the GPU, and MoE experts that cannot fit in memory at all. Each fix targets a separate axis—congestion recovery, time to first token, and deployment capacity. The 59% throughput recovery, 49% TTFT drop, and 14 tok/s decode below come from three separate experiments.

The [1.0.0 release](https://github.com/sgl-project/sglang/releases/tag/v1.0.0) went public on December 5 at 06:25 Beijing time. All three changes merged beforehand, and the numbers below come from the release notes and linked PRs.

![Three SGLang paths: refreshing queued prefixes, segmented CPU tokenization, and restoring SSD-backed expert weights]({{ '/assets/en/sglang-1-0-inference-bottlenecks.svg' | relative_url }})

## 1. P/D disaggregation: why does a busy decode pool slow prefill down?

In this implementation, requests arriving at a prefill worker first wait for decode to reserve resources to receive their KV before moving into subsequent prefill scheduling. The normal waiting queue refreshed LRU timestamps for existing prefixes, while the bootstrap queue missed that step. Under high concurrency, a feedback loop closed: full decode pool → longer waits in the bootstrap queue → same-session prefixes evicted from the GPU → more KV pulled back from external cache → even slower prefill supply. Even when routing sent a request back to its original worker, the prefix could already be gone.

[PR #46812](https://github.com/sgl-project/sglang/pull/46812) keeps the fix minimal: during the existing scheduling refresh, it also touches device-cache entries referenced by the bootstrap queue. That changes eviction order only, with zero extra cache allocation and no external-tier reads in the refresh step itself.

| Measurement | Original path | With refresh |
|---|---:|---:|
| Bootstrap entries per prefill rank, P50 / P90 | 320 / 402 | 178 / 254 |
| Prompt tokens served by device radix cache | 20.5% | 73% |
| Prompt tokens served by Mooncake L3 | 74% | 22% |
| Time to first token, P50 / P90 | 60 / 147 s | 31.5 / 59.8 s |
| Throughput relative to that baseline | 1.00× | 1.59× |

The shift is stark: device radix cache hits rebounded from 20.5% to 73%, prompt tokens served from Mooncake L3 dropped from 74% to 22%, bootstrap queue P90 fell from 402 to 254, P90 TTFT dropped from 147 s to 59.8 s, and throughput climbed to 1.59× the baseline.

This congested test ran on GB300s with FP4 DeepSeek-V4.1-Flash, nine DEP2 prefill workers plus one DEP16 decode worker, 7,480 sessions over a 20-minute replay, Mooncake L3, a simulated speculative acceptance length of 3.51, and relaxed frontend admission limits. The healthy control switched to ten DEP2 prefill workers, 6,400 sessions, and default admission: queue P90 was just 4, throughput shifted by −2.5%, and P90 interactivity moved by +1.8%, which the author treated as flat.

Whether this patch moves your numbers comes down to one thing: when the live prefix working set approaches cache capacity, does queue dwell time outlast prefix residency? With single-digit queues, the effect barely registers; once an overload spiral starts, it recovers most of the lost throughput. Pinpointing the session count where that spiral kicks in requires sweeping your own topology, since the two runs changed worker counts and admission policies together. Even after recovery, P90 TTFT in the congested test stayed close to a minute—this stops an overload collapse, while meeting production SLOs still takes capacity planning and admission control.

## 2. Segmented tokenization: faster first token, same decode speed

DeepSeek's model-specific prompt encoder previously bypassed the fast tokenizer option. [PR #48928](https://github.com/sgl-project/sglang/pull/48928) splits prompts on special-token boundaries, runs the fast tokenizer on the text spans, and stitches them back into the same token ID sequence. The main risk is altered tokenization at the seams: a single changed ID shifts both model inputs and prefix cache keys. The author reports token ID parity checks passed on identical inputs.

| Concurrency | Original mean TTFT | Segmented mean TTFT |
|---:|---:|---:|
| 4 | 250.88 ms | 132.11 ms |
| 8 | 226.85 ms | 116.47 ms |
| 16 | 267.77 ms | 146.39 ms |
| 32 | 301.83 ms | 156.75 ms |
| 64 | 369.51 ms | 236.06 ms |

The benchmark ran on 4×B300s, TP4, and AgentX, one 15-minute pass per concurrency level after warmup, with simulated speculative acceptance length fixed at 3.51. Mean TTFT dropped by 36.11%–48.66% while output throughput stayed within ±1% of baseline—it trims time before the GPU starts, leaving generation speed unchanged.

At concurrency 8, the 110.38 ms saved is the end-to-end difference across the entire path to the first token, rather than an isolated CPU tokenization time. The hotter your prefix cache, the less prefill the GPU executes, so tokenization, queueing, and data movement claim a larger share of TTFT. In production, instrument five stages separately—request ingress, tokenization finish, scheduler enqueue, GPU prefill, and first-token response—so you can see right away whether the stall lives on the CPU or the GPU.

## 3. Paged Experts: SSD adds weight capacity, not KV capacity

Previously, experts lived in pinned host memory and were copied on demand into a small pool of GPU slots. The new design creates per-layer expert files on disk and keeps only a subset resident in host memory. After MoE routing picks the experts for a layer, host hits copy straight to GPU slots, while disk-only experts load into pinned host rows first and then copy over. In captured decode, the CPU read thread overlaps with host-hit copies, though the layer still waits for all missing experts before computing. Because the files store immutable weights, evicted entries simply get dropped with no write-back. This is an SSD → pinned host memory → GPU slot weight-paging path, distinct from both GDS straight into HBM and SSD offload for prefix KV. [Disk expert tier #49195](https://github.com/sgl-project/sglang/pull/49195) · [Cache files #48642](https://github.com/sgl-project/sglang/pull/48642)

| DeepSeek-V4-Flash-0731, author's configuration | Result |
|---|---|
| Checkpoint / expert files | 167 GB / 137.1 GiB (different objects and units) |
| Device / host | RTX 5070 Ti 16 GB / 62 GB RAM |
| Experts resident in host memory per layer | 71 / 256 (static share, distinct from request hit rate) |
| Decode / TTFT on a natural prompt of about 1.5K tokens | 13.8–14.1 tok/s / 8.5 s |
| First load_model with file creation / subsequent load | 288.9 s / 81–82 s |

This 62 GB host could not fit the experts required by the old path at all, so there is no prior speed baseline—the change moves the workload from unrunnable to working. Hits in the device cache bypass the SSD completely.

For capacity planning, start with **distinct disk-only experts per layer per step × bytes per expert**, then measure SSD read queueing, page-cache hits, host-to-GPU bandwidth, and the stall time actually exposed to each layer. Rated sequential SSD read bandwidth tells you very little about decode throughput. Larger batches do not automatically help either: requests tend to fan out across a wider mix of experts, increasing the distinct weights that have to move each step.

## 4. How to validate the upgrade: do not swap 1.0, Rust, and tuning at once

Per the [official upgrade notes](https://github.com/sgl-project/sglang/releases/tag/v1.0.0#upgrading-from-05), `sgl-router` replaces the old gateway, the Rust HTTP frontend remains an experimental option turned off by default, some legacy flags are gone, and admin endpoints use separate permissions. I would split the rollout: lock the model, KV dtype, routing policy, and request replay, validate 1.0 itself on the existing frontend first, and test the new router or experimental frontend separately once that passes. Cover at least three benchmark suites:

1. **Bursty, high-reuse traffic:** sweep P/D ratios and admission limits while recording queue depths on both sides, device/L3 hit rates, restored bytes, and P90/P99 TTFT. Separate overload recovery from steady-state speedups.
2. **Hot and cold long prefixes:** verify token ID parity first, split CPU ingress from GPU time, and keep an eye on output rate so a faster first token does not drag down generation afterward.
3. **A single-GPU model that exceeds memory:** run cold starts, warm starts, and sustained decode, logging per-step disk misses, read latency, and timeouts. Compare qualifying output throughput under the same SLO to measure how much usable capacity the SSD tier actually buys.

The real value of SGLang 1.0 is putting three measurable levers outside the GPU right out in the open. Measure where the time or memory actually goes first, then decide whether to touch scheduling, CPU preprocessing, or storage.
