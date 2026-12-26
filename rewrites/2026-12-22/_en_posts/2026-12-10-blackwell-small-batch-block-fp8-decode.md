---
title: "Same FP8, faster decoding: why switching GEMM kernels helps on Blackwell"
date: 2026-12-10T05:29:00+08:00
summary: "vLLM routes block-FP8 matrix multiplications to FlashInfer on Blackwell only when shape and layout match. A data-flow diagram walks through the dispatch rules and bounds the low-concurrency TPOT gains on B200 and B300."
last_modified_at: "2026-12-22"
section: explainer
label: "Inference Systems"
tags: [AI, Models, Inference]
demo: false
permalink: /en/2026/12/10/blackwell-small-batch-block-fp8-decode/
translated_on: "2026-12-22"
source_sha256: "ca619e259421420988bbf3285b9b1b85ed403ff4a0f8d5c8aa815c3540afd84e"
sources:
  - title: "vLLM #69949: merge and contributor benchmarks"
    url: "https://github.com/vllm-project/vllm/pull/69949"
  - title: "vLLM: merged FP8 dispatch implementation"
    url: "https://github.com/vllm-project/vllm/blob/d1a4c11024fe8b8e31ded5d406810cf6436745e8/vllm/model_executor/kernels/linear/fp8/flashinfer.py"
  - title: "vLLM: block-FP8 operator tests"
    url: "https://github.com/vllm-project/vllm/blob/d1a4c11024fe8b8e31ded5d406810cf6436745e8/tests/kernels/quantization/test_block_fp8.py"
---

Blackwell decoding gets faster with the quantized weights, input scales, and BF16 output left untouched. All it takes is moving small matrix multiplications onto a better-suited kernel. That is what vLLM [#69949](https://github.com/vllm-project/vllm/pull/69949) does. Merged to main on December 9 at 06:11 UTC, it dispatches calls on selected Blackwell GPUs by shape and layout, sending qualifying small calls to FlashInfer's TRT-LLM kernel.

Why does swapping the GEMM implementation save time on the exact same model and weights? During decode, each multiplication often receives only a handful of token rows, so a tile of weights gets fetched just to serve a few inputs. At that point, data movement, tiling, or scheduling tends to bottleneck latency before peak compute runs out.

## Wide matrices, only a few rows per step

Write a linear layer as Y=AB^T: activations A are M × K, weights B are N × K, and output Y is M × N. M is the row count seen by this specific kernel call, which is a different number from client concurrency. Batching, speculative draft verification, and expert routing routinely pull the two apart.

The multiply takes roughly 2MNK floating-point operations. Counting only one HBM read of the weights at one byte per FP8 element puts arithmetic intensity at 2M FLOP/byte:

- At M=1, intensity is about 2 FLOP/byte: each byte fetched buys very little math, so movement dominates.
- At M=32, intensity rises to about 64 FLOP/byte, giving the weights more rows to amortize the load.

This estimate leaves out activations, scales, writeback, cache hits, and extra reads; it models how shape shifts weight reuse. At small M, a kernel tuned for large-tile reuse is often slower than a small-batch path.

## Keep the weights, dispatch each call by shape

![From FP8 operands through shape-dependent dispatch to BF16 output]({{ '/assets/en/blackwell-small-batch-block-fp8-decode-flow.svg' | relative_url }})

Callers keep the CUTLASS activation-quantization interface, while the new branch consumes FP8 activations, weights, and prepared scales directly. Dispatch checks two sets of conditions.

First, platform and layer requirements: CUDA on SM100 or SM103, FlashInfer available, BF16 output, 128×128 weight scale blocks, and the base-class constraints.

Next, the arguments to that specific call:

- M>0, MN≤2¹⁸, and K divisible by 256;
- Exclude K≥7168 with 6144≤N≤8192, where the author measured the new branch running slightly slower;
- When M>1, the activation-scale first stride must be 1, and incoming weight scales must be contiguous.

Pass every check and the call runs on FlashInfer's TRT-LLM kernel; miss one and it stays on CUTLASS. Plugging common dimensions into the source gate shows how tight it gets: at N=4096 it allows up to M≤64, while at N=12288 the cap drops to M≤21. Set K=384 and even a single row falls back.

In the author's SM100 shape grid, 242 of 450 cells hit the new branch, delivering 1.03–1.54× operator speedups on those cells. End-to-end gains are smaller because attention, scheduling, and other layers still take their share of step time.

## How much faster on the same model and load

The contributor's main comparison ran Qwen3.6-35B-A3B-FP8 at TP1 with random 512-input / 512-output requests and prefix caching disabled, using paired GPU-swapped runs on the rebased head. The headline metric is median time per output token (TPOT), where negative means faster:

| GPU | Concurrency 1 median TPOT | Concurrency 8 median TPOT |
|---|---:|---:|
| B200 / SM100 | −12.4% | −7.7% |
| B300 / SM103 | −12.7% | −6.8% |

Going from concurrency 1 to 8 noticeably trims the drop on both cards (from −12.4% to −7.7% on B200, and −12.7% to −6.8% on B300), concentrating the gains in low-concurrency, small-batch decode. Purely arithmetically, a 12.4% lower TPOT yields a reciprocal ratio of 1/0.876=1.142× when token spacing is the sole bottleneck; measuring real service throughput still requires a throughput benchmark.

For correctness, the author reports bitwise-matching operator results plus end-to-end greedy comparisons on a small set of fixed prompts under warm conditions. Re-check if you change batch ordering, enable sampling, or switch models. A separate 397B run used dummy weights, so evaluating real model quality requires real weights. Time to first token (TTFT), overall throughput, actual HBM bytes read, p99 serving latency, and energy per useful output token are outside this PR's reported numbers.

## How to decide if it helps your deployment

I would benchmark against `cutlass` as the baseline. Pin weights, actual graph shapes, routing, and concurrency, and log per-layer M, N, K alongside dispatch hits and fallbacks. Once you see the actual call mix, compare TPOT, TTFT, tail latency, and throughput within your latency target.

Split the test into two passes:

1. Short inputs and low-concurrency decode to verify the new kernel's upside;
2. Long inputs and high concurrency to confirm the fallback path causes no regression.

If the small-matrix operator gets faster without moving serving latency, check how many calls actually hit the new branch and how much of the critical path they occupy before blaming FP8 arithmetic.
