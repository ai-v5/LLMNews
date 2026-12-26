---
title: "NVIDIA Rubin in Low Precision: FP8 Training, FP4 Inference, and the Real Limits of 50 PFLOPS"
date: 2026-11-18T17:50:00+08:00
summary: "A breakdown of Rubin's dense and sparse peaks, measured SM107 kernels, model quality, and MLPerf system results. FP8 training and FP4 inference have solid evidence; training large models from scratch in FP4 still lacks a matched-quality Rubin comparison."
last_modified_at: "2026-12-22"
section: explainer
label: "Chips and training/inference systems"
tags: [NVIDIA, Rubin, FP8, FP4, NVFP4, MLPerf, Low precision]
demo: false
permalink: /en/2026/11/18/nvidia-rubin-fp8-fp4-evidence/
translated_on: "2026-12-22"
source_sha256: "1e0e89d3c8b432c81575496b580ba2304700eb74725257a6d47b9f9f2aa25846"
---

Rubin has already proved two things: MXFP8 speeds up thousand-GPU training significantly, and FP4 delivers real gains inside production inference stacks. The open question is how much net speedup a large MoE training run actually earns at equal quality when you switch from MXFP8 to NVFP4 on Rubin itself.

Peak specs, kernel A/Bs, quality ablations, and full-system benchmarks each answer one question. Here is how they stack up layer by layer.

## 1. What R200, VR200, and 50 PFLOPS actually mean

NVIDIA's formal specification calls the part the Rubin GPU; its benchmark table specifies VR200-288GB. Deployment provider [Verda](https://verda.com/blog/nvidia-vr200-r200-early-deployments) uses R200 in its headline for HGX Rubin NVL8 and VR200 NVL72 for the Vera Rubin rack. Check the deployed system configuration before assigning two separate chip-level Time-to-Train figures based on abbreviations.

Rubin's CUDA compute capability is 10.7 / SM107 (watch out for the common SM110 mix-up). Each Rubin GPU package holds two compute dies; a Vera Rubin Superchip pairs 2 GPUs with 1 CPU, and an NVL72 rack houses 72 GPUs and 36 CPUs. Every column below is per GPU inside an NVL72 rack.

| Official peak rate / bandwidth per GPU | GB200 NVL72 | GB300 NVL72 | Vera Rubin NVL72 | Rubin / GB300 |
|:--|--:|--:|--:|--:|
| Dense FP8/FP6, PFLOPS | 5 | 5 | 17.5 | 3.50× |
| Dense FP4, PFLOPS | 10 | 15 | 35 (official training) | 2.33× |
| Sparse FP4, PFLOPS | 20 | 20 | 50 (official inference) | 2.50× |
| Dense BF16/FP16, PFLOPS | 2.5 | 2.5 | 4 | 1.60× |
| HBM capacity | 186 GB (current spec page) | 288 GB | 288 GB | 1.00× |
| HBM bandwidth | 8 TB/s | 8 TB/s | 19.2 TB/s | 2.40× |
| Aggregate bidirectional NVLink bandwidth | 1.8 TB/s | 1.8 TB/s | 3.0 TB/s | 1.67× |

