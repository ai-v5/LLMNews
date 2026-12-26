---
title: "ScaleWeave: When MoE Tokens and Expert Weights Take Different Paths"
date: 2026-12-07T04:40:00+08:00
summary: "A 48-device control cut step time 20.9% by changing a logical mesh. We unpack the two communication paths and what they mean for large scale-up domains."
section: weekly
label: "Training systems"
tags: [MoE, ScaleWeave, Training]
demo: false
sources:
  - title: "ScaleWeave v1, December 3, 2026"
    url: "https://arxiv.org/html/2612.04762v1"
  - title: "SMART-Sharding v1"
    url: "https://arxiv.org/html/2612.02689v1"
permalink: /en/2026/12/07/scaleweave-2d-moe-training/v1/
translated_on: "2026-12-07"
source_sha256: fe9358d05d81aee56de647270cd3c2f5cf1a320798331e7e25816e9cf49e44ad
layout: post
lang: en
version_of: /en/2026/12/07/scaleweave-2d-moe-training/
alternate: /2026/12/07/scaleweave-2d-moe-training/v1/
---

## The result that matters

On the same 48 devices and workload, changing the logical mesh from 1×48 to 24×2 reduced step time by **20.9%**. This is the most useful control in ScaleWeave. MoE token traffic need not share one large collective group: one group can route tokens while another assembles the expert weight shards. This does **not** make 24×2 universally optimal, or imply that a smaller EP group allows a smaller scale-up domain.

This analysis uses [ScaleWeave v1, submitted December 3](https://arxiv.org/abs/2612.04762v1). The authors tested up to 64 CloudMatrix Ascend NPUs with model configurations of roughly 7B–32B, using Megatron, MindSpeed-LLM and CANN 8.3.RC1. These are author measurements, not a replication here; a public implementation was not verified. The focus is the mechanism, the comparisons, and how to turn it into a testable option.

## Two communication paths: move tokens and assemble weights

In ordinary expert parallelism (EP), different devices hold different experts. The router picks destinations for tokens, All-to-All dispatches them, and expert outputs travel back. If some experts are especially popular, the busiest device delays the group. Sharding expert weights across more devices introduces a different cost: the shards may have to be assembled just before computation.

ScaleWeave's basic IAS dataflow keeps intermediate activations local and arranges devices as a logical rectangle. In a 2×3 example, a row contains three devices and a column contains two:

![Logical 2 by 3 mesh, red vertical arrows move token activations and blue horizontal arrows gather weights]({{ '/assets/en/scaleweave-ias-flow.svg' | relative_url }})

Each expert belongs to a row and its weights are sharded across that row. Once routes are known, tokens move within their column to the expert's row. The receiving device assembles the required weights within its row, computes, and returns the output within the column. For instance, a token on [0,1] routed to B goes to [1,1]; it does not have to be sent to every device on the second row. This is the [IAS path in §IV](https://arxiv.org/html/2612.04762v1#S4), not the order for all dataflows or a full model backward diagram.

The trade is some **weight communication and temporary memory** for differently sized activation groups. Next-layer weight gathers can begin before the current activation dependency clears. They are not free when they compete for the same physical links. Different layouts between attention and MoE add a separate activation reshuffle. Logical rows and columns do not imply physical multi-plane or multi-rail wiring, or guarantee dedicated bandwidth in either direction.

## Why the best mesh depends on the workload

IAS keeps expert intermediate activations where they are computed. The paper describes two alternatives: NAS reshuffles activations, assembles partial experts differently, then reduces the intermediate activations; ES leaves expert parameters in place and moves activations instead. With a small batch, moving fewer weights may matter more because activations are small. Larger batches, wider hidden states or skewed routes can make activation transfers and stragglers more expensive. The paper screens mesh shapes and dataflows using communication and layout conversion costs before passing candidates to a global planner; it does not prescribe one EP size for every layer.

| Authors’ experiment | What it supports | What it does not establish |
| --- | --- | --- |
| 48 devices, batch 64: 24×2 has 20.9% lower step time than 1×48 | About 1.26× steps/s on that fixed workload; mesh search is worth doing | 24×2 wins at every batch size |
| Sparse weak scaling: up to 1.53× throughput against the 1D EP/TP baseline family | A gain in this sweep, where device counts and model dimensions change | The same gain for an unchanged model at arbitrary scale |
| Sparse strong scaling: up to 40.6% lower step time than 1D EP | A fixed workload that fit on the four-device starting point | The same benefit when a larger model only fits on a large mesh |
| Hidden width 4,096: rebalancing cuts step time by 10.6%, but can hurt at smaller widths | An extra transfer can pay for itself when routing skew is expensive enough | That this percentage can be added to other ablations |

[See §V for setup, Figures 12–16, and ablations](https://arxiv.org/html/2612.04762v1#S5). The authors also report an exposed communication share of 16.7% for the 2D approach, versus 24.8% for 1D EP and 52.5% for 1D TP, in a 64-device Qwen3 breakdown. Each uses its own step time as the denominator; these shares are not absolute latency or byte reductions.

## What this means for large scale-up domains

[SMART-Sharding](https://arxiv.org/html/2612.02689v1) and ScaleWeave both suggest that the number of devices storing parameters, the group involved in each token all-to-all, and the group synchronizing weights or states need not be the same. ScaleWeave contributes measured gains from separating these axes on its 64-device system. It is not evidence for a production multi-trillion-parameter run or thousands of experts.

I would compare 1D EP with narrower column groups and row-wise gathers, and try alternative layouts, using the same model, token routes and available memory. Time the **critical path**: column dispatch/combine, the uncovered tail of row weight gathers, layout conversion, and computation on the busiest device. Calibrate against real step time. Track parameter and prefetch memory peaks, actual bytes per rank, slow ranks and interference between concurrent collectives. Move the same logical mesh to a different physical placement as a control. The goal is not simply to shrink EP; it is to make sure another communication path does not take back the time saved.
