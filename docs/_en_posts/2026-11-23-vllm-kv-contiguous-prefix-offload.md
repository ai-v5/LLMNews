---
title: "KV on Disk Does Not Guarantee the Next Cache Hit: Two vLLM Prefix Cache Fixes"
permalink: /en/2026/11/23/vllm-kv-contiguous-prefix-offload/
date: 2026-11-23T05:30:00+08:00
last_modified_at: '2026-12-26'
summary: "Two vLLM mainline fixes address long requests that cannot write to a small CPU tier and concurrent eviction that breaks reused prefixes. They change how much contiguous prefix can be restored, without changing GPU memory capacity or native model decode speed."
section: explainer
label: "Inference caching"
tags: [vLLM, KV Cache, CPU Offload, ARC, inference performance]
demo: false
sources:
  - title: "vLLM #66719: incremental writes to the CPU KV tier for long requests"
    url: "https://github.com/vllm-project/vllm/pull/66719"
  - title: "vLLM #69110: ARC retains prefixes reused by running requests"
    url: "https://github.com/vllm-project/vllm/pull/69110"
translated_on: '2026-12-26'
source_sha256: 6747f61a82c4de4c977802bcf7bb67ec8f5ae195fa3c26e67ae372fc8e238c17
editorial_version: v2
---


Sources current to November 23, 2026 at 05:30 Beijing time. The two fixes merged into vLLM mainline on November 22 at 14:20 and 18:17 Beijing time, respectively. This account uses the merged code and experiments reported in the PRs. Their inclusion in any particular released image requires separate verification.

Inference services can exhibit a puzzling symptom: **CPU or disk holds plenty of KV, yet a returning user waits for long-prompt recomputation before the first token.** Standard prefix lookup asks how many consecutive blocks are usable from the beginning of the request. If blocks 1, 2, 4, and 5 remain but block 3 is missing, lookup cannot count the last two as hits. Another case is harder to see: secondary storage may have ample capacity, yet the transfer path goes through CPU staging, which rejects a single oversized allocation, so no blocks land at all.

The two faults occur during **writing** and **retention**, respectively. An aggregate hit rate cannot distinguish them.

## 1. If the CPU fits 13 blocks, why did the disk receive none?

