---
title: "2-bit weights, FP4 or FP8 math: How far can LLM quantization go?"
date: "2026-12-07T11:10:00+08:00"
summary: "A practical guide to low-bit weight residency, FP4/FP8 delivery, training convergence and what MXCode actually measured."
section: "explainer"
label: "Model quantization"
tags: ["Low precision", "Quantization", "Inference", "Training systems"]
demo: false
permalink: "/en/2026/12/07/two-bit-weights-fp4-fp8-inference-training/"
translated_on: '2026-12-26'
source_sha256: 6f9b49083357356b224d235152752a4fe2341dc41cec9f901096bbebcee0b43f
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
editorial_version: v2
last_modified_at: '2026-12-26'
---


## Bottom line: 2 bits is the next weight-storage tier, not necessarily the next matrix-multiply precision

Here is the engineering route I would bet on: keep weights resident in HBM at roughly 2 bits per parameter, reconstruct FP4 or FP8 tiles on the fly, and feed existing matrix engines. [MXCode v2](https://arxiv.org/html/2611.00403v2) already proved out the first half: it pairs roughly 2-bit expert-weight indices with native FP4×FP4 and runs Qwen3-235B on a single GB300. This is not native INT2, and it does not make every layer twice as fast as native FP4. An FP8 exit path also deserves a controlled quality and throughput comparison on the same weights. The paper does not provide equivalent end-to-end evidence for W2→MXFP8, so don't assign it the same maturity.

**For training, compressing frozen weights, compressing snapshots, and using quantization-aware training (QAT) to produce exportable W2 weights are all useful; running forward, backward, gradients and optimizer updates at 2 bits is a different claim.** The stronger evidence today is for mixed-precision training with 4-bit GEMMs and QAT for 2-bit weight export. We found no reproducible public evidence of fully native 2-bit training at matched quality against FP8 that can be extrapolated to frontier MoE. Sources checked through December 7, 2026; no target-hardware reruns by LLMNews.

![Two paths: stored indices and matrix-multiply operands use different formats]({{ '/assets/en/two-bit-weight-dataflow.svg' | relative_url }})

## 1. Ask for six separate numbers

| Boundary | What to ask | Engineering consequence |
|---|---|---|
| File, SSD, network | How many actual packed bytes? | Improves loading, transfer and storage; no steady-state HBM gain if fully expanded at startup |
| HBM residency | Effective bits per weight including scales, codebooks, outliers and padding? | Determines placement, KV headroom and external memory traffic |
| Matrix-multiply inputs | What formats actually enter the engine for weights and activations? | W2 storage can feed FP4×FP4, FP8×FP8, FP16 or INT8 paths; not necessarily native INT2 |
| Accumulation and output | What precision is used in the instruction, split reductions and final cast? | Read the instruction and kernel. For example, some SM100 block-scaled floating-point MMA modes use FP32 accumulation |
| Mutable training state | What are the formats for master weights, gradients and optimizer moments? | Determines training memory, stability and convergence; inference weight precision cannot answer this |
| Inference state | What are the K/V cache, scale and residual high-precision window formats? | KV2 is orthogonal to W2. KIVI quantizes 2-bit K per channel and V per token, which does not imply W2A2 |

The [OCP MX specification](https://www.opencompute.org/documents/ocp-microscaling-formats-mx-v1-0-spec-final-pdf) defines MXFP4 as E2M1 elements with one E8M0 scale per 32 elements; MXFP8 has 8-bit floating-point elements and the same scale granularity. Without padding, they take **4.25 and 8.25 bits per element**. NVFP4 also uses E2M1, but typical blocks hold 16 values and use E4M3 scales, with possible tensor-wide scaling on top. Its within-block figure is 4.5 bits per element, not the MXFP4 figure. [NVIDIA format guide](https://developer.nvidia.com/blog/introducing-nvfp4-for-efficient-and-accurate-low-precision-inference/) · [PTX ISA](https://docs.nvidia.com/cuda/parallel-thread-execution/index.html) · [KIVI](https://arxiv.org/abs/2402.02750).

“2-bit” can itself describe several representations:

- **Scalar INT2 or nonuniform 2-bit codes.** Four codes per weight. One shared 8-bit scale per 32 weights brings actual cost to 2.25 bits per weight; an 8-bit zero point pushes it to 2.50. Outliers can consume much of the useful range. INT2 codes cannot simply be reinterpreted as FP4 bit patterns.
- **Ternary.** BitNet uses −1, 0 and +1. The alphabet corresponds to log₂3≈1.585 bits per symbol under ideal packing across weights; a simple four-weights-per-byte layout still takes 2 bits. Actual files also contain metadata and unquantized layers. This is not IEEE FP2.
- **Vector codebooks.** An 8-bit index can select one of 256 four-dimensional vectors: 2 index bits per weight on average, but coordinates are selected jointly rather than limited individually to four values. A 256×4 FP4 codebook occupies 512 B; amortized across a 128×128 weight block, the dictionary alone adds 0.25 bits per weight before scales. More involved lookup, rotations or sparse residuals can improve quality but increase data-path overhead.

## 2. Three inference data paths

**A. W2 indices → W4 operands + A4 → native FP4 GEMM.** Calibrate and build the codebook offline. Bring a compressed tile from HBM into on-chip storage, look up E2M1 values, fetch block scales, quantize activations compatibly, and execute a block-scaled dot product with the kernel's reduction and output rules. In decode, try reconstructing inside projection so the whole FP4 matrix never needs to be written out. In prefill, multiple tokens often reuse an expert: reconstructing hot experts before grouped GEMM can amortize decoding but costs transient HBM and extra traffic.

**B. W2 indices → W8 operands + A8 → native FP8 GEMM.** Consider this for activation-sensitive layers, platforms with a strong FP8 path, or where FP4 rounding dominates. Losslessly widening values from the same W2 reconstruction **does not recover information lost during compression**. Gains can come from A8, scale layout, or a new codebook that reconstructs more accurately to FP8. The last one changes the quantizer and needs its own experimental arm. FP4 weights plus FP8 activations are not automatically a native instruction: ordinary FP8, MXFP8 and mixed-width instructions are different backends. Verify the SKU, operator, scale layout and dispatched kernel. FP16/BF16 reconstruction and integer INT8 are separate paths too.

**C. Avoid those floating-point GEMMs.** Ternary arithmetic may use table lookup, integer dot products and additions/subtractions. A GPU can also decompose low-bit operands into binary dot products and shift-add the results. An unsigned 2×2-bit dot product splits into four terms weighted 1, 2, 2, and 4, with separate corrections for signs and zero points. This is semantically W2A2, not one native INT2 MMA, and packing, reduction and overflow bounds matter. [APT-LLM](https://arxiv.org/html/2508.19087) demonstrates low-bit GEMM microbenchmarks, not general LLM quality at A2. NVIDIA's public Blackwell/Rubin Tensor Core table does not list native INT2/FP2. AMD's public CDNA4 path includes block-scaled FP4/FP8, and CANN lists MXFP4/MXFP8 quantization formats for Ascend 950PR/DT. Neither latter fact establishes a general fused W2 serving kernel. [NVIDIA](https://www.nvidia.com/en-us/data-center/tensor-cores/) · [AMD](https://github.com/AMD-AGI/GEAK/blob/main/perf_knowledge/hardware/cdna4_mi350/matrix_core_blockscale.md) · [CANN](https://www.hiascend.com/doc_center/source/en/CANNCommunityEdition/910/devaids/amct/atlasamct_16_0049.html).

## 3. MXCode: the closest measured hardware run

[Microsoft and Carnegie Mellon University’s MXCode v2](https://arxiv.org/html/2611.00403v2) uses gradient-free PTQ on frozen pretrained weights. **PostScale** learns a codebook and then quantizes it to FP4. **PreScale** extracts block scales first, then learns a codebook for normalized weights. **PreScale+** also compresses the scales. Quality tests used compatible numerics in emulation for Qwen3-235B, DeepSeek-R1 671B and GLM-5.2 753B; these were not all run on GB300. The hardware serving test used Qwen3-235B and did not include a PreScale+ kernel. Its resident native FP4 baseline was E4M3-B16-FP4; the paper did not identify a compatible resident E8M0-B32 vendor MoE baseline in that stack. The last column is therefore not a strictly same-format storage-only comparison.

| One GB300, 32K input / 1K output, author-reported | Native FP4 E4M3-B16 | MXCode E4M3-B16 | MXCode E8M0-B32 |
|---|---:|---:|---:|
| No prefix cache, C1, input+output throughput (thousand tok/s) | 1.77 | 2.00 | 2.03 |
| Same condition, mean TPOT vs native FP4 | Baseline | −15.1% | −16.7% |
| No prefix cache, C32, input+output throughput (thousand tok/s) | 4.70 | 4.84 | 4.96 |
| Complete 32K/1K contexts that fit at C32 | 20 | 31 | 31 |
| Separate 28-document prefix-reuse workload, P90 TTFT (s) | 8.688 | 0.486 | 0.477 |
| Same reuse workload, complete prefix hit rate | 73.4% | 100% | 100% |

Read the results three ways:

1. **Capacity is the most reliable win.** Across four-GPU layouts, model-load footprint dropped by up to roughly half versus native FP4. Freed HBM buys more KV cache, or smaller TP groups with extra DP replicas. This is model-load memory, not total service memory.
2. **Low-concurrency decode gains are real but nowhere near 2×.** At C1, mean TPOT improves about 15–17% and TTFT stays within 1%. At C32, aggregate throughput improves only about 3–6%; TPOT for individual users can worsen with a larger active batch.
3. **The 94.5% figure is a cache-capacity threshold, not a kernel speedup.** BF16 KV capacity goes from roughly 720,000 to 1.11 million token slots. Complete hits cover the working set and cut repeated prefill. Meanwhile explicit weight reconstruction consumes 20.4% of MXCode's prefill expert-layer GPU time. Completely removing that part would cap the ideal speedup of that expert layer at 1/(1−0.204)≈1.26×, not a whole-model result.

Quality is not captured by an average alone. On Qwen3-235B HumanEval, the native E4M3-B16 FP4 baseline hit 96.95%, while the three W2 variants ranged from 90.24% to 98.17%. Individual tasks, quantizer and uncertainty matter. Release gates should cover math, coding, tool use and long context, not just short-text perplexity.

## 4. Research and software to try

| Path | Public implementation | Good use and limitations |
|---|---|---|
| Local, CPU and edge | [llama.cpp GGUF](https://github.com/ggml-org/llama.cpp/wiki/Tensor-Encoding-Schemes) IQ2_XXS (2.0625 BPE for encoded tensors); [microsoft/BitNet](https://github.com/microsoft/BitNet) | Practical first pilots. Mixed GGUF layers mean the whole file need not match its tensor-type bit width; BitNet uses a purpose-trained ternary model, not arbitrary BF16 converted after training |
| GPU scalar W2 | [HQQ / GemLite](https://github.com/dropbox/gemlite) A16W2_HQQ_INT | Baseline for unpack cost and A16 fallback. A Linear implementation does not guarantee support for a full MoE, every SKU or any serving runtime |
| GPU vector W2 | [QuIP#](https://github.com/Cornell-RelaxML/quip-sharp), [QTIP](https://arxiv.org/html/2406.11235), [AQLM](https://arxiv.org/abs/2401.06118), [VPTQ](https://github.com/microsoft/VPTQ) | QTIP uses trellises to reduce lookup traffic or compute code values; AQLM uses additive codebooks and has a Transformers interface; VPTQ has mixed-bit DeepSeek-V3 examples. Formats, kernels, quality and runtime are not interchangeable |
| Measured integer path | [BitNet W2A8 GPU kernel](https://github.com/microsoft/BitNet/blob/main/gpu/README.md) | Author-reported A100 40GB projection shapes show 1.27–3.63× vs BF16; generation comparison uses similarly sized BF16 Gemma, not same-model quality or native FP4. A8 here is not MXFP8 |
| Frameworks and primitives | [Transformers AQLM](https://huggingface.co/docs/transformers/main/quantization/aqlm), [vLLM support matrix](https://docs.vllm.ai/en/stable/features/quantization/), [CUTLASS SM100](https://github.com/NVIDIA/cutlass/blob/main/media/docs/cpp/blackwell_functionality.md) | Verify version, kernel dispatch and actual packed residency. FP4 matrix primitives do not imply an MXCode W2 frontend; a paper implementation is not necessarily pip-installable |

One benchmark illustrates the software spread. On RTX 6000 Ada at batch 1, the QTIP paper reports 8.78, 22.2 and 23.5 tok/s for 2-bit AQLM, QuIP# and QTIP on Llama 2-70B. FP16 ran out of memory. Implementation can matter more than the shared bit-width label. Do not divide these numbers by the GB300 service throughput.

## 5. A reproducible capacity and speed model

Use decimal GB. Exclude KV, activation and workspace bytes and unquantized weights; do not treat these assumptions as product specs. If all 70B parameters were compressible, BF16 would take 140 GB, 4.25-bit MXFP4 **37.19 GB** and a W2 format averaging 2.25 bits with overhead **19.69 GB**. Leaving 10% at 8.25 bits produces an average of **2.85 bits and 24.94 GB**. Keeping W2 resident alongside a full expanded FP4 copy in HBM takes roughly **56.88 GB**, worse than storing FP4 directly. Packing only the SSD representation still saves transfer bytes but does not deliver this HBM gain.

At the same shapes and effective bandwidth, the theoretical improvement in the **weight-read stream alone** is 4.25/2.25≈1.89×. If reads account for 60% of the old critical path and the other costs do not change, the ideal speedup before unpack is 1/[0.40+0.60×(2.25/4.25)]≈**1.39×**. Newly exposed decode, rearrangement and synchronization that exceed about 28.2% of the old total time erase the gain. At high-M prefill, weights are reused across more tokens. GEMM, on-chip movement of reconstructed tiles or routing imbalance may dominate instead. Capacity can still improve without higher tokens/s.

For MoE, **total parameters determine residency, active parameters constrain per-token computation, and the actual step reads depend on the distinct experts touched, placement and on-chip reuse.** Do not multiply activated parameters by concurrency to estimate HBM traffic, or interpret saved expert-weight bytes as saved EP activation All-to-All bytes. Track experts touched per device, rows per expert, real HBM reads and writes, and time spent reconstructing.

## 6. Training: frozen weights are not updatable master weights

**Split the three matmuls first.** For Y=XW, Fprop consumes X and W, Dgrad consumes dY and Wᵀ, and Wgrad consumes Xᵀ and dY. W2 codebooks and scales are often laid out along K. Transposition changes groups; it is not just a pointer change with the same rounding semantics. Successful W2 forward computation with A4 or A8 does not establish either backward stage at the same storage precision. Wgrad in particular reduces across tokens and batches, where shared scales and outliers easily drown small useful gradients. Track error, accumulation, output, optimizer updates, and tokens to target loss separately.

- **QAT on a trained model.** Forward simulates exported discrete weights, and backward usually uses an STE to send gradients to high-precision masters. ParetoQ finds that budget and quantization grids matter below 4 bits; its 2-bit speed data uses ExecuTorch CPU kernels, not GPU FP2. E8-QAT uses an implicit eight-dimensional lattice: Qwen3.6-35B-A3B averages 76.95 across six tasks vs 75.97 for same-width LC-QAT. The reported 1.97× decoding throughput is at each format's maximum feasible batch, not fixed-concurrency single-token latency. **Being trained to tolerate W2 is not doing every training step at 2 bits.** [ParetoQ](https://arxiv.org/html/2502.02631) · [E8-QAT v1](https://arxiv.org/html/2610.27699v1).
- **Pretraining low-bit weights from scratch.** Microsoft BitNet b1.58 2B4T trained a roughly 2B ternary model from scratch on 4T tokens. That is evidence that this class of models can work; it does not establish parity at 100B/trillion-scale MoE, or 2-bit gradients, optimizer states and master weights. [Technical report](https://arxiv.org/html/2504.12285).
- **Compressing snapshots, freezing bases, and using adapters.** A frozen base genuinely cuts residency and base optimizer memory while LoRA or adapters update at higher precision. Compressing checkpoints or transfers alone saves bytes, but recovery workspace, numerical accuracy and restart latency remain. A 2-bit export is not a lossless restart point. For RL with different arithmetic paths, compare sampled-token log probabilities, KL, routing and learning curves rather than just matching output strings.
- **4-bit training is the closer calibration point.** [DeepSeek-V4](https://arxiv.org/html/2606.19348v1) quantizes FP32 master expert weights to FP4, runs learner math in FP8, and propagates gradients back to masters; inference and RL rollout read FP4 weights directly to cut traffic. It illustrates separating compression and arithmetic, but it is W4, not W2. [AMD MI355X MXFP4 8B](https://arxiv.org/html/2605.09825), at validation perplexity 3.3 versus FP8, needs 8–9% more tokens with Fprop only, 10–11% after adding Dgrad and 26–27% after adding Wgrad; deterministic Hadamard in that study brought all-three overhead back to 8–9%. [NVIDIA's NVFP4 12B/10T report](https://arxiv.org/html/2509.25149) also uses mixed precision and Wgrad stabilization, retaining some layers in BF16. Neither recipe says 2 bits will converge similarly.

**A training-memory counterexample.** Suppose each parameter uses 4 B for a FP32 master, 2 B for a BF16 gradient, 8 B for two FP32 Adam moments, and 2 B for a BF16 working copy. Replacing only that last item with 2.25 bits takes 16 B down to 14.28125 B, a **10.7%** static reduction, not 8×. Real savings depend on optimizer, sharding, recomputation, buffers, and copy elision. For training efficiency measure GPU/NPU-hours at matched validation loss. If lower precision needs 9% more tokens, it needs at least 9% more useful tokens/s merely to break even on time.

## 7. Recommended verification sequence

1. **Lock down weight semantics before swapping matmuls.** On one model, establish BF16, mature W4A4, and existing FP8 baselines. Pass the same W2 indices through a high-precision reference decoder to confirm numerics, then compare W2→FP4 against W2→FP8. Changing codebook, activation precision and layout together obscures causality. Try mixed 2/3/4/8-bit precision starting with MoE expert linear weights; keep routing, sensitive attention projections, and boundary layers at baseline precision and decide via ablation—cold experts can still matter to quality. A cold expert is not necessarily unimportant.
2. **Separate decode and prefill by M.** Test M=1, 4, 16, 64 and 256 with realistic routing and alignment. For decode, study compressed bandwidth, lookup hits, on-chip reconstruction and TPOT. For prefill, compare reconstruct-in-tile, pre-expand by expert and direct FP4 in three arms. Without fusion, pilot a hybrid setup first: keep hot experts in FP4 and cold experts in W2 to avoid expanding a full replica. Record bandwidth, coexistence of both weight copies, and overlap with GEMM; don't label utilization or share of peak until the actual kernel precision and workload are matched.
3. **Separate same-topology runs from topology-repacked runs.** Round one locks TP/EP, KV budget, batch size, request trace, and input/output lengths. Then allow W2 to spend freed HBM on KV or DP. Record goodput within the same TTFT/TPOT SLOs, energy per million compliant output tokens, prefix hits and P95/P99. Do not confuse a cache-capacity gain with faster matrix math.
4. **Stage training changes.** Start with a frozen base or small QAT pilot, verify reproducible export, then test Fprop→Dgrad→Wgrad, checking convergence, numerical exceptions and actual step time. Compare output after different steps, nodes and restarts. **Hardware priority: feed today's FP4/FP8 engines more efficiently before assuming native INT2 is necessary.** Ask for useful index-decode rate, codebook bandwidth and capacity, scale broadcast, operand-delivery queues, transient memory and throughput, not simply “2-bit TOPS.”

The first hard metric for 2 bits is **how many weight bytes actually stop crossing HBM**. The second is **how many more tokens meet the quality and latency bar**. A useful deployment does not have to wait for a native 2-bit Tensor Core.
