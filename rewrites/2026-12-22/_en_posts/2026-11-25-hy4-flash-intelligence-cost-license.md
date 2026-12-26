---
layout: post
title: "Hunyuan Hy4 vs. Hy4 Flash: What the Flagship Premium Buys in Capability, Inference Architecture, and Licensing"
date: 2026-11-25T18:02:00+08:00
summary: "Using both production weights and configs, Tencent's head-to-head tests, and Vals AI's independent leaderboard, this analysis quantifies Flash's trade-offs on everyday versus long-horizon tasks, breaks down KV cache, LatentMoE, and Engram, and maps the commercial thresholds in Tencent Hy License 1.0."
last_modified_at: "2026-12-22"
section: explainer
label: "Model architecture and evaluation"
tags: ["Hunyuan","Model evaluation","MoE","Inference systems","Open weights","Licensing"]
demo: false
sources:
  - title: "Tencent Hunyuan: Hy4 production model card and specifications"
    url: "https://huggingface.co/tencent/Hy4"
  - title: "Tencent Hunyuan: Hy4 Flash model card, base models and task evaluations"
    url: "https://huggingface.co/tencent/Hy4-flash"
  - title: "Tencent Hunyuan: Official Hy4 Flash announcement"
    url: "https://www.tencent.com/tencent-launches-hy4-flash-to-power-high-speed-cost-efficient-ai-deployment-for-everyday-workflows/"
  - title: "Vals AI: Vals Index leaderboard and methodology"
    url: "https://www.vals.ai/benchmarks/vals_index"
  - title: "Vals AI: Hy4 evaluation record"
    url: "https://www.vals.ai/models/tencent_hy4"
  - title: "Vals AI: Hy4 Flash evaluation record"
    url: "https://www.vals.ai/models/tencent_hy4-flash"
  - title: "vLLM: Hy4 Flash deployment recipe"
    url: "https://recipes.vllm.ai/tencent/Hy4-flash"
  - title: "Tencent Hunyuan: Hy4 weights license"
    url: "https://github.com/Tencent-Hunyuan/Hy4/blob/main/LICENSE"
  - title: "Tencent Hunyuan: Hy4 Flash weights license"
    url: "https://github.com/Tencent-Hunyuan/Hy4-flash/blob/main/LICENSE"
  - title: "Tencent Cloud TokenHub: China model list prices"
    url: "https://cloud.tencent.com/product/tokenhub"
permalink: /en/2026/11/25/hy4-flash-intelligence-cost-license/
translated_on: "2026-12-22"
source_sha256: "cd0458377ced4acdc1374b44982aa9581a900150694c6ec7d7a82703c1be2c4d"
---

Flash works well as a default model if you route by task rather than expecting a lossless substitute for the flagship. On short coding tasks, text comprehension, and well-structured documents, the two stay close. Once a job requires repeated tool calls, verification, and switching paths after a failure, the gap opens up fast. One contrast says it all: on Tencent's base-model tests, MBPP-plus separates them by just 0.3 points, while Vals AI's Terminal-Bench 4.0 splits them by 24.24 percentage points. On the same Vals Index leaderboard, Hy4 scores 57.87% and Flash scores 49.16%, at reported costs per test of $1.72 versus $0.07. I would split the traffic: send everyday requests to Flash, escalate hard cases to the flagship, and stop paying flagship rates for every token.

Hy4 here refers to the production flagship announced November 4 with weights released November 20, distinct from the earlier Hy4 Preview. Flash is the version announced November 16 with weights released November 18. Both ship as an instruction model, official FP8, and a pretrained base. Our [earlier six-model comparison]({{ '/en/2026/11/18/hunyuan-hy4-deepseek-glm-kimi/' | relative_url }}) captured weight availability as of November 18; this piece uses the released production weights and configs directly.

## 1. Capability gaps: close on short prompts, wide on long horizons

### Base models: close on short code, far apart on closed-book facts and multimodal tasks

