---
title: "How many bits does matrix multiplication accumulate in? Tracing precision through H100, B200 and other AI chips"
permalink: /en/2026/11/21/matrix-accumulator-precision/
date: 2026-11-21T12:45:00+08:00
summary: "From FP4, FP8, FP16 and BF16 to TF32 and true FP32, we distinguish operand precision, instruction accumulator slots, internal reductions, cross-device sums and writeback, and explain how to test each boundary."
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
translated_on: '2026-12-26'
source_sha256: 9ab75f29d49ed62b1c4452d6ff736dd6f1784e56a1effec3be1b1d8e331e8fc2
editorial_version: v2
last_modified_at: '2026-12-26'
---


**“FP8 input, FP32 accumulation” is easy to misread. It may tell you only that the MMA interface accepts and returns partial sums in FP32. It says little about whether each internal term uses an IEEE FP32 FMA or about precision across hundreds of instructions along K, multiple CTAs or a final cross-GPU sum.** H100 provides an explicit official counterexample. Native FP8 WGMMA with an FP32 result still uses intermediate accumulation between half and single precision. B200 also has multiple low-precision paths. Ordinary FP8, MXFP8, MXFP4 and NVFP4 cannot be assigned one internal accumulator width.

## 1. Specifying the question about bit width

A matrix multiply-accumulate (MMA) instruction computes a small tile of D = A × B + C. C carries the partial sum into the instruction and D is its result. A library's final output is also often called D, at a different boundary. At minimum, a specification needs the following columns:

| Boundary | Questions to ask | Common misreading |
|---|---|---|
| Memory and interconnect | What stores weights, activations, scales and cross-card buffers? | W4A16 implies an FP4 Tensor Core instruction |
| Operands and products | Does hardware receive low-precision operands or dequantized ones? How are products aligned? | Two 8-bit operands imply an 8-bit product |
| One MMA | What are C/D formats? How many terms combine within an instruction? Which rounding rules are public? | An FP32 slot implies single-precision FMA per term |
| Across MMAs / Split-K | Where is each output tile's local sum kept? When is it promoted? How are partials reduced across CTAs? | More tiles necessarily mean more reduction levels |
| Across cards and at writeback | What are the send/receive dtype, communication algorithm and ordering of reduction, bias and final cast? | Single-card FP32 partials guarantee end-to-end FP32 |

Keep significant bits separate from storage bits. FP32 has one sign bit, eight exponent bits and 23 explicit fraction bits. Normal numbers have **24 binary significant bits** including the implicit leading bit. FP16 is 1/5/10 (11 significant bits), BF16 is 1/8/7 (8), and TF32 is 1/8/10 (11). Common FP8 E4M3 and E5M2 have 4 and 3 significant bits respectively. FP4 E2M1 has 2. These are normal-number formats. FP8 encodings may differ on special values, exponent bias and subnormals. In floating-point multiplication, the exact significand product of two normal operands takes up to the sum of their significant-bit counts. Aligning products with different exponents and adding them poses another precision and dynamic-range problem. **FP32's 24 significant bits, 14 significant bits observed in a probe and a 33-bit total fixed-point reduction width measure different things. Subtracting or directly comparing them is meaningless.** [CUDA floating-point guide](https://docs.nvidia.com/cuda/floating-point/index.html) · [PTX types and matrix instructions](https://docs.nvidia.com/cuda/parallel-thread-execution/)

## 2. H100 and B200 compared by format

“Accumulator slot” here refers only to an architectural instruction interface. It describes neither the output dtype in device memory nor a physical adder tree. The table focuses on native dense paths. Check the actual kernel variant, shape, sparsity and target architecture.

