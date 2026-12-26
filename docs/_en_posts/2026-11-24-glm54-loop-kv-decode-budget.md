---
layout: post
title: "What GLM-5.4's second pass costs: 78 layer positions, 106 executions and two KV sources"
date: 2026-11-24T05:32:00+08:00
summary: "Z.ai's Loop Transformer shares weights across two passes, reuses DSA indices and keeps a 128-token second-pass window. We calculate the decode break-even point for the 30B ablation and distinguish flagship service claims, published experiments and deployment inferences."
section: explainer
label: "Model architecture and inference costs"
tags: ["GLM-5.4","Loop Transformer","DSA","MLA","KV cache","Performance analysis"]
demo: false
sources:
  - title: "Z.ai: GLM-5.4 release and architecture"
    url: "https://z.ai/blog/glm-5.4"
  - title: "Z.ai: GLM-5.4 specifications and access status"
    url: "https://docs.z.ai/guides/llm/glm-5.4.md"
  - title: "Z.ai: Official GLM-5 family weights repository"
    url: "https://github.com/zai-org/GLM-5"
permalink: /en/2026/11/24/glm54-loop-kv-decode-budget/
translated_on: '2026-12-26'
source_sha256: 5036901c9bf1ec074b5bfeced5918911633ef7ef56fe2bcf053a2e2fabfd7ad1
editorial_version: v2
last_modified_at: '2026-12-26'
---


**GLM-5.4 runs its middle 28 layers a second time, without keeping a full long-context KV cache for the second pass or rerunning the sparse indexer.** Distant history comes from the first pass's sparse cache; the second pass keeps fresh state only for the latest 128 positions to sharpen the local context. This adds execution depth without proportionally increasing weight storage and KV capacity. Speed depends separately on cost per token and the number of tokens needed to finish a task.

