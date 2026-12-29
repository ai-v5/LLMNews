---
title: "AI Daily | Speculative decoding, KV admission and tenant cache boundaries"
date: 2026-12-29T05:35:00+08:00
summary: "Public vLLM and SGLang updates on speculative decoding, H20 cluster limits, PD KV admission, tenant cache isolation and multimodal APIs."
section: daily
label: "AI News"
tags: [Inference, Speculative decoding, KV cache, Multimodal, vLLM, SGLang]
demo: false
sources:
  - title: "vLLM Muse streaming parser"
    url: "https://github.com/vllm-project/vllm/pull/78333"
  - title: "vLLM adaptive verification profiling"
    url: "https://github.com/vllm-project/vllm/pull/78332"
  - title: "vLLM DFlash-2 Tree-16"
    url: "https://github.com/vllm-project/vllm/pull/78331"
  - title: "vLLM grammar cache salt"
    url: "https://github.com/vllm-project/vllm/pull/78329"
  - title: "vLLM GLM-5.3-Flash on H20"
    url: "https://github.com/vllm-project/vllm/pull/78328"
  - title: "SGLang PD KV admission"
    url: "https://github.com/sgl-project/sglang/issues/62240"
  - title: "SGLang inline MP4 input"
    url: "https://github.com/sgl-project/sglang/issues/62420"
editorial_version: v2
permalink: /en/2026/12/29/ai-daily-specdecode-kv-admission/
translated_on: "2026-12-29"
source_sha256: "afff791212574cad3084700818e473d868bc5288f434304e6b2522add5843b57"
---

The latest inference work is moving toward edge conditions rather than average throughput. The cutoff is December 29 at 05:35 Beijing time; figures come from public PRs and issues, and we did not rerun hardware.

## 1. Muse tool calls stream their first delta earlier

vLLM PR #78333 lets the Python Muse and Muse Glimmer parsers emit a tool name as soon as the invoke tag closes, stream string arguments as escaped JSON fragments, and decode other arguments at completion. It also covers truncated parameters, duplicate keys, ATEM text inside strings and close tags split across deltas. Tests cover 9 turns, character-level cuts, channel isolation and a 17,945-character live report producing 3,719 deltas. Non-streaming output is unchanged.

In practice, an earlier tool delta lets the client prepare the next action sooner; it does not reduce model work and should not be reported as a throughput gain.
Source: [vLLM Muse streaming parser](https://github.com/vllm-project/vllm/pull/78333).

## 2. Adaptive verification starts with a trustworthy probe

PR #78332 isolates KV blocks, restores fabricated sequence lengths, prevents MoE dummy-token padding, cleans Mamba/GDN state and fixes the global-median KV-slope subtraction. A public Qwen3.6-35B-A3B example shows a 2.44 to 3.54 ms curve from N=1..256 followed by a 3.2x artificial cliff at 256 to 384. The PR remains open, so this is a measurement warning rather than a serving speedup.

The value of these fixes is that the probe curve becomes a trustworthy measurement object. Acceptance or latency comparisons are meaningful only after cache aliasing and stale state are removed.
Source: [vLLM adaptive verification profiling](https://github.com/vllm-project/vllm/pull/78332).

## 3. DFlash-2 widens candidate coverage with Tree-16

vLLM adds an opt-in tree selector with beta0=0.5, beta_deep=0.5 and tau=1.5. A Triton kernel selects a 16-node tree without host synchronization and the target model verifies it in one pass. Linear-chain behavior remains the default. No acceptance-rate or TPOT result is published.

The real value of a tree depends on candidate quality, verification cost and scheduling overhead. The public material describes an implementation path, not an end-to-end speedup.
Source: [vLLM DFlash-2 Tree-16](https://github.com/vllm-project/vllm/pull/78331).

## 4. Tenant boundaries move into the grammar cache key

PR #78329 isolates compiled structured-output grammars by cache_salt. xgrammar salts share one VLLM_XGRAMMAR_CACHE_MB limit with LRU eviction; outlines stores only a SHA-256 salt hash on disk. A 25-field JSON schema measured about 8 ms on a miss and 0.01–0.04 ms on a hit under Python 3.12 with the gpt2 tokenizer. Isolation costs one compilation per salt.

This is a tradeoff between isolation and reuse: cache hits decrease, but tenants no longer affect one another through shared compilation results. A multi-tenant service should plan compilation work and cache occupancy together.
Source: [vLLM grammar cache salt](https://github.com/vllm-project/vllm/pull/78329).

## 5. H20's 78 SMs cannot run the current cluster stage

PR #78328 reports error 912 for TP8+MTP graphs at 64 tokens or fewer on H20; larger graphs capture with stock kernels. The proposed policy sends boundary and dsa_indexer back to stock when an SM90 device has fewer than 114 SMs. H100 PCIe has 114 SMs and H100/H200 SXM has 132. Two CPU tests passed, but the 8xH20 service was not rerun and the PR is still draft.

The incident exposes a mismatch between hardware resources and kernel assumptions. Falling back to a general kernel can preserve runnability, but service-level latency and throughput still need to be measured.
Source: [vLLM GLM-5.3-Flash on H20](https://github.com/vllm-project/vllm/pull/78328).

## 6. One PD KV boundary value can hold the whole queue

SGLang issue #62240 uses an 8,192-token Decode pool. A 7,600-token prompt completes in 1.4 s and ten short requests finish within 0.3 s; a 7,800-token prompt times out at 300 s and holds the short requests for 298 s. The fixed path reports 1.1 s and 0.3 s. A 20,000-token input is truncated to 8,186 tokens by allow-auto-truncate and completes in 2.4 s with the fix; short requests finish within 0.6 s.

The reported cause is duplicated reservation: admission adds the prompt and a full 512-token reserve after intake has already adjusted output space. The proposed bound is min(reserve, max_new_tokens - len(output_ids)); it is an issue proposal, not a merged mainline fix.

The case shows that admission logic is itself on the performance-critical path. A seemingly conservative reservation can turn a single-request boundary into global head-of-line blocking.
Source: [SGLang PD KV admission](https://github.com/sgl-project/sglang/issues/62240).

## 7. Inline MP4 is still a request

SGLang issue #62420 proposes one inline MP4 path across Chat Completions, Messages and Responses. It has no implementation or performance data yet.

A unified interface does not mean backend support is ready. Before launch, encoding formats, streaming semantics, memory lifetime and behavior across entry points still need confirmation.
Source: [SGLang inline MP4 input](https://github.com/sgl-project/sglang/issues/62420).

The shared theme is not another peak number. It is keeping measurement, isolation and admission explainable at the boundary conditions that production actually reaches.
This release keeps both v1 and v2 editions so readers can compare the sources, numbers and conclusions.

## The engineering read

Acceptance tests should include token-pool boundaries, P99 latency, probe curves, tenant cache isolation, SM/CTA limits and recovery paths. Average tok/s alone hides the conditions that can stall a service.




