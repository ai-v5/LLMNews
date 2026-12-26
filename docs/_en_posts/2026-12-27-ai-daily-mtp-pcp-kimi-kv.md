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
editorial_version: v2
permalink: /en/2026/12/27/ai-daily-mtp-pcp-kimi-kv/
translated_on: "2026-12-27"
source_sha256: "f8a26b776a41d0a413e06ba3d19d40496b3c9f255da21d6c39d8ac6f93aa679b"
---

Today's system changes expose gaps between correctness checks, resource accounting and actual performance. The information cutoff is December 27 at 05:35 Beijing time; merge times below use Beijing time, and hardware performance and functional figures come from contributors' public records rather than our own hardware reruns.

## 1. DeepSeek V4 Flash drafts briefly all rejected

Passing output prefix checks can hide a speculative decoding stall: on 4 A3 devices running DeepSeek V4 Flash W4A8, TP2×PCP2, EP and 3 MTP drafts, the author logged three consecutive reporting intervals with all 3,033 verified tokens rejected. vLLM-Ascend's fix, merged December 26 at 15:16, restores separate residual snapshots before attention and FFN hc_pre calls for hc_post to read.

With pooling off in both arms, acceptance by draft position recovered from 25.76% / 16.89% / 8.45% to 71.43% / 45.07% / 20.77%; all four prompts finished, but the container stopped during teardown before the final pytest exit could be verified. The mechanism is still under investigation and copying may increase peak activation memory. Existing absolute acceptance floors rise from 52% / 26% / 12% to 62% / 35% / 16%, with the relative ratio holding at 0.65; the fix addresses an unreleased main regression, without new TPOT data to establish speedup.

