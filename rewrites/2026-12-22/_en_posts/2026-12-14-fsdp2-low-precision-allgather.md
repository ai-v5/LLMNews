---
title: "Why can sending half the FSDP2 weight bytes make training slower?"
date: 2026-12-14T04:40:00+08:00
summary: "Two VeOmni experiments on pairs of B200s break out communication bytes, packing cost and training step time."
last_modified_at: "2026-12-22"
section: weekly
label: "Training systems"
tags: [FSDP2, FP8, VeOmni]
demo: false
permalink: /en/2026/12/14/fsdp2-low-precision-allgather/
translated_on: "2026-12-22"
source_sha256: "0c0ab126d01fc8b2d2947cfd31d793233b192a2bb6129b1add209af5c2571005"
sources:
  - title: "VeOmni #1590"
    url: "https://github.com/ByteDance-Seed/VeOmni/pull/1590"
  - title: "VeOmni #1591"
    url: "https://github.com/ByteDance-Seed/VeOmni/pull/1591"
  - title: "PyTorch FSDP2"
    url: "https://docs.pytorch.org/docs/stable/distributed.fsdp.fully_shard.html"
  - title: "OCP MX v1.0"
    url: "https://www.opencompute.org/documents/ocp-microscaling-formats-mx-v1-0-spec-final-pdf"
---

## The takeaway

**Gathering FSDP2 weights in FP8 cuts the bytes, but not necessarily the step time. MXFP8 saves no bytes at all, yet a different packing scheme still makes it faster.** ByteDance Seed opened two public pull requests against VeOmni. Both leave matrix compute precision alone and change only how weights are prepared and gathered. Splitting the problem this way answers two practical questions better than a straight BF16-versus-FP8 training comparison: how to provision cluster bandwidth, and which part of the framework to optimize.

Neither PR had been merged as of December 14, 04:40 Beijing time. The numbers are the authors' own, measured on two B200s: an MLP proxy workload in one case, a complete small model on synthetic data in the other. The scale is two GPUs, which is a different regime from a large cluster.

## One diagram: weights from shard to matrix multiply

![FSDP2 weight sharding, packing, communication and matrix multiplication]({{ '/assets/en/fsdp2-low-precision-allgather.svg' | relative_url }})

Normally FSDP2 keeps only a parameter shard on each GPU. When a layer is about to run, AllGather stitches the shards into a temporary full weight. If the layer reshards right after forward, backward has to gather it again.

