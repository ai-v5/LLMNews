---
title: "AI Daily | Ling 3.3 Flash serving data, MiniMax multimodal GRPO on 32 NPUs"
date: 2026-12-26T05:31:00+08:00
summary: "Ling deployment benchmarks, DeepSeek image search, full-parameter MiniMax GRPO, native BF16 rollout, fused delta export and sparse attention/cache fixes."
section: daily
label: "AI updates"
tags: [Models, Reinforcement learning, Ascend, Speculative decoding, Inference]
demo: false
permalink: /en/2026/12/26/ai-daily-ling33-minimax-grpo-bf16/v1/
translated_on: "2026-12-26"
source_sha256: 8a42e44f6b12e39b344d8edbb0b37e28a5fea533c585b48d5cd62648ef94884c
sources:
  - title: "Ling-3.3-flash official weights"
    url: "https://huggingface.co/inclusionAI/Ling-3.3-flash"
  - title: "SGLang #61557: Ling serving recipe and data"
    url: "https://github.com/sgl-project/sglang/pull/61557"
  - title: "Artificial Analysis model leaderboard"
    url: "https://artificialanalysis.ai/leaderboards/models"
  - title: "DeepSeek API changelog (December 25)"
    url: "https://api-docs.deepseek.com/updates/"
  - title: "verl #9324: MiniMax multimodal GRPO"
    url: "https://github.com/verl-project/verl/pull/9324"
  - title: "SGLang #60692: native BF16 rollout"
    url: "https://github.com/sgl-project/sglang/pull/60692"
  - title: "verl #9256: fused weight delta export"
    url: "https://github.com/verl-project/verl/pull/9256"
  - title: "SGLang #58288: BF16 LiteTopK"
    url: "https://github.com/sgl-project/sglang/pull/58288"
  - title: "SGLang #60503: Mistral hybrid cache"
    url: "https://github.com/sgl-project/sglang/pull/60503"
  - title: "SGLang #60502: Mistral text graph execution"
    url: "https://github.com/sgl-project/sglang/pull/60502"
layout: post
lang: en
version_of: /en/2026/12/26/ai-daily-ling33-minimax-grpo-bf16/
alternate: /2026/12/26/ai-daily-ling33-minimax-grpo-bf16/v1/
---

**Information cutoff: December 26, 2026, 05:31 Beijing time.** This edition focuses on public developments over the previous 24 hours. Where official notices list only a date, we do not infer a release time. Hardware results below are reported by the original authors, not reproduced by this site. Merge times use Beijing time.

## 1. Ant Group's Ling-3.3-flash: 564B total, 25B active, with speculative decoding measurements

At 23:26 on December 25, SGLang merged an updated serving recipe. Ling-3.3-flash has about 564B total parameters and 25B active per token, accepts text, images and video, and generates text. The target weights use the MIT license. At the cutoff, the Artificial Analysis leaderboard listed Ling 3.3 Flash at 41, up from Ling 3.2 Flash at 30; DeepSeek V4.1 Flash 1214 Max was at 40 and Kimi K3.1 Pro Max at 43. These are aggregate scores from one leaderboard snapshot, not superiority across every task. Price and speed are still blank for the new Ling model.

The published SGLang runs on four GB300s at TP4 compared standard decoding with DSpark, using uncached inputs, forced generation of 512 tokens and four paired measured rounds after warmup for each shape:

| Input / concurrency | Standard aggregate output tok/s | DSpark aggregate output tok/s | Ratio |
| --- | ---: | ---: | ---: |
| 1K / 1 | 124.9 | 201.7 | 1.61× |
| 1K / 8 | 729.1 | 925.5 | 1.27× |
| 32K / 4 | 236.6 | 279.5 | 1.18× |

