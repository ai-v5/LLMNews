---
title: "NVIDIA Rubin in Low Precision: Measured FP8 Training, FP4 Inference and the Limits of 50 PFLOPS"
date: 2026-11-18T17:50:00+08:00
summary: "Dense and sparse peaks, measured SM107 kernels, model quality and MLPerf system results answer different questions. FP8 training and FP4 inference have strong evidence. Training a large model from scratch in FP4 still lacks a matched-quality Rubin comparison."
section: explainer
label: "Chips and training/inference systems"
tags: [NVIDIA, Rubin, FP8, FP4, NVFP4, MLPerf, Low precision]
demo: false
permalink: /en/2026/11/18/nvidia-rubin-fp8-fp4-evidence/v1/
translated_on: "2026-12-03"
source_sha256: 82746649e307dbd900974f0c47769b56d54688d28382a5dec90e6ed3858e5053
layout: post
lang: en
version_of: /en/2026/11/18/nvidia-rubin-fp8-fp4-evidence/
alternate: /2026/11/18/nvidia-rubin-fp8-fp4-evidence/v1/
---

**Rubin has shown that FP8 can accelerate thousand-GPU training and FP4 can help real inference stacks. What remains unproven is the net speedup at equal quality from switching the same large MoE training run on Rubin from MXFP8 to NVFP4.** Peak rates, kernel A/B tests, quality and end-to-end results answer distinct questions. The review covers publicly verifiable material through November 18, 2026.

## 1. What R200, VR200 and 50 PFLOPS refer to

