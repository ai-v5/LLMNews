---
title: "2-bit weights, FP4 or FP8 math: How far can LLM quantization go?"
date: "2026-12-07T11:10:00+08:00"
summary: "A breakdown of 2-bit weight storage, FP4/FP8 compute paths, training convergence limits, and rollout order, anchored on MXCode's single-GPU run."
last_modified_at: "2026-12-22"
section: "explainer"
label: "Model quantization"
tags: ["Low precision", "Quantization", "Inference", "Training systems"]
demo: false
permalink: "/en/2026/12/07/two-bit-weights-fp4-fp8-inference-training/"
translated_on: "2026-12-22"
source_sha256: "4659e0a9e10cf97922b40224b11c031eef55b142bf77929c06d4922fbb0b77d3"
sources:
  - title: "OCP Microscaling Formats specification"
    url: "https://www.opencompute.org/documents/ocp-microscaling-formats-mx-v1-0-spec-final-pdf"
  - title: "MXCode v2: compressed weights and native FP4"
    url: "https://arxiv.org/html/2611.00403v2"
  - title: "Microsoft BitNet b1.58 2B4T report"
    url: "https://arxiv.org/html/2504.12285"
  - title: "E8-QAT v1"
    url: "https://arxiv.org/html/2610.27699v1"
  - title: "DeepSeek-V4 technical report"
    url: "https://arxiv.org/html/2606.19348v1"
  - title: "Pretraining on native MXFP4 hardware"
    url: "https://arxiv.org/html/2605.09825"
  - title: "NVIDIA NVFP4 pretraining"
    url: "https://arxiv.org/html/2509.25149"
  - title: "ParetoQ ultra-low-bit quantization"
    url: "https://arxiv.org/html/2502.02631"
  - title: "QTIP quantization and kernels"
    url: "https://arxiv.org/html/2406.11235"
---

## 2 bits handles weight storage; FP4 and FP8 still run the matmuls

