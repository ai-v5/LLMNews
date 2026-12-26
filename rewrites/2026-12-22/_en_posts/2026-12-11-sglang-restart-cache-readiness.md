---
title: "Why Can the First Batch Still Stall for Five Seconds After an Inference Restart?"
date: 2026-12-11T05:30:00+08:00
summary: "After interrupted two-node tuning, SGLang repeats 11.94% fewer autotune measurements on restart. But the warm cache missed one KDA compile variant, so the first batch still waits five seconds."
last_modified_at: "2026-12-22"
section: explainer
label: "Inference Systems"
tags: [SGLang, FlashInfer, Inference, Cold Start]
demo: false
permalink: /en/2026/12/11/sglang-restart-cache-readiness/
translated_on: "2026-12-22"
source_sha256: "1374cb91e7f28c1f643b943d1d67c76fc960daf0db9907ecf7326fa807122037"
sources:
  - title: "SGLang #56376: Managed multi-node autotune cache and validation"
    url: "https://github.com/sgl-project/sglang/pull/56376"
  - title: "SGLang #56406: First-use KDA eager prefill compile trace"
    url: "https://github.com/sgl-project/sglang/issues/56406"
  - title: "SGLang merge commit be2cd8a"
    url: "https://github.com/sgl-project/sglang/commit/be2cd8ae4365f8999995b438254a4198195744ac"
---

## The cache is warm. Why does the first batch still wait five seconds?

Because two different caches are involved. The autotune cache remembers which implementation to use for a class of kernels; the compilation cache decides whether the chosen implementation can run right now. The first can hit while the second is still missing a variant.

SGLang's December 10 merge, [#56376](https://github.com/sgl-project/sglang/pull/56376), happens to provide a clean comparison. After two-node tuning is interrupted, the restart repeats about 12% fewer measurements. On a healthy warm boot, neither the old nor the new storage repeats any. Yet live traffic can still hit a roughly five-second first-use compile. All numbers below come from the PR authors' own runs.

![Data flow through the tuning cache, rank agreement, and process-local compilation]({{ '/assets/en/diagrams/sglang-restart-cache-readiness.svg' | relative_url }})

## 1. Each rank stores its own entries; the group decides whether to reuse them

FlashInfer's autotuner benchmarks candidate implementations against conditions such as input shape and configuration, then picks a tactic. What SGLang changed is how results are stored across nodes:

- Before, two-node setups used the legacy per-rank JSON, written only after tuning finished.
- Now they use a managed per-rank store on node-local disk that saves each entry as soon as it completes.

It applies to fixed TP/EP layouts, including fixed layouts with DP attention. Pipeline parallelism and elastic EP stay on the old JSON. The first boot after upgrading does not read the old JSON. There is no new launch flag. The authors validated two nodes on node-local disk; cross-machine shared storage and larger deployments are not covered.

The key step is the agreement check. Ranks never read each other's disks, but the autotune process group verifies that every rank chose the same tactic for a given key. If any member is missing the key, or chose differently, the whole group re-benchmarks it. So incremental persistence preserves whatever the full group finished before the interruption. If one node loses its entire cache, the whole group still retunes; it does not turn into a local top-up.

## 2. The data measures how many benchmarks were saved, not how many seconds

The authors' setup: two GB200 nodes in one NVL72 rack (4+4 GPUs, cross-node NVLink), running GLM-5.3-Flash FP8 at TP8 with FlashInfer 0.7.6.post1. Counts in the table cover all eight ranks. The timings are a separate small sample the authors gave for the autotune phase only, excluding the rest of startup.

| Scenario | Old JSON | Managed cache | How to read it |
| --- | ---: | ---: | --- |
| Initial cold tuning | 13,864 measurements | 13,864 | Full cold tuning does the same work |
| One node stopped during cold tuning, then restart | 13,864 | 12,208 | 1,656 fewer, or 11.94%; 207 fewer per rank |
| Restart after wiping the second node's entire cache | 13,864 | 13,864 | A miss in the group makes every rank retune |
| Healthy warm boot with complete caches | 0 | 0 | Only the candidate measurements are skipped |
| Mean cold/warm autotune time (two runs each) | 201 / 54.5 s | 202 / 56.5 s | No consistent startup speedup visible |

The PR also reports counts for "change/delete a single entry." Those two can't be compared side by side: the script picked a different key in each database, an FP8 MoE shape in one and an MLA decode shape in the other.

The authors also measured steady output throughput: medians of 2,420.6 and 2,424.7 tokens/s (nine runs each), essentially flat for this workload. The benefit of this change is less repeated search when recovering from an interruption. Per-boot startup time and warm decode speed are unchanged.

## 3. Why did 1,024-token prompts stall when 1,000-token prompts didn't?

KDA is a recurrent form of linear attention. A checkpoint here is a snapshot of recurrent state at a token boundary; it has nothing to do with model weights on disk.

Per the [authors' trace in #56406](https://github.com/sgl-project/sglang/issues/56406), when every tracked row in an eager prefill lands exactly on a state chunk boundary, the engine can use the final state directly and skip passing intermediate snapshots, which takes a different set of compile flags. Startup warmup had built the "with snapshot" variant but not this "no snapshot" one, and in the tested versions this implementation kept its compiled artifacts in process memory only. In a fresh process, reusable tuning results cannot stand in for that compiled artifact. This finding is specific to these versions and this dispatch path; other FlashInfer CuTe DSL kernels need to be checked individually.

The authors' single-node TP4 control:

- Twelve 1,000-token prompts with no prefix hit took about 0.27–0.29 seconds on first call with warm disk caches.
- Switching to 1,024 tokens each, the first call took 5.59–5.81 seconds.
- Repeating the same input dropped back to 0.19–0.20 seconds.

Both batches exceeded this configuration's 8,192-token prefill graph range, so both went eager. The extra 24 tokens are not worth five seconds of compute; the length just happened to flip the state snapshot condition.

In a separate serving replay of 400 requests at concurrency 32, two warm-disk runs had first-round p99 TTFT of 5.98 and 5.76 seconds, against 0.57 and 0.59 seconds in the second round. The same pause also holds up every request queued behind it.

## 4. How should you sign off on a rollout?

I'd split each restart timeline into four segments and instrument each one: weights and process ready → autotune agreement complete → first qualified output on critical paths → how many requests sustainably meet the latency target. The last two must be measured directly; a passing health check or one fast warm request can't stand in for them.

1. **Measure recovery.** With the same model, parallel layout and build, run an intact warm restart, a restart after interrupted tuning, a restart after losing one node's cache, and the first boot after an upgrade. Report reusable entries, repeated measurements and actual wall-clock time per rank.
2. **Exercise the real entry paths.** Replay production length and concurrency distributions, covering at least eager vs. graph, prefix hit vs. miss, and recurrent state on vs. off a chunk boundary. Record which compile flags were actually used; request token counts alone aren't enough.
3. **Price the traffic cutover.** If you plan to proactively warm missing variants during startup, compare how much waiting it moves from the first live batch into startup. Also measure first-batch p99 TTFT, queueing of bystander requests, and steady-state qualified throughput. This PR has not yet measured the payoff of such a warmup policy.

#56376 merged to main at 19:41 Beijing time on December 10. For now it is a main-branch feature not yet tied to any release image, and the authors validated it at two nodes.
