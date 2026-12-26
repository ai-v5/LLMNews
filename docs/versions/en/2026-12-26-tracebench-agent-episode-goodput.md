---
layout: post
lang: en
permalink: /en/2026/12/26/tracebench-agent-episode-goodput/v2/
version_of: /en/2026/12/26/tracebench-agent-episode-goodput/
alternate: /2026/12/26/tracebench-agent-episode-goodput/v2/
title: "Latency-qualified agent episodes peak before token throughput"
date: 2026-12-26T05:32:00+08:00
summary: "TraceBench’s public 1214 data reveals first-token tails, joint call and episode latency attainment, and the point where higher token throughput yields fewer qualified episodes."
section: explainer
label: "Agent inference systems and measurement"
tags: [TraceBench, DeepSeek, SGLang, vLLM, Inference benchmarking]
demo: false
translated_on: "2026-12-26"
source_sha256: "7b5ac302eb47a33b62f779349649ee84f5c08a1fb4d56bd11e978af584676a23"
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
---

A GPU can deliver more tokens each second while finishing fewer agent episodes within their latency requirements. The pinned TraceBench v1.0.0 release from ParticleAI dates to December 23, and the evidence cutoff is December 26, 2026, 05:32 Beijing time. We used the pinned version of the repository to independently recompute the published CSV and check the scoring code, without rerunning the GPUs or evaluating actual task intelligence.

## Episode throughput peaks before token throughput

Two groups of four B200s on one eight-GPU host ran DeepSeek-V4.1-Flash-1214 using different fixed engine recipes. At two coding episode starts per second, SGLang's P90 time to first token (TTFT) was 1.38 seconds to vLLM's 8.73 seconds; at P99 it was 25.74 versus 11.03 seconds, reversing the order.

SGLang met both the first-token and subsequent-generation gates on about 91.2% of requests, yet only 53.1% of episodes had **every necessary call in their dependency chain meet the latency requirements**; the other recipe reached 16.7% and 4.2%, respectively, under latency gates that never score model accuracy.

Across five load points, recomputing the records puts SGLang's peak qualifying tokens/s/GPU at approximately 442 with four episode starts per second. Its peak qualifying episodes/GPU-hour falls at one start per second (about 701). As more load arrives, the GPU may produce more latency-qualified tokens and still deliver fewer complete chains within the call latency targets.

The recipes differ in admission limits, prefill scheduling, memory fractions and graph settings, so a general engine ranking would stretch the evidence. For an agent service, use dependent episodes as the benchmark unit and size capacity against both episode goodput and tail latency.

## 1. Each new call inherits the previous history

The alternation of model and tool calls often forces a successor to wait for its predecessor to finish. When a tool returns, the request often appends comparatively few tokens to a largely unchanged history.

![Three-call episode: dependencies, reusable prefixes and latency gates]({{ '/assets/en/tracebench-episode-flow.svg' | relative_url }})

TraceBench collected 5,000 sequential coding episodes comprising 122,793 calls over 25 windows from one free inference route; numeric token IDs stand in for actual content, retaining request lengths, shared prefixes, dependencies and delays while leaving out task semantics and actual model outputs.

| Main dataset metric | Median | P90 | P99 |
| --- | ---: | ---: | ---: |
| Calls per episode | 16 | 53 | 129 |
| Input tokens per call | 65,344 | 159,713 | 298,724 |
| Output tokens per call | 318 | 1,703 | 7,391 |
| Delay after prior completion | 2.59 s | 24.05 s | 235.06 s |

Of 117,793 adjacent request pairs, 97.3718% of successor input tokens fall in complete shared 64-token prefix blocks, versus 97.2553% at 256-token granularity. The 0.1165-percentage-point difference reduces unmatched input by 4.24% relative to the original unmatched count. A GPU time saving of 4.24% would require a separate measurement.

How much of that **reuse opportunity** becomes an actual hit depends on capacity, routing, eviction, block sizes, tool waits and state restoration. Context compaction, branching or reconstructed histories can produce quite different patterns. The main corpus excludes branches (parallel cases are separate) and draws 71.9% of samples from the second screened week, so generalizing to a random cross-section of production agents would be premature.

Synthetic IDs may alter DSpark acceptance, expert routing and stopping behavior, and the text a model generates may diverge from the history recorded for later calls; tool success and task quality remain outside the replay's scope.

## 2. Same checkpoint and host, different deployment recipes

