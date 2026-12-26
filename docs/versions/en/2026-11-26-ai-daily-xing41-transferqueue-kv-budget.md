---
layout: post
permalink: /en/2026/11/26/ai-daily-xing41-transferqueue-kv-budget/v1/
title: "AI Daily: Xing 4.1 Adds Native Weights, TransferQueue Changes Its Control Plane, and a GB200 Benchmark Revisits KV Capacity"
date: 2026-11-26T05:31:00+08:00
last_modified_at: "2026-11-26"
summary: "Xing4.1-Preview adds native MindSpore weights. TransferQueue merges an optional Rust controller. InferenceX retests MiniMax without extra host DRAM. Ascend explores fine-grained TP, Alibaba Cloud adds a decision model, and Claude Code gains remote Skills."
section: daily
label: "AI news"
tags: ["Xing", "Ascend", "TransferQueue", "GB200", "KV cache", "Agents"]
demo: false
sources:
  - title: "Xing4.1-Preview: Native MindSpore weight commit"
    url: "https://huggingface.co/XingChen-AGI/Xing4.1-Preview-MindSpore/tree/3cea0634dc6e8509ddb4ab6182245280ba104ebb"
  - title: "FlagOS: Multi-chip adaptation of Xing4.1-Preview"
    url: "https://flagos.csdn.net/6b064e4040858c2d881db546.html"
  - title: "TransferQueue #223: Optional Rust controller"
    url: "https://github.com/Ascend/TransferQueue/pull/223"
  - title: "InferenceX #5226: Removing extra DRAM and rerunning the benchmark"
    url: "https://github.com/SemiAnalysisAI/InferenceX/pull/5226"
  - title: "vLLM-Ascend #21624: Fine-grained TP for Kimi"
    url: "https://github.com/vllm-project/vllm-ascend/pull/21624"
  - title: "Alibaba Cloud Model Studio: November 25 model release record for Beijing"
    url: "https://help.aliyun.com/en/model-studio/newly-released-models"
  - title: "Claude Code v2.1.332 release notes"
    url: "https://github.com/anthropics/claude-code/releases/tag/v2.1.332"
translated_on: "2026-12-03"
source_sha256: 3a42e6fd533c78fcbf7ae6abb287997277e5d79c05c369260479f373e4f6e493
lang: en
version_of: /en/2026/11/26/ai-daily-xing41-transferqueue-kv-budget/
alternate: /2026/11/26/ai-daily-xing41-transferqueue-kv-budget/v1/
---

Verification closed at **05:31 Beijing time on November 26, 2026**, covering public releases and upstream merges over the preceding 24 hours. All times below are Beijing time. We give no precise time where a vendor supplies only a date. An upstream merge does not establish inclusion in a stable package. Author tests and benchmark records are separate from measurements by this publication.

## 1. Xing4.1-Preview gains native MindSpore weights, with a first-token trade-off in adaptation tests

