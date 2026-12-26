---
title: "DeepSeek's production inference figures explained: How the 950DT delivers 277 ms, 137.9 tok/s and ¥117.9 per card-hour"
date: 2026-12-02T09:45:00+08:00
last_modified_at: "2026-12-02"
summary: "DeepSeek's December 1 production traffic disclosures and DeepInfer code changes show how a 98K prefix is reused and how wide EP and DSpark generate output. We reconstruct card-hour revenue, mixed-precision MFU and MBU scenarios and possible SM100 rack configurations."
section: explainer
label: "Inference systems research"
tags: ["DeepSeek","DeepInfer","Ascend","KV cache","DSpark","Inference economics"]
demo: false
sources:
  - title: "DeepSeek's official WeChat account: Original December 1 announcement"
    url: "https://mp.weixin.qq.com/s/8Y1J1SYx3F6qTCtIlD3pWg"
  - title: "IT Home coverage with the publicly released data chart"
    url: "https://www.ithome.com/1/035/314.htm"
  - title: "DeepInfer mainline commit 7008148"
    url: "https://github.com/deepseek-ai/DeepInfer/commit/700814822b63fd04b73146b7deb346380cd90351"
  - title: "DeepInfer deployment Q&A, December 1 version"
    url: "https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/doc/inference_deployment_qa.md"
  - title: "DeepSeek V4.1 Flash technical report"
    url: "https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash/blob/main/DeepSeek_V41_Tech_Report.pdf"
permalink: /en/2026/12/02/deepinfer-950dt-production-economics/v1/
translated_on: "2026-12-03"
source_sha256: 400534dca4c8aa23edd287c367d5f340e9b27c320ff1c9e1869682022fc02fbb
layout: post
lang: en
version_of: /en/2026/12/02/deepinfer-950dt-production-economics/
alternate: /2026/12/02/deepinfer-950dt-production-economics/v1/
---

**What the numbers show.** DeepSeek published operating figures for live, long-context traffic with a high cache hit rate, alongside DeepInfer updates that can be inspected in code. In this sample the 950DT achieved **277 ms P50 time to first token, 137.9 tok/s on a single stream and 7.409K tok/s in aggregate per Decode card**. The comparison platform delivered 205 ms, 238.9 tok/s and 17.84K tok/s, respectively. The gap in single-stream speed was smaller than the gap in cluster output. Including Prefill cards at the disclosed P/D ratios gives about **3.31K output tok/s per compute card** on 950DT and **8.92K** on the comparison platform. These figures quantify the 950DT's production capability. Meeting an interactive latency target and delivering the same volume with an equally large fleet are separate objectives.

## 1. Where did the chart come from, and what is new?

