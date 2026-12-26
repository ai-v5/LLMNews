---
title: "The hidden bottleneck in trillion-parameter training: Why FSDP stalls with memory still free"
date: 2026-11-16T04:40:00+08:00
summary: "Breaking down EUROPA's 1T MoE training report: how memory capacity, cross-stream reuse, and communication overlap pull against each other—and how to find out why free GPU memory goes unusable."
last_modified_at: "2026-12-22"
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
permalink: /en/2026/11/16/europa-fsdp-memory-pools/
translated_on: "2026-12-22"
source_sha256: "6785e5a3f0c3cefb91cc0ad2bbd3a8c796434af3a78d31303ac80b860fc36b5e"
---

## Enough capacity will not save the next allocation

Memory planning for large-model training usually starts with a bill: parameters, gradients, optimizer state, and activations. If the sum fits inside HBM, the job looks runnable.

That bill skips the question that actually bites: **can the next op safely get the contiguous block it needs right now?**

Picture GPU memory as a warehouse. Open floor space does not guarantee a line can grab one bay large enough and confirmed clear of every other line. Waiting, reclaiming, and reallocating can stall training all by themselves.

When debugging, separate four distinct failure modes first: insufficient total capacity, mismatched block sizes, blocked cross-stream reuse, and objects that were never freed. Lumping them together leads people to shrink batch size blindly.

This week we walk through Domyn's EUROPA engineering report from November 12, paired with upstream code and official PyTorch docs, to expose the bottlenecks that capacity formulas hide.

## 1. What numbers did EUROPA actually get?

EUROPA's experimental model has roughly 951.9B total parameters and 32.8B active parameters, with public figures recorded from training configuration and performance test runs. A single replica runs on 384 GH200 GPUs with intra-node EP=4; dense parameters shard across all 384 GPUs, while expert parameters shard across groups of 96. [Original report](https://www.domyn.com/blog/training-1t-moe-eu-public-infrastructure-pytorch)

Two speedups in the report need to be read separately:

| Experiment and numbers | What it captures | Measurement conditions |
|---|---|---|
| Cumulative optimizations: 90 → 1,293 tokens/s/GPU | Large gain from the full engineering stack (about 14×) | Sequence length moved from 8K to 64K at the same time; median of steps 4–10 on rank 0 |
| Three memory changes: 996 → 1,210 tokens/s/GPU | Memory management directly slowed this config (about 21% gain) | Combined effect of three lifetime and allocation adjustments |

The second comparison hits hard: peak reserved memory dropped from 88.1 GiB to 74.6 GiB, and ranks hitting allocator retries fell from 384 to zero. Every rank in that 384-GPU replica had been hitting allocator retries, losing throughput directly to reclamation waits.

A diagnostic snapshot nailed the cause: side streams held 27.3 GiB reserved with only 6.4 GiB actually in use, leaving 20.9 GiB unreachable for direct reuse on the compute stream. Meanwhile, the compute stream's own cache had roughly 4.5 GiB free yet lacked a single 4 GiB contiguous block for the SonicMoE workspace.

Three changes fixed the mismatch directly:

