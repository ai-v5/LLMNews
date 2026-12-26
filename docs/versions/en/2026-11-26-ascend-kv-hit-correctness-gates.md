---
layout: post
title: "Why can a model answer incorrectly after a KV cache hit? Three correctness checks in vLLM-Ascend"
date: 2026-11-26T05:30:00+08:00
last_modified_at: "2026-11-26"
summary: "Three independent fixes cover grouped prefix restoration in AscendStore, PP segment reordering in Mooncake and sliding-window replay under PCP. An acceptance matrix counts hits toward goodput only when they yield correct results."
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
permalink: /en/2026/11/26/ascend-kv-hit-correctness-gates/v1/
translated_on: "2026-12-03"
source_sha256: bd491d708ef6188c871f10af8b6cacdc69aca4e908efa8425b44551d58a58dfa
lang: en
version_of: /en/2026/11/26/ascend-kv-hit-correctness-gates/
alternate: /2026/11/26/ascend-kv-hit-correctness-gates/v1/
---

A cache can report a hit, a connector can receive bytes and HTTP can return 200, yet the model may answer incorrectly or generate no useful tokens. **A hit identifies a candidate. Correct reuse requires restoring the same logical prefix, converting it into a layout the receiver can read, and consuming it under the correct parallel execution plan.**

In the 24 hours through **November 26 at 05:30 Beijing time**, three independent vLLM-Ascend changes landed upstream. They show why these conditions need separate checks. The models, topologies and experiments differed. The three reports do not present a joint validation on a single configuration. They also do not establish that a particular stable release includes all three fixes.