Sources: [Rubin NVL72 specifications and footnotes](https://www.nvidia.com/en-us/data-center/vera-rubin-nvl72/), [GB200 NVL72](https://www.nvidia.com/en-us/data-center/gb200-nvl72/), [GB300 NVL72](https://www.nvidia.com/en-us/data-center/gb300-nvl72/), [Blackwell Ultra datasheet](https://resources.nvidia.com/en-us-gpu-resources/blackwell-ultra-datasheet). Rack-level Rubin totals of 3600 / 2520 / 1260 PFLOPS map to sparse FP4, dense FP4, and dense FP8/FP6, respectively.

Anchor on the dense ratio here: 50 PFLOPS is the sparse inference figure, dense FP4 sits at 35 PFLOPS, and moving from dense FP8 to dense FP4 gives a 2.00× theoretical peak bump (compared with 3.00× on GB300). Generation over generation, the biggest leap is actually FP8 at 3.50×, ahead of FP4's 2.33× and 2.50×. The table groups FP8 and FP6 together, and real throughput depends on the FP8 recipe, scaling mode, and GEMM shape.

Bandwidth and power also tie back to the exact system revision. The current Rubin NVL72 product page lists 19.2 TB/s of HBM bandwidth and 3.0 TB/s of NVLink, while an older architecture post and some single-GPU columns on the [HGX page](https://www.nvidia.com/en-us/data-center/hgx/) still show 22 / 3.6; budget capacity and performance using the single configuration you plan to buy. Rack MaxP, MaxQ, and MaxLPS work the same way: they are rack operating profiles, tracked separately from single-GPU TDP and metered wall power. The 186 GB GB200 entry halves the 372 GB two-GPU listing on the current product page; for hardware labeled 192 GB, check the exact SKU and runtime-available memory.

## 2. Which parts of the compute path actually change

| Public format / path | Values and scaling | Engineering implication |
|:--|:--|:--|
| FP8 E4M3 / E5M2 | E4M3 adds a mantissa bit; E5M2 widens the exponent range. Record tensor or block scaling separately. | Both feed 8-bit inputs, and training often picks different formats for forward and backward—shifting accuracy and throughput with them. |
| MXFP8 / MXFP4 | OCP MX: one shared E8M0 scale per 32 elements; FP4 values use E2M1. | Roughly 8.25 bits/element for MXFP8 and 4.25 for MXFP4, before padding, extra metadata, and unquantized modules. |
| NVFP4 (standard E4M3 recipe) | E2M1 data, one local E4M3 scale per 16 elements, plus tensor-level scaling. | About 4.5 bits/element plus tensor scales and alignment overhead. Smaller blocks and finer local scales damp part of outlier loss, though rounding error stays. |
| W4A8 / W4A4 / W4A16 | Weight and activation widths, respectively; track KV, accumulators, and outputs separately. | W4A8 can hit native mixed MMA; W4A16 often unpacks or dequantizes first, landing well short of W4A4 peak. |

Format specs: [OCP MX specification](https://www.opencompute.org/documents/ocp-microscaling-formats-mx-v1-0-spec-final-pdf), [Transformer Engine NVFP4](https://docs.nvidia.com/deeplearning/transformer-engine/features/low_precision_training/nvfp4/nvfp4.html). Accumulation follows the kernel: CUTLASS SM107 FP4 tests use FP32 accumulation, for instance, while other variants and training graphs pick what they need.

Putting together the [NVIDIA architecture overview](https://developer.nvidia.com/blog/inside-nvidia-rubin-gpu-architecture-powering-the-era-of-agentic-ai/) and the [PTX ISA](https://docs.nvidia.com/cuda/parallel-thread-execution/index.html), Rubin introduces three concrete shifts:

- Wider K-dimension MMA. Supported instructions ingest more K elements per issue, cutting issue, data-movement, and loop overhead on top of raising peak TFLOPS.
- The 3-bit LUT stores indices, separate from general FP3 arithmetic. The `.decompress::lut::b` modifier on `tcgen05.mma` expands operand B back to E4M3 through an on-chip LUT, with PTX constraints on B's type, layout, and architecture target. NVIDIA reports accuracy close to MXFP8; per-model and per-layer checks still belong in your eval suite. Specific NVFP4 instructions also add UE5M3 scaling—a distinct path from both the standard E4M3 recipe and LUT compression.
- Sparsity shows up in attention intermediates. The architecture example computes dense QK, compresses the intermediates to 2:4, and runs softmax plus sparse PV. This is a standalone sparsity path separate from FP4, and dynamic compression carries its own accuracy and execution cost.

## 3. Operators actually measured on SM107

| Measured test | Conditions | Observed delta | Engineering takeaway |
|:--|:--|:--|:--|
| vLLM MegaMoE | DeepSeek-V4.1-Flash; same Rubin, older MMA vs. SM107 K64 MXFP8×MXFP4; ≥8K tokens per rank | Throughput +8–11% | Native mixed MMA and packed layout deliver real upside on large token batches. |
| vLLM routed GEMM | Same Rubin, low-batch routed-expert GEMM | ~12% faster | These small-batch shapes benefit too; test new shapes individually. |
| vLLM query up-projection | `[M,1280]×[1280,32768]`, M=4K–32K; older cuDNN kernel swapped for FlashInfer CuTe DSL SM107 K64 path | Kernel 13–18% faster; DEP2 step time 1.1–1.7% lower at 16K–32K | A double-digit kernel win shrank to ~1% at step level, and both library and kernel changed together. |
| vLLM decode MQA logits | K128 FP4 MMA and 6-token query tile enabled together | 15–22% faster | Combined speedup from the instruction and tile together. |
| cuDNN FROST gated attention block | Rubin 212 SMs, B=1, d_model=4096, Q/KV heads=32/2, head dim=256; fused paths on the same causal shape | 4K: MXFP8 4.75×, MXFP4 weights 4.84×, MXFP4 weights + NVFP4 O 4.87×; 32K: 3.39× / 3.41× / 3.47× | All three columns compare against the same BF16 PyTorch chain. Switching weights alone to MXFP4 at 4K lifts the fused block ~1.9%; long-sequence gaps sit partly inside control noise alongside power throttling. At 32K noncausal, both fused NVFP4 O modes ran 11–12% slower than unfused—toggle per shape. |

Data comes from [vLLM forward profiling with real weights and tokens](https://vllm.ai/blog/2026-11-12-deepseek-v41-flash-vera-rubin) and the [cuDNN Gated Attention Block docs](https://docs.nvidia.com/cudnn/fe-oss-apis/gated_attention_block/). The cuDNN block chains projection, normalization, RoPE, SDPA, gating, and output projection, so FP4 touches only a slice of it. The vLLM A/B tests switch instruction paths on the same Rubin GPU.

[CUTLASS 4.8](https://docs.nvidia.com/cutlass/4.8.0/overview.html) already includes SM107 dense FP8 and block-scaled FP8/FP4 tests plus CuTe examples, with new Rubin interfaces still in preview. Current public numbers score specific kernels, shapes, and software builds. Getting a general SM107 FP8/FP4 GEMM utilization number—or checking how much of the 2.33× generational FP4 ratio actually lands—still requires two sweeps: a cross-chip large-matrix sweep with fixed M/N/K, scale, accumulator, clock, and power cap, and a small-M grouped GEMM sweep driven by real expert-load distributions.

## 4. Training: Rubin shines on FP8; FP4 recipes come mostly from Blackwell

| Measurement / report | Scale, precision, and baseline | How to read the numbers |
|:--|:--|:--|
| Rubin hardware, MLPerf Training v6.1 | DeepSeek-V3 671B, 1024 GPUs: GB200 12.360 min, GB300 8.033 min, Rubin 4.142 min. Rubin runs MXFP8, explicitly enabling FP8 attention and param gather. | A verifiable 1.94× time-to-target win over GB300 across the whole system. Hardware, software, and parallelism moved together alongside Tensor Cores. |
| Rubin hardware, MLPerf RL | 1024-GPU vLLM path: GB300 13.78 min, Rubin 10.94 min. The Rubin actor uses MXFP8 only in routed-expert linear layers; rollout keeps several modules in higher precision. | End-to-end RL convergence time on a mixed-precision setup, rather than standalone decode throughput or actor MFU. |
| NVIDIA, 12B hybrid, 10T tokens | Low-precision pretraining, NVFP4 vs. FP8: MMLU-Pro 62.58 vs. 62.62 (high-precision eval). | Shows long-run convergence under this recipe; quantized deployment accuracy and Rubin speed need separate tests. |
| NVIDIA, 8B, 1T tokens, Blackwell | B200 accuracy: MMLU 45.64 / 45.98 (NVFP4 / BF16, both BF16 eval). Separate GB200 throughput run: BF16 / MXFP8 / NVFP4 at 1165 / 1540 / 1850 TFLOPS/GPU. | NVFP4 runs 1.20× MXFP8 and 1.59× BF16, alongside a larger microbatch and BF16 retained in tail layers. |
| Thinking Machines, Inkling 2 Small, GB300 | 594B total / 17B active; MoE forward in NVFP4, gradients mainly MXFP8, last roughly one-sixth of layers in higher precision. Authors report 8% faster pretraining and 20% faster RL vs. all-MXFP8 MoE, with ~2% compute-efficiency cost at equal pretraining loss. | A working mixed recipe on a large model. Full NVFP4 degraded quality too far; the 8% pretraining gain on GB300 sits well below its 3× FP4/FP8 peak ratio. |

Training sources: [raw MLCommons v6.1 submissions](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7), [Rubin DS-V3 precision config](https://github.com/mlcommons/training_results_v6.1/blob/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA/benchmarks/deepseekv3_671b/implementations/hecate_ngpu1024_ngc26.09_nemo_cudnnv9.26.1/config_common_mxfp8.sh), [Qwen actor precision config](https://github.com/mlcommons/training_results_v6.1/blob/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA/benchmarks/qwen35_397b_grpo/implementations/hecate_ngpu1024_nemo_rl_vllm/conf/te_routed_mxfp8_fwd_bwd.yaml), [NVIDIA v6.1 report](https://developer.nvidia.com/blog/nvidia-vera-rubin-nvl72-achieves-up-to-2x-blackwell-ultra-performance-in-mlperf-training-v6-1/), [12B paper](https://arxiv.org/abs/2509.25149), [8B experiment](https://developer.nvidia.com/blog/using-nvfp4-low-precision-model-training-for-higher-throughput-without-losing-accuracy/), [Inkling numerical recipe](https://thinkingmachines.ai/blog/end-to-end-4-bit-training/).

In practice, NVFP4 training selectively drops precision on GEMMs, activations, or communication while keeping master weights, accumulators, and optimizer states above 4 bits. Small-block scaling, Hadamard transforms, 2D weight scaling, stochastic gradient rounding, and higher-precision fallbacks all burn compute. When I evaluate a training recipe, GPU-hours to target quality under the same eval precision comes first; raw throughput at fixed tokens comes second.

Our earlier [thousand-GPU MLPerf breakdown](https://ai-v5.github.io/LLMNews/en/2026/11/17/mlperf-61-deepseek-mfu-qwen-rl/) normalized against FP8 peaks and got nominal MFU of roughly 17.8% on Rubin and 31.7% on GB300. The math is straightforward: useful throughput rose about 1.96× while FP8 peak leaped 3.50×, and mixed operators plus communication still consume a large slice of wall time, naturally pulling the normalized ratio down.

## 5. FP4 inference ablation: FP8 vs. FP4 MLA on the same Rubin budget

[NVIDIA's NVFP4-MLA paper v1](https://arxiv.org/html/2611.18972v1) gives a cleaner comparison than cross-generation leaderboards: same Rubin GPU, same TensorRT-LLM runtime, pitting the reference FP8 MLA against residual-compensated NVFP4 MLA. It goes well beyond compressing KV and dequantizing back to FP8—NoPE latents use 16×16 blocks so QK and PV share low-precision data and scales, RoPE outlier channels carry an NVFP4 residual, and Q plus softmax scores are quantized online so both BMMs execute native FP4.

| Metric | DeepSeek-R1 | Kimi-K3 |
|:--|--:|--:|
| Nine-task mean: BF16 MLA → direct NVFP4 MLA → compensated | 59.80 → 54.09 → 59.82 | 80.27 → 63.79 → 80.28 |
| Stored MLA KV: compression vs. FP8 MLA | 1.60× | 1.52× |
| Single-GPU attention kernel: max speedup vs. FP8 MLA | 2.82× | 2.71× |
| AgentX equal KV capacity, p90 TTFT at representative concurrency | 48 sessions: 108 → 30.9 s | 128 sessions: 11.0 → 5.24 s |

This author-run study makes three things clear:

1. Naive FP4 drops sharply. Uncompensated NVFP4 shaved roughly 16.5 percentage points off Kimi-K3's nine-task mean. Residual compensation restores the average, leaving individual long-context and tool-call pass rates to check before rollout. Kimi-K3 also keeps two MLA layers in FP8, and the 1.52× figure covers MLA KV alone—excluding recurrent state across 69 KDA layers. The model tested here is Kimi-K3, distinct from Kimi K3.1 Pro.
2. Peak kernel speedups shift with the regime. On the same Rubin, attention-kernel gains vary with KV length, batch, split-KV, and MTP. Bandwidth, tiles, and data paths change alongside bit width, reconciling the 2.82× point speedup with the 2× dense peak ratio. For DeepSeek-R1, MTP=3 lifts FP8 MLA arithmetic intensity from 484 to 1934 FLOP/B, clearing the 911 FLOP/B ridge point (17.5 PFLOPS / 19.2 TB/s)—which is why shrinking stored KV while sticking to FP8 MMA falls short here.
3. The big TTFT win comes from skipping repeated prefills. Under equal KV capacity, FP4 holds more history; at the representative DeepSeek-R1 operating point, prefix hit rate climbs from 77.0% to 87.1%. That payoff shows up strongest under cache pressure and narrows considerably when the working set already fits in cache.

Apply the same discipline to weight quantization. In [NVIDIA Model Optimizer's Qwen3.6-35B-A3B experiment](https://nvidia.github.io/Model-Optimizer/announcements/20260916-qwen36-w4a4-qad.html), dequantized W4A16 ran slower than BF16 on 10 of 12 shapes; native FP4 W4A4 beat BF16 on 9 of 12, peaking at 1.30×. On MMMU-Pro the same run scored 74.6 (BF16), 73.4 (PTQ), and 73.9 (500-step QAD)—yet after QAD, mean SciCode output length jumped ~91% with a flat score. This tests a general quantization pipeline outside Rubin hardware, and it exposes a classic deployment trap: smaller weight files, faster kernels, and cheaper task completion are three separate gates.

## 6. Full systems: what 72 GPUs against 72 GPUs actually show

The table pulls NVIDIA's equal-GPU-count entries from MLPerf Inference v6.1 Closed (Rubin is Preview), rounded from the [raw GB300 logs](https://github.com/mlcommons/inference_results_v6.1/tree/main/closed/NVIDIA/results/GB300-NVL72_GB300-288GB_aarch64x72_TRT) and [raw Rubin logs](https://github.com/mlcommons/inference_results_v6.1/tree/main/closed/NVIDIA/results/VR200-NVL72_GR200-288GB_aarch64x72_TRT_preview).

| Scenario | Unit | GB300 NVL72 | Vera Rubin NVL72 | Ratio |
|:--|:--|--:|--:|--:|
| DeepSeek-R1 Offline | output tok/s | 679,740 | 1,183,327 | 1.74× |
| DeepSeek-R1 Server | output tok/s | 596,944 | 1,175,890 | 1.97× |
| DeepSeek-R1 Interactive | output tok/s | 253,506 | 652,750 | 2.57× |
| Qwen3-VL-235B Offline | samples/s | 1,305.0 | 2,392.7 | 1.83× |
| Qwen3-VL-235B Server | queries/s | 1,210.5 | 2,323.3 | 1.92× |
| Qwen3-VL-235B Interactive | queries/s | 349.3 | 1,306.6 | 3.74× |

Both R1 generations declare FP4 weights. The [Rubin R1 configuration notes](https://github.com/mlcommons/inference_results_v6.1/blob/main/closed/NVIDIA/src/configs/VR200-NVL72_VR200-288GB_aarch64x72_TRT/deepseek-r1/README.md) reference an NVFP4 checkpoint, disaggregated P/D, and disabled prefix reuse, while omitting full server engine and scheduler settings—so per-kernel and KV precision remain to be verified from deeper logs. Both Qwen submissions reference checkpoint names containing NVFP4 and FP8-KV, whereas a coarse measurements field lists BF16. Read the whole table as generational progress across low-precision inference systems.

As for headline 58× or 10× multipliers, unpack the conditions before applying them to daily traffic. vLLM's [AgentX 58×](https://vllm.ai/blog/2026-11-12-deepseek-v41-flash-vera-rubin) picks a single operating point at a target interaction speed and rolls cached input, uncached input, and output into one throughput number. In the more transparent [MLPerf Endpoints comparison](https://developer.nvidia.com/blog/nvidia-vera-rubin-nvl72-leads-agentic-inference-performance-on-mlperf-endpoints-v1-0/), Kimi K3 posts roughly 11.1× TPS per provisioned kW above a 50 tok/s/user floor, pitting concurrency 1024 on 32 GPUs against concurrency 48 on 48 GPUs. Lock concurrency at 1024 and interactive speed lands at ~50.4 vs. 16.8 tok/s/user, while TPS per provisioned kW narrows to ~1.77×. Note that the Rubin Endpoints points are provisional and the GB300 baseline is verified; provisioned kW reflects allocated rack power, whereas metered wall draw has to be read directly. Align quality, SLO, context length, and counting units before comparing resource cost.

## 7. Competitive read and acceptance checklist

**Against GB300:** Rubin brings far more than a bigger 4-bit headline. The clearest proven training gain rides the full MXFP8 stack; on inference, FP4 works alongside faster HBM, interconnect, layout, sparsity, fusion, and KV capacity to lift usable throughput. Three traps to skip: treating 35 PFLOPS as real full-graph compute, reading 50 PFLOPS as general dense throughput, or assuming that passing an FP4 accuracy check means the same throughput multiplier carries over.

**Against contemporary AMD:** The [official MI455X specs](https://www.amd.com/en/products/accelerators/instinct/mi400/mi455x.html) list dense MXFP4 at 40.3 PFLOPS, MXFP8 at 20.1 PFLOPS, 432 GB of HBM4, and 23.3 TB/s—compare dense to dense and keep Rubin's 50 PFLOPS sparse NVFP4 separate. AMD's internal DeepSeek-R1 Offline run hits 21,333 output tok/s/GPU, roughly 30% above the 16,435 tok/s/GPU implied by the 72-GPU Rubin submission above. [AMD's disclosure and footnotes](https://newsroom.amd.com/news/amd-advances-instinct-mi400-series-ai-scientific-computing/) identify that number as a vendor-internal test configured for MLPerf Offline, stacked against NVIDIA's published entry. At minimum, neither peak tables nor a single leaderboard crowns one per-GPU winner across every low-precision workload; Rubin's stronger moat is delivered performance across multiple traceable software stacks and workloads.

For hardware selection, I recommend gating spend across three tiers from fastest to slowest:

- **Hardware / operators:** Fix dense, grouped, and low-M decode shape sets. Record W/A/scale/accumulator/output, sparsity, observed clocks, power limit, and single- vs. cross-die memory placement. Time quantization, reordering, GEMM, and EP communication separately. Report useful FLOPs apart from executed FLOPs, excluding padding and recomputation from useful throughput.
- **Training:** Run three baselines on the exact same Rubin software build: BF16, MXFP8, and NVFP4 forward plus MXFP8 backward. Check layerwise loss, gradients, and routing tails first, then launch multi-seed equal-quality runs. Log tokens/s, GPU·h to target loss/capability, low-precision coverage, communication bytes, and failed reruns; for RL, split rollout, actor, and eval wall times.
- **Inference:** Hold model version, dataset, concurrency, context, P/D ratio, and power mode fixed, and test at least an FP8 baseline, W4-only, and W4A4 / native FP4 attention. Track output tok/s, p90 TTFT, p99 TPOT, prefix hit rate, and measured joules per successful task, breaking out cached-input TPS separately. Drop any point missing the quality floor straight off the Pareto curve.

My bottom-line grading: FP8 training is already a dependable baseline; FP4 inference has strong competitive backing on calibrated models hitting native kernels; large-scale FP4 training deserves targeted pilots, with 35 PFLOPS kept out of equal-quality delivery commitments for now. The next public dataset worth waiting for runs the same MoE and training recipe on Rubin, flips precision alone, and publishes both time to target quality and the share of operators falling back.