On separate GPU/NUMA groups of an eight-GPU host, with clients on loopback, the study fixes a 1214 checkpoint revision and four B200s per engine, using each engine's AgentX 24-client recipe as the starting point. vLLM 0.35.0 and SGLang 1.0.0 both use five-token DSpark at native acceptance (with no artificially forced rate) on synthetic inputs with fixed output budgets.

| Setting | SGLang recipe | vLLM recipe |
| --- | --- | --- |
| Devices per group | 4× B200 / TP4 | 4× B200 / TP4 |
| Active sequence limit | 8 | 4 (allocated for 64) |
| Scheduling | Shortest-prefill-first, 8192-token chunks, etc. | Own fixed 24-client recipe |
| Comparison object | Entire deployment configuration | Entire deployment configuration |

The [experiment recipes](https://github.com/ParticleAI/tracebench/blob/14cecc7c0c2f8a08d013eb9d9850755b3d011932/experiments/deepseek_1214/README.md) specify each set of memory and graph flags. The comparison holds weight and hardware constant while leaving scheduler and other deployment parameters free to differ, so the figures describe whole deployment recipes; assigning a gain to a particular algorithm needs its own ablation.

The two workloads exercise different aspects of the service:

- **Closed loop:** a fixed client population advances after previous calls finish. With 16 clients, 120 seconds and gaps compressed 50×, median output throughput reaches 877.6 versus 645.1 tok/s/GPU, qualified throughput 792.6 versus 43.5 and completed requests 692 versus 501; the faster side advances through more turns and thus completes a different set of requests.
- **Open loop:** the authors screen 383 short episodes from the 256K edition (at most 20 seconds of recorded delays and 3,200 output tokens per episode), then sample 96 without replacement each trial. Root requests begin on a schedule, with later calls preserving dependencies and uncompressed tool gaps. Timing includes the drain, with three valid paired trials per rate. Here 2/s refers to episode starts; later model calls add further load.

The experiment scheduled 22 settings at three trials apiece; a fixed-length control pair and its replacement were excluded for late dispatch, leaving 65 valid pairs. All calculations here retain only CSV rows marked `paired_valid=True` and take the median of the three trial-level statistics, rather than pooling individual requests into a percentile.

## 3. P90 improves sharply and P99 reverses

Evenly spaced starts at two episodes per second produce the following:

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

The gates use effective TTFT ≤ 1.5 seconds, including client lag between scheduled and actual dispatch, and subsequent TPOT ≤ 20 ms. The CSV TTFT percentiles still use request TTFT, so the two quantities should be kept separate. TPOT averages the measurable subsequent-token intervals, leaving maximum gaps outside that statistic. If a multi-token response lacks valid streaming times, the scorer can mark it unknown rather than assume instant generation; these rows have zero unknown requests or episodes.

An 84% reduction at P90 sits alongside a 25-second P99, consistent with shorter requests getting priority while some long requests wait. A scheduling-only ablation would be needed before assigning the result to shortest-prefill-first or a particular KV setting. Reported cache receipts of around 83.9% and 84.8% offer little explanation on their own.

![Arrival rate versus latency-qualified token and episode throughput]({{ '/assets/en/tracebench-goodput-curve.svg' | relative_url }})

The capacity curves diverge as arrivals increase.

## 4. Size the service for completed chains per GPU-hour

The five evenly spaced episode start rates include follow-on calls and the drain; compute qualifying episodes from these public fields:

`qualifying episodes/GPU-hour = episode_slo × episodes × 3600 / (seconds × 4)`

Apply the formula to each trial, then take the median of the three paired trials to avoid mixing unrelated medians. An episode qualifies once every necessary call has cleared both latency gates; the experiment sets no separate absolute episode deadline.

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

Going from one to four starts per second gives SGLang 27.6% more qualifying tok/s/GPU but costs roughly 38.3% of its qualifying episodes/GPU-hour, with episode attainment down 51 percentage points. If at least 95% of chains must meet the gates on every call, only the 0.5/s median for each recipe passes among the five loads; at 90%, SGLang's 1/s point passes too, though three trials provide insufficient confidence to turn those discrete settings into a production SLA.

Consider a 16-step chain with independent 99% per-step attainment: all calls pass with probability 0.99^16 ≈ 85.1%. Dropping to 95% per step yields 44.0%. At 99% across 53 steps, the probability reaches only about 58.7%. This toy arithmetic illustrates the multiplicative effect without fitting TraceBench, where congestion, request lengths and delays may correlate and failures can cluster by episode type. Also, the full dataset's 16-call median differs from the shorter open-loop subset.

## 5. Removing shared history makes the tail worse

TraceBench preserves input/output lengths, dependencies and tool gaps, but assigns each call a private synthetic namespace to remove shared prefixes; the same two deployment recipes then give:

| Two episode starts/s | Ordinary prefix reuse opportunities | Private prefixes | Decline |
| --- | ---: | ---: | ---: |
| SGLang qualified tok/s/GPU | 423.4 | 128.7 | 69.6% |
| vLLM qualified tok/s/GPU | 59.8 | 12.4 | 79.2% |

P99 TTFT rises from 25.74 to 110.45 seconds and from 11.03 to 29.46 seconds with a median of 629 requests each. Randomly sampling thousands of standalone prompts would lose that useful control: here the length profile survives but the opportunity to reuse shared history disappears. New token IDs may also change native speculative acceptance and other behavior, leaving the cache share of the gap uncertain; isolate it by keeping tokens fixed and varying prefix caching, routing and capacity inside each engine.

## 6. Cluster acceptance tests that locate the bottleneck

A small but informative benchmark grid:

1. **Match the contract.** Fix the model fingerprint, precision, parallelism, hardware and host, output budgets, context window, sampling and DSpark strategy, recording admission limits and measured acceptance lengths. Compare presets as systems and vary one parameter at a time for causal attribution. C1 or compressed waits isolate decode limits rather than service capacity.
2. **Reproduce the chain.** Sweep open-loop episode rates, burstiness, context lengths, prefix sharing and tool gaps, including parallel branches, retries and compaction. Use the same tasks at each load, randomized paired order and drain, recording arrivals, completions, missing latency evidence and dispatch lag.
3. **Count delivered work.** Record TTFT P50/P90/P99, TPOT/ITL tails, queues and first-token phases, speculation acceptance, HBM/host occupancy and actual cache hit bytes, preemptions and recomputation. Report raw tokens/s, jointly qualified tokens/s, qualifying episodes/hour, energy and total cost separately.
4. **Verify real tasks separately.** With the model, tools and sandbox fixed, use actual inputs and outputs to measure correctness, task acceptance, timeouts, retries and safety failures. Ultimately count correct tasks delivered by deadline per node-hour, a metric unavailable from TraceBench's anonymous replay.
5. **Isolate tail effects.** Vary admission, shortest-prefill-first, fair queues and cache budget within the same engine/kernel and check whether short requests repeatedly displace long ones or sessions returning from tool waits receive fair scheduling. The P99 reversal is a diagnostic lead; assigning a cause requires that controlled test.

Our earlier [Chitu 950DT low-latency analysis](https://ai-v5.github.io/LLMNews/en/2026/12/16/chitu-950dt-deepseek-low-latency/) distinguishes fixed-acceptance AgentX replay from natural generation; the [Skydive analysis](https://ai-v5.github.io/LLMNews/en/2026/12/20/skydive-realtime-desktop-inference/) separates local response time from whole-task duration. TraceBench adds reproducible open-loop evidence on dependent calls and measures capacity separately from intelligence and single-call tokens/s, complementing the two earlier experiments whose different hardware, acceptance and workloads preclude a head-to-head comparison.

## 7. The public CSV supports trial-level verification

With the pinned upstream checkout, `uv run --python 3.12 --script experiments/deepseek_1214/reproduce.py` checks the archived measurements and charts without GPUs or model weights (the first run may fetch Python and plotting packages). We instead independently read the [CSV](https://github.com/ParticleAI/tracebench/blob/14cecc7c0c2f8a08d013eb9d9850755b3d011932/experiments/deepseek_1214/published/metrics.csv), filtered `paired_valid=True`, grouped by engine, workload family and rate, and checked scoring and denominators against [capacity.py](https://github.com/ParticleAI/tracebench/blob/14cecc7c0c2f8a08d013eb9d9850755b3d011932/tracebench/capacity.py), without running the full archival verification program or the hardware again.

Rather than another engine leaderboard, the useful lesson is that a busier GPU can leave agents slower and less likely to meet their latency contract. Measure **workload, causal dependencies, quality verification and the latency contract** together to give capacity a concrete delivery meaning.
