---
title: "AI Daily: INTELLECT-4 trains with persistent Python, and OpenAI tunes an Etched kernel"
date: 2026-12-20T05:29:00+08:00
summary: "Open weights for long-running agents, kernel work on unfamiliar silicon, and three auditable serving changes."
section: daily
label: "AI Daily"
tags: [Systems, Open source]
demo: false
permalink: /en/2026/12/20/ai-daily-intellect4-etched-mooncake/v1/
translated_on: "2026-12-20"
source_sha256: b05c71923c11a6e6c6484280a7ad0b2f95fff503b7f71acfaff63f3234e220f8
sources:
  - title: "Prime Intellect release"
    url: "https://www.primeintellect.ai/blog/intellect-4"
  - title: "INTELLECT-4 technical report"
    url: "https://www.primeintellect.ai/papers/intellect-4.pdf"
  - title: "OpenAI’s Etched report"
    url: "https://openai.com/index/faster-inference-with-etched/"
  - title: "vLLM-Ascend Mooncake change"
    url: "https://github.com/vllm-project/vllm-ascend/pull/27136"
  - title: "SGLang KDA change"
    url: "https://github.com/sgl-project/sglang/pull/54885"
  - title: "vLLM sub-block matching proposal"
    url: "https://github.com/vllm-project/vllm/pull/75743"
layout: post
lang: en
version_of: /en/2026/12/20/ai-daily-intellect4-etched-mooncake/
alternate: /2026/12/20/ai-daily-intellect4-etched-mooncake/v1/
---

Research cutoff: December 20, 05:29 Beijing time, primarily covering the preceding 24 hours. GitHub event times below are Beijing time; announcement dates are as labeled by the source.

## 1. INTELLECT-4: The execution environment is part of post-training

**The official announcement is dated December 18; weights and the report were verifiable December 19.** Prime Intellect reports 284B total and 13B active parameters, a 1M context, and post-training from DeepSeek-V4-Flash-Base. The [weights](https://huggingface.co/PrimeIntellect/INTELLECT-4) are MIT-licensed. Training uses Prime Agent, where Python variables persist across calls and code can invoke tools or delegate to sub-agents. The report lists 136B SFT tokens and an asynchronous RL stage of 1,130 steps over 9.5 days on 456 B200s. Continuing past 1M depends on the environment, compaction and rereading, not on unlimited visibility in one forward pass. Compare task acceptance at equal tools and budgets, counting both serving and sandbox cost. [Technical report](https://www.primeintellect.ai/papers/intellect-4.pdf)

## 2. OpenAI and Etched: 97% is a kernel’s share of an estimated ceiling

**OpenAI’s article is dated December 18.** Given architecture and programming-model documentation, the models reportedly built and tuned a Kimi K3 gated MLA kernel in 28 hours, reaching 97% of the estimated roofline with cosine similarity above 0.999. In a separate case with a previously optimized baseline, Kimi K3 2.8T prefill throughput per chip rose 14.2%. The first figure is not model-wide MFU, the second is not serving goodput under live traffic, and wall time does not reveal accelerator-hours spent in trials. A chip bring-up evaluation should require shape coverage, reference errors and P95, with failed trials and human effort counted separately. [Original report](https://openai.com/index/faster-inference-with-etched/)

## 3. Mooncake: Fewer adjacent-layer GETs do not imply fewer KV bytes

**Merged December 19 at 22:38.** vLLM-Ascend can coalesce adjacent layer reads within the prefetch window and start preparing the first layer’s transfer earlier. An earlier pairwise prototype on 32 A5s with GLM-5.3, concurrency 16 and roughly 128K input reduced sampled per-rank GET counts from 42 to 23 and 37 to 20 across the two prefill stages; mean TTFT was 6.305→6.109 s. Decode-local hit rates differed, 67.38% vs. 72.55%, and this was not a hardware rerun of the merged combination. Neither attribute all of the TTFT change to grouping nor add it to gains from other cache layers. [Merge record](https://github.com/vllm-project/vllm-ascend/pull/27136)

## 4. SGLang: Store KDA state in BF16, compute the recurrence in FP32

**Merged December 19 at 23:31.** CUDA fused KDA decode can now read and write BF16 recurrent state while widening recurrence computation to FP32. The contributor reports 6,079→6,315 output tok/s on four B200s, GLM-5.3-Flash, explicit Triton decode, synthetic 1,024 input/1,024 output and maximum concurrency 128. Crossover differs on H100 NVL and H200: their BF16 fused limits are 640 and 2,048 token-head blocks, respectively. This result does not establish the gain for default SM100 dispatch or arbitrary batches. [Merge record](https://github.com/sgl-project/sglang/pull/54885)

## 5. vLLM: Pick a prefix match unit at startup, not by profiling live throughput

**Opened December 19 at 11:23 and unmerged at cutoff.** Hybrid models can have different block sizes across cache groups. The proposal waits for group configuration to settle, then chooses a legal sub-block matching unit. On 8×H800 with TP8, GLM-5.3-Flash selected 64 in the contributor’s logs, falling back to full-block matching when the external store chunk was configured to 8. This is a deterministic configuration decision, not a live performance test or evidence that any given branch has a recoverable recurrent state. [Proposal](https://github.com/vllm-project/vllm/pull/75743)
