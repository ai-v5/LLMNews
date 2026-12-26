---
title: "Why Agent Inference Capacity Gets Overestimated: Session Replay, Routing Hotspots, and KV Restore Blind Spots"
permalink: /en/2026/11/21/agent-trace-sizing-kv-restore/
date: 2026-11-21T05:32:00+08:00
summary: "In an IBM Research and Red Hat AI llm-d case study, replaying target-model agent traces cut best concurrency roughly in half and left per-GPU throughput around 60% of public-trace runs. A breakdown of both numbers, routing skew from shared prefixes, and how to actually trigger CPU-to-GPU KV restore."
last_modified_at: "2026-12-22"
section: explainer
label: "Agent inference and capacity planning"
tags: [agents, llm-d, vLLM, capacity planning, KV cache, load testing]
demo: false
sources:
  - title: "Gretz et al., Validation-Driven Deployment of LLM Inference Platforms for Agentic Workloads, arXiv v1"
    url: "https://arxiv.org/html/2611.25905v1"
  - title: "arXiv cs.AI announcement listing"
    url: "https://arxiv.org/list/cs.AI/recent"
  - title: "arXiv announcement schedule"
    url: "https://info.arxiv.org/help/availability.html"
  - title: "Inference Perf OpenTelemetry trace replay documentation"
    url: "https://github.com/kubernetes-sigs/inference-perf/blob/main/docs/otel_trace_replay.md"
  - title: "Exgentic public agent session traces"
    url: "https://huggingface.co/datasets/Exgentic/agent-llm-traces-v2"
translated_on: "2026-12-22"
source_sha256: "f505afa06924ae8670b1a1864854e66fee8fcc063cce323165a5bba83e6431c5"
---

Public agent traces are fine for getting a stack tuned and running; when it is time to size GPUs for real traffic, switch to traces collected from the target model. When Gretz et al. deployed four MoE models on llm-d, replaying target-model traces produced roughly half the best concurrency and about 60% of the per-GPU throughput seen on public traces. In a separate coverage test, sustained load triggered GPU→CPU offload, yet 24 runs failed to trigger CPU→GPU KV restore even once. Both findings point to the same engineering reality: pushing request volume up rarely guarantees you have exercised the cache states that matter.

