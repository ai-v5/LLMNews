---
layout: post
title: "Hunyuan Hy4 vs. Hy4 Flash: What does the flagship premium buy in capability, inference architecture and weight licensing?"
date: 2026-11-25T18:02:00+08:00
summary: "Released weights and configurations, Tencent's side-by-side evaluations and independent Vals AI results quantify Flash's trade-offs on everyday and long-horizon tasks. We examine KV cache, LatentMoE, Engram and the commercial thresholds in Tencent Hy License 1.0."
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
translated_on: '2026-12-26'
source_sha256: 5536a320c2f02f1601700e904063412d2f288c95d928b50e5ef80da589610700
editorial_version: v2
last_modified_at: '2026-12-26'
---


**Flash makes a reasonable default, with measurable trade-offs against the flagship.** The gap can be small on short coding problems, text comprehension and clearly structured document tasks. It widens when a model must repeatedly call tools, verify results and recover from failure. Tencent's base models differed by just **0.3 points** on MBPP-plus, while Vals AI found a **24.24 percentage-point** difference on Terminal-Bench 4.0. On the same Vals Index leaderboard, the flagship scored **57.87%** and Flash **49.16%**, with reported costs per test of **$1.72 and $0.07**. Routing difficult cases to the expensive model makes more sense than paying flagship rates for every token.

Hy4 here refers to the production flagship announced November 4 with weights released November 20, distinct from the earlier Hy4 Preview. Flash is the version announced November 16 with weights released November 18. Both ship as an instruction model, official FP8, and a pretrained base. Our [earlier six-model comparison]({{ '/en/2026/11/18/hunyuan-hy4-deepseek-glm-kimi/' | relative_url }}) captured weight availability as of November 18; this piece uses the released production weights and configs directly.

## 1. Capability gaps vary by task

### Base models: Short programs versus dependable engineering

