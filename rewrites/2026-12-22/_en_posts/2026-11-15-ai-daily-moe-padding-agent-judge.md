---
title: "AI Daily: MoE Routing Skips Padding, Browser Agents Review Run Outcomes"
date: 2026-11-15T05:30:00+08:00
summary: "vLLM cuts wasted MoE routing work and fills gaps in DeepGEMM warmup. Browser Use adds outcome review by default. A cross-rank prefill proposal weighs time to first token against decode throughput."
last_modified_at: "2026-12-22"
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
translated_on: "2026-12-22"
source_sha256: "566e3e271933dbcdb109f8a7ef278cd091a3e4fdd9165c7f61b835356e3908fd"
---

Over the 24 hours ending at 05:30 Beijing time on November 15, 2026, four items stood out: two vLLM changes merged into source, Browser Use shipped a new release, and a cross-rank scheduling proposal entered review.

## 1. vLLM MoE routing skips padded rows

At 10:18 on November 14, vLLM merged [#66799](https://github.com/vllm-project/vllm/pull/66799) to handle the padded rows introduced by DP alignment and CUDA Graphs. In applicable grouped top-k routing paths, those padded rows now get an invalid expert ID by default, so modular MoE kernels skip them outright.

Higher throughput sometimes comes easier from cutting wasted work than from tuning matrix multiplies. In the author's paired ShareGPT experiments, GLM-5.3 NVFP4 on DP8+EP gained about 5%–21% throughput, while MiMo-V2.6-Flash on DP4 gained about 5%–7% at several concurrency points.

Those numbers come from specific CUDA kernels and deployment setups, and real gains depend heavily on the model and concurrency point. On DeepSeek-V3.2 at peak concurrency, total gains stayed within run-to-run noise and one decode segment actually got slower. DeepSeek-V4/V4.1's custom router and ROCm AITER run on separate paths and stay unchanged. If you serve at high concurrency, benchmark your own traffic after upgrading.

## 2. DeepSeek-V4/V4.1 fills DeepGEMM warmup gaps and cuts unused variants

At 10:01 on November 14, vLLM merged [#64827](https://github.com/vllm-project/vllm/pull/64827), moving previously missed DeepGEMM compilation paths—including output-projection einsum and mHC prenorm—into warmup while dropping compiled variants that real model configs never hit.

In DP+EP serving, a single rank triggering JIT compilation on live traffic can stall the rest of the ranks with it. Shifting required compilation ahead of serving protects tail latency during scale-out, and trimming dead variants keeps startup from absorbing unnecessary time.

In two comparison runs on GB200, V4.1 prenorm variants dropped from 37 to 6, and time to readiness fell from 381/390 seconds to 310/320 seconds—saving 70–71 seconds. Those timings cleared only the DeepGEMM cache while leaving the rest of the environment warm; some speculative-decoding warmup paths remain outside this test sweep.

## 3. Browser Use 1.0.5 adds outcome review by default

At 16:24 on November 14, Browser Use shipped [1.0.5](https://github.com/browser-use/browser-use/releases/tag/1.0.5). After each run, a judge model now reviews the execution trace, final screenshots, and page state by default, returning completion status, failure causes, and site-specific caveats. You can customize the criteria or turn the judge off.

Raw execution traces are painful to debug; having the agent spell out why a run broke is far more practical. Per the [judge changes and sample notes in PR #6403](https://github.com/browser-use/browser-use/pull/6403), developers ran three judgments on each of 13 sessions. Across the five sessions with obstacles, caveat reporting jumped from 6/15 to 15/15, while success judgments across all 39 judgments stayed flat at 27/39. The improvement is in diagnostic coverage; success judgments themselves didn't budge.

Leaving it on carries two real costs: an extra model call per run, and unredacted screenshots sent to the judge. I'd keep it as a debugging aid, while handling security enforcement and independent acceptance checks outside it.

## 4. vLLM proposes synchronizing prefill admission across MoE DP ranks

At 03:41 on November 15, [vLLM #67689](https://github.com/vllm-project/vllm/pull/67689) opened and remains unmerged. On MoE deployments that enforce prefill interval limits, once an overloaded DP rank admits prefill early, the proposal lets the other ranks admit on the next step too—putting that already-stretched synchronized step to work instead of idling.

That policy tracks a system-level bottleneck that per-rank queue times miss, though it pushes the cost onto lightly loaded ranks. In the author's [modified v0.32.0 replay](https://github.com/vllm-project/vllm/issues/67688) of long-context bursts across four B300s, prefill throughput climbed 22% and median cold-request TTFT fell from 9.8 to 6.0 seconds—3.8 seconds faster. Under sustained skew, however, median single-stream decode speed on the lightly loaded rank roughly halved, and aggregate generation throughput dropped about 15%.

Those numbers come from a modified v0.32.0 replay prior to porting the patch to current main. Given that trade-off, I'd gate it for bursty long-context workloads rather than turning it on everywhere by default.
