---
title: "AI Daily | Research inference control, FP4 index caches, GRPO and GB300 kernels"
date: 2026-12-24T05:30:00+08:00
summary: "OpenAI discloses a research inference stop mechanism; A5 GLM-5.2 tests a 256K FP4 index; Qwen4 GRPO runs 200 steps; Mistral 5 fuses communication and normalization on GB300; Mooncake, Megatron and speculative decoding also receive updates."
section: daily
label: "AI news"
tags: [LLM, inference, reinforcement learning, open source, chips, systems]
demo: false
permalink: /en/2026/12/24/ai-daily-control-room-fp4-rl/v1/
translated_on: "2026-12-24"
source_sha256: dec98ef3a8bed1ddb90b4ec7d9499c0c5fd2fe70bf3c9ecfff0cca0bd71ddf3e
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
layout: post
lang: en
version_of: /en/2026/12/24/ai-daily-control-room-fp4-rl/
alternate: /2026/12/24/ai-daily-control-room-fp4-rl/v1/
---

**Coverage: December 23, 05:30 to December 24, 05:30 Beijing time.** Open-source updates are dated by actual GitHub merge time, not when the PR was opened. Performance figures come from public contributor tests; LLMNews has not independently rerun them.

## 1. OpenAI discloses Control Room: research inference can be stopped per job

