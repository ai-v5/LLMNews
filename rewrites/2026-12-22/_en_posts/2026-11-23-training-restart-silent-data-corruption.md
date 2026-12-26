---
title: "Training Restarted. Did It Compute Correctly? Catching Silent Errors in 10,000-GPU Clusters"
permalink: /en/2026/11/23/training-restart-silent-data-corruption/
date: 2026-11-23T04:40:00+08:00
last_modified_at: "2026-12-22"
summary: "AEGIS confirmed 18 silent data corruption incidents over 35 million production GPU-hours, with only 3 triggering visible failures. Beyond links, processes, and step counters, training recovery has to verify the first optimizer update after restart."
section: weekly
label: "Training fault tolerance"
tags: [LLM training, silent data corruption, fault tolerance, checkpoints, GPUs]
demo: false
sources:
  - title: "AEGIS, OSDI 2026 paper"
    url: "https://www.usenix.org/system/files/osdi26-lei.pdf"
  - title: "LLM-PRISM, SC26 paper (arXiv v2)"
    url: "https://arxiv.org/html/2604.10390v2"
  - title: "Understanding Silent Data Corruption in LLM Training, ACL 2025"
    url: "https://aclanthology.org/2025.acl-long.996/"
  - title: "TrainMover, OSDI 2026 paper"
    url: "https://minlanyu.seas.harvard.edu/writeup/osdi26.pdf"
  - title: "Correct goodput and training trajectory fidelity, HPEC 2026 poster abstract"
    url: "https://www.naeemkhoshnevis.com/publication/2026-09-04-hpec-fast-recovery-is-not-enough"
  - title: "PyTorch Distributed mainline documentation on fault-tolerant reconfiguration"
    url: "https://docs.pytorch.org/docs/main/distributed.html#fault-tolerant-reconfiguration"
translated_on: "2026-12-22"
source_sha256: "d6bd7bf7bfe502213c8c9cd4fc4dd50916282dd88580fd472a07a6f76881eaad"
---

On a 10,000-GPU training run, a dropped link raises an alarm and a crashed process restarts. The harder failure mode is quieter: one GPU returns a wrong number without giving the framework a clear signal to fail. Gradients drift, training keeps moving, and corrupted weights and momentum get written to disk in a normal checkpoint. Recovery acceptance has to go past "the job is running again" and verify the first optimizer update after restart.

