---
title: "How many bits does matrix multiplication actually accumulate in? Breaking down the precision chain across H100, B200, and other AI chips"
permalink: /en/2026/11/21/matrix-accumulator-precision/
date: 2026-11-21T12:45:00+08:00
summary: "Covers FP4, FP8, FP16, BF16, TF32, and true FP32—separating operand precision, instruction accumulator slots, internal reductions, cross-GPU sums, and writeback, with a layered verification workflow."
last_modified_at: "2026-12-22"
section: explainer
label: "Chips and numerical computing"
tags: [Tensor Core, H100, B200, FP4, FP8, precision, GEMM]
demo: false
sources:
  - title: "NVIDIA PTX ISA 9.5: matrix instructions and target architecture restrictions"
    url: "https://docs.nvidia.com/cuda/parallel-thread-execution/"
  - title: "NVIDIA cuBLAS: GEMM numerical behavior and fast accumulation"
    url: "https://docs.nvidia.com/cuda/cublas/"
  - title: "DeepSeek-V3 technical report: high-precision accumulation for FP8"
    url: "https://arxiv.org/html/2412.19437v2"
  - title: "Khattak and Mikaitis: Tensor Core arithmetic microbenchmarks"
    url: "https://arxiv.org/html/2512.07004v4"
  - title: "SF Tensor: bit-level measurements and models of B200 tcgen05"
    url: "https://sf-tensor.com/engineering/bitwise-tcgen05"
  - title: "AMD CDNA4 ISA"
    url: "https://www.amd.com/content/dam/amd/en/documents/instinct-tech-docs/instruction-set-architectures/amd-instinct-cdna4-instruction-set-architecture.pdf"
translated_on: "2026-12-22"
source_sha256: "12b1e668cf213e0ea53e3f1d13e8bd128b3e1859ecd22ebb6f4a4f856e7c0198"
---

The easiest line in a datasheet to misread is “FP8 input, FP32 accumulation.” Usually it only guarantees that the MMA interface takes and returns partial sums in FP32. Whether the hardware executes IEEE FP32 FMA term by term, how much precision drops across hundreds of instructions along K, and what width Split-K reductions or cross-GPU sums use all have to be checked layer by layer. H100 is the textbook counterexample: native FP8 WGMMA still accumulates internally between half and single precision even when you pick an FP32 output. On B200, plain FP8, MXFP8, MXFP4, and NVFP4 each take a separate low-precision path, so their internal accumulator widths have to be tracked separately too.

## 1. Finish the question before asking “how many bits?”

A matrix multiply-accumulate (MMA) instruction computes a small tile of D = A × B + C. Here C is the partial sum entering the instruction and D is its output; libraries often call the final tensor written back to memory D as well, though it sits at a different boundary. When reading a spec sheet, fill in at least these five rows:

| Boundary | Questions to ask | Common misreading |
|---|---|---|
| Memory and interconnect | What format stores weights, activations, scales, and cross-GPU buffers? | Treating W4A16 as an FP4 Tensor Core instruction |
| Operands and products | Does hardware take low-precision operands directly or dequantize first? How are products aligned? | Assuming two 8-bit operands yield an 8-bit product |
| One MMA | What are C and D formats? How many terms merge per instruction? Which rounding rules are public? | Assuming an FP32 slot runs single-precision FMA per term |
| Across MMAs / Split-K | Where does each output tile's local sum live? When is it promoted? How are partials merged across CTAs? | Assuming more tiles always mean more reduction stages |
| Across GPUs and writeback | What are the send/receive dtype, collective algorithm, and order of reduction, bias, and final cast? | Assuming single-GPU FP32 partials preserve end-to-end FP32 |

Keep significant bits separate from storage bits. FP32 has 1 sign bit, 8 exponent bits, and 23 explicit fraction bits, giving 24 binary significant bits for normal numbers once the implicit leading bit is counted. FP16 is 1/5/10 (11 significant bits), BF16 is 1/8/7 (8), and TF32 is 1/8/10 (11). Common FP8 E4M3 and E5M2 carry 4 and 3 significant bits respectively, and FP4 E2M1 carries 2. All of these describe normal numbers; FP8 encodings each define special values, exponent bias, and subnormals on their own terms. In floating-point multiplication, the exact significand product of two normal operands takes up to the sum of their significant-bit counts. Aligning and adding products with different exponents is a separate precision and dynamic-range hurdle.

