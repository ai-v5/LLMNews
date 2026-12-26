---
title: "Same FP8, faster decoding: why vLLM switches GEMM kernels on Blackwell"
date: 2026-12-10T05:29:00+08:00
summary: "vLLM reroutes selected block-FP8 matrix multiplications. A data-flow diagram separates dispatch rules, measured B200/B300 latency gains and what remains untested."
section: explainer
label: "Inference Systems"
tags: [AI, Models, Inference]
demo: false
permalink: /en/2026/12/10/blackwell-small-batch-block-fp8-decode/v1/
translated_on: "2026-12-10"
source_sha256: dea5d53dfcae1c46dcb79221b612fb7c735b92c5ff2b8d7ffe85c7f00c21d285
sources:
  - title: "vLLM #69949: merge and contributor benchmarks"
    url: "https://github.com/vllm-project/vllm/pull/69949"
  - title: "vLLM: merged FP8 dispatch implementation"
    url: "https://github.com/vllm-project/vllm/blob/d1a4c11024fe8b8e31ded5d406810cf6436745e8/vllm/model_executor/kernels/linear/fp8/flashinfer.py"
  - title: "vLLM: block-FP8 operator tests"
    url: "https://github.com/vllm-project/vllm/blob/d1a4c11024fe8b8e31ded5d406810cf6436745e8/tests/kernels/quantization/test_block_fp8.py"
layout: post
lang: en
version_of: /en/2026/12/10/blackwell-small-batch-block-fp8-decode/
alternate: /2026/12/10/blackwell-small-batch-block-fp8-decode/v1/
---

Sources checked through December 10, 05:29 Beijing time (UTC+8).

Why does the same model with the same FP8 weights decode faster after changing one matrix multiplication implementation? Decode can feed only a few token rows into a multiplication. A tile of weights gets loaded but may serve only a small number of rows. The limiting factor can be data movement, tiling or scheduling rather than advertised peak compute.

vLLM [#69949](https://github.com/vllm-project/vllm/pull/69949) merged to main on December 9 at 06:11 UTC. It reroutes small calls on selected Blackwell GPUs without changing the quantized weights, input scales or BF16 output. These are not independent hardware measurements, and a main-branch merge does not establish inclusion in a stable release.

## 1. The matrix is wide, but one step may have few rows

Write a linear layer as Y=AB^T: activations A are M × K, weights B are N × K, and output Y is M × N. M is the **number of rows this call sees**, not the service’s client concurrency. Batching, speculative verification and expert routing can make them different.

The multiply takes roughly 2MNK floating-point operations. If it reads the weights once from HBM, uses one byte per FP8 weight, and counts only weight bytes, arithmetic intensity is 2M FLOP/byte: about 2 at M=1 and 64 at M=32. This is a model of reuse, not measured bandwidth utilization. It omits activations, scales, writeback, cache hits and extra reads. An implementation optimized for large tiles may not minimize latency at small M.

## 2. Keep the weights, dispatch each call by shape

![From FP8 operands through shape-dependent dispatch to BF16 output]({{ '/assets/en/blackwell-small-batch-block-fp8-decode-flow.svg' | relative_url }})

The caller keeps the CUTLASS activation-quantization interface. The new path consumes FP8 activations, weights and prepared scales. **First check platform and layer:** CUDA on SM100 or SM103, FlashInfer available, BF16 output, 128×128 weight scale blocks and the base-class constraints. **Then check the call:** M>0, MN≤2¹⁸, and K divisible by 256. The range K≥7168 and 6144≤N≤8192 is excluded because the author found it slightly slower there. When M>1, the activation-scale first stride must be 1, and the incoming weight scales must be contiguous. All conditions met means FlashInfer’s TRT-LLM kernel; otherwise it stays on CUTLASS.

For N=4096 the shape threshold allows M≤64; at N=12288 it allows only M≤21. A K of 384 falls back even at one row. These illustrate the gate; they do not promise that any particular request takes it. In the author’s SM100 grid, 242 of 450 shape cells took the new branch, with 1.03–1.54× operator speedup in selected cells. The model still runs attention, scheduling and other layers.

## 3. Compare the same model at the same load

The contributor’s principal comparison used Qwen3.6-35B-A3B-FP8, TP1, random 512-input / 512-output requests and disabled prefix caching. These paired results on the rebased head swapped the GPUs and report **median time per output token (TPOT)**, not first-token latency, service throughput or energy:

| GPU | Concurrency 1 median TPOT | Concurrency 8 median TPOT |
|---|---:|---:|
| B200 / SM100 | −12.4% | −7.7% |
| B300 / SM103 | −12.7% | −6.8% |

Negative means faster. If token interval alone were the bottleneck, a 12.4% reduction would imply a reciprocal ratio of about 1/0.876=1.142×. That is not a measured 14.2% service-throughput gain. The author also reports matching operator bits; end-to-end greedy checks used limited fixed prompts and warm conditions and do not cover all batch schedules, sampling or models. A separate 397B run used dummy weights and cannot establish real-model quality. No matched data is presented here for actual HBM bytes, p99 service latency or energy per useful token.

## 4. Decide whether it helps your serving workload

Use `cutlass` as a control. Pin weights, graph shapes, routing and concurrency, record each layer’s M,N,K and dispatch counts, and then compare TPOT, TTFT, latency tails and throughput within the latency target. Run short, low-concurrency decode separately from long inputs and heavy concurrency. If a small operator accelerates without moving the service result, measure how many calls took the new branch and how much of the critical path they occupied before attributing the difference to FP8 arithmetic.
