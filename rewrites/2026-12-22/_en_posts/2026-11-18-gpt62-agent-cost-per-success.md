---
title: "GPT-6.2 math: What does it actually cost to finish a task?"
date: 2026-11-18T07:24:00+08:00
summary: "Separate GPT-6.2's price cut, shorter outputs and pass-rate shifts, then compare all-Astra, all-Sol and Sol escalation on the same batch of tasks."
last_modified_at: "2026-12-22"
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
permalink: /en/2026/11/18/gpt62-agent-cost-per-success/
translated_on: "2026-12-22"
source_sha256: "00b36f443309fd7f442a0bfb40b08fbcd6a9e71983933dc66bf484b50238b077"
---

Before picking Sol or Astra as a default, I would run one number first: what it takes in model spend, end-to-end wall time and human effort to get a task accepted. The GPT-6.2 release page puts three separate signals on the table at once — price per million tokens, token consumption on selected evaluations and acceptance pass rate. Each answers a different question; mashing them together leads straight to bad routing choices.

## 1. Price cuts and shorter outputs are two separate line items

The table below lists public short-context Standard API prices in US dollars per million tokens. Other service tiers, long-context surcharges, cache writes, tool calls and subscription quotas are billed separately.

| Model | Uncached input | Cached input | Output |
|---|---:|---:|---:|
| GPT-6 Astra | 10.00 | 1.00 | 50.00 |
| GPT-6.2 Astra | 8.00 | 0.40 | 40.00 |
| GPT-6.1 Sol | 2.00 | 0.10 | 10.00 |
| GPT-6.2 Sol | 2.00 | 0.10 | 10.00 |

[API prices](https://developers.openai.com/api/docs/pricing) · [Astra](https://developers.openai.com/api/docs/models/gpt-6.2-astra) · [Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol)

On OpenAI's internal GDPval v2 evaluation, 6.2 Astra scored 6.2 percentage points above GPT-6 Astra while using 22% fewer output tokens; 6.2 Sol gained 5.3 percentage points over 6.1 Sol. Folding that 22% drop into the Standard output rate gives a ratio of `0.8 × 0.78 = 0.624`, roughly 38% less on output charges alone. That figure applies strictly to the output line item, computed from benchmark usage and list prices. Total production savings depend on input mix and cache hit rate, while GPU generation speedup needs its own benchmark. [Release and evaluation details](https://openai.com/index/introducing-gpt-6-2-astra-sol/)

Break down one hypothetical call to see the mechanics: 20,000 uncached input tokens, 80,000 cached input tokens and 10,000 billable output tokens, leaving out tools, cache writes and retries.

| Hypothetical billing scenario | Input cost | Output cost | Total |
|---|---:|---:|---:|
| GPT-6 Astra, 10,000 output tokens | $0.280 | $0.500 | $0.780 |
| GPT-6.2 Astra, 10,000 output tokens | $0.192 | $0.400 | $0.592 |
| GPT-6.2 Astra, assuming 7,800 output tokens | $0.192 | $0.312 | $0.504 |

Only unit prices change from row one to row two; output volume changes in row three. On long-running tasks, caching is where the real leverage sits: in this same 6.2 Astra example, flipping those 80,000 cached input tokens into misses adds $0.608, dwarfing the $0.088 saved by shorter output. For multi-step agents, log cache telemetry from day one; on short-input, generation-heavy jobs, shift your optimization focus back to output length.

## 2. Keep different harnesses off the same leaderboard

OpenAI cites Cognition's FrontierCode 2.0 result: with both models at `max` effort, Sol trailed Astra by 0.5 points at about one-fifth the cost. That gives engineers a concrete hypothesis worth stress-testing — plenty of real repository changes may not need the most expensive model on the first pass. Because that 0.5-point gap comes from the repos and scope inside FrontierCode 2.0, re-test it on longer cross-tool jobs, different codebases and tasks where the agent has to spot a failure and report a blocker on its own.

The [Agents’ Last Exam original leaderboard](https://agents-last-exam.org/leaderboard) follows a different protocol. Each model runs inside its own harness, and reported runtime excludes environment setup and evaluation; OpenAI also notes that some tasks where a competitor fell back to another model were excluded. Read those numbers as full delivery-system performance under each vendor's chosen setup. To isolate model quality or raw decode speed under the same harness, align four things first: the task set, acceptance criteria, whether failures stay in the denominator, and tool and fallback rules.

## 3. Test Sol → Astra routing before assuming it saves money

The clean experiment runs three paired policies across the exact same tasks: all Sol, all Astra, and Sol first with escalation to Astra on acceptance signals. Lock down repository revision, sandbox, test suite and tool permissions, and write down timeouts, retries, escalation triggers and human review rules ahead of time. Tie escalation to objective signals — a failing test, behavior that misses a requirement, or an explicit report of missing information. Self-reported model confidence alone should never gate production traffic.

- **Primary metric:** `total cost ÷ tasks accepted under the same rule`, keeping failed attempts, fallbacks, tool fees and measurable review time in the numerator. Put pass rate and end-to-end wall-clock P50/P95 side by side, and break out timeout rate in its own column so completed fast runs do not mask tail stalls.
- **Routing diagnostics:** Track escalation rate, cost sunk before escalation and post-escalation success count, then audit a sample of tasks that never escalated yet came back wrong. When a cheaper model wraps errors as finished deliveries, a low escalation rate hides silent failures.
- **Run diagnostics:** Log uncached input, cached input, billable output, tool wait time and timeouts missing usage receipts on every turn. Trust only the API's `cached_tokens` field to confirm hits, and budget model switches assuming the cache is not reused. When comparing reasoning settings, supported configurations let you keep the prefix intact and append settings to hold variables steady — a pattern that predates 6.2, with hits still verified via `cached_tokens`. [Cache diagnostics](https://developers.openai.com/api/docs/guides/prompt-caching/diagnostics)

For initial screening, use this expected-cost formula: `routing cost per assigned task = mean first-pass Sol cost + escalation rate × conditional mean Astra follow-up cost on escalated tasks + extra review and scheduling overhead`. Divide that by the policy's pass rate to get cost per accepted task. The easy trap is the second term: average the Astra follow-up cost strictly over the hard subset that actually escalated. Plugging in the all-task Astra average understates what those escalations really cost.

Walk through one set of illustrative numbers to build intuition: $0.20 first-pass Sol spend per assigned task, a 30% escalation rate, $0.80 conditional mean Astra follow-up spend on those escalated tasks, and $0.05 in scheduling and review overhead gives $0.49 per assigned task. At an 85% pass rate, each accepted task runs about $0.58. If your SLA requires at least a 90% pass rate, keep that policy out of production even if it undercuts all-Astra.

My rule of thumb is straightforward: route tasks to Sol first when tests settle correctness cleanly and bad changes roll back cheaply. Use Astra straight as the experimental baseline for irreversible changes, judgment-heavy acceptance, or long chains where rework hurts. Let three numbers from the same task batch decide the router: pass rate, end-to-end tail latency and cost per accepted task. Neither the top benchmark score nor the lowest token price makes that call.
