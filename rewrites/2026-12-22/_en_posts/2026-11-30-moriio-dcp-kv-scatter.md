---
layout: post
permalink: /en/2026/11/30/moriio-dcp-kv-scatter/
title: "Scattering One KV Page Across Multiple GPUs: MoRIIO's Asymmetric P/D DCP Data Flow"
date: 2026-11-30T05:36:00+08:00
last_modified_at: "2026-12-22"
summary: "Working through an 8-token page, this piece traces rank assignment, local slots, physical writes, and the separate KDA state path, then explains why capacity, completion rate, and single-user TPOT move in opposite directions on MI355X."
section: explainer
label: "Inference systems explained"
tags: [vLLM, MoRIIO, KV Cache, DCP, P/D Disaggregation, MI355X]
demo: false
sources:
  - title: "vLLM #64722: MoRIIO writes from non-DCP prefill to DCP decode"
    url: "https://github.com/vllm-project/vllm/pull/64722"
  - title: "vLLM mainline merge: Implementation, documentation and tests"
    url: "https://github.com/vllm-project/vllm/commit/6d779a4ff1f8d1e5dd4c7990bb8c314f40b9cba5"
translated_on: "2026-12-22"
source_sha256: "640cbab0a1fb55d444a667087641bfbca6b370c3c5e90b8166f2f3b497a00192"
---

Prefill can keep DCP turned off and still write a single KV page straight to multiple Decode GPUs. To make that work, the transport layer has to drop the assumption that source page 0 copies whole to destination page 0: once Decode shards by context, one source page scatters across devices, and one destination page gathers fragments from several source pages.

