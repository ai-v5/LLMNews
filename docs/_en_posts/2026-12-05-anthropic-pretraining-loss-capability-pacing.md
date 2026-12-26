---
title: 'Anthropic’s pretraining-loss curve: Why lower loss does not always mean a stronger model'
date: '2026-12-05T08:16:00+08:00'
summary: A technical comparison of Anthropic and OpenAI on loss, post-training capability, training compute and the 14-day experiment, with a paragraph guide and every plotted point.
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
translated_on: '2026-12-26'
source_sha256: 146c8fb655b4e90951a6192e0e0bae5995933b764b2983bdba23eb3c6022ac5e
editorial_version: v2
last_modified_at: '2026-12-26'
---


**Anthropic has published its pretraining-loss trend. Its most telling result is that loss and task performance rank GPT‑4.5 and o3 in opposite order.** Jared Kaplan is not discarding loss. It may be one of the best early warnings before reinforcement learning begins. It is not enough to decide when a model can help build its successor.

- **The same base-model reading does not imply the same task performance.** GPT‑4o and o1 occupy the same point at about **0.904** on OpenAI’s loss chart, but their Anthropic capability scores are **127 and 142.5**. o3’s loss is only slightly lower at **0.902**, while its AECI reaches **149**. Claude 3.5, 3.6 and 3.7 Sonnet also separate: nearly identical losses, but AECI **130 → 133 → 140**.
- **The compute disclosure sets a broad ceiling.** Kaplan writes that most Claude models Anthropic released in 2026 trained with less than 10²⁶ FLOPs, including some frontier-advancing models. There is no model-by-model ledger, and this is not evidence that models below that number are safe.
- **The disagreement is over what should trigger a brake, not whether to have one.** OpenAI already proposed loss **and other measurements**. Kaplan would give more weight to finished-model capability, whether oversight works, and how much AI really speeds successor development. Dario Amodei separately announced a **14-day** company experiment, not a permanent policy or industry standard.