The forward matrix multiply needs the weights, and so does the input gradient **dX** in backward; the weight gradient **dW** uses the input and the upstream gradient. Gradient ReduceScatter takes a separate path. Both proposals touch only the weight gather; FP32 gradient reduction and optimizer state stay as they are. Details are in the [PyTorch FSDP2 documentation](https://docs.pytorch.org/docs/stable/distributed.fsdp.fully_shard.html).

## Experiment 1: half the bytes, step time moves both ways

[VeOmni #1590](https://github.com/ByteDance-Seed/VeOmni/pull/1590) compares two ways to gather:

- gather in BF16, then convert for the FP8 GEMM;
- convert the shards to FP8 first, then gather.

The second path needs a scalar MAX AllReduce per projection so every shard uses the same scale, then it ships E4M3 bytes. Forward and dX can share one physical layout. This is more than a dtype change; it adds dependencies: **the scale must exist before packing, and packing must finish before the AllGather can launch.** That whole chain sits on the critical path.

| Tokens/rank | BF16 gather | FP8 gather | Same-work throughput change |
|---:|---:|---:|---:|
| 512 | 29.84 ms | 39.75 ms | −24.94% |
| 4,096 | 46.07 ms | 40.03 ms | +15.09% |

The short shape got a quarter slower; the long shape got 15% faster. Test setup:

- four residual SwiGLU blocks, width 4096→11008→4096, with no attention, data loading or activation recomputation;
- both paths use native tensorwise FP8 GEMMs, reshard after forward, and reduce in FP32;
- two B200s, two runs in opposite order, reporting the median of 14 block averages from the slower rank.

Each step issues 8 AllGathers per rank, and their combined input drops from **1,032 MiB to 516 MiB**. That figure counts AllGather input only; MAX and gradient traffic are excluded, and actual bytes on the link have to be measured separately. Peak allocated memory falls from 5.17→4.72 GiB and 5.97→5.68 GiB for the two shapes.

On a different B200 pair, the authors had earlier seen a gain at the short shape, but it did not reproduce and the cause is still unknown. Two data points cannot pin down a general crossover, and the short-shape regression cannot be blamed entirely on MAX.

## Experiment 2: not a byte saved, still faster with better packing

[VeOmni #1591](https://github.com/ByteDance-Seed/VeOmni/pull/1591) uses a different precision recipe. MXFP8 shares one scale across every 32 elements. Forward and dX group along different axes, so you cannot transpose already-quantized values and call them the other orientation's quantization.

So two copies are sent: one byte per weight per orientation, plus one scale byte per 32 weights. **With ideal layout, the two copies come to 2 × (1 + 1/32) = 2.0625 B per weight**, 3.125% more than a single BF16 copy at 2 B. That is the logical payload of the selected tensors before alignment; real link traffic has to be measured on its own. The format rules are in the [OCP MX specification](https://www.opencompute.org/documents/ocp-microscaling-formats-mx-v1-0-spec-final-pdf).

The fused kernel rounds each 32×32 tile to BF16 once, computes row and column scales separately, and writes both sets of values and scales straight into the gather layout. The gather format is unchanged; what goes away is duplicate preparation and transpose copies.

| Tokens/rank | BF16 gather | Original MXFP8 pack | Fused MXFP8 pack | vs. original MXFP8 / vs. BF16 |
|---:|---:|---:|---:|---:|
| 512 | 723.28 ms | 938.74 ms | 659.41 ms | +42.36% / +9.7% |
| 4,096 | 719.37 ms | 923.44 ms | 649.46 ms | +42.19% / +10.8% |

The benchmark runs the complete 28-layer Qwen3-1.7B on two B200s, with random initialization and synthetic tokens. All three arms use native MXFP8 arithmetic.

Read the table against the right baseline. **The 42% is the gain over the old path once its packing overhead is fixed; against the BF16 gather baseline, the gain is about 10%.** The second number is the one that matters when deciding whether to adopt MXFP8 gathers.

On correctness, the authors checked 2,352 shard packs and found all four output buffers identical byte for byte. The long shape, run normally, has nondeterministic attention backward; a separate three-step deterministic run produced exactly matching losses. That validates the packing; long-run convergence still needs its own test.

## Advice for system design: find out what is waiting before buying bandwidth or changing software

Same-work throughput change is computed as old step time ÷ new step time − 1. In experiment 1, the short shape spent an extra 9.91 ms and the long shape saved 6.04 ms. These are **whole-step differences** that include every overlap effect, not standalone timings for any one operator.

For a first-order estimate, write the gain as:

> unhidden gather time saved − unhidden preparation time added

Then layer on memory pressure, prefetch depth and slow ranks. Communication already hidden behind GEMM saves no step time even if its bytes are halved. Conversely, a scale or packing step, however short, slows the whole group if the next gather is stuck waiting on it.

I would validate in three steps:

1. **Set up controls.** Fix operator compute precision, shard groups, recomputation, prefetch, input shapes and useful tokens, then measure BF16 gather, low-precision gather and fused low-precision packing. When moving to multi-node, account for intra-node and cross-node AllGather separately, and do not carry two-GPU results over as-is.
2. **Measure the critical path.** For each step, record the timeline and actual overlap of preparation, MAX, AllGather, layout conversion, GEMM and ReduceScatter; count forward and backward gathers, alignment padding, actual link traffic and per-rank tails. Report peak memory, useful tokens/s and p95 step time under full load as separate columns. Test both small microbatches and long sequences.
3. **Validate training independently.** Verify scales, weights, dX, dW, updated weights and checkpoint resume first, then compare long-run loss and task quality. Communication-format results describe that format on that configuration; do not stretch them into performance promises for a particular chip, cluster size or real model.

**Deployment call:** keep BF16 gather as the control and do not turn low-precision gather on as a global default. The better move is to choose the path by "projection layout × tokens per rank × shard scope". The two proposals show these three dimensions are worth measuring; the thresholds have to come from your own workload.
