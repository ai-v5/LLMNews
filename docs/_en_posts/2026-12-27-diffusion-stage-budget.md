---
title: "VAE latency fell 44%. Why did image requests shrink only 5%?"
date: "2026-12-27T05:30:00+08:00"
summary: "Two H200 diffusion inference patches accelerate the VAE and prompt enhancement. Code, tiled workspace and stage budgets explain the end-to-end gains."
section: "explainer"
label: "Diffusion inference"
tags: ["SGLang","H200","Diffusion inference","VAE","CUDA Graph"]
demo: false
sources: [{"title":"Hopper VAE fast paths #61591","url":"https://github.com/sgl-project/sglang/pull/61591"},{"title":"Hopper VAE merged code","url":"https://github.com/sgl-project/sglang/commit/e24bf01898913ff98c18e0944c163546d7d260ff"},{"title":"ERNIE-Image prompt enhancement #61628","url":"https://github.com/sgl-project/sglang/pull/61628"},{"title":"Prompt enhancement merged code","url":"https://github.com/sgl-project/sglang/commit/0e2c1d078baa06188c7609ffd5347d61cd7d6eb7"},{"title":"MiniMax-H3-Image Ascend proposal #12650","url":"https://github.com/vllm-project/vllm-omni/pull/12650"}]
permalink: "/en/2026/12/27/diffusion-stage-budget/"
translated_on: "2026-12-27"
source_sha256: "85ae3ebf7c13155f64df7dbc504a06bc50c903269b1ad4c09a5076bf09501057"
editorial_version: "v2"
---

The fastest kernel can sit in a minor stage of the image pipeline. Two recent SGLang merges make the point: on a single H200, the FLUX.2-klein-4B VAE took 44.10% less time while HTTP end-to-end latency fell just 5.329%; ERNIE-Image, by contrast, shaved about 5 seconds from prompt enhancement and nearly the same amount from the full offline request. The contributor supplied the public timings; we checked the code and arithmetic without launching GPU reruns.

## 1. Denoising has work on both sides

An autoregressive model may expand the input prompt before the text encoder, after which the diffusion backbone repeatedly denoises latents and the VAE restores pixels. VAE decoding works on high-spatial-resolution convolutions, attention and upsampling; language-model Decode generates a token at a time and repeatedly accesses KV state. The two merges attack opposite ends of denoising, on different models, so adding their gains would be meaningless.

![Computation and timing boundaries from prompt enhancement to pixels]({{ '/assets/en/diffusion-stage-budget.svg' | relative_url }})

