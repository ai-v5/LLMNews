---
permalink: /en/2026/11/17/torchft-fault-tolerant-training/
title: "TorchFT Explained: Why Drop a Whole Group for One Failed Card?"
date: 2026-11-17T19:18:24+08:00
summary: "TorchFT replaces a global training stop with removing and refilling outer DP replicas online. For MoE, three questions decide the outcome: how large a complete replica is, whether surviving replicas keep committing, and whether cross-domain gradients and refill traffic hit the same bottleneck."
last_modified_at: "2026-12-22"
section: explainer
label: "Training systems"
tags: [TorchFT, fault-tolerant training, HSDP, MoE, supernodes]
demo: false
sources:
  - title: "TorchFT source snapshot, 2026-11-10"
    url: "https://github.com/meta-pytorch/torchft/tree/3a55d0241c38cd73798af3e0604ffe07ab77190f"
  - title: "PyTorch and Crusoe synthetic failure stress test on 300 L40S GPUs, 2025-06-20"
    url: "https://pytorch.org/blog/fault-tolerant-llama-training-with-2000-synthetic-failures-every-15-seconds-and-no-checkpoints-on-crusoe-l40s/"
  - title: "Reve 2.0 training infrastructure report on Ray auto-shrink and TorchFT"
    url: "https://app.reve.com/training-infra"
translated_on: "2026-12-22"
source_sha256: "45faecb1f0d678fb368df64ce5f271aa19ddd89a05e9274f0b53e21b35f881cf"
---

TorchFT's core idea is straightforward: when one card dies, restart only its complete model replica and keep the rest running. Inside each replica, TP, PP, EP, CP, or FSDP sharding stays static. Outside, the outer data-parallel group can shrink and later readmit a replacement group once it syncs to the latest version from a live peer. On a large MoE run, ask first which communication domain catches the fault and how big a complete replica goes down with it; how many bad cards the job can survive comes second.

This walkthrough traces the public source snapshot `3a55d02` from November 10, 2026, separating code behavior, public experiments, and engineering estimates. Scale and cost rely on public experiments and quantitative estimates; README support lists only show interface coverage.

## 1. Two layers of parallelism, two failure boundaries

| Boundary | Normal operation | When a rank drops out |
|---|---|---|
| Within a replica: one complete sharded model | FSDP all-gather / reduce-scatter, TP collectives, PP point-to-point transfers, and MoE token dispatch/combine follow their static topology | If the rank cannot be replaced and an intragroup collective fails, the replica is usually removed and restarted; TorchFT does not automatically redistribute missing experts, PP stages, or parameter shards to other cards |
| Across replicas: outer DP of same-coordinate ranks | In HSDP, gradients for the same shard position are reduced across replicas | Outer membership can change. Surviving replicas keep training if the new quorum satisfies the constraints; a new group joins after live state repair |
| Control plane: Lighthouse and per-replica Manager | Collects heartbeats and coordinates replica membership, quorum versions, and recovery; each Manager collects decisions from all ranks in its group | Lighthouse is a single point of failure without a high-availability consensus cluster; failure-domain planning must also cover the control plane, bootstrap store, and scheduler |

Take a concrete example. With four complete replicas of 128 cards each, losing one group leaves 384 cards running. You lose all 128 cards in that group; you cannot drop just 1 card and keep 511. If EP or PP crosses the boundary between those four nominal "replicas," they merge into a larger failure domain. Before defining the smallest complete replica, map the dependencies across parameters, experts, pipeline stages, and data flow. Rack boundaries do not always match replica boundaries.

## 2. How a step commits, and how a replica comes back

Fault tolerance runs in three stages per step:

1. Establish membership and version. Each replica's Manager aligns its own ranks before joining a Lighthouse quorum. Lighthouse picks the new membership from heartbeats, previous members, and a join wait window. Outside the fast path, it checks the count of currently heartbeat-healthy replicas (distinct from a majority of originally allocated cards) along with the minimum replica count. The Manager receives the quorum ID, highest committed step `max_step`, and recovery info; outer process groups rebuild when membership shifts. Asynchronous quorum formation can overlap the forward pass, but backward communication and commit still depend on it, so reconfiguration and data recovery still cost time.
2. Reduce gradients and pass the commit gate. TorchFT-managed collectives record exceptions with the Manager. Gradients reduce over effective participants and average by their count. A member in asynchronous recovery can stay in the communication group without contributing a valid gradient for that round. After backward and before the optimizer update, every rank calls `should_commit()`. If any rank in the replica errors or too few effective replicas remain, that replica skips the update. That decision happens strictly inside each replica; different replicas can reach different outcomes on the same attempted step, with no global two-phase commit across replicas.
3. Repair online. A lagging or new group pulls state from the up-to-date peer chosen by the coordinator. When shard layouts match, ranks at identical intragroup coordinates transfer directly, avoiding the need to gather a full model onto one card. Transport runs over HTTP or a process-group transport. User state applies at a safe point; in asynchronous mode, a lagging group contributes valid gradients again only after catching up to the right version and meeting subsequent membership checks. Persistent checkpoints still cover whole-job power loss, total loss of valid live state, and rolling back a deployed version.

