---
title: "Where Is Amazon Ergo Actually Faster? Head-to-Head with DeepSeek and Kimi"
permalink: /en/2026/12/02/amazon-ergo-inference-intelligence/
date: 2026-12-02T20:10:00+08:00
last_modified_at: "2026-12-22"
summary: "Breaking down Amazon Ergo's 1.1T MoE, DSpark, and SRAM decode, then comparing speed, capability, and cost against DeepSeek V4.1 Flash‑1017 and Kimi K3.1 Pro on the same Artificial Analysis release."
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
translated_on: "2026-12-22"
source_sha256: "0b7a98cfeaa3bcd4cd35e78c441b7f4406fd77318f0cbeb4cd17aa0d41340b6c"
---

**On the three standard APIs, Ergo is fastest, Kimi scores highest overall, and DeepSeek is cheapest.** Switch endpoints and the order flips: move Kimi to Bedrock High Speed and Artificial Analysis (AA) estimates an average task time of 5.7 minutes, beating Ergo's 8.5 minutes. Amazon's headline 2,200 tok/s comes from a separate service tier altogether—the peak rate on a limited Turbo preview, distinct from the standard API below.

Before picking a model, separate three numbers: how much compute a model spends per step, how fast a service emits tokens, and how soon an agent finishes the job. Each answers a different question.

## 1. Specs side by side

| Public specification | Amazon Ergo 1.0 | DeepSeek V4.1 Flash‑1017 | Kimi K3.1 Pro |
|---|---:|---:|---:|
| Total parameters | **1.1T** | **552B backbone**, plus Engram and other weights | **2.8T** |
| Active per token | **55B** | **8B prefill / 16B decode** | **104B** |
| Long-context architecture | 48 sliding-window + 16 global GQA layers | CED varies compute by stage, compressed global KV | 69 KDA + 24 Gated DSA layers |
| Modalities and limits | Text in/out, 1M context, up to 128K output | Image/text in, text out, roughly 1M context | Image/text in, text out, roughly 1M context |
| Weight license | Custom Amazon open-weight license | MIT | Custom Kimi license |

