---
title: "AI Engineering on New Year's Eve: Caches, Services, and Prices Shift"
date: 2027-01-01T07:30:00+08:00
summary: "As of 05:30 Beijing time on January 1, two inference stacks shipped substantial cache changes while Google and OpenAI crossed new pricing and allowance boundaries."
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
layout: post
lang: en
version_of: /en/2027/01/01/ai-daily-cache-rate-boundaries/
permalink: /en/2027/01/01/ai-daily-cache-rate-boundaries/v1/
alternate: /2027/01/01/ai-daily-cache-rate-boundaries/v1/
translated_on: "2027-01-01"
source_sha256: "ee9453cbed1b5fecf43b64501956b1343b1841b22153a8939c304de4ac585a8b"
---

Using a hard cutoff of **05:30 Beijing time on January 1, 2027**, the high-value list is short. The meaningful changes land where production engineers feel them: inference caches are gaining tiers and recovery paths, while model services are crossing new billing and allowance boundaries.

## llama.cpp v1.3.0 turns caching into a system feature

llama.cpp released v1.3.0 at 14:33 UTC on December 31. The release adds support for GLM-5.4 and MiniCPM-o 5.5, while bringing disk-backed MoE caches, automatic fitting, sparse-KV offload, persistent prompt caches, unified KV preemption, and `llama serve` into one release. The important shift is architectural: GPU capacity, long-context reuse, and multi-request scheduling now share one cache-control path.

## Xorbits inference keeps hot state through replica changes

Xorbits inference released v5.2.0 at 02:02 UTC on December 31. Supported vLLM, SGLang, and TensorRT-LLM replicas can retain reusable prefix KV across upgrades and scale changes; with weight retention enabled, a crashed model process can reuse healthy GPU weights and avoid a full reload. The release also adds mixed-prompt prefill admission, optional NUMA/GPU-topology-aware scheduling, and Prometheus/Grafana templates. Its release page gives no single end-to-end gain, so these are mechanisms to measure against a workload rather than performance promises.

## Qwen3.7 text embeddings reach Model Studio

Alibaba Cloud Model Studio recorded `qwen3.7-text-embedding` on December 31 for multilingual retrieval, clustering, and classification, with configurable vector dimensions from 256 to 2560. The page reports a 20% gain over `text-embedding-v4` on several MTEB multilingual, Chinese-English, and code-retrieval tasks. That number is a service-provider claim and belongs in a shortlist; production replacement still needs recall, latency, and cost tests on the target corpus.

The same page records Qwen-Audio-4 ASR, TTS, and Live services from December 30. ASR adds speaker labels and streaming transcription, while Live combines a foreground speech model with a background reasoning model. Those updates sit outside the strict 24-hour primary window and remain context rather than headline items here.

## Gemini 3.7 Flash doubles its price on January 1

Google’s launch page says the introductory price for Gemini 3.7 Flash ended on December 31. Starting January 1, 2027, input moves from **$0.75** to **$1.50** per million tokens and output from **$3.75** to **$7.50**. The model did not change with the date; the commercial terms did. Agent systems should recalculate token budgets, cache value, and routing thresholds today.

## OpenAI’s shared allowance crosses a rate boundary

OpenAI’s GPT-6 Astra usage guide says Business Standard and Premium seats could use Fast mode on supported models at the Standard rate through December 31; the normal Fast rate applies afterward. The shared allowance also varies with model, reasoning level, input and output size, and multi-step work. For automation cost models, January 1, 2027 is a new rate boundary.

## Engineering read

The signal to watch is **cache tiering becoming the inference control plane**: llama.cpp handles MoE weights, sparse KV, and prompt reuse; Xorbits inference handles replica upgrades, warm recovery, and admission. The price changes pull the acceptance metric back to cost per useful output token and tail latency, rather than peak throughput alone.
