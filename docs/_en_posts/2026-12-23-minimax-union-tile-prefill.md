---
title: "Why can sparse attention be faster with dense matmul?"
date: 2026-12-23T05:35:00+08:00
summary: "A closer look at MiniMax-M3.1-Flash's H200 union-tile prefill, the cost of widening history and the decode interference trade-off."
section: explainer
label: "Sparse attention"
tags: ["MiniMax","H200","SGLang","Inference"]
demo: false
permalink: /en/2026/12/23/minimax-union-tile-prefill/
translated_on: '2026-12-26'
source_sha256: 2faa612b0b2a0b7316cfeb9d6f34599c6c92abc2aebb3bce9d774c86b2d479f6
sources:
  - title: "SGLang #55242 serving integration"
    url: "https://github.com/sgl-project/sglang/pull/55242"
  - title: "SGLang #55234 selection and block unions"
    url: "https://github.com/sgl-project/sglang/pull/55234"
  - title: "SGLang #55236 dense paths"
    url: "https://github.com/sgl-project/sglang/pull/55236"
  - title: "Plan and workspace at exact merged commit"
    url: "https://github.com/sgl-project/sglang/blob/f044fe7574f97ed2c89eedfa9eeb384276f30853/python/sglang/kernels/ops/attention/minimax_sparse/prefill/union_tile_fp8_sm90.py"
  - title: "SGLang #55244 follow-up proposal (unmerged at cutoff)"
    url: "https://github.com/sgl-project/sglang/pull/55244"
editorial_version: v2
last_modified_at: '2026-12-26'
---

