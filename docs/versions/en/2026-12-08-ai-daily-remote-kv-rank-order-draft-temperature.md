---
title: "AI Daily | Remote SSDs serve KV, and rank order changes training time on 128 NPUs"
date: "2026-12-08T05:30:00+08:00"
summary: "CENT$ prices the remote KV trade-off; Ascend placement, Kimi INT4 and draft temperature bring measurable changes."
section: "daily"
label: "AI News"
tags: ["KV cache", "Distributed training", "Inference", "MoE"]
demo: false
permalink: /en/2026/12/08/ai-daily-remote-kv-rank-order-draft-temperature/v1/
translated_on: "2026-12-08"
source_sha256: 943e975206878c4822d1b2d34ac7de0b1a47638f2c09302b4930f825e5dbbe07
sources:
  - title: "CENT$ remote KV paper v1"
    url: "https://arxiv.org/html/2612.07902v1"
  - title: "The Rank-Provenance Gap v1"
    url: "https://arxiv.org/html/2612.06664v1"
  - title: "SGLang: NVLink-C2C page copies"
    url: "https://github.com/sgl-project/sglang/pull/55753"
  - title: "SGLang: gfx950 INT4 MoE"
    url: "https://github.com/sgl-project/sglang/pull/55953"
  - title: "vLLM: draft temperature scale"
    url: "https://github.com/vllm-project/vllm/pull/72219"
  - title: "vLLM Ascend: P/D example proxy"
    url: "https://github.com/vllm-project/vllm-ascend/pull/24911"
layout: post
lang: en
version_of: /en/2026/12/08/ai-daily-remote-kv-rank-order-draft-temperature/
alternate: /2026/12/08/ai-daily-remote-kv-rank-order-draft-temperature/v1/
---

Checked through **05:30 Beijing time on December 8**, covering approximately the previous 24 hours. Paper listing dates and merge timestamps are distinct. A merge does not imply a stable release. Figures are author reports or marked calculations; LLMNews did not rerun the benchmarks.

## 1. How much serving throughput survives an SSD-backed remote KV pool?

**Listed by arXiv on December 7.** [CENT$](https://arxiv.org/html/2612.07902v1) attaches four CXL hybrid devices to the storage side, with 8 TB of SSD backing and 128 GB of staging DRAM on the devices. The serving GPUs do not join a CXL fabric. The manager stages a window into device DRAM, sends it to GPU HBM through GPUDirect RDMA, and releases the staging space after successful local send completion.

On two compute nodes with eight H200s, the authors replay Opus 4.5 and Kimi-K2 coding-agent traces with Qwen3-Coder-30B-A3B. Relative to 1.5 TB of remote DRAM, total input-plus-output throughput is **82.7% / 95.2%**, while P99 TTFT is **20.61% / 16.90%** higher. Assuming $5,000 per controller, the component estimate is **$31K vs $108K** for the remote pool, a roughly 71% reduction. This is neither whole-system TCO nor an equal-capacity quote. A separate “one-tenth” wording is close only when controller costs are omitted. Another arm uses a CPU/SPDK CMX emulator, not measured BlueField-4 hardware.

## 2. Reordering ranks cuts step time 12.3% on the same 128 NPUs

**Listed by arXiv on December 7.** [The Rank-Provenance Gap](https://arxiv.org/html/2612.06664v1#S5) reports GRPO on 16 hosts and 128 Ascend 910C dies, with nodes and bucketed refit fixed. Mean step time was **178.65 seconds** for historical lexical IP order, **161.19** for uniform order, and **156.70** for chassis-contiguous ranks. At fixed work, that last point corresponds to about 14.0% more steps per second.

Two orders cross chassis four times in the circular neighbor proxy and still differ in speed. The proxy is not a measurement of HCCL links. There is no identity override control through the same launch path; do not generalize across EP/TP layouts. For an actual rollout, record the delivered mapping from global ranks to devices and chassis, plus collective-group membership, after initialization and again after restart.

## 3. SGLang increases parallel KV copies on GB300; short suffixes benefit most

**Merged to main at 00:33 Beijing time on December 8.** [SGLang #55753](https://github.com/sgl-project/sglang/pull/55753) raises NVFP4 HiCache page-row copies from two CTAs to eight on NVLink-C2C hosts; the non-C2C CUDA path keeps two. When all four GB300 GPUs load from host simultaneously, the authors report roughly **78→173 GB/s per GPU**. With a cached 64K prefix, eight concurrent requests and 128 new input tokens, median TTFT moves from **188.5 to 170.5 ms**. Adding 16K new inputs instead makes almost no difference, and device hits are unchanged. Faster copies matter when host loads are on the critical path.

## 4. Kimi W4A16 regression: loading the packed byte twice changed the compiler layout

**Merged to the SGLang AMD branch at 18:48 Beijing time on December 7.** [#55953](https://github.com/sgl-project/sglang/pull/55953) changes the gfx950 INT4 MoE kernel to load each packed byte once, then extract both nibbles, and tunes configurations for the tested shapes including Kimi-K2.5/K2.6. The old expression led Triton 3.8 and 3.9 to choose different memory layouts. In a synthetic K2.6 test on four MI355Xs, at concurrency 32 and roughly 8K input / 1K output, throughput fell from **430.5 tok/s** on 3.8 to **130.1** on 3.9; with the full fix on 3.9 it reached **505.6**. This is neither native FP4 nor an isolated unpacking effect. The authors separately checked main; this merge is not a stable release.

## 5. vLLM adds a draft temperature, with verification using the same proposal distribution

**Merged to main at 00:02 Beijing time on December 8.** [vLLM #72219](https://github.com/vllm-project/vllm/pull/72219) adds `draft_temperature_scale`. Target sampling temperature stays fixed, while draft proposal temperature and the proposal probabilities used in rejection sampling must agree. Zero scaling selects greedy drafting; very small positive temperatures are clamped. The earlier patch reports **3.27–13.09%** longer conversation-mean acceptance across eight SPEED-Bench configurations. That is not latency: measure draft cost, verification and final output rate separately.

## 6. An Ascend P/D proxy is 10× faster in a mock, but real-model throughput rises 2.62%

**Merged to the v0.34.0 release branch at 19:47 Beijing time on December 7.** [vLLM Ascend #24911](https://github.com/vllm-project/vllm-ascend/pull/24911) removes a repeated deep copy of long prompts, and its example proxy defaults to four workers. At 64K and concurrency 128, the mock goes from **9.37→95.86 requests/s**. That includes HTTP, callbacks and SSE, not model math or KV transfer. On the same A3 layerwise P/D endpoints running DeepSeek-V4-Flash-0731-W8A8, at 32 concurrent clients and a fixed warm prefix, two-run mean output rate goes from **428.45→439.68 tok/s**, up **2.62%**. This changes both copies and process count; it does not isolate either effect. Check default and callback port changes before deploying.

Separate illustrated explainer: [Why MiniMax MSA2 can miss the same record after shifting it a few tokens]({{ '/en/2026/12/08/minimax-msa2-index-phase-blind-spots/' | relative_url }}).
