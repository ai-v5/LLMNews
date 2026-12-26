---
title: "AI Daily: Kimi launches its first Flash model; Megatron moves cross-node state over NVLink"
date: 2026-12-23T05:33:00+08:00
summary: "Kimi K3.2 Flash, Mistral's science team, an AMD validation hub, A3 sparse attention and Megatron NIXL state handoff."
section: daily
label: "AI News"
tags: ["Kimi","Mistral","Megatron","SGLang","AI News"]
demo: false
permalink: /en/2026/12/23/ai-daily-kimi-flash-mistral-discovery-nvlink/
translated_on: '2026-12-26'
source_sha256: 5946b32d4b28d0e8aa9abda9d6c37e70bff50c09d401cd76be60553880587319
sources:
  - title: "Moonshot: Kimi K3.2 Flash announcement"
    url: "https://www.kimi.com/en/blog/kimi-k3-2-flash"
  - title: "Artificial Analysis: Kimi K3.2 Flash evaluation"
    url: "https://artificialanalysis.ai/es/articles/kimi-k3-2-flash"
  - title: "Mistral Discovery announcement"
    url: "https://mistral.ai/news/mistral-discovery/"
  - title: "HCLTech AMD AI Factory Hub announcement"
    url: "https://www.hcltech.com/press-releases/hcltech-launches-amd-ai-factory-hub"
  - title: "SGLang #52107"
    url: "https://github.com/sgl-project/sglang/pull/52107"
  - title: "Megatron #10325"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/10325"
editorial_version: v2
last_modified_at: '2026-12-26'
---

Kimi's first Flash model has a low token price; its long-task economics deserve a closer look at the amount generated. Sources checked through December 23, 2026, 05:33 Beijing time cover roughly the preceding 24 hours, excluding yesterday's standalone [GPT-Ada feature]({{ '/en/2026/12/22/gpt-ada-voyager-capabilities/' | relative_url }}).

## 1. Kimi Flash: a cheap token can still add up

On December 22, Moonshot announced rollout of K3.2 Flash across Kimi Work, Kimi Code, web and mobile apps, with 1M-token context, native image/video input, and API access and open weights planned in the coming weeks. Announced prices per million tokens are $0.30 input, $1.20 output and $0.006 cached input. Moonshot reports adapting and optimizing for Ascend 950DT and T-Head Zhenwu M890, with matched throughput and quality data still undisclosed.

[Artificial Analysis v5.1](https://artificialanalysis.ai/es/articles/kimi-k3-2-flash) puts both Flash and K3.1 Pro at 43, yet Flash averaged 277K output tokens per Index task against Pro's 81K, about 3.42×. Matching scores leave capability on individual hard tasks unresolved. Low token prices make parallel subagents worth trying; the task bill depends also on completion, attempts, rework and latency tails. Architecture and total parameters remain unknown until weights are available.

## 2. Discovery puts Mistral's scientists and engineers together

Mistral's December 22 announcement brings domain scientists, model researchers and engineers into one new team, with about a dozen scientists, an open mathematics dataset effort with CNRS, INRIA and the mathematics community, and earlier physics work with CERN. For now the launch covers a research organization and program, without released weights. The test for research tools is whether other institutions can reproduce their work, so follow the actual datasets, models and workflows rather than crediting the partners with an as-yet unpublished breakthrough.

## 3. Chennai gets an AMD deployment proving ground with HCLTech

HCLTech's December 22 release introduces the AMD AI Factory Hub, where enterprises can assess Instinct, EPYC, Ryzen AI and ROCm solutions across cloud, enterprise and edge before scaling deployment; it discloses neither GPU models nor counts and announces no rentable production cluster capacity. Workload reproduction, software compatibility and operating conditions often stall platform selection, so the hub's value depends on matched-workload evidence of time saved beyond a familiar hardware brand.

## 4. SGLang keeps block IDs intact into the A3 attention backend

On December 22, 09:07 Beijing time, #52107 merged a Qwen3.8-Flash-Next path that passes block IDs straight from the indexer without expanding token positions, refreshing NPU page tables and visible lengths before replay. The author reports results from earlier revision db185b9d55: four physical A3 cards (TP8/EP8), C32, 4K input/128 output, prefix cache disabled and two timed runs per arm, with combined changes raising output from 113.81 to 435.84 tok/s, mean TTFT falling from 16.987 to 4.015 seconds and MTP acceptance length rising from 2.880 to 3.304.

Normalization, scheduling, MTP and attention changes come together here, leaving block IDs' separate contribution unresolved; the two GPQA runs on 950DT address compatibility separately.

## 5. Megatron's cross-node NVLink handoff benefits from coalescing

On December 23, 02:13 Beijing time, #10325 merged: for two nodes sharing a GB300 NVL72 domain, NIXL transfers across NVLink with FABRIC-capable memory handles and coalesces contiguous KV/DSA descriptors. Synchronous import of roughly 48K tokens and 606 MB with decode idle takes 15.3 ms (old), 11.4 ms (coalescing only), 31.1 ms (FABRIC only), and 9.25 ms (both). Later in the same PR, per-peer SSM coalescing drives full import from 9.4 to 2.6 ms in a separate comparison, taking 8.65 MB convolution state from 224 requests and 5.7 ms to one request/32 descriptors and 0.25 ms.

A wider link still incurs fixed small-request costs, and these separate comparisons cannot be added together. Authors report effectively unchanged TTFT for the tested prompts and model conditions: 2.6 ms measures state import. Track that, host submission and end-to-end latency separately.
