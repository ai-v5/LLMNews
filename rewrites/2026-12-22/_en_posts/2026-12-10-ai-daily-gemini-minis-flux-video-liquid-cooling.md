---
title: "AI Daily: Gemini Work Agent Adds Claude, Samsung Bets on Data Center Cooling"
date: 2026-12-10T05:29:00+08:00
summary: "Gemini expands its work agent globally with a Claude option, FLUX 3.1 Video merges mixed references into one endpoint, and Samsung agrees to buy Modexus. Updates in vLLM Ascend and verl highlight traps in serving benchmarks and speculative decoding."
last_modified_at: "2026-12-22"
section: daily
label: "AI News"
tags: [AI, Models, Inference]
demo: false
permalink: /en/2026/12/10/ai-daily-gemini-minis-flux-video-liquid-cooling/
translated_on: "2026-12-22"
source_sha256: "065d478703290166a98d9f4e1e40b4a15ae30197489f9f2095ad73a1277b2898"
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
---

## 1. Google expands its Gemini work agent and lets admins add Claude

On December 9, Google rolled out its enterprise Gemini agent globally on web and mobile and brought it into Workspace surfaces such as Gmail's AI Inbox. Admins can opt in to Claude Opus 5.5 and Sonnet 5.5, while OpenAI models are scheduled to enter preview the following week. Minis for repeatable personal and team tasks also enter preview, with each team Mini getting its own Workspace account.

Picking the model and picking the work system where an agent operates are turning into two separate choices. When running enterprise acceptance checks, I would verify identity, data permissions, and execution logs one by one to make sure access controls actually take effect, rather than stopping at the supported-model list.

## 2. FLUX 3.1 Video puts photos, motion, and audio in one request

On December 9, Black Forest Labs (BFL) launched FLUX 3.1 Video, combining image, video, and audio references in a single generation endpoint with fast and quality API tiers. The product page cites a December 9 Design Arena reference-generation comparison: at the quality tier, generating a five-second 720p clip from two reference images took a reported 28.1 seconds. That number covers short 720p two-image shots; 4K output, heavier multi-asset inputs, and API tail latency need separate measurements against your real workload.

In advertising and e-commerce, keeping a product, character appearance, and motion intact from reference assets tends to matter more than writing longer prompts. BFL acknowledges that long clips and heavy reference counts remain difficult and recommends short shots with one to three references.

## 3. Samsung agrees to buy Modexus, scaling AI cooling globally

On December 9 local time in Korea, Samsung signed an agreement to acquire Modexus at an equity value of roughly $14.5 billion, pending shareholder and regulatory approvals. Samsung is buying Modexus for its air and liquid cooling lineup, chillers, North American customer base, and manufacturing capacity, planning to pair it with FläktGroup, its earlier European acquisition.

Delivering high-density racks depends on heat rejection and on-site service as much as silicon. This deal reflects how heavily the industry is investing in that layer; what water temperature a specific data hall can reach or what PUE a retrofit hits still comes down to site-level engineering conditions.

## 4. Ascend A3 QSA patch: read throughput, tail latency, and draft acceptance separately

vLLM Ascend #25152 updated its long-input benchmark on December 9 and remains unmerged. On eight physical Ascend A3 cards, the author held Qwen3.8 Flash Next W4A8 weights, the companion P/D patches, and MTP3 fixed, isolating the incremental QSA, GBSA, and rotary changes:

- 16K input / C110: end-to-end output throughput rose 3.30%, while p99 TPOT crept up from 19.1 to 19.6 ms and draft acceptance dropped from 85.76% to 79.69%.
- 128K input / C128: end-to-end output throughput rose 9.02%, and p99 TPOT fell from 15.1 to 14.5 ms.

At 16K, the throughput gain came alongside a slight tail-latency uptick and lower draft acceptance; at 128K, throughput and tail latency moved in the right direction together. Because the same patch can push p99 latency in opposite directions depending on shape, acceptance runs need to break out throughput, p99 TPOT, and draft acceptance per shape. Each setting reflects a single timed round with the Prefill cache retained after warm-up—the author's public warm-cache A/B on Qwen3.8 Flash Next W4A8—so independent reproduction, cold-start behavior, and Qwen4 performance still need their own runs.

## 5. verl fixes variable-width speculative verification during Ascend graph replay

On December 9, #9084 merged to verl main and #9135 backported it to the v0.10.0 release branch. The bug sat in an older compatibility shim: during FULL graph capture with a one-token query, it stripped the causal mask, and eight-token adaptive DSpark replay kept reusing those settings—letting earlier positions peek at later draft tokens. The fix is straightforward: keep the native path whenever a native FIA parameter provider is available.

In the author's two-step, 16-card A3 test on Qwen3-8B, the mean absolute log-probability gap between rollout and actor dropped from 0.32826 / 0.31663 to 0.01163 / 0.01181, cutting the discrepancy by more than an order of magnitude.

A graph that passes single-token verification can still break on wider replay. To catch this class of bug, I would fix the model and committed KV cache and swap only the trailing draft suffix: probabilities at earlier positions must stay unchanged. These numbers measure probability consistency; throughput, acceptance length, and training convergence require separate checks.
