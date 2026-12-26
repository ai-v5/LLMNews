---
layout: post
permalink: /en/2026/11/25/ai-daily-ernie-agent-goodput/
title: "AI Daily: ERNIE Opens 280B Weights, and Agent Benchmarks Need to Count Unfinished Tasks"
date: 2026-11-25T05:34:00+08:00
summary: "ERNIE 5.5 Flash Preview releases three weight packages. MASSys measures delivery losses under load. Two experiments isolate P/D allocation and sparse-index bandwidth. A Kimi-shaped MoE operator gets a same-run microbenchmark, and selected older Volcengine Ark models reach retirement."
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
translated_on: '2026-12-26'
source_sha256: ad68ddf8d6da216c92499811eb8f7440c816b2cc7ba110691aea3c308e1d18d4
editorial_version: v2
last_modified_at: '2026-12-26'
---


**ERNIE 5.5 Flash Preview opens its post-training weights. A 1M context still requires a separate memory budget.** Today's inference experiments make a related point: GPU utilization, a popular operator's speedup, and scores among completed tasks each omit something about how much work the system actually delivers.

Coverage runs from 05:34 November 24 to 05:34 November 25, Beijing time. Papers enter by their arXiv announcement within that window (author submissions may be earlier), and product migrations enter by their announced effective date.

## 1. ERNIE 5.5 Flash Preview releases 280B/14B weights, with hardware limits on 1M context

