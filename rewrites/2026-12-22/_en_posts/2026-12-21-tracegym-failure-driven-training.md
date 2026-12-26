---
title: "How should an agent learn from the tasks it got wrong?"
date: 2026-12-21 04:40:00 +0800
summary: "TraceGym recreates a terminal agent's failed decisions in fresh tasks. Where the 7.4-point gain comes from, what screening costs, and how to confirm it transfers."
last_modified_at: "2026-12-22"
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
permalink: /en/2026/12/21/tracegym-failure-driven-training/
translated_on: "2026-12-22"
source_sha256: "70969acbac470eff449eb53c3460737c0fefc9da8ee73292eb939b9c374dd239"
---

When a terminal agent fails a task, the usual response is a low score and nothing more. TraceGym takes a different approach: it turns the failure into a decision point the agent will meet again. If the learner treated "reading back what it just wrote" as verification, training swaps in a new task that forces the same choice between self-confirmation and independent checking. Back on the original Terminal-Bench 2.1, the authors report success rising from **48.8% to 56.2%**; on TerminalWorld-Verified, which played no part in task construction, it rises from **44.5% to 50.0%**. The second number is more telling, though the sample is still small.

## Don't replay the failed task—move the risky choice to a new one

![Practice generated from failure traces; sealed tasks used only for final acceptance]({{ '/assets/en/tracegym-failure-driven-training.svg' | relative_url }})

A run is split into observations, tool calls, environment feedback and final verification. A diagnoser walks back through the log looking for the judgment that went wrong, not the line that finally errored. It then writes the failure as transferable conditions: what evidence appears, which shortcut looks correct, and what genuinely independent verification would be.

Following [TraceGym v1 §3 and Appendix A](https://arxiv.org/html/2612.23755v1), the next step finds a task from a different source that can carry the same decision and places an information file in its workspace. In one example, the file contains a check that is easy to mistake for verification and also points to the real comparison data; the task's instructions and verifier stay unchanged. The learner then runs once, and a task is kept only if the environment works and the target mistake actually reappears. One failure log becomes a family of new practice tasks rather than a teacher-written solution.

Training has two stages: supervised fine-tuning on the learner's own verified trajectories, then GRPO comparing multiple outcomes on the same task. Groups that are all right or all wrong carry no within-group reward difference and teach nothing, so sampling naturally leans toward tasks the model sometimes solves. This stage decides what gets practiced and how much. "No teacher demonstrations" means no reference solution trajectories; a stronger hosted model still handles diagnosis, task selection and information-file generation.

## How much weight each piece of evidence carries

| Comparison | Terminal-Bench 2.1 | TerminalWorld-Verified | Meaning |
|---|---:|---:|---|
| Qwen3.6-27B initial model | 48.8% | 44.5% | Untrained |
| Same 225 source tasks, no information file | 51.9% | 47.0% | Key control for whether recreated decisions help |
| TraceGym-27B | 56.2% | 50.0% | Full method |

Per [paper §5](https://arxiv.org/html/2612.23755v1), the main Terminal-Bench result uses 89 tasks, five runs each, success judged by the verifier, with no reruns for timeouts or errors, and both models share the same evaluation harness. The ablation comes from a separate evaluation batch, and the initial model's single-run score itself ranges from 46.1% to 55.1%, so the point estimates alone don't isolate the information file's contribution.

The closest comparison is Tmax-27B: same base, same source pool, same protocol, scoring 50.3%, though training recipe and budget weren't fully matched. The approximate 95% interval on the difference reported on the [project page](https://bbsngg.github.io/tracegym/) crosses zero, so TraceGym's edge over it isn't established yet.

Task construction didn't reuse original tasks, but the original benchmark did shape what got practiced. Looking only at the first two diagnostic evaluation rounds, the 41 tasks that supplied failure evidence improved by **18.3 points**, the other 48 by **2.1 points**. The groups weren't randomly assigned, so the gap isn't a direct contamination estimate. The authors fixed the final checkpoint before seeing main-benchmark results rather than repeatedly picking weights against it; the exposure happened earlier, at task selection.

TerminalWorld-Verified has 200 tasks with one run each: 50.0% versus 44.5% is 100 versus 89 passes. To tell whether an 11-task net gain is stable, look at how success and failure swap on the same tasks and add seeds. A separate SWE-bench Verified comparison is 76.5% versus 76.5%, unchanged. For now this is an improvement in terminal workflows, without a matching jump in general coding.

## The compute bill: run the learner before training

The Appendix D funnel goes from 2,500 construction attempts to 1,946 runnable environments to 225 used in training. Screening costs **1,163 H200 GPU-hours**; the subsequent 27B training, including sampling, costs **1,455 H200 GPU-hours**. Of 2,618 GPU-hours in total, screening accounts for about **44%**, before hosted API and formal evaluation. Budgeting only for training GPUs badly underestimates environment validation.

On the systems side, track three queues separately: sandbox startup and tool waits, learner generation, and environment verification, each with retries and queueing tails. Adding GPUs to generation doesn't always help—if the verifier or sandbox is the bottleneck, more GPUs just mean more tasks in flight, not more accepted environments per hour. Before buying hardware, work out per model version and failure type how many GPU-hours, CPU core-hours and wall-clock hours it takes to produce one environment that passes verification and reproduces the target mistake.

## How to judge it before betting the next round on it

[Another preprint](https://arxiv.org/html/2612.18423v1) ran an extreme experiment: labels were random, and each round the searcher learned only whether a candidate beat the current model. After eight rounds the reused evaluation set rose from **48.93% to 57.13%** while an independent set stayed at chance. That study is separate from TraceGym, but it makes one point clear: even without seeing test samples, outcome feedback alone erodes an evaluation set's independence.

My suggestion is to split data three ways: a **diagnostic set** whose logs can be inspected freely, a **development set** for choosing recipes and stopping points, and a **sealed set** opened only after the base, learning rule and budget are locked. Split by task family, software version and tool interface rather than shuffling instances of the same task. Experimentally, compare original and recreated tasks from the same starting point with equal rollout budgets, plus a control of practice tasks matched for difficulty and count but not filtered for the target failure.

Report three numbers: the paired same-task success difference on the sealed set, the recurrence rate of the targeted error as judged by an independent verifier, and new accepted results per accelerator-hour (with CPU and API cost listed alongside). If only the diagnostic set jumps, keep it as a targeted fix; if the gain holds across task families and tools, then it's worth scaling up environment production.
