---
title: "Where Does Hunyuan Hy4 Flash Save? Architecture, Memory and Task Costs Across Six Models"
permalink: /en/2026/11/18/hunyuan-hy4-deepseek-glm-kimi/
date: 2026-11-18T10:46:00+08:00
summary: "Hy4 Preview, Hy4 and Hy4 Flash alongside DeepSeek V4.1 Flash, GLM-5.3-Flash and Kimi K3.1 Pro. Active compute, resident weights, context state and API bills reveal what published configurations and vendor claims establish and where performance remains unknown."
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
translated_on: '2026-12-26'
source_sha256: 41445ca4ebcb37a438f23efd79b7c47ff5e54a1049bbe986c31d52673a91e453
editorial_version: v2
last_modified_at: '2026-12-26'
---


**Hy4 Flash changes three things at once: expert computation, long-context state and how much text the model generates.** Tencent discloses 224B total parameters, 12B active and 64B in Engram, and says KV cache falls to 1/6 of Hy4's. That capacity ratio does not establish the same reduction in HBM traffic, time to first token or cost. DeepSeek budgets 8B active parameters for prefill and 16B for decode. GLM replaces most layers' attention caches with fixed-size linear attention state. Kimi also uses hybrid attention, spending its savings on a flagship with 2.8T total and 104B active parameters.

As of November 18, 2026, **Hy4 Preview** was the only one of the three Hunyuan versions with verified downloadable official weights and a layer-by-layer configuration. Both Hy4 and Flash were available by API. Tencent announced release or open-source plans, but we found no downloadable official weights or layer configurations for either, or a full technical report for Flash. We distinguish reproducible specifications from vendor statements throughout. Preview's details cannot fill the gaps for the other releases.

## Six models side by side