Z.ai published its [official technical description](https://z.ai/blog/glm-5.4) on November 23. Sources were checked through **November 24 at 05:32 Beijing time**. Architectural details come from its public figures and text. Performance calculations use the article's data and were not independently measured.

## Product access, weight availability and the general API

The [product documentation](https://docs.z.ai/guides/llm/glm-5.4.md) lists video, image, text and file inputs with **text output**, a 1M context limit and a 128K max output limit. Video, 3D and mechanical design examples show tasks performed with code or tools. They do not specify native video-stream generation or direct CAD file generation. Context and output limits are separate and cannot simply be added into a guaranteed 1.128M request.

The documentation confirms access for all Coding Plan users, with GLM-5.4 receiving 1.5 times the GLM-5.3 quota on weekly-quota plans. **General Model API access awaits completion of safety evaluation.** The launch also lists ZCode and Chat. Open weights are a future company plan. At verification, the [official GLM-5 GitHub download table](https://github.com/zai-org/GLM-5#download-model) did not list GLM-5.4 weights for local deployment. The 1.5× figure concerns product quotas. It measures neither hardware throughput nor unit cost.

## 1. Going from 78 to 106 counts layer invocations

The company describes the flagship at **750B scale**, obtained by continued training from a pretrained base, rather than starting a loop model from scratch. Its blog lists validation at 1B, 4B, 30B and 750B but provides no complete compute-matched curves at every scale.

In the official diagram, the backbone splits into a prelude at L1–26, a loop at L27–54 and a tail at L55–78. Both middle passes use the same parameters. There are 78 distinct numbered positions and `26 + 2 × 28 + 24 = 106` layer invocations per token, about **35.9%** more invocations. Visual features projected from a 24-layer ViT enter at the input. Those layers are excluded from the text backbone count.

![GLM-5.4 shares the middle layers across two passes and reads two KV sources on the second pass]({{ '/assets/en/glm54-two-pass-kv.svg' | relative_url }})

This count does not specify a FLOP, memory or latency multiplier. The second pass skips indexing and reads a hybrid attention cache. Layer shapes, shared resources and kernel implementations determine cost. Computing twice with shared weights does not guarantee only one HBM read. If expert routing depends on hidden state, selections, batch aggregation and communication may also vary between passes. Actual traces are needed.

Each pass writes back to the residual stream through its own per-token gate: `x_new = x_old + β × (candidate − x_old)`. RMSNorm, a linear projection and sigmoid over that pass's input compute the gate value. It **controls how much each token changes on this pass**. Dynamic loop counts by difficulty remain a future direction.

## 2. Why the second pass reads two KV sources

The [architecture diagram](https://z.ai/blog/glm-5.4) shows three operations:

1. **Reuse the index.** The first two layer positions have separate indexers, with later indices shared in groups of four layers. The second loop pass reuses the sparse positions found by the first pass and skips its own indexer.
2. **Keep history and local state distinct.** The second pass reads selected positions from the first pass's global sparse history (top-2048 in the diagram) and its own newly generated KV for the latest 128 positions. A position can appear in both sources while representing different hidden states from different passes. Position ID alone cannot justify deduplication.
3. **Normalize jointly.** Both sets of scores enter one softmax in a sparse MLA operation. Averaging independently normalized softmax results generally gives a different answer. A blockwise reduction could implement joint normalization, but the diagram leaves the production kernel's storage and fusion choices unspecified.

Distinguish **stored capacity** from **reads per query**. For context `L`, net second-pass KV payload `b` bytes per position per loop layer and 28 equally wide layers, the added local history takes approximately `28 × min(L, 128) × b`. A hypothetical full-length second-pass cache at the same width and precision would take `28 × L × b`. At `L = 1,048,576`, the logical slot ratio is **1/8,192**. This compares only **additional second-pass history**. It cannot imply an 8,192-fold reduction in total model KV and excludes paging, cross-card replication and temporary storage. Nor does `128/2048` give an HBM traffic increase. Actual sparse positions, both layouts, cache hits, rereads and intermediate reductions determine bytes.

## 3. How much shorter must output become to offset slower tokens?

The official **30B equal-parameter** Loop/non-Loop comparison uses the same architecture family, a 200K long-context SFT setting and thinking enabled. The Loop condition used about 10% more total training computation. This is **iso-parameter rather than iso-compute**. The 200K setting is neither sample count nor total training tokens. The table restates the official results and our calculations. **It does not measure the 750B flagship.**

| Task | Score: base → Loop | Change in output tokens | Maximum per-token slowdown at decode break-even |
| --- | ---: | ---: | ---: |
| AIME25 | 19.17 → 30.42 | −2.0% | About 2.0% |
| GPQA Diamond | 47.58 → 56.26 | −11.7% | About 13.3% |
| AA-LCR | 40.33 → 47.67 | −9.7% | About 10.7% |
| MMLU-Pro | 71.65 → 75.05 | −14.9% | About 17.5% |
| IFBench | 50.20 → 53.47 | −13.0% | About 14.9% |

Given fractional output reduction `r` and per-token decode slowdown `s`, the decode-only time ratio is `(1−r)(1+s)`. Avoiding slowdown requires `s ≤ r/(1−r)`. Both AIME25 and MMLU-Pro have shorter outputs, yet their allowable slowdowns differ considerably. Extrapolating to the flagship could even reverse the conclusion. Product documentation says it can still think for a long time on some tasks.

Both scores and output lengths changed, so this break-even calculation cannot establish a speedup **at equal quality**. For deployment decisions, I would track **GPU-seconds per successful task at a fixed success rate and tool-acceptance bar**, split across queueing, prefill, decode, tool waits and retries. The vendor's 70–80 token/s at peak traffic and up to 200 token/s off-peak omit hardware, batch and percentile. They cannot serve as per-GPU/NPU throughput baselines. Capability “close to the 2T–3T parameter class” is also a vendor assessment without a public equal-budget ablation.

## 4. Three ledgers for simulation and hardware tests

| Engineering question | What to record | Inadequate substitute |
| --- | --- | --- |
| Actual cost of both passes | Per-pass times for GEMM, indexer, both KV gathers/scores and reduction. Record HBM bytes and inter-card EP traffic when needed. | Multiplying latency by the 106/78 layer invocation ratio |
| Capacity and concurrency | Separate main historical KV, second-pass window and workspace. Record sequence lengths, concurrency and cross-card layout. | A single-sequence estimate detached from context length or paging |
| User outcomes | With fixed hardware, precision, tasks and acceptance standard, compare p95 TTFT/TPOT, task time and successful tasks/GPU-hour. | Vendor peak product tokens/s or weekly quota |

In simulation, put loop pass, index recomputation, both KV sources, local window size, joint reduction implementation and parallel topology into the profile key at a minimum. Otherwise it may charge the second pass for first-pass indexing or allocate second-pass KV over the full context. On the hardware side, the question that matters is where the bottleneck lands at long context, high concurrency and varying TP/CP/EP splits: sparse-history gathers, local-window fusion, expert dispatch or weight reloads? Answer with per-pass profiles. The 1M label cannot decide.

GLM-5.4 demonstrates a deployable structural choice: **reuse weights for deeper execution and bound additional cache with first-pass sparse context plus second-pass local state**. Public evidence does not yet give equal-quality throughput, actual HBM cost or hardware rankings for the flagship. Until those figures arrive, distinguish parameters, operators, caches and cost per successful task.
