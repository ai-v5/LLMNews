---
title: "GPT‑6.2 in depth: What does it cost to get one task done?"
date: 2026-11-18T07:24:00+08:00
summary: "Separate the GPT‑6.2 price cut, reduction in output tokens and task acceptance rate, then compare all-Astra, all-Sol and Sol with escalation on the same tasks."
section: explainer
label: "Agent systems"
tags: ["GPT-6.2", "Agents", "Inference cost", "Model routing", "Caching"]
demo: false
sources:
  - title: "OpenAI announces GPT‑6.2 Astra and Sol, 2026‑11‑17"
    url: "https://openai.com/index/introducing-gpt-6-2-astra-sol/"
  - title: "OpenAI API pricing and service tiers"
    url: "https://developers.openai.com/api/docs/pricing"
  - title: "OpenAI API billing details for GPT‑6.2 Astra"
    url: "https://developers.openai.com/api/docs/models/gpt-6.2-astra"
  - title: "OpenAI API billing details for GPT‑6.2 Sol"
    url: "https://developers.openai.com/api/docs/models/gpt-6.2-sol"
  - title: "Agents’ Last Exam original leaderboard and methodology"
    url: "https://agents-last-exam.org/leaderboard"
  - title: "OpenAI API Prompt Cache Diagnostics"
    url: "https://developers.openai.com/api/docs/guides/prompt-caching/diagnostics"
permalink: /en/2026/11/18/gpt62-agent-cost-per-success/v1/
translated_on: "2026-12-03"
source_sha256: 3878f857073c15ea7c9642d95f731889c60a509c9fa52099f773a7b6178dc12c
layout: post
lang: en
version_of: /en/2026/11/18/gpt62-agent-cost-per-success/
alternate: /2026/11/18/gpt62-agent-cost-per-success/v1/
---

Sources checked through **07:24 Beijing time on November 18, 2026**.

The GPT‑6.2 release gives three different signals: the price per million tokens, the number of tokens consumed on selected evaluations and the fraction of outputs that passed acceptance. All three matter, and each measures something different. For coding and long-running tasks, I would compare the model spend, time and human effort per **accepted** task before choosing Sol or Astra as the default.

## 1. Lower prices and shorter outputs can compound

The public short-context Standard API prices below are in US dollars per million tokens. Other service tiers, long-context surcharges, cache writes and tools are priced separately. These prices do not describe subscription quotas.

| Model | Uncached input | Cached input | Output |
|---|---:|---:|---:|
| GPT‑6 Astra | 10.00 | 1.00 | 50.00 |
| GPT‑6.2 Astra | 8.00 | 0.40 | 40.00 |
| GPT‑6.1 Sol | 2.00 | 0.10 | 10.00 |
| GPT‑6.2 Sol | 2.00 | 0.10 | 10.00 |

