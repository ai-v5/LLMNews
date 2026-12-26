---
title: "Why sending fewer FSDP2 weight bytes can slow training"
date: 2026-12-14T04:40:00+08:00
summary: "Two VeOmni experiments on pairs of B200s separate communication payload, packing cost and training step time."
section: weekly
label: "Training systems"
tags: [FSDP2, FP8, VeOmni]
demo: false
permalink: /en/2026/12/14/fsdp2-low-precision-allgather/v1/
translated_on: "2026-12-14"
source_sha256: 14e9a2ed6681de504e6738ee72d33e24f3d74cb19312a0bfeec3ce158638daa7
sources:
  - title: "VeOmni #1590"
    url: "https://github.com/ByteDance-Seed/VeOmni/pull/1590"
  - title: "VeOmni #1591"
    url: "https://github.com/ByteDance-Seed/VeOmni/pull/1591"
  - title: "PyTorch FSDP2"
    url: "https://docs.pytorch.org/docs/stable/distributed.fsdp.fully_shard.html"
  - title: "OCP MX v1.0"
    url: "https://www.opencompute.org/documents/ocp-microscaling-formats-mx-v1-0-spec-final-pdf"
layout: post
lang: en
version_of: /en/2026/12/14/fsdp2-low-precision-allgather/
alternate: /2026/12/14/fsdp2-low-precision-allgather/v1/
---

## The takeaway

**Sending half as many weight bytes can make an FSDP2 step slower. Packing the same number of MXFP8 bytes differently can make it faster.** Two public VeOmni pull requests from ByteDance Seed keep matrix compute precision fixed and vary how weights are prepared and gathered. That makes them more useful for sizing bandwidth and choosing a software optimization than a blanket BF16-versus-FP8 training comparison.

Both proposals were open as of December 14, 04:40 Beijing time. These are author measurements on two B200s: an MLP proxy in one case, and a complete small model with synthetic data in the other. Neither is a large-cluster result.

## From weight shards to matrix multiplication

![FSDP2 weight sharding, packing, communication and matrix multiplication]({{ '/assets/en/fsdp2-low-precision-allgather.svg' | relative_url }})

FSDP2 normally keeps only a parameter shard on each device. It temporarily collects the full layer weights with AllGather. Resharding just after forward means backward must gather the weights again. The forward pass and input gradient **dX** both use the weights; the weight gradient **dW** uses the input and incoming gradient. Gradient ReduceScatter follows its own path. Neither proposal moves FP32 gradient reduction or optimizer state to FP8. See the [PyTorch FSDP2 documentation](https://docs.pytorch.org/docs/stable/distributed.fsdp.fully_shard.html).

## Experiment 1: half the payload, opposite step-time results

[VeOmni #1590](https://github.com/ByteDance-Seed/VeOmni/pull/1590) compares gathering BF16 before conversion for the FP8 GEMM with converting shards to FP8 before gathering. The latter adds a scalar MAX AllReduce per projection to agree on the scale across shards, then transports E4M3 bytes. Forward and dX reuse one physical layout. **The scale must be ready before packing, and packing must be ready before the AllGather can start.** Changing the dtype adds dependencies.

| Tokens/rank | BF16 gather | FP8 gather | Same-work throughput change |
|---:|---:|---:|---:|
| 512 | 29.84 ms | 39.75 ms | −24.94% |
| 4,096 | 46.07 ms | 40.03 ms | +15.09% |

The proxy uses four residual SwiGLU blocks, width 4096→11008→4096, with no attention, data loading or activation recomputation. Both paths use native tensorwise FP8 GEMMs, reshard after forward, and reduce gradients in FP32. Two B200s, two runs in reverse ordering, median of 14 block averages using the slower rank. The eight AllGather calls per step take **1,032→516 MiB of input per rank**, excluding MAX and gradient collectives. This is not measured traffic on the links. Peak allocated memory falls from 5.17→4.72 GiB and 5.97→5.68 GiB, respectively. An earlier test on a different B200 pair found a gain at the short shape that did not reproduce. The cause is unresolved. Two points do not establish a universal crossover or assign the short-shape loss entirely to MAX.

## Experiment 2: faster packing without changing the payload

[VeOmni #1591](https://github.com/ByteDance-Seed/VeOmni/pull/1591) uses a different precision recipe. MXFP8 shares a scale across groups of 32 elements. Forward and dX group along different axes, so transposing already quantized values is not the same as quantizing the other orientation. Each orientation has one byte per weight plus one scale byte per 32 weights. **Two orientations therefore carry 2 × (1 + 1/32) = 2.0625 B per weight**, or 3.125% more than one BF16 copy at 2 B. This is the logical payload for selected tensors before alignment, not measured link traffic. See the [OCP MX specification](https://www.opencompute.org/documents/ocp-microscaling-formats-mx-v1-0-spec-final-pdf).

The fused kernel rounds each 32×32 tile to BF16 once, computes independent row and column scales, then writes values and scales directly to the gather layout. It removes duplicate preparation and transpose copies without changing the gather format.

| Tokens/rank | BF16 gather | Original MXFP8 pack | Fused MXFP8 pack | vs. original MXFP8 / vs. BF16 |
|---:|---:|---:|---:|---:|
| 512 | 723.28 ms | 938.74 ms | 659.41 ms | +42.36% / +9.7% |
| 4,096 | 719.37 ms | 923.44 ms | 649.46 ms | +42.19% / +10.8% |

The benchmark uses two B200s, the complete 28-layer Qwen3-1.7B model with random initialization, and synthetic tokens. All three arms use native MXFP8 arithmetic. **The 42% is relative to the older packing path; about 10% is relative to the BF16 gather control.** The authors report byte-for-byte agreement in all four packing buffers across 2,352 shard packs. The normal long-shape run had nondeterministic attention backward; a separate deterministic three-step run matched losses exactly. That does not establish long-run training convergence.

## Engineering advice: find what is waiting before provisioning bandwidth

For fixed work, throughput uplift is old step time divided by new step time, minus one. The short shape cost an extra 9.91 ms and the long shape saved 6.04 ms in the first experiment. These are whole-step differences, not timings for a particular operator. As a first-order model, subtract newly exposed preparation time from the saved, unhidden gather time, then account for memory pressure, prefetch depth and slow ranks. Halving traffic already hidden behind GEMM need not save step time. A short scale or packing operation can still stall the whole group if the next gather is waiting for it.

A practical validation sequence:

1. **Match the controls.** Hold compute precision, shard groups, recomputation, prefetch, input shapes and useful token count fixed. Compare BF16 gather, low-precision gather and fused low-precision packing. At multi-node scale, measure intra-node and cross-node gathers separately; do not extrapolate two-device results.
2. **Measure the critical path.** Capture preparation, MAX, AllGather, layout conversion, GEMM and ReduceScatter on the timeline and measure overlap. Log forward/backward gather counts, padding, link bytes and rank tails. Separately track peak memory, useful tokens/s and p95 step time under load. Include both small microbatches and long sequences.
3. **Validate training separately.** Check scales, weights, dX, dW, updates and checkpoint resume before comparing long-run loss and task quality. Format validation does not establish performance for a particular chip, cluster or real workload.

**Deployment decision:** keep BF16 gather as the control, rather than making low-precision gather a global default. Select paths by projection layout, tokens per rank and shard-group scope after measuring them. Neither proposal establishes a ready-made threshold.
