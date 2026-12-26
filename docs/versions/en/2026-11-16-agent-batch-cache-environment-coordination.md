---
title: "Why Can More Agents Run Slower? Ling on Caches, Tools and Batch Completion Time"
date: 2026-11-16T04:41:00+08:00
summary: "An agent is a chain of model calls. Separate concurrency controls, preserve state across turns and advance long chains early to shorten the wait for the last task."
section: weekly
label: "Agent systems in depth"
tags: [Agents, Inference systems, KVCache, Scheduling, Rollout, Ling]
demo: false
sources:
  - title: "Reducing Batch Makespan for LLM Agent Workloads through Inference–Environment Coordination, v1, 2026-11-12"
    url: "https://arxiv.org/html/2611.16661v1"
  - title: "Paper version and submission time"
    url: "https://arxiv.org/abs/2611.16661"
permalink: /en/2026/11/16/agent-batch-cache-environment-coordination/v1/
translated_on: "2026-12-03"
source_sha256: 064c9274558e1bc69fda66d1055872c6a1ed458da208b9b1785ecab2f981034f
layout: post
lang: en
version_of: /en/2026/11/16/agent-batch-cache-environment-coordination/
alternate: /2026/11/16/agent-batch-cache-environment-coordination/v1/
---

## When does the batch finish, even if the GPUs are busy?

One fast agent tells us little about how quickly a thousand agents finish together.

Model inference is only part of the problem. Each trajectory alternates between inference, a tool call, waiting for a response and more inference. While waiting, it occupies a task slot, yet other requests can evict its cached history. When the tool returns, routing to a different machine may force a long context to be recomputed from scratch. Eventually most tasks are done, but a few long chains prevent the batch from moving to the next stage.

The November 12 technical report from Ant’s Ling team unifies these issues under one objective: **reduce batch makespan, the time from batch start until its last task finishes.** The workloads are batch processes such as model evaluation, synthetic data generation and RL rollout, with a different objective from simply minimizing first-token latency.

