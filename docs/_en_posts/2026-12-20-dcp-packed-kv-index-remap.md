---
title: "Why remapping indices beats moving KV near a million tokens"
date: 2026-12-20T05:29:00+08:00
summary: "A look at SGLang’s Ascend DCP address translation, chunked all-gather and prefetch: what 216 ms measures and what it does not."
section: explainer
label: "Serving systems and long context"
tags: [Systems, Open source]
demo: false
permalink: /en/2026/12/20/dcp-packed-kv-index-remap/
translated_on: '2026-12-26'
source_sha256: 0f2fcbf447df50e1ef92832ac448ac4260cd955e95db368c0cc1df8577418edb
sources:
  - title: "SGLang merge and contributor measurements"
    url: "https://github.com/sgl-project/sglang/pull/52616"
  - title: "Layout and remapping in the merged revision"
    url: "https://github.com/sgl-project/sglang/blob/32d8486197eada4442025dd763742e60ef16fae9/python/sglang/srt/layers/dcp/layout.py"
  - title: "Patch, fallback, and tests"
    url: "https://github.com/sgl-project/sglang/pull/52616/files"
editorial_version: v2
last_modified_at: '2026-12-26'
---


Research cutoff: December 20 at 05:29 Beijing time. [SGLang #52616](https://github.com/sgl-project/sglang/pull/52616) merged December 19 at 23:58 Beijing time. Measurements are contributor-reported. This analysis checks the implementation and works through an example; it is not a hardware rerun.

**Once the collective delivers the KV, there is no inherent need to copy all the rows again.** For an eligible single-request Ascend Extend, sparse attention can translate logical top-k token positions into physical rows in the all-gather buffer. That removes a local reorder of the history, not the network gather or any selected tokens. The first deployment candidate is a very long cached prefix extended by one request, not the general mixed-traffic workload.

## 1. Rewrite the pick list instead of repacking the shelves

Extend computes a new run of tokens on top of an existing prefix. DCP (Decode Context Parallel) shards historical KV across ranks by position; during an Extend, each device still has to gather the prefix it needs.

The catch is that the two sides use different coordinates. The sparse indexer emits top-k as **logical positions in the request**, while the collective hands back **physical rows in transport order**. The old path restores the prefix to token order and then looks up logical positions. The new path does the reverse: it keeps the post-gather layout and only swaps the integers used for the lookup into physical row numbers. The indexer's choices don't change; reuse paths that need original positions keep using the logical indices.

![Both paths gather the same prefix across ranks; the old path reorders the tensor, and the new one translates indices]({{ '/assets/en/dcp-packed-kv-index-remap.svg' | relative_url }})

Take two ranks, an interleave of two tokens and a prefix of seven. Rank 0 holds `0,1,4,5`, rank 1 holds `2,3,6`, padded with one row. For one gather the buffer is `[0,1,4,5 | 2,3,6,pad]`. Logical top-k `[1,3,6,7,-1]` becomes physical `[1,5,6,8,-1]`: the new token at position 7 starts at row 8, after the padded collective output. The sentinel must stay `-1` rather than accidentally selecting a row.

Cut each rank’s four rows into two chunks and the layout becomes `[0,1 | 2,3 | 4,5 | 6,pad]`, so the same top-k becomes `[1,3,6,8,-1]`. That example happens to restore most positions; chunking is not sorting. For position p, the block is floor(p/B), its owner is block mod C, and the local row is floor(block/C) × B + p mod B. A single gather adds rank × send rows. With multiple chunks, addressing goes chunk, then rank, then row within the chunk, and the last chunk absorbs the remainder. An independent per-position reference in the patch checks the mapping. This is an illustrative example, not a benchmark. [Merged code](https://github.com/sgl-project/sglang/blob/32d8486197eada4442025dd763742e60ef16fae9/python/sglang/srt/layers/dcp/layout.py)

## 2. Three different bills

- **Local memory traffic.** Copying S bytes of useful KV into a second buffer costs at least S bytes of reads plus S bytes of writes for the reorder alone. Address translation scales with query count and k, not with KV row width times the whole prefix. A long history and thin extend are favorable. Do not multiply the scratch footprint by layer count and call it measured bytes; buffers can be reused, and padding and kernels affect traffic.
- **Exposed wait.** The patch primes the first layer and overlaps later gathers with current-layer work. Chunking gives compute opportunities between collective launches. It does not remove network bytes, and additional launches have a cost. HCCL blocking waits preclude carrying over the same prefetch benefit.
- **Memory capacity.** The old reorder buffer disappears, but two alternating prefetch slots, transient space and communication still need a budget. The implementation reserves runtime space before sizing the KV pool. Use the measured usable KV slots, not the deleted buffer size, for capacity estimates.

## 3. What the 216 ms is and is not

| Contributor result, GLM-5.2 / Ascend A3 / DCP16 / 972k | Interpretation |
|---|---|
| About 216 ms of KV reorder per forward removed | One component disappears; no matched percent improvement in TTFT or full forward |
| About 1.04 GiB reorder scratch per rank removed | Not 1.04 GiB more net usable KV |
| KV-pool write latency 5.4→0.005 ms | A write metric, not cross-rank gather or time to first token |
| Peak 49.90 GiB against about 51.7 GiB limit | About 1.8 GiB of headroom in that setup; not additional cache capacity |

The patch contains tests for layout, sentinels, fallback, chunk completion and memory reservation. Coverage is not independent validation of serving quality. Multi-request batches, short prefixes, extends that need extra cropping and FP8 KV are not supported by the result; CUDA behavior is unchanged. Do not infer that other users’ queueing drops by the local time saved on one 972k request.

## 4. When should it become the default?

Hold checkpoint, DCP, precision, prefix hits and request timing fixed. Measure the old path, then use controlled arms for remap, prefetch and chunking. Meter local reorder, exposed collective wait, high-water mark and actual KV slots. Compare the retrieved rows and first-step logits against the same logical top-k, including cropping and padded tails. Finally, mix short requests with long cached histories and record admission into the new path and correct completions satisfying both first-token and intertoken SLOs. **Only the final comparison determines whether to change the serving default.** If the gain is confined to concurrency one, use it for the long-request path rather than downsizing the network.
