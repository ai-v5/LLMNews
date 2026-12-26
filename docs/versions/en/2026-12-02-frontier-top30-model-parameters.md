---
title: "The World's Top 30 AI Models: How Big Are They, and How Well Do They Score?"
permalink: /en/2026/12/02/frontier-top30-model-parameters/v1/
date: 2026-12-02T15:00:00+08:00
last_modified_at: "2026-12-02"
summary: "We use disclosed parameter counts where available. For proprietary models with undisclosed counts, a common estimate assumes 0.8 times Kimi K3.1 Pro's total parameters per dollar. A 30-model table documents the evidence, two charts compare scale and AA scores, and financial filings and B200 prices put spending in perspective."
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
translated_on: "2026-12-03"
source_sha256: 488d1259868448bc76783fc7a31888c6e321362f4875d88596d4eeb3c0e064e4
layout: post
lang: en
version_of: /en/2026/12/02/frontier-top30-model-parameters/
alternate: /2026/12/02/frontier-top30-model-parameters/v1/
---

If two models both charge **$40 per million output tokens**, must they be the same size? Claude Fable 5.2 and GPT‑6.2 Astra happen to share that price. Our uniform calculation returns **8.96T** for each. The coincidence illustrates its limits. **The same price gives the same estimate, regardless of how many parameters the vendors actually use.**

> **How to read this article.** We use vendor-disclosed counts where available. For undisclosed models, we apply a common estimation rule or identify separate clues. The charts and table distinguish the sources. Estimates are conditional assumptions, distinct from disclosures, measurements, and confidence intervals. API prices are distinct from vendors' inference costs.

<a id="using-the-08-assumption-and-its-limits"></a>

## 1. How can we estimate undisclosed parameter counts?

First distinguish two quantities. **Total parameters** count all model weights and help determine the storage needed for deployment. **Active parameters** count weights used to process one token (a basic unit in which a model reads and writes text) and more closely track compute per step. Think of a toolbox: how many tools are in the box, and how many come out for this job?

