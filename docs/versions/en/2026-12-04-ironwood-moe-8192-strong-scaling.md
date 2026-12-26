---
title: "Where the Time Goes When Ironwood Scales DeepSeek-V3 to 8,192 Chips"
date: 2026-12-04T12:40:00+08:00
summary: "Reconstructing the 1.70-minute MLPerf score from nine logs, and unpacking FSDP × EP, FP8 collectives, and the small-batch scaling wall. Includes a figure-by-figure reading guide."
section: explainer
last_modified_at: "2026-12-04"
label: "Training systems"
tags: [Ironwood, TPU, DeepSeek, MoE, distributed training, MLPerf]
demo: false
permalink: /en/2026/12/04/ironwood-moe-8192-strong-scaling/v1/
translated_on: "2026-12-04"
source_sha256: 4c5a6dc32446d4c4d7fb7d75f57448d2fe51707aac496a335b709664bbeeb458
sources:
  - title: "Google: Ironwood, Part 1 (November 30, 2026)"
    url: "https://developers.googleblog.com/en/benchmarking-moe-training-on-ironwood-part-1-scaling-to-8k-chips/"
  - title: "Google: Ironwood, Part 2 (December 2, 2026)"
    url: "https://developers.googleblog.com/en/benchmarking-moe-training-on-ironwood-part-2-pursuing-peak-performance/"
  - title: "MLPerf v6.1: Google submission, configurations, and raw logs"
    url: "https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google"
  - title: "MLPerf: DeepSeek-V3 reference workload and starting weights"
    url: "https://github.com/mlcommons/training/tree/master/llm_moe_pretraining/nemo"
  - title: "MaxText: Published Part 1 recipe"
    url: "https://github.com/AI-Hypercomputer/maxtext/tree/32eb86f05e50557f844c18433c9bcf44a47cf8ce/benchmarks/deepseek3_671b_tpu7x"
  - title: "MaxText: Lineage implementation pinned in the official submission"
    url: "https://github.com/AI-Hypercomputer/maxtext/tree/24e75daf8e16a644d3a2db5a36212cdfd9bc4331/src/maxtext/experimental/lineage"
layout: post
lang: en
version_of: /en/2026/12/04/ironwood-moe-8192-strong-scaling/
alternate: /2026/12/04/ironwood-moe-8192-strong-scaling/v1/
---

How much faster does the same training job become if you quadruple the chips? Google's Ironwood results give two answers: **2.65×** for the initial FSDP+EP recipe from 2,048 to 8,192 chips, and about **2.95×** on the final MLPerf scoreboard. The first recipe makes the model fit and improves kernels and communication. The final recipe also reschedules when computation and data movement happen. That difference is the interesting part of scaling to 8,192 chips.

- **The 1.70-minute run resumes from a prescribed checkpoint.** The nine submission logs each record 45–47 optimizer steps. None trains a 671B model from scratch.
- **8K counts physical chips, not JAX devices.** Each chip has two chiplets and two TensorCores, for 16,384 devices across 8,192 chips. With 16,384 global sequences, that is one sequence per device and no gradient-accumulation steps left to remove.
- **FP8 helped the communication path most.** In a 512-chip ablation, Google attributed about 68% of the 1.360-second saving to features involving quantized collectives and about 19% to compute. That split does not establish link utilization or transfer unchanged to 8K.