November 24. [Baidu and vLLM's day-zero notes](https://vllm.ai/blog/2026-11-24-ernie-5-5-flash-preview) and the [model card](https://huggingface.co/baidu/ERNIE-5.5-Flash-Preview) confirm downloadable weights for the previously API-only Preview. Preview uses Apache 2.0. The earlier Base keeps its own license. The model has 280B total parameters and activates 14B per token. The default package combines MXFP4 routed experts with FP8 elsewhere. FP8 and BF16 packages are also available, all with DSpark draft heads. It remains a preview during post-training. Budget weight loading against the full package, separately from the 14B active count.

Of 43 layers, 37 HCA layers compress each 128 tokens into a history entry and keep a 128-token sliding window. Six MLA-DSA layers select the top 2048 from full history. For 1,048,576 tokens, ignoring windows, indexes, and alignment, the six DSA layers account for roughly 95% of all retained history entries. **That is a count of entries, not a fraction of bytes**, since representations may differ. Using 2048 in place of history length would undercount memory. The [official deployment code](https://github.com/baidu/vLLM-ERNIE#serve) sets its four-GPU Preview example to 128K. Its 8×80 GB FP8 example says it supports 256K but cannot reach 1M. Account separately for weights, resident KV and indexes, and long-prefill temporary storage.

## 2. MASSys: under load, agent scores and on-time delivery diverge

November 24 arXiv announcement. [MASSys v1](https://arxiv.org/html/2611.28671v1) replays real multi-agent workflows across five serving stacks. Across three paired seeds on two H200s, raising total submission rate from 0.05 to 0.10 jobs/s cut the five backends' average completion share inside a common 30-minute arrival window by about 32–40 percentage points. Each job did not receive an independent 30-minute deadline. A lower fraction alone cannot establish fewer completions per hour.

One ResearchBench seed makes the gap concrete: Continuum/vLLM-Omni delivered scorable outputs for 22/22 jobs, then 23/40. Mean cosine score among scored jobs rose from 0.777→0.785, while the score over all submissions fell from 0.777→0.451. The two sets of submissions differed, so neither change isolates model quality. Scoring survivors alone hides delivery losses. Report submissions, on-time scorable results, surviving-job latency, and scores together. For agentic RL, separately count complete, eligible, unexpired trajectory groups actually admitted to training. A service failure is distinct from the model earning zero reward.

## 3. The same four GPUs drop most requests at both 50% and 99.7% utilization

**November 24 arXiv announcement.** A [five-way SGLang architecture comparison](https://arxiv.org/html/2611.29104v1#S5) replayed fixed requests on Qwen3-8B on the same four-A100-40GB server. At 32K input, a 32-token output cap, and 0.8 req/s, fixed TP2 prefill + TP2 decode failed **92.92%** of requests at only **50.1%** mean GPU utilization. Unified TP4 pushed utilization to 99.7% with a peak scheduler queue of 145, and still failed 89.58%. Four single-GPU replicas delivered 4.732 s P95 end-to-end latency. At 0.4 req/s, PP4 cut P95 time to first token from 3.806 s on the single-GPU-replica layout down to 1.554 s.

This small model fits one GPU, and the experiment tests static partitions, so it does not rank P/D disaggregation universally. The transferable diagnostic is to check sustained growth of each phase's queue, add KV handoff cost, and count requests/s meeting both latency targets. Those observations can distinguish a need to rebalance phases, add replicas, or reduce parallel communication.

## 4. IndexerStage moves indexes out of HBM and creates a layerwise bandwidth budget

November 24 arXiv announcement. [IndexerStage v1](https://arxiv.org/html/2611.28625v1) targets a practical DSA constraint: after top-k selection, decode reads only the chosen latent KV, yet Indexer-K still has to scan all visible history to pick those positions. The prototype streams sealed Indexer-K pages layer by layer and reuses local HBM through a shared staging buffer, avoiding simultaneous residency of every layer's historical indexes. Its scheduler also checks whether link bandwidth can deliver each layer on time.

The paper used **16 H800s for execution plus 16 H800s for backing storage and transport** over NVLink/NVSwitch. It did not test SSDs. Against host-memory-backed HiSparse, static decode throughput over 16K–64K hit 1.08–1.14×. Holding the latent-KV backing path fixed, a larger batch at 64K still returned 1.10×, while turning streaming on at fixed batch 24 pushed time per output token up by 2.42%. Freed capacity pays when batching gains cover layerwise transfers. Include backing GPUs in per-GPU throughput and deployment cost. This implementation differs from ERNIE's FlashIndexer.

## 5. GC-MoE K3 separates roles within the GPU to locate the bottleneck

November 24 arXiv announcement. [GC-MoE K3 v1](https://arxiv.org/html/2611.30542v1#S5) uses CUDA Green Contexts to assign dispatch and expert compute to separate SM partitions, then triggers completion off readiness signals from the ranks owning each token's experts. Across 24 synthetic EP8/16/32 shapes on GB200, the full MoE FFN sublayer averaged a 1.1324× latency speedup over a same-run SGLang-style reference. At EP32, two tokens per rank reached 1.2222×, converging to 1.0413× at 128 tokens—the win shows up mainly at small batch sizes.

These numbers replay a single layer in a CUDA Graph and report the maximum of per-rank median latencies; the historical vLLM comparison in the paper ran in a different software environment. Before adopting this class of kernel optimization in production, measure how much of a full decode step this sublayer actually takes, then verify gains at low concurrency, under real routing skew, and on tail latency.

## 6. Volcengine Ark retires older models, and recommended vs. automatic replacements differ

**November 24 at 14:00 Beijing time.** [Ark's tenth retirement notice](https://docs.volcengine.com/docs/ark/model-deprecation-notice?lang=zh) lists the effective service shutdown. For example, the recommended manual migration for `deepseek-v4-pro-260425` is `deepseek-v4-1-flash-261017`, whereas the automatic replacement listed is `deepseek-v4-1-flash-economy-261017`. Automatic replacement applies only to the endpoint types identified in the notice. Code passing old model IDs directly cannot assume a redirect. Some SKUs have different retirement dates. This is a lifecycle change for specific Ark versions, not a DeepSeek-wide shutdown. We did not test migration on customer endpoints.

**Further reading.** Our [Loop-PP feature]({{ '/en/2026/11/25/loop-pp-recurrent-training/' | relative_url }}) unpacks another easy-to-misread number on the training side: shared weights save memory, while recurrence leaves new waits in the pipeline.
