---
title: "Direct-to-SSD KV: half the disk reads, a slower first token"
date: 2026-12-14T05:29:00+08:00
summary: "Mooncake’s 128K replay separates placement, batched writes, restore and two latency tails."
section: explainer
label: "Inference systems"
tags: [Mooncake, KV Cache, SSD]
demo: false
permalink: /en/2026/12/14/mooncake-direct-ssd-kv-tail/
translated_on: '2026-12-26'
source_sha256: 838c5ec88bb44c556ff989bf29e5eb4c154847081b7360491c7bc42930dc0fbc
sources:
  - title: "Mooncake RFC #6420"
    url: "https://github.com/kvcache-ai/Mooncake/issues/6420"
  - title: "Mooncake PR #6421"
    url: "https://github.com/kvcache-ai/Mooncake/pull/6421"
  - title: "Flat Peer DRAM–SSD RFC #6197"
    url: "https://github.com/kvcache-ai/Mooncake/issues/6197"
editorial_version: v2
last_modified_at: '2026-12-26'
---


## The two columns that disagree

A new Mooncake proposal lets part of the KV cache bypass the long-lived DRAM pool and land in batches on the writer's own NVMe. In the same 128K prefix replay, the authors report that physical SSD reads nearly halved and the P99 streaming token gap shrank sharply, yet **P99 first-token latency rose from 19.3 to 35.4 seconds**. Recovering the cache before starting a request and avoiding I/O stalls during generation are different objectives.

[RFC #6420](https://github.com/kvcache-ai/Mooncake/issues/6420) and its [first PR, #6421](https://github.com/kvcache-ai/Mooncake/pull/6421), went public at 23:39 Beijing time on December 13. As of 05:29 Beijing time on December 14, the PR was still open. The figures below are author-reported single-node results, not released-feature guidance.

## Placement, disk writes and the transport path

![KV placement, host staging, NVMe and restore data flow]({{ '/assets/en/mooncake-direct-ssd-kv-tail.svg' | relative_url }})

1. **Where it goes.** The first PR adds an opt-in mode: when the writer has a local disk, single-replica KV writes are placed on the writer's LOCAL_DISK. Existing behavior is unchanged by default, and the existing path remains for unsupported cases. “Zero DRAM” means zero long-lived KV in the DRAM pool; it does not eliminate host memory.
2. **How data gets there.** KV can move into pinned host staging in batches. Multiple keys then share a local disk bucket and are finalized or revoked in a batch. The file format stays the same as part of the proposal's compatibility design. Batching addresses initial population overhead from per-key buckets and RPCs, not necessarily per-request restore time.
3. **How it comes back.** The full RFC also proposes parallel I/O across disks, a same-process fast read path, batched device copies and read-priority write throttling. Reading NVMe into a buffer does not make Decode ready; data must reach the device and become usable. No accelerator-initiated SSD I/O or cuFile/GDS path was demonstrated. The full-stack benchmark cannot isolate the first PR.

[Flat Peer DRAM–SSD RFC #6197](https://github.com/kvcache-ai/Mooncake/issues/6197) treats DRAM and SSD as peer placement targets chosen at write time; #6420 focuses on a local SSD path without a long-lived DRAM pool. A common on-disk batch writer and commit API could serve both, with an upper-layer policy deciding whether hot KV stays in DRAM. That is an engineering inference; the project has not decided this.

## Three drives in both arms, opposite first-token and streaming tails

The authors ran MiniMax-M3-MXFP8 on a single **8× Ascend 950DT** node with TP4/DP2/EP8, client concurrency 16 and 64 sessions. Each request had a 131,072-token prefix, a 128-token suffix and 1,024 output tokens. This compares the legacy tiered arm with a 512 GiB DRAM pool against the second three-drive SSD-only run with no long-lived pool. Both use three drives. Source: [RFC measurement table](https://github.com/kvcache-ai/Mooncake/issues/6420).

| Metric | Legacy tiered | SSD-only R2 |
|---|---:|---:|
| Physical NVMe reads | 1,435.12 GiB | 732.80 GiB |
| Cold population | 299.84 s | 362.49 s |
| Replay time | 156.13 s | 150.60 s |
| Mean output throughput (author metric) | 419.76 tok/s | 435.18 tok/s |
| P99 time to first token, TTFT | 19.315 s | 35.449 s |
| P99 inter-token latency, ITL | 91.16 ms | 35.15 ms |

Working from the table: physical reads drop about 49% and P99 ITL about 61%, but P99 TTFT rises about 84% and cold population is slower too. Output throughput rose about 3.7%. This does not isolate a single change: prefetch, capacity and several implementation changes vary together. The two-drive candidate had **14.284 s** P99 TTFT, but **68.15 ms** P99 ITL and **391.30 s** population time. A single mean does not rank these drive counts.

The authors point to DP2 routing imbalance as a possible contributor, but do not show a balanced-routing control. TTFT can include queueing, disk reads, device copies, waiting for state to become usable and recomputing a tail. Total disk bytes do not identify which stage caused the wait, and P99 here describes the tail of a limited set of requests.

## Test the bottleneck before choosing a placement policy

- **Isolate the policy.** Fix the trace, DP routing, disks, write durability, concurrency, population and replay order, and actual occupancy. Sweep prefetch independently, then compare legacy tiers, SSD-only and write-time DRAM/SSD placement. Apply shared read and write optimizations equally where possible. Test GDS against host staging separately.
- **Trace the stages:** For each request, record enqueue, first I/O submission, disk completion, device copy completion, first-layer readiness and first token. Measure actual bytes, per-DP load and time waiting for usable layer state. Test mixed reads and writes once drives near steady-state occupancy; empty-drive population doesn't represent long-term operation.
- **Qualify the result:** After restart or power loss, distinguish discoverable state from correctly restorable state. Check fixed suffix tokens and logprobs, then measure requests that jointly meet correctness, TTFT and streaming targets. A cache lookup, completed read or high mean TPS does not establish goodput.

**Bottom line:** SSD-only deserves a test if long-lived DRAM is the limiting capacity. When first-token latency matters, qualify restore queues and DP routing first. Make the decision with both latency tails on the actual target workload.
