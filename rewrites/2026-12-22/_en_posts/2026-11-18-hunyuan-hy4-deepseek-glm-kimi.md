---
title: "Where Does Hunyuan Hy4 Flash Save? Architecture, Memory, and Task Costs Across Six Models"
permalink: /en/2026/11/18/hunyuan-hy4-deepseek-glm-kimi/
date: 2026-11-18T10:46:00+08:00
summary: "Comparing Hunyuan Hy4 Preview, Hy4, and Flash with DeepSeek V4.1 Flash, GLM-5.3-Flash, and Kimi K3.1 Pro across active compute, resident weights, context state, and API bills to separate published configs from missing benchmark conditions."
last_modified_at: "2026-12-22"
section: explainer
label: "Model architecture and inference systems"
tags: [Hunyuan, DeepSeek, GLM, Kimi, MoE, KV Cache]
demo: false
sources:
  - title: "Tencent: Official Hy4 Preview model specifications"
    url: "https://github.com/Tencent-Hunyuan/Hy4-preview/blob/main/README_CN.md"
  - title: "Tencent: Hy4 release"
    url: "https://www.tencent.com/tencent-launches-hy4-joining-the-ranks-of-the-worlds-leading-open-source-ai-models/"
  - title: "Tencent: Hy4 Flash release"
    url: "https://www.tencent.com/zh-cn/tencent-launches-hy4-flash-to-power-high-speed-cost-efficient-ai-deployment-for-everyday-workflows/"
  - title: "DeepSeek V4.1 Flash technical report"
    url: "https://arxiv.org/html/2609.19969v1"
  - title: "DeepSeek V4.1 Flash 1017 model card"
    url: "https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017"
  - title: "Zhipu: GLM-5.3-Flash"
    url: "https://z.ai/blog/glm-5.3-flash"
  - title: "Moonshot AI: Kimi K3.1 Pro model card"
    url: "https://huggingface.co/moonshotai/Kimi-K3.1-Pro/blob/main/README.md"
  - title: "Tencent Cloud TokenHub China pricing"
    url: "https://cloud.tencent.com/document/product/1823/130055/"
translated_on: "2026-12-22"
source_sha256: "bde5f7e36af666c15e992e005f391b0c1a139c2465ae930977694688b86dbf74"
---

The sharpest move in Hunyuan Hy4 Flash is that it cuts three things at once: expert compute, long-context state, and output length. Tencent puts it at 224B total parameters, 12B active, and 64B in Engram, with KV cache dropping to 1/6 of Hy4's. That 1/6 shrinks KV cache capacity; HBM traffic, time to first token, and real task cost each have their own bottlenecks. Side by side, the other three labs take clear paths: DeepSeek splits active parameters into 8B for prefill and 16B for decode; GLM replaces most layers with fixed-size linear attention state; Kimi also uses hybrid attention, plowing its savings into a 2.8T / 104B flagship.

As of November 18, 2026, Hy4 Preview is the only one of the three Hunyuan releases with downloadable official weights and a layer-by-layer config. Hy4 and Flash are live on API, and Tencent has signaled open-source plans, yet official weights, layer configs, and a full Flash technical report remain unreleased for download. Below, we keep reproducible configs and vendor disclosures on separate tracks, using Preview's layer layout strictly to explain Preview.

## Six models side by side

