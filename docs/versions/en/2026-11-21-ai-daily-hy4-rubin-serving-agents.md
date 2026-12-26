---
title: "AI Daily: Full Hy4 Weights Released, TensorRT-LLM Adds Rubin, and Agent Runtimes Improve State Management"
permalink: /en/2026/11/21/ai-daily-hy4-rubin-serving-agents/v1/
date: 2026-11-21T05:32:00+08:00
summary: "Five verifiable developments: BF16, FP8, and Base weights for Hy4, a Rubin preview and backend migration in TensorRT-LLM 1.3, remote execution, thread state, and prompt-cache updates in Codex CLI and Hermes, and a medicinal chemistry reasoning benchmark from OpenAI."
section: daily
label: "AI news"
tags: ["Open-weight models", "Rubin", "Inference systems", "Agents", "Performance engineering"]
demo: false
sources:
  - title: "Tencent Hy4 official model card"
    url: "https://huggingface.co/tencent/Hy4"
  - title: "TensorRT-LLM v1.3.0"
    url: "https://github.com/NVIDIA/TensorRT-LLM/releases/tag/v1.3.0"
  - title: "Codex CLI 0.171.0"
    url: "https://github.com/openai/codex/releases/tag/rust-v0.171.0"
  - title: "Hermes Agent v0.23.3"
    url: "https://github.com/NousResearch/hermes-agent/releases/tag/v0.23.3"
  - title: "OpenAI MedChemBench announcement"
    url: "https://openai.com/index/introducing-medchembench/"
translated_on: "2026-12-03"
source_sha256: 89f52fc0b185cd8f2f4bf58b12dde71bb2fef255d206b486effaceab04d153d5
layout: post
lang: en
version_of: /en/2026/11/21/ai-daily-hy4-rubin-serving-agents/
alternate: /2026/11/21/ai-daily-hy4-rubin-serving-agents/v1/
---

This edition covers the 24 hours ending **05:32 Beijing time on November 21, 2026**. We retained five developments and excluded older model releases and refreshed news aggregation pages. For GitHub releases we use Release `published_at`, keeping earlier commit dates distinct from publication.

The main development is that **competition among large models increasingly hinges on deployable weights, low-precision execution paths, and agent infrastructure that preserves state over long periods.**

## 1. Full Hy4 weights open up independent deployment and verification

**Public development date: November 20, Beijing time. The three official weight repository revisions we checked were updated at 11:05:49, 11:05:53, and 11:05:54 that day. These are revision timestamps, not independently verified launch times. The addition is the full-version weights, distinct from the existing API and Hy4 flash.**

