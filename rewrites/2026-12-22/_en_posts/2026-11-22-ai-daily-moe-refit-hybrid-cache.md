---
title: "AI Daily: faster MoE weight sync, Qwen Flash-Next training and hybrid-cache measurements"
permalink: /en/2026/11/22/ai-daily-moe-refit-hybrid-cache/
date: 2026-11-22T05:37:00+08:00
summary: "Megatron packs expert-weight transfers and TorchTitan lands a graph-replay training recipe for Flash-Next, alongside updates from Ascend DSA cache sharding, Blackwell dynamic EP and Qwen Code."
last_modified_at: "2026-12-22"
section: daily
label: "AI news"
tags: [MoE, reinforcement learning, training systems, Ascend, Blackwell, agents]
demo: false
sources:
  - title: "Megatron-LM #8606: pack MoE weight resharding by projection family"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/8606"
  - title: "TorchTitan #6052: fixed slots for PLE"
    url: "https://github.com/pytorch/torchtitan/pull/6052"
  - title: "TorchTitan #6053: Flash-Next training recipe"
    url: "https://github.com/pytorch/torchtitan/pull/6053"
  - title: "vLLM Ascend #22181: DCP for sparse attention"
    url: "https://github.com/vllm-project/vllm-ascend/pull/22181"
  - title: "TensorRT-LLM #22363: dynamic EP for DeepSeek"
    url: "https://github.com/NVIDIA/TensorRT-LLM/pull/22363"
  - title: "TorchTitan #6172: hybrid attention state checkpoints"
    url: "https://github.com/pytorch/torchtitan/pull/6172"
  - title: "TorchTitan #6261: unified KV and state memory pool"
    url: "https://github.com/pytorch/torchtitan/pull/6261"
  - title: "vLLM #69028: Inkling 2 Mini"
    url: "https://github.com/vllm-project/vllm/pull/69028"
  - title: "llama.cpp b12600: Inkling 2 Mini"
    url: "https://github.com/ggml-org/llama.cpp/releases/tag/b12600"
  - title: "Qwen Code v0.28.3"
    url: "https://github.com/QwenLM/qwen-code/releases/tag/v0.28.3"
translated_on: "2026-12-22"
source_sha256: "84a9d407be8746145c6bb1dfb3462e5fb63f35587c181cdff7df35cc57d5e09e"
---

> The 24 hours ending November 22 at 05:37 Beijing time: PRs are timed by merge to main, releases by public availability, and hardware figures come from upstream author reports.

Reading today's updates, I would keep three ledgers separate: weight copy time, context capacity, and the time to finish a batch of rollouts. They bottleneck on communication granularity, cache layout, and scheduling efficiency respectively, so their combined effect on an end-to-end RL step has to be accounted for together.

## 1. Megatron: packing expert projections speeds up in-rack sync by 2.27×

