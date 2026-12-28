---
title: "AI Daily | Speculative decoding, KV admission and tenant cache boundaries"
date: 2026-12-29T05:35:00+08:00
summary: "Public vLLM and SGLang updates on speculative decoding, H20 cluster limits, PD KV admission, tenant cache isolation and multimodal APIs."
section: daily
label: "AI News"
tags: [Inference, Speculative decoding, KV cache, Multimodal, vLLM, SGLang]
demo: false
editorial_version: v2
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
---

The information cutoff is December 29 at 05:35 Beijing time. Figures come from public PRs and issues; we did not rerun hardware.

## 1. Muse  delta 

vLLM PR #78333  Python  Muse / Muse Glimmer  invoke 。， escaped JSON ，；、、 ATEM  delta  close tag 。

 9  turn 、、， 17,945  3,719  delta。，，。

Source: [vLLM Muse streaming parser](https://github.com/vllm-project/vllm/pull/78333)。

## 2. Adaptive verification 

PR #78332  speculative decoding ：KV block 、seq_lens  1、MoE dummy token  padding、Mamba/GDN ， KV slope 。

Qwen3.6-35B-A3B  verify_curve  N=1..256  2.44 ms  3.54 ms， 256→384  3.2× 。PR  open，，。

Source: [vLLM adaptive verification profiling](https://github.com/vllm-project/vllm/pull/78332)。

## 3. DFlash-2  Tree-16 

vLLM  dflash2_selector=tree：beta0=0.5、beta_deep=0.5、tau=1.5 ，FP32 ，Triton kernel  host sync  16 ，。

，。PR  TPOT，，。

Source: [vLLM DFlash-2 Tree-16](https://github.com/vllm-project/vllm/pull/78331)。

## 4. Tenant boundaries move into the grammar cache key

PR #78329  cache_salt  structured-output grammar。 B  A  schema ， TTFT 。xgrammar  salt  VLLM_XGRAMMAR_CACHE_MB  LRU ，outlines  salt  SHA-256  key，。

 25-field JSON schema  Python 3.12、gpt2 tokenizer ，miss  8 ms，hit  0.01–0.04 ms。 salt 。

Source: [vLLM grammar cache salt](https://github.com/vllm-project/vllm/pull/78329)。

## 5. H20  78  SM  cluster stage

PR #78328  H20  v0.36.0  TP8+MTP、 64 token CUDA graph  error 912； stock kernel  capture。 8-CTA  fused all-reduce + mHC  16-CTA  dsa_indexer cluster。

：SM90  114 SM ， boundary、dsa_indexer  stock；H100 PCIe  114 SM  H100/H200 SXM  132 SM 。CPU  2 passed， 8×H20 ，PR  draft。

Source: [vLLM GLM-5.3-Flash on H20](https://github.com/vllm-project/vllm/pull/78328)。

## 6. PD KV 

SGLang issue #62240  8,192-token Decode pool ：7,600-token prompt  1.4 s ，10  0.3 s ；7,800-token prompt  300 s ， 298 s。 1.1 s、0.3 s。20,000-token  allow-auto-truncate  8,186 tokens， 2.4 s， 0.6 s 。

 admission  prompt  512-token reserve， intake  max_new_tokens 。 reserve  min(reserve, max_new_tokens - len(output_ids))； issue ，。

Source: [SGLang PD KV admission](https://github.com/sgl-project/sglang/issues/62240)。

## 7. inline MP4 

SGLang #62420  inline MP4  Chat Completions、Messages  Responses。 12  28  feature issue，、。

Source: [SGLang inline MP4 input](https://github.com/sgl-project/sglang/issues/62420)。

## 

 token pool 、P99、、、SM/CTA 。 tok/s，。