“FP32's 24 significant bits,” “14 significant bits observed in a probe,” and “a 33-bit total fixed-point reduction width” measure three different things. Subtracting or comparing them head-to-head produces wrong conclusions. [CUDA floating-point guide](https://docs.nvidia.com/cuda/floating-point/index.html) · [PTX types and matrix instructions](https://docs.nvidia.com/cuda/parallel-thread-execution/)

## 2. H100 and B200 compared by format

“Accumulator slot” in the table below strictly names the architectural interface of each native dense matrix instruction. Memory output dtype and physical adder-tree width are separate facts; for a real kernel, also verify the variant, shape, sparsity, and target architecture.

| Input / operating mode | H100 (Hopper, SM90) | B200 (datacenter Blackwell, SM100) | How to read it |
|---|---|---|---|
| FP4 E2M1 | Hopper has no native FP4 floating-point WGMMA; kernels dequantize 4-bit weights into a supported format before MMA | Non-block-scaled tcgen05 f8f6f4 supports FP4/FP6 with FP16/FP32 D depending on variant; native MXFP4/NVFP4 block-scaled variants use FP32 D | Same 4-bit label, two distinct instruction paths: unscaled vs. block-scaled |
| INT4 / W4A16 | Compatible warp-level S4/U4 integer MMA variants use S32; W4A16 pairs low-bit weight storage with higher-precision activations rather than dual INT4 multiply-add | Same rule; compatible warp instructions are separate from tcgen05 FP4, so budget weight-only throughput from the executed instruction | Spell out integer vs. float operands, any dequantization, and the actual instruction issued |
| FP8 E4M3/E5M2 | Native WGMMA offers FP16/FP32 accumulator slots; official docs specify below-single-precision intermediate accumulation for the FP32 D variant | Non-block-scaled f8f6f4 supports FP16/FP32 D; corresponding MXFP8 block-scaled variants use FP32 D | Watch periodic promotion closely on Hopper FP8; check B200 paths separately |
| INT8 S8/U8 | WGMMA integer path uses S32 | tcgen05 i8 uses S32 | Check overflow and saturation per instruction; track quantization zero points and rescaling separately |
| FP16 | WGMMA offers FP16 or FP32 accumulator slots | tcgen05 f16 variants offer FP16 or FP32 D | Mixed precision typically picks FP32, one option among several |
| BF16 | WGMMA uses FP32 | tcgen05 uses FP32 | Same 16-bit storage as FP16, different operand precision and exponent range |
| TF32 | TF32 operands, FP32 WGMMA accumulator slot | TF32 operands, FP32 tcgen05 D | Operands are TF32, not FP32. Hopper PTX specifies truncation of TF32 operand bits before WGMMA multiplication; rounding FP32 into TF32 is an earlier, separate step |
| True FP32 × FP32 | Scalar/vector FP32 FMA is the base path; keep its peak separate from TF32 matrix peak | Same; libraries may emulate via multi-component BF16, so check the algorithm and error | When tensors are FP32, inspect the [library compute policy](https://docs.nvidia.com/cuda/cublas/#cublascomputetype-t) to confirm which multiplier actually runs |

References: [Hopper WGMMA types, K shapes, and precision](https://docs.nvidia.com/cuda/parallel-thread-execution/#asynchronous-warpgroup-level-matrix-multiply-accumulate-instructions-wgmma-mma-async), [PTX warp-level MMA](https://docs.nvidia.com/cuda/parallel-thread-execution/#warp-level-matrix-instructions-mma), [Blackwell instruction descriptors](https://docs.nvidia.com/cuda/parallel-thread-execution/#tcgen05-instruction-descriptor), [CUTLASS SM100 support matrix](https://github.com/NVIDIA/cutlass/blob/main/python/CuTeDSL/cutlass/cute/nvgpu/tcgen05/mma.py), and the [native NVFP4 example](https://github.com/NVIDIA/cutlass/blob/main/examples/72_blackwell_narrow_precision_gemm/72b_blackwell_nvfp4_nvfp4_gemm.cu). Interfaces that only state a precision floor while omitting addition order, rounding, and subnormal behavior leave out what you need for a bit-exact simulator. Across generations from the same vendor, microarchitecture still has to be verified fresh.

### H100/H800 FP8: why add again after writing FP32?

The exception in [NVIDIA PTX 9.5](https://docs.nvidia.com/cuda/parallel-thread-execution/#asynchronous-warpgroup-level-matrix-multiply-accumulate-instructions-wgmma-mma-async) targets FP8 E4M3/E5M2 WGMMA with FP32 D specifically: intermediate accumulation in the current implementation is wider than half precision and narrower than single. [NVIDIA Tile IR numerical documentation](https://docs.nvidia.com/cuda/tile-ir/latest/sections/stability.html#execution-numerical-guarantees) likewise separates fast accumulation on Hopper from periodic promotion. Read both the general PTX text and that exception. Four warps (128 threads) jointly issue Hopper WGMMA. In dense FP8 `m64nNk32`, a single instruction logically folds 32 K terms into each output element, with an undisclosed gate-level adder tree.

- **H100 measurement**: Using native QGMMA probes at K=32/128, the [original PyTorch-hosted microbenchmark](https://pytorch.org/blog/some-matrix-multiplication-engines-are-not-as-accurate-as-we-thought/) saw no useful information in the lowest 10 fraction bits of FP32 outputs, leaving about 13 explicit fraction bits—roughly 14 significant bits including the implicit leading bit. Practically, treat it as losing about 10 fraction bits of effective mantissa inside an FP32 slot; hardware does not expose a readable or writable FP22 type.
- **H800 measurement and training practice**: [DeepSeek-V3 §3.3.2/§3.5.2](https://arxiv.org/html/2412.19437v2) saw similar behavior, reporting maximum relative error near 2% on its random K=4096 test (individual layers will vary). Its fix computes local dot products over 128 K elements on Tensor Cores (four K32 WGMMAs), then sends each chunk's FP32 result to CUDA Cores, sums chunk partials in FP32, and applies K-block scaling at the right boundary. Promotion protects sums across chunks; bits already lost inside a chunk stay lost. The 128 interval is DeepSeek-V3's software engineering parameter rather than a fixed H100 hardware constant.
- **Library control**: [cuBLASLt](https://docs.nvidia.com/cuda/cublas/#cublasltmatmuldescattributes-t) defines `FAST_ACCUM` as skipping periodic higher-precision promotion to trade accuracy for speed, currently affecting Ada and Hopper. Turning it off restores periodic promotion, while each instruction's internal accumulation still runs at the hardware's intermediate width; check other architectures via their own docs and probes. For the mechanics, open the [CUTLASS implementation](https://github.com/NVIDIA/cutlass/blob/main/include/cutlass/gemm/collective/fp8_accumulation.hpp)—it lays out the separate temporary accumulator, promotion interval, and folding of the leftover partial sum in plain sight.

### B200 block scaling: a single scale at the end is wrong

A single thread can issue Blackwell `tcgen05`, and architecturally visible partial sums reside in Tensor Memory (TMEM), unlike the thread-register fragments exposed by Hopper WGMMA. A TMEM slot is an architectural interface; one thread handles issue while the hardware matrix unit runs the multiply-adds in parallel. [NVIDIA tcgen05 programming guide](https://docs.nvidia.com/cutlass/4.8.0/media/docs/pythonDSL/guides/mma/tcgen05_programming.html)

For a single output element, each K segment b carries its own A and B scales, which can vary across output rows or columns. Mathematically it equals the expression below, though hardware is free to use an equivalent form:

```text
P[b] = sum over k in block b of qA[i,k] * qB[k,j]
Y[i,j] = C[i,j] + sum over b of sA[i,b] * sB[b,j] * P[b]
```

You can multiply by one scale after the whole dot product only when that scale stays constant across every K term in the dot product. Take two blocks P₀=8 and P₁=8 with scale products 1 and 1/8: the true result is 9, while adding them to 16 and multiplying by either block's scale is wrong. Typical layouts: MXFP4 pairs 32 elements with an E8M0 scale; NVFP4 pairs 16 elements with an E4M3 scale, and software formats can layer a tensor-level scale on top; MXFP8 pairs 32 elements with E8M0. Quantization group size, MMA instruction K width, and the software promotion interval across MMAs are three independent knobs—keep them straight when tuning kernels. [PTX block-scaling semantics](https://docs.nvidia.com/cuda/parallel-thread-execution/#tcgen05-block-scaling) · [NVIDIA NVFP4 format](https://developer.nvidia.com/blog/introducing-nvfp4-for-efficient-and-accurate-low-precision-inference/)

The strongest public evidence on internal behavior currently comes from numerical probes targeting specific instructions:

| Independent primary study | What the experiments fit | Scope |
|---|---|---|
| [Khattak and Mikaitis, v4 tables 3/4 and figure 5](https://arxiv.org/html/2512.07004v4#S5) | Dense native FP8, K32: H100 WGMMA fits alignment parameters (2,13) and a fixed-point sum width of 21; B200 non-block-scaled tcgen05 fits (2,25) and width 33. Across both generations, FP16/BF16→FP32 fit 25 fractional alignment bits / 32-bit sum width / K16, and TF32→FP32 fit 25 / 31 / K8 | Model widths include sign, integer room, and alignment bits; they characterize fixed-point behavior of the probed instructions rather than 21/33-bit floats or physical layouts. On the tested toolchains, one PTX name can lower to different SASS, so inspect the native instruction |
| [SF Tensor B200 probes, public data, and model](https://sf-tensor.com/engineering/bitwise-tcgen05) | Non-block-scaled F8/F6/F4 and the tested MXF8F6F4 fit an alignment model extending 25 bits below the largest raw exponent. The MXF4/NVFP4 family fits a wider window shaped by both raw product and scale exponents; NVFP4 fits local groups of 4 terms combined before truncation. Specific C-exponent-dominated probes also expose K16 block truncation boundaries | 25 is an alignment-window parameter, consistent with the 33-bit total sum width above. The wider window describes the probed paths rather than a universal “39-bit FP4 accumulator.” The model explains external observations, while RTL, pipeline depth, and Rubin behavior remain undisclosed |

## 3. Which additions does a GEMM actually go through?

Take M×K times K×N. Splitting M or N produces distinct outputs; splitting K produces distinct partial sums for the same output. Keep that distinction in mind and most confusion about “parallelism requires a global reduction” goes away.

```text
Operands + scales
    ↓
Inside MMA: products / block partials → alignment → local reduction → C/D slot
    ↓
Loop along K for the same output tile: retain local sum, optionally promote periodically to another accumulator
    ↓
[Only for Split-K] partial sums from multiple CTAs → workspace / atomic update or second reduction
    ↓
[Only for cross-device K splitting] rank partial → AllReduce / ReduceScatter
    ↓
Complete sum → epilogue with α/β, bias / activation, etc. → final output format
```

1. **Inside an instruction.** The typical picture generates products in parallel, aligns them by exponent into a shared or grouped fixed-point space, and reduces them into the next stage. Alignment truncates low bits of smaller terms, and tree or array grouping decides where rounding lands. A multi-operand MMA behaves differently from a chain of scalar FMAs: one IEEE scalar FMA rounds a single fused `ab+c` once, whereas a long dot product undergoes repeated rounding.
2. **Along K within a CTA.** One warp or thread block issues MMAs continuously for the same tile. At K=4096 with K32 instructions, that takes 128 logical MMA contributions; promoting every 4 instructions leaves 32 outer partials to sum. Whenever local C gets realigned inside every instruction, estimating error as scalar FP32 addition just because the slot says FP32 will miss the mark. Pipelining and double buffering are scheduling techniques and add no numerically distinct partials. [CUTLASS GEMM tiling](https://docs.nvidia.com/cutlass/4.8.1/media/docs/cpp/efficient_gemm.html)
3. **Across CTAs on one device.** When M/N are small and K is large, Split-K launches more CTAs in parallel at the price of extra partial-sum reductions, workspace traffic, or atomics. Check three points: the format used to store partials, any narrowing during reduction, and where the final cast happens. [cuBLAS numerical behavior](https://docs.nvidia.com/cuda/cublas/#gemm-algorithms-numerical-behavior) documents intermediate overflow when compute precision exceeds output precision. `CUBLAS_MATH_DISALLOW_REDUCED_PRECISION_REDUCTION` constrains low-precision reduction on the applicable cuBLAS paths while keeping Split-K enabled and leaving Tensor Core internals untouched; for cuBLASLt, inspect the algorithm and reduction scheme separately.
4. **Across devices.** Row-parallel linear forward splits K and has to sum rank partials. Column-parallel forward usually splits N and gathers distinct output shards (backward needs its own check). A rank can accumulate local sums in FP32 and still transmit BF16. Communication API datatypes define the interface contract; protocol and algorithm temporaries follow their own rules. Topology, rings vs. trees, and chunking all alter summation order. [Megatron Core parallel layers](https://docs.nvidia.com/megatron-core/developer-guide/latest/apidocs/core/core.tensor_parallel.layers.html) · [NCCL collective interfaces](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/api/colls.html)
5. **Epilogue.** Bias and βC apply once, after the full reduction finishes; nonlinearities wait for the full sum too. Libraries frequently fuse this stage into the main kernel, so record epilogue compute type and final storage type separately. Writing BF16 at the end still allows FP32 accumulation upstream, and casting to FP32 at the end cannot recover bits already dropped earlier.

Going one level deeper: after fixed-point alignment, summing p similar-magnitude same-sign terms without overflow needs roughly ⌈log₂ p⌉ extra integer growth bits in the worst case—but extra integer width does nothing for fraction bits discarded during exponent alignment. Hardware can merge via a parallel reduction tree or hold partial sums inside processing elements (PEs) while A and B stream through an output-stationary systolic array. Both compute the same matrix product while rounding at different intermediate points; Hopper and Blackwell gate-level topologies remain undisclosed. As a dataflow analogy, keeping an output resident in one PE updates it each cycle with fresh aₖ and bₖ and cuts partial-sum traffic, whereas spatially splitting K forces extra partial merging in exchange for higher parallelism at small M/N. PE count alone tells you nothing about reduction width.

Three boundary cases you can check by hand:

- **Standard FP32 addition depends on order too.** Under round-to-nearest-even (RNE), (2²⁴+1)−2²⁴ yields 0, while (2²⁴−2²⁴)+1 yields 1.
- **A cross-GPU cast can introduce error by itself.** Exact rank partials of 257 and −256 should sum to 1. Casting 257 to BF16 lands midway between 256 and 258, so RNE produces 256—leaving 0 even after an FP32 reduction.
- **An FP16 Split-K workspace can turn finite inputs into NaN.** Take four contributions built from FP16 operands: 40000, 40000, −40000, and −40000. The two FP32 partials are ±80000, which sum to 0 before casting to FP16. Writing each partial to FP16 first rounds them to ±Inf under RNE, and adding those produces NaN.

Integer bounds are easier to compute, yet overflow still bites. The worst-case same-sign S8×S8 product is 16384; starting from C=0, 131072 such terms exceed the signed 32-bit positive maximum, and real workloads also carry initial C, zero-point terms, and intermediate reductions. An S32 output guarantees neither unlimited K nor a single overflow mode: Hopper WGMMA INT8 wraps by default and saturates only with `satfinite`, while B200 requires checking the `i8` descriptor mode. As for INT4, compatible warp-level PTX merely keeps the instruction interface available—inspect compiled machine code on the target architecture to verify whether native high-throughput dual-INT4 hardware exists.

## 4. Other chips: published specs and undisclosed details

| Chip / unit | Paths confirmed in public docs | Undisclosed or requiring separate checks |
|---|---|---|
| AMD MI300X / CDNA3 | MFMA supports FP16/BF16 and FP8/BF8 operands with F32 C/D; INT8 uses I32; F32 MFMA with F32 operands is also present | CDNA3 FP8 follows generation-specific conventions such as FNUZ; bit layouts are not directly interchangeable with H100 formats of the same name |
| AMD MI355X / CDNA4 | Scaled MFMA supports FP8/FP6/FP4 with an E8M0 scale per 32 K elements and F32 C/D; the ISA describes scaling block dot products before accumulation; BF16/FP16, F32, and integer paths also exist | F32 slots and instruction-level rounding/subnormal rules are published, while internal guard bits remain undisclosed and do not amount to per-term IEEE FMA |
| Google Cloud TPU MXU | Google specifies BF16 operands with FP32 accumulation; newer generations list FP8 and INT8 support separately from BF16 docs | FP32 accumulation and systolic dataflow are public, without bitwise equivalence guarantees for every low-precision variant |
| Intel Gaudi 3 MME | Discloses an FP32 accumulator and lists FP8 E4M3/E5M2, BF16, FP16, TF32, and FP32 matrix paths; public material describes an output-stationary systolic MME | Internal reduction widths, grouping, and rounding for every mode remain undisclosed |
| Ascend 950DT/PR | MmadMx publishes mixed combinations within the FP4 E1M2/E2M1 family and within FP8 E4M3FN/E5M2, using E8M0 scaling per K32, FP32 bias, and FP32 L0C; the C interface accepts existing L0C as initial accumulator; separate BF16/FP16 float MMAD paths exist | Docs leave out FP4×FP8 mixed multiplication as well as internal array reductions, guard bits, and per-term rounding; check ordinary Mmad native FP8 separately from MmadMx |

Sources: [AMD CDNA3 ISA](https://www.amd.com/content/dam/amd/en/documents/instinct-tech-docs/instruction-set-architectures/amd-instinct-mi300-cdna3-instruction-set-architecture.pdf) · [AMD CDNA4 ISA](https://www.amd.com/content/dam/amd/en/documents/instinct-tech-docs/instruction-set-architectures/amd-instinct-cdna4-instruction-set-architecture.pdf) · [Google TPU architecture](https://docs.cloud.google.com/tpu/docs/system-architecture-tpu-vm) and [BF16 precision guide](https://docs.cloud.google.com/tpu/docs/bfloat16) · [Gaudi 3 white paper](https://cdrdv2-public.intel.com/817486/gaudi-3-ai-accelerator-white-paper.pdf) and [MME architecture](https://cdrdv2-public.intel.com/845118/gaudi-3-ai-accelerator-30-3-30.pdf) · [Ascend MmadMx type table](https://asc.gitcode.com/api/SIMD-API/basic_api/cube_compute_ISASI/mmad_compute/MmadMx.html), [FP32 initial accumulator C interface](https://asc.gitcode.com/api/SIMD-API/c_api/cube_compute/mmad_compute/asc_mmad_mx.html) · [CANN Mmad types](https://www.hiascend.com/document/detail/zh/canncommercial/83RC1/API/ascendcopapi/atlasascendc_api_07_0249.html) and [L0C retention](https://www.hiascend.com/doc_center/source/en/CANNCommunityEdition/900/programug/Ascendcopdevg/atlas_ascendc_best_practices_10_0023.html).

## 5. How to measure which layer to fix

Build two references first instead of subtracting an FP32 GEMM directly from a final BF16 output. Reference one computes the product sum of original A and B in FP64 or higher precision. Reference two runs the same reference algorithm on Â and B̂ reconstructed from the actual quantized codes and scales. The gap between the two references mainly captures input quantization error; the gap between device output and reference two captures MMA, cross-block/cross-GPU reduction, and epilogue error. Elementwise errors decompose cleanly, while error norms cannot simply be subtracted. When outputs suffer heavy cancellation near zero, max relative error goes unstable. Report nonfinites, absolute-error quantiles, relative Frobenius error, and per-output absolute error divided by Σ|aₖbₖ| (flagging zero denominators separately).

| Step | Hold fixed | Change / observe |
|---|---|---|
| 1. Confirm actual operator | GPU, compiler/driver, input codes, and scales | Single GPU, single tile, FP32 writeback, Split-K off; record the emitted instructions. Probe one MMA with a large term plus small terms, cancellation, exponent gaps, ties, and subnormals |
| 2. Confirm long-K drift | Operator family and output type | Sweep K, K-block boundaries, and promotion interval. Compare fast vs. higher-precision paths on latency, throughput, and extra registers/bandwidth |
| 3. Confirm kernel-level reduction | Inputs and quantized reference | Toggle Split-K, shard count, workspace precision, and output format one at a time. Capture intermediate partials to keep scheduling separate from precision |
| 4. Confirm cross-GPU reduction | Rank partial semantics and workload inputs | Compare before/after writeback, before/after transmission, and reduction output. Build a high-precision host reference for the same partials; sweep communication dtype, algorithm, TP size, and topology |
| 5. Return to training / inference | Same model and quality bar | For training, test fwd, dgrad, and wgrad separately across real K, long-tailed gradients, and convergence. For inference, split prefill/decode, long context, and small/large MoE batches to chart quality–performance Pareto curves |

For performance modeling, I'd log the full chain for every GEMM: **storage format → actual operands → MMA C/D → periodic promotion → Split-K partial → collective dtype → epilogue/output**. Pick compute ceilings from the peak of the instruction actually executed, and budget bandwidth from physical dtypes plus scales, workspaces, and communication buffers. Account for software FP32 promotion and extra reductions explicitly rather than hiding them inside a low-precision TFLOPS sheet. Start cross-platform comparisons the same way: lock down each numerical path with a single-GPU, FP32-output probe on identical real inputs, then compare throughput at a matched accuracy target.

Public documentation and existing experiments pin down instruction contracts and externally observable rounding; leave undisclosed transistor-level adder widths blank instead of filling them with a precise-looking guess. Retest across vendor generations as well—for instance, the [NVIDIA Rubin architecture description](https://developer.nvidia.com/blog/inside-the-NVIDIA-rubin-platform-six-new-chips-one-ai-supercomputer/) outlines format and programming compatibility, while bitwise equivalence with B200 and its internal widths await future disclosure or measurement, so this article keeps B200 widths scoped to B200.