| Model | Parameter accounting | Attention, experts and special structures | Context and input | Weights and reproducibility |
| --- | --- | --- | --- | --- |
| **Hy4 Preview** | Backbone 770B / 49B active, plus MTP 10B / 0.7B | 78 layers (1 dense + 77 MoE), 8 of 256 routed experts plus 1 shared, Gated DSA + IndexCache, four-way iHC | 1M, text | Apache-2.0, [BF16](https://huggingface.co/tencent/Hy4-preview), [FP8](https://huggingface.co/tencent/Hy4-preview-FP8) and config |
| **Hy4 release** | Tencent Cloud lists 770B / 49B. Separate vision and MTP counts unavailable | MoE, scaled pretraining and post-training, added vision understanding and computer use. Layer details unverified | 1M, image and text | API. Weights and system card announced, download unverified |
| **Hy4 Flash** | 224B including 64B Engram, 12B active | Hybrid attention, LatentMoE and Engram. Layer schedule, expert routing and quantization details undisclosed | 1M, image and text | API. Weight release planned, download unverified |
| **DeepSeek V4.1 Flash 1017** | 552B backbone plus 196B Engram, prefill 8B / decode 16B active | 20-layer causal encoder + 20-layer decoder, 6 of 384 routed experts plus 1 shared, cross-layer CSA2 reuse, FP4 main KV, local SWA, bounded replay | 1M, image and text | [MIT weights and config](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017). 1017 is a post-training update |
| **GLM-5.3-Flash** | 320B / 18B active | 45 layers = 34 KDA + 11 DSA, first 3 dense, 8 of 288 routed experts, four-way mHC | 1M, Zhipu API accepts images and video among other inputs | MIT, [FP8](https://huggingface.co/zai-org/GLM-5.3-Flash), [BF16](https://huggingface.co/zai-org/GLM-5.3-Flash-BF16) |
| **Kimi K3.1 Pro** | 2.8T / 104B active | 93 layers = 69 KDA + 24 Gated DSA, LatentMoE, 16 of 896 routed experts plus 2 shared, 401M vision encoder | 1,048,576, natively multimodal | [MXFP4 weights / MXFP8 activations](https://huggingface.co/moonshotai/Kimi-K3.1-Pro), Kimi K3.1 Pro's own license |

Release dates refer to specific versions. Hunyuan Preview arrived August 28, Hy4 on November 4 and Flash on November 16. DeepSeek unveiled the V4.1 architecture on [September 10](https://api-docs.deepseek.com/news/news260910/) and pushed a [weights and post-training update](https://api-docs.deepseek.com/news/news261017/) on October 17. GLM here refers to 5.3-Flash from August 26 (distinct from flagship 5.3 and faster FlashX). Kimi K3.1 Pro launched October 24, with official weights following later. Prices below use the standard tier, excluding K3 and the HighSpeed API.

## Three Hunyuan versions: reproducible architecture and product trade-offs

The [public config](https://huggingface.co/tencent/Hy4-preview/blob/main/config.json) lists hidden size 6144, expert intermediate width 2048, Q/KV latent ranks 2048/512, and 64 attention heads. The Gated DSA indexer filters history with 32 query heads of dimension 128, and attention reads at most 2048 positions per query. IndexCache reuses selected indices across layers so later layers skip redundant scoring. This saves **index recomputation**. It does not limit each MLA layer's historical K/V storage to 2048 positions. Long-context performance depends on at least three quantities: positions retained, history scanned by the indexer and how selected positions are read from HBM. Four-way iHC adds residual state and cross-layer mixing that weight compression and speculative decoding do not eliminate.

For a reproducible capacity example, count only Preview's main MLA cache. With one 512-dimensional KV latent and a 64-dimensional RoPE key per layer per token, both BF16 without replication, logical capacity is `78 × (512 + 64) × 2 = 89,856 B/token`. At 1,048,576 tokens that gives about **87.75 GiB/sequence**, excluding indexer, page metadata, alignment and workspace. This is the logical all-layer budget for a single replica. Per-GPU capacity and actual backend HBM usage may differ. Sparse DSA selection and indexer reuse do not divide this capacity unless the deployment changes its cache representation or retention rules.

**The main Hy4 release changes training and task coverage.** The same public 770B / 49B specification does not establish identical checkpoint structures. Vision adds encoding, projection and extra tokens. Computer use depends more on multiround tools, screenshots and long-task state. Measure visual preprocessing, model prefill, tool execution and final acceptance separately. Preview's public weights and deployment throughput cannot establish release-model performance.

**Flash has three distinct data paths.** Hybrid attention changes KV or state capacity as context grows. LatentMoE runs experts in a narrower representation and could reduce expert GEMM work or token dispatch bytes. Actual transfer savings depend on projection before send versus after receive, shared-branch placement and whether narrow representations cross devices. The 64B Engram, about 28.6% of all parameters, turns part of knowledge capacity into conditional lookup. Count lookup bytes, hot-item hit rate, within-batch reuse and host↔device traffic separately. The table still consumes memory. An ideal 64B table at 8-bit/4-bit needs **64/32 GB**, excluding scales, indices and replicas. This example establishes neither Tencent's table precision nor its placement on a host.

Tencent also reports Hy4 self-distillation, a 50% reduction in typical task output length after RL, and **150+ tok/s** with 4-bit, megakernel and DFly optimizations. These changes address generated token count, cost per step and serving overhead. The 150+ figure cannot stand in for an independent benchmark, per-GPU speed or high-concurrency throughput. As an ideal example, if decode accounts for half of end-to-end time and output length halves while the token rate and all other times stay constant, a task speeds up only 1.33×. The public materials lack sufficient GPU type, count, context and batch details. WorkIndex cost per task also depends on Tencent's workload and pricing assumptions.

## Three long-context paths: DeepSeek, GLM, and Kimi

**DeepSeek V4.1 Flash budgets different compute for input and output.** CED uses a lighter active encoder path for long-history prefill. Global decoder attention reuses cache from the end of the encoder, leaving a larger active budget for generation. CSA2 shares KV, index keys and selected indices across layers. FP4 further compresses the main cache. The report's **890 B/token** covers global KV resident in HBM, about **0.87 GiB/sequence** at 1,048,576 tokens, excluding other local state, weights and runtime overhead. Its roughly 1/4 global HBM KV and 1/8 persistent KV figures compare against its own V4 Flash. The latter includes bounded SWA replay that trades activations/recomputation for avoiding long-lived local KV. Dividing 0.87 by Preview's logical example cannot produce a deployment-memory ratio. The same-architecture 1017 post-training update provides a [like-for-like table](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017): under the Claude Code harness, Terminal-Bench 4.0 jumps from 31.2 to 42.3. Scores from different harnesses should stay separate.

**GLM-5.3-Flash confines growing KV to a minority of layers.** Its [official config](https://huggingface.co/zai-org/GLM-5.3-Flash/blob/main/config.json) specifies 34 KDA + 11 DSA layers, hidden size 4096, a 512-dimensional DSA KV latent, Top‑2048 index selection and index pooling. KDA updates recurrent state as the sequence advances. Its per-sequence decode state does not grow linearly with history. Under short sequences and high concurrency, state reads/writes, parallel replication, and chunk/prefill kernels can still dominate. Any honest accounting needs two buckets: fixed state per sequence and growing state per token. The [Zhipu API documentation](https://docs.z.ai/guides/vlm/glm-5.3-flash) also defines reasoning levels, which must be held fixed for comparison.

**Kimi K3.1 Pro illustrates similar techniques at flagship scale.** It retains K3's 69 KDA layers but replaces 24 Gated MLA layers with Gated DSA. Top‑2048 bounds selected value reads while index scoring may still be required. Its MoE selects 16 of 896 routed experts plus 2 shared, with expert latent 3584 and FFN intermediate width 3072. The number of distinct experts accessed grows rapidly with batch size. A single token activating 104B parameters does not imply the whole replica reads only 104B weights. The released low-precision weights come from quantization-aware training. Even with MXFP4, 2.8T × 0.5 B ≈ **1.4 TB** describes only ideal raw 4-bit values for all parameters, separate from file sizes and runtime memory. [Moonshot's technical article](https://www.kimi.com/en/blog/kimi-k3-1-pro) says K3.1 Pro underwent large-scale joint RL starting from K3. Use it as a quality reference at the upper end, outside Flash's price tier.

## Comparing bills on one API platform

We use [Tencent Cloud TokenHub China list prices](https://cloud.tencent.com/document/product/1823/130055/) for Guangzhou in renminbi, keeping original-vendor dollar rates, international rates, subscriptions and temporary promotions separate. DeepSeek uses off-peak and peak rates on the direct vendor route; Kimi uses the standard tier. The final column fixes a single bill: **20k uncached input + 80k cached input + 10k output tokens**, excluding cache writes, tools, and retries. Some test services include reasoning tokens in output. Take usage from the corresponding billing fields.

| Model | Uncached input ¥/M | Cached input ¥/M | Output ¥/M | Example ¥ per run |
| --- | ---: | ---: | ---: | ---: |
| Hy4 Preview | 6 | 0.3 | 18 | 0.3240 |
| Hy4 release | 6 | 0.3 | 18 | 0.3240 |
| Hy4 Flash | 0.5 | 0.02 | 2 | 0.0316 |
| DeepSeek V4.1 Flash 1017 (off-peak / peak) | 1 / 2 | 0.02 / 0.04 | 4 / 8 | 0.0616 / 0.1232 |
| GLM-5.3-Flash | 0.8 | 0.23 | 2.8 | 0.0624 |
| Kimi K3.1 Pro | 13 | 1.3 | 68 | 1.0440 |

At fixed usage, Hy4 Flash costs about **1/10.3** as much as Hy4. Tencent's 1/20 result on internal tasks uses actual workloads, generation lengths and evaluation assumptions. TokenHub separately lists half-price promotions for Flash until November 30 at 12:00 and Hy4 until December 31 at 23:59:59, Beijing time. They are unsuitable for long-term budgets. Consider a routing rule with a fixed token bill per attempt and at most one escalation to Hy4 after Flash fails. Flash-first costs less on average than always using Hy4 when `Flash first-attempt acceptance rate > 0.0316/0.324 ≈ 9.8%`. This compares **token costs only**, assuming unchanged bill and quality on escalated tasks. It says nothing about acceptable latency, tool risk or quality across two attempts. On tasks with complex state changes, escalation after failure need not be side-effect free.

**Compare capabilities within one evaluator version.** On the [Artificial Analysis v5.0.1](https://artificialanalysis.ai/models/releases) snapshot, [Kimi K3.1 Pro scores 46 and Hy4 release 35](https://artificialanalysis.ai/models/comparisons/tencent-hy4-vs-kimi-k3-1-pro), while [DeepSeek 1017 Max scores 33, High 29 and GLM-5.3-Flash 28](https://artificialanalysis.ai/models/comparisons/deepseek-v4-1-flash-1017-vs-glm-5-3-flash). Comparable Hy4 Flash and Preview scores were unverified. Older indices or Tencent's internal WorkIndex cannot fill out a six-model ranking. The endpoints use different reasoning intensities, so these scores do not compare quality at equal cost or latency.

**Flash has an application-level comparison.** In [Plotly's data-analysis test](https://plotly.com/blog/hy4-flash-plotly-data-analytics-bench/), Flash answered 39/43 correctly versus 42/43 for Hy4. Whole-suite costs were $0.13 and $2.11, with median per-question times of 29 and 117 seconds. Flash was about 4× faster and cost about 1/16 as much, but answered 3 fewer questions correctly and had roughly 88% input cache hits. These are observations for particular tasks, endpoints and cache conditions, without establishing equal-quality speedup or per-GPU compute.

## What performance modeling should measure

1. Split resident capacity from read/write traffic into two ledgers. Break capacity into weights, Engram, global KV, local KV, recurrent state, workspace, and replication factor. Compute decode MBU as measured HBM read/write bytes ÷ active decode time ÷ nominal bandwidth, and report wall-clock time including queueing and idle gaps alongside it. Flash's advertised 1/6 lives in the KV capacity bucket; decode bandwidth utilization takes direct MBU measurement.
2. Break compute and communication apart by phase. For prefill, record actual input tokens, TTFT, and context cache hit rate. For decode at matched batch size, input length, and output cap, log TPOT, per-GPU throughput, expert HBM bytes, and EP all-to-all. At long context, isolate indexer scoring, sparse gather, and KV/state migration. Account for hybrid attention by layer type rather than a single full-attention CP bandwidth formula, and measure LatentMoE's live dispatch payload directly instead of estimating from hidden width.
3. Bill tasks against one acceptance bar. Hold toolset, reasoning tier, output cap, and cache warm-up constant across 8K, 64K, 256K, and near-1M buckets. Track first-attempt pass rate, retry/escalation rate, P50/P95 completion time, and total cost per accepted task. If I were setting up a self-hosted benchmark today, I would pick Preview, DeepSeek 1017, GLM, or Kimi because their configs are auditable. For API evaluation, pit Hy4 Flash against GLM and DeepSeek first, then cross-check tough long-horizon tasks against Hy4 and Kimi.

The next release worth waiting for is another set of specs, not another leaderboard: **Hy4 Flash's layer schedule, Engram tier placement, and the test setup behind 150+ tok/s**. Only those three let us see how much cost truly shifted out of compute and HBM into lookup tables, interconnects, and serving scheduling—and which tricks are worth porting into our own inference stack.
