---
layout: post
permalink: /en/2026/11/29/ai-daily-kv-lease-eplb-verify/
title: "AI Daily: DeepSeek cache recovery pins fewer pages, and 950DT loads expert layouts from snapshots"
date: 2026-11-29T05:36:00+08:00
last_modified_at: "2026-12-22"
summary: "SGLang tightens Mooncake recovery leases and vLLM Ascend wires static expert placement into weight loading, alongside fresh AMD data on verification latency, determinism, and Gemma attention."
section: daily
label: "AI Daily"
tags: [SGLang, vLLM, DeepSeek, GLM, AMD, Ascend, KV Cache]
demo: false
sources:
  - title: "SGLang #53586: Leases for the Mooncake recovery window"
    url: "https://github.com/sgl-project/sglang/pull/53586"
  - title: "vLLM Ascend #21260: Export committed expert placement"
    url: "https://github.com/vllm-project/vllm-ascend/pull/21260"
  - title: "vLLM Ascend #22895: Apply static expert placement at load time"
    url: "https://github.com/vllm-project/vllm-ascend/pull/22895"
  - title: "SGLang #44416: GLM small-batch routing fusion and KDA verification"
    url: "https://github.com/sgl-project/sglang/pull/44416"
  - title: "SGLang #49812: Deterministic mHC preprocessing on ROCm"
    url: "https://github.com/sgl-project/sglang/pull/49812"
  - title: "vLLM #62666: Gemma 4 segmented attention on ROCm"
    url: "https://github.com/vllm-project/vllm/pull/62666"
translated_on: "2026-12-22"
source_sha256: "17630178b84b1b480e927800c8dfecc588e1ca61dcb3799f37796598a603f741"
---

Between November 28 at 05:36 and November 29 at 05:36 Beijing time, five publicly merged inference-system changes worth tracking landed on main branches. All performance numbers below come from the original PR reports.

## 1. SGLang tightens Mooncake recovery leases, trading a small lookup cost for cache capacity

In a capacity-limited cache pool, keeping unneeded pages unpinned pays off more than shaving a fraction of a millisecond off lookup. Merged November 28 at 23:55, [SGLang #53586](https://github.com/sgl-project/sglang/pull/53586) splits lookups for sliding-window attention, Mamba, and some DeepSeek state into two steps: probe candidates without a lease, pick the recovery point, and lease only the window that actually needs to be read. If any object gets evicted in between, it falls back to a leased lookup over the whole pool; older Mooncake builds without probing stay on the original path. KV pools that need every page keep their existing semantics.

On DeepSeek-V4.1-Flash with TP4/EP4, DSpark, and RDMA, the author saw cached tokens in an 8 GB store jump from 89.7% to 99.9% of an unlimited-capacity baseline, nearly matching an uncapped pool. Per-rank lookup P50 rose from 1.08 ms to 1.35 ms in return. One boundary remains across ranks: if intersecting results yields a shallower recovery point, the actual read window can still fall outside that round's lease. When rolling this out, I would check lease coverage under my own parallel topology and weigh the lookup overhead inside end-to-end latency.

## 2. 950DT wires static EPLB snapshots into loading, skipping startup migration

For the same model serving similar traffic, finding hotspots through dynamic sampling and loading weights straight from a snapshot on subsequent deploys avoids post-load expert migration. At 20:44 on November 28, [vLLM Ascend #21260](https://github.com/vllm-project/vllm-ascend/pull/21260) landed to export the active physical-slot-to-logical-expert mapping as a snapshot, picking the best one by observed peak-to-mean load ratio. At 04:23 on November 29, [#22895](https://github.com/vllm-project/vllm-ascend/pull/22895) followed up in static MRv2 mode: validate the snapshot first, then have the loader place weights directly into their target slots.

The PR ran DeepSeek-V4.1-Flash on eight 950DTs (EP8, 384 logical experts plus 16 redundant experts), hooking up DSpark K=5 with a static target-model layout. The log prints `target_layers=40, draft_layers=0`, so the run exercises the target model layers; draft expert placement and long-run throughput against dynamic EPLB still need follow-up testing. When business traffic shifts, hot experts move too—plan a cadence for re-checking hotspots and refreshing snapshots.

## 3. GLM-5.3-Flash verification rounds speed up on MI355X, while acceptance length moves too

Decode speed comes down to two levers: tokens committed per round and time spent per round. Merged November 28 at 17:08, [SGLang #44416](https://github.com/sgl-project/sglang/pull/44416) fuses small-batch MoE routing into a single kernel launch and shrinks the V tile in the KDA verification kernel so more compute units get work.

Across eight synthetic requests at concurrency 1 on MI355X (TP4, MXFP4, EAGLE), median time per round dropped from 9.98 ms to 9.46 ms, median TPOT dropped from 1.98 ms to 1.75 ms, and acceptance length climbed from 5.09 to 5.22. All three metrics shifted together, and round duration was inferred from service logs, so treat the TPOT drop as the combined result of the change set and higher acceptance length. Also, the fused router covers non-EP/EPLB small-batch paths only; deployments using cross-device expert routing need a separate look.

## 4. ROCm determinism fix: changing batch neighbors no longer shifts a token's reduction order

Reproducible reruns, prefix reuse, and RL logprob attribution all rest on a token producing the same output regardless of who shares its batch. Merged November 29 at 05:25, [SGLang #49812](https://github.com/sgl-project/sglang/pull/49812) fixes split-K and reduction order in deterministic mode for mHC mixing right before attention and MoE on models including GLM. The old path switched based on batch token count, changing floating-point addition order and producing different values when the same request ran alongside different neighbors.

What landed on main here is the mHC preprocessing component. The PR's end-to-end GLM numbers include companion patches from the same series, and [#50078](https://github.com/sgl-project/sglang/pull/50078), which unlocks deterministic DSA, remained unmerged at the end of the window. Wait until the companion patches land before signing off on the full deterministic GLM path or pairing it with speculative decoding.

## 5. Gemma 4 hits roughly 68% acceptance on both paths, yet only the segmented backend shows an MTP speedup

Similar acceptance rates can still hide very different verification costs. Merged November 28 at 22:08, [vLLM #62666](https://github.com/vllm-project/vllm/pull/62666) adds Gemma 4 head dimension 512 support to the opt-in ROCm segmented attention backend.

The author ran one exploratory test on two Radeon AI PRO R9700s (26B-A4B, eight concurrent streams). Turning on MTP left default Triton nearly flat—10.12 to 10.15 tok/s per request—while the segmented backend climbed from 35.67 to 41.15 tok/s, a clear gain. Acceptance rates were 67.87% and 67.47%, respectively. To measure MTP honestly, toggle it on and off inside the same backend rather than attributing backend speed gaps to MTP. When picking a stack, I would measure the attention backend's verification cost first before tuning the drafter. The PR's headline 1.60–2.50× range for 26B-A4B comes from a separate workload with no drafter, so keep it separate from this MTP comparison.

Further reading: [Why does MoE RL repeat prefill after a KV cache hit?]({{ '/en/2026/11/29/moe-rl-r3-kv-route-replay/' | relative_url }}) Follow a single request to see where expert routing rows are generated, why they do not travel with KV to decode, and how they get aligned back for training.
