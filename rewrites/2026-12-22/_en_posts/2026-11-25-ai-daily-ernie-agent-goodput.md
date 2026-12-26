---
layout: post
permalink: /en/2026/11/25/ai-daily-ernie-agent-goodput/
title: "AI Daily: ERNIE Opens 280B Weights, and Agent Benchmarks Need to Count Unfinished Tasks"
date: 2026-11-25T05:34:00+08:00
summary: "ERNIE 5.5 Flash Preview opens three weight packages. MASSys measures task loss under load. Two experiments unpack P/D ratios and sparse-index bandwidth. A Kimi-shaped MoE operator reports a same-run microbenchmark, and a batch of older Volcengine Ark models reaches retirement."
last_modified_at: "2026-12-22"
section: daily
label: "Models, inference, and deployment"
tags: [ERNIE, agents, inference systems, SLO, sparse attention, MoE]
demo: false
sources:
  - title: "Baidu: ERNIE 5.5 Flash Preview weights and license"
    url: "https://huggingface.co/baidu/ERNIE-5.5-Flash-Preview"
  - title: "Baidu and vLLM: November 24 day-zero support and technical notes"
    url: "https://vllm.ai/blog/2026-11-24-ernie-5-5-flash-preview"
  - title: "MASSys, paper v1"
    url: "https://arxiv.org/html/2611.28671v1"
  - title: "SGLang inference partitioning comparison, paper v1"
    url: "https://arxiv.org/html/2611.29104v1#S5"
  - title: "IndexerStage, paper v1"
    url: "https://arxiv.org/html/2611.28625v1"
  - title: "GC-MoE K3, paper v1"
    url: "https://arxiv.org/html/2611.30542v1#S5"
  - title: "Volcengine Ark model retirement announcement"
    url: "https://docs.volcengine.com/docs/ark/model-deprecation-notice?lang=zh"
translated_on: "2026-12-22"
source_sha256: "e901ca1cb6cddc4049b59dea550760103d079b3e88331db540792899fa28874c"
---

ERNIE 5.5 Flash Preview opens its post-training weights, and running a 1M context still calls for a separate memory budget. Today's inference experiments point to the same conclusion: if you judge delivered work purely by GPU utilization, a single operator's speedup, or scores on completed tasks, you miss where jobs are actually dropped.

Coverage runs from 05:34 November 24 to 05:34 November 25, Beijing time. Papers enter by their arXiv announcement within that window (author submissions may be earlier), and product migrations enter by their announced effective date.

## 1. ERNIE 5.5 Flash Preview opens 280B/14B weights, with the 8×80 GB example capped at 256K