[Control Room](https://openai.com/index/control-room/), disclosed on December 23, describes centralized research infrastructure that can halt model output for safety or oversight. OpenAI reports up to 35 seconds between a stop decision and the prevention of further model output. Frontier research already uses fail-closed behavior, with the remaining research rollout nearing completion.

Why it matters: training, evaluations and data generation may call one or more shared models. The unit of control should be a research job's inference authorization rather than a single machine or process. The reported 35 seconds measures stopping output, not the entire detection, judgment and response cycle, and is not an external API SLA.

## 2. SGLang: GLM-5.2 FP4 index caches are not the entire KV cache in FP4

[SGLang #60545](https://github.com/sgl-project/sglang/pull/60545), merged December 24 at 02:43 Beijing time, adds an independent quantization choice to the Ascend DSA sparse-attention indexer. For a 128-dimensional index key, MXFP8 uses 128 bytes of data plus 4 bytes of scales per token per indexer layer, or 132 bytes; MXFP4 uses 64+4=68 bytes, a 48.5% reduction. The main KV cache stays on the FP8 path. FP4 indexing cannot yet be combined with hierarchical caching.

The contributor tested GLM-5.2-w4a8c8, A5 TP8, one request of 262,144 input tokens, one output token:

| Configuration | TTFT | Input throughput |
|---|---:|---:|
| Unquantized KV and indexer | 116.34 s | 2,252 tok/s |
| KV MXFP8 / indexer MXFP8 | 102.55 s | 2,556 tok/s |
| KV MXFP8 / indexer MXFP4 | 99.53 s | 2,633 tok/s |

FP4 reduces TTFT by 14.4% against the unquantized baseline and about another 2.9% versus the quantized FP8 indexer configuration. The latter comparison is more informative than attributing all the improvement to FP4, because the former also changes the main KV precision and kernel path. Across all 1,319 GSM8K questions, accuracy was respectively 94.4%, 94.2% and 94.5%, with output throughput of 416.6, 395.6 and 401.0 tok/s. Short-prompt throughput actually fell; these math questions cannot establish lossless 256K context behavior.

## 3. verl: Qwen4 GRPO and a shared rollout KV pool

[verl #9338](https://github.com/verl-project/verl/pull/9338), merged December 23 at 21:46, keeps Qwen4-35B-A3B BF16 PLE tables frozen in host memory while training other parameters. The actor replays expert selections captured during rollout. The reported validation used eight 950DT NPUs on one node, with maximum prompt/response lengths of 1,024/2,048 tokens:

| Placement | Recorded steps | Mean absolute LogP difference | Maximum step mean | Actor mismatches |
|---|---:|---:|---:|---:|
| Colocated, training FSDP/EP/Host VP8, rollout TP4 | 200/200 | 0.006966 | 0.009760 | 0 |
| Four training + four rollout NPUs, HCCL | 2/2 | 0.007151 | 0.007763 | 0 |

In the first run, mean reward over the first 50 steps was −0.1065 and +0.3000 over the last 50. This is a training-process measurement, not an independent capability gain. The second run used a temporary development-vLLM process-group workaround; native NPU weight transfer was not validated. Splitting 38.15 GiB frozen tables across VP8 requires about 4.77 GiB of pinned host memory per model per rank. This is neither full-table training nor evidence of 1M-token training.

Separately, [verl #8645](https://github.com/verl-project/verl/pull/8645), merged December 23 at 23:26, offers an optional Mooncake KV pool for vLLM rollout replicas in the same Ray job to share prefixes. The existing weight-update path invalidates external KV written under earlier weights. Separate asynchronous training currently does not support this pool. The PR provides no end-to-end training throughput or newly rerun NPU P/D test results. These are distinct changes; the 200 steps above do not validate shared caching.

## 4. Mistral 5: GB300 optimization starts with small kernels and communication

[vLLM #76066](https://github.com/vllm-project/vllm/pull/76066), merged December 24 at 03:07, fuses routed-expert TP AllReduce and RMSNorm. It also caches MTP verification window metadata in the GDP path and emits the required K/V layout directly, reducing repeated layout changes.

On four GB300 GPUs with TP4 and CUDA Graphs, the Flash latent dimension 1536, M=16 case went from 22.59 to 5.50 microseconds per normalization/reduction call (4.11×), equivalent to estimated savings of 1.23/1.57 ms over 72/92 layers. Nano latent 768, M=16 went from 19.54 to 4.32 microseconds (4.53×). Fusion exhibited no cross-rank divergence but a maximum absolute difference of 0.03125 from the reference, not bitwise equality. For 64-layer GDN verification, Nano B=1 dropped from 1587.4 to 704.6 microseconds, with bitwise equality of outputs and recurrent state across 14/14 configurations.

This does not mean an entire GB300 system became four times faster. A few microseconds repeated across dozens of layers on each decoding step add up. End-to-end Mistral 5 throughput, tail latency and request quality comparisons were not supplied.

## 5. Mooncake: cross-rank addressing and GPU transfer waits advance separately

[Mooncake #6610](https://github.com/kvcache-ai/Mooncake/pull/6610), merged December 23 at 12:50, introduces a C++ MemoryEngine providing a unified virtual addressing view for host DRAM and device HBM across ranks using MemFabric BM, with batch copy interfaces. Contributors report cross-rank readback, buffer registration and leave/rejoin passing on A2 DEVICE_RDMA, A3 DEVICE_SDMA and A5 DEVICE_URMA; A2 also tested four ranks with two memory contributors and two consumers. The current backend allocates physical memory at creation; generic Allocate/Free are not implemented. This is not yet a transparent global allocator or a measurement of inter-node bandwidth.

At 17:33 on the same day, [Mooncake #6364](https://github.com/kvcache-ai/Mooncake/pull/6364) merged a GPU stream-ordered completion wait in TENT for NVLink/MNNVL, allowing later GPU work to wait on transfer-completion events without forcing a host polling barrier. Only eligible batches qualify; CUDA Graph capture and failed-over batches are excluded, and no dynamic appends are supported after establishing the wait. On two H20 GPUs the contributor reported 64/64, 26/26, 12/12 and another 33 passed, one skipped (no FABRIC allocation). End-to-end latency or CPU savings were not measured.

## 6. Megatron: MoE CUDA Graphs need not capture dynamic expert parallelism

[Megatron-LM #10329](https://github.com/NVIDIA/Megatron-LM/pull/10329), merged December 23 at 17:14, supports partial Transformer Engine graphs containing attention, routing and route preparation, while receive counts, dynamic buffer allocation, dispatch, expert compute, combine and shared experts remain eager. Dynamic token counts need not be forced into a single fixed buffer shape. Contributors validated 276 cases per rank on four GB200 GPUs. A 20-step natural-routing comparison with Qwen3-30B-A3B on eight GB200 GPUs showed a maximum absolute loss delta of 0.000301 and no skipped steps. Two forced-balancing paired runs differed by +0.20% and −0.17% in throughput: this does not establish a speedup or long-run convergence equivalence. The native path currently has restrictions such as EP≥2 and expert TP1.

## 7. Speculative decoding: do not charge an existing request's KV reads again for each extra draft token

[vLLM #74608](https://github.com/vllm-project/vllm/pull/74608), merged December 23 at 06:09, changes adaptive verification, which chooses the number of draft tokens to verify based on expected acceptance and verification time. The earlier cost model priced an extra draft token as introducing another whole request, incurring its entire KV read again; the replacement separately estimates the dense compute cost and KV-token read cost.

On one GB200 with Spec-Bench, three baseline and three modified runs per configuration, Qwen3-8B+DSpark (seven drafts, estimator) gained 14.1%/21.0% output throughput at 32/128 requests in flight, with reported paired 95% intervals of +8% to +20%/+8% to +34%. With eight requests, the mean number of drafts verified rose from about 3.3 to 7.0: **verified**, not all accepted. The two hybrid linear-attention targets did not establish comparable gains. Fewer full-attention layers change the cost structure. It is a practical example of calibrating scheduling against model architecture.

## Today's takeaway

These advances save three different things: data reads (FP4 indexing), redundant operations (fused reductions, metadata, host waiting) and scheduling-accounting errors (repriced verification). Engineering acceptance should not hinge on one kernel's speedup, nor should short-context math accuracy stand in for long-context task quality. Measure throughput, TTFT/TPOT, tail latency and completions at matched quality constraints together.
