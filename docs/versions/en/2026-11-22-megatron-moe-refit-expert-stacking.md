---
title: "Same Weight Bytes, Twice the MoE Refit Speed: Megatron's Expert Stacking Experiment"
permalink: /en/2026/11/22/megatron-moe-refit-expert-stacking/v1/
date: 2026-11-22T05:37:00+08:00
summary: "Megatron replaces per-expert transfers with EP resharding by projection group. The equal-byte experiment and single- and cross-rack GB200 results show how to test link efficiency, staging memory, and RL weight versions separately."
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
translated_on: "2026-12-03"
source_sha256: c30bf2fd6d4ec689324ef525fd28b0fdaa109aeed4fddd87474130e5ba626cd3
layout: post
lang: en
version_of: /en/2026/11/22/megatron-moe-refit-expert-stacking/
alternate: /2026/11/22/megatron-moe-refit-expert-stacking/v1/
---

> Public sources screened over the 24 hours ending November 22 at 05:37 Beijing time.

**Turning many independent small transfers into one distributed tensor operation can shorten MoE refit while moving the same weight bytes.** In Megatron's public comparison, Nemotron-3-Ultra resharding within one GB200 NVL72 rack fell from 1,602 ms to 706 ms. A different deployment across two racks fell from 35,891 ms to 22,615 ms. A smaller experiment helps explain why: changing only expert tensor granularity while holding logical weight bytes constant took the old path from 950 ms to 322 ms.

