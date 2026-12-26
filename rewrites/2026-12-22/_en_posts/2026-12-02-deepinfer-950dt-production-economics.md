---
title: "DeepSeek's live inference math: Where 950DT's 277 ms, 137.9 tok/s and ¥117.9/card-hour come from"
date: 2026-12-02T09:45:00+08:00
last_modified_at: "2026-12-22"
summary: "Using DeepSeek's December 1 live-traffic disclosure and DeepInfer code updates, we trace 98K prefix reuse, wide EP and DSpark decoding, and reconstruct card-hour revenue, mixed-precision MFU/MBU scenarios and SM100 rack layouts."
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
permalink: /en/2026/12/02/deepinfer-950dt-production-economics/
translated_on: "2026-12-22"
source_sha256: "7f3e7510d345131540279be8d591e205cd94046fdad8d3fa35bb98c4d26cd60f"
---

DeepSeek published live production figures from long-context traffic with high cache hit rates, alongside a batch of new DeepInfer code. Over a two-hour window, the 950DT delivered 277 ms P50 time to first token, 137.9 tok/s on a single stream and 7.409K tok/s aggregate per Decode card. The comparison platform posted 205 ms, 238.9 tok/s and 17.84K tok/s.

Single-stream latency is closer than cluster output. Folding Prefill cards back in at the table's P/D ratios yields roughly 3.31K output tok/s per compute card on 950DT versus 8.92K on the comparison platform. The 950DT already handles interactive production traffic; matching total output with the same fleet size is a separate problem.

## 1. Where the numbers come from and what changed

