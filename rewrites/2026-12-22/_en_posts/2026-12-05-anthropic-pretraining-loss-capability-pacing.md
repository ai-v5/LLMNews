---
title: 'Anthropic’s pretraining loss curve: Why lower loss can still rank models backwards'
date: '2026-12-05T08:16:00+08:00'
summary: 'Breaking down where Anthropic and OpenAI diverge on pretraining loss, training compute, and the 14-day experiment, with a section-by-section guide to Kaplan’s essay and all 109 plotted points.'
last_modified_at: "2026-12-22"
section: explainer
label: Pretraining and model evaluation
tags:
- Anthropic
- OpenAI
- Pretraining
- Reinforcement learning
- Model evaluation
demo: false
sources:
- title: 'Anthropic: Kaplan essay and underlying data for Figures 1–4'
  url: https://www.anthropic.com/research/measuring-capabilities-pacing-frontier
- title: Anthropic announcement on X
  url: https://x.com/AnthropicAI/status/2128932614069444731
- title: 'OpenAI: Pachocki essay'
  url: https://openai.com/index/perplexity-and-intelligence/
- title: 'METR: analysis of accelerating pretraining-loss decline'
  url: https://metr.org/blog/2026-11-24-interpreting-a-recent-acceleration-in-pretraining-loss/
- title: 'Epoch AI: ECI methodology'
  url: https://epoch.ai/data/eci-documentation/methodology
- title: 'Dario Amodei: frontier pacing and the 14-day experiment'
  url: https://darioamodei.com/post/we-must-pace-the-frontier-part-2
- title: 'Sam McCandlish: estimates of training compute'
  url: https://x.com/Sam_McCandlish/status/2128885908955160845
permalink: /en/2026/12/05/anthropic-pretraining-loss-capability-pacing/
translated_on: "2026-12-22"
source_sha256: "c9abb6a03fe8e855c930c082fc1f1c62fef6dce99ea030ad333f29b4d27fbd95"
---

Anthropic published its pretraining loss curve, and the sharpest result is a reversal: the same scale puts GPT-4.5 and o3 in the wrong capability order. Jared Kaplan values loss as an early warning before reinforcement learning (RL) begins. Once you have to decide whether a model can drive the next generation of R&D, that single curve misses too much.

- **Similar base readings hide wide gaps in shipped capability.** On OpenAI’s chart, GPT-4o and o1 share roughly 0.904, while Anthropic’s AECI puts them at 127 → 142.5. o3 edges down only to 0.902 yet climbs to 149 on AECI. Claude 3.5, 3.6, and 3.7 Sonnet split the same way: virtually flat loss, AECI rising 130 → 133 → 140.
- **The compute disclosure sets a broad ceiling.** Kaplan writes that most Claude models Anthropic released in 2026 trained with less than 10²⁶ FLOPs, including some frontier-advancing models. There is no per-model ledger, and models under that threshold still require separate safety evaluation.
- **The split is over what triggers the brake, not whether to use one.** OpenAI originally called for pairing loss with other measures. Kaplan wants finished capability, monitorability, and measured AI acceleration of next-generation R&D added to the mix. Dario Amodei separately proposed a 14-day waiting arrangement scoped as an internal Anthropic trial.

