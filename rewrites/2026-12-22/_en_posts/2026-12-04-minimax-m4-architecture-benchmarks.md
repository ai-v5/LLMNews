---
title: "MiniMax M4: How the 2.74T architecture runs, and where it wins"
date: 2026-12-04T07:13:49+08:00
summary: "Independent benchmarks and release status, plus an engineering breakdown of 66B active parameters, SSD-paged sparse attention, the 950DT serving point, and multi-teacher post-training."
section: explainer
label: "Model deep dive"
tags: ["MiniMax", "MoE", "Sparse attention", "Inference", "Reinforcement learning"]
demo: false
permalink: /en/2026/12/04/minimax-m4-architecture-benchmarks/
translated_on: "2026-12-22"
source_sha256: "4366cb1b855d5e5f343ac3b486fe9308d815126d2fb2ad38ef056cf04ef64c93"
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
last_modified_at: "2026-12-22"
---

The most interesting move in MiniMax M4 is fitting 2.74T total parameters, 66B active per token, and a 1M-token context window into one serving stack while offloading cold KV history from HBM to SSD. Independent leaderboard snapshots from December 3 already deliver a clear signal: **1,194 on Agent Arena, 17th of 77 configurations; 61.65% on the Vals Index, slightly ahead of Kimi K3.1 Pro's 60.88%, at $2.35 versus $6.44 per test on the same board.** Terminal execution remains a weak spot: in MiniMax's own summary table, M4 trails Kimi by 11.6 points on Terminal Bench 4.1. On release scope, the December 3 drop covered the hosted API and the technical report; when checked on December 4, downloadable weights and their license terms were still unpublished. [Launch](https://www.minimax.io/blog/m4) · [Report and weight status](https://github.com/MiniMax-AI/MiniMax-M4) · [Agent Arena](https://arena.ai/leaderboard/agent/models/minimax-m4-mzi8) · [Vals Index](https://www.vals.ai/benchmarks/vals_index)

## What M4 shipped

| Item | Public specifications |
| --- | --- |
| Model | Natively multimodal MoE trained on text, images, and video; 68 layers (first 4 dense, last 64 MoE), hidden width 7,168 |
| Experts | 384 routed experts per MoE layer, top-4 for text, plus 1 shared expert; visual tokens use block-wise expert choice, a different routing rule than text top-4 |
| Context | 24K in pretraining, extended to 192K and then 1M in mid-training; 1M is the input context window cap (distinct from max output length and long-task score) |
| API | Model ID `MiniMax-M4`. Global pay-as-you-go list price per million tokens: **$0.80** uncached input, **$3.10** output, **$0.05** cache read |
| Release scope | Hosted model is live in official docs; the repository lists weights as pending, with MiniMax aiming to release them in the next few weeks after internal and external evaluation and giving no firm date. Weight format, full license text, and commercial rights remain pending release; this launch is a flagship series planned for open weights |

Data from [pinned technical report §§2, 4, 5](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf), [model docs](https://platform.minimax.io/docs/guides/models-intro), and [official pricing](https://platform.minimax.io/docs/pricing/overview) (list prices are billed API rates).

## 2.74T total and 66B active are two separate budgets

**2.74T** is the parameter inventory deployment has to hold in memory; **66B** is the parameter count active per token, **2.41%** of the total. The widely quoted 4/384 ≈ **1.04%** text-routing figure covers routed experts alone and drops the shared expert, attention, and the 4 dense layers from its denominator. Use 2.41% for the per-token active ratio.

Start with a quick VRAM floor: even if every parameter were tightly packed at 4 bits, bare weights alone consume **1.37 TB (decimal)**. Real deployments stack mixed-precision layers, scaling metadata, replicated weights, KV cache, and runtime workspaces on top. Once batch size grows, different tokens hit different experts, so weight reads per step climb well past 66B; size your GPU fleet from resident memory and the union of active experts.

On quantization, MiniMax introduces QAT at 1M mid-training and keeps it through SFT and RL: routed-expert linear layers run block-scaled FP4, selected other linear layers and attention Q/K/V run FP8, and linear backward GEMMs use dequantized BF16 operands. It is mixed-precision QAT, with FP4 focused on routed experts and the indexer below. Once weights and activations are trimmed, the real systems problem boils down to one question: **where does 1M tokens of history live, and how do you fetch it on time?** [Technical report §2.4](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf)

## MSA2 selects pages; MFlashKV moves them

![MSA2 and MFlashKV data flow: select pages two layers ahead, look up HBM, asynchronously backfill from SSD, then enter the target layer]({{ '/assets/en/minimax-m4-kv-path.svg' | relative_url }})

1. **Slice history into SSD-aligned pages.** 128 query heads share 1 KV head, storing one 256-dim vector per token per layer: K uses all 256 dims, while V uses its 192 unrotated dims. Under the report's 8-bit KV layout, **16 tokens × 256 B = 4 KiB**, matching one SSD page payload cleanly (protocol headers, internal device overhead, and system-layer traffic sit outside that net figure).
2. **The index hunts pages; main attention stays full resolution.** The index branch pools 4 index keys into 1, trimming index scan and index cache cost while keeping main-branch KV at native granularity. Each query picks 128 blocks of 16 tokens, running softmax over at most **2,048 positions**. Compared with M3's MSA (16 blocks of 128 tokens), the budget holds constant while selection granularity sharpens 8×. As context grows, the candidate block count grows with it, so index scan cost still scales with history length.
3. **Move the read decision two layers ahead.** Starting at layer 3, the target layer's own indexer reads the residual from two layers earlier and computes the exact block IDs the target layer needs. HBM keeps compressed indices, pinned blocks, and hot history. Deduplicated misses are fetched asynchronously from local or remote SSD into reserved HBM slots, and a separate completion kernel confirms visibility before attention runs. This prefetches the target layer's actual selected pages; if an I/O arrives late, attention stalls and waits rather than dropping blocks.

What this buys is a wider gap between retained history and the live **working set**: cold history can outgrow HBM as long as the pages needed for the current step land in HBM on time. To budget I/O, start with deduplicated cold page misses per second × 4 KiB for net payload, then layer on request distribution, remote transport, fanout, and queue tails. Say one layer misses 26 unique blocks — that is roughly **104 KiB** of net page payload, while total box bandwidth depends on your real miss distribution. To verify whether SSD offload actually hides behind compute, I would track two distributions — **prefetch lead time** versus **submit-to-ready latency**, plus how many steps stall on the slowest page — alongside a same-model HBM-only versus SSD-backed A/B across hot/cold states, context lengths, and concurrency. [Report §§2.1, 3.1, 3.3.2](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf)

## How to read the 950DT serving point

| Figure | What it measured |
| --- | --- |
| **1,589 decode tok/s/chip @ 100 tok/s/user** | A single serving point MiniMax reports on 950DT. GB200/GB300 peers in the same plot come from SemiAnalysis InferenceX running different models, engines, and configs, showing each stack's achieved operating level |
| 4.48× FP8 prefill / 8.00× FP8 decode | Useful attention TFLOP/s of MSA2 versus the prior MSA (each using native head layouts), timed on the attention kernel alone, excluding indexing and TopK |
| ~6% lower multilayer prefill latency | In report §3.3.4 under sustained power caps, optimizing output-projection data movement raised downstream operator clocks, delivering over half the latency win from subsequent ops |

The figure lists paper specs as 950DT versus GB300: HBM capacity 144 GB / 288 GB, bandwidth 4 TB/s / 8 TB/s, FP4 peak 2 PFLOP/s / 15 PFLOP/s. Peak ratios alone are far too coarse to deduce real MFU, energy per chip, or build-versus-rent cost. You need device counts and total wall clock per stage, effective FLOPs across mixed precision, SLO-qualified throughput, measured power, and SSD, host, and network overhead. Likewise, per-user output rate describes the average decode pace at that operating point; API P99 TPOT and TTFT have to be measured directly. One method in §3.3.4 is worth stealing: record clocks, power, and throughput together at thermal steady state, and run interleaved ABBA tests across a full layer sequence instead of trusting a single isolated kernel run. [Report Figs. 1 and 6, §3.3.4](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf) · [InferenceX](https://github.com/SemiAnalysisAI/InferenceX)

## Multi-teacher on-policy distillation: train in separate pools, ship one model

![Multi-teacher on-policy distillation: specialists train in parallel per domain, score the student's own trajectories, and update one unified student]({{ '/assets/en/minimax-m4-mopd-path.svg' | relative_url }})

MiniMax trains domain teachers in parallel across separate clusters, then consolidates them with multi-teacher on-policy distillation (MOPD). **The student runs its own tool-use trajectories first.** The matching domain teacher scores the exact tokens the student emitted under identical history and tool outputs, driving updates from the teacher–student log-probability gap. These domain teachers are standalone models (distinct from routed experts inside an MoE layer) used only offline during distillation; production serves one unified student.

The paper's staged ablation posts crisp numbers: across three examples, short-then-long trajectory training spent roughly **10%–15%** of full-length GPU-hours to recover about 80% or more of the gap to the teacher, and later horizon expansion approached the teacher within **40%** of full-length budget. The same section includes a revealing speculative-decoding check: one early MTP module gives way to a 5-layer DSpark at the long-context stage (draft loss stopped at the backbone). During coding RL, a frozen drafter's EAL (including the main model's bonus token) slipped from **4.42 to 4.23**; joint training with replay of real rollout drafting anchors kept EAL at **4.4–4.6**. [Report §§2.4.3, 6.3.4, 6.4.2](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf)

## Where M4 stands across independent boards and the release table

| Evidence | M4 | Comparison and reading |
| --- | ---: | --- |
| **Independent: Agent Arena overall** | **1,194 ± 41**, 17th/77 | 3,894 sessions, site-estimated rank spread 10–26. Task completion scores 1,228 (11th), whereas Bash reliability ranks 52nd — terminal stability drags behind completion |
| **Independent: Vals Index v2.2** | **61.65%, $2.35/test** | Kimi 60.88%/$6.44, DeepSeek 1017 59.66%/$0.66, Fable 5.2 70.06%/$17.94. M4 leads Kimi by 0.77 points at ~63.5% lower cost; with page uncertainties of ±1.28 and ±1.33, cost is the real separator |
| **Independent: Vals Finance Index** | **63.74%, $1.07/test** | Kimi 56.01%/$2.51, Gemini 4 Neon 68.31%/$4.88. On finance tasks, M4 opens a noticeably wider lead over Kimi than on the overall index at much lower cost |
| **Independent: Vals Terminal-Bench 4.0** | **44.95%** | Kimi 63.64%, leaving M4 18.69 points behind (4.1 below is a separate benchmark version; keep them separate) |
| **Release table: FrontierCode-AA 2.0** | **33.0** | Kimi 25.5, DeepSeek 1017 28.2, Opus 5.5 46.9. Appendix notes AA ran this with Stirrup as a coding-only suite |
| **Release table: Terminal Bench 4.1 / SWE-Marathon v1.2** | **56.6 / 44.0** | Kimi 68.2 / 39.2, Opus 5.5 59.1 / 72.5. Split results; Terminal mixes harnesses across rows |
| **Release table: FrontierCS 2 (FCI) / OSWorld v2.1** | **46.6 / 80.0** | Kimi 32.0 / 79.6; FCI follows the official protocol, while OSWorld uses MiniMax's self-run Full Set (Fable 5.2 in that table used Offline Set) |

Links: [Agent Arena model page](https://arena.ai/leaderboard/agent/models/minimax-m4-mzi8), [Vals Index](https://www.vals.ai/benchmarks/vals_index), [Vals Finance Index](https://www.vals.ai/benchmarks/finance_index), [Terminal-Bench 4.0](https://www.vals.ai/benchmarks/terminal-bench-4), [M4 model page](https://www.vals.ai/models/minimax_MiniMax-M4), [Kimi model page](https://www.vals.ai/models/kimi_kimi-k3.1-pro), [AA FrontierCode method and board](https://artificialanalysis.ai/evaluations/frontiercode-2-0), [report Table 2 and Appendix B](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf).

Two spots in the release messaging are easy to misread. First, "27 wins out of 30" counts only inside the report's chosen open-weight peer group, with M4 locked to Max effort. Second, on [WebDev Arena](https://arena.ai/leaderboard/code/webdev), M4's **1,725 is an AutoEval score**, while most peers rely on human votes. The independent Vals Index tracks a weighted mix of industry tasks, distinct from the coding suite in the release table; no general AA Intelligence Index score for M4 appeared when checked on December 4.

## Turning token prices into task cost, and what to pilot

At global list prices, M4 output costs **5.17×** M3.1 Flash per million tokens. Your actual bill comes down to request volume per task and first-pass success rate. For a concrete baseline you can check yourself: a task totaling 100K uncached input, 400K cache reads, and 50K billable output runs about **$0.255** in raw M4 model fees ($0.080 + $0.020 + $0.155), before tools, retries, and surrounding services.

Effort tiers shift economics sharply. In report Figure 28, stepping from low to max lifts OSWorld from **69.4 to 80.0** at **1.9×** output tokens, and lifts Frontier Finance from **56.7 to 64.1** at **5.7×** output tokens. When selecting a model, I would bundle **first-pass success rate, dollars per passed task, and P95 wall time** together — per-million pricing or post-TTFT streaming speed alone hides too much. [Pricing](https://platform.minimax.io/docs/pricing/overview) · [Report Fig. 28](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf)

**Recommended next move:** put M4 into an API bake-off today on long code repositories, verifiable systems engineering, and finance documents. Pin the harness, tool permissions, test set, effort tiers, and cost accounting, then run it head-to-head against Kimi, DeepSeek 1017, and a closed baseline. Teams planning to self-host should wait for weights and license terms, then benchmark four numbers first: **SSD miss tail latency, cold bytes read per request, same-SLO output throughput, and system joules per output token**. Right now M4 already carries solid independent agent quality and cost evidence; its cross-hardware serving envelope still awaits a reproducible same-model comparison.

## Technical appendix: report parameters, formulas, and results {#technical-appendix}

Organized by section number of the [pinned 78-page technical report](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf), covering MiniMax disclosures alongside vendor and evaluator figures cited in the report, preserving original table precision and leaving omitted cells blank.

### A. Model, architecture, and training inputs (§§1–2, 4–5)

**Overall specs and Fig. 1**: 2.74T total; 66B active/token; 1M context; 950DT hits 1,589 decode tok/s/chip at 100 tok/s/user. Figure lists 950DT/GB300: HBM 144/288 GB, 4/8 TB/s, FP8 1/5, FP4 2/15 PFLOP/s. NVIDIA curves come from InferenceX cross-model data.

**MSA2 attention; §2.1, Eqs. 1–6, Fig. 3**: Main MQA shares 1 256-dim KV across 128 Q heads, cached once per position; K uses all 256 dims (64 rotary), V uses unrotated 192. Block selection shifts from 16×128 to 128×16 at the same 2,048 budget. Indexer uses 16 Q heads and 1 128-dim K, pooling 4 keys per document-local window, 4 pooled keys per block; max across windows and heads picks top-128, keeping the first and local blocks. Index KL aligns each index head to 8 main heads, detached from the backbone. Lookahead m=2 takes the post-attention/pre-MoE residual; first two layers skip lookahead. Shared KV cuts per-token main KV to ~1/4 of MSA; lookahead spans two MoE blocks and one attention block.

**Vision input and encoding; §2.2, Fig. 4, Eqs. 7–8**: Dynamic resolution with width and height multiples of 28; 2×14×14 patch/stride, single image duplicated, odd final video frame duplicated. ViT-H scale, 32 layers, ~631M parameters; up to 4 compressed frames (8 sampled raw frames) per segment, bidirectional spatiotemporal attention within segments only. Each 80-dim head rotates 26 dims each for time/height/width and leaves 2 fixed, frequencies 10000^(−2j/26), j=0…12. Two GELU projections plus 2×2 spatial merge map a 28×28 patch region to one language token: ~4× fewer image tokens and 8× fewer for paired video frames. No absolute positional embedding or CLS token; no textual video timestamps in pretraining.

**Muon optimizer; §2.3, Fig. 5**: Matrix updates scale by 0.2√max(m,n) targeting ~0.2 RMS; embeddings, LM head, ViT, and non-matrix parameters use AdamW. QKV is split per head and FC1 into gate/up before orthogonalization; QK-Norm controls scale. Ten TF32 Polar Express steps under-lift small singular values, so M4 switches to the Table 3 ten-step polynomial schedule, pushing singular values normalized down to ~10⁻⁵ near 1; Fig. 5 right shows numerical precision curves.

**Modality-specific routing; §2.4.1, Eqs. 9–10**: Text selects top-k via s+b, normalizes unbiased s over chosen experts, then scales by γ. Sustained same-direction load imbalance widens the bias step up to a cap; reversal corrects it and resets the counter. Inside contiguous visual blocks, each expert picks cB=min(⌈k·length/E⌉,length) tokens on raw scores to prevent cross-block leakage; visual tokens stay out of text routing bias stats and the corresponding auxiliary load loss.

**Low-precision training, drafter, and positions; §§2.4.2–2.4.4**: QAT starts at 1M mid-training and runs through SFT/RL. Routed linear layers use 1D block-scaled FP4 (no randomized Hadamard); supported shared-expert and attention projections use FP8. Linear backward GEMMs run BF16 on dequantized operands; main attention QKV uses unscaled E4M3; index Q/K uses block-scaled FP4 with dequantized BF16 scores. Value gradients replay probability scaling and rounding. One early MTP module yields to a 5-layer dense DSpark, with draft loss stopped at the backbone. All modalities share 1D backbone positions, partial RoPE, and YaRN without attention-temperature rescaling.

**Pretraining and mid-training setup; §§4–5**: 68 layers (4 dense / 64 MoE), width 7,168; 384 routed experts, text top-4, 1 shared expert, FFN intermediate width 5,120. Sequence length advances 24K (pretrain) → 192K → 1M (mid-train), then consolidation; YaRN scales always reference 24K, with optimizer state reset between stages. Peak pretraining LR 2×10⁻⁵, weight decay 0.1; zero-centered RMSNorm, decay applied to QK-Norm parameters too. ViT continues a CoCa-style encoder with reinitialized projection and encoder LR at 0.1× LLM.

**Training data; §§4.1, 5.1–5.2**: Pretraining mixes web, books, papers, PDFs, code, video, and vision data with image-quality and relevance filtering plus deduplication, alongside constructed OCR, grounding, GUI, and visual-coding tasks. Mid-training adds long-document understanding, multi-turn trajectories, and verifiable environments with QA, rewriting or loss masking, and short-context replay. Stage 3 runs trajectory-heavy ChatML SFT at the 1M YaRN setting. Total training tokens and per-stage absolute compute are not disclosed.

### B. Kernels, communication, memory, and systems (§3)

**Attention I/O; §3.1, Eqs. 11–17**: Let T=kBk and G=Hq/Hkv=128. Matrix FLOPs=2HqNT(dk+dv), exponentials=HqNT, giving 2(dk+dv)=896 matrix FLOPs per exponential. I/O=HqN(sQ+sO)+HkvNT·sKV; KV-dominated arithmetic intensity ≈2G(dk+dv)/sKV. Backward Q-outer reuses Q/dO and atomically accumulates dKV; KV-outer reuses K/V and atomically accumulates dQ, with inner-loop read ratio G/Bk=8. Shared K/V merges dK/dV on-chip first, cutting atomic traffic versus separate K/V to 256/(256+192)≈57.1% (algebraic estimate).

**Pages and TopK; §§3.1, 3.3.2, Fig. 11**: 16 tokens×256 dims×8 bits=4 KiB. At the report's 1M=1,048,576 index capacity, that is 65,536 blocks and 16-bit block IDs; FP16 sort-score codes concatenate with 16-bit IDs for 32-bit comparisons. Cold history lives on local or remote SSD; HBM retains indices plus hot/pinned blocks; misses deduplicate across queries into reserved slots, and prefill warms decode. Submission and completion split into two kernels with no resident polling, starting attention only after the final block lands. 4 KiB denotes logical page size.

**Training pipeline; §3.2, Fig. 7**: Diagram illustrates a PP=4, VPP=2, 8-microbatch topology example. ViT replicas sit on every rank, running forward ahead of the LLM and recomputing plus backpropagating afterward overlapped with weight all-gather and gradient reduction. The LLM runs interleaved combined-1F1B+EP+CP; selective recomputation avoids activation offloading onto RDMA-shared links, MoE/FC1/EP buffers free immediately after last use, and host submission lookahead is capped during cooldown.

**Multi-level load balancing and recovery; §§3.2.1–3.2.4, Figs. 8–10**: Redundant hot-expert replicas sync weights only right before GEMMs, overlapping cross-rank DMA with local reduction and merging primary/replica gradients while keeping DeepEP compatibility. Vision uses three tiers: DP sample costing, LPT whole-image reordering, and ViT-CP token splitting of transformer blocks for tails (Fig. 8 illustrates max/mean>1.5). MagiSparse partitions by true scan/attention work without padding and coalesces cross-node historical KV per node, staggering Index K/Main KV swaps and gradient reductions across both branches. KL backward moves beside MoE dispatch backward; main KV swaps move under MLP forward. MGraph aligns clocks across ranks, tracks critical paths via dependency graphs, estimates recoverable step time from healthy ops, and cuts recovery overhead with pipeline warm-up.

**Training fault accounting; §3.2.4, Eq. 18**: Lost time = detection + localization + restart + reload (including lost progress back to the checkpoint). Mitigations include prebuilt extensions, shared Triton/autotune caches, once-per-node dataset index loads, and prologue warm-up. States copy synchronously to pinned host buffers, flush asynchronously to durable storage, cache metadata, iterate state dicts directly, and skip redundant validation. No unified restart SLA is stated.

**Supernode inference; §3.3.1**: Three standalone experiments: sorting by index score and trying a fixed softmax reference first (falling back to full online updates) boosts MSA2 kernel ~+10%; placing the two-layer-ahead indexer on a separate device group cuts end-to-end latency ~−10% at <2% throughput loss; fusing QK GEMM with RMSNorm/RoPE/FP8/KV write and O GEMM with reduce-scatter removes HBM round trips for ~−8% end-to-end latency. Keep each metric separate rather than summing them.

**Attention–FFN disaggregation; §3.3.3, Fig. 12, Eqs. 19–20**: Per expert h=7,168, f=5,120: n tokens take 6hfn FLOPs and 3β₄hf weight bytes; per-token activation bytes c=β₄h+2β₄f+2h. Intensity=6hfn/(3β₄hf+cn), half-saturation n=3β₄hf/c. Colocated n=sKDB/E; disaggregated feeds g EP16 groups from RA attention ranks (RF=16g), giving n=sKbRA/(Eg)≈bRA/(12g) (report approximation; s is processed tokens per request per step). Ideal pipeline interval max(TA,TF,TC), shared experts fused across microbatches, INT8 combine halving payload versus 16-bit. Fig. 12's normalized analytical model shows EP8 weight reads take ~2× EP16, while EP32 leaves usable per-expert batch unchanged and roughly halves FFN/combine crossover time.

**Power wall and small-batch decode; §§3.3.4–3.3.5, Fig. 13**: High-power projections throttle downstream operator clocks; duration-matched low-power stand-ins speed downstream ops ~10%, while resource capping or forced serialization slows constrained ops ~60%–150%. Output-projection reuse trims multilayer prefill latency ~6%, with over half from successor ops; ABBA controls thermal and frequency history. Fast MegaEngine fuses attention-side and MoE-side into a persistent chain of 136 kernels across 68 layers (137 on the indexer rank) with no per-step host wait. A dedicated rank holds index projections and cache for all 68 layers while peers split the 128 main heads; layer n+1 Top-128 runs on idle workgroups of layer n without routed compute.

**Figure 6: useful attention TFLOP/s / matched MSA.** Multipliers measured on native head layouts; BF16 backward includes attention-probability recomputation, timed excluding Indexer and TopK.

| Method | BF16 forward | BF16 backward | FP8 prefill | FP8 decode |
| --- | --- | --- | --- | --- |
| QSA | 0.23 | 0.09 | 0.96 | 0.70 |
| GLM DSA | 2.32 | 0.83 | 2.41 | 3.88 |
| V4-Pro CSA | 3.57 | 0.96 | 3.26 | 6.30 |
| MSA | 1.00 | 1.00 | 1.00 | 1.00 |
| MSA2 | 3.98 | 1.54 | 4.48 | 8.00 |

### C. Post-training, RL systems, and evaluation methods (§§6.1–6.5, Appendix B)

**MSynth; §6.1, Figs. 14–15**: One standard pipeline starts from real workflows, and three targeted branches fill student gaps (weak capability classes, recurring failures mined from de-identified trajectories, and failures reconstructed from opt-in internal snapshots), all feeding Mill. Tasks, environments, and hidden verifiers stay separated; a builder/solver/reviewer loop checks decidability, difficulty, coverage, and leakage. Coding tasks both mine real repo issues and construct single-constraint regression checks.

**Scale-out / CISPO; §6.2, Table 1, Eqs. 21–22**: Reported RL spend equals 21% of pretraining compute. Twenty-eight parallel tracks cold-start from the same SFT across 7+ domains: coding 9, terminal/agent 6, computer use 4, design 2, science 2, security 1, finance 2, other 2. CISPO upper-clips the tokenwise current/rollout policy ratio with stop-gradient and normalizes by total tokens using FP4 RL. Muon updates matrices; AdamW's ε damps residual noise from on-policy positive/negative cancellation in parameters like the LM head. FP32 master weights starting from high-precision SFT, or stochastic rounding when syncing to FP4, preserve small updates and are toggled per domain after testing.

**Reasoning effort and RL scaling; §§6.2.3–6.2.5, Figs. 16–17**: Group-level joint penalties cover trajectory length and interaction turns, capped below the positive–negative reward gap so models stop trading fewer tokens for extra tool turns. In the plotted comparison, this yields higher pass rates at ~80% of the output tokens of length-only penalties. Rollouts span multiple harnesses with verifiable domain rewards and behavioral penalties; Fig. 17 plots DeepSWE v1.1, ProgramBench, AutomationBench, and OSWorld v2.1 against relative per-track progress/compute.

**Objectives and hyperparameters; Eqs. 23–36**: LM-head row gradient equals advantage × (true-token indicator − predicted probability) × hidden state; AdamW denominator is √v̂+ε. Subgroups form per prompt and effort b, with penalty k(b)=k₀exp[−(b−bmin)/τ], τ=λΔb. Tokens and turns each subtract a low subgroup quantile, clamp negative excess to zero, weight by reference scale and γ, and cap at Cmax. Under binary rewards Cmax<1 keeps wins ranked above losses. MOPD replaces CISPO's task advantage with clip(logπteacher−logπroll,−cA⁻,cA⁺). Router-drift analysis splits gradient into bias and noise, with Nesterov current weight 1−β². Several quantizer layouts and threshold values remain omitted in the report.

**Scale-in / MOPD; §6.3, Figs. 18–19**: The student generates on-policy; teachers score sampled tokens forward-only under identical history. Teacher–student log-prob gaps receive asymmetric clipping without centering or normalization. Domain teachers are matched to tasks, balancing trajectory length and effective tokens. Muon β=0.95 plateaus near −0.060 log-prob gap, 0.80 near −0.048, and 0.50 adds no plateau gain. Over 100 steps of pure noise, predicted displacement ratio is 0.466× versus 0.464× measured across 64 router matrices; at β=0.80 the current step carries 36% linear weight / 74% variance energy, versus 96.4% variance share at 0.50. Across three horizon ablations, short prefixes use ~10%–15% of full-length GPU-hours to recover at least ~80% of the teacher gap; staged extension matches or slightly beats the teacher within 40%, while two full-length baselines lag even past >2.5× staged compute.

**Forge execution and hot switching; §6.4.1, Figs. 20–24**: Rollout and Trainer share one accelerator pool while OPD teachers score on a separate pool. Windowed FIFO bounds policy staleness; an AFlow-event predictor forecasts tool latency/output, remaining turns, and tokens to steer PD ratios and Fast Lane. In-place P/D hot switching takes 5–10 s (including weight movement and resharding), lifting completed trajectories per unit time by +51% over fixed splits and +13% over lagged reactive switching. Tail KV migration plus logged behavior log-probs and policy versions cut P90/P99 staleness by −37%/−68%. One MOPD run can serve >40 teacher versions simultaneously (distinct from Table 1's 28 training tracks). 3T-class weight swaps drop from >100 s on filesystems to <10 s via an RDMA pool, with compressed deltas at 1%–10% of full weights. Normal switching triggers on queue depth, preempting when a window head stalls.

**Training-to-rollout feedback; §6.4.2, Figs. 25–27**: Tree-MSA merges shared prefixes at KV-block boundaries; branches see ancestors only, mapping outputs back to independent losses. Main-path-first packing in the illustrated M=7 case duplicates root A only, skipping deep A/C/E. CP and indexing partition by visible ancestor length to isolate sibling leakage. Routing replays real rollouts: training replicates hot experts while next-rollout static placement uses n−1 stats — versus no EPLB, training rises ~+15%, decode +18%, and small-EP prefill +6%. DSpark replays true post-reject drafting anchors: frozen draft EAL over the first/last 10 steps falls 4.42→4.23, while joint training plus RAR holds 4.4–4.6 (including bonus). With ViT/projector frozen and bitwise-aligned preprocessing, shared visual encoding raises multimodal RL average end-to-end throughput by +4.6%.

**Fault tolerance and agent integration; §§6.4.3–6.4.4**: Async per-iteration persistence of model and optimizer caps single-failure loss at 1 iteration; process crashes preserve HBM handles for ~7 s local recovery. Transient versus node faults trigger restart or standby failover, and low-priority standbys still lend KV/DRAM/SSD capacity. AFlow splits into three layers: task representation, Agent/Service abstraction, and distributed runtime; a compatible gateway binds tokens, behavior probabilities, and trajectory metadata, computing loss on the main line only while masking compaction and helper calls.

**Evaluation settings; §6.5, Appendix B**: Defaults are temperature=1.0, top-p=0.95; Table 2 runs M4 at Max. FrontierCode uses AA/Stirrup. Terminal 4.1 peers come from AA, with Neon on Antigravity CLI and others on mini-swe-agent. SWE-SWEEP runs M4/Kimi on mini-swe-agent 2.4.5 at 4 attempts/task. ProgramBench runs M4 on OpenCode 2.2.7. Code++ covers 50 tasks × 8 runs (Antigravity CLI for Neon, Codex for 6.2 Sol, Claude Code for others). WebDev M4 uses AutoEval. OSWorld M4 uses Claude Code + MiniMax's MCP on Full Set (Fable 5.2 ran Offline Set). Analog Design runs 3/1 internal attempts for M4/Fable. Frontier Finance judges via 3× M3.1 Flash majority vote; Banker Tool uses OpenCode 1.17.18 and M3.1-Flash judge; YC-Bench averages seeds 1/2/3 keeping the last 20 turns.

**Axes in Figs. 2 / 17 / 19.** Fig. 2 plots relative RL compute (ticks at 1×, 20×, 40×, 60×, 80×, 100×), with dashed and shaded sections extrapolated. Figs. 17/19 show relative curves per domain without convertible absolute GPU-hours on the x-axis.

**Figure 28: five effort tiers and low→max output cost.** Multipliers give trajectory output-token ratios.

| Effort | Code++ | OSWorld v2.1 | Frontier Finance |
| --- | --- | --- | --- |
| low | 32.0 | 69.4 | 56.7 |
| medium | 40.0 | 74.6 | 59.9 |
| high | 47.0 | 75.0 | 61.5 |
| xhigh | 49.0 | 78.4 | 62.6 |
| max | 50.3 | 80.0 | 64.1 |
| Δ / output × | +18.3 / 1.5× | +10.6 / 1.9× | +7.4 / 5.7× |

### D. Report Table 2: 30 metrics × 8 models

Full original values from report Table 2 (— denotes missing; 1,194 etc. are leaderboard ratings; YC-Bench is net worth in USD millions; other metrics keep their native units). The "27/30 overall, 10/11 coding, 5/6 research/engineering" tallies cover only the report's selected open-weight group (counting planned-open M4). Fig. 1 labels DeepSeek's Agent Arena as 1,108 while Table 2 lists 1,104; this table uses the Table 2 snapshot.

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

### E. Real-world case studies and open gaps (§§6.6, 7)

**Design, games, and video (author showcases); §6.6.1, Figs. 29–31**: Stone arch span 5 m, keystone 0.38 m; Jacquard loom 200 hooks, 80 cards; harbor game 20-/40-foot containers at 6.058/12.192 m outer length, script finishes 3 relays. Ski course 10 m game grid versus 4 m IGN source grid across 2,002 route points, median absolute error 0.30 m, max 14.1 m. Marina Bay 75 s, 7 styles, shared path, transition frame at 29.83 s, Cycles frame at 66.00 s; three-axle bogie viewed at 1/8 speed, labeled frames at 13.79/21.54/30.75 s.

**Security evaluation scope; §§6.6.2–6.6.3**: These sections test an internal security checkpoint (separate from hosted M4); recorded here are defensive code-audit scale and figures only: 10 open-source repos, 6 language ecosystems, 198 historical CVEs initially; 24 independent sweeps per repo (3 models×8), yielding 556 verified issues (358 previously undocumented). Discovery/repair figures: >48.2% single run, F₂=52.4%, >70.9% over three runs.

**Finance cases (report showcases); §6.6.4**: LBO data room 116 files/7,877 pages; modeling took 158 model/164 tool calls, 1,078 rows/3,846 formulas (957 cross-sheet), 10 consistency checks, zero formula errors on recalculation; investment-committee doc on the same room took 189/193 calls, 6 editable charts, 8 tables, both under 2 h combined. IPO: 150 files/11,464 pages, <1 h for 45 pages, 12 sections, 51 tables. Take-private: 587 files/6,242 pages, <30 min, 121/127 calls. Actuarial: 621,255 rows, CAD 485.5M, ~3 h, 177/179 calls, 12 files; main workbook 25 sheets, 557,450 rows, 20,815 formulas (10,300 cross-sheet), 376,450 canonical rows, 69-month triangles, causal 2024 backtest, 131,645 mileage records; dropped 244,805 decoy rows, deduped 49,559 installments, CAD 430.7M earned premium within 0.05% (avoiding 3.9× inflation); 195,246 claims rows, excluded 1,785 orphans, 10.47% commission versus 10.0% decoy. Four-round asset management: 251 files, 217 CSVs, 22,130 rows; delivered 4 reports + 4 workbooks, 118 sheets, 18,100 rows. Liquidity: 32 files, 13-page plan, 22 sheets/1,400 rows, 65% equity floor, 10% ADV cap.

**EDA / FPGA; §6.6.5**: PyAether/Aether/ALPS migrated 200 analog topologies. Digital MSA accelerator cleared a 7-tool EDA flow, ASAP7 7 nm PDK, million-gate scale, validated on two FPGAs (Alveo V80, VeriTiger-QV19P) at 100 MHz with 49.2M bit-exact vectors and 136 µs for one 32K layer. A separate FPGA+GPU setup runs BF16 H3-Base (33.1B DiT) to generate 960×544, 5.17 s video with stereo audio.

**Gaps listed in the report; §7**: Domain-specific pretraining coverage and scale still have headroom; mid-training volume is limited with incomplete stage-by-stage data evaluation; coding still trails frontier proprietary models; effort allocation, agent reliability, and fine-grained control need further work. The report leaves out same-model cross-hardware full-stack A/Bs, total training GPU-hours, end-to-end MFU, and reproducible SSD tail-latency distributions.

### F. Complete Newton–Schulz coefficients (Table 3, Appendix C, Eq. 37)

Scale matrix singular values below 1 first, transposing if needed so the Gram matrix uses the smaller dimension. Let G=X·Xᵀ; update X←a·X+b·G·X+c·G²·X per step, then transpose back if needed.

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
