---
title: "Where the Time Goes When Ironwood Scales DeepSeek-V3 to 8,192 Chips"
date: 2026-12-04T12:40:00+08:00
summary: "Reconstructing the 1.70-minute MLPerf score from nine logs, and unpacking FSDP×EP, FP8 collectives, and the small-batch scaling wall. Includes a guide to Google's five figures and four tables."
section: explainer
last_modified_at: "2026-12-22"
label: "Training systems"
tags: [Ironwood, TPU, DeepSeek, MoE, distributed training, MLPerf]
demo: false
permalink: /en/2026/12/04/ironwood-moe-8192-strong-scaling/
translated_on: "2026-12-22"
source_sha256: "dd0e0b1170fe7db9798d9318440e3d65a0d57a753ccf810ad8ddab0df4e43621"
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

Quadruple the chips, and how much faster does training run? Google's Ironwood data gives two answers: scaling from 2,048 to 8,192 chips, the initial FSDP+EP recipe hits **2.65×**, while the official MLPerf run reaches about **2.95×**. The first gets the model running and optimizes kernels and collectives. The second also reschedules compute against communication. That 0.3× gap tells you more than the 8,192-chip headline itself.

- The 1.70-minute score resumes from a prescribed checkpoint and trains to target. Each of the nine submission logs runs 45–47 optimizer steps.
- 8K counts physical chips. Each Ironwood chip carries two chiplets and two TensorCores, so 8,192 chips map to 16,384 JAX devices. With 16,384 global sequences, every device gets one sequence and gradient accumulation is gone.
- Most of FP8's win lands on the network path. In a 512-chip ablation that saved 1.360 seconds, Google attributed about 68% to changes around quantized collectives and about 19% to compute.