**Estimate the total first.** Use [Kimi K3.1 Pro](https://huggingface.co/moonshotai/Kimi-K3.1-Pro), whose specifications are public, as a yardstick: **2.8T** total and **104B** active, at a [standard output price](https://platform.kimi.ai/) of **$10** per million tokens. Here 1T = 1,000B. For proprietary models with undisclosed counts but comparable prices, scale by the price ratio and apply a 20% discount.

**Estimated total parameters = 2.8T × (model output unit price ÷ $10) × 0.8.**

Gemini 4 Neon charges **$15**, 1.5 times Kimi's price, yielding **3.36T** after the discount. Fable and Astra charge **$40**, four times the price, yielding **8.96T** each. The discount gives every estimate the same yardstick by assuming each dollar buys 80% as many total parameters as Kimi. **The 20% was not derived from financial statements or actual parameter counts.**

**Then estimate active parameters.** For assumption-based rows lacking active counts, use 12 models in the table with official counts or public configurations. They activate **2.86%–6.36%** of total parameters per token, with a median near **4.63%**. Apply 4.63% for the central estimate, then the sample minimum and maximum for the parenthesized range. That range varies only the **active fraction**, holding each row's total fixed. It is not a measured interval for proprietary models.

Try the rule on models with known answers. Price predicts just **1.01T** for [Qwen4‑Max](https://www.alibabacloud.com/en/press-room/alibaba-unveils-qwen4-max), against an official **2.4T**, and **0.67T** for [Amazon Ergo](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-ergo-1-0.html), against **1.1T** officially. More strikingly, when the same 552B [DeepSeek 1017](https://api-docs.deepseek.com/quick_start/pricing/) drops from **$1.20** peak to **$0.60** off-peak, its relative total parameters per dollar rise from **1.64×** to **3.29×**. This is why disclosed counts take precedence. A low ratio alone does not establish that a parameter count is underestimated.

<a id="top-30-table-prices-and-parameter-sources"></a>

## 2. The Top 30, with a source for every price and parameter count

The list uses **[Artificial Analysis v5.0.2](https://artificialanalysis.ai/leaderboards/models) on December 2, 2026 (Beijing time)**. Each model version appears once. Max, Xhigh, and High reasoning settings do not count separately. Some Claude configurations may fall back to another model. Their AA score refers to the full evaluated service while the parameter column describes only the named primary model.

Start with “Basis.” **A** marks an official figure, **A/B** a calculation from public configuration, **B** an indirect specification or a figure carried over from an earlier version, **H** our hypothesis, and **D/H** a publicly attributed total plus an estimated active count. Prices are standard synchronous text output in dollars per million billed output tokens with short inputs of at most 32k tokens. Where prices vary by time, we use the peak rate. Two models have no comparable rate and are left blank. Neither subscriptions nor zero prices enter the formula.

The last two columns compare with Kimi. **Total/$** compares total parameters divided by output price. **Active/$** uses active parameters as numerator. Both relate parameter counts to selling price, without measuring GPU utilization or the cost of completing a job. Rows using the common formula consistently return **0.80×** and about **1.00×**. This is built into the calculation, independent of actual efficiency.

| # | Model | AA | Total B | Active B | Basis | Output $/million | Total/$ | Active/$ |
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

[Download the CSV with parameter counts, sources, and estimation methods]({{ '/assets/frontier-top30-model-parameters.csv' | relative_url }}). The table's short-context conditions differ from AA's actual tasks and exclude caching, batch discounts, fast tiers, and tools. In 31st place, [GLM‑5.3‑Flash Max](https://huggingface.co/zai-org/GLM-5.3-Flash) ties Luna's displayed AA score of 28. Its official **320B/18B** at a [reference output price of $0.50](https://artificialanalysis.ai/models/glm-5-3-flash) yields **2.29×/3.46×**. We list it separately, outside the Top 30 denominator.

<a id="parameters-and-aa-score"></a>

### Two plots: do bigger models always score higher?

The table supports looking up one model. The plots make cross-model comparisons easier. Each contains 30 points, and **the number beside each point is its table rank**. Both vertical axes show AA intelligence scores. The horizontal axes are logarithmic, so equal distances represent equal multiples of parameter count. Circles mark official figures or calculations from public configurations, squares indicate indirect or attributed specifications, and diamonds mark hypotheses. The plots use the table's central values and distinguish assumptions from measurements.

![Top 30 scatterplot, with total parameters on the horizontal axis and AA intelligence score on the vertical axis]({{ '/assets/en/frontier-top30-total-vs-aa.svg' | relative_url }})

On the total-parameter plot, **Kimi K3.1 Pro (12)** has 2.8T and 47 points. **Gemini 4 Argon (10)** and **Muse Wonder (13)** both get price-based estimates of 4.48T, yet score 51 and 44. The formula places them at the same horizontal coordinate. Their actual sizes may differ.

![Top 30 scatterplot, with active parameters per token on the horizontal axis and AA intelligence score on the vertical axis]({{ '/assets/en/frontier-top30-active-vs-aa.svg' | relative_url }})

The total plot compares all weights. The active plot compares weights typically used at each step. **Hy4 (20)** and **Grok 4.7 (19)** both score 35, but Hy4's 49B is official and Grok's 97.3B is ratio-based. This warrants investigation without establishing twice as much compute per step for Grok. Reasoning settings and other test conditions also affect AA scores. The scatter does not demonstrate that adding parameters raises scores.

### Which rows need extra care?

- **A shared Google family does not establish identical counts.** [Argon](https://deepmind.google/models/model-cards/gemini-4-argon/) is officially a sparse MoE. Carbon builds on Argon, and architecture materials for Neon and Hydrogen point to Carbon. They may share structure or have different weights. The cards do not quantify this. Carbon and Argon get identical counts because their prices match, and cheaper Neon gets a smaller estimate. **These are outputs of the rule.**
- **Two proprietary exceptions to the common rule.** For Grok 4.7 we use a more model-specific **attributed 2.1T figure**. Musk's [July 28, 2026 X post](https://x.com/elonmusk/status/2082123925283041545) was inaccessible during this review. [Contemporaneous reporting](https://www.webull.ca/news-detail/15305609313608704) supplied the number, and the [official release](https://spacexsi.com/news/grok-4-7) confirms only a larger base than 4.6. Its active count remains an analogy. Muse Wonder Full has no comparable per-token price. We multiply the same vendor's 816B [Muse Spark Open](https://research.meta.ai/blog/muse-spark-open) by three for an illustrative **2.45T** working point. The 1.5–5× range is a capacity scenario illustrating uncertainty, without evidentiary weight. JoyAI's 284B/13B comes from AA. Step 5's 600B/27B carries over from [Step 5 Preview](https://www.stepfun.com/step-5-preview/). Neither is an official confirmation inferred from price.
- **Totals package different components.** For DeepSeek the table uses a 552B backbone. Adding 196B of Engram gives a storage count near **748B**, while the backbone activates 8B for prefill and 16B for decode. [Qwen3.8 Flash Next](https://huggingface.co/Qwen/Qwen3.8-Flash-Next) has **125B** plus a 51B n-gram component and 4B MTP. These take storage without behaving like ordinary linear layers on each token. Hy4's 770B backbone excludes the vision tower and 3.3B DFly2.
- **GLM‑5.3's 753B package and 40B active count take more than one subtraction.** The [public configuration](https://huggingface.co/zai-org/GLM-5.3/blob/main/config.json) shows 75 target-model MoE layers selecting 8 of 256 experts, with about 37.75M parameters across an expert's three matrices. Unselected experts total about **702.13B**. The [weight index](https://huggingface.co/zai-org/GLM-5.3/blob/main/model.safetensors.index.json) also shows extra MTP layers, whose expert matrices alone account for roughly **9.7B**. Removing these parts from the roughly 753B package brings target-model active parameters back to **about 40B**. This checks the scale. Individual quantized packages may vary.

<a id="21-financials-and-b200-prices-08-to-1-scenario"></a>
<a id="21-financials-and-b200-prices-08x-to-1x-scenario"></a>

<a id="financials-and-b200-funding-and-model-size"></a>

## 3. Financial statements and B200 prices: could a vendor fund a model of this size?

The estimates give us scales to discuss. A vendor's ability to make an investment of that size is a separate question. Financial filings describe a company's resources and business scale. B200 quotes give a reference for renting hardware. Neither reveals model weights.

[Anthropic's IPO prospectus](https://www.sec.gov/Archives/edgar/data/2130357/000162828026074944/anthropicpbc-424b4.htm) reports about **$16.3 billion** recognized revenue in the first half of 2026 and about **$33.2 billion** in the first nine months, including about **$17.0 billion** in Q3. Its **$81 billion** at the end of October annualizes the revenue pace at the time and **does not represent revenue already recognized that year**. In the same first half, [MiniMax](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0930/2026093002173.pdf) reported **$116.6 million** and [Zhipu](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0924/2026092401583.pdf) **RMB 954 million**. At the [December 2 central parity of RMB 6.7079](https://www.chinamoney.com.cn/english/bmkcpr/?tab=2), Anthropic's revenue was roughly **140× and 115×** theirs, respectively. These compare consolidated revenues for the same period, independent of domestic versus international market size or revenue from any one flagship.

Cost figures require similar care. Anthropic's **$4.81 billion** cost of revenue in the first nine months mainly served customers and represented about 14.5% of revenue. Its separate **$18.81 billion** company-wide compute and infrastructure spending also includes model R&D and internal use. The lines overlap. Adding them or treating either as Fable's inference cost would be wrong. The balance of resources supports large investments but **does not identify which GPU or model received them**.

| B200 quote | Per GPU-hour | What it can tell us |
|---|---:|---|
| [Lambda](https://lambda.com/pricing), 8-GPU HGX on demand | **$7.69, about ¥51.6** | Public overseas retail rental, separate from a large-cluster contract |
| [Nebius](https://nebius.com/prices), HGX on demand | **$8.50, about ¥57.0** | Public overseas retail rental. Check region and configuration. |
| [KAI Chinese-language market](https://www.kaicloudpay.com/), single-GPU listing index | **¥50** | Data center location, inventory, and transaction unverified. This cannot establish a mainland transaction price. |
| [Lenovo eight-GPU B200 system configuration example](https://lenovopress.lenovo.com/lp2368-on-premise-vs-cloud-generative-ai-total-cost-of-ownership-2026-edition) | About **$550,000/system** | One-time system purchase, outside the hourly comparison |

We found no reliable completed mainland transaction on matching terms. An RMB listing alone does not locate hardware in mainland China. [NVIDIA's filing](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000075/nvda-20260726.htm) also lists relevant export licensing requirements. Moreover, [Anthropic publicly uses](https://www.anthropic.com/news/higher-limits-spacex) Trainium, TPUs, and NVIDIA GPUs. Even a B200 contract price needs useful tokens per GPU-hour at the same latency target to yield serving cost. **Use public parameter counts as specifications, the 20% discount as a starting assumption, and financial filings and rentals to gauge investment plausibility. Each answers a different question.**
