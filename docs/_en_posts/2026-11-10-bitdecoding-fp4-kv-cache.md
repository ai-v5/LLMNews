---
title: "BitDecoding-FP4: Preserving Accuracy and Throughput With a 4-Bit KV Cache"
permalink: /en/2026/11/10/bitdecoding-fp4-kv-cache/
date: 2026-11-10T05:46:00+08:00
summary: "BitDecoding-FP4 designs query quantization, probability-underflow handling and key-outlier treatment together with GPU kernels. The authors report near-BF16 mean accuracy and higher throughput on specified long-context workloads. We examine the compute path, benchmark averages, hardware, MLA adaptation and implementation limits."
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
translated_on: '2026-12-26'
source_sha256: cc4ef8ca6e2891d5363fe8b166df28b877f85214ca6c50951b393010f6255349
editorial_version: v2
last_modified_at: '2026-12-26'
---


## What was newly announced?

Researchers at the University of Edinburgh and Tencent Hunyuan present **BitDecoding-FP4**, a method for sending low-bit KV caches directly to FP4 tensor cores while limiting accuracy loss. The contribution goes beyond saving memory with 4-bit values. It addresses numerical error, operator layout and online serving along one compute path.

This article draws on [v1 of the paper and all appendices](https://arxiv.org/html/2611.09825v1) and official repository commit `4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f`. We checked materials through **05:46 Beijing time on November 10, 2026**. LLMNews did not run the models, kernels or benchmarks. All performance figures below are author-reported.

The [submission record](https://arxiv.org/abs/2611.09825v1) gives November 6 at 18:13 UTC, while the paper appears in the [official November 9 arXiv announcements](https://arxiv.org/list/cs.AI/recent). The [official RSS feed](https://rss.arxiv.org/rss/cs.AI) marks v1 as new with a `pubDate` of November 9 at 00:00 (UTC−5), or 13:00 Beijing time—the feed's daily batch timestamp. This is the daily batch timestamp rather than an individual posting log. Under the [announcement schedule](https://info.arxiv.org/help/availability.html), that submission batch normally posts Sunday at 20:00 US Eastern (November 9 at 09:00 Beijing time). Earlier code commits already existed. The new paper announcement qualifies for this issue, independent of the original open-source date.

## Why 4-bit storage alone falls short

At each new token, attention scores the current query Q against historical keys K, then weights values V by the resulting probabilities P. Longer histories and more concurrent requests make KV capacity and read costs increasingly important.

Low-bit storage trims bytes moved. If the kernel still has to unpack every cache block back to high precision before multiplying, decode still eats the conversion cost. This work seeks to run both QK and PV matrix multiplications on FP4 tensor cores in the main GQA path. Q and P must therefore tolerate low precision alongside K and V.

The project uses microscaling formats. NVFP4 shares one 8-bit E4M3 scale across 16 four-bit values. MXFP4 shares an E8M0 scale across 32 values. Compare the [format definitions](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_decode_kernel/_decode.py#L44-L49) with [NVIDIA's description](https://developer.nvidia.com/blog/introducing-nvfp4-for-efficient-and-accurate-low-precision-inference/). Under this implementation's page data and block-scale layout, NVFP4 averages 4.5 bits before other overhead. Dividing BF16's 16 bits by 4 does not directly give whole-service memory savings.

Grouping means sharing a scale. Dual-residual treatment applies to Q and does not split higher-bit KV into bit planes for reconstruction. The numerical details below come from reading the public implementation, without independent runtime measurements.

## Three error sources, three targeted fixes

### Queries: a second FP4 representation recovers part of the first rounding residual

A query multiplies against many historical keys. Its rounding error affects an entire row of attention scores. The authors quantize Q, then quantize the difference between the original Q and its first approximation. Each FP4 term has its own scale. Adding their products with K approximates the original scores.

Think of recording a coarse value and a separate correction. In the [query quantization code](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_decode_kernel/quantize_q_kernel.py), the second term is indeed the residual from the first approximation. It reduces error at this step without guaranteeing a correct final answer.

### Probabilities: keeping blocks of small attention weights from becoming zero

In long contexts, many probability blocks carry tiny values. Even when FP4 can represent the relative values, the limited E4M3 range can round their shared scale to zero, removing an entire block of historical information.

The implementation scales all probabilities up by 8, folds that factor into the softmax exponential, and cancels it during final normalization. For smaller probability blocks, calibrated thresholds switch scaling rules to lift the scale clear of underflow. The [probability configuration](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_decode_kernel/p_scale.py) lists the modes. The operation preserves information in small probabilities without simply increasing attention.

### Keys: keeping outlier channels from dominating a group

A single unusually large value can dictate the shared scale of a group, leaving smaller values coarsely rounded. Hardware requires channel grouping within each token and thus constrains the choice of statistically favorable layouts.

The method pairs an offline-calibrated mean with a matched Hadamard rotation to cancel static offsets and spread out outlier channels, then picks the lower-reconstruction-error scale from a small candidate set. The code rotates K first and then subtracts its rotated mean. See the [key write path](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_decode_kernel/quantize_kv_kernel.py#L123-L162), [rotation](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_vllm/rotation.py) and [reference quantization implementation](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_decode_kernel/reference.py). Mathematically, a shared shift leaves softmax unchanged and matched orthogonal transforms preserve inner products. Quantization error remains and requires empirical checks.

Coverage of the offline calibration data remains a deployment question. Good performance on the authors' models and inputs cannot establish that other domains, model versions or context lengths need no rechecking.

## Keeping numerical corrections from slowing the kernel

Once FP4 matmuls speed up, softmax can quickly become the new bottleneck. Standard layouts dispatch work across query heads, but decode query-head groups are small—leaving some threads idle while a few scan long runs of keys sequentially.

The authors transpose the layout, spread threads across historical keys and compute softmax with a parallel reduction. The block maximum needed by probability quantization reuses an intermediate result, saving another scan. [Kernel implementation](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_decode_kernel/fp4_decode_kernel.py#L5382-L5508)

Dual-residual Q appears to require an extra matrix multiplication. The implementation stacks both Q terms into positions the tensor core would otherwise pad with zeros. One wider multiply produces both sets of scores, which are added in FP32. This commit enables the optimization only with 4, 8 or 16 query heads per KV head and other conditions including a single Q stage. It does not provide free additional computation for arbitrary matrices. [Enabling conditions](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_decode_kernel/fp4_decode_kernel.py#L859-L866)

The online cache is mixed precision. The online cache uses mixed precision: the main path keeps the first 16 tokens and recent tokens in an incomplete 128-token page in BF16, quantizing each page once it fills. Device-side control kernels manage the buffers and paged cache to reduce metadata overhead. [Decode kernel](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_decode_kernel/fp4_decode_kernel.py) · [Cache promotion implementation](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_vllm/promote.py)

## Three metrics to read separately

**Accuracy is an average across benchmarks.** In the official README, the seven-benchmark means for Qwen3-4B-Thinking-2507 and Qwen3-30B-A3B-Thinking-2507 each fall by less than 0.5 percentage points relative to BF16 KV. The seven cover LongBench Pro, MRCR, RULER-NIAH, AIME 2024/2025, LiveCodeBench v6 and GPQA-Diamond. [Official results and evaluation entry point](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/README.md)

Individual benchmarks can differ by more than 0.5 points. For example, the 4B model's MRCR score falls from 38.82 to 36.68, a 2.14-point decline partly offset by gains elsewhere. The authors' near-lossless characterization of the aggregate does not guarantee unaffected retrieval tasks or individual outputs.

**Kernel and service speedups measure different things.** The official benchmark runs a synthetic-input decode kernel test separately from full vLLM throughput. Evaluations should retain that distinction. A faster operator improves one part of the path, while queueing, prefill and scheduling still affect user waits.

**Memory capacity also affects service throughput.** The README's B300 experiments cover 64K input on one GPU at TP=1 and 128K input on two GPUs at TP=2, with concurrency 1, 8, 16, 32 and 64. For these long-context cases the paper reports peak per-GPU throughput 2.4 to 3.0 times BF16 KV. Smaller caches admit more requests, so single-request operator acceleration cannot explain all of the peak gain. [Benchmark configuration](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/benchmark/README.md)

Kernel peak, latency of one request and service throughput cannot be combined into a universal speedup. For deployment decisions, fix the model, context length, concurrency and quality bar, then plot full throughput-latency curves.

## A different precision boundary in the MLA adaptation

In [Appendix G](https://arxiv.org/html/2611.09825v1#A7), the Hy4-preview MLA adaptation keeps the positional branch in BF16, runs score multiplication in FP4, then dequantizes weighted aggregation to FP16—skipping P quantization. The authors report no MLA latency gain. The two native FP4 multiplies of the main GQA path therefore cannot be assumed for MLA, nor can capacity reduction establish faster serving.

## Gates before moving this to production

The [official README](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/README.md) identifies an external vLLM CUSTOM backend requiring B200 or B300, CUDA 13 or later and Python 3.12. Original implementation code uses MIT, and third-party components retain their licenses. Some softmax helpers derive from BSD-licensed code. See the [NOTICE](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/NOTICE). This is outside upstream vLLM. Kernel figures on other hardware in the paper do not establish that the installation entry point supports it.

Source code gives more precise constraints than the README. The [backend](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_vllm/backend.py) limits the FP4 path to head dimension 128 and 128-token pages. [Configuration checks](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_vllm/guards.py) reject combinations including prefix caching, chunked prefill, speculative decoding, KV offload and multistage pipeline parallelism. These are limitations of the examined commit, rather than theoretical impossibilities.

Baseline comparisons also need matched precision, mixed-cache and serving-framework configurations. One experiment cannot rank entire projects.

A practical evaluation should answer at least three questions. First, on the same model and requests, does quantization harm the business-critical subtask even if the overall mean holds up? Second, at fixed concurrency does each user finish sooner, or does higher total throughput come primarily from fitting more requests? Third, after disabling features such as prefix caching for the new backend, does the service repeat work it previously saved? The third is a migration risk inferred from the implementation constraints. The paper did not measure a negative return.

For critical applications, controlled numerical tests cannot replace task success and long-tail failure analysis during free generation. Similar means still warrant checks per task and workload.

Our assessment is that the main contribution lies in coordinating low-bit storage, numerical stability and GPU execution. Services already using Blackwell and constrained by memory at long context and high concurrency merit testing with the [official benchmarks](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/benchmark/README.md) and [evaluation procedure](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/evaluation/README.md). For short requests, different model architectures or systems relying on the unsupported serving features, measure task quality and latency distributions under real workloads before deciding whether to migrate.
