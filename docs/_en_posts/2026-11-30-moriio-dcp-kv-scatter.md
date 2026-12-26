---
layout: post
permalink: /en/2026/11/30/moriio-dcp-kv-scatter/
title: "Writing One KV Page to Multiple GPUs: MoRIIO's Asymmetric Prefill/Decode DCP Data Flow"
date: 2026-11-30T05:36:00+08:00
last_modified_at: '2026-12-26'
summary: "An eight-token page illustrates rank assignment, slots, physical writes and the separate KDA state path. MI355X results show why capacity, completion rate and single-user TPOT can move in different directions."
section: explainer
label: "Inference systems explained"
tags: [vLLM, MoRIIO, KV Cache, DCP, P/D Disaggregation, MI355X]
demo: false
sources:
  - title: "vLLM #64722: MoRIIO writes from non-DCP prefill to DCP decode"
    url: "https://github.com/vllm-project/vllm/pull/64722"
  - title: "vLLM mainline merge: Implementation, documentation and tests"
    url: "https://github.com/vllm-project/vllm/commit/6d779a4ff1f8d1e5dd4c7990bb8c314f40b9cba5"
translated_on: '2026-12-26'
source_sha256: 8383ff85773c0899eb935a65dc943db6c111096a45462d145e308ecd0f38bbc7
editorial_version: v2
---


**Prefill can write a single KV page directly to multiple decode GPUs even with DCP disabled on the prefill side.** The sender can no longer blindly copy source page 0 to destination page 0. With context-sharded decode, one source page can span devices and one destination page can receive pieces of several source pages.

At 22:02 Beijing time on November 29, [vLLM #64722](https://github.com/vllm-project/vllm/pull/64722) merged this path into MoRIIO WRITE mode. It supports qualifying MLA cache layouts and corresponding hybrid MLA plus linear-attention models. Coverage is current through 05:36 Beijing time on November 30. All hardware figures below are PR-author measurements, without independent replication.

![An eight-token page splits across two target ranks at DCP2 and interleave 2. Slots pack densely on each rank while KDA state follows a separate TP path.]({{ '/assets/en/moriio-dcp-page-scatter.svg' | relative_url }})

[Open the diagram]({{ '/assets/en/moriio-dcp-page-scatter.svg' | relative_url }}). The diagram shows the minimal example for MLA layouts that support sub-block writes; the measured run below uses DCP4 with 64-token blocks.

## 1. Find the owning rank, then its local slot

On this path, DCP (Decode Context Parallel) distributes shardable historical KV by token position across ranks already in the same TP group. No additional set of physical GPUs is needed. Let `t` be the global sequence position, `I` the interleave granularity in tokens, and `N` the Decode DCP degree:

- Target rank: `floor(t/I) mod N`.
- Rank-local token position: `floor(t/(I×N))×I + (t mod I)`.
- Divide the local token position by decode-local block length to obtain the logical block number and slot offset. Resolve the actual physical page through the request's block table. A logical block number does not identify a remote memory page directly.

For example, with `I=2,N=2` and a prefill source page spanning t=0…7, rank 0 gets `[0,1,4,5]` and rank 1 gets `[2,3,6,7]`, each writing local slots 0…3. Prefill constructs transferable spans from actual addresses and can submit adjacent mergeable ranges together. Token order alone cannot merge cross-rank or noncontiguous addresses. Block length must be divisible by I. For layouts requiring whole-block transfers, such as certain sparse indexer caches, this asymmetric path also requires I to equal block length. Some speculative plus ROCm MLA attention combinations require I=1. Incompatible constraints rule out the combination. The existing rank-to-rank path remains available when both sides match in DCP and other layouts. Asymmetric support does not automatically extend to other READ combinations or general MHA.

## 2. Why KDA state does not split by position alongside KV

Historical MLA KV can map positions to shards. KDA recurrent state summarizes the **processed prefix** for the current TP head shard. It cannot be treated as historical pages distributed round-robin by token. A hybrid model follows two paths. MLA dispatches by `(DCP rank, local slot)`, while each decode rank receives its own TP state slice for KDA. The new implementation checks sharding layout per layer. A model name or an MLA backbone alone does not qualify a layout. Draft layers and index caches must match as well. A rejected layout should surface during handshake and follow request-failure handling rather than silently reading a wrong address.

This also explains another MI355X example from the author for hybrid Kimi-Linear. Moving from TP2 to TP2+DCP2 on the same two GPUs raised KV capacity **4.83M→7.44M**, about **1.54×** versus an ideal 2×. If A bytes per request are shardable and B bytes cannot be sharded along DCP, then at a fixed memory budget the capacity multiplier is approximately `(A+B)/(A/N+B)`, ignoring block alignment and other changes. A single measured multiplier cannot precisely identify physical KDA size.

## 3. 75% fewer writes, without 75% faster Decode

The PR's DeepSeek-R1 benchmark runs on a single 8×MI355X node—four GPUs for Prefill, four for Decode—over xGMI, with BF16 KV and block length 64. Keeping Prefill fixed at TP4, it compares Decode TP4 against TP4+DCP4. Connector writes per new 1,000-token prompt fall from **287,834,112→71,958,528 B**. Per-rank replicated writes turn into one write per token per DCP group. This excludes other machine communication and cannot establish the same reduction in decode attention reads or execution time. DCP still merges partial attention results across ranks.

| Matched load, Decode TP4 vs. TP4+DCP4, with I=64 on the latter | TP4 | TP4+DCP4 |
|---|---:|---:|
| Reported KV pool token capacity | 1,447,424 | 5,664,512 |
| Requests completed (of 640) | 426 | 640 |
| Output tok/s/GPU from successful requests (eight GPUs total) | 247.9 | 295.6 |
| P99 TTFT | 78.27 s | 11.67 s |
| P50 TPOT | 63.3 ms | 92.9 ms |
| Preemptions | 128 | 0 |

The workload drives random 8K inputs and 4K outputs at 2 requests/s with a concurrency cap of 256. In the old layout, 214 requests failed after waiting over 60 seconds to reserve decode blocks. The merged path removes that capacity bottleneck: **more requests finish and throughput rises, but served users receive output tokens more slowly**. Active requests and per-step shapes also change, so the entire 29.6 ms TPOT difference cannot be assigned to the DCP reduction. Both configurations use the same number of physical GPUs on one machine. The result provides no cross-machine RDMA measurement.

## 4. Validating a deployment

1. **Validate layout before performance.** Use KV sentinels that expose token IDs and verify rank assignment, logical-to-physical block mapping, and tail-block boundaries layer by layer. Cover sub-block granularity, whole-block indexers, skipped writes for prefix hits, and KDA state. Verify on the receiver that invalid layouts are rejected and subsequent valid requests still succeed.
2. **Split benchmarking in two: hold active work constant for step time, then sweep arrival rate for capacity.** First run the same decode sequences at comparable concurrency and context length, breaking down attention shards, partial merges, P→D writes, and sync waits. Next sweep arrival rate under an equal HBM budget, reporting completion rate, preemptions, TPOT, goodput, and transfer request count. Admitting more at peak load and serving faster at low load are separate acceptance criteria.
3. **Retest across machines.** Small interleaves create more write spans. Address continuity, transfer coalescing and the NIC path determine whether their overhead offsets the lower payload. Similar single-machine performance at I=1 and I=64 does not establish the best interleave across machines.

If the primary problem is **long-context requests waiting for decode blocks**, prioritize validating this path. If the user-facing SLA is constrained by inter-token time, start with equal numbers of active requests. Per-GPU throughput under overload cannot stand in for single-user speed.
