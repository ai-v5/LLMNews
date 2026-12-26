---
layout: post
permalink: /en/2026/12/01/ai-daily-frontier-wait-gtp-capture/
title: "AI Daily: Anthropic Sets a 14-Day Wait for Recursive Self-Improvement, Megatron Cuts Initial Graph Capture to 8.99 s"
date: 2026-12-01T05:31:00+08:00
last_modified_at: "2026-12-22"
summary: "Anthropic pilots a 14-day wait before new frontier models can assist successor capability research, while Megatron cuts GTP initial graph capture from 86.86 s to 8.99 s on eight GB300s. Other updates cover Ascend sparse KV address precomputation, independent RL draft-weight refreshes, and TransferQueue cleanup."
section: daily
label: "AI systems daily"
tags: ["Training", "Megatron", "Inference", "Ascend", "Agentic RL"]
demo: false
sources:
  - title: "Dario Amodei: We Must Pace the Frontier, Part 2"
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
translated_on: "2026-12-22"
source_sha256: "f38e6747ed87f5e38c6de10ed21969209667084903671043e7dc114d68b3df63"
---

Two clocks in today's five updates belong in separate columns: how long a newly trained model waits before joining successor capability research, and how many training steps can amortize the tens of seconds spent building a CUDA Graph. The first is a policy pilot from Anthropic; the second is a graph-capture change in Megatron-LM. The remaining three items cover Ascend sparse KV addressing, RL draft-weight refreshes, and asynchronous sample cleanup.

Coverage window: 05:31 November 30 to 05:31 December 1, Beijing time. Open-source timestamps mark PR merges, and performance numbers come from each PR contributor's experiment reports.

## 1. Anthropic sets a 14-day internal wait for new models

On November 30, [Dario Amodei published a post](https://darioamodei.com/post/we-must-pace-the-frontier-part-2) announcing two separate decisions, and [Reuters reported the same day](https://www.reuters.com/business/anthropic-adopt-waiting-period-before-using-frontier-ai-improve-future-ai-models-2026-11-30/) confirming the post was public. First, Anthropic is piloting a 14-day wait after finishing training on any frontier-advancing model before using it in research aimed at improving future model capabilities; once cleared for internal use, safety and alignment work can proceed earlier. Second, to raise weight-security and alignment standards, pretraining for the next-generation model has moved from its planned November start to January—a delay of at least six weeks.

The two decisions are independent. The 14-day pause is an experimental internal waiting period governing when a model can contribute to successor capability work, separate from external release dates or whether proposed regulation has taken effect. Safety gates used to sit mostly at prerelease evaluation; capability admission is now an explicit constraint written into the training roadmap.

## 2. Megatron keeps 89,775 graph nodes and cuts initial capture from 86.86 to 8.99 s

[Megatron-LM #9746](https://github.com/NVIDIA/Megatron-LM/pull/9746) merged at 10:59 on November 30. The change applies solely to full-iteration CUDA Graph capture: it submits GTP weight all-gather and ordinary gradient reduce-scatter directly to the GTP stream, keeps events for completion dependencies, and records stream usage for temporary gradient inputs to protect their lifetimes. Eager execution, partial capture, and the special deferred FP32 accumulation branch stay on their existing paths.

The PR includes a single paired proxy experiment run on eight GB300s at GA64 using early experimental source containing #9237. On rank 4, the graph stayed at 89,775 nodes while dependency edges fell from 26.88 million to 113,500—the graph itself did not shrink, only the dependency web simplified drastically. Instantiation dropped from 66.20 s to 0.214 s, bringing total initial capture from 86.86 s down to 8.99 s (9.66x). A separate one-off steady-state run measured 1,280.32 to 1,280.12 TFLOP/s/GPU, effectively flat.

That 9.66x applies to cold-start graph capture, not overall training speed. When budgeting a training schedule, I would track capture time separately from the step count that amortizes it. Capture time at production size GBS15360 still needs to be measured.

## 3. Ascend sparse attention precomputes KV addresses for the same Top-k

[vLLM-Ascend #22467](https://github.com/vllm-project/vllm-ascend/pull/22467) merged at 13:34 on November 30. On the applicable 528-byte FP8 NoPE KV path for A5, it breaks addressing out ahead of reading: logical token index → page table and in-page offset → 64-bit address table → sparse read. Top-k stays identical, and gather stops re-resolving addresses repeatedly. The tradeoff is explicit: a 32-row × 2,048-entry address table takes 512 KiB of temporary space.

The speedup skews heavily toward multi-row batches. In an early A5 build, isolated operator latency dropped about 22% at 32 rows, versus only 0.01%–1.05% for a single row. In an eight-card colocated synthetic serving test with GLM-5.3-Flash W4A4, FP8 KV, and MTP5, batch output throughput climbed from 296.84 to 314.43 tok/s; prefix hit rates matched across four runs while TTFT fluctuated inconsistently, so anyone deploying it should benchmark first-token latency alongside throughput. The final upstream operator also went through a separate correctness regression.

Later that day at 14:53, [SGLang #52774](https://github.com/sgl-project/sglang/pull/52774) merged read support for the same compact KV layout (zero RoPE dimension). The PR focuses on adding reads; there is no information confirming whether it adopts the same precomputed addressing scheme, and no directly comparable serving throughput figures are included.

## 4. RL draft models refresh independently, verified before target correction

At 09:18 on November 30, [vLLM-Ascend #20205](https://github.com/vllm-project/vllm-ascend/pull/20205) opened a dedicated HCCL session for draft-weight updates, constrained to run serially without overlapping target-model updates. An early test revision alternated draft D1 → target T1 → draft D2 updates, compared each stage against a matching cold load, and checked draft candidates before target acceptance. That checkpoint sits in the right place: look only at final outputs and target-model correction can mask a draft still running stale weights.

Hours later at 14:47, [#23831](https://github.com/vllm-project/vllm-ascend/pull/23831) temporarily skipped the DeepSeek MTP/DSpark test group after post-merge CI failures while keeping production code intact. If you are tracking this path, keep current CI coverage separate from historical hardware validation. Neither PR includes rollout throughput or acceptance-length figures.

## 5. TransferQueue splits reader visibility from cleanup metadata

[TransferQueue #243](https://github.com/Ascend/TransferQueue/pull/243) merged at 10:34 on November 30. When entering cleanup state, both the Python and Rust controllers now return full deletion metadata for each partition—including fields already written to storage but not yet marked ready for readers. Clients delete actual payloads first and release the index afterward, skipping storage deletion only when the controller confirms a tag-only row. The author reports all 24 real Mooncake TCP cleanup cases passing.

This is an easy boundary bug to hit in asynchronous rollout. Exposing only available fields on the read path makes sense, but reusing that same view for cleanup leaves orphan payloads behind whenever a trajectory is only partially written. The fix targets cleanup correctness; no write-bandwidth or training-throughput figures accompany the PR.
