---
title: "Nemotron 3.5 Decision 8B: scoring agent choices without token-by-token decoding"
date: 2026-12-16T05:32:50+08:00
summary: "How single-pass readout and shared evidence work, what 18 ms measures, and how to test routing at matched quality."
section: explainer
label: "Inference systems"
tags: [Agents, Inference]
demo: false
permalink: /en/2026/12/16/nemotron-decision-8b-prefill-routing/v1/
translated_on: "2026-12-16"
source_sha256: d4ec7d3f507d28d421e4dfe6b0908fb98a1fbef3dce5418fb2aa4b5bd8972604
sources:
  - title: "NVIDIA technical blog"
    url: "https://developer.nvidia.com/blog/nvidia-nemotron-3-5-decision-brings-fast-accurate-decisions-to-ai-agents/"
  - title: "NVIDIA model card"
    url: "https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16"
layout: post
lang: en
version_of: /en/2026/12/16/nemotron-decision-8b-prefill-routing/
alternate: /2026/12/16/nemotron-decision-8b-prefill-routing/v1/
---

Evidence cutoff: December 16, 2026, 05:32 China Standard Time (UTC+8). The primary materials are NVIDIA's December 15 technical announcement, released weights and model card.

**The meaningful change is the compute path.** Ticket triage, picking one of three models, and deciding whether a step needs human review are bounded choices. Asking a generator to write a paragraph and parsing it makes each choice a decoding workload. Nemotron 3.5 Decision 8B replaces that part with option scoring in one forward pass. It fits frequent calls with small answer spaces; the evidence does not show that it replaces open-ended reasoning or authorizes an agent to act.

## 1. How one pass returns a decision

A request separates evidence, the `state`, from named `questions`. Questions may request a binary choice, candidate classification, or an ordinal score. The model card describes a dense Ministral 3 Transformer with bidirectional attention. The checkpoint descends from Nemotron-Labs-Diffusion-8B, but **serving does not run iterative diffusion or generate a textual explanation**. Candidate scores come from a readout position. A confidence of 0.98 is not a calibrated guarantee of a 2% error rate in production.

![Data flows for evidence and questions in the two layouts]({{ '/assets/en/nemotron-decision-layouts.svg' | relative_url }})

The modes alter **who can attend to whom**, rather than enabling a cache that preserves predictions:

| Mode | Attention and data flow | Good first trial |
| --- | --- | --- |
| Accuracy, the default | Read the evidence separately with each question; evidence and that question interact bidirectionally | Different questions need different evidence in a long input or errors are costly |
| Throughput | Read the evidence once for several questions; it attends only to itself, and each question attends to the evidence and its own block | Many lightweight judgments share evidence and pass a paired quality check |

Suppose a request has 2,048 evidence tokens and eight questions, each taking 32 tokens including its question formatting and options. Ignoring additional special markers and splitting, separate reads consume **16,640 input tokens**, versus **2,304** for the shared read. That 7.22:1 input ratio **is not a 7.22× measured speedup**: masking kernels, padding, batching, weight reads and queuing still matter. One question has no such sharing benefit. The model card's limit of 131,072 tokens is per read, including templates and options; the example vLLM/SGLang launches set a lower 32,768 runtime ceiling. Qualify the endpoint rather than assuming the checkpoint maximum.

## 2. What the 18 ms number measures

NVIDIA cites a median near 18 ms on one RTX PRO 6000 in Decision Index, testing NVFP4 in throughput mode. The model card lists:

| Evaluation | Score | What not to infer |
| --- | ---: | --- |
| Artificial Analysis Decision Index v2.1, DeepInfra-hosted | 66 | AA general intelligence or whole-agent task completion |
| Hugging Face Decision Index 0.4.1 Full, one RTX PRO 6000 | 56.53 | A directly comparable score on the other index, or BF16 performance |

Both evaluate NVFP4 throughput mode. The Hugging Face leaderboard dropped one private new-domain test after evidence of training-data overlap and rescaled the remaining results. AA reports 95% accuracy on When2Call, but 0% on HLE-MultiChoice v1.1 despite 48 index points for that component. Index points and raw accuracy are not interchangeable. A useful tool selector need not answer difficult knowledge questions.

## 3. What changes in the serving budget

Work shifts from multi-step decoding to forward passes for decisions. First size for **evidence tokens, questions sharing evidence and concurrent shapes**, then measure NVFP4 versus BF16 at matched quality. A single question over a long log still pays to read that log. A classifier placed before every call can become a new queue. Track accepted decisions per second and P95/P99 instead of decode tokens per second.

Start with ticket routing or non-executing tool selection, not authorization. On identical evidence and options, compare rules, the current generator, and both small-model modes. Record wrong-route rework, escalation rate, empirical error in low-confidence bins, and cost per thousand accepted decisions. Keep permissions and approval for high-impact actions in independent deterministic controls; the score can route or flag for review.

**Deployment criterion:** Count a saving only if whole-task cost or tail latency falls at the same load and error limit. The release demonstrates a different execution path for bounded choices; it does not promise 18 ms inside any production agent.
