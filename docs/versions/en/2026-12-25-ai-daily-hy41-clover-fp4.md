---
title: "AI Daily | Hy4.1 Flash opens its weights; Clover drafts and verifies with one model"
date: 2026-12-25T05:36:00+08:00
summary: "Tencent updates its 220B-A12B model; Trump signals intent to sign an export bill; native Clover serving, Ascend SFT, zero-mismatch AMD GRPO and inference optimizations land upstream."
section: daily
label: "AI updates"
tags: [Hunyuan, speculative decoding, reinforcement learning, low precision, inference systems]
demo: false
permalink: /en/2026/12/25/ai-daily-hy41-clover-fp4/v1/
translated_on: "2026-12-25"
source_sha256: 85541ca60a98ef9df5aef6745453b6f216668a248ed2e97e92888f3518108da4
sources:
  - title: "Hy4.1 Flash model card"
    url: "https://huggingface.co/tencent/Hy4.1-flash"
  - title: "Tencent official repository (December 24 snapshot)"
    url: "https://github.com/Tencent-Hunyuan/Hy4.1-flash/blob/189a3d0caeb93841d0886973ec85d5ef7faedb46/README.md"
  - title: "vLLM Ascend #28294: 950DT recipe"
    url: "https://github.com/vllm-project/vllm-ascend/pull/28294"
  - title: "US Congressional text of S.6088"
    url: "https://www.govinfo.gov/content/pkg/CREC-2026-12-21/html/CREC-2026-12-21-pt1-PgH8119.htm"
  - title: "Reuters: Trump says he will sign"
    url: "https://www.reuters.com/world/trump-sign-chip-export-controls-into-law-soon-nbc-news-reports-2026-12-24/"
  - title: "China Foreign Ministry briefing, December 24"
    url: "https://www.mfa.gov.cn/wjdt_674879/fyrbt_674889/202612/t20261224_12085866.shtml"
  - title: "SGLang #46927: Clover"
    url: "https://github.com/sgl-project/sglang/pull/46927"
  - title: "verl #9450: VeOmni training"
    url: "https://github.com/verl-project/verl/pull/9450"
  - title: "verl #9461: AMD GRPO"
    url: "https://github.com/verl-project/verl/pull/9461"
  - title: "vLLM #69857: P/D handoff"
    url: "https://github.com/vllm-project/vllm/pull/69857"
  - title: "SGLang #60612: FP4 KV"
    url: "https://github.com/sgl-project/sglang/pull/60612"
layout: post
lang: en
version_of: /en/2026/12/25/ai-daily-hy41-clover-fp4/
alternate: /2026/12/25/ai-daily-hy41-clover-fp4/v1/
---

**Cutoff: December 25, 2026, 05:36 Beijing time.** Today's edition covers model updates and upstream merges from the preceding 24 hours. Benchmark figures are reported by the original sources, not independently reproduced here. Merge times use Beijing time.

## 1. Hy4.1 Flash: same parameter scale, more post-training for office work

Tencent released Hy4.1 Flash and INT4 weights on December 24. Its model card lists around 220B total and 12B active parameters: a 155.5B backbone, 63.5B Engram, a 0.43B visual encoder and a 0.85B DFly2.1 drafter. Text activates roughly 11.3B parameters per token, with a 1,048,576-token context. The 42-layer backbone retains LatentMoE, routing each token to 16 of 512 experts plus a shared expert.

The interesting change is not size but the use of WorkBuddy's task-execution harness during post-training. Tencent reports 74.9% on OSWorld 2.1, a gain of 6.8 percentage points over its predecessor, with pricing unchanged. That is not automatically comparable to other vendors' desktop-agent results under different conditions.

DFly2.1 shares the target's KV cache and sparse indices, limiting draft attention to around 2K keys per layer. At 23:29 the same day, vLLM Ascend merged a 950DT recipe: either colocated W4A8 DP8 or W4A4 Prefill DP4 and W4A8 Decode DP8 on separate hosts; an optional preset uses a 32 GiB DRAM cache pool. All three declare a 1M context limit, but the author validated configuration generation and checks only, not NPU execution or performance. Nor does an INT4 checkpoint mean every tensor is four bits. Capacity planning must include Engram, quantization metadata and runtime memory, and deployment must comply with the custom Tencent Hy license.

