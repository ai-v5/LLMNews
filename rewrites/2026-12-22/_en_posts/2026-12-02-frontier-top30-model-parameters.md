---
title: "The World's Top 30 AI Models: How Big Are They, and How Strong?"
permalink: /en/2026/12/02/frontier-top30-model-parameters/
date: 2026-12-02T15:00:00+08:00
last_modified_at: "2026-12-22"
summary: "Disclosed parameter counts go straight in; undisclosed closed models are scaled at 0.8× Kimi K3.1 Pro's total parameters per dollar. All 30 rows tag their source, two scatterplots map scale against AA score, and filings plus B200 quotes round out the cost picture."
section: explainer
label: "Models and inference"
tags: [model scale, MoE, inference compute, API pricing, Artificial Analysis]
demo: false
sources:
  - title: "Artificial Analysis model leaderboard"
    url: "https://artificialanalysis.ai/leaderboards/models"
  - title: "Kimi K3.1 Pro model card"
    url: "https://huggingface.co/moonshotai/Kimi-K3.1-Pro"
  - title: "Kimi API prices"
    url: "https://platform.kimi.ai/"
  - title: "Anthropic 424B4 IPO prospectus"
    url: "https://www.sec.gov/Archives/edgar/data/2130357/000162828026074944/anthropicpbc-424b4.htm"
translated_on: "2026-12-22"
source_sha256: "37a422ffdbde5b8d05364e0f014f9c779623f0d0a2f7b88441259507eaf47451"
---

Claude Fable 5.2 and GPT‑6.2 Astra both charge **$40 per million output tokens**. Run them through the rule below and both land on **8.96T** — identical solely because their price tags match.

> **How to read this:** Public parameter counts go in verbatim; undisclosed models follow one uniform estimate or carry separate external clues, and every chart and row labels its source. Estimates serve as a starting assumption under a shared yardstick; API quotes reflect list pricing.

<a id="using-the-08-assumption-and-its-limits"></a>

## 1. How to estimate undisclosed parameter counts

Start by separating two numbers. Total parameters sum every weight in the model and drive how much storage deployment needs. Active parameters count the weights engaged per token (the basic unit a model reads and writes) and track compute per step much more closely. Think of a toolbox: total is how many tools sit inside; active is how many come out for a single job.