Here is the engineering route I would bet on: keep weights resident in HBM at roughly 2 bits per parameter, reconstruct FP4 or FP8 tiles on the fly, and feed existing matrix engines. [MXCode v2](https://arxiv.org/html/2611.00403v2) already proved out the first half: it pairs roughly 2-bit expert-weight indices with native FP4×FP4 and runs Qwen3-235B on a single GB300. The underlying math stays native FP4, so the gains come mainly from memory capacity and traffic rather than doubling per-layer compute over native FP4. An FP8 exit path also deserves a controlled quality and throughput comparison on the same weights. The paper only tests W2→FP4 end to end; W2→MXFP8 needs equivalent serving measurements before it belongs in a production stack.

Training splits into separate problems. Compressing frozen weights, shrinking snapshots, and running quantization-aware training (QAT) to export W2 models all have practical payoffs today. Pushing forward, backward, gradients, and optimizer updates down to 2 bits is a much harder target. The solid ground right now is mixed-precision training with 4-bit forward/backward GEMMs alongside 2-bit weight QAT. Public, reproducible evidence for full-pipeline native 2-bit training matching FP8 quality on frontier MoE models is still missing.

![Two paths: stored indices and matrix-multiply operands use different formats]({{ '/assets/en/two-bit-weight-dataflow.svg' | relative_url }})

## 1. Separate numbers across six boundaries

| Boundary | Question to answer | Engineering impact |
|---|---|---|
| File, SSD, network | How many packed bytes sit on disk or wire? | Governs load, transfer, and storage cost. Expanding everything at startup leaves steady-state HBM untouched |
| HBM residency | How many bits per weight once scales, codebooks, outliers, and alignment are counted? | Sets how many GPUs hold a replica, KV headroom, and off-chip traffic |
| Matrix-multiply inputs | What format do decoded weights W and activations A actually enter the engine in? | W2 storage can feed FP4×FP4, FP8×FP8, FP16, or INT8 paths, distinct from native INT2 |
| Accumulation and output | What precision do the accumulator, split partial sums, and output cast use? | Follow the actual instruction and kernel. Some SM100 block-scaled floating-point MMA modes still accumulate in FP32 with FP4 inputs |
| Mutable training state | What precision holds master weights, gradients, and optimizer moments? | Drives training memory, numerical stability, and convergence; inference weight bits tell you nothing here |
| Inference state | What format holds KV cache K/V, scales, and residual high-precision windows? | KV2 is orthogonal to W2. KIVI quantizes 2-bit K per channel and V per token, which addresses KV rather than W2A2 |

Under the [OCP MX specification](https://www.opencompute.org/documents/ocp-microscaling-formats-mx-v1-0-spec-final-pdf), MXFP4 pairs E2M1 elements with one E8M0 scale per 32 elements; MXFP8 uses 8-bit floating-point elements with the same 32-element shared scale. Without padding, they take **4.25 and 8.25 bits per element**. NVFP4 also uses E2M1, typically with 16-element blocks, E4M3 scales, and optional tensor-wide scaling; its within-block cost is **4.5 bits per element**, so count it separately from MXFP4. [NVIDIA format guide](https://developer.nvidia.com/blog/introducing-nvfp4-for-efficient-and-accurate-low-precision-inference/) · [PTX ISA](https://docs.nvidia.com/cuda/parallel-thread-execution/index.html) · [KIVI](https://arxiv.org/abs/2402.02750).

“2-bit” itself covers at least three formats:

- **Scalar INT2 or nonuniform 2-bit codes.** Four codes per weight. One shared 8-bit scale per 32 weights brings actual cost to 2.25 bits per weight; an 8-bit zero point pushes it to 2.50. Outliers quickly squeeze usable codes. INT2 values are integer codes and need separate handling from FP4 bit patterns.
- **Ternary.** BitNet uses −1, 0, and +1, with a fixed-length information lower bound of log₂3≈1.585 bits per symbol. Packing four weights into a byte still takes 2 bits, and real models add unquantized layers and metadata on top. It is a ternary alphabet, separate from IEEE FP2.
- **Vector codebooks.** An 8-bit index selects one of 256 four-dimensional vectors, averaging 2 index bits per weight. Four coordinates are picked jointly, offering more freedom than four scalar levels each. A 256×4 FP4 codebook occupies 512 B; amortized across a 128×128 weight block, the dictionary alone adds 0.25 bits per weight before scales. Richer lookups, rotations, and outlier residuals can help accuracy while raising data-path cost.

## 2. Three inference data paths

**Path A: W2 indices → W4 operands + A4 → native FP4 GEMM.** Calibration and codebook design happen offline. At runtime, compressed tiles move from HBM into on-chip buffers, codebook lookup yields E2M1 values alongside block scales, activations take a matching quantization path, and matrix engines run block-scaled dot products with kernel-defined reduction and output. For decode, I would fuse tile reconstruction inside the projection kernel to avoid writing a full FP4 matrix back out. In prefill, multiple tokens often hit the same expert; batch-expanding hot experts before grouped GEMM amortizes decode overhead at the expense of temporary HBM footprint and traffic.

**Path B: W2 indices → W8 operands + A8 → native FP8 GEMM.** Good fit for activation-sensitive layers, hardware with strong FP8 throughput, or cases where FP4 rounding dominates error. Losslessly widening the same W2 reconstruction to W8 leaves the compressed weight information unchanged; real gains come from A8, scale layout, or building a codebook that reconstructs straight to FP8 more accurately. The last option changes the quantizer and needs its own control arm. Native support for FP4 weights with FP8 activations varies by platform: plain FP8, MXFP8, and mixed-width instructions are three distinct backends. Verify the exact GPU/NPU SKU, op, scale layout, and dispatched kernel rather than multiplying peak specs. Public code also includes FP16/BF16 and INT8 dequantization paths, each separate.

**Path C: Skip floating-point matmuls.** Ternary models can run on CPUs with lookup tables, integer dots, and add/subtract. On GPUs, operands can split into bit planes for binary dot products followed by shift-add. An unsigned 2×2-bit dot product splits into four terms weighted 1, 2, 2, and 4, with separate corrections for signs and zero points. Semantically that is W2A2, assembled from lower-level instructions rather than a single native INT2 MMA; packing, partial-sum reduction, and overflow bounds all affect output. [APT-LLM](https://arxiv.org/html/2508.19087) reports low-bit matrix microbenchmarks, while full LLM quality at A2 remains open. Public hardware tables tell a consistent story: NVIDIA's Blackwell/Rubin Tensor Core matrix omits native INT2/FP2; AMD CDNA4's public path centers on block-scaled FP4/FP8; CANN documents MXFP4/MXFP8 quantization formats for Ascend 950PR/DT. The AMD and Ascend docs cover hardware format support, so general fused W2 lookup serving kernels still need separate verification. [NVIDIA](https://www.nvidia.com/en-us/data-center/tensor-cores/) · [AMD](https://github.com/AMD-AGI/GEAK/blob/main/perf_knowledge/hardware/cdna4_mi350/matrix_core_blockscale.md) · [CANN](https://www.hiascend.com/doc_center/source/en/CANNCommunityEdition/910/devaids/amct/atlasamct_16_0049.html).

## 3. MXCode: the closest measured hardware run

[Microsoft and Carnegie Mellon University's MXCode v2](https://arxiv.org/html/2611.00403v2) applies gradient-free PTQ to frozen pretrained weights across three variants: **PostScale** learns a codebook and then quantizes it to FP4; **PreScale** extracts block scales first and learns a codebook on normalized weights; **PreScale+** compresses the scales further. Quality evaluations used compatible numerical emulation on Qwen3-235B, DeepSeek-R1 671B, and GLM-5.2 753B. Actual GB300 serving ran Qwen3-235B, without a PreScale+ kernel. The native FP4 baseline was E4M3-B16-FP4 because the stack lacked a resident E8M0-B32 native MoE baseline, so the rightmost column changes both weight compression and block-scale format.

| One GB300, 32K input / 1K output, author-reported | Native FP4 E4M3-B16 | MXCode E4M3-B16 | MXCode E8M0-B32 |
|---|---:|---:|---:|
| No prefix cache, C1, input+output throughput (thousand tok/s) | 1.77 | 2.00 | 2.03 |
| Same condition, mean TPOT vs native FP4 | Baseline | −15.1% | −16.7% |
| No prefix cache, C32, input+output throughput (thousand tok/s) | 4.70 | 4.84 | 4.96 |
| Complete 32K/1K contexts fitting at C32 | 20 | 31 | 31 |
| Separate 28-document prefix-reuse workload, P90 TTFT (s) | 8.688 | 0.486 | 0.477 |
| Same reuse workload, complete prefix hit rate | 73.4% | 100% | 100% |

Break those numbers into three lessons:

1. **Capacity is the most reliable win.** Across four-GPU layouts, model-load footprint dropped by up to roughly half versus native FP4. Freed HBM buys more KV cache, or smaller TP groups with extra DP replicas. That figure covers model-load memory, leaving KV and service runtime overhead separate.
2. **Low-concurrency decode speeds up noticeably, far short of 2×.** At C1, mean TPOT drops 15–17% while TTFT stays within 1%. At C32, aggregate throughput climbs just 3–6%, and larger active batches can degrade per-user TPOT.
3. **The 94.5% P90 TTFT drop comes from crossing a cache working-set cliff.** BF16 KV slots expand from roughly 720,000 to 1.11 million, lifting complete prefix hits on the 28-document reuse workload from 73.4% to 100% and cutting repeated prefill. On the kernel side, explicit weight reconstruction consumes 20.4% of MXCode's prefill expert-layer GPU time; even driving that cost to zero caps that expert layer at 1/(1−0.204)≈1.26×.

Quality checks need task-level visibility beyond averages. On Qwen3-235B HumanEval, the native E4M3-B16 FP4 baseline hit 96.95%, while the three W2 variants ranged from 90.24% to 98.17%. Task choice, quantizer variant, and error bars all swing the call. Ship gates should cover math, coding, tool calling, and long context, treating short-text perplexity strictly as a rough screen.

## 4. Choosing research code and open-source tools

| Path | Public implementation | Best fit and scope |
|---|---|---|
| Local, CPU, edge | [llama.cpp GGUF](https://github.com/ggml-org/llama.cpp/wiki/Tensor-Encoding-Schemes) IQ2_XXS (2.0625 BPE for quantized tensors); [microsoft/BitNet](https://github.com/microsoft/BitNet) | Fast way to get a prototype running. Mixed higher-precision layers push full GGUF files above 2.0625 BPE; BitNet uses purpose-trained ternary models rather than post-training-compressed BF16 |
| GPU scalar W2 | [HQQ / GemLite](https://github.com/dropbox/gemlite) A16W2_HQQ_INT | Useful baseline for unpack overhead and A16 fallback. Individual Linear support needs separate checks for full MoE, target GPU SKU, and serving backend |
| GPU vector W2 | [QuIP#](https://github.com/Cornell-RelaxML/quip-sharp), [QTIP](https://arxiv.org/html/2406.11235), [AQLM](https://arxiv.org/abs/2401.06118), [VPTQ](https://github.com/microsoft/VPTQ) | QTIP uses trellises to cut lookup traffic or generate codes via compute; AQLM uses additive codebooks with a Transformers interface; VPTQ ships mixed-bit DeepSeek-V3 examples. Formats, kernels, quality, and runtimes remain distinct |
| Measured low-bit INT path | [BitNet W2A8 GPU kernel](https://github.com/microsoft/BitNet/blob/main/gpu/README.md) | Author-reported A100 40GB projection shapes hit 1.27–3.63× over BF16; end-to-end generation compares against similarly sized BF16 Gemma (different model and precision baseline), and A8 here is integer rather than MXFP8 |
| Frameworks and primitives | [Transformers AQLM](https://huggingface.co/docs/transformers/main/quantization/aqlm), [vLLM support matrix](https://docs.vllm.ai/en/stable/features/quantization/), [CUTLASS SM100](https://github.com/NVIDIA/cutlass/blob/main/media/docs/cpp/blackwell_functionality.md) | Verify version, actual kernel dispatch, and on-device packed residency first. CUTLASS supplies FP4 matrix primitives; MXCode W2 formats and paper kernels still need custom integration and packaging |

One QTIP paper benchmark illustrates how wide the software spread is. On RTX 6000 Ada at batch 1 running Llama 2-70B, 2-bit AQLM, QuIP#, and QTIP hit 8.78, 22.2, and 23.5 tok/s while FP16 runs out of memory. Under the same “2-bit” label, kernel engineering outweighs the nominal bit width. Those single-card batch-1 numbers sit in a different regime from GB300 serving throughput.

## 5. A reproducible capacity and speed model

Use decimal GB and count weights only (KV, activations, workspace, and unquantized parameters sit outside this estimate). For a hypothetical 70B model where every parameter compresses:

- BF16: **140 GB**
- MXFP4 (4.25 bits): **37.19 GB**
- W2 including metadata (2.25 bits average): **19.69 GB**
- Keeping 10% at 8.25 bits: **2.85 bits average, 24.94 GB**

Keeping W2 resident alongside a full expanded FP4 copy in HBM takes roughly **56.88 GB**, worse than storing FP4 directly. Packing W2 only on SSD still trims load and transfer traffic while leaving steady-state HBM at the unpacked size.

For speed, holding shape and effective bandwidth constant, the **weight-read stream alone** tops out at 4.25/2.25≈**1.89×**. If weight reads account for 60% of the original critical path with everything else unchanged and zero unpack cost, end-to-end speedup caps around 1/[0.40+0.60×(2.25/4.25)]≈**1.39×**. Once **non-overlapped** decoding, reordering, and sync overhead exceeds **28.2%** of original total time, the gain vanishes. In high-concurrency prefill with large M, weights get reused across many tokens, pushing the bottleneck toward GEMM, on-chip bandwidth for reconstructed tiles, or routing imbalance; memory still shrinks while tokens/s may stay flat.

MoE adds one more rule: **total parameters set residency, active parameters bound per-token compute, and actual weight reads per step depend on how many distinct experts are touched, where they sit, and whether they remain on chip.** Estimate HBM traffic from distinct experts touched per step, and budget EP All-to-All activation traffic separately. Log four items in every experiment: experts touched per GPU, M per expert, real HBM read/write bytes, and reconstruction time share.

## 6. Training at 2 bits: frozen weights vs mutable master weights

**Split the three matmuls first.** For Y=XW, Fprop consumes X and W, Dgrad consumes dY and Wᵀ, and Wgrad consumes Xᵀ and dY. W2 codebooks and scales typically align along K, so transposing breaks grouping; flipping a pointer changes numerical semantics. Getting W2→A4/A8 forward working leaves both backward passes as separate problems. Wgrad in particular reduces across tokens and batches, where shared scales and outliers easily drown small useful gradients. Track error, accumulation, output, optimizer updates, and tokens to target loss separately.

- **QAT on a trained model.** Forward simulates exported discrete weights, and backward usually uses an STE to send gradients to high-precision masters. ParetoQ finds in a unified research setting that below 4 bits, direct PTQ often falls short and both training budget and quantization grids matter heavily; its 2-bit speed measurement uses ExecuTorch CPU kernels. E8-QAT applies an implicit eight-dimensional lattice to W2: on Qwen3.6-35B-A3B, its six-task average is 76.95 versus 75.97 for same-width LC-QAT. Its reported 1.97× decode speedup compares each format at its maximum feasible batch, distinct from fixed-concurrency single-token latency. The core distinction holds: **training a model to tolerate W2 leaves every training step itself at higher precision.** [ParetoQ](https://arxiv.org/html/2502.02631) · [E8-QAT v1](https://arxiv.org/html/2610.27699v1).
- **Pretraining low-bit weights from scratch.** Microsoft BitNet b1.58 2B4T trained a roughly 2B ternary model from scratch on 4T tokens. That proves the approach yields a usable model at that scale; quality parity on 100B/trillion-scale MoE and moving gradients, optimizer states, and master weights to 2 bits remain open. [Report](https://arxiv.org/html/2504.12285).
- **Compressing snapshots, freezing bases, and using adapters.** A frozen base genuinely cuts residency and base optimizer memory while LoRA or adapters update at higher precision. Compressing checkpoints or network snapshots trims bytes too, though per-GPU recovery workspace, restore accuracy, and restart latency need separate line items—a 2-bit export is lossy and sits outside lossless training recovery. In RL where rollout and learner follow different numerical paths, compare per-token logprobs, KL, routing distributions, and learning curves rather than string-level outputs.
- **4-bit training is the closer calibration point.** [DeepSeek-V4](https://arxiv.org/html/2606.19348v1) quantizes FP32 master expert weights to FP4, runs learner math in FP8, and propagates gradients back to masters; inference and RL rollout read FP4 weights directly to cut traffic. That cleanly separates compression precision from compute precision at W4. [AMD's MI355X MXFP4 8B study](https://arxiv.org/html/2605.09825), matching FP8 at validation PPL 3.3, needs 8–9% more tokens for Fprop-only, 10–11% with Dgrad added, and 26–27% with Wgrad added; deterministic Hadamard brings the full three-stage overhead back to 8–9%. [NVIDIA's NVFP4 12B/10T report](https://arxiv.org/html/2509.25149) likewise relies on mixed precision and Wgrad stabilization, keeping select layers in BF16. Both 4-bit recipes provide useful calibration points, while 2-bit convergence needs fresh testing.

**Check the training-memory math:** suppose each parameter holds a 4 B FP32 master, 2 B BF16 gradient, 8 B across two FP32 Adam moments, and a 2 B BF16 working copy—16 B total. Replacing only that final BF16 working copy with 2.25 bits drops the total to 14.28125 B, roughly a **10.7%** static reduction, nowhere near 8×. Real savings depend on optimizer, sharding, recomputation, buffers, and copy elision. Judge training speed by **GPU/NPU-hours to the same validation loss**: if low precision takes 9% more tokens, effective tokens/s needs at least a 9% bump just to break even.

## 7. Recommended verification sequence

1. **Lock down weight semantics before swapping matmuls.** On one model, establish BF16, mature W4A4, and existing FP8 baselines. Pass the same W2 indices through a high-precision reference decoder to confirm numerics, then compare W2→FP4 against W2→FP8. Change one variable at a time to keep codebook, activation precision, and memory layout cleanly attributed. Try mixed 2/3/4/8-bit precision starting with MoE expert linear weights; keep routing, sensitive attention projections, and boundary layers at baseline precision and decide via ablation—cold experts can still matter to quality.
2. **Split decode and prefill kernels by M.** Sweep M=1, 4, 16, 64, and 256 with realistic sparse routing and aligned shapes. In decode, track packed read bandwidth, codebook hit rate, on-chip LUT reconstruction, and TPOT. In prefill, compare in-tile reconstruction, per-expert pre-expansion, and direct FP4 side by side. Without fusion, pilot a hybrid setup first: keep hot experts in FP4 and cold experts in W2 to avoid expanding a full replica. Track effective bandwidth, dual-copy residency, and overlap between unpack and GEMM; cite MFU or fraction of peak only against matched kernel precision and workload.
3. **Separate same-topology runs from topology-repacked runs.** Round one locks TP/EP, KV budget, batch size, request trace, and input/output lengths. Round two spends freed HBM on KV or DP, measuring goodput (effective tok/s) under fixed TTFT/TPOT SLOs, energy per million compliant output tokens, prefix hit rate, and P95/P99 latency. Account for cache-capacity gains and matrix-math gains separately.
4. **Stage training changes.** Start with a frozen base or small QAT pilot and confirm reproducible export. Then open Fprop→Dgrad→Wgrad one stage at a time, recording convergence, numerical exceptions, and real step time, with precision checks across steps, nodes, and restarts. **For procurement and hardware roadmap priority, I would saturate today's FP4/FP8 engines before betting on native INT2.** On a spec sheet, look past a lone “2-bit TOPS” headline and ask for decoded indices per cycle, codebook bandwidth and capacity, scale broadcast, tile-feeding queues, transient memory, and sustained throughput.

In the end, two hard metrics decide 2 bits: **how many weight bytes actually stop crossing HBM**, and **how many more compliant tokens each GPU delivers at steady quality and latency**. Hit both, and today's FP4/FP8 Tensor Cores are enough to ship a production system.
