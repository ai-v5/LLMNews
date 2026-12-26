---
layout: post
title: "Where GLM-5.4's second pass spends its budget: 78 layer positions, 106 calls and two KV sources"
date: 2026-11-24T05:32:00+08:00
summary: "Breaks down Z.ai's Loop Transformer—shared weights across two passes, reused DSA indices and a 128-token second-pass window—computes decode break-even points from the 30B ablation, and separates flagship service figures from what to measure in deployment."
last_modified_at: "2026-12-22"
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
translated_on: "2026-12-22"
source_sha256: "370547290e045a0d1bb27310b7f864af37e172cb6b7f0c241df3041935dd62fd"
---

**GLM-5.4 runs its middle 28 layers a second time, without keeping a full long-context KV cache for the second pass or rerunning the sparse indexer.** Distant history comes from the first pass's sparse cache; the second pass keeps fresh state only for the latest 128 positions to sharpen the local context. That decouples extra execution depth from weight storage and KV capacity. Whether tasks actually finish faster depends on two separate numbers: per-token cost and how many tokens the model needs to complete the job.

Everything below—the architecture breakdown and the derived numbers—is built from Z.ai's November 23 [official technical description](https://z.ai/blog/glm-5.4) and its diagrams.

## Product access is open; weights and the general API are still waiting

