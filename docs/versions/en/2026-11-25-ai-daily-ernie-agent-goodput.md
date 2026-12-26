---
layout: post
permalink: /en/2026/11/25/ai-daily-ernie-agent-goodput/v1/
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
translated_on: "2026-12-03"
source_sha256: d1ec02e0c94e17c3817df0e9a5ad7e8c70db9b5dd4f67572e88cb7db88f39cbd
lang: en
version_of: /en/2026/11/25/ai-daily-ernie-agent-goodput/
alternate: /2026/11/25/ai-daily-ernie-agent-goodput/v1/
---

**ERNIE 5.5 Flash Preview opens its post-training weights. A 1M context still requires a separate memory budget.** Today's inference experiments make a related point: GPU utilization, a popular operator's speedup, and scores among completed tasks each omit something about how much work the system actually delivers.

Coverage runs **05:34 November 24 to 05:34 November 25, Beijing time**. Papers qualify by their arXiv announcement within the window. Author submissions may be earlier. Product migrations appear by their announced effective date, distinct from the original notice.

## 1. ERNIE 5.5 Flash Preview releases 280B/14B weights, with hardware limits on 1M context

**November 24.** [Baidu and vLLM's day-zero notes](https://vllm.ai/blog/2026-11-24-ernie-5-5-flash-preview) and the [model card](https://huggingface.co/baidu/ERNIE-5.5-Flash-Preview) confirm downloadable weights for the previously API-only Preview. Preview uses Apache 2.0. The earlier Base keeps its own license. The model has 280B total parameters and activates 14B per token. The default package combines MXFP4 routed experts with FP8 elsewhere. FP8 and BF16 packages are also available, all with DSpark draft heads. It remains a preview during post-training. Budget weight loading against the full package, separately from the 14B active count.

Of 43 layers, 37 HCA layers compress each 128 tokens into a history entry and keep a 128-token sliding window. Six MLA-DSA layers select the top 2048 from full history. For 1,048,576 tokens, ignoring windows, indexes, and alignment, the six DSA layers account for roughly 95% of all retained history entries. **That is a count of entries, not a fraction of bytes**, since representations may differ. Using 2048 in place of history length would undercount memory. The [official deployment code](https://github.com/baidu/vLLM-ERNIE#serve) sets its four-GPU Preview example to 128K. Its 8×80 GB FP8 example says it supports 256K but cannot reach 1M. Account separately for weights, resident KV and indexes, and long-prefill temporary storage.

## 2. MASSys: under load, scores on finished tasks can diverge from on-time delivery

**November 24 arXiv announcement.** [MASSys v1](https://arxiv.org/html/2611.28671v1) replays real multi-agent workflows across serving stacks. Across three paired seeds on two H200s, raising total submission intensity from 0.05 to 0.10 jobs/s reduced the five backends' average completion fractions by about **32–40 percentage points within a common 30-minute arrival window**. Each job did not receive an independent 30-minute deadline. A lower fraction alone cannot establish fewer completions per hour.

In one ResearchBench seed, Continuum/vLLM-Omni produced scorable outputs for 22/22 and then 23/40 jobs. Mean cosine score among scored jobs rose from 0.777→0.785, while the score over all submissions fell from 0.777→0.451. The two sets of submissions differed, so neither change isolates model quality. Scoring survivors alone hides delivery losses. Report submissions, on-time scorable results, surviving-job latency, and scores together. For agentic RL, separately count complete, eligible, unexpired trajectory groups actually admitted to training. A service failure is distinct from the model earning zero reward.

## 3. The same four GPUs can lose most requests at 50% or 99.7% utilization

**November 24 arXiv announcement.** A [five-way SGLang architecture comparison](https://arxiv.org/html/2611.29104v1#S5) replayed fixed requests on Qwen3-8B on the same four-A100-40GB server. At 32K input, a 32-token output cap, and 0.8 req/s, fixed TP2 prefill + TP2 decode failed **92.92%** of requests at only **50.1%** mean GPU utilization. Unified TP4 failed **89.58%** at **99.7%** mean utilization and a peak scheduler queue of 145. Four single-GPU replicas delivered **4.732 s** P95 end-to-end latency. At 0.4 req/s, PP4 cut P95 time to first token from 3.806 s for the single-GPU-replica layout to 1.554 s.

This small model fits one GPU, and the experiment tests static partitions, so it does not rank P/D disaggregation universally. The transferable diagnostic is to check sustained growth of each phase's queue, add KV handoff cost, and count requests/s meeting both latency targets. Those observations can distinguish a need to rebalance phases, add replicas, or reduce parallel communication.

## 4. IndexerStage trades index residency in HBM for a layerwise bandwidth budget

**November 24 arXiv announcement.** [IndexerStage v1](https://arxiv.org/html/2611.28625v1) explains that DSA reads only selected latent KV after top-k selection, but Indexer-K must scan all visible history to select positions. The prototype streams sealed Indexer-K pages by layer and reuses local HBM through shared staging, avoiding simultaneous residency for all layers' historical indexes. Its scheduler checks whether the link can deliver each layer's data on time.

The paper used **16 H800s for execution plus 16 H800s for backing storage and transport** over NVLink/NVSwitch. It did not test SSDs. Against host-memory-backed HiSparse, static decode throughput over 16K–64K was 1.08–1.14×. At a fixed latent-KV backing path, a larger batch at 64K still gained 1.10×, whereas enabling streaming at fixed batch 24 increased time per output token by 2.42%. Freed capacity pays when batching gains cover layerwise transfers. Include backing GPUs in per-GPU throughput and deployment cost. This implementation differs from ERNIE's FlashIndexer.

## 5. GC-MoE K3 separates roles within the GPU to locate the bottleneck

**November 24 arXiv announcement.** [GC-MoE K3 v1](https://arxiv.org/html/2611.30542v1#S5) uses CUDA Green Contexts to allocate dispatch and expert computation to different SM partitions. Readiness signals from ranks owning each token's required experts trigger completion. Across 24 synthetic EP8/16/32 shapes on GB200, the full MoE FFN sublayer averaged a **1.1324×** latency speedup over a **same-run** SGLang-style reference. At EP32, it reached 1.2222× for two tokens per rank and 1.0413× at 128 tokens.

The test replays one layer in a CUDA Graph and measures the maximum of per-rank median latencies. It does not measure full-model decode, real routing skew, or tail latency. A historical vLLM comparison used a different software environment. Before production adoption, measure the sublayer's share of a full decode step, particularly at low concurrency and under rank imbalance.

## 6. Volcengine Ark retires selected older models, with distinct recommended and automatic replacements

**November 24 at 14:00 Beijing time.** [Ark's tenth retirement notice](https://docs.volcengine.com/docs/ark/model-deprecation-notice?lang=zh) lists the effective service shutdown. For example, the recommended manual migration for `deepseek-v4-pro-260425` is `deepseek-v4-1-flash-261017`, whereas the automatic replacement listed is `deepseek-v4-1-flash-economy-261017`. Automatic replacement applies only to the endpoint types identified in the notice. Code passing old model IDs directly cannot assume a redirect. Some SKUs have different retirement dates. This is a lifecycle change for specific Ark versions, not a DeepSeek-wide shutdown. We did not test migration on customer endpoints.

**Further reading.** Our [Loop-PP feature]({{ '/en/2026/11/25/loop-pp-recurrent-training/' | relative_url }}) examines a similar trap on the training side: shared weights save memory while recurrence creates new pipeline waits.