This article uses [arXiv v1](https://arxiv.org/html/2611.16661v1), submitted at 11:38 UTC on 2026-11-12. Sources were reviewed through 04:47 Beijing time on 2026-11-16. The experiments below are author-reported and were not independently reproduced. The paper provides algorithms and deployment settings. We could not verify public code for the complete implementation or a directly reproducible experiment package. Implementation on SGLang does not establish inclusion in a stable SGLang release.

## 1. An agent’s execution chain changes the performance model

Conventional inference load tests often treat requests independently. A request enters the queue, generates output and releases resources.

A multiturn agent introduces dependencies. Its second inference waits for the first tool call. Its third waits for the second environment operation. For example:

```text
Trajectory A: inference → tool queue → tool execution → inference → … → done
Trajectory B:             inference → tool execution → inference → … → done
Trajectory C:                         inference → tool queue → … → done
```

At any instant the system faces three distinct questions:

1. **How many trajectories may enter?** This is sample concurrency. A trajectory occupies a slot from admission to completion.
2. **How many environment operations may actually run?** Tool execution concurrency is constrained by CPUs, containers, external API quotas and other resources.
3. **Which ready inference request runs first, and where?** This determines load balance and whether cached history can be reused.

Collapsing all three into one `concurrency` setting can constrain both ends. Too low and GPUs wait for tools. Too high and tools overload while caches churn.

The objective also changes. Online chat usually cares about each user’s wait. Offline evaluation and synchronous rollout care more about when the last task finishes. **Minimizing mean request latency, mean task completion time and batch makespan are three different optimization problems.**

## 2. Cache capacity requires two kinds of state in the right proportions

Ling’s hybrid model combines attention and recurrent-state layers. Reusing history across turns requires both the KV cache and the corresponding recurrent state. A large recurrent-state pool cannot compensate for an undersized KV pool either.

Think of them as paired parts. Preserving each trajectory requires one share of KV and one of recurrent state. Capacity depends on which runs out first.

Let `M` be the total cache budget after weights and other runtime reservations. A typical trajectory needs `Fkv` for KV and `Fstate` for recurrent state. Then:

```text
Trajectories retained ≈ min(KV pool / Fkv, state pool / Fstate)
At balanced capacity: state pool / KV pool ≈ Fstate / Fkv
Reference capacity after balancing ≈ M / (Fkv + Fstate)
```

This estimates capacity. The paper approximates KV demand from mean final-turn context length in historical trajectories. It does not exactly cover long tails, allocation granularity or runtime fragmentation, nor guarantee optimal concurrency. It gives tuning a better starting point than guessing a default ratio.

Two implementation details matter:

- **The pools are partitioned statically before deployment. Capacity does not move between them at runtime.**
- Each trajectory retains its latest reusable recurrent state, rather than the states from every turn.

A short-context workload with many trajectories and a long-context workload with few can require very different state/KV ratios. A single configuration default says little about resource efficiency. [Paper §§3.1, 3.4](https://arxiv.org/html/2611.16661v1#S3)

### Doubling concurrency adds 70 minutes to batch completion

The Ling-3.1-Flash SWE-bench Multilingual experiment illustrates the effect. All three configurations use the same hardware and model: two TP8 workers on 16 H20 GPUs in total. Each was run three times. The table reports means.

| Metric | Original baseline, tuned concurrency | Baseline, concurrency increase only | Joint optimization |
|---|---:|---:|---:|
| Sample concurrency | 50 | 100 | 100 |
| Batch makespan, min | 234.1 | 304.1 | 185.1 |
| Input-token cache reuse | 98.20% | 80.41% | 98.27% |
| Newly computed prefill, million tokens | 19.30 | 211.81 | 17.93 |
| Mean TTFT, s | 2.54 | 11.81 | 5.88 |
| Mean TPOT, ms/token | 24.30 | 60.84 | 36.37 |

Raising only concurrency reduced cache reuse, multiplied new prefill by about 11 and added 70 minutes. Joint tuning of cache allocation, queueing and routing cut makespan by 39.1% against the same concurrency-100 baseline.

Compared with the original concurrency-50 baseline, the optimized batch finished 20.9% sooner even though per-request TTFT and TPOT were higher. **More work in flight allowed the batch to finish earlier at the expense of individual latency.** An online service with strict latency SLOs cannot simply adopt this operating point. [Table 2 and Appendix A.3](https://arxiv.org/html/2611.16661v1#A1.SS3)

## 3. The next turn must find retained cache and use it in time

### 1. Across workers: favor the original worker without pinning every request

LBCH routing assigns each trajectory a stable tag and selects a home worker by consistent hashing. Returning there on the next turn allows reuse of existing history.

Rigid affinity can create hotspots. Trajectories have different lengths and tool response times. Even an initially balanced assignment can develop uneven queues.

LBCH adds a load ceiling. If the home worker’s queued plus running requests exceed the allowed range, it searches along the hash ring for another eligible worker. Current request counts limit skew without inspecting full prompts or predicting remaining generation length.

Rerouting can sacrifice a cache hit. Staying home can increase queue time. The paper chooses **worker-local cache reuse without cross-worker cache migration**. It provides no global KV transport mechanism.

### 2. Within a worker: cached state can expire while a request waits

Routing affinity answers where to run. It leaves the start time open. Waiting in the local queue can still give other requests time to evict the cache.

RP scheduling records recently served trajectory tags and gives their follow-up requests priority. For these candidates it queries the actual matching prefix length and favors longer reusable prefixes. Other requests remain queued. The existing batch builder admits candidates according to resource constraints.

This saves scheduler work alongside recomputation. Running long-prefix matching and traversing the cache tree for an entire long queue every round can consume substantial CPU time. RP filters by tag and reuses previously calculated match lengths to limit repeated queries.

**The recent-tag table and cache-residency table differ.** A tag can outlive its KV, or KV can outlive its tag. Recorded match lengths can also become stale. The paper explicitly acknowledges these approximations. RP does not know every cache location exactly. [Paper §§3.2–3.3](https://arxiv.org/html/2611.16661v1#S3.SS2)

Our earlier [analysis of SGLang session routing]({{ '/en/2026/11/13/sglang-session-routing-cache/' | relative_url }}) discussed mismatched ingress engines and internal cache domains. Ling goes a step further: even with routing domains aligned, capacity and local queue order affect actual reuse. These are separate changes. The paper’s results cannot be credited to the routing proposal.

## 4. Three tool slots can serve more than three admitted agents

Suppose an external service can handle three tool tasks at a time.

One intuitive choice is to limit agent concurrency to three as well. But all three trajectories might be waiting on tools, leaving the GPU idle. They occupy task slots while using no inference resources.

The paper separates the gates. Admit more active trajectories but keep tool execution strictly limited to three. Some trajectories run inference while others execute tools. Tool capacity stays the same and the phases overlap better.

```text
Sample admission: up to 50 active trajectories
             ↓
       Inference-ready queue → GPU
             ↓
       Tool waiting queue → 3 execution slots
             ↓
       Return to the corresponding trajectory and resume inference
```

Again, more concurrency is not always better. Tools release follow-on inference at a finite rate. Additional samples eventually pile up in tool queues and consume cache. In replay, raising the restricted unified admission limit to 10 active trajectories cut makespan by about a third. Improvements began to flatten at 25 and 50.

**Our interpretation: both resource pools should inform sample admission, but their smaller execution capacity is an inadequate admission limit.** Set it using the mix of alternating phases, tool waits, cache-residency budget and acceptable queues.

## 5. Queue order helps determine which chains hold up the batch

Separating capacities can lengthen the tool queue. First-come, first-served (FCFS) need not produce the earliest batch finish.

CAAS follows an intuitive rule: **among tasks arriving around the same time, advance deeper execution chains first so their remaining work becomes visible earlier.**

It does not predict the final number of turns. Instead it ranks tasks in four stages:

1. Protect earlier arrival groups so recently arrived deep chains cannot repeatedly jump the queue.
2. Within a group, prioritize trajectories that have completed more inference turns.
3. At the same depth, break ties using coarse buckets of historical mean inference duration.
4. Resolve remaining ties by enqueue order.

The experiments use 30-second arrival groups and 1-second inference-duration buckets. These are experimental parameters with no claim to universal optimality.

CAAS changes the **dispatch order** of tool tasks. Tool slot counts, individual service times and agent actions stay the same. The aim is to reveal the rest of a long chain before most short jobs have finished. A deeper chain need not have more work remaining, so this heuristic gives no optimal-makespan guarantee. [Paper §4](https://arxiv.org/html/2611.16661v1#S4)

## 6. Where does the largest gain of 65% come from?

Attributing the whole system gain to CAAS would be incorrect. The live MCP-Atlas runs provide a valuable breakdown:

| Model | Original unified-admission baseline | Inference optimization + separate admission, FCFS tools | Switch tools to CAAS |
|---|---:|---:|---:|
| Ling-3.0-Flash | 466.1 min | 168.2 min | 163.0 min |
| Ling-3.1-Flash | 333.5 min | 140.5 min | 128.5 min |

Each configuration is the mean of three 500-task runs. Hardware is fixed within a model. All runs have three tool slots. Baseline sample concurrency is three, against 50 in both optimized configurations.

The first step already cuts makespan 63.9% and 57.9%, combining inference optimizations with separate admission. Switching Opt-FCFS to Opt-CAAS contributes the additional 3.1% and 8.5%. Calling 466.1→163.0 a 65% CAAS improvement conflates experimental stages.

Replay and live execution also differ. Replay fixes recorded environment responses and durations, making it suitable for policy comparisons. Live runs include generation randomness, external changes, failures and retries. The reported total includes those failures and retries. Task scores were broadly similar, although three-run means cannot prove strict quality equivalence. Some replay traces came only from successful executions, so replay cannot establish robustness across the complete failure distribution. [Paper §§5.3–5.4 and Appendix A](https://arxiv.org/html/2611.16661v1#S5.SS3)

### Why did the final 5% take longer when the batch finished earlier?

For Ling-3.1, the final 5% took 26.1 minutes in the original baseline and 35.3 minutes with Opt-CAAS. The tail interval alone suggests a regression, yet total makespan fell from 333.5 to 128.5 minutes.

The final 5% contained different tasks. With narrow admission, an ordinary task entering late can finish last. With broad admission, short tasks finish early and genuinely long trajectories remain at the end. The paper aligns tail-task turn counts by ID, supporting this explanation.

When comparing admission policies, inspect the full completion curve, batch endpoint and completion times matched by task ID. **Tail interval length loses comparability when the sample composition changes.**

## 7. Implications for training and inference system design

The following are engineering interpretations of the mechanisms, beyond the authors’ verified conclusions.

### 1. Include cache residency explicitly in admission control

HBM utilization alone is insufficient. Track active trajectories, their context length distribution, pressure in both state pools and new prefill. A busier GPU at higher concurrency may be recomputing old work.

During a concurrency sweep, plot makespan and new prefill tokens together. If new prefill spikes and makespan rebounds, check for cache thrashing before admitting more requests.

### 2. Measure tools and GPUs independently

An active task need not be using a GPU. A task waiting for a tool need not occupy a tool execution slot. Log admission, inference queueing, inference execution, tool queueing and tool execution separately, or capacity planning can target the wrong bottleneck.

### 3. Add model quality and version constraints for RL

When updates wait for the full rollout batch, shorter makespan has direct value. With asynchronous sample consumption, also measure sample age, policy-version skew and useful training sample throughput. The paper does not test asynchronous RL convergence or establish a corresponding reduction in time to the same reward.

### 4. Test online constraints before using an offline optimum

The paper shows that shorter makespan can coexist with higher per-request TTFT. Online agents also need user wait budgets, timeouts and fairness constraints. When prioritizing returning trajectories, check how long new tasks wait.

### 5. What further evidence matters beyond another peak speedup?

Would static pool sizes still fit a changed workload distribution? How do long tool waits interact with cache eviction? Can one ordering serve heterogeneous tool slots? How does it affect failures, retries and long-term fairness? Once code is released, can other hybrid models reproduce the results?

## Conclusion: from tokens to execution chains

The report’s contribution is to connect five decisions: **how to partition cache, how many samples to admit, where to send the next turn, which request runs first and which chain to release from its tool stage first.**

Local metrics remain useful in service of the overall objective. Avoiding one prefill recomputation or issuing a long chain’s tool call earlier can matter more than adding requests to a GPU batch. A favorable hit rate or tail percentile can also conceal a mismatched comparison group.

The test of a faster agent system is the same throughout: with resources and quality requirements held constant, when can it deliver the batch?
