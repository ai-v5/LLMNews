---
title: "Where Is Amazon Ergo Faster? A Like-for-Like Comparison with DeepSeek and Kimi"
permalink: /en/2026/12/02/amazon-ergo-inference-intelligence/v1/
date: 2026-12-02T20:10:00+08:00
last_modified_at: "2026-12-02"
summary: "Inside Amazon Ergo's 1.1T MoE, DSpark, and SRAM decode, with speed, intelligence, and cost compared against DeepSeek V4.1 Flash‑1017 and Kimi K3.1 Pro on the same Artificial Analysis release."
section: explainer
label: "Models and inference"
tags: [Amazon Ergo, DeepSeek, Kimi, Trainium, inference performance]
demo: false
sources:
  - title: "Amazon Ergo launch, training, and evaluation"
    url: "https://www.aboutamazon.com/amazon-ergo"
  - title: "Ergo public weights and model card"
    url: "https://huggingface.co/Amazon-FMR/Ergo"
  - title: "Trainium3SR inference system"
    url: "https://www.aboutamazon.com/news/aws/aws-trainium3sr-ai-inference-chip"
  - title: "Ergo implementation in vLLM and DSpark measurements"
    url: "https://vllm.ai/blog/2026-12-01-amazon-ergo"
  - title: "Ergo implementation in SGLang and AgentX measurements"
    url: "https://www.lmsys.org/blog/2026-12-01-amazon-ergo/"
  - title: "Artificial Analysis performance leaderboard"
    url: "https://artificialanalysis.ai/embed/llm-performance-leaderboard"
translated_on: "2026-12-03"
source_sha256: 7b86dc95a0f218fc15fde42fab754d0bdc3d0979c1d39bd3e99a433c0771d158
layout: post
lang: en
version_of: /en/2026/12/02/amazon-ergo-inference-intelligence/
alternate: /2026/12/02/amazon-ergo-inference-intelligence/v1/
---

**Across the three standard APIs, Ergo is fastest, Kimi scores highest overall, and DeepSeek costs least.** That ranking depends on the endpoints. Switch Kimi to Bedrock High Speed and AA's estimated mean task time falls to **5.7 minutes**, below Ergo's **8.5 minutes**. Amazon's advertised **2,200 tok/s** describes a different service: the peak for a limited Turbo preview, distinct from measurements of the standard API below.

Three quantities matter here: how much computation a model needs per step, how fast a service emits text, and how soon an agent finishes the job. Each answers a different question.

## 1. Three models side by side

| Public specification | Amazon Ergo 1.0 | DeepSeek V4.1 Flash‑1017 | Kimi K3.1 Pro |
|---|---:|---:|---:|
| Total parameters | **1.1T** | **552B backbone**, plus Engram and other weights | **2.8T** |
| Active per token | **55B** | **8B prefill / 16B decode** | **104B** |
| Long-context architecture | 48 sliding-window + 16 global GQA layers | CED varies compute by stage, compressed global KV | 69 KDA + 24 Gated DSA layers |
| Modalities and limits | Text in/out, 1M context, up to 128K output | Image/text in, text out, roughly 1M context | Image/text in, text out, roughly 1M context |
| Weight license | Custom Amazon open-weight license | MIT | Custom Kimi license |

