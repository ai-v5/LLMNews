---
title: "KV on Disk, Yet Still Recomputing: Two vLLM Prefix Cache Fixes"
permalink: /en/2026/11/23/vllm-kv-contiguous-prefix-offload/
date: 2026-11-23T05:30:00+08:00
last_modified_at: "2026-12-22"
summary: "Two fixes merged into vLLM mainline tackle long requests that fail to write into a small CPU tier and concurrent eviction that breaks reused prefixes. Both extend the contiguous prefix you can recover, leaving GPU memory capacity and native decode speed unchanged."
section: explainer
label: "Inference caching"
tags: [vLLM, KV Cache, CPU Offload, ARC, inference performance]
demo: false
sources:
  - title: "vLLM #66719: incremental writes to the CPU KV tier for long requests"
    url: "https://github.com/vllm-project/vllm/pull/66719"
  - title: "vLLM #69110: ARC retains prefixes reused by running requests"
    url: "https://github.com/vllm-project/vllm/pull/69110"
translated_on: "2026-12-22"
source_sha256: "ee41cb2fffe88cd82fcabf3877976aea5c8b82b7b6a63be37ad7b811d1d16ac8"
---

CPU or disk clearly holds plenty of KV, yet a returning user still waits on long-prompt recomputation before the first token. When debugging that, ignore the aggregate hit rate first and split **writing** from **retention**.

Standard prefix lookup asks how many consecutive blocks are usable from token zero. If block 3 is gone, blocks 4 and 5 drop out of the hit even when blocks 1, 2, 4, and 5 are all still around. The second failure is easier to miss: backend disk has room, yet writes must pass through CPU staging; once staging rejects an oversized allocation, zero blocks ever hit disk.

On November 22, 2026 at 14:20 and 18:17 Beijing time, vLLM mainline merged a fix for each. The analysis below uses the merged code and the PR experiments; check your released image version before assuming either commit is in production.

## 1. If the CPU fits 13 blocks, why did the disk receive none?

