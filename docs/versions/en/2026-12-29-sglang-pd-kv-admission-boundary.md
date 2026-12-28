---
title: "Why a 7,800-token prompt freezes an 8,192-token PD pool"
date: 2026-12-29T05:35:00+08:00
summary: "A public SGLang reproduction traces a 300-second queue stall to duplicated KV admission accounting."
section: explainer
label: "Inference Systems"
tags: [SGLang, PD disaggregation, KV cache, Scheduling]
demo: false
layout: post
lang: en
version_of: /en/2026/12/29/sglang-pd-kv-admission-boundary/
permalink: /en/2026/12/29/sglang-pd-kv-admission-boundary/v1/
alternate: /2026/12/29/sglang-pd-kv-admission-boundary/v1/
source_sha256: "b875d7d23ab1b9955bc968b0b83c480525008f2cfd68f6d1a7daca025f4b36e8"
sources:
  - title: "SGLang issue #62240"
    url: "https://github.com/sgl-project/sglang/issues/62240"
---

SGLang ：Decode KV pool  8,192 tokens ，7,800-token prompt  298 。 admission ， GPU 。

 2026  12  27  issue #62240。 NVIDIA L4、 GPU、Mooncake TCP  v1.0.1；。

## 7,600 ，7,800 

Prefill/Decode  Qwen/Qwen3-0.6B，Decode pool 8,192 tokens。 10 ， 100 prompt tokens、20 output tokens。

|  |  |  |
| --- | --- | --- |
| v1.0.1，7,600 tokens | 1.4 s | 0.3 s  |
| v1.0.1，7,800 tokens | HTTP 504，300 s | 298 s  |
| with the fix，7,800 tokens | 1.1 s | 0.3 s  |
| v1.0.1，20,000 tokens，allow-auto-truncate | HTTP 504，300 s | 298 s  |
| with the fix，20,000 tokens， 8,186 tokens | 2.4 s | 0.6 s  |

， 0.5 s ，GPU 。

## 

 issue  DecodePreallocator  admission_tokens 。 prompt  512-token reserve ；intake  max_new_tokens 。

7,600 + 512 = 8,112， 8,192-token pool；7,800 + 512 = 8,312，。move_preallocated ，。

issue ：min(reserve, max_new_tokens - len(output_ids))。 token ，。

## “”，

 pool ，， admission 。 admission reject、、P99 TTFT、 pool 。

 7,600、7,800、8,192 ， 20,000-token auto-truncate； 10 ， max_new_tokens  output_ids。

## 

Issue  2026  12  27 ；Decode pool  8,192 tokens， 512 tokens 。 100 prompt tokens、20 output tokens， 10 。v1.0.1  7,600-token  1.4 s，7,800-token  HTTP 504  300 s； 0.3 s  298 s 。 7,800-token  1.1 s， 0.3 s 。20,000-token auto-truncate  8,186 tokens， 300 s、 298 s ， 2.4 s、 0.6 s 。 0.5 s 。

 lmsysorg/sglang:v1.0.1、NVIDIA L4（23,034 MiB）、driver 580.178.04、 GPU、Mooncake TCP、Qwen3-0.6B；Prefill/Decode  30000/30001，router  8000， 0.35/0.65。 min(reserve, max_new_tokens - len(output_ids))。