November 24. [Baidu and vLLM's day-zero notes](https://vllm.ai/blog/2026-11-24-ernie-5-5-flash-preview) and the [model card](https://huggingface.co/baidu/ERNIE-5.5-Flash-Preview) confirm downloadable weights for the previously API-only Preview. Preview ships under Apache 2.0, while the earlier Base stays on its original license. It remains a preview still in post-training, with 280B total parameters and 14B active per token. The default package combines MXFP4 routed experts with FP8 elsewhere; FP8 and BF16 packages are also offered, and all three include DSpark draft heads. Size weight memory against the full 280B package; 14B reflects per-step compute.

Of the 43 layers, 37 HCA layers compress every 128 tokens into a history entry while keeping a 128-token sliding window, and six MLA-DSA layers pick the top 2048 entries from full history. At 1,048,576 tokens—ignoring windows, indexes, and alignment—those six DSA layers hold roughly 95% of all retained history entries. Because layer representations can differ, that 95% counts entries rather than bytes. Size capacity against the full history length; top-2048 is only how many entries each step reads. In the [official deployment code](https://github.com/baidu/vLLM-ERNIE#serve), the four-GPU Preview example is set to 128K, and the 8×80 GB FP8 example is listed as supporting 256K, short of 1M. Split weights, resident KV and indexes, and temporary long-prefill workspace into three separate budget lines during sizing.

## 2. MASSys: under load, agent scores and on-time delivery diverge

November 24 arXiv announcement. [MASSys v1](https://arxiv.org/html/2611.28671v1) replays real multi-agent workflows across five serving stacks. Across three paired seeds on two H200s, raising total submission rate from 0.05 to 0.10 jobs/s cut the five backends' average completion share inside a common 30-minute arrival window by about 32–40 percentage points. That rate settles across the entire 30-minute arrival window with a shared cutoff time; checking whether throughput actually fell requires measuring completions per hour separately.

One ResearchBench seed makes the gap concrete: Continuum/vLLM-Omni delivered scorable outputs for 22/22 jobs, then 23/40. Among scored tasks alone, mean cosine score edged up 0.777→0.785 and looked healthy; spread across all submissions, it fell 0.777→0.451. The two runs used different submission sets, showing that scoring survivors alone hides dropped deliveries while model quality needs a matched-task comparison. For agent serving evaluations, report submissions, on-time scorable counts, surviving-task latency, and scores together. When moving to agentic RL, I would track one more number: complete, eligible, unexpired trajectory groups actually admitted to training, keeping service failures separate from zero-reward outcomes.

## 3. The same four GPUs drop most requests at both 50% and 99.7% utilization

November 24 arXiv announcement. A [five-way SGLang architecture comparison](https://arxiv.org/html/2611.29104v1#S5) ran Qwen3-8B on one 4×A100-40GB server with fixed request replay. At 32K input, a 32-token output cap, and 0.8 req/s, fixed TP2 prefill + TP2 decode averaged just 50.1% GPU utilization yet failed 92.92% of requests. Unified TP4 pushed utilization to 99.7% with a peak scheduler queue of 145, and still failed 89.58%. Four single-GPU replicas delivered 4.732 s P95 end-to-end latency. At 0.4 req/s, PP4 cut P95 time to first token from 3.806 s on the single-GPU-replica layout down to 1.554 s.

This run uses a small model that fits on one GPU and static partitions, so the real takeaway is the diagnostic workflow: watch whether prefill and decode queues grow continuously, include KV handoff overhead, and count req/s meeting both latency targets. Those three signals tell you right away whether to rebalance phases, add replicas, or cut parallel communication.

## 4. IndexerStage moves indexes out of HBM and creates a layerwise bandwidth budget

November 24 arXiv announcement. [IndexerStage v1](https://arxiv.org/html/2611.28625v1) targets a practical DSA constraint: after top-k selection, decode reads only the chosen latent KV, yet Indexer-K still has to scan all visible history to pick those positions. The prototype streams sealed Indexer-K pages layer by layer and reuses local HBM through a shared staging buffer, avoiding simultaneous residency of every layer's historical indexes. Its scheduler also checks whether link bandwidth can deliver each layer on time.

The testbed pairs 16 execution H800s with 16 H800s acting as backing storage and transport over an all-GPU NVLink/NVSwitch interconnect. Against host-memory-backed HiSparse, static decode throughput over 16K–64K hit 1.08–1.14×. Holding the latent-KV backing path fixed, a larger batch at 64K still returned 1.10×, while turning streaming on at fixed batch 24 pushed time per output token up by 2.42%. The engineering trade is straightforward: freeing HBM pays off only when batching gains outweigh layerwise transfer cost. Put all 16 backing GPUs in the denominator when computing per-GPU throughput or deployment cost. This implementation is also separate from ERNIE's FlashIndexer.

## 5. GC-MoE K3 splits bottlenecks by GPU role instead of relying on headline speedups

November 24 arXiv announcement. [GC-MoE K3 v1](https://arxiv.org/html/2611.30542v1#S5) uses CUDA Green Contexts to assign dispatch and expert compute to separate SM partitions, then triggers completion off readiness signals from the ranks owning each token's experts. Across 24 synthetic EP8/16/32 shapes on GB200, the full MoE FFN sublayer averaged a 1.1324× latency speedup over a same-run SGLang-style reference. At EP32, two tokens per rank reached 1.2222×, converging to 1.0413× at 128 tokens—the win shows up mainly at small batch sizes.

These numbers replay a single layer in a CUDA Graph and report the maximum of per-rank median latencies; the historical vLLM comparison in the paper ran in a different software environment. Before adopting this class of kernel optimization in production, measure how much of a full decode step this sublayer actually takes, then verify gains at low concurrency, under real routing skew, and on tail latency.

## 6. Volcengine Ark retires older models, and recommended vs. automatic replacements differ

November 24 at 14:00 Beijing time. [Ark's tenth retirement notice](https://docs.volcengine.com/docs/ark/model-deprecation-notice?lang=zh) sets the effective shutdown date for this batch of specific model versions, with a few SKUs carrying different cutoff dates. Take `deepseek-v4-pro-260425`: the notice recommends manually migrating to `deepseek-v4-1-flash-261017`, while the table lists `deepseek-v4-1-flash-economy-261017` as the automatic replacement, applicable only to eligible auto-migration endpoints described in the notice. If your service passes old model IDs directly, update the config to the target SKU explicitly rather than counting on a platform redirect. This shutdown applies specifically to these Ark-hosted versions.

**Further reading.** Our [Loop-PP feature]({{ '/en/2026/11/25/loop-pp-recurrent-training/' | relative_url }}) unpacks another easy-to-misread number on the training side: shared weights save memory, while recurrence leaves new waits in the pipeline.
