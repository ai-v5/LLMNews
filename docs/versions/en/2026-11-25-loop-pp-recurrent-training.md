---
layout: post
permalink: /en/2026/11/25/loop-pp-recurrent-training/v1/
title: "Loop-PP: if weights are stored once, why must the pipeline return to its first stage?"
date: 2026-11-25T05:30:00+08:00
summary: "Tencent Youtu's Loop-PP schedules visits to recurrent weights separately from their storage. Controlled runs cut peak memory by up to 32.8%, yet PP8 could slow down. A faster link alone cannot resolve the dependency."
section: explainer
label: "Training systems and pipeline parallelism"
tags: [Loop Transformer, Loop-PP, Megatron, pipeline parallelism, MoE]
demo: false
sources:
  - title: "Tencent Youtu: A Pipeline-Parallel System for Depth-Recurrent Models, arXiv v1"
    url: "https://arxiv.org/html/2611.30581v1"
  - title: "arXiv: November 24 cs.DC announcement"
    url: "https://arxiv.org/list/cs.DC/recent"
  - title: "Z.ai: GLM-5.4 technical notes"
    url: "https://z.ai/blog/glm-5.4"
translated_on: "2026-12-03"
source_sha256: 9b4a02109a425fcceed7c31cbfa0572c4bc3dafd586169f44a0400ca5fb87465
lang: en
version_of: /en/2026/11/25/loop-pp-recurrent-training/
alternate: /2026/11/25/loop-pp-recurrent-training/v1/
---

**Sharing parameters saves a second set of weights. The second computation still has to run, and it still has to wait for its inputs.** Tencent Youtu's 30B-A3B Loop-PP experiment has 48 physical layers but effectively calls 96 layers in one forward pass. When the shared region spans devices, the second pass must receive activations from the last stage of the first. Whether memory savings translate into throughput depends on how long that dependency sits on the critical path.

