---
permalink: /en/2026/11/28/ai-daily-950dt-prefill-dcp-nixl/
layout: post
title: "AI Daily | Faster 64K prefill on 950DT, MI355X KV capacity crossover, and sharded weight sync in verl"
date: 2026-11-28T05:34:00+08:00
last_modified_at: "2026-12-22"
summary: "SGLang merges two context-parallelism paths targeting different stages. verl trims large-model weight sync with sharded NIXL. Ascend lands two decode speedups plus DFLASH support for Kimi K3.1."
section: daily
label: "AI news"
tags: [Ascend, AMD, SGLang, vLLM, verl, inference systems, reinforcement learning]
demo: false
sources:
  - title: "SGLang #51185 on interleaved prefill CP for GLM-5.3-Flash"
    url: "https://github.com/sgl-project/sglang/pull/51185"
  - title: "verl #8395 on sharded NIXL"
    url: "https://github.com/verl-project/verl/pull/8395"
  - title: "SGLang #53486 on a GLM-5.3 DCP4 recipe for MI355X"
    url: "https://github.com/sgl-project/sglang/pull/53486"
  - title: "vLLM Ascend #20345 on GDN metadata reuse"
    url: "https://github.com/vllm-project/vllm-ascend/pull/20345"
  - title: "vLLM Ascend #21782 on small-batch DSA projection dispatch"
    url: "https://github.com/vllm-project/vllm-ascend/pull/21782"
  - title: "SGLang #52518 on the Kimi K3.1 DFLASH path for Ascend"
    url: "https://github.com/sgl-project/sglang/pull/52518"
translated_on: "2026-12-22"
source_sha256: "ae9d2478bdb5b217b5c2c1fb38a38724d16d3d796a6c5186d851d2d63d598feb"
---

Window: 05:34 on November 27 to 05:34 on November 28, Beijing time. Timestamps track merges on public repositories; performance numbers come from PR or documentation authors.

## 1. Eight 950DTs: GLM-5.3-Flash 64K prefill throughput climbs 11.44%