Source entry points: [Lighthouse membership selection](https://github.com/meta-pytorch/torchft/blob/3a55d0241c38cd73798af3e0604ffe07ab77190f/src/lighthouse.rs#L141), [Manager recovery](https://github.com/meta-pytorch/torchft/blob/3a55d0241c38cd73798af3e0604ffe07ab77190f/torchft/manager.py#L643), [the commit gate](https://github.com/meta-pytorch/torchft/blob/3a55d0241c38cd73798af3e0604ffe07ab77190f/torchft/manager.py#L849), and [process-group checkpoint transport](https://github.com/meta-pytorch/torchft/blob/3a55d0241c38cd73798af3e0604ffe07ab77190f/torchft/checkpointing/pg_transport.py#L170).

Two consistency boundaries are easy to miss in practice:

- Version numbers alone do not verify state integrity. The protocol assumes identical model state at a given valid step. Official deployment docs require old and new membership to overlap and warn that multiple independent Lighthouses can split-brain; its strong consistency assumptions cover scenarios without arbitrary network partitions, and it cannot catch silent weight corruption. In fault injection, hash parameter and optimizer shards directly alongside checking the step counter.
- Changing replica count changes training semantics. The effective global batch shifts with active replicas, and equal-weight averaging across replicas differs from weighting by valid tokens. Define upfront how token normalization, gradient accumulation, the LR scheduler, data cursors, and RNG state advance: which stay globally shared, which rebuild per replica, and which land in persistent checkpoints. TorchFT's [DistributedSampler](https://github.com/meta-pytorch/torchft/blob/3a55d0241c38cd73798af3e0604ffe07ab77190f/torchft/data.py#L23) explicitly allows dropping samples when a group fails, giving best-effort rather than exactly-once semantics. Also test the crash window after the commit gate passes but before the optimizer or scheduler finishes.

See the [official failure assumptions and deployment recommendations](https://meta-pytorch.org/torchft/assumptions_and_recommendations.html).

## 3. What does healthy operation cost, and how do you measure recovery?

The public PyTorch and Crusoe stress test ran on 300 L40S GPUs (30 replicas of 10 cards each) with Llama 3 1B, using NCCL inside groups and TCP Gloo across them. Some faults were injected by cancelling entire Slurm jobs, which covers sudden whole-group exits; real fabric faults require separate testing.

| Synthetic failure frequency | Attempted / committed steps | Commit rate | Mean participating replicas | Training efficiency (original report definition) |
|---|---:|---:|---:|---:|
| About every 60 seconds | 6,249 / 5,145 | 82.3% | 29.6 / 30 | 81.2% |
| About every 15 seconds on average | 888 / 268 | 30.2% | 18.9 / 30 | 13.4% |

Those numbers are blunt. Losing a group every 60 seconds still holds 81.2% efficiency; once failures tighten to every 15 seconds on average, the commit rate drops to 30.2% and efficiency falls to 13.4%. The job stays alive, yet most compute spins idle. The last column uses the original report's own efficiency definition for this 1B / L40S / Gloo setup; production MoE losses and MFU need to be measured on the target cluster.

The test picked Gloo for fast failure and rebuild. The pinned documentation also lists a native reconfiguration path (requiring PyTorch 2.14+ and a supported backend, listing Gloo and nccl2), contingent on a surviving bootstrap store, a separate outer PG, and managed collectives. Before rollout, measure steady-state overhead and availability on your target version and backend, covering intragroup NCCL faults, cascading timeouts, and hangs in the first collective after reconfiguration. See the [process-group documentation for this source version](https://github.com/meta-pytorch/torchft/blob/3a55d0241c38cd73798af3e0604ffe07ab77190f/docs/source/process_group.rst).

The Reve 2.0 team's public report offers another reference: Ray handles cluster auto-shrink while TorchFT keeps membership and commits moving for surviving replicas. It shows how to wire into an orchestration layer; the report omits adoption rates across all Reve training jobs and any overhead factor transferable to thousand-card MoE runs.

For your own evaluation, match the model, precision, data, and quality target against periodic persistent checkpoints plus whole-job restart, alongside a fault-free baseline, and track four metric groups:

| Metric | How to measure it |
|---|---|
| Steady-state tax | In fault-free runs, compare effective tokens/s, step P50/P99, and MFU; isolate exposed time for quorum formation, gradient reduction, commit gate, and diagnostic sync. Keep the backend constant so Gloo-vs-NCCL gaps stay separate from fault-tolerance overhead |
| Progress retained | Report `committed valid tokens / wall-clock second` and `committed valid tokens / allocated card-hour`, counting reserved spares and still-occupied failed groups in the denominator; add attempted-to-committed ratio, effective replicas per step, and card-hours to equal quality |
| Two recovery clocks | Report P50/P95/P99 separately for `fault → first valid commit by survivors` and `fault → repaired group again contributes valid gradients`; break the second into detection, isolation, scheduling, reconfiguration, state transfer, and application. Recovery counts only once useful progress resumes |
| Recovery interference | Measure donor/receiver HBM, NIC, and switch cut bandwidth; compare healthy-group step P99 and exposed time for EP all-to-all and outer DP before and during repair. Keep long stalls in the same stats as successful recoveries |

It helps to separate three layers: [NCCL shrink/grow](https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2326/user-guide/docs/usage/communicators.html) handles communicator membership changes, leaving optimizer state versioning and data semantics to higher layers; TorchFT connects those primitives to training commits and online repair alongside persistent checkpoints; [LocalSGD / DiLoCo](https://meta-pytorch.org/torchft/local_sgd.html) changes what gets synchronized across replicas and how often. Stretching the sync interval from 1 to H steps lowers steady-state cross-domain traffic, at the cost of losing up to a full sync interval of local work on failure and requiring a new convergence check. TorchFT still labels DiLoCo experimental.

To check break-even, convert every loss into equivalent lost seconds on the full cluster. If one of R equal-sized replicas is absent for τ seconds, assuming linear healthy-group scaling and zero interference, that costs `τ/R`. Add global pauses during detection or abort, uncommitted compute, and repair contention (deduplicating overlapping windows). Periodic checkpointing costs roughly restart time plus mean recomputation; mean recomputation equals half a checkpoint interval when faults land uniformly inside intervals. Online fault tolerance pays off only when the downtime it saves beats the steady-state tax paid continuously during healthy runs. That math tells you far more than quoting "recovered in X seconds."

## 4. Two budgets for large MoE supernodes

First is steady-state gradient traffic. Keep high-frequency EP/CP/FSDP communication inside the complete replica and run outer DP across isolated failure domains. MoE activates few parameters per token, yet if a global batch updates all experts with dense reduction over sharded gradients, cross-replica traffic scales with total gradient payload participating in reduction. Under a uniform ring all-reduce model with R homogeneous replicas and G bytes of gradients per replica, each replica sends and receives roughly `2 × (R−1)/R × G`. That is a pure volume model: align unidirectional bytes sent with unidirectional effective bandwidth, rather than dividing by a switch or top-of-rack port's rated bidirectional bandwidth. Hierarchical reduction, compression, and actual EP group mapping will also shift cut traffic.

Second is repair traffic. Take a hypothetical model: 4T total parameters, fully sharded across 128 cards, transferring only 2 B of weights and 4 B of optimizer state per parameter (master weights, redundant copies, and other state add on top). Refilling one group moves 24 TB total, or about 187.5 GB per sender-receiver rank pair. If the end-to-end bottleneck gives that group 2 TB/s of effective one-way bandwidth, the ideal transfer floor is 12 seconds. If healthy training spares only 0.5 TB/s, that climbs to 48 seconds. If two refills share the same 2 TB/s cut, the aggregate-bandwidth floor to finish both is 24 seconds. Slowest-shard stragglers, state packing, link congestion, GPU copies, and applying state push real wall-clock time higher. Budget two items separately: correctly versioned state size, and genuinely spare bandwidth.

Those two budgets set the three tests I would run first:

1. Size the complete replica carefully. A replica can be smaller than a supernode, and every step up increases how many healthy cards one failure drags down. Independent-failure math misses correlated faults from rack power, switches, and shared driver versions; validate placement and quorum under joint failure scenarios.
2. Prove outer recovery before chasing intragroup single-card replacement. On your target CUDA/NCCL or Ascend/HCCL stack, inject rank exits, collective timeouts, slow cards, switch-path drops, and Lighthouse/discovery outages. Check communicator abort, rebuild, P2P recovery, state consistency, and fallback paths. Public source covers the CUDA path; Ascend/HCCL equivalence needs separate validation on the target stack.
3. Wire repair rate limits into the scheduler. Compare at least three tiers: no refill, rate-limited single-group refill, and concurrent refills. When healthy-group tail latency climbs, spread traffic across a few donors or stagger refills. Gate deployment on state consistency and card-hours to target quality, keeping card-swap latency as a secondary metric.

At bottom, TorchFT preserves completed work by switching to a cleaner restart unit. Whenever a job splits into multiple independent, complete sharded replicas, cross-domain gradients stay manageable, and refills keep healthy replicas out of tail stalls, it deserves to be your online fault-tolerance baseline. If a model fits only inside one giant sharding domain, intradomain replacement, redundancy, and checkpoint recovery still come first. A different line of work, [ElasWave](https://arxiv.org/html/2510.00606v1#S7), explores DP/PP remapping to reclaim healthy cards after losing a group: TorchFT focuses on keeping progress first, while ElasWave puts remaining capacity back to work. Compare the two mechanisms on the same backend.