| Input / operating mode | H100 (Hopper, SM90) | B200 (datacenter Blackwell, SM100) | Interpretation |
|---|---|---|---|
| **FP4 E2M1** | No native Hopper FP4 floating-point WGMMA. A kernel can dequantize 4-bit storage into a supported MMA format | Non-block-scaled tcgen05 f8f6f4 supports FP4/FP6 with FP16/FP32 D depending on variant. Corresponding native MXFP4/NVFP4 block-scaled variants use FP32 D | Block-scaled and unscaled 4-bit modes use distinct instructions |
| **INT4 / W4A16** | Compatible warp-level S4/U4 integer MMA variants use S32. W4A16 combines low-bit weight storage with higher-precision activations and does not imply two INT4 operands | The same distinction applies. Compatible warp instructions differ from tcgen05 FP4. Native FP4 peak FLOPS do not budget weight-only quantization | Specify integer or floating-point operands, dequantization and the executed instruction |
| **FP8 E4M3/E5M2** | Native WGMMA supports FP16/FP32 accumulator slots. Official documentation specifies below-single-precision intermediate accumulation for the FP32 D variant | Non-block-scaled f8f6f4 supports FP16/FP32 D. Corresponding MXFP8 block-scaled variants use FP32 D | Periodic promotion matters on historical Hopper FP8. B200 needs separate evidence |
| **INT8 S8/U8** | WGMMA integer path uses S32 | tcgen05 i8 uses S32 | Check overflow/saturation per instruction. Account separately for quantization zero points and rescaling |
| **FP16** | WGMMA offers FP16 or FP32 accumulator slots | tcgen05 f16 offers FP16 or FP32 D | FP32 is a commonly studied mixed-precision option among several |
| **BF16** | WGMMA uses FP32 | tcgen05 uses FP32 | Shares 16-bit storage with FP16 but has different operand precision and exponent range |
| **TF32** | TF32 operands, FP32 WGMMA accumulator slot | TF32 operands, FP32 tcgen05 D | Distinct from FP32 × FP32. Hopper PTX also describes truncation of TF32 operand bits before WGMMA multiplication. Rounding when preparing TF32 from FP32 is a separate step |
| **True FP32 × FP32** | Scalar/vector FP32 FMA is the basic path. TF32 matrix peak is inapplicable | Likewise. A library can, for example, emulate with multiple BF16 components. Check its algorithm and error | FP32 tensors do not guarantee true FP32 multiplication. Inspect the [library compute policy](https://docs.nvidia.com/cuda/cublas/#cublascomputetype-t) |

Sources: [Hopper WGMMA types, K shapes and precision](https://docs.nvidia.com/cuda/parallel-thread-execution/#asynchronous-warpgroup-level-matrix-multiply-accumulate-instructions-wgmma-mma-async), [PTX warp-level MMA](https://docs.nvidia.com/cuda/parallel-thread-execution/#warp-level-matrix-instructions-mma), [Blackwell instruction descriptors](https://docs.nvidia.com/cuda/parallel-thread-execution/#tcgen05-instruction-descriptor), [CUTLASS SM100 support matrix](https://github.com/NVIDIA/cutlass/blob/main/python/CuTeDSL/cutlass/cute/nvgpu/tcgen05/mma.py) and [native NVFP4 example](https://github.com/NVIDIA/cutlass/blob/main/examples/72_blackwell_narrow_precision_gemm/72b_blackwell_nvfp4_nvfp4_gemm.cu). An interface that gives lower precision bounds without specifying summation order, rounding or subnormal behavior cannot define a bit-exact simulator. Marketing specifications for a later product also cannot establish that it uses the same microarchitecture.

### H100/H800 FP8: why add again after obtaining an FP32 result?

[NVIDIA PTX 9.5](https://docs.nvidia.com/cuda/parallel-thread-execution/#asynchronous-warpgroup-level-matrix-multiply-accumulate-instructions-wgmma-mma-async) explicitly limits its exception to FP8 E4M3/E5M2 WGMMA with FP32 D. Intermediate accumulation in the current implementation is wider than half precision and narrower than single. [NVIDIA Tile IR numerical documentation](https://docs.nvidia.com/cuda/tile-ir/latest/sections/stability.html#execution-numerical-guarantees) likewise distinguishes fast accumulation on Hopper from periodic promotion. The specific exception matters alongside general PTX wording. Four warps (128 threads) jointly issue Hopper WGMMA. For dense FP8 m64nNk32, one instruction logically incorporates 32 K terms per output element, without exposing the gate-level adder tree for them.

- **H100 measurement.** In K=32/128 native QGMMA probes, the [original PyTorch-hosted microbenchmark](https://pytorch.org/blog/some-matrix-multiplication-engines-are-not-as-accurate-as-we-thought/) observed no useful information in the lowest 10 fraction bits of FP32 results. About 13 explicit fraction bits remained, or roughly 14 significant bits including the implicit leading bit. This does not define a readable or writable FP22 type.
- **H800 measurement and training practice.** [DeepSeek-V3 §3.3.2/§3.5.2](https://arxiv.org/html/2412.19437v2) observed a similar issue. Its random K=4096 example reported maximum relative error near 2%, without establishing an upper bound for all layers. Its implementation forms local dot products over 128 K elements on Tensor Cores (four K32 WGMMAs), then sends the FP32 representation of each chunk to CUDA Cores, adding chunk partials in FP32 and applying K-block scaling at the appropriate point. **Promotion protects sums across chunks. Bits lost inside a chunk remain lost.** The interval of 128 is an implementation choice, not a universal H100 precision rule.
- **Library control.** [cuBLASLt](https://docs.nvidia.com/cuda/cublas/#cublasltmatmuldescattributes-t) documents the FAST_ACCUM attribute as trading precision for speed by skipping periodic higher-precision promotion, currently affecting Ada/Hopper. Other architectures need independent evidence. Disabling it also does not guarantee strict per-term IEEE FP32. The [CUTLASS implementation](https://github.com/NVIDIA/cutlass/blob/main/include/cutlass/gemm/collective/fp8_accumulation.hpp) shows separate temporary accumulators, the promotion interval and where the remaining partial sum is folded in.

### B200 block scaling: a single scale at the end is wrong

A single thread can issue Blackwell tcgen05. Architecturally visible partial sums reside in Tensor Memory (TMEM), unlike the thread-register fragments exposed by Hopper WGMMA. A TMEM slot defines an interface, and single-thread issue does not imply that one thread executes all multiply-adds serially. [NVIDIA tcgen05 programming guide](https://docs.nvidia.com/cutlass/4.8.0/media/docs/pythonDSL/guides/mma/tcgen05_programming.html)

For one output element, each K segment b has its own A/B scales, which may vary by output row or column. The following expression is mathematically equivalent. Hardware need not implement this pseudocode literally:

```text
P[b] = sum over k in block b of qA[i,k] * qB[k,j]
Y[i,j] = C[i,j] + sum over b of sA[i,b] * sB[b,j] * P[b]
```

A single scale can be applied after the dot product only when it is constant across all its K terms. With two blocks P₀=8 and P₁=8 and scale products 1 and 1/8, the result is 9. Multiplying 16 by one block's scale would give a different answer. MXFP4 typically uses an E8M0 scale per 32 elements. NVFP4 typically uses an E4M3 scale per 16 elements, with a possible separate tensor-level software scale. MXFP8 typically uses E8M0 per 32. **Quantization group size, the K dimension of an MMA and the software promotion interval across MMAs are different quantities.** [PTX block-scaling semantics](https://docs.nvidia.com/cuda/parallel-thread-execution/#tcgen05-block-scaling) · [NVIDIA NVFP4 format](https://developer.nvidia.com/blog/introducing-nvfp4-for-efficient-and-accurate-low-precision-inference/)

The strongest public evidence about internals currently comes from **numerical probes of specified instructions**:

| Independent primary research | What the experiments fit | Limits on generalization |
|---|---|---|
| [Khattak and Mikaitis, v4 tables 3/4 and figure 5](https://arxiv.org/html/2512.07004v4#S5) | Dense native FP8, K32: H100 WGMMA alignment parameters (2,13), fixed-point sum model width 21. B200 non-block-scaled tcgen05 alignment parameters (2,25), fixed-point width 33. On both generations, FP16/BF16→FP32 fit 25 fractional alignment bits / 32-bit sum width / K16, and TF32→FP32 fit 25 / 31 / K8 | Model width includes sign/integer space and alignment. It describes neither 21/33-bit floats nor a disclosed physical layout. Under the tested toolchains, the same PTX name can lower to different SASS. Check the native instruction |
| [SF Tensor B200 probes, public data and model](https://sf-tensor.com/engineering/bitwise-tcgen05) | Non-block-scaled F8/F6/F4 and the tested MXF8F6F4 fit an alignment model referenced to the largest raw exponent and extending 25 bits downward. The separate MXF4/NVFP4 family fits a wider window influenced by raw product and scale exponents. NVFP4 fits local groups of 4 terms combined before truncation. Specific C-exponent-dominated probes also reveal K16 block truncation boundaries | The 25 is an alignment-window parameter, compatible with the preceding 33-bit total sum width. The wider window does not establish a universal “39-bit FP4 accumulator.” A model fitting observations does not disclose RTL, pipeline stage counts or Rubin behavior |

## 3. At which stages do additions actually occur?

Take M×K multiplied by K×N. **Splitting M/N computes different outputs. Splitting K produces distinct partial sums for the same output.** This distinction dispels most assumptions that parallel execution always needs a global sum.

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

1. **Inside an instruction.** The typical picture generates products in parallel, aligns them by exponent into a shared or grouped fixed-point space, and reduces them into the next stage. Small terms can lose low bits on alignment. Grouping in a tree or array affects rounding points. An MMA performing a multi-operand reduction differs from a chain of scalar FMAs. An IEEE scalar FMA rounds a single fused ab+c once. It cannot make an entire long dot product round only once.
2. **Along K within a CTA.** A warp/thread block continues issuing MMA for the same tile. For example, K=4096 with K32 instructions needs 128 logical MMA contributions. Promotion every four instructions yields 32 outer partials. If each instruction realigns local C, treating the whole sequence as FP32 scalar addition simply because the slot is FP32 misestimates error. Pipelining and double buffering concern scheduling and do not imply numerically independent partials. [CUTLASS GEMM tiling](https://docs.nvidia.com/cutlass/4.8.1/media/docs/cpp/efficient_gemm.html)
3. **Across CTAs on one device.** When M/N are small and K is large, Split-K launches more CTAs in parallel at the price of extra partial-sum reductions, workspace traffic, or atomics. Check the stored partial format, any narrowing during reduction and the final cast. [cuBLAS numerical behavior](https://docs.nvidia.com/cuda/cublas/#gemm-algorithms-numerical-behavior) describes intermediate overflow when compute precision exceeds output precision. CUBLAS_MATH_DISALLOW_REDUCED_PRECISION_REDUCTION constrains low-precision reductions on applicable cuBLAS paths. It neither disables Split-K nor changes Tensor Core internal precision. Inspect the algorithm and reduction scheme separately for cuBLASLt.
4. **Across devices.** Row-parallel linear forward splits K and has to sum rank partials. Column-parallel forward generally splits N and combines distinct output shards, without reducing K for the same element. Backward needs separate analysis. A rank can form FP32 local sums then send BF16. Communication API datatype is an observable interface. It does not disclose temporary precision for all protocols and algorithms. Topology, rings/trees and chunking can change addition order. [Megatron Core parallel layers](https://docs.nvidia.com/megatron-core/developer-guide/latest/apidocs/core/core.tensor_parallel.layers.html) · [NCCL collective interfaces](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/api/colls.html)
5. **Epilogue.** Bias and βC should be applied once, after full reduction. Nonlinearities usually need the complete sum too. Libraries may fuse this stage. Record epilogue compute and final storage types separately. BF16 writeback does not imply BF16 accumulation, and a final FP32 cast cannot recover previously lost bits.

In more detail, after fixed-point alignment, summing p similar-magnitude same-sign terms without overflow requires up to about ⌈log₂ p⌉ extra integer growth bits. More integer space cannot restore fraction bits discarded during exponent alignment. Hardware can reduce in a parallel tree or keep a partial sum in a processing element while A/B flow through an output-stationary systolic array. Both implement matrix multiplication and may round at different intermediate points. Public interfaces do not establish the exact gate-level topology of Hopper or Blackwell. In an intuitive array model, a PE retaining one output may receive new aₖ and bₖ each cycle and update the local sum. Spatially partitioned K segments require combining multiple partials. The former moves partials less, while the latter can expose more parallelism for small M/N. PE count alone cannot reveal reduction width.

Three boundary cases you can check by hand:

- **Standard FP32 addition depends on order too.** Under round-to-nearest-even (RNE), (2²⁴+1)−2²⁴ yields 0, while (2²⁴−2²⁴)+1 yields 1.
- **A cross-GPU cast can introduce error by itself.** Exact rank partials of 257 and −256 should sum to 1. Casting 257 to BF16 lands midway between 256 and 258, so RNE produces 256—leaving 0 even after an FP32 reduction.
- **An FP16 Split-K workspace can turn finite inputs into NaN.** Take four contributions built from FP16 operands: 40000, 40000, −40000, and −40000. The two FP32 partials are ±80000, which sum to 0 before casting to FP16. Writing each partial to FP16 first rounds them to ±Inf under RNE, and adding those produces NaN.

Integers make bounds easier to calculate but can still overflow. A worst-case same-sign S8×S8 product can reach 16384. Starting at C=0, 131072 such terms exceed the signed 32-bit positive maximum. Existing C, zero-point corrections and intermediate reductions also matter. An S32 output supports neither unlimited K nor an inference about saturation versus wrapping. Normal Hopper WGMMA INT8 wraps on overflow and saturates with satfinite. On B200, check the i8 descriptor's mode. For INT4, compatible warp-level PTX does not establish native high-throughput dual-INT4 hardware. Inspect compiled instructions for the target.

## 4. Other chips: published specs and undisclosed details

| Chip/unit | Paths confirmed in public material | What remains unspecified |
|---|---|---|
| **AMD MI300X / CDNA3** | MFMA supports FP16/BF16 and FP8/BF8 operands with F32 C/D. INT8 uses I32. F32 MFMA with F32 operands also exists | Check generation-specific FP8 conventions such as FNUZ. H100 bit patterns are not directly interchangeable merely because names match |
| **AMD MI355X / CDNA4** | Scaled MFMA supports FP8/FP6/FP4, with an E8M0 scale per 32 elements along K and F32 C/D. The ISA describes scaling block dot products before accumulation. BF16/FP16, F32 and integer paths also exist | An F32 slot and instruction-level rounding/subnormal rules do not imply per-term IEEE FMA or disclosed internal guard bits |
| **Google Cloud TPU MXU** | Google specifies BF16 operands with FP32 accumulation. Newer generations have separately listed FP8 and INT8 support, distinct from the BF16 documentation | FP32 accumulation and public systolic dataflow do not guarantee bitwise equivalence for every low-precision variant |
| **Intel Gaudi 3 MME** | Intel discloses an FP32 accumulator and lists FP8 E4M3/E5M2, BF16, FP16, TF32 and FP32 matrix paths. Public material describes an output-stationary systolic MME | Internal reduction widths, grouping and rounding for all modes remain undisclosed |
| **Ascend 950DT/PR** | MmadMx documents mixed combinations within the FP4 E1M2/E2M1 family and within FP8 E4M3FN/E5M2. It uses E8M0 scaling per K32, FP32 bias and FP32 L0C. The C interface accepts existing L0C as the initial accumulator. Separate BF16/FP16 float MMAD paths exist | Documents describe neither FP4×FP8 mixed multiplication nor internal array reductions, guard bits or per-term rounding. Check native FP8 in ordinary Mmad separately from MmadMx |

Sources: [AMD CDNA3 ISA](https://www.amd.com/content/dam/amd/en/documents/instinct-tech-docs/instruction-set-architectures/amd-instinct-mi300-cdna3-instruction-set-architecture.pdf) · [AMD CDNA4 ISA](https://www.amd.com/content/dam/amd/en/documents/instinct-tech-docs/instruction-set-architectures/amd-instinct-cdna4-instruction-set-architecture.pdf) · [Google TPU architecture](https://docs.cloud.google.com/tpu/docs/system-architecture-tpu-vm) and [BF16 precision guide](https://docs.cloud.google.com/tpu/docs/bfloat16) · [Gaudi 3 white paper](https://cdrdv2-public.intel.com/817486/gaudi-3-ai-accelerator-white-paper.pdf) and [MME architecture](https://cdrdv2-public.intel.com/845118/gaudi-3-ai-accelerator-30-3-30.pdf) · [Ascend MmadMx type table](https://asc.gitcode.com/api/SIMD-API/basic_api/cube_compute_ISASI/mmad_compute/MmadMx.html), [FP32 initial accumulator C interface](https://asc.gitcode.com/api/SIMD-API/c_api/cube_compute/mmad_compute/asc_mmad_mx.html) · [CANN Mmad types](https://www.hiascend.com/document/detail/zh/canncommercial/83RC1/API/ascendcopapi/atlasascendc_api_07_0249.html) and [L0C retention](https://www.hiascend.com/doc_center/source/en/CANNCommunityEdition/900/programug/Ascendcopdevg/atlas_ascendc_best_practices_10_0023.html).

## 5. How to measure which layer to fix

Build two references first instead of subtracting an FP32 GEMM directly from a final BF16 output. Reference one computes the product sum of original A and B in FP64 or higher precision. Reference two runs the same reference algorithm on Â and B̂ reconstructed from the actual quantized codes and scales. The gap between the two references mainly captures input quantization error; the gap between device output and reference two captures MMA, cross-block/cross-GPU reduction, and epilogue error. Elementwise errors decompose cleanly, while error norms cannot simply be subtracted. When outputs suffer heavy cancellation near zero, max relative error goes unstable. Report nonfinites, absolute-error quantiles, relative Frobenius error, and per-output absolute error divided by Σ|aₖbₖ| (flagging zero denominators separately).

| Step | Hold fixed | Change or observe |
|---|---|---|
| 1. Verify actual operator | Card, compiler/driver, input codes and scales | Use one card and one tile, FP32 output, no Split-K. Record instructions. Probe one MMA with a large term plus small ones, cancellation, exponent gaps, ties and subnormals |
| 2. Verify long-K drift | Operator family and output type | Sweep K, K-block boundaries and promotion intervals. Compare fast and higher-precision paths on time, throughput and extra registers/bandwidth |
| 3. Verify kernel-level reductions | Inputs and quantized reference | Vary Split-K, shard count, workspace precision and output format separately. Capture intermediate partials and isolate scheduling from precision changes |
| 4. Verify cross-card reductions | Rank partial semantics and application inputs | Compare before/after writeback, before/after transmission and reduction output. Build a high-precision host reference for the same partials. Sweep communication dtype, algorithm, TP size and topology |
| 5. Return to the workload | Model and quality conditions | For training, measure fwd, dgrad and wgrad separately across real K, long-tailed gradients and convergence. For inference, separate prefill/decode, long contexts and small/large MoE batches, and evaluate quality–performance trade-offs |

For performance modeling, I'd log the full chain for every GEMM: **storage format → actual operands → MMA C/D → periodic promotion → Split-K partial → collective dtype → epilogue/output**. Select compute ceilings from the actual instructions. Budget bandwidth from physical dtypes, scales, workspaces and communication buffers. Price software FP32 promotion or additional reduction separately from low-precision peak TFLOPS. Across platforms, first use single-card probes with FP32 output and identical actual inputs to identify the numerical path, then compare throughput at matched accuracy. **Public evidence establishes instruction contracts and some measured behavior. Leave transistor-level adder widths unknown where evidence is unavailable.**

This article uses public documentation and original experiments published by others, without independent hardware retesting. Products from the same vendor may implement different arithmetic. For example, the [NVIDIA Rubin architecture description](https://developer.nvidia.com/blog/inside-the-NVIDIA-rubin-platform-six-new-chips-one-ai-supercomputer/) gives format and programming compatibility, without establishing bitwise equivalence to B200. We do not transfer B200 internal widths to Rubin.
