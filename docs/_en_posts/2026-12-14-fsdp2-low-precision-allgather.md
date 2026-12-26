---
title: "Why sending fewer FSDP2 weight bytes can slow training"
date: 2026-12-14T04:40:00+08:00
summary: "Two VeOmni experiments on pairs of B200s separate communication payload, packing cost and training step time."
section: weekly
label: "Training systems"
tags: [FSDP2, FP8, VeOmni]
demo: false
permalink: /en/2026/12/14/fsdp2-low-precision-allgather/
translated_on: '2026-12-26'
source_sha256: 78eda109db3938f9492f88b0ba6f674552fed9f667d9df790c9af18694d2a872
sources:
  - title: "VeOmni #1590"
    url: "https://github.com/ByteDance-Seed/VeOmni/pull/1590"
  - title: "VeOmni #1591"
    url: "https://github.com/ByteDance-Seed/VeOmni/pull/1591"
  - title: "PyTorch FSDP2"
    url: "https://docs.pytorch.org/docs/stable/distributed.fsdp.fully_shard.html"
  - title: "OCP MX v1.0"
    url: "https://www.opencompute.org/documents/ocp-microscaling-formats-mx-v1-0-spec-final-pdf"
editorial_version: v2
last_modified_at: '2026-12-26'
---


## The takeaway

**Sending half as many weight bytes can make an FSDP2 step slower. Packing the same number of MXFP8 bytes differently can make it faster.** Two public VeOmni pull requests from ByteDance Seed keep matrix compute precision fixed and vary how weights are prepared and gathered. That makes them more useful for sizing bandwidth and choosing a software optimization than a blanket BF16-versus-FP8 training comparison.

Both proposals were open as of December 14, 04:40 Beijing time. The numbers are the authors' own, measured on two B200s: an MLP proxy workload in one case, a complete small model on synthetic data in the other. Neither is a large-cluster result.

## From weight shards to matrix multiplication

![FSDP2 weight sharding, packing, communication and matrix multiplication]({{ '/assets/en/fsdp2-low-precision-allgather.svg' | relative_url }})

FSDP2 normally keeps only a parameter shard on each device. It temporarily collects the full layer weights with AllGather. Resharding just after forward means backward must gather the weights again. The forward pass and input gradient **dX** both use the weights; the weight gradient **dW** uses the input and incoming gradient. Gradient ReduceScatter takes a separate path. Neither proposal moves FP32 gradient reduction or optimizer state to FP8. See the [PyTorch FSDP2 documentation](https://docs.pytorch.org/docs/stable/distributed.fsdp.fully_shard.html).

## Experiment 1: half the bytes, step time moves both ways

[VeOmni #1590](https://github.com/ByteDance-Seed/VeOmni/pull/1590) compares two ways to gather:

- gather in BF16, then convert for the FP8 GEMM;
- convert the shards to FP8 first, then gather.

The second path needs a scalar MAX AllReduce per projection so every shard uses the same scale, then it ships E4M3 bytes. Forward and dX can share one physical layout. This is more than a dtype change; it adds dependencies: **the scale must exist before packing, and packing must finish before the AllGather can launch.** That whole chain sits on the critical path.

| Tokens/rank | BF16 gather | FP8 gather | Same-work throughput change |
|---:|---:|---:|---:|
| 512 | 29.84 ms | 39.75 ms | −24.94% |
| 4,096 | 46.07 ms | 40.03 ms | +15.09% |

The proxy uses four residual SwiGLU blocks, width 4096→11008→4096, with no attention, data loading or activation recomputation. Both paths use native tensorwise FP8 GEMMs, reshard after forward, and reduce gradients in FP32. Two B200s, two runs in reverse ordering, median of 14 block averages using the slower rank. The eight AllGather calls per step take **1,032→516 MiB of input per rank**, excluding MAX and gradient collectives. This is not measured traffic on the links. Peak allocated memory falls from 5.17→4.72 GiB and 5.97→5.68 GiB, respectively. An earlier test on a different B200 pair found a gain at the short shape that did not reproduce. The cause is unresolved. Two points do not establish a universal crossover or assign the short-shape loss entirely to MAX.

## Experiment 2: faster packing without changing the payload

[VeOmni #1591](https://github.com/ByteDance-Seed/VeOmni/pull/1591) uses a different precision recipe. MXFP8 shares one scale across every 32 elements. Forward and dX group along different axes, so you cannot transpose already-quantized values and call them the other orientation's quantization.

So two copies are sent: one byte per weight per orientation, plus one scale byte per 32 weights. **With ideal layout, the two copies come to 2 × (1 + 1/32) = 2.0625 B per weight**, 3.125% more than a single BF16 copy at 2 B. That is the logical payload of the selected tensors before alignment; real link traffic has to be measured on its own. The format rules are in the [OCP MX specification](https://www.opencompute.org/documents/ocp-microscaling-formats-mx-v1-0-spec-final-pdf).

The fused kernel rounds each 32×32 tile to BF16 once, computes independent row and column scales, then writes values and scales directly to the gather layout. It removes duplicate preparation and transpose copies without changing the gather format.

| Tokens/rank | BF16 gather | Original MXFP8 pack | Fused MXFP8 pack | vs. original MXFP8 / vs. BF16 |
|---:|---:|---:|---:|---:|
| 512 | 723.28 ms | 938.74 ms | 659.41 ms | +42.36% / +9.7% |
| 4,096 | 719.37 ms | 923.44 ms | 649.46 ms | +42.19% / +10.8% |

The benchmark runs the complete 28-layer Qwen3-1.7B on two B200s, with random initialization and synthetic tokens. All three arms use native MXFP8 arithmetic. **The 42% is relative to the older packing path; about 10% is relative to the BF16 gather control.** The authors report byte-for-byte agreement in all four packing buffers across 2,352 shard packs. The normal long-shape run had nondeterministic attention backward; a separate deterministic three-step run matched losses exactly. That does not establish long-run training convergence.

## Engineering advice: find what is waiting before provisioning bandwidth

For fixed work, throughput uplift is old step time divided by new step time, minus one. The short shape cost an extra 9.91 ms and the long shape saved 6.04 ms in the first experiment. These are whole-step differences, not timings for a particular operator. As a first-order model, subtract newly exposed preparation time from the saved, unhidden gather time, then account for memory pressure, prefetch depth and slow ranks. Halving traffic already hidden behind GEMM need not save step time. Conversely, a scale or packing step, however short, slows the whole group if the next gather is stuck waiting on it.

1. **Set up controls.** Fix operator compute precision, shard groups, recomputation, prefetch, input shapes and useful tokens, then measure BF16 gather, low-precision gather and fused low-precision packing. When moving to multi-node, account for intra-node and cross-node AllGather separately, and do not carry two-GPU results over as-is.
2. **Measure the critical path.** For each step, record the timeline and actual overlap of preparation, MAX, AllGather, layout conversion, GEMM and ReduceScatter; count forward and backward gathers, alignment padding, actual link traffic and per-rank tails. Report peak memory, useful tokens/s and p95 step time under full load as separate columns. Test both small microbatches and long sequences.
3. **Validate training independently.** Verify scales, weights, dX, dW, updated weights and checkpoint resume first, then compare long-run loss and task quality. Communication-format results describe that format on that configuration; do not stretch them into performance promises for a particular chip, cluster size or real model.

**Deployment call:** keep BF16 gather as the control and do not turn low-precision gather on as a global default. Select paths by projection layout, tokens per rank and shard-group scope after measuring them. Neither proposal establishes a ready-made threshold.
