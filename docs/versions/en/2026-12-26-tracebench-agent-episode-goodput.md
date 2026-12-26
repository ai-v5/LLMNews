---
title: "Why fast individual calls do not guarantee a responsive agent episode"
date: 2026-12-26T05:32:00+08:00
summary: "Recompute the public TraceBench DeepSeek 1214 comparisons, including first-token tails, joint request and episode latency attainment, and the capacity point where higher token throughput stops yielding more qualified episodes."
section: explainer
label: "Agent inference systems and measurement"
tags: [TraceBench, DeepSeek, SGLang, vLLM, Inference benchmarking]
demo: false
permalink: /en/2026/12/26/tracebench-agent-episode-goodput/v1/
translated_on: "2026-12-26"
source_sha256: fbe2b11dac5eacbe56af305e4970e72121eb6c7c9dc358c15b2b3b521484ff16
sources:
  - title: "TraceBench v1.0.0 dataset description"
    url: "https://github.com/ParticleAI/tracebench/blob/14cecc7c0c2f8a08d013eb9d9850755b3d011932/docs/DATASET.md"
  - title: "DeepSeek 1214 methodology and serving recipes"
    url: "https://github.com/ParticleAI/tracebench/blob/14cecc7c0c2f8a08d013eb9d9850755b3d011932/experiments/deepseek_1214/README.md"
  - title: "Published metrics CSV"
    url: "https://github.com/ParticleAI/tracebench/blob/14cecc7c0c2f8a08d013eb9d9850755b3d011932/experiments/deepseek_1214/published/metrics.csv"
  - title: "SLO and goodput implementation"
    url: "https://github.com/ParticleAI/tracebench/blob/14cecc7c0c2f8a08d013eb9d9850755b3d011932/tracebench/capacity.py"
  - title: "Workload and controls"
    url: "https://github.com/ParticleAI/tracebench/blob/14cecc7c0c2f8a08d013eb9d9850755b3d011932/experiments/deepseek_1214/study.py"
  - title: "Recorded-measurement verification program"
    url: "https://github.com/ParticleAI/tracebench/blob/14cecc7c0c2f8a08d013eb9d9850755b3d011932/experiments/deepseek_1214/reproduce.py"
layout: post
lang: en
version_of: /en/2026/12/26/tracebench-agent-episode-goodput/
alternate: /2026/12/26/tracebench-agent-episode-goodput/v1/
---

Evidence cutoff: December 26, 2026, 05:32 Beijing time. This article examines ParticleAI's pinned TraceBench v1.0.0, first published on December 23, and its accompanying measurements. We independently recomputed the public CSV and checked the scoring code; we did not rerun the GPUs or evaluate actual task intelligence.

## The takeaway: tokens per second are not enough

On one eight-B200 host, two groups of four GPUs served DeepSeek-V4.1-Flash-1214 with different fixed engine recipes. At two coding episode starts per second, the SGLang recipe achieved a P90 time to first token (TTFT) of 1.38 seconds, versus 8.73 seconds for the vLLM recipe. At P99 the ordering reversed: 25.74 versus 11.03 seconds.

More importantly, about 91.2% of SGLang requests met both the first-token and subsequent-generation latency gates, but only 53.1% of episodes passed. The other configuration achieved 16.7% and 4.2%, respectively. This is not model accuracy: episode attainment means **every necessary call in the dependency chain met the latency requirements**.

Our recomputation across five load points shows that qualifying tokens/s/GPU for the SGLang recipe peaked at roughly 442 with four episode starts per second, whereas qualifying episodes/GPU-hour peaked at one start per second (about 701). Adding load can make the GPU produce more qualifying tokens while reducing the number of whole chains delivered within the agreed call latency targets.

These measurements do not establish a universal engine ranking. Admission limits, prefill scheduling, memory fractions and graph configurations differ. The engineering lesson is that **an agent benchmark needs episodes with dependencies, not just individual requests; capacity planning needs tail latency and episode goodput together.**

## 1. Why random standalone prompts do not reproduce agent traffic

An agent workflow often alternates model calls with tools and their results. The next call may depend on the previous call's completion. Repeated requests also keep much of their existing history, appending comparatively few new tokens when a tool replies.

