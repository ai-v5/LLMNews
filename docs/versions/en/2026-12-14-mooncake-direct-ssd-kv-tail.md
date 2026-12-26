---
title: "Direct-to-SSD KV: half the disk reads, a slower first token"
date: 2026-12-14T05:29:00+08:00
summary: "Mooncake’s 128K replay separates placement, batched writes, restore and two latency tails."
section: explainer
label: "Inference systems"
tags: [Mooncake, KV Cache, SSD]
demo: false
permalink: /en/2026/12/14/mooncake-direct-ssd-kv-tail/v1/
translated_on: "2026-12-14"
source_sha256: 38d5a39301a04822c1b1cac5ac69489a1ac3bbc7b25c8d6dc535a0fd2e7aaddf
sources:
  - title: "Mooncake RFC #6420"
    url: "https://github.com/kvcache-ai/Mooncake/issues/6420"
  - title: "Mooncake PR #6421"
    url: "https://github.com/kvcache-ai/Mooncake/pull/6421"
  - title: "Flat Peer DRAM–SSD RFC #6197"
    url: "https://github.com/kvcache-ai/Mooncake/issues/6197"
layout: post
lang: en
version_of: /en/2026/12/14/mooncake-direct-ssd-kv-tail/
alternate: /2026/12/14/mooncake-direct-ssd-kv-tail/v1/
---

## The two columns that disagree

A new Mooncake proposal lets some KV bypass the **long-lived DRAM pool** and land in batches on the writer's own NVMe. In a 128K prefix replay experiment, the authors report nearly half as many physical SSD read bytes and a much shorter P99 streaming token gap, but **P99 first-token latency rose from 19.3 to 35.4 seconds**. Recovering the cache before starting a request and avoiding I/O stalls during generation are different objectives.

[RFC #6420](https://github.com/kvcache-ai/Mooncake/issues/6420) and its [first PR, #6421](https://github.com/kvcache-ai/Mooncake/pull/6421), became public at 23:39 Beijing time on December 13. As of December 14 at 05:29 Beijing time, the PR was open. The figures below are author-reported single-node results, not released-feature guidance.

## Placement, disk writes and the transport path

![KV placement, host staging, NVMe and restore data flow]({{ '/assets/en/mooncake-direct-ssd-kv-tail.svg' | relative_url }})

1. **Where the data lives.** The first PR adds an opt-in path that places single-replica KV writes on the writer's LOCAL_DISK when available. Existing behavior is unchanged by default, and the existing path remains for unsupported cases. “Zero DRAM” means zero long-lived KV in the DRAM pool; it does not eliminate host memory.
2. **How data gets there.** KV can move into pinned host staging in batches. Multiple keys then share a local disk bucket and are finalized or revoked in a batch. Keeping the file format intact is part of the proposed compatibility design. Batching addresses initial population overhead from per-key buckets and RPCs, not necessarily per-request restore time.
3. **How data comes back.** The full RFC further proposes multi-disk I/O, a same-process read path, batched device copies and read-priority write pacing. Reading NVMe into a buffer does not make Decode ready; data must reach the device and become usable. No accelerator-initiated SSD I/O or cuFile/GDS path was demonstrated. The full-stack benchmark cannot isolate the first PR.

[Flat Peer DRAM–SSD RFC #6197](https://github.com/kvcache-ai/Mooncake/issues/6197) treats DRAM and SSD as peer placement options at write time. #6420 focuses on local SSD without a long-lived DRAM pool. A common on-disk batch writer and commit API could serve both, with an upper-layer policy deciding whether hot KV stays in DRAM. That is an engineering inference, not a project decision.

## Three drives in both arms, opposite first-token and streaming tails

The authors ran MiniMax-M3-MXFP8 on one **8× Ascend 950DT** node, TP4/DP2/EP8, client concurrency 16, and 64 sessions. Each request used a 131,072-token prefix, 128-token suffix and 1,024-token output. This compares the legacy tiered arm with a 512 GiB DRAM pool against the second three-drive SSD-only run with no long-lived pool. Both use three drives. Source: [RFC measurement table](https://github.com/kvcache-ai/Mooncake/issues/6420).

| Metric | Legacy tiered | SSD-only R2 |
|---|---:|---:|
| Physical NVMe reads | 1,435.12 GiB | 732.80 GiB |
| Cold population | 299.84 s | 362.49 s |
| Replay time | 156.13 s | 150.60 s |
| Mean output throughput (author metric) | 419.76 tok/s | 435.18 tok/s |
| P99 time to first token, TTFT | 19.315 s | 35.449 s |
| P99 inter-token latency, ITL | 91.16 ms | 35.15 ms |

Derived from the table: physical reads fell about 49% and P99 ITL about 61%, while P99 TTFT rose about 84% and cold population slowed. Output throughput rose about 3.7%. This does not isolate a single change: prefetch, capacity and several implementation changes vary together. The two-drive candidate had **14.284 s** P99 TTFT, but **68.15 ms** P99 ITL and **391.30 s** population time. A single mean does not rank these drive counts.

The authors point to DP2 routing imbalance as a possible contributor, but do not show a balanced-routing control. TTFT can include queueing, disk reads, device copies, waiting for state to become usable and recomputing a tail. Total disk bytes do not identify which stage caused the wait, and P99 here describes the tail of a limited set of requests.

## Test the bottleneck before choosing a placement policy

- **Isolate policy:** Fix the request trace, DP routing, disks, durability, concurrency, populate/replay order and actual occupancy. Sweep prefetch independently, then compare legacy tiers, SSD-only and write-time DRAM/SSD placement. Apply shared read and write optimizations equally where possible. Test GDS against host staging separately.
- **Trace the stages:** For each request, record enqueue, first I/O submission, disk completion, device copy completion, first-layer readiness and first token. Measure actual bytes, per-DP load and time waiting for usable layer state. Test mixed reads and writes once drives approach steady-state occupancy, rather than using empty-drive population as a substitute.
- **Qualify the result:** After restart or power loss, distinguish discoverable state from correctly restorable state. Check fixed suffix tokens and logprobs, then measure requests that jointly meet correctness, TTFT and streaming targets. A cache lookup, completed read or high mean TPS does not establish goodput.

**Bottom line:** SSD-only deserves a test if long-lived DRAM is the limiting capacity. When first-token latency matters, qualify restore queues and DP routing first. Make the decision with both latency tails on the actual target workload.
