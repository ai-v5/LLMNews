---
title: "AI Daily: Duo Opens Its Duplex Interaction Model, ggml 1.0 Ships, and Weight Forensics Gets Public Code"
permalink: /en/2026/11/14/ai-daily-duo-ggml-forensics/v1/
date: 2026-11-14T05:36:00+08:00
summary: "Three developments: Duo releases models and streaming deployment branches, ggml 1.0 brings backend optimizations and compatibility changes, and two public codebases make weight-forensics claims easier to check while leaving the full training hardware unknown."
section: daily
label: "AI news"
tags: [multimodal, open source, inference systems, model forensics]
demo: false
sources:
  - title: "inclusionAI/Duo"
    url: "https://github.com/inclusionAI/Duo"
  - title: "ggml v1.0.0"
    url: "https://github.com/ggml-org/ggml/releases/tag/v1.0.0"
  - title: "checkpoint-forensics"
    url: "https://github.com/macrogrants/checkpoint-forensics"
  - title: "checkpoint-forensics-repro"
    url: "https://github.com/peterjliu/checkpoint-forensics-repro"
translated_on: "2026-12-03"
source_sha256: 160388b568076198c4fa351b70e17a3864b08559b5a2f56725edfe42c40491b1
layout: post
lang: en
version_of: /en/2026/11/14/ai-daily-duo-ggml-forensics/
alternate: /2026/11/14/ai-daily-duo-ggml-forensics/v1/
---

The reporting cutoff was **05:36 Beijing time on November 14, 2026 (21:36 UTC on November 13)**. The preceding 24-hour window yielded three substantive changes with verifiable original publication times.

## 1. Duo releases models and deployment code for an AI that can respond while listening and watching

**What happened.** inclusionAI released Duo. The project aims to move beyond turn-taking in which the user finishes before the model answers. Duo continuously receives sound and images while deciding whether to respond, and supports interruptions during conversations.

The release goes beyond a demo. Its repository lists Duo 1.0 base, distilled, and quantized weights, and 1.2 base weights. The main branch provides the offline research workflow, with separate vLLM-Omni and SGLang-Omni streaming deployment branches. Its first commit was **November 13 at 09:13:02 UTC, or 17:13:02 Beijing time**. The README changelog also specifies November 13. [Original repository](https://github.com/inclusionAI/Duo)

**Why it matters.** Natural audio and video interaction depends on timing as well as response speed. A model must decide when to speak, when to keep listening, and how new input should affect what it says next while speaking. Duo assigns interaction intent to Intent and media generation to Realization, using a shared timeline to constrain information flow. This builds toward a continuously interactive system beyond attaching speech synthesis to a chatbot.

**Limits.** The team calls the current version a research preview. The offline reference workflow still passes through ASR text, and the README lists more direct visual interaction for a future version. Public deployment branches do not establish low latency across all hardware and concurrency levels. We did not measure latency or successful interruptions.

## 2. ggml 1.0 brings performance improvements and compatibility changes

**What happened.** ggml released **v1.0.0** on GitHub at **08:34:21 UTC on November 13, or 16:34:21 Beijing time**.

The release gathers improvements across backends, including few-row quantized matrix multiplication and fused computations on CUDA, fused MoE routing on Metal, prefill FlashAttention on Vulkan, and work on SYCL, OpenCL, WebGPU, and Hexagon. The core scheduler also avoids uploading inputs never actually read. [Official release notes](https://github.com/ggml-org/ggml/releases/tag/v1.0.0)

**Why it matters.** Local inference often speeds up by moving fewer bytes, launching fewer small operations, and selecting an appropriate implementation on each device. ggml packages those details in a reusable low-level library.

**Upgrade notes.** The release removes obsolete public APIs and the old `DIAG_MASK` operation, and updates the RPC protocol to reject incompatible peers. Projects depending on old interfaces, maintaining their own backends, or using remote inference nodes should check interfaces and both endpoint versions. Gains vary by model. The release packages work merged over time, so the listed changes did not all originate today.

## 3. Two public codebases make model-weight forensics open to inspection

**What happened.** The authors' code associated with Will DePue's report and Peter J. Liu's independent reproduction repository are now publicly readable.

- Authors' repository, first commit: **November 13, 05:52:03 UTC, 13:52:03 Beijing time**.
- Independent reproduction, first commit: **November 12, 23:20:02 UTC, November 13, 07:20:02 Beijing time**.

The authors provide sampled weight rows from several models, pinned versions and hash checks, CPU replay, and GPU inspection scripts. The independent work uses CPU simulation of the arrangement of random values in tensors and reports several layout matches and partial seed searches. [Authors' code](https://github.com/macrogrants/checkpoint-forensics) · [Independent reproduction](https://github.com/peterjliu/checkpoint-forensics-repro)

**The method in brief.** Some weights may retain random values from initialization. The values and their positions in a tensor can test compatibility with a particular initialization implementation.

**Why it matters.** Public code turns the debate into specific questions. Where did the samples come from? Is the version pinned? Does the match survive a different seed? Could another layout explain it? These tests are more informative than a high correlation coefficient alone.

**Evidence limits.** Neither repository reproduces every conclusion of the report. The authors explicitly say initial-weight clues do not locate subsequent training. The independent repository did not verify hardware model mapping, NVIDIA/AMD numerical differences, GPU counts, or cost. **A match to an initialization pattern does not establish the hardware used throughout training.** We checked public materials and code descriptions, without redownloading models or running the complete experiments. See [our explainer]({{ '/en/2026/11/13/checkpoint-forensics-hardware-attribution/' | relative_url }}) for methods and limitations.

## What connects today's developments

All three make visible results easier to examine. Duo provides an interactive model and a deployment path. ggml packages low-level improvements into a release users can install. Public code now allows independent scrutiny of weight forensics.

For users, the practical questions are **whether the materials are complete, whether the conditions are clear, and whether the result holds in a different environment**.

### Checking publication dates

We distinguish an aggregator's indexing date from the original release. For example, the [official Gemini 4 Hydrogen page](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-4-hydrogen/) was published November 12 at 18:00 UTC. The [Inkling 2 Small weights upload commit](https://huggingface.co/thinkingmachines/Inkling-2-Small/commit/78cb6c0ef68e1f089b77e78cfd94783d05b5c41b) landed the same day at 19:53. Both preceded this window and are excluded from today's releases.