The old path fixed by [vLLM #66719](https://github.com/vllm-project/vllm/pull/66719) handed every unstored block of a running request to the CPU manager at once. Whenever new blocks exceeded free plus evictable slots, the whole offer was rejected and the resume cursor stayed put. The next scheduler step retried the exact same oversized request. Adding backend disk space does nothing for that loop.

The new policy accepts whatever fits, starting from the earliest token blocks. The manager returns the suffix left for retry; the upper layer advances each group's cursor only to its first unaccepted block and offers the remainder on the next scheduler step. Two invariants keep accounting straight: already-resident blocks included in the current offer stay charged against capacity instead of counting as free space, and CPU→secondary progression skips retry keys when tallying blocks accepted this round. Across multiple KV block groups, clipping follows token position while keeping the original GPU block mapping order rather than sorting by hash. This change covers the forward write path; secondary-to-CPU `prepare_write()` stays as it was.

The author tested on an RTX PRO 6000 Blackwell running Qwen3-0.6B with a single 7,663-token prompt, 64-token blocks, a 13-block CPU tier, and a filesystem backend. The old baseline wrote zero blocks. After the fix, ten transfers wrote **119 complete blocks**, reported at roughly 873 MB. At 119 × 64, that covers **7,616 tokens**, leaving only the trailing 47 tokens outside full blocks. Readback ran under a different setup: the author restarted with a **2 GB CPU tier** to recover all 7,616 tokens. Small staging works on the write path; full readback on that same small tier remains untested.

Correctness checks also split into two layers. One-shot writes on a large CPU tier and batched writes on a small tier produced identical file hashes, confirming batching left the file bytes unchanged. Yet comparing restored cache output against a fresh run under greedy decoding diverged after about 90 tokens: identical bytes and token-for-token inference parity are separate bars. Also, the baseline came from an earlier `main` commit before another code change, so factor that in when reading end-to-end differences.

Two practical ceilings remain. If a request exits early or enters a one-shot handoff with no follow-up scheduling step, only an initial chunk gets saved. Without a secondary tier, writing later suffix blocks can evict the request's own earlier blocks; the log reports a successful store while the recoverable prefix fails to grow.

## 2. Why might a reused prefix be evicted before a new suffix?

[vLLM #69110](https://github.com/vllm-project/vllm/pull/69110) targets a separate path under ARC. A generating request reuses resident early blocks and then appends new suffix blocks. Previously, the tail-first eviction queue for running requests tracked newly inserted blocks but left out the reused prefix blocks. Right after loading, any jump in storage pressure could kick out the prefix first and keep a suffix that prefix lookup can never use.

The fix stays deliberately narrow: it registers reused keys that still sit in ARC T1 with known positions in the running request's eviction order. Existing ownership stays with the original request even when another request touches the key, and frequency promotion still happens only when requests complete. This shifts eviction priority under pressure to keep the reused prefix alive longer. Extreme pressure can still evict the prefix, and requests already evicted in full are gone for good.

On GB10, the author ran SmolLM2-135M-Instruct with 240 MiB CPU KV and 2 GiB GPU KV, staggering four 3,073-token requests and clearing only the GPU prefix cache to force CPU reads. Across three alternating pairs, replay hits rose **from 0 to 1,664 tokens**, median single-token replay latency dropped **from 268.3 ms to 133.9 ms** (roughly cut in half), and generated tokens plus logprobs matched across those runs. Median concurrent generation time went **2.856 s → 2.868 s**, essentially flat. The gain comes from skipping recomputation on replay, while steady-state decode throughput stays the same. Because the two experiments run on different hardware and paths, evaluate each number on its own.

## 3. Which part of the path did each experiment change?

| Experiment | Direct observation | Still untested |
|---|---|---|
| Long prompt, small CPU tier, filesystem secondary | Incremental writes 0 → 119 complete blocks; swapped in a 2 GB CPU tier to read back 7,616 tokens | Full readback on the same small tier, production hit rate, token-level equivalence |
| Concurrent ARC eviction on GB10 | Forced CPU replay contiguous hits 0 → 1,664 tokens; single-token replay latency roughly halved | Decode speedup, gains across all eviction workloads, production accuracy |

For capacity planning, start with an ideal lower bound. If a request needs to write B new complete blocks, each round accepts at most H, and staging clears promptly every round, it takes at least ceil(B/H) rounds. Plugging in 119 and 13 gives a floor of ten rounds: small staging trades extra scheduling turns for reliable persistence. Real wall-clock cost adds sustained secondary write bandwidth, actually evictable slots per round, background queue depth, when requests finish, and contention from new arrivals. More disk pays off only when CPU staging can actually hand blocks down; more CPU still relies on replacement policy to keep the contiguous, useful prefix intact.

## 4. Acceptance needs more than gigabytes written

Track four separate numbers on the same request or replay sample:

1. **Written:** Log complete blocks offered, accepted, held for retry, actually transferred, and persisted at the backend. Note the metric shift: after the fix, `kv_offload_cpu_allocation_size` records the clipped allocation size, so plot it as a new series rather than stitching it onto the old curve.
2. **Retained:** Log remaining blocks per tier and contiguous tokens kept from token zero along a genuinely reachable lookup path. Break results down by prefix reuse heat and tier path, reporting tail percentiles rather than only an average hit rate.
3. **Read:** Test three paths separately: GPU cleared to CPU read, restart from disk to GPU restore, and pure cold start. Under matching configs, compare TTFT, bytes restored, and extra prefill tokens. Pull out dedicated samples for early termination, backend stalls, and full eviction, and keep different resource configurations in separate columns.
4. **Output:** For fixed inputs, compare generated text, logprobs, and finish reasons. Set tolerances up front where cross-algorithm runs allow small differences; matching file hashes only verify storage integrity, while inference acceptance requires comparing outputs.

To verify that later computation actually consumes a KV hit cleanly, read our [vLLM-Ascend KV cache correctness checks]({{ '/en/2026/11/26/ascend-kv-hit-correctness-gates/' | relative_url }}), which break down AscendStore restore positions, Mooncake segmented layouts, and per-PCP-rank replay plans.

These two fixes close a concrete gap from the [earlier agent KV replay analysis]({{ '/en/2026/11/21/agent-trace-sizing-kv-restore/' | relative_url }}): cache size and bytes written track resources, whereas the contiguous, useful, validated prefix you can reliably restore is what shows up in service quality.
