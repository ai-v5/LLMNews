---
title: "AI Daily: DeepSeek Harness adds code review, and Kimi's B300 benchmarks meet a first-token limit"
permalink: /en/2026/11/23/ai-daily-harness-kimi-serving/v1/
date: 2026-11-23T05:31:00+08:00
summary: "DeepSeek Harness alpha adds a task timeline and review tools. After a Kimi K3.1 Pro B300 recipe update, first-token latency still needs checking at high concurrency. Also covered: Inkling's small matrices, DFlash2 startup compatibility, SGLang video cold starts and KV transfers."
section: daily
label: "AI news"
tags: [DeepSeek, Kimi, B300, vLLM, SGLang, inference performance]
demo: false
sources:
  - title: "DeepSeek Harness 0.2.3-alpha.1 release notes"
    url: "https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.3-alpha.1"
  - title: "vLLM #69264: Kimi B300 disaggregated prefill/decode recipe"
    url: "https://github.com/vllm-project/vllm/pull/69264"
  - title: "vLLM #69168: Inkling small-M matrix kernel"
    url: "https://github.com/vllm-project/vllm/pull/69168"
  - title: "vLLM #68827: DFlash2 anchor-first layout"
    url: "https://github.com/vllm-project/vllm/pull/68827"
  - title: "SGLang #52225: MiniMax-H3 vision tower warmup"
    url: "https://github.com/sgl-project/sglang/pull/52225"
  - title: "SGLang #46460: MooncakeTransport"
    url: "https://github.com/sgl-project/sglang/pull/46460"
translated_on: "2026-12-03"
source_sha256: e3058ee1a8e587d711223e67d803641194f45d72cb154a2d1d259e7295cbae32
layout: post
lang: en
version_of: /en/2026/11/23/ai-daily-harness-kimi-serving/
alternate: /2026/11/23/ai-daily-harness-kimi-serving/v1/
---

Sources were checked through 05:31 Beijing time on November 23, 2026. The items below were official public previews or upstream merges from the preceding 24 hours. Availability in stable releases and public containers is a separate milestone.

## 1. DeepSeek Harness brings task blockers and code review into the client

**Alpha.1 shipped at 11:19 on November 22.** The [DeepSeek Harness release notes](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.3-alpha.1) list an experimental task timeline, a GitHub PR review page, GitLab review and merge, and optional connectors for Linear, Notion, Tencent Docs, Feishu, WeCom, Tencent Meeting and DingTalk. The [alpha.2](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.3-alpha.2) notes at 19:00 the same day list only a Node.js requirement change.

**Why it matters.** Review and task status are becoming runtime features. Waiting for review, blockers and subtask progress can be tracked outside a chat summary. This is evidence about workflow and observability, with no measure of model coding ability. Before adoption, test whether users can locate a real blocker, whether state stays consistent after resumption and whether review and merge permissions can be separated. This is an alpha release.

## 2. Kimi K3.1 Pro's B300 recipe reaches mainline. Highest concurrency alone says little about usable throughput

