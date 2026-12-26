---
permalink: /en/2026/11/18/ai-daily-gpt62-mai-taalas/
title: "AI Daily | GPT‑6.2 and MAI Code 2 arrive on the same day, AMD closes its Taalas acquisition"
date: 2026-11-18T07:19:00+08:00
summary: "OpenAI and Microsoft put per-task costs at the center of agent model comparisons. AMD closes its specialized inference chip acquisition, NVIDIA confirms Rubin shipments, and Horizon opens to early research users."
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
translated_on: '2026-12-26'
source_sha256: bc3893b49b9d5408387dea542ea341fe4db10fdeba26024c0e80968550acce43
editorial_version: v2
last_modified_at: '2026-12-26'
---


Current as of **07:19 Beijing time on November 18, 2026**. We look back roughly 24 hours and retain the local publication date when a source gives no precise time. Two developments connect today’s stories. Software vendors are comparing the cost of completing a task, while hardware providers compete to handle those tasks economically over time.

## 1. GPT‑6.2 Astra and Sol launch as model selection shifts to cost per task

On November 17, OpenAI released GPT‑6.2 Astra and Sol for ChatGPT Work, Codex, and the API. Standard API pricing per million input, cached input, and output tokens is $8, $0.40, and $40 for Astra, and $2, $0.10, and $10 for Sol—a quarter of Astra’s rate across all three tiers. On OpenAI’s internal GDPval v2 evaluation, Astra beat the previous Astra by 6.2 percentage points while emitting 22% fewer output tokens.

**Why it matters.** Both token prices and generation volume can fall, but neither directly determines end-to-end latency or task cost. Model selection should account for retries after failure, tool execution and final acceptance. [OpenAI on GPT‑6.2 Astra and Sol](https://openai.com/index/introducing-gpt-6-2-astra-sol/)

## 2. Microsoft launches MAI Code 2 and Flash at Ignite

Microsoft introduced two tiers of its in-house coding model on November 17 for GitHub Copilot and Foundry. Across four coding tests, Microsoft reports Code 2 averaged 98% of GPT‑6.1 Sol’s score at 40% of its task cost. The cost calculation used MAI’s 50% promotional discount. The tests used the highest reasoning setting. Three internal tests used Copilot CLI with no subagents.

**Why it matters.** Enterprise teams can test which codebase tasks suit a specialized model, particularly whether to route routine changes differently from high-risk edits spanning multiple files. The four tests neither establish long-term prices nor evaluate an equivalent multiagent workflow. [Microsoft on MAI Code 2 and Code 2 Flash](https://microsoft.ai/news/introducing-mai-code-2-and-mai-code-2-flash/)

## 3. AMD closes Taalas acquisition, putting specialized inference silicon on its roadmap

On November 17, AMD confirmed its acquisition of Taalas had closed, folding the company’s specialized inference chip technology into an accelerator roadmap alongside Instinct, EPYC, ROCm, and Helios. The announcement gives no performance figures or ship dates for integrated products, so actual delivery lies further out.

**Why it matters.** Evaluating specialized silicon requires looking beyond ideal throughput and power to the frequency of model changes, adaptation costs and utilization after deployment. Closing the acquisition and delivering a product are separate milestones. [AMD announces completion of Taalas acquisition](https://newsroom.amd.com/news/amd-completes-acquisition-taalas-advance-ai-inference-innovation/)

## 4. NVIDIA hits $107.6 billion in data center revenue and confirms Rubin NVL72 shipments

On November 17, NVIDIA reported results for its fiscal third quarter of 2027, ended October 25. Total revenue reached $115.8 billion, up 103% year over year. Data center revenue reached $107.6 billion, up 110%. NVIDIA also confirmed Vera Rubin NVL72 has started shipping, with racks already running at multiple cloud partners.

**Why it matters.** The earnings release confirms progress from announcement to delivery. It does not break out Rubin shipments or revenue by platform. Data center revenue alone cannot establish how much cluster capacity customers can rent. [NVIDIA fiscal third-quarter 2027 results](https://nvidianews.nvidia.com/news/nvidia-announces-financial-results-for-third-quarter-fiscal-2027)

## 5. Horizon opens its 4,000-GPU phase to early users

On November 17, the University of Texas announced that early users could access the portion of TACC’s Horizon system equipped with 4,000 Grace Blackwell platform GPUs. Official specifications list Quantum‑X800 InfiniBand, 400 PB of all-flash storage and over 12 TB/s of read bandwidth. The Vera CPU portion is expected in early 2027.

**Why it matters.** Peak GPU performance tells only part of the story for a system shared by simulation and AI. The read figure is system-wide and cannot be read as concurrent checkpoint write bandwidth. Its 132 PFLOPS HPL result measures FP64 HPC performance rather than large-model training throughput. [UT Austin opens Horizon to early users](https://news.utexas.edu/2026/11/17/horizon-opens-to-early-users-americas-most-powerful-academic-supercomputer-begins-serving-science/)

## 6. Gemini Tasks expands free access with separate gates for payments and sensitive actions

At 01:00 Beijing time on November 18, Google opened Gemini Tasks to free users in the US, India, Canada, Australia, Japan, and South Korea. New actions—payments, text messages, and email—carry extra regional, age, and account requirements, and Google Pay checkouts require explicit user confirmation.

**Why it matters.** The cost and reliability of such products extend beyond model inference. Longer-running tasks depend on isolated execution environments, identity and access controls, and recoverable state. Time spent waiting for a person to confirm an action also counts toward the end-to-end experience. [Google on free access and new features for Gemini Tasks](https://blog.google/innovation-and-ai/products/gemini-app/tasks-in-gemini-free-new-features/)

## 7. Sakana AI introduces JFinBench, a refreshable Japanese finance benchmark

On November 17, Sakana AI formally introduced JFinBench, building 321 questions from six categories of fiscal 2026 Japanese financial qualification exams and evaluating 12 models. In the published results, even open-weight models sitting close to the leaders on general benchmarks can trail noticeably on this vertical set.

**Why it matters.** Updating questions annually can help the benchmark follow changes to regulations and exams. It cannot automatically exclude overlap with training data. Exam scores also do not establish readiness for real financial workflows. [Sakana AI introduces JFinBench](https://sakana.ai/jfinbench/)
