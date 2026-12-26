---
title: "AI Daily | Research inference control, FP4 index caches, GRPO and GB300 kernels"
date: 2026-12-24T05:30:00+08:00
summary: "OpenAI discloses a research inference stop mechanism; A5 GLM-5.2 tests a 256K FP4 index; Qwen4 GRPO runs 200 steps; Mistral 5 fuses communication and normalization on GB300; Mooncake, Megatron and speculative decoding also receive updates."
section: daily
label: "AI news"
tags: [LLM, inference, reinforcement learning, open source, chips, systems]
demo: false
permalink: /en/2026/12/24/ai-daily-control-room-fp4-rl/
translated_on: '2026-12-26'
source_sha256: c2627a02468fb5e5d732e97548780bfd48f26557f989eb86ef13223ebcb000bf
sources:
  - title: "OpenAI Control Room"
    url: "https://openai.com/index/control-room/"
  - title: "SGLang #60545"
    url: "https://github.com/sgl-project/sglang/pull/60545"
  - title: "verl #9338"
    url: "https://github.com/verl-project/verl/pull/9338"
  - title: "verl #8645"
    url: "https://github.com/verl-project/verl/pull/8645"
  - title: "vLLM #76066"
    url: "https://github.com/vllm-project/vllm/pull/76066"
  - title: "Mooncake #6610"
    url: "https://github.com/kvcache-ai/Mooncake/pull/6610"
  - title: "Mooncake #6364"
    url: "https://github.com/kvcache-ai/Mooncake/pull/6364"
  - title: "Megatron-LM #10329"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/10329"
  - title: "vLLM #74608"
    url: "https://github.com/vllm-project/vllm/pull/74608"
editorial_version: v2
last_modified_at: '2026-12-26'
---

Research inference privileges are becoming a unit of control, while cache, reduction and speculative verification costs are being repriced. The December 23, 05:30 to December 24, 05:30 Beijing time window dates open-source changes by their actual GitHub merge rather than PR opening, and uses contributor test figures without a separate LLMNews hardware rerun.

## 1. OpenAI Control Room targets research jobs

Research infrastructure now has a central way to stop model output when safety or oversight requires it. Disclosed December 23, OpenAI's [Control Room](https://openai.com/index/control-room/) reports a maximum of 35 seconds from deciding to stop a task to blocking further output; frontier research already uses fail-closed behavior, and rollout to the remaining research workloads is nearing completion.

Training, evaluation and data generation may call one or more shared models, so the useful control unit is inference authorization for a research job, across machines or processes. The reported 35 seconds covers stopping output; the broader risk detection, judgment and response cycle and external API SLA are outside its scope.

## 2. SGLang gives the GLM-5.2 index its own FP4 setting; main KV stays outside FP4