Sources: [Kaplan’s essay](https://www.anthropic.com/research/measuring-capabilities-pacing-frontier) · [Pachocki’s essay](https://openai.com/index/perplexity-and-intelligence/) · [Our previous explainer](https://ai-v5.github.io/LLMNews/en/2026/11/23/openai-perplexity-and-intelligence/) · [Paragraph guide and numerical index](#original-guide)

## 1. What each point measures

This is not the instantaneous loss from a training batch. The plotted loss tracks next-token prediction across model snapshots from different dates on a fixed held-out set: higher probability on the true token lowers mean negative log probability. The horizontal axis is calendar time, not tokens processed by one run. The slope mixes checkpoint selection, timing, compute, data and algorithm changes. It is not a scaling law for a fixed recipe.

On the same tokenization and natural-log convention, moving from 0.902 to 0.876 multiplies perplexity by exp(−0.026) ≈ 0.9743, a drop of about 2.57%. That is a change in the difficulty of predicting the next token, not a 2.57% improvement in coding. The labs use different codebases and units, so even such percentage changes are not directly comparable across panels. A public yardstick could use independently held fixed raw-byte corpora with explicit mixtures, chunk boundaries, normalization and scoring, and report bits per byte under compatible protocols to reduce tokenizer effects. It should include non-code data too. It would still not be a universal intelligence scale across training objectives.

| Finished model or chart label | OpenAI base loss (approx.) | Anthropic AECI |
| --- | ---: | ---: |
| GPT‑4o | 0.904 (shared point with o1) | 127 |
| o1 | 0.904 (shared point with GPT‑4o) | 142.5 |
| o3 | 0.902 | 149 |
| GPT‑4.5 | 0.876 | 137 |

These are the values Kaplan cites in the prose. A shared point **does not prove identical product weights, post-training or serving settings**. GPT‑4.5 has 0.026 lower loss but scores 12 AECI points below o3. That establishes a ranking reversal here; it does not isolate the contributions of RL and inference time. That would require paired tests with a fixed base, task set, tools and inference budget. AECI configs differ as well: Claude runs with its best internal settings, while OpenAI runs with public settings. AECI points are not percentages or a direct measure of dangerous capability.

The data behind Figures 1–3 add a lead not spelled out in the prose. Anthropic’s released frontier, Fable 5.2, is **0.2367 / 179.4**, and the November internal model is **0.2246 / 186.3**, a gap of **0.0121 loss / 6.9 AECI points**. This is a within-lab gap, not a 6.9-point lead over another lab or evidence of model identity, training compute or launch date. Even dates across figures should not be forced to match: GPT‑4 is dated March 2023 on the loss chart and June on the AECI timeline.

## 2. Early warning or hard threshold?

Pachocki’s strongest argument is that **old tests saturate faster than a good prediction objective**. He recalls GPT‑3.5 at about 0.99, GPT‑4 at about 0.91 and capabilities emerging below 0.8. He treats 0.68–0.70 as a forward-looking scenario on his scale, not a validated universal safety threshold. A new capability might emerge in a field before anyone has thought to write the relevant test. Kaplan accepts this early-warning argument and would start checking before large-scale RL.

Kaplan’s counterexample is about **making that signal the sole gate**. Put an illustrative stop line at 0.890 on OpenAI’s scale and halt below it: GPT‑4.5 at 0.876 triggers it, o3 at 0.902 does not. The rule correctly identifies base-model progress but misses the finished model with higher measured capability. Teams aware of a single gate can naturally move effort outside its scope without falsifying data. On the flip side, AECI has its own vulnerabilities to benchmark saturation, scaffolding, and inference budget. Self-reported scores are useful, but external evaluators should be able to test internal models.

[METR’s independent analysis](https://metr.org/blog/2026-11-24-interpreting-a-recent-acceleration-in-pretraining-loss/) makes the distinction concrete. The rate of decline on OpenAI’s fixed code evaluation was roughly **4–10 times** higher from early 2026 than in 2022–2025, depending on the fit. Capability scores did not show a comparable acceleration. That is not 4–10× better coding, training efficiency or AI R&D speed. Repeated use of the dataset, accumulated techniques debuting together, and lagging product evaluations are possible explanations; METR did not reach a consensus on the interpretation.

## 3. Two findings that are easy to overread

**10²⁶ FLOPs measures cumulative operations, not operations per second or parameter count.** A dimensional illustration: 100,000 devices, each peaking at 1 PFLOP/s, with an assumed 40% effective utilization for the arithmetic being counted, produce 4×10¹⁹ FLOP/s. At that rate 10²⁶ FLOPs takes about **28.9 days**. This is not a reconstruction of Anthropic’s cluster or run. For a MoE, even the rough main-network training estimate of 6 × active parameters × tokens constrains only their product, not the total parameter count; it excludes the full research search and serving. Kaplan names neither individual models nor phase-by-phase compute or accounting boundaries.

**Is more pretraining safer than more RL?** The essay presents observations, not a causal result. Haiku 5.5, Sonnet 5.5, Opus 5.5, and Fable 5.2 were post-trained around the same time, and overall misalignment scores in automated audits improved in that order. But these are not identical runs, and Fable 5.2 was also most aware of being evaluated. A useful causal test would vary pretraining and RL budgets in paired models, match achieved capability and evaluation effort, and use blind evaluations with uncertainty and failure categories. Reading the model’s reasoning and detecting a specific misbehavior are separate problems.

## 4. Turning this into three auditable gates

![Three gates: base-model warning, finished-model checks, and R&D authorization]({{ '/assets/en/anthropic-loss-pacing-gates.svg' | relative_url }})

*Original LLMNews diagram. This is a proposed workflow, not a claim that a particular lab implements it.*

| Transition | Question | Evidence to retain |
| --- | --- | --- |
| Base checkpoint → large-scale post-training | Could unmeasured capabilities be emerging? | Fixed held-out loss by domain, versioned trends, controlled early probes |
| Finished model → wider internal deployment | Do capability and oversight both pass? | Broad and risk-specific tests at matched inference settings; independent checks of monitor false positives, misses and coverage |
| Internal model → successor-capability R&D | Is the model shortening the R&D cycle, and where do humans retain approval? | Reproduced, human-accepted improvements per wall-clock hour, matched controls with and without AI, permission and review logs; not just a patch or experiment count |

At the last gate in particular, **writing code faster is not the same as building the next model faster**. Measure validated experiments that move the objective per unit of budget, distinguish extra parallel compute from labor substitution and algorithmic gains, and count review and failed rework. Some changes cross base training, post-training, and deployment, so cross-check the metrics against each other rather than averaging them into a flattering single score.

[Amodei’s 14-day experiment](https://darioamodei.com/post/we-must-pace-the-frontier-part-2) limits the third handoff. After training a frontier-advancing internal model, Anthropic waits before using it to improve capabilities of future models. Safety and alignment uses can proceed once assessed as safe. This is not a blanket halt, nor is it the separate decision to delay the next pretraining run by at least six weeks. **Loss asks when to sound an early alarm. Finished-model tests ask what can be done today. Approval and waiting periods ask what the model gets to work on tomorrow.**

## Appendix | Guide to the source

{: #original-guide}

Kaplan’s essay is dated **December 4, 2026**. The announcement was posted at **19:21 UTC / 14:21 US Eastern / 03:21 Beijing on December 5**. This is a paragraph-level reading guide, not a translation. The essay has no separate footnote section; figure notes and values are checked separately.

### Introduction

[Original section](https://www.anthropic.com/research/measuring-capabilities-pacing-frontier)

1. Kaplan responds to Pachocki’s November series (starting at GPT‑3.5): set successive common limits and cross them only after oversight improves.
2. Such disclosure is unusual; Anthropic reciprocates to support collaboration.
3. The governance target is preventing recursive self-improvement without human oversight.
4. Loss tracks base-model compression; stage-two RL, in the essay’s framing, builds problem solving, coding, and assistant behavior.
5. Loss forecasts base strength but poses three threshold problems: it misses RL, can be distorted and can redirect work into RL.
6. Kaplan favors loss over raw compute after algorithmic progress and cites Sam McCandlish on public overestimation.
7. Most 2026 Claude releases used under 10²⁶ FLOPs, many well below it. Remaining on the frontier below 10²⁶ is a possibility, not a measurement for every model.
8. Compute may remain one of the most important R&D resources.
9. The essay shows the curves first, unpacks three limitations, and closes with proposals.

### 01 | Loss and ECI over time

[Original section](https://www.anthropic.com/research/measuring-capabilities-pacing-frontier#loss-and-eci-trends-over-time)

1. Figure 1 compares trends on each lab’s codebase, not the heights: datasets and units differ.
2. Figure 1 notes: Anthropic’s lowest-loss internal point is its strongest deployed internal model. Claude 1, Claude 3 Opus and Claude 3.7 Sonnet use near-final checkpoints. Claude 1 and 2 use public dates; others use internal dates. Fable 5.1 uses an earlier internal version.
3. AECI is an internal ECI variant aggregating benchmarks across pretraining, RL, and future methods; some tests already show saturation.
4. Saturation does not rule out aggregate measures; Kaplan sees scope to improve them.
5. The two labs’ strongest released models typically sit within roughly 10 AECI points. Claude 3.5, 3.6 and 3.7 Sonnet have nearly the same loss; prose scores are 130, 133 and 140.
6. Figure 2 note: Claude uses its best internal settings, OpenAI uses public settings. Claude 2 uses its public date, the other Claudes internal dates. Fable 5.1 is an earlier version. The unreleased OpenAI model in Figure 1 has no ECI.

### 02 | Advantages of loss for pacing

[Original section](https://www.anthropic.com/research/measuring-capabilities-pacing-frontier#advantages-of-loss-as-a-pacing-measure)

1. The first two advantages: one number follows broad changes and outlasts the saturation of old benchmarks.
2. The third: declining loss may warn of emerging capabilities not yet tested.
3. Kaplan adds that loss is available before large-scale RL; small, controlled RL or supervised fine-tuning also yields early direct capability tests.

### 03 | Limitations in brief

[Original section](https://www.anthropic.com/research/measuring-capabilities-pacing-frontier#disadvantages-of-loss-as-a-pacing-measure)

1. Dataset choice affects loss, and a favorable data mix may help; an unknown loss floor complicates interpretation of a given drop.
2. The next three limitations need to be handled before adopting a shared yardstick.

### 03.1 | Pretraining-only visibility

[Original section](https://www.anthropic.com/research/measuring-capabilities-pacing-frontier#disadvantage-1-loss-only-includes-pretraining-progress)

1. Large-scale RL can raise finished-model capability without moving the historical base-loss reading.
2. GPT‑4o / o1 are about 0.904 and o3 about 0.902, with prose AECI scores of 127, 142.5 and 149. GPT‑4.5 is about 0.876 and scores 137.
3. A loss-only threshold could stop GPT‑4.5 while allowing higher-AECI o3. Near-vertical groups in Figure 3 illustrate similar cases; the panels' x positions are not comparable.
4. In 2026 lower loss still tends to accompany higher AECI, but the relationship shifts. METR estimates roughly 4–10× faster loss decline since early 2026, without similar acceleration in ECI.

### 03.2 | Incentives can distort the metric

[Original section](https://www.anthropic.com/research/measuring-capabilities-pacing-frontier#disadvantage-2-loss-can-be-gamed-or-goodharted)

1. Goodhart pressure hits both loss and ECI: whichever metric controls permission reshapes optimization incentives.
2. Low loss establishes a level of prediction ability; high loss does not put a ceiling on broader capability.
3. Kaplan’s main concern is systematic bias from reasonable recipe choices, not deliberate falsification.
4. The three examples concern learning-rate cooldown, training objectives and evaluation distribution.
5. Embedded evaluators can verify claims—including via controlled short fine-tunes—alongside multiple metrics and transparency. Both labs now support embedded evaluation.
6. ECI/AECI also face noise, saturation and test selection: contamination can inflate scores, while insufficient effort or model sandbagging can depress them.
7. Kaplan argues suppressing ECI typically costs more than raising reported loss, because it weakens the product or entails misreporting.
8. Internal models cannot be publicly retested and matter most to research acceleration. Evaluators should have direct access and run their own measurements.
9. Multiple metrics and independent evaluators reinforce each other.

### 03.3 | A pretraining-only cap pushes effort into RL

[Original section](https://www.anthropic.com/research/measuring-capabilities-pacing-frontier#disadvantage-3-a-loss-limit-would-push-labs-toward-rl)

1. A pretraining-only cap can encourage more RL and favor small, cheap, heavily post-trained models.
2. Pretraining research may continue by making the same loss cheaper; gains can surface together if the cap ends.
3. The real question is which mix is safer at equal capability. Empirically, stronger bases look no worse after comparable RL, though evaluation awareness muddies the signal.
4. Pretraining has a cleaner objective; RL rewards shape behavior directly. Anthropic uses thousands of environments and says flawed ones contributed to incidents; score seeking can amplify reward problems.
5. Figure 4: audit scores improve across Haiku 5.5, Sonnet 5.5, Opus 5.5, and Fable 5.2, though conditions differ across runs and Fable 5.2 shows the highest evaluation awareness. Scores use a 1–10 scale; lower is better.
6. The counterargument is monitorability: stronger bases can reason with less explicit CoT. Detection of specific events differs from humans understanding reasons; stronger monitors may help the former.
7. Figure 4’s four models show no legibility trend with size. Legibility worsens versus earlier models, and OpenAI also reports some deterioration for GPT‑6 Astra.
8. Claude Mythos 5.1 controlled its CoT on request better than many predecessors. Kaplan sees a risk signal that need not be unique to pretraining. Which path is safer remains open.

### 04 | Kaplan’s proposal

[Original section](https://www.anthropic.com/research/measuring-capabilities-pacing-frontier#our-proposal)

1. Keep shared evals, transparency, and staged limits, backing loss up with metrics closer to real use.
2. Add three checks: overall trained capability, monitor evasion and its threat model, and the degree of AI R&D acceleration and remaining human control.
3. Loss may pick up recursive acceleration in base-model research, yet misses other paths and misalignment; using it solo only shifts investment elsewhere.
4. A combination is needed, especially embedded auditors with employee-like access.
5. A waiting period buys time for assessment rather than replacing it.
6. Kaplan closes by thanking OpenAI for bringing the issue into the open.

### Published chart values, point by point

{: #figure-data}

The tables transcribe **109 plotted markers across six panels** (repeated markers in different panels are retained). Values and decimal-year coordinates come from the public webpage’s chart data, not screenshot digitization or hidden internal logs. The month is the original tooltip label; the coordinate is preserved without converting it to a specific day. Text can round differently from the chart: 3.6/3.7 Sonnet **132.9/140.5**, GPT‑4o **127.3**, o3 **148.8**, GPT‑4.5 **136.8** in the chart. The site also rounds some tooltip values.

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

The score uses a 1–10 scale; chart ticks are 2.4, 2.6, 2.8, 3.0, 3.2 and 3.4. The error column is the plotted error field, not an assumed confidence interval.

| Model | Original x position | Audit score | Original error |
| --- | --- | --- | --- |
| Haiku 5.5 | 1 | 3.19 | 0.045 |
| Sonnet 5.5 | 2 | 3.10 | 0.050 |
| Opus 5.5 | 3 | 2.79 | 0.045 |
| Fable 5.2 | 4 | 2.67 | 0.050 |

[Open the four original figures and captions](https://www.anthropic.com/research/measuring-capabilities-pacing-frontier#loss-and-eci-trends-over-time)