[Jump to the source and figure guide](#original-guide)

## 1. Separate the two experiments

The target is the first C4 validation log-perplexity at or below 3.6. The MLCommons starting checkpoint is not random initialization. The reference notes that the original DeepSeek weights first underwent 50 iterations to adapt to the routing distribution induced by the Llama 3.1 tokenizer. Each step contains 16,384 × 4,096 = 67,108,864 nominal token slots. At 45–47 steps the official logs cover about 3.020–3.154 billion slots, not the original pretraining corpus. The timed window includes benchmark training and evaluation, not every part of restoring, preparing data, or allowed pre-clock initialization. [Reference workload](https://github.com/mlcommons/training/tree/master/llm_moe_pretraining/nemo) · [Google build and run instructions](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google/benchmarks/deepseekv3_671b/implementations/tpu7x-8x32x32)

| Physical chips | Part 1 Table 2: time to target | Part 1 Figure 1: final tok/s/chip | Part 2: tok/s/chip | Official raw runs (seconds) | Reconstructed score (min) |
|---:|---:|---:|---:|---|---:|
| 2,048 | 406.9 s | 3,736 | 4,997 | 302.702 / 296.207 / 296.811 | 5.03 |
| 4,096 | 249.8 s | 3,084 | 4,790 | 154.820 / 150.905 / 154.868 | 2.62 |
| 8,192 | 153.7 s | 2,501 | 3,689 | 97.504 / 112.828 / 100.507 | 1.70 |

To reconstruct the score, calculate `(run_stop − run_start)/1000` for each log to get seconds, discard the fastest and slowest runs, multiply the median by the submitted `scaling_factor=1.016304347826087`, and divide by 60. At 8K this gives 100.507 × 1.016304… ÷ 60 ≈ 1.7024. It is neither the quickest 97.504-second run nor a simple mean. The median runs reach the target in 46, 46 and 47 steps respectively. **Do not use Part 1 Figure 1 throughput to reverse-engineer the scoreboard clock.** [Scoring rules §§12–13](https://github.com/mlcommons/training_policies/blob/master/training_rules.adoc#12-submission-results) · [2K logs](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google/results/tpu7x-8x16x16/deepseekv3_671b) · [4K logs](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google/results/tpu7x-8x16x32/deepseekv3_671b) · [8K logs](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google/results/tpu7x-8x32x32/deepseekv3_671b)

**State the strong-scaling baseline.** Part 1 Table 2 uses 512 chips: 8K efficiency is 1,625.5 ÷ (16 × 153.7) ≈ 66.1%. With 2K as the baseline, it is 406.9 ÷ (4 × 153.7) ≈ 66.2%. On the scoreboard, relative to the 2K median, 8K yields 296.811 ÷ (4 × 100.507) ≈ 73.8%, and 4K yields 95.9%. At 8K the official wall time is about 66% shorter, while chip-seconds rise to roughly **1.35×** the 2K result. This is not a measured power or rental bill. Independently, Part 2's per-chip throughput goes from 4,997 to 3,689, retaining 73.8%, with total throughput rising from about 10.23M to 30.22M tok/s. Similar percentages do not make the metrics interchangeable.

## 2. Why only EP16 on 8,192 chips?

![Two paths through an MoE layer: FSDP weight prefetch above and EP token distribution, expert compute and combine below]({{ '/assets/en/ironwood-moe-8192-flow.svg' | relative_url }})

A physical Ironwood chip has two logical TensorCore devices and 192 GiB of HBM with 7.38 TB/s bandwidth. Chips connect through a 3D ICI torus rated at 1.2 TB/s bidirectional per chip. One pod supports up to 9,216 chips; these 8,192 are all inside one ICI domain. Google separately specifies 100 Gb/s/chip on the data-center network. Direction and scope differ, so dividing those ratings cannot predict cross-pod training performance. On-package D2D is yet another link; Google describes it as six times as fast as a one-dimensional ICI link. [Ironwood specifications](https://docs.cloud.google.com/tpu/docs/tpu7x)

**The axes shard different things.** At 8K, EP16 assigns 256 routed experts across ranks, 16 experts per logical EP rank. FSDP1024 cuts the weights for that subset into shards and gathers them on demand. The product 16 × 1,024 counts logical devices. Pure FSDP can shard state at rest, but would gather all experts' weights for each layer. With too few local tokens, expert GEMMs can spend their time reading HBM. Modest EP pools tokens and limits the weights a rank gathers. Widening EP further increases token exchanges and waiting; memory fit is only one part of the choice.

In Part 1's attention design, the EP axis works as batch parallelism for activations. At 4K/8K, small attention weights are sharded on that smaller axis and replicated across FSDP to avoid latency-dominated tiny gathers. **Final 8K Lineage does not use the same attention layout.** The [submission guide](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google/benchmarks/deepseekv3_671b/implementations/tpu7x-8x32x32) places EP on `(x, core)` and FSDP for routed/shared experts, dense MLPs and some attention projections on `(y,z)`. Low-rank projections use a smaller sharding. The same chip count and EP/FSDP degrees do not imply identical tensor layouts.

**Why AllGather + ReduceScatter?** Broadcast each token within its EP group, then duplicate it on a destination rank only for the experts it hits locally. After GMM, weight expert outputs with the gate and form a local subtotal by token ID. ReduceScatter sums across ranks and restores token ownership. Fixed-shaped transfers prevent skewed expert routing from directly making one rank's communication payload larger, but **compute can still be skewed**. Broadcast also reaches non-hit ranks. With eight expert choices across at most eight ranks, EP16 can expose the token to all 16 ranks rather than addressing only the hit ranks. Those are logical recipients, not byte-hops on the torus. The right collective depends on group size, hit ranks, mapping, kernel costs and hotspots. This is not a recipe for arbitrary large switched EP domains.

## 3. Once accumulation is gone, more chips mean smaller work units

**Global sequences = physical chips × 2 × PBS × GA.** PBS is sequences per JAX device per microstep; GA is microsteps per optimizer step. From 512 to 1,024 to 2,048 chips, PBS stays at four and GA drops from four to two to one. Large local work units cover the weight gather, while there are fewer microsteps. At 4K and 8K, GA is already one: PBS must drop to two and one, but the next layer's gather does not shrink in proportion to local tokens.

At matched chip counts, Google found PBS2 6–9% slower than PBS4 and PBS1 33–35% slower. With PBS fixed at one, 512→8K still achieves 89% linear scaling efficiency. Network distance is not the whole explanation, and this is not a matched single-step measurement across PBS values. Topology, mapping and kernel tiles change across scales; the post does not isolate the exact contribution of each.

Part 2 goes beyond chunking. First prefetch the next layer's weights, then stagger two half-batches. MB0 dispatch runs during MB1 attention, MB1 dispatch during MB0 expert GMM, and **the next layer's MB0 attention** fills the gap left by this layer's MB1 combine. The official 8K run guide describes two global microbatches of 8,192 sequences; the Part 2 schematic shows half a sequence from a device's perspective. Attention still follows sequence dependencies and layout rather than treating two halves as independent documents. Google's SparseCores handle weight and token communication while TensorCores handle matrix compute; that does not make two physically independent fabrics. The submitted `dsv3_sparse_layers.py` splits the inputs at the layer stack. The 8K increase from 2,501 to 3,689 (+47.5%) compares two published recipes and **cannot all be credited to batch splitting**; memory, layout and kernels changed as well.

## 4. FP8 saved more time moving data than multiplying matrices

| 512-chip ablation, in addition order | Step time saved |
|---|---:|
| FP8 dot / GMM | 205 ms |
| Quantized weight AllGather (QWAG) | 762 ms |
| Flat FSDP weight layout | 59 ms |
| Quantized token AllGather (QTAG) | 114 ms |
| Fixed backward scale | 123 ms |
| Pre-quantization before backward transfer | 47 ms |
| FP8 Splash Attention | 50 ms |
| Total, 4.375 to 3.015 seconds | 1,360 ms |

QWAG alone accounts for **56.0%** of the cumulative saving. It changes not only forward bytes but also the expert weight-gradient aggregation path, which Google describes as switching from AllReduce to ReduceScatter. QTAG plus backward pre-quantization add 161 ms; the three total 923/1,360 ≈ 67.9%. Marginal savings are order-dependent. The 762 ms is not an isolated measurement of link time, and the same ablation is not available at 8K.

Forward weight shards and tokens are sent as E4M3. The sort moves FP8 rows and the up GMM consumes them; the SwiGLU output remains BF16 until quantization inside the down GMM. The backward combine gradient moves in E5M2 while the weight-gradient ReduceScatter remains BF16; routing uses FP32 and the LM head uses BF16. The forward scale maps ±224 to E4M3's ±448 (multiply by two on entry, dequantize with 0.5, saturate beyond the representable range). Fixed scales avoid a dynamic absmax pass and cross-shard coordination, at the cost of clipping risk. Google calibrated the backward scale using dynamic ranges and tuned it for each scale. Input and transfer data types do not reveal the internal accumulator width.

**What is the denominator for timed-run EMFU?** In [the MLPerf v6.1 supplement, page 11](https://mlcommons.org/wp-content/uploads/2026/11/MLPerf-Training-v6.1-Supplemental.pdf#page=11), Google reports **56% / 54% / 42%** at 2,048 / 4,096 / 8,192 Ironwood chips, all against **peak BF16**, even though expert and attention-projection matmuls run in FP8, core attention in BF16, and master weights in FP32. Part 2 reports 57% / 55% / 45% at those scales, while the original Part 1 recipe reports 42.8% / 34.9% / 28.9%. Keep these three reported series separate; the sources do not explain the difference between the timed-run numbers and Part 2.

As a rough independent check, DeepSeek-V3 publicly specifies about 37B active parameters; 6 × 37B gives approximately 222 GFLOP per training token. At 3,689 tok/s/chip and 4.614 PFLOP/s FP8 peak the rough **FP8-peak-normalized ratio is 17.7%**. With the 2.307 PFLOP/s BF16 denominator it is **35.5%**. Neither reproduces Google's EMFU: exact MLA, MTP, LM-head, mixed-precision and efficiency conventions are missing from this estimate. Throughput alone cannot reveal HBM MBU or ICI utilization; that requires auditable FLOPs, physical bytes and per-axis link traces. [DeepSeek-V3 report](https://arxiv.org/abs/2412.19437) · [Google Part 2](https://developers.googleblog.com/en/benchmarking-moe-training-on-ironwood-part-2-pursuing-peak-performance/)

## 5. Three curves to measure before using this as a supernode blueprint

1. **PBS versus weight prefetch.** Sweep equivalent PBS/GA combinations at pinned GBS, sequence length, numeric recipe and EP. Separate steady-step and first-step latency. Measure when each next layer's weights become usable, exposed ICI time and the HBM left for prefetch buffers and rematerialization.
2. **EP width versus expert batch.** Record per-expert tokens, sort bytes, per-hop traffic and combine tails; compare AG/RS with A2A. Finer memory sharding does not prove that a wider token-communication domain is faster.
3. **Wall time versus resources.** At the same loss target, track accelerator-hours and wall time, plus recovery, cross-domain waits and data jitter. These runs never cross the ICI domain; verify shared-link contention between weight and token flows before extrapolating.

## Appendix: A section-by-section guide to Google's original
{: #original-guide}

This guide can be read independently. It explains what Google changed, which numbers can be compared, and where the conclusions stop. [Google Part 1](https://developers.googleblog.com/en/benchmarking-moe-training-on-ironwood-part-1-scaling-to-8k-chips/) · [Cover image](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Ironwood_header_banner.original.jpg). All five technical figures and four tables link to the original files.

### 1. Overview: What did the benchmark measure?

DeepSeek-V3 671B combines MLA, 256 routed experts, and MTP. Google holds the model, data, global batch and validation target fixed across 2,048, 4,096 and 8,192 Ironwood chips. A chip peaks at 4,614 TFLOP/s in FP8 and has 192 GiB of HBM at 7.38 TB/s. A pod supports up to 9,216 chips; the 8,192-chip result stays inside one ICI domain and does not test cross-pod scaling.

The **1.70-minute score, roughly 56% EMFU at 2K and about 96% / 74% convergence scaling efficiency from 2K to 4K / 8K** are final results. Most of Part 1 describes the earlier **FSDP+EP recipe**. It scales to 8K but still exposes EP ReduceScatter. The final recipe adds Part 2's two-microbatch schedule and other changes. The score measures training from a specified starting checkpoint; see Section 1 above for the timed logs.

### 2. Results: What changed in one week?

The September 28–October 5 sweep uses 16,384 sequences of 4,096 tokens and stops at the first validation log-perplexity ≤3.6. The upper panel of [Figure 1](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image6_7.original.png) plots the best per-chip result at each observation date and scale. The lower panel normalizes each scale to its own September 28 result. Training-time evaluation is included, and Part 2 scheduling is not.

| Chips | September 28 → October 5 (tok/s/chip) | Throughput gain | Final EMFU in this track |
|---:|---:|---:|---:|
| 2,048 | 2,057 → 3,736 | 1.82× (about +82%) | 42.8% |
| 4,096 | 1,971 → 3,084 | 1.56× (about +56%) | 34.9% |
| 8,192 | 1,568 → 2,501 | 1.60× (about +60%) | 28.9% |

Each row compares earlier and later tuning at the same scale. The 8K per-chip rate improves by about 60% but is still below the tuned 2K per-chip rate.

### 3. Scaling / FSDP + EP recipe: Where do weights and data sit?

A chip contains two chiplets, each with one TensorCore, two SparseCores and 96 GiB HBM. JAX treats each TensorCore as a device. Google rates the on-chiplet-pair D2D link at six times one dimension's ICI link. The chip network is a 3D torus rated at 1.2 TB/s bidirectional per chip; the separate DCN is 100 Gb/s per chip. All training for this experiment stays inside ICI. Dividing the advertised link rates cannot predict cross-domain performance.

The batch budget is **chips × 2 × PBS × GA = 16,384**. PBS counts sequences per device per microstep; GA counts microsteps per optimizer update. The team swept feasible PBS values of 1, 2 and 4 from 512 to 8,192 chips. [Table 1](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Table_1_updated.original.png) lists the selected configurations:

| Chips | PBS / GA | Chip topology | EP / FSDP | Part 1 elapsed time | Scaling vs. 512 | Chip-seconds |
|---:|---:|---|---|---:|---:|---:|
| 512 | 4 / 4 | 4×8×16 | 8 / 128 | 1,625.5 s | 100% | 1.00× |
| 1,024 | 4 / 2 | 4×16×16 | 8 / 256 | 840.9 s | 97% | 1.03× |
| 2,048 | 4 / 1 | 4×16×32 | 8 / 512 | 406.9 s | 100% | 1.00× |
| 4,096 | 2 / 1 | 4×32×32 | 8 / 1,024 | 249.8 s | 81% | 1.23× |
| 8,192 | 1 / 1 | 8×32×32 | 16 / 1,024 | 153.7 s | 66% | 1.51× |

The first four columns are from Table 1; time and efficiency are from [Table 2](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Table_2_updated.original.png). The official 2K and 4K submissions use 8×16×16 and 8×16×32 instead of the Part 1 sweep topologies.

**Why this combination works:** With pure FSDP, many weight dimensions do not divide cleanly across 16,384 devices. A layer would still gather weights for 256 experts, and there would be too few local tokens per expert to use the matrix hardware effectively. EP8 or EP16 gives each rank 32 or 16 experts, pools tokens, and lets FSDP gather weights only for that group. TP would narrow the 2,048-wide experts and reduce arithmetic intensity; PP bubbles outweighed the communication savings in this workload. Neither result rules out TP or PP in general.

**Distinguish three paths:**

- **Training attention:** The EP axis shards the batch. At 4K/8K, FSDP1024 would make the already small attention-weight gathers latency dominated. Part 1 shards smaller attention weights on the narrow EP axis along dimensions such as low-rank Q, low-rank KV and embedding, and replicates those weights along FSDP.
- **Training MoE:** AllGather the tokens within EP, duplicate for the local expert hits, form weighted local subtotals, then ReduceScatter to original token owners. With a small EP ring, a fixed transfer shape avoids routing-dependent payload imbalance. Expert computation may still be skewed. This is separate from FSDP weight movement.
- **Evaluation:** The validation set has 1,024 sequences, fewer than logical devices. Outside the MoE layer, the EP axis instead splits individual sequences as context parallelism.

### 4. Strong scaling: Why does it bend after 2,048 chips?

[Figure 2](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image2_6.original.png) is log-log: chips versus end-to-end seconds. The dashed baseline starts at the fastest 512-chip, PBS4 point. The reported linear fits of entire-run time against GA are:

| PBS | Predicted end-to-end time (s) |
|---:|---:|
| 4 | 14.6 + 404.2 × GA |
| 2 | 29.8 + 213.4 × GA |
| 1 | 24.6 + 135.7 × GA |

All three fits have R² above 0.999. The roughly 15–30 s intercept is the whole run's part that does not scale with GA; it is not the time of a single optimizer update or reduction. From 512 to 2,048, holding PBS and doubling chips speeds the job up 1.93–2.07× by removing microsteps. The fastest PBS4 points keep 97–100% efficiency relative to 512. Past 2K, GA is already one: PBS must drop from four to two and one. At matched chip counts PBS2 runs 6–9% slower than PBS4, and PBS1 is 33–35% slower. With PBS fixed at one from the start, 512→8,192 still retains 89% efficiency. The comparison separates some of the small-batch penalty from chip-count scaling; it does not independently isolate every topology, network and kernel effect.

### 5. Optimization: How did they decide what to fix next?

The team first bounds each path's ideal time using compute, HBM and ICI limits, then profiles the actual step. The next target is a path that both misses its own achievable bound and matters on the end-to-end timeline. The five sections below address redundant kernel work, low-precision movement, transient memory, recomputation and tiling, and first-step data and compilation.

### 6. Kernel optimization: Move fewer inactive rows and skip masked work

- **GMM v2:** The old ragged dot used a global row grid. A tile straddling two experts could be loaded and computed twice, then masked. The new GMM tiles from each expert's first valid row and sizes DMA and GEMM to the useful rows. Google reports around **+10% end-to-end**, not a fixed gain for every GEMM.
- **Splash Attention:** For length 4,096 and forward tile 2,048, about **one third** of visited QK work falls above the causal diagonal. Split each diagonal tile into **4×4** subtiles and skip entirely masked ones; about **11%** of the remaining visited work is wasted. The C4 pipeline here is an EOS-joined stream with one effective segment. Skipping segment IDs saves vector work only when the segment mask is redundant; it does not apply to packing that requires document isolation.
- **Ragged sort and unsort:** [Figure 3](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image7_5.original.png) uses two shards, four experts, six tokens, and Top-2 routing. Both shards see six tokens; the valid sorted spans are **seven and five rows** in nine-row buffers, leaving **two and four** padding rows. A full-length permutation can move roughly EP times as much as needed (8× or 16× in the large-scale configurations). Runtime expert offsets let the new kernels move just useful rows. Return traffic carries weighted local sums by token ID, then ReduceScatter combines across ranks. Gather and Gather-Reduce are transposes, so their roles swap in the backward pass.

### 7. FP8 quantization: Where did the 31% step-time saving come from?

[Figure 4](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image8_6.original.png) adds features in order at **512 chips, PBS1, GA1, EP16, FSDP64**, a separate global batch from the main sweep. FP8 peaks at 4,614 versus 2,307 BF16 TFLOP/s. Same-shape FP8 payloads are half the bytes, but launch overhead and quantization do not automatically halve.

| Addition order | Extra time saved | Reduction vs. previous configuration |
|---|---:|---:|
| FP8 dot and GMM | 0.205 s | 4.7% |
| Quantized weight AllGather | 0.762 s | 18.3% |
| Flat FSDP weight layout | 0.059 s | 1.7% |
| Quantized token AllGather | 0.114 s | 3.4% |
| Fixed backward scale | 0.123 s | 3.8% |
| Pre-quantization before backward communication | 0.047 s | 1.5% |
| FP8 Splash Attention | 0.050 s | 1.6% |

The step falls from **4.375 to 3.015 s**, around 31%. Google attributes 68% of the time saved to communication, 19% to compute, and 13% to scaling/layout. Quantized weight AllGather changes more than the forward payload: Google also changes the expert weight-gradient path from AllReduce to ReduceScatter, so the 0.762 s cannot be assigned solely to link bandwidth. The per-change percentages are relative to different baselines and should not be added.

[Figure 5](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image4_7.original.png) traces the formats. Forward weight shards and tokens first cast to E4M3 and go over FSDP and EP respectively. Ragged sort preserves FP8; up GMM needs no repeat conversion. SwiGLU returns BF16 and the down GMM quantizes it in-kernel. In backward, the combine gradient is cast to E5M2 before AllGather and rearrangement; weight-gradient ReduceScatter remains BF16. Forward per-tensor scales map ±224 to ±448, while fixed backward scales are calibrated by chip count. This avoids cross-shard absmax on each step, but clipping and changing distributions need attention. Routing and gate logits remain FP32, and the LM head BF16. [Table 3](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Table_3_updated.original.png) also covers QK Splash, QKV/output projections, dense MLP, routed/shared experts and MTP, not internal accumulator formats.

### 8. Chunking strategy: Keep every token without always reserving worst-case HBM

Split the sequence into N pieces. Each fully runs AllGather→Top-K→sort→GMM→unsort→ReduceScatter. Temporary buffers need room for one piece, and computation in one piece may hide communication in another. If the group gathers T tokens, balanced routing needs roughly **T × Top-K ÷ EP** rows per rank. If one rank gets nearly all copies it can need **EP times** those rows, or eight and sixteen times at the two EP widths in the article.

Google sizes between the two extremes and handles overflow explicitly. In [Table 4](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Table_4_updated.original.png), **step replay** discards candidate state and redoes the whole step with a worst-case buffer, compiling the fallback on demand; this suits rare overflows. **Layer fallback** uses Top-K routing counts to select a precompiled chunked dropless path only for an affected layer; it suits more frequent overflows, at the cost of larger worst-case buffers. Neither drops training tokens.

### 9. Tuning: Use spare HBM to avoid selected backward recomputation

The 2K / PBS4 run already uses about **90% HBM** and fully rematerializes. The 4K/8K policy retains decoder-layer inputs, low-rank and full MLA Q/K/V projections, attention output plus log-sum-exp and the output projection, and routing IDs, sort indices and per-expert group sizes. This deliberately retains selected values, not every activation.

At larger scale up-GMM forward tiles shrink from **512 to 256 rows** and weight-gradient tiles from **1,024 to 512 rows**. At 8K, evaluation attention blocks shrink from **512 to 256 tokens** because evaluation sequences are split. These choices fit specific execution shapes; smaller is not inherently better.

### 10. Warm-up: Why did the first step take about 51 seconds longer?

The initial 8K first step was about **55 s** versus **4 s** steady. For input, TFDS assigns files to hosts before seeded shuffling, leading some hosts to read unnecessary data. Moving from **2,048 to 16,384 files** aligns files with logical devices at 8K. For compilation, the team compiles and runs both training and evaluation once with synthetic inputs before the timer, without pre-reading real training or evaluation data. End-to-end capacity planning should still count startup separately from the official measurement window.

### 11. Summary: Five lessons and the remaining bottleneck

Choose complementary weight and expert sharding; quantize the bottleneck that matters; keep a large PBS if it fits and accumulate to meet the global batch; plan overlap again once GA reaches one; and use an overflow fallback rather than permanent worst-case allocation for dropless routing. Part 1 improved per-chip throughput by 1.56–1.82× across the three scales while leaving **EP ReduceScatter** exposed at 8K. This is the stall the subsequent double-microbatch and cross-layer schedule targets. Keep final results separate from the earlier recipe.

### 12. Reproduce it yourself / Acknowledgements: Which code should I start with?

For **Part 1**, choose the 2K/4K/8K configuration in the [pinned MaxText recipe](https://github.com/AI-Hypercomputer/maxtext/tree/32eb86f05e50557f844c18433c9bcf44a47cf8ce/benchmarks/deepseek3_671b_tpu7x). For the **scoreboard**, use the [MLPerf v6.1 Google submission](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google). Match the recipe, topology, validation threshold and timing window before comparing throughput. Google closes by acknowledging the teams that contributed kernels, models, data, systems and related engineering; the contributor list is in the original.
