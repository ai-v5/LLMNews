---
title: "BitDecoding-FP4: Keeping Accuracy and Throughput With a 4-Bit KV Cache"
permalink: /en/2026/11/10/bitdecoding-fp4-kv-cache/
date: 2026-11-10T05:46:00+08:00
summary: "BitDecoding-FP4 puts query quantization, probability-underflow handling, key-outlier mitigation and GPU kernels on a single compute path, reporting near-BF16 mean accuracy and higher throughput on specific long-context workloads. Here is what changed, alongside per-task drops, hardware limits, MLA adaptation and current implementation constraints."
last_modified_at: "2026-12-22"
section: explainer
label: "Low-bit inference"
tags: [KV Cache, FP4, Inference Optimization, vLLM, Open Source]
demo: false
sources:
  - title: "BitDecoding-FP4 paper v1"
    url: "https://arxiv.org/abs/2611.09825v1"
  - title: "BitDecoding-FP4 full text and appendices"
    url: "https://arxiv.org/html/2611.09825v1"
  - title: "arXiv cs.AI announcements"
    url: "https://arxiv.org/list/cs.AI/recent"
  - title: "arXiv announcement schedule"
    url: "https://info.arxiv.org/help/availability.html"
  - title: "Official arXiv cs.AI RSS feed"
    url: "https://rss.arxiv.org/rss/cs.AI"
  - title: "Official implementation, verified commit 4e2907d"
    url: "https://github.com/OpenBitSys/BitDecoding-FP4/tree/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f"
  - title: "Official benchmark instructions"
    url: "https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/benchmark/README.md"
  - title: "Official accuracy evaluation instructions"
    url: "https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/evaluation/README.md"
translated_on: "2026-12-22"
source_sha256: "9a095fb8c093285a377bb8b6bd861bfea98b9d9b33b795f10c69098efc9a68c0"
---

## Core changes and release context

BitDecoding-FP4, from researchers at the University of Edinburgh and Tencent Hunyuan, feeds a low-bit KV cache straight into FP4 tensor cores while tying numerical stability, kernel layout and online serving into one compute path. Compressing KV to 4 bits is nothing new; what stands out is cutting memory footprint while keeping both compute overhead and accuracy loss in check.

