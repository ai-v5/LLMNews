---
title: "AI Daily: Engram Tables Move to Host DRAM, SSD Expert Loads Go Pipelined"
date: 2026-12-07T05:30:00+08:00
summary: "SGLang adds an Ascend Engram host pool and llama.cpp overlaps SSD reads with expert uploads; plus per-request diffusion LoRA and YOLO output-default changes."
last_modified_at: "2026-12-22"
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
permalink: /en/2026/12/07/ai-daily-engram-host-pool-expert-ssd/
translated_on: "2026-12-22"
source_sha256: "d0bbf89f0ff2411262258cad1e2829a341c774abbdf273514b0e5d3f73bb7f71"
---

## Key takeaways

Two DeepSeek-related changes today move data, but they touch different data, different storage tiers, and different bottlenecks. SGLang puts Engram lookup tables in Ascend host DRAM to free accelerator memory. llama.cpp pulls MoE experts from SSD into cache while overlapping disk reads with uploads to shorten cold-cache prompt reads. Also on the serving side: per-request LoRA selection for diffusion, and updated default output shapes in YOLO.

Window: December 6, 05:30 to December 7, 05:30 Beijing time. Timestamps mark the merge to main or release; performance numbers come from each project author’s test records.

## 1. DeepSeek-V4.1 Engram tables can live in Ascend host DRAM

On December 6 at 11:43 Beijing time, [SGLang #52723](https://github.com/sgl-project/sglang/pull/52723) merged an optional MemFabric host pool into main. A3 reads from mapped memory and dequantizes during the lookup; A5 uses `entry_gather`. Both paths avoid having the CPU copy lookup results separately on every decode step. Only Engram lookup tables move to host DRAM—this is separate from offloading attention KV or expert weights to SSD.

In a single mixed-engine comparison on eight 950PR devices, startup logs show per-rank device memory dropping from 71.10 GB to 53.44 GB, at the cost of 23 GiB of host DRAM per owner. With output fixed at 128 tokens, mean TPOT shifted from 38.183 to 38.030 ms/token, essentially flat. The author’s breakdown shows raw reads from HBM remain faster; the host-pool path also changed communication and dequantization, which closed the gap. When evaluating this option, I would tally three numbers: how much extra KV fits in the freed device memory, how much host DRAM you pay, and whether serving latency moves under matched conditions.

## 2. llama.cpp pipelines SSD reads with MoE expert uploads

On December 6 at 11:52 Beijing time, [llama.cpp b13024](https://github.com/ggml-org/llama.cpp/releases/tag/b13024) shipped [#33698](https://github.com/ggml-org/llama.cpp/pull/33698). The previous path read a large block, uploaded it, synchronized, and only then read the next block. The new design allocates 32 pinned 2 MiB staging slots per device, uploads each slot as soon as its read finishes, and uses events to govern slot reuse. Pinned staging drops from 512 MiB to 64 MiB per device, shrinking the pinned staging footprint substantially. Transfers still stage through host memory before reaching the GPU.

In cold-cache DeepSeek-V4-Flash runs on DGX Spark—against an earlier baseline that already used direct I/O—two 418-token prompt runs dropped from 15.62 / 15.94 s to 9.53 / 9.26 s, cutting cold-cache prompt wait sharply. Decode edged up from 4.18 / 4.27 to 4.50 / 4.57 tok/s, a much smaller gain. Because the speedup concentrates in cold-cache prompt reads, test warm-cache and long-context workloads separately.

## 3. Diffusion serving adds per-request LoRA selection

On December 6 at 14:10 Beijing time, [SGLang #55146](https://github.com/sgl-project/sglang/pull/55146) landed on main. Requests can specify an adapter and scale, while requests without those parameters stick with server defaults. By default, callers can pick only adapters that are registered or already loaded on the server. The immediate win is serving multiple styles from one instance without touching global defaults. Before judging resource savings or multi-tenant performance, measure adapter cache behavior and wait times under concurrency.

## 4. YOLO changes default output shapes—check downstream callers before upgrading

On December 6 at 09:16 Beijing time, [Ultralytics v8.4.228](https://github.com/ultralytics/ultralytics/releases/tag/v8.4.228) raised the default detection cap from 300 to 1,000 for prediction, tracking, and most exports. Validation stays at 300 by default, and Sony IMX500 export is capped at 500. Segmentation now defaults to masks at the original input resolution, which can raise memory usage. This release changes output defaults. Dense scenes retain more boxes, so callers that hard-code output shapes, post-processing buffers, or mask dimensions need to verify their config explicitly before upgrading.

## Also: Qwen4’s verifier row limit

[vLLM #71973](https://github.com/vllm-project/vllm/pull/71973) merged on December 6 at 11:59 Beijing time. On a single MI350X at concurrency 1, mean TPOT dropped from roughly 2.11 ms to 1.40 ms; at concurrency 16, it exceeded the specialized verifier row limit and the speedup largely disappeared. The author’s benchmark fixed a synthetic acceptance length. For the split between backbone fusion and the drafter fix, see [today’s illustrated explainer]({{ '/en/2026/12/07/qwen4-flydsl-decode-verifier-rows/' | relative_url }}).
