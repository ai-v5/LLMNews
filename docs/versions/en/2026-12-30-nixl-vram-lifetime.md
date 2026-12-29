---
title: "How a NIXL read timeout corrupted 128 MiB of VRAM"
date: 2026-12-30T05:35:00+08:00
summary: "A public issue and fix show a lifetime gap in sharded weight transfer: the arena was reused before RDMA READ completed."
section: explainer
label: "Inference Systems"
tags: [vLLM, NIXL, RDMA, VRAM, Weight Transfer]
demo: false
sources:
  - title: "vLLM issue #78793"
    url: "https://github.com/vllm-project/vllm/issues/78793"
  - title: "vLLM PR #78832"
    url: "https://github.com/vllm-project/vllm/pull/78832"
layout: post
lang: en
version_of: /en/2026/12/30/nixl-vram-lifetime/
permalink: /en/2026/12/30/nixl-vram-lifetime/v1/
alternate: /2026/12/30/nixl-vram-lifetime/v1/
translated_on: "2026-12-30"
source_sha256: "95e5ff5948d315413ca46250455d5667861be36297eca93d54bd8516e84b263b"
---
NIXL turned a timeout into a data-integrity incident. An unfinished RDMA READ was abandoned, the receive arena returned to PyTorch, and the next allocation reused its address. The old transfer overwrote **128 MiB**, or **134,217,728 / 134,217,728 bytes (100%)**, in the public reproduction.

## The arena was freed while DMA was active

NIXLConsumerAPI.get() launches asynchronous READs and keeps handles locally. A size mismatch, peer failure or stall timeout exits without draining or releasing the remaining handles. Recovery calls _drop_plan(), unpins the arena and returns its address to the allocator. deregister_memory() returns in about **0.05 ms** without waiting for active transfers.

## Concrete environment and result

Issue #78793 uses an NVIDIA RTX PRO 5000 72GB Blackwell, driver 580.126.09, CUDA 13.0, Python 3.12.13, PyTorch 2.14.0+cu130 and a real C++ NIXL UCX backend.

| Run | reused_ptr | unpin_ms | corrupted_bytes | bytes_overwritten_with_0x5A |
|---|---|---:|---:|---:|
| Unmodified upstream | True | 0.05 | 134217728 | 134217728 |
| With --verify-fix | True | 0.11 | 0 | 0 |

The issue records **134,217,728 / 134,217,728 bytes (100% of the 128 MiB)** overwritten. A later request may fail without a CUDA warning; IB/RoCE can surface IBV_WC_LOC_PROT_ERR.

## The fix follows transfer ownership

PR #78832 validates bucket sizes before READs, retains unfinished handles after failure, waits and releases them, then clears _pulls. unpin() and close() wait for reads; an endless transfer keeps the arena and agent until process exit. Tests report **26 passed in 15.92s**, **7** new cases and **0.31–0.61s** per case. The fixed reproduction keeps reused_ptr True but records **0** corrupted bytes and about **0.11 ms** unpin.

## The lifetime contract

Transfer ownership must outlive the DMA operation.

## Production checks

A finally block alone cannot prove that PROC DMA stopped. Keep the buffer out of the general allocator until completion, or wait, quarantine or retain it when NIXL cannot cancel. Test size mismatch, peer failure, stall timeout, close/re-init and normal sync across UCX, IB/RoCE and cross-GPU paths. Sentinel buffers, handle counts and allocator reuse should be part of the check.

Source: [vLLM issue #78793](https://github.com/vllm-project/vllm/issues/78793); [vLLM PR #78832](https://github.com/vllm-project/vllm/pull/78832).
