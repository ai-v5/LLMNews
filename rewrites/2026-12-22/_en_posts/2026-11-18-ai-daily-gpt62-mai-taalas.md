---
permalink: /en/2026/11/18/ai-daily-gpt62-mai-taalas/
title: "AI Daily | GPT‑6.2 and MAI Code 2 launch the same day, AMD closes Taalas deal"
date: 2026-11-18T07:19:00+08:00
summary: "OpenAI and Microsoft push agent model competition to cost per task. AMD completes its specialized inference chip acquisition, NVIDIA confirms Rubin shipments, and Horizon opens to early research users."
last_modified_at: "2026-12-22"
section: daily
label: "AI news"
tags: [models, agents, inference chips, supercomputing, evaluation]
demo: false
sources:
  - title: "OpenAI on GPT‑6.2 Astra and Sol"
    url: "https://openai.com/index/introducing-gpt-6-2-astra-sol/"
  - title: "Microsoft on MAI Code 2 and Code 2 Flash"
    url: "https://microsoft.ai/news/introducing-mai-code-2-and-mai-code-2-flash/"
  - title: "AMD announces completion of Taalas acquisition"
    url: "https://newsroom.amd.com/news/amd-completes-acquisition-taalas-advance-ai-inference-innovation/"
  - title: "NVIDIA fiscal third-quarter 2027 results"
    url: "https://nvidianews.nvidia.com/news/nvidia-announces-financial-results-for-third-quarter-fiscal-2027"
  - title: "UT Austin opens Horizon to early users"
    url: "https://news.utexas.edu/2026/11/17/horizon-opens-to-early-users-americas-most-powerful-academic-supercomputer-begins-serving-science/"
  - title: "Google on free access and new features for Gemini Tasks"
    url: "https://blog.google/innovation-and-ai/products/gemini-app/tasks-in-gemini-free-new-features/"
  - title: "Sakana AI introduces JFinBench"
    url: "https://sakana.ai/jfinbench/"
translated_on: "2026-12-22"
source_sha256: "02cac3b54e0ee7cd6ef6d7df865dafe44cf282e6cc60cbf46fbdafe4b98f7550"
---

Two threads tie today’s updates together. On the model side, vendors are now pricing competition around the cost of finishing a task. On the hardware side, the race is over who can shoulder those workloads economically over the long run. This roundup covers roughly 24 hours through 07:19 Beijing time on November 18, 2026; sources without a timestamp keep their local publication date.

## 1. GPT‑6.2 Astra and Sol launch as model selection shifts to cost per task

On November 17, OpenAI released GPT‑6.2 Astra and Sol for ChatGPT Work, Codex, and the API. Standard API pricing per million input, cached input, and output tokens is $8, $0.40, and $40 for Astra, and $2, $0.10, and $10 for Sol—a quarter of Astra’s rate across all three tiers. On OpenAI’s internal GDPval v2 evaluation, Astra beat the previous Astra by 6.2 percentage points while emitting 22% fewer output tokens.

