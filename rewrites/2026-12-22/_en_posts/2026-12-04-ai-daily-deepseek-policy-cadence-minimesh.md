---
title: "AI Daily: DeepSeek sets conditions for withholding open weights; speculative decoding accounts per request"
date: 2026-12-04T05:34:00+08:00
summary: "DeepSeek outlines its systemic risk policy, and OpenAI and SpaceX update their Grok Build deal. Three systems papers examine long-context traffic, speculative decoding queues, and small-cluster interconnects."
last_modified_at: "2026-12-22"
section: daily
label: "AI Daily"
tags: ["AI news", "Inference", "Open models"]
demo: false
permalink: /en/2026/12/04/ai-daily-deepseek-policy-cadence-minimesh/
translated_on: "2026-12-22"
source_sha256: "62692860ec4f7c60af396819134670578a469f8ecbff3f778358783524288f17"
sources:
  - title: "DeepSeek systemic risk management policy summary"
    url: "https://fe-static.deepseek.com/chat/transparency/b1175a43248a48eecf814aea5f31a97ee12a229b3f11fc782d68e3d89424752e.pdf"
  - title: "The Wall Street Journal, December 3 coverage"
    url: "https://www.wsj.com/tech/ai/deepseek-could-limit-its-most-powerful-models-citing-cyberattacks-7ba7c756"
  - title: "OpenAI’s update on Cursor"
    url: "https://openai.com/index/our-decision-on-cursor-following-its-acquisition-by-spacex/"
  - title: "Reuters, December 3 coverage"
    url: "https://www.reuters.com/business/media-telecom/openai-spacex-reach-deal-bring-openai-models-grok-build-2026-12-03/"
  - title: "arXiv December 3 public listing"
    url: "https://arxiv.org/list/cs.DC/recent"
  - title: "Lightning Context Parallel v1"
    url: "https://arxiv.org/html/2612.04363v1"
  - title: "Cadence v1"
    url: "https://arxiv.org/html/2612.04294v1"
  - title: "MiniMesh v1"
    url: "https://arxiv.org/html/2612.03838v1"
---

This brief rounds up updates before December 4, 2026, 05:30 Beijing time: two industry stories (DeepSeek’s risk policy and the Grok Build agreement) and three inference and communication systems papers listed publicly on arXiv on December 3.

## 1. DeepSeek sets out what triggers withholding open weights

This is a release gate split by deployment channel, and no specific model has been announced as closed.

DeepSeek’s [policy summary](https://fe-static.deepseek.com/chat/transparency/b1175a43248a48eecf814aea5f31a97ee12a229b3f11fc782d68e3d89424752e.pdf) carries only “December 2026” on its cover with no exact release time; [The Wall Street Journal reported on it on December 3 at 17:24 UTC](https://www.wsj.com/tech/ai/deepseek-could-limit-its-most-powerful-models-citing-cyberattacks-7ba7c756). Under the policy, any model that meets or exceeds a frontier reference in a risk domain must pass a red-line analysis, with an internally documented margin of safety, before its weights can be opened.

That splits a single model across two possible outcomes: hosted access stays open while weight downloads wait. Hosted services can tighten restrictions after launch, whereas downloaded weights are hard to recall, so the bar for evidence naturally differs. Neither future model evaluations nor which release would trigger the rule appear in the summary.

## 2. Grok Build keeps OpenAI models, avoiding an immediate migration

Teams running OpenAI models inside Grok Build (formerly Cursor) do not have to rush a migration because of the earlier cutoff plan.

[OpenAI updated its statement on December 2](https://openai.com/index/our-decision-on-cursor-following-its-acquisition-by-spacex/); [Reuters reported on December 3 at 00:04 UTC](https://www.reuters.com/business/media-telecom/openai-spacex-reach-deal-bring-openai-models-grok-build-2026-12-03/). The new agreement preserves existing OpenAI model access inside Grok Build and plans to bring Astra to more developers and businesses. OpenAI says the deal strengthens protections around model and output use, though the full contract, expansion list, and rollout date remain undisclosed.

On the ground, which models you can buy and whether existing quotas hold still depend on upcoming product and contract terms.

## 3. Lightning CP: Pack long-context transfers into the attention kernel

For long-context parallelism, scheduling inter-device traffic into compute by tile and dependency is more instructive than comparing standalone collective bandwidth.

[Public on December 3, v1](https://arxiv.org/list/cs.DC/recent). The [paper](https://arxiv.org/html/2612.04363v1) splits warp roles inside FlashAttention-4: a transfer warp writes tiles over NVLink directly into the layout the receiving GPU needs for compute, while the remaining warps compute as tiles arrive. Across four shape families on eight B200s, the kernel hits a 1.39× geometric-mean speedup over the fastest baseline for each shape; at the Transformer forward layer for LLM prefill, latency drops 4%–17%, which is the number to watch for real gains.

These measurements cover single-node forward prefill. Cross-node traffic, backward passes, and serving tail latency remain untested here.

## 4. Cadence: Account for speculative decoding per request

Mean acceptance length in a benchmark table will not tell you which requests are stuck waiting. Track SLO-qualified throughput and end-to-end tail latency before rolling out speculation.

[Public on December 3, v1](https://arxiv.org/list/cs.DC/recent). [Cadence](https://arxiv.org/html/2612.04294v1) keeps a per-request ledger across each batch, tracking emitted tokens and shared step time against an ordinary autoregressive baseline—fast-finishing requests do not pay extra verification time for slow ones. On a single H200 running Qwen3-32B with EAGLE-3, during the high-load phase averaging 33.8 arrivals/s, Cadence reaches 1.30× ordinary autoregressive throughput and 1.26× SGLang’s default speculation policy. Compared with default speculation, the share of regressed requests (by the paper’s definition) drops from 31.4% to 0.53%, sharply cutting the cases where speculation slows requests down.

Gains depend heavily on workload mix. On queued iterations with substantial prefill, a separate test puts Cadence at roughly 1.04× ordinary decoding—well below the main decode run, showing how quickly headroom narrows once prefill and queueing pile up.

## 5. MiniMesh: Measure forwarding, clocks, and routing before picking parallelism

On a small device cluster, find the bottleneck before choosing a topology—changing the communication topology can actually drop GPU clocks during idle gaps between pipeline stages.

[Public on December 3, v1](https://arxiv.org/list/cs.DC/recent). In the [seven-M4-Mac-mini study](https://arxiv.org/html/2612.03838v1), single-hop Thunderbolt 4 reached 11.01 Gbps, but macOS software forwarding across hops fell to 186–424 Mbps, turning multi-hop paths into the bottleneck. Pairing direct neighbor links, speculative verification, and decode-only GPU keep-warm lifted an 8-bit 27B model in the short-request test from about 3.55 tok/s on stock distributed MLX to 9.35 tok/s. Those gains reflect all three changes together.

The reported energy figures track GPU readings alone, excluding wall-plug and separate DRAM power.