Sources: [Ergo model card](https://huggingface.co/Amazon-FMR/Ergo), [public Ergo architecture](https://vllm.ai/blog/2026-12-01-amazon-ergo), [DeepSeek 1017 model card](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017), [DeepSeek service and weight specifications explained]({{ '/en/2026/12/02/deepinfer-950dt-production-economics/' | relative_url }}), and [Kimi K3.1 Pro model card](https://huggingface.co/moonshotai/Kimi-K3.1-Pro). Similar context windows do not establish equal API output limits, queueing, or latency commitments.

Ergo uses roughly **3.44 times** as much active weight per step as DeepSeek decode, or **53%** as much as Kimi. A crude **2 × active parameters** estimate for the linear layers gives **110, 32, and 208 GFLOPs/token**, respectively. This excludes long-context attention, routing, inter-GPU expert communication, drafting, and verification. It neither implies the same volume is reread from HBM each step nor accounts for cache reuse. **Why is Ergo faster on these public APIs despite using more weights per step than DeepSeek?** Deployment matters. A parameter table cannot establish which chip wins.

## 2. One Ergo token: experts save compute, global layers still retain history

![Ergo data flow: local and global attention layers, MoE execution through shared and selected experts, and independent DSpark drafts verified by the target model.]({{ '/assets/en/amazon-ergo-token-flow.svg' | relative_url }})

Ergo has 64 layers. The first is dense and the other 63 are MoE. Each MoE layer has 256 routed experts and one shared expert. A token selects eight routed experts plus the shared expert. Experts use two projections and squared ReLU, distinct from a typical three-matrix gated FFN. Each routed expert **applies RMSNorm to its output before the weighted combination**. This matters for fusing dispatch, the two matrix multiplications, normalization, and combine in deployment. [vLLM implementation](https://vllm.ai/blog/2026-12-01-amazon-ergo) · [SGLang implementation](https://www.lmsys.org/blog/2026-12-01-amazon-ergo/)

Attention combines 48 layers with a 512-token sliding window (RoPE) and 16 global layers (NoPE). Sliding-window layers retain recent history only. Global layers retain it all. The [public configuration](https://huggingface.co/Amazon-FMR/Ergo/blob/main/config.json) gives eight KV heads, dimension 128, with separate K and V. The **16 global layers** need **32 KiB/token in FP8 or 64 KiB in BF16**. A single 1,048,576-token sequence therefore uses **32 or 64 GiB**, plus roughly **48 or 96 MiB** for the 48 windows of 512 tokens. These are logical tensor sizes, excluding page tables, quantization metadata, draft KV, and redundant copies. They are neither measured Bedrock memory nor network traffic. Counting only QK and AV in the 16 global layers, long-context work is approximately **4 × 64 Q heads × 128 × 16 × history length**. At 1M that reaches about **550 GFLOPs/generated token**, versus 110 GFLOPs for the rough 2×55B parameter path. The estimates cross around **210,000 tokens**. These are calculated FLOPs, and elapsed time need not scale in proportion. Short-request decode speed cannot simply be extrapolated to 1M.

This illustrates a subtle distinction: Ergo accepts 1M tokens, but its long-context cost differs from DeepSeek 1017, which emphasizes compressed KV.

Open weights do not imply single-GPU operation. Amazon's MXFP4, MXFP8, and BF16 downloads are about **626 GB, 1.17 TB, and 2.22 TB** respectively. Four-bit weights therefore do not make the entire model exactly 0.5 bytes per parameter. [vLLM's day-zero validation](https://vllm.ai/blog/2026-12-01-amazon-ergo) ran the MXFP4 path on one node with 8×H200. That neither establishes arbitrary batches of 1M requests on eight GPUs nor specifies native FP4 arithmetic.

## 3. What do 400, 2,200, and 277 actually measure?

**400+ tok/s** is Amazon's figure for standard Bedrock Trainium3. **Up to 2,200 tok/s** is its peak for the same model on limited-preview Turbo, for which no price was announced at launch. Amazon's [Trainium3SR announcement](https://www.aboutamazon.com/news/aws/aws-trainium3sr-ai-inference-chip) describes Trainium3 for prefill and a dedicated on-chip SRAM accelerator for decode linked by a high-speed network. Longer prompts make frontend time more important. External tools and sandboxes in an agent workflow do not accelerate alongside decode. Public information cannot establish Turbo's chip count, SRAM capacity, cache hits for the same request, or high-concurrency performance. Ergo is MoE and each token routes only to selected experts. A dense-model explanation assuming all 1.1T weights are read every step does not apply.

A separate [NVIDIA and Cerebras announcement](https://nvidianews.nvidia.com/news/cerebras-and-nvidia-collaborate-to-accelerate-agentic-inference) pairs **GB300 NVL72 prefill with CS‑3 decode**. AWS had also [announced a Cerebras collaboration](https://press.aboutamazon.com/aws/2026/3/aws-and-cerebras-collaboration-aims-to-set-a-new-standard-for-ai-inference-speed-and-performance-in-the-cloud) earlier. Both illustrate industry interest in separating the two stages. Neither establishes **Ergo Turbo = GB300 + CS‑3** or supplies test evidence for 2,200.

**277 tok/s** comes from third-party Artificial Analysis (AA) requests to the standard endpoint. It measures end-to-end API output rate including reasoning tokens and request waits, **not** the isolated model decode loop or throughput of a GPU or rack. [AA's methodology](https://artificialanalysis.ai/methodology/performance-benchmarking) covers 1K/10K/100K inputs and multi-turn agent scenarios, aggregating available scenarios over the previous five days. The observation window for newly launched Ergo may be shorter. AA's “first answer” is the first **answer** token, potentially after internal reasoning. It differs from TTFT that stops at the first reasoning token.

## 4. Same leaderboard, different endpoints can change the ranking

These are same-day endpoint snapshots for **December 2, 2026, AA Intelligence Index v5.0.2**. The main comparison uses each provider's standard endpoint and excludes the Turbo ceiling. [Ergo](https://artificialanalysis.ai/models/amazon-ergo) · [DeepSeek 1017](https://artificialanalysis.ai/models/deepseek-v4-1-flash-1017) · [Kimi](https://artificialanalysis.ai/models/kimi-k3-1-pro) · [Endpoint comparison](https://artificialanalysis.ai/embed/llm-performance-leaderboard)

| Service endpoint | AA overall score | First answer | AA end-to-end output rate | Estimated weighted task time | Weighted bill/task |
|---|---:|---:|---:|---:|---:|
| Ergo · Bedrock Standard | **38** | **17.81 s** | **277 tok/s** | **8.5 min** | **$1.67** |
| DeepSeek 1017 Max · DeepSeek | 32 | 42.34 s | 165 tok/s | 14.1 min | **$0.60** |
| Kimi K3.1 Pro · Moonshot Standard | **47** | 149.98 s | 34 tok/s | 35.3 min | $3.68 |
| Kimi K3.1 Pro High Speed · Moonshot | 47 | 49.52 s | — | 11.4 min | $4.42 |
| Kimi K3.1 Pro High Speed · Bedrock | 47 | 22.48 s | — | **5.7 min** | $4.37 |

![Three models on the same AA release: standard Ergo has a shorter estimated task time, high-speed Bedrock Kimi is shorter still, and Kimi has the highest overall score.]({{ '/assets/en/amazon-ergo-aa-speed.svg' | relative_url }})

AA estimates weighted time from generated volumes in its tests and separately measured rates. **It does not time a real agent from a start click through sandbox exit.** Scores identify model evaluations and do not imply each host reran all quality questions. Relative to the standard DS endpoint, Ergo's weighted time is about **40%** shorter and its bill about **2.78×** higher. Compared with high-speed Kimi on Bedrock, Ergo starts answering sooner but has a longer estimated task time and costs about **38%** as much. Fast third-party DeepSeek endpoints can change its ranking too, so “Ergo is always faster than DeepSeek” is unsupported.

| AA component (snapshot) | Ergo | DS 1017 Max | Kimi K3.1 Pro |
|---|---:|---:|---:|
| Terminal-Bench 4.1, terminal tasks | 49.0% | 32.3% | **68.2%** |
| FrontierCode-AA 2.0 | **28.8%** | 28.2% | 25.5% |
| AutomationBench-AA | 69.0% | 66.6% | **73.3%** |
| AA-Briefcase 1.1，Elo | 1633 | 1570 | **1672** |
| CritPt v2 Hard, physics reasoning | 38.0% | 25.0% | **49.5%** |
| HLE-Diamond | 20.5% | 25.3% | **37.3%** |
| Terminal-Bench-Science 0.1 | 19.5% | 12.9% | **34.3%** |

**Ergo's advantages are task-specific.** It leads DS by 16.7 percentage points on terminal tasks and 13 points on this hard physics task, yet trails on HLE. Kimi leads most components. All three FrontierCode scores lie between 25% and 29%, so small gaps deserve restraint. Even [Amazon's launch evaluation](https://www.aboutamazon.com/amazon-ergo) gives mixed results. Ergo versus Kimi was **74.2% vs 77.9%** on DeepSWE, **46.2% vs 63.3%** on Terminal-Bench **4.0**, and **31.5 vs 29.3** on FrontierSWE v2. On FMR-Bench AI SWE, closer to Amazon's own engineering work, the scores were **65.4% vs 58.6%**. For the same internal use case, Amazon reported **14.3 vs 21.7 minutes and $1.41 vs $1.58**. The private tasks cannot be independently rerun and do not replace the general-purpose AA scores.

For independent wall-clock measurements, see [Plotly's Ergo test](https://plotly.com/blog/ergo-plotly-data-analytics-bench/) and [Kimi test](https://plotly.com/blog/kimi-k3-1-pro-plotly-data-analytics-bench/) on 43 data-analysis problems. Ergo scored **40/43, median task 31 seconds, $4.21 for the suite**. Kimi scored **42/43, 153 seconds, $13.47**. Two questions is within the scale of rerun variation the benchmark identifies. Speed and bills describe these deployments in one run. Plotly's [DeepSeek Flash test](https://plotly.com/blog/deepseek-v4-1-flash-data-analysis-benchmark/) actually ran in September, before 1017. **The older Flash result cannot fill the 1017 column.**

## 5. What can a self-hosted deployment reproduce? Toggle drafting on the same model

A cleaner comparison than dividing the vendor's 2,200 by another API's rate is **the same GPUs and model with the draft model off and on**. [vLLM SPEED-Bench](https://vllm.ai/blog/2026-12-01-amazon-ergo#dspark) used 8×B300, MXFP4, TP8/EP8:

| Test point | No draft | Fixed DSpark K=8 | K=8 + adaptive verification |
|---|---:|---:|---:|
| Concurrency 1, single-user decode | 101.4 tok/s | 300.9 tok/s | 301.9 tok/s |
| Concurrency 256, whole-instance output throughput | 7,600 tok/s | 12,590 tok/s | 14,368 tok/s |

[Ergo's DSpark draft](https://huggingface.co/Amazon-FMR/Ergo-dspark) has only five layers and a separate sliding-window KV cache. Using intermediate representations from the target, it proposes up to eight positions at once for the target to verify. Eight positions are not necessarily accepted per round. At single-user load, fixed eight and adaptive perform similarly. At high concurrency, skipping low-confidence tail verification materially raises throughput. This A/B identifies a gain an engineering team can retest. Multiplying it by Turbo's promotional multiplier would double-count unverified effects.

Throughput and single-user interactivity pose a separate tradeoff. With MXFP4, FP8 KV, and DSpark, [SGLang/NVIDIA's AgentX](https://www.lmsys.org/blog/2026-12-01-amazon-ergo/#performance) reports single-request interactivity of **378 tok/s/user** on GB300 NVL72 and **655.3** on Rubin NVL72, defined as **1/P90 ITL**. At higher concurrency, GB300 at C64 gets **80.6 tok/s/user** alongside **43,874 tok/s/GPU**. Rubin at C112 gets **73.9 tok/s/user** and **76,115 tok/s/GPU**. The latter throughput metric **includes input and cached input**, so it is not output/GPU. The high-concurrency points also have different concurrency levels. They illustrate service tradeoffs without furnishing a direct peak chip comparison.

## 6. Choosing on quality, cost, and license

**Pretraining results matter, but loss does not measure agent performance.** Amazon says Ergo base reached **0.1559 nats/byte** on its chosen held-out code set, slightly below post-trained Kimi K3/K3.1 Pro at **0.1564**. On Amazon's own scale, it estimates **19.6× code and 5.9× document** compute efficiency versus Kimi K2 Base. Neither test set is public. The estimates concern compute to reach a given loss, distinct from total measured training cost or “19.6 times better at coding.” An encouraging observable signal is that the code loss fitted from smaller models, **0.1562**, is close to the measured large-model **0.1559**. Downstream tasks still depend on post-training and tools. [Amazon's training account](https://www.aboutamazon.com/amazon-ergo)

**Count the bill per successful task.** [Ergo standard global cross-region prices](https://aws.amazon.com/products/ergo/pricing/) are $1 input, $3 output, $0.03 cache read, and $1.25 per 30-minute cache write, all per million tokens. For [first-party DeepSeek](https://api-docs.deepseek.com/quick_start/pricing/) the table uses peak $0.30/$1.20 and off-peak $0.15/$0.60. Kimi Standard is $2/$10. For multi-turn agents record cold inputs, cache reads/writes, reasoning output, tool waits, and retries. Where failures must be redone, divide total spend by successful tasks. Output unit price alone cannot capture that. For interactivity record first answer, ITL P90, and task completion-time percentiles.

**Weight availability does not imply unrestricted open source.** The [Ergo license](https://huggingface.co/Amazon-FMR/Ergo/blob/main/LICENSE.md) permits commercial use, fine-tuning, and redistribution under an acceptable use policy. For a model-as-a-service operation where the licensee and affiliates together earn **over $20 million** in total revenue in any consecutive 12 months, a written agreement with Amazon is required before offering Ergo or a customized version in that business. Exceptions cover internal use, research, and product features outside MaaS. “Commercial use permitted” alone is insufficient for a deployment decision.

**My recommendation.** Start with Kimi for hard, long, failure-sensitive tasks, then decide whether high speed warrants the premium. Use DS 1017 as the baseline for large volumes of low-cost requests. For text software engineering, repeated tool calls, and a faster default service, test Ergo as a middle option. Before deploying, run representative tasks with identical tools, reasoning budget, initial cache state, and concurrency. Record success, time to first answer, whole-task P50/P95, and cost per success. Those measures reveal whether Turbo or self-hosted DSpark saves actual time or just improves token emission in a benchmark.
