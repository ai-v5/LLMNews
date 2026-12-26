---
title: "Writing KV straight to SSD: half the disk reads, so why is the first token slower?"
date: 2026-12-14T05:29:00+08:00
summary: "Using Mooncake's 128K replay experiment to separate KV placement, batched disk writes, device restore and two latency tails."
last_modified_at: "2026-12-22"
section: explainer
label: "Inference systems"
tags: [Mooncake, KV Cache, SSD]
demo: false
permalink: /en/2026/12/14/mooncake-direct-ssd-kv-tail/
translated_on: "2026-12-22"
source_sha256: "cf74158f4d80e4d64e854303fc8bf46acf6cd1041a174cb0bc1da5134a5a8576"
sources:
  - title: "Mooncake RFC #6420"
    url: "https://github.com/kvcache-ai/Mooncake/issues/6420"
  - title: "Mooncake PR #6421"
    url: "https://github.com/kvcache-ai/Mooncake/pull/6421"
  - title: "Flat Peer DRAM–SSD RFC #6197"
    url: "https://github.com/kvcache-ai/Mooncake/issues/6197"
---

## Two columns moving in opposite directions

A new Mooncake proposal lets part of the KV cache bypass the long-lived DRAM pool and land in batches on the writer's own NVMe. In the same 128K prefix replay, the authors report that physical SSD reads nearly halved and the P99 streaming token gap shrank sharply, yet **P99 first-token latency rose from 19.3 to 35.4 seconds**.

What makes this data interesting is that it pulls two kinds of waiting apart. Before a request starts, you wait for the cache to be restored. During generation, the risk is I/O interference causing long stalls. Improving the second can make the first worse.

[RFC #6420](https://github.com/kvcache-ai/Mooncake/issues/6420) and its [first PR, #6421](https://github.com/kvcache-ai/Mooncake/pull/6421), went public at 23:39 Beijing time on December 13. As of 05:29 Beijing time on December 14, the PR was still open. The numbers below come from the authors' single-node report and describe a proposal under review, not a shipped feature.

## Placement, disk writes and data movement are three separate things

![KV placement, host staging, NVMe and restore data flow]({{ '/assets/en/mooncake-direct-ssd-kv-tail.svg' | relative_url }})

1. **Where it goes.** The first PR adds an opt-in mode: when the writer has a local disk, single-replica KV writes are placed on the writer's LOCAL_DISK. If that condition isn't met, the existing path is used, and default behavior is unchanged. "Zero DRAM" means no long-lived KV DRAM pool; the host still uses memory.
2. **How it gets written.** KV on the device is first moved in batches into pinned host buffers, then multiple keys are written into one local disk bucket, and finally the batch is committed or revoked together. The file format stays the same as part of the proposal's compatibility design. Per-key buckets plus extra RPCs used to slow initial population; batching removes that overhead. Per-request restore latency is a separate matter.
3. **How it comes back.** The full RFC also proposes parallel I/O across disks, a same-process fast read path, batched device copies and read-priority write throttling. Once NVMe data lands in a buffer, it still has to be delivered to the device and made ready before decode can use it. This path goes through host staging; accelerator-initiated SSD I/O and cuFile/GDS are outside the scope of the tests. The RFC's benchmark measures the whole stack, so the first PR's individual contribution can't be separated out.

[Flat Peer DRAM–SSD RFC #6197](https://github.com/kvcache-ai/Mooncake/issues/6197) treats DRAM and SSD as peer placement targets chosen at write time; #6420 focuses on a local SSD path without a long-lived DRAM pool. My read is that the two could share one local batch-write and commit interface, with an upper-layer policy deciding whether hot KV stays in DRAM. That is an engineering inference; the project has not decided this.

## The data: three drives each, first-token and streaming tails move in opposite directions

The authors ran MiniMax-M3-MXFP8 on a single **8× Ascend 950DT** node with TP4/DP2/EP8, client concurrency 16 and 64 sessions. Each request had a 131,072-token prefix, a 128-token suffix and 1,024 output tokens. The table compares the legacy tiered setup (512 GiB DRAM pool) with the second three-drive SSD-only run (0 GiB long-lived pool); both use three drives. Data from the [RFC table](https://github.com/kvcache-ai/Mooncake/issues/6420).

| Metric | Legacy tiered | SSD-only R2 |
|---|---:|---:|
| Physical NVMe reads | 1,435.12 GiB | 732.80 GiB |
| Cold population | 299.84 s | 362.49 s |
| Replay time | 156.13 s | 150.60 s |
| Mean output throughput (author metric) | 419.76 tok/s | 435.18 tok/s |
| P99 time to first token, TTFT | 19.315 s | 35.449 s |
| P99 inter-token latency, ITL | 91.16 ms | 35.15 ms |

Working from the table: physical reads drop about 49% and P99 ITL about 61%, but P99 TTFT rises about 84% and cold population is slower too. Throughput is only about 3.7% higher. Prefetch, pool size and several implementation details all changed between the two arms, so this is a comparison of two complete setups and can't be attributed to any single change.

The two-drive candidate adds another caution: its P99 TTFT is **14.284 s**, while its P99 ITL is **68.15 ms** and population takes **391.30 s**. Each metric produces a different ranking, so ranking drive counts by any single average is misleading.

The authors suggest DP2 routing imbalance may explain the three-drive tail, but they did not rerun with fixed, balanced routing to confirm it. First-token time can stack several stages: queueing, physical cache reads, copies, restore completion and tail recomputation. Total disk reads alone can't tell you which stage is slow. Also, the P99 here comes from a limited batch of requests.

## How to test so you know which stage to optimize

- **Isolate the policy.** Fix the trace, DP routing, disks, write durability, concurrency, population and replay order, and actual occupancy. Sweep prefetch on its own first, then compare legacy tiering, SSD-only and write-time DRAM/SSD splitting; apply the general batch-write and read optimizations to every arm where possible. Run GDS against host staging as a separate comparison.
- **Break down the timeline.** For each request, record enqueue, first I/O submission, disk completion, device copy completion, first-layer data ready and first token; also measure actual bytes read and written, per-DP-rank load and per-layer restore waits. Test mixed reads and writes once drives near steady-state occupancy; empty-drive population doesn't represent long-term operation.
- **Count correctness and experience together.** After a power loss or process restart, verify separately whether state can be found and whether it can be restored correctly. Compare tokens and logprobs on a fixed suffix, then count requests that meet TTFT, streaming latency and output correctness at the same time to compute goodput. A cache hit, a finished SSD read or a high mean TPS are intermediate signals; whether the service is good enough is decided by goodput.

**Bottom line:** If the bottleneck is long-lived DRAM capacity, SSD-only is worth bringing in as a comparison arm. If first-token latency matters most, qualify the restore queue and DP routing first rather than fixating on how much read amplification dropped. The final choice should rest on measuring both latency tails under the same target workload.
