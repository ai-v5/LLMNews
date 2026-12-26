---
permalink: /en/2026/11/17/torchft-fault-tolerant-training/v1/
title: "TorchFT in depth: Why remove an entire group when one accelerator fails?"
date: 2026-11-17T19:18:24+08:00
summary: "TorchFT replaces a global training stop with removal and online repair of outer data-parallel replicas. For MoE, the important quantities are the size of a complete replica, whether healthy replicas keep committing, and whether cross-domain gradients and recovery traffic contend for the same link."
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
translated_on: "2026-12-03"
source_sha256: 8137f211669007372a0083cb1e55ccf6c3e06eabfd7f6a6b6e26614137458a50
layout: post
lang: en
version_of: /en/2026/11/17/torchft-fault-tolerant-training/
alternate: /2026/11/17/torchft-fault-tolerant-training/v1/
---

TorchFT’s central design lets **other complete model replicas keep running when a failed card forces its replica to restart**. Within each replica, TP, PP, EP, CP or FSDP shards still follow a static topology. The outer data-parallel group can shrink and later readmit a replacement group after it synchronizes to the correct version from a live peer. For a large MoE, the first question is which communication domain contains the fault and how large a complete replica it takes down.

This article uses the public source snapshot `3a55d02` from November 10, 2026 and distinguishes code behavior, public experiments and engineering estimates. A README support listing alone supplies no evidence of large-scale performance.

## 1. Two layers of parallelism, two failure boundaries

| Boundary | Normal operation | When a rank drops out |
|---|---|---|
| **Within a replica, one complete sharded model** | FSDP all-gather / reduce-scatter, TP collectives, PP point-to-point transfers and MoE token dispatch/combine follow their configured topology. | If the rank cannot be replaced and an intragroup collective fails, the replica is usually removed and restarted. TorchFT does not automatically redistribute missing experts, PP stages or parameter shards to other cards. |
| **Across replicas, outer DP groups of ranks with matching coordinates** | In HSDP, gradients for the same shard position are reduced across replicas. | Outer membership can change. Remaining replicas can continue if the new quorum satisfies the constraints. A new group joins after live state repair. |
| **Control plane, Lighthouse and each replica’s Manager service** | Receives heartbeats and coordinates membership, quorum versions and recovery. Each Manager collects decisions from all ranks in its group. | Lighthouse is a single point of failure rather than a highly available consensus cluster. Failure-domain planning must also cover the control plane, bootstrap store and scheduler. |

Consider four complete replicas of 128 cards each. If a fault disables one group, 384 cards can carry on, rather than 511. If EP or PP crosses the boundaries of the four presumed replicas, they are not independent fault-tolerance units. Map the dependencies among parameters, experts, pipeline stages and data flow before identifying the smallest complete replica. A physical rack alone does not define a replica.

## 2. How a step commits and how a replica returns

1. **Establish membership and version.** A replica’s Manager service coordinates its own ranks before participating in a Lighthouse quorum. Lighthouse determines membership from heartbeats, previous members and a join window. Outside the fast path it compares the number of currently heartbeat-healthy replicas, distinct from a majority of originally allocated cards, and must satisfy a minimum replica count. The Manager receives the quorum ID, highest committed step `max_step` and recovery information. A membership change reconfigures the outer process group. Asynchronous quorum formation can overlap the forward pass, but backward communication and commit still have dependencies. Reconfiguration and data recovery still take time.
2. **Reduce gradients and gate commit.** TorchFT-managed collectives register errors with the Manager. Gradients are reduced over effective participants and averaged by their count. A member undergoing asynchronous recovery can belong to the communication group without contributing a valid gradient. After backward and before the optimizer update, all ranks call `should_commit()`. If any rank in the replica reports an error or too few effective replicas remain, the replica skips that optimizer update. **The ranks within a replica make a common decision. There is no global two-phase commit across all replicas.** Different replicas can reach different decisions for an attempted step.
3. **Repair online.** A lagging or new group receives state from an up-to-date peer chosen by the coordinator. For matching shard layouts, ranks at the same intragroup coordinates exchange shards directly, avoiding the need to gather a full model onto one card first. State can travel over HTTP or a process-group transport. User state is applied at a safe point. In asynchronous mode a lagging group contributes no effective gradient for the current round. It contributes again only after recovering the correct version and satisfying subsequent membership conditions. Persistent checkpoints are still needed for a whole-job power failure, loss of all valid live state or rollback of a deployed version.

