---
permalink: /en/2026/11/15/801-no-second-run-rsi-pretraining/
title: "How did 801 run RSI when pretraining had no second run?"
date: 2026-11-15T15:21:00+08:00
summary: "801 breaks a pretraining run too costly to repeat into six small, testable loops. Here is how the workflow works, where the 2.26× speedup in 256K data loading comes from, when 801 beats Qwen, and what is actually open."
last_modified_at: "2026-12-22"
section: explainer
label: "Pretraining and RSI"
tags: [RSI, pretraining, MoE, long context, training systems]
demo: false
sources:
  - title: "SII and Xinxu AI, No Second Run, arXiv v1 (submitted 2026-11-07)"
    url: "https://arxiv.org/html/2611.10719v1"
  - title: "801 project repository and release status"
    url: "https://github.com/GAIR-NLP/801-30B"
  - title: "Tiny-SFT dataset card"
    url: "https://huggingface.co/datasets/SII-GAIR-NLP/801-30B-A3B-tiny-sft-dataset"
  - title: "DataEvolve strategy iteration pipeline source"
    url: "https://github.com/GAIR-NLP/DataEvolve/blob/1593baeea18c7f3459e46fbb2602ae8d1d50137b/pipeline.py"
  - title: "Hugging Face automated research on data mixtures for a 2B VLM"
    url: "https://huggingfacem4-vlm-data-autoresearch.hf.space/"
  - title: "LinkedIn agentic training loops for production machine learning"
    url: "https://arxiv.org/html/2611.00384v1"
translated_on: "2026-12-22"
source_sha256: "4e9d19a2acb9c84b015acf65d5c43eeee88be5dfb50b20ceabe0b1a7ef2c8e89"
---

The most useful takeaway from 801 is not a model training a stronger version of itself. It is breaking a run you cannot repeat into small experiments you can. The team used agents to diagnose faults, revise data, and run short tests; engineers decided which changes entered the main run, and evidence from one round fed the next. That is the RSI-style loop described in the paper: the focus is the R&D workflow, not autonomous weight upgrades.

