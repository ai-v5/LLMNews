---
title: "AI Daily | Hy4.1 Flash opens its weights; Clover drafts and verifies with one model"
date: 2026-12-25T05:36:00+08:00
summary: "Tencent updates its 220B-A12B model; Trump signals intent to sign an export bill; native Clover serving, Ascend SFT, zero-mismatch AMD GRPO and inference optimizations land upstream."
section: daily
label: "AI updates"
tags: [Hunyuan, speculative decoding, reinforcement learning, low precision, inference systems]
demo: false
permalink: /en/2026/12/25/ai-daily-hy41-clover-fp4/
translated_on: '2026-12-26'
source_sha256: 22765a4b57485fa7bd8e9369c2163a8cb5819b969bd7a3c4b9427987a394dfcf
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
editorial_version: v2
last_modified_at: '2026-12-26'
---

Today's updates link post-training to real office tasks and expose avoidable work in inference systems. This edition covers model updates and upstream merges from the preceding 24 hours; the original sources supply the benchmark figures, with no independent reruns here. Merge times use Beijing time. Cutoff: December 25, 2026, 05:36 Beijing time.

## 1. Hy4.1 Flash trains for office tasks at the same size

WorkBuddy's task-execution harness is the important post-training change. Tencent released Hy4.1 Flash and INT4 weights on December 24, reporting 74.9% on OSWorld 2.1, up 6.8 percentage points over its predecessor with pricing unchanged; other vendors' desktop-agent scores need matched conditions for comparison.

The model card lists around 220B total and 12B active parameters: a 155.5B backbone, 63.5B Engram, a 0.43B visual encoder and a 0.85B DFly2.1 drafter. Text activates roughly 11.3B parameters per token with a 1,048,576-token context; the 42-layer backbone retains LatentMoE, routing each token to 16 of 512 experts plus a shared expert.

DFly2.1 reuses the target's KV cache and sparse indices, with draft attention limited to around 2K keys per layer. At 23:29 the same day, vLLM Ascend merged a 950DT recipe for colocated W4A8 DP8 or W4A4 Prefill DP4 and W4A8 Decode DP8 on separate hosts, plus an optional preset with a 32 GiB DRAM cache pool. All three declare a 1M context limit; the author's validation covers configuration generation and checks, leaving NPU execution and performance open. An INT4 checkpoint can contain tensors wider than four bits, so budget for Engram, quantization metadata and runtime memory, and comply with the custom Tencent Hy license.

