---
title: "VAE latency fell 44%. Why did image requests shrink only 5%?"
date: "2026-12-27T05:30:00+08:00"
summary: "Two H200 diffusion inference patches accelerate the VAE and prompt enhancement. Code, tiled workspace and stage budgets explain the end-to-end gains."
section: "explainer"
label: "Diffusion inference"
tags: ["SGLang","H200","Diffusion inference","VAE","CUDA Graph"]
demo: false
sources: [{"title":"Hopper VAE fast paths #61591","url":"https://github.com/sgl-project/sglang/pull/61591"},{"title":"Hopper VAE merged code","url":"https://github.com/sgl-project/sglang/commit/e24bf01898913ff98c18e0944c163546d7d260ff"},{"title":"ERNIE-Image prompt enhancement #61628","url":"https://github.com/sgl-project/sglang/pull/61628"},{"title":"Prompt enhancement merged code","url":"https://github.com/sgl-project/sglang/commit/0e2c1d078baa06188c7609ffd5347d61cd7d6eb7"},{"title":"MiniMax-H3-Image Ascend proposal #12650","url":"https://github.com/vllm-project/vllm-omni/pull/12650"}]
permalink: "/en/2026/12/27/diffusion-stage-budget/v1/"
translated_on: "2026-12-27"
source_sha256: "afd0d4180f2436e1934780949bfb94241fbf80d5c6954381ec5e5ae2b5f5dfb8"
layout: "post"
lang: "en"
version_of: "/en/2026/12/27/diffusion-stage-budget/"
alternate: "/2026/12/27/diffusion-stage-budget/v1/"
---

Two changes just merged into SGLang illustrate why the time share of each stage determines how much faster image generation can become. On a single H200, the FLUX.2-klein-4B VAE took 44.10% less time, but HTTP end-to-end latency fell by just 5.329%. On the same hardware, ERNIE-Image saved about 5 seconds on prompt enhancement and almost the same amount on its full offline generation request. All measurements below come from public contributor records; we examined the code and checked the arithmetic without rerunning the GPU experiments.

## 1. Three major pieces of computation in image generation

In these diffusion systems, an autoregressive language model may expand the input prompt before a text encoder consumes it. The diffusion backbone iteratively denoises latents, and the VAE finally decodes those latents into pixels. VAE decoding and language-model token-by-token Decode are distinct workloads: high-spatial-resolution convolution, attention and upsampling versus repeated accesses to KV state. The two merges target work before and after denoising, respectively; their results cannot be added on one model.

![Computation and timing boundaries from prompt enhancement to pixels]({{ '/assets/en/diffusion-stage-budget.svg' | relative_url }})

