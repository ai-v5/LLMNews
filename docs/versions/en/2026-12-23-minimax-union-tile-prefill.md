---
title: "Why can sparse attention be faster with dense matmul?"
date: 2026-12-23T05:35:00+08:00
summary: "A closer look at MiniMax-M3.1-Flash's H200 union-tile prefill, the cost of widening history and the decode interference trade-off."
section: explainer
label: "Sparse attention"
tags: ["MiniMax","H200","SGLang","Inference"]
demo: false
permalink: /en/2026/12/23/minimax-union-tile-prefill/v1/
translated_on: "2026-12-23"
source_sha256: e4760425ad89e46007564afa530a26e6455c7eff5bbe58e355c0a6ba316f0034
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
layout: post
lang: en
version_of: /en/2026/12/23/minimax-union-tile-prefill/
alternate: /2026/12/23/minimax-union-tile-prefill/v1/
---

Sparse attention does not always need sparse matrix multiplication. A new H200 path for MiniMax-M3.1-Flash takes the union of KV blocks selected by eight neighboring query tokens, then shares block reads across 64 query-head rows of dense Tensor Core computation while keeping each token's own mask. [SGLang #55242](https://github.com/sgl-project/sglang/pull/55242), merged December 22 at 08:45 Beijing time, integrates this path into serving. In an author-reported 8×H200 comparison, C=1 time to first token for a 128K prompt fell from 6.821 to 4.329 seconds. TPOT on mixed 32K prompts fell too, while decode-only step time hardly changed. **Widening the entire KV context must pay for itself; a short new suffix may not qualify.**

Sources checked through December 23, 2026, 05:35 Beijing time. No independent hardware rerun. The earlier [MiniMax MSA2 index phase analysis]({{ '/en/2026/12/08/minimax-msa2-index-phase-blind-spots/' | relative_url }}) examined whether the correct candidates were selected; [DeepSeek cross-layer candidate reuse]({{ '/en/2026/12/21/hopper-deepseek-verification-candidate-reuse/' | relative_url }}) examined shared column IDs across four layers. Here the subject is **actual KV reads and matrix shapes across nearby query tokens of the same layer**, not modifying the model or sharing scores across layers.

## 1. Why not load the sixteen selected blocks separately for each of eight tokens?

In this Hopper configuration, each token has eight Q heads sharing one KV head, head dimension 128. Main K/V and index K are stored in FP8 e4m3; Q and index Q inputs are BF16. A sparse block is 128 tokens, one page. The indexer selects fifteen non-local blocks plus the query's own local block, sixteen in total, or all visible blocks if there are no more than sixteen. Index scores and the main attention scores are different data paths.

![Union of eight rows, independent membership masks and shared KV load]({{ '/assets/en/minimax-union-tile-prefill.svg' | relative_url }})