[Jump to the appendix: section-by-section guide to Google's five figures and four tables](#original-guide)

## 1. Separate the two experiments

The target is the first C4 validation log-perplexity ≤ 3.6. Training starts from the MLCommons DeepSeek-V3 checkpoint: the original weights first ran 50 iterations to adapt to the routing shift from switching to the Llama 3.1 tokenizer. Each step holds 16,384 × 4,096 = 67,108,864 nominal token slots, so the 45–47 official steps cover roughly 3.020–3.154 billion slots. The official timer wraps training and evaluation; weight restoration, data prep, and allowed pre-clock initialization happen outside the window. [Reference workload](https://github.com/mlcommons/training/tree/master/llm_moe_pretraining/nemo) · [Google build and run guide](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google/benchmarks/deepseekv3_671b/implementations/tpu7x-8x32x32)

| Physical chips | Part 1 Table 2: time to target | Part 1 Figure 1: final tok/s/chip | Part 2: tok/s/chip | Official raw runs (seconds) | Reconstructed score (min) |
|---:|---:|---:|---:|---|---:|
| 2,048 | 406.9 s | 3,736 | 4,997 | 302.702 / 296.207 / 296.811 | 5.03 |
| 4,096 | 249.8 s | 3,084 | 4,790 | 154.820 / 150.905 / 154.868 | 2.62 |
| 8,192 | 153.7 s | 2,501 | 3,689 | 97.504 / 112.828 / 100.507 | 1.70 |

Reconstructing the scoreboard number is straightforward: compute `(run_stop − run_start)/1000` per log to get seconds, drop the fastest and slowest run to keep the median, multiply by the submitted `scaling_factor=1.016304347826087`, and divide by 60. At 8K that gives `100.507 × 1.016304… ÷ 60 ≈ 1.7024` (taking the 100.507 s median after dropping 97.504 and 112.828). The median runs hit the target in 46, 46, and 47 steps. Figure 1 and Table 2 come from internal experiments with their own accounting; pull `run_start` / `run_stop` directly from the raw logs for scoreboard time. [MLPerf scoring rules §§12–13](https://github.com/mlcommons/training_policies/blob/master/training_rules.adoc#12-submission-results) · [2K logs](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google/results/tpu7x-8x16x16/deepseekv3_671b) · [4K logs](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google/results/tpu7x-8x16x32/deepseekv3_671b) · [8K logs](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google/results/tpu7x-8x32x32/deepseekv3_671b)

Check the baseline first when reading strong-scaling efficiency. Part 1 Table 2 anchors at 512 chips, putting 8K at `1,625.5 ÷ (16 × 153.7) ≈ 66.1%`; re-anchoring at 2K gives `406.9 ÷ (4 × 153.7) ≈ 66.2%`. On the official scoreboard using unrounded medians against 2K, 8K lands at `296.811 ÷ (4 × 100.507) ≈ 73.8%` and 4K hits 95.9%. In engineering terms, 8K cuts wall-clock time by roughly 66% while chip-seconds rise to **1.35×** the 2K run. Independently, Part 2 per-chip throughput drops from 4,997 to 3,689—also a 73.8% retention—lifting aggregate throughput from about 10.23M to 30.22M tok/s. Those two percentages happen to match, though one tracks time-to-target and the other tracks throughput.

## 2. Why only EP16 on 8,192 chips?

![Two paths through an MoE layer: FSDP weight prefetch above and EP token distribution, expert compute and combine below]({{ '/assets/en/ironwood-moe-8192-flow.svg' | relative_url }})

Each physical Ironwood chip packs two logical TensorCore devices and 192 GiB of HBM (7.38 TB/s). Chips sit on a 3D torus ICI rated at 1.2 TB/s bidirectional per chip, up to 9,216 chips per pod; all 8,192 chips here stay inside one ICI domain. Google's separate 100 Gb/s/chip DCN spec serves cross-pod traffic, with different directionality and scope from ICI. On-package D2D is an intra-chip link, described in the post as six times faster than a one-dimensional ICI link. [Ironwood specifications](https://docs.cloud.google.com/tpu/docs/tpu7x)

FSDP and EP shard different things. At 8K, EP16 spreads 256 routed experts across 16 logical EP ranks—16 experts per rank. Orthogonal FSDP1024 then shards that group's expert weights and gathers them on demand. `16 × 1,024 = 16,384` equals the logical device count. Pure FSDP shrinks static memory, yet every layer still has to pull in every expert's weights, and too few local tokens push expert GEMMs into HBM-bound territory. Modest EP pools tokens and limits each rank to gathering only its assigned subset of experts. Push EP wider and you save memory at the cost of more cross-domain token exchanges and stalls.

Part 1 also includes an easy-to-miss attention layout shift: the EP axis handles batch parallelism, and at 4K/8K smaller attention weights shard along that narrow axis while replicating across FSDP to avoid latency-dominated tiny gathers. The official 8K Lineage run takes a different layout: its [submission guide](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google/benchmarks/deepseekv3_671b/implementations/tpu7x-8x32x32) puts EP on `(x, core)`, FSDP for routed/shared experts, dense MLPs, and part of the attention projections on `(y,z)`, and smaller sharding on low-rank projections. Matching chip counts and EP/FSDP numbers still leave per-tensor layouts different.

For token routing, this stack picks AllGather + ReduceScatter: broadcast each token once across the EP group (one copy per rank), then duplicate it on each destination rank only for the experts it hits locally. After GMM, multiply each local expert output by its gate weight, form a subtotal by token ID, and let ReduceScatter sum across ranks and return tokens to their owners. Transfer sizes stay regular, keeping routing skew from turning directly into one rank's communication tail, while compute load skew remains. The trade-off is sending broadcasts to non-hit ranks as well. Counting logical recipients, a token hitting 8 experts across at most 8 ranks reaches up to all 16 ranks under EP16 broadcast (actual torus wire bytes depend on topology mapping). Whether this beats destination-routed All-to-All hinges on EP width, hit-rank count, torus mapping, kernel overhead, and hotspots; revisit the math before porting it to large switched EP domains.

## 3. Scaling wall: once GA hits one, more chips mean smaller work

At fixed global batch, one identity rules: **global sequences = physical chips × 2 × PBS × GA**. PBS is sequences per JAX device per microstep; GA is microsteps per optimizer step. From 512 to 1,024 to 2,048 chips, PBS holds at 4 while GA drops 4→2→1—enough local compute sits there to hide weight gathers, and scaling removes microsteps. At 4K and 8K, GA floors out at 1, forcing PBS down to 2 and 1. Local tokens shrink by half or three quarters, while the next layer's weight gather stays roughly the same size.

Google's matched-chip comparisons separate the effects: PBS=2 runs 6–9% slower than PBS=4, and PBS=1 runs 33–35% slower. Conversely, pinning PBS=1 all the way from 512 to 8K still retains 89% linear scaling efficiency. Most of the slowdown comes from small local batches shrinking the work unit rather than longer network distance. Since topology, mapping, and kernel tiles shift across scales as well, the original post leaves each piece un-isolated.

Part 2 pushes past simple chunking. It prefetches the next layer's weights, then staggers two half-batches: MB0 dispatch overlaps MB1 attention, MB1 dispatch overlaps MB0 expert GMM, and the next layer's MB0 attention covers the tail of this layer's MB1 combine. The official 8K run guide specifies two global microbatches of 8,192 sequences; Part 2's diagram draws half a sequence from one device's viewpoint, with attention preserving its sequence dependencies and layout. SparseCores drive weight and token communication while TensorCores handle matmuls, sharing the underlying fabric. In the submitted code, `dsv3_sparse_layers.py` splits the microbatches at the layer-stack entry; inspect that file for the exact collective order. Between the two published recipes, 8K throughput jumps from 2,501 to 3,689 (+47.5%), combining HBM, layout, kernel, and dual-microbatch scheduling changes.

## 4. FP8 pays off on data movement before compute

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

QWAG alone captures **56.0%** of the total saving. Beyond halving forward weight bytes, it switches expert weight-gradient aggregation from AllReduce to ReduceScatter. QTAG plus backward pre-quantization add 161 ms, putting the three at `923/1,360 ≈ 67.9%`. These runs were measured at 512 chips; marginal numbers depend on addition order, and the 762 ms mixes payload reduction with the collective-algorithm switch.

The precision pipeline runs as follows: forward weight shards and tokens convert to E4M3 before transfer, sorting moves FP8, and the up GMM consumes FP8 directly. SwiGLU outputs stay BF16 until quantized inside the down GMM. Backward combine gradients convert to E5M2 before communication, weight-gradient ReduceScatter stays BF16, routing runs in FP32, and the LM head stays BF16. Forward static scaling maps ±224 to E4M3's ±448 (multiply by 2 on quantize, 0.5 on dequantize, saturating outside range). That drops dynamic absmax passes and cross-shard syncs at the cost of clipping risk; Google referenced dynamic ranges and tuned the backward scale per chip count. These formats cover inputs and transfers; internal matmul accumulator precision sits in the kernel implementation.

Google also pins down the EMFU denominator for the timed runs. On [page 11 of the MLPerf v6.1 supplement](https://mlcommons.org/wp-content/uploads/2026/11/MLPerf-Training-v6.1-Supplemental.pdf#page=11), 2,048 / 4,096 / 8,192 chips report **56% / 54% / 42%**, all divided by **BF16 peak**—even though expert and attention-projection matmuls use FP8, core attention uses BF16, and master weights use FP32. Part 2 reports 57% / 55% / 45% across the same scales, and the Part 1 baseline recipe reports 42.8% / 34.9% / 28.9%. Those are three separate reporting series; the public sources leave the gap between the timed runs and Part 2 unexplained.

For a quick sanity check: DeepSeek-V3 lists about 37B active parameters, giving roughly `6 × 37B ≈ 222 GFLOP/token`. At Part 2's 3,689 tok/s/chip, that translates to 17.7% of the 4.614 PFLOP/s FP8 peak, or 35.5% of the 2.307 PFLOP/s BF16 peak. That simplified formula leaves out exact MLA, MTP, LM-head, and mixed-precision accounting; checking HBM MBU or ICI utilization requires per-op FLOPs, physical bytes, and per-axis link traces. [DeepSeek-V3 report](https://arxiv.org/abs/2412.19437) · [Google Part 2](https://developers.googleblog.com/en/benchmarking-moe-training-on-ironwood-part-2-pursuing-peak-performance/)

## 5. Three curves to measure before using this as a supernode blueprint

1. **PBS versus weight prefetch.** Hold GBS, sequence length, numeric recipe, and EP fixed, and sweep equivalent PBS/GA pairs. Split steady-step from first-step timings, logging next-layer weight ready-to-use time, exposed ICI time, and HBM headroom left for prefetch and recomputation.
2. **EP width versus expert batch.** For each EP width, record per-expert token counts, sort bytes, per-hop link traffic, and combine tails. Benchmark AG/RS head-to-head against A2A to see how much token-wait overhead grows as memory sharding gets finer.
3. **Wall time versus resources.** Match the loss target and track chip-hours alongside wall clock, breaking out checkpoint recovery, cross-domain waits, and input jitter. Because these results sit inside one ICI domain, test shared-link contention between weight and token axes before scaling to larger models or cross-pod clusters.

## Appendix: A section-by-section guide to Google's original
{: #original-guide}

This guide stands on its own, walking through Google's sections to show what changed, how the numbers compare, and where each result applies. [Google Part 1](https://developers.googleblog.com/en/benchmarking-moe-training-on-ironwood-part-1-scaling-to-8k-chips/) · [Original cover](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Ironwood_header_banner.original.jpg). All five technical figures and four tables link directly to the source files for checking axes, captions, and details.

### 1. Overview: What did the benchmark measure?

The workload is DeepSeek-V3 671B with MLA, 256 routed experts, and MTP. Google holds the model, data, global batch, and target fixed across 2,048, 4,096, and 8,192 Ironwood chips. One chip peaks at 4,614 TFLOP/s in FP8 with 192 GiB of HBM (7.38 TB/s). A pod fits up to 9,216 chips, keeping all 8,192 inside a single ICI domain.

Keep the two tracks separate from the opening paragraphs: the 1.70-minute time, roughly 56% EMFU at 2K, and about 96% / 74% scaling efficiency from 2K to 4K / 8K belong to the final submission. Most of Part 1 walks through the earlier FSDP+EP baseline, which scaled to 8K with EP ReduceScatter still exposed; the final score layers Part 2's dual-microbatch schedule and other optimizations on top. The 1.70-minute clock resumes from the prescribed checkpoint—see Section 1 above for starting state and raw logs.

### 2. Results: How did per-chip throughput move in one week?

From September 28 to October 5, the run stayed pinned at 16,384 sequences × 4,096 tokens, stopping at the first validation log-perplexity ≤ 3.6. [Figure 1](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image6_7.original.png) plots each scale's best daily per-chip throughput on top, and normalizes each scale to its September 28 score (1×) below. Training-time evaluation is included; Part 2 scheduling came later.

| Chips | September 28 → October 5 (tok/s/chip) | Throughput gain | Final EMFU |
|---:|---:|---:|---:|
| 2,048 | 2,057 → 3,736 | 1.82× (about +82%) | 42.8% |
| 4,096 | 1,971 → 3,084 | 1.56× (about +56%) | 34.9% |
| 8,192 | 1,568 → 2,501 | 1.60× (about +60%) | 28.9% |

Each row tracks same-scale tuning over time. Even after climbing roughly 60%, 8K per-chip throughput still trails the tuned 2K run from the same date.

### 3. Scaling / FSDP + EP recipe: Where do weights and data sit?

Each chip contains two chiplets, each holding one TensorCore, two SparseCores, and 96 GiB of HBM; JAX exposes each TensorCore as one device. On-package D2D runs six times faster than a one-dimensional ICI link. The inter-chip 3D torus ICI is rated at 1.2 TB/s bidirectional per chip, paired with 100 Gb/s/chip of DCN. The entire training slice stays inside ICI.

Batch sizing obeys **chips × 2 × PBS × GA = 16,384**. The team swept feasible PBS values of 1, 2, and 4 from 512 to 8,192 chips; [Table 1](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Table_1_updated.original.png) records the selected setups:

| Chips | PBS / GA | Chip topology | EP / FSDP | Part 1 time | Scaling vs. 512 | Chip-seconds |
|---:|---:|---:|---:|---:|---:|---:|
| 512 | 4 / 4 | 4×8×16 | 8 / 128 | 1,625.5 s | 100% | 1.00× |
| 1,024 | 4 / 2 | 4×16×16 | 8 / 256 | 840.9 s | 97% | 1.03× |
| 2,048 | 4 / 1 | 4×16×32 | 8 / 512 | 406.9 s | 100% | 1.00× |
| 4,096 | 2 / 1 | 4×32×32 | 8 / 1,024 | 249.8 s | 81% | 1.23× |
| 8,192 | 1 / 1 | 8×32×32 | 16 / 1,024 | 153.7 s | 66% | 1.51× |

The first four columns come from Table 1; timing and efficiency come from [Table 2](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Table_2_updated.original.png). The 2K and 4K topologies reflect Part 1 sweeps; the official submissions switched to 8×16×16 and 8×16×32.

Why this split works: pure FSDP struggles to divide many weight dimensions cleanly across 16,384 devices at 8K, still gathers all 256 experts per layer, and leaves too few tokens per device so small GEMMs stall on HBM. EP8 / EP16 assigns 32 / 16 experts per rank, pools tokens inside the group, and lets FSDP gather only that group's expert weights. For these shapes the authors skipped TP and PP: slicing 2,048-wide experts narrower hurts arithmetic intensity, and PP bubbles outweighed communication savings on this workload.

Keep the three execution paths distinct:

- **Training attention:** The EP axis carries batch parallelism. Once 4K / 8K hits FSDP1024, sharding tiny attention weights turns into latency-bound gathers, so Part 1 shards low-rank Q, low-rank KV, embedding, and similar small weights along the narrow EP axis and replicates them across FSDP.
- **Training MoE:** AllGather tokens across the EP group, duplicate locally for hit experts, compute weighted subtotals, and ReduceScatter back to owners. On a small EP ring, payload volume stays steady under skewed routing while compute load skews. Token traffic runs separately from FSDP weight movement.
- **Evaluation:** Only 1,024 validation sequences exist, fewer than logical devices. Outside MoE, the EP axis flips to context parallelism and splits individual sequences.

### 4. Strong scaling: Why does the curve bend at 2,048?

[Figure 2](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image2_6.original.png) is log-log (chips against end-to-end seconds), with a dashed ideal line drawn from the fastest 512-chip PBS4 point. Linear fits of whole-run time against GA give:

| PBS | Predicted end-to-end time (s) |
|---:|---:|
| 4 | 14.6 + 404.2 × GA |
| 2 | 29.8 + 213.4 × GA |
| 1 | 24.6 + 135.7 × GA |

All three fits clear R² > 0.999. The 15–30 s intercept captures the part of the entire run that stays flat as GA scales. Between 512 and 2,048, scaling removes microsteps: doubling chips at fixed PBS gives 1.93–2.07× speedup, and the fastest PBS4 points keep 97–100% efficiency relative to 512. Past 2K, GA floors at 1 and PBS drops 4→2→1. At matched chip counts, PBS2 runs 6–9% slower than PBS4 and PBS1 trails by 33–35%; pinning PBS1 from 512 all the way to 8,192 keeps 89% efficiency. That cross-check roughly sizes the small-batch penalty, leaving individual topology, network, and kernel shares un-split.

### 5. Optimization: How did they pick the next target?

Google computes ideal floor times for each path from matrix compute, HBM, and ICI ceilings, then profiles actual steps. Priorities go to paths furthest from their own floor that also occupy real end-to-end time. The next five sections trim redundant kernel work, precision bytes, transient buffers, recomputation and tiles, and cold-start data and compile costs.

### 6. Kernel optimization: Move fewer dead rows and skip masked tiles

- **GMM v2:** The older ragged dot tiled on a uniform global row grid; tiles straddling an expert boundary loaded and computed both sides before masking invalid entries. The new kernel starts tiles at each expert's first valid row and sizes DMA and GEMM strictly to active rows, gaining about **+10%** end-to-end.
- **Splash Attention:** With sequence length 4,096 and a 2,048 forward tile, roughly **one third** of visited QK work on the causal diagonal falls in the mask. Splitting diagonal tiles into **4×4** subtiles and skipping empty ones cuts remaining waste to around **11%**. Because C4 here is EOS-concatenated into one segment, dropping segment IDs saves vector ops; document-isolated packing still requires segment masks.
- **Ragged sort / unsort:** [Figure 3](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image7_5.original.png) walks through two shards, four experts, six tokens, and Top-2 routing. Both shards see six tokens; valid sorted spans take **7 rows / 5 rows** inside nine-row buffers, leaving **2 / 4 padding rows**. A full-length permutation moves roughly EP× extra data (8× or 16× at the large scales here). Runtime expert offsets let the new kernel move only active rows. On return, weighted local sums accumulate by token ID before ReduceScatter sums across shards. Gather and Gather-Reduce are transposes, swapping roles in the backward pass.

### 7. FP8 quantization: Where did the 31% saving actually land?

[Figure 4](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image8_6.original.png) stacks changes one by one at **512 chips, PBS1, GA1, EP16, FSDP64**—a different global batch from the main sweep. Peak throughput is 4,614 TFLOP/s FP8 versus 2,307 BF16; FP8 halves payload bytes for identical shapes while launch and quantization costs stay.

| Addition order | Extra time saved | Reduction vs. previous setup |
|---|---:|---:|
| FP8 dot and GMM | 0.205 s | 4.7% |
| Quantized weight AllGather | 0.762 s | 18.3% |
| Flat FSDP weight layout | 0.059 s | 1.7% |
| Quantized token AllGather | 0.114 s | 3.4% |
| Fixed backward scale | 0.123 s | 3.8% |
| Pre-quantization before backward transfer | 0.047 s | 1.5% |
| FP8 Splash Attention | 0.050 s | 1.6% |

Step time falls from **4.375 to 3.015 s** (about 31%); Google splits total savings into 68% communication, 19% compute, and 13% scaling/layout. QWAG also moved the expert weight-gradient path from AllReduce to ReduceScatter, so its 0.762 s bundles payload savings with that algorithm switch. Each row's percentage measures against the preceding setup, making raw second savings easier to read across rows.

[Figure 5](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image4_7.original.png) traces the formats end to end: forward weights and tokens cast to E4M3 locally before traveling over FSDP and EP. Ragged sort preserves FP8 and feeds the up GMM directly. SwiGLU outputs BF16, which the down GMM quantizes inside the kernel. Backward combine gradients cast to E5M2 prior to AllGather and reordering, while weight-gradient ReduceScatter stays BF16. Static forward per-tensor scales map ±224 to ±448, and fixed backward scales are calibrated by chip count—dropping per-step cross-shard absmax syncs while requiring eyes on drift and clipping. Routing and gate logits stay FP32 and the LM head stays BF16. [Table 3](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Table_3_updated.original.png) extends that input-and-transfer format table to QK Splash, QKV/output projections, dense MLP, routed/shared experts, and MTP.

### 8. Chunking strategy: Keep every token without reserving worst-case HBM permanently

Chunk sequences into N slices and run each slice through AllGather→Top-K→sort→GMM→unsort→ReduceScatter. Scratch memory shrinks to one slice while one slice's communication overlaps another's compute. Gathering T tokens across the group needs roughly **T × Top-K ÷ EP** rows per rank under balanced routing; extreme skew can send almost every copy to one rank, needing **EP×** space (8× or 16× at these two EP widths).

Google sizes buffers between the extremes and catches overflows with zero dropped tokens. In [Table 4](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Table_4_updated.original.png), **step replay** discards the failed attempt's state and reruns the whole step at worst-case capacity (compiled on demand), fitting rare overflows. **Layer fallback** reads Top-K routing counts and flips only the overflowing layer onto a precompiled chunked dropless path—better for frequent overflows, at the cost of larger worst-case buffers.

### 9. Tuning: Trade spare HBM to skip selected recomputation

With full rematerialization, 2K / PBS4 already sits near **90% HBM**. At 4K / 8K, the custom policy spends spare headroom to hold selected activations: decoder-layer inputs, low-rank and full MLA Q/K/V projections, attention outputs with log-sum-exp plus output projections, and Top-K IDs, sort indices, and per-expert row counts. Backward reuses those tensors instead of recomputing them.

At larger scale, up-GMM tiles shrink from **512 to 256 rows** forward and **1,024 to 512 rows** for weight gradients. At 8K evaluation, where sequences are split, attention blocks tighten from **512 to 256 tokens**. These settings are tuned specifically to those tensor shapes.

### 10. Warm-up: Why did the first step cost about 51 seconds more?

The initial 8K first step took roughly **55 s** versus **4 s** steady state. On the data side, TFDS shards files across hosts before seeded shuffling, causing some hosts to read discarded records; bumping shards from **2,048 to 16,384 files** aligns them with 8K logical devices. On the compile side, both training and evaluation precompile and run one synthetic-input warmup step without touching real data. Cold startup sits outside the MLPerf timer, so budget it separately in production capacity plans.

### 11. Summary: Five lessons and one open bottleneck

Five practical rules emerge: pair complementary weight and expert sharding; quantize the true bottleneck first; keep large PBS when memory allows and fill the global batch with GA; redesign communication overlap once GA hits 1; and handle dropless routing with low-frequency fallbacks rather than permanent worst-case allocations. Part 1 lifted per-chip throughput 1.56–1.82× across the three scales while leaving **EP ReduceScatter** exposed at 8K—the exact tail Part 2 goes after with dual microbatches and cross-layer scheduling.

### 12. Reproduce it yourself / Acknowledgements: Which code should I start with?

To reproduce Part 1, pick the 2K / 4K / 8K config from the [pinned MaxText recipe](https://github.com/AI-Hypercomputer/maxtext/tree/32eb86f05e50557f844c18433c9bcf44a47cf8ce/benchmarks/deepseek3_671b_tpu7x). To verify the scoreboard, go to the [MLPerf v6.1 Google submission](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google). Align recipe, topology, validation threshold, and timing window before comparing throughput. Google closes by thanking the kernel, model, data, systems, and collaborating engineers; the full list appears in the original post.