Ascend DSA sparse attention can now quantize its indexer separately. [SGLang #60545](https://github.com/sgl-project/sglang/pull/60545) merged December 24 at 02:43 Beijing time: a 128-dimensional index key in MXFP8 occupies 128 bytes of data plus 4 bytes of scales per token per indexer layer (132 bytes), versus 64+4=68 bytes for MXFP4, saving 48.5%. Main KV remains FP8 and the FP4 indexer currently excludes hierarchical caching.

The contributor's GLM-5.2-w4a8c8, A5 TP8 test used a single request with 262,144 input tokens and one output token:

| Configuration | TTFT | Input throughput |
|---|---:|---:|
| Unquantized KV and indexer | 116.34 s | 2,252 tok/s |
| KV MXFP8 / indexer MXFP8 | 102.55 s | 2,556 tok/s |
| KV MXFP8 / indexer MXFP4 | 99.53 s | 2,633 tok/s |

The FP4 setting cuts TTFT by 14.4% from the unquantized baseline, but that changes main KV precision and the kernel path, too; about another 2.9% versus the FP8-indexer configuration isolates the FP4 benefit more closely. Across all 1,319 GSM8K questions, accuracy reached 94.4%, 94.2% and 94.5% respectively, with output throughput of 416.6, 395.6 and 401.0 tok/s. Short prompts actually lost throughput, and verifying intact 256K context behavior calls for tests beyond those math questions.

## 3. verl freezes Qwen4's PLE tables and separately adds shared rollout KV

Qwen4-35B-A3B now keeps its BF16 PLE tables frozen in host memory while training other parameters. [verl #9338](https://github.com/verl-project/verl/pull/9338) merged December 23 at 21:46, with the actor replaying expert choices captured at rollout. Contributors tested on eight 950DT NPUs in one node, with 1,024/2,048 tokens as maximum prompt/response lengths.

| Placement | Recorded steps | Mean absolute LogP difference | Maximum step mean | Actor mismatches |
|---|---:|---:|---:|---:|
| Colocated, training FSDP/EP/Host VP8, rollout TP4 | 200/200 | 0.006966 | 0.009760 | 0 |
| Four training + four rollout NPUs, HCCL | 2/2 | 0.007151 | 0.007763 | 0 |

Run one's mean reward went from −0.1065 over the first 50 steps to +0.3000 over the last 50, a training-process signal. Whether capability rose on independent tests remains open. Run two used a temporary development-vLLM process-group workaround, leaving native NPU weight transfer unvalidated. VP8 spreads the 38.15 GiB frozen tables across roughly 4.77 GiB pinned host memory per model per rank, with no full-table training or 1M-token training evidence.

The separate [verl #8645](https://github.com/verl-project/verl/pull/8645), merged December 23 at 23:26, lets vLLM replicas share prefixes in the same Ray rollout job via an optional Mooncake KV pool. The existing weight-update path invalidates external KV written under older weights. Separate async training lacks pool support and the PR offers no end-to-end training throughput or newly rerun NPU P/D tests, so the earlier 200 steps validate the other change only.

## 4. Mistral 5 on GB300 adds up savings layer by layer

[vLLM #76066](https://github.com/vllm-project/vllm/pull/76066), merged December 24 at 03:07, fuses routed-expert TP AllReduce with RMSNorm and saves per-layer layout work by reusing GDP-path MTP verification window metadata and emitting the required K/V layout directly.

Four GB300 GPUs, TP4 and CUDA Graphs cut Flash latent dimension 1536, M=16 normalization/reduction time from 22.59 to 5.50 microseconds per call (4.11×), an estimated 1.23/1.57 ms saved across 72/92 layers. Nano latent 768, M=16 dropped from 19.54 to 4.32 microseconds (4.53×). The fused reduction matched across ranks but differed from the reference by up to 0.03125, falling short of bitwise equality. For Nano B=1, 64-layer GDN verification moved from 1587.4 to 704.6 microseconds with identical output and recurrent-state bits in 14/14 configurations.

Those microseconds across dozens of layers on each decoding step add up, but local fourfold gains measure kernels alone; system-wide GB300 Mistral 5 throughput, tail latency and request quality still await comparison.

## 5. Mooncake maps memory across ranks and lets GPU streams wait

Mooncake adds a cross-rank virtual address view for host DRAM and device HBM with batch copy interfaces. [Mooncake #6610](https://github.com/kvcache-ai/Mooncake/pull/6610), merged December 23 at 12:50, provides a C++ MemoryEngine via MemFabric BM. Contributors report passing cross-rank readback, registration and leave/rejoin on A2 DEVICE_RDMA, A3 DEVICE_SDMA and A5 DEVICE_URMA, plus a four-rank A2 test with two memory contributors and two consumers. Allocation happens at backend creation, and generic Allocate/Free are still absent, leaving a transparent global allocator and inter-node bandwidth to future evidence.

At 17:33 the same day [Mooncake #6364](https://github.com/kvcache-ai/Mooncake/pull/6364) merged a TENT stream-ordered transfer completion wait for NVLink/MNNVL: later GPU work waits on completion events without a required host polling barrier. Eligibility excludes CUDA Graph capture and failed-over batches. Submitting a wait also closes the batch to dynamic appends. On two H20 GPUs contributors report 64/64, 26/26, 12/12 and another 33 passed, one skipped (no FABRIC allocation), with end-to-end latency and CPU savings yet to measure.

## 6. Megatron leaves dynamic EP outside the MoE graph

[Megatron-LM #10329](https://github.com/NVIDIA/Megatron-LM/pull/10329) merged December 23 at 17:14: partial Transformer Engine CUDA Graphs contain attention, routing and route preparation; receive counts, dynamic allocation, dispatch, expert compute, combine and shared experts remain eager, allowing variable token counts without forcing a fixed buffer shape. Tests covered 276 cases per rank on four GB200 GPUs, and a 20-step Qwen3-30B-A3B natural-routing comparison on eight GB200 GPUs had a maximum absolute loss delta of 0.000301 with no skipped steps. Two paired forced-balancing runs differed by +0.20% and −0.17% in throughput, so speedup and long-run convergence equivalence remain open; native support currently requires conditions such as EP≥2 and expert TP1.

## 7. Adaptive verification prices a request's KV reads separately

[vLLM #74608](https://github.com/vllm-project/vllm/pull/74608), merged December 23 at 06:09, changes how adaptive verification chooses draft count from expected acceptance and verification time. The old model charged each extra draft as another whole request, paying for that request's full KV read repeatedly; the new model separately estimates dense compute and KV-token read costs.

One GB200 ran Spec-Bench with three baseline and three modified runs per configuration. Qwen3-8B+DSpark (seven drafts, estimator) gained 14.1%/21.0% throughput at 32/128 concurrent requests, with reported paired 95% intervals of +8% to +20%/+8% to +34%; at eight requests mean verified drafts rose from about 3.3 to 7.0, a count of tokens **verified**, with accepted tokens measured separately. Comparable gains were unestablished in the two hybrid linear-attention targets, where fewer full-attention layers change the bill: calibrate scheduling to model architecture.

## Service acceptance has to cover the completed work

Today's three savings are data reads (FP4 indexing), redundant operations (fused reductions, metadata, host waiting) and scheduling-accounting errors (repriced verification). Kernel gains and short-context math accuracy cover only part of acceptance testing. To assess long-context task quality and performance, measure throughput, TTFT/TPOT, tail latency and completions end to end under matched quality constraints.
