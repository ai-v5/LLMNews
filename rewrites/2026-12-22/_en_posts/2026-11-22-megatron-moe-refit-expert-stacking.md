---
title: "Same Weight Bytes, Twice the MoE Refit Speed: Breaking Down Megatron's Expert Stacking"
permalink: /en/2026/11/22/megatron-moe-refit-expert-stacking/
date: 2026-11-22T05:37:00+08:00
summary: "Megatron replaces per-expert weight transfers with EP resharding by projection group. This teardown covers the equal-byte diagnostic, single- and cross-rack GB200 numbers, and separate acceptance checks for network efficiency, staging memory, and RL weight visibility."
last_modified_at: "2026-12-22"
section: explainer
label: "Training–inference interconnects"
tags: [Megatron, MoE, reinforcement learning, EP, NCCL, interconnects]
demo: false
sources:
  - title: "Megatron-LM #8606: description, experiments, and merge record"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/8606"
  - title: "Megatron-LM #8606: code and test diff"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/8606/files"
  - title: "Megatron-LM merge commit ae90c188"
    url: "https://github.com/NVIDIA/Megatron-LM/commit/ae90c188f44080a8a76da0cec1ee608e6d0d864a"
translated_on: "2026-12-22"
source_sha256: "34f643d6c950c6152d1a1ff335acfdea6c98f81b41ae4686ac7aa016ad98333a"
---

Merge a pile of independent small transfers into one distributed tensor operation and MoE refit gets more than twice as fast for the exact same weight bytes. In Megatron's public comparison, Nemotron-3-Ultra resharding inside one GB200 NVL72 rack dropped from 1,602 ms to 706 ms—more than cutting transfer time in half. A two-rack deployment dropped from 35,891 ms to 22,615 ms, shaving over 13 seconds off every refit. The clearest proof of why came from a small diagnostic: holding logical weight bytes constant and changing only expert tensor granularity cut the old path from 950 ms to 322 ms.

