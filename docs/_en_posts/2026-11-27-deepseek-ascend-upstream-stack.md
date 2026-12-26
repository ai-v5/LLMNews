---
layout: post
permalink: /en/2026/11/27/deepseek-ascend-upstream-stack/
title: "Two Months of DeepSeek Open Source: 950DT Communication, Low-Precision Kernels, and the V4.1 Inference Path"
date: 2026-11-27T18:23:00+08:00
last_modified_at: '2026-12-26'
summary: "Public changes to DeepEP-Ascend V1.1, DeepGEMM, FlashMLA, DeepSelect, DeepJIT, and DeepInfer show what 950DT EP bandwidth measures, which runtime paths use the new kernels, and what to test next in training and inference."
section: explainer
label: "DeepSeek source and Ascend systems"
tags: [DeepSeek, Ascend, 950DT, DeepEP, MoE, low precision, inference]
demo: false
sources:
  - title: "DeepEP-Ascend V1.1 merge #32"
    url: "https://github.com/deepseek-ai/DeepEP-Ascend/pull/32"
  - title: "DeepGEMM-Ascend November update #35"
    url: "https://github.com/deepseek-ai/DeepGEMM-Ascend/pull/35"
  - title: "FlashMLA Ascend fusion and head128 #255"
    url: "https://github.com/deepseek-ai/FlashMLA/pull/255"
  - title: "DeepInfer public mainline snapshot and submodules"
    url: "https://github.com/deepseek-ai/DeepInfer/tree/a679bb86ce36e883a98a97733492b686e5b9a08e/vendor"
  - title: "vLLM Ascend two-node 950DT V4.1 Flash deployment update"
    url: "https://github.com/vllm-project/vllm-ascend/pull/23365"
translated_on: '2026-12-26'
source_sha256: 50a2df96de71dc0661102e293e1cab6f98bcbaed0f0c38dbd7965ea7bd9d0e7e
editorial_version: v2
---


**Over the past two months, DeepSeek on Ascend has progressed from a collection of kernels to a V4.1 execution path that can be traced through source.** The 950 kernels and communication libraries appeared in late September, the DeepInfer offline engine in October, and a group of communication, attention, and fused MoE updates in late November. Reading the code reveals a constraint more consequential than the peak figures: **public DeepInfer mainline pins an older FlashMLA, and its model layer explicitly restricts fused attention to GPUs.** Availability in a library, a runnable model, and actual use of the new kernels in service each require their own evidence.

