---
title: "AI Daily: DeepSeek Harness adds code review, and Kimi's B300 runs hit the first-token gate"
permalink: /en/2026/11/23/ai-daily-harness-kimi-serving/
date: 2026-11-23T05:31:00+08:00
summary: "DeepSeek Harness alpha adds a task timeline and code review. Kimi K3.1 Pro's B300 recipe landed on mainline, though high-concurrency first-token latency still needs verification. Also covered: Inkling small-matrix kernels, DFlash2 startup compatibility, MiniMax-H3 video cold starts, and SGLang KV transfers."
last_modified_at: "2026-12-22"
section: daily
label: "AI news"
tags: [DeepSeek, Kimi, B300, vLLM, SGLang, inference performance]
demo: false
sources:
  - title: "DeepSeek Harness 0.2.3-alpha.1 release notes"
    url: "https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.3-alpha.1"
  - title: "vLLM #69264: Kimi B300 disaggregated prefill/decode recipe"
    url: "https://github.com/vllm-project/vllm/pull/69264"
  - title: "vLLM #69168: Inkling small-M matrix kernel"
    url: "https://github.com/vllm-project/vllm/pull/69168"
  - title: "vLLM #68827: DFlash2 anchor-first layout"
    url: "https://github.com/vllm-project/vllm/pull/68827"
  - title: "SGLang #52225: MiniMax-H3 vision tower warmup"
    url: "https://github.com/sgl-project/sglang/pull/52225"
  - title: "SGLang #46460: MooncakeTransport"
    url: "https://github.com/sgl-project/sglang/pull/46460"
translated_on: "2026-12-22"
source_sha256: "fcafa8b1596e336392791f20eaa2174f394536a021aacad0c2766e19362e83c6"
---

This digest covers public preview releases and upstream mainline merges between 05:31 on November 22 and 05:31 on November 23, 2026 (Beijing time). Stable releases and public container images follow on their own schedule.

## 1. DeepSeek Harness moves task blockers and code review into the client

Code review and task state are moving into the runtime instead of cramming waits, blockers, and subtask progress into chat summaries. [DeepSeek Harness alpha.1](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.3-alpha.1), released at 11:19 on November 22, adds an experimental task timeline, a GitHub PR review page, GitLab review and merge, and optional connectors for Linear, Notion, Tencent Docs, Feishu, WeCom, Tencent Meeting, and DingTalk. [Alpha.2](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.3-alpha.2) followed at 19:00 the same day, updating only the Node.js version requirement with no new features.

This release centers on workflow and observability, and it is still an alpha. Before plugging it into a team workflow, test three things: whether you can pinpoint a real blocker, whether task state stays consistent after resuming, and whether review and merge permissions can be separated.

## 2. Kimi K3.1 Pro's B300 recipe lands on mainline; capacity starts with first-token latency

