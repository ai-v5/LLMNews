---
title: "OpenAI's 14 Pretraining Loss Points: Reading the Chart in Perplexity and Intelligence"
permalink: /en/2026/11/23/openai-perplexity-and-intelligence/
date: 2026-11-23T10:34:00+08:00
summary: "From GPT-3.5 at 0.986 to an unnamed internal model at 0.732, reading OpenAI's fixed code-set curve, capability milestones, the 2027 research-acceleration scenario, and a proposed shared speed limit."
last_modified_at: "2026-12-22"
section: explainer
label: "Pretraining and AI evaluation"
tags: [OpenAI, Pretraining, Perplexity, Scaling Law, AI Safety]
demo: false
sources:
  - title: "Jakub Pachocki: Perplexity and Intelligence (2026-11-22)"
    url: "https://openai.com/index/perplexity-and-intelligence/"
  - title: "Original interactive chart: Base model log-perplexity"
    url: "https://openai.com/index/perplexity-and-intelligence/#base-model-log-perplexity"
  - title: "GPT-4 Technical Report"
    url: "https://arxiv.org/abs/2303.08774"
  - title: "OpenAI's Navier–Stokes work and experimental account"
    url: "https://openai.com/index/navier-stokes-solution/"
  - title: "Clay Mathematics Institute: Navier–Stokes announcement"
    url: "https://www.claymath.org/news/navier-stokes-announcement/"
  - title: "OpenAI: Research acceleration, the jagged frontier"
    url: "https://openai.com/index/research-acceleration-jagged-frontier/"
  - title: "OpenAI: How CoT monitorability changes over a model's lifecycle"
    url: "https://openai.com/safety-alignment/cot-monitorability-model-lifecycle/"
translated_on: "2026-12-22"
source_sha256: "97cc637b541e2ac390b9ecb9116e67213ea4b3be13e48db6a2ba91fa530265b3"
---