The old path fixed by [vLLM #66719](https://github.com/vllm-project/vllm/pull/66719) handed every unstored block of a running request to the CPU manager at once. If the new blocks exceeded free plus evictable slots, it rejected the entire allocation. The cursor tracking where to resume did not advance, and the next step retried the same oversized offer. More backend disk space could not fix that logic.

The new policy accepts whatever fits, starting from the earliest token blocks. The manager returns the suffix left for retry; the upper layer advances each group's cursor only to its first unaccepted block and offers the remainder on the next scheduler step. Two invariants keep accounting straight: already-resident blocks included in the current offer stay charged against capacity instead of counting as free space, and CPU→secondary progression skips retry keys when tallying blocks accepted this round. Across multiple KV block groups, clipping follows token position while keeping the original GPU block mapping order rather than sorting by hash. This change covers the forward write path; secondary-to-CPU `prepare_write()` stays as it was.

The author tested on an RTX PRO 6000 Blackwell running Qwen3-0.6B with a single 7,663-token prompt, 64-token blocks, a 13-block CPU tier, and a filesystem backend. The old baseline wrote zero blocks. After the fix, ten transfers wrote **119 complete blocks**, reported at roughly 873 MB. At 119 × 64, that covers **7,616 tokens**, leaving only the trailing 47 tokens outside full blocks. Readback ran under a different setup: the author restarted with a **2 GB CPU tier** to recover all 7,616 tokens. Small staging works on the write path; full readback on that same small tier remains untested.

Token-level correctness has a further qualification. One-shot writes with a large CPU tier and batched writes with a small tier produced identical file hashes. However, restored-cache and fresh greedy outputs diverged after about 90 tokens. The hashes support byte equivalence for the compared writes, without proving token-for-token inference equivalence. The baseline was main before another change, so end-to-end differences cannot all be treated as a strict single-variable A/B on the same version.

Two limits remain. If a request finishes early or enters a one-shot handoff, there may be no later scheduling opportunity and only an initial prefix may be saved. Without a secondary tier, continued suffix writes might evict the request's own earlier blocks. A successful store then need not lengthen its recoverable prefix.

## 2. Why might a reused prefix be evicted before a newly written suffix?

[vLLM #69110](https://github.com/vllm-project/vllm/pull/69110) targets a separate path under ARC. A generating request may reuse resident early blocks and add a suffix. The old tail-first eviction ordering for running requests tracked new blocks but omitted reused prefix blocks from the request's order. After a load completed, later storage pressure could evict the prefix first and retain a suffix unusable by the current lookup.

The fix stays deliberately narrow: it registers reused keys that still sit in ARC T1 with known positions in the running request's eviction order. Existing ownership stays with the original request even if another request accesses the key. Frequency promotion still occurs only when requests complete. The change neither pins prefixes permanently nor restores a fully evicted request. Under pressure, the practical question is which segment to preserve first.

On GB10, the author ran SmolLM2-135M-Instruct with 240 MiB CPU KV and 2 GiB GPU KV, staggering four 3,073-token requests and clearing only the GPU prefix cache to force CPU reads. Across three alternating pairs, replay hits rose **from 0 to 1,664 tokens** and median single-token replay latency fell **268.3 → 133.9 ms**. Generated tokens and logprobs agreed in those comparisons. Median concurrent generation time was approximately **2.856 → 2.868 s**. This measures a replay-latency change driven by prefix availability, **not twice the steady-state decode throughput**. Multiplying it by the disk experiment's gain would yield no meaningful overall speedup.

## 3. Which part of the path changed?

| Experiment | Direct observation | Still unproven |
|---|---|---|
| Long prompt, small CPU tier, filesystem secondary | Incremental writes 0 → 119 complete blocks. A separate large CPU tier verified 7,616 restored tokens. | Full readback with the same small tier, production hit rate, or token-level equivalence |
| Concurrent ARC eviction on GB10 | Forced CPU replay's contiguous hits 0 → 1,664 tokens. Single-token replay latency roughly halved. | Faster decode, benefits for all eviction workloads, or production accuracy |

A simple **ideal lower bound** aids capacity planning. If a request needs to write B new complete blocks, each round accepts at most H, and staging clears promptly every round, it takes at least ceil(B/H) rounds. For 119 and 13, that means at least ten. Real services also depend on sustained secondary write rate, actually evictable space per round, background queues, request end times, and competition from new requests. Disk capacity helps only if CPU staging can deliver blocks. More CPU capacity alone does not ensure replacement policy retains the most useful contiguous segment.

## 4. Acceptance needs more than gigabytes written

Track four separate numbers on the same request or replay sample:

1. **Written:** Log complete blocks offered, accepted, held for retry, actually transferred, and persisted at the backend. After the fix `kv_offload_cpu_allocation_size` reports clipped allocation size, so its curve cannot be compared directly with the old definition.
2. **Retained:** Log remaining blocks per tier and contiguous tokens kept from token zero along a genuinely reachable lookup path. Report tail percentiles with prefix reuse popularity and tier paths, alongside the mean hit rate.
3. **Read.** Separately test CPU reads after clearing GPU, restores from disk to GPU after startup, and a fully cold path. Under matching configs, compare TTFT, bytes restored, and extra prefill tokens. Include separate samples for early termination, backend stalls, and full eviction. Show results for different resource configurations separately.
4. **Output:** For fixed inputs, compare generated text, logprobs, and finish reasons. Where algorithms need not be bitwise identical, define tolerances in advance. Unchanged file hashes cannot substitute for inference acceptance.

For validating that later computation correctly consumes a KV hit, see our [vLLM-Ascend KV cache correctness checks]({{ '/en/2026/11/26/ascend-kv-hit-correctness-gates/' | relative_url }}), covering AscendStore restore positions, Mooncake segmented layouts, and replay plans per PCP rank.

This fills in a concrete detail from the [earlier agent KV replay analysis]({{ '/en/2026/11/21/agent-trace-sizing-kv-restore/' | relative_url }}). Capacity and bytes on disk describe resources. **The service outcome is how much contiguous, useful, validated prefix can be restored.**
