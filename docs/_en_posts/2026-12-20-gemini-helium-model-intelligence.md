---
title: "Gemini Helium matches Opus on one index. It does not sweep the field."
date: 2026-12-20T12:25:00+08:00
summary: "Where Helium replaces Hydrogen, challenges flagship models, and falls short across aggregate scores, coding and knowledge work."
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
translated_on: "2026-12-20"
source_sha256: "845b2d9f0e8a9e50c70acbd061e5e25fb728cf4c6f5bd2739ef58e23facc6f48"
---

**Helium's real achievement is making some formerly flagship-tier work attractive at lower cost and higher volume.** On Artificial Analysis (AA) v5.1 it ties Claude Opus 5.5 Max at 55 with roughly one-third of the benchmark cost. But Astra, Fable and Neon still lead the composite, and Sol is considerably cheaper at a nearby score. The useful question is which workflows can move down a tier, not which model wins every job.

## What Google actually shipped

Google released `gemini-helium` on December 18. The [model card](https://deepmind.google/models/model-cards/gemini-helium/) identifies it as adapted from Gemini 4 Hydrogen; the [launch post](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-helium/) emphasizes high-volume work, parallel subagents and coding. It accepts text, image, audio and video and produces text. The [Cloud documentation](https://docs.cloud.google.com/gemini/platform/models/gemini/helium) gives a shared 1,048,576-token budget for input, thinking and output; that API has a 65,536-token single-segment limit and offers long decode. The model card separately cites up to 128K default synchronous output; do not mix distinct interface specifications.

AA lists $1.50/$7.50 per million uncached input/output tokens and $0.075 for cached input. Unit prices are the same as Hydrogen. At a score of 50, default Helium high costs $2.28 versus $3.61 for Hydrogen xhigh (about 37% less). Moving Helium from high to xhigh adds about 67% to benchmark cost for five index points. Both can be good operating points; they are not one default service profile.

## Parameter count: lineage is not a measurement

Neither the total nor the parameters activated per token are disclosed. The official card refers readers back to Hydrogen for architecture and implementation; “adapted from” does not establish identical widths, expert counts or routing. A price-based proxy gives the same number for Helium and Hydrogen if price and assumptions are the same. That is a property of the estimator, not confirmation of size. Latency also depends on batching, numerical formats, placement, cache reuse and decoding. For sensitivity only, 247 tok/s and hypothetical 40B versus 100B active parameters imply approximately 19.8 versus 49.4 TFLOP/s from the rough (2P) linear-weight term alone. Attention, padding and speculative work are omitted. No API measurement here selects between the scenarios or supports a numerical bound.

## One benchmark version, different trade-offs

| Configuration | AA v5.1 | Benchmark cost per task |
|---|---:|---:|
| Fable 5.2 Max | 62 | $32.63 |
| Astra 6.3 Max | 61 | $8.06 |
| Gemini 4 Neon xhigh | 59 | $7.52 |
| Gemini Helium xhigh | 55 | $3.80 |
| Opus 5.5 Max | 55 | $11.99 |
| GPT-6.2 Sol Max | 54 | $1.14 |
| Gemini Helium high | 50 | $2.28 |
| Gemini 4 Hydrogen xhigh | 50 | $3.61 |
| Kimi K3.1 Pro | 43 | — |
| DeepSeek V4.1 Flash 1214 Max | 38 | — |

Sources: [AA launch measurements](https://artificialanalysis.ai/articles/gemini-helium) and [v5.1 release and methodology](https://artificialanalysis.ai/articles/artificial-analysis-intelligence-index-v5-1). A dash means not listed here, not free. Scores from earlier index versions are not directly comparable. One index point is not evidence of a statistically or operationally meaningful lead.

On AA-Briefcase, Helium xhigh reaches 1753 overall Elo, near Astra Max's 1751, and leads Astra on presentation (1884 vs. 1802). This is good evidence for testing slide and report workflows, not proof of superior citations or factual substance. AA's two terminal tests improve versus Hydrogen from 55% to 62% and 50% to 59%, while Google's separate Terminal-Bench 4.1 comparison is only 59.7% to 60.0%, with Sonnet at 63.9% under its native harness. Do not average unlike protocols.

Google's [evaluation report](https://storage.googleapis.com/deepmind-media/gemini/gemini_helium_model_evaluation.pdf) reports GraphWalks BFS F1 at 256K–1M of 86.8% vs. 58.5% for Hydrogen and AutomationBench's all-five-attempts pass rate of 52% vs. 44%. On SWE-sweep, mini-SWE returns 9.1% vs. 5.3%, while Antigravity CLI returns 18.9% vs. 13.5%. Harnesses can substantially move the needle; Gemini also got audio in the video test while the comparison APIs were limited to frames.

The key downside: AA-Omniscience accuracy rose from 50% to 56% while hallucination rose from 8% to 18% at xhigh relative to Hydrogen xhigh. At Helium low and minimal, hallucination reached 30% and 59% in that test. These are benchmark behaviors, not general deployment failure probabilities. Evaluate abstention separately from accuracy.

With the same tasks, the same retry policy and no other cost differences, expected attempt cost per acceptance is C/p, where p is the per-attempt acceptance rate. If a production test actually reproduced the $3.80 vs. $1.14 attempt prices, Helium would need more than 3.33 times Sol’s acceptance rate to pay for itself through fewer failures alone. If Sol already passes 40%, even perfect Helium acceptance would not suffice. Add human checks, retry tool charges and lateness penalties in a real trial. Index points are not pass rates.

## Read the LLMAgentBench protocol, not just the sortable row

[PR #70](https://github.com/ai-v5/LLMAgentBench/pull/70) reports 91.25 Helium (high) versus 91.21 Neon (high) for operator performance modeling, an unqualified 0.04-point gap. In the separate Test A, Helium's 88.89 mean and 100% delivery were measured without the former submission-length cap; every Helium submission exceeded the old cap. Neon replayed earlier answers with the cap relaxed; GLM5.3(2) Max was uncapped but all its outputs fit the old limit. None tells us what a fresh capped Helium run would do.

## How I would deploy it

![Deployment decision flow ]({{ '/assets/en/gemini-helium-model-intelligence.svg' | relative_url }})

Use high for verifiable batch work; escalate hard jobs to xhigh and keep independent checks plus flagship fallback for high-stakes or long-horizon tasks. Measure P95 end-to-end latency, first usable outcome, retries and rework. Optimize actual cost per independently accepted deliverable, not token speed or a quality score alone. undefined output tokens/sec and roughly 11 minutes of index-weighted task time; the two can coexist: fast decode is not short generation. Parallel agents can also wait on tools, quotas and the slowest branch.

**Bottom line:** a strong Hydrogen upgrade, a candidate to replace Opus on selected work, not blanket industry dominance. Evidence cutoff: December 20, 2026; proprietary parameter counts and unreported serving internals are not treated as known.