NVIDIA’s formal specification calls the device a **Rubin GPU**. Its benchmark table explicitly uses **VR200-288GB**. Deployment provider [Verda](https://verda.com/blog/nvidia-vr200-r200-early-deployments) uses R200 for an HGX Rubin NVL8 deployment in its headline and VR200 NVL72 for the Vera Rubin rack. Check the actual systems before assigning separate chip-level times to train to those abbreviations. Rubin’s CUDA compute capability is **10.7 / SM107**, distinct from SM110. Each GPU package has two compute dies. A Vera Rubin Superchip has two GPUs and one CPU. NVL72 has 72 GPUs and 36 CPUs. Each column below is per GPU in an NVL72 system, rather than per die or Superchip.

| Official peak rate / bandwidth per GPU | GB200 NVL72 | GB300 NVL72 | Vera Rubin NVL72 | Rubin / GB300 |
|:--|--:|--:|--:|--:|
| Dense FP8/FP6, PFLOPS | 5 | 5 | 17.5 | 3.50× |
| Dense FP4, PFLOPS | 10 | 15 | 35 (official training figure) | 2.33× |
| Sparse FP4, PFLOPS | 20 | 20 | 50 (official inference figure) | 2.50× |
| Dense BF16/FP16, PFLOPS | 2.5 | 2.5 | 4 | 1.60× |
| HBM capacity | 186 GB (current specification page) | 288 GB | 288 GB | 1.00× |
| HBM bandwidth | 8 TB/s | 8 TB/s | 19.2 TB/s | 2.40× |
| Aggregate bidirectional NVLink bandwidth | 1.8 TB/s | 1.8 TB/s | 3.0 TB/s | 1.67× |

Sources: [Rubin NVL72 specifications and footnotes](https://www.nvidia.com/en-us/data-center/vera-rubin-nvl72/), [GB200 NVL72](https://www.nvidia.com/en-us/data-center/gb200-nvl72/), [GB300 NVL72](https://www.nvidia.com/en-us/data-center/gb300-nvl72/), [Blackwell Ultra datasheet](https://resources.nvidia.com/en-us-gpu-resources/blackwell-ultra-datasheet). Rack-level Rubin figures of 3600/2520/1260 PFLOPS correspond to sparse FP4, dense FP4 and dense FP8/FP6 respectively. **Halving 50 does not give dense FP4 throughput, and 50÷17.5 does not measure the gain from quantizing FP8 to FP4.** Using the dense entries, the FP4/FP8 peak ratio is 2.00× for Rubin and 3.00× for GB300. FP8 sees the largest generational increase. The official specification groups FP8/FP6 and makes no individual peak guarantee for every FP8 recipe, scale and GEMM shape.

Bandwidth figures also need a platform and version. The **current Rubin NVL72 product page lists 19.2/3.0 TB/s**. An older architecture article and some single-GPU columns on the [HGX page](https://www.nvidia.com/en-us/data-center/hgx/) still show 22/3.6. Budget capacity and performance from the selected system. Likewise, rack MaxP, MaxQ and MaxLPS are separate operating configurations, distinct from GPU TDP or measured power. GB200 capacity here is half the current page’s 372 GB for two GPUs. If a device is labeled 192 GB, consult the exact SKU and runtime-available capacity.

## 2. Which parts of the computation change?

| Public format/path | Values and scaling | Performance implications |
|:--|:--|:--|
| FP8 E4M3 / E5M2 | E4M3 has one more mantissa bit. E5M2 has a wider exponent range. Record tensor or block scaling separately. | Both use 8-bit inputs. Training can choose differently for forward and backward. Equal width guarantees neither accuracy nor throughput. |
| MXFP8 / MXFP4 | OCP MX shares an E8M0 scale among 32 elements. FP4 elements use E2M1. | Approximately 8.25 bits/element for MXFP8 and 4.25 for MXFP4, excluding padding, extra metadata and unquantized modules. |
| NVFP4 (standard E4M3 recipe) | E2M1 data, a local E4M3 scale per 16 elements and additional tensor-level scaling. | About 4.5 bits/element plus tensor scales and alignment. Smaller blocks and finer local scales reduce some outlier loss. Rounding error remains. |
| W4A8 / W4A4 / W4A16 | Denotes weight and activation width, respectively. Record KV, accumulators and outputs separately. | W4A8 can use native mixed MMA. W4A16 may unpack or dequantize first, so the W4A4 peak does not apply. |

Format references: [OCP MX specification](https://www.opencompute.org/documents/ocp-microscaling-formats-mx-v1-0-spec-final-pdf), [Transformer Engine NVFP4](https://docs.nvidia.com/deeplearning/transformer-engine/features/low_precision_training/nvfp4/nvfp4.html). Check the actual kernel. For example, CUTLASS SM107 FP4 tests include FP32 accumulation. Other variants or training graphs can use different strategies.

The [NVIDIA architecture description](https://developer.nvidia.com/blog/inside-nvidia-rubin-gpu-architecture-powering-the-era-of-agentic-ai/) and [PTX ISA](https://docs.nvidia.com/cuda/parallel-thread-execution/index.html) document three more specific Rubin changes:

- **Wider K-dimension MMA.** Supported paths process more K elements per instruction. Benefits can come from issue, movement and loop overhead as well as peak TFLOPS.
- **The 3-bit LUT stores indices.** This is distinct from general FP3 arithmetic. The `.decompress::lut::b` form of `tcgen05.mma` restores operand B to E4M3 using an on-chip LUT. PTX restricts B’s type, layout and architecture target. The vendor’s claim of near-MXFP8 accuracy does not guarantee quality across every model and layer. Certain NVFP4 instructions also support UE5M3 scaling, separate from the conventional E4M3 recipe and LUT compression.
- **Attention intermediates can be sparse.** The architecture example computes dense QK, compresses intermediates to 2:4, then performs the corresponding softmax and sparse PV. FP4 does not automatically confer sparsity. Dynamic compression has potential accuracy and execution costs.

## 3. Kernels measured on SM107

| Original measurement | Conditions | Measured change | What it establishes |
|:--|:--|:--|:--|
| vLLM MegaMoE | DeepSeek-V4.1-Flash. Older MMA path vs SM107 K64 MXFP8×MXFP4 on the same Rubin, ≥8K tokens per rank | Throughput **+8–11%** | Native mixed MMA and packed layout help large token batches. |
| vLLM routed GEMM | Low-batch routed-expert GEMM on the same Rubin | **About 12% faster** | Small batches can benefit too. Other shapes need testing. |
| vLLM query up-projection | `[M,1280]×[1280,32768]`, M=4K–32K. Older cuDNN kernel replaced by FlashInfer CuTe DSL SM107 K64 path | Kernel **13–18% faster**. DEP2 step time **1.1–1.7% lower** at 16K–32K | Shows how little of a local gain reaches the step. Both library and kernel changed, precluding a single-variable microarchitecture comparison. |
| vLLM decode MQA logits | K128 FP4 MMA and a 6-token query tile enabled together | **15–22% faster** | Joint gain from instruction and tile. FP4 alone was not isolated. |
| cuDNN FROST gated attention block | Rubin 212 SMs, B=1, d_model=4096, Q/KV heads=32/2, head dim=256. Fused paths compared at the same causal shape | 4K: MXFP8 **4.75×**, MXFP4 weights **4.84×**, MXFP4 weights + NVFP4 O **4.87×**. At 32K: **3.39×/3.41×/3.47×** | All three use the same BF16 PyTorch chain as baseline. FP4 is not 4.87× native FP8. Switching just the weights to MXFP4 at 4K improves the fused block about **1.9%**. Some long-sequence differences fall within control variation. Long shapes also experience power throttling. At 32K noncausal, the two fused NVFP4 O modes were 11–12% slower than their respective unfused versions. Enable selectively. |

Sources: [vLLM forward profiling with real weights and tokens](https://vllm.ai/blog/2026-11-12-deepseek-v41-flash-vera-rubin) and [cuDNN Gated Attention Block](https://docs.nvidia.com/cudnn/fe-oss-apis/gated_attention_block/). The cuDNN block includes projection, normalization, RoPE, SDPA, gating and output projection. FP4 changes only some stages of a workload much broader than a bare GEMM. The vLLM instruction A/B tests likewise do not isolate the hardware change from GB300 to Rubin.

[CUTLASS 4.8](https://docs.nvidia.com/cutlass/4.8.0/overview.html) includes SM107 dense FP8 and block-scaled FP8/FP4 tests and CuTe examples, while Rubin’s new interfaces remain in preview. **Public evidence supports specific kernels, shapes and software versions. It does not provide a general SM107 FP8/FP4 GEMM utilization rate or establish that every FP4 operator runs 2.33× faster than on GB300.** Missing measurements include a cross-chip large-matrix sweep at fixed M/N/K, scale, accumulator type, clock and power cap, and a small-M grouped GEMM sweep with real expert-load distributions.

## 4. Training: the strongest Rubin evidence is FP8, while the best-tested FP4 recipes come mainly from Blackwell

| Evidence | Scale, precision and comparison | Interpretation |
|:--|:--|:--|
| **Rubin hardware, MLPerf Training v6.1** | DeepSeek-V3 671B, 1024 GPUs. GB200 **12.360 min**, GB300 **8.033 min**, Rubin **4.142 min**. Rubin used **MXFP8**, explicitly enabling FP8 attention and parameter gather, with no NVFP4. | The **1.94×** time-to-target advantage over GB300 is a verifiable system result. Hardware, software and parallel implementation changed, so Tensor Cores account for only part of the comparison. |
| **Rubin hardware, MLPerf RL** | 1024-GPU vLLM path. GB300 **13.78 min**, Rubin **10.94 min**. The Rubin actor uses MXFP8 only in routed-expert linear layers. Rollout keeps several modules at higher precision. | RL system time to benchmark target. It measures neither full FP8 nor FP4, and gives neither decode throughput nor actor MFU. |
| **NVIDIA, 12B hybrid, 10T tokens** | Low-precision pretraining with NVFP4 vs FP8. MMLU-Pro **62.58 vs 62.62**, evaluated at high precision. | Demonstrates long-run convergence with the recipe. It establishes neither all-layer FP4 nor quantized deployment accuracy or Rubin speed. |
| **NVIDIA, 8B, 1T tokens, Blackwell** | B200 accuracy experiment: MMLU **45.64 / 45.98** (NVFP4 / BF16), both evaluated in BF16. A separate GB200 throughput test achieved **1165/1540/1850 TFLOPS/GPU** for BF16/MXFP8/NVFP4. | NVFP4 was **1.20×** MXFP8 and **1.59×** BF16. It used a larger microbatch and retained BF16 in late layers. More than dtype changed. |
| **Thinking Machines, Inkling 2 Small, GB300** | 594B total / 17B active. MoE forward uses NVFP4, gradients mainly MXFP8, with roughly the final sixth of layers in higher precision. Against all-MXFP8 MoE the authors report **8% faster pretraining, 20% faster RL**, with about a **2%** compute-efficiency cost at equal pretraining loss. | A working mixed recipe for a large model. The authors say full NVFP4 degraded quality too much. This is separate from a matched Rubin comparison, and the 3× GB300 FP4/FP8 peak ratio is not a system speedup. |

Training sources: [original MLCommons v6.1 submissions](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7), [Rubin DS-V3 precision configuration](https://github.com/mlcommons/training_results_v6.1/blob/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA/benchmarks/deepseekv3_671b/implementations/hecate_ngpu1024_ngc26.09_nemo_cudnnv9.26.1/config_common_mxfp8.sh), [Qwen actor precision configuration](https://github.com/mlcommons/training_results_v6.1/blob/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA/benchmarks/qwen35_397b_grpo/implementations/hecate_ngpu1024_nemo_rl_vllm/conf/te_routed_mxfp8_fwd_bwd.yaml), [NVIDIA v6.1 report](https://developer.nvidia.com/blog/nvidia-vera-rubin-nvl72-achieves-up-to-2x-blackwell-ultra-performance-in-mlperf-training-v6-1/), [12B paper](https://arxiv.org/abs/2509.25149), [8B experiment](https://developer.nvidia.com/blog/using-nvfp4-low-precision-model-training-for-higher-throughput-without-losing-accuracy/), [Inkling numerical recipe](https://thinkingmachines.ai/blog/end-to-end-4-bit-training/).

NVFP4 training usually means selectively lowering precision for GEMMs, activations or communication. Master weights, accumulation and optimizer states need not be 4-bit. Small-block scaling, Hadamard transforms, 2D weight scaling, stochastic gradient rounding and higher-precision fallbacks each have costs. **Prioritize GPU-hours to equal quality under the same evaluation precision over throughput at equal token counts.** Our earlier [thousand-GPU MLPerf analysis](https://ai-v5.github.io/LLMNews/en/2026/11/17/mlperf-61-deepseek-mfu-qwen-rl/) normalized against FP8 peaks and found nominal MFU of about 17.8% for Rubin and 31.7% for GB300. Rubin still leads in absolute throughput. Useful throughput rose about 1.96× while FP8 peak rose 3.50×, and mixed operators and communication still take time.

## 5. A revealing FP4 inference ablation: compare FP8 and FP4 MLA on the same Rubin at the same budget

[NVIDIA’s NVFP4-MLA paper, v1](https://arxiv.org/html/2611.18972v1) offers a more direct comparison than a cross-generation leaderboard. On the same Rubin platform and TensorRT-LLM runtime, it compares the specified FP8 MLA with residual-compensated NVFP4 MLA. Beyond KV compression followed by FP8 dequantization, 16×16 blocks for NoPE latents let QK and PV share low-precision data and scales. An NVFP4 residual handles RoPE outlier channels. Online quantization of Q and softmax scores puts both BMMs on native FP4.

| Metric | DeepSeek-R1 | Kimi-K3 |
|:--|--:|--:|
| Nine-task mean: BF16 MLA → direct NVFP4 MLA → compensated version | 59.80 → **54.09** → **59.82** | 80.27 → **63.79** → **80.28** |
| Stored MLA KV: compression relative to FP8 MLA | **1.60×** | **1.52×** |
| Single-GPU attention kernel: maximum speedup over FP8 MLA | **2.82×** | **2.71×** |
| AgentX at equal KV capacity: p90 TTFT at representative concurrency | 48 sessions: **108 → 30.9 s** | 128 sessions: **11.0 → 5.24 s** |

Three conclusions follow:

1. **FP4 does not preserve accuracy by default.** Uncompensated Kimi-K3 lost about 16.5 percentage points on the nine-task mean. Compensation restored the average, leaving individual long-context tasks and tool success to verify. Kimi-K3 retained FP8 in two MLA layers. The 1.52× applies only to MLA KV, **excluding recurrent state from 69 KDA layers**. The model here is distinct from Kimi K3.1 Pro.
2. **A kernel maximum differs from a system speedup.** On the same Rubin, attention-kernel gains vary with KV length, batch, split-KV and MTP. Bandwidth, tiles and data paths change alongside arithmetic width, so 2.82× is consistent with a 2× dense peak ratio. In the paper, DeepSeek-R1 MTP=3 raises FP8 MLA arithmetic intensity from 484 to 1934 FLOP/B, above the 911 FLOP/B ridge point calculated from 17.5 PFLOPS / 19.2 TB/s. This explains why simply storing KV more compactly while still using FP8 MMA is insufficient here.
3. **The large TTFT drop comes from avoiding repeated prefill.** Both groups receive the same KV capacity, allowing FP4 to retain more history. At the representative DeepSeek-R1 point, prefix hit rate rises from **77.0% to 87.1%**. This is a gain under cache pressure. It cannot imply a 3.5× faster single-token operator or transfer to workloads whose caches already fit. This is an author-run experiment, separate from an MLCommons-certified precision ablation.

Inspect reduced weight precision in the same way. In [NVIDIA Model Optimizer’s Qwen3.6-35B-A3B experiment](https://nvidia.github.io/Model-Optimizer/announcements/20260916-qwen36-w4a4-qad.html), W4A16 with dequantization was slower than BF16 for 10 of 12 shapes. Native W4A4 FP4 was faster on nine, reaching 1.30×. On MMMU-Pro the same case scored **74.6** for BF16, **73.4** for PTQ and **73.9** after 500 QAD steps. After QAD, average SciCode output length grew about 91% with no change in score. This does not compare Rubin hardware, but it illustrates a deployment pitfall: **smaller weight files, faster kernels and lower cost to finish the same task require separate evidence.**

## 6. Whole systems: what can a 72-GPU comparison establish?

The table compares NVIDIA submissions with equal GPU counts in MLPerf Inference v6.1 Closed. Rubin is a Preview entry. Figures are rounded from the [original GB300 logs](https://github.com/mlcommons/inference_results_v6.1/tree/main/closed/NVIDIA/results/GB300-NVL72_GB300-288GB_aarch64x72_TRT) and [original Rubin logs](https://github.com/mlcommons/inference_results_v6.1/tree/main/closed/NVIDIA/results/VR200-NVL72_GR200-288GB_aarch64x72_TRT_preview).

| Scenario | Unit | GB300 NVL72 | Vera Rubin NVL72 | Ratio |
|:--|:--|--:|--:|--:|
| DeepSeek-R1 Offline | output tok/s | 679,740 | 1,183,327 | **1.74×** |
| DeepSeek-R1 Server | output tok/s | 596,944 | 1,175,890 | **1.97×** |
| DeepSeek-R1 Interactive | output tok/s | 253,506 | 652,750 | **2.57×** |
| Qwen3-VL-235B Offline | samples/s | 1,305.0 | 2,392.7 | **1.83×** |
| Qwen3-VL-235B Server | queries/s | 1,210.5 | 2,323.3 | **1.92×** |
| Qwen3-VL-235B Interactive | queries/s | 349.3 | 1,306.6 | **3.74×** |

Both R1 generations declare FP4 weights. The [Rubin R1 configuration notes](https://github.com/mlcommons/inference_results_v6.1/blob/main/closed/NVIDIA/src/configs/VR200-NVL72_VR200-288GB_aarch64x72_TRT/deepseek-r1/README.md) point to an NVFP4 checkpoint, disaggregated P/D and disabled prefix reuse. They omit complete server engine/scheduler settings and cannot establish precision for each kernel or KV. Both Qwen generations point to a checkpoint explicitly named NVFP4 and FP8-KV, while a coarse measurements field says BF16. Neither establishes a single precision for the entire graph. This table establishes **generational performance of low-precision inference systems**. The experiment does not isolate a switch from GB300 FP8 to Rubin FP4.

**The 58× and 10× claims do not generalize to everyday workloads.** vLLM’s [AgentX 58×](https://vllm.ai/blog/2026-11-12-deepseek-v41-flash-vera-rubin) is a system operating point compared at a specified interaction speed. Throughput counts cached input, uncached input and output. In the more detailed [MLPerf Endpoints comparison](https://developer.nvidia.com/blog/nvidia-vera-rubin-nvl72-leads-agentic-inference-performance-on-mlperf-endpoints-v1-0/), Kimi K3 achieves about 11.1× TPS per provisioned kW at a minimum of 50 tok/s/user, but concurrency is 1024 vs 48 and GPU count 32 vs 48. At fixed concurrency 1024, interaction rates are about 50.4 vs 16.8 tok/s/user, and the TPS/provisioned-kW ratio is about **1.77×**. The Rubin Endpoints points are provisional and the GB300 baseline verified. Provisioned power differs from a meter reading. **Align quality, SLO, context and counting units before comparing resources required to complete tasks.**

## 7. Competitive assessment and acceptance tests

**Against GB300,** Rubin’s advantage extends beyond a higher 4-bit number. The largest well-established training gain comes from the overall MXFP8 path. In inference, FP4 combines with faster HBM/interconnect, layouts, sparsity, fusion and KV capacity to determine usable throughput. Common mistakes are to read **35 PFLOPS** as actual FP4 full-graph compute, **50 PFLOPS** as general dense throughput, or equal FP4 accuracy as evidence that throughput multipliers transfer.

**Against contemporary AMD hardware,** the [official MI455X specifications](https://www.amd.com/en/products/accelerators/instinct/mi400/mi455x.html) list **40.3 PFLOPS** MXFP4, **20.1 PFLOPS** MXFP8, 432 GB HBM4 and 23.3 TB/s. Comparing its dense MXFP4 with Rubin’s sparse 50 PF NVFP4 would mix conventions. AMD internally measured DeepSeek-R1 Offline at **21,333 output tok/s/GPU**, about 30% above the **16,435 tok/s/GPU** derived from Rubin’s 72-GPU submission. [AMD’s original disclosure and footnotes](https://newsroom.amd.com/news/amd-advances-instinct-mi400-series-ai-scientific-computing/) identify this as an internal vendor test configured for MLPerf Offline against a published NVIDIA entry, separate from an official head-to-head in the same round under identical conditions. Peaks or one NVIDIA leaderboard do not show Rubin leading every low-precision scenario per GPU. Better evidence establishes delivered performance across several traceable software stacks and workloads.

For selection, run the inexpensive checks first, then decide whether to expand testing:

- **Hardware/operators.** Fix three shape groups: dense, grouped and low-M decode. Record W/A/scale/accumulator/output, sparsity, observed clocks, power limit and single-/cross-die memory layout. Measure quantization, reordering, GEMM and EP communication separately. Distinguish useful FLOPs from executed FLOPs so padding and recomputation do not inflate useful throughput.
- **Training.** Run three baselines on the same Rubin software: BF16, MXFP8, and NVFP4 forward plus MXFP8 backward. Inspect layerwise loss, gradients and routing tails before multiseed matched-quality comparisons. Record tokens/s, GPU·h to target loss/capability, low-precision coverage, communication bytes and failed reruns. For RL, separate rollout, actor and evaluation wall times.
- **Inference.** Fix model version, dataset, concurrency, context, P/D ratio and power mode. Test at least an FP8 baseline, W4 only and W4A4/native FP4 attention. Prioritize output tok/s, p90 TTFT, p99 TPOT, prefix hit rate and measured joules/successful task. Report cached-input TPS separately. Exclude points failing quality thresholds from the Pareto curve.

**Overall: FP8 training is a strong current baseline. FP4 inference has strong competitive evidence for calibrated models using native kernels. Large-scale FP4 training merits testing, but Rubin’s 35 PFLOPS cannot yet support an equal-quality delivery commitment.** The most valuable next public result would use the same MoE and training recipe on Rubin, changing precision alone and disclosing both time to target quality and the fraction of operators falling back.
