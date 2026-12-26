---
title: "AI Daily | Ling 3.3 Flash serving data, MiniMax multimodal GRPO on 32 NPUs"
date: 2026-12-26T05:31:00+08:00
summary: "Ling deployment benchmarks, DeepSeek image search, full-parameter MiniMax GRPO, native BF16 rollout, fused delta export and sparse attention/cache fixes."
section: daily
label: "AI updates"
tags: [Models, Reinforcement learning, Ascend, Speculative decoding, Inference]
demo: false
permalink: /en/2026/12/26/ai-daily-ling33-minimax-grpo-bf16/
translated_on: '2026-12-26'
source_sha256: ce8812ee24c9d35673cc7bb7f6c409249edaaeb516a229dc9b275724afba59c0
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
editorial_version: v2
last_modified_at: '2026-12-26'
---

Ling's speculative-decoding gains and MiniMax's stage-by-stage GRPO timings give us two useful measures of where workloads speed up. Today's coverage spans the previous 24 hours through December 26, 2026, 05:31 Beijing time. Hardware measurements come from the original authors and were not reproduced here. Merge times use Beijing time, and official announcements dated without times retain that precision.

## 1. Ant Group's Ling-3.3-flash puts speculative decoding to work with 564B total and 25B active

Ling-3.3-flash takes text, images and video and generates text with about 564B parameters and 25B active per token; its target weights carry an MIT license, and SGLang merged the serving recipe at 23:26 on December 25. In the cutoff snapshot of Artificial Analysis, Ling 3.3 Flash scored 41 against the older Ling 3.2 Flash at 30, DeepSeek V4.1 Flash 1214 Max at 40 and Kimi K3.1 Pro Max at 43. The aggregates establish the standings on that snapshot without settling individual tasks. Price and speed remain blank for the new Ling model.

For the SGLang comparison, four GB300s at TP4 ran standard decoding and DSpark with uncached inputs, forced generation of 512 tokens, and four paired measurements per shape after warmup:

| Input / concurrency | Standard aggregate output tok/s | DSpark aggregate output tok/s | Ratio |
| --- | ---: | ---: | ---: |
| 1K / 1 | 124.9 | 201.7 | 1.61× |
| 1K / 8 | 729.1 | 925.5 | 1.27× |
| 32K / 4 | 236.6 | 279.5 | 1.18× |

