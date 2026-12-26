---
title: "Why Agent Inference Capacity Gets Overestimated: Session Replay, Routing Hotspots, and Untested KV Restores"
permalink: /en/2026/11/21/agent-trace-sizing-kv-restore/
date: 2026-11-21T05:32:00+08:00
summary: "An IBM Research and Red Hat AI llm-d case study found roughly half the best concurrency and 60% of per-GPU throughput when replaying target-model agent traces instead of public traces. We examine the denominators, routing skew from shared prefixes, and how to exercise CPU-to-GPU KV restore."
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
translated_on: '2026-12-26'
source_sha256: efbf3f609856557d2e0f36da90a4f99a161d11d8aa240cebb4359c15059fe48a
editorial_version: v2
last_modified_at: '2026-12-26'
---


**Public agent traces can help tune an initial configuration, but cannot directly determine how many GPUs a business needs.** When Gretz et al. deployed four MoE models on llm-d, replays of traces collected from the target models reached roughly half the best concurrency and 60% of the per-GPU throughput seen with public traces. In a separate coverage test, sustained load triggered GPU→CPU offload, yet 24 runs failed to trigger CPU→GPU KV restore even once. Both results expose the same issue: **higher request load does not guarantee that critical states are exercised.**

Sources were checked through 05:32 Beijing time on November 21, 2026. This analysis uses [arXiv:2611.25905v1](https://arxiv.org/html/2611.25905v1). The v1 [submission history](https://arxiv.org/abs/2611.25905v1) records November 19 at 10:54:57 UTC. The paper appeared in the [November 20 cs.AI listing](https://arxiv.org/list/cs.AI/recent). Under the [official schedule](https://info.arxiv.org/help/availability.html), that maps to the Thursday 20:00 US Eastern announcement batch, or November 20 at 09:00 Beijing time. That is the inferred public announcement time, separate from submission.

## 1. Half the best concurrency and 40% less per-GPU throughput are different measures

[Section 8](https://arxiv.org/html/2611.25905v1#S8) describes production preparation for GLM-5.3, Nemotron 3 Ultra, DeepSeek-V4.1-Flash-1017, and Kimi-K3 on H100/H200. Round one tuned against public shape traces: WEKA on H100 and Moontrace on H200, replayed via AIPerf at rising concurrency. In the second round, real agents ran representative tasks on the target model, recording full-content traces. Inference Perf replayed those through OTel at increasing concurrency. The highest load level without degradation was approximately half the public-trace level, and per-GPU throughput approximately 60%.

Three qualifications determine how to use those figures:

1. **One-half refers to a concurrency level and 60% to per-GPU throughput.** Neither measures production session success or relative efficiency of H100/H200 or topologies. The final engine configuration is undisclosed and the paper supplies no uniform reproducible tail-latency or error-rate threshold.
2. **Both traces and replay tools changed.** The authors mainly attribute the difference to workload shapes and output lengths. That is plausible but is not a causal ablation holding the replayer constant. The 60% figure is no fixed purchasing discount.
3. **Production validation covered single-request length distributions only.** The GLM-5.3 production sample in [Appendix E](https://arxiv.org/html/2611.25905v1#A5) spans about 2.2 million requests over four days. All four target-model benchmark trace types matched production input and output histograms closer than WEKA, yet none replicated the whole distribution on its own. Production session dependencies, prefix sharing, and arrival timing were not validated.

A systems implication follows: two workloads with identical input-token histograms can have very different numbers of **uncached prefill tokens that require computation**. Output lengths, tool waits, and subtask dependencies also reshape when requests re-enter the queue and how soon KV gets revisited. Capacity curves should capture those variables in addition to average input length and tokens/s.

## 2. Replay stabilizes load, while task quality still needs live agents

This replay infers a dependency graph from saved messages and timing, keeps parallel branches, joins, and waits after predecessors finish, and calls the target inference endpoint. It propagates the target model's generated responses forward while using recorded tool returns, and can constrain tool choice. **The model is live. The tools are not being rerun.** [Paper §4](https://arxiv.org/html/2611.25905v1#S4) · [Inference Perf documentation](https://github.com/kubernetes-sigs/inference-perf/blob/main/docs/otel_trace_replay.md).

| Test (40 sessions) | Replay: P95 total-input ratio | Live rerun: P95 total-input ratio | Replay: P95 total-output ratio |
| --- | ---: | ---: | ---: |
| HWE-Bench / GLM-5.3 | 1.12× | 4.98× | 1.28× |

From Table 1. Each session is divided by its own original recording before taking P95. The values are neither service latency P95, aggregate traffic error, nor a percentile of absolute deviation. The median HWE-Bench replay output-token ratio in the same table is 0.74×. Greater input repeatability does not imply verbatim output or identical loads.

Keep three complementary tests in the deployment process:

| Method | Best question it answers | Limits in isolation |
| --- | --- | --- |
| Real end-to-end agent | Can the backend complete target tasks with the real tools and model? | Does not supply identical load every run. |
| Target-model trace replay | How do service versions and capacities compare under similar session shapes? | Cannot establish real tool execution quality or representation of all production traffic. |
| Parameterized synthetic load | Can we deliberately trigger rare states and check specific counters? | One artificial workload cannot represent the production mix. |

## 3. Routing hotspots: a good hit rate can hide a struggling pool

In the paper's cross-replica test, llm-d routed using both prefix affinity and token load. Terminal-Bench 2.1 sessions started with a long shared prefix. The first few replicas to cache it kept receiving requests while others sat nearly idle. Rather than dropping affinity, the team swapped the input to the token-load scorer from estimated token counts to actual tokenizer counts, clearing the skew. Public WEKA traces isolate prefix hashes by session, so they never produced the same cross-session hotspot. The paper gives no throughput gain after the fix. [Routing phase, §8](https://arxiv.org/html/2611.25905v1#S8).

A separate 2×2 acceptance experiment is warranted:

- One axis compares a real long prefix shared across sessions against reuse within a session only. Where cache namespaces exist, keep the original prompts and tokenization and change only the sharing scope. If markers are the only option, verify token counts and prefix truncation points.
- The other axis compares estimated token load against actual tokenizer counts. Hold affinity weights, arrivals, and topology fixed before considering retuning.
- Log queued tokens, recomputed prefill tokens, actual hits, queueing time, and p95 TTFT per replica, alongside successful tasks/s across the pool. Also track successful tasks/s across the pool. A pool-wide mean hit rate can hide queue tails on a few replicas. Interpret skew in light of each replica's capacity.

The question is whether **the local gain from one less KV transfer or one less prefill segment outweighs queueing the next batch at a hotspot**.

## 4. Why did 24 runs write offloaded KV without ever reading it back?

The coverage test used one configuration: **DeepSeek-V4.1-Flash-1017, 8×H200, and vLLM**. It is separate from the four-model capacity results in §8. The initial 24 runs spanned smoke tests, live executions, public trace replay, full-content replay, and synthetic load. Sustained load triggered GPU→CPU transfer, and some runs even caused CPU-tier eviction, yet none hit the CPU→GPU restore execution path during a request. [Appendices D.1/D.2](https://arxiv.org/html/2611.25905v1#A4.SS2).

Restore needs two simultaneous conditions. The prefix must have been evicted from GPU but retained on CPU, and the same prefix must be requested in that window. Filling GPU memory alone is not enough. An early revisit hits GPU directly. A late one after CPU eviction may trigger recomputation.

The authors then built a working set of 200 independent 65,536-token prefixes, about 13.11 million tokens or **1.37×** the approximately 9.58 million-token GPU KV pool recorded in logs. A synthetic workload revisited prefixes at about 1 req/s, below measured capacity of roughly 2.5 req/s. The 512 GiB CPU tier held the whole working set. Starting from zero counters after a pod restart, Table 12 recorded:

| Acceptance signal | Reported result | What it does not establish |
| --- | ---: | --- |
| Cumulative CPU→GPU restore bytes | 108.1 GB | A guaranteed deliverable bandwidth |
| CPU→GPU operations | 2,816 | 2,816 successful user sessions |
| Cumulative CPU→GPU operation time | 3.33 s | Whole-run restore wall time or request latency |
| Cumulative GPU→CPU write bytes | 193.8 GB | Successful reverse-direction restore |
| Request-time code execution | `submit_load` function body hit, 124 additional offload/tiering statements covered | Correct output, CUDA kernel coverage, or guaranteed triggering in production |

Dividing 108.1 GB by 3.33 s does not produce end-to-end effective bandwidth: a common wall-clock window and concurrency semantics are missing. **The 1.37× working set was constructed to trigger this configuration. It is not a general capacity threshold or recommendation.** A stronger acceptance test verifies eviction, lower-tier hit, completed restore, and correct use of restored KV on the same request, distinguishing unintended recomputation from expected fallback. Report throughput over real wall time and latency on the critical path.

## 5. Putting all three checks into one rollout gate

Choose a denominator for each stage rather than using one tokens/s figure for everything:

1. **Model-server sizing.** Fix engine, model, parallel topology, warmup state, and sampling parameters. Sweep offered session arrival rate on target-model traces. Separate counts for admitted, completed, canceled, and failed tasks, and set explicit gates for request TTFT/TPOT alongside session success and tail latency. To isolate trace effects, prefer a common replayer supporting both inputs.
2. **Router stress.** Preserve actual cross-session prefix sharing, add an isolated control with identical arrival times, and observe replica queues and payload per independent deployment unit. Judge by successful tasks/s meeting SLO alongside engine output tokens/s.
3. **Cache state**: Sweep working set and revisit interval around measured effective KV pool capacity. Verify one clean restore first, then introduce bursty simultaneous revisits to expose contention between CPU→GPU transfers and primary compute. Report at least direction, request critical path, p99 restore stall, recomputation, and fallback. CPU-tier results do not describe a remote tier.
4. **Live task check**: Run independent agent tasks with clear completion criteria to test branching decisions and execution quality beyond replay's view. Production histograms can warn of drift but cannot prove the session graph or prefix locality has been reproduced.

**Decide what evidence could disprove an assumption before choosing the load.** Public traces answer whether the stack can be tuned initially, target-model replay estimates capacity for this business, targeted synthetic tests establish whether a state occurs, and live runs reveal whether tasks succeed. Together these distinguish a need for more GPUs, a routing change, or validation of a cache path that never ran.
