---
title: "Gemini Helium: Opus-level scores, nowhere near a sweep"
date: 2026-12-20T12:25:00+08:00
summary: "Gemini Helium broken down by pricing, parameter estimates, long context, and terminal performance: it pulls some flagship-grade work into a cheaper tier, but it does not win everywhere."
last_modified_at: "2026-12-22"
section: explainer
label: "Deep dive"
tags: [Gemini, Model evaluation, Inference economics]
demo: false
sources:
  - title: "Google announcement"
    url: "https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-helium/"
  - title: "DeepMind model card"
    url: "https://deepmind.google/models/model-cards/gemini-helium/"
  - title: "Google Cloud API"
    url: "https://docs.cloud.google.com/gemini/platform/models/gemini/helium"
  - title: "Artificial Analysis measurements"
    url: "https://artificialanalysis.ai/articles/gemini-helium"
  - title: "AA v5.1 methodology"
    url: "https://artificialanalysis.ai/articles/artificial-analysis-intelligence-index-v5-1"
  - title: "LLMAgentBench public update"
    url: "https://github.com/ai-v5/LLMAgentBench/pull/70"
permalink: /en/2026/12/20/gemini-helium-model-intelligence/
translated_on: "2026-12-22"
source_sha256: "5854896495418c4c73213553a23bb43d17d085cd46d7ecd2b559edc967ce93a4"
---

Helium's most useful gain is moving some work that used to go to a flagship down to a cheaper tier that handles concurrency better. On Artificial Analysis (AA) v5.1, Helium xhigh scores 55, tying Claude Opus 5.5 Max at roughly a third of the benchmark cost per task. Looking up, Astra, Fable, and Neon are still ahead. Looking sideways, GPT-6.2 Sol is only one point lower and far cheaper. So the real question is which jobs can move off the flagship today and which have to stay.

## Positioning and pricing: a concurrency workhorse adapted from Hydrogen

