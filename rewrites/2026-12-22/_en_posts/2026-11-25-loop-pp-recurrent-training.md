---
layout: post
permalink: /en/2026/11/25/loop-pp-recurrent-training/
title: "Loop-PP: If weights are stored once, why must the pipeline return to its first stage?"
date: 2026-11-25T05:30:00+08:00
summary: "Tencent Youtu's Loop-PP schedules recurrent weights separately from compute visits. Controlled runs cut peak memory by up to 32.8%, yet a fixed 30B setup runs slower than Unrolled at PP8: cross-stage dependencies are the bottleneck, and a faster link alone will not clear them."
last_modified_at: "2026-12-22"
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
translated_on: "2026-12-22"
source_sha256: "4190a484b9e375a049f6e1890a48b179275d51b35050484c7b362206b38627e0"
---

Parameter sharing eliminates a second set of weights, yet the compute still runs twice and the second pass still has to wait for the first to finish. In Tencent Youtu's 30B-A3B Loop-PP experiment, only 48 physical layers exist, while a single forward pass effectively invokes 96. Once the shared region spans multiple GPUs, the second pass has to pull activations back from the tail of the first. Whether saved memory turns into higher throughput comes down to how long that dependency sits exposed on the critical path.

[Loop-PP v1](https://arxiv.org/html/2611.30581v1) appeared in arXiv's November 24 cs.DC new-paper announcement. This post breaks down its Megatron experiments and transferable scheduling ideas; public disclosures so far do not say whether GLM-5.4 uses the same training implementation.

## 1. Why can't each card run twice before handing off to the next?

Suppose the shared region is split evenly across physical stages A, B, and C, each holding a different group of layers. For the same microbatch, the right execution order is:

```text
Forward:  A₁ → B₁ → C₁ → A₂ → B₂ → C₂
Backward: C₂ → B₂ → A₂ → C₁ → B₁ → A₁
               ↑
          junction between passes
```

Subscripts denote the visit index, and identical letters share one set of weights. First-pass C feeds its output into second-pass A; in backward, second-pass A sends the gradient for that input back to first-pass C. Taking the shortcut A₁→A₂→B₁→B₂→C₁→C₂ changes operator composition, which typically trains a different model. Treating A₂ as a brand-new set of layers in a standard pipeline preserves the forward order, yet throws away parameter sharing.

The "loop" refers to revisiting physical stages. Once each visit becomes its own node, a single microbatch's compute graph is still a DAG. The goal is straightforward: keep both visits in the graph while storing one set of parameters. Gradients produced by both visits accumulate into the same gradient accumulator for those shared weights, and the update waits until every contribution for the step is in. "One set" is scoped to a single parallel shard—with data parallelism or tensor parallelism enabled, replication and reductions still follow the existing parallel dimensions, so multiple copies still exist across the whole job.

That also explains why training memory does not shrink proportionally with the pass count. Weights, per-parameter gradient buffers, and optimizer state can be budgeted by unique parameters, whereas both backward passes still need their own forward intermediates unless recomputed. Actual peak memory also depends on how many microbatches are in flight, when activations are released, and how communication overlaps with temporary MoE buffers.

## 2. How does it fit repeated visits back into 1F1B?

Standard 1F1B alternates forward and backward passes after warmup. Loop-PP keeps that rhythm as a scheduling preference while letting the dependency graph enforce correctness:

1. **Build the semantic graph.** Separate microbatch, region, pass, and forward/backward direction into distinct dimensions, marking dependencies for activations, feedback tensors, backward gradients, and local resources. If the model reinjects the original input on every pass, model that as its own dependency as well.
2. **Schedule compute.** Pick ready actions in interleaved 1F1B's preferred order. While A waits for the current microbatch to return from C, it works through ready tasks from other microbatches; the waiting microbatch holds until its activation arrives.
3. **Schedule communication.** The compiler assigns matching transfer order at both ends and separates posting a transfer (POST) from waiting for completion (WAIT). Transfers go out as soon as tensors and resources are ready, waiting only when the consumer actually needs the data or in-flight ops block further progress. Bidirectional transfers can be paired, while the match group itself avoids acting as a global barrier. The compiler also prunes fields by remote consumer and caches compiled results for identical configurations. [Paper §3 and appendix B](https://arxiv.org/html/2611.30581v1#S3)

When modeling communication, I split added bytes from added wait. Look at a single C→A feedback edge: if activations crossing the edge are S bytes per microbatch and backward gradients match in size, the two-pass boundary puts an extra **2S bytes** per microbatch onto that edge (S each way), or 2(R−1)S for R passes of constant size. That covers only the inter-pass feedback edge; per-visit traffic on A→B and B→C, extra injected tensors, sharding, and multi-hop forwarding all add on top. To put a number on it: at 4,096 tokens per microbatch, hidden width 4,096, BF16, and no sharding across the edge, S = 32 MiB. One feedback edge carries 64 MiB both ways, or 4 GiB per step at 64 microbatches. Whether it actually stalls compute depends on the window between each transfer's earliest possible send and latest permissible arrival; step-averaged bandwidth smears that out.

## 3. Three numbers from different comparisons

| Comparison | Result | Engineering takeaway |
| --- | --- | --- |
| Same model and PP config, 8B/30B/60B MoE | Lower peak memory than Unrolled and Tied at every plotted point, by up to 32.8%; at 60B PP2, the baselines hit OOM while Loop-PP finished | Sharing parameters and rescheduling cuts peak memory enough to make previously OOM configs runnable |
| Fixed config, 30B vs. Unrolled | PP2 was 12.4% faster; PP8 was slower | Saving memory and gaining speed are separate outcomes; changing the split can invert the win |
| Separately tuned, 32 GPUs, global batch 512, 30B | 151.5k→170.7k tokens/s (+12.7%); peak memory 112.7→117.7 GiB | At the same GPU count, the faster config burned 5 GiB more peak memory; the 32.8% and 12.7% figures come from separate runs and should be read apart |

Numbers come from [paper §4, figure 3 and table 1](https://arxiv.org/html/2611.30581v1#S4). Each of the three baselines plays a distinct role: `Unrolled` expands equivalent execution depth into independent weights to match compute, with different parameter semantics from a recurrent model; `Tied` keeps parameter sharing by summing replica gradients after forward and backward, updating one copy, and broadcasting parameters, so replica memory and sync overhead stay on the bill; `Lockstep` schedules the same semantic graph conservatively. On numerics, the paper ran five steps of two-pass 8B at PP2 and PP1 and verified bitwise-identical language-model and auxiliary losses; a separate three-pass, 1,000-step run showed small nonzero loss differences. If you want to turn tokens/s into time to target quality, or need bitwise agreement on larger configs, run longer alignment checks first.

## 4. Where does PP8 lose time? Check whether the producer is still computing or the bytes are still in flight

The authors profiled a fixed 30B setup on 16 GPUs. At PP8, each stage holds thinner layer chunks, leaving less independent work to cover cross-stage dependency gaps. Switching from VPP2 to VPP1 grew each Loop-PP chunk from 3 unique layers to 6, lifting throughput from 64.7k to 71.3k tokens/s (about +10.2%) and closing part of the gap to Unrolled. Across the measured PP8 receive wait, **99.98%** came from dependencies. [Paper §4.3, figure 4](https://arxiv.org/html/2611.30581v1#S4.SS3) That sets a clear priority order: on this 16-GPU PP8 setup, hold off on chasing link bandwidth and look at dependencies and chunk granularity first. On a different network topology, re-measure the wait breakdown.

When designing a parallel plan for this class of models, I recommend recording four timestamps on every feedback edge: **producer completion, transfer posting, data arrival, and earliest possible consumer start**.

- A wide gap between the first two points to communication queues, resources, or matching order.
- Data posted but slow to arrive points to links, contention, or P2P launch overhead.
- An idle consumer while the producer is still running means adjusting PP/VPP granularity, microbatch interleaving, or shared-region placement first.

Put ordinary PP activations, cross-pass feedback, EP all-to-all, and parameter prefetch on one timeline so you can tell genuinely new overlap from time borrowed off another communication path.

For configuration selection, start from the lowest PP degree that fits the model. With GPU count, global batch, and numeric settings fixed, sweep PP/VPP, microbatch count, and recomputation together. Track more than steady-state tokens/s: log peak memory and its breakdown on the hottest GPU, inter-stage wait, and step completion time. If the model architecture lets the shared region stay on a single stage, add that as a control to avoid cross-stage feedback, then recheck stage balance and memory capacity. When budgeting compute for [GLM-5.4's 78 physical layer positions and 106 executions]({{ '/en/2026/11/24/glm54-loop-kv-decode-budget/' | relative_url }}), count executions, FLOPs, activations, and communication from the actual visit graph; unique parameter count only governs the budget for parameters, gradient buffers, and optimizer state. Loop-PP proves cross-stage recurrent scheduling works; Zhipu has not disclosed GLM-5.4's training layout, and the paper has not validated gains at flagship scale.
