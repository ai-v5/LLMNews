---
title: "AI Daily | NIXL safety, KV offload and long-context MTP"
date: 2026-12-30T05:35:00+08:00
summary: "Public PRs and issues focus on state-movement safety, file-backend overhead, MTP prefill and P/D format conversion."
section: daily
label: "AI News"
tags: [Inference, KV cache, NIXL, MTP, PD disaggregation]
demo: false
sources:
  - title: "vLLM PR #78832"
    url: "https://github.com/vllm-project/vllm/pull/78832"
  - title: "vLLM issue #78793"
    url: "https://github.com/vllm-project/vllm/issues/78793"
  - title: "vLLM PR #78816"
    url: "https://github.com/vllm-project/vllm/pull/78816"
  - title: "SGLang PR #62652"
    url: "https://github.com/sgl-project/sglang/pull/62652"
  - title: "SGLang RFC #62681"
    url: "https://github.com/sgl-project/sglang/issues/62681"
  - title: "SGLang issue #62859"
    url: "https://github.com/sgl-project/sglang/issues/62859"
layout: post
lang: en
version_of: /en/2026/12/30/ai-daily-state-movement/
permalink: /en/2026/12/30/ai-daily-state-movement/v1/
alternate: /2026/12/30/ai-daily-state-movement/v1/
translated_on: "2026-12-30"
source_sha256: "17e351f6745ccba3c665d63b8cb798b7b6c4d9b50901adb8c53a75a09e40ffa9"
---
The last 24 hours centered on state movement: when VRAM may be reused, whether long prompts can skip draft work, and whether P/D can carry different KV formats. Cutoff: December 30, 2026, 05:35 Beijing time; figures come from public PRs and issues.

## A stalled NIXL read can overwrite the next allocation

vLLM PR #78832 fixes the receive-arena lifetime in sharded NIXL transfer. In issue #78793, a timed-out read freed the arena, the next allocation reused its address, and an old RDMA READ overwrote **128 MiB**: **134,217,728 / 134,217,728 bytes (100%)**. Unpin moved from **0.05 ms** to **0.11 ms**, with **0** corrupted bytes after the fix. The PR reports **26 passed in 15.92s**, **7** new cases and **0.31–0.61s** per failure case. Sources: [PR](https://github.com/vllm-project/vllm/pull/78832) · [issue](https://github.com/vllm-project/vllm/issues/78793).

## Direct FS lowers KV file-op overhead

PR #78816 converts pointers and sizes once and caches tensor file positions while preserving FileOp order and bytes.

| Transfer | Before (ms) | After (ms) | Change |
|---|---:|---:|---:|
| 256 tokens, 32 tensors, 1 block per file | 0.20 | 0.08 | -59% |
| 8K tokens, 32 tensors, 1 block per file | 6.98 | 3.03 | -57% |
| 32K tokens, 32 tensors, 1 block per file | 29.41 | 14.22 | -52% |
| 32K tokens, 32 tensors, 4 blocks per file | 22.79 | 11.64 | -49% |
| 3 groups of 16K tokens, 16 tensors each, 2 blocks per file | 20.13 | 10.30 | -49% |

This measures one _submit_io CPU call, not end-to-end throughput. The author checked **6000** random transfers for ops, order, paths and bytes. Source: [vLLM PR #78816](https://github.com/vllm-project/vllm/pull/78816).

## Last-token prefill trims MTP work on long prompts

SGLang PR #62652 automatically selects Qwen MTP last-token prefill for eligible batches: prompt tokens still populate draft KV, while attention and FFN touch only the final token. An FP8 prototype used Qwen3.8-27B, H20, GPQA Diamond and EvalScope 1.16.0: **198** questions, temperature **0**, top-p **1**, maximum output **81,920** tokens and concurrency **24**. Both paths scored **178 / 198** and **89.90%**; **2** and **1** requests reached the cap, 64K/128K paired runs matched **38/38**, and the shorter sweep matched **101/108**.

| Input | Concurrency | TTFT regular → optimized | TTFT delta | TPOT regular → optimized | TPOT delta |
|---|---:|---:|---:|---:|---:|
| 64K | 1 | 21.22 → 20.67 s | −2.59% | 5.742 → 5.745 ms | +0.04% |
| 64K | 8 | 97.32 → 94.51 s | −2.88% | 1176.61 → 1141.54 ms | −2.98% |
| 128K | 1 | 54.82 → 53.03 s | −3.26% | 7.269 → 7.261 ms | −0.11% |
| 128K | 8 | 249.89 → 239.65 s | −4.10% | 3075.43 → 2948.39 ms | −4.13% |

These are prototype arithmetic means; quantized drafts still use regular prefill. Source: [SGLang PR #62652](https://github.com/sgl-project/sglang/pull/62652).

## The P/D RFC makes format conversion explicit

SGLang RFC #62681 defines staging as format-agnostic byte transport and assigns conversion to a prefill converter. It covers fp8 blockwise scale, bf16, packed MLA, plain rows, NHD/HND, Mamba/KDA state, sparse index cache and indexer tail. The control plane, page/credit model and transport engine remain; metadata names the wire representation, layout and state components. The RFC has no performance data. Source: [SGLang RFC #62681](https://github.com/sgl-project/sglang/issues/62681).

## Checkpointing gives requests migration semantics

SGLang issue #62859 proposes pausing a request at a safe point, saving KV cache, model/sampling state, token progress and generated-but-undelivered tokens, then restoring it on the same instance, process, GPU or another machine. The route covers same-GPU pause/resume, cross-process checkpoints, GPU migration and llm-d overload migration. It remains a feature request. Source: [SGLang issue #62859](https://github.com/sgl-project/sglang/issues/62859).

## The systems signal

Serving gains depend on state ownership: NIXL controls VRAM reuse, KV offload schedules files, MTP reduces draft KV work, the P/D RFC names wire format and checkpointing preserves client progress.\nlayout: post\nlang: en\nversion_of: /en/2026/12/30/ai-daily-state-movement/\npermalink: /en/2026/12/30/ai-daily-state-movement/v1/\nalternate: /2026/12/30/ai-daily-state-movement/v1/\ntranslated_on: "2026-12-30"\nsource_sha256: "17e351f6745ccba3c665d63b8cb798b7b6c4d9b50901adb8c53a75a09e40ffa9"
