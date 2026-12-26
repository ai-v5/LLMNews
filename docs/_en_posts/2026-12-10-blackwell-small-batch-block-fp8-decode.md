---
title: "Same FP8, faster decoding: why vLLM switches GEMM kernels on Blackwell"
date: 2026-12-10T05:29:00+08:00
summary: "vLLM reroutes selected block-FP8 matrix multiplications. A data-flow diagram separates dispatch rules, measured B200/B300 latency gains and what remains untested."
section: explainer
label: "Inference Systems"
tags: [AI, Models, Inference]
demo: false
permalink: /en/2026/12/10/blackwell-small-batch-block-fp8-decode/
translated_on: '2026-12-26'
source_sha256: 776f84bf9633034159853083c08305b24ec0df2b706bac5bd7114f8f700d9770
sources:
  - title: "vLLM #69949: merge and contributor benchmarks"
    url: "https://github.com/vllm-project/vllm/pull/69949"
  - title: "vLLM: merged FP8 dispatch implementation"
    url: "https://github.com/vllm-project/vllm/blob/d1a4c11024fe8b8e31ded5d406810cf6436745e8/vllm/model_executor/kernels/linear/fp8/flashinfer.py"
  - title: "vLLM: block-FP8 operator tests"
    url: "https://github.com/vllm-project/vllm/blob/d1a4c11024fe8b8e31ded5d406810cf6436745e8/tests/kernels/quantization/test_block_fp8.py"
editorial_version: v2
last_modified_at: '2026-12-26'
---

The same model and the same FP8 weights can decode faster with a different matrix multiplication kernel: decode may feed only a few token rows into a multiply, leaving a loaded weight tile little opportunity for reuse. Data movement, tiling or scheduling can matter more than peak compute. Sources checked through December 10, 05:29 Beijing time (UTC+8).

vLLM [#69949](https://github.com/vllm-project/vllm/pull/69949) merged to main on December 9 at 06:11 UTC, rerouting small calls on selected Blackwell GPUs while retaining the quantized weights, input scales and BF16 output. Measurements come from the contributor; the merge marks main-branch availability, with stable-release inclusion yet to be established.

## 1. A decode step offers little weight reuse

In a linear layer Y=AB^T, activations A are M × K, weights B are N × K and output Y is M × N. M counts the **rows seen by this call**; batching, speculative verification and expert routing can separate it from client concurrency.

The multiply costs roughly 2MNK floating-point operations. Reading each weight once from HBM at one byte per FP8 weight and counting weight bytes alone gives 2M FLOP/byte: about 2 at M=1 and 64 at M=32. This reuse model excludes activations, scales, writeback, cache hits and extra reads, so measured bandwidth utilization requires a separate test; large-tile implementations may be slow at small M.

## 2. Dispatch gates select the faster kernel

![From FP8 operands through shape-dependent dispatch to BF16 output]({{ '/assets/en/blackwell-small-batch-block-fp8-decode-flow.svg' | relative_url }})

The caller retains CUTLASS activation quantization, and the new path reads FP8 activations, weights and prepared scales. **Platform and layer gates:** CUDA on SM100 or SM103, FlashInfer available, BF16 output, 128×128 weight scale blocks and the base-class constraints. **Call gates:** M>0, MN≤2¹⁸, and K divisible by 256; the author excludes K≥7168 and 6144≤N≤8192 after finding it slightly slower there. For M>1 the activation-scale first stride must be 1 with contiguous incoming weight scales. The path selects FlashInfer’s TRT-LLM kernel only when all gates pass, falling back to CUTLASS otherwise.

For N=4096 the threshold permits M≤64; for N=12288 it permits only M≤21, while K=384 falls back even at one row. These illustrate gate behavior; a specific request's routing can differ. On the author’s SM100 grid, 242 of 450 shape cells entered the new branch, with 1.03–1.54× operator speedups in selected cells; attention, scheduling and other layers still run.

## 3. TPOT falls on matched load

The contributor ran Qwen3.6-35B-A3B-FP8, TP1, random 512-input / 512-output requests with prefix caching disabled. On the rebased head, paired results swapped GPUs and measured **median time per output token (TPOT)**; first-token latency, service throughput and energy require separate comparisons.

| GPU | Concurrency 1 median TPOT | Concurrency 8 median TPOT |
|---|---:|---:|
| B200 / SM100 | −12.4% | −7.7% |
| B300 / SM103 | −12.7% | −6.8% |

Negative means faster: a 12.4% reduction, if the token interval alone limits the service, corresponds to a reciprocal ratio of about 1/0.876=1.142×; the hypothetical 14.2% service-throughput gain needs measurement. The author reports bit-matching operators and end-to-end greedy checks on limited fixed prompts under warm conditions; coverage excludes other batch schedules, sampling and models. A separate 397B run used dummy weights, leaving real-model quality open, and matched readings for actual HBM bytes, p99 service latency and energy per useful token are absent.

## 4. Measure actual routing on your workload

Use `cutlass` as a control: pin weights, graph shapes, routing and concurrency, log each layer’s M,N,K and dispatch counts, then measure TPOT, TTFT, latency tails and throughput within the latency target. Separate short, low-concurrency decode from long inputs and heavy concurrency. When a faster operator fails to move the service result, measure its share of calls and critical-path time before crediting FP8 arithmetic.
