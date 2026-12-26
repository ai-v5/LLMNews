---
permalink: /en/2026/11/15/801-no-second-run-rsi-pretraining/
title: "How did the 801 team use RSI when full pretraining was too costly to repeat routinely?"
date: 2026-11-15T15:21:00+08:00
summary: "The 801 team did not have the model retrain itself. It broke pretraining research into small loops it could test repeatedly. We examine six such loops, a 2.26× throughput gain in 256K data loading, the evaluation results and which artifacts are actually public."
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
translated_on: '2026-12-26'
source_sha256: 6143058bace84ad7dc43b53bc1b095667d3c974b9b2927381c820070e672716e
editorial_version: v2
last_modified_at: '2026-12-26'
---


**801’s most transferable lesson is that small experiments can be repeated even when a major training run cannot.** The team used agents to investigate faults, revise data and run short experiments. People decided which changes to carry into the main training run. Evidence from one round informed the next. That is the paper’s RSI-style loop, a different claim from a model autonomously upgrading itself.

SII and Xinxu AI report training their own 801-30B-A3B from random initialization with the Qwen3-30B-A3B architecture. It has 30B total parameters and activates about 3B per token. The main run lasted roughly three months and processed 11.8T tokens, which may include repeated data. Two earlier trials stopped at 1T and 3T tokens. “No second run” describes the prohibitive cost of routinely repeating the full main run. The team did start training more than once. [Technical report, Sections 1–2](https://arxiv.org/html/2611.10719v1)

## 1. What did the six loops change?

A minimal loop takes five steps: spot a problem → propose a change → test it at small scale → keep the evidence → decide the next step. The team selected feedback appropriate to each stage rather than directing every change with one overall score. The last column below answers why the next round does not start from scratch.

| Loop | Signal | What remains after verification |
| --- | --- | --- |
| Infrastructure debugging | Anomalous loss, gradients or MoE expert load | Reviewable logs, configuration differences, rerunnable diagnostics and records of repairs |
| Data debugging | Abrupt template changes, repetition or insufficient diversity in outputs | Problem examples, suspect sources and rules for filtering or revision |
| Training recipe | Stagnating base scores or unstable checkpoint rankings | Small-scale SFT, learning curves and results under different evaluation protocols |
| Classifier development | Labeling rules misclassify borderline cases | Misclassified examples, revised rules and repeat evaluation results |
| Site discovery | Too few high-quality sources in a domain | Verified candidate sites with reasons for acceptance or exclusion |
| Crawler coverage | Too little usable material collected from known good sites | Coverage gaps, changes to crawl strategy and follow-up results |

The first three loops turn anomalies or scores into actionable diagnostics. The other three turn work once based largely on experience into checkable results. The loops share context about the configuration tied to a checkpoint, what has been tried, and whether a failure came from a bad change or an experiment that never ran successfully. **The recursion occurs mainly in workflows and organizational memory.** The report does not show 801 modifying its training system or measure whether this generation made the next one better at improving training. [Report, Figure 2 and Sections 3–5](https://arxiv.org/html/2611.10719v1)

## 2. The strongest systems win: balancing DP work by attention cost

Two 256K packs with the exact same token count can cost very different amounts of compute. When documents have independent attention boundaries, all else equal, attention work tracks the sum of squared segment lengths. Considering only that term, one 256K segment and four 64K segments have the same number of tokens, but the first has four times the sum of squares. That factor applies only to attention work. MLP computation, communication and real kernel efficiency also affect step time.

Synchronous training waits for the slowest group. Packing solely by token count can leave other DP replicas waiting for the one that drew the costliest pack. The authors reassigned packs inside a bounded window to even out estimated cost across DP replicas. In a **256-GPU comparison at CP=4 and DP=64**, each DP replica processed one pack per microbatch, with sorting over eight global microbatches. Reported throughput rose from **1,126 to 2,543 TGS, about 2.26×**. This comparison concerns data loading at 256K under those data and parallelism settings. **It does not imply a 2.26× speedup for the full 11.8T-token run.**

Bigger windows come with tradeoffs. Document length may correlate with domain or difficulty, so broad length-based reordering can change the data mix at each step. The authors report similar smoothed loss trajectories and final benchmark differences within run-to-run variation. This does not guarantee equivalence for arbitrary datasets or windows. Rather than copying a window size blindly, track four numbers together when porting the trick: slowest DP replica time, overall throughput, sample order, and domain proportions. [Report, Section 7.1 and Figures 22–23](https://arxiv.org/html/2611.10719v1#S7.SS1)

An optimizer comparison in the trial runs offers more information than an overall ranking. With global load balancing and the configured data mix held fixed, at roughly 604B tokens: all-AdamW scored 45.60, Muon on expert matrices hit 47.89, and Muon on both expert and attention matrices reached 48.28. Local load balancing scored 48.52 in the same sweep, yet the team stuck with global balancing because it behaved more stably in internal training. The results suggest experiments to run. They do not identify a universally superior configuration across models and seeds. [Report, Section 7.2 and Table 5](https://arxiv.org/html/2611.10719v1#S7.SS2)

## 3. A flat base score can hide a better checkpoint

Pretraining metrics ask what a checkpoint knows right now. The team also wanted to know how much it could learn from the same small post-training budget. Those questions can rank checkpoints differently.

Figure 11 illustrates the point. Among the same checkpoints, 159k ranked first as a base model and dropped to third after Tiny-SFT, while 210k jumped from sixth to first. The rank reversal does not establish statistical significance, but selecting a checkpoint solely from the base table could send the next experiment in the wrong direction.

The authors relied on three probes:

1. **Tiny-SFT**: A fixed, lightweight supervised fine-tuning run that tests how readily a base checkpoint adapts. The paper uses 6.33B tokens without RL. “Tiny” is relative to full post-training and still entails cost.
2. **Learning curves.** Measure how quickly scores rise with more SFT budget as well as the initial score. For example, 801 initially trailed Qwen3-30B-A3B on BFCL, then overtook it under the reported training and evaluation protocol. A steeper curve need not persist on a new task or when extrapolated.
3. **Multiple evaluation protocols.** Changing how tasks are evaluated can reduce errors caused by a single prompt template or output format. The maximum score is the best observed under the tested protocols, which does not establish an upper bound on capability.

These measures help screen checkpoints and should be followed by independent validation. When scores sit close together, check repeatability under the same config first. When the same problems and prompts repeatedly guide recipe selection, reserve a separate evaluation for final use. [Report, Sections 4 and 8.4](https://arxiv.org/html/2611.10719v1#S4)

## 4. Agent-generated data: do not confuse volume with intake

The paper describes a production funnel of about **260,000 raw PRs → 220,000 executable tasks → 2 million candidate trajectories → 1.1 million verified trajectories, totaling over 100B tokens**. The project generated trajectories across nine agent frameworks. With additional sources, the authors report a 134B-token pool. The pool size establishes neither 134B tokens actually fed to the model nor 134B independent units of useful supervision. The final 256K stage comprised 200B tokens, with agentic data at 15%, or roughly 30B tokens by the stated mix. That is an estimate for one stage, distinct from measured ingestion across the main run.

The hard part is aligning task descriptions, execution environments and validation, and distinguishing passing a test from solving the intended problem. For training teams, **the data funnel deserves closer tracking than raw output volume**. Which tasks pass each gate, why are others rejected, how many trajectories are duplicates, and which unseen tasks improve after changing the mix? The paper provides no ablation sufficient to attribute the final benchmark gains to those trajectories alone. [Report, Sections 6–7](https://arxiv.org/html/2611.10719v1#S6)

## 5. Under which conditions does 801 outperform Qwen?

| Comparison | 801 result | Interpretation |
| --- | --- | --- |
| Three pretraining versions at equal token progress, mean of 22 tasks | At 1T, **47.78 → 51.96 → 56.83** | Later versions performed better at the same token count. Data, configuration and fixes changed together. The comparison isolates neither RSI nor an individual fix and does not establish equal GPU-hours. |
| Base versus base, mean of 13 tasks | **73.13**, versus **66.16** for Qwen3-30B-A3B and **76.67** for Qwen3.5-35B-A3B | On the reported base evaluations, 801 surpassed Qwen3-30B and trailed Qwen3.5-35B. |
| Same Tiny-SFT data, 13 general / 5 specialized tasks | General **81.34 vs 83.76**, specialized **28.70 vs 20.54**, against Qwen3.5-35B-A3B | The ranking depends on the task set. SimpleQA Verified accounts for about 55% of the specialized mean gap. 801 still leads on the remaining four-task mean. The report checked 8-gram overlap for SimpleQA, which cannot eliminate every contamination route. |
| Lightly SFT-tuned 801 versus vendor-released post-trained models, four agent tasks | Four-task mean **58.43**, highest in the table. KernelBench **77.60** | Post-training recipes differ. 801 leads individually only on KernelBench. Its SWE-bench Verified score of **68.95** trails Qwen3.6-35B-A3B at **71.65**. Recalculating without KernelBench gives **52.05** for 801 versus **53.24** for Flint. |

The defensible conclusion is that **801 performs well in specific base-model comparisons and on some adaptation tasks, especially KernelBench. The evidence establishes neither overall superiority to Qwen nor that RSI alone caused the lead.** Isolating RSI’s contribution would require at least comparing human-only tuning with human-agent loops from the same starting point and budget, tracking GPU-hours, human effort, time from anomaly to diagnosis and final held-out score. [Report, Tables 7–9](https://arxiv.org/html/2611.10719v1#S8)

## 6. What is open, and where reproduction stalls

As of November 15, 2026, the [official 801 repository](https://github.com/GAIR-NLP/801-30B#release) hosted the report, figures, and a README. Despite release plans in the paper, the README still listed base weights as pending. The project links to the [Tiny-SFT dataset card](https://huggingface.co/datasets/SII-GAIR-NLP/801-30B-A3B-tiny-sft-dataset), but access is restricted and we did not download it. We found no runnable production trainer, orchestration code for the six loops or complete evaluation scripts for the report. **Publishing a method and publishing a reproducible training system are separate releases.**

The related project [DataEvolve](https://github.com/GAIR-NLP/DataEvolve) does have an implementation to inspect. The 801 report says it inspired elements such as classifier development. In DataEvolve’s [pipeline.py](https://github.com/GAIR-NLP/DataEvolve/blob/1593baeea18c7f3459e46fbb2602ae8d1d50137b/pipeline.py), the code observes examples, uses history to design a new cleaning prompt, cleans a sample, calls a reviewer model for a score and diagnosis, and records the results for parent strategy selection in the next round. This shows a way to persist experience. A reviewer model’s score still needs validation as a measure of quality. DataEvolve is separate from 801’s production code. We inspected the code without executing it or reproducing experiments. [Report, Section 5.1](https://arxiv.org/html/2611.10719v1#S5.SS1)

## 7. Is this a first, and what can others learn?

The authors’ qualification matters. **To their knowledge, this is the first detailed public account of RSI-style loops spanning a complete frontier pretraining run.** Broader priority claims would be difficult to support. In August 2026, Hugging Face used agents to search pretraining data mixtures for a 2B VLM, pushing its composite metric from 58.8% to 62.8% for the best mix—covering one stage where training could be repeated during search. That work covered one stage where training could be repeated during the search. A LinkedIn report submitted in October also described loops in production machine learning. In its independent AutoResearch cohort, 28/100 pipelines beat the original baseline on the final holdout. Those tasks concerned ranking, content understanding and recommendation, distinct from frontier language-model pretraining from scratch. Earlier work already used feedback loops. 801 connects multiple loops to a single pretraining run that would be costly to repeat. [Hugging Face project](https://huggingfacem4-vlm-data-autoresearch.hf.space/), [LinkedIn paper](https://arxiv.org/html/2611.00384v1)

The practice I would adopt first is **keeping replayable experimental records**. Tie each alert to a checkpoint, code revision, configuration and data version. Use low-cost replay to test a specific hypothesis. Leave results, failure reasons and deployment conditions for the next round. Prove the workflow diagnoses problems faster on the same budget before handing it more decisions. 801 offers a promising way to organize training, while leaving that last evidentiary step open.

## 8. Does 801 qualify as RSI under the definition in our previous article?

**It supports limited RSI-style loops in the pretraining research system. Strong RSI remains unverified.** The answer depends on which system is supposed to improve itself. If that means the 801 model, the report does not show self-improvement. For the training team—people, agents, tools, and shared logs—some stages clearly carried one round’s changes into the next.

Apply the three questions from [our previous explainer, “What is RSI?”]({{ '/en/2026/11/15/recursive-self-improvement/' | relative_url }}) individually.

| Previous criterion | What 801 demonstrated | Assessment |
| --- | --- | --- |
| **1. What did it change?** | Data rules, training recipes, diagnostic workflows and team records changed alongside improvements to checkpoint scores. | **Persistent changes.** Agents helped change workflows. There is no evidence that the newly trained 801 weights took over improvement work. |
| **2. Did the change enter the next round?** | Revised rules, experimental records and failure reasons informed subsequent debugging, data processing and recipe iteration. | **Some local loops closed.** An updated human-agent workflow took over. 801 itself did not take over, and the team did not repeat the full pretraining run in a new cycle. |
| **3. Did it become better at improving under the same budget?** | The report compares training versions and local configurations, but does not compare old and new improvement systems on independent tasks from the same starting point under an equal budget. | **Unverified.** A rising training score or a faster loader in one stage cannot establish greater effectiveness in the next round of improvement. |

This also distinguishes 801 from the two previous examples. In **MASS**, the model with updated weights takes over subsequent workflow optimization, demonstrating a model-level handoff. **AIDE²** explicitly places the modified research assistant in an outer loop and asks whether it produces better successors more effectively. Its results remain inconclusive. 801’s handoff happens at the organizational level, and it reports neither of those two handoff experiments. Human approval is compatible with a limited loop. The missing evidence would let the updated improvement system take over and measure its efficiency on independent tasks.

Pushing the evidence further does not require rerunning 11.8T tokens. Freeze a set of previously unused faults and recipe problems. Start the old workflow and the new one—equipped with its accumulated logs, tools, and workflow updates—from the same state with identical time and compute budgets. Compare valid root-cause hit rates, net gains of accepted changes, human effort, and validation cost. That would distinguish **retaining experience** from **using that experience to make the next improvement more effective**. This is a proposed experiment. The 801 report has yet to provide its result.
