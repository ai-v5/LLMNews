---
title: "AI Daily: A GLM-5.2 Path for Rubin, GPU Kernel Tracing, and Seedance Flash API"
permalink: /en/2026/11/16/ai-daily-rubin-kernel-traces-seedance/
date: 2026-11-16T05:30:00+08:00
summary: "TensorRT-LLM merges a high-throughput GLM-5.2 path for Rubin, and SGLang adds in-kernel event tracing. Also covered: DeepSeek on ROCm, llama.cpp, AutoGPT, and a video API update."
last_modified_at: "2026-12-22"
section: daily
label: "AI news"
tags: [Inference Systems, Agents, Multimodal, Open Source]
demo: false
sources:
  - title: "TensorRT-LLM #21585"
    url: "https://github.com/NVIDIA/TensorRT-LLM/pull/21585"
  - title: "vLLM #67377: ROCm MXFP8 path"
    url: "https://github.com/vllm-project/vllm/pull/67377"
  - title: "SGLang #50374"
    url: "https://github.com/sgl-project/sglang/pull/50374"
  - title: "llama.cpp #31904"
    url: "https://github.com/ggml-org/llama.cpp/pull/31904"
  - title: "AutoGPT Platform beta v0.11.3"
    url: "https://github.com/Significant-Gravitas/AutoGPT/releases/tag/autogpt-platform-beta-v0.11.3"
  - title: "BytePlus ModelArk: Dreamina Seedance 2.5 family"
    url: "https://docs.byteplus.com/en/docs/ModelArk/seedance-2-5"
translated_on: "2026-12-22"
source_sha256: "752a41255525f73c11b10a0f42e0c185d5ba2d604fc242b777a22fb1c27b21dd"
---

This issue covers the 24 hours ending at 05:36 Beijing time on November 16, 2026. Repository updates are dated by mainline merge time, software by public release time, and documentation updates are labeled separately. All performance numbers come from the respective PR authors.

## 1. TensorRT-LLM adds a high-throughput GLM-5.2 path for Rubin

High-throughput inference requires setting prefill and decode (P/D) parallel groups, KV cache representation, and speculative length together. At 12:20 Beijing time on November 15, TensorRT-LLM merged a dedicated Rubin implementation for GLM-5.2 NVFP4 covering 28-, 32-, and 36-GPU topologies: TP4/EP4 for prefill instances and TP16/EP16 for decode instances, paired with attention DP, NVFP4 KV cache, and MTP. Beyond configuration files, the patch modifies model loading and execution paths for attention, MoE, and speculative decoding. [Merge record](https://github.com/NVIDIA/TensorRT-LLM/pull/21585)

Two premises govern the numbers in this PR: performance validation still relies on an unmerged [Mooncake experiment draft](https://github.com/NVIDIA/TensorRT-LLM/pull/21586), and the number of accepted draft tokens is fixed. Before relying on it for production throughput, benchmark it with free sampling.

## 2. vLLM swaps two DeepSeek-V4.1-Flash operator paths on ROCm

These two optimizations attack different costs, so look at them together to see what actually reaches end-to-end performance. At 09:46 Beijing time on November 15, vLLM merged an AITER FlyDSL MXFP8 GEMM path for MI355X. In the author's weighted offline timings, prefill time for the measured dense GEMM dropped from 189.8 to 106.7 ms/step—a direct cut in compute time. Later that day at 20:56, vLLM merged a gfx950 change collapsing an mHC boundary from two Triton launches into a single HIP Mega-MHC launch. The single-boundary microbenchmark sped up by 16%–41%, while three serving runs per configuration showed no net gain above run-to-run noise. [MXFP8 PR](https://github.com/vllm-project/vllm/pull/67377) · [Mega-MHC PR](https://github.com/vllm-project/vllm/pull/65992)

Launch overhead shaved off a microbenchmark fades easily inside a full serving pipeline, and it sits in a separate bucket from GEMM compute savings. I would compare both changes end to end under matched weights, context length, and concurrency, watching throughput, interactive speed, and memory.

## 3. SGLang exports in-kernel GPU stalls as a timeline

Total runtime only points at a slow kernel; finding which phase stalls after launch takes events from inside the kernel. At 00:41 Beijing time on November 16, SGLang merged debug tracing for JIT kernels. It marks stages within warps, tracks resident warps and thread-block turnover, and exports traces to Perfetto. There are two backends: NVIDIA IKET (requiring optional components and supported hardware) and in-kernel clock reads. [SGLang #50374](https://github.com/sgl-project/sglang/pull/50374)

Instrumentation perturbs execution—the author measured IKET overhead at 0.5%–10%, depending on settings. Turn it on to isolate stalls, then switch it off before recording final numbers.

## 4. llama.cpp adds DFlash2 for Ripple and two local speech-to-text models

Lower precision isn't the only lever for speeding up consumer hardware; an auxiliary draft model verified by the target model works too. At 19:36 Beijing time on November 15, llama.cpp merged DFlash2 speculative decoding for Ricursive Ripple-65B-Preview. At 04:25 on November 16, its multimodal module added Boson Higgs Audio v3 STT and Microsoft's VibeVoice-ASR-HF, widening local transcription choices. Both merges are engine-side integrations. [DFlash2 merge](https://github.com/ggml-org/llama.cpp/pull/31904) · [Speech transcription merge](https://github.com/ggml-org/llama.cpp/pull/32329)

The DFlash2 PR reports 11.9 to 36.5 token/s on an M5 Max with specific GGUF quantization, temperature 0, and a single stream. Gains hinge on draft acceptance, which shifts with configuration and workload; those numbers cover zero-temperature single-stream runs, so higher concurrency, longer prompts, and other devices call for fresh measurements.

## 5. AutoGPT Platform adds a local PC execution target

Once workflows leave hosted sandboxes for personal machines, execution location, file permissions, and audit logs become mandatory deployment items. At 16:59 Beijing time on November 15, AutoGPT released Platform beta v0.11.3 with a remote Local PC execution target, native mobile service foundations, and scheduling fixes. The release notes also mention fixes for several privately reported issues, with advisories due after production fixes roll out; details and severity will follow then. [Official release](https://github.com/Significant-Gravitas/AutoGPT/releases/tag/autogpt-platform-beta-v0.11.3)

On mobile, this release lays native service foundations while the full client has yet to open to all users. When evaluating local execution, I would lock down those permission and audit boundaries first.

## 6. BytePlus adds API docs for Dreamina Seedance 2.5 Flash

To tell whether a video model fits production, explicit interfaces for references, editing, and extension matter far more than the model name. A BytePlus documentation update dated November 15 (no time zone given) lists `dreamina-seedance-2-5-flash-261115`, covering text-to-video, first and last frames, multimodal references, editing, and extension, with specs of 480p/720p and 4–30 seconds. [Official tutorial](https://docs.byteplus.com/en/docs/ModelArk/seedance-2-5) · [Official model catalog](https://ai.byteplus.com/ark/region%3Aap-southeast-1/docs/model-list)

Flash differs from the full model in resolution and feature scope. Before switching, run both on the same inputs and compare elapsed time, availability, and rework count.
