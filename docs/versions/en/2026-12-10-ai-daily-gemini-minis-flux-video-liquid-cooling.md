---
title: "AI Daily: Gemini adds Claude at work, and Samsung bets on data center cooling"
date: 2026-12-10T05:29:00+08:00
summary: "Gemini expands its work agent, FLUX 3.1 Video takes mixed references, and Samsung agrees to buy Modexus. Two open-source updates expose different serving and RL validation traps."
section: daily
label: "AI News"
tags: [AI, Models, Inference]
demo: false
permalink: /en/2026/12/10/ai-daily-gemini-minis-flux-video-liquid-cooling/v1/
translated_on: "2026-12-10"
source_sha256: 0f18e7f2f21e077ca04eb037dac302da4f6ef173526db6e18599060fb0ecc1ae
sources:
  - title: "Google: Gemini agent global expansion"
    url: "https://blog.google/company-news/inside-google/message-ceo/gemini-agent-expansion/"
  - title: "Black Forest Labs: FLUX 3.1 Video"
    url: "https://bfl.ai/blog/flux-3-1-video"
  - title: "Samsung: Modexus acquisition announcement"
    url: "https://news.samsung.com/global/samsung-electronics-to-acquire-modexus-solutions-expanding-ai-data-center-cooling-solutions-for-future-growth"
  - title: "vLLM Ascend: QSA, GBSA and rotary benchmark"
    url: "https://github.com/vllm-project/vllm-ascend/pull/25152"
  - title: "verl: causal-mask fix on Ascend FULL replay"
    url: "https://github.com/verl-project/verl/pull/9084"
  - title: "verl: v0.10.0 branch backport"
    url: "https://github.com/verl-project/verl/pull/9135"
layout: post
lang: en
version_of: /en/2026/12/10/ai-daily-gemini-minis-flux-video-liquid-cooling/
alternate: /2026/12/10/ai-daily-gemini-minis-flux-video-liquid-cooling/v1/
---

Sources checked through December 10, 05:29 Beijing time (UTC+8).

## 1. Google expands its Gemini work agent and lets admins add Claude

**December 9, Google announcement.** The Gemini agent for business is expanding globally on web and mobile and moving into Workspace surfaces such as Gmail’s AI Inbox. Admins can opt in to Claude Opus 5.5 and Sonnet 5.5. Google said OpenAI models would enter preview the following week; they were not part of the same-day rollout. Personal and team Minis for repeatable work also enter preview. A team Mini has its own Workspace account.

**Why it matters:** Choosing a model and choosing the work system where an agent acts are becoming separate decisions. Verify agent identity, data access and action logs separately rather than treating a supported-model list as proof of permissions.

## 2. FLUX 3.1 Video takes pictures, motion and sound in one request

**December 9 launch, BFL product page.** Black Forest Labs combines image, video and audio references in one generation endpoint, with fast and quality API settings. Its page cites the December 9 Design Arena comparison: at the quality setting, a five-second 720p video from two reference images took 28.1 seconds. That is not a 4K, multi-asset or API tail-latency figure.

**Why it matters:** Preserving a product, a character or a movement from reference assets can matter more in advertising and commerce than a longer prompt. BFL says long clips and many references are still harder and recommends short shots with one to three references.

## 3. Samsung agrees to buy Modexus and expands its data center cooling business

**December 9 local time in Korea, Samsung announcement.** The roughly 14.5 billion figure is equity value. The agreement is signed but still needs shareholder and regulatory approvals, among other conditions. Samsung cites Modexus’s air and liquid cooling portfolio, chiller technology, North American customers and manufacturing footprint as complements to its earlier FläktGroup acquisition in Europe.

**Why it matters:** Deploying dense racks depends on integrating heat rejection and on-site service as well as delivering accelerators. The transaction says something about investment in that supply chain, not about the water temperature or PUE a particular retrofit can achieve.

## 4. Ascend A3 QSA changes move throughput, tail latency and draft acceptance differently

**December 9 update, unmerged vLLM Ascend #25152.** The author’s eight-physical-card Ascend A3 A/B held Qwen3.8 Flash Next W4A8 weights, the companion P/D patches and MTP3 fixed while adding the QSA, GBSA and rotary changes. In the updated long-input results, end-to-end output throughput rose 3.30% at 16K input / C110, while p99 TPOT went from 19.1 to 19.6 ms and draft acceptance from 85.76% to 79.69%. At 128K input / C128, throughput rose 9.02% and p99 TPOT went from 15.1 to 14.5 ms.

**Why it matters:** The same patch can change the tail in opposite directions at different request shapes. There was one timed round per workload, with the Prefill cache retained after warm-up. These are contributor-reported A/B figures, not independent reproduction, cold-start data or a Qwen4 benchmark.

## 5. verl fixes variable-width speculative verification during Ascend graph replay

**December 9, #9084 merged to main and #9135 to the v0.10.0 release branch.** An older compatibility shim removed the causal mask during FULL capture with a one-token query. An eight-token adaptive DSpark verification replay retained those settings, so earlier positions could see later draft tokens. The change preserves native FIA when its parameter provider is available. In the contributor’s two-step, 16-device A3 Qwen3-8B test, rollout-versus-actor mean absolute log-probability differences fell from 0.32826 / 0.31663 to 0.01163 / 0.01181.

**Why it matters:** A graph that verifies one token correctly may still fail at wider replay. Fix the model and committed KV state and change only the later draft suffix: earlier target probabilities should stay invariant. The figures report probability agreement, not throughput, acceptance length or training convergence.