The review covers **September 27 through November 27, 2026**. Organization-wide search across [deepseek-ai's 47 public GitHub repositories](https://github.com/orgs/deepseek-ai/repositories) returned 66 candidate merged PRs. We also checked default-branch history, direct commits, and submodules in key repositories. The search count is not a count of all Git merges. Below, upstream mainline, upstream dev branches, ecosystem integrations, and author-reported measurements are kept distinct. We did not independently run NPU tests for this review.

## 1. What merged during these two months?

| Dates | Public repositories and changes | Significance for Ascend |
|---|---|---|
| Sep 29–30 | [DeepEP-Ascend initial publication](https://github.com/deepseek-ai/DeepEP-Ascend/tree/3b25377), [DeepGEMM-Ascend launch](https://github.com/deepseek-ai/DeepGEMM-Ascend/tree/8491bbb), [FlashMLA #229](https://github.com/deepseek-ai/FlashMLA/pull/229), [DeepSelect #23](https://github.com/deepseek-ai/DeepSelect/pull/23), [TileKernels v2.0 #34](https://github.com/deepseek-ai/TileKernels/pull/34) | Together these provide EP, low-precision GEMM, V4.1 sparse attention, TopK, and general quantization kernels on 950. FlashMLA also changed its cache format and removed older models and Hopper support from mainline. |
| Oct 14–20 | [DeepGEMM-Ascend #12](https://github.com/deepseek-ai/DeepGEMM-Ascend/pull/12), [TileKernels v2.1 #38](https://github.com/deepseek-ai/TileKernels/pull/38), [DeepInfer initial snapshot](https://github.com/deepseek-ai/DeepInfer/tree/d585e6542c0571176272d703f03c4807ae901284), [deepseek-recipe 0.2](https://github.com/deepseek-ai/deepseek-recipe/blob/93b0fd2/CHANGELOG.md) | Kernels added sparse/paged MQA scoring and GEMM interfaces. The engine supports offline V4.1-Flash-1017. The recipe handles prompt encoding and streaming parsing, including tool calls, continuations, reasoning sections, and logprobs. |
| Nov 3–24 | [EP #8](https://github.com/deepseek-ai/DeepEP-Ascend/pull/8), [DeepJIT #38](https://github.com/deepseek-ai/DeepJIT/pull/38), [#48](https://github.com/deepseek-ai/DeepJIT/pull/48), [#53](https://github.com/deepseek-ai/DeepJIT/pull/53) | Migration to the official SIMT API, parallel precompilation, and on-demand AICPU startup. PyTorch 2.13+ can use the stable C++ ABI to obtain the NPU stream. |
| Nov 26–27 | [DeepGEMM-Ascend #35](https://github.com/deepseek-ai/DeepGEMM-Ascend/pull/35), [FlashMLA #255](https://github.com/deepseek-ai/FlashMLA/pull/255), [DeepSelect #37](https://github.com/deepseek-ai/DeepSelect/pull/37), [DeepEP-Ascend V1.1 #32](https://github.com/deepseek-ai/DeepEP-Ascend/pull/32), [TileKernels v2.2 #51](https://github.com/deepseek-ai/TileKernels/pull/51) | Beyond individual operators, the changes cover attention and MoE fusion, FP32 TopK and reductions, redundant experts, and CP/DP communication primitives. The v2.2 source changes cover quantization, SwiGLU, mHC, Engram, and MoE gate paths on both backends. |

## 2. DeepEP-Ascend V1.1: from moving tokens to managing experts and multi-purpose comms

**Separate initialization from the data plane.** [Topology discovery](https://github.com/deepseek-ai/DeepEP-Ascend/blob/f5ea304/csrc/comm/topology.cpp#L127-L152) gets domain and plane information from the local CANN topology interface, then exchanges rank reports through a PyTorch ProcessGroup. Even a failed local probe participates in the exchange, avoiding a one-sided exception that leaves peers waiting. The new release removes direct HCCL runtime dependencies from HCOMM bootstrap, topology discovery, and the UBMEM channel. The [build still links](https://github.com/deepseek-ai/DeepEP-Ascend/blob/f5ea304/setup.py#L130) HCOMM, AscendCL, torch_npu, and topoaddrinfo. Applications may still use an HCCL ProcessGroup. Cross-scale-up-domain communication additionally requires a UB_RTP channel. A plane here is a topology concept in this communication stack and does not establish an Ethernet multi-rail or multiplane deployment.

DeepJIT's [AICPU bootstrap #48](https://github.com/deepseek-ai/DeepJIT/pull/48) loads the on-demand compiled loader into the application's AICPU scheduling process to access its URMA/UBMEM resources. Parallel precompilation separates compilation from the actual run. The authors report that [#53](https://github.com/deepseek-ai/DeepJIT/pull/53) passed AICPU and SIMD/SIMT functionality tests, among others, on 950/CANN 9.3/PyTorch 2.13. The stable ABI removes the relevant extension's **direct link** to `libtorch_npu.so`. Model execution still uses torch_npu. DeepEP-Ascend V1.1 pins DeepJIT at `b1221a1`, which predates #53. The latest standalone build capabilities are not V1.1 defaults.

![DeepEP-Ascend redundant experts: load statistics generate a slot map, original weights are prefetched to replicas, originals and replicas split tokens for the same logical expert, and replica gradients are accumulated into the original expert in FP32 using the map.]({{ '/assets/en/deepseek-ascend-eplb-module-flow.svg' | relative_url }})

*Algorithm diagram. *Algorithm diagram: follow logical expert E—routing selects physical slots, while weights and gradients travel on separate paths. The diagram connects V1.1 primitives and does not establish that a framework enables the sequence by default.* [View original diagram]({{ '/assets/en/deepseek-ascend-eplb-module-flow.svg' | relative_url }}).

**For training, follow the full data flow for redundant experts.** The [three public interfaces](https://github.com/deepseek-ai/DeepEP-Ascend/blob/f5ea304/deep_ep/buffers/ep.py#L642-L728) collect statistics and remap physical slots, prefetch weights to redundant slots, and use the same map to accumulate replicas' FP32 gradients back into the original expert. Prefetch submission, CQ completion, and the exit barrier are separate. The caller must explicitly wait on the correct handle. Remapping can relieve the slowest rank, but weight copies consume memory and bandwidth and backward propagation must collect gradients. A step accelerates only when the **critical-path** time saved exceeds the additional exposed work. The open code supplies primitives, without 100-GPU training convergence or end-to-end MFU gains.

**EP and Bucket have different capability boundaries.** V1.1 adds buffer resizing, FP32 combine, deterministic FP32 all-reduce, cross-domain Bucket reduce-scatter/all-gather, a CP ring, and standby-buffer takeover. CP ring and redundant-expert weight/gradient exchanges remain inside a scale-up domain. Bucket supports mixed domains, which does not establish hybrid EP dispatch/combine or EP graph capture. The [README limitations](https://github.com/deepseek-ai/DeepEP-Ascend/blob/f5ea304/README.md#ongoing) still mark PP/Engram experimental. Standby buffers and recoverable errors give callers more control without guaranteeing rollback-free continuation. Track the first successful collective and first completed optimizer update after recovery.

### What do the 300-plus GB/s results at EP64/128 measure?

| Scale | Dispatch | Combine |
|---|---:|---:|
| EP8 | 373–375 GB/s | 345–347 GB/s |
| EP64 | 323–327 GB/s | 294–298 GB/s |
| EP128 | 313–320 GB/s | 272–278 GB/s |

These figures come from the [DeepEP-Ascend README](https://github.com/deepseek-ai/DeepEP-Ascend/blob/f5ea304/README.md#performance) on 950DT, CANN 9.2, and a manually configured PoC HDK over an external Clos, with 16,384 tokens/rank capacity, hidden size 7168, top-6, 256 experts, FP8 dispatch, and BF16 combine. Ranges span ranks, not confidence intervals across runs. Each column uses its own stage duration including issue/drain and excluding the final epilogue. The [test numerator](https://github.com/deepseek-ai/DeepEP-Ascend/blob/f5ea304/tests/ep/test_ep.py#L412-L416) counts logical tensor bytes for received tokens **including local tokens**. It differs from board-level TX+RX counters, and the two GB/s figures cannot simply be added. The initial [`3b25377`](https://github.com/deepseek-ai/DeepEP-Ascend/blob/3b25377/README.md#performance) already had this table, so it is not a V1.1 A/B. A comparison should report logical bytes, physical link counters in both directions, full-call time, and exposed time for the whole layer separately.

## 3. Low precision: account for bit width, movement, and fusion separately

### DeepGEMM-Ascend: two different ceilings for 4-bit weights

![Large-shape dense GEMM microbenchmark on 950DT: 431 TFLOP/s for BF16 × BF16, 861 for FP8 × FP8 and FP8 × FP4, and 1701 for FP4 × FP4.]({{ '/assets/en/deepseek-ascend-bench-gemm.svg' | relative_url }})

*Diagram redrawn from the DeepGEMM-Ascend README linked below. A CANN 9.2 microbenchmark, separate from a November version comparison or a decode measurement.* [View original diagram]({{ '/assets/en/deepseek-ascend-bench-gemm.svg' | relative_url }}).

The [950DT cold-L2 large-matrix benchmark](https://github.com/deepseek-ai/DeepGEMM-Ascend/blob/fd5d22d/README.md#dense-gemm) uses M=4096, N=7168, K=16384 for every row:

| Multiplication inputs | Measured | Peak used by the project |
|---|---:|---:|
| BF16 × BF16 | 431 TFLOP/s | 432 TFLOP/s |
| FP8 × FP8 | 861 TFLOP/s | 865 TFLOP/s |
| FP8 × FP4 | 861 TFLOP/s | 865 TFLOP/s |
| FP4 × FP4 | 1,701 TFLOP/s | 1,730 TFLOP/s |

At this large shape, **W4A8 and W8A8 have the same matrix throughput ceiling**. W4A8 also reduces weight size and may save movement at small M. The table cannot promise a small-M speedup, and the W4A4 row's 1,701T does not apply to W4A8. In the same FP8 benchmark at N=2112 and K=7168, M=128 yields only **258T**, rising to **790T** at M=4096. During real decode, expert-token skew splits each group's M even further. The README measurements use CANN 9.2. The November source requires at least **CANN 9.3.0**. These figures cannot represent a gain from #35.

The [November implementation](https://github.com/deepseek-ai/DeepGEMM-Ascend/pull/35) is particularly interesting for cutting rereads, writes, and serial stages. MegaMoE fuses dispatch, two grouped GEMMs, SwiGLU, and combine, with optional FP32 RMSNorm after combine and paths for skew and low-latency decode. Shifted mHC inference supports NPU graph replay. FP8 stochastic rounding is optional in selected output epilogues. That does not establish FP8 gradients across the training graph or convergence. A portability detail matters: Ascend packs UE8M0 scales in pairs along K into int16 and uses MN-major layout. **Compatible interfaces do not imply interchangeable weights, scales, or KV layouts.**

### FlashMLA and DeepSelect: measure the whole DSA chain

![DSA data path: MQA scoring, TopK position selection, and indexed sparse KV reads. After checking versions and flags, inspect the kernels actually invoked.]({{ '/assets/en/deepseek-ascend-dsa-stack.svg' | relative_url }})

*Redrawn from the public call chain below; module names map to concrete implementations, while versions and fusion paths vary by engine.* [View original diagram]({{ '/assets/en/deepseek-ascend-dsa-stack.svg' | relative_url }}).

![DSA scores index Q against the index key cache. TopK supplies positions only. A separate attention Q recomputes attention output from KV at those positions.]({{ '/assets/en/deepseek-ascend-dsa-module-flow.svg' | relative_url }})

*Algorithm diagram. Indexer TopK scores are not softmax weights. Gather is a logical read stage and need not materialize all selected KV in HBM first. Actual fusion depends on the backend.* [View original diagram]({{ '/assets/en/deepseek-ascend-dsa-module-flow.svg' | relative_url }}).

V4.1's indexer scores MQA logits, runs TopK, and reads sparse KV by index. [DeepInfer's indexer](https://github.com/deepseek-ai/DeepInfer/blob/a679bb8/deepinfer/model_executor/models/v4_modules/index_attn.py) shows directly how paged/sparse MQA connects to DeepSelect. In November, DeepSelect added Ascend FP32 TopK to cover another slice of sampling and logits extraction; its README compares specific shapes against `torch.topk` at the kernel level, so the full-model share still needs its own measurement.

[FlashMLA #229](https://github.com/deepseek-ai/FlashMLA/pull/229) switched V4.1 decode KV so each token's quantized values sit adjacent to its scales. A typical FP8 record has 512+16=528 B. FP4 has 256+32=288 B, but this interface permits FP4 only for an extra cache alongside an FP8 main cache. These are operator record formats, distinct from model-wide KV bytes/token. Caches from older checkpoint-serving engines, P/D transfer, or external pools cannot be assumed interchangeable. November's [#255](https://github.com/deepseek-ai/FlashMLA/pull/255) added 128 Q heads and a fused path combining Q-side RoPE, attention, O-side inverse RoPE, and FP8 cast. Its optional Q-norm is unused by V4.1.

The README updated peak ordinary sparse prefill/decode from **410/360** to **425/372 TFLOP/s**. The new fused path reports **406/350** separately. These are published maxima, without a shape-matched system A/B. Compare fusion with the sum of times for its separate stages. It can save launches and intermediate HBM writes without increasing the core matrix FLOP/s. Dense MHA forward/backward kernels in this repository are still CUDA-only. Ascend inference FlashMLA provides no evidence for general MHA training backward.

## 4. Following the call chain: where do the November merges actually run?

| Path | What the public snapshot establishes | Conclusions still unsupported |
|---|---|---|
| DeepInfer upstream default branch | [Vendor pins at `a679bb8`](https://github.com/deepseek-ai/DeepInfer/tree/a679bb86ce36e883a98a97733492b686e5b9a08e/vendor) are EP `3b25377`, GEMM `3a35326`, FlashMLA `2e5429f`, and DeepSelect `bfa4507`. The [attention flag](https://github.com/deepseek-ai/DeepInfer/blob/a679bb8/deepinfer/model_executor/models/v4_modules/attn.py#L84-L92) also requires `PLATFORM.is_gpu`. The [MegaMoE flag](https://github.com/deepseek-ai/DeepInfer/blob/a679bb8/deepinfer/model_executor/models/v4_modules/mlp.py#L177-L188) permits Ascend FP8×FP4. The [topology helper](https://github.com/deepseek-ai/DeepInfer/blob/a679bb8/deepinfer/model_executor/parallel_utils/parallel_state.py#L130-L134) named is_within_nvl_domain returns True directly on the NPU branch. This flag alone does not prove cross-domain support. | Upgrading a submodule alone enables Ascend fused attention, or the November operators already run in production. README offline throughput curves are from SM100. Batch-invariant operation and deterministic sampling are NVIDIA-specific. |
| Separate vLLM Ascend integration | The [1017 deployment guide](https://github.com/vllm-project/vllm-ascend/blob/main/docs/source/tutorials/models/DeepSeek-V4.1-Flash.md#72-accuracy-results) describes A3 W4A8 and 950DT native MXFP deployments with GPQA **89.9 / 90.4**. [#23365](https://github.com/vllm-project/vllm-ascend/pull/23365) documents two-node DP8/TP1, Mooncake V2 transport and Memcache. `enable_fused_mc2: 3` depends on `cann_ops_transformer`. | The 0.5-point difference cannot be attributed to one cause across different hardware and quantization. The two-node recipe had documentation, script, and CI checks only. The PR explicitly says this configuration was not verified on hardware. A shared MegaMoE name does not establish a call to DeepGEMM-Ascend #35. |

Small runtime details decide deployability. For example, [#21397](https://github.com/vllm-project/vllm-ascend/issues/21397) records a 950DT native MXFP routed-expert path where the 1017 intermediate dimension of 2304 under TP8 gives gate+up of 576, violating that SwiGLU quantization kernel's 128 alignment. This evidence is specific to a version and path. It does not mean “950 lacks TP8.” Verify [external KV hits](https://github.com/vllm-project/vllm-ascend/blob/3ed46a4360b375b0bd28d8382d8d310bcb66f157/docs/source/tutorials/models/DeepSeek-V4.1-Flash.md#L1922-L1953) separately: disable local prefill prefix caching, repeat a prefix with a different suffix, and collect all prefill-rank counters, MetaService DRAM get-hit increments, and actual load logs. Decode external hits include P/D transfer and cannot identify DRAM hits alone.

## 5. Side tracks: NVIDIA, storage, and clients

- **NVIDIA comms and kernels are moving in lockstep.** [DeepEP V2.5](https://github.com/deepseek-ai/DeepEP/pull/763) split out EP/PP/Engram/Bucket, dropped V1/NVSHMEM, and moved to DeepJIT; [V2.6](https://github.com/deepseek-ai/DeepEP/pull/841) added cross-domain redundant mapping, copy-engine collective graph capture, CP ring, and FP32 combine. The [November CUDA DeepGEMM](https://github.com/deepseek-ai/DeepGEMM/pull/525) likewise added low-latency MegaMoE, RMSNorm, and FP8 stochastic rounding. Similar APIs simplify shared upper-layer calls. NVLink/RDMA synchronization and memory access differ from UBMEM/URMA.
- **RTX PRO 6000 illustrates topology's performance impact.** DeepInfer [SM120 #289](https://github.com/deepseek-ai/DeepInfer/pull/289) and [Cake MegaMoE #291](https://github.com/deepseek-ai/DeepInfer/pull/291) merged into `nv-dev`, outside default mainline. In an eight-GPU test, decode went from **7.18→9.93 steps/s** and prefill from **4520→4457 tok/s/GPU**. The old path routed substantial peer traffic via the NIC. The new path exploits reachable PCIe P2P and fuses MoE steps. Both transport and execution changed, so effects cannot be attributed to a single kernel or extrapolated to Ascend.
- **Storage changes address correctness. Client changes sit outside NPU evidence.** 3FS added [COW truncation protection for concurrent reads](https://github.com/deepseek-ai/3FS/pull/461), [preservation of deletion intent during crash recovery](https://github.com/deepseek-ai/3FS/pull/462), and [RocksDB iterator error propagation](https://github.com/deepseek-ai/3FS/pull/464). These improve correctness without establishing training I/O bandwidth gains. [DeepSeek Harness 0.2.3-alpha.2](https://github.com/deepseek-ai/deepseek-harness/tree/dsh-v0.2.3-alpha.2) belongs to the client/plugin ecosystem.

## 6. With limited resources, which three tests come first?

1. **Communication: translate EP bandwidth into a step bottleneck.** Compare V1.0/V1.1 with fixed commercial HDK, topology, rank mapping, and routing distribution. Sweep small batches, saturated traffic, and real skew separately. At EP64/128 record dispatch, combine, epilogue, slowest rank, and time exposed after GEMM overlap. With redundant experts enabled, add weight-transfer bytes, wait times, gradient reduction, peak memory, and full-step A/B. Verify cross-domain channels and physical topology directly rather than trusting an API name.
2. **Inference: confirm the symbol runs before comparing speed.** Pin 1017 weights, engine, and CANN. Record loaded modules, operator names, and graph mode. Test attention fusion, MoE fusion, and the KV pool separately. For the first two hold KV precision/budget and routing fixed. For pooling sweep reuse rate and capacity. Match arrival rates, input/output distributions, and speculative-decoding config, record actual acceptance rates, then report TTFT/TPOT, p95/p99, client SLO goodput, and accepted output tokens. See the [earlier Ascend KV hit correctness analysis]({{ '/en/2026/11/26/ascend-kv-hit-correctness-gates/' | relative_url }}).
3. **Training: clear numerical and recovery gates before measuring MFU.** Pin the framework call path. Compare FP32 reduction, EPLB gradient collection, and CP ring against baseline on numerics, recomputation, memory, and exposed time. Measure the first step that actually updates after recovery. Compute MFU with the model's agreed useful FLOPs in the numerator and hardware peak at the same precision times actual total step time in the denominator. EP effective GB/s, GEMM peak, and training MFU measure different things.

**Conclusion.** The 950DT now has public implementations, individual measurements, and an inspectable 1017 deployment. The expert-replication loop and low-precision fusion merit attention. The single biggest missing piece is an end-to-end before/after comparison of the November commits on the same runtime stack. First verify that a path is enabled, then locate the critical-path work it removes.
