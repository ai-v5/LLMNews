---
title: "AI Daily: Faster long-session verification on H200 and a shorter MTP copy on Rubin"
date: 2026-12-21T05:30:00+08:00
summary: "Plus Muse on an RTX 4090, P/D recovery, deferred Codex context, and vLLM CPU cache finalization."
section: daily
label: "AI News"
tags: [Inference, Training, SGLang, Megatron, vLLM]
demo: false
sources:
  - title: "SGLang #59930"
    url: "https://github.com/sgl-project/sglang/pull/59930"
  - title: "Megatron-LM #9525"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/9525"
  - title: "vLLM #75957"
    url: "https://github.com/vllm-project/vllm/pull/75957"
  - title: "SGLang #59821"
    url: "https://github.com/sgl-project/sglang/pull/59821"
  - title: "Codex #69530"
    url: "https://github.com/openai/codex/pull/69530"
  - title: "Codex #69573"
    url: "https://github.com/openai/codex/pull/69573"
  - title: "vLLM #75956"
    url: "https://github.com/vllm-project/vllm/pull/75956"
permalink: /en/2026/12/21/ai-daily-hopper-rubin-muse-kv/v1/
translated_on: "2026-12-21"
source_sha256: 85c1ab5fb7fe190cbf809fb96c079d7733b37e846a99ce0be84b51a458ff8d22
layout: post
lang: en
version_of: /en/2026/12/21/ai-daily-hopper-rubin-muse-kv/
alternate: /2026/12/21/ai-daily-hopper-rubin-muse-kv/v1/
---

Coverage: December 20 05:30 to December 21 05:30, Beijing time. Times below refer to public merges or proposals. Performance figures are contributor measurements, not independent reproductions.

## 1. H200: Several changes speed up DeepSeek-V4.1-Flash

**December 21, 02:58, merged.** [SGLang #59930](https://github.com/sgl-project/sglang/pull/59930) moved same-topology SGLang throughput from **8,534.27** to **11,415.27 output tok/s** on eight H200s with 200 synthetic long sessions. The bundle changes the indexer, mHC, MoE backend, and Engram placement or settings. Its fastest GPU Engram arm was only **0.59%** ahead of CPU Engram at the same schedule. Fixed-output load is not agent task throughput, and the stock image does not supply the new DeepGEMM API.

## 2. Rubin: Copy the two MTP gradient halves into contiguous layouts

**December 21, 01:21, merged.** [Megatron-LM #9525](https://github.com/NVIDIA/Megatron-LM/pull/9525) keeps concatenation in forward and makes each gradient half contiguous in backward. The author repeated the Vera Rubin measurement at BF16, 4,096 rows and 7,168 columns per half: **153.9→22.2 μs per microbatch**. Reading and writing both halves accounts for about 235 MB, or 10.6 TB/s of effective data movement. Hardware bandwidth makes this non-portable to H100; it is a copy time, not step time or MFU.

## 3. RTX 4090: Muse runs with 4-bit weights, but speculation depends on concurrency

**December 20, 21:48, recipe merged.** [vLLM #75957](https://github.com/vllm-project/vllm/pull/75957) uses Marlin W4A16 on a 24 GB RTX 4090, not native NVFP4 Tensor Core compute. On the contributor's MT-Bench throughput test, DFlash2 changed concurrency-one throughput from **50.7 to 121.2 output tok/s**, but at concurrency 16 it went from **616.8 to 414.6**. This is a new recipe for an existing model, not a launch, output-quality result or tail-latency result.

## 4. P/D: A restarted transfer needs a fresh room

**December 20, 14:25, merged.** [SGLang #59821](https://github.com/sgl-project/sglang/pull/59821) fixes recompute after Decode retracts a request: a filter for late messages from the old room could discard fresh metadata. The new room preserves request identity and routing. Two regression tests with two B300s, Qwen2.5-1.5B and Mooncake TCP went from 8 and 4 output tokens to 512 each. Separate two-GPU RDMA CI exercised the cases. No throughput test.

## 5. Codex: Show context keys first and fetch values on demand

**December 20, 12:46 and 17:17, merged.** [Codex #69530](https://github.com/openai/codex/pull/69530) adds an opt-in getter, and [#69573](https://github.com/openai/codex/pull/69573) lets a model configuration keep selected keys eager. Rarely used context can move out of the fixed prompt, but frequent fetches can add tool round trips. There are no public token savings, latency results or evidence of default product rollout.

## 6. CPU KV offload: Finalize the request even if the cache is full

**December 20, 20:44, merged.** [vLLM #75956](https://github.com/vllm-project/vllm/pull/75956) stops retrying an offload drain when protected prefixes fill every usable slot and no transfer remains in flight, allowing invalidate or retain to run. In a small-model single-H200 check, replay hit **4,096→0 cached tokens** after invalidate, while the no-hint arm stayed at 4,096. This validates CPU cache state, not SSD or bandwidth.
