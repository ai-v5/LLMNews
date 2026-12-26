---
title: "AI Daily: Duo Open-Sources Its Duplex Model, ggml 1.0 Ships, and Weight Forensics Gets Inspectable Code"
permalink: /en/2026/11/14/ai-daily-duo-ggml-forensics/
date: 2026-11-14T05:36:00+08:00
summary: "Three updates: Duo releases weights and streaming deployment branches, ggml 1.0 bundles multi-backend optimizations with breaking interface changes, and two public codebases open weight forensics to inspection—covering initialization clues, while subsequent training hardware needs separate evidence."
last_modified_at: "2026-12-22"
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
translated_on: "2026-12-22"
source_sha256: "3579fec59f46f58ad4bf30dc7413bac9e3641594de95929f4dd6f2f449159446"
---

This issue covers the 24 hours ending at 05:36 Beijing time on November 14, 2026 (21:36 UTC on November 13). It tracks three items with verifiable original publication times and concrete engineering changes.

## 1. Duo open-sources a duplex interaction model and streaming deployment branches

inclusionAI has released [Duo](https://github.com/inclusionAI/Duo). The repository's first commit landed on November 13 at 09:13:02 UTC (17:13:02 Beijing time), and the README changelog carries the same date. The project pushes beyond turn-taking ("you finish, then I answer") so a model can take in continuous audio and video, decide when to speak, and handle mid-sentence interruptions.

There is more here than a demo. The repo lists Duo 1.0 base, distilled, and quantized weights alongside Duo 1.2 base weights. The main branch holds the offline research pipeline, paired with separate streaming deployment branches for vLLM-Omni and SGLang-Omni. Having usable weights and streaming entry points ready lowers the bar for teams that want to test integration directly.

Timing is the hardest part of natural audio and video duplexing: when to cut in, when to keep listening, and how incoming input should steer what the model says while it is already talking. Duo splits this into two pieces—Intent for interaction intent and Realization for media generation—coordinated along a shared timeline. That gets closer to a continuously running interactive system than bolting speech synthesis onto a chatbot.

The team marks this release as a research preview. Its offline reference workflow still routes through an ASR text stage, and the README puts more direct visual interaction in a later version. If you plan to take it live, I would grab those streaming branches and benchmark end-to-end latency and interruption success on your own target hardware and expected concurrency.

## 2. ggml 1.0 ships with multi-backend optimizations and breaking interface changes

ggml released [v1.0.0](https://github.com/ggml-org/ggml/releases/tag/v1.0.0) on GitHub on November 13 at 08:34:21 UTC (16:34:21 Beijing time).

The release pulls together improvements across several backend paths: few-row quantized matrix multiplication and fused computations on CUDA, fused MoE routing on Metal, prefill FlashAttention on Vulkan, plus updates for SYCL, OpenCL, WebGPU, and Hexagon. The core scheduler also skips uploading inputs that are never actually read. Local inference speedups usually come from unglamorous work like this—moving fewer bytes, launching fewer small computations, and routing each device to the right implementation. Putting those pieces inside a reusable low-level library keeps downstream projects from rebuilding them separately.

Check compatibility before upgrading. This release removes deprecated public APIs and the old `DIAG_MASK` operation, and changes the RPC protocol to reject incompatible peers. If you depend on legacy interfaces, maintain a custom backend, or run remote inference nodes, align both your API calls and your peer versions together. The release rolls up work merged over time, and real speedups depend on the model and backend you run, so benchmark your own primary models after upgrading.

## 3. Weight forensics gets two public codebases: from claims to inspectable code

Two public repositories now let anyone inspect the code behind the Will DePue weight-forensics report. The [authors' code](https://github.com/macrogrants/checkpoint-forensics) saw its first commit on November 13 at 05:52:03 UTC (13:52:03 Beijing time), and Peter J. Liu's [independent reproduction](https://github.com/peterjliu/checkpoint-forensics-repro) landed earlier, on November 12 at 23:20:02 UTC (November 13 at 07:20:02 Beijing time).

The core idea is straightforward: some model weights may still preserve random values from initialization. Both the values themselves and their positions inside a tensor can be checked against a particular initialization implementation.

Each repo covers a distinct angle. The authors ship sampled weight rows from several models, pinned revisions with hash checks, plus CPU replay and GPU inspection scripts. The independent reproduction simulates random-number placement in tensors on CPU and reports several layout matches alongside partial seed searches. Having code in the open shifts the discussion to concrete checks: where the samples came from, whether versions are pinned, whether a different seed still matches, and whether another layout explains the same data. That carries far more weight than quoting a single high correlation.

Both codebases draw a clear boundary around what they cover, touching only parts of the full report. The authors' repo tracks clues left in starting weights, while pinpointing where subsequent training ran calls for separate evidence. The independent reproduction stays on CPU-side layout simulation, focused on layout matches and partial seed searches; hardware model mapping, numerical differences between NVIDIA and AMD, GPU counts, and training cost sit outside its scope. What can be tested right now is whether an initialization pattern fits—reconstructing the full training pipeline requires evidence from later stages. See [our explainer]({{ '/en/2026/11/13/checkpoint-forensics-hardware-attribution/' | relative_url }}) for the full methodology and limits.

## What ties these three together

All three updates point in the same direction: turning reported results into engineering artifacts peers can verify directly. Duo ships weights alongside streaming deployment branches, ggml rolls scattered optimizations into a formal release with clear breaking changes, and weight forensics hands over replayable code and samples. When evaluating releases like these, I look at three things first: whether the materials are complete, whether the operating conditions are spelled out, and whether the result holds up in a different environment.

### Checking publication dates

We filter strictly by original publication time rather than aggregator indexing dates. Two notable items preceded this 24-hour window and were skipped: the [official Gemini 4 Hydrogen page](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-4-hydrogen/) went up on November 12 at 18:00 UTC, and the [Inkling 2 Small weights upload commit](https://huggingface.co/thinkingmachines/Inkling-2-Small/commit/78cb6c0ef68e1f089b77e78cfd94783d05b5c41b) landed the same day at 19:53 UTC.
