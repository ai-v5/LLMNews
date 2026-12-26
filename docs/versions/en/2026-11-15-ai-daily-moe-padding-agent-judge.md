---
title: "AI Daily: MoE Routing Skips Padding and Browser Agents Review Their Results"
date: 2026-11-15T05:30:00+08:00
summary: "vLLM cuts wasted MoE computation and fills gaps in DeepGEMM warmup. Browser Use makes failed runs easier to diagnose. A cross-rank prefill proposal shows a trade-off between time to first token and decode throughput."
section: daily
label: "AI Daily"
tags: ["vLLM", "MoE", "DeepGEMM", "Agents", "Inference systems"]
demo: false
sources:
  - title: "vLLM #66799 skips padding in grouped top-k"
    url: "https://github.com/vllm-project/vllm/pull/66799"
  - title: "vLLM #64827 adds DeepGEMM warmup"
    url: "https://github.com/vllm-project/vllm/pull/64827"
  - title: "Browser Use 1.0.5 release notes"
    url: "https://github.com/browser-use/browser-use/releases/tag/1.0.5"
  - title: "Browser Use #6403 judge experiments"
    url: "https://github.com/browser-use/browser-use/pull/6403"
  - title: "vLLM #67689 aligns prefill admission across ranks"
    url: "https://github.com/vllm-project/vllm/pull/67689"
  - title: "vLLM #67688 original replay comparison"
    url: "https://github.com/vllm-project/vllm/issues/67688"
permalink: /en/2026/11/15/ai-daily-moe-padding-agent-judge/v1/
translated_on: "2026-12-03"
source_sha256: fe3aa79d0822da8cea0d722df1cdb37602ecb23b3583d74093db98f090ab2324
layout: post
lang: en
version_of: /en/2026/11/15/ai-daily-moe-padding-agent-judge/
alternate: /2026/11/15/ai-daily-moe-padding-agent-judge/v1/
---

**Coverage ends at 05:30 Beijing time on November 15, 2026, and spans the preceding 24 hours.** This edition covers four items. Two vLLM changes merged into source, a browser agent update shipped and a scheduling proposal remains under review.

## 1. vLLM MoE routing skips rows that do not represent real tokens

**What happened.** At 10:18 on November 14, vLLM merged [#66799](https://github.com/vllm-project/vllm/pull/66799). DP alignment and CUDA Graphs pad input shapes. In applicable grouped top-k routing paths, padded rows now receive an invalid expert ID by default, allowing modular MoE kernels to skip them.

**Why it matters.** Throughput can improve by avoiding unnecessary work as well as by accelerating matrix multiplication. In the author's paired ShareGPT experiments, throughput rose about 5%–21% for GLM-5.3 NVFP4 with DP8+EP and around 5%–7% at some concurrency points for MiMo-V2.6-Flash with DP4. These results apply to specific CUDA kernels and deployments. At the highest concurrency for DeepSeek-V3.2, the overall gain was within observed variation, and one decode segment slowed down. DeepSeek-V4/V4.1's custom router, ROCm AITER and other paths outside this default are unaffected.

## 2. Some DeepGEMM compilation for DeepSeek-V4/V4.1 moves into warmup

**What happened.** At 10:01 on November 14, vLLM merged [#64827](https://github.com/vllm-project/vllm/pull/64827). It adds previously omitted warmup paths, including DeepGEMM output-projection einsum and mHC prenorm, and reduces compiled variants that actual model configurations cannot use.

**Why it matters.** In DP+EP serving, JIT compilation on a live request can stall other ranks. Moving necessary compilation before traffic admission helps scale-out and tail latency. Removing unused variants avoids simply shifting all costs to startup. In the author's GB200 tests, V4.1 prenorm variants fell from 37 to six. Time to readiness fell from 381/390 seconds to 310/320 seconds in two comparisons. Only the DeepGEMM cache was cleared, so these were not fully cold starts. The tests did not cover all speculative-decoding warmup paths.

## 3. Browser Use 1.0.5 reviews run outcomes by default

**What happened.** At 16:24 on November 14, Browser Use released [1.0.5](https://github.com/browser-use/browser-use/releases/tag/1.0.5). A judge model can review each run's execution trace, final screenshots and page state, assessing completion, failure causes and site-specific caveats. Users can change the criteria or disable the judge.

**Why it matters.** Explanations of why a task failed can be easier to diagnose than a raw trace. Developers tested 13 sessions with three judgments each. Across five sessions with obstacles, caveat reporting rose from 6/15 to 15/15, while success judgments remained at 27/39. The gain was in diagnostic coverage, with no measured increase in task success. Review adds a model call and screenshots are unredacted. It provides no security or independent acceptance guarantee. [Judge changes and sample details](https://github.com/browser-use/browser-use/pull/6403)

## 4. vLLM proposes coordinating prefill admission across MoE DP ranks

**What happened.** [vLLM #67689](https://github.com/vllm-project/vllm/pull/67689) opened on November 15 at 03:41 and remains unmerged. In MoE deployments with prefill interval limits, an overloaded DP rank can admit prefill early. The proposal lets other ranks admit prefill on the next step as well, so they use a synchronized step that has already become longer.

**Why it matters.** This policy accounts for a system bottleneck that individual rank queue times miss, while shifting some cost to lightly loaded ranks. In the [author's modified v0.32.0 replay](https://github.com/vllm-project/vllm/issues/67688) of long-context bursts on four B300s, prefill throughput rose 22% and median TTFT for cold requests fell from 9.8 to 6.0 seconds. Under sustained skew, median single-stream decode speed on the lightly loaded rank roughly halved and aggregate generation throughput fell about 15%. These are not end-to-end results for the port to current main, and they do not justify enabling the policy unconditionally.