[Loop-PP v1](https://arxiv.org/html/2611.30581v1) appeared in arXiv's November 24 new-paper announcement. Our source review closed at **05:30 Beijing time on November 25**. This article examines the preprint's Megatron experiments and transferable principles. Public evidence does not establish that GLM-5.4 uses the same training implementation.

## 1. Why can't each card run twice before handing off to the next?

Suppose the shared region is split evenly across physical stages A, B and C, each containing different layers. For **one microbatch**, the correct order is:

```text
Forward:  A₁ → B₁ → C₁ → A₂ → B₂ → C₂
Backward: C₂ → B₂ → A₂ → C₁ → B₁ → A₁
               ↑
          junction between passes
```

Subscripts identify the visit. The same letter uses the same weights on both visits. The output of first-pass C feeds second-pass A. During backpropagation, second-pass A returns the gradient for that input to first-pass C. A₁→A₂→B₁→B₂→C₁→C₂ changes operator composition and generally trains a different model. Treating A₂ as a separate set of layers in an ordinary pipeline preserves forward order but loses sharing.

The loop is a revisit to a physical stage. Each microbatch's computation graph remains a directed acyclic graph once visits are represented as separate nodes. Preserve both visits in the graph while storing a single set of parameters. Both contributions to the shared weight's gradient should accumulate before the step updates it. With data parallelism or tensor sharding, replication and reductions still follow their respective dimensions. Multiple copies may exist across the job.

This explains why training memory cannot fall in direct proportion to the number of passes. Weights, gradient buffers for a given parameter and optimizer state can be budgeted by unique parameters. Unless recomputed, each pass also needs its own forward intermediates for backward. Peak usage depends on microbatches in flight, activation release times and overlap with communication and temporary MoE buffers.

## 2. How can repeated visits fit into 1F1B?

After warmup, standard 1F1B alternates forward and backward work. Loop-PP uses that rhythm as a template and checks dependencies independently to establish correctness.

1. **Build the semantic graph.** Represent microbatch, region, pass and forward/backward direction separately. Mark dependencies for activations, feedback tensors, backward gradients and local resources. Reinjecting the original input on each pass adds another dependency.
2. **Schedule compute.** Use interleaved 1F1B's preferred order to select ready actions. While A waits for C to return this microbatch, it can execute ready work for another. It must wait for the current microbatch's activation.
3. **Schedule communication.** The compiler establishes matching order at both ends and separates posting transfers (POST) from waiting for completion (WAIT). Post as soon as tensors and resources are ready. Wait when consumers need the data or in-flight transfers impede progress. Bidirectional transfers can be paired without making their match group a global barrier. The compiler also prunes fields by remote consumer and caches compilations for matching configurations. [Paper §3 and appendix B](https://arxiv.org/html/2611.30581v1#S3)

For communication modeling, separate added bytes from added wait. Consider one C→A feedback edge with S bytes of activation per microbatch and the same gradient size. **The two-pass boundary adds 2S bytes per microbatch on that edge**, S in each direction. For R passes at constant size, it adds 2(R−1)S. Pipeline totals also include A→B and B→C traffic per visit, injected tensors, sharding and multi-hop forwarding. For illustration only, assume 4,096 tokens per microbatch, hidden width 4,096, BF16 and no sharding across the edge. S is 32 MiB. One feedback edge carries 64 MiB both ways, or 4 GiB per step at 64 microbatches. Whether it blocks compute depends on the earliest possible send and latest permissible arrival for each transfer. Average bandwidth over a step does not resolve this.

## 3. Three numbers from different comparisons

| Comparison | Result | What follows |
| --- | --- | --- |
| Same model and PP configuration, 8B/30B/60B MoE | Lower peak memory at every plotted point than Unrolled and Tied, by up to 32.8%. At 60B PP2 the controls ran out of memory and Loop-PP finished | Sharing and rescheduling lower peaks, making some configurations feasible |
| Fixed configuration, 30B compared with Unrolled | PP2 was 12.4% faster, PP8 slower | Memory savings do not guarantee faster execution at every partition |
| Separately tuned, 32 GPUs, global batch 512, 30B | 151.5k→170.7k tokens/s, +12.7%. Peak memory at those points was 112.7→117.7 GiB | The faster same-GPU-count configuration used more peak memory. The 32.8% and 12.7% gains belong to separate runs |

[Paper §4, figure 3 and table 1](https://arxiv.org/html/2611.30581v1#S4). Unrolled expands equivalent execution depth into independent weights, providing a compute control with different parameter semantics. Tied preserves sharing by summing replica gradients after forward and backward, updating one copy and broadcasting parameters. It still pays for replica storage and synchronization. Lockstep schedules the same semantic graph conservatively. For two-pass 8B with PP2 and PP1, the paper verified bitwise-identical language-model and auxiliary losses for just five steps. Another three-pass run spanning 1,000 steps reported small nonzero loss differences. These tests establish neither bitwise identity for all configurations nor time to target quality from tokens/s alone.

## 4. Where does PP8 lose time? Distinguish pending production from a transfer in flight

The authors profiled a fixed 30B configuration on 16 GPUs. At PP8 the layer chunks are thinner, leaving less independent work to fill cross-stage dependency gaps. Switching from VPP2 to VPP1 increased each Loop-PP chunk from 3 unique layers to 6. Throughput climbed from 64.7k to 71.3k tokens/s, about +10.2%, narrowing the gap to Unrolled. The paper attributed **99.98%** of measured PP8 receive wait to dependencies. This decomposition informs priorities for that profile. It does not establish a property of every network. [Paper §4.3, figure 4](https://arxiv.org/html/2611.30581v1#S4.SS3)

For each feedback edge, record four timestamps: **producer completion, transfer posting, data arrival and the earliest time the consumer could otherwise start**. A long delay before posting calls for checking communication queues, resources and matching order. A long in-flight time suggests examining links, contention and P2P launch overhead. If a consumer is idle while its producer computes, first adjust PP/VPP granularity, interleaving across microbatches or placement of the shared region. Mark ordinary pipeline activations, cross-pass feedback, EP all-to-all and parameter prefetch on the same timeline to see whether new overlap comes at another communication path's expense.

**Selecting a configuration.** Start with the lowest PP degree that fits the model. At fixed GPU count, global batch and numerical settings, sweep PP/VPP, microbatch count and recomputation. Alongside steady-state tokens/s, record the peak and its components on the most occupied GPU, inter-stage waits and step completion time. If the architecture permits, keep the shared region on one stage as a control that avoids cross-stage feedback, then recheck stage balance and capacity. For [GLM-5.4's 78 physical layer positions and 106 executions]({{ '/en/2026/11/24/glm54-loop-kv-decode-budget/' | relative_url }}), budget execution counts, FLOPs, activations and communication from the actual visit graph. Unique parameter count cannot substitute for it. Loop-PP demonstrates scheduling feasibility. It does not disclose Zhipu's training layout or validate gains at flagship scale.
