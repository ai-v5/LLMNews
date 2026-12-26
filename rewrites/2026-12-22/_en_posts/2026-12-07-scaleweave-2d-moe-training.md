---
title: "ScaleWeave: Splitting MoE Token and Weight Paths Cut 48-Device Step Time 20.9%"
date: 2026-12-07T04:40:00+08:00
summary: "In a 48-device control on the same workload, switching the logical mesh from 1×48 to 24×2 cut step time by 20.9%. Here is how the two communication paths trade off, and what that means for scale-up domain design."
last_modified_at: "2026-12-22"
section: weekly
label: "Training systems"
tags: [MoE, ScaleWeave, Training]
demo: false
sources:
  - title: "ScaleWeave v1, December 3, 2026"
    url: "https://arxiv.org/html/2612.04762v1"
  - title: "SMART-Sharding v1"
    url: "https://arxiv.org/html/2612.02689v1"
permalink: /en/2026/12/07/scaleweave-2d-moe-training/
translated_on: "2026-12-22"
source_sha256: "65b933cf63fc5ff2c0f966a72ee3f6c3cb1ec815dee890eaf949fce3a0d03922"
---

## One mesh change, 20.9% shorter step time

On the same 48 devices and workload, switching the logical mesh from 1×48 to 24×2 cut training step time by **20.9%**, or about 1.26× steps/s. That is the single most telling control in ScaleWeave. It backs a straightforward systems idea: MoE does not have to cram every token into one giant collective group. Tokens can travel across one group to reach experts while another group assembles expert weight shards, keeping the two traffic streams separate.

The 24×2 win belongs to this 48-device, batch-64 workload; change the batch and you need to search the mesh again. Shrinking the EP domain still leaves scale-up domain size as a separate question.

The numbers come from author runs in [ScaleWeave v1 (December 3)](https://arxiv.org/abs/2612.04762v1): up to 64 CloudMatrix Ascend NPUs, models around 7B–32B, running Megatron, MindSpeed-LLM, and CANN 8.3.RC1. No public implementation has turned up yet. Below, I break down the mechanism, where each number applies, and how to turn the idea into a testable option on your own cluster.

## Two communication paths: one moves tokens, one assembles weights

In standard expert parallelism (EP), experts live on different devices. The router picks a target, All-to-All ships tokens out, and outputs travel back after compute. When a few experts run hot, the busiest device holds up the whole group. Sharding expert weights across more devices trades one problem for another: the shards may have to be assembled right before compute.

ScaleWeave's baseline dataflow, IAS (keeping intermediate activations local), arranges devices as a logical rectangle. In a 2×3 mesh, three devices across form a row and two stacked form a column:

![Logical 2 by 3 mesh, red vertical arrows move token activations and blue horizontal arrows gather weights]({{ '/assets/en/scaleweave-ias-flow.svg' | relative_url }})

Each expert belongs to a row, with its weights sharded across that row. Once routes are decided, tokens move down their column to the target expert row. The receiving device gathers the weights across its row, runs the expert, and sends outputs back along the column. Take a token on [0,1] routed to expert B: it goes to [1,1], which computes using weights assembled across row 2, avoiding sending that token to every device in row 2. The diagram shows [the IAS path from §IV](https://arxiv.org/html/2612.04762v1#S4) and covers that single dataflow; other variants change the order, and the full backward graph is laid out separately.

That trades some weight traffic and temporary memory for a differently sized activation group. Next-layer weights can be prefetched whenever they do not depend on the current tokens arriving, though prefetch still competes for bandwidth once both paths share physical links. Whenever attention and MoE use different layouts, you pay an extra activation reshuffle in between. Rows and columns in the diagram are logical groups only; whether the hardware has multi-plane or multi-rail wiring, and whether both directions get dedicated bandwidth, depends on the actual topology.

## Why no single mesh wins every workload

Beyond IAS, which keeps expert intermediate activations on the device that computed them, the paper outlines two other directions: NAS changes activation redistribution and how partial experts gather, then merges intermediate results with a reduction; ES pins expert parameters in place and moves activations instead.

Which one pays off depends on whether activations or weights dominate the cost. Small batches keep activations light, so saving weight traffic matters most. As batch size grows, hidden dimensions widen, or routing skew sharpens, moving activations and waiting on stragglers get expensive quickly. ScaleWeave screens mesh shapes and dataflows by communication volume and layout conversion cost, then hands the candidates to a global planner to pick per layer rather than locking every layer to one fixed EP size.

| Setup | Measured result | Engineering takeaway and scope |
| --- | --- | --- |
| 48 devices, batch 64: 24×2 vs. 1×48 | 20.9% lower step time (~1.26× steps/s) | Mesh shape is worth searching; result holds at batch 64, re-sweep for other batches |
| Sparse weak scaling vs. 1D EP/TP | Up to 1.53× throughput | Holds when device count and model dimensions scale together; re-test when scaling devices on a fixed model |
| Sparse strong scaling vs. 1D EP | Up to 40.6% lower step time | Measured on a fixed job that fits on the 4-device starting point; test separately when a larger model requires a big mesh from the start |
| Hidden width 4,096 with extra rebalancing | 10.6% lower step time; can slow down at narrower widths | Once routing skew gets heavy enough, an extra token hop can pay off; single ablation, so re-measure jointly when stacking other changes |

Full [setup details, Figures 12–16, and ablations are in §V](https://arxiv.org/html/2612.04762v1#S5). The authors also break down exposed communication share on a 64-device Qwen3 run: 16.7% for the 2D layout, 24.8% for 1D EP, and 52.5% for 1D TP. Each share uses that run's own step time as the denominator, so track absolute latency and bytes separately.

## What this means for large scale-up domains

[SMART-Sharding](https://arxiv.org/html/2612.02689v1) and ScaleWeave point to the same design rule: how many devices store parameters, how many a token All-to-All actually crosses, and how many synchronize weights or states can all be chosen independently. ScaleWeave shows a net win from splitting those axes on a 64-device system; multi-trillion-parameter models or production runs with thousands of experts still need fresh benchmarks at that scale.

To test this in practice, I would run 1D EP, narrow column groups with row-wise gathers, and layout variants of both against the same model, token routes, and memory budget. Time the **critical path**: column dispatch/combine, any uncovered tail of row weight gathers, cross-layer layout reshuffles, and compute on the busiest device, then calibrate against wall-clock step time. Track three extra signals: peak memory from extra retained parameters and prefetch, actual bytes per rank, and slow ranks plus interference between concurrent collectives. Finally, keep the logical mesh fixed and change only physical placement to separate algorithmic cost from inter-board links. Do not fixate on how small EP got—the real gate is whether you handed the saved token time straight back to the other communication path.