| November 25, Beijing time | Mainline change | Confirmed merge commit |
| --- | --- | --- |
| 20:31:16 | Fine-grained AscendStore prefix restoration | [`a5df188`](https://github.com/vllm-project/vllm-ascend/commit/a5df1888be2e244e2178cef76c67859cdd9d4c8a) |
| 21:26:22 | Mooncake cache-group selection and PP reordering | [`c19e26d`](https://github.com/vllm-project/vllm-ascend/commit/c19e26d320566fb0a2f204da8c2fc8ba38dd0e8c) |
| 21:40:02 | PCP sliding-window prefix replay | [`0f63cfa`](https://github.com/vllm-project/vllm-ascend/commit/0f63cfa1a52225f301ffd4a335b8daa3028c283f) |

Our [earlier continuous-prefix offload analysis]({{ '/en/2026/11/23/vllm-kv-contiguous-prefix-offload/' | relative_url }}) examined how to **retain more reusable contiguous prefix**. Here the question is how to prove a discovered prefix **can be correctly consumed by later computation**.

## 1. A logical match position, a physical page and a restorable state are different things

In a model combining attention and Mamba-like recurrent state, attention can read K/V covering a logical prefix from physical pages. Recurrent state also needs a corresponding checkpoint. A long attention hit cannot authorize the whole request to resume there if another group's state can only be recovered at an earlier position.

The bulk path in [AscendStore #21167](https://github.com/vllm-project/vllm-ascend/pull/21167) uses exact storage hash keys and the core cache manager to find a prefix recoverable across groups, accounting for the prefix already hit in local HBM and speculative replay. The load path includes each group's end key. Attention restores physical pages and Mamba restores an exact checkpoint. Checkpoint blocks remain pinned until bulk save completes to prevent premature release. For roles requiring EAGLE replay, all Mamba groups follow the scheduler's common checkpoint boundary.

In `--prefix-match-unit 64`, **64 is the logical matching granularity**. Transfer size need not be exactly 64 tokens. Matching inside a page neither splits the physical page nor guarantees that recurrent state exists at every position.

| Qwen3.5-35B-A3B, MRv2, MTP, APC, PMU=64 | Verified HBM-only / external-only restore positions | 64-token continuations across both paths | Positions matching cold exactly |
| --- | --- | --- | --- |
| Memcache bulk and Mooncake bulk, mixed deployment TP2/DP1 | Both 2,112 / 2,176 / 2,240 | Identical at all three | 2,176 / 2,240 |
| Memcache bulk and Mooncake bulk, P/D TP2/DP1 per role | Both 2,112 / 2,176 / 2,240 | Identical at all three | 2,112 |

These are author-reported checks on specific requests. **Agreement between the two cache restoration paths does not guarantee tokenwise cold equality at every position.** The public Mooncake GPQA run had no cache hits, so its score cannot establish quality after reuse. Without PMU set, the Mooncake P/D sample stopped at HIXL initialization. It supplies no comparable fixed-granularity P/D number.

## 2. Bytes must reach the layout that Decode reads

When P (prefill) and D (decode) shard KV heads differently, received bytes can remain in transfer layout and require reordering. [Mooncake #18476](https://github.com/vllm-project/vllm-ascend/pull/18476) fixed two independent receiver-side problems:

- **Select the right group.** Intersect the registered transfer group names and indices with the current layer set. Parsing only layer numbers can blend a single-tensor index cache into a two-tensor K/V group or miss renumbered draft cache.
- **Collect every segment.** For a request and CP shard, different PP stages on P contribute different layers. The old code overwrote pending reorder descriptors, potentially keeping only the final segment. The new code accumulates descriptors under a lock, waits for all pulls to finish, consumes them once and retains cleanup on failure. An HTTP success cannot replace verification. Bytes may arrive while wrongly ordered layers still corrupt the output.

The public reproduction uses **P TP4/PP4 → D TP2/PP1**, with DP16 on D. **PP4→PP1 alone need not trigger KV-head reordering**. The TP/head layouts differed here. In one A3 functional test on November 18, the author saw 12/20 correct requests with only group selection fixed, rising to 20/20 with segment accumulation. Four of four paired cold-cache P/D and local-prefill checks were correct. After the November 25 rebase, 34 targeted CPU regressions covered all 24 registration orders for PP4. That was a CPU regression run, without a new NPU performance measurement. This small sample establishes the ability to detect the error, without projecting a 40-percentage-point production good-request gain.

## 3. After restoring the pages, all PCP ranks need the same valid replay plan

DeepSeek-V4.1-Flash's bounded sliding-window replay reexecutes only part of the history. With prefix cache and `--swa-bounded-replay` enabled, the author saw EOS-only responses on some warm hits at PCP (prefill context parallelism) greater than 1. Cold requests and comparable PCP1 requests did not trigger this fault. [PCP #22453](https://github.com/vllm-project/vllm-ascend/pull/22453)

The cause was **comparing 128 globally retained rows with a rank-local padded width around 30 rows**. The comparison mixed scopes, wrongly excluding PCP8 hits from compact replay. Middle layers then used replay boundaries from the ordinary path. The fix uses a global condition to choose compact replay for cached requests that actually need trimming. Cold requests still take the path only when it saves rows. Every rank uses the same global decision.

| Hardware validation | Result | Limits |
| --- | --- | --- |
| Author: 16×910B2C, TP1/DP2/PCP8/EP16 | The 8K warm hit returned expected content instead of EOS, with punctuation different from cold. The 32K warm token IDs matched cold. | A 1M server limit does not establish a 1M input test. No throughput result. |
| Independent reviewer: 8×910B3, single engine PCP8/EP8, W4A8, targeted 15,092-token request | Across two warm hits, EOS-only fell from 2/2 to 0/2. Cold IDs were unchanged across the fix. | Warm output did not always match cold token by token. A single engine rules out DP rerouting as a confounder. |

**A correctness fix may also carry performance cost.** Current compact PCP replay pads each rank to the globally retained width. In the reviewer's example, middle layers 21–39 changed from about 30 rows/rank on the old erroneous path to about 128 rows/rank. The roughly 4.27× figure describes nominal shape in this example, without establishing useful FLOPs, full-step time or end-to-end latency ratios. A possible optimization would pad to the maximum local retained width across ranks rather than the sum of global rows. It requires measuring the additional collective, graph shape adaptation and position mapping costs. This merge did not implement it. [Reviewer's scope notes](https://github.com/vllm-project/vllm-ascend/pull/22453#issuecomment-7011095432)

## Deployment acceptance: Count a hit toward goodput after checking correctness

The three PRs do not constitute a joint benchmark. They suggest dividing tests by data lifecycle, **changing one variable at a time** and preserving the same denominator of attempted requests in each mode.

| Check | Suggested comparisons | Evidence to retain |
| --- | --- | --- |
| Logical restoration | Cold / HBM-only / external-only. Probe 63/64/65 around PMU and physical page boundaries. Separate MTP on/off. | Actual hit source, each group's end key, common restored token range and recurrent checkpoint |
| Layout delivery | Matching and differing TP. Multiple valid PP arrival orders. Concurrent requests with CP shards. | Groups, layer segments and shards reordered, completion signal and, where possible, per-rank checksums against canonical layout |
| Replay consumption | PCP1 versus PCP8. Pin the same warm request to the engine holding the cache. Enable bounded replay and MTP individually. | Window positions, owners, valid/padded row counts for each rank, raw token IDs, finish reason and task outcome |
| End-to-end acceptance | Fix weights, dtype, sampling, input/arrival pattern and seed. Use deterministic comparisons where supported and task criteria otherwise. | Total attempts, verified hits, valid/invalid and timeout counts for each mode. EOS-only cannot count as success. |

Use **accepted-request goodput = requests with correct content that meet the specified TTFT/end-to-end latency SLO ÷ the same wall-clock interval**. Show p95/p99 for valid requests alongside invalid, error and timeout counts over all requests. Removing failures before describing the low latency of survivors overstates service capability. Hit rate, transferred bytes and HTTP success remain useful, respectively establishing candidacy, transfer and a protocol response.

The verification sequence can be logged directly: **candidate hit → same logical prefix → consumable destination layout → consistent replay on every rank → correct result**. Success at one stage does not prove the next. Distinguishing them locates delays and errors and reveals the value of an actual hit.
