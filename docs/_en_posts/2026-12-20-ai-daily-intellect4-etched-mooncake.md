---
title: "AI Daily: INTELLECT-4 trains with persistent Python, and OpenAI tunes an Etched kernel"
date: 2026-12-20T05:29:00+08:00
summary: "Open weights for long-running agents, kernel work on unfamiliar silicon, and three auditable serving changes."
section: daily
label: "AI Daily"
tags: [Systems, Open source]
demo: false
permalink: /en/2026/12/20/ai-daily-intellect4-etched-mooncake/
translated_on: '2026-12-26'
source_sha256: b4573703ec47c230e8e5649f5cb70b332996ee5f2733306a0cbe92561656401f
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
editorial_version: v2
last_modified_at: '2026-12-26'
---

Execution environments are now part of long-task agent training, and kernel optimization on new chips has yielded concrete data. Research cutoff: December 20, 05:29 Beijing time, primarily the preceding 24 hours; GitHub times are Beijing time and announcements follow their sources' dates.

## 1. INTELLECT-4 learns with persistent execution state

According to the December 18 announcement, with weights and report verifiable December 19, Prime Intellect reports 284B total and 13B active parameters with 1M context, post-trained from DeepSeek-V4-Flash-Base, and releases MIT-licensed [weights](https://huggingface.co/PrimeIntellect/INTELLECT-4). Training incorporates Prime Agent, which preserves Python variables across calls and invokes tools or delegates through code; it uses 136B SFT tokens, then asynchronous RL for 1,130 steps over 9.5 days on 456 B200s. Work beyond 1M relies on the environment, compaction and rereading with bounded forward-pass visibility; assess accepted tasks against equal tools and budgets while including serving and sandbox costs. [Technical report](https://www.primeintellect.ai/papers/intellect-4.pdf)

## 2. OpenAI and Etched's 97% result concerns one estimated kernel roofline

OpenAI's December 18 article reports that with architecture and programming-model documentation, models wrote and tuned a Kimi K3 gated MLA kernel in 28 hours, achieving 97% of estimated roofline and cosine similarity above 0.999. In the distinct, previously optimized case, Kimi K3 2.8T prefill per-chip throughput rose 14.2%; the first result concerns a single kernel, with model-wide MFU unknown, while the second lacks live serving-goodput validation. Since wall time leaves accelerator trial hours unknown, chip bring-up should test shapes, reference error and P95, with failed trials and human effort counted separately. [Original report](https://openai.com/index/faster-inference-with-etched/)

## 3. Mooncake coalesces adjacent-layer GETs, leaving KV volume separate

Merged December 19 at 22:38, vLLM-Ascend can combine adjacent layer reads in the prefetch window and begin first-layer transfer setup earlier. An earlier pairwise prototype used 32 A5s, GLM-5.3, concurrency 16 and roughly 128K input; sampled per-rank GET counts fell from 42 to 23 and 37 to 20 across two prefill stages, with mean TTFT 6.305→6.109 s. Decode-local hits differed at 67.38% vs. 72.55% and the final merged combination still awaits a hardware rerun; disentangle TTFT contributions and avoid adding this timing gain to separate cache-layer results. [Merge record](https://github.com/vllm-project/vllm-ascend/pull/27136)

## 4. SGLang's BF16 KDA state retains FP32 recurrence arithmetic

Merged December 19 at 23:31, CUDA fused KDA decode reads and writes BF16 recurrence state, widening to FP32 for the recurrence itself. Contributor data give 6,079→6,315 output tok/s on four B200s with GLM-5.3-Flash, explicit Triton decode, synthetic 1,024 input/1,024 output and maximum concurrency 128; crossover points differ between H100 NVL and H200, whose BF16 fused limits are 640 and 2,048 token-head blocks respectively. Default SM100 dispatch and other batches require separate gain measurements. [Merge record](https://github.com/sgl-project/sglang/pull/54885)

## 5. vLLM selects prefix matching granularity after cache configuration

Because hybrid cache groups may have differing block sizes, the proposal, opened December 19 at 11:23 and still unmerged at cutoff, waits for configured groups and picks a legal sub-block match unit; contributor logs show 8×H800 with TP8, GLM-5.3-Flash selecting 64, reverting to full-block matching for external store chunk 8. The choice is deterministic configuration; quantify live performance and verify recoverable recurrent state along any branch separately. [Proposal](https://github.com/vllm-project/vllm/pull/75743)
