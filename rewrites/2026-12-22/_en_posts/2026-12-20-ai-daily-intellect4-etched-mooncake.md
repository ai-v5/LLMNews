---
title: "AI Daily: INTELLECT-4 trains with persistent Python, and OpenAI has a model tune an Etched kernel"
date: 2026-12-20T05:29:00+08:00
summary: "Open weights for long-running agents, kernel tuning on unfamiliar silicon, and three traceable serving changes."
last_modified_at: "2026-12-22"
section: daily
label: "AI Daily"
tags: [Systems, Open source]
demo: false
permalink: /en/2026/12/20/ai-daily-intellect4-etched-mooncake/
translated_on: "2026-12-22"
source_sha256: "905f902f8d6b6e6106732108f08962a69c90bb0dd191a5fcec1a73af87c92518"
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
---

This issue mainly covers the 24 hours before 05:29 Beijing time on December 20. GitHub events are in Beijing time; model announcements keep the dates their sources give.

## 1. INTELLECT-4: The execution environment is there from training, not bolted on at deployment

The official announcement is dated December 18; the weights and technical report became available on December 19.

Prime Intellect lists 284B total parameters, 13B active, and a 1M context, post-trained from DeepSeek-V4-Flash-Base. The [weights](https://huggingface.co/PrimeIntellect/INTELLECT-4) are MIT-licensed. What matters is how it was trained: the model ran inside Prime Agent during training, where Python variables persist across turns and tool calls and sub-task delegation all go through code.

The report puts training at 136B SFT tokens, plus an asynchronous RL stage of 1,130 steps on 456 B200s over 9.5 days.

"Keeps working past 1M" relies on the environment, context compaction and rereading; what a single forward pass can see is still finite. For production acceptance, I would compare task completion rates at equal tools and budget, and count both inference and sandbox cost per accepted task. [Report](https://www.primeintellect.ai/papers/intellect-4.pdf)

## 2. OpenAI × Etched: 97% is one kernel's share of an estimated ceiling

OpenAI's article is dated December 18.

After the model was given the chip's architecture and programming-model documentation, OpenAI reports that it wrote and tuned a Kimi K3 Gated MLA kernel in 28 hours, reaching 97% of the estimated roofline with cosine similarity above 0.999. In a second case, starting from a baseline humans and AI had already optimized, Kimi K3 2.8T per-chip prefill throughput rose another 14.2%.

Read the two numbers separately. The 97% measures this one kernel, which is still some distance from model-wide MFU. The 14.2% is single-chip prefill throughput; serving gains under concurrent traffic need their own measurement. And 28 hours is wall-clock time, from which you cannot work out how many chip-hours the trial runs consumed.

For a new chip's acceptance, I'd ask for three things: shape coverage, error against a reference implementation, and P95; failed trials and human effort go on a separate ledger. [Original report](https://openai.com/index/faster-inference-with-etched/)

## 3. Mooncake: Merging adjacent-layer GETs saves requests, not KV bytes read

Merged December 19 at 22:38.

vLLM-Ascend can now optionally merge adjacent-layer read requests within the prefetch window, and starts preparing the first layer's transfer earlier.

The numbers come from an earlier two-layer merging prototype: 32 A5s, GLM-5.3, concurrency 16, roughly 128K input. Sampled per-rank GET counts in the two prefill stages fell from 42 to 23 and from 37 to 20, and mean time to first token dropped from 6.305 s to 6.109 s.

Two things matter when reading the TTFT figure. First, decode-local hit rates were 67.38% and 72.55% in the two runs, and hit rate itself moves TTFT. Second, these numbers come from the prototype; the merged version has not had a full hardware rerun. So only part of the TTFT improvement belongs to merging, and it shouldn't be stacked directly on top of gains from other cache layers. [Merge record](https://github.com/vllm-project/vllm-ascend/pull/27136)

## 4. SGLang: Store recurrent state in BF16, run the recurrence in FP32

Merged December 19 at 23:31.

CUDA KDA fused decode can now read and write BF16 recurrent state directly, while the recurrence computation is still widened to FP32.

The contributor's setup was four B200s, GLM-5.3-Flash, the Triton backend selected explicitly, a synthetic 1,024-input/1,024-output workload and a concurrency cap of 128. Output throughput went from 6,079 to 6,315 tok/s. That gain belongs to this configuration; the default SM100 backend and other batch sizes need their own runs.

The fusion crossover differs by GPU: on H100 NVL the BF16 path is capped at 640 token-head blocks, while H200 keeps 2,048. [Merge record](https://github.com/sgl-project/sglang/pull/54885)

## 5. vLLM: The prefix match granularity is chosen at startup, independent of live throughput

Opened December 19 at 11:23; not merged at press time.

Cache groups in hybrid models can use different block sizes. The proposal waits until the cache group configuration is settled, then picks a matching unit from the legal sub-blocks. In the contributor's logs on 8×H800 with TP8 running GLM-5.3-Flash, 64 was selected from the candidates; with the external cache chunk set to 8, it fell back to full-block matching.

This is a deterministic configuration choice made at startup; runtime throughput has to be measured separately. Whether a given branch of history actually retains a recoverable state is a separate question this proposal does not address. [Proposal](https://github.com/vllm-project/vllm/pull/75743)
