---
title: "AI Daily | MTP acceptance regression, A5 MXFP8 PCP and Kimi Prefill cache expansion"
date: 2026-12-27T05:35:00+08:00
summary: "Speculative decoding correctness and speed, A5 PCP, Kimi weight sharding, Intel XPU incremental KV transfer, Qwen3-Omni video and speech, and multimodal cache memory."
section: daily
label: "AI News"
tags: [Inference, Ascend, KV cache, MTP, Multimodal]
demo: false
sources:
  - title: "DeepSeek V4 MTP"
    url: "https://github.com/vllm-project/vllm-ascend/pull/28572"
  - title: "A5 MXFP8 PCP"
    url: "https://github.com/vllm-project/vllm-ascend/pull/26251"
  - title: "Kimi DWDP"
    url: "https://github.com/sgl-project/sglang/pull/55067"
  - title: "XPU KV transfer"
    url: "https://github.com/sgl-project/sglang/pull/50829"
  - title: "Qwen3-Omni incremental history"
    url: "https://github.com/vllm-project/vllm-omni/pull/12892"
  - title: "Qwen3-Omni A5 recipe"
    url: "https://github.com/vllm-project/vllm-omni/pull/13018"
  - title: "vLLM encoder cache"
    url: "https://github.com/vllm-project/vllm/pull/77549"
layout: post
lang: en
version_of: /en/2026/12/27/ai-daily-mtp-pcp-kimi-kv/
permalink: /en/2026/12/27/ai-daily-mtp-pcp-kimi-kv/v1/
alternate: /2026/12/27/ai-daily-mtp-pcp-kimi-kv/v1/
translated_on: "2026-12-27"
source_sha256: "04ff89f465240785cab7851e9205bfff5fb94247f77bb2d5ded4a1acfb69ddb7"
---

The information cutoff is December 27 at 05:35 Beijing time. All merge times below use Beijing time. Hardware performance and functional results are from contributors' public records; we did not repeat the hardware tests.

## 1. DeepSeek V4 Flash speculative decoding acceptance regression

vLLM-Ascend merged a fix on December 26 at 15:16. On 4 A3 devices with DeepSeek V4 Flash W4A8, TP2×PCP2, EP and 3 MTP drafts, the author observed normal output prefix checks but three consecutive reporting intervals rejected all 3,033 verified tokens. The fix restores a residual copy before each attention and FFN hc_pre call, so hc_post reads independent snapshots.

In the matched no-pool test, draft-position acceptance rose from 25.76% / 16.89% / 8.45% to 71.43% / 45.07% / 20.77%. The author completed four prompts, but the container stopped at teardown and the final pytest exit was unverified; the exact mechanism is still being investigated, and copies may raise peak activation memory. Existing absolute acceptance floors rise from 52% / 26% / 12% to 62% / 35% / 16%; the relative ratio stays at 0.65. No new TPOT data are supplied. This was an unreleased main-branch regression, showing that correct output checks alone are insufficient to establish speculative speedup.