[API prices](https://developers.openai.com/api/docs/pricing) · [Astra](https://developers.openai.com/api/docs/models/gpt-6.2-astra) · [Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol)

On OpenAI's internal GDPval v2 evaluation, 6.2 Astra scored **6.2 percentage points** above GPT‑6 Astra while using **22%** fewer output tokens. 6.2 Sol gained **5.3 percentage points** over 6.1 Sol. At Standard prices, applying the 22% usage change to the **output charge** gives a ratio of `0.8 × 0.78 = 0.624`, or about 38% less. That is a calculation for one component, not the reduction in the whole charge or a measured production bill. It gives no basis for inferring a 38% increase in GPU generation speed. [Release and evaluation details](https://openai.com/index/introducing-gpt-6-2-astra-sol/)

Suppose one hypothetical model call has 20,000 uncached input tokens, 80,000 cached input tokens and 10,000 billable output tokens. Excluding tools, cache writes and retries:

| Hypothetical billing scenario | Input cost | Output cost | Total |
|---|---:|---:|---:|
| GPT‑6 Astra, 10,000 output tokens | $0.280 | $0.500 | $0.780 |
| GPT‑6.2 Astra, 10,000 output tokens | $0.192 | $0.400 | $0.592 |
| GPT‑6.2 Astra, assuming output drops to 7,800 tokens | $0.192 | $0.312 | $0.504 |

Only the price changes between the first two rows. Usage changes in the third. In the same example, if the 80,000 input tokens on 6.2 Astra miss the cache, that alone adds **$0.608**, far more than the $0.088 saved here by shortening the output. It is worth collecting actual cache usage for long tasks. Caching need not be the biggest expense on every workload.

## 2. Check how the agents ran before putting their scores on a single leaderboard

OpenAI cites Cognition's FrontierCode 2.0. With both models at max effort, Sol scored within 0.5 points of Astra at about a fifth of the cost. This supports a **hypothesis worth testing**: some changes to real repositories may not require starting with the most expensive model. The 0.5-point gap cannot be assumed for longer cross-tool jobs, different repositories or tasks that require recognizing a failure and reporting a blocker unprompted.

The [original Agents’ Last Exam leaderboard](https://agents-last-exam.org/leaderboard) uses another protocol. Models can run in their own frameworks, and runtime excludes environment setup and evaluation. OpenAI also notes that some tasks on which a competitor used a fallback model were excluded. These results describe a delivery system under particular conditions. Two score columns cannot isolate either a same-framework model gap or raw decode speed. Check the task set, acceptance criteria, treatment of failures in the denominator, and tool and fallback rules before comparing scores.

## 3. How to test Sol → Astra routing before counting the savings

Run three paired policies on the same tasks: **Sol for all, Astra for all, and Sol first with escalation to Astra on acceptance signals**. Hold the repository revision, sandbox, tests and tool permissions constant. Specify timeouts, retries, escalation triggers and human review rules in advance. A failed test, a measured result that misses a requirement or an explicit report of insufficient information can trigger escalation. Model-reported confidence alone is insufficient.

- **Primary metric:** `total cost ÷ number of tasks accepted under the same rule`. Include failed attempts, fallback, tools and measurable review costs in the numerator. Report pass rate alongside P50/P95 task wall time. Report the timeout rate separately so that on-time successes do not become the only samples.
- **Routing diagnostics:** Record the escalation rate, cost sunk before escalation and number of successes after escalation. Audit some cases where the model did not escalate but got the answer wrong. If a cheap model often presents errors as completed work, a low escalation rate can signal risk.
- **Run diagnostics:** Record uncached and cached input, billed output, tool wait time and timeouts lacking usage receipts for each turn. The API's `cached_tokens` field provides evidence of cache usage. Do not assume that switching models reuses a previous cache. When comparing reasoning settings, supported configurations can preserve the original prefix and append settings to control other variables. This capability predates 6.2 and does not guarantee a cache hit. [Cache diagnostics](https://developers.openai.com/api/docs/guides/prompt-caching/diagnostics)

An expected-cost equation for initial screening is `routing cost per assigned task = average first-pass Sol cost + escalation rate × conditional mean Astra follow-up cost on escalated tasks + extra review and scheduling cost`. Divide by the policy's pass rate to obtain cost per accepted task. Average the Astra follow-up cost over the difficult tasks that actually escalate. The all-task average is not interchangeable. For example, assume $0.20 of initial spend per assigned task, a 30% escalation rate, $0.80 in conditional mean follow-up cost and average scheduling and review cost of $0.05. The cost per assigned task is $0.49. At an 85% pass rate, each accepted task costs about $0.58. **All numerical inputs here are illustrative assumptions.** If the business requires at least a 90% pass rate, the policy should stay out of production even if it costs less than all-Astra.

**My choice:** I would start Sol on tasks where tests can settle the result and a failed change is easy to roll back. For irreversible changes, difficult acceptance decisions or expensive rework across many steps, I would use Astra directly as the experimental baseline. Routing should ultimately follow the pass rate, end-to-end tail latency and cost per accepted task on the same workload. Neither the highest benchmark score nor the lowest token price settles that choice.
