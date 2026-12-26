---
permalink: /en/2026/11/28/ai-daily-950dt-prefill-dcp-nixl/v1/
layout: post
title: "AI Daily | 64K prefill on 950DT, a KV capacity crossover on MI355X and sharded weight synchronization in verl"
date: 2026-11-28T05:34:00+08:00
last_modified_at: "2026-11-28"
summary: "SGLang merges context parallelism for two different stages. Sharded NIXL shortens large-model weight synchronization in verl. Ascend sees two measured decode changes and progress on DFLASH support for Kimi K3.1."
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
translated_on: "2026-12-03"
source_sha256: 78a085c0b6c2150cdb9e0bf38b33d93ed8b3a9f108a5abe583c4cdd254beda3f
lang: en
version_of: /en/2026/11/28/ai-daily-950dt-prefill-dcp-nixl/
alternate: /2026/11/28/ai-daily-950dt-prefill-dcp-nixl/v1/
---

Coverage spans **05:34 on November 27 to 05:34 on November 28, Beijing time**. All times below are in Beijing time. Engineering updates use public repository merge times. Measurements come from contributors or documentation and have not been independently reproduced.

## 1. Eight 950DTs deliver 11.44% more input throughput on GLM-5.3-Flash 64K prefill

At **19:13 on November 27**, [SGLang #51185](https://github.com/sgl-project/sglang/pull/51185) merged interleaved prefill context parallelism. A [backport to the Ascend maintenance branch](https://github.com/Ascend/sglang/pull/1492) followed at 20:08. This was a branch change, separate from an image release. The A/B test used one eight-card 950DT server with W8A8 MXFP8, BF16 KV, TP8/EP8, eager prefill, decode graphs and MTP enabled. At concurrency 8, each of 128 requests had 65,536 input tokens and generated just one token. Going from PCP off to CP8 changed mean time to first token from **31.43 to 28.20 s**, P99 from **33.40 to 31.59 s** and aggregate input throughput from **16,337.51 to 18,207.02 tok/s**.

**Why it matters.** The prefill comparison holds card count constant. Interleaving splits query computation across ranks, but KPool keys and gates still need cross-rank collection and reordering. Indices and the unpooled tail are replicated. Dividing memory use or communication volume by eight would therefore be misleading. The measurement gives one calibration point for a 64K workload. Decode, disaggregated prefill/decode and other lengths remain separate questions.

## 2. In verl, 235B weight synchronization falls from 21.7 to 6.35 seconds, with different economics for small models

At **11:06 on November 27**, [verl #8395](https://github.com/verl-project/verl/pull/8395) merged sharded NIXL weight synchronization. Training ranks concurrently send the shards they own to target rollout ranks, removing reliance on one rank to transfer the full weight stream serially. In a RoCE environment with eight-B300 nodes, a standalone 16-to-16-card weight synchronization test for Qwen3-235B-A22B measured **21.7 s** for NCCL, **21.1 s** for the original NIXL path and **6.35 s** for sharded NIXL. The authors averaged synchronization calls 2–4 with shard validation disabled. The test did not measure the complete system with the merged version’s validation enabled.

**Why it matters.** Distributing sends to the ranks that own the weights can yield gains within the same transport library. In small-scale GRPO for 30B-A3B, median `update_weights` fell from **9.4 to 7.5 s**. For 0.6B it rose from **3.3 to 6.1 s**. RL resource planning needs to separate fixed synchronization overhead from bytes transferred per shard and measure the portion on the critical path of a full training iteration. The PR tested vLLM 0.24. The speed of the currently pinned 0.32 remains unverified.

## 3. MI355X decode CP for GLM-5.3 pulls ahead under cache pressure

At **15:40 on November 27**, [SGLang #53486](https://github.com/sgl-project/sglang/pull/53486) merged an FP8 high-concurrency recipe for **GLM-5.3 (the non-Flash model)** on eight MI355Xs. It distributes decode KV using DCP4. A public comparison reports an increase in the GPU KV pool from **3.28M to 10.5M tokens** and in AgentX prefix hits from **93% to 96.9%**. In [the InferenceX author’s one-hour comparison](https://github.com/SemiAnalysisAI/InferenceX/pull/5168) at C16, moving from a local reproduction of the previous recipe to DCP4 raised aggregate input-plus-output throughput from **8,173 to 9,369 tok/s/GPU**. User-visible generation speed inferred from P90 inter-token intervals rose from **45.4 to 59.9 tok/s** (about **22.0 to 16.7 ms**). At C24, DCP4 reached **13,304 tok/s/GPU**, but user-visible speed fell back to **39.7 tok/s**. At C8/C10, the tested DCP4 configuration underperformed the previous DCP1 recipe.

**Why it matters.** Avoiding eviction and recomputation may offset the extra cost per decode step at high load. The same tradeoff need not hold at low load. The comparison changes the entire recipe, including HiCache, prefill graphs and scheduling, and uses synthetic speculative-acceptance assumptions. It does not isolate DCP or establish C16 as a threshold on other machines. The [published cookbook](https://docs.sglang.io/cookbook/autoregressive/GLM/GLM-5.3#mi355x-fp8-high-concurrency-deployment-with-dcp4) gives another set of DCP4 measurements, separate from this paired comparison.

## 4. Ascend A3 completes the same number of verification rounds faster by reusing GDN metadata

At **22:08 on November 27**, [vLLM Ascend #20345](https://github.com/vllm-project/vllm-ascend/pull/20345) merged GDN metadata reuse in Model Runner V2. Compatible cache groups share a request layout, while each retains its own physical state indices. Groups with state checkpointing enabled still build independently. With Qwen3.5-9B BF16 on one A3, seven DFlash draft tokens, 16K input and 256 output tokens, mean TPOT fell from **5.787 to 3.829 ms** at C1 and **6.941 to 4.836 ms** at C4. In a separate instrumented C1 test both paths ran 34 target-model inference rounds. Full builds fell from **816 to 34**, with the other **782** becoming within-group updates.

**Why it matters.** End-to-end decode depends both on tokens produced per round and on repeated preparation within each round. Ten paired outputs matched token for token, a narrow validation. The 24-fold ratio pertains to the count of full builds. It neither shows a 24-fold reduction in metadata time nor transfers directly to other models or hardware.

## 5. A different operator for small matrices cuts DeepSeek-V4.1-Flash TPOT by about 4.2% on 910B

At **19:57 on November 27**, [vLLM Ascend #21782](https://github.com/vllm-project/vllm-ascend/pull/21782) merged dispatch logic for DSA output projections. It uses ordinary two-dimensional matmul when `wo_a` is unquantized, there is exactly one local group and the input has at most 128 token rows. Tests used 910B, the 1017 W4A8 model, TP8/DP1, C6, MTP off, a 46.5K prefix and 3.5K random input tokens. Across two runs per configuration, mean TPOT fell from about **31.28 to 29.96 ms** and total output throughput rose about **3.5%**.

**Why it matters.** The PR’s performance result applies when the new dispatch path runs. A W4A8 model can still have an unquantized projection weight. Low-TP deployments that place multiple local groups on each rank miss the new branch, so the result does not apply there.

## 6. Kimi K3.1 DFLASH passes a four-node functional test, with speed still undisclosed

At **15:32 on November 27**, [SGLang #52518](https://github.com/sgl-project/sglang/pull/52518) merged Ascend support for Kimi K3.1 DFLASH, including draft-side sliding-window MLA and target-model verification graph handling for idle DP ranks. The authors report **198/200** on GSM8K for Kimi K3.1 Pro W4A8 on four nodes with TP64. The PR gives no throughput or latency result and no accuracy control with DFLASH disabled on the same configuration.

**Why it matters.** The report identifies a runnable configuration but gives no basis for estimating output tokens per second, accepted tokens per round or cards saved. A follow-up should fix model and sampling settings and measure target verification-step time, acceptance length, TPOT and tail latency under the same load.

**Related analysis.** [Why can a million-token KV hit still time out on 950DT?](/LLMNews/en/2026/11/28/950dt-kv-read-lease/) distinguishes the lease for one read, total retrieval time and client-observed time to first token.