SII and Xinxu AI trained 801-30B-A3B from random initialization using the Qwen3-30B-A3B architecture: 30B total parameters, roughly 3B active per token. The main run lasted about three months and processed 11.8T tokens (including repeated data). Before starting it, the team ran two trial runs that stopped at 1T and 3T tokens. "No second run" means the full main run is too expensive to treat as a routine, repeatable experiment. [Technical report, Sections 1–2](https://arxiv.org/html/2611.10719v1)

## 1. What the six loops actually change

A minimal loop takes five steps: spot a problem → propose a change → test it at small scale → keep the evidence → decide the next step. Instead of steering everything off one headline score, 801 gave each stage feedback it could actually act on. The last column below answers why the next round does not start from scratch.

| Loop | Trigger signal | What stays after verification |
| --- | --- | --- |
| Infrastructure debugging | Anomalous loss, gradients, or MoE expert load | Reviewable logs, config diffs, rerunnable diagnostics, and repair records |
| Data debugging | Abrupt template shifts, repetition, or low diversity in outputs | Bad examples, suspect sources, and filtering or revision rules |
| Training recipe | Flat base scores or unstable checkpoint rankings | Small-scale SFT, learning curves, and multi-protocol evaluation results |
| Classifier development | Labeling rules misclassify borderline examples | Misclassified examples, revised rules, and re-evaluation results |
| Site discovery | Too few high-quality sources in a domain | Verified candidate sites with reasons for keeping or rejecting them |
| Crawler coverage | Too little usable content pulled from known good sites | Coverage gaps, crawl-strategy changes, and follow-up checks |

The first three loops turn anomalies and scores into actionable diagnostics; the last three turn work that used to rely on intuition into inspectable artifacts. All six share one context: which config matches which checkpoint, what was already tried, and whether a failure came from a bad idea or a broken run. The recursion lives mainly in workflows and organizational memory. The report neither shows 801 modifying its own training system nor measures whether this generation made the next better at improving training. [Report, Figure 2 and Sections 3–5](https://arxiv.org/html/2611.10719v1)

## 2. The strongest systems win: balancing DP work by attention cost

Two 256K packs with the exact same token count can cost very different amounts of compute. When documents have independent attention boundaries, all else equal, attention work tracks the sum of squared segment lengths. Looking at attention alone, one 256K segment and four 64K segments hold the same tokens, yet the first has 4× the sum of squares. Actual step time still depends on MLP work, communication, and kernel efficiency.

Synchronous training waits for the slowest group. Pack strictly by token count, and every DP replica stalls behind whichever one drew the heaviest pack. The authors reassigned packs inside a bounded window to even out estimated cost across DP replicas. In a 256-GPU test at CP=4 and DP=64—one pack per microbatch per DP replica, sorted across 8 global microbatches—throughput climbed from 1,126 to 2,543 TGS, roughly 2.26×. That 2.26× measures the data-loading stage under this 256K parallelism and data setup, flattening DP load skew; end-to-end speedup across the full 11.8T run has to be accounted for separately.

Bigger windows come with tradeoffs. Document length often correlates with domain and difficulty, so reordering across a wide window shifts the data mix seen on each step. In these runs, smoothed loss curves stayed close and final benchmark gaps fell inside run-to-run noise; other datasets or wider windows need fresh checks. Rather than copying a window size blindly, track four numbers together when porting the trick: slowest DP replica time, overall throughput, sample order, and domain proportions. [Report, Section 7.1 and Figures 22–23](https://arxiv.org/html/2611.10719v1#S7.SS1)

An optimizer test from the trial runs is also more instructive than a headline ranking. With global load balancing and the configured data mix held fixed, at roughly 604B tokens: all-AdamW scored 45.60, Muon on expert matrices hit 47.89, and Muon on both expert and attention matrices reached 48.28. Local load balancing scored 48.52 in the same sweep, yet the team stuck with global balancing because it behaved more stably in internal training. Numbers like these are great for prioritizing the next experiment; moving to another model or seed warrants a fresh small-scale check. [Report, Section 7.2 and Table 5](https://arxiv.org/html/2611.10719v1#S7.SS2)

## 3. A flat base score can hide a better checkpoint

Pretraining metrics ask what a checkpoint knows right now. The team also wanted to know how much it could learn from the same small post-training budget. Those two questions often produce different rankings.

Figure 11 makes the point clearly. Among the same checkpoints, 159k ranked first as a base model and dropped to third after Tiny-SFT, while 210k jumped from sixth to first. One rank flip is far from statistical significance, but it is warning enough: picking checkpoints strictly off the base table makes it easy to drop the best candidate for your next compute allocation.

The authors relied on three probes:

1. **Tiny-SFT**: A fixed, lightweight supervised fine-tuning run that tests how readily a base checkpoint adapts. The paper uses 6.33B tokens without RL. "Tiny" is relative to full post-training; it still costs real compute.
2. **Learning curves**: Track how fast scores climb as SFT budget grows, not just the starting point. On BFCL, 801 started behind Qwen3-30B-A3B and overtook it under the reported training and evaluation setup. On new tasks or larger budgets, the slope needs re-testing.
3. **Multiple evaluation protocols**: Test across several prompt templates and output formats to reduce single-protocol quirks. Taking the max captures the best score seen across the tested protocols.

These probes work well for screening checkpoints, followed by independent validation before launch. When scores sit close together, check repeatability under the same config first. And if the same prompts and tasks keep steering recipe choices, hold back a separate set strictly for final checks. [Report, Sections 4 and 8.4](https://arxiv.org/html/2611.10719v1#S4)

## 4. Agent-generated data: do not confuse volume with intake

The trajectory pipeline looks like this: roughly 260,000 raw PRs → 220,000 executable tasks → about 2 million candidate trajectories → roughly 1.1 million verified trajectories, totaling over 100B tokens. Trajectories came from nine agent frameworks; combined with other sources, the reported pool reached 134B tokens. Pool size is separate from what the model actually ingested and how much independent supervision it holds. Going by stage mix, the final 256K stage totaled 200B tokens with 15% agentic data, around 30B tokens. Actual ingestion across the full main run is not broken out in the report.

The hard engineering work is aligning task specs, execution environments, and verifiers—and separating "passed the tests" from "solved the right problem." Training teams should track the funnel, not raw volume: which task types clear each gate, why failures get rejected, how many trajectories are duplicates, and which unseen tasks improve when the mix changes. Without a standalone ablation for these trajectories, their exact share of the final benchmark gains remains unseparated. [Report, Sections 6–7](https://arxiv.org/html/2611.10719v1#S6)

## 5. When "beats Qwen" actually holds

| Comparison | 801 result | How to read it |
| --- | --- | --- |
| Three pretraining versions at equal progress (22-task mean) | At 1T: 47.78 → 51.96 → 56.83 | Newer versions scored higher at the same token count. Data, config, and fixes moved together, so this reflects whole-version progress; GPU-hours are also unmatched. |
| Base vs. base (13-task mean) | 73.13; Qwen3-30B-A3B at 66.16, Qwen3.5-35B-A3B at 76.67 | Ahead of Qwen3-30B and behind Qwen3.5-35B on this base suite. |
| Same Tiny-SFT data (13 general / 5 specialized tasks) | General 81.34 vs 83.76; specialized 28.70 vs 20.54 (vs. Qwen3.5-35B-A3B) | Mixed result. SimpleQA Verified accounts for about 55% of the specialized gap; dropping it leaves 801 ahead on the remaining four. The team ran 8-gram decontamination on SimpleQA, checking exact span overlap. |
| Lightly SFT-tuned 801 vs. vendor post-trained models (4 agent tasks) | Four-task mean 58.43 (top in table); KernelBench 77.60 | Post-training recipes differ. 801 ranks first individually only on KernelBench; SWE-bench Verified is 68.95, below Qwen3.6-35B-A3B at 71.65. Recalculated from the table without KernelBench, 801 scores 52.05 vs. Flint’s 53.24. |

So keep the conclusion as tight as the evidence: 801 is strong in specific base comparisons and adaptation tasks, KernelBench in particular. Claims that it beats Qwen across the board, or that RSI alone drove the lead, lack backing. Quantifying RSI’s share requires comparing human-only tuning against human-agent loops from the same start and budget, tracking GPU-hours, human effort, time from anomaly to diagnosis, and final held-out scores. [Report, Tables 7–9](https://arxiv.org/html/2611.10719v1#S8)

## 6. What is open, and where reproduction stalls

As of November 15, 2026, the [official 801 repository](https://github.com/GAIR-NLP/801-30B#release) hosted the report, figures, and a README. Despite release plans in the paper, the README still listed base weights as pending. The linked [Tiny-SFT dataset card](https://huggingface.co/datasets/SII-GAIR-NLP/801-30B-A3B-tiny-sft-dataset) is gated and was not downloaded. The repo also lacks a runnable 801 production trainer, orchestration code for the six loops, and full evaluation scripts. Publishing a method and shipping a reproducible training stack are two different releases.

You can read source code in a related project, [DataEvolve](https://github.com/GAIR-NLP/DataEvolve), which the 801 report cites as inspiration for pieces like classifier development. Reading [pipeline.py](https://github.com/GAIR-NLP/DataEvolve/blob/1593baeea18c7f3459e46fbb2602ae8d1d50137b/pipeline.py), the loop is straightforward: inspect samples → draft a new cleaning prompt from history → clean a sample → call a reviewer model for a score and diagnosis → log the result for selecting parent strategies in the next round. It shows a concrete way to persist experience, though reviewer scores still need checking against objective criteria. DataEvolve is also a separate project, distinct from 801’s production codebase. [Report, Section 5.1](https://arxiv.org/html/2611.10719v1#S5.SS1)

## 7. Is it a first, and what is worth borrowing?

Keep the authors’ own framing on "first": to their knowledge, this is the first detailed public account of RSI-style loops running across a full frontier pretraining run. Stronger claims fall apart quickly. In August 2026, Hugging Face used agents to search pretraining data mixtures for a 2B VLM, pushing its composite metric from 58.8% to 62.8% for the best mix—covering one stage where training could be repeated during search. LinkedIn’s October submission also described production ML loops, with 28/100 pipelines in its independent AutoResearch cohort beating the original baseline on the final holdout, though for ranking, content understanding, and recommendations rather than frontier LLM pretraining from scratch. Loops are nothing new; 801’s contribution is wiring several of them into a single frontier pretraining run that is hard to redo. [Hugging Face post](https://huggingfacem4-vlm-data-autoresearch.hf.space/), [LinkedIn paper](https://arxiv.org/html/2611.00384v1)

If you borrow one idea from 801, I would start with replayable experiment logs: bind every alert to a checkpoint, code revision, config, and data version, test one hypothesis via cheap replay, and carry the outcome, failure mode, and rollout criteria into the next round. Prove the workflow diagnoses problems faster on the same budget before handing it more decisions. 801 laid out a smart way to organize training; that final controlled comparison is the piece still missing.

## 8. By our previous post’s bar, is 801 RSI?

It qualifies as limited RSI-style loops inside a pretraining R&D system; strong RSI remains unproven. The answer hinges on who is doing the self-improving. For the 801 model itself, the report offers no evidence. For the training team—people, agents, tools, and shared logs—some stages clearly carried one round’s changes into the next.

Checking the three criteria from [our previous piece, "What is RSI?"]({{ '/en/2026/11/15/recursive-self-improvement/' | relative_url }}):

| Previous criterion | What 801 achieved | Verdict |
| --- | --- | --- |
| 1. What did it change? | Data rules, training recipes, diagnostic workflows, and shared team records changed, alongside higher-scoring checkpoints. | Persistent changes. Agents helped edit workflows, while the human-agent team kept ownership; no evidence shows newly trained 801 weights took over improvement. |
| 2. Did the change enter the next round? | Revised rules, experiment records, and failure reasons fed later debugging, data processing, and recipe iteration. | Some local loops closed. An updated human-agent workflow picked up the baton; the full pretraining run itself did not rerun in a loop. |
| 3. Did it get better at improving on the same budget? | The report compares training versions and local configs, lacking a same-start, equal-budget comparison of old vs. new improvement systems on independent tasks. | Unproven. Higher training scores or faster data loading cannot answer whether the next round improves faster. |

That separates 801 from the two cases in our last post. MASS hands subsequent workflow optimization to a model with updated weights—a model-level handoff. AIDE² puts its modified research assistant in an outer loop to test whether it produces better successors more efficiently, with results still inconclusive. 801’s handoff happens at the organizational workflow layer. Human approval sits fine inside a limited loop; the missing test is letting the updated improvement system take over and measuring its efficiency on independent tasks.

Pushing the evidence further does not require rerunning 11.8T tokens. Freeze a batch of faults and recipe issues never used during tuning. Start the old workflow and the new one—equipped with its accumulated logs, tools, and workflow updates—from the same state with identical time and compute budgets. Compare valid root-cause hit rates, net gains of accepted changes, human effort, and validation cost. That is what separates keeping experience from making the next improvement genuinely more effective.
