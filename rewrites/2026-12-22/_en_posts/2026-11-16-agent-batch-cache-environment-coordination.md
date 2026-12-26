---
title: "More Concurrent Agents, Slower Batches: Ling on Cache, Tools, and Makespan"
date: 2026-11-16T04:41:00+08:00
summary: "Treat agents as multi-turn execution chains: decouple sample and tool concurrency, balance hybrid state caches, and advance long chains early to finish the whole batch sooner."
last_modified_at: "2026-12-22"
section: weekly
label: "Agent systems in depth"
tags: [Agents, Inference systems, KVCache, Scheduling, Rollout, Ling]
demo: false
sources:
  - title: "Reducing Batch Makespan for LLM Agent Workloads through Inference–Environment Coordination, v1, 2026-11-12"
    url: "https://arxiv.org/html/2611.16661v1"
  - title: "Paper version and submission time"
    url: "https://arxiv.org/abs/2611.16661"
permalink: /en/2026/11/16/agent-batch-cache-environment-coordination/
translated_on: "2026-12-22"
source_sha256: "b1c18ac1e93fe4242ca3e2b7995d5fd1c81e680ab18cea0b12fd0fc0d44838d8"
---

## Stop staring at GPU utilization; ask when the batch finishes

One fast agent does not guarantee a fast thousand-agent batch.

The bottleneck is rarely single-step decoding. Every trajectory loops through inference, a tool call, waiting for the response, and more inference. While it waits, it holds onto a task slot while other traffic can evict its cached history from memory. Once the tool returns, routing can land it on a different machine and force a long context to be recomputed from scratch. Late in the run, most short tasks are already done, leaving a handful of long chains to stall the entire batch.

A November 12 technical report from Ant's Ling team pulls these pieces under one objective: **cut batch makespan**, the elapsed time from batch start to the final task finishing. The target workloads are batch pipelines such as model evaluation, synthetic data generation, and RL rollout, which optimize for a completely different goal than minimizing first-token latency.

