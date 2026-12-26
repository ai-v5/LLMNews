---
title: "The World's Top 30 AI Models: How Big Are They, and How Well Do They Score?"
permalink: /en/2026/12/02/frontier-top30-model-parameters/
date: 2026-12-02T15:00:00+08:00
last_modified_at: '2026-12-26'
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
translated_on: '2026-12-26'
source_sha256: 980e3ecf15caa9cb8f98ceddb49e4449f7a0590eeec98b91d8f8511de92541fe
editorial_version: v2
---

**$40 per million output tokens** happens to be the price of both Claude Fable 5.2 and GPT‑6.2 Astra, and our rule returns **8.96T** for each. Shared prices yield shared estimates under this rule; actual weight counts may differ substantially.

> Disclosed counts come first. For other models we apply a common estimation rule or separate clues, distinguishing sources in the table and plots. Treat estimates as conditional assumptions rather than disclosures, measurements or confidence intervals; API prices tell us the sale price, not vendor inference cost.

<a id="using-the-08-assumption-and-its-limits"></a>

## 1. Put undisclosed weights on a common scale

**Total parameters** account for all the weights a model must store to be deployed; **active parameters** count those brought into processing one token (the basic unit the model reads and writes), tracking compute per step more closely. Think of tools in a box, and the subset you reach for on a particular job.

