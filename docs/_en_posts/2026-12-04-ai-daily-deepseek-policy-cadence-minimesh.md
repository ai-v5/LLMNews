---
title: "AI Daily: DeepSeek spells out weight-release criteria, and speculative decoding gets a per-request budget"
date: 2026-12-04T05:34:00+08:00
summary: "DeepSeek outlines its risk policy and OpenAI renews model access for Grok Build. Three systems papers examine long-context traffic, speculation under load, and small-cluster interconnects."
section: daily
label: "AI Daily"
tags: ["AI news", "Inference", "Open models"]
demo: false
permalink: /en/2026/12/04/ai-daily-deepseek-policy-cadence-minimesh/
translated_on: '2026-12-26'
source_sha256: 2d3da62e57a07a32a9a894998441c66885004db980930fcb661e2e76f0996620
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
editorial_version: v2
last_modified_at: '2026-12-26'
---

**Cutoff: December 4, 2026, 05:30 Beijing time.** Preprint dates follow public arXiv listings, not submissions; for the two industry items, document dates and in-window reports are separate.

## 1. DeepSeek sets an open-weight release condition

DeepSeek separates release decisions by deployment channel. Its [policy summary](https://fe-static.deepseek.com/chat/transparency/b1175a43248a48eecf814aea5f31a97ee12a229b3f11fc782d68e3d89424752e.pdf), dated December 2026 with no precise release time, was covered when [The Wall Street Journal reported on it on December 3 at 17:24 UTC](https://www.wsj.com/tech/ai/deepseek-could-limit-its-most-powerful-models-citing-cyberattacks-7ba7c756). An open-weight release for a model at or above its frontier reference set in a risk domain must pass a red-line analysis and have an internally documented safety margin. **The rule sets a release condition; it names no specific model for closure.**

Hosted restrictions can change after launch; downloadable weights are hard to recall, so the same model may get different access decisions. The summary leaves future model evaluations and affected releases unspecified.

## 2. Grok Build keeps OpenAI model access

A new agreement keeps OpenAI models available in Grok Build (formerly Cursor), aims to expand Astra access for developers and businesses, and strengthens protections around model and output use, according to OpenAI. [OpenAI updated its statement on December 2](https://openai.com/index/our-decision-on-cursor-following-its-acquisition-by-spacex/); [Reuters reported on December 3 at 00:04 UTC](https://www.reuters.com/business/media-telecom/openai-spacex-reach-deal-bring-openai-models-grok-build-2026-12-03/). Full terms, eligible customers and the rollout date remain undisclosed.

The previous cutoff plan therefore no longer forces teams to migrate immediately. Actual model availability and quotas depend on their product and contract terms.

## 3. Lightning CP overlaps attention with tile transfers

[Public on December 3, v1](https://arxiv.org/list/cs.DC/recent). In the [paper’s](https://arxiv.org/html/2612.04363v1) FlashAttention-4 implementation, a dedicated communication warp writes blocks over NVLink in the receiving GPU's required layout while other warps start computing on the tiles already delivered. Across four shape families on eight B200s, this lifted kernel speed to a 1.39× geometric mean over each shape's fastest baseline and reduced LLM prefill Transformer forward latency by 4%–17%.

That suggests a design priority: schedule communication around individual tiles and their dependencies alongside computation, rather than judging a design solely on standalone collective bandwidth. The tests cover neither cross-node transfers, backward passes, nor serving tail latency.

## 4. Cadence accounts for verification cost request by request

[Public on December 3, v1](https://arxiv.org/list/cs.DC/recent). [Cadence](https://arxiv.org/html/2612.04294v1) gives each request in a batch its own accounting for generated tokens and shared step time against an autoregressive reference, so a fast-progressing request cannot absorb a different request's extra verification cost. On one H200 running Qwen3-32B with EAGLE-3 and averaging 33.8 arrivals/s in a high-load decode phase, the experiment reached 1.30× autoregressive throughput and 1.26× SGLang's default speculative throughput. By the paper's definition, regressions fell from 31.4% to 0.53% versus default speculation.

Average acceptance length hides individual wait times. The authors separately report roughly 1.04× ordinary decoding for queued iterations when prefill occupies substantial time; deployment decisions still need SLO-qualified throughput and end-to-end tail latency.

## 5. MiniMesh identifies forwarding and clock bottlenecks

[Public on December 3, v1](https://arxiv.org/list/cs.DC/recent). The [seven-M4-Mac-mini study](https://arxiv.org/html/2612.03838v1) measured 11.01 Gbps over single-hop Thunderbolt 4, while software forwarding in macOS across hops managed just 186–424 Mbps. By combining direct-neighbor links, speculative verification and decode-only GPU keep-warm, the study lifted an 8-bit 27B model from approximately 3.55 to 9.35 tok/s over stock distributed MLX on short requests. That combined gain leaves the interconnect's individual effect unmeasured.

Pipeline gaps can also lower GPU clocks, so measure the real bottleneck before committing to a topology. The study uses GPU-reported energy rather than wall-plug readings or separate DRAM power.