Our yardstick is [Kimi K3.1 Pro](https://huggingface.co/moonshotai/Kimi-K3.1-Pro), whose specs are public: 2.8T total, 104B active, and a [standard output price](https://platform.kimi.ai/) of $10 per million tokens (1T = 1,000B). For closed models lacking disclosed counts but carrying comparable pricing, scale proportionally by output unit price and apply a flat 20% discount:

**Estimated total = 2.8T × (model output unit price ÷ $10) × 0.8.**

Two quick examples: Gemini 4 Neon charges $15 (1.5× Kimi), yielding 3.36T; Fable and Astra charge $40 (4×), yielding 8.96T each. The 0.8 factor is a chosen uniform assumption — treating each dollar of closed-model pricing as buying 80% as many total parameters as Kimi so rows sit on a common scale.

Now for active parameters. Across the 12 rows in the table with official counts or public configs, per-token activation spans 2.86%–6.36% of total parameters, with a median near 4.63%. Assumption-based rows lacking active data use 4.63% as the central value, with the sample minimum and maximum in parentheses: each row's total stays fixed, so the bracket reflects only the spread in activation ratio.

Test that yardstick on models with known specs and the spread is wide. Price puts [Qwen4‑Max](https://www.alibabacloud.com/en/press-room/alibaba-unveils-qwen4-max) at 1.01T, less than half its official 2.4T, and [Amazon Ergo](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-ergo-1-0.html) at 0.67T against an official 1.1T. Even starker, [DeepSeek 1017](https://api-docs.deepseek.com/quick_start/pricing/) keeps the exact same 552B weights while dropping output price from $1.20 peak to $0.60 off-peak, doubling total parameters per dollar from 1.64× to 3.29×. Pricing changes whip that ratio around immediately, so I stick to one rule: whenever a disclosed count exists, throw out the price estimate.

<a id="top-30-table-prices-and-parameter-sources"></a>

## 2. Top 30 table: parameters, prices, and sources

The roster comes from **[Artificial Analysis v5.0.2](https://artificialanalysis.ai/leaderboards/models) on December 2, 2026 (Beijing time)**. Each model version appears once; Max, Xhigh, and High reasoning tiers are deduplicated. Some Claude setups can fall back to another model, so their AA scores reflect the full evaluated service while the parameter column tracks the primary model named in the row.

Check the “Source” column first: **A** is an official figure, **A/B** comes from public config math, **B** is an indirect spec or carried over from an earlier release, **H** is our assumption, and **D/H** pairs a publicly cited total with an estimated active count. Prices reflect standard synchronous text output in dollars per million billed output tokens at short context (≤ 32k input tokens), taking peak rates where time-of-day pricing applies. Two models without comparable quotes stay blank; subscriptions and zero-priced tiers stay outside the formula.

The last two columns benchmark against Kimi (1.00×): Total/$ divides total parameters by output price, and Active/$ swaps in active parameters — both measure parameter volume per dollar of list price. Every row built on the 0.8× rule mechanically outputs 0.80× and about 1.00×. Those are constants of the formula; the real signal sits in the rows backed by actual specs.

| # | Model | AA | Total B | Active B | Source | Output $/million | Total/$ | Active/$ |
|---:|---|---:|---:|---:|---|---:|---:|---:|
| 1 | [Claude Fable 5.2](https://www.anthropic.com/claude-fable-and-mythos-5-2) | 65 | 8960 | 415 (256.4–570.2) | H · 0.8× assumption | [40](https://platform.claude.com/docs/en/about-claude/pricing) | 0.80× | 1.00× |
| 2 | [GPT‑6.2 Astra](https://deploymentsafety.openai.com/gpt-6-2-astra-sol) | 62 | 8960 | 415 (256.4–570.2) | H · 0.8× assumption | [40](https://developers.openai.com/api/docs/pricing) | 0.80× | 1.00× |
| 3 | [Gemini 4 Neon](https://deepmind.google/models/model-cards/gemini-4-neon/) | 62 | 3360 | 155.6 (96.2–213.8) | H · 0.8× assumption | [15](https://artificialanalysis.ai/models/gemini-4-neon) | 0.80× | 1.00× |
| 4 | [Gemini 4 Carbon](https://deepmind.google/models/model-cards/gemini-4-carbon/) | 60 | 4480 | 207.5 (128.2–285.1) | H · 0.8× assumption | [20](https://artificialanalysis.ai/models/gemini-4-carbon) | 0.80× | 1.00× |
| 5 | [Claude Opus 5.5](https://platform.claude.com/docs/en/models/opus-5-5/overview) | 59 | 4480 | 207.5 (128.2–285.1) | H · 0.8× assumption | [20](https://platform.claude.com/docs/en/about-claude/pricing) | 0.80× | 1.00× |
| 6 | [GPT‑6.2 Sol](https://deploymentsafety.openai.com/gpt-6-2-astra-sol) | 57 | 2240 | 103.8 (64.1–142.5) | H · 0.8× assumption | [10](https://developers.openai.com/api/docs/pricing) | 0.80× | 1.00× |
| 7 | [Claude Sonnet 5.5](https://platform.claude.com/docs/en/models/sonnet-5-5/overview) | 55 | 2240 | 103.8 (64.1–142.5) | H · 0.8× assumption | [10](https://platform.claude.com/docs/en/about-claude/pricing) | 0.80× | 1.00× |
| 8 | [Gemini 4 Hydrogen](https://deepmind.google/models/model-cards/gemini-4-hydrogen/) | 54 | 1680 | 77.8 (48.1–106.9) | H · 0.8× assumption | [7.5](https://artificialanalysis.ai/models/gemini-4-hydrogen) | 0.80× | 1.00× |
| 9 | [GPT‑6.1 Terra](https://developers.openai.com/api/docs/models/gpt-6.1-terra) | 51 | 1120 | 51.9 (32.1–71.3) | H · 0.8× assumption | [5](https://developers.openai.com/api/docs/pricing) | 0.80× | 1.00× |
| 10 | [Gemini 4 Argon](https://deepmind.google/models/model-cards/gemini-4-argon/) | 51 | 4480 | 207.5 (128.2–285.1) | H · 0.8× assumption | [20](https://artificialanalysis.ai/models/gemini-4-argon) | 0.80× | 1.00× |
| 11 | [Muse Wonder Full](https://research.meta.ai/blog/muse-wonder) | 50 | 2448 | 113.4 (70.1–155.8) | H · same-vendor analogy | — | — | — |
| 12 | [Kimi K3.1 Pro](https://huggingface.co/moonshotai/Kimi-K3.1-Pro) | 47 | 2800 | 104 | A · official | [10](https://platform.kimi.ai/) | 1.00× | 1.00× |
| 13 | [Muse Wonder](https://research.meta.ai/blog/muse-wonder) | 44 | 4480 | 207.5 (128.2–285.1) | H · 0.8× assumption | [20](https://artificialanalysis.ai/models/muse-wonder) | 0.80× | 1.00× |
| 14 | [Qwen4‑Max](https://www.alibabacloud.com/en/press-room/alibaba-unveils-qwen4-max) | 43 | 2400 | 71 | A · official | [4.5](https://artificialanalysis.ai/models/qwen4-max) | 1.90× | 1.52× |
| 15 | [Step 5](https://www.stepfun.com/step-5) | 40 | 600 | 27 | B · indirect | [2.7](https://artificialanalysis.ai/models/step-5) | 0.79× | 0.96× |
| 16 | [Amazon Ergo](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-ergo-1-0.html) | 38 | 1100 | 55 | A · official | [3](https://aws.amazon.com/products/ergo/pricing/) | 1.31× | 1.76× |
| 17 | [Claude Haiku 5.5](https://platform.claude.com/docs/en/models/haiku-5-5/overview) | 37 | 112 | 5.2 (3.2–7.1) | H · 0.8× assumption | [0.5](https://platform.claude.com/docs/en/about-claude/pricing) | 0.80× | 1.00× |
| 18 | [Muse Ember](https://research.meta.ai/blog/muse-ember) | 36 | 112 | 5.2 (3.2–7.1) | H · 0.8× assumption | [0.5](https://research.meta.ai/blog/muse-ember) | 0.80× | 1.00× |
| 19 | [Grok 4.7](https://spacexsi.com/news/grok-4-7) | 35 | 2100 | 97.3 (60.1–133.6) | D/H · reported/estimated | [6](https://docs.grok.com/developers/models/grok-4.7) | 1.25× | 1.56× |
| 20 | [Tencent Hy4](https://huggingface.co/tencent/Hy4) | 35 | 770 | 49 | A · official | [2.5](https://artificialanalysis.ai/models/tencent-hy4) | 1.10× | 1.88× |
| 21 | [DeepSeek V4.1 Flash‑1017](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017) | 32 | 552 | 16 | A · official | [1.2](https://api-docs.deepseek.com/quick_start/pricing/) | 1.64× | 1.28× |
| 22 | [GLM‑5.3](https://huggingface.co/zai-org/GLM-5.3/blob/main/config.json) | 32 | 753 | 40 | A/B · public config | [4.4](https://artificialanalysis.ai/models/glm-5-3) | 0.61× | 0.87× |
| 23 | [ERNIE 5.5 Flash Preview](https://huggingface.co/baidu/ERNIE-5.5-Flash-Preview) | 31 | 280 | 14 | A · official | [1.13](https://artificialanalysis.ai/models/ernie-5-5-flash) | 0.88× | 1.19× |
| 24 | [Inkling 2 Small](https://thinkingmachines.ai/model-card/inkling-2-small/) | 31 | 594 | 17 | A · official | [1](https://artificialanalysis.ai/models/inkling-2-small) | 2.12× | 1.63× |
| 25 | [MiMo‑V2.6‑Pro](https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Pro-RL) | 30 | 1020 | 42 | A · official | [0.87](https://artificialanalysis.ai/models/mimo-v2-6-pro) | 4.19× | 4.64× |
| 26 | [Ling 3.1 Flash‑1019](https://huggingface.co/inclusionAI/Ling-3.1-flash-1019) | 30 | 560 | 25 | A · official | [0.9](https://artificialanalysis.ai/models/ling-3-1-flash) | 2.22× | 2.67× |
| 27 | [MiniMax‑M3.1‑Flash](https://huggingface.co/MiniMaxAI/MiniMax-M3.1-Flash) | 29 | 428 | 23 | A · official | [0.6](https://artificialanalysis.ai/models/minimax-m3-1-flash) | 2.55× | 3.69× |
| 28 | [Qwen3.8‑Flash‑Next](https://huggingface.co/Qwen/Qwen3.8-Flash-Next) | 28 | 125 | 6 | A · official | [0.47](https://artificialanalysis.ai/models/qwen3-8-flash-next) | 0.95× | 1.23× |
| 29 | [JoyAI‑VL‑Preview](https://artificialanalysis.ai/models/joyai-vl) | 28 | 284 | 13 | B · indirect | — | — | — |
| 30 | [GPT‑6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna) | 28 | 112 | 5.2 (3.2–7.1) | H · 0.8× assumption | [0.5](https://developers.openai.com/api/docs/pricing) | 0.80× | 1.00× |

[Download CSV: parameters, sources, and estimation notes]({{ '/assets/frontier-top30-model-parameters.csv' | relative_url }}). Quotes cover only standard short-context tiers (caching, batch discounts, fast tiers, and tool fees are separate), so pricing conditions differ from AA's actual evaluation tasks. Sitting 31st and tied with Luna at AA 28, [GLM‑5.3‑Flash Max](https://huggingface.co/zai-org/GLM-5.3-Flash) carries official specs of 320B/18B; at its [$0.50 reference output price](https://artificialanalysis.ai/models/glm-5-3-flash), that works out to 2.29×/3.46×. It is listed separately outside the Top 30 denominator.

<a id="parameters-and-aa-score"></a>

### Two plots: do bigger models score higher?

The table works for single-row lookups; the scatterplots let you scan across all 30 at once. Numbers beside points match table ranks. Both vertical axes plot AA intelligence score, horizontal axes use a log scale (equal rightward steps mean equal parameter multiples), and points plot each row's central value. Circles mark official figures or public-config calculations, squares mark indirect or cited specs, and diamonds mark assumptions.

![Top 30 scatterplot, with total parameters on the horizontal axis and AA intelligence score on the vertical axis]({{ '/assets/en/frontier-top30-total-vs-aa.svg' | relative_url }})

Start with total parameters. Our anchor Kimi K3.1 Pro (12) sits at 2.8T and 47. Gemini 4 Argon (10) and Muse Wonder (13) share the same price and formula, landing on the exact same 4.48T coordinate even though their AA scores sit 7 points apart (51 vs 44) — their overlap stems purely from identical pricing.

![Top 30 scatterplot, with active parameters per token on the horizontal axis and AA intelligence score on the vertical axis]({{ '/assets/en/frontier-top30-active-vs-aa.svg' | relative_url }})

Switch to active parameters and the horizontal axis shifts to per-token compute scale. Hy4 (20) and Grok 4.7 (19) both score 35; Hy4's 49B is official, whereas Grok's 97.3B is projected at 4.63% — nearly twice as large on paper. Since Grok lacks an official active count, that gap is worth watching for future disclosures. AA scores also respond to factors like reasoning tier during evaluation, making parameter scale just one variable in the mix.

### A few unusual rows, unpacked

- **Google's shared family:** [Argon](https://deepmind.google/models/model-cards/gemini-4-argon/) is officially a sparse MoE; Carbon builds on Argon, and architecture notes for Neon and Hydrogen point back to Carbon. The model cards give no quantitative breakdown of weight differences, so matching totals for Carbon and Argon (and a smaller one for cheaper Neon) are strictly outputs of the pricing rule.
- **Two closed exceptions and two indirect specs:** For Grok 4.7, we used the more specific 2.1T citation — Musk's [July 28, 2026 X post](https://x.com/elonmusk/status/2082123925283041545) could not be read directly this time, so the figure comes from [contemporaneous reporting](https://www.webull.ca/news-detail/15305609313608704), while the [official release](https://spacexsi.com/news/grok-4-7) confirms only a larger base than 4.6 and the active count remains ratio-based. Muse Wonder Full has no comparable per-token quote, so we multiply the same lab's 816B [Muse Spark Open](https://research.meta.ai/blog/muse-spark-open) by 3 for a 2.45T illustrative working point; the 1.5–5× range is a capacity scenario showing uncertainty. JoyAI's 284B/13B comes from its AA page, and Step 5's 600B/27B carries over from [Step 5 Preview](https://www.stepfun.com/step-5-preview/) — both are indirect or carried-over figures.
- **Totals bundle different components:** DeepSeek's row tracks its 552B backbone; add the 196B Engram and storage approaches 748B, while the backbone path stays at 8B prefill and 16B decode. [Qwen3.8 Flash Next](https://huggingface.co/Qwen/Qwen3.8-Flash-Next) carries 51B n‑gram and 4B MTP weights alongside its 125B core — they occupy storage without running as standard linear layers on every token. Hy4's 770B backbone excludes the vision tower and 3.3B DFly2.
- **GLM‑5.3 needs an extra subtraction between 753B and 40B:** Its [public config](https://huggingface.co/zai-org/GLM-5.3/blob/main/config.json) lists 75 target-model MoE layers selecting 8 of 256 experts, with three matrices per expert totaling about 37.75M parameters — unselected experts account for roughly 702.13B. The [weight index](https://huggingface.co/zai-org/GLM-5.3/blob/main/model.safetensors.index.json) also adds extra MTP layers, whose expert matrices alone run roughly 9.7B. Pulling both out of the ~753B package brings the target model's active count back to roughly 40B, enough to sanity-check the order of magnitude (exact figures shift slightly across quantized packages).

<a id="21-financials-and-b200-prices-08-to-1-scenario"></a>
<a id="21-financials-and-b200-prices-08x-to-1x-scenario"></a>

<a id="financials-and-b200-funding-and-model-size"></a>

## 3. Financials and B200s: separate balance sheets from model size

The estimates above give us starting points for scale. How deep a lab's pockets are — and what renting a GPU costs — is a separate question. Filings measure financial capacity, B200 quotes anchor rental pricing, and each dataset answers its own question.

[Anthropic's IPO prospectus](https://www.sec.gov/Archives/edgar/data/2130357/000162828026074944/anthropicpbc-424b4.htm) reports about $16.3 billion in recognized revenue for the first half of 2026 and $33.2 billion across the first nine months (including about $17.0 billion in Q3). The $81 billion figure often cited at the end of October is an annualized run rate based on that month's pace. Over the same first half, [MiniMax](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0930/2026093002173.pdf) booked $116.6 million and [Zhipu](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0924/2026092401583.pdf) booked RMB 954 million. Converting roughly at the [December 2 central parity of RMB 6.7079](https://www.chinamoney.com.cn/english/bmkcpr/?tab=2), Anthropic's consolidated revenue stood at roughly 140× MiniMax's and 115× Zhipu's. Those numbers compare consolidated company scale over the same period; breaking out individual flagships or total market size requires separate math.

Break out the cost lines too instead of adding them together. Anthropic's $4.81 billion cost of revenue across the first nine months went mainly to serving customers, roughly 14.5% of revenue. A separate $18.81 billion line captures company-wide compute and infrastructure spending, sweeping in model R&D and internal usage. The two overlap, and the filing leaves unspecified how much flowed to any given GPU or model. The balance sheet clearly supports heavy spending; the prospectus just never allocates it model by model.

| B200 quote | Per GPU-hour | Scope |
|---|---:|---|
| [Lambda](https://lambda.com/pricing), 8-GPU HGX on demand | **$7.69, about ¥51.6** | Public overseas retail rate (large-cluster contracts priced separately) |
| [Nebius](https://nebius.com/prices), HGX on demand | **$8.50, about ¥57.0** | Public overseas retail rate; verify region and configuration |
| [KAI Chinese-language market](https://www.kaicloudpay.com/), single-GPU listing index | **¥50** | Listing reference only; data center location, inventory, and transactions pending verification |
| [Lenovo 8-GPU B200 system configuration example](https://lenovopress.lenovo.com/lp2368-on-premise-vs-cloud-generative-ai-total-cost-of-ownership-2026-edition) | About **$550,000/system** | One-time system purchase quote, per unit |

Public channels currently lack a reliable completed transaction in mainland China on matching terms. An RMB quote reflects only the billing currency — physical location requires separate verification — and [NVIDIA's filing](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000075/nvda-20260726.htm) spells out the export-licensing requirements. Just as important, [Anthropic publicly mixes](https://www.anthropic.com/news/higher-limits-spacex) Trainium, TPUs, and NVIDIA GPUs. Even with a B200 contract rate in hand, working back to serving cost still requires one missing number: useful tokens produced per GPU-hour at the same latency target.

When making calls off this data, keep the three buckets separate: treat disclosed counts as hard specs, the 0.8× estimate as a starting point for debate, and filings plus GPU quotes as a sanity check on whether the spend adds up.