At 22:02 Beijing time on November 29, [vLLM #64722](https://github.com/vllm-project/vllm/pull/64722) merged this path into MoRIIO's WRITE mode, covering qualifying MLA cache layouts and the corresponding MLA plus linear-attention hybrid models. The hardware numbers below come from the PR author's measurements.

![An eight-token page splits across two target ranks at DCP2 and interleave 2. Slots pack densely on each rank while KDA state follows a separate TP path.]({{ '/assets/en/moriio-dcp-page-scatter.svg' | relative_url }})

[Open the diagram]({{ '/assets/en/moriio-dcp-page-scatter.svg' | relative_url }}). The diagram shows the minimal example for MLA layouts that support sub-block writes; the measured run below uses DCP4 with 64-token blocks.

## 1. Find the owning rank, then its local slot

DCP (Decode Context Parallel) splits shardable historical KV by token position across ranks already inside the same TP group, reusing existing physical GPUs instead of adding hardware. Let `t` be the global sequence position, `I` the interleave granularity in tokens, and `N` the Decode DCP degree:

- Target rank: `floor(t/I) mod N`.
- Rank-local token position: `floor(t/(I×N))×I + (t mod I)`.
- Divide the local token position by the Decode-local block length to get the logical block number and in-block slot, then resolve the remote physical page through the request's block table. Physical page addresses come exclusively from that table lookup; the logical block number only indexes into it.

Take `I=2,N=2` with a Prefill source page covering `t=0…7`: rank 0 gets `[0,1,4,5]` and rank 1 gets `[2,3,6,7]`, each writing local slots `0…3`. Prefill builds transferable spans from real memory addresses and merges adjacent intervals bound for the same target rank whenever their addresses are contiguous; token adjacency alone leaves cross-rank or noncontiguous spans separate.

A few hard layout rules apply:

- Block length must be divisible by `I`.
- Layouts that require whole-block transfers (such as certain sparse indexer caches) also require `I` to equal block length on this asymmetric path.
- Some speculative decoding plus ROCm MLA attention combinations require `I=1`. When both requirements collide, the configuration is infeasible.

Existing symmetric paths—where both sides enable DCP or otherwise share a matching layout—stay on rank-to-rank transfers. This new asymmetric path covers WRITE mode and qualifying MLA and hybrid layouts; other READ combinations and general MHA need separate support.

## 2. Why KDA state takes a separate path

Historical MLA KV maps cleanly by token position. KDA recurrent state does not: it summarizes the processed prefix for each TP head shard, which rules out round-robin paging by token. Hybrid models therefore split traffic across two paths: MLA dispatches by `(DCP rank, local slot)`, while each Decode rank receives its own TP slice of the KDA state.

The new implementation validates sharding layout per layer, including draft layers and index caches, avoiding blind checks based only on model name or an "MLA backbone" label. Mismatched layouts should fail loudly during handshake and enter normal request-failure handling rather than silently reading the wrong address.

That explains a second MI355X data point from the PR author. On the hybrid Kimi-Linear model, switching the same two GPUs from TP2 to TP2+DCP2 raised KV capacity from 4.83M to 7.44M—roughly 1.54×, well short of an ideal 2×. The unshardable state accounts for the gap: under a fixed memory budget, if each request holds `A` bytes shardable along DCP and `B` bytes that stay unsharded, ignoring block alignment and other changes, the capacity multiplier is roughly `(A+B)/(A/N+B)`. The larger `B` is, the less headroom DCP buys. Going the other way, that single 1.54× multiplier still leaves the exact physical size of the KDA state undetermined.

## 3. 75% fewer writes, without 75% faster Decode

The PR's DeepSeek-R1 benchmark runs on a single 8×MI355X node—four GPUs for Prefill, four for Decode—over xGMI, with BF16 KV and block length 64. Keeping Prefill fixed at TP4, it compares Decode TP4 against TP4+DCP4. Moving to DCP4 drops connector writes per new 1,000-token prompt from 287,834,112 B to 71,958,528 B, an exact 75% cut. Per-rank replicated writes turn into one write per token per DCP group. That figure covers only P→D connector write bytes; Decode still merges partial attention results across ranks, so attention reads and kernel latency follow a separate cost profile.

| Matched load, Decode TP4 vs. TP4+DCP4 (I=64 on the latter) | TP4 | TP4+DCP4 |
|---|---:|---:|
| Reported KV pool token capacity | 1,447,424 | 5,664,512 |
| Requests completed (of 640) | 426 | 640 |
| Output tok/s/GPU from successful requests (eight GPUs total) | 247.9 | 295.6 |
| P99 TTFT | 78.27 s | 11.67 s |
| P50 TPOT | 63.3 ms | 92.9 ms |
| Preemptions | 128 | 0 |

The workload drives random 8K inputs and 4K outputs at 2 requests/s with a concurrency cap of 256. Under TP4, 214 requests failed after waiting over 60 seconds to reserve Decode blocks. TP4+DCP4 clears that bottleneck: preemptions drop to 0, all 640 requests finish, P99 TTFT falls from 78.27 s to 11.67 s, and eight-GPU output throughput climbs from 247.9 to 295.6 tok/s/GPU. The trade-off shows up in per-user pace: P50 TPOT lengthens from 63.3 ms to 92.9 ms, 29.6 ms slower.

Both runs changed active request counts and per-step batch shapes at the same time, so that 29.6 ms TPOT gap reflects both higher concurrency and DCP reduction overhead. Both configurations also used the same eight physical GPUs on one machine over xGMI; cross-node RDMA behavior requires its own run.

## 4. Three checks I would run before deploying

1. **Validate layout before performance.** Use KV sentinels that expose token IDs and verify rank assignment, logical-to-physical block mapping, and tail-block boundaries layer by layer. Cover sub-block granularity, whole-block indexers, skipped writes for prefix hits, and KDA state. From the receiver side, test an invalid layout to confirm it gets rejected cleanly while subsequent valid requests proceed unaffected.
2. **Split benchmarking in two: hold active work constant for step time, then sweep arrival rate for capacity.** First run the same decode sequences at comparable concurrency and context length, breaking down attention shards, partial merges, P→D writes, and sync waits. Next sweep arrival rate under an equal HBM budget, reporting completion rate, preemptions, TPOT, goodput, and transfer request count. Peak admission capacity and low-load step latency are two distinct acceptance tests.
3. **Re-sweep `I` across machines.** Smaller interleaves slice writes into more spans and raise transfer count. Address continuity, range coalescing, and the NIC path determine whether that extra overhead eats the payload savings. `I=1` and `I=64` performed closely on a single node, so cross-node deployments still need a dedicated sweep to pick `I`.

If your main bottleneck is long-context requests stalling for Decode blocks, I would validate this path first. If your user-facing SLA is tightest on inter-token latency, run an equal-active-request comparison before deciding—per-GPU throughput under overload is the wrong proxy for single-user speed.
