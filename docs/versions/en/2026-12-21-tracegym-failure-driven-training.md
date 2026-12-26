---
title: "How should an agent learn from the tasks it got wrong?"
date: 2026-12-21 04:40:00 +0800
summary: "TraceGym recreates failed decisions in fresh terminal tasks. What the 7.4-point gain shows, what screening costs, and how to test transfer."
section: weekly
label: "Agent training and evaluation"
tags: [Reinforcement learning, Agents, Evaluation]
demo: false
sources:
  - title: "TraceGym v1"
    url: "https://arxiv.org/html/2612.23755v1"
  - title: "Illusion of Progress v1"
    url: "https://arxiv.org/html/2612.18423v1"
  - title: "TraceGym project page"
    url: "https://bbsngg.github.io/tracegym/"
permalink: /en/2026/12/21/tracegym-failure-driven-training/v1/
translated_on: "2026-12-21"
source_sha256: 0f84f3ad503526fe93c9f6a1afb472a109d8d7765d47253c0d92855e0ad968e2
layout: post
lang: en
version_of: /en/2026/12/21/tracegym-failure-driven-training/
alternate: /2026/12/21/tracegym-failure-driven-training/v1/
---

When a terminal agent fails, a team can give it a low score or identify a decision it will face again. TraceGym does the latter. If an agent mistakes reading back its own output for verification, practice on a different task can force a choice between self-confirmation and an independent check. The paper reports **48.8% to 56.2%** success on Terminal-Bench 2.1 and **44.5% to 50.0%** on TerminalWorld-Verified, which did not inform task construction. The latter is closer to the question we care about, but the evidence is less settled than the point estimates suggest.

## Move the decision, not the failed task

![From failure traces to practice, with a sealed set for final acceptance]({{ '/assets/en/tracegym-failure-driven-training.svg' | relative_url }})

A run contains observations, tool calls, environment responses, and a final check. A diagnostician reads the trace to find the mistaken decision, rather than the last line that reported an error. It describes the failure in transferable terms: what evidence appears, which shortcut looks plausible, and what would constitute an independent check.

[TraceGym v1 §3 and Appendix A](https://arxiv.org/html/2612.23755v1) select a task from a separate pool and add an information file. In one example, the file offers a plausible but circular check and points to the real comparison. The instructions and verifier are unchanged. A learner rollout checks that the environment works and that the intended mistake actually occurs. A failure trace becomes a new practice opportunity rather than a teacher-written solution.

The authors first fine-tune on the learner's own verifier-passing trajectories, then use GRPO to compare multiple attempts at a task. Here, groups that all pass or all fail provide no within-group reward contrast, so the schedule favors tasks the learner sometimes solves. This allocates practice; it does not create a second judge. No teacher demonstrations does not mean no stronger model: the authors use a hosted model to diagnose failures, select tasks, and generate the inserted files.

## What the 7.4-point gain establishes

| Arm | Terminal-Bench 2.1 | TerminalWorld-Verified | What it tests |
|---|---:|---:|---|
| Initial Qwen3.6-27B | 48.8% | 44.5% | No new training |
| Same 225 source tasks, no inserted file | 51.9% | 47.0% | Closest control for recreating the decision |
| TraceGym-27B | 56.2% | 50.0% | Full method |

The main Terminal-Bench evaluation in [§5](https://arxiv.org/html/2612.23755v1) used 89 tasks with five attempts each and the same evaluation harness for both models. Errors and timeouts counted as failures, without retries. Ablations came from a separate batch. The base model scored 46.1%–55.1% on individual trials, so the ablation point estimates do not settle the causal effect of the added files.

A second close comparison, Tmax-27B, scored 50.3% with the same base, source pool and evaluation protocol, but not a matched training recipe and budget. The [project page](https://bbsngg.github.io/tracegym/) reports an approximate 95% interval for the difference that crosses zero, so this does not establish a general advantage.

No benchmark tasks entered training directly, but this was not wholly blind. In the first two evaluation trials used for diagnosis, the 41 tasks that supplied failure evidence improved by **18.3 percentage points**, versus **2.1 points** for the other 48. Those were not randomly assigned groups, so subtracting them does not measure contamination. The final checkpoint was fixed before the main results were observed. Exposure happened earlier, when the benchmark helped define what to practice.

TerminalWorld-Verified used one attempt on each of 200 tasks. The 50.0% and 44.5% figures represent 100 and 89 successes. To assess that net difference, inspect paired task outcomes and add seeds rather than treating both proportions as independent samples. On a separate SWE-bench Verified comparison, both models scored 76.5%. So far this looks more like an improvement in terminal workflows than a general jump in coding ability.

## Screening spends accelerator time before training begins

Appendix D starts with 2,500 construction attempts, of which 1,946 ran successfully and 225 were ultimately retained for training. Screening used **1,163 H200-hours**; subsequent 27B training including sampling used **1,455 H200-hours**. Screening thus accounts for about **44%** of their 2,618-hour sum, excluding hosted API work and formal evaluation. These are allocated hours, not busy kernel time.

Instrument three queues separately: sandbox startup and tool waits, learner generation, and environment verification. Record retries and queue tails for each. Adding accelerators to generation when the verifier or sandbox is already backed up may raise in-flight work without raising accepted environments per hour. Size the pilot from accelerator-hours, CPU core-hours, and wall time per environment that both runs and reproduces the intended failure, stratified by model version and failure type. Raw token counts alone cannot do that job.

## Testing before committing another training budget

An [independent preprint](https://arxiv.org/html/2612.18423v1) supplies an extreme control: labels were random, and the searcher only learned whether each candidate beat the incumbent. After eight rounds, the reused set went from **48.93% to 57.13%**, but the independent set stayed around chance. This is not a TraceGym replication. Its 8.20-point rise cannot be subtracted from TraceGym's gain. It shows why access to scores alone can compromise a reused evaluation.

Keep three sets: **diagnosis** may expose logs; **development** may choose recipes and stopping points; **sealed acceptance** opens only after freezing the base model, learning rule, and budget. Split by task family, software version, and tool interface rather than shuffling near variants of one task. Match the starting checkpoint and rollout budget for original versus modified tasks; add an equally difficult arm with the same retained task count but no target-failure filter. Report three outcomes: paired success-rate change on the sealed set, recurrence of the targeted mistake under independent verification, and additional accepted results per accelerator-hour, with CPU and API costs alongside. If only diagnosis tasks improve, treat it as a targeted repair. Expand environment production only once the effect repeats across fresh task families and tools.

Evidence cutoff: December 21, 2026, Beijing time. Both sources are public preprints; this article does not report an independent rerun.
