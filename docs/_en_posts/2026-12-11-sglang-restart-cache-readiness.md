---
title: "Why Can the First Inference Batch Still Stall for Five Seconds?"
date: 2026-12-11T05:30:00+08:00
summary: "SGLang repeated 11.94% fewer measurements after interrupted two-node tuning, but a warm cache did not cover one KDA compile variant."
section: explainer
label: "Inference Systems"
tags: [SGLang, FlashInfer, Inference, Cold Start]
demo: false
permalink: /en/2026/12/11/sglang-restart-cache-readiness/
translated_on: '2026-12-26'
source_sha256: 43b5d97c214bf9a512f09fe59e042a2ad39dd3034fbc78cb76a89136e40da3ac
sources:
  - title: "SGLang #56376: Managed multi-node autotune cache and validation"
    url: "https://github.com/sgl-project/sglang/pull/56376"
  - title: "SGLang #56406: First-use KDA eager prefill compile trace"
    url: "https://github.com/sgl-project/sglang/issues/56406"
  - title: "SGLang merge commit be2cd8a"
    url: "https://github.com/sgl-project/sglang/commit/be2cd8ae4365f8999995b438254a4198195744ac"
editorial_version: v2
last_modified_at: '2026-12-26'
---


## The cache is warm. Why does the first batch still wait five seconds?

There are two caches at work. **The autotune cache remembers which implementation to use; the compilation cache determines whether that implementation can run immediately.** One can hit while the other is missing a variant. SGLang's December 10 merge [#56376](https://github.com/sgl-project/sglang/pull/56376) provides a useful comparison: after interrupted two-node tuning, the next boot repeated about 12% fewer measurements. Healthy warm boots repeated none in either arm, yet live requests could still hit a roughly five-second first-use compile. These are the authors' measurements, not an independent rerun.

![Data flow through the tuning cache, rank agreement, and process-local compilation]({{ '/assets/en/diagrams/sglang-restart-cache-readiness.svg' | relative_url }})

## 1. Each rank stores its own entries; the group decides whether to reuse them

FlashInfer's autotuner benchmarks candidate implementations for a workload key that includes information such as input shape and configuration, and selects a tactic. The SGLang change is about **storage on multiple nodes**. The old per-rank JSON was written when tuning finished. The new managed per-rank store on node-local disk saves each entry as it completes. It applies to fixed TP/EP layouts, including fixed layouts with DP attention. Pipeline stages and elastic EP retain JSON. The first boot after upgrading does not read the old JSON. There is no new launch argument, and neither a shared network filesystem nor more than two nodes was validated.

The crucial step is agreement. Ranks never read each other's disks, but the autotune process group verifies that every rank chose the same tactic for a given key. A miss or disagreement sends the group back to benchmarking that key. **Incremental persistence can recover what the whole group completed before interruption; it does not make complete loss of one node's cache a local-only retune.**

## 2. The data measures how many benchmarks were saved, not how many seconds

The authors' setup: two GB200 nodes in one NVL72 rack (4+4 GPUs, cross-node NVLink), running GLM-5.3-Flash FP8 at TP8 with FlashInfer 0.7.6.post1. Counts in the table cover all eight ranks. The small timing sample is for autotuning only, not full startup.

| Scenario | Old JSON | Managed cache | Interpretation |
| --- | ---: | ---: | --- |
| Initial cold tuning | 13,864 measurements | 13,864 | Same work for a full cold tune |
| One node stopped during cold tuning, then restart | 13,864 | 12,208 | 1,656 fewer measurements, or 11.94%; 207 fewer per rank |
| Restart after wiping the second node's entire cache | 13,864 | 13,864 | A group miss makes all ranks retune |
| Healthy warm boot with complete caches | 0 | 0 | No repeated candidate measurements |
| Mean cold/warm autotune time (two observations each) | 201 / 54.5 s | 202 / 56.5 s | No demonstrated consistent startup speedup |

Do not directly compare the changed/deleted-entry counts in the PR. The harness picked different keys in the two formats: an FP8 MoE shape and an MLA decode shape. The reported median output rates, 2,420.6 and 2,424.7 tokens/s over nine runs per arm, were effectively flat for this workload. The win is **less repeated search after interruption**, not faster startup every time or faster warm decoding.

## 3. Why did 1,024-token prompts stall when 1,000-token prompts did not?

KDA is a recurrent form of linear attention. Here a checkpoint is **a snapshot of recurrent state at a token boundary**, not model weights on disk. In the [trace reported in #56406](https://github.com/sgl-project/sglang/issues/56406), when every tracked row of an eager prefill ends on a state chunk boundary, the engine can take the final state and omit intermediate snapshots. That changes the compilation flags. Startup warmup built the checkpoint variant but did not cover this no-checkpoint variant. This implementation kept the compiled variant in process in the tested versions. On a new process, reusable tuning decisions could not substitute for that compiled variant. This is specific to the tested versions and dispatch path, not a claim that no FlashInfer CuTe DSL kernels can be cached across processes.

In the authors' separate single-node TP4 control, a cold-prefix batch of twelve 1,000-token prompts took **0.27–0.29 seconds** on its first call with warm disk caches. Twelve 1,024-token prompts took **5.59–5.81 seconds** on the first call and **0.19–0.20 seconds** on repeat. Both batches exceeded the 8,192-token prefill graph range and took the eager path. Those extra 24 tokens per prompt changed the state snapshot condition; they did not require five extra seconds of model math. In a separate serving replay of 400 requests at concurrency 32, two warm-disk runs had first-round p99 TTFT of 5.98 and 5.76 seconds, against 0.57 and 0.59 seconds in the second round. The same pause can also hold up queued requests.

## 4. What should readiness checks measure?

I'd split each restart timeline into four segments and instrument each one: weights and process ready → autotune agreement complete → first qualified output on critical paths → how many requests sustainably meet the latency target. The last two must be measured directly; a passing health check or one fast warm request can't stand in for them.

1. **Measure recovery.** With the same model, parallel layout and build, run an intact warm restart, a restart after interrupted tuning, a restart after losing one node's cache, and the first boot after an upgrade. Report reusable entries, repeated measurements and actual wall-clock time per rank.
2. **Exercise actual entry paths.** Replay realistic prompt lengths and concurrency. Cover eager and graph paths, prefix hits and misses, and recurrent state both on and off chunk boundaries. Record the actual flags, not just input length.
3. **Price the traffic cutover.** If you plan to proactively warm missing variants during startup, compare how much waiting it moves from the first live batch into startup. Also measure first-batch p99 TTFT, queueing of bystander requests, and steady-state qualified throughput. This PR has not yet measured the payoff of such a warmup policy.

**Research cutoff: 2026-12-11 05:30 Beijing time.** #56376 merged to main at 19:41 Beijing time on December 10. This establishes a main-branch change and the authors' results in their environment, not inclusion in a particular release image or validation on more than two nodes.