Without shrinking a single byte of weights, coarsening transfer granularity makes single-rack 8-node synchronization 2.27× faster. Merged on November 21 at 08:27, [Megatron-LM #8606](https://github.com/NVIDIA/Megatron-LM/pull/8606) packs layout-compatible expert projections into EP-sharded tensors when the training pool pushes weights to inference, replacing per-expert NCCL M2N resharding calls. Contiguous reads use direct views, falling back to staging or scatter copies as needed; unsupported expert layouts still take the per-expert path.

| Nemotron-3-Ultra BF16, author's tests | NCCL send/recv | Old M2N | Packed M2N |
|---|---:|---:|---:|
| One GB200 NVL72 rack, 8 nodes, 2,248 GB of logical data | 4,597 ms | 1,602 ms | 706 ms |
| One rack, 16 nodes, 4.50 TB | 3,410 ms | 3,210 ms | 1,302 ms |
| Two racks, 32 nodes, 8.99 TB | 32,042 ms | 35,891 ms | 22,615 ms |

Both M2N controls already turn on split communicators, so transfer granularity drives the gap. Inside one rack, 8 nodes drop to 706 ms and 16 nodes to 1,302 ms. Across two racks—training on one, inference on the other, traffic over InfiniBand—the new path is 1.59× faster in the same layout, yet still takes 22,615 ms, leaving cross-rack bandwidth as the bottleneck for large weight updates. Between the first and third rows, both weight volume and replica count change, so estimate cross-rack bandwidth within the same layout. The author checked that destination tensor fingerprints match send/recv; the test covers the copy step itself, leaving mid-request version switching and end-to-end RL step time to separate measurement.

## 2. TorchTitan: row-sharded Flash-Next hash embeddings and fixed slots for graph replay

Pulling the oversized embedding table out of full all-gathers and removing CPU synchronization lets the training graph replay cleanly. Between 16:42 and 16:45 on November 21, TorchTitan merged five changes, including [model support and row sharding #6046](https://github.com/pytorch/torchtitan/pull/6046), [fixed slots #6052](https://github.com/pytorch/torchtitan/pull/6052), and the [training recipe #6053](https://github.com/pytorch/torchtitan/pull/6053). Qwen3.8-Flash-Next's extra hash embedding table holds roughly 51.2B parameters, or about 95.37 GiB in BF16; sharding it by DP row ownership keeps it out of the main model's FSDP full-table all-gather. Each GPU sends lookup IDs, pulls back vectors, and returns gradients to the row owner during backward. Fixed slots keep deduplication on-device and eliminate the per-batch sync that reads dynamic splits back to the CPU.

At 16K packed tokens per GPU, fixed slots at DP16 give a worst-case distinct-ID count 1.03× the old path, and the DP64 bound derives to 4.10×. Both figures capture the worst-case upper bound; actual network traffic needs direct measurement. In a separate 30-step fine-tuning recipe on 16 GB300s, natural routing reaches 378.6–379.0 TFLOP/s/GPU at a 243.59 GiB memory peak; the 416.4 TFLOP/s/GPU figure is a diagnostic run with forced uniform routing. Current data covers 30 steps on 16 GPUs, leaving 256-GPU runs and convergence results to be verified. When modeling a supernode, I would keep embedding lookups and MoE dispatch on separate line items.

## 3. Ascend DSA: sharing historical KV across a decode group yields 4.65× logical capacity

Long-context cold requests pay roughly 1.5% more latency to unlock 4.65× the logical capacity. [vLLM Ascend #22181](https://github.com/vllm-project/vllm-ascend/pull/22181), merged on November 21 at 14:58, adds DCP for sparse attention: each rank keeps its local queries and gathers the main-attention and indexer history referenced in that step across the DCP group. Ranks without local queries must still join the corresponding collectives. The MLA DSpark draft uses its own cache; other draft paths need their own parallelism support.

In the author's 64-card A5 test at 32P+32D, moving actual P-side DCP from 1 to 8 raises per-engine logical token capacity at startup from about 1.14 million to 5.30 million (4.65×). That reflects logically shared startup capacity—physical HBM is unchanged, and steady-state throughput calls for its own benchmark. In a separate cold, long-input comparison at roughly 128K tokens, server-side TTFT rises about 1.5% and input throughput drops about 1.5%. For long contexts alone, that trade looks favorable; before production rollout, measure hot prefixes, indexer communication, and queuing separately, and isolate DCP from stacked optimizations.

## 4. Dynamic EP on Blackwell: trading resident weights for less straggler wait in small-batch decode

At a six-row decode batch, keeping roughly 35.6 GiB/rank of extra resident weights saves 1.44 µs per MoE half-layer. On November 21 at 12:41, [TensorRT-LLM #22363](https://github.com/NVIDIA/TensorRT-LLM/pull/22363) merged an experimental small-batch dynamic EP path for DeepSeek-V4.1 NVFP4. Under the constrained MoE TP/EP setup, both EP sides keep local TP shards of all routed experts. At runtime, part of the expert compute can shift to the opposite side while top-k experts and weights stay unchanged, with no on-demand weight transfer. The balancer equalizes the **number of distinct experts** per step, regardless of how many token rows hit each expert.

In an early GB300 run (attention TP8, MoE TP4/EP2, six decode rows), the time gap between the two EP half-groups shrinks from about 2.8 to 0.7 µs, saving roughly 1.44 µs per MoE half-layer. Estimated from public model shapes, FP4 weights, and block scales, routed expert weights alone take about 35.6 GiB/rank more in that topology, excluding other layers and scratch space. Weigh the tail latency recovered directly against that HBM cost, and recheck once the final release ships.

## 5. TorchTitan: hybrid attention needs explicit budgets for KV and recurrent state

State checkpoints speed up batched completion on repeated prefixes while trimming the concurrency cap. Merged on November 21 at 15:53, [#6172](https://github.com/pytorch/torchtitan/pull/6172) adds 64-token state checkpoints and overlap scheduling. A repeated 150-token prompt can resume at token 128 instead of recomputing from scratch; conversely, a follow-up turn that previously resumed cleanly at token 200 may now roll back to 192. On a single GB300 running Qwen3.5-9B (32 prompts × 8 samples), median completion time for all work falls from 15.22 to 11.50 s, while state slots per active request grow from 3 to 5 and the default concurrency cap drops from 512 to 428.

Merged earlier that day at 14:45, [#6261](https://github.com/pytorch/torchtitan/pull/6261) is a standalone memory-pool experiment. On a single GB300, unified allocation versus the default static split cuts long-input runtime from 819 to 771 s, yet slows short inputs from 234 to 248 s; a static split tuned specifically for long inputs reaches 739 s. A unified pool lowers sensitivity to fixed split ratios, trading away short-input speed and peak performance below a hand-tuned static layout. Because the two changes were benchmarked separately, re-measure them together before deploying both.

## 6. Inkling 2 Mini hits two inference engines: weights reuse across loops, state accumulates per pass

Recurrent layers save weight bytes, not runtime cache. [vLLM #69028](https://github.com/vllm-project/vllm/pull/69028), merged November 22 at 00:19, and [llama.cpp b12600](https://github.com/ggml-org/llama.cpp/releases/tag/b12600), released November 21 at 07:30, add engine support for the already-public Inkling 2 Mini. vLLM covers a fixed three-pass loop, independent KV and convolution state per pass, and DSpark speculative decoding, alongside variable-loop research weights.

At TP1, roughly 51K context, and DSpark enabled, the vLLM author measured verification-step times of 5.87 / 10.40 / 21.16 / 35.02 ms for 1 / 8 / 32 / 64 requests. Those numbers cover the verification step itself and omit a matched non-speculative baseline. When evaluating looped models, I would budget KV and convolution state per layer visit first, then examine accepted-token throughput and end-to-end serving latency.

## 7. Qwen Code: engineering events wake the bound session directly

This release closes the agent runtime loop by wiring PR events back into active tasks. [Qwen Code v0.28.3](https://github.com/QwenLM/qwen-code/releases/tag/v0.28.3), released on November 21 at 09:45, lets CI failures, conflicts, or a changed head on a bound and tracked PR [privately wake its Managed Session](https://github.com/QwenLM/qwen-code/pull/17665); the wake-up itself posts no public comment. The release also adds [headless background workflows](https://github.com/QwenLM/qwen-code/pull/17809) and a cross-session artifact library.

Runtime changes like this deserve a different scorecard: check whether events bind correctly, duplicate wake-up rates, artifact traceability, and whether approval-gated actions stay within bounds. Single-turn coding scores do not cover those operational dimensions.