- **Publication history.** On December 1, 2026, DeepSeek's official WeChat account published [“DeepSeek open-sources production-grade Ascend inference code, accelerating domestic compute”](https://mp.weixin.qq.com/s/8Y1J1SYx3F6qTCtIlD3pWg). The original page could not be read directly during verification. The data were checked item by item against the [same-day report](https://www.ithome.com/1/035/314.htm) and the [public chart](https://img.ithome.com/newsuploadfiles/2026/12/baf94c87-238a-47e6-8368-968018ca2610.png) reproduced there. The observation window was **16:00–18:00 Beijing time on December 1**. This article uses original diagrams.
- **The code record.** DeepInfer was open-sourced on October 20. Its initial README already listed support for Ascend 950 and showed performance curves only for SM100. The new README entry is dated **November 28**. Mainline commit [7008148](https://github.com/deepseek-ai/DeepInfer/commit/700814822b63fd04b73146b7deb346380cd90351), which added the material, is timestamped **19:03 Beijing time on December 1**. This release updates the engine and its dependencies. The engine's default checkpoint remains [V4.1 Flash-1017](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017). The two-hour production disclosure gives no model hash, build flags or internal binary version for each result.
- **Identifying the anonymous comparison.** The chart labels the other platform only as “a competitor.” The [official deployment Q&A](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/doc/inference_deployment_qa.md) at the same commit assigns the exact pair of **$17.6/$47.5** to **950DT-PC16 UBL128 / SM100**, the strongest evidence of the comparison platform's identity. The chart leaves the specific SKU, system topology, EP configuration in each live pool and traffic sampling strategy unspecified. It cannot establish a particular GB200/GB300 model or NVL system.
- **Previously disclosed figures.** The [earlier official Q&A](https://github.com/deepseek-ai/DeepInfer/blob/a679bb86ce36e883a98a97733492b686e5b9a08e/doc/inference_deployment_qa.md) already gave **155 trillion tokens/day** for one cluster and **$38/card-hour** overall. The daily figure is unchanged. Revenue is now broken out by platform. Dividing 47.5 by 38 cannot establish a speedup on the same card and workload. The daily token count has no breakdown by input, cache hits, output or card count. It includes more than newly generated tokens.

## 2. The live metrics side by side

| Metric | 950DT-PC16 UBL128 | Comparison (Q&A indicates SM100) | 950DT relative to comparison |
| --- | ---: | ---: | ---: |
| Full-load Prefill, uncached input only per P card | 26.03K tok/s | 77.74K tok/s | 33.5% |
| Full-load Prefill, all input per P card | 929.6K tok/s | 2.776M tok/s | 33.5% |
| TTFT P50 | 277 ms | 205 ms | 35.1% longer |
| TTFT P90 | 459 ms | 380 ms | 20.8% longer |
| Decode, aggregate output per D card | 7.409K tok/s | 17.84K tok/s | 41.5% |
| Decode, single-stream output | 137.9 tok/s | 238.9 tok/s | 57.7% |
| Approximate mean single-stream token interval (reciprocal of speed) | 7.25 ms | 4.19 ms | 1.73× |
| P:D card ratio | 1.24:1 | 1:1 | — |
| Output averaged over P+D cards (recalculated) | 3.308K tok/s | 8.920K tok/s | 37.1% |
| Revenue per P+D card-hour at off-peak rates | ¥117.9 / $17.6 | ¥318.1 / $47.5 | 37.1% (in yuan) |

The chart shows a **97.20%** average input cache hit rate, **98.44K** average input length and KV retention of **more than 72 hours** after inactivity across both columns. It gives no separate distributions, tail-request buckets or sample counts for the percentiles. The reciprocal of single-stream speed gives an average interval. TBT percentiles require measurements. Speculative decoding can commit tokens in batches, so the user may see irregular intervals.

### What the 929.6K input rate counts

With total input rate Q and miss rate 1−h, the uncached count is C = Q × (1−h). For 950DT, **26.03K / 929.6K = 2.800%**. On the comparison system, **77.74K / 2.776M = 2.800%**. The **35.7×** increase from counting all input mainly reflects a different numerator for the same traffic. It implies neither 35.7 times more operator computation nor a platform speedup. The 26.03K figure counts uncached tokens within mixed live traffic, where attention still reads cached prefix history. A wholly cold benchmark would measure a different workload.

If the 97.2% hit rate is weighted by input tokens, as the ratios imply, the mean comes to about **2,756 uncached input positions per request**. Individual requests can differ. Dividing 2,756 by per-card throughput cannot reconstruct P50 latency. TTFT includes queueing, prefix matching, KV retrieval, suffix computation, inter-pool handoff and sampling. The live TTFT cannot be extrapolated to a **fully cold 98K input**.

## 3. What happens after a prefix hit?

![DeepInfer Prefill flow. After tokenization and prefix lookup, block KV moves from 3FS into HBM. SWA is read from RAM or rebuilt by replaying 128 tokens before handoff to Decode.]({{ '/assets/en/deepinfer-online-prefill-kv-flow.svg' | relative_url }})

**First, distinguish two kinds of cache.** A request looks up hash-chain metadata. Hit blocks of compressed main KV and index K are read asynchronously from 3FS/SSD into host shared memory, then moved to the device. Short-window SWA state stays separately in host RAM and can be fetched across machines. Active blocks and state reside in HBM. The public design lets active Decode proceed without reading SSD token by token. Newly generated blocks that may be reused can be written back asynchronously. The Q&A's CUDA GDR transfer example describes the GPU implementation. The NPU path was not measured there. [Cache and storage architecture](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/doc/inference_deployment_qa.md#kv-cache-storage)

**Second, missing SWA requires only bounded replay.** Raw block hits land on 128-token boundaries and must leave room for the trailing window and speculative rollback. The Q&A gives an upper bound of L−134. For L = 1,024 and a block hit at position 768, an SWA hit lets the engine compute the remaining 256 positions starting at 768. With SWA missing, execution starts at 640, replays 128 positions to rebuild the sliding window, and continues with the 256-position suffix. It preserves the existing block KV. Bounded window replay is an approximation. Bitwise identity with full-prefix, layer-by-layer recomputation has not been established.

**Third, the model makes reuse worthwhile.** CED projects the decoder's global KV from the encoder's final hidden states. On the decoder side, only local SWA in the trailing window needs to be filled. The technical report gives a 552B backbone, 8B/16B active parameters in Prefill/Decode and **890 B/token** of global KV, excluding local windows, page tables and system overhead. For a 98.44K request, global KV alone is roughly **87.6 MB/request**. This estimates neither measured network traffic nor total cache capacity. The Q&A reference configuration budgets about 400 Gbps of interconnect per 8 GPUs. Its dedicated storage server recommendation is 20×30.73 TB SSDs with at least 40 GB/s reads and 5 GB/s writes, yielding about 14.4 TB of logical disk capacity per GPU. These design references do not identify the 950DT bill of materials or measured traffic behind the chart. [Model technical report](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash/blob/main/DeepSeek_V41_Tech_Report.pdf) · [Deployment Q&A](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/doc/inference_deployment_qa.md#cluster--storage)

**Fourth, schedule by cost.** The official description buckets contexts by length. Given computed prefix length c and new chunk size q, the Prefill scheduler fits step time cost(q,c) and solves for the largest chunk that will fit the remaining time budget. Disaggregated shared KV storage lets any engine reuse a prefix, avoiding repeated dispatch to the same machine solely for cache locality. Decode balances both active request counts and aggregate KV length. A reproduction should measure prefix availability and whether the transfer finishes in time for the first token separately.

## 4. What determines the Decode figures of 7,409 and 137.9?

![DeepInfer Decode flow. DSpark drafts and confidence estimates allocate verification work. The target reads KV, dispatches tokens to experts, combines the results, and commits the accepted prefix after verification.]({{ '/assets/en/deepinfer-online-decode-verification-flow.svg' | relative_url }})

**Attention uses DP and MoE uses wide EP.** Each DP rank reads KV for its own sequences. The MoE router selects an expert for each token. Cross-rank dispatch is followed by grouped GEMM and combination back on the originating rank. Wide EP spreads expert weights across cards and lets more sequences share experts, amortizing weight reads. The trade-offs are many-to-many transfers and barriers waiting on slow ranks. EPLB replicates hot experts across ranks so that rerouting can shorten that wait. The official GPU reference uses EP2–8 for P and EP64–128 for D. The two-hour production disclosure does not specify that every pool ran in those ranges. The new offline EP64 Decode curve uses 384 experts plus 64 redundant slots, an average of 7 slots per rank excluding the shared expert.

**DSpark reduces wasted verification within a step.** The draft proposes candidates, and a Confidence Head estimates their prospects of acceptance. Verifying a later candidate has value only if earlier candidates also pass. A single position's confidence is therefore insufficient for selection. The target verifies a batch. If A and B pass and C fails, it commits the accepted prefix and a corrective token drawn according to the target distribution. Candidate states C and D cannot be reused as prefix state. In the official Open-PerfectBlend example at 60 seq/rank, a fixed verification budget of 5 candidates changes to an average of 3.58. Average accepted length moves from 3.30 to 3.21. An EP64/DP64 profile projects **+5.4%** throughput, while at 16 seq/rank the projection is **−1.5%**. These specific experiments and projections provide no live 950DT DSpark ablation.

**Stream speed, aggregate throughput and concurrency measure different things.** In steady state with consistent definitions, per-card output is approximately active sequences × actual tokens committed per step × step frequency. Dividing throughput per D card by single-stream speed yields **53.7 / 74.7** equivalent parallel streams. This diagnostic cannot establish measured batch size when averaging, per-card normalization or request distributions differ. It also cannot isolate the effects of HBM, communication or speculative acceptance. An end-to-end comparison should include TBT/TPOT P50/P99, disconnections and retries, concurrency distributions, context-length buckets and distributions of candidate acceptance and commits.

## 5. What changed in code, and what is included in the open-source release?

| Area | Visible in the December 1 code | What to verify first |
| --- | --- | --- |
| Sparse attention | Native DeepSelect connects to indexer Top-K. Main KV writes fuse normalization, rotation and casting. Some projections use FP8 einsum output subject to quantization granularity and clamp conditions. [Indexer](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/model_executor/models/v4_modules/index_attn.py) · [Attention](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/model_executor/models/v4_modules/attn.py) | Top-K index behavior, actual HBM bytes, kernel count after fusion and long-sequence P99 |
| MoE, residual paths and expert migration | The README lists Mega Gate and Mega-MHC, and updates submodules including DeepGEMM-Ascend and DeepEP-Ascend. NPU EPLB weight migration uses a dedicated SHMEM UDMA stream and can overlap with local copies and planning for the next layer. [Migration backend](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/model_executor/eplb/shuffle_ops.py) | Account separately for per-step token A2A and infrequent expert weight shuffles. Inspect the slowest rank, bandwidth utilization and migration spikes. |
| Memory, scheduling and reproducibility | Shared memory supports huge pages. The runtime attempts to overlap CPU postprocessing with the next forward pass. Sampling on the final Prefill chunk can hand off directly to Decode. Ascend gains batch-invariant and fixed-seed deterministic paths. The README configuration for the latter disables variable-length MTP verification. [Shared memory](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/shared_memory.py) · [README](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/README.md) | Check KV correctness on the last chunk and on abort. Measure reproducibility mode and maximum-throughput mode separately. |

**Reproducing the live service requires components beyond the open engine.** The README lists the full KV system, the VE/P/D-disaggregated serving layer and DP replica load balancing between P and D as components omitted from the engine release. The public code requires Ascend/aarch64 and CANN 9.3 with dependencies pinned to matching revisions. Production data provide neither per-optimization gains nor per-request profiler output. A separate reproduction starting point is the [vLLM Ascend V4.1 Flash recipe](https://docs.vllm.ai/projects/ascend/en/latest/tutorials/models/DeepSeek-V4.1-Flash.html), with a DP8/TP1/EP8 1P1D example, DSpark, MegaMoE and Mooncake. It uses a different stack and deployment scale, preventing a like-for-like reproduction of the chart.

### How do the offline curves compare with production?

The [sweep procedure at the pinned commit](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/examples/README.md#sweeps-and-pareto-curves) uses a context of 131,072. P uses EP4 on SM100 and EP8 on Ascend. D uses EP64 on both. From the official plot, the D point at 64 requests/rank is approximately **8.4K/131 tok/s** on 950 and **18.0K/281 tok/s** on SM100, giving aggregate per-card and per-user speeds respectively. The P and D curves measure different quantities. The P horizontal axis is single-step latency rather than API TTFT. D output rate uses **measured step frequency multiplied by an assumed 3.25 tokens/step** (3 drafts, assumed 75% acceptance). Acceptance distributions were not measured. Sample construction, D batch size, KV tiers, production failures and preemption differ. Dividing a production point by an offline peak cannot establish MFU. Two operating points from a two-hour window also cannot establish a complete Pareto ranking.

## 6. Revenue, P/D allocation and utilization

### 6.1 Reconstructing ¥117.9 per card-hour before costs

Let C be uncached tok/s per P card, Q total tok/s including hits, D output tok/s per D card and r the ratio of P to D cards. Using the chart's unit prices and 80% P load gives:

```text
P card revenue = 0.8 × [C × 1.00 + (Q − C) × 0.02] × 3600 / 1e6
D card revenue = D × 4.00 × 3600 / 1e6
Average revenue per P+D pool card-hour = (r × P card revenue + D card revenue) / (r+1)
```

| At the chart's prices and assumed load | 950DT | Comparison |
| --- | ---: | ---: |
| One P card, yuan/hour | 127.01 | 379.31 |
| One D card, yuan/hour | 106.69 | 256.90 |
| P/D-weighted yuan/card-hour | 117.94 | 318.10 |
| Input share of total calculated revenue | 59.6% | 59.6% |

A hit input token sells for only 1/50 of the miss price, but hit volume is about 34.7 times higher and contributes roughly **41% of input revenue**. The 80% figure is a P-side load assumption for billing. It does not measure compute or HBM utilization. The chart applies no second Decode utilization factor. “Off-peak” refers to API prices, not electricity tariffs. The calculation omits billing discounts, losses from failures or idleness, depreciation, power, network and storage costs, and vision encoder card counts. If calculated revenue proxies for output under the same workload, 950DT **all-in cost per compute card-hour** would have to stay within roughly **37%** of the comparison system to achieve a similar cost per unit of output. This proportional condition provides no observed acquisition cost or margin.

### 6.2 The traffic balance behind the card ratio

In a simplified model with fixed efficiencies and steady input and output, let α be output tokens per input token. Balance requires r × 0.8Q × α = D. The two platforms imply **0.8034%** and **0.8033%**, almost identical. At an average 98.44K input, that gives about **791 output tokens/request**. These values follow from approximate balance within the table. Actual mean output and whether each platform received an identical per-request trace remain undisclosed.

For example, hold the requests, output and mean cost per uncached position fixed. If hit rate falls from 97.2% to 95%, Prefill must recompute **1.79×** as much. A P pool planned for 80% load would face **143%** of its simplified capacity. Retaining 20% headroom would move the 950DT P:D ratio from 1.24:1 to about **2.21:1**. A ratio suited to high-reuse agent traffic cannot simply be transferred to lower-reuse RAG or new sessions. This calculation assumes constant cost per miss and ignores changes in cache I/O and queueing. It is an extrapolation.

### 6.3 MFU starts with model FLOPs and a choice of denominator

For a reference input close to 98K, the public configuration implies about **19.45 GFLOP per uncached Prefill position and 38.05 GFLOP per Decode target verification row**. At the disclosed throughputs, a mixed-precision estimate gives P/D utilization of about **48–64% / 42–55%** for 950DT and **25–33% / 18–23%** for a candidate GB200 system. The D baseline assumes 1.5 executed target rows per committed output. These are **scenario estimates**, without a production profiler trace.

#### Calculating a row across MoE, attention and the indexer

The model uses the [public 1017 configuration](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/blob/main/config.json), DeepInfer's [FLOPs estimator](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/csrc/engine/flops_estimator.hpp) and its [Hugging Face configuration mapping](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/hugging_face/config.py). Take a **synthetic** request of length 98,440. P has 2,756 uncached positions and its consumer runs only on the last 140 positions. Extra replay from an SWA miss is excluded. D is at approximately position 98K.

- **MoE.** Each row costs 2 × 3 × 5120 × 2304 × (6+1) = **0.49545 GFLOP** per layer. The 3 denotes SwiGLU's gate/up/down matrices, and 6+1 counts routed and shared experts. Each new P row is charged an average of 20 + 20×140/2756 ≈ 21.02 layers. D runs 40 layers.
- **Main attention.** Together QK and AV cost 4 × 64 × 512 = **131,072 FLOP** per query-key pair. In the P producer, 18 layers use up to 512 compressed entries and 20 layers use up to 128 sliding-window entries. D has 35 layers of compressed attention and 40 of sliding-window attention. **Layers sharing KV storage still perform their own query computation.**
- **Indexer.** Each pair costs 2 × 32 × 128 = **8,192 FLOP**. Layers 2/8/14 scan half the length. Layer 20 scans the full length to find candidates. Layers 24/28/32/36 scan at most 2048×8 = 16,384 candidate positions. For P, only trailing queries are counted from layer 20 onward, but projections that write compressed KV still cover the new suffix.

| Target model, GFLOP/position | Uncached Prefill position | Decode verification row |
| --- | ---: | ---: |
| MoE, including shared expert | 10.41 | 19.82 |
| Attention projections, including compression and indexer projections | 5.39 | 10.25 |
| Main QK/AV + SWA | 1.62 | 3.22 |
| Indexer QK | 1.26 | 2.55 |
| Engram projections, router, mHC, LM head | 0.77 | 2.21 |
| **Total** | **19.45** | **38.05** |

Sensitivity: with the new suffix fixed at 2,756, increasing context from 64Ki to 192Ki takes P from approximately **19.04 to 20.70 GFLOP/new row** and D from **37.38 to 40.06 GFLOP/target row**. At a fixed 98K, just 512 new positions increases P to about **23.48**, because fewer new tokens share the trailing-window cost. Average live length and aggregate hit rate alone cannot identify mean FLOPs. Their joint distribution is needed. The model excludes vision, small operators, speculative drafts and extra cache replay.

#### From positions to effective per-card compute

P = uncached tok/s per P card × 19.45G. D = output tok/s per D card × 38.05G × γ, where γ is target verification rows per final output. γ=1 represents useful output. Turning off DSpark need not preserve throughput. The official offline plot assumes 3 drafts, 4 target verification rows and 3.25 tokens/step, giving γ≈1.23. With 5 fixed drafts and the same 3.25 tokens committed on average, γ≈1.85. Neither quantity is public for live variable-length verification. Below we use **γ=1.5** and also sweep 1.25–1.75.

| P and D, each per card | 950DT | GB200 scenario | HGX B200 scenario |
| --- | ---: | ---: | ---: |
| P at full load, target FLOP/s | 0.506 PFLOP/s | 1.512 PFLOP/s | 1.512 PFLOP/s |
| D useful-output proxy, γ=1 | 0.282 PFLOP/s | 0.679 PFLOP/s | 0.679 PFLOP/s |
| D target execution, γ=1.5 | 0.423 PFLOP/s | 1.018 PFLOP/s | 1.018 PFLOP/s |
| P / BF16 denominator, log-equivalent definition | 117% | 60% | 67% |
| D / BF16 denominator, γ=1.5, log-equivalent definition | 98% | 41% | 45% |
| **P share of time at mixed-precision peaks** | **48–64%** | **25–33%** | **28–37%** |
| **D share of time at mixed-precision peaks, γ=1.5** | **42–55%** | **18–23%** | **20–25%** |

**Why 117% is possible under this definition.** [DeepInfer's device definitions](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deep_cluster/hardware/device.py#L148-L160) give Ascend a BF16 denominator of 432 TFLOP/s and NVIDIA major 10 a denominator of 2,500/2,250 TFLOP/s for Arm/x86 hosts. The [logger](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/engine/stats_logger.py) adds FLOPs at all precisions equally, including rejected target rows and excluding the draft. Hence 0.506/0.432 ≈117%. The table reconstructs this convention without access to production logs.

The mixed-precision calculation uses **Σ(component FLOP/s ÷ its assumed peak)**. Main QK/AV is charged at BF16, alongside the smaller router/mHC and LM head terms as a conservative choice. Projections and indexer work are approximated at FP8. **All MoE work** is swept between FP8 speed and 2×FP8. The [MegaMoE code](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/model_executor/models/v4_modules/mlp.py) includes an FP8-activation/FP4-weight path. W4A8 cannot simply be charged as native W4A4, and storing KV in FP4 does not establish FP4 attention compute. The engineering baseline for 950DT uses 0.432/0.865 PFLOP/s (FP8 modeled at around 2× the 432 tier). Substituting FP8/FP4 peaks of 1/2 PFLOP/s from [Huawei's public family-level specifications](https://www.huawei.com/en/news/2025/9/hc-xu-keynote-speech) and retaining the 432 BF16 anchor gives P around **43–57%** and D around **38–49%**. Vendor dense specifications give 2.50/5.00 for GB200 and 2.25/4.50 PFLOP/s for HGX B200. [GB200 specifications](https://www.nvidia.com/en-us/data-center/gb200-nvl72/) · [HGX specifications](https://www.nvidia.com/en-sg/data-center/hgx/)

Sweeping D's γ from 1.25 to 1.75 yields approximately **35–64%** for the 950DT mixed-precision scenario and **15–27%** for GB200. Serial-equivalent time at peak cannot establish measured matrix-unit busy time or the relative efficiency of an individual kernel. P uses full-load throughput from the chart. For planning effective P supply across the pool under the revenue scenario's 80% assumption, multiply by 0.8.

### 6.4 MBU across weights, KV and activations

![Decode HBM traffic. Each step reads expert weights, index KV and main KV, with activation and verification-row workspace traffic added. Step frequency converts traffic to bandwidth.]({{ '/assets/en/deepinfer-decode-mbu-data-flow.svg' | relative_url }})

Here MBU = estimated total HBM bytes read and written per second ÷ nominal HBM bandwidth (**4 TB/s** for 950DT and **8 TB/s** for GB200, in decimal units). The denominator excludes NVLink/URMA, PCIe and SSD link rates.

**Three terms per Decode step:**

1. **Weights.** MXFP4 uses about 0.5 B of data plus 1/32 B of scale per parameter. Each expert occupies 3×5120×2304×(0.5+1/32) ≈ **18.80 MB**. With the offline EP64 reference and 64 redundant slots, 40 layers × 7 slots/rank gives about **5.26 GB/card** in routed experts. Adding replicated attention/shared expert/LM head weights, the draft and other weights gives an assumption of **12 GB/step** of effective weight reads, swept over 10–16 GB/step. This describes traffic. Routing and tiling determine which resident weights are read and reread.
2. **KV.** The [cache layout](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/worker/cache_engine.py) uses **68 / 288 / 528 B** per index K / FP4 main KV / MXFP8 SWA entry. At L=98,440, logical layer accesses for one query are (3×L/2 + L + 4×16384)×68 ≈ **21.19 MB** for the indexer, 35×512×288 ≈ **5.16 MB** for main KV and 40×128×528 ≈ **2.70 MB** for SWA, totaling **29.06 MB/sequence**. Verification rows may share data, and layers or kernels may reread it. The baseline assigns effective HBM bytes per sequence per step of **1.5×** this logical amount, swept over 1–3×. These assumed factors are neither measured amplification nor theoretical bounds. **890 B/token** describes global KV storage density, (3/2+1)×(288+68). Storing 98K takes about 87.6 MB/sequence. Bytes read per step are a separate quantity.
3. **Activations and workspace.** Allow **3 MB** per executed row, swept over 1–6 MB, for projections, mHC intermediates, index scratch space and the HBM portion of expert transfers. Deeper fusion can eliminate repeated memory accesses. No counters for this term were released.

Assume **τ=3.25** commits per step. For 950DT / comparison this implies **42.43 / 73.51 steps/s** (single-stream speed ÷ τ) and **53.7 / 74.7 equivalent streams/rank** (per-card output ÷ single-stream speed). The D formula is step frequency × weights + (per-card output ÷ τ) × KV per stream × multiplier + per-card output × γ × activations per row. The midpoint for 950DT is **0.509 + 0.099 + 0.033 ≈ 0.642 TB/s**. For GB200 it is **0.882 + 0.239 + 0.080 ≈ 1.202 TB/s**. This requires the single-stream and aggregate rates to approximate the same steady state. The implied stream counts are not measured hardware concurrency.

**Prefill amortizes weights across new rows and KV across queries that reuse it.** With offline EP8/EP4 as references, producer routed experts occupy about **19.55/39.11 GB/card**, including 4/8 redundant slots per rank. Adding other weights and a portion of the consumer, the example divides **32/64 GB/step** by **8,192 new rows/rank/step**. Assuming index/main KV/SWA reuse across **32/8/32** queries, reference KV reads per new row are 3×(L−2756/2)/2×68/32 + 18×512×288/8 + 20×128×528/32 ≈ **0.683 MB**. Allow another 3 MB/row for activations. Multiplying these bytes per row by uncached tok/s gives **0.198/0.894 TB/s**. For scale, moving every hit block from external storage once would mean full-load total input rate ×97.2%×890B, equivalent to **0.80/2.40 GB/s/P card** of logical KV writes. This is separate from the table and does not measure 3FS or link traffic.

| HBM scenario | 950DT, 4 TB/s | GB200, 8 TB/s |
| --- | ---: | ---: |
| P midpoint bandwidth / MBU | 0.198 TB/s / **4.9%** | 0.894 TB/s / **11.2%** |
| P light/heavy traffic combinations | 0.086–0.395 TB/s / 2.1–9.9% | 0.408–1.787 TB/s / 5.1–22.3% |
| D midpoint bandwidth / MBU | 0.642 TB/s / **16.0%** | 1.202 TB/s / **15.0%** |
| D light/heavy traffic combinations | 0.408–1.219 TB/s / 10.2–30.5% | 0.749–2.338 TB/s / 9.4–29.2% |

P light/heavy assumptions: new-row batch 16,384/4,096, index/main KV/SWA reuse 64/16/64 versus 16/4/16, activations 1/6 MB/row, and fixed weights. D light/heavy assumptions: τ of 4/2.5, weights 10/16 GB/step, KV multiplier 1/3, γ 1.25/1.75, activations 1/6 MB/row. These replaceable parameters define stress tests rather than confidence intervals. Transaction amplification, the specific layout and draft KV have no separate calibration.

**A step averaging 16% MBU can still stall on memory in one phase.** The 950DT reference step takes 23.6 ms. Reading 12 GB of weights in a 5 ms burst would require **2.4 TB/s (60% of nominal bandwidth)** in that phase. Other time may go to A2A, synchronization, scheduling or other operators. An [independent vLLM GB200 profile](https://vllm.ai/blog/2026-10-23-deepseek-v41-flash-pd-wide-ep#decode-scaling-wide-ep-and-balancing-experts-with-eplb) found MegaMoE falling from 13.4 to 6.0 ms between DEP4 and DEP32 while the rest of the path remained around 10 ms. Measure **MoE kernel HBM bytes/time, A2A plus wait on the slowest rank per layer, and actual τ/γ** first. Whole-step average headroom does not translate directly into achievable throughput.

### 6.5 Which SM100 configuration to model? GB200 NVL72 for Decode

| Candidate | Fit to the evidence and limitations |
| --- | --- |
| **GB200 NVL72** | CUDA CC **10.0**. One 72-GPU NVLink domain fits the offline EP64 reference. Grace Arm host, 8 TB/s HBM per GPU, FP8 dense 5 PFLOP/s. **Preferred working assumption for Decode.** |
| **HGX/DGX B200** | CC **10.0**. Eight GPUs per node, FP8 dense 4.5 PFLOP/s. **Plausible for Prefill.** Eight 8-card nodes could provide 64 GPUs, but would require scale-out communication, inconsistent with the single scale-up domain specified in the offline chart. |
| **GB300 NVL72 / B300** | CC **10.3**, strictly SM103. NVL72 can accommodate EP64. The software cannot exclude this platform if the team used the broader “NVIDIA major 10” definition. Treat Blackwell Ultra as an alternative scenario when modeling production. |

- **What the official sources establish.** The Q&A labels $47.5/card-hour as SM100. The [NVIDIA CC table](https://developer.nvidia.com/cuda/gpus) places B200/GB200 at 10.0 and B300/GB300 at 10.3. The [DeepInfer helper](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deep_cluster/hardware/device.py#L148-L160) checks only GPU major==10 and selects a denominator by Arm/x86 host architecture. It contains no device identification record from production.
- **Topology gives the strongest distinction.** The [DeepInfer offline benchmarks](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/README.md#performance-benchmarks) use P=4 and D=64, each group within one scale-up domain. The [NVIDIA rack guide](https://docs.nvidia.com/dgx/dgxgb200-user-guide/dgxgb200-user-guide.pdf) describes GB200 NVL72 as a 72-GPU NVLink domain. **64 is the logical rank count in the EP communicator**, while the physical rack has its own card count. The sources leave the use of the other 8 cards unspecified.
- **An independent reproduction supports feasibility.** In October, [vLLM independently tested](https://vllm.ai/blog/2026-10-23-deepseek-v41-flash-pd-wide-ep#compared-to-deepinfer) the early DeepInfer Decode curve on GB200 with similar settings (131K, nextn=3). Throughput at batch sizes 8–256 was within about 6%. The same article ran a separate full-rack AgentX experiment on GB300. This supports feasibility and order of magnitude while leaving the identity of the December production machines open.
- **A possible 1:1 layout.** D could take 64 ranks within an NVL72 domain, for example ranks on 16 four-GPU trays. P would receive a separate quota of 64 logical cards, using eight 8-card B200 servers with two EP4 groups each, or another GB200 group. D expert A2A would stay within NVLink, with P→D KV traffic using the inter-pool network. This illustrative layout differs from packing 36P+36D into one rack and does not claim to be DeepSeek's bill of materials. The evidence needed to settle this is **production P and D PCI Device IDs, GPU SKUs, and each group's NVLink domain and rank list**.

**Three experiments to isolate the performance gap:**

1. **Fix the request workload.** Replay the same anonymized traces or generate controlled requests with matching shapes. Bucket by 16K/64K/128K/256K context, cold/partial/hot hits, output length and tool rounds. Fix the checkpoint, quantization, numerical tolerance and SLO, and record throttled and failed requests. Report long, fully cold inputs separately so the mean does not conceal them.
2. **Fix latency before comparing efficiency.** For example, agree on TTFT P90≤500ms, then plot output goodput per full-pool card at the same TBT P99. For P, report hash lookup, 3FS read, H2D, encoder/consumer and P→D separately. For D, report HBM bytes, the slowest rank's MoE A2A each step, accepted length, queueing and CPU gaps. Sweep the constraints introduced by EP64/EP128 and long context independently.
3. **Finally sweep P:D and cost.** Use hit rate, output/input ratio and peak storage concurrency as inputs. Sweep P:D, storage, read amplification and resilience headroom under the SLO. Report useful tokens/yuan, tokens/J and cost/request. When reuse is high and P alone limits performance, verify prefix I/O and scheduling first. When Decode is busy and stream speed is adequate but per-card output is low, inspect concurrency, expert load and committed tokens per step before optimizing peak single-stream tok/s.

**This update places production operating points on two platforms alongside the open engine.** The 950DT delivered 277 ms and 137.9 tok/s. In the same table the comparison system delivered 2.41× the throughput per Decode card and about 2.70× the output density when P cards are included. Separating the contributions of silicon, topology, caching, scheduling and workload selection requires another round of controlled tests.

Further reading: [DeepSeek and the Ascend upstream stack]({{ '/en/2026/11/27/deepseek-ascend-upstream-stack/' | relative_url }}) · [How MoE EPLB measures, dispatches and migrates experts]({{ '/en/2026/11/30/moe-eplb-measure-dispatch-migrate/' | relative_url }}) · [How DSpark draft KV becomes ready layer by layer]({{ '/en/2026/12/01/dspark-draft-kv-layerwise-ready/' | relative_url }})
