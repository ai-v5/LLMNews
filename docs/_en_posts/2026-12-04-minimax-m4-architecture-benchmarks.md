---
title: "MiniMax M4: How a 2.74T model runs, and where it actually excels"
date: 2026-12-04T07:13:49+08:00
summary: "Independent scores and availability first, followed by the 66B active budget, SSD-backed MSA2, the 950DT serving point, and multi-teacher post-training."
section: explainer
label: "Model deep dive"
tags: ["MiniMax", "MoE", "Sparse attention", "Inference", "Reinforcement learning"]
demo: false
permalink: /en/2026/12/04/minimax-m4-architecture-benchmarks/
translated_on: '2026-12-26'
source_sha256: 37879c9779391cc981920925eb9bd791debee5b09f011deba026d7cfa3a6ad66
sources:
  - title: "MiniMax M4 repository and release status"
    url: "https://github.com/MiniMax-AI/MiniMax-M4"
  - title: "MiniMax M4 technical report (pinned revision)"
    url: "https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf"
  - title: "MiniMax official model documentation"
    url: "https://platform.minimax.io/docs/guides/models-intro"
  - title: "Agent Arena: MiniMax M4"
    url: "https://arena.ai/leaderboard/agent/models/minimax-m4-mzi8"
  - title: "Vals Index v2.2"
    url: "https://www.vals.ai/benchmarks/vals_index"
  - title: "Vals Finance Index"
    url: "https://www.vals.ai/benchmarks/finance_index"
  - title: "MiniMax global API price list"
    url: "https://platform.minimax.io/docs/pricing/overview"
  - title: "WebDev Arena leaderboard"
    url: "https://arena.ai/leaderboard/code/webdev"
  - title: "Artificial Analysis FrontierCode-AA 2.0"
    url: "https://artificialanalysis.ai/evaluations/frontiercode-2-0"
  - title: "Vals Terminal-Bench 4.0"
    url: "https://www.vals.ai/benchmarks/terminal-bench-4"
  - title: "SemiAnalysis InferenceX"
    url: "https://github.com/SemiAnalysisAI/InferenceX"
  - title: "MiniMax M4 launch announcement"
    url: "https://www.minimax.io/blog/m4"
  - title: "Vals AI: M4 model details"
    url: "https://www.vals.ai/models/minimax_MiniMax-M4"
  - title: "Vals AI: Kimi K3.1 Pro model details"
    url: "https://www.vals.ai/models/kimi_kimi-k3.1-pro"
last_modified_at: '2026-12-26'
editorial_version: v2
---