Fewer output tokens trim the token bill, yet actual selection hinges on total cost to complete a task. I would put failed retries, tool execution, and final acceptance into the same ledger and weigh them alongside end-to-end latency. Source: [OpenAI on GPT‑6.2 Astra and Sol](https://openai.com/index/introducing-gpt-6-2-astra-sol/).

## 2. Microsoft launches MAI Code 2 and Flash at Ignite

On November 17, Microsoft launched two tiers of its in-house coding model, MAI Code 2 and Flash, rolling them into GitHub Copilot and Foundry. Across four coding tests, Microsoft reports Code 2 averaged 98% of GPT‑6.1 Sol’s score at 40% of its task cost. That 40% cost figure reflects MAI’s 50% promotional discount; all runs used the highest reasoning setting, and three internal tests ran on Copilot CLI without subagents.

For enterprise codebases, the practical move is traffic splitting: test routine edits on a specialized coding model first, and break out cross-file, high-risk changes for side-by-side comparison. For long-term budgets, re-run the math at standard pricing and add multiagent workflow tests. Source: [Microsoft on MAI Code 2 and Code 2 Flash](https://microsoft.ai/news/introducing-mai-code-2-and-mai-code-2-flash/).

## 3. AMD closes Taalas acquisition, putting specialized inference silicon on its roadmap

On November 17, AMD confirmed its acquisition of Taalas had closed, folding the company’s specialized inference chip technology into an accelerator roadmap alongside Instinct, EPYC, ROCm, and Helios. The announcement gives no performance figures or ship dates for integrated products, so actual delivery lies further out.

Ideal throughput and power are only the starting line when evaluating specialized inference silicon. What decides its value is how often models turn over, how expensive adaptation gets, and what utilization looks like once deployed. Source: [AMD announces completion of Taalas acquisition](https://newsroom.amd.com/news/amd-completes-acquisition-taalas-advance-ai-inference-innovation/).

## 4. NVIDIA hits $107.6 billion in data center revenue and confirms Rubin NVL72 shipments

On November 17, NVIDIA reported results for its fiscal third quarter of 2027, ended October 25. Total revenue reached $115.8 billion, up 103% year over year. Data center revenue came in at $107.6 billion, up 110% year over year—about 93% of the total. NVIDIA also confirmed Vera Rubin NVL72 has started shipping, with racks already running at multiple cloud partners.

That moves Rubin from announcement into real delivery. For capacity planning, wait for platform-level shipment figures and rentable cloud supply: the release reports all platforms combined, leaving out standalone Rubin numbers and available cluster capacity. Source: [NVIDIA fiscal third-quarter 2027 results](https://nvidianews.nvidia.com/news/nvidia-announces-financial-results-for-third-quarter-fiscal-2027).

## 5. Horizon opens its 4,000-GPU phase to early users

On November 17, the University of Texas announced that TACC’s Horizon has opened its initial 4,000 Grace Blackwell platform GPUs to early users. The build pairs Quantum‑X800 InfiniBand networking with 400 PB of all-flash storage and over 12 TB/s of system-wide read bandwidth; the Vera CPU portion is scheduled to join in early 2027.

Because Horizon shares its footprint across scientific simulation and AI workloads, match each spec to its workload. The 12 TB/s figure measures aggregate reads, so fault-tolerant training needs separate concurrent checkpoint write numbers. Likewise, the published 132 PFLOPS HPL score measures FP64 HPC compute; large-model training throughput calls for its own benchmarks. Source: [UT Austin opens Horizon to early users](https://news.utexas.edu/2026/11/17/horizon-opens-to-early-users-americas-most-powerful-academic-supercomputer-begins-serving-science/).

## 6. Gemini Tasks expands free access with separate gates for payments and sensitive actions

At 01:00 Beijing time on November 18, Google opened Gemini Tasks to free users in the US, India, Canada, Australia, Japan, and South Korea. New actions—payments, text messages, and email—carry extra regional, age, and account requirements, and Google Pay checkouts require explicit user confirmation.

At this stage, model inference accounts for only part of product cost and reliability. Longer-running tasks depend on isolated execution environments, identity and access controls, and recoverable state. Wait time for human confirmation also feeds directly into the end-to-end experience. Source: [Google on free access and new features for Gemini Tasks](https://blog.google/innovation-and-ai/products/gemini-app/tasks-in-gemini-free-new-features/).

## 7. Sakana AI introduces JFinBench, a refreshable Japanese finance benchmark

On November 17, Sakana AI formally introduced JFinBench, building 321 questions from six categories of fiscal 2026 Japanese financial qualification exams and evaluating 12 models. In the published results, even open-weight models sitting close to the leaders on general benchmarks can trail noticeably on this vertical set.

Annual question refreshes help keep pace with regulatory and exam changes, while screening for training-data overlap still takes separate checks. Treat these scores as a domain-knowledge baseline; actual financial workflows need separate validation in their own business settings. Source: [Sakana AI introduces JFinBench](https://sakana.ai/jfinbench/).