![Three-call episode: dependencies, reusable prefixes and latency gates]({{ '/assets/en/tracebench-episode-flow.svg' | relative_url }})

TraceBench's main dataset contains 5,000 sequential coding episodes, 122,793 calls and 25 windows from one free inference route. It replaces the actual content with numeric token IDs, retaining request lengths, shared prefixes, dependencies and delays. The semantics of actual tasks and model outputs are not part of the dataset.

| Main dataset metric | Median | P90 | P99 |
| --- | ---: | ---: | ---: |
| Calls per episode | 16 | 53 | 129 |
| Input tokens per call | 65,344 | 159,713 | 298,724 |
| Output tokens per call | 318 | 1,703 | 7,391 |
| Delay after prior completion | 2.59 s | 24.05 s | 235.06 s |

Across 117,793 adjacent request pairs, 97.3718% of successor input tokens belong to complete 64-token prefix blocks shared with the preceding input. At 256-token granularity that figure is 97.2553%. The difference is only 0.1165 percentage points, but the unmatched input shrinks by 4.24% relative to the original unmatched count. That is not a 4.24% reduction in GPU time.

These are **reuse opportunities**, not measured cache hits. Realized reuse depends on cache capacity, routing, eviction, block size, tool delays and whether the relevant state can be restored. Context compression, branching and reconstructed histories can behave differently. The main corpus excludes branching, with separate parallel cases available. The sample is concentrated in the second screened week (71.9%); it is not a random sample of all production agents.

Synthetic IDs also change DSpark acceptance, expert routing and stopping behavior. The generated text need not be consistent with the pre-recorded history of later calls, so the replay does not establish actual tool success or task quality.

## 2. What the experiment controls, and what it does not

The experiment fixes one 1214 checkpoint revision, four B200s per engine and configurations derived from each engine's AgentX 24-client recipe. The two groups run on distinct GPU/NUMA groups of one eight-GPU host, with clients connected directly over loopback. vLLM 0.35.0 and SGLang 1.0.0 use five-token DSpark with native acceptance, not a forced acceptance rate; inputs are synthetic and outputs have fixed budgets.

| Setting | SGLang recipe | vLLM recipe |
| --- | --- | --- |
| Devices per group | 4× B200 / TP4 | 4× B200 / TP4 |
| Active sequence limit | 8 | 4 (allocated for 64) |
| Scheduling | Shortest-prefill-first, 8192-token chunks, etc. | Own fixed 24-client recipe |
| Comparison object | Entire deployment configuration | Entire deployment configuration |

