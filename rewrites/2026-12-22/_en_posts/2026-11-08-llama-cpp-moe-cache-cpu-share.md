---
title: "llama.cpp's new MoE cache path: when computing on the CPU beats moving experts to the GPU"
permalink: /en/2026/11/08/llama-cpp-moe-cache-cpu-share/
date: 2026-11-08T05:40:09+08:00
summary: "Build b12191 adds CPU sharing and autotuning for host-resident MoE experts. The goal is balancing weight uploads, cache reuse, and parallel compute rather than maximizing CPU share—and keeping calibrated runs distinct from modeled predictions."
last_modified_at: "2026-12-22"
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
translated_on: "2026-12-22"
source_sha256: "adaa0c865bd7aae6b8b322d2083a932450b7aff51d319192773bdc10dcc73c6b"
---

Build b12191 adds a practical option for memory-constrained local MoE inference: keep expert weights in host memory, hold only the hot set in the GPU cache, and let the CPU compute part of the cache misses in place instead of uploading every missing expert first.

For small batches, moving weights often takes longer than running the work directly on the CPU. Build b12191 hands that overlooked knob to the operator. CPU sharing still carries compute, result-transfer, and synchronization overhead, and it changes which experts stay cached next. The best setting comes from the full execution path—comparing peak FLOPS alone misses the bottleneck.

## What b12191 added

GitHub lists `published_at` for b12191 as November 7, 2026, at 21:11:11 UTC (November 8 at 05:11:11 Beijing time), inside the 24-hour window ahead of the November 8 edition, and marks it a pre-release. This walkthrough pins commit `e95426f16982054c379ca7bdc8186996dd22f0fe` so later mainline changes stay out of the analysis. [Release record](https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/b12191)

PR #30966 opened on October 22 and merged on November 7 at 16:20:59 UTC. Splitting work across CPU and GPU is an old idea; what changed here is that it landed in a public build. [Public PR](https://github.com/ggml-org/llama.cpp/pull/30966)

