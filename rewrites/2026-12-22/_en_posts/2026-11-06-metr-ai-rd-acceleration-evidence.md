---
title: "Assessing METR's Anthropic R&D report: reading the 2x slope and 80% attribution"
permalink: /en/2026/11/06/metr-ai-rd-acceleration-evidence/
date: 2026-11-06T05:40:00+08:00
summary: "METR reports Anthropic's AECI capability growth ran roughly 1.9x faster and subjectively credits AI with about 80% of the October 2026 acceleration. This piece separates growth slopes, causal attribution, perception, and risk thresholds to show what the public evidence supports and how teams can measure their own gains."
last_modified_at: "2026-12-22"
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
translated_on: "2026-12-22"
source_sha256: "a4da07445e3c7ebaa4e53f7f1a0945345b670bf8259f103c3b0c714519632dc1"
---

On November 5, 2026, METR published two reports (the pages give dates without exact timestamps) assessing R&D progress primarily through October 2026. Together with Epoch AI's public methodology docs, what follows breaks the headline numbers into judgments engineering teams can act on.

## Core finding: two numbers, two kinds of evidence

Start with the two headline figures. Since October 2025, Anthropic's capability growth rate on the AECI benchmark ran about 1.9 times its earlier pace (95% confidence interval: 1.5–2.8x). Looking at what drove the acceleration as of October 2026, METR's team subjectively credited AI with most of it—perhaps around 80%. That share is a snapshot judgment for October 2026, separate from AI's cumulative contribution over the prior year. [Original assessment](https://metr.org/blog/2026-11-05-anthropic-ai-rd-acceleration-assessment/)

The two numbers rest on very different evidence. The speedup comes from a benchmark fit; the attribution is a subjective team judgment. The report states plainly that much of the key evidence was redacted, making independent external review hard. Changing only the link function moves the point estimate across 1.1–2.9x. That range captures model-specification sensitivity, a separate layer of uncertainty from the 1.5–2.8x confidence interval.

The report is worth reading closely because we need real measurements of whether AI changes how fast the next generation of AI gets built. I split the reading into three steps: observing faster progress, explaining why it sped up, and predicting it will keep accelerating. Those are three distinct inferences. The formulas, examples, and measurement recommendations below come from this analysis, meant to help engineering teams read the numbers cleanly.

## A 2x slope cuts time to the same increment in half

A linear example makes the math clear. If a capability index used to climb 10 points a year and now climbs 20, the slope ratio is 2. Directly, that halves the time required to earn the same point gain. Before folding that 2x into a roadmap, verify four separate things:

- Whether a research project can run with half the headcount;
- Whether each engineer's effective output has doubled;
- Whether GPU cost per training run has dropped by half;
- Whether overall model intelligence, commercial value, or research quality has doubled.

An index's origin and units are conventions. Going from 100 to 120 points adds 20 points on the same scale and definition; calling that "20% more intelligence" misreads the zero point.

Exponential processes trip people up even more. If an output normally triples each year, compressing two years of progress into one yields 9x growth in a year—6x is the linear mistake. Compare log growth rates for exponential curves, and slopes only when a capability index moves roughly linearly over time. Before debating "R&D acceleration," nail down what is on the vertical axis.

Helpful point tools and sustained org-wide acceleration sit on different layers, too. Shrinking one task from 10 hours to 2 raises that task's productivity level. Keeping the overall R&D slope rising also takes experiment throughput, research judgment, compute supply, and converting findings into shipped results.

## AECI and public ECI are two different indices