Sources: [Tencent model card](https://huggingface.co/tencent/Hy4.1-flash), [official repository, December 24 snapshot](https://github.com/Tencent-Hunyuan/Hy4.1-flash/blob/189a3d0caeb93841d0886973ec85d5ef7faedb46/README.md), [vLLM Ascend #28294](https://github.com/vllm-project/vllm-ascend/pull/28294).

## 2. US chip bill reaches remote compute access

The US Congress passed S.6088, the Export Controls Modernization Act of 2026, on December 21; at 17:56 UTC on December 24, Reuters reported that President Trump said he would sign. Official confirmation of enactment remained outstanding at our cutoff, and China's Foreign Ministry opposed the bill that day, pledging countermeasures if implemented.

The Congressional text proposes licensing and advance Congressional notice for certain covered-chip transactions, tighter approval rules for restricted chips, and regulations within 60 days of enactment to license remote compute access above a specified aggregate threshold, including internet and cloud access. Capacity planners and service providers should watch enactment, implementing regulations, scope and cloud-service compliance; cancellations of existing orders and treatment of individual models or accounts remain unresolved by presidential remarks.

Sources: [Congressional text, December 21](https://www.govinfo.gov/content/pkg/CREC-2026-12-21/html/CREC-2026-12-21-pt1-PgH8119.htm), [Reuters, December 24](https://www.reuters.com/world/trump-sign-chip-export-controls-into-law-soon-nbc-news-reports-2026-12-24/), [China Foreign Ministry, December 24](https://www.mfa.gov.cn/wjdt_674879/fyrbt_674889/202612/t20261224_12085866.shtml).

## 3. Clover shares a model across drafting and verification

Clover-35B-A3B-Preview drafts a token block in parallel through its non-causal preview path, then verifies proposals through its causal path. SGLang merged native serving at 21:00 on December 24; drafting still costs compute, and KV and recurrent states advance only through the accepted prefix, which may be shorter than the block.

The contributor reports H200 MATH500 results, one run per question, thinking enabled, temperature 0, default threshold acceptance and draft width 16:

| Configuration | Correct answers | Aggregate output rate | Per-request output rate |
| --- | ---: | ---: | ---: |
| One H200, concurrency 1 | 483/500 | 450.59 tok/s | 453.59 tok/s |
| Four H200s, DP4, concurrency 8 per rank | 476/500 | 4,268.73 tok/s | 192.13 tok/s |

Threshold can accept candidates beyond the verified argmax; exact uses the penalty-adjusted greedy argmax and stops at the first mismatch. The tests vary GPU count and concurrency and lack matched exact or ordinary autoregressive baselines; losslessness, speedup and per-GPU improvements therefore remain unmeasured. Hold acceptance semantics, quality, request count and output length constant, then measure accepted tokens and inter-token latency separately.

Source: [SGLang #46927](https://github.com/sgl-project/sglang/pull/46927).

## 4. verl and VeOmni run 40-layer DeepSeek-V4.1 multimodal SFT

At 20:46 on December 24, verl merged DeepSeek-V4.1 multimodal processing, DSA context parallelism, separate Engram embedding parallelism and per-operator-family QAT configuration. The author tested different model scales:

- On 64 Ascend 950DTs, the full 40-layer model completed 50 BF16 multimodal SFT steps, with EP16/CP2/EMB64 and CPU optimizer offload; epoch-average training loss fell from 1.9254 to 0.4116, best validation loss reached 1.7226 and reported HBM allocation was around 76.75 GiB.
- On the same card count, four-layer QAT ran five steps with FP8 quantization settings for dense/MLP operations, FP4 for routed MoE and block size 32; peak HBM was 15.93 GiB.

These runs establish an end-to-end training path for the full model and workable quantization-aware integration at reduced depth; full 40-layer FP4 training, long-run generalization, full-model MFU and long-running RL await evidence. Next, compare full-model gradients and numerical agreement, and measure training throughput at matched workload.

Source: [verl #9450](https://github.com/verl-project/verl/pull/9450).

## 5. AMD MI308X reaches zero train–rollout mismatches on DeepSeek-V4-Flash

At 11:40 on December 24, verl merged the RL-Kernel ROCm recipe and documentation for the original 43-layer DeepSeek-V4-Flash, following an earlier AMD report. On 16 MI308X GPUs, three actor TP/PP/EP and rollout TP configurations each performed three GRPO updates with zero FP32 train–rollout log-prob mismatches across 535,891 response tokens; a separate 28-step run reported the same across 6,146,619 response tokens. After eight warmup steps, mean step time was 4,564.9 seconds, reported rollout throughput 86.8 response tokens/s and mean weight update time 56.5 seconds.

Frozen FP8/FP4 base tensors and synchronization of 834 BF16/FP32 tensors define this correctness test; full-parameter low-precision V4.1 training and other precision modes remain outside its scope. The 86.8 response tokens/s belongs to RL, with backpropagation, synchronization and distinct timing boundaries from inference service throughput.

Source: [verl #9461](https://github.com/verl-project/verl/pull/9461).

## 6. Prefill/decode disaggregation anchors handoff to the final forward

Pipeline parallelism or asynchronous scheduling can leave KV ready after the final prefill chunk while send eligibility trails across scheduling steps. At 22:44 on December 24, vLLM merged Forward-Anchored Ready for eligible Mooncake and NIXL Push requests: the final forward's CUDA completion event determines readiness, while the formal commit governs confirmation and resource release.

In same-node A-B-B-A comparisons on 16 H200s, FP8 GLM-5.3, 400 Gb/s RoCEv2, 16K prompts and an open-loop 0.85 QPS workload, the contributor reports median handoff gap falling from 664.4 ms to 45.7 ms and median end-to-end TTFT from 3,149.1 ms to 2,609.6 ms (−17.1%). This early-send optimization covers eligible pure-prefill requests generating one token, with broader gains untested; at saturated concurrency 8 median TTFT actually moved from 5,837.2 ms to 5,867.6 ms, illustrating how idle-time savings can leave bottleneck throughput unchanged.

Source: [vLLM #69857](https://github.com/vllm-project/vllm/pull/69857).

## 7. FP4 KV confines dequantization to the rows attention reads

The previous Triton path dequantized the entire KV pool for each decode or extend step, even with only a few thousand tokens needed. At 23:45 on December 24, SGLang merged a non-MLA block-16 MX FP4 KV optimization: decode unpacks indexed rows on read, extend gathers the required rows before dequantization, and matrix computation can still use BF16 instead of native FP4 attention matmul.

On H200 with GQA 40Q/8KV/128, a preallocated pool of 1.845 million token slots, 4K sequence and batch 1, the contributor reports an isolated FP4 path falling from 21.60 ms to 0.078 ms (277×); this extremely inefficient full-pool baseline contrasts with isolated BF16 attention at 0.066 ms, leaving optimized BF16 as a distinct comparison. A separate matched Qwen3-0.6B server test with a high prefix-cache hit rate, page size 1 and concurrency 1 reduced TPOT from 458.4 ms to 3.48 ms. The savings largely reflect less unnecessary full-pool traffic, with MLA, DCP, other KV formats and large-model throughput beyond the demonstrated scope.

Source: [SGLang #60612](https://github.com/sgl-project/sglang/pull/60612).

## Account for work per correct task

Sparsity and low precision save resources only when the implementation makes them pay off: Hy4.1's Engram needs substantial static capacity, Clover's drafts require verification, and the old FP4 KV path processed much idle cache. A systems ledger should track **model quality, bytes actually processed, scheduling delays, train–rollout consistency and time per correct task** together.
