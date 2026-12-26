---
title: "AI Daily: DeepSeek Harness adds code review, and Kimi's B300 benchmarks meet a first-token limit"
permalink: /en/2026/11/23/ai-daily-harness-kimi-serving/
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
translated_on: '2026-12-26'
source_sha256: fc3e4f76d976b0becb92e2274109e57c59c8e7785b62a0057faa1ba1ab11a2ae
editorial_version: v2
last_modified_at: '2026-12-26'
---

Code review is moving into the agent runtime, while usable serving capacity still depends on first-token latency. Sources were checked through 05:31 Beijing time on November 23, 2026, covering formal public previews or upstream merges from the preceding 24 hours; verify stable releases and public containers separately.

## 1. DeepSeek Harness tracks blockers and review in the client

Alpha.1 shipped at 11:19 on November 22, with the [DeepSeek Harness release notes](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.3-alpha.1) describing an experimental task timeline, GitHub PR review page, GitLab review and merge, and optional connectors for Linear, Notion, Tencent Docs, Feishu, WeCom, Tencent Meeting and DingTalk. The [alpha.2](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.3-alpha.2) release at 19:00 that day reports only a changed Node.js requirement.

A runtime that handles review and task state can track waiting, blockers and subtask progress outside a chat summary. These alpha features improve workflow and observability, with model coding intelligence a separate evaluation. Check real blocker identification, state consistency after resuming, and independent review and merge permissions before adoption.

## 2. Kimi K3.1 Pro's B300 mainline recipe still needs latency qualification

The merge of [vLLM #69264](https://github.com/vllm-project/vllm/pull/69264) at 00:25 on November 23 pins the image and Dynamo version and changes the prefill/decode replica and draft-token settings with concurrency in the B300 disaggregated Dynamo + vLLM recipe. In the [completed earlier sweep](https://github.com/SemiAnalysisAI/InferenceX/actions/runs/44931328829), InferenceX authors reported P90 TTFT of **1.07, 3.84 and 10.72 seconds** with 48, 96 and 660 clients. Both 48 and 96 clients used 1P3D, but draft tokens changed from 5 to 4. The 660-client run used 4P5D, so the curve includes configuration changes beyond concurrency.

The updated [InferenceX #5175](https://github.com/SemiAnalysisAI/InferenceX/pull/5175) moved the 4P5D point from 660 to 600 clients; the author also reports 7.04 seconds, though its [new sweep point](https://github.com/SemiAnalysisAI/InferenceX/actions/runs/45060814796/job/137326484028) was still queued at review, outside the completed sweep. **The 10.72 and 7.04 seconds correspond to different concurrency; same-load speedup remains unestablished.** Serving capacity should first meet TTFT and TPOT targets, then compare useful output and GPU counts. Report model-generated output separately from input and cache-hit tokens.

## 3. Inkling-2-Mini's 5090 kernel improvements shave about 7.5% off end-to-end ITL

[vLLM #69168](https://github.com/vllm-project/vllm/pull/69168) merged at 08:09 on November 22; reported RTX 5090 measurements show short-convolution projection dropping from **13.9 to 2.0 µs** at M=8, N=32. Outputs this narrow starve the parallel tiles; Split-K distributes FP32 partial sums across CTAs and merges in fixed partition order, establishing merge order but leaving unsplit-path bitwise equality and Tensor Core internal accumulator width to other tests.

The end-to-end experiment bundles three changes, including loop blend and Q/K/V merging; the author used Inkling-2-Mini + DSpark, synthetic traffic and concurrency one, obtaining average ITL **10.70 → 9.89/9.91 ms** in two fresh-server comparisons. This latency gain is well short of sevenfold model-wide speedup. A GB10 reviewer measured the same shape's short convolution at **15.1 → 2.6 µs** separately and provided no matching end-to-end ITL; make selection decisions with the hotspot shape distribution, kernel runtime and full-system timings considered separately.

## 4. Mainline startup supports the DFlash2 anchor-first layout

The merge of [vLLM #68827](https://github.com/vllm-project/vllm/pull/68827) at 00:07 on November 23 handles formerly rejected checkpoints marked `sample_from_anchor: true`. Configuration now distinguishes K queries in anchor-first from K+1 in ordinary layout, giving KV lookahead and convolution chunks a consistent width. Using the public Qwen3.8-27B-DFlash2-Exp draft configuration, the author reported acceptance length 6.03 after startup. A separate ordinary-layout draft matched all 128 outputs.

This makes model artifacts compatible with runtime layout and allocation conventions; same-model speed A/B data are absent, and acceptance length cannot stand in for full decode acceleration. Establish which checkpoints start correctly before matched-workload TPOT, verification cost and acceptance-length comparisons.

## 5. MiniMax-H3 front-loads the first video's compilation cost

Three SGLang changes merged between 02:37 and 02:39 on November 23: [Vision tower warmup #52225](https://github.com/sgl-project/sglang/pull/52225) schedules some cuDNN JIT work before readiness. A single comparison with two B300s, encoder TP2 and a blank compilation cache cut the first 16:9 keyframe request's **text-encoding phase from 7.182 to 2.676 seconds**. FL2VA start-to-healthy took longer, **190.38 to 204.85 seconds**. [Triton change #52224](https://github.com/sgl-project/sglang/pull/52224) avoids some shape-triggered recompiles, while a new top-k bucket still triggers compilation.

[Dual-partition deployment #52023](https://github.com/sgl-project/sglang/pull/52023) lets one service share a text encoder and two VAEs between FL2VA and Ref2VA; each DiT requires about 61.73 GiB of weights that may be moved between requests if memory runs short. Acceptance should cover startup-to-healthy, first-request latency by phase and mixed-traffic weight switches; the 7.182 → 2.676 second saving concerns one phase.

## 6. MooncakeTransport streamlines some SGLang CPU planning work

The merge of [SGLang #46460](https://github.com/sgl-project/sglang/pull/46460) at 17:43 on November 22 puts Mooncake buffer registration, plan execution and lifetime management under a common Transport interface, preserving protocol and wire format. In the author's early CPU mock, median planning shrank from **46 to 10 ms** at 72 layers and 2,048 page groups per layer, but at 16 per layer grew from **0.28 to 0.33 ms**. On two H100s, Qwen3-8B 1P1D throughput was essentially flat, including **8.90 req/s → 8.90 req/s** under high concurrency. These timings precede the final rebase, and end-to-end Ascend behavior still needs testing.

Highly fragmented KV makes host page-table preparation and registration lifetime potentially more important to optimize than RDMA itself. Test real transfers beyond a CPU mock and track fragmentation, planning time, TTFT and buffer reclamation safety after failure together.

Related reading: [Two vLLM prefix-cache fixes]({{ '/en/2026/11/23/vllm-kv-contiguous-prefix-offload/' | relative_url }}), a separate path where KV stored in CPU memory or disk may still fail to make a contiguous prefix for the following request.
