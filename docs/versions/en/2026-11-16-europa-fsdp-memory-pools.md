---
title: "The hidden bottleneck in trillion-parameter training: Why can FSDP stall with memory still free?"
date: 2026-11-16T04:40:00+08:00
summary: "EUROPA's 1T MoE training exposes the relationship between capacity, cross-stream reuse and communication overlap. Its transferable lesson is a method for finding out why ostensibly free GPU memory is unavailable."
section: weekly
label: "Weekly AI feature"
tags: ["MoE","FSDP","GPU memory management","PyTorch","Training systems"]
demo: false
sources:
  - title: "Domyn: Training a 1T-Parameter MoE on EU public infrastructure, November 12, 2026"
    url: "https://www.domyn.com/blog/training-1t-moe-eu-public-infrastructure-pytorch"
  - title: "TorchTitan PR #5627, merged November 8, 2026"
    url: "https://github.com/pytorch/torchtitan/pull/5627"
  - title: "PyTorch commit exposing the FSDP current-stream unshard API"
    url: "https://github.com/pytorch/pytorch/commit/a63f799279ba419ce1920356e91e0701cb51f40a"
  - title: "PyTorch CUDA semantics: Memory management and stream synchronization"
    url: "https://docs.pytorch.org/docs/2.15/notes/cuda.html"
permalink: /en/2026/11/16/europa-fsdp-memory-pools/v1/
translated_on: "2026-12-03"
source_sha256: 459141592e1ba7bf3cb1f969186ee9345ad249757963a7d6882f25e5b2418a0e
layout: post
lang: en
version_of: /en/2026/11/16/europa-fsdp-memory-pools/
alternate: /2026/11/16/europa-fsdp-memory-pools/v1/
---

## Sufficient capacity does not guarantee the next allocation

A memory budget for large-model training usually starts by adding parameters, gradients, optimizer state and activations. If the total fits in device memory, training looks feasible.

That budget omits a question: **can the next computation safely get the particular block it needs right now?**

Think of memory as a warehouse. Free floor space does not guarantee a production line can immediately claim one large enough area known to be clear of other lines. Waiting, reclaiming and reallocating can themselves stop training.

That distinction matters beyond fragmentation. Insufficient capacity, the wrong block sizes, restrictions on cross-stream reuse and objects that were never released are four different problems.

This week we examine a bottleneck obscured by capacity formulas, using Domyn's EUROPA engineering report. The evidence is the **November 12 public report, upstream code and official documentation**. We did not reproduce the performance results. Sources were checked through November 16 at 04:46 Beijing time under the experimental conditions below.

## 1. What does the case establish?

EUROPA's experimental model has about **951.9B total and 32.8B active parameters**. The figures describe a training configuration and performance tests. They do not establish completed pretraining or released weights. One training replica used 384 GH200s with EP=4 within each node. Dense parameters were sharded across 384 cards and expert parameters across groups of 96. [Original report](https://www.domyn.com/blog/training-1t-moe-eu-public-infrastructure-pytorch)

Two speed comparisons need separate interpretations:

| Experiment | What it shows | Limits |
|---|---|---|
| Cumulative optimizations from 90 to 1,293 tokens/s/GPU | The overall engineering configuration improved substantially. | No single switch delivered roughly 14×. Sequence length also changed from 8K to 64K, and figures are the median of steps 4–10 on rank 0. |
| Three memory lifetime/allocation changes from 996 to 1,210 tokens/s/GPU | Memory management affected training speed in this configuration. | The roughly 21% gain cannot all be attributed to one upstream API. |

In the latter experiment, peak reserved memory dropped from 88.1 to 74.6 GiB, and ranks experiencing allocator retries fell from 384 to zero. In a diagnostic snapshot, side streams reserved 27.3 GiB. Only 6.4 GiB was in use, but the remaining 20.9 GiB was unavailable for direct reuse on the compute stream. The compute stream's cache had about 4.5 GiB free yet lacked a single block for a 4 GiB SonicMoE workspace. Three adjustments addressed it. First, reduced gradients were released earlier: layerwise gradient-norm hooks had extended their lifetime by about 9 GiB. Second, all-gather buffers were prepared on the compute stream, with asynchronous communication handles maintaining completion dependencies. Third, BF16 all-to-all gradient receive buffers were also allocated on the compute stream. [Memory analysis and experiments](https://www.domyn.com/blog/training-1t-moe-eu-public-infrastructure-pytorch)