The geometric mean across eight workloads was 1.36× (the 32K / 4 row is calculated from the Deployment card's denominator). The Deployment card uses input plus output tokens/s/GPU, not the table's four-GPU aggregate output throughput. With 32K input and 512 output, these denominators differ by (32768+512)/(4×512)=16.25, not a performance anomaly. On GSM8K with thinking disabled and greedy decoding, the two modes scored 96.66% and 96.51% on 1,319 questions; this does not prove full equivalence. Both modes passed uncached exact-value retrieval up to 64K, and the standard mode separately to 128K, not 1M. Only GB300 TP4 is verified in this SGLang recipe; TP8+EP2 is blocked because its expert shard width of 320 is not divisible by the quantization block size of 128.

Sources: [model weights](https://huggingface.co/inclusionAI/Ling-3.3-flash), [SGLang #61557](https://github.com/sgl-project/sglang/pull/61557), [AA leaderboard](https://artificialanalysis.ai/leaderboards/models).

## 2. MiniMax M3.1-Flash: 79 full-parameter GRPO steps on 32 NPUs with 144 GiB each

At 18:16 on December 25, verl merged multimodal GRPO using VeOmni training and vLLM Ascend rollout. The authors reported 79 consecutive steps without errors or OOM on four nodes with eight 950DTs each (specifically the 144 GiB HBM devices in this run), MiniMax M3.1-Flash BF16 with 128 experts and 795.5 GiB weights, and 2,101 Geo3K image-geometry training prompts.

| Item | Author report |
| --- | --- |
| Actor/Ref | FSDP32, EP32, SP1; CPU optimizer-state offload |
| Rollout | One replica, TP8, DP4, EP32; R3 routing replay; 256 responses per step |
| Mean reward | 0.5372 first five steps → 0.7017 last five |
| Mean training/rollout probability difference | 0.00444; correlation 0.99931 |
| Peak device memory | 117.42 GiB allocated / 135.66 GiB reserved (144 GiB) |
| Host memory | About 1.9 TiB / 2.2 TiB per node |
| Steady step time | About 243.8 s; generation 78.1 s, old log probability 53.0 s, Actor update 69.0 s, weight update 43.3 s |
| Steady rollout throughput | 2,564 output tok/s (80.1 tok/s/NPU); 3,828 input plus output tok/s |

The stage timings put generation at about 32%, old log-probability computation at 22%, Actor update at 28% and weight update at 18%. With the other stages unchanged, doubling generation speed would reduce the step from 243.8 s to about 204.8 s, or a 1.19× speedup rather than 2×. The probability discrepancy is **not zero**; the rewards come from one training dataset, not independent generalization results, and Transformers 5.24.1 was outside the declared dependency range. Sync was full-weight rather than delta/sharded export, so the results do not establish feasibility on lower-memory devices, video training or 1M context.

Source: [verl #9324](https://github.com/verl-project/verl/pull/9324).

## 3. DeepSeek Search API adds standalone image-by-text and image-by-image search

DeepSeek's official changelog dated December 25 says its Search API can now find images using text or a query image, optionally combining the latter with a textual description and image region. Results include images and text; image search is billed at the same rate as text search.

This is an independently accessible search tool, not a parameter upgrade or image generation feature. Agents searching for external images, matching text with images or retrieving product documents need to account separately for model inference and search-tool latency, and verify image-source correctness. Retrieval-quality and throughput benchmarks have not been published in this update.

Source: [DeepSeek API changelog](https://api-docs.deepseek.com/updates/).

## 4. DeepSeek V4 Flash rollout on Ascend 950: native BF16 takes more than a command-line flag

At 10:22 on December 25, SGLang added a native BF16 post-training rollout path for the original DeepSeek-V4-Flash, not V4.1/1214. The old path could report a logical BF16 cache dtype while storing physically packed rows. The implementation now inspects actual attention projection and routed expert tensor dtypes in the checkpoint. BF16 is selected for SWA, C4 and C128 cache and C4 index keys, with dtype checks during weight load and refresh. Related router and softmax state remains FP32.

The authors reported eager and graph smoke tests on 950 for an earlier branch; the final implementation requires another hardware run, with complete model accuracy, weight-refresh consistency and performance still pending. In a synthetic C4 test, 24 of the 72 queries with more than 512 visible keys differed by one or two TopK entries from an FP32 scoring reference. Rounding the QK products to BF16 reproduced the reference sets for all 96 queries. Numerical paths must be aligned, not just dtype labels; a smoke test cannot establish full training/rollout probability consistency.

Source: [SGLang #60692](https://github.com/sgl-project/sglang/pull/60692).

## 5. GLM delta weight sync: stale rollout parameters without an exception

At 10:04 on December 25, verl merged a Megatron delta export fix. In GLM, two training tensors for K/V or split-Q up-projections can map to one fused Hugging Face weight. The old implementation probed and filtered individual parameters, potentially losing the first dependency or skipping an unchanged second member when only the first changed. The fused conversion then lacked its necessary input. The original GLM-5.2 reproduction reportedly affected kv_b_proj weights in all 78 layers.

The new approach uses fusion metadata from [MindSpeed-Bridge !327](https://gitcode.com/Ascend/MindSpeed-Bridge/pull/327) to group conversion dependencies. If any member changes, all dependencies enter conversion in order, with NaN placeholders for unchanged coordinates; transmission still sends only changed coordinates and values. Snapshots advance only after successful conversion, so failed attempts do not discard pending deltas. Forty-one CPU tests passed; a separate CPU/Gloo TP2 test of real mappings reconstructed weights bit-for-bit against full conversion over four rounds, but used an older Bridge/Core combination and has not been reproduced on pinned dependencies or NPU hardware. Actual RL still needs multi-round synchronization logit/probability validation and measured transfer volume. This fix is not a throughput benchmark.

Source: [verl #9256](https://github.com/verl-project/verl/pull/9256).

## 6. BF16 sparse selection: candidates beyond entry 256 may have higher scores

At 22:18 on December 25, SGLang fixed the BF16 LiteTopK path. A coarse histogram identifies the bin containing rank k. When that bin exceeded 256 candidates, the old path kept only the first 256 arrivals. It could miss strictly higher-scoring entries that arrived later, not just select different tied entries, and could produce -1 indices. The new overflow path scans the candidate row, finds the actual kth score in two radix passes, emits the indices above the cutoff and fills remaining positions with ties. Exactness is limited to the existing candidate slab with its unchanged 12,288 upstream cap, not an arbitrary global sequence length.

The B300 author tests improved from 9/11 passed to 11/11. Ordinary synthetic workloads changed little, but the all-tied worst case at 4,096 rows and k=2,048 went from 57.9 to 185.4 μs; one wide-tie row in 64 went from 40.8 to 52.6 μs. The old result was incomplete and is not a quality-matched baseline. Production overflow incidence and end-to-end impact remain unknown.

Source: [SGLang #58288](https://github.com/sgl-project/sglang/pull/58288).

## 7. Mistral 5: restore caches in logical order, and graph pure-text execution

At 13:40 on December 25 and 00:12 on December 26, SGLang merged separate Mistral 5 changes for hybrid cache and text Prefill/draft-extend graphs. Hierarchical caches must retain sparse MQA KV as well as index keys, recurrent/convolution state and draft indices/tails. FP8 target and BF16 draft buffers have different physical layouts. Logical-position ordering after restoration to different physical slots avoids changes to floating-point reduction order. On a B300 with Nano TP1, a 4,096-token prefix, 16-token suffix and temperature 0, cold, L1-hit and forced L2 host-restore runs produced eight identical output token arrays. This does not establish measured remote L3, P/D or Flash results.

The other PR enables breakable Prefill graphs for text-only batches, returning to eager execution for mixed batches containing images, audio or video. The authors reported B300 Nano TP1 with FP8 KV, B1 TTFT from 132.1 to 44.6 ms and B16 throughput from 793 to 3,182 tok/s; another MTP3 draft test improved graph replay from 10/15 to 15/15. The two PRs' gains cannot be multiplied, and these text-only numbers do not establish vision or Flash performance.

Sources: [SGLang #60503](https://github.com/sgl-project/sglang/pull/60503), [SGLang #60502](https://github.com/sgl-project/sglang/pull/60502).

## One takeaway

A model running without errors does not mean its numerical semantics are aligned. Actual training and rollout weight versions, sparse candidate sets, probability normalization and cache logical order require separate verification. Throughput also requires matching concurrency, cache conditions, denominator and quality. Stage-level timing is the starting point for optimizing end-to-end RL.
