---
title: "AI Daily: faster MoE weight synchronization, new Qwen Flash-Next training and hybrid-cache measurements"
permalink: /en/2026/11/22/ai-daily-moe-refit-hybrid-cache/v1/
date: 2026-11-22T05:37:00+08:00
summary: "Megatron batches expert-weight transfers and TorchTitan publishes a graph-replay training recipe for Flash-Next. Other developments include Ascend DSA cache sharding, dynamic EP on Blackwell and Qwen Code."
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
translated_on: "2026-12-03"
source_sha256: 2ffde324b9df0102b52b3cac6c28151a30913d253f74fc6ad9da82aa7e64b6e1
layout: post
lang: en
version_of: /en/2026/11/22/ai-daily-moe-refit-hybrid-cache/
alternate: /2026/11/22/ai-daily-moe-refit-hybrid-cache/v1/
---

> Coverage window: the 24 hours through November 22 at 05:37 Beijing time. PRs are dated by merge and releases by public availability. Hardware figures are upstream author reports without independent retesting here. Mainline merges may precede packaged releases.

Three measurements deserve separate attention today: **weight copy time, context capacity and the time to finish a batch of rollouts**. They reflect communication granularity, cache layout and scheduling efficiency respectively. Improving one does not directly establish a faster RL step.

## 1. Megatron: packing projection families makes in-rack synchronization 2.27× faster at the same weight size