Dense Tensor Core math now handles sparse attention in MiniMax-M3.1-Flash on H200: the union of KV blocks selected by eight neighboring query tokens feeds 64 query-head rows, each token still using its own mask. [SGLang #55242](https://github.com/sgl-project/sglang/pull/55242), merged December 22 at 08:45 Beijing time, brings the path to serving. In the author's 8×H200 comparison, the C=1 first-token wait for a 128K prompt fell from 6.821 to 4.329 seconds. TPOT on mixed 32K prompts fell too, with virtually unchanged decode-only step times. **The full KV context must first be widened, a cost that a short suffix may struggle to justify.**

The focus is **actual KV reads and matrix shapes among nearby queries within a layer**, leaving the model and scores from different layers intact. Earlier coverage of [MiniMax MSA2 index phase analysis]({{ '/en/2026/12/08/minimax-msa2-index-phase-blind-spots/' | relative_url }}) examined candidate selection correctness, and [DeepSeek cross-layer candidate reuse]({{ '/en/2026/12/21/hopper-deepseek-verification-candidate-reuse/' | relative_url }}) covered shared column IDs across four layers. Sources for this analysis are checked through December 23, 2026, 05:35 Beijing time, with performance based on contributor measurements in lieu of a separate hardware rerun.

## 1. Eight tokens can share their sixteen chosen blocks

Each token in this Hopper configuration has eight Q heads, one shared KV head and head dimension 128. Main K/V and index K use FP8 e4m3 storage, while both Q inputs use BF16. A sparse block spans 128 tokens (one page); the indexer chooses fifteen non-local blocks plus the query's local block for sixteen altogether, taking every visible block if there are at most sixteen. Index scoring runs independently of main attention scoring.

![Union of eight rows, independent membership masks and shared KV load]({{ '/assets/en/minimax-union-tile-prefill.svg' | relative_url }})

The figure simplifies the per-row limit of sixteen to four for readability. [#55234](https://github.com/sgl-project/sglang/pull/55234) scores blocks for each row and sets a bitmap; the last row compacts it into sorted block IDs and a per-block 8-bit membership mask before clearing the bitmap. A separate union kernel handles longer lists. Block 7, for example, carries mask 0x55: it belongs to query rows 0, 2, 4 and 6, remaining invisible to other rows even though they share the same load.

[#55236](https://github.com/sgl-project/sglang/pull/55236) adds actual attention, widening main K/V from FP8 to FP16 into a contiguous workspace at logical positions, with 8 tokens × 8 heads = 64 Q rows forming a tile. TMA feeds each union K/V block into the operands in chunks of 64 keys. Following QK, the kernel applies membership and per-row causal masks, then independent softmax and V for each result. Q converts from BF16 to FP16 and softmax uses FP32 intermediate accumulation. **KV storage uses FP8; this attention matmul takes a different path from FP8 execution.** Some extra matrix cells buy regular shapes and shared loads.

## 2. More overlap buys more reuse

Suppose eight rows pick sixteen full blocks apiece, ignoring causality, cache hits and alignment: 8×16=128 token-block relationships and union size U between 16 and 128. Main K+V takes 2×128×128=32 KiB per FP8 block and 64 KiB in FP16; the table tracks **illustrative logical payload and matrix work**, with actual HBM traffic left to measurement.

| Union size across eight rows | U | Old per-token logical reads (FP8) | New attention logical reads (FP16) | Full-tile matrix work / selected-only work |
| --- | ---: | ---: | ---: | ---: |
| Full overlap | 16 | 4 MiB | 1 MiB | 1.00× |
| Intermediate scenario | 64 | 4 MiB | 4 MiB | 4.00× |
| Completely disjoint | 128 | 4 MiB | 8 MiB | 8.00× |

The last column is U/16: U=16 gives 64×128×128×4×16 ≈ 67.1 MFLOPs (QK and PV at two FLOPs per multiply-add), U=128 roughly 536.9 MFLOPs. The kernel may skip part of its last block. The old path may reuse via L2 or other implementation details. Add the still-unaccounted full-context widening reads and writes, and the illustrative fourfold logical-read difference falls short of an actual HBM traffic reduction or MFU figure—overlap and shape determine the returns.

## 3. A long history needs enough fresh tokens

The merged [union_tile_fp8_plan](https://github.com/sgl-project/sglang/blob/f044fe7574f97ed2c89eedfa9eeb384276f30853/python/sglang/kernels/ops/attention/minimax_sparse/prefill/union_tile_fp8_sm90.py) decides solely from batch metadata. Define T as total new tokens, B as requests, L as the longest total context in the batch (new suffix included), D=B×ceil(L/128)×128 as the upper bound on reserved dense KV rows and S as device SM count; the dense branch requires:

- D ≤ 262,144;
- and either (T ≥ 4S and 8D/T ≤ 256) or D/T ≤ 4.

262,144 limits total dense buffer rows; separate context coverage in code reaches 2,048 blocks. Reported verification extends only to about 140K and leaves other 256K workloads untested. Eight is the tile's token count. Consider one request:

| Shape | T | D | 8D/T | Decision |
| --- | ---: | ---: | ---: | --- |
| 8000 new tokens, no history | 8000 | 8064 | 8.06 | Widening small relative to new tokens |
| 8000 new tokens, 131072 history | 8000 | 139136 | 139.14 | Within 256-row threshold; must still satisfy SM wave condition |
| 200 new tokens, 16384 history | 200 | 16640 | 665.60 | Fails gate, generic fallback |

The code's workspace capacity implies K and V each reserve 262144×128×2=64 MiB, **128 MiB in total**. Each workspace instance reserves that fixed main-KV scratch portion, sharing the 128 MiB across layers, with scores, unions, masks, other scratch and the original KV cache additional. Reservation also constrains admission.

SM90, the head layout above, 128-token pages, unit scales and further conditions gate serving; BF16 KV, non-unit scales, MSA prefill, HiSparse and deterministic mode fall back. That last safeguard matters because different batch neighbors can trigger different kernels, altering low bits of BF16 outputs and making the fallback useful.

## 4. Sixfold kernel gains shrink at the service boundary

#55242 reports medians of 20 cold-L2 trials on H200, timing both indexing and attention for one layer rather than isolating matmul.

| New tokens @ cached prefix | Old path μs | New path μs |
| --- | ---: | ---: |
| 8000 @ 0 | 1915 | 243 |
| 8000 @ 131072 | 4958 | 809 |
| 4 requests, 8192 total tokens | 1625 | 192 |
| 8 chat prompts | 568 | 59 |
| 200 @ 16384 | 459 | 459 (fallback) |

The authors compared serving on eight H200s with TP8, the same checkpoint, official Balanced recipe and FP8 KV, warming caches before two interleaved launches per arm and taking medians. They used baseline f0707d2d2e, measured PR f583245eb2 and later merged f044fe7574. The one-layer table predates that revision.

| Concurrency one, prompt length | Old TTFT | New TTFT | Reduction |
| --- | ---: | ---: | ---: |
| 1K | 74.5 ms | 66.7 ms | 10.4% |
| 8K | 269.3 ms | 206.1 ms | 23.5% |
| 32K | 1043.5 ms | 775.8 ms | 25.7% |
| 128K | 6820.9 ms | 4328.6 ms | 36.5% |

The 6.13× at 8000@131072 describes a different shape than 128K serving. Illustratively, if the sped-up segment took 45% of the old critical path and everything else stayed fixed, total time would be 0.55+0.45/6.13=0.6234, a roughly 37.7% reduction. Deriving the true attention share requires matched stage timings, beyond this Amdahl calculation.

At C=64 with simultaneous 32K prompts, TPOT dropped from 208.45 to 149.00 ms (28.5%), yet pure chat decode step times at C=1–64 moved only −0.2% to +0.2%. The PR **leaves the decode kernel unchanged**. As discussed in our earlier local append-prefill analysis, prefill can delay streams; shortening other requests' prefill frees the shared device sooner for existing streams, without accelerating pure decode compute.

## 5. Short turns need their own validation

At the cutoff [#55244](https://github.com/sgl-project/sglang/pull/55244) remained unmerged: the proposal converts only selected FP8 pages to FP16 in registers while reading, splitting and merging work when too few tiles are available. A separate single-layer test reports 200@16K dropping from 463 to 62 μs (a different experiment from the 459 μs baseline above). More directly, a cached 16K prefix plus 200 new tokens at C1 cuts TTFT from the #55242 path's 60.1 to 35.2 ms, results outside today's merged main.

Numerical checks in #55236 require top-k agreement on rows without exact ties and atol 8e-3 / rtol 1.6e-2 against FP32 reference attention. #55242's final tests demand bitwise equality for fallback and tolerance-based comparisons for the fused path. Full-service GSM8K with 1319 questions per launch gave 95.75% / 95.83% before and 96.29% / 96.06% after. Equivalence on all long rows, tied scores and real tasks still needs establishing.

I'd test four workloads: long fresh input, short suffix over long cached history, high-/low-overlap queries, pure decode versus mixed prefill/decode. Fix weights, output budget, precision and memory budget. Interleave tests and collect TTFT/TPOT P95/P99, distribution of U, actual widening read/write bytes, workspace, fallback fraction, SM activity and correct results, counting useful output under joint latency thresholds. **History length drives the full-context widening bill; how many tokens need the same pages drives tile reuse.** Multi-turn agent workloads can push those in opposite directions.