This piece draws on [arXiv v1](https://arxiv.org/html/2611.16661v1) (submitted UTC 2026-11-12 11:38), with experiment figures taken from the paper. The authors implement the system on SGLang and document the algorithms and deployment configuration; public code, a reproducible artifact package, and whether the policies ship in a stable SGLang release sit outside the paper's deliverables, so our focus here is the design itself.

## 1. Switch the performance model: agents are execution chains, not independent requests

Standard inference load tests treat requests as independent, one-shot events: arrive, queue, stream tokens, release resources.

Multi-turn agents carry tight sequential dependencies. Turn 2 waits for tool call 1 to return; turn 3 waits for environment step 2 to complete:

```text
Trajectory A: inference -> tool queue -> tool execution -> inference -> ... -> done
Trajectory B:              inference -> tool execution -> inference -> ... -> done
Trajectory C:                           inference -> tool queue -> ... -> done
```

At any moment, the scheduler is answering three distinct questions at once:

1. How many trajectories may enter? That is sample concurrency; each trajectory holds a slot from admission until completion.
2. How many environment operations may actually run? That is tool execution concurrency, bounded by CPUs, containers, and external API quotas.
3. Which ready inference request runs next, and on which worker? That governs load balance and historical cache reuse.

Cramming all three knobs into one `concurrency` setting hurts both sides: set it too low and GPUs idle on tools; set it too high and tools saturate while caches thrash.

The metric shifts too. Online chat cares about each user's wait. Offline evaluation and synchronous rollout care about when the last task lands. Lowest mean request latency, lowest mean task completion time, and shortest batch makespan are three different optimization problems.

## 2. Layer 1: balance both state pools in cache

Ling's hybrid architecture mixes attention layers with recurrent-state layers. Reusing history across turns takes both the KV cache and its matching recurrent state; a huge state pool paired with a starved KV pool fails just as hard.

Think of them as matched parts: keeping one active trajectory alive needs one share of KV and one share of recurrent state. Whichever runs dry first caps total capacity.

After weights and runtime reservations, let `M` be the total cache budget, `Fkv` the KV footprint of a typical trajectory, and `Fstate` its recurrent-state footprint:

```text
Retained trajectories ≈ min(KV pool / Fkv, state pool / Fstate)
At balance: state pool / KV pool ≈ Fstate / Fkv
Balanced reference capacity ≈ M / (Fkv + Fstate)
```

Treat these formulas as a tuning starting point: the paper estimates `Fkv` from the mean final-turn context length of historical trajectories, so real deployments still need headroom for length tails, allocation granularity, and runtime fragmentation.

Two implementation constraints matter:

- Both pools are statically partitioned before deployment; capacity does not migrate between them at runtime.
- Each trajectory keeps only its latest reusable recurrent state rather than saving every prior turn.

As a result, a short-context, high-trajectory workload and a long-context, low-trajectory workload want very different state-to-KV ratios. Hardcoding one global default wastes memory even when utilization looks high. [Paper §§3.1, 3.4](https://arxiv.org/html/2611.16661v1#S3)

### A counterexample: doubling concurrency adds 70 minutes

The Ling-3.1-Flash run on SWE-bench Multilingual makes this painfully concrete. All three settings run the same model on two TP8 workers (16 H20 GPUs total), averaged across three runs each.

| Metric | Original baseline, tuned concurrency | Baseline, higher concurrency only | Joint optimization |
|---|---:|---:|---:|
| Sample concurrency | 50 | 100 | 100 |
| Batch makespan, min | 234.1 | 304.1 | 185.1 |
| Input-token cache reuse | 98.20% | 80.41% | 98.27% |
| Newly computed prefill, million tokens | 19.30 | 211.81 | 17.93 |
| Mean TTFT, s | 2.54 | 11.81 | 5.88 |
| Mean TPOT, ms/token | 24.30 | 60.84 | 36.37 |

Cranking concurrency from 50 to 100 alone drops cache reuse from 98.20% to 80.41% and spikes newly computed prefill roughly 11x, from 19.30M to 211.81M tokens. Those 16 H20s look busier, yet they burn compute redoing work and stretch the batch by 70 minutes.

With cache ratios, queueing, and routing tuned together at the same concurrency of 100, new prefill drops back to 17.93M tokens. Makespan falls 39.1% below the concurrency-100 baseline and 20.9% below the original concurrency-50 baseline. The trade-off is explicit: mean TTFT rises from 2.54 s to 5.88 s and TPOT goes from 24.30 ms to 36.37 ms. More in-flight work and higher per-request latency buy an earlier finish line. For batch evaluation and synchronous rollout, that is a great deal; for online chat with strict latency SLOs, I would pick a different operating point. [Table 2 and Appendix A.3](https://arxiv.org/html/2611.16661v1#A1.SS3)

## 3. Layer 2: keep cache reachable and scheduled before eviction

### 1. Across workers: prefer the home worker, spill over on hotspots

The paper uses LBCH routing: assign each trajectory a stable tag and hash it consistently to a home worker. Follow-up turns head back there first to reuse local history.

Strict pinning creates hotspots fast. Trajectories vary in length, tool latencies vary wildly, and queues skew even when initial placement is uniform.

LBCH adds a load ceiling. Once the home worker's queued plus running requests cross a threshold, it walks the hash ring to pick another eligible worker. The check reads only current request counts, skipping full-prompt inspection and remaining-length prediction.

The trade-off is straightforward: spilling loses local cache, while staying home waits longer in line. This design sticks with worker-local reuse and no cross-worker cache migration, keeping routing overhead minimal.

### 2. Within a worker: arrive home early enough to beat eviction

Routing affinity answers which worker, not when the request runs. Sit too long in a local queue and neighboring traffic still evicts your cache.

RP scheduling tracks tags of recently served trajectories, surfaces follow-up requests from those tags first, then checks real prefix-match lengths to favor longer hits. Everything else waits in queue until the existing batch builder admits it within resource limits.

This also saves scheduler CPU. Running long-prefix matching and walking the entire cache tree across a deep queue every step gets expensive fast; filtering by tag first and reusing previously measured match lengths cuts query overhead sharply.

Keep in mind that RP works from an approximate view: the recent-tag table and real cache residency drift apart. A tag can stay around after its KV is evicted, or KV can survive after its tag ages out, and cached match lengths can go stale. [Paper §§3.2–3.3](https://arxiv.org/html/2611.16661v1#S3.SS2)

Our earlier [analysis of SGLang session routing]({{ '/en/2026/11/13/sglang-session-routing-cache/' | relative_url }}) covered mismatches between ingress engines and internal cache domains. Ling pushes a layer deeper: even after routing domains line up, cache partitioning and local queue order still decide how much you actually reuse. Those are separate levers with separate gains.

## 4. Layer 3: three tool slots can serve far more than three admitted agents

Suppose an external tool backend caps concurrency at 3.

Setting agent concurrency to 3 sounds tidy, except all three trajectories can stall on tools at the same time and leave the GPU idle. They occupy slots while feeding zero inference work.

The paper decouples the two gates: admit more active trajectories upfront while keeping tool execution strictly capped at 3. One cohort runs tools while another runs inference, overlapping both phases without adding a single tool slot:

```text
Sample admission: up to 50 active trajectories
             ↓
       Inference-ready queue -> GPU
             ↓
       Tool waiting queue -> 3 execution slots
             ↓
       Return to the trajectory and resume inference
```

More admission still has a ceiling. Tools release follow-on inference at a finite rate, so excess trajectories just pile up in the tool queue while sitting on cache. In replay experiments, raising the unified admission limit to 10 active trajectories cuts makespan by about a third; pushing to 25 and 50 yields flattening gains.

My take is blunt: both resource sides constrain sample admission, so capping admission at the smaller execution capacity is guaranteed to be too conservative. Set it from phase-alternation ratios, tool wait times, cache-residency budget, and tolerable queue depth.

## 5. Layer 4: tool-queue order decides who drags out the tail

Separating admission from tool slots lengthens the tool waiting queue. Under first-come, first-served (FCFS), chunky long chains easily end up stranded at the back.

CAAS applies a simple rule: among tasks arriving around the same time, advance deeper execution chains first so their remaining work surfaces early.

Without predicting total turns, it sorts with a four-tier key:

1. Protect earlier arrival groups so newly arrived deep chains cannot keep cutting ahead.
2. Within a group, prioritize trajectories with more completed inference turns.
3. Break ties using coarse buckets of historical mean inference duration.
4. Resolve remaining ties by enqueue order.

The paper uses 30-second arrival groups and 1-second inference-duration buckets, tuned for this experiment.

CAAS only reorders tool dispatch; slot counts, individual tool service times, and agent actions stay untouched. Depth completed so far is a heuristic proxy for remaining work, meant to expose the back half of long chains before most short jobs finish. [Paper §4](https://arxiv.org/html/2611.16661v1#S4)

## 6. Where did that headline 65% speedup actually come from?

Do not hand the whole gain to CAAS. On live MCP-Atlas runs, the paper breaks down each layer cleanly:

| Model | Original unified-admission baseline | Inference opt + separate admission, FCFS tools | Switch tools to CAAS |
|---|---:|---:|---:|
| Ling-3.0-Flash | 466.1 min | 168.2 min | 163.0 min |
| Ling-3.1-Flash | 333.5 min | 140.5 min | 128.5 min |

Each cell is the mean of three 500-task runs on fixed hardware per model, with 3 tool slots throughout. Sample concurrency is 3 in the baseline and 50 in both optimized runs.

Do the math: step one (inference optimizations plus decoupled admission) already cuts Ling-3.0-Flash by 63.9% and Ling-3.1-Flash by 57.9%. Step two (switching FCFS to CAAS) adds the remaining 3.1% and 8.5%. Calling 466.1 -> 163.0 a "65% CAAS speedup" folds the main course and the garnish into one number.

Also keep replay and live runs distinct. Replay locks recorded tool responses and durations, making it ideal for isolating scheduling policies. Live runs carry generation randomness, external jitter, failures, and retries, and the totals above include those failures and retries. Task-score means sit close across runs (sample count is small, so proving strict quality parity takes larger runs). Note too that some replay traces come exclusively from successful trajectories, so failure behavior belongs to the live-run comparison. [Paper §§5.3–5.4 and Appendix A](https://arxiv.org/html/2611.16661v1#S5.SS3)

### Why did the final 5% run longer when the batch finished sooner?

Ling-3.1's tail looks alarming at first glance: the final 5% took 26.1 minutes in the baseline versus 35.3 minutes under Opt-CAAS, even though total makespan plunged from 333.5 minutes to 128.5 minutes.

The two "final 5%" slices hold completely different tasks. Under narrow admission, ordinary tasks admitted last often finish at the end. Once admission opens up, short tasks clear out early and genuinely long chains cluster in the tail. The paper aligns tail-task turn counts by task ID to confirm the shift.

When comparing admission policies, I would inspect the full completion curve, the batch endpoint, and task-ID-aligned completion times together. Once sample composition shifts, comparing raw tail-interval duration loses meaning.

## 7. Five things I would track in my own training and inference stack

These five points extrapolate the paper's mechanisms into practical engineering checks for your own cluster.

### 1. Promote cache-residency budget to a first-class admission input

HBM utilization alone hides thrashing. Dashboards need active trajectory counts, context-length distributions, pressure across both state pools, and newly computed prefill volume. When high concurrency keeps the GPU busy, check for redundant prefill before celebrating.

On concurrency sweeps, plot makespan and new prefill tokens together. When prefill spikes and makespan bounces upward, hunt down cache churn before adding more traffic.

### 2. Meter tools and GPUs separately

Active does not mean running on GPU, and waiting on a tool does not mean occupying a tool slot. Split logs cleanly into five stages: admission, inference queue, inference execution, tool queue, and tool execution, or scaling decisions end up chasing the wrong bottleneck.

### 3. Add sample-quality and policy-version guardrails for RL

Synchronous rollout waits for the full batch before updating, so makespan cuts pay off directly. If samples are consumed asynchronously, also monitor sample age, policy-version skew, and useful training-sample throughput. The paper measures batch completion time; in async RL, the bottom line is wall-clock time to equivalent reward.

### 4. Keep offline optima out of online defaults

The numbers already show shorter makespan sitting alongside higher per-request TTFT. Online agent services need user wait budgets, timeouts, and fairness guardrails; whenever you prioritize returning trajectories, track how long new tasks wait.

### 5. Five follow-up tests worth running next

Rather than another headline speedup, I would prioritize these experiments: how well static pool splits survive workload-distribution shifts; how long tool waits interact with cache eviction; whether a single queue order works across heterogeneous tool slots; effects on failures, retries, and long-term fairness; and reproducibility on other hybrid models once code ships.

## Closing thought: the optimization unit is moving from tokens to execution chains

The real value in Ling's report is wiring five previously isolated knobs together: **how cache is partitioned, how many samples enter, where the next turn lands, which request runs next, and which chain clears the tool queue first.**

Local metrics still matter, as long as they serve the batch goal. Saving one long-context prefill recomputation or dispatching a long chain's tool call earlier beats stuffing extra requests onto the GPU. Likewise, a pretty hit rate or tail percentile can mask a mismatched comparison group.

Judging whether an agent system truly got faster always comes down to one question: at the same resources and quality bar, when does this batch ship?
