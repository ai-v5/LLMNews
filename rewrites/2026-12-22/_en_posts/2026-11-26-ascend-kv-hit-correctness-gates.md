---
layout: post
title: "Why a Model Still Answers Wrong After a KV Cache Hit: Three Correctness Gates in vLLM-Ascend"
date: 2026-11-26T05:30:00+08:00
last_modified_at: "2026-12-22"
summary: "A breakdown of three independent fixes—grouped prefix restoration in AscendStore, PP segment reordering in Mooncake, and sliding-window replay under PCP—plus a launch acceptance matrix that counts only correct results toward goodput."
section: explainer
label: "Inference systems and cache correctness"
tags: ["vLLM-Ascend","AscendStore","Mooncake","KV cache","PCP","Prefill/decode disaggregation"]
demo: false
sources:
  - title: "vLLM-Ascend #21167: Fine-grained prefix restoration in AscendStore"
    url: "https://github.com/vllm-project/vllm-ascend/pull/21167"
  - title: "vLLM-Ascend #18476: Mooncake cache-group selection and PP reordering"
    url: "https://github.com/vllm-project/vllm-ascend/pull/18476"
  - title: "vLLM-Ascend #22453: Prefix-hit replay under PCP"
    url: "https://github.com/vllm-project/vllm-ascend/pull/22453"
  - title: "Independent A2 validation of PCP and explanation of padding"
    url: "https://github.com/vllm-project/vllm-ascend/pull/22453#issuecomment-7011095432"
permalink: /en/2026/11/26/ascend-kv-hit-correctness-gates/
translated_on: "2026-12-22"
source_sha256: "289eb1194356ca176440b43091b0987d2f456e0047ba9857e2ab1100bd8054d5"
---

A cache reports a hit, the connector receives bytes, HTTP returns 200—and the model still gives the wrong answer or emits zero useful tokens. **A hit only locates a candidate prefix. Correct reuse needs three conditions to hold together: the same logical prefix is restored, it lands in a layout the receiver can read, and every rank consumes it under one consistent parallel replay plan.**

In the 24 hours before November 26 at 05:30 Beijing time, three independent changes merged into vLLM-Ascend mainline across different models, topologies, and experiments. Together they close those three gaps. When cutting a release or syncing a branch, check directly against the merge commits below.