These are [Tencent's side-by-side few-shot results for both bases](https://huggingface.co/tencent/Hy4-flash#pretrained-model-capability). Differences are Hy4 minus Flash in percentage points. The results describe the base models with specified prompts and scoring, separate from chat, agent or production retrieval performance.

| Representative test | Shots | Hy4 Base | Flash Base | Difference |
|---|---:|---:|---:|---:|
| MBPP-plus short programs | 3 | 74.0 | 73.7 | +0.3 |
| U-MATH | 5 | 71.6 | 69.8 | +1.8 |
| MMLU-Pro | 5 | 73.9 | 71.1 | +2.8 |
| SuperGPQA | 5 | 62.7 | 57.8 | +4.9 |
| MMMU-Pro (Standard, 10 options) | 4 | 59.6 | 52.0 | +7.6 |
| Chinese SimpleQA | 5 | 83.9 | 74.6 | +9.3 |
| SimpleQA | 5 | 57.2 | 37.5 | +19.7 |

**The distribution of differences is more informative than the mean.** Flash retains many local patterns and performs well when reasoning tasks are unambiguous. Closed-book factual QA and some joint image-text reasoning show larger gaps. SimpleQA suggests pairing Flash with retrieval and checking each factual claim. The 19.7-point gap cannot be projected onto retrieval-assisted tasks. On Tencent's internal coding and agent validation set, bits per byte (lower is better) run 0.185 versus 0.198, putting Flash about 7.0% higher. Even with similar short-code scores, the models assign different probabilities to this sequence set. The internal data are unavailable, and BPB has no direct conversion to agent success rate. Tencent also notes that the bases sometimes miss the few-shot output format, which may affect individual scores.

### Instruction models: terminal, tax, and long legal work diverge far more than single spreadsheet edits

The following uses the [same Vals Index leaderboard](https://www.vals.ai/benchmarks/vals_index) and the [flagship](https://www.vals.ai/models/tencent_hy4) and [Flash](https://www.vals.ai/models/tencent_hy4-flash) records as of November 21. Launch-day scores are excluded. The records describe different default API providers, and subtests may use different serving settings. These third-party product results do not control for hardware, weight precision or inference budget.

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

The leaderboard reports **$1.72 / $0.07** per test, a **24.6×** cost difference, duration **51:31 / 16:59**, about **3.0×**, and **17.49m / 9.26m** tokens/test, about **1.9×**. These are Vals aggregates. They do not give typical API response length, single-stream decode speed or GPU performance. The index weights finance, coding, law, tax and other categories. It has no claim to measure universal intelligence, and small differences are subject to sampling error.

Why do longer tasks diverge? Quick math shows the mechanism: if 10 dependent steps all have to pass, illustrative independent step accuracies of 95% versus 90% compound to 60% versus 35%. Actual steps are dependent and agents can use feedback to correct themselves. Still, writing a short program gives little assurance that a model can finish changing a repository and recover from build failures. For high-value tasks, assess the flagship's **constraint adherence, recovery from errors and acceptance-test results** as well as its final response.

### Tencent's head-to-head tests confirm the long-horizon terminal gap

The [original chart in the Flash model card appendix](https://huggingface.co/tencent/Hy4-flash/blob/main/assets/benchmark.png) puts both instruction models on the same public tasks. Each uses its highest available thinking setting, which can entail different token budgets. Some particularly informative differences follow.

| Tencent head-to-head test | Hy4 | Flash | Lead in points |
|---|---:|---:|---:|
| Terminal-Bench 4.0 (Claude Code harness) | 44.4 | 19.2 | +25.2 |
| ProgramBench (almost-solved criterion) | 30.0 | 16.0 | +14.0 |
| DeepSWE v1.1 (mini-SWE-agent) | 74.9 | 64.6 | +10.3 |
| OSWorld 2.1 (Full, partial credit allowed) | 78.9 | 68.1 | +10.8 |
| AutomationBench v1.0.6 | 56.2 | 52.2 | +4.0 |
| HLE-Full (tools available) | 59.1 | 55.2 | +3.9 |
| MMMU-Pro (instruction models) | 78.6 | 75.8 | +2.8 |

**On Terminal-Bench 4.0 Tencent found a 25.2-point gap and Vals found 24.24 points.** Absolute scores differ but direction and magnitude agree. These are **two evaluators using the same task set**, leaving replication across datasets open. Tencent's internal office tests supply a sharp counterexample: fairly constrained Markdown collaboration finishes nearly tied at 57.7 versus 56.9, whereas Word editing that must preserve document structure with zero collateral damage splits 97.2 versus 46.2 — more than a twofold gap. Even “office work” warrants finer routing by how cheaply failures can be detected and corrected. The MMMU-Pro gap narrows from 7.6 points for the bases to 2.8 for the instruction models. Deployment outcomes depend on post-training and evaluation settings. Without ablations the narrowing cannot all be attributed to distillation.

### Tencent WorkIndex: Flash beats Preview, still trails the production flagship

[Tencent WorkIndex](https://huggingface.co/tencent/Hy4-flash#task-performance-and-cost) spans WorkBuddy workflows across presentations, documents, spreadsheets, and audio/video processing: production Hy4 scores 51.4, Flash 42.1, and Hy4 Preview 39.7. Flash beats the older Preview on these tasks and trails the flagship by **9.3 points**. Tencent's text puts Flash's mean task cost at about **1/20** of the flagship's. The card's cost chart shows roughly **¥5.7 / ¥0.2** and labels the ratio **24.5×**. The text and chart differ in definition or rounding. They support a roughly twentyfold gap on this sample, without establishing list prices or an SLA. A separate blind test with 85 internal users and 259 tasks reports satisfaction of 2.79/4 for Flash and 2.81/4 for Haiku 5.5. Its opponent and scale differ, so it cannot quantify the Hy4 versus Flash gap.

## 2. Architecture breakdown: where Flash trims the budget

| Item | Hy4 | Hy4 Flash |
|---|---|---|
| Parameters | 770B language backbone, 49B active for text. ViT 1.23B and DFly2 3.3B listed separately. | 155.5B backbone excluding Engram, ViT and DFly2. Engram about 63.5B, 11.3B active for text, ViT 0.43B and DFly2 0.85B. |
| Layers / hidden width | 78 / 6,144 | 42 / 3,072 |
| Experts | 77 MoE layers, 8 of 256 routed plus 1 shared, expert intermediate dimension 2,048 | 41 MoE layers, 16 of 512 routed plus 1 shared. Routed latent and intermediate dimensions both 1,536. |
| Attention | Gated DSA with cross-layer index reuse, MLA. Sparse scoring selects Top-2,048. | 12 sparse IndexPool layers and 30 layers with a 512-token window. Configuration groups 4 tokens and selects at most 512 groups. Main attention still reads at most 2,048 tokens. |
| Vision | Model card covers text, image and video understanding. 40-layer ViT. | Main interface describes text and image input. 27-layer ViT. Verify video for the specific service and recipe. Product audio/video workflows cannot establish native endpoint capabilities. |
| Shared features | 1,048,576-token context, four-way iHC and vocabulary of 120,832. Both use DFly2 to reuse target-model KV and indices for speculative decoding. | Same as Hy4 |

Sources: [Hy4 specifications and configuration](https://huggingface.co/tencent/Hy4/blob/main/config.json), [Flash specifications and configuration](https://huggingface.co/tencent/Hy4-flash/blob/main/config.json). The Flash launch gave **224B / 12B** and the open-weights card gives **about 220B / 12B**. Listed components total around 219.8B, with small unlisted components and rounding. The releases do not reconcile the 4B difference in full or identify any removed weights. The flagship's 770B is the language backbone excluding vision, adapters and drafter. Dividing by Flash's Engram-inclusive 220B would not give a pure compute reduction.

**LatentMoE increases expert count while shrinking the matrices.** Count three gated FFN matrices per routed expert as `3 × input dimension × intermediate dimension`. For routed experts selected per token, the per-layer Flash/flagship ratio is `(16 × 1,536 × 1,536)/(8 × 6,144 × 2,048) = 37.5%`. Multiplying by 41/77 gives about **20.0%** of the flagship's work in these operators across the backbone. This excludes latent projections, shared experts, attention, routers, Engram and vision. Both route a fraction of **1/32**, yet all-to-all traffic may differ. If each token-expert sends one independent payload, with no destination deduplication and exchange at the indicated widths, per-token per-layer fan-out is `16×1,536` dimension units for Flash and `8×6,144` for the flagship, about half as much. On a live cluster, real wire bytes and P99 hinge on block size, destination coalescing, routing skew, EP topology, and projection placement.

**Engram: offloading local patterns into lookup tables.** Flash queries 2-gram and 3-gram hashed embeddings at four layer positions. Each token reads selected entries from the large table. About 63.5B parameters in BF16 would occupy **127 GB**. Across four layers with two 768-dimensional lookups per layer, raw vectors total about **12 KiB/token**, excluding mapping and downstream operations. Placing the table in host memory may shift the bottleneck to NUMA, random gathers and GPU transfers. The 12 KiB is logical vector size, without PCIe measurements. Hashed local memory differs from external fact retrieval. Comparing the two models cannot isolate Engram's contribution. Tencent also reports distillation from Hy4 and RL aimed at shortening output. Its claimed halving of mean output does not guarantee a 50% reduction on every task or identify any individual architectural cause.

**Hybrid attention makes 1M positions addressable, with different access in each layer.** The flagship sparsely accesses distant tokens in each layer. Flash concentrates direct distant access into 12 layers, while the other 30 attend to the current token plus the preceding 511. Distant information can still propagate across layers. Test long inputs with interdependent, scattered evidence and many distractors separately. A shared 1M context specification cannot establish equal long-document performance.

## 3. Inference systems: from KV capacity to disk footprints

### Where does the “about 1/6” KV figure come from?

For the logical MLA main KV payload alone, each layer stores 512 latent values plus 64 additional RoPE elements per token. At BF16 this gives **1,152 B**. Let length be `L`. Selecting Top-2,048 does not cap the history that must be stored.

- Hy4: approximately `78 × L × 1,152 B`.
- Flash: approximately `[12 × L + 30 × min(L,512)] × 1,152 B` (assuming the backend reclaims SWA pages outside the window and keeps per-token candidate main KV in sparse layers).
- At **1,048,576 tokens** for one sequence, about **87.75 GiB / 13.52 GiB**. Flash uses **15.4% (about 1/6.49)**. At **2,048 tokens** the ratio is **25.0%**. The 1/6 ratio does not carry over to short contexts.

This order-of-magnitude estimate is close to Tencent's **about 1/6** claim but does not reproduce its measurement. It excludes indexer cache, compressed-group state, page tables, FP8/quantization scales, alignment and replication across TP backends. IndexCache index reuse does not imply cross-layer sharing of main KV. Whether SWA pages are recycled as a ring determines whether the formula describes real capacity. Decode cache read traffic depends on selected slots and actual kernels. Capacity ratios cannot directly predict HBM bandwidth or TTFT ratios.

### On-disk sizes for four checkpoints

These totals cover root-level **.safetensors** files in four public Hugging Face directories. They exclude model cards, configs, tokenizer and runtime allocations. GB are decimal.

| Instruction model | BF16 | FP8 |
|---|---:|---:|
| Hy4 | [1,548.93 GB, 245 shards](https://huggingface.co/tencent/Hy4/tree/main) | [786.31 GB, 245 shards](https://huggingface.co/tencent/Hy4-FP8/tree/main) |
| Flash | [440.52 GB, 148 shards](https://huggingface.co/tencent/Hy4-flash/tree/main) | [287.07 GB, 148 shards](https://huggingface.co/tencent/Hy4-flash-FP8/tree/main) |

Flash therefore occupies about **28.4% of the flagship's BF16 files and 36.5% of its FP8 files**. The smaller advantage in FP8 is consistent with Engram and other Flash components remaining outside FP8. An entire FP8 checkpoint need not use exactly one byte per weight. Both FP8 configs use 128×128 weight blocks. The flagship uses compressed-tensors, while Flash uses e4m3 dynamic activations and excludes some modules from conversion. Each requires a backend that handles its format. The flagship's FP8 files alone exceed 8×80 GB. Flash's [vLLM recipe](https://recipes.vllm.ai/tencent/Hy4-flash) places Engram in CPU RAM by default, so download size need not set a GPU residency floor. Also check KV at maximum concurrency, graph workspace, visual inputs, EP balance, host bandwidth and peak per-card usage. The example launch length in a recipe may be much shorter than 1M.

[Tencent reports Flash exceeding 150 tokens/s](https://www.tencent.com/tencent-launches-hy4-flash-to-power-high-speed-cost-efficient-ai-deployment-for-everyday-workflows/) on an optimized stack combining a megakernel, 4-bit execution, and DFly. The public text lacks matching concurrency, context length and full machine specifications for verification. It does not measure arbitrary nodes running the official BF16/FP8 weights, and one stream's speed differs from throughput per card. Production tests should distinguish TTFT, TPOT, request completion P95, mean accepted draft tokens per round, useful request throughput and GPU seconds and cost per accepted task. Cover at least short QA, long prefixes, sequential tool calls and image reading. Distinguish cold cache, warm cache and prefix reconstruction after escalation.

## 4. Routing by cost per accepted deliverable

[TokenHub Guangzhou list prices](https://cloud.tencent.com/product/tokenhub) per million tokens (excluding temporary discounts):

| Charge | Hy4 | Flash | Flagship / Flash |
|---|---:|---:|---:|
| Uncached input | ¥6 | ¥0.5 | 12× |
| Output | ¥18 | ¥2 | 9× |
| Cached input | ¥0.30 | ¥0.02 | 15× |

Actual task cost shifts with output length, iteration rounds, external tool fees, retries, human review, and cache rebuilds. For **100K input and 10K output with a cache miss**, tokens alone cost **¥0.78** for the flagship and **¥0.07** for Flash. If Flash handles every task first and 20% fail acceptance and rerun fully on the flagship, expected model cost is **¥0.226/task**, about **71%** below going straight to the flagship. Escalated samples incur one extra Flash run's latency. This example assumes fixed charges and excludes tools, concurrency, people and prefix reuse. **20% is an assumed fallback rate.** The reliability of acceptance testing matters more than this cost ratio.

Suggested routing:

- **Flash directly**: templated summaries, document cleanup, first-draft decks, short coding help, and QA backed by retrievable, verifiable evidence. Gate cheaply with format rules, code execution, or source citations.
- **Flash → Hy4**: spreadsheets and financial projections, cross-document comparisons, and long-document agents. Escalate on conflicting formulas, unaligned citations, repeated tool errors, or failed automated checks. Give the flagship necessary source materials and validation records, without presenting a failed answer as established fact.
- **Start with Hy4.** Cross-module code edits, high-value long-horizon tasks without cheap acceptance checks, or cases where one failure creates substantial labor or risk. Finance, tax and legal work still need human review. Leaderboard differences do not constitute professional endorsement.

In production A/B tests, pair identical tasks, tools, inputs, and policy settings. Record success, escalation, false acceptance and P95. Plot cost per accepted task at fixed quality, and acceptance rate at fixed cost. Measure conditional recovery directly on the subset Flash failed. Overall leaderboard accuracy cannot tell how many of those cases the flagship will rescue.

## 5. Tencent Hy License 1.0: commercial use allowed, with two sharp thresholds

A word-for-word comparison of the [Hy4 LICENSE](https://github.com/Tencent-Hunyuan/Hy4/blob/main/LICENSE) and [Hy4 Flash LICENSE](https://github.com/Tencent-Hunyuan/Hy4-flash/blob/main/LICENSE) found identical official GitHub files. The license builds on Apache 2.0 and adds Section 10. These are **open weights with additional terms for large MaaS operators**. The [Apache 2.0 license for Hy4 Preview](https://github.com/Tencent-Hunyuan/Hy4-preview/blob/main/LICENSE) does not carry over. The following is a reading of the text, separate from legal advice for individual circumstances.

| Scenario | Reading of the terms |
|---|---|
| Self-hosting for internal R&D, inference or fine-tuning | Section 10.3 exempts Section 10.2 only for **exclusively internal use**, with neither the work, derivatives nor their outputs made available to third parties. External reports or generated materials cannot directly claim this internal exception. A separate license does not follow automatically either. Check MaaS and other conditions. |
| Embedded product | Providing capability only within a particular feature or workflow, without general-purpose model access for end users, is excluded from MaaS under Section 10.1. Simply forwarding to an independently operated third-party model service is also excluded. Hosting a model yourself and allowing general external inference/fine-tuning does not meet that exclusion just because the service is called a proxy. |
| Operating a general API or remote fine-tuning service | Giving third parties remote inference or fine-tuning and letting them supply inputs, parameters or training data falls within Section 10.1 MaaS. Operators that meet **either** threshold below need separate written permission from Tencent, including by email, before using or continuing to use the work under Section 10.2. |
| Mirroring, delivering quantized weights or distributing fine-tuned models | Section 4 requires including the license, prominently marking modifications, retaining applicable copyright/patent/trademark/attribution notices and including applicable NOTICE material if present. Terms for your changes cannot remove, restrict or conflict with Section 10, which continues downstream. Section 6 grants no right to use Tencent trademarks for endorsement. |
| Distillation and synthetic data | Section 1 explicitly includes weights modified through fine-tuning, quantization, distillation, merging and pruning among derivatives. **There is no blanket prohibition on commercial use of all outputs or on training with them.** The text leaves unclear whether a separate model trained from scratch using only Hy4 API outputs as teacher data is a derivative weight set. Have counsel check before release and obtain written clarification when needed. Review the API service agreement as well. Self-hosted weight terms cannot simply be assumed to apply. |

The two thresholds, joined by **or**:

1. **Worldwide cumulative gross revenue exceeding US$50 million (or equivalent) across any consecutive 12 months.** That counts gross revenue rather than profit, across all sources regardless of whether they touch Hy4. The license defines Legal Entity to include controlling, controlled and commonly controlled entities. A contracting subsidiary alone or a single calendar year may give the wrong scope.
2. **More than 100 million monthly active users in any calendar month for the intended product or service.** Count total active users of the product or service, beyond users touching its Hy4 feature. Both thresholds say “exceeds” rather than “at least,” but procurement should examine more than whether a figure falls exactly on the threshold.

A common error is to assume an API generating zero revenue needs no separate permission. A MaaS operator may already meet the group-level revenue threshold. Conversely, 100 million monthly active users alone cannot determine licensing for all internal uses. Section 10 first requires examining MaaS scope, the specific-function exclusion and the conditions for internal use. Keep the LICENSE from the actual downloaded revision and have compliance review the group boundary, user definition and planned deployment before contracting or redistributing.

## Conclusion

The practical difference is **how much budget each model needs to deliver difficult long-horizon work**. Flash uses a thinner backbone, latent-space experts, local lookups, and sliding windows to pull everyday tasks into high-volume pricing. The flagship earns its place where errors accumulate, evidence must be integrated globally or the model must recover itself. Engineers need task-level acceptance rates to choose routes. Procurement needs a capacity model for the weights and the license text to determine whether the service qualifies as MaaS. No overall leaderboard, active parameter count or claim of open sourcing can answer all three.

## Appendix: adding DeepSeek-V4.1-Flash-1017 to the three-way ranking

The post-trained models here are production **Hy4**, production **Hy4 Flash** and **DeepSeek-V4.1-Flash-1017**, released October 17, 2026. The latter is distinct from the initial September V4.1-Flash and from V4-Flash. Two carry the Flash label, yet head-to-head scores put them in different capability tiers. Independent tests, Tencent comparisons and DeepSeek's own results are reported separately.

### Independent evaluations: 1017 edges ahead overall; Hy4 holds complex terminal tasks

The [November 21 Vals Index snapshot](https://www.vals.ai/benchmarks/vals_index) and the model records for [Hy4](https://www.vals.ai/models/tencent_hy4), [Hy4 Flash](https://www.vals.ai/models/tencent_hy4-flash) and [1017](https://www.vals.ai/models/deepseek_deepseek-v4.1-flash-1017) underpin this comparison. The 1017 record reports Max reasoning. Endpoints and output budgets may differ across tests. The table measures task results for each serving setup without holding token counts constant.

| Independent evaluation (matching name and version) | Hy4 | Hy4 Flash | DeepSeek 1017 (Max) | 1017 relative to Hy4 |
|---|---:|---:|---:|---:|
| Vals Index (industry-weighted) | 57.87% | 49.16% | **59.66%** | +1.79 pp |
| Terminal-Bench 4.0 (terminal tasks) | **39.39%** | 15.15% | 31.82% | −7.57 pp |
| Vibe Code Bench v1.1.1 | 68.88% | 61.58% | **74.64%** | +5.76 pp |
| Finance Agent v2.1 (multistep financial analysis) | **64.70%** | 60.81% | 62.93% | −1.77 pp |
| EMB v1.1 (Excel modeling) | 66.18% | 62.97% | **69.17%** | +2.99 pp |
| Tax Agent Bench | 34.40% | 23.25% | **44.35%** | +9.95 pp |
| HLAB-Vals-1.1 (long-horizon legal deliverables) | 12.50% | 5.42% | **14.17%** | +1.67 pp |
| Vals Index cost/test | $1.72 | **$0.07** | $0.66 | About 0.38× |

1017 leads Hy4 overall by just **1.79 pp**. Both report standard errors around 1.1 pp, and public records are insufficient to test the paired difference or establish dominance. Task splits are far more actionable: Hy4 leads terminal work by 7.57 pp, while 1017 leads tax agents by 9.95 pp. Against Hy4 Flash, 1017 leads by **10.50 pp overall and 16.67 pp on terminal tasks**, at about 9.4 times the cost per test. On a separate measure, the [Artificial Analysis v5.0.2 direct comparison](https://artificialanalysis.ai/models/comparisons/tencent-hy4-vs-deepseek-v4-1-flash-1017) gives Hy4 **35** and 1017 Max **32** (High 29, non-reasoning 19, displayed as integers). Tasks and weights differ, and that comparison omits Hy4 Flash. It cannot fill in a three-way ranking.

### Tencent head-to-head: 1017 hugs the flagship on coding agents; office and vision split by task

The table excerpts [Tencent's full official Hy4 Flash chart](https://huggingface.co/tencent/Hy4-flash/blob/main/assets/benchmark.png). Each model uses its highest available reasoning setting, coding tests use the named common framework and WorkIndex uses WorkBuddy CLI. Bold marks the highest observed value in each row, without implying significance. Tencent both supplied models and ran the tests. Internal tasks warrant independent replication.

| Tencent evaluation (points) | Hy4 | Hy4 Flash | DeepSeek 1017 (Max) |
|---|---:|---:|---:|
| DeepSWE v1.1 (repository repair) | **74.9** | 64.6 | 73.8 |
| ProgramBench (Almost Solved) | **30.0** | 16.0 | 29.0 |
| Terminal-Bench 4.0 (Claude Code) | **44.4** | 19.2 | 40.0 |
| APEX-Agents v1.1 (Pass@1) | **75.2** | 63.1 | 72.9 |
| HLE-Full (tools available) | **59.1** | 55.2 | 57.1 |
| MMMU-Pro | **78.6** | 75.8 | 76.7 |
| ZeroBench-main (tools available, Pass@5) | **55.4** | 45.8 | 16.5 |
| WorkIndex (eight office tasks) | **51.4** | 42.1 | About 44.4¹ |
| WordEditBench (structure-preserving edits) | **97.2** | 46.2 | 53.5 |
| MdCoEditBench (local Markdown editing) | **57.7** | 56.9 | 29.2 |

¹ The 44.4 for 1017 is a rounded equal-weight mean of the eight published subscores. For Hy4 and Hy4 Flash we use Tencent's stated totals. In a separate [WorkBuddy blind user test](https://huggingface.co/tencent/Hy4-flash/blob/main/assets/blind-evaluation-en.png), 1017 hits 3.09/4 satisfaction versus 2.79/4 for Hy4 Flash, with median times of 10.3 and 6.7 minutes. The fastest model need not give users the most satisfying result. The blind test omitted production Hy4, leaving its rank unknown.

**Which differences hold across sources?** On the same Terminal-Bench 4.0 set, Tencent (Claude Code) and [Vals (Mini-SWE-agent)](https://www.vals.ai/benchmarks/terminal-bench-4) both find **Hy4 > 1017 > Hy4 Flash**, though scores across harnesses cannot be directly subtracted. On 1017's own report, [DeepSeek's October 17 update](https://api-docs.deepseek.com/updates/#deepseek-v41-flash-1017-update) lists 42.3 on Terminal-Bench 4.0, 77.0 on DeepSWE v1.1 (Mini-SWE-V2), and 51.0 on ZeroBench-main. The latter differs by 34.5 points from Tencent's **16.5**. Even though both are tool-assisted Pass@5, public evidence cannot assign the difference to the model or any single setting. For a vision toolchain, retest with fixed tools, images, budget and scorer.

**How to choose:** Start trials with Hy4 for complex terminal work and structure-sensitive document editing. Put 1017 Max in the same bake-off for tax, cross-file repo tasks, or a middle ground between flagship capability and API spend. Keep Hy4 Flash as the starting point for everyday Markdown and light office tasks backed by automatic checks. Run routing evals twice — once with identical tasks, tools, and time or cost caps, and once with each model tuned to its best settings — logging first-pass acceptance, post-retry acceptance, and cost per accepted deliverable. That separates who has the higher ceiling from who delivers more inside a fixed budget.