**Our assessment.** The most informative result identifies which free memory could not serve which consumer. That explanation is a testable, falsifiable causal hypothesis and takes diagnosis beyond reducing batch size whenever OOM occurs.

## 2. Why is FSDP particularly exposed?

FSDP stores parameters in shards, gathers them when a layer needs them and reshards after computation according to policy. It trades memory use against communication.

Gathering all parameters for each layer before starting its computation would expose communication latency. Systems therefore prefetch the next layer's parameters while the current layer computes.

Conceptually:

```text
Compute:    [compute layer i]                [compute layer i+1]
Comm:          [prefetch parameters for i+1]
Memory:     current layer parameters + next gather buffer + activations + workspace
```

This introduces two costs.

**First, lifetime.** Preparing the next layer early means occupying memory early. Deeper prefetch generally increases the data alive at the same time. Throughput and memory optimization interact.

**Second, safe reuse.** Dropping a tensor reference on the CPU does not mean previously submitted GPU work has completed. If another stream immediately reuses the address, it may overwrite data before a pending read finishes. The runtime must track dependencies beyond Python object lifetime.

PyTorch documentation distinguishes `memory_allocated()`, which measures tensor occupancy, from `memory_reserved()`, which measures all memory managed by the caching allocator. Cross-stream uses require correct synchronization and lifetime management. `record_stream()` and explicit waits address different aspects of safety. Removing them merely to lower a memory figure is unsafe. [CUDA memory and stream semantics](https://docs.pytorch.org/docs/2.15/notes/cuda.html)

**More asynchronous execution can reduce waiting and create more temporarily unusable memory at the same time.** The goal is to complete each step safely and faster. The amount of visual overlap on a timeline is only a clue.

## 3. Does putting all-gather on the compute stream reserialize execution?

The API name can be misleading. Two questions matter:

1. Who initiates the operation and allocates and prepares its buffers?
2. How does network transfer proceed asynchronously, and when does something wait for its result?

The public upstream PyTorch API is `set_unshard_in_current_stream`. Its description states the trade-off. Copy-in and casting before gathering parameters run on the current stream and cannot overlap current-stream computation. An asynchronous gather issued early can still overlap subsequent computation. Forward execution needs explicit prefetch or an early asynchronous `unshard` call. Otherwise each layer's gather may land on the critical path. The default is `False`. [Merged upstream code](https://github.com/pytorch/pytorch/blob/a63f799279ba419ce1920356e91e0701cb51f40a/torch/distributed/fsdp/_fully_shard/_fully_shard.py)

The trade-off can be written as a ledger:

```text
Net benefit
≈ less reclamation and synchronization waiting
 + capacity headroom from better reuse
 - preparation moved onto the compute stream
 - communication waits exposed by insufficient prefetch
```

This framework identifies quantities to measure. It is not a fitted performance equation.

If the original run had no allocator retries, reclamation waits may already be near zero. The API change could then add only preparation overhead. A speedup for a 1T job does not justify enabling it by default for all models.

## 4. What is upstream, and what needs adaptation?

TorchTitan [PR #5627](https://github.com/pytorch/torchtitan/pull/5627) merged on November 8. Its small-model experiment reports about 10.6% lower peak reserved memory and about 0.7% lower throughput. **Saving memory does not guarantee an immediate speedup.**

The corresponding PyTorch API landed upstream in commit [`a63f799`](https://github.com/pytorch/pytorch/commit/a63f799279ba419ce1920356e91e0701cb51f40a). Mainline source availability alone cannot establish support in an installed stable release. The findings do not justify assuming every stable version supports it or relying on an older private API name.

Upstream discussion also focuses on the prefetch chain. A sequential decoder, repeated module calls, MTP and multimodal paths can have different execution orders. Early gathers work only when the chain covers the real call path. [Upstream discussion](https://github.com/pytorch/torchtitan/pull/5627)

Check three conditions before migration:

- **Version.** Which interface does the installed code contain, and does its behavior match its documentation?
- **Execution.** Do modules run as expected, including repetition, branches and recomputation?
- **Benefit.** Are cross-stream reuse and retries the current bottleneck, or do operators or network congestion dominate?

Throughput gains in the third category cannot substitute for verifying the first two.

## 5. Modeling training systems takes more than a total memory field

The following is our engineering analysis, separate from the original report's test results.

A simulator that tests only `parameters + gradients + optimizer + activations < HBM` can at most estimate static capacity feasibility. Asynchronous communication adds a time dimension.

### 1. Model buffer lifetimes

For each large buffer, record at least size, allocation time, final consumer and time of safe reuse. This particularly matters for all-gather inputs/outputs, gradient receive areas, dequantization buffers and operator workspaces.

The final consumer is the last device operation that actually accesses the address. A logical release cannot make capacity immediately available while event dependencies remain outstanding.

### 2. Distinguish occupancy and reuse domains

Even buffers with disjoint lifetimes may cost something to reuse. Identify their allocator, stream or dedicated memory pool and the synchronization required to cross domains.

A more informative question than “20 GB remains” is:

> The next workspace needs 4 GiB. What is the largest contiguous block its allocation path can provide now? If none fits, when can reclamation finish?

An early capacity model need not implement a full allocator. Report static feasibility and validated lifetimes as two levels, without presenting the first as proof of the second.

### 3. Search communication and memory policies together

Deeper prefetch, keeping parameters unsharded, quantizing communication and offloading activations can each add a temporary buffer while eliminating another wait. Combining individually optimal choices can produce the worst overall peak.

Use complete strategy combinations as experimental units, then decompose results with ablations. A higher total throughput alone cannot tell which pieces to keep after changing network or sequence length.

## 6. What changes beyond 384 cards?

The report also replicates training replicas. Relative to one replica, two retained 99.3% per-card throughput and four retained 89.4%, with batch size increasing accordingly. This is not strong scaling at fixed global batch. Four replicas yield about **3.58× total throughput**, calculated as `4 × 89.4%`, short of linear fourfold scaling. [Scaling experiments](https://www.domyn.com/blog/training-1t-moe-eu-public-infrastructure-pytorch)

For an actual training plan, ask:

- Does the larger global batch preserve the target convergence behavior? If equal quality requires more tokens, how much of the throughput gain disappears?
- When multi-replica gradient synchronization overlaps existing communication, do straggling ranks lengthen each step?
- If the data distribution or proportion of long documents shifts, do workspace peaks still fit the reservation?
- Does effective training time include checkpoints, failure recovery and shared-cluster disturbances?

A short-window benchmark can validate an optimization direction. Estimating how many months pretraining will take requires long-term effective throughput across ranks and downtime records.

## 7. A diagnostic sequence

When training repeatedly stalls despite apparent free memory, narrow the cause as follows:

1. **Fix experimental conditions.** Hold model, sequence length, data order and parallel configuration constant. Record warm-up rather than selecting only a few fast early steps.
2. **Read memory and timelines together.** Track allocated and reserved memory, retries and communication waits separately. Fewer retries with unchanged step time indicate that another bottleneck remains.
3. **Find the largest request.** Record the single block size needed at allocation time alongside total free space.
4. **Inspect release dependencies.** Find the final communication operation or hook using a buffer and verify when release becomes safe. Removing synchronization is not a sound optimization.
5. **Test changes separately and together.** Shorten object lifetimes, change allocation streams and vary prefetch depth individually, then test combinations. Record regressions as well as gains.
6. **Verify correctness and long-run stability.** Check loss, gradients and behavior across random seeds. Report short-term numerical agreement separately from complete training quality.

This case offers a diagnostic procedure rather than a universal speed switch.

**GPU memory has timing and ownership as well as capacity.** Once FSDP, communication quantization, offload and operator workspaces interact, who allocates, who last consumes and when memory becomes reusable matter as much to training system design as communication bandwidth.
