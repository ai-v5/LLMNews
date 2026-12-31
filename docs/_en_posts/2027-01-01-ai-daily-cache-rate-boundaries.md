---
title: "Inference Stacks Shift at New Year: Tiered Caches, New Prices"
date: 2027-01-01T07:30:00+08:00
summary: "By 05:30 Beijing time on January 1, the key changes were cache tiering, warm recovery, and two commercial rate resets."
section: daily
label: "AI News"
tags: [Inference, KV Cache, Open Source, Model Serving, Pricing]
demo: false
sources:
  - title: "llama.cpp v1.3.0 release"
    url: "https://github.com/ggml-org/llama.cpp/releases"
  - title: "inference v5.2.0 release"
    url: "https://github.com/xorbitsai/inference/releases"
  - title: "Alibaba Cloud Model Studio model releases"
    url: "https://www.alibabacloud.com/help/en/model-studio/newly-released-models"
  - title: "Gemini 3.7 Flash"
    url: "https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-3-7-flash/"
  - title: "Managing usage with GPT-6 Astra"
    url: "https://help.openai.com/en/articles/20001516-managing-usage-with-gpt-6-astra-in-chatgpt-and-codex"
editorial_version: v2
permalink: /en/2027/01/01/ai-daily-cache-rate-boundaries/
translated_on: "2027-01-01"
source_sha256: "da4af2a306126880fc391e494110b5aa4b20a73770a7e537a0023f8a48a988d4"
---

With a **05:30 Beijing time on January 1, 2027** cutoff, this round has no filler. The useful changes fall into two groups: inference caches are taking on tiering, migration, and recovery; Google and OpenAI are crossing new billing boundaries.

## llama.cpp v1.3.0 pushes cache logic into scheduling

llama.cpp released v1.3.0 at 14:33 UTC on December 31. Alongside GLM-5.4 and MiniCPM-o 5.5 support, it adds disk-backed MoE caches, automatic fitting, sparse-KV offload, persistent prompt caches, unified KV preemption, and `llama serve`. GPU capacity, long-context reuse, and request scheduling now meet inside the same cache-control path.

## Xorbits inference keeps replicas warm

Xorbits inference released v5.2.0 at 02:02 UTC on December 31. Supported vLLM, SGLang, and TensorRT-LLM replicas can preserve prefix KV through upgrades and scaling; with weight retention enabled, a crashed model process can reuse healthy GPU weights and skip a full reload. Mixed-prompt prefill admission, optional NUMA/GPU-topology-aware scheduling, and Prometheus/Grafana templates join the release. There is no common end-to-end gain in the release notes, so the mechanisms need workload-level measurement.

## Qwen3.7 embedding arrives in Model Studio

Alibaba Cloud Model Studio recorded `qwen3.7-text-embedding` on December 31 for multilingual retrieval, clustering, and classification, with configurable vector dimensions from 256 to 2560. The service page reports a 20% improvement over `text-embedding-v4` across several MTEB multilingual, Chinese-English, and code-retrieval tasks. That is provider-published evidence for a shortlist; target-corpus recall, latency, and cost still decide a production switch.

The page also lists Qwen-Audio-4 ASR, TTS, and Live from December 30. ASR includes speaker labels and streaming transcription; Live pairs a foreground speech model with a background reasoning model. Those entries fall outside the strict 24-hour window and stay as context.

## Gemini 3.7 Flash starts January 1 at twice the rate

Google’s launch page ends the Gemini 3.7 Flash introductory price on December 31. From January 1, 2027, input changes from **$0.75** to **$1.50** per million tokens, and output from **$3.75** to **$7.50**. The model version stays put; the bill changes. Agent systems should recalculate token budgets, cache returns, and routing thresholds now.

## OpenAI returns Fast mode to its usual rate

OpenAI’s GPT-6 Astra guide says Business Standard and Premium seats received supported Fast mode at the Standard rate through December 31; the usual Fast rate resumes afterward. Shared usage also depends on the model, reasoning level, input and output size, and number of steps. January 1, 2027 belongs in the cost model as a new rate boundary.

## What matters for systems

Tiered caching is becoming the inference control plane: llama.cpp handles MoE weights, sparse KV, and prompt reuse; Xorbits inference handles replica changes, warm recovery, and admission. The commercial resets put cost per useful output token and tail latency back at the center of acceptance, alongside throughput.
