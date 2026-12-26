---
title: "llama.cpp's new MoE cache path: When computing an expert on the CPU beats moving it to the GPU"
permalink: /en/2026/11/08/llama-cpp-moe-cache-cpu-share/
date: 2026-11-08T05:40:09+08:00
summary: "Build b12191 adds CPU sharing and autotuning for experts held in host memory. The choice depends on weight uploads, cache reuse and parallel execution. The tuner measures a handful of configurations and predicts the rest."
section: explainer
label: "Local inference"
tags: [llama.cpp, MoE, Inference optimization, CPU, Caching]
demo: false
sources:
  - title: "llama.cpp b12191 prerelease build"
    url: "https://github.com/ggml-org/llama.cpp/releases/tag/b12191"
  - title: "b12191 Release API: published_at and prerelease"
    url: "https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/b12191"
  - title: "PR #30966: CPU expert computation and tuning script"
    url: "https://github.com/ggml-org/llama.cpp/pull/30966"
  - title: "MoE cache documentation at the reviewed revision"
    url: "https://github.com/ggml-org/llama.cpp/blob/e95426f16982054c379ca7bdc8186996dd22f0fe/docs/moe-cache.md"
  - title: "Tuning script at the reviewed revision"
    url: "https://github.com/ggml-org/llama.cpp/blob/e95426f16982054c379ca7bdc8186996dd22f0fe/scripts/moe-cache-tune.py"
  - title: "Cache implementation at the reviewed revision"
    url: "https://github.com/ggml-org/llama.cpp/blob/e95426f16982054c379ca7bdc8186996dd22f0fe/src/llama-moe-cache.cpp"
  - title: "MoE computation graph at the reviewed revision"
    url: "https://github.com/ggml-org/llama.cpp/blob/e95426f16982054c379ca7bdc8186996dd22f0fe/src/llama-graph.cpp"
translated_on: '2026-12-26'
source_sha256: fd0c76e4756ff3f66cebac0cbb700f221deb5112c7cc2447bc0777e4ae8a5ad9
editorial_version: v2
last_modified_at: '2026-12-26'
---


**Reporting cutoff: November 8, 2026, 05:40:09 Beijing time.** We checked official release records, the PR, documentation and pinned source. We did not install the build or benchmark it on CPUs or GPUs. The figures below come from a contributor's development records. The interpretation, trade-offs and proposed tests are our own.

Build b12191 introduces an instructive option for local MoE inference. Expert weights stay in host memory, with only some cached on the device. When a request selects uncached experts, the CPU can compute some of them directly, avoiding an upload for each.

This exposes an often overlooked choice. **For a small batch, moving weights can take longer than doing the work where they already reside.** CPU sharing also adds compute, result transfers and synchronization, and changes what the cache contains later. The best setting depends on the whole execution path, beyond either chip's peak arithmetic rate.

## What shipped?

GitHub gives the release's `published_at` as **November 7, 2026, at 21:11:11 UTC, or November 8 at 05:11:11 in Beijing**, within this edition's preceding 24 hours. GitHub marks b12191 a **pre-release**. This walkthrough pins commit `e95426f16982054c379ca7bdc8186996dd22f0fe` so later mainline changes stay out of the analysis. [Release record](https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/b12191)

PR #30966 opened on October 22 and merged on November 7 at 16:20:59 UTC. The feature's inclusion in this public build is the news. The idea of distributing computation between CPU and GPU is older. [Public PR](https://github.com/ggml-org/llama.cpp/pull/30966)

