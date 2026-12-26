---
title: "Training Restarted. Did It Recover Correctly? Detecting Silent Errors in 10,000-GPU Clusters"
permalink: /en/2026/11/23/training-restart-silent-data-corruption/
date: 2026-11-23T04:40:00+08:00
last_modified_at: '2026-12-26'
summary: "AEGIS confirmed 18 silent data corruption incidents over 35 million production GPU-hours. Only three caused visible training failures. Recovery checks need to verify the first optimizer update after restart as well as links, processes, and step counters."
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
translated_on: '2026-12-26'
source_sha256: 1a0c6c05f5e41848945b6768a140a69713e14dcb369c59ee30c8c53824f8f094
editorial_version: v2
---


On a 10,000-GPU training run, a dropped link raises an alarm and a crashed process restarts. A harder case is **a GPU returning an incorrect result without giving the framework enough evidence to declare failure**. Gradients may change while training continues and saves corrupted weights and momentum in a perfectly ordinary checkpoint.

[AEGIS §7.2](https://www.usenix.org/system/files/osdi26-lei.pdf#page=11) provides a reason to rethink acceptance criteria. Across 35 million production GPU-hours, the system confirmed **18 incidents involving 13 distinct faulty GPUs**. Only **three** caused framework-visible training failures, such as anomalous NaN loss. This describes detector-confirmed incidents. It measures neither the fleet hardware failure rate nor detector recall.

Our earlier [training network feature]({{ '/en/2026/11/22/ai-scale-out-rocev2-veroce-ubg/' | relative_url }}) covered packet and link recovery, and the [torchft explainer]({{ '/en/2026/11/17/torchft-fault-tolerant-training/' | relative_url }}) covered keeping replicas alive and committing recovery. Here we look at what evidence is still missing after both layers succeed.

## 1. From one bad multiply-add to an apparently healthy checkpoint

For a simple example, take four data-parallel replicas. Four replicas should each produce a local gradient of 1 for a tensor element, but one GPU silently outputs 1.4. AllReduce works perfectly. The mean changes from 1 to **1.1**, so all four replicas receive **the same wrong value**. No dropped packet, Inf, or NaN is required.

The error can enter both Adam moments, which depend differently on the gradient. Restoring weights alone cannot restore the optimizer trajectory. Once all four replicas step forward from the same polluted state, they stay byte-identical and every checkpoint hash passes. Hashes establish that bytes read match bytes written. They cannot establish that the underlying calculation was correct. Preserve **pre-reduction** evidence local to each rank alongside global gradient norms and aggregated loss.

Errors propagate differently along parallel axes. DP reduction turns a single-GPU error into shared state. A bad TP partial sum ripples to multiple downstream ranks in the same layer. An MoE fault near routing may even change token destinations. The last is a mechanistic inference, outside the papers' measured MoE incident rates. Diagnosis should map DP replicas, TP/EP shards, stages, and data batches to each other, beyond recording machine IDs.

## 2. What each line of public evidence answers

| Evidence | How it was measured | What it shows | Limits |
|---|---|---|---|
| AEGIS, OSDI 2026 | Lightweight sensing in production training, followed by rechecking suspected computations. Dynamic sampling reported about **0.86% training overhead**. | Real corruption can escape conventional alarms. Online checks can have low overhead. | This measures neither recovery time, full-coverage cost, nor missed detections. The paper disclosed additional faults outside coverage. |
| LLM-PRISM, SC26 | Representative fault patterns from an RTL model, injected in software into two-node, 16-H100 Megatron-LM jobs. **7,664 GPT-2 training trials** in total. | Injection conditions and precision affect whether a fault crashes, changes final PPL beyond the normal range, or causes a small deviation. | No physical H100 faults were induced. These are neither production incident rates nor a universal FP8/BF16/FP16 reliability ranking. |
| ACL 2025 hardware study | **15 each** previously flagged unhealthy and healthy nodes selected from production. Deterministic XLA compared submodules, single steps, and training trajectories. | Real hardware can produce different intermediates, weights, and training trajectories beyond injection experiments. | Selected groups are not random fleet samples for estimating fault rates. |

[PRISM Figures 6 and 7](https://arxiv.org/html/2604.10390v2#S5) deserve close inspection. In GPT-2 Small FP16/BF16/FP8 trials, **non-crashing runs whose final PPL fell outside the experimental noise band (±1%)** accounted for **11.0%/6.3%/0.5%**, respectively. Crash rates were **16.7%/26.9%/41.9%**. Both rows use all injections at each precision as denominator, including failures. FP8 breached the PPL threshold silently less often but crashed more often, which does not make it safer. Some GPT-2 Medium BF16 examples in Figure 7 lost downstream points with near-normal PPL. The ±1% experimental threshold is no production acceptance criterion.

### Why AEGIS keeps full recomputation off the training hot path

AEGIS distinguishes **finding suspicious results** from **confirming errors**. Algebraic identities provide cheap clues. For C = AB in exact arithmetic, summing C across row indices (one number per column) equals summing A across row indices and then multiplying by B. Low precision creates different rounding along the two paths, so a nonzero difference alone cannot trigger an alarm. Higher-precision check accumulation narrows normal noise. For suspicious samples the system saves inputs needed for deferred recomputation. A second path exploits equivalent computation already performed, such as activation recomputation, comparing output fingerprints for identical inputs and execution conditions. Verification runs in pipeline gaps where possible. **Deterministically recomputing an operator does not guarantee bitwise equality after a topology change.** Design deterministic fingerprint checks and cross-configuration numerical tolerances separately.

## 3. Four gates for recovery

| Check | Completion point to record | What it must catch |
|---|---|---|
| 1. Communication | Backup path or new communicator is ready and a representative collective returns correct output | Unfinished work in the old group cannot be counted as complete merely because a new group exists. |
| 2. State | Choose the committed manifest for one logical step. Verify all shards from that generation and matching optimizer, scheduler, data cursor, RNG, and other state. | Mixed weight and momentum generations, missing shards, wrong replay batch, and treating the latest timestamp as the last trusted version |
| 3. Numerics | Exclude suspect devices and replay a fixed batch/seed under control. Verify forward values, pre-reduction gradients, update sizes, and probe metrics on selected ranks. | Matching computations from one bad checkpoint, reliance on total loss alone, and misclassifying valid rounding changes after an algorithm switch as hardware faults |
| 4. Progress | First optimizer step **accepted and committed**, followed by a short observation window confirming useful throughput is back on target | Counting probes, retries, or subsequently rolled-back steps as useful progress |

For example, [PyTorch mainline's experimental `_reconfigure`](https://docs.pytorch.org/docs/main/distributed.html#fault-tolerant-reconfiguration) says outstanding work is canceled when an old NCCL communicator is dismantled. `Work.wait()` throws, `get_future_result()` reports `COMM_ERROR`, and `get_future()` does not report that cancellation, leaving output undefined. **These semantics are specific to the backend and version.** Reconfigure with a cross-GPU reduction still pending and verify the application discards that gradient and uncommitted update as it replaces the communicator.

Give numerical acceptance two paths. A **same-configuration control** supports exact replay and, where genuinely deterministic, fingerprint comparison. For a **production path with changed topology or kernels**, repeat comparable fault-free restarts and calibrate thresholds by tensor class, precision, and reduction path before checking the suspect job. Compute the normalized error `||Δθ_resume − Δθ_ref||₂ / max(||Δθ_ref||₂, ε)`, while monitoring nonfinite values, absolute deviations, and tails per layer and shard. Without a trusted reference, replay an earlier trusted checkpoint on healthy hardware. Two matching executions from contaminated state cannot validate it. Where a calibrated comparison is unavailable, mark the state “resumed, unverified,” keeping it visible in the statistics.

Verify updates to both master weights and low-precision copies during replay. [BF16 stochastic rounding and sticky weights]({{ '/en/2026/11/12/bf16-stochastic-rounding-rl/' | relative_url }}) explains with a scalar example why the two can diverge, then examines experiments aligning numerical behavior between training and rollout.

## 4. What numbers a recovery exercise should produce

[TrainMover's OSDI 2026 experiments](https://minlanyu.seas.harvard.edu/writeup/osdi26.pdf#page=11) show downtime itself remains worth reducing. Background warmup of spare nodes, two-stage communication group establishment, and training-state transfer cut downtime to about 20 seconds in a 1,024-GPU interruption experiment. The result assumes spare resources and specific experimental conditions. It did not measure numerical acceptance and cannot stand in for the first verified optimization step. Another effort connects both concerns. Another line of work connects both halves: an [HPEC 2026 poster abstract](https://www.naeemkhoshnevis.com/publication/2026-09-04-hpec-fast-recovery-is-not-enough) proposes measuring fidelity as deviation from a fault-free, same-seed trajectory and counting only trajectory-preserving progress as goodput. The following measures translate that idea into an exercise.

Start with four controls: **fault-free restart** to establish false alarms, **communication loss with a collective outstanding**, **missing or generation-mismatched checkpoint shards**, and **a controlled numerical perturbation on one rank that permits execution to continue**. Measure P50/P95 and sample size for each, recording:

- **Detection exposure window:** elapsed time from controlled fault onset to detection. If real onset is unknown, record “last successful relevant check → first detection,” leaving the true start unknown.
- **Recovery time:** confirmed interruption to the first accepted, committed optimizer step. Timestamp overlapping isolation, disk reads, and group creation separately. Their durations cannot simply be summed.
- **Rollback cost:** logical training tokens revoked since the last trusted checkpoint alongside GPU-seconds spent recomputing. Discarded and recomputed tokens do not count twice as useful progress.
- **Training goodput.** Unique committed training tokens ultimately retained within the observation window divided by wall time. Report online probe overhead, verification queueing, and actual coverage alongside it.

In a **hypothetical example**, systems A and B both recover communication in 20 seconds. A passes verification at second 60 after rolling back 30 steps. B passes at second 90 after rolling back 5. Assume the first verified step is the first redone step and steady state runs at 3 seconds/step. To regain useful progress at the pre-fault high-water mark, A takes about `60 + 29×3 = 147` seconds and B about `90 + 4×3 = 102`. Recovery time includes the first verified step, leaving 29 and 4 more, respectively. This omits post-restart throughput variation and **does not** model catching up with a counterfactual uninterrupted run. Reporting only 20 seconds hides the practical difference.

Heavier verification risks lowering goodput; lighter checks let errors slip into the next checkpoint generation. Map out the layers, parallel axes, and low-precision paths most likely to miss silent corruption, cover them with fixed probes, and budget capacity for verification queues and rollback. A production recovery record should show **which state generation is trusted, what work was discarded, which update first passed verification, and how much recovery cost**.
