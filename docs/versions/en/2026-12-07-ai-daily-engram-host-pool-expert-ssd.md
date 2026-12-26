---
title: "AI Daily: DeepSeek’s Engram Tables Move to DRAM, and SSD Expert Loads Overlap Uploads"
date: 2026-12-07T05:30:00+08:00
summary: "SGLang adds optional Ascend Engram offload, llama.cpp pipelines cold expert reads, and two serving updates change adapter and output defaults."
section: daily
label: "AI Daily"
tags: [DeepSeek, SGLang, llama.cpp, YOLO]
demo: false
sources:
  - title: "SGLang #52723: Engram host pool"
    url: "https://github.com/sgl-project/sglang/pull/52723"
  - title: "llama.cpp b13024 release"
    url: "https://github.com/ggml-org/llama.cpp/releases/tag/b13024"
  - title: "llama.cpp #33698: pipelined expert direct I/O"
    url: "https://github.com/ggml-org/llama.cpp/pull/33698"
  - title: "SGLang #55146: per-request diffusion LoRA"
    url: "https://github.com/sgl-project/sglang/pull/55146"
  - title: "Ultralytics v8.4.228 release"
    url: "https://github.com/ultralytics/ultralytics/releases/tag/v8.4.228"
  - title: "vLLM #71973: specialized Qwen4 decode"
    url: "https://github.com/vllm-project/vllm/pull/71973"
permalink: /en/2026/12/07/ai-daily-engram-host-pool-expert-ssd/v1/
translated_on: "2026-12-07"
source_sha256: 4f07604f6f3eebf60a7d564bdc1ecd666275450bc23e5b85ebd9f6198e4c4fab
layout: post
lang: en
version_of: /en/2026/12/07/ai-daily-engram-host-pool-expert-ssd/
alternate: /2026/12/07/ai-daily-engram-host-pool-expert-ssd/v1/
---

## The important distinction

Two DeepSeek-related changes move different data. SGLang relocates Engram lookup tables from accelerator memory to host DRAM. llama.cpp replenishes an MoE expert cache from SSD and overlaps disk reads with uploads. The data, storage tier and benefits are different. Also today: per-request diffusion LoRA and a YOLO update that changes default output shapes.

Window: December 6, 05:30 to December 7, 05:30 Beijing time. Open-source updates are dated by this merge to main or release. Performance figures are project-author measurements, not replications here.

## 1. DeepSeek-V4.1 Engram tables can move to host DRAM on Ascend

**December 6, 11:43 Beijing time.** [SGLang #52723](https://github.com/sgl-project/sglang/pull/52723) adds an optional MemFabric host pool. A3 reads mapped memory and dequantizes during the lookup, while A5 uses `entry_gather`. Neither asks the CPU to copy lookup results separately every decode step. This is not SSD offload for attention KV or expert weights.

In a mixed-engine comparison on eight 950PR devices, startup logs reported **71.10→53.44 GB per rank**, with **23 GiB** of host allocation per pool owner. With output fixed at 128 tokens, mean TPOT was nearly unchanged at **38.183→38.030 ms/token**. Profiling showed faster raw reads from HBM, but the host-pool implementation also changed communication and dequantization. Compare recovered KV capacity, DRAM cost and matched serving latency, rather than interpreting the result as DRAM being faster than HBM.

## 2. llama.cpp pipelines SSD reads and MoE expert uploads

**December 6, 11:52 Beijing time.** [llama.cpp b13024](https://github.com/ggml-org/llama.cpp/releases/tag/b13024) includes [#33698](https://github.com/ggml-org/llama.cpp/pull/33698). Instead of reading a large block, uploading it and synchronizing before moving on, it uses 32 pinned 2 MiB staging slots per device. Ready slots upload immediately and are reused after a completion event. Pinned staging drops from **512 to 64 MiB per device**. Transfers still stage through host memory, not straight from SSD to GPU.

In two cold-cache DeepSeek-V4-Flash runs on DGX Spark, compared with the earlier direct-I/O path, the 418-token prompt took **15.62/15.94 seconds before and 9.53/9.26 after**. Decode rose from **4.18/4.27 to 4.50/4.57 tokens/s**. The gain was clearer for cold prompt ingestion in this test; it is not an estimate for warm-cache or long-context services.

## 3. Diffusion services can select LoRA per request

**December 6, 14:10 Beijing time.** [SGLang #55146](https://github.com/sgl-project/sglang/pull/55146) merges request-scoped adapter selection into main. Requests can select an adapter and scale without changing server defaults for other requests. By default, choices must be registered or already loaded by the server. One service instance can offer several styles without changing the global default; measure adapter cache behavior and waits under concurrency before claiming a resource or multi-tenant throughput gain.

## 4. Check deployment output shapes after the YOLO update

**December 6, 09:16 Beijing time.** [Ultralytics v8.4.228](https://github.com/ultralytics/ultralytics/releases/tag/v8.4.228) raises the default detection limit from **300 to 1,000** for prediction, tracking and most exports. Validation still defaults to 300 and Sony IMX500 export is capped at 500. Segmentation now returns masks at the original input size by default, which can increase memory. Dense scenes can retain more boxes, but callers assuming fixed output shapes, post-processing buffers or mask dimensions should verify their configuration. This is not a model architecture update.

## Also: Qwen4’s verifier row limit

[vLLM #71973](https://github.com/vllm-project/vllm/pull/71973) merged December 6 at 11:59 Beijing time. On one MI350X, concurrency-one mean TPOT moved from about **2.11 to 1.40 ms**; at concurrency 16 the test exceeded the specialized row limit, with almost no gain. The performance test fixed synthetic acceptance length. [Today’s illustrated explainer]({{ '/en/2026/12/07/qwen4-flydsl-decode-verifier-rows/' | relative_url }}) separates backbone fusion from the drafter fix.
