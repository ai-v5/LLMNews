---
layout: post
permalink: /en/2026/11/29/ai-daily-kv-lease-eplb-verify/v1/
title: "AI Daily: DeepSeek cache recovery leases fewer pages, and 950DT loads expert layouts directly"
date: 2026-11-29T05:36:00+08:00
last_modified_at: "2026-11-29"
summary: "SGLang narrows Mooncake recovery leases, and vLLM Ascend connects static expert placement to loading. AMD inference updates report new evidence on verification latency, determinism and Gemma attention."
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
translated_on: "2026-12-03"
source_sha256: 3b4e505b63ff4ca6693e0a17715e9e8b47a07b4cfa144e6acc3570be555cdec3
lang: en
version_of: /en/2026/11/29/ai-daily-kv-lease-eplb-verify/
alternate: /2026/11/29/ai-daily-kv-lease-eplb-verify/v1/
---

**Reporting window: November 28 at 05:36 to November 29 at 05:36, Beijing time.** This edition covers five publicly merged inference-system developments. Performance figures come from the original PRs, without independent reproduction. A merge to main does not establish that a stable release includes the change.

## 1. SGLang leases fewer objects during Mooncake recovery

**Merged November 28 at 23:55.** [SGLang #53586](https://github.com/sgl-project/sglang/pull/53586) splits lookups for sliding-window attention, Mamba and some DeepSeek state into two stages. It probes candidates without a lease, determines the recovery point, then leases only the window it needs to read. If an object has been evicted in the interval, the system falls back to a leased lookup of the entire pool. Older Mooncake versions without probing also use the original path. KV pools that need every page retain their existing semantics.

**Why it matters.** In the author's DeepSeek-V4.1-Flash TP4/EP4 experiment with DSpark and RDMA, cached tokens in an 8 GB store rose from 89.7% to 99.9% of an unlimited-capacity baseline, while per-rank lookup P50 increased from 1.08 to 1.35 ms. The trade-off is extra lookup work to avoid pinning unneeded objects in limited cache space. If intersecting results across ranks yields a shallower recovery point, the actual read window may still lack a lease. The results establish neither lease coverage for all parallel configurations nor an end-to-end latency gain.

## 2. On 950DT, a dynamic EPLB layout can now be exported and loaded directly next time

**Merged November 28 at 20:44 and November 29 at 04:23, respectively.** [vLLM Ascend #21260](https://github.com/vllm-project/vllm-ascend/pull/21260) snapshots the active mapping from physical slots to logical experts, selecting by the observed peak-to-mean load ratio. In static MRv2 mode, [#22895](https://github.com/vllm-project/vllm-ascend/pull/22895) validates the snapshot before the loader places weights directly into their designated slots, avoiding dynamic migration after loading.

**Why it matters.** For the same model and similar traffic, operators can use dynamic sampling to find a placement and then deploy it statically to avoid startup migration. The PR reports connecting DSpark K=5 to a static target-model layout for DeepSeek-V4.1-Flash on eight 950DTs at EP8 with 384 logical and 16 redundant experts. The log says `target_layers=40, draft_layers=0`. No draft expert layout was measured, and no long-run throughput comparison with dynamic placement is supplied. A traffic change calls for retesting hotspots and how often to regenerate the snapshot.

## 3. GLM-5.3-Flash verification rounds shorten on MI355X, and acceptance length changes too

**Merged November 28 at 17:08.** [SGLang #44416](https://github.com/sgl-project/sglang/pull/44416) fuses small-batch MoE routing into one kernel launch and reduces the KDA verification kernel's V tile so more compute units receive work. On MI355X at TP4 with MXFP4 and EAGLE, the author reports eight synthetic requests at concurrency 1. Median time per round fell from 9.98 to 9.46 ms, median TPOT from 1.98 to 1.75 ms, and acceptance length rose from 5.09 to 5.22.

**Why it matters.** Output speed depends on the tokens committed per round and on round duration. Both changed here. Round duration was also inferred from service logs, so assigning the entire TPOT change to one operator would be unwarranted. The fused router excludes EP/EPLB, limiting extrapolation to cross-device expert routing.

## 4. ROCm determinism fixes the reduction order for a token across different batch companions

**Merged November 29 at 05:25.** In deterministic mode, [SGLang #49812](https://github.com/sgl-project/sglang/pull/49812) fixes split-K and reduction order in mHC mixing before attention and MoE for models including GLM. The previous path switched with batch token count. A different floating-point addition order could therefore change a request's values when batched with different neighbors.

**Why it matters.** Reproducibility, prefix reuse and RL logprob attribution all rely on this property. The merged work covers the mHC component. The PR's GLM end-to-end result includes other changes from the series. [#50078](https://github.com/sgl-project/sglang/pull/50078), which enables deterministic DSA, remained unmerged at cutoff. The component result does not establish full deterministic GLM coverage on default main or with speculative decoding enabled.

## 5. With acceptance near 68% on both paths, Gemma 4's MTP gain depends on the backend

**Merged November 28 at 22:08.** [vLLM #62666](https://github.com/vllm-project/vllm/pull/62666) adds Gemma 4 head dimension 512 to the opt-in ROCm segmented attention backend. In one exploratory comparison on two Radeon AI PRO R9700s, using 26B-A4B and eight concurrent streams, enabling MTP took per-request output from 10.12 to 10.15 tok/s on default Triton and from 35.67 to 41.15 tok/s on the segmented backend. Their MTP acceptance rates were 67.87% and 67.47%, respectively.

**Why it matters.** Compare MTP on and off within the same backend to isolate its gain. Similar acceptance rates can mask different verification costs. The PR's main 1.60–2.50× range for 26B-A4B comes from a separate workload without a drafter and cannot be combined with this single MTP comparison.

**Further reading.** [Why does MoE RL repeat prefill after a KV cache hit?]({{ '/en/2026/11/29/moe-rl-r3-kv-route-replay/' | relative_url }}) Follow a request to see where expert routing rows are generated, why they do not accompany KV to decode, and how training can align them again.