Across eight workloads, the geometric mean speedup was 1.36× (the 32K / 4 row uses the Deployment card's denominator for conversion). That card counts input plus output tokens/s/GPU, while the table counts aggregate output across four GPUs. For 32K input with 512 output, the ratio comes to (32768+512)/(4×512)=16.25 by definition, which accounts for the apparent discrepancy. The two modes scored 96.66% and 96.51% on GSM8K's 1,319 questions with thinking off and greedy decoding. Full equivalence remains unestablished; uncached exact-value retrieval is verified for both modes to 64K and separately for standard decoding to 128K, short of a 1M test. GB300 TP4 alone has verification in this recipe: TP8+EP2 is disabled because expert shard width 320 fails divisibility by quantization block size 128.

Sources: [model weights](https://huggingface.co/inclusionAI/Ling-3.3-flash), [SGLang #61557](https://github.com/sgl-project/sglang/pull/61557), [AA leaderboard](https://artificialanalysis.ai/leaderboards/models).

## 2. MiniMax M3.1-Flash completes 79 full-parameter GRPO steps on 32 144 GiB NPUs

The authors ran 79 consecutive steps free of errors or OOM using four nodes of eight 950DTs apiece, specifically devices with 144 GiB HBM; their BF16 MiniMax M3.1-Flash model has 128 experts, 795.5 GiB of weights, and trained on 2,101 Geo3K image-geometry prompts. verl merged the multimodal GRPO support at 18:16 on December 25, with VeOmni training and vLLM Ascend rollout.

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

Break down the timings: generation takes about 32%, old log-probability computation 22%, Actor update 28%, weight update 18%; speed up generation 2× with the other stages fixed, and 243.8 s falls to about 204.8 s, just 1.19× faster. The reported training/rollout probabilities differ by a nonzero amount, the rewards cover one training set without independent generalization results, and the run used Transformers 5.24.1 outside its declared dependency range. It also synced full weights without delta/sharded export; feasibility on lower-memory devices, with video training or at 1M context remains to be established.

Source: [verl #9324](https://github.com/verl-project/verl/pull/9324).

## 3. Standalone DeepSeek Search API accepts images and text to find pictures

Image search can now stand on its own in DeepSeek's Search API. The official changelog dated December 25 says either text or an image can act as the query, optionally combining the image with a textual description and region; images and text come back at the same search rate charged for text.

The change opens access to a search tool and leaves model parameters and image generation outside its scope. Agents seeking external images, matching text and images or looking up product documents should track the tool's latency separately from inference and check the correctness of image sources; the update gives no retrieval-quality or throughput measurements.

Source: [DeepSeek API changelog](https://api-docs.deepseek.com/updates/).

## 4. Ascend 950 rollout for DeepSeek V4 Flash needs BF16 storage as well as labels

The old path could advertise a logical BF16 cache dtype while physically storing packed rows. SGLang merged native BF16 post-training rollout for the original DeepSeek-V4-Flash (V4.1/1214 is outside this change's scope) at 10:22 on December 25: actual tensor dtypes of checkpoint attention projections and routed experts now choose the implementation. SWA, C4 and C128 caches plus C4 index keys use BF16, with checks at weight loading and refresh; router and softmax-related state stays FP32.

The authors' earlier branch passed eager and graph smoke tests on 950, leaving the final implementation's hardware rerun, complete model accuracy, weight-refresh consistency and performance outstanding. Synthetic C4 testing gives a sharper example: of 72 queries with more than 512 visible keys, 24 differed by one or two TopK entries from the FP32 scoring reference, while rounding QK products to BF16 recovered reference sets for all 96 queries. Full training/rollout probability consistency still needs numerical path verification beyond dtype labels and smoke tests.

Source: [SGLang #60692](https://github.com/sgl-project/sglang/pull/60692).

## 5. GLM delta sync needs complete dependency groups to keep rollout weights current

GLM's K/V or split-Q up-projections can use two training tensors for one fused Hugging Face weight. verl merged a Megatron delta export fix at 10:04 on December 25 because individual-parameter probing and filtering could omit the first dependency, or leave out an unchanged second member when the first changed, starving fusion of necessary input without an exception. The authors traced the original GLM-5.2 reproduction to kv_b_proj weights across all 78 layers.

The fix groups dependencies using fusion metadata in [MindSpeed-Bridge !327](https://gitcode.com/Ascend/MindSpeed-Bridge/pull/327); any change in a group triggers conversion of all members in order with NaN placeholders at unchanged coordinates, and transmission carries changed coordinates and values alone. Committing snapshots only after conversion succeeds preserves pending deltas through failed attempts and retries. Forty-one CPU tests passed, and real CPU/Gloo TP2 mappings reconstructed weights bit-for-bit against full conversion over four rounds, albeit with an older Bridge/Core combination and without reproduction on pinned dependencies or NPUs. The correctness results leave multi-round RL logit/probability tests and measured transmission volume, including throughput, for further validation.

Source: [verl #9256](https://github.com/verl-project/verl/pull/9256).

## 6. BF16 sparse selection must look past candidate 256 for high scores

The coarse histogram bin containing rank k was a trap: with more than 256 candidates, LiteTopK retained the first 256 arrivals and could omit later, strictly higher scores in addition to changing tied selections or producing -1 indices. SGLang's BF16 fix, merged at 22:18 on December 25, handles overflow by scanning the row, finding the kth score in two radix passes, emitting indices with higher scores and filling from ties; exactness covers the existing candidate slab with its unchanged 12,288 upstream cap, rather than arbitrary global sequence lengths.

On B300, author tests advanced from 9/11 passed to 11/11; ordinary synthetic workloads barely changed, though the all-tied worst case at 4,096 rows and k=2,048 rose from 57.9 to 185.4 μs, and one wide-tie row in 64 from 40.8 to 52.6 μs. Treat the old result as incomplete, rather than a quality-matched baseline; real production overflow frequency and end-to-end cost still need measurement.

Source: [SGLang #58288](https://github.com/sgl-project/sglang/pull/58288).

## 7. Mistral 5 cache restores need logical positions; pure-text graphs run faster

A Mistral 5 hierarchy stores sparse MQA KV, index keys, recurrent/convolution state and draft indices/tails; SGLang merged changes to hybrid cache and text Prefill/draft-extend graphs separately at 13:40 on December 25 and 00:12 on December 26. Physical layouts differ for the FP8 target and BF16 draft buffers, so sorting by logical position when restoring into other physical slots preserves floating-point reduction order. Author tests with B300 Nano TP1, a 4,096-token prefix, 16-token suffix and temperature 0 produced eight identical token arrays on cold, L1-hit and forced L2 host-restore runs; remote L3, P/D and Flash measurements remain unestablished.

The other PR runs breakable Prefill graphs for text-only batches, falling back to eager for mixtures with images, audio or video. Authors report B300 Nano TP1 with FP8 KV, B1 TTFT dropping from 132.1 to 44.6 ms, B16 throughput rising from 793 to 3,182 tok/s and a separate MTP3 draft replay test moving from 10/15 to 15/15. The two independent PR gains have no demonstrated multiplicative effect, and vision or Flash performance needs its own measurement.

Sources: [SGLang #60503](https://github.com/sgl-project/sglang/pull/60503), [SGLang #60502](https://github.com/sgl-project/sglang/pull/60502).

## Verify each stage before claiming RL gains

Error-free execution is a starting point: independently check training and rollout weight versions, sparse candidates, probability normalization and logical cache order. Compare matched concurrency, cache conditions, throughput denominators and quality, then use stage timings to guide end-to-end RL optimization.