Sources: [Ergo model card](https://huggingface.co/Amazon-FMR/Ergo), [public Ergo architecture](https://vllm.ai/blog/2026-12-01-amazon-ergo), [DeepSeek 1017 model card](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017), [DeepSeek service and weight specifications explained]({{ '/en/2026/12/02/deepinfer-950dt-production-economics/' | relative_url }}), and [Kimi K3.1 Pro model card](https://huggingface.co/moonshotai/Kimi-K3.1-Pro). The context windows sit close together, while output caps, queueing, and latency commitments vary by API and need checking individually.

Per step, Ergo activates about 3.44× as many weights as DeepSeek decode and 53% as many as Kimi. Applying a rough `2 × active parameters` rule to the linear layers puts compute at 110, 32, and 208 GFLOPs/token. That covers linear layers alone; long-context attention, routing, cross-GPU expert communication, drafting and verification, and actual HBM traffic after cache hits all sit outside it.

**Here is the twist: Ergo touches far more weights per step than DeepSeek, yet runs faster on these public standard APIs.** The answer lies in serving infrastructure rather than the parameter sheet.

## 2. Inside one token: sparse experts save compute, global layers keep the KV bill

![Ergo data flow: local and global attention layers, MoE execution through shared and selected experts, and independent DSpark drafts verified by the target model.]({{ '/assets/en/amazon-ergo-token-flow.svg' | relative_url }})

Ergo has 64 layers: layer 1 is dense and the remaining 63 are MoE. Each MoE layer packs 256 routed experts plus 1 shared expert, picking 8 routed experts and the shared expert per token. Inside each expert, Ergo uses two projections with squared ReLU rather than a standard three-matrix gated FFN, and each routed expert **applies RMSNorm to its own output before weighted combination**. In production, that choice directly affects whether kernels can fuse dispatch, both matmuls, normalization, and combine—so it shows up in real latency. [vLLM implementation](https://vllm.ai/blog/2026-12-01-amazon-ergo) · [SGLang implementation](https://www.lmsys.org/blog/2026-12-01-amazon-ergo/)

Attention splits into 48 layers with a 512-token sliding window (RoPE) and 16 global layers (NoPE). Sliding-window layers keep only recent context; global layers keep the full history. From the [public configuration](https://huggingface.co/Amazon-FMR/Ergo/blob/main/config.json)—8 KV heads, head dimension 128, separate K and V—those 16 global layers take **32 KiB/token in FP8 or 64 KiB in BF16**. For one 1,048,576-token sequence, the logical KV tensors alone occupy **32 or 64 GiB**, plus roughly 48 or 96 MiB for the 48 sliding-window layers. On Bedrock, add page tables, quantization metadata, draft KV, replicas, and network overhead on top.

Compute shifts the same way. Counting QK and AV across the 16 global layers gives roughly `4 × 64 Q heads × 128 × 16 × history length`. At 1M context, that hits roughly 550 GFLOPs per generated token—five times the 110 GFLOPs rough estimate for the 2×55B linear path. On a pure FLOPs basis, the two lines cross around **210,000 tokens**. Actual wall time depends on each chip's compute-to-bandwidth ratio, yet the crossover makes clear that short-request decode speed reflects the short-context regime. Both Ergo and DeepSeek 1017 advertise 1M context, while Ergo's global KV bill and DeepSeek's compressed KV follow very different cost curves.

Self-hosting still takes multiple GPUs. Amazon's MXFP4, MXFP8, and BF16 downloads weigh in at 626 GB, 1.17 TB, and 2.22 TB—even at 4 bit, the packaged model runs heavier than 0.5 bytes per parameter. [vLLM's day-zero validation](https://vllm.ai/blog/2026-12-01-amazon-ergo) ran the MXFP4 path on a single 8×H200 node; practical batch capacity at 1M context and whether kernels execute native FP4 arithmetic depend on kernel support and further benchmarking.

## 3. What 400, 2,200, and 277 actually measure

Three headline figures come from three distinct setups:

- **400+ tok/s**: Amazon's stated speed for the standard Bedrock Trainium3 service.
- **Up to 2,200 tok/s**: Amazon's peak for the same model on the limited Turbo preview, launched without announced pricing. Per the [Trainium3SR announcement](https://www.aboutamazon.com/news/aws/aws-trainium3sr-ai-inference-chip), Trainium3 handles prefill while a dedicated on-chip SRAM accelerator handles decode, linked over a high-speed interconnect. Longer prompts push prefill share up; agent runs still pay full wait time for external tools and sandboxes. Chip count, SRAM capacity, cache hit rates, and high-concurrency behavior for Turbo remain undisclosed. Since Ergo is MoE, each token reads only selected experts, unlike a dense model reading all 1.1T weights every step.
- **277 tok/s**: Artificial Analysis's third-party end-to-end API output rate against the standard endpoint. It folds in reasoning tokens and request waits, putting it on a different footing from an isolated decode loop or GPU/rack throughput. [AA's methodology](https://artificialanalysis.ai/methodology/performance-benchmarking) spans 1K/10K/100K inputs and multi-turn agent workloads, aggregating available scenarios over the past five days—so newly launched Ergo has a shorter observation window. AA's "first answer" stops at the first **answer** token, which already includes internal reasoning time and runs longer than TTFT measured to the first reasoning token.

Two nearby headlines are easy to tangle with Ergo Turbo: [NVIDIA and Cerebras](https://nvidianews.nvidia.com/news/cerebras-and-nvidia-collaborate-to-accelerate-agentic-inference) pair **GB300 NVL72 prefill with CS‑3 decode**, and AWS earlier [announced a collaboration with Cerebras](https://press.aboutamazon.com/aws/2026/3/aws-and-cerebras-collaboration-aims-to-set-a-new-standard-for-ai-inference-speed-and-performance-in-the-cloud). Both confirm that disaggregated prefill and decode has become an industry pattern; public sources still leave Ergo Turbo's actual hardware pairing and the test setup behind 2,200 tok/s undisclosed.

## 4. Same leaderboard, different endpoints

Below is a same-day snapshot from December 2, 2026 on AA Intelligence Index v5.0.2. The baseline compares standard endpoints and keeps the Turbo peak separate. [Ergo](https://artificialanalysis.ai/models/amazon-ergo) · [DeepSeek 1017](https://artificialanalysis.ai/models/deepseek-v4-1-flash-1017) · [Kimi](https://artificialanalysis.ai/models/kimi-k3-1-pro) · [Endpoint comparison](https://artificialanalysis.ai/embed/llm-performance-leaderboard)

| Service endpoint | AA overall score | First answer | AA end-to-end output rate | Estimated weighted task time | Weighted bill/task |
|---|---:|---:|---:|---:|---:|
| Ergo · Bedrock Standard | **38** | **17.81 s** | **277 tok/s** | **8.5 min** | **$1.67** |
| DeepSeek 1017 Max · DeepSeek | 32 | 42.34 s | 165 tok/s | 14.1 min | **$0.60** |
| Kimi K3.1 Pro · Moonshot Standard | **47** | 149.98 s | 34 tok/s | 35.3 min | $3.68 |
| Kimi K3.1 Pro High Speed · Moonshot | 47 | 49.52 s | — | 11.4 min | $4.42 |
| Kimi K3.1 Pro High Speed · Bedrock | 47 | 22.48 s | — | **5.7 min** | $4.37 |

![Three models on the same AA release: standard Ergo has a shorter estimated task time, high-speed Bedrock Kimi is shorter still, and Kimi has the highest overall score.]({{ '/assets/en/amazon-ergo-aa-speed.svg' | relative_url }})

AA derives weighted task time from test generation volumes and separately measured rates, so live agents add tool and sandbox waits on top. Overall scores reflect model-level evaluations carried across hosts. Against standard DeepSeek, Ergo trims estimated task time by roughly 40% at about 2.78× the bill. Against high-speed Kimi on Bedrock, Ergo starts answering sooner (17.81 s vs 22.48 s), takes longer overall (8.5 min vs 5.7 min), and costs about 38% as much. Fast third-party endpoints can shift DeepSeek's spot too, so rankings apply strictly to the endpoints listed.

| AA component (snapshot) | Ergo | DS 1017 Max | Kimi K3.1 Pro |
|---|---:|---:|---:|
| Terminal-Bench 4.1, terminal tasks | 49.0% | 32.3% | **68.2%** |
| FrontierCode-AA 2.0 | **28.8%** | 28.2% | 25.5% |
| AutomationBench-AA | 69.0% | 66.6% | **73.3%** |
| AA-Briefcase 1.1, Elo | 1633 | 1570 | **1672** |
| CritPt v2 Hard, physics reasoning | 38.0% | 25.0% | **49.5%** |
| HLE-Diamond | 20.5% | 25.3% | **37.3%** |
| Terminal-Bench-Science 0.1 | 19.5% | 12.9% | **34.3%** |

Ergo's strengths lean sharply by category: it beats DS by 16.7 percentage points on terminal tasks and 13 points on hard physics, yet trails on HLE. Kimi leads most components, while all three cluster between 25% and 29% on FrontierCode—close to measurement noise.

[Amazon's launch evaluation](https://www.aboutamazon.com/amazon-ergo) shows a similar split. Ergo versus Kimi landed at 74.2% vs 77.9% on DeepSWE, 46.2% vs 63.3% on Terminal-Bench 4.0, and 31.5 vs 29.3 on FrontierSWE v2. On FMR-Bench AI SWE, tailored closer to internal engineering, Ergo led 65.4% to 58.6%, with Amazon reporting 14.3 vs 21.7 minutes and $1.41 vs $1.58. That private suite reflects Amazon's internal workload; public AA scores carry the broader comparison.

For timed third-party runs, check Plotly's 43-problem data-analytics suite: [Ergo](https://plotly.com/blog/ergo-plotly-data-analytics-bench/) scored 40/43 with a 31-second median and $4.21 total, while [Kimi](https://plotly.com/blog/kimi-k3-1-pro-plotly-data-analytics-bench/) scored 42/43 at 153 seconds and $13.47. A two-problem gap sits within the rerun variance Plotly flags, and speed and cost reflect one run on each deployment. Plotly's [DeepSeek Flash test](https://plotly.com/blog/deepseek-v4-1-flash-data-analysis-benchmark/) ran in September, prior to 1017, so the 1017 slot stays blank here.

## 5. What you can reproduce self-hosted: the DSpark ablation

For self-hosted deployments, the cleanest check toggles the draft model on the same GPUs and weights. [vLLM SPEED-Bench](https://vllm.ai/blog/2026-12-01-amazon-ergo#dspark) on 8×B300, MXFP4, TP8/EP8 measured:

| Test point | No draft | Fixed DSpark K=8 | K=8 + adaptive verification |
|---|---:|---:|---:|
| Concurrency 1, single-user decode | 101.4 tok/s | 300.9 tok/s | 301.9 tok/s |
| Concurrency 256, whole-instance output throughput | 7,600 tok/s | 12,590 tok/s | 14,368 tok/s |

[Ergo's DSpark draft](https://huggingface.co/Amazon-FMR/Ergo-dspark) has just 5 layers and its own sliding-window KV cache. Using intermediate representations from the target, it proposes up to 8 positions per step for verification, with accepted tokens varying by confidence. For a single user, fixed K=8 and adaptive verification finish virtually tied (300.9 vs 301.9 tok/s). At concurrency 256, skipping low-confidence tail checks lifts whole-instance throughput from 12,590 to 14,368 tok/s. Teams can retest this speedup directly; Turbo's peak rests on a separate hardware stack and belongs in its own bucket.

Throughput and single-user responsiveness pull in opposite directions. With MXFP4, FP8 KV, and DSpark, [SGLang/NVIDIA's AgentX](https://www.lmsys.org/blog/2026-12-01-amazon-ergo/#performance) defines interactivity as `1/P90 ITL`. At single request, GB300 NVL72 hits 378 tok/s/user and Rubin NVL72 hits 655.3. Under load, GB300 at C64 trades 80.6 tok/s/user for 43,874 tok/s/GPU, while Rubin at C112 trades 73.9 tok/s/user for 76,115 tok/s/GPU. Per-GPU throughput here includes input and cached input tokens, and the two high-concurrency points sit at different levels (C64 vs C112)—each captures a serving tradeoff point rather than raw peak parity.

## 6. Quality, cost, licensing, and how I'd pick

**Strong pretraining efficiency; downstream quality still hinges on post-training.** On Amazon's held-out code set, Ergo base hit 0.1559 nats/byte, just below post-trained Kimi K3/K3.1 Pro at 0.1564. On its own scale, Amazon estimates 19.6× code and 5.9× document compute efficiency over Kimi K2 Base—measuring estimated compute to reach a given loss on two private test sets. The solid engineering signal is that the small-model fit (0.1562) closely tracked the measured large-model code loss (0.1559), showing a well-behaved scaling curve. Actual agent performance still comes down to post-training and tooling. [Amazon's training account](https://www.aboutamazon.com/amazon-ergo)

**Price per successful task.** [Ergo standard global cross-region pricing](https://aws.amazon.com/products/ergo/pricing/) runs $1 input, $3 output, $0.03 cache read, and $1.25 per 30-minute cache write per million tokens. [First-party DeepSeek](https://api-docs.deepseek.com/quick_start/pricing/) lists $0.30/$1.20 peak and $0.15/$0.60 off-peak; Kimi Standard is $2/$10. Multi-turn agents need cold inputs, cache reads and writes, reasoning output, tool waits, and retries all on the ledger. Whenever failures require reruns, measure real unit cost as `total spend ÷ successes`. On the latency side, track first answer, ITL P90, and whole-task percentiles.

**Open weights come with a revenue threshold.** The [Ergo license](https://huggingface.co/Amazon-FMR/Ergo/blob/main/LICENSE.md) allows commercial use, fine-tuning, and redistribution under an acceptable use policy. However, for a model-as-a-service (MaaS) business where the licensee and affiliates earn over $20 million in total revenue across any consecutive 12 months, offering Ergo or a customized version requires a written agreement with Amazon. Internal use, research, and non-MaaS product features are exempt. Confirm both the revenue cap and service boundary before launch.

**How I'd choose:** For hard, long-horizon, low-tolerance work, start with Kimi and then decide whether High Speed justifies the extra spend. For high-volume, budget-sensitive traffic, use DS 1017 as the baseline. For text-based software engineering with heavy tool calls where faster default delivery matters, put Ergo into a head-to-head trial. Before locking in a deployment, run an A/B on your own tasks with matched tools, reasoning budget, initial cache state, and concurrency, logging success rate, time to first answer, whole-task P50/P95, and cost per success. That separates real wall-clock savings from faster token emission on a chart.