Tencent released **Hy4, Hy4-FP8, and Hy4-base**. The model card describes a language backbone with 770B total parameters and 49B activated per token, plus a vision encoder and a 3.3B DFly2 draft model. Base is pretrained and cannot directly replace the instruction-chat version. The models use the **Tencent Hy License**. Open weights do not imply Apache 2.0. [Official model card](https://huggingface.co/tencent/Hy4) · [FP8 weights](https://huggingface.co/tencent/Hy4-FP8) · [Base weights](https://huggingface.co/tencent/Hy4-base)

The most interesting engineering detail is that **DFly2 reuses the main model’s corresponding layer KV and sparse indices**. In the official description, each draft layer uses about 2K positions selected by the indexer, with no separate draft KV. In disaggregated PD, the draft model does not participate in prefill. This provides a subject for studying the incremental cost of long-context speculative decoding. It is an architectural design. The current SGLang DFly2 deployment path does not support P/D or context parallelism, and KV must use BF16. FP8 weights do not imply FP8 KV support. [SGLang deployment notes](https://docs.sglang.io/cookbook/autoregressive/Tencent/Hy4) · [DFly2 and deployment notes](https://huggingface.co/tencent/Hy4#dfly2-for-speculative-decoding)

**Our assessment.** On matched hardware, input/output lengths, and concurrency, compare BF16 and FP8 with drafting on and off. Report accuracy, acceptance rate, per-request latency, and per-card throughput. The 49B active parameter count helps estimate computation, but capacity must account for 770B total weights. Reusing KV leaves draft weights and execution costs. We did not run these weights and cannot present model-card design claims as an independent benchmark.

## 2. TensorRT-LLM 1.3 makes Rubin support public and introduces a backend migration

**Released at 10:45 Beijing time on November 20, version v1.3.0.**

NVIDIA adds **preview support for Rubin SM107**, reports validation on Vera Rubin, and lists model support including DeepSeek-V4 and Kimi K3. For low-precision systems, Rubin NVFP4 MoE now defaults to uGPU locality to keep memory access local to each GPU die where possible. The release adds MXFP8 W8A8 linear/MoE and DSA FP4/FP8 decode kernels. Marlin enables an NVFP4 **W4A16 low-precision weight path** on Hopper/Ada. [Official release](https://github.com/NVIDIA/TensorRT-LLM/releases/tag/v1.3.0)

**Loading NVFP4 weights does not give every device native FP4 multiply throughput. Adding low-precision kernels does not guarantee equal-quality proportional end-to-end speedups on every model.** Check weight storage, activation precision, the operator backend actually selected, HBM traffic, and quality changes individually.

Migration is equally consequential. The release **removes the TensorRT backend and old C++ Executor/runtime APIs, leaving PyTorch as the only backend**. Old paths such as `trtllm-build` cannot be carried over unchanged. For RL, Router Replay returns per-token expert routing and weights can be updated during execution. These interfaces can help connect training and inference. The release notes do not establish RL convergence or throughput gains from them.

**Our assessment.** This major release warrants a separate regression branch before replacing a production environment. The official notes still list known issues in some NVFP4, disaggregated PD, and FP8 KV configurations. Evaluate quality, stability, configuration consistency after migration, and performance together. Rubin support remains a preview.

## 3. Codex CLI 0.171 puts remote execution and subagent visibility in one workbench

**Released at 08:44:47 Beijing time on November 20, stable version rust-v0.171.0.**

The official release enables the terminal workbench by default, showing documents, images, and subagent records alongside the main conversation. New `codex exec --remote <ADDR>` can start or resume a noninteractive session on an existing app server. The terminal also offers a remote-control entry point. The model catalog adds GPT-6.2 Sol/Astra. This does not mark a new model launch. [Official release](https://github.com/openai/codex/releases/tag/rust-v0.171.0)

Several state fixes matter more than the visual changes. Switching or resuming sessions preserves thread ownership for drafts, queued inputs, and interrupted input. Permission configuration survives a working-directory change. A late completion event from the previous turn can no longer cancel approval in a new turn. Steering work in progress preserves the cumulative diff from earlier edits.

**Our assessment.** Evaluating multi-agent tools requires tracing who changed what, which thread owns an input, and whether old task events can contaminate current work, alongside counting concurrent workers. This version supplies a fuller control and observation surface. It does not show that more agents automatically increase correctness. Remote environments still require independent access configuration and enforceable security boundaries.

## 4. Hermes Agent 0.23.3 explicitly manages cache lifetimes for long-running agents

**Published on GitHub at 08:34:38 Beijing time on November 20. The release text says November 19. These reflect different date conventions. We converted the verifiable UTC publication timestamp.**

The project packages many changes since its previous release as stable and says fully organized notes will follow in v0.24.0. The current notes list prompt-cache lifecycle management, including warming the cache during long tool calls, compacting idle sessions before the one-hour cache expires, and choosing `cache_ttl` automatically by default. They also mention archiving tool results removed during compaction and enabling proactive tool-result pruning by default. [Official release](https://github.com/NousResearch/hermes-agent/releases/tag/v0.23.3)

**Our assessment.** Agent cost depends on tool waits, idle intervals, cache hits, and context compaction as well as model price. Warming consumes resources and compaction can lose task information. Lower default cost remains to be demonstrated. Compare cost per successful task, fraction of tokens served from cache, resumption latency, and accurate retrieval of archived information.

The notes also distinguish delivery channels. CLI, Store, container, and installer desktop versions may receive different updates at different times. A GitHub tag does not establish that an installed desktop app already has every capability.

## 5. OpenAI’s MedChemBench breaks medicinal chemistry reasoning into scorable steps

**Announced November 20. The original announcement gives a date, and we do not infer a precise time.**

The [OpenAI announcement](https://openai.com/index/introducing-medchembench/) divides 99 questions based on public research into structure recognition, evidence reasoning, candidate ranking, and property prediction. At the vendor-reported xhigh setting, GPT‑6.2 Astra earned 84.5% of available points versus 83.3% for GPT‑6 Astra. This is a partial-credit benchmark score. It is distinct from the fraction of questions answered correctly and cannot estimate drug development success.

**Our assessment.** Separating structure recognition from property prediction helps identify failures in reading a figure, explaining an existing experiment, or predicting a new result. Questions drawn from public literature cannot prove equal effectiveness on future unseen experiments or replace prospective validation.

## Today’s assessment

In priority order, **look first at the Hy4 weights and TensorRT-LLM 1.3, then at the two agent runtime updates**. The former provide a new model and execution paths. The latter address long-lived state, caching, and remote control.

The common verification principle is that **downloadability does not establish efficient deployment, precision support does not establish use of matching peak arithmetic, and concurrency does not establish reliable task completion.** Evaluate cost, throughput, latency, and recovery at a fixed quality target.
