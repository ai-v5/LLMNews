---
layout: post
permalink: /en/2026/12/01/ai-daily-frontier-wait-gtp-capture/v1/
title: "AI Daily: Anthropic Sets a Waiting Period for Recursive Self-Improvement and Megatron Shortens Initial Graph Capture"
date: 2026-12-01T05:31:00+08:00
last_modified_at: "2026-12-01"
summary: "Anthropic announces an experimental 14-day wait. A GTP proxy experiment on eight GB300s cuts initial graph construction time. Other updates cover Ascend sparse KV addressing, RL draft-weight refresh, and training-sample cleanup."
section: daily
label: "AI systems daily"
tags: ["Training", "Megatron", "Inference", "Ascend", "Agentic RL"]
demo: false
sources:
  - title: "Dario Amodei：We Must Pace the Frontier, Part 2"
    url: "https://darioamodei.com/post/we-must-pace-the-frontier-part-2"
  - title: "Megatron-LM #9746: GTP full-iteration capture"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/9746"
  - title: "vLLM-Ascend #22467: Precomputing A5 sparse KV addresses"
    url: "https://github.com/vllm-project/vllm-ascend/pull/22467"
  - title: "SGLang #52774: Compact KV with zero RoPE dimension"
    url: "https://github.com/sgl-project/sglang/pull/52774"
  - title: "vLLM-Ascend #20205: HCCL draft-weight refresh"
    url: "https://github.com/vllm-project/vllm-ascend/pull/20205"
  - title: "vLLM-Ascend #23831: Temporarily skipping DeepSeek draft tests"
    url: "https://github.com/vllm-project/vllm-ascend/pull/23831"
  - title: "TransferQueue #243: Cleaning up unready fields"
    url: "https://github.com/Ascend/TransferQueue/pull/243"
translated_on: "2026-12-03"
source_sha256: 5c67d11030172940b3ea1ee55cd8c19cbce05f1b34834c4d0e971f7fe625890f
lang: en
version_of: /en/2026/12/01/ai-daily-frontier-wait-gtp-capture/
alternate: /2026/12/01/ai-daily-frontier-wait-gtp-capture/v1/
---

**Two durations deserve separate attention today: how long a newly trained model waits before it can contribute to successor capability research, and how many steps a training job can reuse a graph after capturing it once.** The first is a policy experiment announced by Anthropic. The second concerns Megatron system measurements. The review window ran from 05:31 November 30 to 05:31 December 1, Beijing time. Open-source times denote merges, and experiment data come from the respective contributors.

## 1. Anthropic sets a 14-day wait before a new model can work on successor capabilities

**Made public November 30.** In [Dario Amodei’s article](https://darioamodei.com/post/we-must-pace-the-frontier-part-2), Anthropic says it will try withholding each newly trained frontier-advancing model from research to improve future model capabilities for 14 days after training finishes. Once a model is cleared for internal use, safety and alignment work can use it earlier. The article separately says pretraining of the next-generation model moved from the planned November start to January, a delay of at least six weeks, to raise weight-security and alignment standards. These are two decisions. The 14 days do not set an external release date or put proposed regulation into force. A [November 30 Reuters report](https://www.reuters.com/business/anthropic-adopt-waiting-period-before-using-frontier-ai-improve-future-ai-models-2026-11-30/) confirms the article was public. The notable change is that capability admission is becoming an explicit training-roadmap constraint beyond prerelease evaluation.

## 2. Megatron keeps 89,775 nodes while cutting initial graph construction from 86.86 to 8.99 seconds

**November 30, 10:59.** During full-iteration CUDA Graph capture, [Megatron-LM #9746](https://github.com/NVIDIA/Megatron-LM/pull/9746) submits GTP weight all-gather and ordinary gradient reduce-scatter directly to the GTP stream. Events still enforce completion dependencies, and the stream use of temporary gradient inputs is recorded to protect their lifetimes. Eager execution, partial capture, and the special deferred FP32 accumulation path do not take the same change. A single paired proxy experiment on eight GB300s with GA64 used early experimental source including #9237. Rank 4’s graph node count stayed constant, dependency edges fell **from 26.88 million to 113,500**, and instantiation fell **from 66.20 to 0.214 seconds**. A separate one-off steady-state trial gave **1,280.32 versus 1,280.12 TFLOP/s/GPU**. Capture time at production size GBS15360 is still unmeasured. Training-cycle estimates should account for capture and the number of steps that amortize it separately. The 9.66× figure does not measure training speedup.

## 3. Ascend sparse attention precomputes KV addresses for the same Top-k

**November 30, 13:34.** On the applicable 528-byte FP8 NoPE KV path for A5, [vLLM-Ascend #22467](https://github.com/vllm-project/vllm-ascend/pull/22467) separates **logical token index → page table and in-page offset → 64-bit address table → sparse read**. Gather avoids repeated address resolution and Top-k remains unchanged. The address table alone needs **512 KiB of temporary space** for 32 rows × 2,048 entries. In an early A5 build, isolated operator latency fell about **22%** at 32 rows and only **0.01%–1.05%** at one row. In an eight-card colocated synthetic serving test with GLM-5.3-Flash W4A4, FP8 KV, and MTP5, batch output throughput rose **from 296.84 to 314.43 tok/s**. Prefix hit rates matched across four runs and TTFT was inconsistent. The final upstream operator received a separate correctness regression. [SGLang #52774](https://github.com/sgl-project/sglang/pull/52774), merged at **14:53**, adds reads for a similar compact KV format. It does not establish use of the same addressing optimization or provide directly comparable serving throughput.

## 4. RL draft models can update separately, and verification belongs before target-model correction

**November 30, 09:18.** [vLLM-Ascend #20205](https://github.com/vllm-project/vllm-ascend/pull/20205) enables an independent HCCL session for draft-weight updates that cannot overlap a target-model update session. An early test revision alternated **draft D1 → target T1 → draft D2** updates, compared each with the corresponding cold load, and checked the draft candidates before target acceptance. Checking final outputs alone may miss a draft still using old weights. [#23831](https://github.com/vllm-project/vllm-ascend/pull/23831), merged at **14:47**, temporarily skips the DeepSeek MTP/DSpark test group after post-merge CI failures. It leaves the production code in place. Current coverage and historical hardware validation are separate. Neither merge provides a rollout throughput or acceptance-length gain.

## 5. TransferQueue separates fields a reader can see from fields cleanup must delete

**November 30, 10:34.** [TransferQueue #243](https://github.com/Ascend/TransferQueue/pull/243) makes the Python and Rust controllers return complete deletion metadata for each partition when entering cleanup state. This includes fields already stored but not marked ready for readers. The client first deletes the actual payload, then frees the index. It skips storage deletion only when the controller confirms a tag-only row. The author reports passing 24 real Mooncake TCP cleanup cases. In asynchronous rollout, filtering the read path to available fields makes sense. Reusing that view for cleanup can leave orphan payloads from partially written trajectories. This change has no measured write bandwidth or training throughput result.