This piece covers moving weights from training GPUs to inference GPUs; when live generation requests switch to the new weights is a separate layer. [Megatron-LM #8606](https://github.com/NVIDIA/Megatron-LM/pull/8606) merged on November 21 at 00:27:25 UTC (08:27 Beijing time). Performance numbers come from the PR author's runs on documented earlier branch commits.

## 1. Reshard EP by projection group, not one expert at a time

When reinforcement learning splits training and inference onto separate GPU pools, training ranks and inference replicas can run different expert-parallel (EP) layouts. Each refit reshards updated weights to match inference-side ownership. M2N here redistributes tensors from a group of training ranks to a group of inference ranks, completely distinct from MoE forward token dispatch/combine.

The old native M2N planner emitted one single-source, single-destination rank operation per expert weight. Even inside a rack with plenty of links, each work unit only touches one rank pair. The new planner gathers all experts of the same projection in a layer into one logical tensor of shape `[E, *expert_shape]`, sharded along the expert axis across source and destination EP groups. Each qualifying projection group needs just one spec per destination EP group; multiple destination EP groups can round-robin across different source EP replicas. See the [planner diff](https://github.com/NVIDIA/Megatron-LM/pull/8606/files) for the exact constraints.

```text
Per expert: expert 0 → rank a; expert 1 → rank a; expert 2 → rank b; …
By projection group: training EP [a slice of experts per rank] → M2N → inference EP [new ownership slice]
```

Stacking still depends on memory layout at landing time. Compatible parameters already laid out back-to-back in one storage allocation form a direct zero-copy view. Non-contiguous layouts pack on the source side, then land in staging on the destination side for batched write-back. Receiver-side conversions such as Torch MXFP8 also land in staging first and convert per expert. Missing experts, mismatched projection shapes or dtypes, overlapping source and destination EP groups, ETP sharding inside experts, and certain packed/strided expert layouts send that projection group back to the per-expert path. The PR separately adds strided TP shard descriptors for dense SwiGLU; that scope covers dense SwiGLU only, while those strided expert layouts keep falling back. See the [implementation and tests](https://github.com/NVIDIA/Megatron-LM/pull/8606/files).

## 2. The equal-byte test: finer splits waste more time

In a Qwen3-30B diagnostic, the author held total weight bytes constant and split them into either 128 or 16 experts.

| Split at equal logical bytes | Per-expert M2N | Stacked M2N |
| --- | ---: | ---: |
| 128 experts | 950 ms | 146 ms |
| 16 experts | 322 ms | 144 ms |

For the exact same byte volume, splitting into 128 chunks slowed the old path down nearly 3×, while the stacked path barely moved (146 ms vs. 144 ms). This control cleanly separates "moving more bytes" from "slicing the same bytes too finely" to isolate refit transport overhead, unrelated to inference quality at 16 experts.

Host overhead tells the same story: CPU time inside native calls was only 19–68 ms, an order of magnitude too small to explain gaps of hundreds of milliseconds. Based on the controls, the author attributes most of the cost to per-expert transfers keeping only a few links busy while leaving the rest of the EP interconnect idle. The PR omits per-link occupancy counters, so that mechanism comes directly from the controlled timings; changing topology, message parallelism, or EP layout can shift the bottleneck elsewhere. See the [PR diagnostic experiment](https://github.com/NVIDIA/Megatron-LM/pull/8606).

## 3. How to read the single- and cross-rack GB200 numbers

The table below shows BF16 measurements for Nemotron-3-Ultra run by the PR author on branch commit `cc5989a57`; later review carried this large table forward. Training and inference used disjoint GPUs. Within each row, all three backends ran in the same job, taking the median of 10 runs after 3 warmups. Both M2N columns enabled split communicators, and the per-expert column disabled stacking on the same branch.

| Job size and placement | Training → inference EP (all TP8) | Logical bytes/refit | NCCL send/recv | Per-expert M2N | Stacked M2N | Per-expert / stacked |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 8 nodes, one rack | EP16 → EP8 × 2 replicas | 2,248 GB | 4,597 ms | 1,602 ms | 706 ms | 2.27× |
| 16 nodes, one rack | EP32 → EP8 × 4 replicas | 4.50 TB | 3,410 ms | 3,210 ms | 1,302 ms | 2.47× |
| 32 nodes, two racks | EP64 → EP8 × 8 replicas | 8.99 TB | 32,042 ms | 35,891 ms | 22,615 ms | 1.59× |

Four things stand out when reading this table:

1. **Match the baseline**: On 8 nodes, 6.51× compares stacked M2N against NCCL send/recv. To measure stacking against the old M2N path, use 2.27× in the same row.
2. **32 nodes changes multiple variables**: Training occupied one rack and inference the other, so the author notes all traffic crossed racks over InfiniBand. Old M2N trails send/recv here, while stacked M2N pulls ahead by roughly 1.42×—showing coarser granularity pays off across racks too. Scaling from 16 to 32 nodes also changes training EP, replica count, and total bytes, so row-to-row differences mix scale with rack-crossing cost rather than isolating a pure cross-rack penalty.
3. **Keep cold starts separate**: The PR changed default communicator settings, yet both M2N columns enable split communicators, so that change sets their shared baseline. Separately, Ultra's first refit dropped from 12.6 s to 8.9 s while communicator count fell from 34 to 4. Track that as cold-start cost apart from the warmed medians.
4. **Separate job-level delivery rate from link bandwidth**: On 8 nodes, `2,248 GB / 0.706 s ≈ 3.18 TB/s` measures job-level logical delivery rate—handy for comparing setups side by side. Turning that into per-GPU or per-link bandwidth and utilization requires rank-to-NIC mappings, link directions, paths, and traffic counters.

In the same PR, Qwen3-235B-A22B on 8 nodes dropped from 983 ms per expert to 371 ms stacked (2.65×), matching the scale of Ultra's gain. Dense Llama-3-70B has no experts to stack; both sides issued identical native call counts, leaving timing differences inside measurement noise. See the [full PR tables and controls](https://github.com/NVIDIA/Megatron-LM/pull/8606).

## 4. Test four layers separately on your own cluster

The PR targets the core transfer path. Before making an architecture call on your own cluster, run four separate acceptance checks:

| Comparison | Hold fixed | Record |
| --- | --- | --- |
| Message granularity | Logical bytes, weights, training/inference EP and replica count, placement, split settings | Native calls and message-size distribution; end-to-end refit p50/p95; actual TX/RX bytes and link busy time per rank and rail |
| Placement and network | Same topology size and logical rank graph, varying only single- vs. cross-rack placement where possible; fix stacking | Cross-rack share of bytes, slowest rank, effectively concurrent links, background traffic, synchronization waits |
| Memory and conversion | Weight dtype, buffer reuse policy; test view/pack and receiver conversion separately | Pack/scatter and communication critical path, peak staging HBM; elementwise checks of destination tensors and scales |
| Weight visibility | Same update window, request set, and version policy | Time from publication to availability on all inference ranks; old-request completion, mixed-version and rejected counts; qualifying rollouts/s |

Staring at total duration alone invites two classic reversals: transfers get faster while staging HBM spikes and squeezes KV cache or generation concurrency; or bytes land intact while one rank flips versions late, mixing two policies across ranks or tokens. Timestamp pack, transfer, placement, and visibility on one clock so you can separate summed durations from the overlapped critical path. Log first refit, warmed refit, and repeated update cycles separately to capture the real cost of publishing versions.

For correctness, the author checked per-tensor bit fingerprints against send/recv and reported zero mismatches. Follow-up testing on four GB200 ranks covered Torch MXFP8 weights and scales, with two optional vLLM/FlashInfer variants deselected. The big table measures BF16 throughput, so low-precision refit throughput needs its own benchmark; static fingerprints verify written bits, while live-request version consistency is a separate verification layer we also broke down in our [earlier TensorRT-LLM 1.3 analysis]({{ '/en/2026/11/21/tensorrt-llm-130-rubin-moe-rollout/' | relative_url }}).

Finally, translate refit gains back into total RL job time by checking whether refit sits on the critical path. In a hypothetical fully serial iteration where refit originally took 20% of the step, a 2.27× faster refit speeds up the whole iteration by roughly `1 / (0.8 + 0.2/2.27) ≈ 1.13×`. If generation or training already hides refit, the win tends to show up as lower version lag or more usable rollouts rather than shorter step times. I would first verify that coarser granularity actually saturates the links, then check what that wait time was blocking.