**What happened.** [Megatron-LM #8606](https://github.com/NVIDIA/Megatron-LM/pull/8606) merged on November 21 at 08:27. When the training pool updates inference weights, compatible expert projections are packed into EP-sharded tensors. This replaces separate NCCL M2N resharding calls for each expert. The implementation uses views for contiguous reads, stages or scatters when needed and retains per-expert transfers for unsupported layouts.

| Nemotron-3-Ultra BF16, author's tests | NCCL send/recv | Old M2N | Packed M2N |
|---|---:|---:|---:|
| One GB200 NVL72 rack, 8 nodes, 2,248 GB of logical data | 4,597 ms | 1,602 ms | 706 ms |
| One rack, 16 nodes, 4.50 TB | 3,410 ms | 3,210 ms | 1,302 ms |
| Two racks, 32 nodes, 8.99 TB | 32,042 ms | 35,891 ms | 22,615 ms |

**Why it matters.** Both M2N controls already use split communicators. Transfer granularity is the main difference. In the third row training and inference each occupy a rack and data cross InfiniBand. The new path is 1.59× faster in that layout. Comparing the first and third rows cannot establish cross-rack bandwidth because weight volume and replica count also change. The author verified destination tensor fingerprints against send/recv. The run measured neither correctness when versions change mid-request nor end-to-end RL time.

## 2. TorchTitan: sharding Flash-Next's hash embeddings and using fixed slots for graph replay

**What happened.** Between 16:42 and 16:45 on November 21, TorchTitan merged five changes, including [model support and row sharding #6046](https://github.com/pytorch/torchtitan/pull/6046), [fixed slots #6052](https://github.com/pytorch/torchtitan/pull/6052) and the [training recipe #6053](https://github.com/pytorch/torchtitan/pull/6053). Qwen3.8-Flash-Next's extra hash embedding table has about 51.2B parameters, or about 95.37 GiB in BF16. DP ranks own sets of rows, keeping the table outside the main model's FSDP full-table all-gather. Each card sends lookup IDs and receives vectors, then returns gradients to row owners in backward. Fixed slots retain device-side deduplication and remove the per-batch synchronization that reads dynamic splits back to the CPU.

**Why it matters.** With 16K packed tokens per card, fixed slots at DP16 are 1.03× the old path's worst-case distinct-ID count. DP64 yields a derived 4.10×. These are neither measured traffic volumes nor ratios against actual old-path traffic. In a separate 30-step fine-tuning recipe on 16 GB300s, natural routing achieved 378.6–379.0 TFLOP/s/GPU with a 243.59 GiB peak. The 416.4 figure is diagnostic under forced uniform routing. Neither measures a 256-card run or convergence. Model embedding lookups and MoE dispatch separately in a supernode.

## 3. Ascend DSA: share historical KV across a decode group and account separately for capacity and latency

**What happened.** [vLLM Ascend #22181](https://github.com/vllm-project/vllm-ascend/pull/22181) merged sparse-attention DCP changes at 14:58 on November 21. Each rank keeps its queries locally and gathers the main-attention and indexer history referenced in that step across the DCP group. Even ranks with no local queries must participate in the respective collectives. The MLA DSpark draft uses its own cache. Other draft paths require separate parallelism support.

**Why it matters.** In the author's 64-card A5 test at 32P+32D, per-engine logical token capacity at startup grew from about 1.14 million to 5.30 million (4.65×) when actual P-side DCP went from 1 to 8. This measures logical capacity rather than physical HBM or steady-state throughput. In a separate cold, long-input request comparison at about 128K, server-side TTFT rose about 1.5% and input throughput fell about 1.5%. Capacity gains can outweigh latency costs, but production requires measuring hot prefixes, indexer communication and queuing separately. Results combining several optimizations do not isolate DCP.

## 4. Dynamic EP on Blackwell: more resident weights reduce the wait for one slow rank in small-batch decode

**What happened.** [TensorRT-LLM #22363](https://github.com/NVIDIA/TensorRT-LLM/pull/22363) merged an experimental small-batch dynamic EP path for DeepSeek-V4.1 NVFP4 at 12:41 on November 21. MoE TP/EP settings are constrained. Both EP sides keep local TP shards of all routed experts. At runtime, some expert computations can move to the other side while preserving top-k experts and weights, with no on-demand transfer of expert weights. The implementation balances the **number of distinct experts** per step, independently of how many token rows each expert receives.

**Why it matters.** In an early GB300 comparison at attention TP8, MoE TP4/EP2 and six decode rows, the author reported that dynamic routing reduced the time difference between EP half-groups from about 2.8 to 0.7 µs, saving about 1.44 µs per MoE half-layer. This does not establish doubled throughput or a verified final release. From public model shapes, FP4 weights and block scales, we estimate routed expert weights alone add about 35.6 GiB/rank in that topology, excluding other layers and temporary storage. Compare the tail time saved with this HBM cost.

## 5. TorchTitan: hybrid attention needs budgets for KV and recurrent state

**What happened.** At 15:53 on November 21, [#6172](https://github.com/pytorch/torchtitan/pull/6172) merged 64-token state checkpoints and overlap scheduling. A repeated 150-token prompt can resume at token 128 instead of recomputing everything. A later turn previously restorable at exactly 200 may now resume only at 192. In a single-GB300 Qwen3.5-9B test of 32 prompts × 8 samples, median completion time for all work fell from 15.22 to 11.50 s. State slots per active request rose from 3 to 5, lowering the default concurrency cap from 512 to 428.

**Why it matters.** [#6261](https://github.com/pytorch/torchtitan/pull/6261), merged at 14:45 the same day, is a separate memory-pool experiment. Compared with default static partitioning, a unified allocation improved a single-GB300 long-input test from 819 to 771 s but slowed a short-input test from 234 to 248 s. A specially tuned static long-input setup reached 739 s. A unified pool reduces reliance on a fixed split, with workload-dependent speed. No joint measurement of both changes was published, so their gains cannot be multiplied.

## 6. Inkling 2 Mini reaches two inference engines: recurrent layers share weights and keep state per pass

**What happened.** [vLLM #69028](https://github.com/vllm-project/vllm/pull/69028) merged Inkling 2 Mini support on November 22 at 00:19. [llama.cpp b12600](https://github.com/ggml-org/llama.cpp/releases/tag/b12600), released November 21 at 07:30, also added the model. vLLM supports a fixed three-pass loop, separate KV and convolution state per pass, and DSpark speculative decoding. It also integrated variable-loop research weights. These announcements add engine support for a previously public model.

**Why it matters.** Repeated visits to the same weights still require accounting for runtime cache on each pass. At TP1, about 51K context and DSpark enabled, the vLLM author measured verification steps of 5.87/10.40/21.16/35.02 ms for 1/8/32/64 requests. These times cover verification rather than end-to-end serving, and lack a matched non-speculative baseline. For recurrent models, count state per layer visit before examining throughput of accepted tokens.

## 7. Qwen Code lets a bound session respond to PR changes

**What happened.** [Qwen Code v0.28.3](https://github.com/QwenLM/qwen-code/releases/tag/v0.28.3) shipped at 09:45 on November 21. CI failure, conflicts or a changed head on a bound and tracked PR can [privately wake its Managed Session](https://github.com/QwenLM/qwen-code/pull/17665). The wake-up does not automatically post a public comment. The release also added [headless background workflows](https://github.com/QwenLM/qwen-code/pull/17809) and a cross-session artifact library.

**Why it matters.** This runtime change reconnects engineering events to existing tasks. It says little about model intelligence. Evaluate event-to-task binding, duplicate wake-up rates, artifact traceability and observance of approval boundaries. Single-turn coding scores do not measure those properties.