Source entry points include [Lighthouse membership selection](https://github.com/meta-pytorch/torchft/blob/3a55d0241c38cd73798af3e0604ffe07ab77190f/src/lighthouse.rs#L141), [Manager recovery](https://github.com/meta-pytorch/torchft/blob/3a55d0241c38cd73798af3e0604ffe07ab77190f/torchft/manager.py#L643), [the commit gate](https://github.com/meta-pytorch/torchft/blob/3a55d0241c38cd73798af3e0604ffe07ab77190f/torchft/manager.py#L849) and [process-group checkpoint transport](https://github.com/meta-pytorch/torchft/blob/3a55d0241c38cd73798af3e0604ffe07ab77190f/torchft/checkpointing/pg_transport.py#L170).

Two consistency boundaries are easy to overlook.

- **The latest version number is not a state integrity check.** The official protocol assumes consistent model state at a given valid step. Deployment instructions also require overlapping old and new membership and warn that independent Lighthouse instances can form a split brain. The system offers no strong consistency guarantee under arbitrary partitions and cannot detect silent weight corruption. Fault injection should check parameter and optimizer-shard hashes alongside step counters.
- **Changing participant count affects training semantics.** Dynamic membership changes the effective global batch per step. Equal weighting of replica gradients need not equal weighting by valid tokens. Specify how token normalization, gradient accumulation, the LR scheduler, data cursors and random state advance, which are globally shared, reconstructed per replica or persisted to checkpoints. TorchFT’s [DistributedSampler](https://github.com/meta-pytorch/torchft/blob/3a55d0241c38cd73798af3e0604ffe07ab77190f/torchft/data.py#L23) explicitly permits dropping some samples when a group fails and gives no exactly-once guarantee. Applications should also test crashes after passing the commit gate but before the optimizer or scheduler finishes.

[Official failure assumptions and deployment recommendations](https://meta-pytorch.org/torchft/assumptions_and_recommendations.html)

## 3. What does fault tolerance cost in healthy operation, and how do we measure recovery?

Public PyTorch and Crusoe fault injection used 30 replicas of 10 cards each, for 300 L40S GPUs, with Llama 3 1B as the example model. NCCL ran within groups and TCP Gloo across them. Some faults were injected by cancelling entire Slurm jobs, which does not reproduce every real fabric failure.

| Synthetic failure frequency | Attempted / committed steps | Commit rate | Mean participating replicas | Training efficiency as defined in the original report |
|---|---:|---:|---:|---:|
| About every 60 seconds | 6,249 / 5,145 | 82.3% | 29.6 / 30 | 81.2% |
| About every 15 seconds on average | 888 / 268 | 30.2% | 18.9 / 30 | 13.4% |

The test demonstrates continued commits and recovery under repeated group loss. It also shows that **continued progress can be expensive**. The last column uses the original report’s efficiency metric, distinct from MFU or any projected loss for production MoE. Gloo made it convenient to fail and rebuild quickly in the experiment. TorchFT does not require Gloo. The pinned documentation also lists a native reconfiguration path requiring PyTorch 2.14+ and a supported backend, with Gloo and nccl2 as examples. It emphasizes a surviving bootstrap store, a separate outer process group and managed collectives. Measure availability and steady-state overhead on the intended version. The L40S data cannot rule out intragroup NCCL failures, cascading timeouts or a hang in the first collective after reconfiguration. [Process-group documentation for this source version](https://github.com/meta-pytorch/torchft/blob/3a55d0241c38cd73798af3e0604ffe07ab77190f/docs/source/process_group.rst)

The Reve 2.0 team’s public technical report offers another reference. Ray handles cluster auto-shrink while TorchFT manages membership and commits for surviving replicas. It describes a concrete orchestration integration. It neither establishes use on every Reve training job nor supplies an overhead factor transferable to a thousand-card MoE.

Compare against periodic persistent checkpoints plus whole-job restart using the same model, precision, data and quality target. Include a fault-free baseline.

| Metric | How to measure it |
|---|---|
| **Steady-state overhead** | In fault-free runs, compare effective tokens/s, step P50/P99 and MFU. Break out exposed time for quorum formation, gradient reduction, the commit gate and diagnostic synchronization. Comparing a Gloo setup directly with an NCCL setup confounds backend differences with fault-tolerance overhead. |
| **Progress retained** | Measure `committed useful tokens / wall-clock second` and `committed useful tokens / allocated accelerator-hour`. Include reserved replacements and resources still held by a failed group in the denominator. Also report attempted-to-committed ratio, effective replicas per step and accelerator-hours to equal quality. |
| **Two recovery clocks** | Report P50/P95/P99 separately for `fault → first valid commit by survivors` and `fault → repaired group again contributes valid gradients`. Break the latter into detection, isolation, scheduling, reconfiguration, state transfer and application. A job that stays up without making progress has not demonstrated recovery. |
| **Recovery interference** | Measure donor and receiver HBM, NIC and switch cut bandwidth. Compare healthy-group step P99 and exposed time for EP all-to-all and outer DP before and during repair. Include long stalls as well as successful recoveries. |

Three layers should be distinguished. [NCCL shrink/grow](https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2326/user-guide/docs/usage/communicators.html) handles communicator membership changes, leaving optimizer versioning and data semantics to higher layers. TorchFT connects communication to training commits and live repair while retaining a role for persistent checkpoints. [LocalSGD / DiLoCo](https://meta-pytorch.org/torchft/local_sgd.html) changes what is synchronized across replicas and how often. It entails more than optimizing the per-step all-reduce at no cost. Extending synchronization intervals from 1 to H steps can reduce normal cross-domain communication, but failures can lose a full interval of local work and convergence needs a new comparison. TorchFT still labels its DiLoCo support experimental.

A simple break-even calculation translates all losses into equivalent seconds lost on the fully allocated cluster. If one of R equally sized replicas is absent for τ seconds and healthy-group throughput scales linearly without interference, the cost is `τ/R`. Add global pauses during detection or abort, uncommitted computation and repair contention, avoiding double-counting overlapping intervals. Global recovery with periodic checkpoints costs roughly the restart time plus mean recomputation. Mean recomputation equals about half a checkpoint interval only if faults are uniformly distributed within those intervals. Losses avoided by online fault tolerance must also exceed its ongoing overhead during healthy operation. This calculation tells more about the tradeoff than reporting recovery seconds alone.

## 4. Two calculations for large MoE supernodes

**First, steady-state gradient traffic.** Keep frequent EP/CP/FSDP communication inside complete replicas where possible, with outer DP crossing isolated failure domains. The small number of active MoE parameters per token does not imply that cross-replica gradients scale only with active parameters. If a global batch updates all experts and shards use dense gradient reduction, traffic depends on the **total gradient payload actually reduced**. For uniform ring all-reduce with R identical replicas, each holding G bytes of gradients in aggregate, each replica sends about `2 × (R−1)/R × G` and receives about the same. This is a traffic model, separate from measurements at a top-of-rack switch or individual links. Dividing unidirectional sent bytes by rated bidirectional bandwidth mixes conventions. Hierarchical reduction, compression and the actual EP mapping can change traffic across a cut.

**Second, repair traffic.** In a hypothetical example, a 4T-parameter model is fully sharded over 128 cards. Each parameter needs 2 B of weights and 4 B of optimizer state transferred, excluding master weights, redundant copies and other state. Repairing one group has a theoretical payload of 24 TB, or about 187.5 GB per sender–receiver rank pair with even distribution. If the end-to-end bottleneck leaves the group 2 TB/s of effective one-way bandwidth, **the ideal lower bound for transfer alone is 12 seconds**. At 0.5 TB/s left over from healthy training, it is 48 seconds. If two repairs share the same 2 TB/s cut, their joint completion takes at least 24 seconds by aggregate bandwidth. Actual time also depends on the slowest shard, packing, link congestion, GPU copies and applying state. Account separately for the correctly versioned state and the spare bandwidth actually attainable.

These calculations shape the three tests I would prioritize.

1. **Determine an economical complete replica size.** A replica need not match a supernode. The larger it gets, the more healthy cards one failure takes down with it. An independent failure approximation misses correlated rack power, switch and common driver-version faults. Validate placement and quorum against joint failures.
2. **Verify outer recovery before pursuing single-card replacement inside a group.** On the target CUDA/NCCL or Ascend/HCCL stack, inject rank exits, collective timeouts, slow cards, switch-path interruptions and unavailability of Lighthouse or the discovery service. Verify communicator abort, rebuild, P2P recovery, state consistency and fallback. A public CUDA implementation does not establish equivalent HCCL behavior.
3. **Make repair rate limits part of scheduling.** Compare at least no repair, one rate-limited group repair and concurrent repairs. If healthy-group tail times become unacceptable, try spreading traffic across a few donors or staggering repairs. Use state consistency and accelerator-hours to the quality target for deployment acceptance, alongside replacement speed.

**Conclusion. TorchFT retains completed work by restarting a more suitable unit.** It merits evaluation as an online fault-tolerance baseline when a job can partition into several independently complete sharded replicas, cross-domain gradient load is manageable and repair does not push healthy replicas into long stalls. If the model needs one giant sharding domain just to run, intradomain replacement, redundancy and checkpoint recovery take priority over elastic outer DP. A different research direction, [ElasWave](https://arxiv.org/html/2510.00606v1#S7), explores DP/PP remapping to reclaim healthy cards after losing a group. The two approaches address preserving progress and reclaiming remaining capacity, respectively. Single-group benchmark scores on different backends cannot substitute for comparing these mechanisms.