Sources: [Tencent model card](https://huggingface.co/tencent/Hy4.1-flash), [official repository, December 24 snapshot](https://github.com/Tencent-Hunyuan/Hy4.1-flash/blob/189a3d0caeb93841d0886973ec85d5ef7faedb46/README.md), [vLLM Ascend #28294](https://github.com/vllm-project/vllm-ascend/pull/28294).

## 2. US chip export bill: president signals intent to sign, not yet confirmed law

On December 21, the US Congress passed S.6088, the Export Controls Modernization Act of 2026. At 17:56 UTC on December 24, Reuters reported that President Trump said he would sign the bill. There was no official confirmation of enactment at our cutoff. China's Foreign Ministry opposed the bill that day and stated that China would take countermeasures if it were implemented.

The Congressional text addresses more than physical chips: it proposes licensing and advance Congressional notice for certain covered-chip transactions, tighter approval rules for restricted chips, and regulations within 60 days of enactment for licensing remote compute access above a specified aggregate threshold, including internet and cloud access. For capacity planners and service providers, the issues to watch are enactment, implementing regulations, scope and cloud-service compliance. Presidential remarks do not establish that existing orders have been cancelled or determine how particular models or accounts will be treated.

Sources: [Congressional text, December 21](https://www.govinfo.gov/content/pkg/CREC-2026-12-21/html/CREC-2026-12-21-pt1-PgH8119.htm), [Reuters, December 24](https://www.reuters.com/world/trump-sign-chip-export-controls-into-law-soon-nbc-news-reports-2026-12-24/), [China Foreign Ministry, December 24](https://www.mfa.gov.cn/wjdt_674879/fyrbt_674889/202612/t20261224_12085866.shtml).

## 3. Clover: one model, two paths, different acceptance semantics

At 21:00 on December 24, SGLang merged native serving for Clover-35B-A3B-Preview. Its non-causal preview path drafts a token block in parallel, then its causal path verifies proposals. Only the accepted prefix is committed and KV and recurrent states advanced accordingly. This neither makes drafting free nor guarantees an entire block will be accepted.

The contributor reports H200 MATH500 results, one run per question, thinking enabled, temperature 0, default threshold acceptance and draft width 16:

| Configuration | Correct answers | Aggregate output rate | Per-request output rate |
| --- | ---: | ---: | ---: |
| One H200, concurrency 1 | 483/500 | 450.59 tok/s | 453.59 tok/s |
| Four H200s, DP4, concurrency 8 per rank | 476/500 | 4,268.73 tok/s | 192.13 tok/s |

Threshold can accept a candidate other than the verified argmax, whereas exact compares against the penalty-adjusted greedy argmax and stops at the first mismatch. These experiments contain no matched exact or ordinary autoregressive baseline, so they establish neither losslessness nor a speedup ratio. GPU count and concurrency both change, ruling out a direct per-GPU speedup claim. Compare at matched acceptance semantics, quality, request count and output length, measuring accepted tokens and inter-token latency separately.

Source: [SGLang #46927](https://github.com/sgl-project/sglang/pull/46927).

## 4. verl and VeOmni: full 40-layer DeepSeek-V4.1 multimodal SFT

At 20:46 on December 24, verl merged multimodal DeepSeek-V4.1 processing, DSA context parallelism, separate Engram embedding parallelism and per-operator-family QAT configuration. The author provides two distinct validations:

- On 64 Ascend 950DTs, the full 40-layer model ran 50 BF16 multimodal SFT steps, with EP16/CP2/EMB64 and CPU optimizer offload. Epoch-average training loss fell from 1.9254 to 0.4116, best validation loss was 1.7226 and reported HBM allocation was around 76.75 GiB.
- On the same card count, the four-layer QAT validation used FP8 quantization settings for dense/MLP operations, FP4 for routed MoE and block size 32. It ran five steps, with peak HBM of 15.93 GiB.

The first test establishes an end-to-end training path for the full model. The second demonstrates quantization-aware training integration. Together they do not establish full 40-layer FP4 training, long-run generalization, full-model MFU or long-running RL. The next steps are full-model gradient and numerical comparisons and matched-workload training throughput.

Source: [verl #9450](https://github.com/verl-project/verl/pull/9450).

## 5. AMD MI308X: evidence of train–rollout agreement for DeepSeek-V4-Flash

At 11:40 on December 24, verl merged documentation and a ROCm recipe using RL-Kernel for the original 43-layer DeepSeek-V4-Flash. On 16 MI308X GPUs, three actor TP/PP/EP and rollout TP configurations each performed three GRPO updates and compared 535,891 response tokens with zero FP32 train–rollout log-prob mismatches. A separate 28-step run reported zero mismatches across 6,146,619 response tokens. After eight warmup steps, mean step time was 4,564.9 seconds, reported rollout throughput was 86.8 response tokens/s and mean weight update time was 56.5 seconds.

Separate correctness from speed: the FP8/FP4 base tensors were frozen, while 834 BF16/FP32 tensors were synchronized. This is neither full-parameter low-precision V4.1 training nor a universal guarantee across precision modes. The AMD report predates today's upstream recipe merge. The reported 86.8 response tokens/s is not directly comparable with a serving throughput metric: RL also includes backpropagation, synchronization and different timing boundaries.

Source: [verl #9461](https://github.com/verl-project/verl/pull/9461).

## 6. Prefill/decode disaggregation: why wait another prefill step once KV is ready?

At 22:44 on December 24, vLLM merged Forward-Anchored Ready for eligible Mooncake and NIXL Push requests. Under pipeline parallelism or asynchronous scheduling, the final prefill chunk might finish writing KV while its send eligibility lags behind across scheduling steps. The new path anchors readiness to the CUDA completion event for the final forward and delays completion confirmation and resource release until the formal commit.

With same-node A-B-B-A comparisons on 16 H200s, FP8 GLM-5.3, 400 Gb/s RoCEv2, 16K prompts and an open-loop 0.85 QPS workload, the contributor reports median handoff gap falling from 664.4 ms to 45.7 ms, and median end-to-end TTFT from 3,149.1 ms to 2,609.6 ms (−17.1%). At saturated concurrency 8, however, median TTFT went from 5,837.2 ms to 5,867.6 ms. Removing idle waiting does not necessarily raise bottleneck throughput. Early sends are restricted to eligible pure-prefill requests generating one token; the measurements do not demonstrate gains for arbitrary requests.

Source: [vLLM #69857](https://github.com/vllm-project/vllm/pull/69857).

## 7. FP4 KV: stop dequantizing the whole memory pool for every decode

At 23:45 on December 24, SGLang merged an optimization for non-MLA block-16 MX FP4 KV. The previous Triton path dequantized the entire KV pool before each decode or extend step, even when attention needed only a few thousand tokens. The new decode path unpacks as it reads the indexed rows, while extend gathers and dequantizes only the required rows. Matrix computation can still be BF16 rather than native FP4 attention matmul.

On H200, with GQA 40Q/8KV/128, a preallocated pool of 1.845 million token slots, 4K sequence and batch 1, the contributor reports an isolated FP4 path dropping from 21.60 ms to 0.078 ms (277×). Isolated BF16 attention, however, was only 0.066 ms. The baseline was an exceptionally inefficient full-pool dequantization path, not optimized BF16. A separate matched Qwen3-0.6B server test, with a high prefix-cache hit rate, page size 1 and concurrency 1, reduced TPOT from 458.4 ms to 3.48 ms. The outsized gains largely come from removing unnecessary full-pool memory traffic. MLA, DCP, other KV formats and large-model throughput are outside the demonstrated scope.

Source: [SGLang #60612](https://github.com/sgl-project/sglang/pull/60612).

## Today's takeaway

Low precision and sparsity do not automatically mean speed. Hy4.1's Engram occupies substantial static capacity, Clover's block drafts still need verification, and the old FP4 KV implementation even processed a large idle cache. The real systems ledger should cover **model quality, bytes actually processed, scheduling delays, train–rollout consistency and time per correct task** together.