The existing `--moe-cache-mib` sets the device expert cache capacity. The new `--moe-cache-cpu-share F` assigns a fraction of missing experts to the CPU. The defaults are 0 MiB and 0 respectively. Upgrading alone enables neither feature. The repo also ships `scripts/moe-cache-tune.py`, which runs a short calibration and fits a timing model to narrow down parameters. [Pinned documentation](https://github.com/ggml-org/llama.cpp/blob/e95426f16982054c379ca7bdc8186996dd22f0fe/docs/moe-cache.md)

## Expert caching and KV caching solve different problems

An MoE router selects a subset of experts for an input. Activating fewer parameters reduces computation per step, but currently inactive weights still need to be stored because later tokens may select them.

When VRAM cannot hold every expert, the standard setup leaves weights in host memory and caches frequently used experts on the device. Those are model weights. The KV cache stores attention state that grows with context length. Both share device memory, so growing one squeezes the other along with runtime buffers.

Build b12191 splits the selected experts into three paths:

1. **Cache hits**: weights are already on the device, so the device runs them directly.
2. **Misses assigned to the CPU**: the CPU reads host-resident weights and computes in place without inserting the expert into the device cache.
3. **Remaining misses**: weights upload, the cache updates, and the device computes them.

Thus `F=0.5` does not assign half the model or half the tokens to the CPU. It applies to **distinct eligible missing experts per layer per microbatch**, after deduplication. Counts are discrete, and cache state and the execution path also matter. The implementation carries fractional remainders forward to maintain the long-run share. An individual step may assign a different fraction. [Cache allocation implementation](https://github.com/ggml-org/llama.cpp/blob/e95426f16982054c379ca7bdc8186996dd22f0fe/src/llama-moe-cache.cpp#L795-L829)

## Lower hit rate can still mean faster generation

CPU sharing wins when host reads and CPU compute are fast relative to weight uploads. The documentation cites fast RAM, a PCIe 4 link, or expert weights outside page-locked memory as conditions worth testing. A hardware generation by itself guarantees no particular speed.

Loading mode matters. The pinned documentation says host experts usually use page-locked memory with `-lm none`, `-lm mlock` or `-lm dio`, except with `--no-host`. The default mmap path behaves differently. Page-locked memory saturates the upload link much better, leaving CPU sharing little upside. Change the loading mode and CPU share separately to identify their effects. [Loading and transfer conditions](https://github.com/ggml-org/llama.cpp/blob/e95426f16982054c379ca7bdc8186996dd22f0fe/docs/moe-cache.md)

Development calibration records for Qwen3.8-Flash-Next IQ4_NL in the PR illustrate the trade-off.

| Cache size | CPU share | Recorded generation speed | Hit rate |
|---|---:|---:|---:|
| 6,464 MiB | 0 | 24.2 token/s | 73.3% |
| 6,464 MiB | 0.95 | 47.6 token/s | 61.5% |
| 19,392 MiB | 0 | 65.5 token/s | 93.5% |
| 19,392 MiB | 0.95 | 54.1 token/s | 71.6% |

With a small cache, the lower hit rate coincided with faster generation. With the larger cache, raising the share to 0.95 slowed generation. **Hit rate counts neither the uploads avoided nor the work added on the CPU path.** Misses handled by the CPU also change the future cache contents because those experts do not enter the cache.

These are a single set of development outputs from the PR author. We did not reproduce them, and they are not an independent end-to-end benchmark of b12191. The surrounding example does not give a full CPU, GPU, RAM and interconnect configuration. It establishes neither a speed guarantee nor a general speedup factor. [Original output and context](https://github.com/ggml-org/llama.cpp/pull/30966)

## Two details that matter on real workloads

**Fill the cache before sharing.** Shunting most misses to the CPU from a cold start leaves the device cache warming at a crawl. The implementation enables CPU share only once all slots in the relevant cache group hold experts. Earlier misses are uploaded. Measure cold and warm caches separately. A warm prediction does not explain first-conversation latency.

**Prefer low-reuse misses for the CPU.** The code chooses using a CRF score that combines recency and frequency. Lower-scoring misses stay on the CPU first. Repeated use raises an expert's score, giving it a chance to enter the device cache. Unlike random assignment, this means both capacity and request content influence CPU assignment and later cache state. [Cache policy and sharing conditions](https://github.com/ggml-org/llama.cpp/blob/e95426f16982054c379ca7bdc8186996dd22f0fe/src/llama-moe-cache.cpp#L183-L287)

Compatibility also matters. This path primarily serves small batches such as decoding and speculative decoding. The cache mapping is bypassed when a microbatch exceeds 32 tokens or needs more experts than the slots can accommodate. The CPU-sharing graph excludes the relevant paths for LoRA, routing weights applied before the expert FFN, and rotated expert weights. Backend offload decisions for the batch also affect eligibility. **Loading a model successfully does not establish that this optimization ran.** [Cache and backend checks](https://github.com/ggml-org/llama.cpp/blob/e95426f16982054c379ca7bdc8186996dd22f0fe/src/llama-moe-cache.cpp#L687-L719) · [Graph conditions](https://github.com/ggml-org/llama.cpp/blob/e95426f16982054c379ca7bdc8186996dd22f0fe/src/llama-graph.cpp#L2416-L2423)

## What the autotuner actually measures

The script avoids blindly enumerating all configurations. Its output has three distinct layers.

**First, measured calibration.** The script starts a server for six configurations spanning two cache sizes and shares of 0, 0.5 and 0.95. At the pinned revision, the first configuration generates two continuations of at most 2,048 tokens each. Each remaining configuration generates two of at most 512 tokens, subject to context capacity. It varies random seeds on the same story-continuation prompt and records generation time and expert-access traces. This samples a narrow workload.

**Second, fitting and replay.** The script models per-token upload time, CPU compute, extra splitting overhead, overlap and other work. It replays recorded expert routes through a cache-policy simulator. Speeds for the rest of the size/share grid are predictions. It skips the first half of the combined trace as warm-up and explicitly labels the output as a warm-cache prediction. Only the calibration points were actually run.

**Third, the recommendation.** Among the shares for a candidate size, the script favors a lower share near the predicted optimum. Specifically, per-token time must be at most 1.05 times the minimum. If the candidates cannot fit all experts, it reports the choice for the largest candidate cache. If all experts fit on the device, it suggests removing `-cmoe` or retuning over a smaller cache range. CPU energy, multiuser tail latency and all possible cache capacities lie outside its objective. [Calibration, timing model and selection code](https://github.com/ggml-org/llama.cpp/blob/e95426f16982054c379ca7bdc8186996dd22f0fe/scripts/moe-cache-tune.py)

If fitting fails or relative calibration error exceeds 10%, the script errors out without a recommendation. That detects some noisy or unsuitable fits. It cannot establish accuracy on new prompts, long conversations, concurrent requests or machines running other jobs.

Two details are easy to overlook in use.

- `--max-mib` limits candidate recommended sizes. The two calibration sizes are calculated separately from expert size and available device memory. **It is not a hard device-memory ceiling for all six calibration runs.**
- The script reuses old calibration results by command string. The binary, the model at the same path or the machine state may have changed while the command stayed the same. Pass a fresh `--out` directory when remeasuring.

These observations concern the pinned script. Later versions can behave differently. [`tune` and `run_server` implementation](https://github.com/ggml-org/llama.cpp/blob/e95426f16982054c379ca7bdc8186996dd22f0fe/scripts/moe-cache-tune.py)

## Running a clean local experiment

Start with deployments that already keep experts in host memory and mostly serve small-batch generation. If all experts already fit on the device or long-prompt processing dominates, other optimizations may matter more.

We suggest a three-step test.

1. **Lock the baseline.** Pin the source revision, model file and quantization, thread count, context length, loading mode, expert placement, and background load. Keep a share=0 baseline at the same cache size to isolate CPU sharing from extra cache capacity.
2. **Test the recommendation.** Remeasure the recommended and neighboring values with real conversations, code and long-output workloads. Record cold and warm generation, time to first token, CPU usage, and host and device memory. For a shared service, include concurrency and tail latency.
3. **Check output quality.** The design runs the same selected experts on different devices. It does not deliberately skip experts. Different backends and numerical paths still require testing before claiming token-by-token agreement or unchanged quality.

Build b12191 turns an upload on every miss into a measurable choice. It gives memory-constrained MoE deployments another way to divide the work. **Time caching, transfers and computation together. Maximizing either hit rate or CPU participation in isolation can miss the fastest experience for users.**
