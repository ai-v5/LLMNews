---
title: "Gemini Helium matches Opus on one index, but it is far from sweeping the field"
date: 2026-12-20T12:25:00+08:00
summary: "Breaking down Gemini Helium on pricing, parameter estimates, long context, and terminal benchmarks: a solid step down in cost for flagship-like work, not blanket dominance."
last_modified_at: '2026-12-26'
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
translated_on: '2026-12-26'
source_sha256: 4b52984e45b7007c55634bd8f029aaef426639d390386646989410f4ddbbca07
editorial_version: v2
---


Helium's most useful gain is moving some work that used to go to a flagship down to a cheaper tier that handles concurrency better. On Artificial Analysis (AA) v5.1, Helium xhigh scores 55, tying Claude Opus 5.5 Max at roughly a third of the benchmark cost per task. Looking up, Astra, Fable, and Neon are still ahead. Looking sideways, GPT-6.2 Sol is only one point lower and far cheaper. So the real question is which jobs can move off the flagship today and which have to stay.

## Positioning and pricing: a concurrency workhorse adapted from Hydrogen

Google launched the `gemini-helium` API model on December 18. The [model card](https://deepmind.google/models/model-cards/gemini-helium/) says it is adapted from Gemini 4 Hydrogen, and the [launch post](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-helium/) pitches it for high-volume complex tasks, parallel subagents, and coding. It takes text, image, audio, and video input and returns text.

Check the endpoint specs before wiring up long outputs. The [Cloud API docs](https://docs.cloud.google.com/gemini/platform/models/gemini/helium) specify a **shared 1,048,576-token budget** across input, thinking, and output, with a 65,536-token single-segment cap and long decode beyond that. The model card separately lists default synchronous output of up to 128K. Verify against whichever endpoint you actually call.

Unit prices are identical to Hydrogen: AA lists $1.50 / $7.50 per million uncached input/output tokens and $0.075 for cached input. The savings come from efficiency rather than lower sticker rates. At the same score of 50, default Helium high costs $2.28 per benchmark task versus $3.61 for Hydrogen xhigh, about 37% less. Pushing Helium to xhigh raises the cost to $3.80, roughly 67% above high, for five more index points. Treat the two reasoning levels as separate operating points.

## Parameter count: three estimates with very different backing

Google has not disclosed Helium's total or active parameters. For capacity sizing, I would start from 300B total / 15B active as a low-confidence working assumption and check it against 187.5B total / 18.75–62.5B active. The 1.68T / 77.8B that this site's pricing formula produces works as a stress case, not as the real size.

The hard fact is lineage. The [Helium model card](https://deepmind.google/models/model-cards/gemini-helium/) says it was adapted from Hydrogen, and official material traces the line Helium ← Hydrogen ← Carbon ← Argon, with [Argon](https://deepmind.google/models/model-cards/gemini-4-argon/) the one explicitly described as a sparse MoE. Public material does not say whether expert count, top-k, width, or depth changed across the four generations. The first two estimates in the table actually target Hydrogen, so applying them to Helium adds one more premise: the adaptation left the core parameter structure alone.

| Source | Total | Active | How to read it |
|---|---:|---:|---|
| [AI BENCHY catalog](https://aibenchy.com/model/google-gemini-helium-xhigh/) | 300B | 15B | Flash-family analogy for Hydrogen, marked low-confidence by the author; one planning case |
| [EcoLogits 0.12.0](https://github.com/mlco2/ecologits/blob/0.12.0/ecologits/data/models.json) `models.json` | 187.5B | 18.75–62.5B | Energy-modeling input for Hydrogen with architecture flagged undisclosed; range is a parameter setting |
| [This site's 0.8× price proxy](/LLMNews/en/2026/12/02/frontier-top30-model-parameters/) | ~1.68T | ~77.8B | Derived from $7.50/M output tokens; identical price yields the same figure as Hydrogen |

Do not stitch these into a "188B to 1.68T confidence interval." The first two are competing guesses for the same predecessor, and the third folds in hardware economics, utilization, and commercial pricing. Total and active counts also need not move together: with finer-grained, more numerous experts, resident memory goes up while per-token compute can go down.

For system math, bare weights at 1 byte per parameter come to about 300 GB, 187.5 GB, and 1,680 GB per replica across the three cases, with scales, KV cache, activations, and runtime headroom on top. Using [AA's](https://artificialanalysis.ai/models/gemini-helium) ~247 output tok/s, the linear term `2 × active × output rate` lands at roughly **7.4, 9.3–30.9, and 38.4 TFLOP/s**. That is only a normalized arithmetic reference, since API speeds hide batching, internal thinking length, speculative decoding, and routing overhead. Tighter estimates will have to wait for a shard index, expert count, and top-k config.

## Breaking down the leaderboard

| Configuration | AA v5.1 | AA cost per task |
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

Data comes from [AA's launch measurements](https://artificialanalysis.ai/articles/gemini-helium) and the [v5.1 methodology page](https://artificialanalysis.ai/articles/artificial-analysis-intelligence-index-v5-1). Costs reflect AA's benchmark suite rather than production bills, and earlier index versions (such as the 47/41-point era) are not directly comparable.

The clearest standout is presentation work. On AA-Briefcase, Helium xhigh posts an overall Elo of 1753, level with Astra Max at 1751; on presentation quality alone it is 1884 to 1802. It deserves a slot in report and slide trials, though factual accuracy and citation quality still need separate checks. On terminal tasks, AA's two suites lift Helium over Hydrogen from 55% to 62% and 50% to 59%, while Google's own Terminal-Bench 4.1 shows only 59.7% to 60.0% (with Sonnet 5.5 at 63.9% in its native harness). Results shift enough across harnesses and samples that pooling them hides the story.

Google's [evaluation report](https://storage.googleapis.com/deepmind-media/gemini/gemini_helium_model_evaluation.pdf) has two solid gains: GraphWalks (256K–1M) BFS F1 jumps from 58.5% to 86.8%, and the AutomationBench v1.5 pass-all-five rate rises from 44% to 52%. Bug fixing depends heavily on scaffolding: 9.1% vs. 5.3% on mini-SWE becomes 18.9% vs. 13.5% with Antigravity CLI. In the video comparison Gemini got audio while competitors saw only frames, so that result carries little weight.

The main caveat is hallucination. On AA-Omniscience, Helium xhigh lifts accuracy over Hydrogen xhigh from 50% to 56%, but the hallucination rate climbs from 8% to 18%, and at low and minimal it reaches 30% and 59%. Where missing evidence or unanswerable prompts matter, score abstention separately from guessing.

Sticker price alone can mislead on cost efficiency. Ignoring rework differences, expected attempt cost per accepted output is C/p for attempt cost C and first-pass acceptance rate p. If a real workload mirrored $3.80 vs. $1.14, Helium would need more than 3.33× Sol's acceptance rate to break even on fewer failures alone—meaning once Sol clears 40%, even a 100% pass rate on Helium wouldn't close the API gap. Real model selection also has to count human review, tool retry fees, and timeout losses.

## Against Chinese models: ahead overall, tough math vs. 1214

On the same [AA v5.1 leaderboard](https://artificialanalysis.ai/leaderboards/models/), Helium xhigh leads DeepSeek V4.1 Flash 1214 Max by 17 points at $3.80 vs. $0.97 per task (~3.92×); default Helium high leads by 12 points at ~2.35× the cost. Against other Chinese models: Helium xhigh beats Kimi K3.1 Pro by 12 points while costing about 17% less; beats MiniMax-M4 Max by the same 12 points at nearly twice the price; and leads Qwen4 Max by 16 points at similar cost. (The $0.97 figure for 1214 is AA's current v5.1 estimate, not the older v5.0.2 figure of $0.86.)

| AA evaluation | Helium xhigh | DeepSeek 1214 Max |
|---|---:|---:|
| AA-Briefcase v1.1 (Elo) | 1,753 | 1,634 |
| Terminal-Bench 4.1 | 61.6% | 53.0% |
| Terminal-Bench-Science 0.1 | 59.0% | 30.5% |
| FrontierCode-AA 2.0 | 40.2% | 28.4% |
| HLE-Diamond | 64.7% | 33.1% |
| GDP.pdf v1.1 | 37.4% | 38.8% |

The [Helium](https://artificialanalysis.ai/models/gemini-helium) and [1214](https://artificialanalysis.ai/models/deepseek-v4-1-flash) model pages show a very uneven gap. Helium pulls far ahead on science-terminal and HLE-Diamond, while 1214 edges ahead by 1.4 points on GDP.pdf. For a coding assistant, look at packaged systems: on [AA Coding Agent Index v2.1](https://artificialanalysis.ai/agents/coding-agents/comparisons/antigravity-cli-vs-deepseek-harness), Helium xhigh + Antigravity CLI scores 50 at $1.73 and 15.0 min, while 1214 Max + DSH scores 49 at $0.43 and 19.4 min. Both High pairings score 47, at $1.27 vs. $0.36. Different harnesses mean you can't pin the 1-point gap on weights alone, but it shows the 17-point general-index lead doesn't automatically carry over to coding tools.

Token list prices per million tokens (Google from [AA](https://artificialanalysis.ai/articles/gemini-helium); 1214 from [DeepSeek's pricing docs](https://api-docs.deepseek.com/quick_start/pricing/), off-peak applies only during designated windows):

| Endpoint / window | Uncached input | Cached input | Output |
|---|---:|---:|---:|
| Google Helium | $1.50 | $0.075 | $7.50 |
| DeepSeek 1214 peak | $0.30 | $0.006 | $1.20 |
| DeepSeek 1214 off-peak | $0.15 | $0.003 | $0.60 |

For a fixed 100K input + 20K output (including billed reasoning), the three tiers cost **$0.300 / $0.054 / $0.027** with no cache hits, or **$0.17175 / $0.02754 / $0.01377** at 90% input cache hit rate. For workload scale, AA records average output of about 166K tokens for Helium xhigh and 235K for 1214 Max, with weighted run times of 11.2 and 16.8 minutes (derived from output volume and speed).

In practice, I would route code, batch jobs, and machine-verifiable work to 1214 first, escalating failures, timeouts, and hard science queries to Helium. For slides and reporting material, try Helium first, and blind-review citations and conclusions separately for serious reports. With $0.97 and $3.80 task costs and a full rerun on escalation, average API cost is `$0.97 + escalation rate × $3.80`—cheaper than running Helium xhigh on everything as long as escalation stays below roughly **74.5%** while meeting the same acceptance rate and P95 latency.

## Read the LLMAgentBench protocol carefully

In [PR #70](https://github.com/ai-v5/LLMAgentBench/pull/70), operator performance modeling puts Helium (high) at 91.25 vs. Neon (high) at 91.21—too tight a 0.04-point gap to treat as meaningful. On Test A, Helium's 88.89 mean and 100% delivery were measured after lifting the old length cap, and every Helium submission ran past that old limit. Neon replayed earlier outputs under the relaxed cap, while GLM5.3(2) Max was uncapped but stayed within the old limit anyway. Any fair replacement test needs aligned length, tool, time, and grading rules.

## How to deploy it

![Deployment decision flow]({{ '/assets/en/gemini-helium-model-intelligence.svg' | relative_url }})

Run default high on verifiable batch work, escalate tough or high-value jobs to xhigh, and keep independent checks plus flagship fallback for high-stakes or irreversible workflows. Don't judge speed by raw decode rate alone: AA shows ~247 output tokens/sec alongside ~11 minutes of index-weighted task time, because long generation adds up even when decode is fast. Parallel subagents also stall on tools, shared quotas, and tail stragglers. Track the number that actually pays the bills: **total spend ÷ independently accepted deliverables**.

Bottom line: Helium is a clear upgrade over Hydrogen and a credible Opus trial for selected workflows, not a sweep of the field. What it does is practical: it brings more complex work into a price tier worth trying by default. Evidence cutoff: December 20, 2026.