Source: [DeepSeek V4 MTP](https://github.com/vllm-project/vllm-ascend/pull/28572).

## 2. A5 MXFP8 KV cache adds PCP support

On December 26 at 19:46, vLLM-Ascend merged Prefill Context Parallel support for A5 GQA QuantFlashAttn; DCP remains unsupported. K/V are gathered across PCP ranks before quantization and scattering into aligned slots, so dynamic K scales share K/V slot mapping; V keeps static scales and Q stays local. The author reports 33 unit tests and 87/87 real NPU KV/cache scale checks passed.

A separate four-device P/D-disaggregated experiment used Qwen3-32B-W8A8-MXFP8, MooncakeConnectorV2, MXFP8 KV, 16K input / 1K output, concurrency 16 and 100 requests. Prefill changed from TP2+PCP1 to TP1+PCP2; both Decode instances remained TP1.

| Metric | TP2+PCP1 | TP1+PCP2 |
| --- | ---: | ---: |
| Successful requests | 100/100 | 100/100 |
| Mean TTFT (ms) | 3460.81 | 2655.39 |
| Mean TPOT (ms) | 21.53 | 21.66 |
| Output throughput (tok/s) | 607.18 | 621.29 |

Mean TTFT fell 23.27% and output throughput rose 2.32%. Device count was matched, but topology differed. Tails, accuracy and the exact A5 SKU were not reported, so longer input and cache-pressure testing should precede broader deployment.

Source: [A5 MXFP8 PCP](https://github.com/vllm-project/vllm-ascend/pull/26251).

## 3. Kimi-K3 Prefill weight sharding trades residency for KV capacity

SGLang merged Ascend KDA DWDP on December 26 at 11:51. It shards selected attention projection weights across attention-DP replicas, maps peer allocations ahead of time through CANN VMM, and reconstructs each layer before use through double-buffered prefetch. Cross-host traffic remains necessary. The author reports that compute itself slows when overlapped with transfers.

On the full model, two 16-device hosts ran TP32/EP32: ADP2 versus ADP2+DWDP2 reduced per-rank HBM after loading weights from 53.03 GiB to 51.39 GiB and increased automatically sized KV slots from 65,536 to 129,536 (+97.7%). At 32K with one output token, single-request TTFT went from 15.055 to 15.822 s, while concurrency 8 input throughput changed from 3,450 to 3,467 tok/s. A separate 40-layer ADP4/DWDP4 experiment freed 4.20 GiB per rank but cut 32K concurrency 4 input throughput by 7.1%. These are distinct recipes; increased KV capacity comes from lower resident weight memory, without changing KV bytes per token. Exact SKUs and Decode performance are unspecified. Measure fixed-pool cost and the effective concurrency gain from automatic enlargement separately.

Source: [Kimi DWDP](https://github.com/sgl-project/sglang/pull/55067).

## 4. Intel XPU sends only uncached Decode KV pages

On December 26 at 12:16, SGLang merged incremental KV transfer for XPU P/D. NIXL had used CUDA pointers and streams; the new path uses pointers, streams and events for the current device. A second change ends NIXL transfer timing at worker success (or when remaining staging drains), excluding the next Prefill polling delay. Mooncake still includes queueing in its timer, so the timings are not directly comparable.

The author used two Arc Pro B60 devices, Qwen3-4B BF16, P/D TP1 each, and toggled the Decode radix cache. NIXL multi-turn KV per request fell from 936 to 288 MB and transfer latency from 321 to 18 ms, but mean TTFT barely changed from 481 to 478 ms. Shared-prefix KV fell from 630 to 103 MB, with P99 TTFT falling from 4,741 to 1,614 ms. Low-arrival-rate output throughput was flat and the no-reuse control changed little. Redundant transfers are removed, but critical-path communication determines end-to-end gains. The author reports 23/23 device functional tests passed; the limited GSM8K results do not establish general equivalence.

Source: [XPU KV transfer](https://github.com/sgl-project/sglang/pull/50829).

## 5. Qwen3-Omni switches long-video history compression to token budgets

vLLM-Omni merged new defaults for experimental incremental history on December 26 at 20:24: compression trigger 15,360 tokens; recent dialogue target 8,192 tokens and visual target 2,048 tokens; dialogue summary target 768 tokens; separate dialogue and visual caps of 4,096 tokens each; merge every 3 visual summaries. The old 8-message window could hold two 8K-token exchanges without triggering compression. The global default remains full_history, so the new recipe requires opting into incremental.

The author reports 552 CPU tests passed; there is no new GPU latency or long-session speech-quality experiment. Continuous video needs token budgets for history, instead of counting messages alone. A deployment should also account for background summaries, historical-question accuracy and retained original media.

Source: [Qwen3-Omni incremental history](https://github.com/vllm-project/vllm-omni/pull/12892).

## 6. Qwen3-Omni speech-serving recipe for three 950DT devices

On December 26 at 11:40, vLLM-Omni merged deployment documentation for Qwen3-Omni-30B-A3B-Instruct BF16 with 3 Ascend 950DT devices, each 96 GiB. The Thinker occupies two devices at TP2, while Talker and Code2Wav share the third; configured memory fractions of 0.60 / 0.30 are not measured allocations.

In a development container, the author tested one non-streaming request at a time, generated non-silent 24 kHz mono PCM16 WAV with 28,245 frames, and sent the speech back to obtain the matching text. This is a documentation-only change with unchanged deployment YAML. It covers neither the published image, streaming, concurrency, vision, throughput nor speech quality. Separate understanding and speech synthesis resource sizing still needs tests of inter-stage queueing and real-time behavior.

Source: [Qwen3-Omni A5 recipe](https://github.com/vllm-project/vllm-omni/pull/13018).

## 7. Encoder cache eviction may retain the underlying allocation

vLLM merged an encoder-cache fix on December 26 at 16:32. Batched image embeddings may be per-item slices of one underlying tensor. Evicting an item may leave the original allocation resident even though the scheduler counts that item's slots as free. The new path copies only encoder outputs whose underlying storage exceeds the tensor's own data and leaves independently owned storage alone.

The author reproduced the behavior on DGX Spark (GB10) using Gemma-4-31B dimensions, 8 images, 280 visual tokens/image, hidden 5376 and BF16. After evicting 7/8 images, the old path retained 24,084,480 bytes, while the new path retained only 3,010,560 bytes. The old allocation also frees when the last item leaves, so this was not a permanent leak. This is a real encoder-cache path size test, without service admission capacity, throughput or copy overhead measurements. Cache budgeting must check physical retained storage alongside logical slots.

Source: [vLLM encoder cache](https://github.com/vllm-project/vllm/pull/77549).
