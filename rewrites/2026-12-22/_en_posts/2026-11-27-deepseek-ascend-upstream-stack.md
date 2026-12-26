---
layout: post
permalink: /en/2026/11/27/deepseek-ascend-upstream-stack/
title: "Two Months of DeepSeek on Ascend: Breaking Down 950DT Communication, Low-Precision Kernels, and the V4.1 Inference Path"
date: 2026-11-27T18:23:00+08:00
last_modified_at: "2026-12-22"
summary: "Tracing public commits across DeepEP-Ascend V1.1, DeepGEMM, FlashMLA, DeepSelect, DeepJIT, and DeepInfer to examine 950DT EP bandwidth, low-precision kernels, live runtime dependencies, and what to benchmark next for training and inference."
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
translated_on: "2026-12-22"
source_sha256: "c693fd3b9c724e5296da12495c2efccd11a1ed81a5826ff642d15080b75ab2cb"
---

Over the past two months, DeepSeek's open-source Ascend work moved from standalone kernels to a V4.1 runtime path you can trace directly in source. Late September brought the 950 kernels and communication libraries, October added the DeepInfer offline engine, and late November landed a wave of communication, attention, and fused MoE updates. Reading the code exposes something more consequential than the peak numbers: public DeepInfer mainline both pins an older FlashMLA and gates fused attention to GPUs in the model layer. Having kernels in a repo, running the model end to end, and actually dispatching those new kernels in production are three separate checks.