On November 22, 2026, OpenAI chief scientist Jakub Pachocki released a set of base-model measurements the company had tracked internally for years. On **the same held-out snapshot of internal code**, log-perplexity drops from 0.986 for GPT-3.5 to 0.761 for GPT-6.2 Astra, alongside an unnamed internal model at 0.732. He uses the time series to pose two broader questions: can pretraining metrics give early warning of capabilities we are not yet measuring, and could the industry agree on shared measurements to pause before pushing further until monitoring catches up? [Original article and chart](https://openai.com/index/perplexity-and-intelligence/)

Start by separating three distinct layers in the essay. The curve itself is an internal OpenAI measurement. The milestone annotations are the author's retrospective attribution. The 0.68–0.70 band and the year 2027 are scenario extrapolations marking, respectively, an unknown-capability window and a research-acceleration window the author wants watched. For training and eval teams, the practical takeaway is straightforward: pull predictive loss into your engineering loop as a leading signal, while keeping task evaluations and safety sign-off on their own tracks.

## 1. Reading the chart accurately: 13 connected points and one standalone internal model

The first three columns below come directly from `datasets.points` in the page's embedded Vega-Lite chart, at the same three-decimal precision shown in the tooltips. The x-axis records release or evaluation time at monthly resolution. A combined label corresponds to **a single point** on the chart; the post does not state whether paired products share the same underlying checkpoint. GPT-3.5's point sits in March 2022, distinct from ChatGPT's launch month. The anonymous internal model is plotted as a standalone square outside the main line, and the y-axis starts near 0.68, visually magnifying the later drop. The final column converts the values assuming natural logarithms, as an illustration; the original leaves both the log base and full scoring protocol undisclosed. [Interactive chart and tooltip data](https://openai.com/index/perplexity-and-intelligence/#base-model-log-perplexity) · [Original ChatGPT launch](https://openai.com/index/chatgpt/)

| Month shown | Base model or family label | log-PPL | Approx. PPL with natural logs | Milestone on original chart |
| --- | --- | ---: | ---: | --- |
| 2022-03 | GPT-3.5 | 0.986 | 2.680 | Fluent conversation |
| 2023-03 | GPT-4 | 0.913 | 2.492 | Reasoning before answering pays off |
| 2023-11 | GPT-4 Turbo | 0.909 | 2.482 | |
| 2024-05 | GPT-4o / o1 | 0.904 | 2.469 | |
| 2025-02 | GPT-4.5 | 0.876 | 2.401 | |
| 2025-04 | GPT-4.1 / o3 | 0.902 | 2.465 | |
| 2025-08 | GPT-5 / 5.1 | 0.893 | 2.442 | |
| 2025-12 | GPT-5.2 | 0.888 | 2.430 | |
| 2026-02 | GPT-5.3-Codex / 5.4 | 0.871 | 2.389 | A practically useful coding assistant |
| 2026-04 | GPT-5.5 | 0.848 | 2.335 | |
| 2026-07 | GPT-5.6 Sol | 0.828 | 2.289 | Expert-level cybersecurity, in the author's annotation |
| 2026-09 | GPT-6 Astra | 0.783 | 2.188 | |
| 2026-11 | GPT-6.2 Astra | 0.761 | 2.140 | Millennium mathematics problem breakthrough, in the author's annotation |
| 2026-11 | Anonymous internal model (separate point) | 0.732 | 2.079 | Unlabeled |

Three details tend to disappear in quick summaries:

- **The curve is non-monotonic.** GPT-4.5 sits at 0.876, while the GPT-4.1 / o3 point two months later lands 0.026 higher at 0.902. Those releases may come from different training lineages. Without matched conditions, joining every release chronologically tells a different story from tracing the best-so-far envelope; the uptick alone indicates neither a training failure nor a product ranking.
- **The 2026 drop is steep.** Over the 45 months from March 2022 (0.986) to December 2025 (0.888), the metric fell by 0.098. Over the next 11 months, through November 2026 (0.761), it dropped by 0.127. Among these selected points, the later segment genuinely moves faster. Because the two windows differ in length, the points were curated, and error bars are absent, projecting a future schedule or attributing the slope change to automation calls for matched data. [Original chart](https://openai.com/index/perplexity-and-intelligence/#base-model-log-perplexity)
- **0.732 is a measured point; 0.68–0.70 is a watch band.** The 0.732 internal model remains anonymous, with no disclosed link to a public release, math-project checkpoint, or architecture. Farther down, the shaded 0.68–0.70 band marked with a question mark holds zero measurements and no target date—it marks the unexplored zone the author wants readers paying attention to.

## 2. What loss actually measures: getting the token right is only half of it

Fix the tokenizer, document boundaries, and context rules, and treat every ground-truth token in the held-out corpus as the target. Under the standard natural-log negative log likelihood (NLL) convention:

```text
L = −(1/N) × Σᵢ ln qθ(xᵢ | available ground-truth prefix)
PPL = exp(L)
exp(−L) = geometric mean of probabilities assigned to the observed tokens
```

This is **teacher forcing**: when scoring position i, the model sees the real prefix, while free-running error accumulation lives in a separate evaluation. Even if two models nail every single top-1 prediction, one assigning 0.51 to the right token and the other assigning 0.95 end up with very different cross-entropy, because the log penalty hits low-probability ground truth hard. In engineering terms, PPL is the number of equiprobable choices matching the same average coding cost. A PPL of 2.14 reflects distribution sharpness across the whole vocabulary rather than picking strictly between two words, and its reciprocal measures something distinct from token accuracy. [Hugging Face on causal language model perplexity and windowing](https://huggingface.co/docs/transformers/en/perplexity)

Three conversions under natural logs put the deltas in perspective:

| Comparison | Change in log-PPL | Equivalent PPL change | Change in geometric mean probability of the observed token |
| --- | ---: | ---: | ---: |
| 0.986 → 0.761, GPT-3.5 to the end of the public line | −0.225 | −20.15% | +25.23% |
| 0.761 → 0.732, end of the public line to the anonymous point | −0.029 | −2.86% | +2.94% |
| 0.732 → 0.70 / 0.68, anonymous point to either edge of the hypothetical band | −0.032 / −0.052 | −3.15% / −5.07% | +3.25% / +5.34% |

The conversion follows `PPL_new/PPL_old = exp(L_new − L_old)`. The first row translates to roughly **0.325 bit/token** saved in ideal coding cost (0.225 divided by ln 2)—a compression metric, rather than a 20% or 25% gain in capability. Switching log bases rescales the loss linearly while leaving PPL unchanged once exponentiated with the matching base. Since the post omits its full scoring protocol, these numbers serve as unit conversions to anchor intuition. Keep historical charts separate too: [Figure 1 of the 2023 GPT-4 technical report](https://arxiv.org/pdf/2303.08774) uses bits per word on a snapshot, tokenization, and normalization scheme not aligned with the 2026 plot, so read each curve on its own axes.

### Why a predictor can also compress

If a model assigns probability q to a symbol, arithmetic coding and related schemes encode it in roughly −log₂q bits. When encoder and decoder share the same model and true prefix, better predictions yield shorter bitstreams. Learning to predict variable names, closing brackets, cross-file interface conventions, and longer semantic dependencies tends to shrink code length and build transferable structure at the same time. Footnote 1 draws a clean line: the "compressor" here is the predictive model generalizing to new examples, distinct from running gzip over the training set. Generalization on held-out data and memorization of training examples need separate checks, and any end-to-end archival budget that ships the model alongside the data has to count the model weights and encoder. [Original footnotes 1–2](https://openai.com/index/perplexity-and-intelligence/) · [DeepMind: Language Modeling Is Compression](https://deepmind.google/research/publications/39768/)

## 3. Why internal code instead of public benchmarks

Footnotes 3–4 note that OpenAI has primarily tracked code from its own repositories since GPT-3.5, and this chart uses a fixed held-out snapshot from it. Freezing the test set cuts drift across years and tracks fit against a single distribution; real internal code also carries structure that resists saturating public benchmarks. The post leaves out the snapshot's contents, size, language mix, tokenization, context length and stride, cross-document rules, deduplication policy, and error intervals. "Held out" rests on OpenAI's own description; outside readers have no way to check overlap with derived text or neighboring historical versions, or to rerun those base checkpoints.

GPT-2 and GPT-3 are omitted because of shifting training distributions. Given what they were trained on, modern internal code would skew their general capability picture; general text works better for comparing across those early eras. GPT-2 set strong perplexity on contemporary corpora and generated coherent paragraphs reliably, while GPT-3 introduced few-shot in-context learning—both appear here as historical context, without corresponding loss points in the table. By GPT-4, many older benchmarks were nearing saturation and modern tasks were tough to backport fairly to early models. That explains why the author relies on a long-running predictive metric alongside newer task benchmarks. [Original footnotes 3–4](https://openai.com/index/perplexity-and-intelligence/) · [GPT-2 paper](https://cdn.openai.com/better-language-models/language-models.pdf) · [GPT-3 paper](https://arxiv.org/abs/2005.14165)

Mixture weights are the quiet trap in any aggregate curve. Suppose logs and templates account for 90% of tokens and improve by 0.10 NLL, while the remaining 10% of rare, important code degrades by 0.20. Overall loss still drops by 0.07 even as the slice requiring cross-line or cross-file reasoning regresses. I would always keep stratified dashboards next to the headline number—broken down by language, length, rare tokens, context dependency, and source—so high-frequency boilerplate never masks regressions in hard regions.

## 4. A continuously falling base can produce stepped system capabilities

Pachocki boils the pipeline down to three stages: build compute, pretrain on large unstructured corpora, then elicit capabilities with prompts, SFT, and RL. Earlier he called the base an "alien mind" whose behavior is hard to read off its design. Here he notes that algorithmic progress is blurring those stage lines—midtraining, continued pretraining, and training with verifiable rewards no longer sit behind clean engineering walls. Swapping post-training and inference recipes on the same base can shift product behavior dramatically. The labeled chart points break down as follows:

| Capability label | What the author emphasizes | Scope and practical boundary |
| --- | --- | --- |
| GPT-3.5 / 0.986 | Strong enough to underpin early ChatGPT; the assistant also added instruction alignment and interaction design | Captures base support for dialogue; reliable instruction-following depended on post-training |
| GPT-4 / 0.913 | The author observed explicit reasoning improving answers, motivating dedicated reasoning training and elicitation later | Historical observation on this model line; teacher-forcing NLL on a frozen base stays independent of reasoning length |
| GPT-5.3-Codex / 5.4 / 0.871 | Coding moved from producing snippets to helping inside real engineering workflows | Code-set loss measures base prediction; end-to-end engineering success also draws on post-training, tools, environments, and regression tests |
| GPT-5.6 Sol / 0.828 | The chart flags a cybersecurity milestone here; the prose refers more broadly to shifts in cybersecurity and math below 0.8 | Describes an observed range; controlled evaluations leave a gap to arbitrary real-world environments |
| GPT-6.2 Astra label / 0.761 | Pairs the chart point with prose observations around 0.76 to mark an open-math breakthrough | Reflects a full multi-component system, with no one-to-one tie to a single public API call or the anonymous 0.732 point |

[Original capability annotations](https://openai.com/index/perplexity-and-intelligence/#base-model-log-perplexity) · [Early ChatGPT training description](https://openai.com/index/chatgpt/) · [An Alien Mind](https://openai.com/index/an-alien-mind/) · [GPT-5.6 System Card on capabilities and limits](https://deploymentsafety.openai.com/gpt-5-6)

These five entries are retrospective labels along a timeline, distinct from preregistered breakpoint experiments. Average token loss falls smoothly, yet real tasks often require every link in a chain to succeed. Take a quick example: if 30 independent required steps each improve from 0.90 to 0.95, end-to-end success leaps from 4.24% to 21.46%. Binary pass/fail grading accentuates the step even more. At the same time, genuine state shifts driven by new reasoning strategies, representations, or updates remain possible. Telling compounding gains apart from a true phase transition calls for multiple checkpoints in the same family, fixed elicitation recipes and budgets, continuous subskill scores next to final pass rates, error estimates across candidate thresholds, and prospective validation. [Study of measures of emergence](https://papers.neurips.cc/paper_files/paper/2023/hash/adc98a266f45005c403b8311ca7e8bd7-Abstract-Conference.html)

## 5. Mathematics at 0.761: splitting the bill across base model, RL, search, and verification

The essay notes that the team tested open math problems for over a year and only saw unprecedented results after moving to a model around 0.76, watching solutions to long-standing problems land back-to-back in the same thread. It is a striking first-hand observation, though without before-and-after pass rates on a fixed pool, denominators, exact model versions, or matched inference budgets, it leaves breakpoints, component contributions, and future solve probabilities unquantified. [Original article](https://openai.com/index/perplexity-and-intelligence/)

The September 8 [OpenAI technical account of Navier–Stokes](https://openai.com/index/navier-stokes-solution/) supplies far more engineering detail. The solving setup ran **an internal model stronger than the contemporary GPT-6 Astra**, applying large-scale RL on top of an earlier pretrained model and switching to a further-trained version mid-project. Humans refined the objectives while Codex summarized earlier partial results. The winning run spun up roughly **10,000 concurrent agents**, hit a result after about **88 hours**, and spent another **17 hours** using GPT-6 Astra on Lean formalization and verification. Navier–Stokes alone consumed roughly **2.7 million messages and 130 billion output tokens**; across multiple problems, totals reached **4.9 million messages and 300 billion output tokens**. Those figures count aggregate trajectory output, while prefill, failed requests, tool overhead, and idle capacity sit outside them—full compute requires separate FLOPs and accelerator-hour accounting. The public writeup also leaves unmapped how the constructing and checking models line up with individual points on the November chart.

Mathematically, OpenAI claims a finite-time singularity counterexample to Clay's original **formulation C (and says it covers D)**, under settings that **allow a smooth external force**. Keep that distinct from unforced fluid blow-up and from the separate unforced Euler result mentioned in the same writeup. Lean checking and the public paper supply concrete evidence, while external peer review, checking compliance with the original problem statement, and prize rules follow their own tracks. On September 11, Clay said the result appeared to solve the problem and would enter its standard review process; OpenAI said it would not claim the prize. That is the node the chart milestone points to. [Clay announcement](https://www.claymath.org/news/navier-stokes-announcement/) · [Prize rules](https://www.claymath.org/millennium-problems/rules/)

For performance attribution, plot two separate curves:

1. **Base quality curve.** Hold the held-out snapshot, weights, and scoring protocol fixed; measure average per-token prediction cost under teacher forcing.
2. **Task attainability curve.** Hold the base and post-training fixed; vary search budget, concurrency, verifiers, tool permissions, and wall time, plotting accuracy or cost to first success. Break out output tokens, device-hours, verification time, and human intervention per solved problem. When candidates are highly correlated, verifiers are noisy, or tasks saturate, throwing more search at the problem can stall.

The clean ablation pairs adjacent base checkpoints with matched SFT/RL, a fixed agent harness, and equal budgets, plotting success and cost separately—then sweeps RL on one base and search on one RL checkpoint. Public disclosures today confirm that a stronger full system broke new ground; isolating how much of that came from the drop in loss still waits on those controls.

That same September report adds an open-math comparison separating model strength from inference budget on one plot. At comparable relative inference compute (12.41 versus 12.97), the internal model scored roughly **38.2%** against **14.4%** for GPT-6 Astra. As the internal model's x-axis climbed from 2.59 to 93.27, its pass rate rose from roughly **26.2%** to **47.4%**. The x-axis uses normalized relative compute with standard-error bars, comparing the combined pretraining-plus-RL systems. [September open-math evaluation chart](https://openai.com/index/navier-stokes-solution/#astra-internal-model-open-math-problems)

An earlier, cleaner benchmark for this split is o1 on AIME 2024: one sample scored roughly **74%**, 64-sample consensus hit **83%**, and learned reranking across 1,000 samples reached **93%**. Each column buys accuracy with a very different inference strategy and cost—the 93% measures reranked search—while leaving the frozen base's teacher-forcing loss untouched. That illustrates why the author keeps an eye on pretraining loss while flagging the inference-time gains it skips. [OpenAI: Learning to Reason with LLMs](https://openai.com/index/learning-to-reason-with-llms/)

## 6. This is a time series, not a scaling law

OpenAI has studied internal-code loss publicly before; the new piece here is the **multi-generation time series**. Section 3 of the 2023 [GPT-4 technical report](https://arxiv.org/abs/2303.08774) shows what a proper scaling experiment looks like: aligned small runs spanning several known compute levels predicting a large model's final internal-code loss, paired with a separate limited HumanEval test. The 2026 chart puts dates on the x-axis instead of training FLOPs, omitting model size, data volume, training replicates, and error breakdowns under a single recipe.

For a fixed evaluation distribution P and prefix rule h, expected cross-entropy splits cleanly into two terms:

```text
L(Q) = H_P(X | h) + E_h[ KL(P(· | h) || Q(· | h)) ]
```

The first term is the inherent uncertainty of the true distribution given available context; the second is the residual the model has yet to fit. The post's fourth limitation highlights that real data carries irreducible uncertainty, so the actual entropy floor sits somewhere above 0 at an unknown level that shifts with finite context, corpus mix, and tokenization. Closer to a nonzero floor, **the same ΔLoss eats a larger fraction of the remaining reducible residual**. Treating small late-stage drops near the floor as outsized capability leaps is an empirical judgment the author adds beyond the equation itself.

A quick sensitivity check shows how violently an unknown floor swings compute estimates. Fix a recipe family where loss follows `L(C) = E + k·C^(−γ)` locally; the compute ratio to move from L₁ to L₂ is `[(L₁−E)/(L₂−E)]^(1/γ)`. Plug in L₁=0.75, L₂=0.70, and γ=0.15. If the floor E=0.50, compute grows roughly **4.4×**. Raise E to 0.65 and it jumps to **102×**. At E≥0.70, the target becomes at best asymptotic—or unreachable—under that curve. Those invented numbers show the order-of-magnitude leverage an unknown floor carries. [Chinchilla on compute-optimal modeling with an irreducible term](https://arxiv.org/abs/2203.15556)

By the same token, the steep back half of the public curve mixes more compute, better data, architectural changes, and training tweaks, while release selection filters which product points appear. Without matched budgets and data, 0.732 leaves GPU counts, tokens, training duration, and the year 0.70 arrives completely underdetermined. For cluster or algorithm A/B tests, keep three ledgers apart:

- **Tokens/s, MFU, and device-hours** on the same model: systems execution.
- **Tokens or FLOPs to equal quality**: sample and compute efficiency.
- **Wall time and accelerator-hours** to a target loss: overall iteration speed.

Running longer on a faster cluster and running fewer steps with a better algorithm can land on the exact same loss while pointing to opposite engineering decisions.

## 7. The 2027 scenario: pretraining research speeds up before full recursive self-improvement

Talk of AI self-improvement usually jumps straight to humans leaving the whole R&D loop. Pachocki argues that losing human oversight should be avoided, yet **progress can accelerate well before end-to-end automation once a single bottleneck clears**. The bottleneck he singles out is pretraining algorithm research. Open math supplies the analogy: capable systems may surface a cluster of simple, overlooked ideas at once. Pretraining differs because it lives on experiments—new attention layouts, update rules, or data mixes still have to clear replication, compute, measurement, and engineering trade-offs. "A wave of progress as early as 2027" is therefore the author's scenario, with no probability attached, no AGI timeline, and no fit derived from 0.68–0.70. He also expects AI to aid alignment and monitoring work, while worrying those efforts could fall behind the acceleration in pretraining. [Original article and footnote 5](https://openai.com/index/perplexity-and-intelligence/)

Looking at 2026 so far, the footnote credits long-term research and compute investment for most of the steep drop, with automation playing a smaller part—while noting meaningful AI design contributions in the latest models. The cited [Jagged Frontier report](https://openai.com/index/research-acceleration-jagged-frontier/#where-big-ideas-come-from) is a retrospective survey of idea provenance: researchers reported that Codex helped spot a pretraining insight on GPT-6.2 Astra and suggested modifying a human idea. Operational metrics look patchy too. On research tasks estimated to take a human 2–4 hours, internally judged autonomous success climbed from **23%** in March to **46%** in October, though coverage swung widely across monitoring runs, launching training, and writing inference-serving code. That documents uneven workflow adoption, stopping short of assigning a percentage share of the loss drop to AI.

To watch for a real inflection point, track three concrete numbers: what fraction of agent proposals deliver net loss gains in preregistered equal-budget replications; elapsed time and compute from proposal through queue, small run, replication, and scale-up; and net gain after subtracting experimentation and human review costs. Commits, run counts, and token burn measure activity—validated gains measure algorithmic progress.

## 8. Measure capability and monitorability on separate axes

Pachocki worries that reading a natural-language chain of thought (CoT) to spot risk will lose reliability as models get better at recognizing tests or training runs. **Evaluation awareness** describes behavior shifting when a model infers it is in a test rather than real deployment. **Training awareness** asks whether a model spots that an interaction and its feedback feed back into training and adjusts its behavior while watched. The essay frames both as risks to test experimentally rather than confirmed evasion by a named production model.

The linked lifecycle study tracks two proxies: task capability without explicit CoT, and control over visible CoT content. Across its sample, lower base perplexity often correlated with stronger performance without explicit CoT, though task structure, architecture, and post-training altered the trend, with exceptions such as sequential multistep tasks. Those proxies sit on a different scale from production miss rates or a PPL-indexed failure probability. Evaluation suites should measure **whether risky behavior is caught, whether intervention arrives in time, and whether critical actions and external evidence leave audit trails**, independently of how readable a rationale looks. Even when CoT helps, permission isolation, tool auditing, and hard stop mechanisms carry the safety load. [CoT lifecycle study](https://openai.com/safety-alignment/cot-monitorability-model-lifecycle/)

## 9. A shared speed limit: turning a warning band into an engineering mechanism

The post makes three arguments. First, publishing internal metrics informs competitors, yet shared safety evidence matters more; Pachocki links to Anthropic CEO Dario Amodei's essay on pacing development. Second, frontier models entering initial use should face shared evaluation protocols, red-team safety cases, and transparency standards. Third, the industry should set a common development ceiling anchored on **PPL alongside other metrics**, holding below it until meeting a **specific, verifiable milestone in understanding or monitoring**—such as a successor to CoT monitoring—before setting the next ceiling. [Pachocki's article](https://openai.com/index/perplexity-and-intelligence/) · [Amodei: We Must Pace the Frontier](https://darioamodei.com/post/we-must-pace-the-frontier)

**No number is attached to that first ceiling yet.** The 0.68–0.70 band serves as the author's warning window for unknown capabilities, carrying no statistical confidence level, model scope, trigger definition, auditor, enforcement power, response workflow, or stop-training clause. It stands as a proposal rather than an active cross-lab treaty, an OpenAI release rule, or law. The sharper question it puts on the table is what evidence teams must produce at each stage before advancing.

Four obstacles named in the post itself explain why a single number falls short as an enforcement rule:

| Obstacle | Practical consequence |
| --- | --- |
| Difficult cross-lab comparison | Training mixtures, held-out sets, tokenizers, and context lengths vary; labs reporting accurately can still be measuring different quantities. |
| Disconnect from actionable tasks | Strong average code prediction puts no cap on rare risks. If NLL jumps by 2 on a 0.1% slice, the average edges up by just 0.002 and gets swallowed by gains elsewhere. |
| Progress outside pretraining | At a fixed base score, RL, extended reasoning, search, tools, retrieval, and permissions reshape capabilities; product risk tests must hold those fixed or probe at high budgets. |
| Unknown entropy floor | Even on one corpus, absolute loss leaves remaining headroom unclear; moving a threshold across labs, families, and distributions is harder still. |

Put together, **the workable move is using PPL as one trigger for independent reassessment** rather than a pass/fail stamp. Crossing into a new band—or seeing capability and exposure metrics jump—triggers independent review, while staying outside that range still calls for independent safety checks. Separate decisions should govern a temporary sandbox, expanded full-time internal use, a public API, and open weights. A monitoring milestone needs inspectable outcomes specified upfront: risk conditions, blind-test misses and false positives, intervention latency, log coverage, permission tightening, accountability, and stopping mechanisms. OpenAI's separate staged safety-case writeup offers one reference point on the road to a shared standard. [Managing Frontier AI Risk](https://openai.com/index/managing-frontier-ai-risk/)

## 10. A practical protocol for training teams: two loss sets and two verification tracks

- **Keep one fixed anchor and one rolling blind test.** The fixed snapshot preserves long-horizon trend readability; rolling blind tests catch contamination, overfitting, and capability transfer. Break out code, natural text, math, and long context separately. Preregister weights and checkpoints, keep domain and tail slices, and bootstrap by document or repository so correlated tokens do not produce artificially tight confidence intervals. Publish hashes, eval code, and weighting rules, and use sealed third-party evaluations where examples stay private.
- **Report per-token cross-entropy within a shared tokenizer, and auditable bits-per-byte across tokenizers.** Start from identical reversibly encoded UTF-8 text, sum negative log probability along a specified deterministic tokenization, convert to bits, and divide by raw byte count—keeping Unicode character counts, log bases, and token counts clearly separated. Document BOS/EOS, context cap, window stride, cross-document boundaries, single-counting per position, and handling of lossy tokenization. A 4,096-token window spans very different amounts of source text across tokenizers. Note also that byte normalization scores a chosen tokenization path rather than summing across all possible tokenizations for marginal string likelihood, and leaves training-distribution differences intact. Real comparability comes from a pinned protocol, not a unit swap alone. [PPL scoring details](https://huggingface.co/docs/transformers/en/perplexity) · [Research on marginal likelihood across tokenizations](https://aclanthology.org/2023.acl-short.1/)
- **Extrapolate capability under control and verify safety independently.** Keep training versions, data isolation, post-training configs, and inference budgets traceable. Fit trends across multiple checkpoints, then validate prospectively on a held-out batch. Test risk and monitorability using independent examples, realistic permissions, and plausible worst-case budgets—even a smooth training curve still goes through that final gate.

These 14 published points bring measurable footing to a pretraining conversation usually driven by parameter counts and launch impressions. No universal loss threshold marks a new capability today, so the disciplined setup runs three tables side by side: **held-out loss for base progress, budget-matched task evaluations for capability, and independent monitoring and intervention tests for the decision to scale further.** When those three disagree, the gap tells you more than a smooth trend line.