Production numbers from [AEGIS §7.2](https://www.usenix.org/system/files/osdi26-lei.pdf#page=11) make the point starkly. Across 35 million GPU-hours in production, its detectors confirmed 18 incidents involving 13 distinct faulty GPUs; only 3 showed up as framework-visible training failures such as anomalous NaN loss. The other 15 produced no visible training failure. Those counts capture the incident distribution confirmed by the detector.

Our earlier [training network feature]({{ '/en/2026/11/22/ai-scale-out-rocev2-veroce-ubg/' | relative_url }}) covered packet and link recovery, and the [torchft explainer]({{ '/en/2026/11/17/torchft-fault-tolerant-training/' | relative_url }}) covered keeping replicas alive and committing recovery. Here we look at what evidence is still missing after both layers succeed.

## 1. From one bad multiply-add to an apparently healthy checkpoint

Take a simplified data-parallel (DP) example. Four replicas should each produce a local gradient of 1 for a tensor element, but one GPU silently outputs 1.4. AllReduce executes flawlessly, yet the mean shifts from 1 to 1.1, and all four replicas receive the same wrong value. No dropped packet, Inf, or NaN is required.

That bad gradient then feeds into both Adam moments. Because the first and second moments depend differently on the gradient, rolling back weights alone will not restore the optimizer trajectory. Once all four replicas step forward from the same polluted state, they stay byte-identical and every checkpoint hash passes. A hash verifies that bytes read match bytes written; it says nothing about whether the original math was right. To catch this class of bug, probes need to preserve pre-reduction evidence local to each rank—watching global gradient norms or aggregated loss alone makes pinpointing the source very hard.

Propagation also differs by parallel axis. DP reduction turns a single-GPU error into shared state. A bad TP partial sum ripples to multiple downstream ranks in the same layer. An MoE fault near routing can even reroute tokens (that follows from parallel execution mechanics; the papers below do not break out MoE incident rates). When logging incidents, tie DP replica, TP/EP shard, pipeline stage, and data batch together. Recording machine IDs alone makes triage painful.

## 2. What each line of public evidence answers

| Evidence | Experimental setup | Key finding | Scope |
|---|---|---|---|
| AEGIS, OSDI 2026 | Lightweight sensing in production training, followed by rechecking suspected computations; dynamic sampling adds about 0.86% training overhead | Real jobs do suffer corruption that slips past standard fault alarms, and online checks can stay cheap | The 0.86% figure reflects online verification overhead under dynamic sampling; the paper also notes extra faults outside coverage |
| LLM-PRISM, SC26 | Representative error patterns extracted from an RTL model and software-injected into two-node, 16-H100 Megatron-LM jobs, totaling 7,664 GPT-2 training trials | Injection conditions and precision change how a fault plays out: crash, shifted final PPL, or minor deviation | Results come from software fault injection and reflect how each precision reacted under that setup |
| ACL 2025 hardware study | 15 previously flagged unhealthy nodes and 15 healthy nodes pulled from production, compared via deterministic XLA across submodules, single steps, and full runs | Real hardware produces diverging intermediates, weights, and training trajectories in production | Samples are pre-selected cohorts of 15 healthy and 15 unhealthy nodes in a targeted comparison |

[PRISM Figures 6 and 7](https://arxiv.org/html/2604.10390v2#S5) deserve close inspection. Across GPT-2 Small trials in FP16/BF16/FP8, non-crashing runs whose final PPL fell outside the experimental noise band (±1%) were 11.0%/6.3%/0.5%, while crash rates were 16.7%/26.9%/41.9%. Both rows divide by all injection trials for that precision. FP8 had the lowest silent PPL excursion rate, paid for with a 41.9% crash rate—fewer silent drifts, far more hard stops. Worse, some GPT-2 Medium BF16 cases in Figure 7 lost downstream task accuracy even while PPL looked nearly normal. Watching PPL alone misses faults, and ±1% is just the noise band for that experiment.

### Why AEGIS keeps full recomputation off the training hot path

AEGIS separates flagging a suspect computation from confirming an error. It starts with a cheap algebraic identity check: for matrix multiplication `C = AB` in exact arithmetic, summing C along row indices (one value per column) equals summing A along row indices and then multiplying by B. Under low precision, the two paths round differently, so a nonzero residual is normal. The paper uses higher-precision check accumulation to tighten normal noise bounds, saves the necessary inputs for suspicious samples, and defers recomputation to confirm them.

A second path piggybacks on equivalent computations the job already runs, such as activation recomputation, comparing output fingerprints under identical inputs and execution conditions inside pipeline bubbles wherever possible. Deterministic recomputation works well when the operator and configuration stay the same. Change the topology, and reduction order shifts enough to break bitwise equality. I would design deterministic fingerprint checks and cross-configuration numerical tolerances as two separate mechanisms.

## 3. Four gates for recovery

| Gate | Completion point to record | What it must block |
|---|---|---|
| 1. Communication | Backup path or new communicator is ready, and a representative collective returns correct output in a live check | Treating unfinished work in the old group as completed |
| 2. State | Pick one logical step's committed manifest, load and verify all shards from that generation, and align optimizer, scheduler, data cursor, and RNG state to it | Mixed weight and momentum generations, missing shards, replaying the wrong batch, and using the newest timestamp in place of the last trusted version |
| 3. Numerics | Exclude suspect devices and replay a fixed batch and seed under control, checking forward values, pre-reduction gradients, update magnitudes, and probe metrics on selected ranks | Two identical results from one bad checkpoint, relying on total loss alone, and flagging valid rounding shifts after an algorithm change as hardware faults |
| 4. Progress | First optimizer step accepted and committed, followed by a short window confirming useful throughput is back on target | Counting probe steps, retries, or rolled-back steps as useful progress |

Consider [PyTorch mainline's experimental `_reconfigure`](https://docs.pytorch.org/docs/main/distributed.html#fault-tolerant-reconfiguration). The documentation states that tearing down an old NCCL communicator cancels outstanding work: `Work.wait()` throws, `get_future_result()` reports `COMM_ERROR`, and `get_future()` does not report the cancellation, leaving output in an indeterminate state. Those are the current semantics of that experimental API on NCCL. I recommend turning it straight into an acceptance test: trigger reconfiguration while a cross-GPU reduction is still in flight, and confirm your application actually drops that gradient and uncommitted update rather than merely swapping out the communicator.

I split the numerical gate into two paths:

- **Same-configuration control:** run an exact replay and compare fingerprints directly wherever determinism holds.
- **Production path with changed topology or kernels:** repeat comparable fault-free recoveries first to calibrate thresholds by tensor class, precision, and reduction path, then compare the suspect job against them.

Compute the normalized error `||Δθ_resume − Δθ_ref||₂ / max(||Δθ_ref||₂, ε)`, while monitoring nonfinite values, absolute deviations, and tails per layer and shard. When no trusted reference exists, replay an earlier trusted checkpoint on healthy hardware for a cross-check; two runs starting from the same polluted state will agree without proving the state is clean. Without a calibrated baseline, I would tag the job "resumed, unverified" and keep it visible in the metrics instead of counting it as a pass or quietly dropping it.

During replay, check updates to master weights and low-precision copies separately. [BF16 stochastic rounding and sticky weights]({{ '/en/2026/11/12/bf16-stochastic-rounding-rl/' | relative_url }}) walks through a scalar example of why the two diverge and unpacks experiments aligning numerical behavior between training and rollout.

## 4. What numbers a recovery exercise should produce

[TrainMover's OSDI 2026 experiments](https://minlanyu.seas.harvard.edu/writeup/osdi26.pdf#page=11) show that cutting raw downtime still pays off. Using background warmup of spare nodes, two-stage communicator setup, and state transfer, it trimmed interruption downtime to roughly 20 seconds at 1,024 GPUs. That figure comes from reserved spare nodes and measures downtime alone, so it still stops short of the first numerically verified optimizer step. Another line of work connects both halves: an [HPEC 2026 poster abstract](https://www.naeemkhoshnevis.com/publication/2026-09-04-hpec-fast-recovery-is-not-enough) proposes measuring fidelity as deviation from a fault-free, same-seed trajectory and counting only trajectory-preserving progress as goodput.

To turn this into a repeatable drill, a minimal four-case control matrix is enough to start: fault-free restart (to set the false-alarm baseline), communication loss with an unfinished collective, missing or generation-mismatched checkpoint shards, and a controlled numerical perturbation on one rank that lets training keep running. Log sample count and P50/P95 for each case across four metrics:

- **Detection exposure window:** elapsed time from controlled fault onset to detection. When real onset is unknown, record the window from the last passing relevant check to first detection, leaving the true start blank.
- **Recovery time:** confirmed interruption to the first accepted, committed optimizer step. When isolation, disk reads, and group creation overlap, log wall-clock timestamps instead of blindly summing stage durations.
- **Rollback cost:** logical training tokens revoked since the last trusted checkpoint alongside GPU-seconds spent recomputing. Discarded and recomputed tokens cover the same progress, so do not count them as two separate batches of useful tokens.
- **Training goodput:** unique committed training tokens retained over the observation window divided by wall time, reported alongside online probe overhead, verification queue delay, and actual coverage.

Consider a hypothetical comparison. Both systems A and B restore communication in 20 seconds. A passes verification at second 60 after rolling back 30 steps; B passes at second 90 after rolling back 5 steps. Assume the first verified step is the first redone step and steady state runs at 3 seconds/step. Since recovery time already includes the first passing step, regaining the pre-fault high-water mark takes 29 more steps for A (`60 + 29×3 = 147` seconds) and 4 more steps for B (`90 + 4×3 = 102` seconds). The estimate uses steady-state step time to catch back up to the pre-fault watermark and leaves out post-restart throughput fluctuations; even so, reporting only "20 seconds" completely hides which system performs better in practice.

Heavier verification risks lowering goodput; lighter checks let errors slip into the next checkpoint generation. Map out the layers, parallel axes, and low-precision paths most likely to miss silent corruption, cover them with fixed probes, and budget capacity for verification queues and rollback. In production, skip the "job is running again" dashboard screenshot as sign-off and keep a complete record: which state generation is trusted, what work was discarded, which update first passed verification, and what the recovery cost.
