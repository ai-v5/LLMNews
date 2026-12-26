---
title: "Reading METR's R&D acceleration assessment: twice the rate of progress, and what can be attributed to AI"
permalink: /en/2026/11/06/metr-ai-rd-acceleration-evidence/
date: 2026-11-06T05:40:00+08:00
summary: "METR's assessment of Anthropic provides a strong signal that AI contributes to research. Growth rates, causal attribution, employee perceptions and risk thresholds answer different questions. We examine what the public evidence can establish."
section: explainer
label: "AI R&D evaluation"
tags: [METR, Anthropic, AI R&D, evaluation, causal inference]
demo: false
sources:
  - title: "METR: Independent Assessment of AI R&D Acceleration at Anthropic in October 2026"
    url: "https://metr.org/blog/2026-11-05-anthropic-ai-rd-acceleration-assessment/"
  - title: "METR: Review of the Risks from automated R&D section in Anthropic's Risk Report"
    url: "https://metr.org/blog/2026-11-05-rd-section-anthropic-risk-report-august-2026-review/"
  - title: "Epoch AI: ECI methodology"
    url: "https://epoch.ai/data/eci-documentation/methodology"
  - title: "Epoch AI: Updating the Epoch Capabilities Index methodology to use a Bayesian model"
    url: "https://epoch.ai/publications/eci-bayesian-methodology"
  - title: "METR: Early-2025 AI tools and experienced open-source developer productivity"
    url: "https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/"
translated_on: '2026-12-26'
source_sha256: 4870e00e06c5e4a2484ac1fd7620d975cc9b9b24240f8ca6236978bcc0f5d69d
editorial_version: v2
last_modified_at: '2026-12-26'
---


**Information cutoff: 05:40 Beijing time on November 6, 2026.** Our sources are two reports METR published on November 5 and public methodology documents from Epoch AI. The METR pages give publication dates without exact times. The assessment primarily covers research progress through October 2026, rather than experiments performed on November 5. We had no access to unpublished reports or internal data and did not independently recalculate AECI.

## The finding that merits attention

METR reports that since October 2025, Anthropic's rate of capability improvement on AECI was about **1.9 times its earlier rate, with a 95% confidence interval of 1.5–2.8 times**. Looking at what drove the acceleration as of October 2026, METR's team subjectively credited AI with most of it—perhaps around 80%. That is an attribution for that time, not AI's cumulative contribution over the previous year. The two claims rest on different evidence. METR notes that much of the key evidence was redacted, limiting independent scrutiny. Changing only the link function produced point estimates ranging from 1.1 to 2.9 times. This sensitivity range differs from the confidence interval above. [Original evaluation](https://metr.org/blog/2026-11-05-anthropic-ai-rd-acceleration-assessment/)

The report matters because we need to measure whether AI changes how quickly the next generation of AI is developed. **Observing faster progress, explaining its causes and predicting continued acceleration require three distinct inferences.** The formulas, examples and suggestions below are our analysis rather than additional METR experimental findings.

## Which quantity doubled?

Suppose a capability index previously rose by 10 points per year and now rises by 20. The slope ratio is 2. The same index increment now takes half as long. This alone does not imply:

- Whether a research project can run with half the headcount;
- Whether each engineer's effective output has doubled;
- Whether GPU cost per training run has dropped by half;
- Whether overall model intelligence, commercial value, or research quality has doubled.

An index's origin and units are conventions. Moving from 100 to 120 points does not establish a 20% increase in intelligence. Interpret changes on a consistent scale and definition.

Consider another easily confused case. If output previously tripled each year, compressing two years' progress into one would mean ninefold growth in a year, rather than sixfold. Exponential growth calls for comparing log growth rates. Slopes are directly comparable when a capability index changes approximately linearly over time. Define the vertical axis before discussing R&D acceleration.

This also explains why a useful AI tool cannot by itself demonstrate sustained acceleration in R&D. Shrinking one task from 10 hours to 2 raises that task's productivity level. Further growth in the research rate depends on experiment throughput, research judgment, available compute and the ability to turn findings into results.

## AECI and public ECI are separate indices

To understand AECI, start with the ECI approach it draws on. Epoch AI connects benchmarks on one capability scale. When a model takes several tests, its scores provide information about their relative difficulty. A statistical model jointly estimates model capability, test difficulty and each test's sensitivity to capability differences. Intuitively, a similar score on a harder exam generally signals greater ability. [ECI methodology](https://epoch.ai/data/eci-documentation/methodology)

This partly solves the problem of comparing new models after old tests approach their ceilings. It cannot resolve what the tests leave unmeasured. If most reward unambiguous answers, the index will more readily reflect gradable tasks than ambiguous requirements, cross-team collaboration or long-term maintenance. Aggregating more exams does not create evidence for untested abilities.

AECI is a related index Anthropic uses, and METR's report fits specific data from it. Public ECI leaderboard scores come from another dataset and cannot stand in for AECI; full replication requires matching model snapshots, test suite, scoring budgets, timestamps, and fitting method.