| Model | Parameter scale | Attention, experts, and special structures | Context and input | Weights and reproducibility |
| --- | --- | --- | --- | --- |
| **Hy4 Preview** | Backbone 770B / 49B; plus MTP 10B / 0.7B | 78 layers (1 dense + 77 MoE), 8 of 256 routed experts plus 1 shared; Gated DSA + IndexCache; 4-way iHC | 1M; text | Apache-2.0; [BF16](https://huggingface.co/tencent/Hy4-preview), [FP8](https://huggingface.co/tencent/Hy4-preview-FP8), and config |
| **Hy4 release** | Tencent Cloud lists 770B / 49B; vision and MTP not yet itemized | MoE; scaled pretraining and post-training, added vision understanding and computer use; layer details still missing | 1M; image and text | API; weights and system card announced, public download not yet seen |
| **Hy4 Flash** | 224B including 64B Engram; 12B active | Hybrid attention, LatentMoE, Engram; layer schedule, expert routing, and quantization undisclosed | 1M; image and text | API; weight release planned, download not yet seen |
| **DeepSeek V4.1 Flash 1017** | 552B backbone plus 196B Engram; prefill 8B / decode 16B active | 20-layer causal encoder + 20-layer decoder; 6 of 384 routed experts plus 1 shared; cross-layer CSA2 reuse, FP4 main KV, local SWA, bounded replay | 1M; image and text | [MIT weights and config](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017); 1017 is a post-training minor release |
| **GLM-5.3-Flash** | 320B / 18B active | 45 layers = 34 KDA + 11 DSA; first 3 dense, 8 of 288 routed experts; 4-way mHC | 1M; Zhipu API accepts images, video, and more | MIT; [FP8](https://huggingface.co/zai-org/GLM-5.3-Flash), [BF16](https://huggingface.co/zai-org/GLM-5.3-Flash-BF16) |
| **Kimi K3.1 Pro** | 2.8T / 104B active | 93 layers = 69 KDA + 24 Gated DSA; LatentMoE, 16 of 896 routed experts plus 2 shared; 401M vision encoder | 1,048,576; natively multimodal | [MXFP4 weights / MXFP8 activations](https://huggingface.co/moonshotai/Kimi-K3.1-Pro); Kimi K3.1 Pro custom license |

These launches landed on different dates across the season: Hunyuan Preview on August 28, Hy4 release on November 4, and Flash on November 16. DeepSeek unveiled the V4.1 architecture on [September 10](https://api-docs.deepseek.com/news/news260910/) and pushed a [weights and post-training update](https://api-docs.deepseek.com/news/news261017/) on October 17. GLM here refers to 5.3-Flash from August 26 (distinct from flagship 5.3 and faster FlashX). Kimi K3.1 Pro debuted October 24, with official weights released later; pricing below uses K3.1 Pro's standard tier, excluding K3 and the HighSpeed API.

## Three Hunyuan versions: reproducible architecture and product trade-offs

Preview lets us audit down to every layer. The [public config](https://huggingface.co/tencent/Hy4-preview/blob/main/config.json) lists hidden size 6144, expert intermediate width 2048, Q/KV latent ranks 2048/512, and 64 attention heads. The Gated DSA indexer filters history with 32 query heads of dimension 128, and attention reads at most 2048 positions per query. IndexCache reuses selected indices across layers so later layers skip redundant scoring. What gets cut is index recomputation; each MLA layer still retains full historical K/V rather than keeping only 2048 positions. Making long context fast requires pushing down at least three numbers together: retained positions, history scanned by the indexer, and HBM bandwidth for pulling selected positions. Four-way iHC also adds residual state and cross-layer mixing that weight compression and speculative decoding leave intact.

Taking Preview's main MLA cache gives a clean baseline calculation: one 512-dim KV latent plus one 64-dim RoPE key per layer per token, both BF16 on a single replica, yields a logical size of `78 × (512 + 64) × 2 = 89,856 B/token`. At 1,048,576 tokens that comes to about **87.75 GiB/sequence**. That is the logical capacity for a single replica across all 78 layers; per-GPU and actual backend HBM usage differ once indexer state, page metadata, alignment, and workspace are factored in. As long as the serving stack keeps the full historical MLA cache under the same representation and retention rule, DSA sparse selection and index reuse leave those 87.75 GiB untouched.

The main Hy4 release shifts its weight toward training and task scope. Both carry the public 770B / 49B headline, yet the two checkpoints can still differ internally. Vision introduces visual encoding, projection, and extra tokens; computer use leans heavily on multi-round tools, screenshots, and long-running task state. When benchmarking Hy4, I would split vision preprocessing, model prefill, tool execution, and final acceptance rather than extrapolating from Preview's weights or throughput.

Flash splits into three independent data paths:

- Hybrid attention changes how KV or recurrent state grows with context length.
- LatentMoE runs expert math inside a narrower representation, leaving room to shrink expert GEMMs and token dispatch payloads. Real cross-GPU traffic savings depend on whether projection runs before send or after receive, where shared branches sit, and whether the runtime actually ships narrow tensors over the link.
- The 64B Engram, roughly 28.6% of total parameters, moves part of knowledge capacity into conditional lookup. That table consumes real memory: by raw parameter count alone, 8-bit and 4-bit take **64 GB** and **32 GB**, before scales, indices, and replicas. Profiling it means tracking lookup bytes, hot-item hit rate, in-batch reuse, and host↔device traffic separately; Tencent has yet to disclose the actual Engram precision or tier placement in production.

Tencent also flagged two speedups: self-distillation and RL trimmed typical task output length by 50%, and 4-bit, megakernel, and DFly optimizations reached **150+ tok/s**. Those levers target three separate things: generated tokens, per-step cost, and serving overhead. To put the math in perspective, if decode takes half of end-to-end time, cutting output in half while holding token rate and every other step constant yields only a 1.33× task speedup. Public disclosures leave out GPU type, GPU count, context length, and batch size, so 150+ tok/s reads best as a vendor figure under a specific tuned setup rather than per-GPU speed or high-concurrency throughput; WorkIndex per-task costs likewise stay anchored to Tencent's own workload and pricing assumptions.

## Three long-context paths: DeepSeek, GLM, and Kimi

DeepSeek V4.1 Flash cleanly separates input and output compute budgets. CED runs a lighter active encoder path over long-history prefill; global decoder attention reuses cache from the end of the encoder, preserving a larger active budget for generation. CSA2 shares KV, index keys, and selected indices across layers, while FP4 shrinks the main cache further. The report's **890 B/token** measures HBM-resident global KV, about **0.87 GiB/sequence** at 1,048,576 tokens (local state, weights, and runtime overhead sit outside it). Its "roughly 1/4 HBM global KV" and "roughly 1/8 persistent KV" figures compare against DeepSeek's own V4 Flash, where 1/8 folds in bounded SWA replay—trading modest activation recompute to avoid storing local KV long term. Because 0.87 GiB measures HBM-resident global KV while Preview's 87.75 GiB is a full-layer BF16 logical estimate, dividing the two mixes incompatible buckets and yields a bogus memory ratio. The same-architecture 1017 post-training update provides a [like-for-like table](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017): under the Claude Code harness, Terminal-Bench 4.0 jumps from 31.2 to 42.3. Always pin the harness before comparing scores.

GLM-5.3-Flash confines growing KV to a handful of layers. Its [official config](https://huggingface.co/zai-org/GLM-5.3-Flash/blob/main/config.json) specifies 34 KDA layers plus 11 DSA layers, hidden size 4096, a 512-dim DSA KV latent, Top-2048 index selection, and index pooling. KDA maintains a recurrent state updated sequentially, keeping that portion of per-sequence decode memory essentially flat as history lengthens. Under short sequences and high concurrency, state reads/writes, parallel replication, and chunk/prefill kernels can still dominate. Any honest accounting needs two buckets: fixed state per sequence and growing state per token. The [Zhipu API docs](https://docs.z.ai/guides/vlm/glm-5.3-flash) also expose reasoning-effort tiers, so lock the tier before benchmarking.

Kimi K3.1 Pro pushes the same hybrid blueprint to flagship scale. Compared with K3, it keeps 69 KDA layers and swaps 24 Gated MLA layers for Gated DSA; Top-2048 caps reads of selected values, while index scoring still runs. Its MoE selects 16 of 896 routed experts plus 2 shared, with expert latent 3584 and FFN intermediate width 3072. At large batch sizes, distinct experts touched climb fast, so a full replica reads far more weights than the 104B active per token. Public weights come from quantization-aware training; even idealized MXFP4 raw values put 2.8T × 0.5 B ≈ **1.4 TB**, with real file sizes and runtime memory landing higher. [Moonshot's technical blog](https://www.kimi.com/en/blog/kimi-k3-1-pro) notes that K3.1 Pro underwent large-scale joint RL starting from K3. I would treat it as a flagship quality anchor, sitting well above Flash's price tier.

## Comparing bills on one API platform

To keep pricing on one footing, the table below uses [Tencent Cloud TokenHub China](https://cloud.tencent.com/document/product/1823/130055/) list prices for Guangzhou in RMB (excluding vendor USD pricing, international sites, subscriptions, and temporary promos). DeepSeek uses off-peak and peak rates on the direct vendor route; Kimi uses the standard tier. The final column fixes a single bill: **20k uncached input + 80k cached input + 10k output tokens**, excluding cache writes, tools, and retries. Where an endpoint folds reasoning tokens into output billing, pull usage straight from the corresponding billing field.

| Model | Uncached input ¥/M | Cached input ¥/M | Output ¥/M | Example ¥ per run |
| --- | ---: | ---: | ---: | ---: |
| Hy4 Preview | 6 | 0.3 | 18 | 0.3240 |
| Hy4 release | 6 | 0.3 | 18 | 0.3240 |
| Hy4 Flash | 0.5 | 0.02 | 2 | 0.0316 |
| DeepSeek V4.1 Flash 1017 (off-peak / peak) | 1 / 2 | 0.02 / 0.04 | 4 / 8 | 0.0616 / 0.1232 |
| GLM-5.3-Flash | 0.8 | 0.23 | 2.8 | 0.0624 |
| Kimi K3.1 Pro | 13 | 1.3 | 68 | 1.0440 |

At fixed usage, Hy4 Flash runs about **1/10.3** the price of Hy4; Tencent's advertised 1/20 comes from internal workloads, factoring in shorter outputs and its own eval assumptions. TokenHub also posts half-price promos (Beijing time: Flash through November 30 at 12:00, Hy4 release through December 31 at 23:59:59), so long-term budgets should stick to list rates. Here is a practical routing cutoff: if each attempt carries a fixed token bill, failed Flash calls escalate at most once to Hy4, and escalated bill and quality stay unchanged, Flash-first beats always calling Hy4 on expected token spend whenever `Flash first-attempt acceptance rate > 0.0316/0.324 ≈ 9.8%`. In production, factor in double-run latency and tool side effects separately—for tasks mutating complex state, retrying on a fallback model carries side-effect risk.

Capability scores belong inside a single evaluator version. On the [Artificial Analysis v5.0.1](https://artificialanalysis.ai/models/releases) snapshot, [Kimi K3.1 Pro scores 46 and Hy4 release 35](https://artificialanalysis.ai/models/comparisons/tencent-hy4-vs-kimi-k3-1-pro); [DeepSeek 1017 Max scores 33, High 29, and GLM-5.3-Flash 28](https://artificialanalysis.ai/models/comparisons/deepseek-v4-1-flash-1017-vs-glm-5-3-flash). No v5.0.1 scores have surfaced for Hy4 Flash or Preview; older indices and Tencent's internal WorkIndex use different rulers and belong on separate shelves. Note too that these endpoints run different reasoning intensities, comparing default absolute strength rather than aligned cost or latency.

We do have an early application-level data point. In [Plotly's data-analysis test](https://plotly.com/blog/hy4-flash-plotly-data-analytics-bench/), Flash got 39/43 right against 42/43 for Hy4; total suite cost was $0.13 versus $2.11, and median per-question latency was 29 seconds versus 117 seconds. On that suite, Flash ran roughly 4× faster and cost about 1/16 as much, giving up 3 correct answers while riding an ~88% input cache hit rate. It captures end-to-end behavior under high cache reuse; isolating equal-quality speedup or per-GPU compute still requires a controlled benchmark.

## What performance modeling should measure

1. Split resident capacity from read/write traffic into two ledgers. Break capacity into weights, Engram, global KV, local KV, recurrent state, workspace, and replication factor. Compute decode MBU as measured HBM read/write bytes ÷ active decode time ÷ nominal bandwidth, and report wall-clock time including queueing and idle gaps alongside it. Flash's advertised 1/6 lives in the KV capacity bucket; decode bandwidth utilization takes direct MBU measurement.
2. Break compute and communication apart by phase. For prefill, record actual input tokens, TTFT, and context cache hit rate. For decode at matched batch size, input length, and output cap, log TPOT, per-GPU throughput, expert HBM bytes, and EP all-to-all. At long context, isolate indexer scoring, sparse gather, and KV/state migration. Account for hybrid attention by layer type rather than a single full-attention CP bandwidth formula, and measure LatentMoE's live dispatch payload directly instead of estimating from hidden width.
3. Bill tasks against one acceptance bar. Hold toolset, reasoning tier, output cap, and cache warm-up constant across 8K, 64K, 256K, and near-1M buckets. Track first-attempt pass rate, retry/escalation rate, P50/P95 completion time, and total cost per accepted task. If I were setting up a self-hosted benchmark today, I would pick Preview, DeepSeek 1017, GLM, or Kimi because their configs are auditable. For API evaluation, pit Hy4 Flash against GLM and DeepSeek first, then cross-check tough long-horizon tasks against Hy4 and Kimi.

The next release worth waiting for is another set of specs, not another leaderboard: **Hy4 Flash's layer schedule, Engram tier placement, and the test setup behind 150+ tok/s**. Only those three let us see how much cost truly shifted out of compute and HBM into lookup tables, interconnects, and serving scheduling—and which tricks are worth porting into our own inference stack.