- Source chain and window: DeepSeek's official WeChat account first published [“DeepSeek open-sources production-grade Ascend inference code, accelerating domestic compute”](https://mp.weixin.qq.com/s/8Y1J1SYx3F6qTCtIlD3pWg) on December 1, 2026. The original page was inaccessible during verification, so every number here is checked against the [public chart](https://img.ithome.com/newsuploadfiles/2026/12/baf94c87-238a-47e6-8368-968018ca2610.png) reproduced in the [same-day report](https://www.ithome.com/1/035/314.htm). The window ran from 16:00 to 18:00 Beijing time on December 1. All diagrams in this piece are redrawn from scratch.
- Code anchor: When DeepInfer was open-sourced on October 20, its README already listed Ascend 950 support, though the published curves covered only SM100. The updated README entry is dated November 28, and mainline commit [7008148](https://github.com/deepseek-ai/DeepInfer/commit/700814822b63fd04b73146b7deb346380cd90351) landed at 19:03 Beijing time on December 1. The release updates the engine and its dependencies; the default checkpoint stays [V4.1 Flash-1017](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017). Model hashes, build flags and internal binary versions for the two-hour window were omitted from the chart.
- Identifying the comparison platform: The chart labels the other side “a competitor.” At the same commit, the [official deployment Q&A](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/doc/inference_deployment_qa.md) assigns the exact $17.6 / $47.5 pair to 950DT-PC16 UBL128 and SM100—the strongest anchor we have. Exact SKUs, rack topology, per-pool EP settings and sampling rules are absent from the disclosure; Section 6.5 works through the likely rack layouts.
- Previously disclosed figures: The [earlier official Q&A](https://github.com/deepseek-ai/DeepInfer/blob/a679bb86ce36e883a98a97733492b686e5b9a08e/doc/inference_deployment_qa.md) already quoted 155 trillion tokens/day for one cluster and $38/card-hour overall. The 155 trillion figure carries over unchanged, while overall card-hour revenue is now split by platform. Because the denominator changed, dividing 47.5 by 38 measures a change in reporting rather than a speedup. The daily token count covers aggregate traffic, with no split across input, hits, output or card count.

## 2. Live metrics side by side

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

Three figures span both columns on the chart: a 97.20% average input cache hit rate, 98.44K average input length and KV retention beyond 72 hours after inactivity. Per-platform distributions, tail buckets and percentile sample counts are absent. The 7.25 ms and 4.19 ms values are reciprocals of single-stream speed—mean intervals in magnitude; because speculative decoding commits tokens in bursts, perceived cadence fluctuates and true TBT percentiles need direct measurement.

### Only 2.8% of that 929.6K is recomputed

Let Q be total input rate and 1−h the miss rate, so uncached input is C = Q × (1−h). Plugging in the table gives 26.03K / 929.6K = 2.800% on 950DT and 77.74K / 2.776M = 2.800% on the comparison system. The 35.7× jump from counting all input simply swaps the numerator on the same traffic while leaving compute untouched. That 26.03K tracks uncached tokens inside live mixed traffic where attention still reads cached prefix history—a classic high-hit production workload.

Weighted by tokens (matching the table ratios), a 97.2% hit rate leaves about 2,756 uncached positions per request on average. TTFT wraps queueing, prefix lookup, KV fetching, suffix compute, cross-pool handoff and sampling, so dividing 2,756 by per-card throughput will not reproduce P50. Those fast live TTFTs reflect high-hit traffic; a fully cold 98K input requires its own benchmark.

## 3. What happens after a prefix hit

![DeepInfer Prefill flow. After tokenization and prefix lookup, block KV moves from 3FS into HBM. SWA is read from RAM or rebuilt by replaying 128 tokens before handoff to Decode.]({{ '/assets/en/deepinfer-online-prefill-kv-flow.svg' | relative_url }})

Cache lives in two tiers. Each request queries hash-chain metadata; hit blocks of compressed main KV and index K stream asynchronously from 3FS/SSD into host shared memory and then onto the device. Short-window SWA state stays in host RAM and can be pulled across hosts, while active blocks and state reside in HBM. Active Decode runs entirely out of HBM without reading SSD token by token, and newly produced reusable blocks flush back asynchronously. The Q&A's CUDA GDR transfer path describes the GPU implementation; Ascend NPU transfer paths need verification on the NPU stack. [Cache and storage architecture](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/doc/inference_deployment_qa.md#kv-cache-storage)

A missing SWA does not force a full recompute. Raw block hits align on 128-token boundaries with headroom left for the trailing window and speculative rollback; the Q&A caps hits at L−134. Take L = 1,024 hitting at 768: if SWA is present, the engine computes only the final 256 positions. If SWA is missing, it backs up to 640, replays 128 positions to rebuild the sliding window, and runs the 256-position suffix while keeping existing block KV intact. Bounded window replay trades exact layer-by-layer recomputation from zero for a fast, controlled approximation.

The model architecture makes reuse pay off. CED projects the decoder's global KV from the encoder's final hidden states, leaving the decoder to fill only local SWA in the trailing window. The technical report specifies a 552B backbone, 8B/16B active parameters in Prefill/Decode, and 890 B/token of global KV (excluding local windows, page tables and system overhead). At 98.44K tokens, global KV alone is roughly 87.6 MB per request. For reference hardware, the Q&A budgets ~400 Gbps of interconnect per 8 GPUs and recommends dedicated storage servers with 20×30.73 TB SSDs delivering at least 40 GB/s reads and 5 GB/s writes—about 14.4 TB of logical disk capacity per GPU. Those numbers serve as GPU planning references; the 950DT fleet's actual BOM and traffic sit outside them. [Model technical report](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash/blob/main/DeepSeek_V41_Tech_Report.pdf) · [Deployment Q&A](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/doc/inference_deployment_qa.md#cluster--storage)

Scheduling cuts chunks by cost instead of fixed length. Traffic is bucketed by context length; given computed prefix c and new chunk q, the Prefill scheduler fits step latency cost(q,c) and solves for the largest chunk that fits the remaining time budget. Disaggregated shared KV lets any engine reuse a prefix, so routing no longer has to pin requests to one box for locality. Decode balances active request counts alongside total KV length. If you are reproducing this design, track prefix availability and whether KV arrives before TTFT as two separate metrics.

## 4. What drives Decode's 7,409 and 137.9

![DeepInfer Decode flow. DSpark drafts and confidence estimates allocate verification work. The target reads KV, dispatches tokens to experts, combines the results, and commits the accepted prefix after verification.]({{ '/assets/en/deepinfer-online-decode-verification-flow.svg' | relative_url }})

Attention runs DP; MoE runs wide EP. Each DP rank reads KV for its own sequences, while the MoE router dispatches tokens across ranks for grouped GEMM and combines outputs back home. Wide EP spreads expert weights across more cards and lets more sequences share the same experts, sharply amortizing weight reads. You pay for that with many-to-many traffic and slow-rank barriers; EPLB replicates hot experts across ranks to trim post-reroute stalls. The Q&A's GPU reference uses EP2–8 for P and EP64–128 for D. The new offline EP64 Decode curve specifies 384 experts plus 64 redundant slots, averaging 7 slots per rank excluding the shared expert. Exact live EP settings per pool during the two-hour window are undisclosed.

DSpark trims wasted verification inside each step. The draft proposes candidates while a Confidence Head estimates each position's acceptance odds. A distant candidate only pays off if every earlier candidate passes, so budget allocation hinges on joint prefix survival rather than single-position confidence. The target verifies the batch: if A and B pass while C fails, it commits the accepted prefix plus a corrective token sampled from the target distribution and drops C and D. In the Q&A's Open-PerfectBlend example at 60 seq/rank, trimming a fixed 5-candidate budget to 3.58 on average shifts accepted length from 3.30 to 3.21 and raises projected EP64/DP64 throughput by +5.4%; at 16 seq/rank, projection turns −1.5%. Those offline experiments and projections capture how gains invert between high and low concurrency; live 950DT DSpark ablations were not released.

Each headline metric measures a different axis. In steady state, per-card output approximates active sequences × committed tokens per step × step frequency. Dividing D-card throughput by single-stream speed yields 53.7 / 74.7 equivalent parallel streams as a steady-state diagnostic. To separate true concurrency, HBM pressure, communication and speculative acceptance, an end-to-end comparison needs TBT/TPOT P50/P99, disconnects and retries, concurrency distributions, context buckets and candidate acceptance/commit distributions.

## 5. What changed in code and what remains out of repo

| Area | Visible in the December 1 code | What to verify first |
| --- | --- | --- |
| Sparse attention | Native DeepSelect connects to indexer Top-K. Main KV writes fuse normalization, rotation and casting. Some projections use FP8 einsum output subject to quantization granularity and clamp conditions. [Indexer](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/model_executor/models/v4_modules/index_attn.py) · [Attention](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/model_executor/models/v4_modules/attn.py) | Top-K index behavior, actual HBM bytes, kernel count after fusion and long-sequence P99 |
| MoE, residual paths and expert migration | The README lists Mega Gate and Mega-MHC, and updates submodules including DeepGEMM-Ascend and DeepEP-Ascend. NPU EPLB weight migration uses a dedicated SHMEM UDMA stream and can overlap with local copies and planning for the next layer. [Migration backend](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/model_executor/eplb/shuffle_ops.py) | Account separately for per-step token A2A and infrequent expert weight shuffles. Inspect the slowest rank, bandwidth utilization and migration spikes. |
| Memory, scheduling and reproducibility | Shared memory supports huge pages. The runtime attempts to overlap CPU postprocessing with the next forward pass. Sampling on the final Prefill chunk can hand off directly to Decode. Ascend gains batch-invariant and fixed-seed deterministic paths. The README configuration for the latter disables variable-length MTP verification. [Shared memory](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/shared_memory.py) · [README](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/README.md) | Check KV correctness on the last chunk and on abort. Measure reproducibility mode and maximum-throughput mode separately. |

What went public is the production engine itself; standing up the full live service takes extra layers. The README explicitly excludes the complete KV system, the VE/P/D-disaggregated serving layer and DP replica load balancing between P and D. Building the public repo requires Ascend/aarch64 with CANN 9.3 and commit-pinned dependencies, and the production chart omits per-optimization gains and per-request profiles. As an engineering reference on Ascend, the [vLLM Ascend V4.1 Flash recipe](https://docs.vllm.ai/projects/ascend/en/latest/tutorials/models/DeepSeek-V4.1-Flash.html) ships a DP8/TP1/EP8 1P1D example with DSpark, MegaMoE and Mooncake on a different stack and scale.

### Matching offline curves against live points

The [sweep procedure at the pinned commit](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/examples/README.md#sweeps-and-pareto-curves) fixes context at 131,072: P runs EP4 on SM100 and EP8 on Ascend, while D runs EP64 on both. Reading off the official chart at 64 requests/rank puts D at roughly 8.4K / 131 tok/s on 950 and 18.0K / 281 tok/s on SM100 (aggregate per card / per user).

Keep the axis definitions straight when comparing. The P curve's horizontal axis plots single-step latency, whereas live API TTFT adds queueing and KV transfers. The D output curve multiplies measured step frequency by an assumed 3.25 tokens/step (3 drafts, assumed 75% acceptance). Sample construction, D batching, KV tiers, live failures and preemption also differ sharply between offline sweeps and production, so each view serves its own purpose: the two live points capture a single operating slice under that window's traffic.

## 6. Revenue, P/D allocation and utilization

### 6.1 Reconstructing ¥117.9/card-hour: revenue before costs

Let C be uncached tok/s per P card, Q total tok/s including hits, D output tok/s per D card and r the P-to-D card ratio. Plugging the chart's unit prices and 80% P load into the billing formula gives:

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

Hit tokens sell at 1/50 the miss rate, yet their ~34.7× volume still drives about 41% of input revenue. The 80% figure is the P-side planning load assumption, while Decode enters at full disclosed output; “off-peak” labels the API pricing tier. The result is gross modeled revenue before discounts, failure and idle losses, depreciation, power, networking, storage and vision encoder cards. Treating modeled revenue as an output proxy under identical traffic, 950DT breaks even on cost per unit of output once its all-in compute card-hour cost stays at or below roughly 37% of the comparison platform's.

### 6.2 Flow conservation behind the P/D ratio

In a steady-state model with fixed efficiencies, let α be output tokens per input token. Balance requires r × 0.8Q × α = D. Both columns solve to 0.8034% and 0.8033%—virtually identical. Multiplied by the 98.44K mean input, that implies roughly 791 output tokens per request. Those numbers back out the table's near-balanced traffic shape; actual mean outputs and per-request traces remain undisclosed.

The ratio bends hard with hit rate. Holding requests, output and cost per uncached position constant, a drop from 97.2% to 95% pushes Prefill recompute to 1.79×. A P pool planned at 80% hits 143% load; keeping 20% headroom lifts 950DT's P:D ratio from 1.24:1 to roughly 2.21:1. Lower-reuse RAG or fresh-session traffic adds cache I/O and queueing amplification on top, so a P:D ratio tuned for high-reuse agent traffic cannot simply be copied over.

### 6.3 MFU: model FLOPs first, denominator second

Near a 98K context, the public configuration puts Prefill at ~19.45 GFLOP per uncached position and Decode at ~38.05 GFLOP per target verification row. Plugging in the table's throughputs for a mixed-precision scenario estimate puts 950DT P/D around 48–64% / 42–55% and a GB200 candidate around 25–33% / 18–23%, assuming 1.5 executed target rows per committed output on D.

#### One row broken down: MoE, attention and indexer

Parameters come from the 1017 [public config](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/blob/main/config.json), DeepInfer's [FLOPs estimator](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/csrc/engine/flops_estimator.hpp) and its [HF config mapping](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/hugging_face/config.py). Take a synthetic 98,440-token request: P processes 2,756 uncached positions with the consumer covering only the trailing 140 (excluding extra SWA-miss replay), while D sits around position 98K.

- MoE: Each layer-row costs 2 × 3 × 5120 × 2304 × (6+1) = 0.49545 GFLOP (3 for SwiGLU gate/up/down; 6+1 for routed plus shared experts). Each new P row amortizes 20 + 20×140/2756 ≈ 21.02 layers; D executes all 40.
- Main attention: QK and AV cost 4 × 64 × 512 = 131,072 FLOP per query-key pair. In P producer, 18 layers attend to up to 512 compressed entries and 20 layers to up to 128 sliding-window entries; D runs 35 compressed layers and 40 sliding-window layers. Shared KV saves storage, while each layer still runs its own query compute.
- Indexer: Each pair costs 2 × 32 × 128 = 8,192 FLOP. Layers 2/8/14 scan half length, layer 20 scans full length to find candidates, and layers 24/28/32/36 scan at most 2048×8 = 16,384 candidates. In P, only trailing queries are counted from layer 20 onward, though compressed-KV write projections still cover the entire new suffix.

| Target model, GFLOP/position | Uncached Prefill position | Decode verification row |
| --- | ---: | ---: |
| MoE, including shared expert | 10.41 | 19.82 |
| Attention projections, including compression and indexer projections | 5.39 | 10.25 |
| Main QK/AV + SWA | 1.62 | 3.22 |
| Indexer QK | 1.26 | 2.55 |
| Engram projections, router, mHC, LM head | 0.77 | 2.21 |
| **Total** | **19.45** | **38.05** |

Sensitivity check: keeping the new suffix at 2,756 and stretching context from 64Ki to 192Ki moves P from ~19.04 to 20.70 GFLOP/new row and D from 37.38 to 40.06 GFLOP/target row. Holding context at 98K while shrinking the new suffix to 512 lifts P to ~23.48 as trailing-window work spreads across fewer new tokens. Accurate mean FLOPs require the joint distribution of length and hit rate; these numbers cover the target backbone, with vision, small ops, speculative drafts and extra cache replay accounted separately.

#### From positions to effective per-card compute

We calculate P = uncached tok/s per P card × 19.45G and D = output tok/s per D card × 38.05G × γ, where γ is target verification rows per committed output. γ=1 tracks pure useful output, though disabling DSpark in practice alters step frequency and concurrency. The offline chart assumes 3 drafts, 4 target rows and 3.25 tokens/step (γ≈1.23); 5 fixed drafts committing 3.25 gives γ≈1.85. Live variable-length figures are undisclosed, so we anchor at γ=1.5 and sweep 1.25–1.75.

| P and D, each per card | 950DT | GB200 scenario | HGX B200 scenario |
| --- | ---: | ---: | ---: |
| P at full load, target FLOP/s | 0.506 PFLOP/s | 1.512 PFLOP/s | 1.512 PFLOP/s |
| D useful-output proxy, γ=1 | 0.282 PFLOP/s | 0.679 PFLOP/s | 0.679 PFLOP/s |
| D target execution, γ=1.5 | 0.423 PFLOP/s | 1.018 PFLOP/s | 1.018 PFLOP/s |
| P / BF16 denominator, log-equivalent definition | 117% | 60% | 67% |
| D / BF16 denominator, γ=1.5, log-equivalent definition | 98% | 41% | 45% |
| **P share of time at mixed-precision peaks** | **48–64%** | **25–33%** | **28–37%** |
| **D share of time at mixed-precision peaks, γ=1.5** | **42–55%** | **18–23%** | **20–25%** |

Why does the log-equivalent ratio hit 117%? The source explains it: [DeepInfer's device definitions](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deep_cluster/hardware/device.py#L148-L160) set Ascend's BF16 denominator to 432 TFLOP/s and NVIDIA major 10 to 2,500 / 2,250 TFLOP/s for Arm/x86 hosts. Its [stats logger](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/engine/stats_logger.py) sums FLOPs equally across precisions, including rejected target rows and excluding drafts. Dividing lower-precision work by a BF16 denominator naturally lands at 0.506 / 0.432 ≈ 117%.

The mixed-precision view computes Σ(component FLOP/s ÷ assumed peak). Main QK/AV plus smaller router/mHC and LM head terms sit at BF16; projections and the indexer approximate FP8; MoE sweeps from FP8 speed to 2×FP8. The [MegaMoE code](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/model_executor/models/v4_modules/mlp.py) runs FP8 activations with FP4 weights (W4A8), priced at its own compute tier; FP4 KV storage trims capacity and bandwidth while attention compute itself executes in BF16/FP8. The 950DT baseline uses 0.432 / 0.865 PFLOP/s (modeling FP8 at ~2× the 432 tier). Substituting [Huawei's family-level specs](https://www.huawei.com/en/news/2025/9/hc-xu-keynote-speech) (1 / 2 PFLOP/s FP8/FP4 with the 432 BF16 anchor) moves P to ~43–57% and D to ~38–49%. GPU dense specs sit at 2.50 / 5.00 PFLOP/s for GB200 and 2.25 / 4.50 for HGX B200. [GB200 specifications](https://www.nvidia.com/en-us/data-center/gb200-nvl72/) · [HGX specifications](https://www.nvidia.com/en-sg/data-center/hgx/)

Sweeping γ across 1.25–1.75 places 950DT's mixed-precision D scenario at ~35–64% and GB200's at ~15–27%. That serial-equivalent share tracks whole-card distance from theoretical peaks; pinpointing specific kernels still calls for an operator profiler. Table P rows use full-load throughput; apply a 0.8 factor to model effective pool supply under the revenue scenario.

### 6.4 MBU: splitting weights, KV and activations

![Decode HBM traffic. Each step reads expert weights, index KV and main KV, with activation and verification-row workspace traffic added. Step frequency converts traffic to bandwidth.]({{ '/assets/en/deepinfer-decode-mbu-data-flow.svg' | relative_url }})

We define MBU as estimated total HBM read/write bytes per second divided by nominal HBM bandwidth in decimal units (4 TB/s on 950DT, 8 TB/s on GB200), isolating on-package HBM separately from NVLink/URMA, PCIe and SSD links.

Three traffic terms drive each Decode step:

1. Weights: MXFP4 takes ~0.5 B of data plus 1/32 B of scale per parameter. One expert weighs 3×5120×2304×(0.5+1/32) ≈ 18.80 MB; under the offline EP64 reference with 64 redundant slots, 40 layers × 7 slots/rank put routed experts at ~5.26 GB/card. Adding replicated attention, shared expert, LM head and draft weights yields a 12 GB/step baseline for effective weight reads (swept 10–16 GB/step). Real read amplification tracks routing and tiling.
2. KV: Per the [cache layout](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/worker/cache_engine.py), index K, FP4 main KV and MXFP8 SWA occupy 68 / 288 / 528 B per entry. At L=98,440, one query's logical accesses reach (3×L/2 + L + 4×16384)×68 ≈ 21.19 MB for the indexer, 35×512×288 ≈ 5.16 MB for main KV and 40×128×528 ≈ 2.70 MB for SWA—29.06 MB per sequence. Verification rows can share reads while layers and kernels reread data, so the baseline multiplies logical traffic by 1.5× (swept 1–3× as a stress test). Note that 890 B/token = (3/2+1)×(288+68) describes global KV storage density (~87.6 MB/sequence at 98K), a separate figure from per-step traffic.
3. Activations and workspace: We budget 3 MB per executed row (swept 1–6 MB) for projections, mHC intermediates, index scratch and the HBM portion of expert exchanges. Tighter fusion cuts repeat traffic; no counters for this term are public.

Assuming τ=3.25 commits/step, single-stream speed ÷ τ gives 42.43 / 73.51 steps/s (950DT / comparison), and per-card output ÷ single-stream speed gives 53.7 / 74.7 equivalent streams/rank. D bandwidth = step frequency × weights + (per-card output ÷ τ) × KV per stream × multiplier + per-card output × γ × activations per row. Midpoints hit 0.509 + 0.099 + 0.033 ≈ 0.642 TB/s on 950DT and 0.882 + 0.239 + 0.080 ≈ 1.202 TB/s on GB200, using the steady-state assumption for diagnostic scale.

Prefill amortizes weights across new rows and KV across reusing queries. Under offline EP8/EP4 references, producer routed experts take ~19.55 / 39.11 GB/card (including 4 / 8 redundant slots/rank). Adding remaining weights and part of the consumer puts the example at 32 / 64 GB/step divided by 8,192 new rows/rank/step. With index, main KV and SWA reused across 32 / 8 / 32 queries, reference KV reads per new row come to 3×(L−2756/2)/2×68/32 + 18×512×288/8 + 20×128×528/32 ≈ 0.683 MB, plus 3 MB/row of activations. Multiplying by uncached tok/s yields 0.198 / 0.894 TB/s. For scale, pulling every hit block from external storage once equals total input rate × 97.2% × 890 B, or ~0.80 / 2.40 GB/s per P card of logical KV writes (tracked outside the HBM table below).

| HBM scenario | 950DT, 4 TB/s | GB200, 8 TB/s |
| --- | ---: | ---: |
| P midpoint bandwidth / MBU | 0.198 TB/s / **4.9%** | 0.894 TB/s / **11.2%** |
| P light/heavy traffic combinations | 0.086–0.395 TB/s / 2.1–9.9% | 0.408–1.787 TB/s / 5.1–22.3% |
| D midpoint bandwidth / MBU | 0.642 TB/s / **16.0%** | 1.202 TB/s / **15.0%** |
| D light/heavy traffic combinations | 0.408–1.219 TB/s / 10.2–30.5% | 0.749–2.338 TB/s / 9.4–29.2% |

Ranges reflect replaceable stress-test parameters. P light/heavy sets batch size to 16,384 / 4,096 new rows, index/main KV/SWA reuse to 64/16/64 vs 16/4/16 and activations to 1 / 6 MB/row with fixed weights. D light/heavy sets τ to 4 / 2.5, weights to 10 / 16 GB/step, KV multiplier to 1 / 3, γ to 1.25 / 1.75 and activations to 1 / 6 MB/row. Transaction amplification, exact layout and draft KV wait for hardware calibration.

A 16% step-average MBU can still stall on bandwidth inside a burst phase. On 950DT, a 23.6 ms reference step pulling 12 GB of weights inside a 5 ms window hits 2.4 TB/s (60% of nominal), while the rest goes to A2A, sync, scheduling and other ops. An [independent vLLM GB200 profile](https://vllm.ai/blog/2026-10-23-deepseek-v41-flash-pd-wide-ep#decode-scaling-wide-ep-and-balancing-experts-with-eplb) saw the same pattern: scaling DEP4 to DEP32 cut MegaMoE from 13.4 to 6.0 ms while the rest of the step lingered near 10 ms. Set whole-step headroom aside and measure MoE kernel HBM bytes/time, slowest-rank A2A wait per layer and actual τ/γ first.

### 6.5 SM100 rack layout: model Decode on GB200 NVL72 first

| Candidate | Fit to the evidence and limitations |
| --- | --- |
| **GB200 NVL72** | CUDA CC **10.0**; single 72-GPU NVLink domain fitting the offline EP64 reference; Grace Arm host, 8 TB/s HBM/GPU, FP8 dense 5 PFLOP/s. **Preferred working assumption for Decode.** |
| **HGX/DGX B200** | CC **10.0**; eight GPUs per node, FP8 dense 4.5 PFLOP/s. **Plausible for Prefill.** Eight 8-card nodes can form 64 GPUs, but cross scale-out links rather than the single scale-up domain specified in the offline chart. |
| **GB300 NVL72 / B300** | CC **10.3**, strictly SM103; NVL72 fits EP64. Software checking “NVIDIA major 10” accepts it, making Blackwell Ultra a reasonable alternative scenario until exact hardware IDs surface. |

- What official docs state: The Q&A labels $47.5/card-hour as SM100. [NVIDIA's CC table](https://developer.nvidia.com/cuda/gpus) lists B200/GB200 at 10.0 and B300/GB300 at 10.3. The [DeepInfer helper](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deep_cluster/hardware/device.py#L148-L160) checks only `major==10` and branches on Arm/x86 host to pick a denominator—a software bucketing shortcut rather than device telemetry.
- Topology narrows the field: [DeepInfer's offline benchmarks](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/README.md#performance-benchmarks) place P=4 and D=64 each inside a single scale-up domain. The [NVIDIA rack guide](https://docs.nvidia.com/dgx/dgxgb200-user-guide/dgxgb200-user-guide.pdf) makes GB200 NVL72 exactly that: one 72-GPU NVLink domain. The 64 is logical ranks in the EP communicator inside a 72-card rack, with the remaining 8 cards left unspecified.
- Independent corroboration: In October, [vLLM replicated](https://vllm.ai/blog/2026-10-23-deepseek-v41-flash-pd-wide-ep#compared-to-deepinfer) the early DeepInfer Decode curve on GB200 under matching settings (131K, nextn=3), landing within ~6% across batch sizes 8–256, and ran a separate full-rack AgentX test on GB300. That confirms GB200's feasibility and ballpark numbers while leaving the December production fleet's exact SKU open.
- A concrete 1:1 sketch: D takes 64 ranks inside one NVL72 domain (for instance, across 16 four-GPU trays). P gets a separate 64-card quota—eight 8-card B200 nodes running two EP4 groups each, or another GB200 group. Expert A2A stays inside NVLink while P→D KV crosses the inter-pool fabric. That pools-scaled sketch contrasts with cramming 36P+36D into a single rack. Settling the exact machine identity takes production P/D PCI Device IDs, GPU SKUs, NVLink domains and rank lists.

To isolate the remaining gap cleanly, run three experiments:

1. Pin the request workload. Replay identical anonymized traces or shape-matched synthetic loads bucketed by 16K/64K/128K/256K context, cold/partial/hot hits, output length and tool rounds. Hold checkpoint, quantization, numerical tolerance and SLO constant, logging throttled and failed requests alongside successes so averages never hide fully cold long prompts.
2. Pin latency, then compare efficiency. Lock a target such as TTFT P90≤500ms and plot output goodput per full-pool card at matched TBT P99. On P, break out hash lookup, 3FS read, H2D, encoder/consumer and P→D. On D, break out HBM bytes, slowest-rank MoE A2A per step, accepted length, queueing and CPU gaps, sweeping EP64/EP128 and long-context limits independently.
3. Sweep P:D and cost last. Feed in hit rate, output/input ratio and peak storage concurrency; under the SLO, sweep P:D, storage, read amplification and resilience headroom to report useful tokens/yuan, tokens/J and cost/request. When high reuse hits a P wall, inspect prefix I/O and scheduling first. When Decode is busy with snappy streams but weak per-card output, check concurrency, expert balance and committed tokens/step before chasing peak single-stream tok/s.

The real win in this update is putting live points from both platforms beside an open engine. On 950DT, 277 ms and 137.9 tok/s clear a real production bar, while the comparison column still leads by 2.41× in Decode card throughput and ~2.70× in output density including P cards. Splitting that gap across silicon, topology, cache/scheduling and workload mix takes the controlled tests above.

Further reading: [DeepSeek and the Ascend upstream stack]({{ '/en/2026/11/27/deepseek-ascend-upstream-stack/' | relative_url }}) · [How MoE EPLB measures, dispatches and migrates experts]({{ '/en/2026/11/30/moe-eplb-measure-dispatch-migrate/' | relative_url }}) · [How DSpark draft KV becomes ready layer by layer]({{ '/en/2026/12/01/dspark-draft-kv-layerwise-ready/' | relative_url }})