1. Shorten reduced-gradient lifetimes—layerwise gradient-norm hooks had kept gradients alive longer than needed, holding about 9 GiB.
2. Prepare all-gather buffers on the compute stream, using async communication handles to track completion dependencies.
3. Allocate BF16 all-to-all gradient receive buffers on the compute stream too. [Memory analysis and experiments](https://www.domyn.com/blog/training-1t-moe-eu-public-infrastructure-pytorch)

What matters most in this report is that it pins down which free memory pool could not serve which consumer, well ahead of any headline gigabytes-saved number. That gives you a testable, falsifiable causal hypothesis—far better than cutting batch size every time an OOM appears.

## 2. Why does FSDP hit this wall so often?

FSDP stores parameters sharded, gathers them when a layer runs, and reshards afterward per policy. At its core, it trades communication for memory.

Gathering a layer and then computing it puts communication latency straight on the clock. Systems therefore prefetch the next layer's parameters to overlap communication with the current layer's compute.

```text
Compute:     [layer i compute]           [layer i+1 compute]
Comm:           [prefetch i+1 params]
Memory:      current layer params + next gather buffer + activations + workspace
```

That buys overlap at two concrete costs.

**Longer lifetimes.** Preparing the next layer early means reserving memory early; deeper prefetch keeps more data live at once. Throughput tuning and memory footprint are coupled from the start.

**Harder safe reuse.** Dropping a tensor reference on the CPU only stops Python from tracking it; async GPU work submitted earlier may still be running. If another stream grabs that address immediately, it overwrites data still being read. The runtime has to track device-side dependencies—Python object lifetimes cannot tell you when memory is clear.

Official PyTorch docs separate `memory_allocated()` (actual tensor occupancy) from `memory_reserved()` (total memory held by the caching allocator), and require proper synchronization and lifetime tracking across streams. `record_stream()` and explicit waits protect different safety boundaries; stripping synchronization to lower memory numbers is asking for corruption. [CUDA memory and stream semantics](https://docs.pytorch.org/docs/2.15/notes/cuda.html)

There is a counterintuitive catch here: pushing execution more asynchronous can cut waiting while trapping more memory in a temporarily un-reusable state. The goal is finishing each step quickly and safely. Colored overlap bars packed tight on a timeline are just a clue.

## 3. Does moving all-gather onto the compute stream serialize execution again?

The API name makes it easy to jump to the wrong conclusion. Split the question in two:

1. Who launches the op, allocates memory, and prepares buffers;
2. How the network transfer executes asynchronously and when the consumer waits on it.

Upstream PyTorch mainline exposes `set_unshard_in_current_stream`, defaulting to `False`. Its trade-off is plain: copy-in and casting before the gather run on the current stream and serialize against current-stream compute, while an async gather issued early still overlaps later compute. Forward execution needs explicit prefetch or an early async `unshard` call; otherwise each layer's gather lands straight on the critical path. [Merged upstream code](https://github.com/pytorch/pytorch/blob/a63f799279ba419ce1920356e91e0701cb51f40a/torch/distributed/fsdp/_fully_shard/_fully_shard.py)

Skip the debate over serial versus parallel and read the ledger:

```text
Net benefit
≈ reduced reclamation and sync waits
 + capacity headroom from better reuse
 - preparation moved onto the compute stream
 - communication waits exposed by insufficient prefetch
```

That ledger lists every term you need to measure before changing a flag. If a job has zero allocator retries, reclamation wait is already near zero, so flipping the switch likely leaves pure preparation overhead. I would toggle it per workload rather than flipping it on globally because one 1T job sped up.

## 4. What is upstream now, and what should you verify before migrating?

TorchTitan [PR #5627](https://github.com/pytorch/torchtitan/pull/5627) merged on November 8. In its small-model test, peak reserved memory fell about 10.6% while throughput dipped about 0.7%—saving memory can still trim speed slightly, matching the ledger above.

The PyTorch API landed on mainline in commit [`a63f799`](https://github.com/pytorch/pytorch/commit/a63f799279ba419ce1920356e91e0701cb51f40a). Before migrating, check whether your installed stable build actually includes it; assume mainline and stable diverge, and stop wiring code to old private API names.

Upstream discussion also focused on the prefetch chain: sequential decoders, repeated modules, MTP, and multimodal paths each follow their own execution order. Early gathers only stay early when the prefetch chain covers the real call path. [Upstream discussion](https://github.com/pytorch/torchtitan/pull/5627)

Before rolling this out, check three items in order:

- **Version.** Which API exists in your local code, and does its behavior match the docs?
- **Execution.** Do modules run in the expected order, including repeated calls, branches, and recomputation?
- **Benefit.** Are cross-stream reuse and allocator retries the actual bottleneck, ahead of kernels or network congestion?

If the first two remain unchecked, a throughput bump on the third proves very little.

## 5. System modeling needs more than a single total-memory field

Push this one step further into modeling: a simulator checking only `parameters + gradients + optimizer + activations < HBM` answers static capacity feasibility at best. Once async communication enters the picture, time has to be in the model.

### 1. Give buffers explicit lifetimes

Track at least four fields per large buffer: size, allocation time, final consumer, and safe reuse time. Pay closest attention to all-gather inputs and outputs, gradient receive buffers, dequantization buffers, and operator workspaces.

The final consumer is the last device-side op reading or writing that address, not the last Python function holding it. While event dependencies stay open, a logical free adds zero immediately usable capacity.

### 2. Separate occupancy from reuse domains

Even buffers with disjoint lifetimes pay a cost when reused across domains. Label each buffer's allocator, stream, or dedicated memory pool, plus the synchronization required to cross domains.

Far more useful than printing "20 GB remaining" is answering:

> The next workspace needs 4 GiB. What is the largest contiguous block its allocation path can provide right now? If none fits, when will reclamation finish?

An early capacity model can skip rebuilding a full allocator. Splitting output into two tiers—static capacity feasibility and validated lifetimes—keeps each claim honest on its own.

### 3. Search communication and memory policies together

Deeper prefetch, keeping parameters unsharded, quantized communication, and activation offload each trim one wait while adding another temporary buffer. Picking local winners separately and stacking them can produce the worst peak overall.

Evaluate complete strategy combinations as the experimental unit, then ablate individual pieces for attribution. Watching total throughput rise alone leaves you guessing what to keep when the network or sequence length changes.

## 6. Four questions before scaling past 384 GPUs

The report also tests multi-replica scaling: relative to one replica, two replicas retain 99.3% per-card throughput and four retain 89.4%, with global batch scaling up alongside replica count (throughput scaling at larger batch, distinct from fixed-batch strong scaling). Four replicas deliver about 3.58× total throughput (`4 × 89.4%`), below linear fourfold scaling. [Scaling experiments](https://www.domyn.com/blog/training-1t-moe-eu-public-infrastructure-pytorch)

When scheduling a full pretraining run, I would press on four more questions:

- Does convergence hold up at the larger global batch? If matching target quality takes extra tokens, how much of the throughput win evaporates?
- When multi-replica gradient sync collides with existing communication, do straggling tail ranks stretch every step's wait?
- When data mix and long-document share shift, do operator workspace peaks still fit inside the reservation?
- Are checkpoints, failure recovery, and shared-cluster jitter counted inside effective training time?

Short-window benchmarks validate an optimization direction. Estimating how many months pretraining will take requires long-run effective throughput across ranks plus downtime logs.

## 7. Debug stalls with free memory in this order

When training pauses repeatedly despite spare memory, narrow it down in six steps:

1. **Lock experimental conditions.** Freeze model, sequence length, data order, and parallelism; record warm-up steps instead of cherry-picking fast early steps.
2. **Read memory and timelines together.** Track allocated memory, reserved memory, allocator retries, and communication waits separately. Fewer retries with flat step time means the primary bottleneck sits elsewhere.
3. **Find the largest requester.** Record the single contiguous block size it asks for alongside total free memory.
4. **Trace release dependencies.** Identify the last communication op or hook touching the buffer and confirm the safe release point. Never treat deleting synchronization as an optimization.
5. **Test solo, then combined.** Shorten object lifetimes, move allocation streams, and tune prefetch depth one at a time before testing combinations; log regressions alongside wins.
6. **Verify correctness and long-run stability.** Check loss, gradients, and behavior across random seeds, reporting short-term numerical parity separately from full training quality.

**GPU memory carries capacity, timing, and ownership all at once.** Once FSDP, communication quantization, offload, and operator workspaces stack up, who allocates, who last reads or writes, and when a block becomes safe to reuse rank right alongside network bandwidth as first-class training-system design problems.
