---
title: "MiniMax M4: How a 2.74T model runs, and where it actually excels"
date: 2026-12-04T07:13:49+08:00
summary: "Independent scores and availability first, followed by the 66B active budget, SSD-backed MSA2, the 950DT serving point, and multi-teacher post-training."
section: explainer
label: "Model deep dive"
tags: ["MiniMax", "MoE", "Sparse attention", "Inference", "Reinforcement learning"]
demo: false
permalink: /en/2026/12/04/minimax-m4-architecture-benchmarks/
translated_on: "2026-12-04"
source_sha256: "694ca4e9caee22232f6b11f78dfdae235f7caea625864eeca745451d9bb1d17f"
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
---

**The short version.** MiniMax M4 combines **2.74T total parameters, 66B active per token, and a 1M-token context window** with a serving design that can keep cold KV history on SSD. Independent tests already offer credible signals: **1,194 on Agent Arena, 17th out of 77 configurations; 61.65% on the Vals Index versus Kimi K3.1 Pro’s 60.88%, at $2.35 versus $6.44 per test on that board.** That advantage is not universal: in MiniMax’s own comparison table, M4 trails Kimi by **11.6 points** on Terminal Bench 4.1. **The release was of the hosted model and technical report. Downloadable weights and their terms had not been published when checked.** [Launch](https://www.minimax.io/blog/m4) · [Release repository](https://github.com/MiniMax-AI/MiniMax-M4) · [Agent Arena](https://arena.ai/leaderboard/agent/models/minimax-m4-mzi8) · [Vals Index](https://www.vals.ai/benchmarks/vals_index)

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
2. **The index finds the relevant blocks.** The index branch pools four index keys into one; this does not pool the main branch’s content. Each query selects 128 blocks of 16 positions, and main attention computes softmax over at most **2,048 positions**. M3’s MSA selected 16 blocks of 128, so the budget is unchanged and the selection is eight times finer. Index compression reduces scan and cache costs, but a longer history still presents more candidates. Sparse main attention does not make the whole path independent of context length.
3. **Start reads earlier.** Starting at the third layer, the target layer’s own index weights can use a residual from two layers earlier to select the blocks it will really use. HBM keeps compressed indices, pinned blocks, and hot history. The system deduplicates misses, asynchronously fetches local or remote SSD pages into reserved HBM slots, and confirms completion and visibility before attention. It fetches the actual selection early rather than guessing and reselecting later. A late read stalls attention; it does not silently remove a block.

The key distinction is between retained history and the current **working set**. The former can exceed HBM capacity; the pages used now still need to arrive in HBM. A first I/O estimate is deduplicated cold page misses per second × 4 KiB; account separately for arrival distributions, remote transport, fanout, and queue tails. If one layer misses 26 unique pages, that is about **104 KiB** of page payload, an example rather than a measured M4 miss count or a system bandwidth figure. Measure the distribution of prefetch lead time versus time from submission to consumption readiness, and count rounds delayed by the slowest page. A same-model HBM-only versus SSD-backed A/B needs hot and cold tests at varying context and concurrency. A mechanism for overlapping reads does not guarantee zero latency cost on every workload. [Technical report §§2.1, 3.1, 3.3.2](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf)

## 3. Lower chip peaks do not rule out a fast operating point

| Figure | What it measures |
| --- | --- |
| **1,589 decode tok/s/chip at 100 tok/s/user** | A MiniMax-reported 950DT serving point. GB200/GB300 peers come from SemiAnalysis InferenceX and use different models, engines, or settings. The point shows a competitive M4 system result, not a matched same-model hardware A/B |
| 4.48× FP8 prefill / 8.00× FP8 decode | Useful attention TFLOP/s for MSA2 versus the previous MSA, using native head configurations and **excluding indexing and TopK**. The eightfold figure is not end-to-end |
| About 6% lower multilayer prefill latency | In report §3.3.4, reducing output-projection memory traffic under a sustained power constraint also helps downstream operators clock higher. Over half of the gain came from downstream; this is not a universal power or MFU gain |

The plot lists 950DT/GB300 HBM capacity as 144/288 GB, bandwidth as 4/8 TB/s, and FP4 peaks as 2/15 PFLOP/s. **These peak ratios do not imply MFU, energy per token, or private deployment cost.** For that, we need device counts across stages, timing scope, useful FLOPs by precision, SLO-qualified output, measured power, and SSD, host, and network costs. The per-user decode speed also does not give API P99 TPOT or TTFT. A reusable methodology in §3.3.4 is to measure frequency, power, and throughput over a sustained full-layer sequence, using interleaved A/B/B/A tests instead of isolated single-kernel timings. [Report figures 1 and 6 and §3.3.4](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf) · [InferenceX](https://github.com/SemiAnalysisAI/InferenceX)

## 4. Scale out post-training and consolidate into one model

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

**Recommendation.** Put M4 into an API pilot for long coding tasks, verifiable systems work, and finance documents. Fix the harness, tools, held-out tasks, effort levels, and cost accounting, then compare with Kimi, DeepSeek 1017, and a closed baseline. For self-hosting, wait for downloadable weights and terms. Prioritize SSD miss tail latency, cold bytes per request, same-SLO output throughput, and system joules per output token. We have credible independent agent quality and cost evidence today. The architecture’s cross-hardware serving advantage calls for a reproducible same-model comparison.