This post draws on [arXiv:2611.25905v1](https://arxiv.org/html/2611.25905v1). The v1 [submission history](https://arxiv.org/abs/2611.25905v1) logs November 19 at 10:54:57 UTC, and the paper landed in the [November 20 cs.AI listing](https://arxiv.org/list/cs.AI/recent). Under the [official schedule](https://info.arxiv.org/help/availability.html), that maps to the Thursday 20:00 US Eastern announcement batch, or November 20 at 09:00 Beijing time.

## 1. Half the concurrency and 60% of per-GPU throughput are two separate metrics

[Section 8](https://arxiv.org/html/2611.25905v1#S8) covers rollout prep on H100/H200 for GLM-5.3, Nemotron 3 Ultra, DeepSeek-V4.1-Flash-1017, and Kimi-K3. Round one tuned against public shape traces: WEKA on H100 and Moontrace on H200, replayed via AIPerf at rising concurrency. Round two ran real agents on representative tasks against the target model, recorded full-content traces, and drove load through Inference Perf's OTel replay. The second round topped out at roughly half the highest non-degraded concurrency level and about 60% of the per-GPU throughput from round one.

Keep three things straight before acting on those ratios:

1. One-half is the peak non-degraded concurrency tier; 60% is per-GPU throughput. The paper omits the final engine configuration and supplies no uniform, reproducible tail-latency or error-rate threshold, so these figures capture the relative drop inside this test series. Production session success and efficiency ratios across H100/H200 or topologies need separate measurement.
2. Both the traces and the replay tool changed between rounds. The authors mainly blame workload shapes and output lengths, which makes engineering sense, though isolating causality requires swapping only the traces on the same replayer. For budgeting, I would treat 60% as a warning sign and size GPUs from your own traces rather than baking it in as a fixed procurement discount.
3. Production checking stopped at single-request length distributions. The GLM-5.3 sample in [Appendix E](https://arxiv.org/html/2611.25905v1#A5) covers about 2.2 million requests over four days. All four target-model benchmark trace types matched production input and output histograms closer than WEKA, yet none replicated the whole distribution on its own. Session dependencies, prefix sharing, and arrival timing still need dedicated checks.

The systems consequence is straightforward: two workloads can share identical input-token histograms and still differ wildly in uncached prefill tokens that actually need compute. Output lengths, tool waits, and subtask dependencies also reshape when requests re-enter the queue and how soon KV gets revisited. Sweeping those variables separately tells you far more than staring at mean input length and mean tokens/s.

## 2. Replay stabilizes load, while task quality still needs live agents

This replay infers a dependency graph from saved messages and timing, keeps parallel branches, joins, and waits after predecessors finish, and calls the target inference endpoint. It propagates newly generated model responses forward, reuses recorded tool outputs, and can constrain tool selection. Put simply, the model runs live while the tools replay a historical snapshot. [Paper §4](https://arxiv.org/html/2611.25905v1#S4); [Inference Perf documentation](https://github.com/kubernetes-sigs/inference-perf/blob/main/docs/otel_trace_replay.md).

| Test (40 sessions) | Replay: P95 total-input ratio | Live rerun: P95 total-input ratio | Replay: P95 total-output ratio |
| --- | ---: | ---: | ---: |
| HWE-Bench / GLM-5.3 | 1.12× | 4.98× | 1.28× |

Numbers are from Table 1. Each session is divided by its own original recording before taking P95 across the 40 sessions. This ratio tracks how repeatable session workload volume is, distinct from service-latency P95, aggregate traffic error, or absolute-deviation percentiles. In the same table, HWE-Bench replay has a median output-token ratio of 0.74×: input volume stays pinned down, while output length still drifts.

In a rollout pipeline, keep all three test types side by side, each doing its own job:

| Method | Best question it answers | Blind spot on its own |
| --- | --- | --- |
| Live end-to-end agent | Can the new backend finish target tasks with real tools? | Load shifts from run to run |
| Target-model trace replay | How do versions and capacities compare under similar session shapes? | Real tool execution quality and the full production traffic mix |
| Parameterized synthetic load | Can we deliberately trigger rare states and verify specific counters? | Summarizing real production mix with one synthetic curve |

## 3. Routing hotspots: a strong pool-wide hit rate can still bury a few replicas

In the paper's cross-replica test, llm-d routed using both prefix affinity and token load. Terminal-Bench 2.1 sessions opened with a long shared prefix, so the first few replicas to cache it kept pulling traffic while the rest sat nearly idle. Rather than dropping affinity, the team swapped the input to the token-load scorer from estimated token counts to actual tokenizer counts, clearing the skew. Public WEKA traces isolate prefix hashes by session, so they never produced the same cross-session hotspot. The paper leaves out the post-fix throughput gain. [Routing phase, §8](https://arxiv.org/html/2611.25905v1#S8).

During deployment acceptance, I recommend a standalone 2×2 test:

- One axis compares a real long prefix shared across sessions against reuse within a session only. Where cache namespaces exist, keep the original prompts and tokenization and change only the sharing scope. If markers are the only lever, check token counts and prefix truncation points.
- The other axis compares estimated token load against actual tokenizer counts. Hold affinity weights, arrival sequence, and topology constant before retuning weights.
- Log queued tokens, recomputed prefill tokens, actual hits, queueing time, and p95 TTFT per replica, alongside successful tasks/s across the pool. Watch the queue tail on the busiest replicas so a healthy pool-wide mean hit rate never masks a hotspot; when replicas differ in capacity, read skew against what each replica can carry.

The tradeoff this test prices is simple: does the local win from skipping one KV transfer or prefill segment pay for pushing the next wave of requests into a hot queue?

## 4. Writes flowed to offload, yet 24 runs never triggered a restore

This coverage experiment ran on a single setup — DeepSeek-V4.1-Flash-1017, 8×H200, and vLLM — separate from the four-model capacity runs in §8. The initial 24 runs spanned smoke tests, live executions, public trace replay, full-content replay, and synthetic load. Sustained load exercised the GPU→CPU path, and some runs even evicted from the CPU tier, yet none hit CPU→GPU restore on a request path. [Appendices D.1/D.2](https://arxiv.org/html/2611.25905v1#A4.SS2).

A restore requires two events to land inside the same window: the prefix has already been evicted from GPU while remaining on CPU, and another request asks for it right then. Filling GPU memory alone is not enough. Revisit too early and it hits GPU directly; revisit too late after CPU eviction and you probably fall back to recomputation.

The authors then assembled 200 independent 65,536-token prefixes into a working set of roughly 13.11 million tokens, or 1.37× the logged GPU KV pool of about 9.58 million tokens. The 512 GiB CPU tier held the whole working set. Driving revisiting synthetic requests at around 1 req/s (below roughly 2.5 req/s measured capacity) from zeroed counters after a pod restart, Table 12 recorded:

| Acceptance signal | Reported result | Practical boundary |
| --- | ---: | --- |
| Cumulative CPU→GPU restore bytes | 108.1 GB | Cumulative volume; deliverable bandwidth needs a shared wall-clock window |
| CPU→GPU operations | 2,816 | Low-level op count; count successful user sessions separately |
| Cumulative CPU→GPU operation time | 3.33 s | Sum of op durations; whole-run wall time and request latency tracked separately |
| Cumulative GPU→CPU write bytes | 193.8 GB | Write-side count; verify restores via the recovery path |
| Request-time code execution | `submit_load` body hit; 124 new offload/tiering statements | Confirms request-time control path ran; check output correctness, CUDA kernel coverage, and production trigger rate separately |

Skip dividing 108.1 GB by 3.33 s for end-to-end effective bandwidth: those totals lack a shared wall-clock interval and concurrency semantics. Likewise, 1.37× was dialed in to trigger restores on this setup, so recalculate it for any other cluster or KV pool size. For solid acceptance, I would verify all four steps on the same request — eviction, lower-tier hit, completed restore, and correct reuse of the restored KV — while separating accidental recomputation from expected fallback. Report throughput over real wall time and latency on the critical path.

## 5. Putting all three checks into one rollout gate

Pick the denominator for each stage instead of letting one tokens/s number decide everything:

1. **Model-server sizing**: Pin the engine, model, parallel topology, warmup state, and sampling parameters, then sweep offered session arrival rate on target-model traces. Separate counts for admitted, completed, canceled, and failed tasks, and set explicit gates for request TTFT/TPOT alongside session success and tail latency. To isolate trace differences cleanly, run both inputs through one replayer that accepts them.
2. **Router stress**: Lead with real traffic carrying cross-session shared prefixes, pair it with a session-isolated control using identical arrival times, and inspect per-replica queues and effective load per independent deployment unit. Judge by successful tasks/s meeting SLO alongside engine output tokens/s.
3. **Cache state**: Sweep working set and revisit interval around measured effective KV pool capacity. Verify one clean restore first, then introduce bursty simultaneous revisits to expose contention between CPU→GPU transfers and primary compute. Report at least direction, request critical path, p99 restore stall, recomputation, and fallback. Results on the CPU tier reflect host RAM to VRAM only; test remote cache tiers separately.
4. **Live task check**: Run independent agent tasks with clear completion criteria to test branching decisions and execution quality beyond replay's view. Production length histograms work well for drift alerts; confirm separately that the experiment reproduces real session graphs and prefix locality.

Pick the hypothesis to test before picking the load. Public traces get the stack tuned, target-model replay tells you how much business traffic it handles, targeted synthetics force rare cache states to fire, and live runs confirm the tasks come out right. Separating those four answers tells you whether you need more GPUs, a routing fix, or coverage for a cache path that never ran.