**At 09:13 on November 25, the official model repository showed its first visible commit containing weights.** The [pinned revision](https://huggingface.co/XingChen-AGI/Xing4.1-Preview-MindSpore/tree/3cea0634dc6e8509ddb4ab6182245280ba104ebb) lists **128 safetensors shards totaling about 573.19 GB (533.82 GiB)**. Earlier visible revisions lacked those shards. The development is the availability of native-format files after the November 23 weight announcement. It does not establish simultaneous publication of all optimizer, data, and runtime state required to resume the original training run.

A same-day [FlagOS adaptation report](https://flagos.csdn.net/6b064e4040858c2d881db546.html) gives one comparable example. On the same eight NVIDIA GPUs, vLLM 0.24.0, W8A8, concurrency 64, and 1K output, with inputs of 4K/16K/32K, reported output throughput improved **6.8%/4.1%/1.7%** and mean time per output token fell **8.6%/18.7%/20.9%**. Mean time to first token rose **11.8%/21.5%/6.0%**. This compares complete stacks on the same hardware and does not isolate one fused operator. Other adaptations also use different frameworks and weight precision.

**Why it matters.** Model files, resumable training state, and a deliverable inference service are three different artifacts. Serving evaluations should enforce both first-token and per-token latency thresholds. An isolated mean or a normalized cross-chip chart cannot by itself establish useful throughput, MFU, or cost.

## 2. TransferQueue merges a Rust controller: start with metadata tail latency on the same queue

**[TransferQueue #223](https://github.com/Ascend/TransferQueue/pull/223) merged at 10:44 on November 25.** The new backend is optional. Python remains the default. The author used one host, 128 TCP ZMQ connections, 4,096 active samples, and a controller pinned to 4 physical cores. With an index span of 4,096, closed-loop metadata request rate rose from **1,917 to 65,819 RPC/s**. With a span of 262,144 and the same active sample count, it rose from **158 to 66,786 RPC/s**.

A separate fixed-arrival-rate test included client queueing. With sparse indices, the highest tested rate meeting **scheduled-arrival-to-completion P99 ≤25 ms** with no drops, errors, or timeouts in the confirmation window rose from **90 to 64,000 RPC/s**. This combines a particular metadata workload with changes to indexing and implementation. The gain cannot all be attributed to Rust or equated with sample throughput, GPU communication bandwidth, or training speedup. At verification, the [latest stable release](https://github.com/Ascend/TransferQueue/releases/tag/v0.1.12) was still v0.1.12.

**Why it matters.** For high-concurrency rollouts, measure control-plane RPC queueing, trajectory data-plane bytes, and samples actually consumed by the learner separately. To translate controller capacity into a system budget, measure requests per useful sample group.

## 3. InferenceX retests GB200: little change in average throughput, a longer first-token tail

**By 12:45 on November 25 the [rerun](https://github.com/SemiAnalysisAI/InferenceX/actions/runs/45490780339) was marked successful. At 12:50 [recipe revision #5226](https://github.com/SemiAnalysisAI/InferenceX/pull/5226) merged.** The original disaggregated GB200 Dynamo-SGLang recipe for MiniMax-M3.1-Flash FP4 placed an extra **600 GB** of Mooncake KV storage on an infrastructure node without inference workers. This fell outside the project’s resource-accounting rules. Five disaggregated points were rerun. The old figures below are illustrative comparisons and are no longer valid benchmark results.

Across five configuration-matched points, mean QPS fell **0.46%–2.45%** and P95 TTFT rose **12.42%–62.12%**. For example, with 2P and concurrency 480, average QPS went from **21.95 to 21.61** and P95 TTFT from **2.73 to 4.43 seconds**. The recipe difference is documented, but request arrivals, machines, and system conditions may not match in every respect. These differences do not establish a causal curve for DRAM capacity. [Backfill revision #1860](https://github.com/SemiAnalysisAI/InferenceX-app/pull/1860) marks the rerun as an additive backfill, preserving nine unaffected aggregated points. Those remain valid.

**Why it matters.** External KV capacity, placement, and whether the capacity is charged to the benchmark can change which points meet a latency threshold. With **per-configuration P95 TTFT ≤4 seconds**, the 2P concurrency-480 point passed in the old record and failed on rerun. That verdict concerns a configuration percentile. It does not measure per-request goodput.

## 4. Fine-grained TP for Kimi on Ascend: weights share the DP axis while KV stays with the request owner

**[vLLM-Ascend #21624](https://github.com/vllm-project/vllm-ascend/pull/21624) merged at 21:24 on November 25.** The runtime can distribute selected KDA projection and shared-expert weights, among others, along the DP axis. Convolution, recurrent state, attention, and KV stay with the request owner. This requires exchanging inputs, reconstructing projection shards, and reducing outputs. Routed experts in the tested layout still use separate EP64. Kimi’s QKV/G and shared-expert paths require native TP/PCP/DCP/PP all equal to 1. They depend on disaggregated decode graph execution, recomputation scheduling, and the corresponding offload connector.

Using tensor and quantization-scale sizes, the author calculates that localTP8 reduces seven target weight groups per card from **64.862 to 8.108 GiB**. That is the sharding of those weights, not an eightfold reduction for the whole model. An early revision tested decode on eight A5 machines, 64 NPUs, equal **33 GiB/card** KV budgets, a simulated 128K prefix, and 1,024 output tokens. The reference was DP8 TP8 DCP8, and the new configuration was DP64 TP1 localTP8:

| Client concurrency | Mean TPOT, reference → new | Output tok/s, reference → new |
|---:|---:|---:|
| 256 | 27.87→26.14 ms | 8,796→9,140 |
| 512 | 41.83→33.06 ms | 11,262→13,392 |

**Why it matters.** At a **30 ms mean TPOT** threshold, only concurrency 256 of the two listed points passed for both groups. The throughput difference at 512 is not capacity that meets the threshold. DP/TP/DCP changed together. The test used synthetic speculative acceptance lengths and deterministic routing. It did not verify complete P→D transfer or real task quality. The difference cannot be assigned to EP or extrapolated directly.

## 5. Alibaba Cloud Model Studio adds a dedicated endpoint for classification, yes/no decisions, and scoring

**On November 25, the Beijing-region [release record](https://help.aliyun.com/en/model-studio/newly-released-models) added `decision-model`.** The [service specification](https://help.aliyun.com/en/model-studio/decision-model-stable) describes a dedicated text or image decision interface that can return classification, yes/no, or scoring probabilities and confidence information in parallel. The outputs are specialized structured results. The endpoint does not support arbitrary JSON schemas as a general generation API might, or function calling. The regional release date does not establish simultaneous availability elsewhere.

**Why it matters.** Ticket routing and lightweight checks could use a fixed decision endpoint, leaving low-confidence and high-risk cases for further reasoning or human review. Before replacing a general LLM, check confidence calibration, fallback rate, and error costs on the same real decisions. Producing probabilities does not establish calibration, and there is no matched end-to-end speedup evidence.

## 6. Claude Code brings MCP-hosted Skills to the CLI while separating guidance from authorization

**[Claude Code v2.1.332](https://github.com/anthropics/claude-code/releases/tag/v2.1.332) was released at 09:32 on November 25.** It adds MCP-server-hosted Skills in beta, distinguished by server name in the command menu. A new `PreSkillShellCommand` hook can deny inline shell instructions during skill or command loading. [Anthropic’s feature note](https://claude.com/fr/resources/articles/skills-over-mcp-tasks-and-more) distinguishes general availability of Claude’s Tasks and Elicitation from a later file-upload rollout. These are not all newly available features of this CLI version.

**Why it matters.** Servers can now supply workflows for using tools. Clients must still decide which guidance to trust and which calls and external writes to authorize. Server-hosted workflows can reduce duplicate maintenance across clients, but hosting does not grant execution authority. Engineers should also test server version changes, waits for user input during a run, and recovery after permission denial.

## Today’s assessment

The most consequential details concern **resource accounting and acceptance criteria**. Distinguish weight ownership from request-state ownership and controller RPCs from training samples. Report counted DRAM capacity, average throughput, and points meeting latency thresholds together. See also today’s [three correctness gates for cache hits]({{ '/en/2026/11/26/ascend-kv-hit-correctness-gates/' | relative_url }}) for the correctness checks a throughput-only view can miss.