For readability, the figure shows only four blocks per row; the actual limit is sixteen. [#55234](https://github.com/sgl-project/sglang/pull/55234) computes per-row index scores and sets a bitmap. The last row compacts it into sorted block IDs and 8-bit membership masks per block, then clears the bitmap. Longer block lists use a separate union kernel. Block 7 in the figure has mask 0x55, meaning query rows 0, 2, 4 and 6 selected it; the other rows cannot see it merely because the load is shared.

[#55236](https://github.com/sgl-project/sglang/pull/55236) adds attention: main K/V is widened from FP8 to FP16 and written to a contiguous workspace indexed by logical position. A tile has 8 tokens × 8 heads = 64 Q rows. TMA transfers each union K/V block in chunks of 64 keys into the computation operands. After QK, membership and per-row causal masks apply, then independent softmax and V produce each result. BF16 Q is converted to FP16 in this kernel; softmax intermediates accumulate in FP32. **FP8 KV storage is not FP8 attention matmul execution.** This trades some unused matrix cells for regular shapes and shared data loads.

## 2. What can overlapping block selections save?

Assume eight rows each select sixteen full blocks, ignoring causality, cache hits and alignment. There are 8×16=128 token-block relationships. Union size U ranges from 16 to 128. Each block contains 2×128×128=32 KiB of main K+V in FP8, or 64 KiB widened to FP16. These are **illustrative logical payload and matrix work estimates**, not measured HBM traffic.

| Union size across eight rows | U | Old per-token logical reads (FP8) | New attention logical reads (FP16) | Full-tile matrix work / selected-only work |
| --- | ---: | ---: | ---: | ---: |
| Full overlap | 16 | 4 MiB | 1 MiB | 1.00× |
| Intermediate scenario | 64 | 4 MiB | 4 MiB | 4.00× |
| Completely disjoint | 128 | 4 MiB | 8 MiB | 8.00× |

The last column is U/16. At U=16, 64×128×128×4×16 ≈ 67.1 MFLOPs (QK and PV, two FLOPs per multiply-add); at U=128, approximately 536.9 MFLOPs. The actual kernel may skip part of the last block, and the old path may reuse data via L2 or other implementation details. These figures exclude the full-context widening reads and writes. They cannot establish a fourfold HBM traffic reduction or an MFU value; they explain why overlap and shape matter.

## 3. When is widening the whole history worthwhile?

The merged [union_tile_fp8_plan](https://github.com/sgl-project/sglang/blob/f044fe7574f97ed2c89eedfa9eeb384276f30853/python/sglang/kernels/ops/attention/minimax_sparse/prefill/union_tile_fp8_sm90.py) uses batch metadata. Let T be the total new tokens, B the number of requests, L the longest total context in the batch (including the new suffix), D=B×ceil(L/128)×128 the upper bound of reserved dense KV rows, and S the device SM count. The dense branch requires:

- D ≤ 262,144;
- and either (T ≥ 4S and 8D/T ≤ 256) or D/T ≤ 4.

262,144 is the total dense buffer row limit. The code separately supports a coverage bound of 2,048 context blocks, but the authors report verification only to about 140K, not every possible 256K workload. Eight is the number of tokens per tile. Examples for one request:

| Shape | T | D | 8D/T | Decision |
| --- | ---: | ---: | ---: | --- |
| 8000 new tokens, no history | 8000 | 8064 | 8.06 | Widening small relative to new tokens |
| 8000 new tokens, 131072 history | 8000 | 139136 | 139.14 | Within 256-row threshold; must still satisfy SM wave condition |
| 200 new tokens, 16384 history | 200 | 16640 | 665.60 | Fails gate, generic fallback |

From workspace capacity in code, K and V each reserve 262144×128×2=64 MiB, **128 MiB in total**. This is the fixed main-KV scratch portion per instance of that workspace, shared across layers; not 128 MiB per layer. Scores, unions, masks, other scratch and the original KV cache are additional. Admission also depends on the reserved workspace.

The serving gate requires SM90, the head layout above, 128-token pages, unit scales and other conditions. BF16 KV, non-unit scales, MSA prefill, HiSparse and deterministic mode fall back. The last condition matters: different batch neighbors may select different kernels and change low bits of BF16 outputs. Fallbacks are not simply unnecessary overhead.

## 4. What remains of a sixfold kernel gain in serving?

#55242 reports H200 one-layer measurements, cold L2, median of 20 trials. They include both indexing and attention, not just matmul.

| New tokens @ cached prefix | Old path μs | New path μs |
| --- | ---: | ---: |
| 8000 @ 0 | 1915 | 243 |
| 8000 @ 131072 | 4958 | 809 |
| 4 requests, 8192 total tokens | 1625 | 192 |
| 8 chat prompts | 568 | 59 |
| 200 @ 16384 | 459 | 459 (fallback) |

Serving comparison used eight H200s, TP8, same checkpoint, official Balanced recipe and FP8 KV; warm cache, two interleaved launches per arm, and medians. Baseline f0707d2d2e, measured PR f583245eb2, later merged f044fe7574. The single-layer table is from an earlier revision.

| Concurrency one, prompt length | Old TTFT | New TTFT | Reduction |
| --- | ---: | ---: | ---: |
| 1K | 74.5 ms | 66.7 ms | 10.4% |
| 8K | 269.3 ms | 206.1 ms | 23.5% |
| 32K | 1043.5 ms | 775.8 ms | 25.7% |
| 128K | 6820.9 ms | 4328.6 ms | 36.5% |

The 6.13× at 8000@131072 and 128K serving are not identical shapes. As an illustrative Amdahl calculation, if a segment took 45% of the old critical path and everything else stayed fixed, total time would be 0.55+0.45/6.13=0.6234, a roughly 37.7% reduction. Do not invert the serving reduction to infer actual attention share; that needs matched stage timings.

Another useful counterexample: at C=64 with 32K prompts submitted simultaneously, TPOT fell from 208.45 to 149.00 ms (28.5%). Decode-only chat step time at C=1–64 changed by only −0.2% to +0.2%. The PR **does not change the decode kernel**. Other requests finish prefill sooner, reducing interference for requests already generating. We previously discussed local append-prefill potentially slowing streaming; here the interference on the shared device is reduced, not pure decode compute accelerated.

## 5. Short turns are not solved yet, and validation still matters

At the cutoff, [#55244](https://github.com/sgl-project/sglang/pull/55244) was still unmerged. It attempts to convert selected FP8 pages to FP16 in registers while reading rather than widening the full context; when tiles are scarce, work is split and merged. In a different single-layer experiment, the author reports 200@16K moving from 463 to 62 μs (not the 459 μs baseline above). More directly, adding 200 tokens to a cached 16K prefix at C1 moves TTFT from the #55242 tier's 60.1 to 35.2 ms. This is not today's merged main result.

For numerical correctness, #55236 requires top-k agreement on tie-free rows and uses atol 8e-3 / rtol 1.6e-2 against FP32 attention reference. In #55242, final tests require bitwise-equivalent fallback outputs; fused paths still use tolerance comparisons. Full-service GSM8K, 1319 questions per launch, reports 95.75% / 95.83% before and 96.29% / 96.06% after. These numbers do not establish equivalence on all long rows, tied scores or real tasks.

I would test four workloads: long fresh input; short suffix with long cached history; high-/low-overlap queries; pure decode versus mixed prefill/decode. Hold weights, output budget, precision and memory budget fixed, interleave comparisons, report TTFT/TPOT P95/P99, distribution of U, actual widening read/write bytes, workspace, fallback fraction, SM activity and correct results, and measure useful output meeting joint latency thresholds. **Full-history widening costs depend on retained history; tile reuse benefits depend on how many tokens want the same pages.** On multi-turn agent workloads these can move in opposite directions.