The table below comes from [Tencent's side-by-side few-shot results for both bases](https://huggingface.co/tencent/Hy4-flash#pretrained-model-capability). It measures raw base-model capability under fixed prompts and scoring, with differences computed as Hy4 minus Flash.

| Representative test | Shots | Hy4 Base | Flash Base | Difference |
|---|---:|---:|---:|---:|
| MBPP-plus short programs | 3 | 74.0 | 73.7 | +0.3 |
| U-MATH | 5 | 71.6 | 69.8 | +1.8 |
| MMLU-Pro | 5 | 73.9 | 71.1 | +2.8 |
| SuperGPQA | 5 | 62.7 | 57.8 | +4.9 |
| MMMU-Pro (Standard, 10 options) | 4 | 59.6 | 52.0 | +7.6 |
| Chinese SimpleQA | 5 | 83.9 | 74.6 | +9.3 |
| SimpleQA | 5 | 57.2 | 37.5 | +19.7 |

The spread across tasks tells you more than the mean. Flash keeps local patterns and unambiguous reasoning intact, while weak spots show up in closed-book factual QA and parts of joint image-text reasoning. A 19.7-point deficit on SimpleQA translates directly into deployment advice: pair Flash with retrieval and verify factual claims line by line (measure the gap with retrieval separately). On Tencent's internal coding and agent validation set, bits per byte (lower is better) run 0.185 versus 0.198, putting Flash about 7.0% higher. Even when short-code scores sit close together, probability fit across that undisclosed sequence set still separates the two. BPB tracks sequence modeling loss, which measures a different dimension than agent success rate. Tencent also notes that the bases occasionally drift from the few-shot output format, nudging individual scores.

### Instruction models: terminal, tax, and long legal work diverge far more than single spreadsheet edits

The table uses the November 21 snapshot of the [same Vals Index leaderboard](https://www.vals.ai/benchmarks/vals_index) along with the [flagship](https://www.vals.ai/models/tencent_hy4) and [Flash](https://www.vals.ai/models/tencent_hy4-flash) records, excluding launch-day scores. These are third-party, product-level serving results: the two entries list different default API providers, and individual subtests can differ in hardware, weight precision, serving setup, and reasoning budget.

| Test | Hy4 | Flash | Difference |
|---|---:|---:|---:|
| Vals Index (industry-weighted) | 57.87% | 49.16% | **+8.71 pp** |
| Terminal-Bench 4.0 (terminal tasks) | 39.39% | 15.15% | **+24.24 pp** |
| Tax Agent Bench | 34.40% | 23.25% | +11.15 pp |
| Vibe Code Bench v1.1.1 | 68.88% | 61.58% | +7.30 pp |
| HLAB-Vals-1.1 (long-horizon legal deliverables) | 12.50% | 5.42% | +7.08 pp |
| Finance Agent v2.1 | 64.70% | 60.81% | +3.89 pp |
| Excel Modeling v1.1 | 66.18% | 62.97% | +3.21 pp |
| Legal Research Bench | 41.35% | 38.46% | +2.89 pp |

The same page reports aggregate resource totals: $1.72 versus $0.07 per test (about 24.6×), duration 51:31 versus 16:59 (about 3.0×), and 17.49m versus 9.26m tokens/test (about 1.9×). Those numbers capture end-to-end consumption across Vals's evaluation harness and give you cost and runtime orders of magnitude at the task level; typical API output length, single-stream decode speed, and GPU throughput need separate benchmarks. The index weights finance, coding, law, tax, and related domains, and gaps of a few points sit inside sampling noise.

Why do long-horizon tasks split so sharply? Quick math shows the mechanism: if 10 dependent steps all have to pass, illustrative independent step accuracies of 95% versus 90% compound to 60% versus 35%. Real agent steps correlate and agents can recover using feedback, yet that compounding effect explains why passing short problems rarely carries over to editing a repository and fixing a broken build. When judging what the flagship buys on high-value tasks, track constraint adherence, error recovery, and acceptance-test pass rates rather than how polished the final message reads.

### Tencent's head-to-head tests confirm the long-horizon terminal gap

The [original chart in the Flash model card appendix](https://huggingface.co/tencent/Hy4-flash/blob/main/assets/benchmark.png) puts both instruction models on the same public tasks. Each runs at its highest available thinking setting, so token budgets vary with that setting. The clearest differentiators follow:

| Tencent head-to-head test | Hy4 | Flash | Lead in points |
|---|---:|---:|---:|
| Terminal-Bench 4.0 (Claude Code harness) | 44.4 | 19.2 | +25.2 |
| ProgramBench (almost-solved criterion) | 30.0 | 16.0 | +14.0 |
| DeepSWE v1.1 (mini-SWE-agent) | 74.9 | 64.6 | +10.3 |
| OSWorld 2.1 (Full, partial credit allowed) | 78.9 | 68.1 | +10.8 |
| AutomationBench v1.0.6 | 56.2 | 52.2 | +4.0 |
| HLE-Full (tools available) | 59.1 | 55.2 | +3.9 |
| MMMU-Pro (instruction models) | 78.6 | 75.8 | +2.8 |

The strongest signal is Terminal-Bench 4.0: a 25.2-point lead in Tencent's run and 24.24 percentage points in Vals. Absolute scores shift with the harness, yet direction and magnitude lock together. Both runs evaluate the same task set, showing consistency across two independent runners. Tencent's internal office tests supply a sharp counterexample: fairly constrained Markdown collaboration finishes nearly tied at 57.7 versus 56.9, whereas Word editing that must preserve document structure with zero collateral damage splits 97.2 versus 46.2 — more than a twofold gap. Even "office work" needs sub-routing based on how cheaply mistakes can be caught and fixed. Meanwhile, MMMU-Pro narrows from 7.6 points at the base stage to 2.8 for instruction models, showing how post-training and evaluation setup reshape deployment gaps; absent ablations, that narrowing belongs to post-training and setup as a whole rather than distillation alone.

### Tencent WorkIndex: Flash beats Preview, still trails the production flagship

[Tencent WorkIndex](https://huggingface.co/tencent/Hy4-flash#task-performance-and-cost) spans WorkBuddy workflows across presentations, documents, spreadsheets, and audio/video processing: production Hy4 scores 51.4, Flash 42.1, and Hy4 Preview 39.7. Claims that "Flash beats Hy4" mix up the older Preview with the production flagship; the actual ranking puts Flash ahead of Preview and 9.3 points behind today's flagship. In text, Tencent estimates Flash's average per-task cost at roughly 1/20 of Hy4's, while the card's cost chart plots roughly ¥5.7 versus ¥0.2 and labels the ratio 24.5×. Rounding or accounting definitions differ slightly between text and chart, leaving a roughly twentyfold gap on this sample; budget real procurement off list prices. The card also cites an 85-user, 259-task internal blind test scoring Flash at 2.79/4 versus Haiku 5.5 at 2.81/4 — a different opponent and rating scale that serves as a head-to-head feel check between Flash and Haiku 5.5.

## 2. Architecture breakdown: where Flash trims the budget

| Item | Hy4 | Hy4 Flash |
|---|---|---|
| Parameters | 770B language backbone, 49B active for text; ViT 1.23B and DFly2 3.3B listed separately | 155.5B backbone (excluding Engram, ViT, and DFly2), Engram about 63.5B; 11.3B active for text; ViT 0.43B and DFly2 0.85B |
| Layers / hidden width | 78 / 6,144 | 42 / 3,072 |
| Experts | 77 MoE layers, 8 of 256 routed + 1 shared, expert intermediate width 2,048 | 41 MoE layers, 16 of 512 routed + 1 shared; routed expert latent width 1,536, intermediate width 1,536 |
| Attention | Gated DSA + cross-layer index reuse, MLA; sparse scoring selects Top-2,048 | 12 sparse IndexPool layers + 30 512-token sliding-window layers; config groups 4 tokens per group, selects up to 512 groups; main attention still reads up to 2,048 tokens |
| Vision | Model card covers text, image, and video understanding; 40-layer ViT | Primary interface describes text and image input; 27-layer ViT. Check the specific serving endpoint and recipe for video support (product audio/video workflows run a full pipeline and reflect product features rather than native endpoint specs) |
| Shared features | 1,048,576-token context, 4-way iHC, 120,832 vocabulary; both use DFly2 reusing target KV and indices for speculative decoding | Same as Hy4 |

Sources: [Hy4 specs and config](https://huggingface.co/tencent/Hy4/blob/main/config.json), [Flash specs and config](https://huggingface.co/tencent/Hy4-flash/blob/main/config.json). Official pages disagree slightly on Flash's headline parameter count: the launch announcement states 224B / 12B, while the open-weights card cites about 220B / 12B, with listed parts summing to roughly 219.8B (plus small unlisted components and rounding) and no full breakdown reconciling the 4B gap. Match scopes before comparing total sizes too: Hy4's 770B covers only the language backbone (excluding vision, adapters, and drafter), while Flash's 220B folds in roughly 63.5B of Engram lookup parameters, so dividing the two skips over pure compute scaling.

**LatentMoE: more experts, smaller matrices.** Count three gated FFN matrices per routed expert as `3 × input width × intermediate width`. Looking strictly at the routed experts fired per token, single-layer compute for Flash versus Hy4 is `(16 × 1,536 × 1,536)/(8 × 6,144 × 2,048) = 37.5%`. Multiplying by the MoE layer ratio 41/77 puts those operators across the full backbone at about 20.0% of the flagship's. That ratio covers the routed expert FFNs themselves; latent projections, shared experts, attention, routers, Engram, and vision sit on top. Both models route a 1/32 fraction, yet communication payloads diverge: under an illustrative model where each token-expert sends its own payload with no destination deduplication at the stated widths, per-token per-layer fan-out is `16×1,536` dimension units for Flash versus `8×6,144` for Hy4 — roughly half. On a live cluster, real wire bytes and P99 hinge on block size, destination coalescing, routing skew, EP topology, and projection placement.

**Engram: offloading local patterns into lookup tables.** Flash queries 2-gram and 3-gram hashed embeddings at four layer positions. The table is large, yet each token pulls only a handful of rows: ~63.5B parameters in BF16 occupy about 127 GB, while two 768-dimensional lookups across four layers read roughly 12 KiB/token in raw logical vectors (before mapping and follow-on ops). Placement drives the hardware bottleneck: push that table into host RAM and the constraint shifts from matrix compute to NUMA, random gathers, and GPU transfers (12 KiB is the logical vector payload; measure actual PCIe traffic on target hardware). Functionally, Engram acts as hashed local memory inside the model, playing a different role from external fact retrieval. Tencent also notes distillation from Hy4 plus RL targeted at shorter outputs, reporting halved average length; actual length reductions vary by task, and published data lacks ablations isolating any single architectural piece.

**Hybrid attention: 1M is addressable length, with different direct reach per layer.** The flagship gives every layer sparse direct access to distant tokens. Flash concentrates direct distant access into 12 layers, while the other 30 attend to the current token plus the preceding 511. Distant facts can still propagate across layers, yet inputs with scattered, tightly coupled evidence and heavy distractors deserve dedicated stress tests — a 1M context spec calls for long-document testing rather than assuming parity.

## 3. Inference systems: from KV capacity to disk footprints

### Where does the "about 1/6" KV figure come from?

Counting only the logical MLA main KV payload, each token stores 512 latent values plus 64 extra RoPE elements per layer — 1,152 B at BF16. Let sequence length be `L` (Top-2,048 caps sparse reads; full historical main KV still has to sit in memory):

- Hy4: approximately `78 × L × 1,152 B`.
- Flash: approximately `[12 × L + 30 × min(L,512)] × 1,152 B` (assuming the backend reclaims SWA pages outside the window and keeps per-token candidate main KV in sparse layers).
- At 1,048,576 tokens, single sequence: roughly 87.75 GiB versus 13.52 GiB — Flash takes 15.4% (about 1/6.49). At 2,048 tokens the ratio climbs to 25.0%, making "about 1/6" a long-context win.

That ballpark matches Tencent's "about 1/6" figure. It tracks raw logical main KV payload alone; indexer cache, compressed-group state, page tables, FP8/quantization scales, alignment padding, and replication across TP ranks add overhead on top. IndexCache reuses indices while main KV remains stored per layer. Hitting the formula in production depends on whether SWA actually recycles pages as a ring buffer. During decode, cache read volume follows selected slots and kernel execution, shaping HBM bandwidth and TTFT differently from total capacity ratio.

### On-disk sizes for four checkpoints

Summing root-level `.safetensors` files across four public Hugging Face repositories in decimal GB (excluding model cards, configs, tokenizer, and runtime allocations):

| Instruction model | BF16 | FP8 |
|---|---:|---:|
| Hy4 | [1,548.93 GB, 245 shards](https://huggingface.co/tencent/Hy4/tree/main) | [786.31 GB, 245 shards](https://huggingface.co/tencent/Hy4-FP8/tree/main) |
| Flash | [440.52 GB, 148 shards](https://huggingface.co/tencent/Hy4-flash/tree/main) | [287.07 GB, 148 shards](https://huggingface.co/tencent/Hy4-flash-FP8/tree/main) |

Flash comes in at roughly 28.4% of Hy4's BF16 size and 36.5% of its FP8 size. The narrower margin in FP8 matches Engram and select modules staying outside FP8, lifting average bytes per parameter above 1 byte across the checkpoint. Both FP8 configs use 128×128 weight blocks with distinct formats: Hy4 uses compressed-tensors, while Flash uses dynamic e4m3 activations and leaves some modules unconverted, so each needs a matching backend loader. File size alone puts Hy4 FP8 past 8×80 GB of single-node HBM; Flash's [vLLM recipe](https://recipes.vllm.ai/tencent/Hy4-flash) puts Engram in CPU RAM by default, keeping GPU residency below raw disk size. Plan capacity by also accounting for max-concurrency KV, graph execution workspaces, vision inputs, EP balance, host memory bandwidth, and per-card peaks — and note that example launch lengths in recipes can sit well under 1M.

[Tencent reports Flash exceeding 150 tokens/s](https://www.tencent.com/tencent-launches-hy4-flash-to-power-high-speed-cost-efficient-ai-deployment-for-everyday-workflows/) on an optimized stack combining a megakernel, 4-bit execution, and DFly. Public text leaves out verifiable concurrency, context length, and full machine specs, so benchmark official BF16/FP8 weights and per-card throughput yourself. Break production load tests into TTFT, TPOT, request-completion P95, mean accepted draft tokens per round, effective request throughput, and GPU-seconds and cost per accepted task. Cover short QA, long prefixes, serial tool calls, and image reading, splitting cold cache, warm cache, and prefix rebuilds after escalation.

## 4. Saving real money in production: price per accepted deliverable

[TokenHub Guangzhou list prices](https://cloud.tencent.com/product/tokenhub) per million tokens (excluding temporary discounts):

| Charge | Hy4 | Flash | Flagship / Flash |
|---|---:|---:|---:|
| Uncached input | ¥6 | ¥0.5 | 12× |
| Output | ¥18 | ¥2 | 9× |
| Cached input | ¥0.30 | ¥0.02 | 15× |

Actual task cost shifts with output length, iteration rounds, external tool fees, retries, human review, and cache rebuilds. Take a simple token-only example: 100K input, 10K output, cache miss costs ¥0.78 on Hy4 and ¥0.07 on Flash. Run everything through Flash first and rerun the 20% that fail acceptance completely on Hy4 (20% is an illustrative fallback rate; measure yours in production), and expected model spend drops to ¥0.226/task — about 71% below going straight to Hy4 — at the cost of one extra Flash pass in latency on escalated requests. That sketch fixes unit prices and excludes tools, concurrency, human effort, and prefix reuse. Reliability of your acceptance check dictates whether savings stick: letting a bad answer slip through usually costs far more than an extra flagship call.

Recommended routing:

- **Flash directly**: templated summaries, document cleanup, first-draft decks, short coding help, and QA backed by retrievable, verifiable evidence. Gate cheaply with format rules, code execution, or source citations.
- **Flash → Hy4**: spreadsheets and financial projections, cross-document comparisons, and long-document agents. Escalate on conflicting formulas, unaligned citations, repeated tool errors, or failed automated checks. Hand Hy4 the raw inputs and validation logs rather than feeding Flash's failed answer as established fact.
- **Start with Hy4**: cross-module refactors, high-value long-horizon jobs lacking cheap acceptance checks, and workflows where one miss triggers heavy labor or risk. Keep human review on finance, tax, and legal output; high benchmark scores never replace professional sign-off.

In production A/B tests, pair identical tasks, tools, inputs, and policy settings. Log success rate, escalation rate, false accepts, and P95, then plot two curves: cost per accepted task at a fixed quality bar, and acceptance rate at a fixed budget. Skip estimating escalation upside from aggregate leaderboard scores — directly measure the conditional recovery rate: of the tasks Flash fails, how many does Hy4 rescue?

## 5. Tencent Hy License 1.0: commercial use allowed, with two sharp thresholds

I diffed the [Hy4 LICENSE](https://github.com/Tencent-Hunyuan/Hy4/blob/main/LICENSE) and [Hy4 Flash LICENSE](https://github.com/Tencent-Hunyuan/Hy4-flash/blob/main/LICENSE) word for word; both official GitHub files are identical. It builds on Apache 2.0 and adds Section 10, making these open weights with additional terms for large MaaS operators. The [Apache 2.0 license on Hy4 Preview](https://github.com/Tencent-Hunyuan/Hy4-preview/blob/main/LICENSE) applies only to Preview; production Hy4 and Flash follow 1.0. Here is an engineering reading of the text — route contract decisions through legal counsel.

| Scenario | Reading of the terms |
|---|---|
| Self-hosting for internal R&D, inference, or fine-tuning | Section 10.3 exempts Section 10.2 strictly for internal use where the work, derivatives, and their outputs are never provided to third parties. External reports or generated deliverables fall outside this internal exception, sending you back to check MaaS and related clauses. |
| Embedded product | Exposing capability only inside a specific feature or workflow without general-purpose model access for end users qualifies for the Section 10.1 MaaS exclusion. Pure pass-through to an independently operated third-party model service is also excluded; self-hosting for general external inference or fine-tuning still counts as MaaS even if labeled a "proxy." |
| Self-operated general API / remote fine-tuning | Offering third parties remote inference or fine-tuning where they supply inputs, parameters, or training data falls inside Section 10.1 MaaS. Operating such a service while meeting either threshold below requires separate written permission from Tencent (email counts) before using or continuing to use the work under Section 10.2. |
| Mirroring, quantized weights, or fine-tuned redistribution | Section 4 requires attaching the license, prominently marking changes, preserving applicable copyright/patent/trademark/attribution notices, and carrying NOTICE if present. You may license your own modifications, provided nothing removes, restricts, or conflicts with Section 10, which flows downstream. Section 6 grants no right to use Tencent trademarks for endorsement. |
| Distillation and synthetic data | Section 1 explicitly defines weights altered by fine-tuning, quantization, distillation, merging, or pruning as derivatives. No clause blanket-bans commercial use of outputs or training on them; however, whether training a separate model from scratch solely on Hy4 API outputs as teacher data creates derivative weights stays ambiguous in the text. Have counsel review before shipping, seek written clarification if needed, and check the API provider's own terms of service. |

The two thresholds, joined by **or**:

1. **Worldwide cumulative gross revenue exceeding US$50 million (or equivalent) across any consecutive 12 months.** That counts gross revenue rather than profit, across all sources regardless of whether they touch Hy4. Legal Entity sweeps in controlling, controlled, and commonly controlled entities — assess the group, not a single signing subsidiary or a single calendar year.
2. **More than 100 million monthly active users in any calendar month for the intended product or service.** Count total active users of the product or service, beyond users touching its Hy4 feature. Both clauses say "exceeds" rather than "at least," though procurement should leave clear headroom rather than cutting it close to the line.

Two misreads crop up repeatedly. First: "Our API makes no money yet, so no separate license is needed" — if the Legal Entity operating MaaS crosses the group revenue line, zero revenue on that API still triggers permission. Second: "We have 100M MAU, so any internal use needs a license" — check Section 10's gating conditions first: MaaS scope, the embedded-feature exclusion, and purely internal use. Before contracting or redistributing, archive the LICENSE from the exact downloaded revision and have compliance verify group boundaries, user definitions, and deployment form.

## Conclusion

The real divide between these two models is how much budget it takes to deliver tough, long-horizon work. Flash uses a thinner backbone, latent-space experts, local lookups, and sliding windows to pull everyday tasks into high-volume pricing. Hy4 earns its keep where errors compound, evidence must span globally, or the model has to recover on its own. Engineers need task-level acceptance rates to set routes; procurement needs a capacity model first, followed by a MaaS reading against the license text. Those three questions map to evals, sizing, and license language — no single leaderboard, active-parameter figure, or "open-source" label answers all three.

## Appendix: adding DeepSeek-V4.1-Flash-1017 to the three-way ranking

This comparison covers post-trained releases: production Hy4, production Hy4 Flash, and DeepSeek-V4.1-Flash-1017, shipped October 17, 2026 (distinct from the September initial V4.1-Flash and from V4-Flash). Two carry the Flash label, yet head-to-head scores put them in different capability tiers. Independent results, Tencent's runs, and DeepSeek's self-reported figures follow separately.

### Independent evaluations: 1017 edges ahead overall; Hy4 holds complex terminal tasks

Using the same November 21 [Vals Index snapshot](https://www.vals.ai/benchmarks/vals_index) and verifying records for [Hy4](https://www.vals.ai/models/tencent_hy4), [Hy4 Flash](https://www.vals.ai/models/tencent_hy4-flash), and [1017](https://www.vals.ai/models/deepseek_deepseek-v4.1-flash-1017): 1017 ran in Max reasoning mode. Subtests use their own endpoints and output budgets, so the table reflects task performance under each model's live serving setup.

| Independent evaluation (matching name and version) | Hy4 | Hy4 Flash | DeepSeek 1017 (Max) | 1017 vs. Hy4 |
|---|---:|---:|---:|---:|
| Vals Index (industry-weighted) | 57.87% | 49.16% | **59.66%** | +1.79 pp |
| Terminal-Bench 4.0 (terminal tasks) | **39.39%** | 15.15% | 31.82% | −7.57 pp |
| Vibe Code Bench v1.1.1 | 68.88% | 61.58% | **74.64%** | +5.76 pp |
| Finance Agent v2.1 (multistep financial analysis) | **64.70%** | 60.81% | 62.93% | −1.77 pp |
| EMB v1.1 (Excel modeling) | 66.18% | 62.97% | **69.17%** | +2.99 pp |
| Tax Agent Bench | 34.40% | 23.25% | **44.35%** | +9.95 pp |
| HLAB-Vals-1.1 (long-horizon legal deliverables) | 12.50% | 5.42% | **14.17%** | +1.67 pp |
| Vals Index cost/test | $1.72 | **$0.07** | $0.66 | ~0.38× |

1017 edges Hy4 by just 1.79 pp overall, with each entry reporting standard errors around 1.1 pp — squarely inside noise, with public records lacking enough detail for a paired significance test. Task splits are far more actionable: Hy4 leads terminal work by 7.57 pp, while 1017 leads tax agents by 9.95 pp. Against Hy4 Flash, 1017 gains 10.50 pp overall and 16.67 pp on terminal tasks, at roughly 9.4× the cost per test. As a second independent yardstick, the [Artificial Analysis v5.0.2 direct comparison](https://artificialanalysis.ai/models/comparisons/tencent-hy4-vs-deepseek-v4-1-flash-1017) scores Hy4 at 35 and 1017 Max at 32 (High 29, non-reasoning 19, shown as integers). That suite weights tasks differently and omits Hy4 Flash, making it useful specifically for checking Hy4 against 1017.

### Tencent head-to-head: 1017 hugs the flagship on coding agents; office and vision split by task

The table pulls from [Tencent's full official Hy4 Flash chart](https://huggingface.co/tencent/Hy4-flash/blob/main/assets/benchmark.png). All three models use their highest available reasoning setting, coding tests share the listed harness, and WorkIndex runs through WorkBuddy CLI; bold marks the highest observed score in each row. Because Tencent both builds the Hy4 models and ran the tests, pair internal-task numbers with independent retests.

| Tencent evaluation (points) | Hy4 | Hy4 Flash | DeepSeek 1017 (Max) |
|---|---:|---:|---:|
| DeepSWE v1.1 (repository repair) | **74.9** | 64.6 | 73.8 |
| ProgramBench (Almost Solved) | **30.0** | 16.0 | 29.0 |
| Terminal-Bench 4.0 (Claude Code) | **44.4** | 19.2 | 40.0 |
| APEX-Agents v1.1 (Pass@1) | **75.2** | 63.1 | 72.9 |
| HLE-Full (tools available) | **59.1** | 55.2 | 57.1 |
| MMMU-Pro | **78.6** | 75.8 | 76.7 |
| ZeroBench-main (tools available, Pass@5) | **55.4** | 45.8 | 16.5 |
| WorkIndex (eight office tasks) | **51.4** | 42.1 | ~44.4¹ |
| WordEditBench (structure-preserving edits) | **97.2** | 46.2 | 53.5 |
| MdCoEditBench (local Markdown editing) | **57.7** | 56.9 | 29.2 |

¹ The 44.4 for 1017 is a rounded equal-weight average of the eight published subscores; Hy4 and Hy4 Flash use Tencent's stated totals. In a separate [WorkBuddy blind user test](https://huggingface.co/tencent/Hy4-flash/blob/main/assets/blind-evaluation-en.png), 1017 hits 3.09/4 satisfaction versus 2.79/4 for Hy4 Flash, with median times of 10.3 and 6.7 minutes. Judging by feel, the fastest response is rarely the one users prefer; production Hy4 was left out of that blind test.

Across sources, the Terminal-Bench 4.0 ranking holds steady: both Tencent (Claude Code) and [Vals (Mini-SWE-agent)](https://www.vals.ai/benchmarks/terminal-bench-4) order them Hy4 > 1017 > Hy4 Flash (read the rank rather than subtracting scores across harnesses). On 1017's own report, [DeepSeek's October 17 update](https://api-docs.deepseek.com/updates/#deepseek-v41-flash-1017-update) lists 42.3 on Terminal-Bench 4.0, 77.0 on DeepSWE v1.1 (Mini-SWE-V2), and 51.0 on ZeroBench-main. ZeroBench sits 34.5 points above Tencent's 16.5 — even with both labeled tool-assisted Pass@5, public data leaves the cause unresolved between the model and test setup. If a vision toolchain matters to your deployment, retest it with fixed tool interfaces, image inputs, budget, and scorer.

**How to choose:** Start trials with Hy4 for complex terminal work and structure-sensitive document editing. Put 1017 Max in the same bake-off for tax, cross-file repo tasks, or a middle ground between flagship capability and API spend. Keep Hy4 Flash as the starting point for everyday Markdown and light office tasks backed by automatic checks. Run routing evals twice — once with identical tasks, tools, and time or cost caps, and once with each model tuned to its best settings — logging first-pass acceptance, post-retry acceptance, and cost per accepted deliverable. That separates who has the higher ceiling from who delivers more inside a fixed budget.