Google launched the `gemini-helium` API model on December 18. The [model card](https://deepmind.google/models/model-cards/gemini-helium/) says it is adapted from Gemini 4 Hydrogen, and the [launch post](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-helium/) pitches it for high-volume complex tasks, parallel subagents, and coding. It takes text, image, audio, and video input and returns text.

Context limits depend on the endpoint. The [Cloud API docs](https://docs.cloud.google.com/gemini/platform/models/gemini/helium) give a 1,048,576-token total budget shared by input, thinking, and output, with a 65,536-token cap per output segment; anything longer goes through long decode. The model card separately lists default synchronous output of up to 128K. The two figures belong to different interfaces, so check them against the endpoint you actually call before deploying.

Unit prices are identical to Hydrogen: AA lists $1.50 / $7.50 per million uncached input/output tokens and $0.075 for cached input. The savings come from efficiency. At the same score of 50, default Helium high costs $2.28 per benchmark task versus $3.61 for Hydrogen xhigh, about 37% less. Pushing Helium to xhigh raises the cost to $3.80, roughly 67% above high, for five more index points. These are two different operating points; pick per workload.

## Parameter count: three estimates with very different backing

Google has not disclosed Helium's total or active parameters. For capacity sizing, I would start from 300B total / 15B active as a low-confidence working assumption and check it against 187.5B total / 18.75–62.5B active. The 1.68T / 77.8B that this site's pricing formula produces works as a stress case, not as the real size.

The hard fact is lineage. The [Helium model card](https://deepmind.google/models/model-cards/gemini-helium/) says it was adapted from Hydrogen, and official material traces the line Helium ← Hydrogen ← Carbon ← Argon, with [Argon](https://deepmind.google/models/model-cards/gemini-4-argon/) the one explicitly described as a sparse MoE. Public material does not say whether expert count, top-k, width, or depth changed across the four generations. The first two estimates in the table actually target Hydrogen, so applying them to Helium adds one more premise: the adaptation left the core parameter structure alone.

| Source | Total | Active | How to use it |
|---|---:|---:|---|
| [AI BENCHY catalog](https://aibenchy.com/model/google-gemini-helium-xhigh/) | 300B | 15B | Flash-family analogy for Hydrogen, marked low-confidence by the author; good as a trial point |
| [EcoLogits 0.12.0](https://github.com/mlco2/ecologits/blob/0.12.0/ecologits/data/models.json) `models.json` | 187.5B | 18.75–62.5B | Energy-modeling input for Hydrogen; the entry flags the architecture as undisclosed, and the active range is a parameter setting |
| [This site's 0.8× price proxy](/LLMNews/en/2026/12/02/frontier-top30-model-parameters/) | ~1.68T | ~77.8B | Derived from $7.50 per million output tokens; same price as Hydrogen, so it necessarily yields the same figure |

These three numbers do not form a "188B to 1.68T" confidence interval. The first two are two guesses about the same predecessor; the third folds in hardware cost, utilization, and commercial pricing. Total and active counts also need not move together: with finer-grained, more numerous experts, resident memory goes up while per-token compute can go down.

For system math, bare weights at 1 byte per parameter come to about 300 GB, 187.5 GB, and 1,680 GB per replica across the three cases, with scales, KV cache, activations, and runtime headroom on top. Using the ~247 output tok/s from [AA's measurements](https://artificialanalysis.ai/models/gemini-helium), the linear-layer estimate `2 × active × output rate` gives roughly 7.4, 9.3–30.9, and 38.4 TFLOP/s. That figure is normalized to visible output speed; the API hides batching, internal thinking length, speculative decoding, and routing overhead. Tightening it requires a published shard index, expert count, and top-k config.

## The leaderboard, line by line: where it is strong and where it is average

| Model and setting | AA v5.1 | AA cost per task |
|---|---:|---:|
| Claude Fable 5.2 Max | 62 | $32.63 |
| GPT-6.3 Astra Max | 61 | $8.06 |
| Gemini 4 Neon xhigh | 59 | $7.52 |
| Gemini Helium xhigh | 55 | $3.80 |
| Claude Opus 5.5 Max | 55 | $11.99 |
| GPT-6.2 Sol Max | 54 | $1.14 |
| Gemini Helium high | 50 | $2.28 |
| Gemini 4 Hydrogen xhigh | 50 | $3.61 |
| Kimi K3.1 Pro | 43 | $4.59 |
| MiniMax-M4 Max | 43 | $1.91 |
| Qwen4 Max | 39 | $3.72 |
| DeepSeek V4.1 Flash 1214 Max | 38 | $0.97 |
| GLM-5.3-Flash Max | 26 | $0.81 |

Data comes from [AA's launch measurements](https://artificialanalysis.ai/articles/gemini-helium) and the [v5.1 methodology page](https://artificialanalysis.ai/articles/artificial-analysis-intelligence-index-v5-1). Costs are AA's estimates on this test suite. Earlier leaderboards (the 47- and 41-point era) used a different methodology, so compare within v5.1 only.

The standout sub-result is reporting and presentation output. On AA-Briefcase, Helium xhigh posts an overall Elo of 1753, level with Astra Max at 1751; on presentation quality alone it is 1884 to 1802. For reports and slide decks it belongs on the shortlist, with fact-checking and citation completeness verified separately. On terminal tasks, AA's two suites show Helium rising over Hydrogen from 55% to 62% and from 50% to 59%. Google's own Terminal-Bench 4.1 shows only 59.7% to 60.0%, while Sonnet 5.5 reaches 63.9% with native tools. Harnesses and samples move these gaps a lot, so read each set on its own.

Google's [evaluation report](https://storage.googleapis.com/deepmind-media/gemini/gemini_helium_model_evaluation.pdf) has two solid gains: GraphWalks (256K–1M) BFS F1 jumps from 58.5% to 86.8%, and the AutomationBench v1.5 pass-all-five rate rises from 44% to 52%. Bug fixing depends heavily on scaffolding: 9.1% vs. 5.3% on mini-SWE becomes 18.9% vs. 13.5% with Antigravity CLI. In the video comparison Gemini got audio while competitors saw only frames, so that result carries little weight.

The weak spot is hallucination. On AA-Omniscience, Helium xhigh lifts accuracy over Hydrogen xhigh from 50% to 56%, but the hallucination rate climbs from 8% to 18%, and at low and minimal it reaches 30% and 59%. Where evidence is thin or there is no answer, I recommend scoring honest refusals and forced answers separately.

Cost efficiency is a per-accepted-output number; the sticker price per run misleads. Let C be the cost per attempt on a batch and p the first-pass acceptance rate, ignoring rework differences for now; the expected attempt cost per accepted output is C/p. If a real workload reproduced the $3.80 vs. $1.14 gap, Helium would need more than 3.33 times Sol's first-pass rate to pay for itself through fewer failures. Put differently, once Sol passes more than 40% of the time, even a 100% pass rate on Helium cannot close the API bill. Real model selection also has to count human review, tool retry fees, and timeout losses.

## Against Chinese models: ahead on total score, but 1214's economics are strong

On the same [AA v5.1 leaderboard](https://artificialanalysis.ai/leaderboards/models/), Helium xhigh leads DeepSeek V4.1 Flash 1214 Max by 17 points at a benchmark cost of $3.80 vs. $0.97, about 3.92 times; default Helium high leads by 12 points at about 2.35 times the cost. Against other Chinese models: Helium xhigh beats Kimi K3.1 Pro by 12 points while costing about 17% less; beats MiniMax-M4 Max by the same 12 points at nearly twice the price; and leads Qwen4 Max by 16 points at similar cost. The 1214 figure is the current v5.1 estimate of $0.97; the older v5.0.2 figure of $0.86 is kept out of the comparison.

| AA sub-benchmark | Helium xhigh | DeepSeek 1214 Max |
|---|---:|---:|
| AA-Briefcase v1.1 (Elo) | 1,753 | 1,634 |
| Terminal-Bench 4.1 | 61.6% | 53.0% |
| Terminal-Bench-Science 0.1 | 59.0% | 30.5% |
| FrontierCode-AA 2.0 | 40.2% | 28.4% |
| HLE-Diamond | 64.7% | 33.1% |
| GDP.pdf v1.1 | 37.4% | 38.8% |

The [Helium](https://artificialanalysis.ai/models/gemini-helium) and [1214](https://artificialanalysis.ai/models/deepseek-v4-1-flash) model pages show a very uneven gap. Science-terminal and HLE-Diamond are wide apart, yet on GDP.pdf 1214 is ahead by 1.4 points. If what you are buying is a coding assistant, look at the packaged model-plus-tool results. On [AA Coding Agent Index v2.1](https://artificialanalysis.ai/agents/coding-agents/comparisons/antigravity-cli-vs-deepseek-harness), Helium xhigh + Antigravity CLI scores 50 / $1.73 / 15.0 minutes, and 1214 Max + DSH scores 49 / $0.43 / 19.4 minutes; both High pairings score 47, at $1.27 and $0.36. The harnesses differ, so part of that one-point gap comes from the tooling. The takeaway is still clear: a 17-point lead on the general index does not open an equal gap inside a specific coding tool.

Unit prices per million tokens are below. Helium uses [AA's launch pricing](https://artificialanalysis.ai/articles/gemini-helium); 1214 uses [DeepSeek's official price list](https://api-docs.deepseek.com/quick_start/pricing/), where off-peak rates apply only in their designated windows:

| Endpoint / window | Uncached input | Cached input | Output |
|---|---:|---:|---:|
| Google Helium | $1.50 | $0.075 | $7.50 |
| DeepSeek 1214 peak | $0.30 | $0.006 | $1.20 |
| DeepSeek 1214 off-peak | $0.15 | $0.003 | $0.60 |

For the same 100K input + 20K output (including billed thinking), the three cost $0.300 / $0.054 / $0.027 with no cache, and $0.17175 / $0.02754 / $0.01377 at a 90% input cache hit rate. For workload scale, AA records average output of about 166K tokens for Helium xhigh and 235K for 1214 Max, with weighted run times of 11.2 and 16.8 minutes (derived from output volume and speed).

Here is how I would route in practice: send code, batch jobs, and automatically verifiable tasks to 1214 first, and escalate failures, timeouts, and jobs that need deeper scientific reasoning to Helium. For slides and reporting material, try Helium first, and blind-review citations and conclusions separately for serious reports. As a rough calculation, at $0.97 and $3.80 per task with a full Helium rerun on every escalation, the average API cost of two-tier routing is `$0.97 + escalation rate × $3.80`. Keep the escalation rate below 74.5% and it beats running Helium xhigh on everything, provided overall pass rate and P95 deadlines hold.

## Check the LLMAgentBench protocol before reading the scores

In [PR #70](https://github.com/ai-v5/LLMAgentBench/pull/70), Helium (high) scores 91.25 on operator performance modeling and Neon (high) 91.21. A 0.04-point gap is a tie. On Test A alone, Helium's 88.89 score and 100% delivery rate were produced after the old length cap was relaxed, and every one of its outputs exceeded the old cap. Neon's result replays its old answers under the relaxed cap. GLM5.3(2) Max ran uncapped, but all of its outputs stayed within the old limit. The three were measured three different ways. To judge which model can replace which, rerun with output length, tools, time, and acceptance rules aligned.

## How to roll it out

![Deployment decision flow]({{ '/assets/en/gemini-helium-model-intelligence.svg' | relative_url }})

The safe pattern: run automatically verifiable batch work on default high, and step up to xhigh for harder, higher-value jobs. For fact-sensitive, long-chain, or irreversible tasks, keep independent verification and a flagship fallback in place. Do not monitor generation speed alone. AA's page shows about 247 output tok/s alongside about 11 minutes of weighted task time, because the model generates a lot, and a fast single stream still runs long. Parallel subagents also get stuck on tool calls, shared quotas, and slow tails. The number that settles the bill is total actual spend ÷ deliverables that pass independent acceptance.

Overall, Helium is the obvious successor to Hydrogen and worth trialing as an Opus replacement in some workflows, but it is a long way from sweeping the industry. What it does is practical: it brings more complex work into a price tier worth trying by default.