On the CLI, the existing `--moe-cache-mib` sets device-side expert cache capacity, and the new `--moe-cache-cpu-share F` controls what fraction of missed experts goes to the CPU. Their defaults are 0 MiB and 0, so upgrading turns neither on automatically. The repo also ships `scripts/moe-cache-tune.py`, which runs a short calibration and fits a timing model to narrow down parameters. [Pinned documentation](https://github.com/ggml-org/llama.cpp/blob/e95426f16982054c379ca7bdc8186996dd22f0fe/docs/moe-cache.md)

## Expert caching and KV caching solve different problems

MoE routing activates only a slice of experts per step. That trims compute, but cold expert weights still have to stay in memory because any upcoming token can pick them.

When VRAM cannot hold every expert, the standard setup leaves weights in host memory and caches frequently used experts on the device. Those are model weights. The KV cache stores attention state that grows with context length. Both share device memory, so growing one squeezes the other along with runtime buffers.

Build b12191 splits the selected experts into three paths:

1. **Cache hits**: weights are already on the device, so the device runs them directly.
2. **Misses assigned to the CPU**: the CPU reads host-resident weights and computes in place without inserting the expert into the device cache.
3. **Remaining misses**: weights upload, the cache updates, and the device computes them.

That means `F=0.5` does not mean "half the model" or "half the tokens." It applies to eligible, deduplicated cache-miss experts per layer per microbatch—counted by distinct experts, not by raw miss accesses. Discrete counts, cache state, and the execution path all shape the split; the source carries a fractional remainder across steps to hold the long-run share, so individual steps fluctuate. [Cache allocation implementation](https://github.com/ggml-org/llama.cpp/blob/e95426f16982054c379ca7bdc8186996dd22f0fe/src/llama-moe-cache.cpp#L795-L829)

## Lower hit rate can still mean faster generation

CPU sharing wins when host reads and CPU compute are fast relative to weight uploads. The official docs point to fast RAM, PCIe 4 links, or expert weights outside page-locked memory. Treat those as clues for what to test first; real gains still have to be measured on your own machine.

Loading mode can flip the result outright. The pinned docs note that `-lm none`, `-lm mlock`, and `-lm dio` normally put host experts in page-locked memory (`--no-host` is the exception), while default `mmap` does not. Page-locked memory saturates the upload link much better, leaving CPU sharing little upside. Pin the loading mode during comparisons so you keep its effect separate from CPU share. [Loading and transfer conditions](https://github.com/ggml-org/llama.cpp/blob/e95426f16982054c379ca7bdc8186996dd22f0fe/docs/moe-cache.md)

A development calibration log for Qwen3.8-Flash-Next IQ4_NL in the PR makes the trade-off obvious:

| Cache size | CPU share | Recorded generation speed | Hit rate |
|---|---:|---:|---:|
| 6,464 MiB | 0 | 24.2 token/s | 73.3% |
| 6,464 MiB | 0.95 | 47.6 token/s | 61.5% |
| 19,392 MiB | 0 | 65.5 token/s | 93.5% |
| 19,392 MiB | 0.95 | 54.1 token/s | 71.6% |

With the 6,464 MiB cache, raising share from 0 to 0.95 dropped hit rate from 73.3% to 61.5% while pushing throughput from 24.2 to 47.6 token/s. With the 19,392 MiB cache, the same 0.95 setting slowed generation from 65.5 down to 54.1 token/s. Hit rate ignores both the uploads avoided and the CPU compute added, and CPU-handled misses stay out of cache, altering what gets cached next.

These numbers come from a single development calibration run posted by the PR author, without a full CPU, GPU, RAM, and interconnect spec listed next to the table. They illustrate the direction cleanly; measure on your own hardware to estimate the speedup you will actually get. [Original output and context](https://github.com/ggml-org/llama.cpp/pull/30966)

## Two mechanisms and compatibility gates that decide real workloads

**Fill the cache before sharing.** Shunting most misses to the CPU from a cold start leaves the device cache warming at a crawl. The current code waits until every slot in the relevant cache group holds an expert before enabling CPU share, uploading earlier misses as usual. Log cold starts and warm caches separately—warm steady-state throughput explains decoding speed, not first-turn wait time.

**Send low-reuse misses to the CPU first.** The code scores experts with a CRF value combining recency and frequency and keeps lower-scoring misses on the CPU. Repeatedly hit experts build score and earn a cache slot. Unlike random routing, cache capacity and prompt content both shape which experts run on the CPU and what stays cached later. [Cache policy and sharing conditions](https://github.com/ggml-org/llama.cpp/blob/e95426f16982054c379ca7bdc8186996dd22f0fe/src/llama-moe-cache.cpp#L183-L287)

Compatibility gates also matter. This path targets small batches like decoding and speculative decoding: the code bypasses cache mapping when a microbatch exceeds 32 tokens or needs more experts than available slots. The CPU-sharing graph also skips LoRA, routing weights applied before the expert FFN, and rotated expert weights; backend offload decisions for the batch affect CPU-path eligibility as well. Before shipping, I would verify the optimization actually fired on the target model—loading cleanly alone tells you nothing about that. [Cache and backend checks](https://github.com/ggml-org/llama.cpp/blob/e95426f16982054c379ca7bdc8186996dd22f0fe/src/llama-moe-cache.cpp#L687-L719) · [Graph conditions](https://github.com/ggml-org/llama.cpp/blob/e95426f16982054c379ca7bdc8186996dd22f0fe/src/llama-graph.cpp#L2416-L2423)

## What the autotuner actually measures

`moe-cache-tune.py` saves you from blind grid searches, provided you read its output in three separate layers.

1. **Calibrated runs.** The script launches a server across six configs: two cache sizes crossed with shares of 0, 0.5, and 0.95. At the pinned revision, the first config generates two continuations of up to 2,048 tokens each, and the other five generate two of up to 512 tokens each, capped by context length. It uses a single story-continuation prompt with varied random seeds and records generation time alongside expert-access traces—a narrow sample meant for fitting a timing model.
2. **Fit and replay.** The script splits per-token latency into upload, CPU compute, extra split overhead, overlap, and remaining work, then replays recorded expert routes through a cache-policy simulator. Every other size/share cell on the grid is a prediction. Replay skips the first half of the merged trace as warm-up and marks outputs as warm-cache predictions. Only those six calibration points actually ran on hardware.
3. **Recommendation.** For each candidate cache size, the script favors a lower share close to the fastest prediction—specifically where predicted per-token time is at most 1.05 times the minimum. When candidates cannot fit every expert, it reports the choice for the largest candidate cache; when all experts fit on the device, it suggests dropping `-cmoe` or shrinking the candidate range and rerunning. The objective covers single-point speed only, leaving CPU power, multiuser tail latency, and capacities outside the candidate range out of scope. [Calibration, timing model, and selection code](https://github.com/ggml-org/llama.cpp/blob/e95426f16982054c379ca7bdc8186996dd22f0fe/scripts/moe-cache-tune.py)

If fitting fails or relative calibration error exceeds 10%, the script errors out without a recommendation. That catches obvious noise and bad fits; accuracy on new prompts, long sessions, concurrent load, or busy hosts still needs testing against real traffic.

Two script behaviors at this pinned revision are easy to trip over:

- `--max-mib` only bounds candidate capacities during recommendation. The two calibration sizes are computed separately from expert size and free device memory, so calibration runs can exceed `--max-mib`.
- Calibration outputs are reused by command string. If you swapped the binary, replaced the model at the same path, or changed machine load, an unchanged command still pulls old results. Pass a fresh `--out` directory when remeasuring.

[`tune` and `run_server` implementation](https://github.com/ggml-org/llama.cpp/blob/e95426f16982054c379ca7bdc8186996dd22f0fe/scripts/moe-cache-tune.py)

## Running a clean local experiment

Start with deployments that already keep experts in host memory and mostly serve small-batch generation. If every expert fits in VRAM or long-prompt prefill dominates, spend your tuning time elsewhere first.

I recommend validating in three steps:

1. **Lock the baseline.** Pin the source revision, model file and quantization, thread count, context length, loading mode, expert placement, and background load. Keep a `share=0` baseline at the exact same cache size so CPU sharing stays isolated from extra cache capacity.
2. **Retest the recommendation on real workloads.** Run the recommended setting and neighboring values across actual chat, code, and long-output traffic. Record cold and warm generation speeds, time to first token, CPU usage, RAM, and VRAM; add concurrency and tail latency for multiuser services.
3. **Run an output-quality regression check.** By design, this path runs the exact same selected experts on different devices rather than skipping any. Because backends and numerical paths change, run an output regression comparison before switching over to confirm token-level behavior and output quality match expectations.

The real win in b12191 is turning "upload on every miss" into a measurable, tunable choice. Memory-constrained MoE deployments gain a useful dial—and a reminder to time caching, transfers, and compute together rather than chasing hit rate or CPU share in isolation.
