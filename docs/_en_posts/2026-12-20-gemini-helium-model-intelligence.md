---
title: "Gemini Helium matches Opus on one index. It does not sweep the field."
date: 2026-12-20T12:25:00+08:00
summary: "Where Helium replaces Hydrogen, challenges flagship models, and falls short across aggregate scores, coding and knowledge work."
last_modified_at: "2026-12-20"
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
source_sha256: "66117f255d54dd50804a0451846efdc8d1cfbd3a417899e1675be12a9771eb06"
---

**Helium's real achievement is making some formerly flagship-tier work attractive at lower cost and higher volume.** On Artificial Analysis (AA) v5.1 it ties Claude Opus 5.5 Max at 55 with roughly one-third of the benchmark cost. But Astra, Fable and Neon still lead the composite, and Sol is considerably cheaper at a nearby score. The useful question is which workflows can move down a tier, not which model wins every job.

## What Google actually shipped

Google released `gemini-helium` on December 18. The [model card](https://deepmind.google/models/model-cards/gemini-helium/) identifies it as adapted from Gemini 4 Hydrogen; the [launch post](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-helium/) emphasizes high-volume work, parallel subagents and coding. It accepts text, image, audio and video and produces text. The [Cloud documentation](https://docs.cloud.google.com/gemini/platform/models/gemini/helium) gives a shared 1,048,576-token budget for input, thinking and output; that API has a 65,536-token single-segment limit and offers long decode. The model card separately cites up to 128K default synchronous output; do not mix distinct interface specifications.

AA lists $1.50/$7.50 per million uncached input/output tokens and $0.075 for cached input. Unit prices are the same as Hydrogen. At a score of 50, default Helium high costs $2.28 versus $3.61 for Hydrogen xhigh (about 37% less). Moving Helium from high to xhigh adds about 67% to benchmark cost for five index points. Both can be good operating points; they are not one default service profile.

## How large is Helium? Three scenarios, three different kinds of evidence

**Google has not disclosed Helium's total or active parameter count.** For capacity sensitivity, I would start with 300B total / 15B active as a low-confidence working case, then test 187.5B total / 18.75–62.5B active as a different case. The site's price rule produces 1.68T / 77.8B, which is useful as a stress case, not as the actual model size.

The [official Helium model card](https://deepmind.google/models/model-cards/gemini-helium/) says it was adapted from Hydrogen. The official lineage continues **Helium ← Hydrogen ← Carbon ← Argon**, with [Argon](https://deepmind.google/models/model-cards/gemini-4-argon/) explicitly described as a sparse MoE. That lineage does not verify unchanged expert counts, routing top-k, widths or layer counts. Both external parameter estimates below refer to Hydrogen; carrying them over assumes the Helium adaptation did not materially change the parameter structure.

| Assumption | Total | Active | What this actually supports |
|---|---:|---:|---|
| [AI BENCHY catalog](https://aibenchy.com/model/google-gemini-helium-xhigh/) | 300B | 15B | Low-confidence Flash-family analogy for Hydrogen; one planning case |
| [EcoLogits 0.12.0](https://github.com/mlco2/ecologits/blob/0.12.0/ecologits/data/models.json) release `models.json` | 187.5B | 18.75–62.5B | Hydrogen energy-model inputs, explicitly marked as unreleased architecture; not measured confidence limits |
| [This site's 0.8× price proxy](/LLMNews/en/2026/12/02/frontier-top30-model-parameters/) | ~1.68T | ~77.8B | Applying the rule to $7.50 per million output tokens; identical prices make the result identical for Hydrogen, not the weights |

**These are not endpoints of a credible interval.** The first two are assumptions about one predecessor, not independent Helium weight inspections. The third mixes hardware economics, utilization and commercial pricing; it is not an upper bound. Total and active size can move in opposite directions: more, narrower experts can increase resident weight storage while reducing per-token compute.

At one byte per parameter the three cases imply approximately **300 GB, 187.5 GB and 1,680 GB** of bare weights per replica, before scales, KV cache and runtime overhead. At [AA's](https://artificialanalysis.ai/models/gemini-helium) roughly 247 output tok/s, the linear-weight term `2 × active parameters × output rate` yields approximately **7.4, 9.3–30.9 and 38.4 TFLOP/s**. These are arithmetic terms normalized by the observable output rate, not measured Google hardware load. An API speed does not expose per-replica batching, internal reasoning and speculative work, attention, or routing. A reliable shard index and expert/top-k configuration could constrain total and active counts separately; a serving sweep with known hardware, precision and batching would offer only indirect constraints.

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
| Kimi K3.1 Pro | 43 | $4.59 |
| MiniMax-M4 Max | 43 | $1.91 |
| Qwen4 Max | 39 | $3.72 |
| DeepSeek V4.1 Flash 1214 Max | 38 | $0.97 |
| GLM-5.3-Flash Max | 26 | $0.81 |

Sources: [AA launch measurements](https://artificialanalysis.ai/articles/gemini-helium) and [v5.1 release and methodology](https://artificialanalysis.ai/articles/artificial-analysis-intelligence-index-v5-1). A dash means not listed here, not free. Scores from earlier index versions are not directly comparable. One index point is not evidence of a statistically or operationally meaningful lead.

On AA-Briefcase, Helium xhigh reaches 1753 overall Elo, near Astra Max's 1751, and leads Astra on presentation (1884 vs. 1802). This is good evidence for testing slide and report workflows, not proof of superior citations or factual substance. AA's two terminal tests improve versus Hydrogen from 55% to 62% and 50% to 59%, while Google's separate Terminal-Bench 4.1 comparison is only 59.7% to 60.0%, with Sonnet at 63.9% under its native harness. Do not average unlike protocols.

Google's [evaluation report](https://storage.googleapis.com/deepmind-media/gemini/gemini_helium_model_evaluation.pdf) reports GraphWalks BFS F1 at 256K–1M of 86.8% vs. 58.5% for Hydrogen and AutomationBench's all-five-attempts pass rate of 52% vs. 44%. On SWE-sweep, mini-SWE returns 9.1% vs. 5.3%, while Antigravity CLI returns 18.9% vs. 13.5%. Harnesses can substantially move the needle; Gemini also got audio in the video test while the comparison APIs were limited to frames.

The key downside: AA-Omniscience accuracy rose from 50% to 56% while hallucination rose from 8% to 18% at xhigh relative to Hydrogen xhigh. At Helium low and minimal, hallucination reached 30% and 59% in that test. These are benchmark behaviors, not general deployment failure probabilities. Evaluate abstention separately from accuracy.

With the same tasks, the same retry policy and no other cost differences, expected attempt cost per acceptance is C/p, where p is the per-attempt acceptance rate. If a production test actually reproduced the $3.80 vs. $1.14 attempt prices, Helium would need more than 3.33 times Sol’s acceptance rate to pay for itself through fewer failures alone. If Sol already passes 40%, even perfect Helium acceptance would not suffice. Add human checks, retry tool charges and lateness penalties in a real trial. Index points are not pass rates.

## Comparing Chinese models: higher composite score, but formidable Flash economics

**Helium xhigh leads 1214 Max by 17 AA v5.1 points, at $3.80 versus $0.97 per benchmark task, about 3.92× the cost.** Default Helium high leads by 12 points at about 2.35× the cost. In the same comparison, Helium xhigh leads Kimi K3.1 Pro by 12 points at about 17% lower benchmark cost; it leads MiniMax-M4 Max by the same 12 points at almost twice the price. Qwen4 Max costs about the same as Helium xhigh but trails by 16 points. These [AA v5.1 results](https://artificialanalysis.ai/leaderboards/models/) are not production invoices or application acceptance rates. The $0.97 estimate for 1214 is current; do not mix the old v5.0.2 estimate of $0.86 with this table.

| AA evaluation | Helium xhigh | DeepSeek 1214 Max |
|---|---:|---:|
| AA-Briefcase v1.1 (Elo) | 1,753 | 1,634 |
| Terminal-Bench 4.1 | 61.6% | 53.0% |
| Terminal-Bench-Science 0.1 | 59.0% | 30.5% |
| FrontierCode-AA 2.0 | 40.2% | 28.4% |
| HLE-Diamond | 64.7% | 33.1% |
| GDP.pdf v1.1 | 37.4% | 38.8% |

The [Helium](https://artificialanalysis.ai/models/gemini-helium) and [1214](https://artificialanalysis.ai/models/deepseek-v4-1-flash) model pages show that the gap is uneven. Science and HLE show large differences, while 1214 is 1.4 points ahead on GDP.pdf in this measurement; that does not establish significance. For an actual coding assistant, compare the packaged systems. On [AA Coding Agent Index v2.1](https://artificialanalysis.ai/agents/coding-agents/comparisons/antigravity-cli-vs-deepseek-harness), Helium xhigh + Antigravity CLI scores 50 at $1.73 and 15.0 minutes, while 1214 Max + DSH scores 49 at $0.43 and 19.4 minutes. The two High combinations both score 47, at $1.27 and $0.36 respectively. Different harnesses and a different benchmark are involved, so a one-point gap cannot be attributed to weights alone. The 17-point general-index lead does not carry over to these coding products.

**Budget your own tokens separately.** USD per million tokens: Google's rates below come from [AA's launch measurements](https://artificialanalysis.ai/articles/gemini-helium), and Flash rates from [DeepSeek’s official price list](https://api-docs.deepseek.com/quick_start/pricing/). Off-peak rates are not available at every hour or on third-party endpoints.

| Endpoint / time | Uncached input | Cached input | Output |
|---|---:|---:|---:|
| Google Helium | $1.50 | $0.075 | $7.50 |
| DeepSeek 1214 peak | $0.30 | $0.006 | $1.20 |
| DeepSeek 1214 off-peak | $0.15 | $0.003 | $0.60 |

For 100K billed input tokens and 20K billed output tokens including billed reasoning, the three routes in table order cost **$0.300 / $0.054 / $0.027** with no cache hits or **$0.17175 / $0.02754 / $0.01377** at the same 90% input cache hit rate. This fixed-token example does not mean identical work has identical token counts, cache hits or quality. AA reports about 166K and 235K output tokens and 11.2 and 16.8 weighted minutes for Helium xhigh and 1214 Max respectively. The times are estimates driven by output workload and rate, not real deployment P95.

**How I would choose:** start with 1214 for code and batch jobs with automated verification; escalate failures, timeouts or hard scientific tasks to Helium. Try Helium for presentations, but independently judge citations and conclusions in consequential documents. If your actual prices happened to be $0.97 and $3.80 and escalation required a full fresh Helium call, the API-only cost is $0.97 + escalation rate × $3.80. This beats sending everything to Helium xhigh only below roughly 74.5% escalation, and the routed system must still meet the same acceptance rate and P95 constraint. That threshold is a budgeting example, not a production policy.

## Read the LLMAgentBench protocol, not just the sortable row

[PR #70](https://github.com/ai-v5/LLMAgentBench/pull/70) reports 91.25 Helium (high) versus 91.21 Neon (high) for operator performance modeling, an unqualified 0.04-point gap. In the separate Test A, Helium's 88.89 mean and 100% delivery were measured without the former submission-length cap; every Helium submission exceeded the old cap. Neon replayed earlier answers with the cap relaxed; GLM5.3(2) Max was uncapped but all its outputs fit the old limit. None tells us what a fresh capped Helium run would do.

## How I would deploy it

![Deployment decision flow ]({{ '/assets/en/gemini-helium-model-intelligence.svg' | relative_url }})

Use high for verifiable batch work; escalate hard jobs to xhigh and keep independent checks plus flagship fallback for high-stakes or long-horizon tasks. Measure P95 end-to-end latency, first usable outcome, retries and rework. Optimize actual cost per independently accepted deliverable, not token speed or a quality score alone. undefined output tokens/sec and roughly 11 minutes of index-weighted task time; the two can coexist: fast decode is not short generation. Parallel agents can also wait on tools, quotas and the slowest branch.

**Bottom line:** a strong Hydrogen upgrade, a candidate to replace Opus on selected work, not blanket industry dominance. Evidence cutoff: December 20, 2026; proprietary parameter counts and unreported serving internals are not treated as known.