Equal weights and hardware do not control individual scheduler parameters. See the [experiment recipes](https://github.com/ParticleAI/tracebench/blob/14cecc7c0c2f8a08d013eb9d9850755b3d011932/experiments/deepseek_1214/README.md) for exact memory and graph flags. The result compares entire deployment recipes, not a causal ablation of one algorithm.

There are two easily confused workload types:

- **Closed loop:** fixed number of clients; each advances to more work after earlier calls finish. At 16 clients over 120 seconds with delays compressed 50×, the median output throughput is 877.6 versus 645.1 tok/s/GPU; latency-qualified throughput is 792.6 versus 43.5. Median completed requests are 692 versus 501. The faster side advances through more turns, so the two sides do not complete an identical request set.
- **Open loop:** from the 256K edition, the authors screened 383 relatively short episodes (at most 20 seconds of recorded delays and at most 3,200 output tokens per episode), sampling 96 without replacement per trial. Root requests start on a schedule, while later calls retain dependencies and uncompressed tool gaps. Time includes the drain to completion. Each tested rate has three valid paired trials. A rate of 2/s means two episode starts per second, not two model calls per second.

The study scheduled 22 settings with three trials each. A fixed-length control pair and its replacement were excluded for late dispatch, leaving 65 valid pairs. We use only `paired_valid=True` rows of the published CSV. Each statistic is computed per trial, then summarized by its median across three valid pairs, not by pooling individual samples into one percentile.

## 3. Winning P90 while losing P99

For evenly spaced starts at two episodes per second:

| Metric (median across trials) | SGLang | vLLM |
| --- | ---: | ---: |
| Requests | 629 | 629 |
| P90 TTFT | 1.381 s | 8.732 s |
| P99 TTFT | 25.740 s | 11.029 s |
| P90 subsequent TPOT | 5.78 ms | 3.71 ms |
| Raw output tok/s/GPU | 460.6 | 401.0 |
| Latency-qualified output tok/s/GPU | 423.4 | 59.8 |
| Joint request attainment | 91.2% | 16.7% |
| Whole-episode attainment | 53.1% | 4.2% |
| Elapsed duration including drain | 84.99 s | 97.63 s |

Gates are effective TTFT ≤ 1.5 seconds and subsequent TPOT ≤ 20 ms. The scorer's effective TTFT adds client dispatch lag from the scheduled due time to actual dispatch. CSV TTFT percentiles instead report request TTFT; do not conflate them. TPOT is the average interval for measurable subsequent tokens, not the maximum gap between any two tokens. Missing valid streaming measurements on multi-token responses can be marked unknown, rather than assumed instantaneous. In these rows no request or episode had an unknown score.

An 84% P90 reduction coexists with a 25-second P99. This is consistent with shorter requests being prioritized while a minority of long requests remain queued, but there is no ablation that changes scheduling alone: the tail cannot be attributed solely to shortest-prefill-first or any one KV setting. Public cache receipts are around 83.9% and 84.8%, respectively; higher cache hit rate alone does not explain the result.

![Arrival rate versus latency-qualified token and episode throughput]({{ '/assets/en/tracebench-goodput-curve.svg' | relative_url }})

As the offered load increases, two different capacity points emerge.

## 4. Capacity planning: more tokens can mean fewer whole chains delivered

All five rates below use evenly spaced episode root arrivals, including follow-on requests and the drain. We calculate qualifying episodes from public fields:

`qualifying episodes/GPU-hour = episode_slo × episodes × 3600 / (seconds × 4)`

We apply the formula to each trial before taking the median across the three paired trials, avoiding multiplication of unrelated medians. An episode qualifies if every necessary call satisfies the joint latency gates. This study has no separate absolute episode duration gate.

| Episode starts/s | Engine | Qualified tok/s/GPU | Request attainment | Episode attainment | Qualified episodes/GPU-hour |
| ---: | --- | ---: | ---: | ---: | ---: |
| 0.5 | SGLang | 189.9 | 99.8% | 99.0% | 411 |
| 0.5 | vLLM | 189.3 | 99.8% | 99.0% | 409 |
| 1 | SGLang | 346.0 | 98.9% | 92.7% | 701 |
| 1 | vLLM | 332.8 | 97.8% | 85.4% | 640 |
| 2 | SGLang | 423.4 | 91.2% | 53.1% | 505 |
| 2 | vLLM | 59.8 | 16.7% | 4.2% | 35 |
| 4 | SGLang | 441.7 | 89.4% | 41.7% | 433 |
| 4 | vLLM | 46.8 | 11.6% | 0% | 0 |
| 8 | SGLang | 409.6 | 86.1% | 26.0% | 281 |
| 8 | vLLM | 31.8 | 7.5% | 0% | 0 |

Increasing offered load from one to four starts per second raises SGLang's qualifying tok/s/GPU by about 27.6%, yet reduces qualifying episodes/GPU-hour by about 38.3%. Episode attainment drops 51 percentage points. For a service objective requiring at least 95% of episodes to have all calls meet the gates, only the 0.5/s point for both recipes has a passing median among these five discrete settings. With a 90% objective, the 1/s SGLang point also qualifies. Three trials do not establish production confidence bounds; do not turn these numbers directly into an SLA.

Why does a single small delay matter so much? Suppose a chain has 16 steps, each independently meeting a latency gate with a 99% probability. The probability that all pass is 0.99^16 ≈ 85.1%. At 95% per step the result is 44.0%. At 99% for 53 steps it is only about 58.7%. These are toy examples of a multiplicative effect, not a model fitted to TraceBench. Real request lengths, delays and congestion are correlated, and failures may cluster by episode type. The median of 16 calls in the full corpus also differs from the shorter open-loop subset.

## 5. Shared prefixes are not optional: a controlled change to the workload

To separate prefix reuse from chain structure, TraceBench keeps the same open-loop dependencies, input/output lengths and tool gaps but gives each call an independent synthetic token namespace. This removes shared prefixes. Under the two fixed recipes:

| Two episode starts/s | Ordinary prefix reuse opportunities | Private prefixes | Decline |
| --- | ---: | ---: | ---: |
| SGLang qualified tok/s/GPU | 423.4 | 128.7 | 69.6% |
| vLLM qualified tok/s/GPU | 59.8 | 12.4 | 79.2% |

P99 TTFT changes from 25.74 to 110.45 seconds and from 11.03 to 29.46 seconds, respectively. Both have a median of 629 requests. This control is more informative than randomly sampling thousands of standalone prompts: the length profile is retained while the opportunity to reuse shared history is removed. It is not equivalent to toggling one KV operator, since changing token content can change native speculation acceptance and other behaviors. The difference between serving configurations cannot be attributed entirely to cache. A cleaner follow-up would fix token inputs and vary prefix caching, routing and capacity within each engine.

## 6. A practical cluster acceptance plan

A minimal benchmark grid that can still locate bottlenecks:

1. **Match the contract.** Fix model fingerprint, precision, parallelism, hardware and host, output budgets, context window, sampling and DSpark strategy. Record admission limits and measured acceptance lengths. Compare fixed deployment presets as systems; change one variable at a time to assign causal gains. C1 or compressed tool waits can measure decode limits, not general capacity.
2. **Preserve real chain structure.** Sweep open-loop episode start rates, burstiness, context lengths, prefix sharing and tool gaps. Include parallel branches, retries and compaction. At each load keep the same task set, randomize paired run order and include drain; report arrivals, completions, missing latency evidence and actual dispatch lag.
3. **Measure delivery as well as the system.** Track TTFT P50/P90/P99, TPOT/ITL tails, queues, first-token phases, speculation acceptance, HBM/host occupancy and actual cache hit bytes, preemption and recomputation. Report raw tokens/s, jointly latency-qualified tokens/s, qualifying episodes/hour, energy and total cost separately.
4. **Run a separate task-verified cohort.** Keep the same model, tools and sandbox, but use genuine inputs and outputs; measure correctness, task acceptance, timeouts, retries and safety failures. Correct tasks delivered within deadline per node-hour is a useful final operating metric. TraceBench's anonymous replay cannot fill that column.
5. **Use controls to locate tail causes.** Within the same engine/kernel, vary admission, shortest-prefill-first, fair queuing and cache budget individually. Check especially whether long requests repeatedly lose their place to short requests, and fairness after a session returns from a tool wait. P99 reversal alone does not prove the cause.

Our earlier [Chitu 950DT low-latency analysis](https://ai-v5.github.io/LLMNews/en/2026/12/16/chitu-950dt-deepseek-low-latency/) explains why fixed acceptance AgentX replay is distinct from natural generation; the [Skydive analysis](https://ai-v5.github.io/LLMNews/en/2026/12/20/skydive-realtime-desktop-inference/) explains why local response time is not whole-task elapsed time. TraceBench adds reproducible open-loop evidence on multi-call dependencies, supplying a capacity metric separate from intelligence and single-call tokens/s. These are complementary evidence; hardware, acceptance and workloads differ and should not be directly compared.

## 7. How to check the numbers

After checking out the pinned upstream version, `uv run --python 3.12 --script experiments/deepseek_1214/reproduce.py` verifies the published archived measurements and charts on a machine without GPUs or model weights (the first run may download Python and plotting packages). Here we independently read the [CSV](https://github.com/ParticleAI/tracebench/blob/14cecc7c0c2f8a08d013eb9d9850755b3d011932/experiments/deepseek_1214/published/metrics.csv), retained `paired_valid=True` rows, grouped by engine, workload family and rate, and checked the scoring and denominators in [capacity.py](https://github.com/ParticleAI/tracebench/blob/14cecc7c0c2f8a08d013eb9d9850755b3d011932/tracebench/capacity.py). We did not execute the complete archival verification script or rerun the hardware.

The main lesson is not a new leaderboard. A GPU can look increasingly busy in a report while agents take longer and become less likely to respond within their latency requirements. Capacity only has a clear delivery meaning when **workload, causal dependencies, quality verification and the latency contract** are measured together.