Take the published [Kimi K3.1 Pro](https://huggingface.co/moonshotai/Kimi-K3.1-Pro) specification as a yardstick: **2.8T** total, **104B** active, and a [standard output price](https://platform.kimi.ai/) of **$10** per million tokens (1T = 1,000B). Scale proprietary undisclosed models with comparable rates by the price ratio and then apply a 20% discount:

**Estimated total parameters = 2.8T × (model output unit price ÷ $10) × 0.8.**

Gemini 4 Neon, at **$15**, costs 1.5 times as much as Kimi and yields **3.36T** discounted; Fable and Astra, both **$40**, cost four times as much and yield **8.96T** each. One consistent yardstick assumes every dollar buys 80% of Kimi's total parameter count. **The 20% is a chosen discount**, with no derivation from financial statements or actual model parameters.

For rows that need active-count estimates, turn to the 12 models with official numbers or public configurations: each token activates **2.86%–6.36%** of total model weight, with a median near **4.63%**. Use 4.63% for the central estimate and the sample minimum and maximum for the parenthesized endpoints. Only the **active fraction** varies in this range, with the total fixed. The values are scenario estimates, not measured proprietary-model intervals.

We can test the yardstick on known counts: the price implies **1.01T** for [Qwen4‑Max](https://www.alibabacloud.com/en/press-room/alibaba-unveils-qwen4-max), whereas the official count is **2.4T**, and **0.67T** for [Amazon Ergo](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-ergo-1-0.html) against a disclosed **1.1T**. For the same 552B [DeepSeek 1017](https://api-docs.deepseek.com/quick_start/pricing/), falling from **$1.20** peak to **$0.60** off-peak takes relative total parameters per dollar from **1.64×** to **3.29×**, with no change in the underlying model. Disclosed parameters take priority; a low ratio on its own leaves the question of underestimated parameters unresolved.

<a id="top-30-table-prices-and-parameter-sources"></a>

## 2. The Top 30 table traces prices and parameter estimates

The ranking uses **[Artificial Analysis v5.0.2](https://artificialanalysis.ai/leaderboards/models) on December 2, 2026 (Beijing time)**, with each model version counted once irrespective of Max, Xhigh and High reasoning settings. Some Claude configurations may fall back to other models. The AA number measures the full tested service, while its parameter entry describes the named primary model only.

Read the “Basis” column for provenance: **A** indicates official counts, **A/B** a calculation from public configuration, **B** an indirect specification or earlier-version count, **H** a hypothesis, and **D/H** a publicly attributed total with estimated actives. The price is standard synchronous text output in dollars per million billed output tokens, with short inputs of no more than 32k tokens. Take the peak price for time-dependent rates. Leave the two non-comparable prices blank, without treating subscriptions or zero prices as model rates.

**Total/$** and **Active/$**, the last two columns, normalize to Kimi's total parameters or active parameters per unit output price. Neither measures GPU utilization or the bill for completing a task. Common-formula rows show a perfectly consistent **0.80×** and roughly **1.00×** because of the assumed estimation method. Actual efficiency requires its own data.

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

[Download the CSV with parameter counts, sources, and estimation methods]({{ '/assets/frontier-top30-model-parameters.csv' | relative_url }}). Inputs in the table use a short-context price basis distinct from actual AA tasks and omit caching, batch discounts, fast tiers and tool charges. In 31st place, [GLM‑5.3‑Flash Max](https://huggingface.co/zai-org/GLM-5.3-Flash) matches Luna's displayed score of 28; official **320B/18B** parameters and a [reference output price of $0.50](https://artificialanalysis.ai/models/glm-5-3-flash) give **2.29×/3.46×**. We list it separately outside the Top 30 denominator.

<a id="parameters-and-aa-score"></a>

### Scale and AA intelligence plotted together

Use the table to look up individual models and the scatterplots to compare across them. Both have 30 points, with **the number beside each identifying its table rank**. AA intelligence sits on the vertical axes. Equal horizontal distances are equal parameter-count multiples thanks to the logarithmic scale. Circles mark disclosed values or public-config calculations, squares indirect or attributed counts, diamonds hypotheses. Plots use the central table values with estimates visibly distinct from measurements.

![Top 30 scatterplot, with total parameters on the horizontal axis and AA intelligence score on the vertical axis]({{ '/assets/en/frontier-top30-total-vs-aa.svg' | relative_url }})

The total-parameter plot places **Kimi K3.1 Pro (12)** at 2.8T and 47 points. **Gemini 4 Argon (10)** and **Muse Wonder (13)** both estimate to 4.48T by price but score 51 and 44 respectively. The rule gives them the same horizontal coordinate. They could still differ in actual size.

![Top 30 scatterplot, with active parameters per token on the horizontal axis and AA intelligence score on the vertical axis]({{ '/assets/en/frontier-top30-active-vs-aa.svg' | relative_url }})

Switch from all model weights on the total plot to weights usually used in one step on the active plot. **Hy4 (20)** and **Grok 4.7 (19)** both have a score of 35, but Hy4 has official 49B and Grok 97.3B as a ratio-based estimate. This is worth investigating before drawing a conclusion of twice the compute per Grok step. AA scores depend also on reasoning settings and other evaluation conditions. The plot gives no causal evidence that adding parameters improves scores.

### Family resemblance and storage conventions require separate checks

- The cards establish [Argon](https://deepmind.google/models/model-cards/gemini-4-argon/) as a sparse MoE, with Carbon building on Argon and architecture materials for Neon and Hydrogen pointing to Carbon. They could share structures or have different weights, but the cards do not quantify the differences. As priced, Carbon and Argon get equal estimated parameters and cheaper Neon fewer. These originate in the estimation rule, with actual specifications unknown.
- Grok 4.7 follows a separate path from the general rule, using an **attributed 2.1T figure** specific to the model. Musk's [July 28, 2026 X post](https://x.com/elonmusk/status/2082123925283041545) was inaccessible at review time. [Contemporaneous reporting](https://www.webull.ca/news-detail/15305609313608704) gives the figure, while the [official release](https://spacexsi.com/news/grok-4-7) confirms only that the base is larger than 4.6. Active weight count is still an analogy. Muse Wonder Full also lacks a comparable per-token price, so we take the same vendor's 816B [Muse Spark Open](https://research.meta.ai/blog/muse-spark-open) and multiply by three for a **2.45T** working point. A 1.5–5× range only illustrates uncertainty in capacity scenarios. JoyAI's 284B/13B comes from AA. For Step 5 the 600B/27B carries over from [Step 5 Preview](https://www.stepfun.com/step-5-preview/), both indirect entries rather than officially confirmed counts from pricing.
- Storage differs by architecture: DeepSeek has a 552B backbone in the table and another 196B in Engram, bringing storage close to **748B**, while the backbone uses 8B in prefill and 16B for decode. [Qwen3.8 Flash Next](https://huggingface.co/Qwen/Qwen3.8-Flash-Next) has **125B** plus 51B in n-gram and 4B in MTP. Include these in storage without treating them as ordinary linear-layer weights used on each token. Hy4's 770B backbone excludes the vision tower and 3.3B DFly2.
- For GLM‑5.3, connecting a 753B package to 40B active counts takes several steps. The [public configuration](https://huggingface.co/zai-org/GLM-5.3/blob/main/config.json) specifies 75 target-model MoE layers, choosing 8 of 256 experts each with about 37.75M parameters in three matrices, leaving approximately **702.13B** unselected. The [weight index](https://huggingface.co/zai-org/GLM-5.3/blob/main/model.safetensors.index.json) lists additional MTP layers, with expert matrices alone contributing about **9.7B**. Subtract those components from the roughly 753B package to obtain **about 40B** active parameters in the target model. The order-of-magnitude count is reproducible; it can vary with the exact quantized package.

<a id="21-financials-and-b200-prices-08-to-1-scenario"></a>
<a id="21-financials-and-b200-prices-08x-to-1x-scenario"></a>

<a id="financials-and-b200-funding-and-model-size"></a>

## 3. Financial filings and B200 pricing inform investment feasibility

Having an estimated model size is one thing; funding a project on that scale is another. Look to financial filings for business and resource scale, and B200 quotes for a rental benchmark. The weights themselves remain undisclosed.

[Anthropic's IPO prospectus](https://www.sec.gov/Archives/edgar/data/2130357/000162828026074944/anthropicpbc-424b4.htm) puts first-half recognized revenue at about **$16.3 billion** in 2026 and first-nine-months revenue at about **$33.2 billion**, including about **$17.0 billion** in Q3. End-of-October **$81 billion** annualizes the revenue run rate rather than counting revenue recognized that year. During that same first half, [MiniMax](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0930/2026093002173.pdf) reports **$116.6 million**, and [Zhipu](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0924/2026092401583.pdf) **RMB 954 million**. Use the [December 2 central parity of RMB 6.7079](https://www.chinamoney.com.cn/english/bmkcpr/?tab=2) for a rough comparison and Anthropic comes out at **140× and 115×**, respectively. These figures compare consolidated company revenues over a matched period. Broader domestic and international market size or individual flagship revenues require different data.

Cost accounting also needs care: Anthropic's **$4.81 billion** cost of revenue in the first nine months, about 14.5% of revenue, mainly concerns serving its customers. The separate **$18.81 billion** in compute and infrastructure spending spans the entire company, model research and development and internal use included. The two lines overlap and adding them would double count some costs. Both have a broader scope than Fable-specific inference cost. The resources can support large-scale investment. Which GPU or model benefits remains undisclosed.

| B200 quote | Per GPU-hour | What it can tell us |
|---|---:|---|
| [Lambda](https://lambda.com/pricing), 8-GPU HGX on demand | **$7.69, about ¥51.6** | Public overseas retail rental, separate from a large-cluster contract |
| [Nebius](https://nebius.com/prices), HGX on demand | **$8.50, about ¥57.0** | Public overseas retail rental. Check region and configuration. |
| [KAI Chinese-language market](https://www.kaicloudpay.com/), single-GPU listing index | **¥50** | Data center location, inventory, and transaction unverified. This cannot establish a mainland transaction price. |
| [Lenovo eight-GPU B200 system configuration example](https://lenovopress.lenovo.com/lp2368-on-premise-vs-cloud-generative-ai-total-cost-of-ownership-2026-edition) | About **$550,000/system** | One-time system purchase, outside the hourly comparison |

A reliable completed mainland purchase or rental on comparable terms remains unverified. RMB pricing needn't establish mainland data-center location, and [NVIDIA's filing](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000075/nvda-20260726.htm) also identifies applicable export licensing requirements. Moreover, [Anthropic publicly uses](https://www.anthropic.com/news/higher-limits-spacex) Trainium, TPUs and NVIDIA GPUs. Calculating serving cost from even a B200 contract needs useful tokens per GPU-hour at a matched latency target. **Disclosed model parameters serve as specifications, the 20% discount as a starting assumption, and the financial filings and rentals as indicators of investment capacity.** Keep their evidentiary roles separate.