At 00:25 on November 23, [vLLM #69264](https://github.com/vllm-project/vllm/pull/69264) merged a disaggregated Dynamo + vLLM recipe for Kimi K3.1 Pro on B300. It pins the container image and Dynamo version, and switches P/D replica counts and draft-token settings across concurrency tiers.

In the InferenceX author's [completed earlier sweep](https://github.com/SemiAnalysisAI/InferenceX/actions/runs/44931328829), P90 TTFT reached 1.07, 3.84, and 10.72 seconds at 48, 96, and 660 clients. At the peak concurrency point, one in ten requests waited over 10 seconds for its first token. Keep the config shifts in mind when reading the curve: both 48 and 96 used 1P3D, while draft tokens dropped from 5 to 4; 660 moved to a separate 4P5D topology. Concurrency, replica ratios, and draft length all moved together.

[InferenceX #5175](https://github.com/SemiAnalysisAI/InferenceX/pull/5175) then lowered the 4P5D point from 660 to 600 clients. The author separately reported 7.04 seconds, while the matching [new sweep job](https://github.com/SemiAnalysisAI/InferenceX/actions/runs/45060814796/job/137326484028) was still queued and absent from the old sweep. Those 10.72 s and 7.04 s figures sit at 660 and 600 clients respectively, so wait for the queued job to finish before re-checking them. When sizing serving capacity, I would gate on TTFT and TPOT first, then compare useful output against GPU count, tracking input tokens, cache-hit tokens, and generated output tokens separately.

## 3. Inkling-2-Mini: nearly 7x faster on one small matrix kernel, about 7.5% lower end-to-end ITL

Big microbenchmark speedups often shrink to under a millisecond end to end. [vLLM #69168](https://github.com/vllm-project/vllm/pull/69168), merged at 08:09 on November 22, cut the M=8, N=32 short-convolution projection on an RTX 5090 from 13.9 µs to 2.0 µs. A GB10 reviewer also measured the same shape dropping from 15.1 µs to 2.6 µs.

The gain comes from Split-K. A narrow N=32 output fails to expose enough parallel tiles, so splitting K across multiple CTAs that compute FP32 partial sums and merging them in fixed partition order raises GPU parallelism. That locks down only the merge order; bitwise parity with the unsplit path and Tensor Core internal accumulator width lie outside its scope.

End to end, the author benchmarked three bundled changes: this Split-K kernel, loop blend, and merged Q/K/V. On Inkling-2-Mini + DSpark with synthetic load at concurrency 1, two fresh-server runs lowered mean ITL from 10.70 ms to 9.89 / 9.91 ms, roughly a 7.5% drop. GB10 only has kernel-level numbers without a matching end-to-end ITL run. For hardware and stack selection, track hotspot shape distribution, kernel latency, and end-to-end latency on separate ledgers.

## 4. DFlash2 anchor-first drafts now clear the mainline startup path

This change aligns checkpoint artifacts with runtime layout expectations, letting previously rejected models boot on mainline. [vLLM #68827](https://github.com/vllm-project/vllm/pull/68827), merged at 00:07 on November 23, fixes the old path that rejected `sample_from_anchor: true`. The runtime now reads the config to distinguish K queries in anchor-first from K+1 queries in the ordinary layout, using a unified width for KV lookahead and the matching convolution chunks.

On the public Qwen3.8-27B-DFlash2-Exp draft config, the author reported an acceptance length of 6.03 after startup; a separate ordinary-layout draft matched across all 128 comparison outputs. This closes the gap in layout and allocation conventions. For rollout, verify in two steps: first confirm the target checkpoint boots cleanly, then measure verification cost, TPOT, and acceptance length together under the same workload to quantify decode gains.

## 5. MiniMax-H3 shifts first-request compilation time into startup

Between 02:37 and 02:39 on November 23, SGLang merged three MiniMax-H3 changes aimed at cold starts and deployment density. The main trade-off is a longer boot in exchange for a steadier first request.

[Vision tower warmup #52225](https://github.com/sgl-project/sglang/pull/52225) moves part of cuDNN JIT compilation ahead of readiness. In a single run on two B300s with encoder TP2 and an empty compile cache, the text-encoding phase of the first 16:9 keyframe request fell from 7.182 s to 2.676 s, saving about 4.5 s. The trade-off is roughly 14.5 s of extra time for FL2VA to go from process start to healthy (190.38 → 204.85 s). That 4.5 s win lands specifically in text encoding. Alongside it, [Triton change #52224](https://github.com/sgl-project/sglang/pull/52224) cuts shape-triggered recompilations, though a new top-k bucket still compiles on the fly.

[Dual-partition deployment #52023](https://github.com/sgl-project/sglang/pull/52023) lets FL2VA and Ref2VA share one text encoder and two VAEs inside a single service. Each DiT still needs roughly 61.73 GiB of weights, which may swap as requests switch when VRAM gets tight. For launch sign-off, track three metrics together: startup-to-healthy time, stage-by-stage first-request latency, and weight-switch frequency under mixed traffic.

## 6. SGLang extracts MooncakeTransport to trim CPU planning cost on fine-grained KV

[SGLang #46460](https://github.com/sgl-project/sglang/pull/46460), merged at 17:43 on November 22, moves Mooncake buffer registration, plan execution, and lifecycle management into a common Transport interface while leaving the wire protocol and format unchanged.

When KV is fragmented into tiny chunks, the bottleneck often hits host-side page-table preparation and registration lifetime first. In an early CPU mock taken before the final rebase, median transfer-plan time dropped from 46 ms to 10 ms at 72 layers and 2,048 page groups per layer, cutting 36 ms of host overhead; with only 16 groups per layer, it ticked up from 0.28 ms to 0.33 ms. A Qwen3-8B 1P1D run on two H100s held essentially flat throughput, with high concurrency at 8.90 → 8.90 req/s. Those numbers come from a pre-rebase revision covering a CPU mock and dual H100s; Ascend end-to-end behavior still needs a separate run. In real transfer-path load tests, watch fragmentation, planning latency, TTFT, and post-failure buffer reclamation together.

Related reading: [Two vLLM prefix-cache fixes]({{ '/en/2026/11/23/vllm-kv-contiguous-prefix-offload/' | relative_url }}). That piece tackles a different path: KV already written to CPU or disk can still fail to assemble into a contiguous prefix on the next request.