**[vLLM #69264](https://github.com/vllm-project/vllm/pull/69264) merged at 00:25 on November 23.** The disaggregated Dynamo + vLLM recipe for B300 pins the image and Dynamo version and varies prefill/decode replicas and draft-token settings by concurrency. In the [completed earlier sweep](https://github.com/SemiAnalysisAI/InferenceX/actions/runs/44931328829), InferenceX authors reported P90 TTFT of **1.07, 3.84 and 10.72 seconds** at 48, 96 and 660 clients. The 48- and 96-client runs both used 1P3D, but draft tokens changed from 5 to 4. The 660-client point used 4P5D. Concurrency was only one of the variables in this curve.

A new revision of [InferenceX #5175](https://github.com/SemiAnalysisAI/InferenceX/pull/5175) changed the 4P5D measurement from 660 clients to 600. The author separately reported 7.04 seconds, but the corresponding [new sweep point](https://github.com/SemiAnalysisAI/InferenceX/actions/runs/45060814796/job/137326484028) was still queued at review and lay outside the old sweep. **Comparing 10.72 with 7.04 seconds at different concurrency cannot establish a same-load speedup.** To assess serving capacity, filter for points meeting TTFT and TPOT targets before comparing useful output and GPU counts. Count input, cache-hit and model-generated tokens separately when reporting output throughput.

## 3. Inkling-2-Mini: a microsecond kernel gain on the 5090 cuts end-to-end ITL by about 7.5%

**[vLLM #69168](https://github.com/vllm-project/vllm/pull/69168) merged at 08:09 on November 22.** On an RTX 5090, short-convolution projection fell from **13.9 to 2.0 µs** at M=8, N=32. A narrow output exposes too few parallel tiles. Split-K lets multiple CTAs compute FP32 partial sums, then merges them in fixed partition order. This establishes merge order, leaving bitwise equality with the unsplit path and Tensor Core internal accumulator width unproven.

The end-to-end test combined three changes, including loop blend and merged Q/K/V. Using Inkling-2-Mini + DSpark, synthetic load and concurrency one, the author reported mean ITL of **10.70 → 9.89/9.91 ms** in two fresh-server comparisons. That latency change is far smaller than a sevenfold model-wide speedup. A GB10 reviewer separately measured **15.1 → 2.6 µs** for the same-shaped short convolution, without a matched end-to-end ITL test. For selection, examine the distribution of hotspot shapes, kernel times and end-to-end performance separately.

## 4. DFlash2 anchor-first drafts can now start on the mainline path

**[vLLM #68827](https://github.com/vllm-project/vllm/pull/68827) merged at 00:07 on November 23.** The old path rejected checkpoints declaring `sample_from_anchor: true`. The runtime now reads the configuration to distinguish K queries in anchor-first from K+1 in the ordinary layout and uses a common width for KV lookahead and corresponding convolution chunks. With the public Qwen3.8-27B-DFlash2-Exp draft configuration, the author reported an acceptance length of 6.03 after startup. All 128 comparison outputs matched for a separate ordinary-layout draft.

**Why it matters.** This connects model artifacts to runtime layout and allocation conventions. It provides no same-model speed A/B, and acceptance length alone cannot establish overall decode speedup. First verify which checkpoints start correctly, then compare verification cost, TPOT and acceptance length under the same workload.

## 5. MiniMax-H3 moves compilation from the first video request to startup

**Three SGLang changes merged between 02:37 and 02:39 on November 23.** [Vision tower warmup #52225](https://github.com/sgl-project/sglang/pull/52225) moves some cuDNN JIT work before readiness. In one comparison with two B300s, encoder TP2 and an empty compilation cache, the **text-encoding phase** of the first 16:9 keyframe request fell from **7.182 to 2.676 seconds**. FL2VA process-start-to-healthy rose from **190.38 to 204.85 seconds**. [Triton change #52224](https://github.com/sgl-project/sglang/pull/52224) reduces shape-triggered recompiles, although a new top-k bucket still triggers compilation.

[Dual-partition deployment #52023](https://github.com/sgl-project/sglang/pull/52023) allows FL2VA and Ref2VA to share a text encoder and two VAEs in one service. Each DiT still requires about 61.73 GiB of weights, which may move as requests switch if memory is tight. Record startup-to-healthy, first-request latency by phase and weight switches under mixed traffic. The 7.182 → 2.676 second gain measures one phase of the video request.

## 6. SGLang extracts MooncakeTransport and reduces part of CPU planning overhead

**[SGLang #46460](https://github.com/sgl-project/sglang/pull/46460) merged at 17:43 on November 22.** The refactor consolidates Mooncake buffer registration, plan execution and lifecycle in a common Transport interface while preserving the wire protocol and format. In the author's early CPU mock, median planning time fell from **46 to 10 ms** at 72 layers and 2,048 page groups per layer. With only 16 groups per layer, it rose from **0.28 to 0.33 ms**. A two-H100 Qwen3-8B 1P1D comparison showed essentially unchanged throughput, including **8.90 req/s → 8.90 req/s** at high concurrency. Performance figures predate the final rebase. End-to-end Ascend behavior was unverified.

**Why it matters.** When KV is highly fragmented, host page-table preparation and registration lifetime may deserve more attention than RDMA itself. Real transfers require their own tests beyond a CPU mock. Track fragmentation, planning time, TTFT and safe buffer reclamation after failure together.

Related reading: [Two vLLM prefix-cache fixes]({{ '/en/2026/11/23/vllm-kv-contiguous-prefix-offload/' | relative_url }}). These concern a different path. KV already written to CPU memory or disk may still fail to form a contiguous prefix on the next request.