The [product documentation](https://docs.z.ai/guides/llm/glm-5.4.md) lists video, image, text and file inputs with **text output**, a 1M context limit and a 128K max output limit. Those two caps apply separately, so avoid adding them into a promised 1.128M single request. The video, 3D and mechanical design demos are produced by driving code or tools rather than outputting native video streams or CAD files.

All Coding Plan users already have access, with GLM-5.4 receiving 1.5× the GLM-5.3 quota on weekly-quota plans. That 1.5× factor is a product packaging choice and tells you little about hardware throughput or unit cost. The launch post also lists ZCode and Chat, while the **general Model API waits on safety evaluation**. Open weights sit on the vendor roadmap; the [official GLM-5 GitHub download table](https://github.com/zai-org/GLM-5#download-model) has no GLM-5.4 entry yet, so local deployment has to wait.

## 1. From 78 to 106: the extra 35.9% counts layer calls

Z.ai describes the flagship at **750B scale**, continued-trained from a pretrained base rather than trained as a loop model from scratch. The blog lists staged validation at 1B, 4B, 30B and 750B, though full compute-matched curves across every scale remain unpublished.

In the official diagram, the backbone splits into a prelude at L1–26, a loop at L27–54 and a tail at L55–78. Both passes through the middle 28 layers share one set of parameters. Distinct numbered positions stay at 78, while per-token layer invocations climb to `26 + 2 × 28 + 24 = 106`—roughly **35.9%** more calls. A 24-layer ViT projects visual features into the input side, sitting outside that text backbone count.

![GLM-5.4 shares the middle layers across two passes and reads two KV sources on the second pass]({{ '/assets/en/glm54-two-pass-kv.svg' | relative_url }})

That 35.9% counts layer calls alone. Actual FLOPs, memory and latency hinge on what the second pass does: it skips indexing and reads a hybrid cache, so layer shapes, shared resources and kernel implementations drive the real bill. Reusing weights twice can still pull them from HBM twice. And if hidden-state-dependent expert routing enters the picture, expert picks, batch shapes and EP communication can diverge between passes—something only per-pass traces can settle.

Each pass writes back to the residual stream through its own per-token gate: `x_new = x_old + β × (candidate − x_old)`. RMSNorm, a linear projection and sigmoid over that pass's input compute the gate value. It **scales how far each token moves on that pass**, while the loop count stays fixed at two. Variable loop depth based on difficulty remains future work.

## 2. Why the second pass reads two KV sources

Reading the [architecture diagram](https://z.ai/blog/glm-5.4), pass-2 attention breaks into three pieces:

1. **Skip the indexer.** The first two layer positions each carry a dedicated indexer, and later layers share one index per group of four. Pass 2 reuses the sparse position set built by pass 1 instead of running an indexer of its own.
2. **Keep distant history separate from local state.** Pass 2 reads two streams together: selected positions from pass 1's global sparse history (top-2048 in the diagram), plus fresh KV it just computed for the latest 128 positions. A position ID can appear in both streams, yet the two entries hold hidden states from different passes, so position ID alone gives no safe way to deduplicate them.
3. **Run one joint normalization.** Scores from both sources feed a single sparse MLA softmax. Computing two separate softmaxes and averaging them changes the math. A blockwise reduction can handle the joint normalization cleanly; the published diagram leaves production storage layout and kernel fusion choices unspecified.

When sizing the cost, I separate **what gets stored** from **what each query reads**. With context length `L`, net second-pass KV payload `b` bytes per position per loop layer, and 28 equal-width layers, the local window uses roughly `28 × min(L, 128) × b`. A hypothetical full-length second-pass cache at the same width and precision would take `28 × L × b`. At `L = 1,048,576`, the logical slot ratio is **1/8,192**. That fraction covers net payload for the added second-pass slots alone, leaving pass-1 main KV, paging overhead, cross-card replication and scratch space outside the ratio. Likewise, `128/2048` gives only a rough slot comparison rather than an HBM traffic bump—active sparse positions, dual-stream layout, cache hits, rereads and intermediate reductions all shift the real byte count.

## 3. How many fewer tokens must it generate to offset slower steps?

Z.ai publishes a **30B equal-parameter** Loop versus non-Loop comparison: same architecture family, a 200K long-context SFT setup (context setting, rather than sample count or total training tokens), and thinking turned on. The Loop run spent about 10% more total training compute, aligning parameters rather than compute. The table summarizes those 30B results alongside our decode break-even math; the 750B flagship calls for its own measurements.

| Task | Score: base → Loop | Output token change | Max per-token slowdown at decode break-even |
| --- | ---: | ---: | ---: |
| AIME25 | 19.17 → 30.42 | −2.0% | ~2.0% |
| GPQA Diamond | 47.58 → 56.26 | −11.7% | ~13.3% |
| AA-LCR | 40.33 → 47.67 | −9.7% | ~10.7% |
| MMLU-Pro | 71.65 → 75.05 | −14.9% | ~17.5% |
| IFBench | 50.20 → 53.47 | −13.0% | ~14.9% |

Given fractional output reduction `r` and per-token decode slowdown `s`, the decode-only time ratio is `(1−r)(1+s)`. Staying even or faster requires `s ≤ r/(1−r)`. Under the broad label of "shorter outputs," AIME25 leaves only about 2.0% headroom per token, whereas MMLU-Pro gives about 17.5%—a wide spread. On the 750B flagship, even the sign could flip: product docs mention that it still thinks for a long time on some tasks.

Both scores and output lengths moved together here, so the break-even column spans two different quality points. For deployment decisions, I would track **GPU-seconds per successful task at a fixed success rate and tool-acceptance bar**, split across queueing, prefill, decode, tool waits and retries. The vendor's 70–80 token/s peak and up to 200 token/s off-peak omit hardware, batch size and percentile; treat them as rough service-level sightings and benchmark your own per-GPU/NPU baseline under fixed conditions. "Close to the 2T–3T parameter class" is likewise Z.ai's own call, with no public compute-matched ablation behind it.

## 4. Three ledgers for simulation and hardware tests

Before trusting a simulator or benchmark run, separate the accounting into three ledgers:

| Engineering question | What to record | Poor substitute |
| --- | --- | --- |
| Real cost of both passes | Per-pass GEMM, indexer, dual-KV gather/score and reduction times; add HBM bytes and EP cross-card traffic when needed | Multiplying latency directly by the 106/78 call ratio |
| Capacity and concurrency | Separate main historical KV, second-pass window and workspace; track sequence lengths, concurrency and cross-card layout | A single-sequence estimate ignoring context length or paging |
| User-visible outcomes | With fixed hardware, precision, task set and acceptance bar, compare p95 TTFT/TPOT, task time and successful tasks/GPU-hour | Vendor peak tokens/s or weekly quota |

In simulation, put loop pass, index recomputation, both KV sources, local window size, joint reduction implementation and parallel topology into the profile key at a minimum. Leave those out and a model either bills pass 2 for pass 1's indexing or allocates a full-context second-pass KV buffer. On the hardware side, the question that matters is where the bottleneck lands at long context, high concurrency and varying TP/CP/EP splits: sparse-history gathers, local-window fusion, expert dispatch or weight reloads? Let per-pass profiles answer that rather than guessing from the 1M label.

GLM-5.4 lays out a shippable structural trade: **reuse weights to buy execution depth, and cap extra cache with first-pass sparse history plus a local second-pass window.** Public data still owes us iso-quality throughput, real HBM traffic and hardware rankings for the flagship. Until those arrive, the cleanest way to judge it is to keep parameters, operators, caches and cost per successful task on four separate books.