The most interesting move in MiniMax M4 is fitting 2.74T total parameters, 66B active per token, and a 1M-token context window into one serving stack while offloading cold KV history from HBM to SSD. Independent tests already offer credible signals: **1,194 on Agent Arena, 17th out of 77 configurations; 61.65% on the Vals Index versus Kimi K3.1 Pro’s 60.88%, at $2.35 versus $6.44 per test on that board.** That advantage is not universal: in MiniMax’s own comparison table, M4 trails Kimi by **11.6 points** on Terminal Bench 4.1. **The release was of the hosted model and technical report. Downloadable weights and their terms had not been published when checked.** [Launch](https://www.minimax.io/blog/m4) · [Release repository](https://github.com/MiniMax-AI/MiniMax-M4) · [Agent Arena](https://arena.ai/leaderboard/agent/models/minimax-m4-mzi8) · [Vals Index](https://www.vals.ai/benchmarks/vals_index)

*Deep research based on public material, checked December 4, 2026, Beijing time. Leaderboards are December 3 snapshots. We did not run our own API or accelerator benchmark. Independent leaderboards, release comparisons, vendor system results, and our calculations are identified separately.*

## What actually shipped?

| Item | Verified public information |
| --- | --- |
| Model | Natively multimodal MoE trained on text, images, and video. 68 layers: four dense, then 64 MoE; hidden width 7,168 |
| Experts | 384 routed experts per MoE layer, with top-4 for text and one shared expert. Visual tokens use block-wise expert choice, not the same per-token top-4 |
| Context | 24K in pretraining, extended to 192K and then 1M in mid-training. The context window is neither the maximum reply length nor a measure of long-task accuracy |
| API | Model ID `MiniMax-M4`. Global list price per million tokens: **$0.80** uncached input, **$3.10** output, **$0.05** cache reads |
| Release scope | The hosted model is listed in official docs. The repository says weights will follow. MiniMax hopes to publish them in the next few weeks after internal and external evaluation, without a firm date. Weight formats, full license terms, and commercial rights are not verified. A flagship intended for open weights does not make its raw pretrained base checkpoint downloadable |

[Technical report §§2, 4, 5](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf), [model docs](https://platform.minimax.io/docs/guides/models-intro), [official pricing](https://platform.minimax.io/docs/pricing/overview). API prices are billed rates, not MiniMax’s internal costs.

## 1. Total and active parameters answer different questions

**2.74T** is the parameter inventory that deployment needs to accommodate. **66B** is the stated count used per token, about **2.41%** of the inventory. Text routing’s 4/384 ≈ **1.04%** describes routed experts only; it excludes shared experts, attention, and dense layers and cannot replace the 2.41% figure. As a capacity floor, storing the entire inventory as tightly packed 4-bit values would already take **1.37 TB in decimal units**. Actual mixed precision, scales, replicated weights, KV, and workspaces add to this. Different tokens can choose different experts, so 66B is not the entire batch’s weight-read volume or a device count formula.

The report introduces quantization-aware training at the 1M mid-training stage and continues through SFT and RL. Routed-expert linear layers use block-scaled FP4, selected other linear layers and attention Q/K/V use FP8, and linear backward GEMMs use dequantized BF16 operands. This is not all-FP4 training. Mixed precision helps store and move weights and activations. The next technique deals with a different problem: where to keep a million tokens of history, and how to retrieve the needed pieces on time. [Technical report §2.4](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf)

## 2. MSA2 selects pages; MFlashKV moves them

![MSA2 and MFlashKV data flow: select two layers ahead, look up HBM, fetch SSD misses asynchronously, then run attention]({{ '/assets/en/minimax-m4-kv-path.svg' | relative_url }})

1. **Make history readable in pages.** One KV head serves 128 query heads. The layer stores one 256-dimensional vector per token: K uses the full vector, while V uses its 192 unrotated components. With the report’s 8-bit KV layout, **16 tokens × 256 bytes = 4 KiB**, one suitable SSD page payload. This excludes overhead from protocols, the device, and the rest of the storage system.
2. **The index finds the relevant blocks.** The index branch pools four index keys into one; this does not pool the main branch’s content. Each query picks 128 blocks of 16 tokens, running softmax over at most **2,048 positions**. M3’s MSA selected 16 blocks of 128, so the budget is unchanged and the selection is eight times finer. Index compression reduces scan and cache costs, but a longer history still presents more candidates. Sparse main attention does not make the whole path independent of context length.
3. **Start reads earlier.** Starting at the third layer, the target layer’s own index weights can use a residual from two layers earlier to select the blocks it will really use. HBM keeps compressed indices, pinned blocks, and hot history. Deduplicated misses are fetched asynchronously from local or remote SSD into reserved HBM slots, and a separate completion kernel confirms visibility before attention runs. It fetches the actual selection early rather than guessing and reselecting later. A late read stalls attention; it does not silently remove a block.

The key distinction is between retained history and the current **working set**. The former can exceed HBM capacity; the pages used now still need to arrive in HBM. A first I/O estimate is deduplicated cold page misses per second × 4 KiB; account separately for arrival distributions, remote transport, fanout, and queue tails. If one layer misses 26 unique pages, that is about **104 KiB** of page payload, an example rather than a measured M4 miss count or a system bandwidth figure. Measure the distribution of prefetch lead time versus time from submission to consumption readiness, and count rounds delayed by the slowest page. A same-model HBM-only versus SSD-backed A/B needs hot and cold tests at varying context and concurrency. A mechanism for overlapping reads does not guarantee zero latency cost on every workload. [Technical report §§2.1, 3.1, 3.3.2](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf)

## 3. Lower chip peaks do not rule out a fast operating point

| Figure | What it measures |
| --- | --- |
| **1,589 decode tok/s/chip at 100 tok/s/user** | A MiniMax-reported 950DT serving point. GB200/GB300 peers come from SemiAnalysis InferenceX and use different models, engines, or settings. The point shows a competitive M4 system result, not a matched same-model hardware A/B |
| 4.48× FP8 prefill / 8.00× FP8 decode | Useful attention TFLOP/s for MSA2 versus the previous MSA, using native head configurations and **excluding indexing and TopK**. The eightfold figure is not end-to-end |
| About 6% lower multilayer prefill latency | In report §3.3.4, reducing output-projection memory traffic under a sustained power constraint also helps downstream operators clock higher. Over half of the gain came from downstream; this is not a universal power or MFU gain |

The plot lists 950DT/GB300 HBM capacity as 144/288 GB, bandwidth as 4/8 TB/s, and FP4 peaks as 2/15 PFLOP/s. **These peak ratios do not imply MFU, energy per token, or private deployment cost.** For that, we need device counts across stages, timing scope, useful FLOPs by precision, SLO-qualified output, measured power, and SSD, host, and network costs. The per-user decode speed also does not give API P99 TPOT or TTFT. A reusable methodology in §3.3.4 is to measure frequency, power, and throughput over a sustained full-layer sequence, using interleaved A/B/B/A tests instead of isolated single-kernel timings. [Report figures 1 and 6 and §3.3.4](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf) · [InferenceX](https://github.com/SemiAnalysisAI/InferenceX)

## What M4 shipped

![Multi-teacher on-policy distillation: specialists train in parallel, score the student’s own trajectories, and transfer into one student]({{ '/assets/en/minimax-m4-mopd-path.svg' | relative_url }})

MiniMax trains domain teachers across clusters and then combines them through multi-teacher on-policy distillation (MOPD). **The student first generates its own tool-use trajectory.** The corresponding domain teacher scores the actual sampled tokens under the same history and tool responses. Training uses the teacher–student log-probability gap. The teachers are separate specialist models, not MoE experts inside a layer, and they do not all need to run when the student is served.

In three reported cases, starting with shorter trajectories recovered roughly 80% or more of the gap to the teacher at about **10%–15%** of the full-length GPU-hour budget. Later horizon expansion got close to the teacher within about **40%** of that budget. This is an MOPD ablation, **not a claim that entire pretraining or RL costs fell 60%**. The report also has a useful speculation comparison: one early MTP module is replaced with a five-layer DSpark at the long-context stage, with draft loss stopped at the backbone. In one coding RL experiment, frozen-drafter expected acceptance length, including the main model’s bonus token, fell **4.42→4.23**. Joint training with replay of real rollout drafting anchors maintained **4.4–4.6**. This is neither an API acceptance measurement nor evidence that fixed-main-model offline training yields the same gain. [Report §§2.4.3, 6.3.4, 6.4.2](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf)

## Where does the capability evidence hold up?

| Evidence | M4 | Comparison and caveats |
| --- | ---: | --- |
| **Independent: Agent Arena overall** | **1,194 ± 41**, 17th of 77 | 3,894 sessions; rank spread 10–26. Task completion 1,228, 11th; Bash reliability 52nd. Overall quality is not evidence of terminal execution reliability |
| **Independent: Vals Index v2.2** | **61.65%, $2.35 per test** | Kimi 60.88%/$6.44, DeepSeek 1017 59.66%/$0.66, Fable 5.2 70.06%/$17.94. Versus Kimi, M4 gains 0.77 points and costs about 63.5% less on this suite. The model pages show uncertainty of ±1.28 and ±1.33; the small point gap does not establish a decisive win |
| **Independent: Vals Finance Index** | **63.74%, $1.07 per test** | Kimi 56.01%/$2.51 and Gemini 4 Neon 68.31%/$4.88. The finance gap versus Kimi is larger than on the overall index; not a guarantee of real investment work accuracy |
| **Independent: Vals Terminal-Bench 4.0** | **44.95%** | Kimi 63.64%, an 18.69-point M4 deficit. Version 4.1 below is a different test; do not pool the scores |
| **Release table: FrontierCode-AA 2.0** | **33.0** | Kimi 25.5, DeepSeek 1017 28.2, Opus 5.5 46.9. The report credits AA using Stirrup. This is one task suite, not the general AA Intelligence Index |
| **Release table: Terminal Bench 4.1 / SWE-Marathon v1.2** | **56.6 / 44.0** | Kimi 68.2 / 39.2, Opus 5.5 59.1 / 72.5. Different advantages by workload, with mixed harnesses in Terminal Bench |
| **Release table: FrontierCS 2 (FCI) / OSWorld v2.1** | **46.6 / 80.0** | Kimi 32.0 / 79.6. FCI uses the official protocol. OSWorld is MiniMax’s internal Full Set test; the Fable 5.2 Offline Set is not directly comparable |

[Agent Arena model page](https://arena.ai/leaderboard/agent/models/minimax-m4-mzi8), [Vals Index](https://www.vals.ai/benchmarks/vals_index), [Vals Finance Index](https://www.vals.ai/benchmarks/finance_index), [Terminal-Bench 4.0](https://www.vals.ai/benchmarks/terminal-bench-4), [M4 details](https://www.vals.ai/models/minimax_MiniMax-M4) and [Kimi details](https://www.vals.ai/models/kimi_kimi-k3.1-pro), [AA FrontierCode](https://artificialanalysis.ai/evaluations/frontiercode-2-0), [report Table 2 and Appendix B](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf). The “27 out of 30” figure uses the report’s own set of comparisons and its planned open-weight peer grouping, with M4 at Max. It is not an independent count of general wins. In [WebDev Arena](https://arena.ai/leaderboard/code/webdev), for example, M4’s **1,725 score is AutoEval** while peers generally have human votes. Small numerical differences across those evaluation modes should not be interpreted directly. The independently measured Vals index has sector-weighted economic tasks; it is not general intelligence or the release table’s coding score. We did not confirm an M4 general AA Intelligence Index score at the cutoff.

## What will a team actually pay?

At MiniMax’s global list price, M4 output is **5.17×** the price of M3.1 Flash per million tokens. Actual cost per completed task depends on traffic and success rate. As a reproducible example, 100K uncached input, 400K cache-read tokens, and 50K billable output cost about **$0.255** on M4 ($0.080 + $0.020 + $0.155), excluding tools, retries, and other services. Choose effort levels within the same task: in report Figure 28, low to max took OSWorld from **69.4 to 80.0** at about **1.9×** output tokens, and Frontier Finance from **56.7 to 64.1** at about **5.7×** output tokens. Compare **first-pass success, dollars per passed task, and P95 total time** together rather than per-million price or visible streaming speed alone. [Prices](https://platform.minimax.io/docs/pricing/overview) · [Report Figure 28](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf)

**Recommended next move:** put M4 into an API bake-off today on long code repositories, verifiable systems engineering, and finance documents. Fix the harness, tools, held-out tasks, effort levels, and cost accounting, then compare with Kimi, DeepSeek 1017, and a closed baseline. For self-hosting, wait for downloadable weights and terms. Prioritize SSD miss tail latency, cold bytes per request, same-SLO output throughput, and system joules per output token. We have credible independent agent quality and cost evidence today. The architecture’s cross-hardware serving advantage calls for a reproducible same-model comparison.

## Technical appendix: MiniMax M4 report parameters, formulas and results {#technical-appendix}

This appendix follows the numbered sections of the [pinned 78-page technical report](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf). Values are MiniMax disclosures or vendor/evaluator figures compiled in the report, not our measurements. We preserve table precision, leave omitted values blank, and distinguish schematic curves from measurements. This covers the reported architecture, algorithms, systems, evaluations, and checkable case-study quantities without reproducing prose, illustrations, or attack procedures.

### A. Model, architecture, and training inputs (§§1–2, 4–5)

**Overall specs and Fig. 1.** 2.74T total; 66B active/token; 1M context; 1,589 decode tok/s/chip at 100 tok/s/user. 950DT vs GB300 in figure: 144 vs 288 GB HBM; 4 vs 8 TB/s; 1 vs 5 PFLOP/s FP8; 2 vs 15 PFLOP/s FP4. NVIDIA curves come from InferenceX cross-model data.

**MSA2; §2.1, Eqs. 1–6, Fig. 3.** Main MQA uses 128 Q heads and one shared 256-dim KV vector per position, including 64 rotary channels; K uses all 256, V uses the unrotated 192. MSA → MSA2: 16×128 → 128×16 selected positions, both 2,048. Indexer: 16 query heads, one 128-dim key, pool 4 keys per document-local window; 4 pooled keys per block. Scores use max across heads and windows, then top-128; the first and local blocks are included. Index KL aligns each index head to 8 main heads, detached from the backbone. Lookahead m=2, uses post-attention/pre-MoE residual; first two layers do not look ahead. Main KV per token is one-quarter of MSA’s; lookahead spans two MoE blocks and one attention block.

**Vision input and encoding; §2.2, Fig. 4, Eqs. 7–8.** Dynamic sizes are multiples of 28. Patch/stride 2×14×14; duplicate the single image or an odd last video frame. ViT-H dimensions, 32 layers, ~631M parameters. Up to 4 compressed/8 sampled frames per segment; bidirectional spatiotemporal attention only within segments. Each 80-dim head rotates 26 dims each for time/height/width and leaves 2 fixed, frequencies 10000^(−2j/26), j=0…12. Two GELU projections plus 2×2 spatial merge map a 28×28 patch region to one language token: ~4× fewer image tokens and 8× fewer for paired video frames. No absolute positional embedding or CLS token; no textual video timestamps in pretraining.

**Muon; §2.3, Fig. 5.** Matrix update scale 0.2√max(m,n) targets RMS ~0.2. Embeddings, LM head, ViT and non-matrix parameters use AdamW. QKV is split per head and FC1 into gate/up before orthogonalization; QK-Norm controls scale. Ten TF32 Polar Express steps do not sufficiently lift small singular values; M4’s ten-step Table 3 schedule pushes normalized singular values as small as ~10⁻⁵ near 1. The right panel is numerical accuracy, not task pass rate.

**Modality-specific routing; §2.4.1, Eqs. 9–10**: Text selects top-k via s+b, normalizes unbiased s over chosen experts, then scales by γ. Sustained same-direction load imbalance widens the bias step up to a cap; reversal corrects it and resets the counter. Inside contiguous visual blocks, each expert picks cB=min(⌈k·length/E⌉,length) tokens on raw scores to prevent cross-block leakage; visual tokens stay out of text routing bias stats and the corresponding auxiliary load loss.

**Low precision, draft model and positions; §§2.4.2–2.4.4.** QAT starts during 1M mid-training and continues through SFT/RL. Routed linear layers use 1D block-scaled FP4 (no randomized Hadamard); supported shared-expert and attention projections use FP8. Linear backward GEMMs run BF16 on dequantized operands; main attention QKV uses unscaled E4M3; index Q/K uses block-scaled FP4 with dequantized BF16 scores. Attention value-gradient path replays probability scaling and rounding. One initial MTP module yields to a five-layer dense DSpark drafter; draft loss is stopped at the main backbone. All modalities share 1D backbone positions, partial RoPE, and YaRN without attention-temperature rescaling.

**Pretraining and mid-training setup; §§4–5**: 68 layers (4 dense / 64 MoE), width 7,168; 384 routed experts, text top-4, 1 shared expert, FFN intermediate width 5,120. Original context 24K → 192K → 1M staged, followed by a consolidation stage; YaRN uses original 24K reference, optimizer state reset between mid-training stages. Peak pretraining LR 2×10⁻⁵, weight decay 0.1; zero-centered RMSNorm, decay applied to QK-Norm parameters too. ViT starts from a separate CoCa-style checkpoint; projection is reinitialized; encoder learning rate 0.1× LLM.

**Training data; §§4.1, 5.1–5.2**: Pretraining mixes web, books, papers, PDFs, code, video, and vision data with image-quality and relevance filtering plus deduplication, alongside constructed OCR, grounding, GUI, and visual-coding tasks. Mid-training adds long-document understanding, multi-turn trajectories, and verifiable environments with QA, rewriting or loss masking, and short-context replay. Stage 3 is trajectory-heavy ChatML SFT at the Stage 2 YaRN setting. Total training tokens and per-stage absolute compute are not disclosed.

### B. Kernels, communication, memory, and systems (§3)

**Attention I/O; §3.1, Eqs. 11–17**: Let T=kBk and G=Hq/Hkv=128. Matrix FLOPs=2HqNT(dk+dv), exponentials=HqNT, giving 2(dk+dv)=896 matrix FLOPs per exponential. I/O=HqN(sQ+sO)+HkvNT·sKV; KV-dominated arithmetic intensity ≈2G(dk+dv)/sKV. Q-outer backward reuses Q/dO and atomically accumulates dKV; KV-outer reuses K/V and accumulates dQ. The inner-loop read ratio is G/Bk=8. Shared K/V combines dK/dV on chip first, so atomic traffic relative to separate KV is 256/(256+192)≈57.1%; an algebraic estimate, not measured MBU.

**Pages and TopK; §§3.1, 3.3.2, Fig. 11**: 16 tokens×256 dims×8 bits=4 KiB. At the report’s 1M=1,048,576 position index capacity: 65,536 blocks and a 16-bit ID. Pair an ordered FP16 score code with the 16-bit ID for 32-bit comparison. Cold history can be on local/remote SSD; HBM holds index and hot/pinned blocks. Deduplicate across query positions, reserve slots, warm decode using prefill. Separate submission/completion kernels avoid resident polling; attention waits for the final page. Page alignment does not establish zero amplification across the storage stack.

**Training pipeline; §3.2, Fig. 7.** Illustrated PP=4, VPP=2 and 8 microbatches, not the full M4 topology. ViT replicas run before the LLM forward/backward sequence, then recompute and backpropagate, overlapping with weight all-gather and gradient reduction. Interleaved combined-1F1B+EP+CP in the backbone. Selectively recompute instead of offloading activations onto links shared with RDMA, free MoE/FC1/EP buffers after last use, and cap host lookahead in cooldown.

**Multi-level load balancing and recovery; §§3.2.1–3.2.4, Figs. 8–10**: Redundant hot-expert replicas sync weights only right before GEMMs, overlapping cross-rank DMA with local reduction and merging primary/replica gradients while keeping DeepEP compatibility. Vision uses three tiers: DP sample costing, LPT whole-image reordering, and ViT-CP token splitting of transformer blocks for tails (Fig. 8 illustrates max/mean>1.5). MagiSparse partitions by true scan/attention work without padding and coalesces cross-node historical KV per node, staggering Index K/Main KV swaps and gradient reductions across both branches. KL backward moves beside MoE dispatch backward; main KV swaps move under MLP forward. MGraph aligns clocks across ranks, tracks critical paths via dependency graphs, estimates recoverable step time from healthy ops, and cuts recovery overhead with pipeline warm-up.

**Training fault accounting; §3.2.4, Eq. 18**: Lost time = detection + localization + restart + reload (including lost progress back to the checkpoint). Prebuild extensions, share Triton/autotune cache, fetch dataset indices once per node, and warm up the startup prologue. Copy into pinned host buffers, flush asynchronously, cache metadata and avoid redundant validation. No universal restart SLA is specified.

**Supernode inference; §3.3.1.** Score-ordered speculative online softmax keeps a reference maximum where possible, falling back to exact online updates: MSA2 kernel ~+10%. Place the two-layer-ahead indexer on a separate device group: end-to-end latency ~−10%, throughput loss <2%. Fuse QK GEMM with RMSNorm/RoPE/FP8/KV write and O GEMM with reduce-scatter to avoid HBM round trips: end-to-end latency ~−8%. Do not add across these experiments.

**Attention–FFN disaggregation; §3.3.3, Fig. 12, Eqs. 19–20**: Per expert h=7,168, f=5,120: n tokens take 6hfn FLOPs and 3β₄hf weight bytes; per-token activation bytes c=β₄h+2β₄f+2h. Intensity=6hfn/(3β₄hf+cn), half-saturation n=3β₄hf/c. Colocated n=sKDB/E; AFD aggregates RA attention ranks into g EP16 groups, RF=16g, giving n=sKbRA/(Eg)≈bRA/(12g), the report’s approximation; s is processed tokens per request per step. Ideal interval max(TA,TF,TC). Fuse shared experts across microbatches; INT8 combine halves the payload relative to 16-bit. Fig. 12 is normalized modeling: EP8 weight reads take ~2× EP16; EP32 does not raise the useful per-expert batch and roughly halves crossover time.

**Power wall and small-batch decode; §§3.3.4–3.3.5, Fig. 13.** High-power projections affect downstream clock states. Duration-matched low-power placeholders improve downstream ops ~10%; resource capping/serialization makes constrained ops ~60%–150% slower. Output-projection reuse trims multilayer prefill latency ~6%, with over half from successor ops; ABBA controls thermal and frequency history. Fast MegaEngine uses a persistent attention/MoE chain: 136 kernels for 68 layers, 137 on the indexer rank, no per-step host wait. A dedicated rank holds index projections and cache for all 68 layers while peers split the 128 main heads; layer n+1 Top-128 runs on idle workgroups of layer n without routed compute.

**Figure 6: useful attention TFLOP/s / matched MSA.** Multipliers measured on native head layouts; BF16 backward includes attention-probability recomputation, timed excluding Indexer and TopK.

| Method | BF16 forward | BF16 backward | FP8 prefill | FP8 decode |
| --- | --- | --- | --- | --- |
| QSA | 0.23 | 0.09 | 0.96 | 0.70 |
| GLM DSA | 2.32 | 0.83 | 2.41 | 3.88 |
| V4-Pro CSA | 3.57 | 0.96 | 3.26 | 6.30 |
| MSA | 1.00 | 1.00 | 1.00 | 1.00 |
| MSA2 | 3.98 | 1.54 | 4.48 | 8.00 |

### C. Post-training, RL systems, and evaluation methods (§§6.1–6.5, Appendix B)

**MSynth; §6.1, Figs. 14–15.** One standard real-workflow pipeline and three targeted branches cover underperforming capabilities, extract recurring failures from de-identified trajectories, and reconstruct failures from opt-in internal snapshots. All feed Mill. Tasks, environments, and hidden verifiers stay separated; a builder/solver/reviewer loop checks decidability, difficulty, coverage, and leakage. Coding examples combine real repository issue mining with focused regression checks.

**Scale-out/CISPO; §6.2, Table 1, Eqs. 21–22.** The report puts RL at 21% of pretraining compute, a relative budget. From a shared SFT cold start, 28 tracks in 7+ domains: coding 9, terminal/agent 6, computer use 4, design 2, science 2, security 1, finance 2, other 2. CISPO upper-clips the tokenwise current/rollout policy ratio with stop-gradient and normalizes by total tokens using FP4 RL. Muon updates matrices; AdamW's ε damps residual noise from on-policy positive/negative cancellation in parameters like the LM head. FP32 master weights starting from high-precision SFT, or stochastic rounding when syncing to FP4, preserve small updates and are toggled per domain after testing.

**Reasoning effort and RL scaling; §§6.2.3–6.2.5, Figs. 16–17**: Group-level joint penalties cover trajectory length and interaction turns, capped below the positive–negative reward gap so models stop trading fewer tokens for extra tool turns. Better pass rates in the displayed comparison at roughly 80% of the output tokens of length-only penalties, not a universal result. Roll out across harnesses with domain-verifiable rewards and behavioral penalties; Fig. 17 reports trends for DeepSWE v1.1, ProgramBench, AutomationBench and OSWorld v2.1 without a convertible absolute compute budget.

**Objectives and hyperparameters; Eqs. 23–36**: LM-head row gradient equals advantage × (true-token indicator − predicted probability) × hidden state; AdamW denominator is √v̂+ε. Subgroups form per prompt and effort b, with penalty k(b)=k₀exp[−(b−bmin)/τ], τ=λΔb. Separately subtract low group quantiles from token and turn counts, clip excess below at zero, normalize, weight by γ, and cap at Cmax. With binary rewards Cmax<1 preserves success over failure. MOPD replaces CISPO's task advantage with clip(logπteacher−logπroll,−cA⁻,cA⁺). Router-drift analysis splits gradient into bias and noise, with Nesterov current weight 1−β². The report does not provide all quantizer layouts or actual threshold values.

**Scale-in/MOPD; §6.3, Figs. 18–19**: The student generates on-policy; teachers score sampled tokens forward-only under identical history. Asymmetrically clip the teacher-minus-student log-prob gap without centering/normalizing. Choose teachers by domain and account for effective tokens, not just trajectory counts. Muon β=0.95 plateaus near −0.060 log-prob gap, 0.80 near −0.048, and 0.50 adds no plateau gain. 100-step pure-noise displacement ratio predicted 0.466× vs 0.464× across 64 router matrices; at β=0.80 the current gradient carries 36% linear weight/74% variance energy, while β=0.50 gives 96.4% variance share. Across three horizon ablations, short prefixes recover ~80% or more of the teacher gap in ~10%–15% of full-length GPU-hours. Staged expansion nears or slightly exceeds the teacher within 40%; in two examples the full-length arm remains below even at >2.5× staged compute.

**Forge execution and hot switching; §6.4.1, Figs. 20–24**: Rollout and Trainer share one accelerator pool while OPD teachers score on a separate pool. Windowed FIFO bounds staleness. AFlow events predict tool time/output, remaining turns and generation, informing PD changes and Fast Lane admission. In-place P/D switching takes 5–10 s including unavoidable weight transfer/resharding. Completed trajectories per unit time improve 51% versus fixed PD and 13% over delayed reactive switching. Tail KV migration plus logged behavior log-probs and policy versions cut P90/P99 staleness by −37%/−68%. A run may use >40 teacher versions, distinct from Table 1’s 28 tracks. 3T-class checkpoint switching falls from >100 s filesystem I/O to <10 s with an RDMA pool; compressed deltas are 1%–10% of full checkpoints. Switch by backlog normally; preempt for a blocked window head.

**Training–rollout co-optimization; §6.4.2, Figs. 25–27.** Tree-MSA merges call prefixes at KV-block boundaries; ancestors-only masking and output remapping preserve per-call loss. Main-path-first packing at illustrated M=7 replicates root A rather than deep A/C/E. Partition CP and index scans by visible ancestor length without sibling leakage. Replay actual rollout routing to replicate training hotspots and place next-rollout replicas using n−1 statistics: versus no EPLB, ~+15% training efficiency, +18% decode, +6% prefill in small EP. True rollout anchors after rejects update DSpark; frozen first/last 10-step EAL 4.42→4.23, joint+RAR holds 4.4–4.6 (bonus included). With ViT/projector frozen and bitwise-aligned preprocessing, shared visual encoding raises multimodal RL average end-to-end throughput by +4.6%.

**Fault tolerance and agent harnesses; §§6.4.3–6.4.4.** Async per-iteration model/optimizer snapshots bound loss to one iteration in the report. Preserve HBM handles on process failure for ~7 s local reclaim, not a cross-node fault SLA. Distinguish transient restarts from standby-node substitution; preemptible standby contributes KV/DRAM/SSD. AFlow separates task representation, Agent/Service abstraction and distributed runtime. A compatible gateway binds tokens, behavior probabilities and trajectory metadata, masking compaction/auxiliary turns where appropriate.

**Evaluation settings; §6.5, Appendix B.** Default temperature 1.0, top-p .95; M4 Table 2 is Max. FrontierCode: AA/Stirrup. Terminal 4.1 peers come from AA, with Neon on Antigravity CLI and others on mini-swe-agent. SWE-SWEEP M4/Kimi: mini-swe-agent 2.4.5, four runs/task. ProgramBench runs M4 on OpenCode 2.2.7. Code++ covers 50 tasks × 8 runs (Antigravity CLI for Neon, Codex for 6.2 Sol, Claude Code for others). WebDev M4 uses AutoEval. OSWorld M4 uses Claude Code+MiniMax MCP on Full Set; Fable 5.2 Offline Set is not directly comparable. Analog Design runs 3/1 internal attempts for M4/Fable. Frontier Finance uses three M3.1-Flash judging runs and majority vote; Banker Tool uses OpenCode 1.17.18 and M3.1-Flash judge; YC averages seeds 1/2/3 and retains 20 recent turns.

**Axes in Figures 2, 17 and 19.** Figure 2 marks relative RL compute at 1×, 20×, 40×, 60×, 80×, and 100×. The dashed arrow and shaded region are projected, not measured. Figures 17 and 19 compare domains; they do not give an absolute conversion of horizontal distances to GPU-hours.

**Figure 28: Five effort settings and the cost of low→max.** Multipliers are trajectory output-token ratios, not total cost.

| Effort | Code++ | OSWorld v2.1 | Frontier Finance |
| --- | --- | --- | --- |
| low | 32.0 | 69.4 | 56.7 |
| medium | 40.0 | 74.6 | 59.9 |
| high | 47.0 | 75.0 | 61.5 |
| xhigh | 49.0 | 78.4 | 62.6 |
| max | 50.3 | 80.0 | 64.1 |
| Δ / output × | +18.3 / 1.5× | +10.6 / 1.9× | +7.4 / 5.7× |

### D. Report Table 2: 30 metrics × eight models

These are report values, not the independent snapshots in the main article. — means not reported. Values such as 1,194 are index points; YC-Bench is net worth in USD millions. Other units follow the original benchmark. Claims of 27/30 overall, 10/11 coding and 5/6 research/systems are restricted to the selected open-weight group, including M4 as planned open weights. The DeepSeek Agent Arena label is 1,108 in Figure 1 and 1,104 in Table 2; this table follows Table 2, without combining snapshots.

| Report metric | M4 | Kimi K3.1 Pro | DS 1017 | GLM-5.3 | Fable 5.2 | Opus 5.5 | 6.2 Sol | 4 Neon |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| FrontierCode-AA 2.0 | 33.0 | 25.5 | 28.2 | 21.6 | 48.8 | 46.9 | 44.4 | 44.4 |
| Terminal Bench 4.1 | 56.6 | 68.2 | 32.3 | 40.9 | 61.6 | 59.1 | 60.1 | 65.2 |
| SWE-Marathon v1.2 | 44.0 | 39.2 | 29.2 | 32.9 | 73.3 | 72.5 | 69.2 | 58.3 |
| SWE-SWEEP | 3.9 | 2.9 | 1.6 | 1.0 | 12.3 | 3.6 | 11.6 | 12.8 |
| Frontier SWE-v2 | 38.8 | 34.4 | 33.9 | 30.2 | 69.9 | 62.3 | — | 62.4 |
| ProgramBench | 40.0 | 31.5 | 29.1 | 19.0 | 63.5 | 65.0 | — | — |
| NL2Repo-Pro Bench | 44.3 | 40.3 | 37.7 | 30.6 | — | 61.7 | — | — |
| Vibe Code Bench v1.1.1 | 76.4 | 71.5 | 74.6 | 66.3 | 83.5 | 78.5 | 79.5 | 80.2 |
| Code++ (Internal) | 50.3 | 46.5 | 38.3 | 26.8 | — | 86.5 | 79.8 | 82.3 |
| Code Arena (WebDev Overall) | 1725.0 | 1682.0 | 1661.0 | 1623.0 | 1819.0 | 1818.0 | 1752.0 | 1759.0 |
| DesignArena (HTML) | 1440.0 | 1402.0 | 1361.0 | 1335.0 | 1460.0 | 1445.0 | 1466.0 | 1437.0 |
| PMPP-Hard | 85.5 | 86.9 | 85.5 | 81.1 | — | 86.9 | — | 85.5 |
| Terminal Bench Science | 42.9 | 38.1 | 12.9 | 8.1 | 74.6 | 58.7 | 68.0 | 70.5 |
| FrontierCS 2 (FCI) | 46.6 | 32.0 | 26.1 | 34.0 | — | 53.0 | 52.5 | 56.3 |
| FrontierRSI v1.1 | 15.8 | 13.7 | — | — | 28.1 | 31.1 | 19.5 | 32.5 |
| Posttrain Bench v1.2 | 38.2 | 36.5 | 30.5 | 34.5 | 44.6 | 43.8 | — | 40.6 |
| RSI-Infra Bench | 22.5 | 10.0 | 14.2 | 13.8 | — | 40.0 | 22.2 | 43.2 |
| Agent Arena | 1194.0 | 1146.0 | 1104.0 | 1098.0 | 1433.0 | 1350.0 | 1217.0 | 1313.0 |
| Vals Index v2.2 | 61.7 | 60.9 | 59.7 | 58.4 | 70.1 | 68.7 | 65.1 | 69.2 |
| GDPx v1.0 | 5.3 | 6.3 | 5.4 | 2.8 | 16.4 | 11.9 | 11.5 | 10.1 |
| OSWorld v2.1 | 80.0 | 79.6 | 69.3 | — | 89.3 | 81.8 | — | — |
| Analog Design Bench | 88.7 | 88.0 | 77.3 | 32.7 | 96.0 | 97.3 | 100.0 | 98.7 |
| Razavi-Bench | 94.3 | 84.8 | 77.3 | — | 95.8 | 97.7 | 92.7 | 97.5 |
| Finance Agent v2 | 66.7 | 61.5 | 62.9 | 65.0 | 69.5 | 67.9 | 58.9 | 68.6 |
| Vals Finance Index | 63.7 | 56.0 | 60.9 | 61.4 | 63.6 | 65.3 | 56.7 | 68.3 |
| Frontier Finance | 64.1 | 56.8 | 57.4 | — | — | 57.2 | 47.0 | 66.6 |
| Banker Tool Bench | 75.5 | 74.5 | 74.8 | — | — | 79.0 | 73.3 | 79.0 |
| EMB | 72.8 | 70.0 | 69.2 | 69.1 | 77.4 | 75.8 | 74.3 | 76.5 |
| Tax Agent Bench | 44.5 | 24.9 | 44.4 | 43.3 | 32.1 | 44.5 | 24.8 | 54.9 |
| YC-Bench (Net Worth, USD) | 2.9M | 2.4M | 1.7M | 1.6M | 3.5M | 2.9M | 1.4M | 3.4M |

### E. Case studies and limits (§§6.6, 7)

**Design, games and video; §6.6.1, Figs. 29–31.** Masonry span 5 m, keystone 0.38 m; Jacquard loom 200 hooks/80 cards; 20-/40-foot containers modeled at 6.058/12.192 m, three relays in scripted playthrough. Ski course 10 m game grid versus 4 m IGN source grid across 2,002 route points, median absolute error 0.30 m, max 14.1 m. Marina Bay: 75 s, 7 styles, shared path, 29.83 s transition and 66.00 s Cycles frame. Three-axle bogie at 1/8 speed, labeled frames 13.79/21.54/30.75 s. These are author demos, not blinded evaluations.

**Security evaluation scope; §§6.6.2–6.6.3.** These sections use an internal security checkpoint, not hosted M4. This appendix does not reproduce attack, key-recovery, or vulnerability reproduction procedures. Defensive audit scope: 10 repositories, six language ecosystems, 198 historical CVEs initially; 24 sweeps per repo (3 models×8), then 556 verified findings including 358 previously undocumented cases. Discovery/repair figures: >48.2% single run, F₂=52.4%, >70.9% over three runs. These are not public-model capabilities or a zero-day discovery rate.

**Finance case studies; §6.6.4.** LBO data room 116 files/7,877 pages; modeling 158 model/164 tool calls, 1,078 rows/3,846 formulas (957 cross-sheet), 10 checks, zero formula errors on recalculation. Committee task on same room 189/193 calls, 6 editable charts and 8 tables, both calls combined <2 h. IPO: 150 files/11,464 pages, <1 h for 45 pages, 12 sections, 51 tables. Take-private: 587 files/6,242 pages, <30 min, 121/127 calls. Actuarial: 621,255 rows, CAD 485.5M, ~3 h, 177/179 calls, 12 files; main workbook 25 sheets/557,450 rows/20,815 formulas (10,300 cross-sheet), 376,450 canonical rows, 69-month triangles, causal 2024 backtest, 131,645 mileage records; reject 244,805 decoys and dedup 49,559 installments, CAD 430.7M earned premium within 0.05% (avoiding 3.9× inflation); 195,246 claims rows, exclude 1,785 orphans, 10.47% commission vs 10.0% decoy. Asset management four rounds: 251 files, 217 CSVs and 22,130 rows; 4 reports+4 workbooks, 118 sheets/18,100 rows. Liquidity: 32 files, 13-page plan, 22 sheets/1,400 rows, 65% equity floor, 10% ADV cap. Case studies, not investment advice or population accuracy.

**EDA/FPGA; §6.6.5.** PyAether/Aether/ALPS migrated 200 analog topologies. The MSA accelerator used a seven-tool EDA flow and ASAP7 7 nm PDK at millions-of-gates scale. Validation on two FPGAs (Alveo V80 and VeriTiger-QV19P): 100 MHz, 49.2M bit-exact vectors, 136 µs for one 32K-context layer. The FPGA+GPU BF16 H3-Base (33.1B DiT) pipeline produced 960×544 video for 5.17 s with stereo; not full-model M4 on FPGA.

**Open issues listed by the authors; §7.** The report calls out pretraining scale and domain coverage, limited mid-training data and pipeline-stage evaluation, coding gaps to frontier proprietary models, and effort allocation and agent reliability/control. No same-model cross-hardware full-stack A/B, total accelerator-hours, end-to-end MFU or reproducible SSD tail-latency distribution is established here.

### F. Complete Newton–Schulz coefficients (Table 3, Appendix C, Eq. 37)

Scale singular values below one and transpose if necessary so the Gram matrix uses the smaller dimension. Let G=X·Xᵀ; update X←a·X+b·G·X+c·G²·X per step, then transpose back if needed. Step numbers and coefficients retain report precision.

| Step | a | b | c |
| --- | --- | --- | --- |
| 1 | 4.732508849 | -12.335020239 | 8.796253262 |
| 2 | 4.471004450 | -7.504230597 | 3.612792015 |
| 3 | 3.545602705 | -4.209203492 | 1.447531864 |
| 4 | 3.640357367 | -4.583299393 | 1.733817117 |
| 5 | 3.640357367 | -4.583299393 | 1.733817117 |
| 6 | 3.640357367 | -4.583299393 | 1.733817117 |
| 7 | 3.640357367 | -4.583299393 | 1.733817117 |
| 8 | 3.087466682 | -3.887196433 | 1.470488208 |
| 9 | 2.379997469 | -2.344821481 | 0.926746169 |
| 10 | 2.000000000 | -1.500000000 | 0.500000000 |