[SGLang #61591](https://github.com/sgl-project/sglang/pull/61591) merged on December 26 at 05:40 Beijing time and [SGLang #61628](https://github.com/sgl-project/sglang/pull/61628) that day at 11:43; both are on main, and the public revisions and contributor logs establish the scope rather than availability in any specific released package.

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

## 2. Bigger attention tiles, fewer dispatches

At its mid-block, the FLUX.2 VAE uses width 512 single-head attention. SM100+ gates had excluded SM90 Hopper from both wide attention and vectorized convolution bias, leaving it on another PyTorch SDPA path; the [merged code](https://github.com/sgl-project/sglang/commit/e24bf01898913ff98c18e0944c163546d7d260ff) extends both gates to SM90+. With eligible contiguous BF16 Q, K and V, the path tiles along Q and K, using matrix multiplication with FP32 logits, BF16 unnormalized probabilities and FP32 P×V accumulation; vectorized bias or fusion into subsequent normalization and activation trims tensor writeback and small kernels.

![Updating per-row accumulators across wide-attention tiles]({{ '/assets/en/diffusion-tiled-attention.svg' | relative_url }})

Attention of length S still visits every Q/K pair: for each Q tile it scans K tiles, tracking row maximum m, exponential sum l and output numerator o. Rescale the previous l and o by exp(m_old−m_new), add the current contribution and return o/l at the end. Online softmax dispenses with the full S×S matrix; probabilities cast to BF16 before P×V still leave room for floating-point differences despite the same mathematical softmax formula.

For S≥16384 on Hopper SM90, the new Q/K tile goes from 4096×4096 to 8192×8192, otherwise retaining the smaller tile. A failed workspace allocation retries with the smaller one before giving way to the regular path. At S=65536 the logical tile pairs drop from 16×16=256 to 8×8=64: larger GEMMs entail fewer softmax updates and dispatches while principal arithmetic and pair count stay fixed. The contributor timed wide attention at S=65536 in isolation, 70.78 ms before and 22.33 ms after (3.17× speedup), a kernel result.

Workspace is the price: FP32 logits plus BF16 probabilities consume 6 bytes per element, making 4096²×6=96 MiB and 8192²×6=384 MiB before outputs, FP32 accumulation and other buffers. Whole-tile L2 residency is no given; these matrices alone also cannot account for the entire service memory increase.

## 3. Denoising still owns the time budget

The FLUX setup used one H200, 4 denoising steps, CFG=1.0, breakable CUDA Graph enabled and the profiler off for HTTP timing. After an A/A noise check, fresh-process ABBA across two prompts produced 12 paired records. At 2048×2048, separate synchronized VAE timing takes approximately 166.55/1393.82=11.95% of median baseline HTTP latency. Leave everything else unchanged and Amdahl predicts a reduction of 11.95%×44.10%=5.27%, or 1320.37 ms, close to the measured 1319.54 ms; separate stage profiling and HTTP timings make this an approximation, not exact per-request accounting.

Even erasing the entire VAE with the rest fixed would cut only about 11.95% of request time. Text encoding went 8.60→8.80 ms, denoising 1195.65→1195.75 ms, so the denoiser still dominates. A/A noise was 0.153% and 0.368% across the two resolutions with 12/12 paired wins each; high-concurrency queueing, P95/P99 and production throughput have yet to be measured. Repeated PNGs within an arm matched byte-for-byte; across arms, PSNR was 44.91–49.51 dB and SSIM 0.999802–0.999930, limited to two prompts rather than broad quality coverage. Exact mode still bypasses fast paths and the author reports 47 passing H200 unit tests.

## 4. Prompt enhancement consumes real seconds

ERNIE-Image defaults to a BF16 3.4B Ministral3 that autoregressively enriches text for the denoiser. Eager execution and dynamic KV once ran every token; the [second patch](https://github.com/sgl-project/sglang/commit/0e2c1d078baa06188c7609ffd5347d61cd7d6eb7) assembles shared-slice QKV and gate/up weights, equips a single-token CUDA Graph with static KV buffers and FA3, and checks EOS on CPU every 8 tokens while truncating at the first EOS. Only eligible Hopper setups, including unquantized single-GPU BF16, take this route, with other cases falling back to original generation.

The theoretical static KV cap uses 4096 tokens, 26 layers, 8 KV heads, width 128, both K and V and 2 bytes per element: 4096×26×8×128×2×2=416 MiB. Allocation follows the actual budget, and the contributor's measured peak increase of 386 MB covers a different statistic.

Both arms ran prompt enhancement on at 1024×1024, 50 denoising steps and CFG=5.0; four fixed prompts across four separate processes yielded 16 timed offline generator requests, without HTTP. Mean request time fell 5013.8 ms, of which the enhancer accounts for about 4990.0 ms. Stochastic sampling varied text length across arms and the baseline processes varied substantially; a separate fixed-setting greedy run for 351 tokens went 5575.7 ms to 1082.1 ms (5.15×). Cosine similarity of logits exceeded 0.9995 over 16 steps yet greedy outputs eventually diverged; neither image semantic equivalence nor a matched comparison to FLUX has been established.

## 5. Ascend needs a same-version toggle test

Still open and disabled by default at lookup, [vLLM-Omni #12650](https://github.com/vllm-project/vllm-omni/pull/12650) proposes fused QKV-Norm-RoPE, residual and RMSNorm, and SwiGLU for MiniMax-H3-Image: 2 Ascend 910C 64GB devices, 4096×4096 output, 441 spatial tiles, 24-layer 2D-ViT VAE decoder. The contributor's per-image microbenchmark runs 664.3→411.7 ms, but a separate cross-version run at concurrency 5 for 15 images takes 248.337→247.258 s, just about 0.43% less time, with 53.0 GiB peak HBM unchanged. A cross-version test cannot isolate the patch, and the two-image PSNR of 54.07/55.00 dB and SSIM of 0.998903/0.998756 still come with review concerns about raw-image access and actual-device test coverage. Retest by toggling the patch within one revision; the evidence offers no H200 versus 910C ranking.

## 6. Measure qualified images delivered per device

Trace prompt enhancement, text encoding, all denoising steps, VAE, image encoding, queueing and network under one request identifier. Tackle the largest controllable time share without stacking gains from dissimilar models. Fix prompt, seed, expanded text and denoising step count; sweep resolution, concurrency, available HBM and prompt enhancement on/off, logging fallback rates, P95/P99, qualified images/s/device, failures and peak HBM. Keep original images and report pixel parity, semantics and instruction following separately.

Amdahl's estimate here covers only the contributor's single-device experiments, leaving cluster SLA and cost to be measured. Compute utilization, HBM traffic and kernel time together establish whether work is memory-bound or compute-bound; an operator's peak speed matters only insofar as the device delivers more images under the same quality and latency target.

Evidence checked through 2026-12-27 05:38 Beijing time.