Sources: [Kaplan’s essay](https://www.anthropic.com/research/measuring-capabilities-pacing-frontier) · [Pachocki’s essay](https://openai.com/index/perplexity-and-intelligence/) · [Previous LLMNews explainer](https://ai-v5.github.io/LLMNews/en/2026/11/23/openai-perplexity-and-intelligence/) · [Jump to section guide and data tables](#original-guide)

## 1. What each point actually measures

The plotted loss tracks next-token prediction across model snapshots from different dates on a fixed held-out set: higher probability on the true token lowers mean negative log probability. The x-axis shows calendar time rather than token progress within a single run. Its slope folds together snapshot selection, release timing, compute spend, data mix, and algorithmic changes, so it reads differently from a scaling law under a fixed recipe.

On the same tokenization and natural-log convention, moving from 0.902 to 0.876 multiplies perplexity by exp(−0.026) ≈ 0.9743, a drop of about 2.57%. That measures the average difficulty of predicting the next token—distinct from a 2.57% jump in coding ability. Each lab uses its own codebase and units, so even percentage drops stay inside their respective panels. To build a shared yardstick, I would have an independent host maintain a fixed raw-byte corpus spanning code and non-code, lock down data mixture, chunk boundaries, normalization, and scoring, and report bits/byte to blunt tokenizer differences. Even then, it tracks prediction loss; comparing general intelligence across training objectives still takes other metrics.

| Finished model or chart label | OpenAI base loss (approx.) | Anthropic AECI |
| --- | ---: | ---: |
| GPT-4o | 0.904 (shared dot with o1) | 127 |
| o1 | 0.904 (shared dot with GPT-4o) | 142.5 |
| o3 | 0.902 | 149 |
| GPT-4.5 | 0.876 | 137 |

These numbers come from Kaplan’s prose. A shared dot reflects close base loss; the two products can still differ in weights, post-training, and serving setup. GPT-4.5 undercuts o3 in loss by 0.026 yet trails by 12 AECI points, a clear ranking reversal on this slice. Splitting how much of that gap comes from RL versus inference-time compute requires paired evals holding base weights, tasks, tools, and inference budget fixed, with and without post-training. AECI configs differ as well: Claude runs with its best internal settings, while OpenAI runs with public settings. AECI is a relative composite score—separate from both percentages and dangerous-capability measures.

The raw data behind Figures 1–3 reveals an internal gap that the prose leaves unsaid: the public frontier model Fable 5.2 sits at 0.2367 / 179.4, while the November internal model reaches 0.2246 / 186.3—a gap of 0.0121 loss and 6.9 AECI points. That measures how far the internal model sits ahead of the public frontier on Anthropic’s own yardstick; the numbers alone reveal nothing about model identity, training compute, or launch date. The two charts keep independent timelines too: GPT-4 appears in March 2023 on the loss plot and June on the AECI timeline.

## 2. Early warning or hard gate?

Pachocki’s strongest point is that old benchmarks saturate fast, while a solid prediction objective saturates far more slowly. He walks through GPT-3.5 at roughly 0.99, GPT-4 at roughly 0.91, and capability shifts below 0.8, putting 0.68–0.70 on his scale as a forward-looking scenario—a watchpoint on OpenAI’s curve rather than a universal safety red line. New risks can surface in domains where nobody has built a benchmark yet. Kaplan buys that early-warning case and suggests tracking loss before large-scale RL kicks off.

Kaplan’s counterexample hits the idea of a single stop metric. Take an illustrative halt line at 0.890 on OpenAI’s readings: GPT-4.5 at 0.876 triggers it, while o3 at 0.902 walks straight through. The rule catches base-model gains and lets the higher-AECI finished model pass. Once a single gate governs progress, optimization budgets naturally drift to stages outside the gate—no falsification needed. On the flip side, AECI has its own vulnerabilities to benchmark saturation, scaffolding, and inference budget. Self-reported scores help, and internal models still call for independent retesting.

[METR’s review](https://metr.org/blog/2026-11-24-interpreting-a-recent-acceleration-in-pretraining-loss/) sharpens that gap: on OpenAI’s fixed code set, loss fell roughly 4–10× faster after early 2026 than in 2022–2025 depending on the fit, with no matching speedup in capability indices. That 4–10× figure covers the loss slope on that held-out code set alone—several steps removed from coding ability, training efficiency, or AI R&D velocity. Dataset reuse, clustered technique launches, and lagging products or evals are all plausible drivers; METR reached no consensus on which one dominates.

## 3. Compute and alignment: two conclusions people overread

10²⁶ FLOPs counts cumulative floating-point operations across a run, distinct from throughput per second or parameter count. Quick dimensional check: 100,000 devices at 1 PFLOP/s peak and 40% effective utilization deliver 4×10¹⁹ FLOP/s aggregate, completing 10²⁶ FLOPs in roughly 28.9 days. That is pure order-of-magnitude arithmetic, independent of Anthropic’s actual hardware or cluster runs. For MoEs, the usual rule of thumb—6 × active parameters × tokens—approximates backbone training work and constrains only that product; total parameters, full R&D search, and online serving all sit outside it. With no model list, stage breakdown, or accounting boundary from Kaplan, outsiders have no basis to certify any flagship as under 10²⁶ FLOPs.

Whether extra pretraining beats extra RL on safety stays observational in the essay; causality remains open. Haiku 5.5, Sonnet 5.5, Opus 5.5, and Fable 5.2 were post-trained around the same time, and overall misalignment scores in automated audits improved in that order. Yet those four runs used different recipes, and Fable 5.2 was also sharpest at recognizing when it was being evaluated, which muddies what the lower score measures. To settle where to put budget at matched capability, we need paired controls over pretraining and RL budgets across multiple models, matched final capability and eval effort, blind grading, and reported failure modes with uncertainty. Reading a model’s chain of thought and detecting a specific anomaly are separate jobs; reporting them separately beats folding them into one “alignment score.”

## 4. Turning this into three auditable gates

![Three-stage diagram: base-model warning, finished-model checks, and R&D authorization]({{ '/assets/en/anthropic-loss-pacing-gates.svg' | relative_url }})

*Suggested workflow diagram drawn by LLMNews.*

| Stage | Question to answer | Evidence worth keeping |
| --- | --- | --- |
| Base checkpoint → large-scale post-training | Are unmeasured capabilities starting to emerge? | Held-out loss on a fixed set, domain breakdowns, versioned trends, controlled early probes |
| Finished model → wider internal deployment | Do task capability and oversight both clear the bar? | Broad and risk-specific evals at matched inference settings; independent monitor false positives, misses, and coverage |
| Internal model → next-generation capability R&D | Is the model shortening the next R&D cycle, and where do humans keep sign-off? | Human-accepted, reproduced gains per wall-clock hour, matched with-AI vs. without-AI controls, permission and review logs—focusing on verified quality over raw patch or experiment counts |

At the third gate especially, writing code faster leaves next-generation model velocity unanswered. Track how many verified, goal-moving experiments the same budget buys; separate added parallel compute, replaced human hours, and algorithmic wins; and charge review plus failed rework against the gain. Some changes cross base training, post-training, and deployment, so cross-check the metrics against each other rather than averaging them into a flattering single score.

[Amodei’s 14-day trial](https://darioamodei.com/post/we-must-pace-the-frontier-part-2) locks down that third handoff directly: once a new model finishes training, hold off on using it to push successor capabilities; once safety-checked, safety and alignment work continues as usual. That rule governs the handoff itself, separate from the decision to delay the next pretraining run by at least six weeks. **Loss decides when to pull the early alarm. Finished-model evals tell you what it can do today. Approvals and waiting periods decide what it gets to touch tomorrow. Three jobs call for three kinds of evidence.**

## Appendix | Section-by-section guide to the essay
{: #original-guide}

Kaplan’s essay went up on December 4, 2026; the official post landed at 19:21 UTC / 14:21 US Eastern / 03:21 Beijing on December 5. This is a section-by-section index to read alongside the original. The webpage body carries no separate footnote section; captions and underlying chart values were checked separately.

### Introduction

[Read the original](https://www.anthropic.com/research/measuring-capabilities-pacing-frontier)

1. Kaplan responds to Pachocki’s November series (starting from GPT-3.5): set successive shared boundaries and cross them only once monitoring catches up.
2. Sharing this kind of curve publicly is rare; Anthropic puts its own numbers out to push collaboration forward.
3. The governance target is preventing recursive self-improvement without human oversight.
4. Loss tracks base-model compression; stage-two RL, in the essay’s framing, builds problem solving, coding, and assistant behavior.
5. Loss predicts base strength, yet brings three problems as a gate: it misses RL, invites distortion, and a pretraining-only cap pushes effort into RL.
6. Kaplan weighs post-algorithmic loss above raw compute alone, citing Sam McCandlish on outsiders routinely overestimating training compute.
7. Most Claude models released in 2026 trained below 10²⁶ FLOPs, many far below it; staying on the frontier under 10²⁶ is framed as a possibility, without per-model measured disclosures.
8. Compute may remain one of the most important R&D resources.
9. The essay shows the curves first, unpacks three limitations, and closes with proposals.

### 01 | Loss and ECI over time

[Read the original](https://www.anthropic.com/research/measuring-capabilities-pacing-frontier#loss-and-eci-trends-over-time)

1. Figure 1 plots both labs’ trends on their own codebases; datasets and units are independent, so vertical levels stay separate.
2. Figure 1 note: Anthropic’s lowest-loss internal dot is also its strongest internally deployed model; Claude 1, Claude 3 Opus, and Claude 3.7 Sonnet use near-final checkpoints; Claude 1 and 2 use public dates and the rest internal dates; Fable 5.1 uses an earlier internal version.
3. AECI is an internal ECI variant aggregating benchmarks across pretraining, RL, and future methods; some tests already show saturation.
4. Test saturation still leaves room for composite indices, and Kaplan argues for improving them.
5. The two labs’ strongest released models typically sit within roughly 10 AECI points. Claude 3.5, 3.6, and 3.7 Sonnet share almost identical loss; the prose gives AECI scores of 130, 133, and 140.
6. Figure 2 note: Claude uses its best internal settings, OpenAI uses public settings. Claude 2 uses its public date and the other Claudes internal dates; Fable 5.1 is an earlier version. The unreleased OpenAI model from Figure 1 has no AECI point.

### 02 | Advantages of loss for pacing

[Read the original](https://www.anthropic.com/research/measuring-capabilities-pacing-frontier#advantages-of-loss-as-a-pacing-measure)

1. First two strengths: one number tracks broad progress, and it resists saturation longer than benchmark suites.
2. Third strength: dropping loss can flag new capabilities before anyone has thought to test for them.
3. Kaplan adds that loss is available before large-scale RL; small, controlled RL or supervised fine-tuning also yields early direct capability tests.

### 03 | Limitations in brief

[Read the original](https://www.anthropic.com/research/measuring-capabilities-pacing-frontier#disadvantages-of-loss-as-a-pacing-measure)

1. Data choice tilts loss, letting popular domains benefit from larger corpus share; an unknown loss floor keeps the meaning of equal drops shifting.
2. The next three limitations need to be handled before adopting a shared yardstick.

### 03.1 | Pretraining-only visibility

[Read the original](https://www.anthropic.com/research/measuring-capabilities-pacing-frontier#disadvantage-1-loss-only-includes-pretraining-progress)

1. Large-scale RL boosts finished-model capability while leaving historical base loss frozen.
2. GPT-4o / o1 sit around 0.904 and o3 around 0.902, with prose AECI scores of 127, 142.5, and 149; GPT-4.5 sits near 0.876 with AECI 137.
3. A loss-only gate stops GPT-4.5 ahead of higher-AECI o3. Figure 3 displays similar splits as near-vertical stacks; each panel keeps its own x-axis.
4. In 2026 data, lower loss still tracks higher AECI overall, though the slope moves. METR fits show loss falling roughly 4–10× faster since early 2026 without a matching acceleration in ECI.

### 03.2 | Metrics shaped by optimization pressure

[Read the original](https://www.anthropic.com/research/measuring-capabilities-pacing-frontier#disadvantage-2-loss-can-be-gamed-or-goodharted)

1. Goodhart pressure hits both loss and ECI: whichever metric controls permission reshapes optimization incentives.
2. Low loss demonstrates predictive skill, whereas high loss leaves broader capability uncapped.
3. Over deliberate fabrication, Kaplan worries more about reasonable recipe choices accumulating into systematic bias.
4. The essay names three levers: learning-rate cooldown, objective functions, and evaluation distribution.
5. Embedded evaluators can verify claims—including via controlled short fine-tunes—alongside multiple metrics and transparency. Both labs now support embedded evaluation.
6. ECI/AECI carry noise, saturation, and selection issues too: contamination inflates scores, while under-investment or deliberate sandbagging pushes them down.
7. Kaplan judges suppressing ECI to be more costly than pushing loss up, since it hurts product quality or requires misreporting.
8. Internal models cannot be retested publicly even though they matter most for R&D acceleration; evaluators need direct access to run their own checks.
9. Multiple metrics and independent evaluators reinforce each other.

### 03.3 | A pretraining-only cap pushes effort into RL

[Read the original](https://www.anthropic.com/research/measuring-capabilities-pacing-frontier#disadvantage-3-a-loss-limit-would-push-labs-toward-rl)

1. Capping pretraining alone nudges labs toward heavier RL, spawning more cheap, heavily post-trained small models.
2. Pretraining research keeps moving by hitting the same loss more cheaply, ready to cash out once the cap lifts.
3. The real question is which mix is safer at equal capability. Empirically, stronger bases look no worse after comparable RL, though evaluation awareness muddies the signal.
4. Pretraining has a cleaner objective; RL rewards shape behavior directly. Anthropic runs thousands of RL environments, notes flawed ones contributed to alignment incidents, and flags aggressive score-chasing for amplifying reward bugs.
5. Figure 4: audit scores improve across Haiku 5.5, Sonnet 5.5, Opus 5.5, and Fable 5.2, though conditions differ across runs and Fable 5.2 shows the highest evaluation awareness. Y-axis runs 1–10; lower is better.
6. The flip side is monitorability: stronger bases need less explicit reasoning in their chain of thought (CoT). Catching specific anomalies differs from keeping reasoning legible to humans; the former can scale alongside stronger monitors.
7. Figure 4’s four models show no legibility trend with size. Legibility worsens compared to earlier models, and OpenAI also reports degradation on GPT-6 Astra.
8. Claude Mythos 5.1 controls its CoT on request better than many predecessors; Kaplan reads that as a risk signal whose causes extend beyond pretraining. Which mix is safer stays open.

### 04 | Kaplan’s proposal

[Read the original](https://www.anthropic.com/research/measuring-capabilities-pacing-frontier#our-proposal)

1. Keep shared evals, transparency, and staged limits, backing loss up with metrics closer to real use.
2. Watch three extra areas: post-trained capability, evasion of oversight plus associated threat models, and how much AI accelerates AI R&D alongside remaining human control.
3. Loss may pick up recursive acceleration in base-model research, yet misses other paths and misalignment; using it solo only shifts investment elsewhere.
4. A layered package is needed, especially embedded evaluators with employee-like access for auditing.
5. A multi-day wait opens room for independent evaluation while leaving the evaluation work itself mandatory.
6. Kaplan closes by thanking OpenAI for bringing the issue into the open.

### Published chart data: all six panels, point by point
{: #figure-data}

The tables below transcribe all six panels—109 plotted markers in total—from the public webpage’s chart data (keeping cross-panel duplicates). Tooltip labels supply the months; decimal-year coordinates remain as published without mapping them to calendar days. The prose rounds values, whereas the raw chart data gives finer precision: 132.9/140.5 for 3.6/3.7 Sonnet, 127.3 for GPT-4o, 148.8 for o3, and 136.8 for GPT-4.5. Tooltip popups apply another round of rounding on the webpage.

#### Figure 1A | Anthropic loss over time (22 points)

Years 2022–2027; displayed y-axis ticks: 0.22, 0.24, 0.26, 0.28, 0.30, and 0.32.

| Model | Series | Tooltip month | Original x coordinate | Loss |
| --- | --- | --- | --- | --- |
| Claude 1 | Released record | 2023-03 | 2023.197 | 0.3133 |
| Claude 2 | Released record | 2023-07 | 2023.523 | 0.3079 |
| Claude 3 Opus | Released record | 2024-02 | 2024.162 | 0.2949 |
| 3.5 Sonnet | Released record | 2024-06 | 2024.457 | 0.2787 |
| 3.6 Sonnet | Released record | 2024-10 | 2024.775 | 0.2787 |
| 3.7 Sonnet | Released record | 2025-02 | 2025.134 | 0.2787 |
| Opus 4 | Released record | 2025-05 | 2025.378 | 0.2693 |
| Opus 4.1 | Released record | 2025-07 | 2025.572 | 0.2693 |
| Opus 4.5 | Released record | 2025-11 | 2025.882 | 0.2639 |
| Opus 4.6 | Released record | 2026-01 | 2026.063 | 0.2639 |
| Mythos Preview | Released record | 2026-04 | 2026.246 | 0.2503 |
| Fable 5 | Released record | 2026-06 | 2026.413 | 0.2502 |
| Fable 5.1 | Released record | 2026-08 | 2026.597 | 0.2481 |
| Opus 5.5 | Released record | 2026-09 | 2026.687 | 0.2429 |
| Fable 5.2 | Released record | 2026-09 | 2026.723 | 0.2367 |
| Sonnet 4.5 | Other released | 2025-09 | 2025.723 | 0.2697 |
| Opus 4.7 | Other released | 2026-04 | 2026.274 | 0.259 |
| Opus 4.8 | Other released | 2026-05 | 2026.378 | 0.2579 |
| Opus 5 | Other released | 2026-07 | 2026.539 | 0.2551 |
| Internal model Aug 2026 | Internal | 2026-08 | 2026.597 | 0.2381 |
| Internal model Sep 2026 | Internal | 2026-09 | 2026.731 | 0.2305 |
| Internal model Nov 2026 | Internal | 2026-11 | 2026.857 | 0.2246 |

#### Figure 1B | OpenAI loss over time (14 points)

Years 2022–2027; displayed y-axis ticks: 0.70, 0.75, 0.80, 0.85, 0.90, 0.95, and 1.00.

| Model | Series | Tooltip month | Original x coordinate | Loss |
| --- | --- | --- | --- | --- |
| GPT-3.5 | Released | 2022-03 | 2022.204 | 0.9865 |
| GPT-4 | Released | 2023-03 | 2023.203 | 0.9135 |
| GPT-4 Turbo | Released | 2023-11 | 2023.869 | 0.9095 |
| GPT-4o / o1 | Released | 2024-05 | 2024.37 | 0.9044 |
| GPT-4.5 | Released | 2025-02 | 2025.119 | 0.8765 |
| GPT-4.1 / o3 | Released | 2025-04 | 2025.286 | 0.9024 |
| GPT-5 / 5.1 | Released | 2025-08 | 2025.621 | 0.8933 |
| GPT-5.2 | Released | 2025-12 | 2025.952 | 0.8884 |
| GPT-5.3-Codex / 5.4 | Released | 2026-02 | 2026.119 | 0.8713 |
| GPT-5.5 | Released | 2026-04 | 2026.287 | 0.8483 |
| GPT-5.6 Sol | Released | 2026-07 | 2026.534 | 0.8283 |
| GPT-6 Astra | Released | 2026-09 | 2026.703 | 0.7833 |
| GPT-6.2 Astra | Released | 2026-11 | 2026.869 | 0.7613 |
| Unreleased model | Internal | 2026-11 | 2026.869 | 0.7324 |

#### Figure 2 | AECI over time (34 points)

Years 2023–2027; AECI ticks: 120, 130, 140, 150, 160, 170, 180, and 190.

| Model | Series | Tooltip month | Original x coordinate | AECI |
| --- | --- | --- | --- | --- |
| Claude 2 | Anthropic frontier | 2023-07 | 2023.523 | 117.0 |
| Claude 3 Opus | Anthropic frontier | 2024-02 | 2024.162 | 124.2 |
| 3.5 Sonnet | Anthropic frontier | 2024-06 | 2024.457 | 130.0 |
| 3.6 Sonnet | Anthropic frontier | 2024-10 | 2024.775 | 132.9 |
| 3.7 Sonnet | Anthropic frontier | 2025-02 | 2025.134 | 140.5 |
| Opus 4 | Anthropic frontier | 2025-05 | 2025.378 | 143.5 |
| Sonnet 4.5 | Anthropic frontier | 2025-09 | 2025.723 | 148.0 |
| Opus 4.5 | Anthropic frontier | 2025-11 | 2025.882 | 151.8 |
| Opus 4.6 | Anthropic frontier | 2026-01 | 2026.063 | 157.6 |
| Opus 4.7 | Anthropic frontier | 2026-04 | 2026.274 | 161.1 |
| Opus 4.8 | Anthropic frontier | 2026-05 | 2026.378 | 164.4 |
| Fable 5 | Anthropic frontier | 2026-06 | 2026.413 | 169.9 |
| Opus 5 | Anthropic frontier | 2026-07 | 2026.539 | 170.7 |
| Fable 5.1 | Anthropic frontier | 2026-08 | 2026.597 | 174.6 |
| Opus 5.5 | Anthropic frontier | 2026-09 | 2026.687 | 177.4 |
| Fable 5.2 | Anthropic frontier | 2026-09 | 2026.723 | 179.4 |
| GPT-4 | OpenAI frontier | 2023-06 | 2023.446 | 120.2 |
| GPT-4 Turbo | OpenAI frontier | 2023-11 | 2023.846 | 123.3 |
| GPT-4o | OpenAI frontier | 2024-05 | 2024.364 | 127.3 |
| o1-preview | OpenAI frontier | 2024-09 | 2024.698 | 134.4 |
| o1 | OpenAI frontier | 2024-12 | 2024.961 | 142.5 |
| o3 | OpenAI frontier | 2025-04 | 2025.287 | 148.8 |
| GPT-5 | OpenAI frontier | 2025-08 | 2025.597 | 151.6 |
| GPT-5.2 | OpenAI frontier | 2025-12 | 2025.942 | 156.4 |
| GPT-5.4 | OpenAI frontier | 2026-03 | 2026.172 | 160.2 |
| GPT-5.5 | OpenAI frontier | 2026-04 | 2026.307 | 162.6 |
| GPT-5.6 Sol | OpenAI frontier | 2026-07 | 2026.517 | 165.8 |
| GPT-6 Astra | OpenAI frontier | 2026-09 | 2026.671 | 173.6 |
| GPT-6.2 Astra | OpenAI frontier | 2026-11 | 2026.876 | 176.4 |
| Opus 4.1 (no thinking) | Other released | 2025-07 | 2025.572 | 139.4 |
| Mythos Preview | Other released | 2026-04 | 2026.246 | 168.0 |
| Internal model Aug 2026 | Internal | 2026-08 | 2026.597 | 175.8 |
| Internal model Sep 2026 | Internal | 2026-09 | 2026.731 | 181.8 |
| Internal model Nov 2026 | Internal | 2026-11 | 2026.857 | 186.3 |

#### Figure 3A | Anthropic loss versus AECI (20 points)

Loss drops from left to right, with ticks at 0.28, 0.26, 0.24, and 0.22; AECI ticks run 120–190 in steps of 10.

| Model | Series | Loss | AECI |
| --- | --- | --- | --- |
| Claude 3 Opus | Released frontier | 0.2949 | 124.2 |
| 3.5 Sonnet | Released frontier | 0.2787 | 130.0 |
| 3.6 Sonnet | Released frontier | 0.2787 | 132.9 |
| 3.7 Sonnet | Released frontier | 0.2787 | 140.5 |
| Opus 4 | Released frontier | 0.2693 | 143.5 |
| Sonnet 4.5 | Released frontier | 0.2697 | 148.0 |
| Opus 4.5 | Released frontier | 0.2639 | 151.8 |
| Opus 4.6 | Released frontier | 0.2639 | 157.6 |
| Opus 4.7 | Released frontier | 0.259 | 161.1 |
| Opus 4.8 | Released frontier | 0.2579 | 164.4 |
| Fable 5 | Released frontier | 0.2502 | 169.9 |
| Opus 5 | Released frontier | 0.2551 | 170.7 |
| Fable 5.1 | Released frontier | 0.2481 | 174.6 |
| Opus 5.5 | Released frontier | 0.2429 | 177.4 |
| Fable 5.2 | Released frontier | 0.2367 | 179.4 |
| Opus 4.1 (no thinking) | Other released | 0.2693 | 139.4 |
| Mythos Preview | Other released | 0.2503 | 168.0 |
| Internal model Aug 2026 | Internal | 0.2381 | 175.8 |
| Internal model Sep 2026 | Internal | 0.2305 | 181.8 |
| Internal model Nov 2026 | Internal | 0.2246 | 186.3 |

#### Figure 3B | OpenAI loss versus AECI (15 points)

Loss ticks: 0.95, 0.90, 0.85, 0.80, and 0.75. AECI ticks: 120–190 in steps of 10. The unreleased model carries a loss reference line with no AECI point.

| Model | Series | Loss | AECI |
| --- | --- | --- | --- |
| GPT-4 | Released frontier | 0.9135 | 120.2 |
| GPT-4 Turbo | Released frontier | 0.9095 | 123.3 |
| GPT-4o | Released frontier | 0.9044 | 127.3 |
| o1-preview | Released frontier | 0.9044 | 134.4 |
| o1 | Released frontier | 0.9044 | 142.5 |
| o3 | Released frontier | 0.9024 | 148.8 |
| GPT-5 | Released frontier | 0.8933 | 151.6 |
| GPT-5.2 | Released frontier | 0.8884 | 156.4 |
| GPT-5.4 | Released frontier | 0.8713 | 160.2 |
| GPT-5.5 | Released frontier | 0.8483 | 162.6 |
| GPT-5.6 Sol | Released frontier | 0.8283 | 165.8 |
| GPT-6 Astra | Released frontier | 0.7833 | 173.6 |
| GPT-6.2 Astra | Released frontier | 0.7613 | 176.4 |
| GPT-4.5 | Other released | 0.8765 | 136.8 |
| GPT-4.1 | Other released | 0.9024 | 137.0 |

#### Figure 4 | Automated audit (4 bars with error values)

Scores run 1–10; displayed ticks are 2.4, 2.6, 2.8, 3.0, 3.2, and 3.4. The error column reproduces the original `error` field from the chart data.

| Model | Original x position | Audit score | Original error |
| --- | --- | --- | --- |
| Haiku 5.5 | 1 | 3.19 | 0.045 |
| Sonnet 5.5 | 2 | 3.10 | 0.050 |
| Opus 5.5 | 3 | 2.79 | 0.045 |
| Fable 5.2 | 4 | 2.67 | 0.050 |

[Open the original four figures and captions](https://www.anthropic.com/research/measuring-capabilities-pacing-frontier#loss-and-eci-trends-over-time)