Source: [DeepSeek V4 MTP](https://github.com/vllm-project/vllm-ascend/pull/28572).

## 2. A5 keeps PCP and MXFP8 KV slots aligned

Gather K/V across PCP ranks before quantizing and scattering: dynamic K scales then follow the same slot mapping as K/V, static V scales stay unchanged and Q remains rank-local. On December 26 at 19:46, vLLM-Ascend merged this Prefill Context Parallel path for A5 GQA QuantFlashAttn (DCP remains unsupported); the author reports 33 unit tests and 87/87 real NPU KV/cache scale checks passed.

A separate four-device P/D test used Qwen3-32B-W8A8-MXFP8 with MooncakeConnectorV2, MXFP8 KV, 16K input / 1K output, concurrency 16 and 100 requests, switching Prefill from TP2+PCP1 to TP1+PCP2 while keeping both Decode instances at TP1.

| Metric | TP2+PCP1 | TP1+PCP2 |
| --- | ---: | ---: |
| Successful requests | 100/100 | 100/100 |
| Mean TTFT (ms) | 3460.81 | 2655.39 |
| Mean TPOT (ms) | 21.53 | 21.66 |
| Output throughput (tok/s) | 607.18 | 621.29 |

Mean TTFT dropped 23.27%, output throughput climbed 2.32%; device counts match but topology differs, with tails, accuracy and the precise A5 SKU unspecified. Test longer inputs and cache pressure before extending this result to other workloads.

Source: [A5 MXFP8 PCP](https://github.com/vllm-project/vllm-ascend/pull/26251).

## 3. Kimi-K3 Prefill frees HBM by sharding weights

Spread selected attention projection weights across attention-DP replicas, map rank allocations ahead of time via CANN VMM and reconstruct each layer through double-buffered prefetch before use. SGLang merged this Ascend KDA DWDP path on December 26 at 11:51; cross-host transfers remain, and the author observed slower compute during transfer overlap.

For the full model on two 16-device hosts at TP32/EP32, ADP2 versus ADP2+DWDP2 changed per-rank HBM after weight loading from 53.03 GiB to 51.39 GiB and automatic KV slots from 65,536 to 129,536 (+97.7%). At 32K with one generated token, single-request TTFT rose from 15.055 to 15.822 s, concurrency 8 input throughput moved from 3,450 to 3,467 tok/s; a separate 40-layer ADP4/DWDP4 recipe freed 4.20 GiB per rank but lost 7.1% input throughput at 32K concurrency 4. Exact SKUs and Decode performance are unspecified. The gain comes from reducing resident weights while KV bytes per token stay unchanged; test fixed-pool cost and effective concurrency after auto-sizing separately.

Source: [Kimi DWDP](https://github.com/sgl-project/sglang/pull/55067).

## 4. Intel XPU skips repeat KV transfers

Only uncached pages need to travel to Decode, and SGLang merged the XPU P/D incremental path on December 26 at 12:16 by making NIXL use current-device pointers, streams and events instead of CUDA-specific ones. Transfer timing for NIXL now stops at worker success (or remaining staging drain), stripping out Prefill poll delay; Mooncake retains queue-inclusive timing, preventing a direct comparison.

Toggling Decode radix cache on two Arc Pro B60 devices with Qwen3-4B BF16, P/D TP1 each, the author measured NIXL multi-turn KV per request dropping from 936 to 288 MB and transfer latency from 321 to 18 ms, with mean TTFT nearly flat at 481 to 478 ms; shared-prefix KV shrank from 630 to 103 MB and P99 TTFT from 4,741 to 1,614 ms. Output throughput at low arrival rates stayed flat, the no-reuse control moved little and critical-path communication determines service gains. The author reports 23/23 device functional tests passed; limited GSM8K results leave general equivalence unestablished.

Source: [XPU KV transfer](https://github.com/sgl-project/sglang/pull/50829).

## 5. Qwen3-Omni budgets history tokens

Two 8K-token exchanges could fit in the former 8-message window without tripping compression. vLLM-Omni's new defaults, merged December 26 at 20:24 for experimental incremental history, trigger at 15,360 tokens, target retention of 8,192 dialogue tokens and 2,048 visual tokens, set dialogue summary target to 768 tokens and separate dialogue/visual caps to 4,096 tokens each, and merge every 3 visual summaries. Users must opt into incremental since full_history remains the global default.

The author reports 552 CPU tests passed without a new GPU latency or long-session speech-quality experiment; for continuous video, count tokens rather than just messages, and account for the cost of background summaries, historical-question accuracy and retained original media.

Source: [Qwen3-Omni incremental history](https://github.com/vllm-project/vllm-omni/pull/12892).

## 6. 950DT serves Qwen3-Omni speech with separate placement

Thinker occupies two devices at TP2, Talker and Code2Wav share the third, with configured fractions of 0.60 / 0.30 distinct from measured allocation. This is vLLM-Omni's December 26 at 11:40 documentation merge for Qwen3-Omni-30B-A3B-Instruct BF16 using 3 Ascend 950DT devices, each 96 GiB.

The author generated non-silent 24 kHz mono PCM16 WAV with 28,245 frames in a development container, one non-streaming request at a time, and sent it back to recover matching text. The documentation-only change leaves deployment YAML untouched and covers neither a published image, streaming, concurrency, vision, throughput nor speech quality; resource sizing for understanding and speech synthesis needs inter-stage queueing and real-time tests.

Source: [Qwen3-Omni A5 recipe](https://github.com/vllm-project/vllm-omni/pull/13018).

## 7. Image-cache eviction frees the real storage

A batch embedding tensor may still occupy its entire allocation when individual image slices are evicted, despite the scheduler marking their slots free. vLLM merged an encoder-cache fix on December 26 at 16:32 which copies only encoder outputs with backing storage larger than their data, leaving independently owned storage untouched.

The author's DGX Spark (GB10) test uses Gemma-4-31B dimensions: 8 images, 280 visual tokens/image, hidden 5376 and BF16. After evicting 7/8 images, old storage still held 24,084,480 bytes against 3,010,560 bytes on the new path; the old path also frees when the last item leaves, so the retention was temporary. This real encoder-cache size test has no service admission, throughput or copy overhead measurements, making physical retained storage an essential companion to logical slot counts.

Source: [vLLM encoder cache](https://github.com/vllm-project/vllm/pull/77549).
