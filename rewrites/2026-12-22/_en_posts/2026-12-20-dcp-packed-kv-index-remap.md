---
title: "Near a million tokens of KV: why remapping indices beats moving tensors"
date: 2026-12-20T05:29:00+08:00
summary: "Breaking down SGLang's Ascend DCP address translation, chunked all-gather and prefetch: where the 216 ms comes from, and why it doesn't count as a time-to-first-token speedup."
last_modified_at: "2026-12-22"
section: explainer
label: "Serving systems and long context"
tags: [Systems, Open source]
demo: false
permalink: /en/2026/12/20/dcp-packed-kv-index-remap/
translated_on: "2026-12-22"
source_sha256: "8b9393616ae049385e30b7a3c65d4054d3a1b1a10be8db736771a16b3bdfecbd"
sources:
  - title: "SGLang merge and contributor measurements"
    url: "https://github.com/sgl-project/sglang/pull/52616"
  - title: "Layout and remapping in the merged revision"
    url: "https://github.com/sgl-project/sglang/blob/32d8486197eada4442025dd763742e60ef16fae9/python/sglang/srt/layers/dcp/layout.py"
  - title: "Patch, fallback, and tests"
    url: "https://github.com/sgl-project/sglang/pull/52616/files"
---

This piece covers [SGLang #52616](https://github.com/sgl-project/sglang/pull/52616), merged into main on December 19 at 23:58 Beijing time; information is current as of December 20 at 05:29. The numbers are the contributor's own. I reviewed the implementation and worked through a small example to show the mechanism.

**Bottom line: once the collective has delivered the KV, there is no reason to copy the rows again.** For an eligible single-request Ascend Extend, sparse attention can point the top-k token positions straight at physical rows in the all-gather buffer. What goes away is the local reorder of the whole history. The cross-rank gather still happens, and the selected tokens are exactly the same. For deployment, I would try it first on the path with a long, already-cached prefix extended by one request at a time, and leave it out of any throughput math for mixed online traffic for now.

## 1. Rewrite the pick list instead of repacking the shelves

Extend computes a new run of tokens on top of an existing prefix. DCP (Decode Context Parallel) shards historical KV across ranks by position; during an Extend, each device still has to gather the prefix it needs.

The catch is that the two sides use different coordinates. The sparse indexer emits top-k as **logical positions in the request**, while the collective hands back **physical rows in transport order**. The old path restores the prefix to token order and then looks up logical positions. The new path does the reverse: it keeps the post-gather layout and only swaps the integers used for the lookup into physical row numbers. The indexer's choices don't change; reuse paths that need original positions keep using the logical indices.

![Both paths gather the same prefix across ranks; the old path reorders the tensor, and the new one translates indices]({{ '/assets/en/dcp-packed-kv-index-remap.svg' | relative_url }})

Here is an example: two ranks, interleaved every two tokens, prefix length 7. Rank 0 holds `0,1,4,5`, rank 1 holds `2,3,6`, padded with one row. After a single gather the physical rows are `[0,1,4,5 | 2,3,6,pad]`. Logical top-k `[1,3,6,7,-1]` translates to `[1,5,6,8,-1]`. New token 7 is appended after the transport buffer, so it lands in row 8, not row 7. `-1` is the sentinel and must pass through unchanged; it must never turn into a real row number.

Same example, but split each rank's four rows into two chunks, and the buffer becomes `[0,1 | 2,3 | 4,5 | 6,pad]`; the same top-k translates to `[1,3,6,8,-1]`. Most positions happen to land back in their original order here, but chunking itself is not sorting.

The general mapping works like this. For any position p, the block is floor(p/B), the owning rank is block mod C, and the row within that rank is floor(block/C) × B + p mod B. For a single gather, add rank × rows sent per rank. With multiple chunks, addressing goes chunk, then rank, then row within the chunk, and the last chunk absorbs the remainder. The formula matches the independent per-position reference test in the patch. The example is there to explain the mechanism; for performance, see the contributor's data below. [Merged code](https://github.com/sgl-project/sglang/blob/32d8486197eada4442025dd763742e60ef16fae9/python/sglang/srt/layers/dcp/layout.py)

## 2. Three savings, counted separately

- **Local memory traffic.** Copying S bytes of useful KV into a second buffer costs at least S bytes of reads plus S bytes of writes for the reorder alone. Address translation scales with query count and k, not with KV row width times the whole prefix. So the longer the history and the shorter the Extend, the bigger the win. Multiplying the 1.04 GiB scratch area by layer count does not give you real traffic: the buffer is reused, and actual reads and writes depend on padding, sharding and kernel behavior.
- **Exposed wait on the critical path.** The patch issues the first layer's read early and overlaps the next layer's prefix gather with the current layer's compute. Chunking keeps one long collective from monopolizing the device's execution slots. Total bytes stay the same and the number of collectives actually goes up, with launch overhead on every chunk. When HCCL uses blocking waits, this prefetch benefit does not carry over.
- **Memory capacity.** The old reorder scratch area can go, but the two alternating prefetch slots, transient space and communication overhead all have to be budgeted; the code reserves runtime space before it sizes the KV pool. For production capacity, look at the KV tokens actually available after allocation; the deleted buffer size is only one term in that.

## 3. What the 216 ms actually tells you

| Contributor-reported, GLM-5.2 / A3 / DCP16 / 972k | What the number tells you |
|---|---|
| About 216 ms of KV reorder removed per forward | One stage is gone; the PR gives no like-for-like percent speedup for TTFT or the full forward |
| About 1.04 GiB of reorder scratch per rank no longer needed | The old buffer is gone; net usable KV must subtract new costs such as prefetch slots |
| KV-pool write latency 5.4→0.005 ms | A write metric; cross-rank gather and time to first token are separate |
| Peak 49.90 GiB; limit about 51.7 GiB | Peak and limit for this configuration, about 1.8 GiB apart; that gap does not translate directly into extra cache |

The PR ships tests for layout, sentinels, fallback, chunk completion and memory reservation, so coverage is solid; production quality is yours to verify. Be clear about scope as well: the data comes from a long-prefix single request, and short prefixes, multi-request batches, Extends that need extra cropping and FP8 KV are all outside it; the CUDA path is untouched. The easiest mistake is to see one 972k request save a chunk of local time and assume other users' queueing time drops by the same amount.

## 4. Should it be on by default?

Here is how I would test it. Fix the model, DCP configuration, dtype, prefix hits and request arrival times, and run the old path. Then add address translation, prefetch and chunking one at a time as independent arms, comparing local reorder time, exposed communication wait, peak memory and actual KV pool size for each.

For correctness, start from the same logical top-k and check the KV that gets read, first-step logits, cropping and tail padding.

Finally, run short requests mixed with long-history requests, and count how many requests take the new path and how many complete correctly while meeting both first-token and per-token SLOs. **Only this last set of numbers can decide whether the serving default should change.** If the throughput gain only shows up at concurrency 1, treat it as a dedicated long-request path, and don't use it as grounds to cut back on interconnect ahead of time.
