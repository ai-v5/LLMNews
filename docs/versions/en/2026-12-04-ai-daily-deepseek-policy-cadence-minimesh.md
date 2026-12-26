---
title: "AI Daily: DeepSeek spells out weight-release criteria, and speculative decoding gets a per-request budget"
date: 2026-12-04T05:34:00+08:00
summary: "DeepSeek outlines its risk policy and OpenAI renews model access for Grok Build. Three systems papers examine long-context traffic, speculation under load, and small-cluster interconnects."
section: daily
label: "AI Daily"
tags: ["AI news", "Inference", "Open models"]
demo: false
permalink: /en/2026/12/04/ai-daily-deepseek-policy-cadence-minimesh/v1/
translated_on: "2026-12-04"
source_sha256: 51a29a824c114fca2667ccaeddc611f03ddfed7031f30ff309e2de4f749f0e30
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
layout: post
lang: en
version_of: /en/2026/12/04/ai-daily-deepseek-policy-cadence-minimesh/
alternate: /2026/12/04/ai-daily-deepseek-policy-cadence-minimesh/v1/
---

**Cutoff: December 4, 2026, 05:30 Beijing time.** Preprints are dated by their public arXiv listing, distinct from submission. For the two industry items, the official document date and the in-window reporting time are identified separately.

## 1. DeepSeek explains when it might withhold model weights

The [policy summary](https://fe-static.deepseek.com/chat/transparency/b1175a43248a48eecf814aea5f31a97ee12a229b3f11fc782d68e3d89424752e.pdf) is dated December 2026 without a precise release time; [The Wall Street Journal reported on it on December 3 at 17:24 UTC](https://www.wsj.com/tech/ai/deepseek-could-limit-its-most-powerful-models-citing-cyberattacks-7ba7c756). DeepSeek separates its release decisions by deployment channel. For models at or above its frontier reference set in a risk domain, an open-weight release requires a red-line analysis with an internally documented margin of safety. **This is a release condition, not an announcement that a particular model will be closed.**

Hosted access and downloadable weights may lead to different decisions for the same model. Restrictions on a hosted service can be changed after launch, while weights are hard to recall. The summary provides neither future model evaluations nor a list of releases affected by the rule.

## 2. Grok Build retains access to OpenAI models

[OpenAI updated its statement on December 2](https://openai.com/index/our-decision-on-cursor-following-its-acquisition-by-spacex/); [Reuters reported on December 3 at 00:04 UTC](https://www.reuters.com/business/media-telecom/openai-spacex-reach-deal-bring-openai-models-grok-build-2026-12-03/). A new agreement keeps OpenAI models available in Grok Build, formerly Cursor, and is intended to expand access to Astra for more developers and businesses. OpenAI says the deal strengthens protections around model and output use. It did not disclose the full terms, eligible customers, or a rollout date.

For teams, the earlier cutoff plan no longer forces immediate migration. Available models and quotas still depend on product and contract terms.

## 3. Lightning CP: Move long-context traffic into the attention kernel

[Public on December 3, v1](https://arxiv.org/list/cs.DC/recent). In the [paper’s](https://arxiv.org/html/2612.04363v1) FlashAttention-4 implementation, a communication warp writes blocks over NVLink directly into the layout the receiving GPU needs, letting other warps compute as tiles arrive. Across four shape families on eight B200s, the kernel speedup was 1.39× geometric mean versus the fastest baseline for each shape. LLM prefill Transformer forward latency fell by 4%–17%.

The useful design lesson is to schedule transfers by tile and dependency instead of comparing standalone collective bandwidth alone. The results do not cover cross-node traffic, backward passes, or serving tail latency.

## 4. Cadence puts a per-request budget on speculative decoding

[Public on December 3, v1](https://arxiv.org/list/cs.DC/recent). [Cadence](https://arxiv.org/html/2612.04294v1) tracks the output tokens and shared step time for each request in a batch against an autoregressive reference. Good progress on one request does not offset extra verification time borne by another. Using one H200, Qwen3-32B and EAGLE-3 in the high-load phase of a decode experiment at 33.8 arrivals/s on average, Cadence achieves 1.30× the autoregressive throughput and 1.26× SGLang’s default speculation throughput. Compared with default speculation, the share judged to have regressed by the paper’s definition fell from 31.4% to 0.53%.

Mean acceptance length cannot tell you which requests are waiting. The authors separately report about 1.04× over ordinary decoding for queued iterations in a workload with substantial prefill. Real deployment evaluation needs SLO-qualified throughput and end-to-end tail latency.

## 5. MiniMesh measures forwarding, GPU clocks, and routing before choosing parallelism

[Public on December 3, v1](https://arxiv.org/list/cs.DC/recent). In the [seven-M4-Mac-mini study](https://arxiv.org/html/2612.03838v1), single-hop Thunderbolt 4 traffic reached 11.01 Gbps, but macOS software forwarding across hops measured only 186–424 Mbps. Combining direct neighbor links, speculative verification, and decode-only GPU keep-warm took an 8-bit 27B model from roughly 3.55 to 9.35 tok/s versus stock distributed MLX in the short-request test. That is a combined result, not the gain from changing the interconnect alone.

Measure the bottleneck before selecting a topology: gaps between pipeline stages can also lower GPU clocks. The energy measurements are GPU-reported, with no wall-plug or separate DRAM power.