[SGLang #61591](https://github.com/sgl-project/sglang/pull/61591) merged on December 26 at 05:40 Beijing time; [SGLang #61628](https://github.com/sgl-project/sglang/pull/61628) merged that day at 11:43. Both reached the main branch; this article concerns those public code revisions and contributor records, without assuming any particular released package already includes them.

| Single H200; fixed model and resolution | Baseline | Candidate | Latency change |
|---|---:|---:|---:|
| FLUX.2-klein-4B 2048×2048 HTTP median | 1393.82 ms | 1319.54 ms | −5.329% |
| Separate synchronized VAE timing | 166.55 ms | 93.10 ms | −44.10% |
| NVML peak memory at that resolution | 26743 MiB | 28279 MiB | +1536 MiB |
| FLUX.2-klein-4B 1024×1024 HTTP median | 273.28 ms | 264.40 ms | −3.252% |
| Separate synchronized VAE timing | 31.05 ms | 21.95 ms | −29.31% |
| NVML peak memory at that resolution | 17907 MiB | 18003 MiB | +96 MiB |
| ERNIE-Image 1024×1024 offline generation mean | 20318.1 ms | 15304.4 ms | −24.68% |
| Prompt Enhancement mean, same configuration | 6526.1 ms | 1536.2 ms | −76.46% |
| ERNIE-Image offline generation median | 20042.1 ms | 15025.3 ms | −25.03% |

## 2. How wide-head attention reduces intermediate work

The FLUX.2 VAE mid-block uses single-head attention of width 512. The wide-attention and vectorized convolution-bias paths were gated to SM100+, leaving SM90 Hopper on another PyTorch SDPA path. The [merged code](https://github.com/sgl-project/sglang/commit/e24bf01898913ff98c18e0944c163546d7d260ff) extends both gates to SM90+. Eligible contiguous BF16 Q, K and V use two-dimensional Q/K tiling, with matrix multiplication producing FP32 logits, BF16 unnormalized probabilities and FP32 P×V accumulation. Convolution bias takes a vectorized route or fuses with subsequent normalization and activation, reducing tensor writes and small kernel overhead.

![Updating per-row accumulators across wide-attention tiles]({{ '/assets/en/diffusion-tiled-attention.svg' | relative_url }})

For attention of length S, the implementation still scans all Q/K pairs. Each Q tile traverses all K tiles, updating the row maximum m, exponential sum l and output numerator o; it rescales the previous l and o by exp(m_old−m_new), adds the current tile's contribution and finally returns o/l. Online softmax avoids materializing the full S×S matrix. Since the kernel casts probabilities to BF16 before P×V, the same mathematical softmax formula does not imply bit-identical floating-point outputs.

On Hopper SM90 when S≥16384, the ordinary 4096×4096 Q/K tile increases to 8192×8192. Other cases retain smaller tiles; workspace allocation failure triggers a small-tile retry, then the normal path if that fails too. For S=65536, the number of logical tile pairs falls from 16×16=256 to 8×8=64. Larger GEMMs reduce softmax, update and dispatch overhead, while the total number of pairs and principal arithmetic remain unchanged. In the contributor's isolated operator measurement, wide attention at S=65536 took 70.78 ms before and 22.33 ms after (3.17× speedup), separate from request latency.

The workspace trade-off is calculable: FP32 logits and BF16 probabilities together use 6 bytes per element, so 4096²×6=96 MiB and 8192²×6=384 MiB, before accounting for outputs, FP32 accumulation and other buffers. Whole-tile L2 residency is therefore unsafe to assume, and the entire service memory increase cannot be attributed to just these matrices.

## 3. Reconstructing the end-to-end time budget

The FLUX experiment used a single H200, 4 denoising steps, CFG=1.0 and breakable CUDA Graph enabled, with the profiler off for HTTP timings. The contributor checked A/A noise and then ran fresh-process ABBA, yielding 12 paired records across two prompts. At 2048×2048, the separately synchronized VAE timing is approximately 166.55/1393.82=11.95% of the baseline median HTTP time. With the rest fixed, Amdahl's latency reduction is 11.95%×44.10%=5.27%, predicting 1320.37 ms, close to the measured 1319.54 ms. Separate synchronized stage profiles and HTTP timing make this an approximate explanation rather than exact per-request accounting.

Another bound follows: even if the entire VAE disappeared and the remaining path stayed fixed, the request could shed only about 11.95% of its time. The PR reports text encoding at 8.60→8.80 ms and denoising at 1195.65→1195.75 ms; denoising remains the main bottleneck here. A/A noise at the two resolutions was 0.153% and 0.368%, with 12/12 paired wins at each, but no high-concurrency queueing, P95/P99 or production throughput measurements. Within either arm, repeated PNGs were byte-identical; across arms PSNR reached 44.91–49.51 dB and SSIM 0.999802–0.999930. Two prompts offer limited visual evidence, far short of a broad quality assessment. Exact mode still bypasses the fast paths, and the author reports 47 passing H200 unit tests.

## 4. Prompt enhancement is expensive in a different model

ERNIE-Image's default prompt enhancer uses a BF16 3.4B Ministral3 to generate more detailed text autoregressively for denoising. Previously every token incurred eager execution and a dynamic KV cache. The [second patch](https://github.com/sgl-project/sglang/commit/0e2c1d078baa06188c7609ffd5347d61cd7d6eb7) assembles QKV and gate/up weights with shared slices, creates static KV buffers and captures a single-token CUDA Graph, using FA3 to access KV. The CPU checks EOS every 8 tokens and truncates to the first EOS. Only eligible Hopper paths, including unquantized single-GPU BF16 execution, enable the optimization; other cases fall back to the original generation path.

The capacity estimate is straightforward: assuming a budget cap of 4096 tokens, 26 layers, 8 KV heads, width 128, K and V, and 2 bytes per element, the top-of-budget static KV payload is 4096×26×8×128×2×2=416 MiB. Actual allocation follows the budget; the contributor's measured peak memory increase of 386 MB is a different statistic from this theoretical cap.

The second experiment used 1024×1024, 50 denoising steps, CFG=5.0 and prompt enhancement on in both arms, four fixed prompts and four separate processes, with 16 timed requests through an offline generator rather than an HTTP service. The full-request mean fell by 5013.8 ms; the enhancer saved about 4990.0 ms, almost the entire reduction. Stochastic text length differed across arms, with substantial variation between baseline processes. A separate fixed-setting greedy enhancer run took 5575.7 ms before and 1082.1 ms after for 351 tokens (5.15×). Greedy outputs eventually differed, despite logit cosine similarity above 0.9995 over 16 steps; image semantic equivalence remains unestablished, and there is no matched comparison against the earlier FLUX result.

## 5. Ascend provides another local-versus-service example

The publicly available [vLLM-Omni #12650](https://github.com/vllm-project/vllm-omni/pull/12650) was still open and disabled by default at lookup time. Its MiniMax-H3-Image proposal uses 2 Ascend 910C 64GB devices to fuse QKV-Norm-RoPE, residual and RMSNorm, and SwiGLU for a 4096×4096 VAE with 441 spatial tiles and a 24-layer 2D-ViT decoder. The contributor reports a per-image microbenchmark of 664.3→411.7 ms; a separate cross-version test at concurrency 5 took 248.337→247.258 s for 15 images, a reduction of just about 0.43%, while peak HBM stayed at 53.0 GiB. The cross-version comparison cannot isolate this patch. Two-image PSNR of 54.07/55.00 dB and SSIM of 0.998903/0.998756 accompany review concerns about access to raw images and actual-device test coverage. This example calls for a same-revision on/off end-to-end test, not a performance ranking between H200 and 910C.

## 6. From a faster operator to qualified images

A service provider should trace prompt enhancement, text encoding, denoising steps, VAE, image encoding, queueing and network time separately under a common end-to-end request identifier. Prioritize the largest controllable share of latency; avoid stacking gains from different models. Hold prompt, seed, expanded text and denoising step count constant, sweep resolution, concurrency, available HBM and prompt enhancement on/off; capture fallback rates, P95/P99, qualified images/s/device, failures and peak HBM. Measure pixel parity, semantics and instruction following separately and retain the original images.

Our Amdahl reconstruction applies only to the contributor's single-device experiments, so cluster SLA and cost still require measurement; establishing which work is memory-bound or compute-bound requires actual compute utilization, HBM traffic and kernel time together. The useful target is the number of images each device actually delivers at the same quality and latency goal, rather than the fastest isolated operator.

Evidence checked through 2026-12-27 05:38 Beijing time.
