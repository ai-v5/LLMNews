---
title: "Where the Time Goes When Ironwood Scales DeepSeek-V3 to 8,192 Chips"
date: 2026-12-04T12:40:00+08:00
summary: "Reconstructing the 1.70-minute MLPerf score from nine logs, and unpacking FSDP × EP, FP8 collectives, and the small-batch scaling wall. Includes a figure-by-figure reading guide."
section: explainer
last_modified_at: "2026-12-04"
label: "Training systems"
tags: [Ironwood, TPU, DeepSeek, MoE, distributed training, MLPerf]
demo: false
permalink: /en/2026/12/04/ironwood-moe-8192-strong-scaling/
translated_on: "2026-12-04"
source_sha256: "fdc982af477d7ad57c6fd7eb8a4cab9814d02ecd486f40ca0a45ce4d9877a379"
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

## Appendix: Original sections and a figure-by-figure guide
{: #original-guide}

This independent reading guide follows the original order and covers all five technical figures, four tables, and the cover. The media links point to Google's originals, not locally republished images or a full verbatim translation.

| Original location | Media and how to read it |
|---|---|
| Cover / Overview | The [original cover](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Ironwood_header_banner.original.jpg) is a title image, not a hardware measurement. The overview describes the final benchmark and two engineering tracks. The body focuses on the first; the main remaining 8K exposure is EP ReduceScatter. |
| Results: Figure 1 | [Original figure](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image6_7.original.png). Top: each day's best throughput per chip at each scale. Bottom: each scale normalized to September 28. 2K: 2,057→3,736; 4K: 1,971→3,084; 8K: 1,568→2,501. The gains are about 1.82×, 1.56×, and 1.60×. Evaluation is included; Part 2 scheduling is excluded. |
| Scaling: Table 1 | [Original table](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Table_1_updated.original.png). The five topology and PBS/GA/EP/FSDP settings are below. Evaluation covers 1,024 sequences, fewer than the logical devices, and uses the EP axis for sequence splitting outside MoE. |
| Strong scaling: Figure 2 | [Original figure](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image2_6.original.png). Both axes are logarithmic; the dashed curve is ideal scaling from the fastest 512-chip PBS4 point. The PBS 4/2/1 fits are 14.6+404.2×GA, 29.8+213.4×GA and 24.6+135.7×GA seconds (R²>0.999). The intercept describes the run, not the optimizer time per step. |
| Strong scaling: Table 2 | [Original table](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Table_2_updated.original.png). Wall time, efficiency and normalized chip-seconds are below; all efficiencies use 512 chips as the baseline. |
| Optimization / Kernel: Figure 3 | [Original figure](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image7_5.original.png). Both shards see six tokens, with two choices each. Four experts across two shards use seven and five valid rows in nine-row buffers. Ragged Gather skips padding. On return, Ragged Gather-Reduce does the local weighted sum before cross-rank ReduceScatter. Backward swaps the two kernels' roles. |
| Other kernel changes | GMM v2 tiles from each expert's first row, reducing repeated loads and math at expert boundaries; Google reports around +10% end to end. For a causal length-4,096 / tile-2,048 example, a 4×4 diagonal grid reduces wasted visited QK work from roughly one third to 11%, not end-to-end time. With EOS-joined C4 and no effective segment mask, the recipe skips segment IDs; do not do the same if document isolation is needed. |
| FP8: Figure 4 | [Original figure](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image8_6.original.png). The seven rows above follow the same addition order. 512 chips, PBS1, GA1, EP16, FSDP64: a separate ablation, not the fixed-global-batch main sweep. |
| FP8: Figure 5 and Table 3 | [Original figure](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image4_7.original.png) · [original table](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Table_3_updated.original.png). The chart traces forward and backward. The coverage table includes QK Splash, QKV and output projections, dense MLPs, routed/shared experts and MTP. Coverage does not mean every tensor in a component is FP8. |
| Chunking: Table 4 | [Original table](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Table_4_updated.original.png). Sequence chunks bound transient buffers and can overlap communications and compute. Balanced allocation is about `all_gather_tokens/EP × top_k` rows; worst case can require EP times that. Step fallback discards candidate state and replays the whole step with a sufficiently large buffer, compiling on demand. Layer fallback checks Top-K counts and selects a precompiled chunked path, avoiding full-step replay at the cost of worst-case buffering. Both retain all tokens. |
| Tuning | At 2K/PBS4, HBM is around 90% and the recipe fully rematerializes. At 4K/8K, it retains inputs, selected MLA intermediates and routing indices. Forward up-projection tiles drop from 512 to 256 rows, weight-gradient tiles from 1,024 to 512, and 8K evaluation attention blocks from 512 to 256 tokens. |
| Warm-up / Summary | At 8K the initial first step took about 55 s, versus ~4 s steady. Resharding 2,048 files into 16,384 avoids unnecessary host reads under TFDS assignment. The train and evaluation programs are compiled and warmed up with synthetic data before the timer. The closing lessons address layout, small batches, quantizing bottlenecks, HBM and input supply; further scheduling is deferred to Part 2. |

| Physical chips | PBS / GA | Physical topology | EP / FSDP | Part 1 time to target | Efficiency vs. 512 | Chip-seconds |
|---:|---:|---|---|---:|---:|---:|
| 512 | 4 / 4 | 4×8×16 | 8 / 128 | 1,625.5 s | 100% | 1.00× |
| 1,024 | 4 / 2 | 4×16×16 | 8 / 256 | 840.9 s | 97% | 1.03× |
| 2,048 | 4 / 1 | 4×16×32 | 8 / 512 | 406.9 s | 100% | 1.00× |
| 4,096 | 2 / 1 | 4×32×32 | 8 / 1,024 | 249.8 s | 81% | 1.23× |
| 8,192 | 1 / 1 | 8×32×32 | 16 / 1,024 | 153.7 s | 66% | 1.51× |

These are **Google Part 1 internal sweep points**. The 2K and 4K topologies are not the official submission's 8×16×16 and 8×16×32. This article is an independent analysis of public material without private testing; its findings are not measurements on other hardware.
