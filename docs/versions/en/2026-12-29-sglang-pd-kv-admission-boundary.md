---
title: "Why a 7,800-token prompt freezes an 8,192-token PD pool"
date: 2026-12-29T05:35:00+08:00
summary: "A public SGLang reproduction traces a 300-second queue stall to duplicated KV admission accounting."
section: explainer
label: "Inference Systems"
tags: [SGLang, PD disaggregation, KV cache, Scheduling]
demo: false
sources:
  - title: "SGLang issue #62240"
    url: "https://github.com/sgl-project/sglang/issues/62240"
layout: post
lang: en
version_of: /en/2026/12/29/sglang-pd-kv-admission-boundary/
permalink: /en/2026/12/29/sglang-pd-kv-admission-boundary/v1/
alternate: /2026/12/29/sglang-pd-kv-admission-boundary/v1/
translated_on: "2026-12-29"
source_sha256: "7857566eb96cd715f14b66fc7fd92bac5c0149e30fd3f5e20c8766731d5520c7"
---

SGLang's failure turns one scheduling detail into a queue-wide incident: with an 8,192-token Decode KV pool, a 7,800-token prompt makes later short requests wait 298 seconds. The fault is admission accounting, not GPU compute or networking.

The source is issue #62240, opened December 27, 2026. The author used one NVIDIA L4, Mooncake TCP and v1.0.1; we did not rerun it.

## 7,600 runs; 7,800 blocks the queue

The P/D-disaggregated service uses Qwen3-0.6B and an 8,192-token Decode pool. Ten short requests follow the long request; each short request has 100 prompt tokens and 20 output tokens.

| Version and input | Long request | Short requests |
| --- | --- | --- |
| v1.0.1, 7,600 tokens | 1.4 s | all within 0.3 s |
| v1.0.1, 7,800 tokens | HTTP 504 after 300 s | no response for 298 s |
| with the fix, 7,800 tokens | 1.1 s | all within 0.3 s |
| v1.0.1, 20,000 tokens, allow-auto-truncate | HTTP 504 after 300 s | no response for 298 s |
| with the fix, 20,000 tokens cut to 8,186 | 2.4 s | all within 0.6 s |

After a stuck case, ten short requests alone recover within 0.5 s. The GPU is not permanently broken.

## Duplicate reservation crosses the pool boundary

The issue points to DecodePreallocator admission accounting. It adds the prompt and a full 512-token reserve even though intake has already adjusted the output space using max_new_tokens. Thus 7,600 + 512 = 8,112 fits the 8,192-token pool, while 7,800 + 512 = 8,312 does not.

The proposed fix is min(reserve, max_new_tokens - len(output_ids)), reserving only what the request may still write.

## This is head-of-line blocking, not a full pool

Even an empty pool can stall because the admission formula prevents the request from moving. Production telemetry should record admission rejects, head-of-line blocking, P99 TTFT, queue wait and remaining pool capacity.

Acceptance should cover 7,600, 7,800, 8,192 and 20,000-token auto-truncate cases, always followed by ten short requests. It should also vary max_new_tokens and already-generated output_ids.

## Appendix keeps every public number and environment detail

Issue #62240 opened on December 27, 2026. The pool is 8,192 tokens and the trigger window is within 512 tokens of the pool size. Short requests use 100 prompt tokens and 20 output tokens, ten at a time. v1.0.1 reports 1.4 s for 7,600 tokens, 300 s and HTTP 504 for 7,800, with short requests stalled for 298 s. The fixed path reports 1.1 s and 0.3 s. A 20,000-token auto-truncated input becomes 8,186 tokens; the long request takes 300 s without the fix and 2.4 s with it, while short requests take 298 s and 0.6 s respectively. A stuck pool recovers short requests within 0.5 s.

The environment is lmsysorg/sglang:v1.0.1, NVIDIA L4 (23,034 MiB), driver 580.178.04, one GPU, Mooncake TCP and Qwen3-0.6B. Prefill and Decode use ports 30000 and 30001; the router uses 8000; static memory fractions are 0.35 and 0.65. The proposed formula is min(reserve, max_new_tokens - len(output_ids)).

Source: [SGLang issue #62240](https://github.com/sgl-project/sglang/issues/62240).







This preserved v1 edition keeps the original measurement notes for comparison with the v2 editorial rewrite.