| November 25, Beijing time | Mainline change | Confirmed merge commit |
| --- | --- | --- |
| 20:31:16 | Fine-grained AscendStore prefix restoration | [`a5df188`](https://github.com/vllm-project/vllm-ascend/commit/a5df1888be2e244e2178cef76c67859cdd9d4c8a) |
| 21:26:22 | Mooncake cache-group selection and PP reordering | [`c19e26d`](https://github.com/vllm-project/vllm-ascend/commit/c19e26d320566fb0a2f204da8c2fc8ba38dd0e8c) |
| 21:40:02 | PCP sliding-window prefix replay | [`0f63cfa`](https://github.com/vllm-project/vllm-ascend/commit/0f63cfa1a52225f301ffd4a335b8daa3028c283f) |

Our [earlier continuous-prefix offload piece]({{ '/en/2026/11/23/vllm-kv-contiguous-prefix-offload/' | relative_url }}) covered how to retain more reusable contiguous prefix. This post takes the next step: once a prefix is found, how do you make sure downstream computation consumes it cleanly?

## Gate 1: Logical match position, physical page, and restorable state are three different things

Hybrid models that pair attention with Mamba-like recurrent state hit granularity traps easily during prefix recovery. Attention can read K/V for a logical prefix straight out of physical pages, while recurrent state needs a matching checkpoint. Even if attention hits further forward, a request has to fall back to the earlier common position whenever another state group can only recover there.

[AscendStore #21167](https://github.com/vllm-project/vllm-ascend/pull/21167) uses exact storage hash keys with the core cache manager on the bulk path to find the common prefix recoverable across all groups, factoring in local HBM hits and speculative replay. During loading, each group carries its own end key: attention restores physical pages and Mamba restores exact checkpoints. Checkpoint blocks stay pinned until the bulk save finishes so state is never freed early. On roles that need EAGLE replay, every Mamba group aligns to the scheduler's shared checkpoint boundary.

So the 64 in `--prefix-match-unit 64` sets logical matching granularity. Physical pages keep their original size, transfers can carry sizes other than 64 tokens, and landing inside a page still requires an actual recurrent checkpoint at that spot.

| Qwen3.5-35B-A3B; MRv2, MTP, APC; PMU=64 | HBM-only / external-only restore positions | 64-token continuations across both paths | Positions matching cold exactly |
| --- | --- | --- | --- |
| Memcache bulk, Mooncake bulk; mixed TP2/DP1 | Both 2,112 / 2,176 / 2,240 | Identical at all three | 2,176 / 2,240 |
| Memcache bulk, Mooncake bulk; P/D TP2/DP1 per role | Both 2,112 / 2,176 / 2,240 | Identical at all three | 2,112 |

These numbers come from author-reported checks on targeted requests. Look closely at the rightmost column: mixed deployment diverged from cold at 2,112, whereas P/D diverged from cold at 2,176 and 2,240—even though both cache restore paths produced identical 64-token continuations at all three positions. I would always keep cold runs as a mandatory baseline when testing recovery; comparing only two cache paths misses shared drift. Separately, Mooncake's public GPQA run recorded zero cache hits, and without PMU set the Mooncake P/D sample stopped during HIXL initialization, leaving fixed-granularity P/D comparison data still open.

## Gate 2: Received bytes still have to reach Decode's own layout

When P (prefill) and D (decode) shard KV heads differently, bytes arrive at Decode in transfer layout and need reordering before attention runs. [Mooncake #18476](https://github.com/vllm-project/vllm-ascend/pull/18476) fixed two independent receiver-side bugs:

- **Pick the right group.** Intersect registered transfer group names and indices with the current layer set. Parsing layer numbers alone can mix a single-tensor index cache into a two-tensor K/V group or drop a renumbered draft cache.
- **Collect every segment.** For a given request and CP shard, different P PP stages contribute different layers. The old code overwrote pending reorder descriptors, leaving as little as the final segment behind. The fix accumulates descriptors under a lock, waits until all pulls complete, consumes them once, and keeps cleanup on failure. HTTP 200 confirms bytes arrived, yet un-reordered layers still corrupt the output.

The public reproduction runs P TP4/PP4 → D TP2/PP1 with DP16 on D. Differing TP/head sharding is what triggers KV-head reordering here; PP4→PP1 alone would not necessarily force it. In the author's November 18 functional run on A3, fixing group selection alone got 12/20 requests right, and adding segment accumulation lifted that to 20/20. Paired cold-cache P/D and local-prefill checks passed 4/4. That 40-percentage-point jump on 20 functional requests confirms both root causes are fixed; production accuracy gains need real-traffic measurement. After the November 25 rebase, 34 targeted CPU regressions passed (covering all 24 PP4 registration orders). Pairing that with a follow-up NPU performance run will close the loop.

## Gate 3: Every PCP rank must run the same valid replay plan

Bounded sliding-window replay in DeepSeek-V4.1-Flash recomputes only part of the history. With prefix caching and `--swa-bounded-replay` enabled, the author hit EOS-only outputs on some warm hits when PCP (prefill context parallelism) exceeded 1, while cold requests and PCP1 stayed healthy. [PCP #22453](https://github.com/vllm-project/vllm-ascend/pull/22453) traced the bug to a direct scope mismatch: **comparing 128 globally retained rows against roughly 30 rank-local padded rows**.

That comparison kicked PCP8 hits off the compact replay path, forcing middle layers onto ordinary replay boundaries. The fix moves the decision to a global condition: cached requests that genuinely need trimming take compact replay, while cold requests still take it only when it saves rows. Every rank follows that same global choice.

| Hardware validation | Result | Coverage |
| --- | --- | --- |
| Author: 16×910B2C, TP1/DP2/PCP8/EP16 | 8K warm hit stopped returning EOS-only and recovered expected content with punctuation differing from cold; 32K warm token IDs matched cold | Server limit set to 1M; tests covered 8K and 32K; throughput unmeasured |
| Independent reviewer: 8×910B3, single engine PCP8/EP8, W4A8, 15,092-token targeted request | EOS-only across two warm hits dropped from 2/2 to 0/2; cold IDs matched before and after the fix | Single engine ruled out DP rerouting; some warm outputs differed token-for-token from cold |

Correctness comes with a compute cost here. Current compact PCP replay pads every rank to the globally retained width. In the reviewer's case, middle layers 21–39 grew from about 30 rows/rank on the buggy path to about 128 rows/rank—a ~4.27× jump in nominal shape. Because 4.27× measures tensor shape expansion in that sample, measure effective FLOPs, step time, and end-to-end latency on rollout traffic to price the trade-off accurately. In the [scope notes](https://github.com/vllm-project/vllm-ascend/pull/22453#issuecomment-7011095432), the reviewer flagged a follow-up optimization: pad ranks to the global maximum of local retained rows instead of the global sum. That idea was left out of this merge and needs benchmarks covering the extra collective, graph-shape adaptation, and position-mapping costs.

## Launch acceptance: Lock down correctness before counting goodput

Putting all three fixes side by side yields a straightforward acceptance plan: split checks into four stages along the data lifecycle, change one variable at a time, and keep the same request denominator across modes.

| Check target | Suggested comparisons | Required evidence |
| --- | --- | --- |
| Logical restoration | cold / HBM-only / external-only; probe 63/64/65 around PMU and physical page boundaries; test MTP on and off separately | Actual hit source, each group's end key, common restored token range, recurrent checkpoint |
| Layout delivery | Matching vs. differing TP; multiple valid PP arrival orders; concurrent requests with CP shards | Reordered groups, layer segments and shards, completion signal; per-rank checksums against canonical layout where feasible |
| Replay consumption | PCP1 vs. PCP8; pin the same warm request to the engine holding its cache; enable bounded replay and MTP one by one | Per-rank window positions, owners, valid/padded row counts, raw token IDs, finish reason, and task outcome |
| End-to-end acceptance | Hold weights, dtype, sampling, input/arrival pattern, and seed fixed; use deterministic checks where supported, task criteria otherwise | Total attempts, verified hits, valid, invalid, and timeout counts per mode; count EOS-only as failure |

Use one primary metric: **accepted-request goodput = requests returning correct content within the target TTFT/end-to-end latency SLO ÷ the same wall-clock window**. Report valid-request p95/p99 right next to invalid, error, and timeout counts over all attempts; dropping failures before quoting p99 inflates service capacity. Keep hit rate, transferred bytes, and HTTP success rate as stage counters—they answer whether a candidate matched, whether bytes landed, and whether the protocol responded.

Put the sequence straight into your logs: **candidate hit → same logical prefix → consumable destination layout → consistent replay across ranks → correct result**. Instrumenting each gate separately makes it obvious where a slow or wrong request broke down, and shows what each cache hit actually saved.
