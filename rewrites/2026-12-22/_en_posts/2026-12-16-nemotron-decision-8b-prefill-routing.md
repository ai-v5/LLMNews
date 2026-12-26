---
title: "Nemotron 3.5 Decision 8B: agent choices no longer need token-by-token decoding"
date: 2026-12-16T05:32:50+08:00
summary: "How single-pass option scoring, bidirectional reads and shared evidence work, and what the 18 ms figure on public leaderboards actually measures."
last_modified_at: "2026-12-22"
section: explainer
label: "Inference systems"
tags: [Agents, Inference]
demo: false
permalink: /en/2026/12/16/nemotron-decision-8b-prefill-routing/
translated_on: "2026-12-22"
source_sha256: "01718a17258673eca00b8fb912d31f0d9b5804566acd745925d3c7cde8fdbd79"
sources:
  - title: "NVIDIA technical blog"
    url: "https://developer.nvidia.com/blog/nvidia-nemotron-3-5-decision-brings-fast-accurate-decisions-to-ai-agents/"
  - title: "NVIDIA model card"
    url: "https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16"
---

On December 15, NVIDIA published a technical blog post and released the weights and model card for Nemotron 3.5 Decision 8B. The part worth paying attention to is the change in compute path.

Grading a ticket, picking one of three models, deciding whether a step needs human review: these are all multiple-choice questions. Asking a generator to write a paragraph and then parsing the answer out of it turns every one of them into a multi-step decode. Decision 8B replaces that with option scoring in a single forward pass. It suits frequent calls with small answer spaces; open-ended reasoning and granting an agent permission to act remain outside its job.

## 1. How one forward pass returns an answer

A request has two parts: the evidence, `state`, and a set of named `questions`. A question can ask for a binary choice, a classification over candidates, or an ordinal score.

According to the model card, the backbone is a dense Ministral 3 Transformer with bidirectional attention. The checkpoint descends from Nemotron-Labs-Diffusion-8B, but inference runs no diffusion iterations and generates no explanation text; it scores the candidates directly at a readout position.

The confidence it returns is uncalibrated. A score of 0.98 does not mean a 2% error rate in production.

![Data flows for evidence and questions in the two layouts]({{ '/assets/en/nemotron-decision-layouts.svg' | relative_url }})

The two modes differ in who can attend to whom. This is not a cache switch you can flip without affecting results:

| Mode | Attention and data flow | When to try it first |
| --- | --- | --- |
| Accuracy, the default | Each question is concatenated with the evidence into its own read; evidence and that question interact bidirectionally | The relevant part of a long input changes from question to question, or errors are costly |
| Throughput | Several questions share one read of the evidence; the evidence attends only to itself, and each question attends to the evidence and its own block, not to other questions | The same evidence feeds several lightweight judgments, and the mode has passed a per-question comparison |

Run the numbers: 2,048 tokens of evidence, eight questions in the same request, each taking 32 tokens including template and options. Ignoring special markers and batch splitting, separate reads come to 16,640 tokens and a shared read to 2,304. Input processing drops from about 7.22 copies to one.

That ratio is a ratio of input volume. Real throughput still pays for masking kernels, padding, batch allocation, weight reads and queuing, so it has to be measured. With a single question, the sharing benefit disappears.

Keep context lengths straight too. The model card's 131,072 tokens is the configured limit per read, templates and options included; the vLLM/SGLang examples on the card set the runtime limit to 32,768. Qualify how much the endpoint actually accepts against your deployed configuration.

## 2. What the 18 ms actually measures

The roughly 18 ms NVIDIA cites is the median latency on Decision Index on a single RTX PRO 6000, using NVFP4 in throughput mode. The model card also lists two leaderboard scores:

| Evaluation | Score | What not to extrapolate to |
| --- | ---: | --- |
| Artificial Analysis Decision Index v2.1, DeepInfra-hosted | 66 | AA general intelligence score, or closed-loop task completion |
| Hugging Face Decision Index 0.4.1 Full, one RTX PRO 6000 | 56.53 | A same-scale score on the other leaderboard, or BF16 performance |

Both are NVFP4 throughput-mode results. After spotting signs of training-data overlap, the HF leaderboard removed one private new-domain test and rescored the remaining items.

The AA breakdown is more telling: 95% accuracy on When2Call, 0% accuracy on HLE-MultiChoice v1.1, yet the latter still earns 48 index points. Index points and raw accuracy are on different scales and cannot be swapped. The numbers also show what this small model is good at: tool-call decisions. Hard knowledge questions are beyond it.

## 3. What it means for serving compute

The load shifts from multi-step decoding to forward passes for short decisions. For capacity planning, look first at evidence token count, the number of questions per piece of evidence and the concurrency shape; then compare NVFP4 and BF16 on data movement and latency at matched accuracy.

Two traps are easy to fall into. One question over a long log still pays to read the log, decode or no decode. Put the model in front of every tool call and its own queue becomes the new bottleneck. Size resources by qualified decisions per second and P95/P99, not decode tok/s.

I would start with ticket routing or tool selection that triggers no actions, not with authorization decisions. Run a paired comparison on the same candidate sets and evidence, with four arms: rules, the current generator, the small model in accuracy mode, and the small model in throughput mode. Record retries after misroutes, escalation rate, measured error in the low-confidence bins, and cost per thousand qualified decisions. Keep permissions and approvals for high-impact actions in independent deterministic rules; use the model's score only for routing or flagging for review.

The bar for shipping is simple: at the same error ceiling and throughput load, whole-task cost or tail latency has to actually fall before you count it as saved compute. What this generation of public material demonstrates is an execution path better suited to multiple-choice questions. How fast it runs inside a specific production agent has to be measured against your own load; 18 ms is the number under the leaderboard configuration.
