---
title: "AI Daily: H200 long-session verification gets 30% faster, Rubin cuts the MTP gradient copy to 22 μs"
date: 2026-12-21T05:30:00+08:00
summary: "Also: Muse at 4 bits on an RTX 4090, a P/D metadata-loss fix, on-demand Codex context, and vLLM CPU cache finalization under full occupancy."
last_modified_at: "2026-12-22"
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
permalink: /en/2026/12/21/ai-daily-hopper-rubin-muse-kv/
translated_on: "2026-12-22"
source_sha256: "9308553809aacba8fa9c0e984b585e24836a89875309a5b1dc988f25441e55bf"
---

This issue covers December 20, 05:30 to December 21, 05:30 Beijing time. Times are when each PR was merged or published.

## 1. DeepSeek-V4.1-Flash on H200: a 30% gain from a bundle of changes

**Merged 02:58 on the 21st.** [SGLang #59930](https://github.com/sgl-project/sglang/pull/59930) lifts output throughput on 8×H200 with 200 synthetic long sessions from **8,534.27** on SGLang main to **11,415.27 tok/s**. The changes span the indexer, mHC, the MoE backend and Engram placement. The final step—moving Engram onto the GPU—adds only about **0.59%** over CPU Engram at the same schedule; most of the gain comes earlier. The load uses fixed output lengths, and the setup needs the newer DeepGEMM build the PR specifies.

## 2. Rubin: contiguous copies for the two MTP gradient halves

**Merged 01:21 on the 21st.** [Megatron-LM #9525](https://github.com/NVIDIA/Megatron-LM/pull/9525) keeps the forward concatenation but copies each gradient half into a contiguous layout in backward. On Vera Rubin with BF16, 4,096 rows and 7,168 columns per half, the author measures **153.9 → 22.2 μs per microbatch**. Reads and writes total about 235 MB, an effective byte rate near 10.6 TB/s. That speed rides on Rubin's memory bandwidth, so the gain on H100 will be considerably smaller. The figure covers this copy alone.

## 3. Muse on an RTX 4090: 4-bit weights work, speculation depends on concurrency

**Recipe merged 21:48 on the 20th.** [vLLM #75957](https://github.com/vllm-project/vllm/pull/75957) runs a 24 GB RTX 4090 through Marlin W4A16 kernels rather than native NVFP4 Tensor Cores. In the author's MT-Bench throughput test, DFlash2 raises concurrency 1 from **50.7 to 121.2 output tok/s** but drops concurrency 16 from **616.8 to 414.6**. The takeaway is simple: turn speculation on for a single user, off for multi-user serving, and keep two configs.

## 4. P/D disaggregation: a retried transfer needs a fresh room

**Merged 14:25 on the 20th.** [SGLang #59821](https://github.com/sgl-project/sglang/pull/59821) fixes what happens after a Decode retraction and prefix recompute: the late-message filter for the old room could also discard the new request's metadata. The fix allocates a new room on retry while keeping the request and route unchanged. In two regression cases on 2×B300, Qwen2.5-1.5B and Mooncake TCP, the baseline stopped after 8 and 4 tokens; the fix completes 512 each. A dual-GPU RDMA CI job was added too. This is a correctness fix.

## 5. Codex: show the context index first, fetch content on demand

**Merged 12:46 and 17:17 on the 20th.** [Codex #69530](https://github.com/openai/codex/pull/69530) adds an optional keyed context lookup, and [#69573](https://github.com/openai/codex/pull/69573) lets per-model config decide which keys stay pre-injected. Rarely used context no longer has to ride along every turn; the cost is an extra tool round trip when the model reads it often. The PRs don't yet report token savings or latency.

## 6. vLLM CPU KV offload: finish finalization even when the cache is full

**Merged 20:44 on the 20th.** [vLLM #75956](https://github.com/vllm-project/vllm/pull/75956) handles repeated retries when protected prefixes fill the cache: draining exits only when no transfer is in flight and no slot is free, then invalidate or retain runs as normal. In the author's single-H200 small-model test, repeat hits after invalidate fall from **4,096 to 0 tokens** while the no-hint control stays at 4,096, confirming the invalidation path works.