The distinction is particularly relevant this week. On November 4, Epoch AI published a Bayesian update to ECI, discussing difficulties with bootstrap uncertainty estimates in small samples and giving each benchmark its own noise parameter. Emilia Álvarez and Alexander Barry released public notes and code as inspectable statistical context. This public ECI update **does not establish** that METR refitted Anthropic's internal data using the same new method. [Epoch methodology update](https://epoch.ai/publications/eci-bayesian-methodology)

## The denominator for 80% is the acceleration, not all R&D

It is easy to retell “around 80%” as “AI does 80% of R&D” or even “AI autonomously produces 80% of innovations.” Both change the denominator.

Attributing acceleration to AI requires comparing progress with actual AI use against progress that might have occurred over the same period without it. The second trajectory is a counterfactual and cannot be observed directly like a published test score. Hiring, organizational changes, data improvements and tool adoption often happen together. A before-and-after comparison combines them.

Consider a fictional team that previously completed 10 qualifying experiments per month and now finishes 20. If expanded staffing alone would have produced 14 without AI, the AI-associated increment differs from the full 20 experiments. A qualifying experiment also differs from a useful discovery adopted in the next model. This example illustrates the causal quantities. It supplies no estimate of Anthropic's actual values.

An accurate account preserves both “METR's judgment” and its uncertainty. A subjective attribution cannot carry the precision of a randomized controlled experiment. For an internal team evaluation, record staffing, compute, task difficulty and acceptance quality alongside perceptions of speedup.

## One confidence interval cannot encompass every uncertainty

METR's interval accounts only for uncertainty in each model's AECI estimate. It excludes sampling uncertainty from the choice of models in the fit. Generally, a 95% confidence interval tells you how much an estimate moves given a fixed model, dataset, and resampling procedure. Other potential issues include:

- The benchmark suite favors tasks that are easy to verify.
- Old and new models receive different inference budgets.
- Model chronology depends on using public release or internal availability dates.
- The choice of historical reference period affects the comparison.
- The relationship between index growth and real research outcomes changes.

These reflect measurement choices, extrapolation and causal identification. Even a narrow interval can accompany a biased model specification. Sensitivity analysis across reasonable assumptions and confidence intervals under one specification serve different purposes. Look for both when reading a report.

For most readers, the question goes beyond the decimal difference between 1.9 and 2.0. **Would the direction survive different tests, date definitions and historical baselines? What additional evidence would a real business decision need?**

## Evaluator independence and public reproducibility are two axes

An independent evaluator can see enough data to reach an honest judgment while the public lacks access to reproduce it. Conversely, publishing many charts does not establish causal attribution.

Redactions neither refute the conclusion nor license guesswork. External readers should distinguish directly inspectable public measurements from a synthesis that relies on the evaluator's credibility. The latter can inform risk discussions with its uncertainty intact.

Another distinction is between triggering an early warning and a catastrophe having occurred. METR's second review the same day covered the August risk report, focusing mainly on models through July 15. It agreed those models posed low direct catastrophic risk from automated R&D as of July 15, while finding reasonable disagreement about whether an early-warning threshold had been crossed. Neither “no risk” nor “already out of control” captures that judgment. [Risk report review](https://metr.org/blog/2026-11-05-rd-section-anthropic-risk-report-august-2026-review/)

## Practical measurements for R&D teams

These suggestions follow from the measurement questions above. They do not describe any laboratory's internal practice.

**Measure delivery before activity.** Commits, lines of code, and generated experiment plans inflate easily. Closer to real progress are outputs meeting pre-agreed acceptance criteria, time from question to credible conclusion, and downstream replication and maintenance costs. Keep failed experiments and rework on the books.

**Split task effects from org effects.** Pick relatively independent, low-risk tasks and randomize them with and without AI, logging real elapsed time and blind quality ratings. Track team outputs over a longer period as well. The local experiment tests whether a task type speeds up. The longitudinal view shows whether gains survive collaboration and compute bottlenecks. Summing local gains cannot establish a company-wide multiplier.

**Separate perception from measurement.** In a 2025 randomized study, METR gave 246 tasks to 16 developers familiar with their own open-source repositories. The particular early AI tools increased completion time by about 19%, while participants perceived their benefits more optimistically. Results from those tools, tasks and dates cannot represent all present-day R&D. They illustrate why self-report should be checked against elapsed time. [Original study](https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/)

**Include the cost of mistakes.** Doubling experiments may deliver much smaller gains if erroneous conclusions enter training, reviews pile up or rollbacks increase. Report speed alongside correctness, review time, and recovery cost.

**Decide in advance what evidence will change the judgment.** Set acceptance criteria, controls and statistical windows before introducing a tool to limit retrospective selection of favorable periods. For risk warnings, specify in advance what tests and reviews a threshold crossing will trigger.

## Evidence still needed

Four follow-up pieces would move this forward most: aggregate data and methods open to independent review; consistent inference budgets and model timestamps; stronger causal identification linking changes in AI adoption to R&D output; and validation tying benchmark gains to reproducible research outcomes.

The report makes a stronger case for measuring AI feedback effects on R&D. Statistical definitions and causal evidence remain essential. The most defensible reading is that **R&D acceleration deserves testing with organization-level data. “Twice as fast,” “80%” and “fully autonomous research” remain separate claims.**
