---
title: "AI Daily: A GLM Path for Rubin, GPU Kernel Tracing and Seedance Flash API Access"
permalink: /en/2026/11/16/ai-daily-rubin-kernel-traces-seedance/
date: 2026-11-16T05:30:00+08:00
summary: "TensorRT-LLM adds a high-throughput GLM-5.2 path on Rubin, and SGLang records events inside kernels. Also covered: DeepSeek optimizations on ROCm, llama.cpp, AutoGPT and a video API."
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
translated_on: '2026-12-26'
source_sha256: 2e01d16b52b0eef68ef3e0b91bcee43fd94b3767b5cf4ac9c21307345a12b99f
editorial_version: v2
last_modified_at: '2026-12-26'
---


This issue covers the 24 hours ending at 05:36 Beijing time on November 16, 2026. Repository updates are dated by mainline merge time, software by public release time, and documentation updates are labeled separately. Merged code may precede a stable package. Author measurements are distinguished from independent replication.

## 1. TensorRT-LLM adds a high-throughput GLM-5.2 path for Rubin

**What happened.** At 12:20 Beijing time on November 15, TensorRT-LLM merged a specialized high-throughput Rubin implementation for GLM-5.2 NVFP4. The PR lists 28-, 32- and 36-GPU configurations, with TP4/EP4 prefill instances and TP16/EP16 decode instances, attention DP, NVFP4 KV cache and MTP. Beyond configuration files, the patch modifies model loading and execution paths for attention, MoE, and speculative decoding. [Merge record](https://github.com/NVIDIA/TensorRT-LLM/pull/21585)

**Why it matters.** A high-throughput design must set parallel groups for P/D, KV representation and speculative length together. This merge delivers a specialized path. Performance validation depends on an unmerged [Mooncake experiment draft](https://github.com/NVIDIA/TensorRT-LLM/pull/21586) and fixes the number of accepted draft tokens. Throughput with actual free sampling still requires measurement.

## 2. vLLM swaps two DeepSeek-V4.1-Flash operator paths on ROCm

These two optimizations attack different costs, so look at them together to see what actually reaches end-to-end performance. At 09:46 Beijing time on November 15, vLLM merged an AITER FlyDSL MXFP8 GEMM path for MI355X. In the author's weighted offline timings, prefill time for the measured dense GEMM dropped from 189.8 to 106.7 ms/step—a direct cut in compute time. Later that day at 20:56, vLLM merged a gfx950 change collapsing an mHC boundary from two Triton launches into a single HIP Mega-MHC launch. The single-boundary microbenchmark sped up by 16%–41%, while three serving runs per configuration showed no net gain above run-to-run noise. [MXFP8 PR](https://github.com/vllm-project/vllm/pull/67377) · [Mega-MHC PR](https://github.com/vllm-project/vllm/pull/65992)

**Why it matters.** Changes to the same model can reduce computation and launch overhead separately. Their percentages cannot be added or the fastest local gain applied to the whole machine. The next comparison is end-to-end throughput, interactive speed and memory with matched weights, context and concurrency.

## 3. SGLang exports in-kernel GPU stalls as a timeline

Total runtime only points at a slow kernel; finding which phase stalls after launch takes events from inside the kernel. At 00:41 Beijing time on November 16, SGLang merged debug tracing for JIT kernels. It marks stages within warps, tracks resident warps and thread-block turnover, and exports traces to Perfetto. There are two backends: NVIDIA IKET (requiring optional components and supported hardware) and in-kernel clock reads. [SGLang #50374](https://github.com/sgl-project/sglang/pull/50374)

**Why it matters.** Total elapsed time identifies a slow kernel. Internal events can show which phase waits after launch. Instrumentation perturbs execution. The author measured IKET overhead of about 0.5%–10% depending on settings. Use it to diagnose, then measure final performance with tracing disabled.

## 4. llama.cpp adds DFlash2 for Ripple and two local speech-to-text models

At 19:36 Beijing time on November 15, llama.cpp merged DFlash2 speculative decoding for Ricursive Ripple-65B-Preview. At 04:25 on November 16, its multimodal module added Boson Higgs Audio v3 STT and Microsoft's VibeVoice-ASR-HF. These are inference-engine integrations, separate from the models' initial releases. [DFlash2 merge](https://github.com/ggml-org/llama.cpp/pull/31904) · [Speech transcription merge](https://github.com/ggml-org/llama.cpp/pull/32329)

**Why it matters.** Consumer devices can speed generation by using an auxiliary model to propose drafts for a target model to verify, alongside options such as lower precision. The DFlash2 PR reports 11.9 to 36.5 token/s on an M5 Max with specific GGUF quantization, temperature 0, and a single stream. Acceptance depends on configuration and task, so these results do not guarantee speed at higher concurrency, longer prompts or on other devices. Speech support adds local transcription options. Their quality and real-time performance were not evaluated here.

## 5. AutoGPT Platform adds a local PC execution target

At 16:59 Beijing time on November 15, AutoGPT released Platform beta v0.11.3 with a remote Local PC execution target, native mobile service foundations, and scheduling fixes. The notes say several privately reported issues were fixed and advisories would follow deployment of production fixes. The notes available at review time do not establish issue details or severity. [Official release](https://github.com/Significant-Gravitas/AutoGPT/releases/tag/autogpt-platform-beta-v0.11.3)

Once workflows leave hosted sandboxes for personal machines, execution location, file permissions, and audit logs become mandatory deployment items. Mobile service foundations do not establish that a complete client is available to every user.

## 6. BytePlus adds API docs for Dreamina Seedance 2.5 Flash

**What happened.** BytePlus documentation marked updated November 15 lists `dreamina-seedance-2-5-flash-261115`, supporting text-to-video, first and last frames, multimodal references, editing and extension. Specifications list 480p/720p and 4–30 seconds. The page does not give a time zone for the update. We record a product documentation change, without establishing initial model announcement time or verifying immediate account access. [Official tutorial](https://docs.byteplus.com/en/docs/ModelArk/seedance-2-5) · [Official model catalog](https://ai.byteplus.com/ark/region%3Aap-southeast-1/docs/model-list)

**Why it matters.** Explicit interfaces for reference material, edits and extensions reveal more about production integration than the model name alone. Flash differs from the full model in resolution and feature scope. Before switching, run both on the same inputs and compare elapsed time, availability, and rework count.