This walkthrough follows [v1 of the paper and all appendices](https://arxiv.org/html/2611.09825v1) alongside official repository commit `4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f`. The [submission record](https://arxiv.org/abs/2611.09825v1) is timestamped November 6 at 18:13 UTC, and the paper landed in the [official November 9 arXiv announcements](https://arxiv.org/list/cs.AI/recent). The [official RSS feed](https://rss.arxiv.org/rss/cs.AI) marks v1 as new with a `pubDate` of November 9 at 00:00 (UTC−5), or 13:00 Beijing time—the feed's daily batch timestamp. Under the [announcement schedule](https://info.arxiv.org/help/availability.html), that submission batch normally posts Sunday at 20:00 US Eastern (November 9 at 09:00 Beijing time). Earlier commits already existed in the repository; this post tracks the paper announcement.

## Why 4-bit storage alone falls short

At each new token, attention scores the current query Q against historical keys K, then weights values V by the resulting probabilities P. As context length and concurrency climb, KV capacity and read bandwidth tighten quickly.

Low-bit storage trims bytes moved. If the kernel still has to unpack every cache block back to high precision before multiplying, decode still eats the conversion cost. BitDecoding-FP4 puts both QK and PV matrix multiplications in the main GQA path directly on FP4 tensor cores, so Q and P have to tolerate low precision right alongside K and V.

The implementation uses microscaling formats: NVFP4 shares one 8-bit E4M3 scale per 16 four-bit values, and MXFP4 shares one E8M0 scale per 32 values. Compare the [format definitions](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_decode_kernel/_decode.py#L44-L49) with [NVIDIA's format write-up](https://developer.nvidia.com/blog/introducing-nvfp4-for-efficient-and-accurate-low-precision-inference/). Under this code's page data and block-scale layout, NVFP4 averages 4.5 bits before other overhead, so end-to-end memory compression comes in below dividing BF16's 16 bits straight by 4.

One terminology note: "grouping" here means sharing a scale factor, and the dual-residual scheme applies only to Q. KV stays a single low-bit representation rather than splitting higher-bit values into bit planes for reconstruction. Below is how the public code handles three sources of error.

## Three error sources, three targeted fixes

### Queries (Q): dual residual recovers first-pass rounding

A single query multiplies against many historical keys, so rounding error in Q ripples across the entire row of attention scores. The authors quantize Q, then quantize the difference between the original Q and that first approximation, producing two FP4 terms with independent scales. Multiplying both terms by K and summing approximates the original scores.

The idea is simple: store a coarse value, then keep a separate correction term. In the [query quantization code](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_decode_kernel/quantize_q_kernel.py), the second term really is the residual from the first pass, directly cutting error at this step.

### Probabilities (P): an 8× shift clears underflow

In long contexts, many probability blocks carry tiny values. FP4 can still encode relative ratios inside a block, yet the shared E4M3 scale has limited range and easily rounds down to zero, wiping out an entire block of history.

The implementation scales all probabilities up by 8, folds that factor into the softmax exponential, and cancels it during final normalization. For smaller probability blocks, calibrated thresholds switch scaling rules to lift the scale clear of underflow. The [probability configuration](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_decode_kernel/p_scale.py) defines the modes. The whole point is preserving dynamic range in the long tail of small attention weights.

### Keys (K): rotate, subtract mean, tame outliers

One huge channel in a group hijacks the shared scale, leaving smaller values coarsely rounded. Hardware forces grouping along each token's channels, ruling out arbitrary statistical reordering.

The method pairs an offline-calibrated mean with a matched Hadamard rotation to cancel static offsets and spread out outlier channels, then picks the lower-reconstruction-error scale from a small candidate set. Checking the code order, it rotates K first and subtracts the rotated mean afterward (see the [key write path](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_decode_kernel/quantize_kv_kernel.py#L123-L162), [rotation](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_vllm/rotation.py) and [reference quantization implementation](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_decode_kernel/reference.py)). Mathematically, a shared shift leaves softmax unchanged and matched orthogonal transforms preserve inner products. Actual quantization error still depends on data distribution; when moving to a new domain, model version or context length, check how well the offline calibration set still covers it.

## Keeping the accuracy fixes fast on the GPU

Once FP4 matmuls speed up, softmax can quickly become the new bottleneck. Standard layouts dispatch work across query heads, but decode query-head groups are small—leaving some threads idle while a few scan long runs of keys sequentially.

The authors transpose the layout, spread threads across historical keys and compute softmax with a parallel reduction. The block maximum needed for probability quantization reuses an intermediate result, avoiding an extra scan. See the [decode kernel snippet](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_decode_kernel/fp4_decode_kernel.py#L5382-L5508).

Dual-residual Q looks like an extra matrix multiply on paper. The implementation packs both Q terms into slots the tensor core would otherwise zero-pad, emitting both sets of scores from one wider multiply before summing them in FP32. In this commit, that path turns on only when each KV head maps to 4, 8 or 16 query heads along with conditions such as a single Q stage; see the [enabling conditions](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_decode_kernel/fp4_decode_kernel.py#L859-L866).

The online cache uses mixed precision: the main path keeps the first 16 tokens and recent tokens in an incomplete 128-token page in BF16, quantizing each page once it fills. Device-side control kernels manage buffers and paged storage to cut metadata overhead. Entry points sit in the [decode kernel](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_decode_kernel/fp4_decode_kernel.py) and [cache promotion implementation](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_vllm/promote.py).

## Three metrics to read separately

Accuracy is reported as a seven-benchmark average. In the official README, Qwen3-4B-Thinking-2507 and Qwen3-30B-A3B-Thinking-2507 each drop less than 0.5 percentage points relative to BF16 KV across LongBench Pro, MRCR, RULER-NIAH, AIME 2024/2025, LiveCodeBench v6 and GPQA-Diamond ([official results and evaluation entry point](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/README.md)). Individual scores move more: on the 4B model, MRCR slips from 38.82 to 36.68, a 2.14-point drop smoothed over by gains on other tasks. The authors describe the aggregate as "near-lossless," yet retrieval workloads still call for checking individual tasks and outputs.

Decode kernel speed and full serving performance are separate measurements. The official benchmark splits synthetic-input kernel tests from full vLLM throughput runs. Keeping that boundary matters during evaluation: a faster operator shrinks decode itself, while queueing, prefill and scheduling still govern user wait times.

Service throughput also captures memory-capacity headroom. The README's B300 experiments cover 64K input on one GPU (`TP=1`) and 128K input on two GPUs (`TP=2`) across concurrency 1, 8, 16, 32 and 64; for these long-context runs, the paper reports peak per-GPU throughput at 2.4× to 3.0× BF16 KV ([benchmark configuration](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/benchmark/README.md)). Shrinking the cache lets the server admit more requests at once, so that peak multiplier blends operator speedup with higher concurrency.

For deployment decisions, fix the model, context length, concurrency and quality bar, then plot full throughput-latency curves. Kernel peak, single-request latency and service throughput each tell a different part of the story.

## MLA takes a mixed-precision shortcut

In [Appendix G](https://arxiv.org/html/2611.09825v1#A7), the Hy4-preview MLA adaptation keeps the positional branch in BF16, runs score multiplication in FP4, then dequantizes weighted aggregation to FP16—skipping P quantization. The authors report no MLA latency gain. That differs from the GQA path's two native FP4 matmuls; right now the confirmed change sits on the precision boundary and memory side.

## Gates before moving this to production

The [official README](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/README.md) labels this an external vLLM CUSTOM backend outside upstream vLLM. The install path targets B200 or B300, CUDA 13 or later and Python 3.12; kernel figures from other hardware in the paper come from separate experimental setups. Original code ships under MIT, third-party components keep their own licenses and some softmax helpers derive from BSD-licensed code—details sit in [NOTICE](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/NOTICE).

Source constraints go deeper than the README. The [backend](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_vllm/backend.py) restricts the FP4 path to head dimension 128 and 128-token pages. [Configuration checks](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_vllm/guards.py) reject combinations including prefix caching, chunked prefill, speculative decoding, KV offload and multistage pipeline parallelism. Those are engineering limits in the examined commit. Before comparing baselines head-to-head, align precision, mixed-cache layout and serving-framework settings first.

Before running a pilot, I would break evaluation into three questions:

1. On the same model and request batch, does the subtask your business cares about most lose ground? Inspect per-task scores, not just the seven-benchmark mean.
2. At fixed concurrency, does each user finish faster, or does higher total throughput come mainly from fitting more requests into freed memory?
3. After disabling features like prefix caching for the new backend, how much gain gets eaten by repeated work? That migration risk follows directly from the current guards; the paper did not measure it.

For critical workloads, validate against task success rates and long-tail failures during free generation, checking each task and load profile individually.

My take: BitDecoding-FP4's real contribution is getting low-bit storage, numerical stability and GPU execution to pull together along one path. Teams already running Blackwell hardware and hitting memory ceilings under long-context, high-concurrency serving should run the [official benchmarks](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/benchmark/README.md) and [evaluation flow](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/evaluation/README.md) directly. For short requests, other model architectures or stacks that depend on the unsupported serving features above, measure task quality and latency distributions on real traffic before committing to a migration.