This piece tracks public changes from September 27 through November 27, 2026. Organization-wide search across [deepseek-ai's 47 public GitHub repositories](https://github.com/orgs/deepseek-ai/repositories) returned 66 candidate merged PRs; we also checked default-branch histories, direct commits, and submodule pins in the key repos. Below, upstream mainline, upstream dev branches, ecosystem integrations, and author-reported measurements are kept distinct.

## 1. What merged over these two months?

| Dates | Public repos and changes | What it means for Ascend engineering |
|---|---|---|
| Sep 29–30 | [DeepEP-Ascend initial release](https://github.com/deepseek-ai/DeepEP-Ascend/tree/3b25377), [DeepGEMM-Ascend launch](https://github.com/deepseek-ai/DeepGEMM-Ascend/tree/8491bbb), [FlashMLA #229](https://github.com/deepseek-ai/FlashMLA/pull/229), [DeepSelect #23](https://github.com/deepseek-ai/DeepSelect/pull/23), [TileKernels v2.0 #34](https://github.com/deepseek-ai/TileKernels/pull/34) | Delivered EP, low-precision GEMM, V4.1 sparse attention, TopK, and general quantization kernels for 950. FlashMLA also switched cache layouts and dropped older models and Hopper support from mainline. |
| Oct 14–20 | [DeepGEMM-Ascend #12](https://github.com/deepseek-ai/DeepGEMM-Ascend/pull/12), [TileKernels v2.1 #38](https://github.com/deepseek-ai/TileKernels/pull/38), [DeepInfer initial snapshot](https://github.com/deepseek-ai/DeepInfer/tree/d585e6542c0571176272d703f03c4807ae901284), [deepseek-recipe 0.2](https://github.com/deepseek-ai/deepseek-recipe/blob/93b0fd2/CHANGELOG.md) | Kernel repos filled in sparse/paged MQA scoring and GEMM interfaces; DeepInfer brought offline V4.1-Flash-1017 execution. The recipe handles prompt encoding and streaming parsing across tool calls, continuations, reasoning sections, and logprobs. |
| Nov 3–24 | [EP #8](https://github.com/deepseek-ai/DeepEP-Ascend/pull/8), [DeepJIT #38](https://github.com/deepseek-ai/DeepJIT/pull/38), [#48](https://github.com/deepseek-ai/DeepJIT/pull/48), [#53](https://github.com/deepseek-ai/DeepJIT/pull/53) | Migrated to the official SIMT API, added parallel precompilation and on-demand AICPU startup, and exposed the NPU stream on PyTorch 2.13+ via the stable C++ ABI. |
| Nov 26–27 | [DeepGEMM-Ascend #35](https://github.com/deepseek-ai/DeepGEMM-Ascend/pull/35), [FlashMLA #255](https://github.com/deepseek-ai/FlashMLA/pull/255), [DeepSelect #37](https://github.com/deepseek-ai/DeepSelect/pull/37), [DeepEP-Ascend V1.1 #32](https://github.com/deepseek-ai/DeepEP-Ascend/pull/32), [TileKernels v2.2 #51](https://github.com/deepseek-ai/TileKernels/pull/51) | Shifted from single kernels to attention/MoE fusion, FP32 TopK and reductions, redundant experts, and CP/DP communication primitives. v2.2 spans quantization, SwiGLU, mHC, Engram, and MoE gate paths across both backends. |

## 2. DeepEP-Ascend V1.1: from moving tokens to managing experts and multi-purpose comms

Separate initialization from the data plane. [Topology discovery](https://github.com/deepseek-ai/DeepEP-Ascend/blob/f5ea304/csrc/comm/topology.cpp#L127-L152) reads domain and plane info from the local CANN topology interface, then exchanges per-rank reports over a PyTorch ProcessGroup; even a failed local probe enters the exchange so one rank throwing does not hang its peers. The new release removes direct HCCL runtime dependencies from HCOMM bootstrap, topology discovery, and the UBMEM channel. The [build script still links](https://github.com/deepseek-ai/DeepEP-Ascend/blob/f5ea304/setup.py#L130) HCOMM, AscendCL, torch_npu, and topoaddrinfo, and applications can still choose an HCCL ProcessGroup. Crossing scale-up domains requires a UB_RTP channel. Here, "plane" is this communication stack's own topology partition, distinct from Ethernet multi-rail or multiplane networking.

DeepJIT's [AICPU bootstrap #48](https://github.com/deepseek-ai/DeepJIT/pull/48) places the on-demand compiled loader inside the app's AICPU scheduler process so it can access that process's URMA/UBMEM resources; parallel precompilation moves compile overhead out of live runs. [DeepJIT #53](https://github.com/deepseek-ai/DeepJIT/pull/53) passed author-reported AICPU and SIMD/SIMT functional tests on 950/CANN 9.3/PyTorch 2.13. The stable ABI removes the extension's direct link to `libtorch_npu.so`, while torch_npu still backs model execution at runtime. Note that DeepEP-Ascend V1.1 pins DeepJIT at `b1221a1`, before #53; picking up the latest build path requires bumping the submodule explicitly.

![DeepEP-Ascend redundant experts: load statistics generate a slot map, original weights are prefetched to replicas, originals and replicas split tokens for the same logical expert, and replica gradients are accumulated into the original expert in FP32 using the map.]({{ '/assets/en/deepseek-ascend-eplb-module-flow.svg' | relative_url }})

*Algorithm diagram: follow logical expert E—routing selects physical slots, while weights and gradients travel on separate paths. This connects V1.1's primitives; frameworks need to wire it up explicitly.* [View original diagram]({{ '/assets/en/deepseek-ascend-eplb-module-flow.svg' | relative_url }}).

On the training side, the full redundant-expert loop deserves close tracking. [Three public APIs](https://github.com/deepseek-ai/DeepEP-Ascend/blob/f5ea304/deep_ep/buffers/ep.py#L642-L728) handle statistics and physical slot remapping, prefetching expert weights into redundant slots, and accumulating replica FP32 gradients back into the original expert along the same map. Prefetch submission, CQ completion, and the exit barrier are decoupled, so callers must explicitly wait on the right handle. Remapping relieves the slowest rank, at the cost of extra memory and bandwidth for replicated weights plus another gradient-collection pass in backward; the step speeds up only when critical-path savings outweigh the newly exposed overhead. Right now the open repo ships the primitives, while 100-GPU training convergence and end-to-end MFU figures remain unpublished.

Keep EP and Bucket boundaries straight. V1.1 adds buffer resize, FP32 combine, deterministic FP32 all-reduce, cross-domain Bucket reduce-scatter/all-gather, a CP ring, and standby-buffer takeover. CP ring and redundant-expert weight/gradient exchanges stay inside a scale-up domain, whereas Bucket supports mixed domains; EP's own hybrid dispatch/combine and EP graph capture remain outside the supported list. The [README limitations](https://github.com/deepseek-ai/DeepEP-Ascend/blob/f5ea304/README.md#ongoing) also keep PP/Engram marked experimental. Standby buffers and recoverable errors give upper layers more room to maneuver; whether training actually continues hinges on seeing the first successful collective and first completed optimizer update after recovery.

### What do the 300+ GB/s numbers at EP64/128 measure?

| Scale | Dispatch | Combine |
|---|---:|---:|
| EP8 | 373–375 GB/s | 345–347 GB/s |
| EP64 | 323–327 GB/s | 294–298 GB/s |
| EP128 | 313–320 GB/s | 272–278 GB/s |

These figures come from the [DeepEP-Ascend README](https://github.com/deepseek-ai/DeepEP-Ascend/blob/f5ea304/README.md#performance) on 950DT, CANN 9.2, and a manually configured PoC HDK over an external Clos, with 16,384 tokens/rank capacity, hidden size 7168, top-6, 256 experts, FP8 dispatch, and BF16 combine. Scaling from EP8 to EP128 keeps dispatch above 310 GB/s and combine above 270 GB/s. Each range spans ranks, capturing per-rank spread. Each column uses its own stage duration including issue/drain and excluding the final epilogue. The [test code](https://github.com/deepseek-ai/DeepEP-Ascend/blob/f5ea304/tests/ep/test_ep.py#L412-L416) uses logical tensor bytes of received tokens as the numerator—local tokens included—so it measures logical throughput, a separate metric from board-level TX+RX counters, and the two GB/s columns stand independently. This exact table already appeared in the initial [`3b25377`](https://github.com/deepseek-ai/DeepEP-Ascend/blob/3b25377/README.md#performance) commit, capturing the launch baseline. To evaluate V1.1's communication changes, report four separate numbers: logical byte throughput, bidirectional physical link counters, full-call latency, and whole-layer exposed time.

## 3. Low precision: account for bit width, movement, and fusion separately

### DeepGEMM-Ascend: two different ceilings for 4-bit weights

![Large-shape dense GEMM microbenchmark on 950DT: 431 TFLOP/s for BF16 × BF16, 861 for FP8 × FP8 and FP8 × FP4, and 1701 for FP4 × FP4.]({{ '/assets/en/deepseek-ascend-bench-gemm.svg' | relative_url }})

*Diagram redrawn from the DeepGEMM-Ascend README below, using CANN 9.2 large-shape microbenchmarks.* [View original diagram]({{ '/assets/en/deepseek-ascend-bench-gemm.svg' | relative_url }}).

The [950DT cold-L2 large-matrix benchmark](https://github.com/deepseek-ai/DeepGEMM-Ascend/blob/fd5d22d/README.md#dense-gemm) holds shape fixed at M=4096, N=7168, K=16384:

| Multiplication inputs | Measured | Project peak |
|---|---:|---:|
| BF16 × BF16 | 431 TFLOP/s | 432 TFLOP/s |
| FP8 × FP8 | 861 TFLOP/s | 865 TFLOP/s |
| FP8 × FP4 | 861 TFLOP/s | 865 TFLOP/s |
| FP4 × FP4 | 1,701 TFLOP/s | 1,730 TFLOP/s |

At this large shape, W4A8 and W8A8 hit the exact same matrix ceiling (861 TFLOP/s against an 865 TFLOP/s project peak); throughput doubles to 1,701 TFLOP/s only when switching to W4A4. W4A8 pays off through smaller weights that can ease data movement at small M, where large-matrix compute saturation falls apart. In the same benchmark with FP8 at N=2112 and K=7168, M=4096 hits 790 TFLOP/s, while M=128 drops to 258 TFLOP/s. During real decode, expert-token skew splits each group's M even further. Also, these README numbers were measured on CANN 9.2, whereas the November source requires CANN 9.3.0 or newer; measuring #35's gains requires re-running before/after on 9.3.0.

The real value in [November's #35](https://github.com/deepseek-ai/DeepGEMM-Ascend/pull/35) is cutting repeated reads/writes and serial stages. MegaMoE folds dispatch, two grouped GEMMs, SwiGLU, and combine into one span, with optional FP32 RMSNorm after combine plus paths tuned for skew and low-latency decode; Shifted mHC inference supports NPU graph replay. FP8 stochastic rounding is currently exposed as an option on selected output epilogues for local precision control; full-graph FP8 training gradients and convergence require separate validation. One porting trap is easy to miss: Ascend packs UE8M0 scales in pairs along K into int16 and uses MN-major layout. Compatible APIs still require backend-specific conversion of weights, scales, and KV layouts.

### FlashMLA and DeepSelect: measure the whole DSA chain

![DSA data path: MQA scoring, TopK position selection, and indexed sparse KV reads. After checking versions and flags, inspect the kernels actually invoked.]({{ '/assets/en/deepseek-ascend-dsa-stack.svg' | relative_url }})

*Redrawn from the public call chain below; module names map to concrete implementations, while versions and fusion paths vary by engine.* [View original diagram]({{ '/assets/en/deepseek-ascend-dsa-stack.svg' | relative_url }}).

![DSA scores index Q against the index key cache. TopK supplies positions only. A separate attention Q recomputes attention output from KV at those positions.]({{ '/assets/en/deepseek-ascend-dsa-module-flow.svg' | relative_url }})

*Algorithm diagram: indexer TopK scores only pick positions; final softmax weights are recomputed in the attention branch. Gather denotes a logical read stage—backends can fuse it to skip materializing selected KV in HBM.* [View original diagram]({{ '/assets/en/deepseek-ascend-dsa-module-flow.svg' | relative_url }}).

V4.1's indexer scores MQA logits, runs TopK, and reads sparse KV by index. [DeepInfer's indexer](https://github.com/deepseek-ai/DeepInfer/blob/a679bb8/deepinfer/model_executor/models/v4_modules/index_attn.py) shows directly how paged/sparse MQA connects to DeepSelect. In November, DeepSelect added Ascend FP32 TopK to cover another slice of sampling and logits extraction; its README compares specific shapes against `torch.topk` at the kernel level, so the full-model share still needs its own measurement.

[FlashMLA #229](https://github.com/deepseek-ai/FlashMLA/pull/229) switched V4.1 decode KV so each token's quantized values sit adjacent to its scales. A typical FP8 record takes 512+16=528 B; FP4 takes 256+32=288 B, and the API restricts FP4 to an extra cache paired with an FP8 main cache. These sizes describe single operator records rather than model-wide KV bytes/token, and older engines, P/D transfers, and external KV pools must align layouts before interoperating. November's [#255](https://github.com/deepseek-ai/FlashMLA/pull/255) added 128 Q heads and a fused path chaining Q-side RoPE, attention, O-side inverse RoPE, and FP8 cast into one step; the API offers optional Q-norm, which V4.1 leaves off.

The README raised peak ordinary sparse prefill/decode from 410/360 to 425/372 TFLOP/s, while the new fused path reports 406/350 separately. Those numbers are peaks from independent runs, so comparisons need matched shapes. To judge whether fusion pays off, I would compare it against the summed runtime of the separate stages—saving kernel launches and intermediate HBM writebacks can win end to end even with slightly lower core matrix FLOP/s. Meanwhile, the repo's dense MHA forward/backward kernels remain CUDA-only; Ascend FlashMLA covers inference forward.

## 4. Call-chain audit: where are the November merges actually running?

| Path | What the public snapshot confirms | Open gaps |
|---|---|---|
| DeepInfer upstream default branch | [Vendor pins at `a679bb8`](https://github.com/deepseek-ai/DeepInfer/tree/a679bb86ce36e883a98a97733492b686e5b9a08e/vendor) lock EP `3b25377`, GEMM `3a35326`, FlashMLA `2e5429f`, and DeepSelect `bfa4507`. The [attention flag](https://github.com/deepseek-ai/DeepInfer/blob/a679bb8/deepinfer/model_executor/models/v4_modules/attn.py#L84-L92) requires `PLATFORM.is_gpu`. The [MegaMoE flag](https://github.com/deepseek-ai/DeepInfer/blob/a679bb8/deepinfer/model_executor/models/v4_modules/mlp.py#L177-L188) allows Ascend FP8×FP4. The [topology helper](https://github.com/deepseek-ai/DeepInfer/blob/a679bb8/deepinfer/model_executor/parallel_utils/parallel_state.py#L130-L134) `is_within_nvl_domain` unconditionally returns `True` on the NPU branch, performing no domain check. | Bumping submodules alone still leaves Ascend fused attention off, and public call records showing the November kernels in production are still missing. README offline throughput curves come from SM100, and batch-invariant execution plus deterministic sampling stay NVIDIA-only. |
| Separate vLLM Ascend integration | The [1017 deployment guide](https://github.com/vllm-project/vllm-ascend/blob/main/docs/source/tutorials/models/DeepSeek-V4.1-Flash.md#72-accuracy-results) lists A3 W4A8 and 950DT native MXFP deployments with GPQA at 89.9 and 90.4. [#23365](https://github.com/vllm-project/vllm-ascend/pull/23365) adds two-node DP8/TP1, Mooncake V2 transport, and Memcache, with `enable_fused_mc2: 3` depending on `cann_ops_transformer`. | The 0.5-point gap spans different hardware and quantization setups, so attribution requires controlled comparisons. The new two-node recipe has passed only doc, script, and CI checks; the PR notes hardware verification is still pending. Even with the same MegaMoE name, symbol checks are needed to confirm whether it hits DeepGEMM-Ascend #35. |

Small runtime constraints are what actually block rollout. [#21397](https://github.com/vllm-project/vllm-ascend/issues/21397) recorded an alignment snag on 950DT's native MXFP routed-expert path: 1017's intermediate dimension of 2304 yields gate+up of 576 under TP8, missing the 128-element alignment required by that SwiGLU quantization kernel on that version and path. [External KV hits](https://github.com/vllm-project/vllm-ascend/blob/3ed46a4360b375b0bd28d8382d8d310bcb66f157/docs/source/tutorials/models/DeepSeek-V4.1-Flash.md#L1922-L1953) also deserve a standalone check: disable local prefill prefix caching, reuse an identical prefix with a different suffix, and collect all prefill-rank counters, MetaService DRAM get-hit deltas, and actual load logs. Decode-side external hits fold in P/D transfers, blurring DRAM hits if read on their own.

## 5. Side tracks: NVIDIA, storage, and clients

- **NVIDIA comms and kernels are moving in lockstep.** [DeepEP V2.5](https://github.com/deepseek-ai/DeepEP/pull/763) split out EP/PP/Engram/Bucket, dropped V1/NVSHMEM, and moved to DeepJIT; [V2.6](https://github.com/deepseek-ai/DeepEP/pull/841) added cross-domain redundant mapping, copy-engine collective graph capture, CP ring, and FP32 combine. The [November CUDA DeepGEMM](https://github.com/deepseek-ai/DeepGEMM/pull/525) likewise added low-latency MegaMoE, RMSNorm, and FP8 stochastic rounding. Converging APIs simplify upper-layer reuse, while low-level synchronization and memory access stay hardware-specific: NVLink/RDMA on NVIDIA versus UBMEM/URMA on Ascend.
- **RTX PRO 6000 shows how much topology dictates speed.** DeepInfer's [SM120 #289](https://github.com/deepseek-ai/DeepInfer/pull/289) and [Cake MegaMoE #291](https://github.com/deepseek-ai/DeepInfer/pull/291) merged into the `nv-dev` branch. On eight GPUs, decode rose from 7.18 to 9.93 steps/s while prefill moved from 4520 to 4457 tok/s/GPU. The old path detoured heavy peer traffic through the NIC; the new path uses reachable PCIe P2P and fuses MoE steps. Both transport and kernel execution changed together, so the gain reflects the combined bundle on PCIe topology.
- **3FS fixes correctness; Harness sits in the client ecosystem.** 3FS added [COW truncation protection for concurrent reads](https://github.com/deepseek-ai/3FS/pull/461), [deletion-intent preservation across crash recovery](https://github.com/deepseek-ai/3FS/pull/462), and [RocksDB iterator error propagation](https://github.com/deepseek-ai/3FS/pull/464), tightening data consistency and error handling. [DeepSeek Harness 0.2.3-alpha.2](https://github.com/deepseek-ai/deepseek-harness/tree/dsh-v0.2.3-alpha.2) targets the client and plugin ecosystem, independent of the NPU kernel stack.

## 6. With limited resources, which three tests come first?

1. **Communication: convert EP numbers back into a step bottleneck.** Compare V1.0 and V1.1 on a fixed commercial HDK, topology, rank map, and routing distribution. Sweep small batches, saturated traffic, and real skew separately; at EP64/128 record dispatch, combine, epilogue, slowest rank, and time exposed after GEMM overlap. With redundant experts enabled, add weight-transfer bytes, wait times, gradient reduction, peak memory, and full-step A/B. Verify cross-domain channels and physical topology directly rather than trusting an API name.
2. **Inference: verify symbol invocation before comparing performance.** Lock 1017 weights, engine, and CANN version, and log loaded modules, operator names, and graph mode. Test attention fusion, MoE fusion, and the KV pool separately: hold KV precision/budget and routing fixed for the first two, and sweep reuse rate and capacity for pooling. Match arrival rates, input/output distributions, and speculative-decoding config, record actual acceptance rates, then report TTFT/TPOT, p95/p99, client SLO goodput, and accepted output tokens. See the [earlier Ascend KV hit correctness analysis]({{ '/en/2026/11/26/ascend-kv-hit-correctness-gates/' | relative_url }}) for detailed checks.
3. **Training: clear numerical and recovery gates before measuring MFU.** Pin the framework call path. Compare FP32 reduction, EPLB gradient collection, and CP ring against baseline on numerics, recomputation, memory, and exposed time, focusing on the first post-recovery step that genuinely completes an update. Compute MFU with the model's agreed useful FLOPs in the numerator and hardware peak at the same precision times actual total step time in the denominator. Track EP effective GB/s, GEMM peak, and training MFU in three separate columns.

**Bottom line:** 950DT now has public implementations, standalone benchmarks, and an inspectable 1017 deployment; the EP expert-replication loop and low-precision fusion are both worth watching closely. The single biggest missing piece is an end-to-end before/after comparison of the November commits on the same runtime stack. Next round, I would verify the new paths are actually being invoked first, then measure which slice of the critical path they cut.
