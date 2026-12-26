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
permalink: /en/2026/11/15/ai-daily-moe-padding-agent-judge/
translated_on: '2026-12-26'
source_sha256: 5fb851c1bdae8ba51c49e2e91e7d60bec4515c12c30cb8931dd8fc30f98c8cee
editorial_version: v2
last_modified_at: '2026-12-26'
---


**Coverage ends at 05:30 Beijing time on November 15, 2026, and spans the preceding 24 hours.** This edition covers four items. Two vLLM changes merged into source, a browser agent update shipped and a scheduling proposal remains under review.

## 1. vLLM MoE routing skips padded rows

At 10:18 on November 14, vLLM merged [#66799](https://github.com/vllm-project/vllm/pull/66799) to handle the padded rows introduced by DP alignment and CUDA Graphs. In applicable grouped top-k routing paths, those padded rows now get an invalid expert ID by default, so modular MoE kernels skip them outright.

**Why it matters.** Throughput can improve by avoiding unnecessary work as well as by accelerating matrix multiplication. In the author's paired ShareGPT experiments, GLM-5.3 NVFP4 on DP8+EP gained about 5%–21% throughput, while MiMo-V2.6-Flash on DP4 gained about 5%–7% at several concurrency points. These results apply to specific CUDA kernels and deployments. At the highest concurrency for DeepSeek-V3.2, the overall gain was within observed variation, and one decode segment slowed down. DeepSeek-V4/V4.1's custom router, ROCm AITER and other paths outside this default are unaffected.

## 2. DeepSeek-V4/V4.1 fills DeepGEMM warmup gaps and cuts unused variants

At 10:01 on November 14, vLLM merged [#64827](https://github.com/vllm-project/vllm/pull/64827), moving previously missed DeepGEMM compilation paths—including output-projection einsum and mHC prenorm—into warmup while dropping compiled variants that real model configs never hit.

**Why it matters.** In DP+EP serving, JIT compilation on a live request can stall other ranks. Moving necessary compilation before traffic admission helps scale-out and tail latency. Removing unused variants avoids simply shifting all costs to startup. In the author's GB200 tests, V4.1 prenorm variants fell from 37 to six. Time to readiness fell from 381/390 seconds to 310/320 seconds in two comparisons. Only the DeepGEMM cache was cleared, so these were not fully cold starts. The tests did not cover all speculative-decoding warmup paths.

## 3. Browser Use 1.0.5 adds outcome review by default

**What happened.** At 16:24 on November 14, Browser Use released [1.0.5](https://github.com/browser-use/browser-use/releases/tag/1.0.5). After each run, a judge model now reviews the execution trace, final screenshots, and page state by default, returning completion status, failure causes, and site-specific caveats. Users can change the criteria or disable the judge.

**Why it matters.** Explanations of why a task failed can be easier to diagnose than a raw trace. Developers tested 13 sessions with three judgments each. Across five sessions with obstacles, caveat reporting rose from 6/15 to 15/15, while success judgments remained at 27/39. The gain was in diagnostic coverage, with no measured increase in task success. Review adds a model call and screenshots are unredacted. It provides no security or independent acceptance guarantee. [Judge changes and sample details](https://github.com/browser-use/browser-use/pull/6403)

## 4. vLLM proposes synchronizing prefill admission across MoE DP ranks

At 03:41 on November 15, [vLLM #67689](https://github.com/vllm-project/vllm/pull/67689) opened and remains unmerged. On MoE deployments that enforce prefill interval limits, once an overloaded DP rank admits prefill early, the proposal lets the other ranks admit on the next step too—putting that already-stretched synchronized step to work instead of idling.

**Why it matters.** This policy accounts for a system bottleneck that individual rank queue times miss, while shifting some cost to lightly loaded ranks. In the [author's modified v0.32.0 replay](https://github.com/vllm-project/vllm/issues/67688) of long-context bursts on four B300s, prefill throughput rose 22% and median TTFT for cold requests fell from 9.8 to 6.0 seconds. Under sustained skew, however, median single-stream decode speed on the lightly loaded rank roughly halved, and aggregate generation throughput dropped about 15%. These are not end-to-end results for the port to current main, and they do not justify enabling the policy unconditionally.