This article concerns **moving weights from training GPUs to inference GPUs**. When a version change becomes visible to active generation requests is a separate issue. [Megatron-LM #8606](https://github.com/NVIDIA/Megatron-LM/pull/8606) merged November 21 at 00:27:25 UTC (08:27 Beijing time). The PR author measured the reported performance on documented earlier branch commits. We did not independently retest, and the large benchmark was not rerun on the final merge.

## 1. EP resharding on groups of like projections

When reinforcement learning uses disjoint training and inference GPU pools, training ranks and inference replicas can have different expert-parallel (EP) layouts. A refit reshards new weights according to inference-side ownership. M2N here redistributes tensors from a group of training ranks to a group of inference ranks. MoE forward token dispatch/combine is a different operation.

The old native M2N planner described each expert weight as a single-source, single-destination rank operation. Even in a rack with many links, that work unit describes a transfer between one rank pair. The new planner finds all experts with the same projection in a layer and represents them as one logical tensor of shape `[E, *expert_shape]`, sharded on the expert axis in the source and destination EP groups. A qualifying projection group needs just one spec per destination EP group. Multiple destination groups can round-robin across source EP replicas. See the [planner diff](https://github.com/NVIDIA/Megatron-LM/pull/8606/files) for constraints.

```text
Per expert: expert 0 → rank a, expert 1 → rank a, expert 2 → rank b, …
By projection group: training EP [a slice of experts per rank] → M2N → inference EP [new ownership slice]
```

**Being stackable does not guarantee zero copy.** Compatible parameters stored back-to-back in one storage allocation can form a view. Otherwise sources may need packing and destinations may stage and batch write-back. With a receiver transformation such as Torch MXFP8, data can still land in staging before per-expert conversion. Missing experts, inconsistent projection shapes/dtypes, overlapping source and destination EP groups, ETP sharding within experts, and some packed/strided layouts can force a group back to the per-expert path. The PR separately adds strided TP shard descriptions for dense SwiGLU. **That does not make every strided expert stackable.** [Implementation and tests](https://github.com/NVIDIA/Megatron-LM/pull/8606/files).

## 2. The cleanest evidence: fixed bytes, different granularity

In a Qwen3-30B diagnostic test, the author split equal weight volume into 128 or 16 experts:

| Split at equal logical bytes | Per-expert M2N | Stacked M2N |
| --- | ---: | ---: |
| 128 experts | 950 ms | 146 ms |
| 16 experts | 322 ms | 144 ms |

This **transport diagnostic** isolates refit overhead. It does not claim that deploying the actual model with 16 experts preserves inference quality. It distinguishes more data from the same data split too finely.

Host time inside native calls was only 19–68 ms, insufficient to explain differences of hundreds of milliseconds. The author attributes most of the cost to per-expert transfers keeping only a few links busy and leaving the rest of the EP interconnect idle. That **mechanism is supported by controls**, though the PR has no per-link occupancy counters. Changing topology, message parallelism, or EP layout could move the bottleneck. [PR diagnostic experiment](https://github.com/NVIDIA/Megatron-LM/pull/8606).

## 3. GB200 benefits within and across racks, but three rows cannot isolate a cross-rack penalty

The following BF16 measurements of Nemotron-3-Ultra are from the author. Training and inference use different GPUs. Within each row the three backends were compared inside the same job, using the median of ten runs after three warmups. Both M2N columns enable split communicators. The per-expert column disables stacking on the same branch. The data comes from `cc5989a57`. The PR explicitly says the large table was not rerun during subsequent review.

| Job size and placement | Training → inference EP (all TP8) | Logical bytes/refit | NCCL send/recv | Per-expert M2N | Stacked M2N | Per-expert / stacked |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 8 nodes, one rack | EP16 → EP8 × 2 replicas | 2,248 GB | 4,597 ms | 1,602 ms | 706 ms | 2.27× |
| 16 nodes, one rack | EP32 → EP8 × 4 replicas | 4.50 TB | 3,410 ms | 3,210 ms | 1,302 ms | 2.47× |
| 32 nodes, two racks | EP64 → EP8 × 8 replicas | 8.99 TB | 32,042 ms | 35,891 ms | 22,615 ms | 1.59× |

Four details shape the interpretation:

1. **The 6.51× gain on eight nodes compares stacked M2N with send/recv.** Use 2.27× in that row to estimate the gain from stacking itself.
2. **At 32 nodes, training occupies one rack and inference the other.** The author says all data for that placement crosses racks over InfiniBand. Old M2N is slower than send/recv in this row, whereas stacked M2N is about 1.42× faster. Moving from 16 to 32 nodes also changes training EP, destination replica count, and bytes. The between-row difference cannot all be attributed to rack crossings.
3. **Default communicator configuration changed in code, but does not explain this table.** Both M2N columns use split. A separate first Ultra refit dropped from 12.6 to 8.9 s while communicator count fell from 34 to 4. This is cold-start overhead and should be kept separate from warmed timings.
4. **Logical bytes divided by time give delivery rate at job level.** For example, 2,248 GB / 0.706 s ≈ 3.18 TB/s on the logical volume delivered in this row. Without rank-to-NIC mappings, directions, paths, and traffic counters, this cannot be labeled per GPU or per link. Dividing it by a bidirectional peak does not yield meaningful utilization.

The same PR reports Qwen3-235B-A22B on eight nodes at 983 ms per expert versus 371 ms stacked (2.65×). Dense Llama-3-70B has no experts to stack. The author reports equal native call counts in both paths, so a noisy timing difference cannot be assigned to stacking. [Full tables and controls](https://github.com/NVIDIA/Megatron-LM/pull/8606).

## 4. Measure the network, staging, and versions separately before choosing an architecture

The following are proposed engineering acceptance tests, beyond the PR's reported results.

| Comparison | Hold fixed | Record |
| --- | --- | --- |
| Message granularity | Logical bytes, weights, training/inference EP and replica count, placement, split settings | Native calls and message-size distribution, end-to-end refit p50/p95, actual TX/RX bytes and link busy time per rank and rail |
| Placement and network | Same topology size and logical rank graph, varying only rack placement where possible. Fix stacking. | Cross-rack share of bytes, slowest rank, effectively concurrent links, background traffic, synchronization waits |
| Memory and conversion | Weight dtype, buffer reuse. Test view/pack and receiver conversion separately. | Pack/scatter and communication critical path, peak staging HBM, elementwise destination tensor/scale checks |
| Weight visibility | Same update window, request set, and version policy | Publication to availability on all inference ranks, handling of old requests, mixed-version/rejected counts, qualifying rollouts/s |

Total time alone misses two possible reversals. First, faster transfer can raise peak staging memory, evicting KV or limiting generation concurrency. Second, bytes may arrive correctly while one rank switches versions late, mixing two policies across ranks or tokens. Timestamp pack, transfer, placement, and visibility on a common clock and distinguish summed durations from the overlapped critical path. Record first refit, warmed refit, and repeated update cycles separately. One hot median cannot describe every version publication.

In disclosed refit validation, the author compared per-tensor bit fingerprints with send/recv and reported no mismatches. Later testing on four GB200 ranks covered Torch MXFP8 data and scales. Two optional vLLM/FlashInfer variants were deselected. **The large BF16 table does not establish low-precision refit throughput. Bit-identical static writes do not establish version consistency for live requests.** The latter was also discussed in our [TensorRT-LLM 1.3 analysis]({{ '/en/2026/11/21/tensorrt-llm-130-rubin-moe-rollout/' | relative_url }}).

To translate refit acceleration into overall RL job gains, first determine whether refit lies on the critical path. In a hypothetical fully serial iteration where refit originally consumed 20%, a 2.27× faster refit yields about `1 / (0.8 + 0.2/2.27) ≈ 1.13×` overall. If training or generation already hides refit, the benefit may appear as less version lag or more usable rollouts rather than shorter steps. **First establish whether transfer granularity can utilize the links, then identify what that time previously blocked.**