AECI borrows its approach from Epoch AI's ECI. ECI puts multiple benchmarks onto a single capability scale: when one model runs several tests, its scores anchor their relative difficulty. A statistical model jointly estimates model capability, test difficulty, and each test's sensitivity to capability gaps. The intuition is simple—matching a score on a harder exam signals stronger capability. [ECI methodology](https://epoch.ai/data/eci-documentation/methodology)

That eases comparisons after older benchmarks saturate, while leaving the measurement ceiling tied to the tests themselves. If tests reward unambiguous answers, the composite score tracks gradable tasks, leaving ambiguous specs, cross-team coordination, and long-term maintenance out of view. Combining more exams into one score produces zero evidence for skills left untested.

AECI is a related index Anthropic uses, and METR's report fits specific data from it. Public ECI leaderboard scores come from another dataset and cannot stand in for AECI; full replication requires matching model snapshots, test suite, scoring budgets, timestamps, and fitting method.

That matters even more after November 4. On that day Epoch AI published a Bayesian methodology update for ECI, addressing small-sample issues with bootstrap uncertainty estimates and giving each benchmark its own noise parameter. Emilia Álvarez and Alexander Barry released public notes and code as inspectable statistical context. That update covers public ECI; METR's fit on Anthropic's internal data runs on a separate pipeline. [Epoch methodology update](https://epoch.ai/publications/eci-bayesian-methodology)

## The denominator for 80% is the acceleration, not all R&D

"Around 80%" mutates fast in retelling—into "AI does 80% of R&D," or even "AI autonomously produces 80% of innovations." Every version swaps the denominator.

Attributing acceleration to AI requires comparing the actual trajectory with AI against the counterfactual trajectory that would have played out over the same window without it. We observe the actual path; the counterfactual stays hidden. Hiring, org shifts, data improvements, and tool rollouts tend to land together, so a simple before-and-after check lumps them all onto AI.

A fictional team makes the denominator obvious. Say a team used to finish 10 qualifying experiments a month and now completes 20. If headcount growth alone would have pushed output to 14 without AI, then the AI-linked gain is the slice above 14—a completely different ledger from all 20 experiments. Even then, qualifying experiments sit one filter short of useful discoveries adopted into the next model.

In retelling these numbers, I keep both "METR's judgment" and the uncertainty attached, reserving randomized-trial precision for actual randomized trials. I apply the same rule internally: skip asking engineers only how many times faster they feel. Track headcount, compute, task difficulty, and acceptance quality alongside speed.

## 1.5–2.8x covers only one layer of uncertainty

METR's 95% confidence interval reflects only uncertainty in each individual model's AECI estimate; it leaves out sampling variation from which models entered the fit. Generally, a 95% confidence interval tells you how much an estimate moves given a fixed model, dataset, and resampling procedure. Five other error sources sit outside it:

- Benchmark suites tilted toward easily verified tasks;
- Different inference budgets across older and newer models;
- Ordering timelines by public release dates versus internal availability dates;
- Choosing which historical window serves as the baseline;
- Shifts in how index gains translate into real research outcomes.

Those are measurement-design, extrapolation, and causal-identification problems. Even a tight interval shifts as a whole when the model specification carries bias. Reading reports like this, I look for two numbers together: the confidence interval under a single spec, and sensitivity ranges across reasonable assumptions. Memorizing 1.9 alone invites misreading.

For practicing engineers, arguing over 1.9 versus 2.0 buys very little. Two checks actually pay off: does the direction hold when you swap benchmarks, date definitions, and historical baselines? And what evidence gap still sits between this report and a real business call?

## Evaluator independence and public reproducibility are two axes

Neither axis replaces the other. An independent evaluator can inspect enough data to form an honest judgment while the public lacks access to reproduce it; conversely, publishing stacks of charts still leaves causal attribution to prove separately.

Redactions neither refute the conclusion nor license guesswork. I split materials like this into two layers: public measurements anyone can check directly, and synthesis judgments that rely on the evaluator's credibility. Use the second layer in risk discussions, keeping its uncertainty intact rather than letting retellings quietly promote it to established fact.

Another boundary separates triggering an early warning from an actual catastrophe. METR's second review the same day covered the August risk report, focusing mainly on models through July 15. It agreed direct catastrophic risk from automated R&D was low for those models, while noting reasonable disagreement over whether an early-warning threshold had been crossed. Keep both halves intact—"zero risk" and "out of control" both distort what the review says. [Risk report review](https://metr.org/blog/2026-11-05-rd-section-anthropic-risk-report-august-2026-review/)

## Practical measurements for R&D teams

Turning these measurement issues into practice inside your own team, I'd set up five rules:

**Measure delivery before activity.** Commits, lines of code, and generated experiment plans inflate easily. Closer to real progress are outputs meeting pre-agreed acceptance criteria, time from question to credible conclusion, and downstream replication and maintenance costs. Keep failed experiments and rework on the books.

**Split task effects from org effects.** Pick relatively independent, low-risk tasks and randomize them with and without AI, logging real elapsed time and blind quality ratings. Track team-level output over a longer window in parallel. Local trials test whether a task speeds up; longitudinal tracking shows whether gains survive collaboration and compute bottlenecks. Measure company-wide multipliers at the org level, because local gains rarely add up linearly.

**Separate perception from measurement.** In a 2025 randomized study, METR gave 246 tasks to 16 developers familiar with their own open-source repositories. Those early AI tools increased completion time by about 19%, yet participants felt more optimistic about the tools' benefits. Those figures come from that 2025 batch of early tools and specific open-source tasks, and the lesson that carries across cycles is straightforward: cross-check self-reports against wall-clock time. [Original study](https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/)

**Price the cost of mistakes.** Doubling experiments looks impressive on paper, until bad conclusions leak into training pipelines, reviews back up, and rollbacks pile up—shrinking net gains fast. Report speed alongside correctness, review time, and recovery cost.

**Set the criteria before looking at results.** Lock acceptance bars, controls, and statistical windows before rolling out a tool so nobody cherry-picks the best quarter later. Risk warnings follow the same rule: write down which extra tests and reviews fire when a threshold gets crossed, before the numbers arrive.

## Evidence still needed

Four follow-up pieces would move this forward most: aggregate data and methods open to independent review; consistent inference budgets and model timestamps; stronger causal identification linking changes in AI adoption to R&D output; and validation tying benchmark gains to reproducible research outcomes.

This report puts one point squarely on the table: measuring AI's feedback loop into R&D is unavoidable now, while statistical definitions and causal evidence remain the hard bar. Stated plainly: AI R&D acceleration has reached the point where it demands organization-level data testing; "2x," "80%," and "fully autonomous research" are three separate claims that belong on separate ledgers.