Splitting prefill query compute across eight cards lifts 64K input throughput by 11.44% at the same card count. At 19:13 on November 27, [SGLang #51185](https://github.com/sgl-project/sglang/pull/51185) merged interleaved prefill context parallelism. A [backport to the Ascend maintenance branch](https://github.com/Ascend/sglang/pull/1492) followed at 20:08; it sits on a source branch for now, with release images tracked separately.

The run used a single eight-card 950DT server with W8A8 MXFP8, BF16 KV, TP8/EP8, eager prefill, decode graphs, and MTP enabled. At concurrency 8 across 128 requests of 65,536 input tokens and 1 output token each, flipping from PCP off to CP8 raised aggregate input throughput from 16,337.51 to 18,207.02 tok/s. Mean time to first token dropped from 31.43 to 28.20 s, and P99 fell from 33.40 to 31.59 s.

In practice, this gives you a calibration point for 64K pure prefill. Interleaving spreads out query compute, but KPool keys and gates still require cross-rank gathering and reordering, and indices plus the unpooled tail stay replicated. Budget that copy and communication overhead explicitly, since memory and traffic do not divide cleanly by eight. For decode, disaggregated prefill/decode, or other input lengths, run separate benchmarks.

## 2. verl sharded NIXL: 235B weight sync drops from 21.7 s to 6.35 s, while small models lose out

Slow RL weight sync on large models often comes down to single-rank serial fan-out. At 11:06 on November 27, [verl #8395](https://github.com/verl-project/verl/pull/8395) merged sharded NIXL: each training rank sends the weight shards it owns concurrently to target rollout ranks, removing the single-rank bottleneck carrying the full stream.

In a RoCE setup built from eight-B300 nodes, a standalone 16-to-16-card sync test for Qwen3-235B-A22B took 21.7 s with NCCL, 21.1 s with original NIXL, and 6.35 s with sharded NIXL. On the same NIXL transport, spreading sends across the ranks that actually own the weights cut latency from 21.1 s to 6.35 s. These numbers average sync calls 2–4 with shard validation turned off; end-to-end timing with the merged validation turned on still needs a follow-up run.

At smaller model sizes, the math flips. In small-scale GRPO runs, median `update_weights` dropped from 9.4 to 7.5 s on 30B-A3B, but rose from 3.3 to 6.1 s on 0.6B, where fixed sync overhead can outweigh sharding gains. When planning RL capacity, I would split fixed sync cost from bytes per shard and measure how much lands on the training-step critical path. These runs used vLLM 0.24, so recheck performance after moving to the currently pinned 0.32.

## 3. MI355X: GLM-5.3 decode CP only pays off once cache tightens

DCP4 buys high concurrency with a much larger KV pool, at the price of extra communication when load is light. At 15:40 on November 27, [SGLang #53486](https://github.com/sgl-project/sglang/pull/53486) merged an FP8 high-concurrency recipe for GLM-5.3 (non-Flash) on eight MI355Xs. Sharding decode KV via DCP4 expanded the GPU KV pool from 3.28M to 10.5M tokens and lifted AgentX prefix hits from 93% to 96.9% in the public comparison.

The [InferenceX author's one-hour comparison](https://github.com/SemiAnalysisAI/InferenceX/pull/5168) pins down the crossover. At C16, DCP4 beat a local reproduction of the previous recipe: aggregate input-plus-output throughput climbed from 8,173 to 9,369 tok/s/GPU, and user-facing generation speed derived from P90 inter-token intervals rose from 45.4 to 59.9 tok/s (about 22.0 down to 16.7 ms), as capacity savings outweighed per-step cost. Pushing to C24 drove aggregate throughput to 13,304 tok/s/GPU while pulling user-facing speed back down to 39.7 tok/s. At lighter C8/C10 concurrency, the tested DCP4 setup trailed the earlier DCP1 recipe.

The tradeoff is straightforward: avoiding eviction and recomputation pays for the extra per-step decode cost at high load, whereas roomy caches at low load reverse that math. This run also changed HiCache, prefill graphs, and scheduling alongside synthetic speculative-acceptance settings, reflecting the full recipe. C16 marks the crossover on this hardware and configuration, so find the breakpoint again before applying it to another cluster. The [published cookbook](https://docs.sglang.io/cookbook/autoregressive/GLM/GLM-5.3#mi355x-fp8-high-concurrency-deployment-with-dcp4) lists a separate set of DCP4 numbers; read those apart from this paired run.

## 4. Ascend A3: Same verification rounds, faster steps via GDN metadata reuse

Speculative-decoding wins do not always require better acceptance rates; trimming per-round setup lowers TPOT directly. At 22:08 on November 27, [vLLM Ascend #20345](https://github.com/vllm-project/vllm-ascend/pull/20345) merged GDN metadata reuse for Model Runner V2. Compatible cache groups share one request layout while keeping their own physical state indices, and groups with state checkpointing enabled continue to build independently.

On a single A3 running Qwen3.5-9B BF16 with seven DFlash draft tokens, 16K input, and 256 output tokens, mean TPOT dropped from 5.787 to 3.829 ms at C1 and from 6.941 to 4.836 ms at C4. A separate instrumented C1 run shows why: both paths executed 34 target-model inference rounds, while full builds dropped from 816 to 34, turning the remaining 782 into within-group updates.

Ten paired outputs matched token for token, covering a narrow correctness check. Read the 24x figure accurately: it counts the drop in full builds from 816 to 34. Metadata wall time itself, and TPOT gains on other models or hardware, each need their own measurement.

## 5. 910B: Ordinary matmul for small DeepSeek-V4.1-Flash projections trims TPOT by about 4.2%

Even when a model ships as quantized overall, key projection layers can still execute unquantized paths. At 19:57 on November 27, [vLLM Ascend #21782](https://github.com/vllm-project/vllm-ascend/pull/21782) merged dispatch logic for DSA output projections: when `wo_a` is unquantized, there is exactly one local group per rank, and input has at most 128 token rows, it switches to ordinary 2D matmul.

Tested on 910B with 1017 W4A8, TP8/DP1, C6, MTP off, a 46.5K prefix, and 3.5K random input tokens across two runs per configuration, mean TPOT fell from about 31.28 to 29.96 ms, lifting total output throughput by about 3.5%.

When sizing up operator PRs like this, first verify whether production traffic hits the new dispatch branch. Low-TP deployments that place multiple local groups on each rank bypass this path, so match topology and dispatch conditions before expecting that roughly 4.2% TPOT drop.

## 6. Kimi K3.1 DFLASH: Four-node GSM8K passes, speed numbers pending

Kimi K3.1 DFLASH now has a runnable four-node Ascend configuration, though throughput numbers are still missing. At 15:32 on November 27, [SGLang #52518](https://github.com/sgl-project/sglang/pull/52518) merged Ascend support covering draft-side sliding-window MLA and target-model verification graph handling for idle DP ranks.

The authors report 198/200 on GSM8K for Kimi K3.1 Pro W4A8 across four nodes with TP64. The PR omits throughput, latency, and an accuracy baseline with DFLASH turned off on the same setup.

Treat this as a bring-up baseline for now; estimating output tokens per second, accepted tokens per round, or card savings requires a proper benchmark pass. Fix the model and sampling settings and measure target verification-step time, acceptance length, TPOT, and tail latency under the same load.

Related analysis: [Why can a million-token KV hit still time out on 950DT?](/LLMNews/en/2026/11/28/950dt-kv-read-lease/) breaks down single-read leases, total retrieval time, and client-observed time to first token.
