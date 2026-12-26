---
layout: post
permalink: /en/2026/11/26/ai-daily-xing41-transferqueue-kv-budget/
title: "AI Daily: Xing 4.1 Posts Native Weights, TransferQueue Adds a Rust Controller, and GB200 Reruns Its KV Budget"
date: 2026-11-26T05:31:00+08:00
last_modified_at: "2026-12-22"
summary: "Xing4.1-Preview posts native MindSpore weights, TransferQueue adds an optional Rust controller, and InferenceX reruns MiniMax without extra host DRAM. Ascend merges fine-grained TP, Alibaba Cloud Model Studio launches a decision endpoint, and Claude Code adds remote Skills."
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
translated_on: "2026-12-22"
source_sha256: "6d1ec47e754aa27c7f8302fc56617f97b0714c510b2e80ec2d1b64065870cd55"
---

This digest covers public releases and upstream merges from the 24 hours ending at 05:31 Beijing time on November 26, 2026. All timestamps are in Beijing time; entries where a vendor published only a date keep date-level precision. Numbers come from author tests, upstream benchmark logs, and official documentation.

## 1. Xing4.1-Preview posts native MindSpore weights, with a first-token trade-off

At 09:13 on November 25, the official repository pushed its first visible commit carrying model weights. That [pinned revision](https://huggingface.co/XingChen-AGI/Xing4.1-Preview-MindSpore/tree/3cea0634dc6e8509ddb4ab6182245280ba104ebb) contains 128 safetensors shards totaling about 573.19 GB (533.82 GiB), which sets the floor for storage, transfer, and checksum planning. Earlier revisions lacked those shards. Following the November 23 weight announcement, this commit publishes the native-format weight files alone; the optimizer, data, and runtime state needed to resume the original training run remain outside the repository.

A same-day [FlagOS adaptation report](https://flagos.csdn.net/6b064e4040858c2d881db546.html) gives a same-hardware comparison on 8 NVIDIA GPUs running vLLM 0.24.0, W8A8, concurrency 64, and 1K output tokens. As input length moved from 4K to 16K to 32K, output throughput rose 6.8%, 4.1%, and 1.7%, while mean time per output token dropped 8.6%, 18.7%, and 20.9%. Mean time to first token climbed 11.8%, 21.5%, and 6.0%. Steady-state decoding ran noticeably faster, at the cost of slower first-token response, and the throughput gain thinned as context grew. These figures capture whole-stack differences on one box; other adaptations in the report use different frameworks and weight precisions.

Model files, resumable training state, and a deliverable serving stack are three distinct artifacts. When evaluating inference setups, enforce first-token and per-token latency thresholds together before computing useful throughput, MFU, or cost. A single mean or normalized cross-chip chart hides the real trade-off.

## 2. TransferQueue merges a Rust controller; watch metadata tail latency first

[TransferQueue #223](https://github.com/Ascend/TransferQueue/pull/223) merged at 10:44 on November 25. The Rust backend is optional; Python stays the default. The author benchmarked a single host with 128 TCP ZMQ connections, 4,096 active samples, and the controller pinned to 4 physical cores. At an index span of 4,096, closed-loop metadata throughput jumped from 1,917 to 65,819 RPC/s. Keeping active samples fixed and expanding the span to 262,144 dropped Python to 158 RPC/s while Rust held 66,786 RPC/s. Even across a 64x wider index span, the new backend stayed steady around 66k RPC/s.

A separate fixed-arrival-rate run included client queueing. With sparse indices, the highest tested rate holding scheduled-arrival-to-completion P99 ≤25 ms with zero drops, errors, or timeouts inside the confirmation window climbed from 90 to 64,000 RPC/s. Once queueing latency counts, the legacy controller tops out in double digits. This change moves the metadata workload, index layout, and implementation language together and measures the control plane itself; sample throughput, GPU fabric bandwidth, and end-to-end training speed require separate runs. The [latest stable release](https://github.com/Ascend/TransferQueue/releases/tag/v0.1.12) remained v0.1.12, so production adoption still waits on a release cut.

When chasing bottlenecks in high-concurrency rollouts, track three layers independently: control-plane RPC queueing, trajectory data-plane bytes, and samples actually consumed by the learner. Measure how many control requests each useful sample group triggers before turning controller RPC numbers into a system budget.

## 3. InferenceX reruns GB200: flat average throughput, blown-out first-token tail

By 12:45 on November 25, the [rerun job](https://github.com/SemiAnalysisAI/InferenceX/actions/runs/45490780339) completed green, and [recipe revision #5226](https://github.com/SemiAnalysisAI/InferenceX/pull/5226) merged at 12:50. The original disaggregated GB200 Dynamo-SGLang recipe for MiniMax-M3.1-Flash FP4 deployed an extra 600 GB of Mooncake KV storage on an infrastructure node with no inference workers, exceeding the project's resource-accounting rules. After removing that pool, the team reran five disaggregated points. The older figures below are retired from the valid leaderboard and kept here strictly for side-by-side contrast.

Across the five config-matched points, mean QPS slipped 0.46%–2.45%, yet P95 TTFT jumped 12.42%–62.12%. The 2P, concurrency-480 point makes the gap obvious: mean QPS edged from 21.95 down to 21.61, while P95 TTFT leaped from 2.73 to 4.43 seconds. Watching only the average barely registers a blip, yet under a per-configuration P95 TTFT ≤4 s gate that point falls straight over the line (the gate evaluates a configuration percentile, while per-request goodput requires its own accounting). Request arrivals, machines, and system conditions differed across the two runs, so mapping a clean causal curve for DRAM capacity takes a controlled sweep. Meanwhile, [backfill revision #1860](https://github.com/SemiAnalysisAI/InferenceX-app/pull/1860) logs the rerun as an additive backfill, keeping nine unaffected aggregated points valid.

How large an external KV pool is, where it sits, and whether it counts on the bill directly determines which points survive a latency gate. Check the memory boundary in the ledger before comparing disaggregated throughput charts.

## 4. Fine-grained TP for Kimi on Ascend: shard weights over DP, pin KV to the owner

[vLLM-Ascend #21624](https://github.com/vllm-project/vllm-ascend/pull/21624) merged at 21:24 on November 25. The runtime shards selected KDA projection and shared-expert weights across the DP axis while keeping convolution, recurrent state, and attention/KV with the request owner. That trade adds input exchanges, shard reconstruction, and output reductions on every step; routed experts in the tested layout still run on a separate EP64. Kimi's QKV/G and shared-expert paths require native TP, PCP, DCP, and PP set to 1, relying on disaggregated decode graph execution, recomputation scheduling, and the matching offload connector.

Counting tensor and quantization-scale bytes, the author estimates localTP8 shrinks seven target weight groups per card from 64.862 to 8.108 GiB; that memory split covers those seven groups specifically. An earlier revision tested decode on eight A5 hosts (64 NPUs) with equal 33 GiB/card KV budgets, a simulated 128K prefix, and 1,024 output tokens, comparing DP8 TP8 DCP8 against DP64 TP1 localTP8:

| Client concurrency | Mean TPOT, reference → new | Output tok/s, reference → new |
|---:|---:|---:|
| 256 | 27.87→26.14 ms | 8,796→9,140 |
| 512 | 41.83→33.06 ms | 11,262→13,392 |

With a 30 ms mean TPOT gate, concurrency 256 is the only tested point that clears the bar on both setups. Concurrency 512 shaved 8.77 ms and added 2,130 tok/s, yet both runs still sat past the latency limit, so that extra throughput stays outside usable capacity. The run also shifted DP, TP, and DCP together using synthetic speculative acceptance lengths and deterministic routing. EP's standalone share remains tangled inside those changes, and full P→D transfer, real task quality, and larger-scale extrapolation still need live runs.

## 5. Alibaba Cloud Model Studio launches `decision-model` as a dedicated endpoint

On November 25, the Beijing-region [release record](https://help.aliyun.com/en/model-studio/newly-released-models) added `decision-model`. Per the [service specification](https://help.aliyun.com/en/model-studio/decision-model-stable), it targets text and image decisioning, returning classification, yes/no, or scoring probabilities and confidence values in parallel. Outputs follow a fixed decision schema rather than the arbitrary JSON schemas or function calling offered by general generation APIs. The date reflects the Beijing launch; rollout schedules for other regions vary independently.

High-certainty steps like ticket routing and lightweight validation fit this endpoint well, pushing low-confidence and high-risk traffic to downstream reasoning or human review. Before swapping out a general LLM, run the same real decision set side by side to measure confidence calibration, fallback rate, error cost, and end-to-end latency. Returning probability numbers is easy; whether they are calibrated and how much faster the pipeline runs have to be proven on live samples.

## 6. Claude Code adds MCP-hosted Skills, splitting workflow hosting from execution authority

[Claude Code v2.1.332](https://github.com/anthropics/claude-code/releases/tag/v2.1.332) shipped at 09:32 on November 25. It adds beta support for MCP-server-hosted Skills, grouped by server name in the command menu, alongside a new `PreSkillShellCommand` hook to block inline shell instructions while loading skills or commands. [Anthropic's feature note](https://claude.com/fr/resources/articles/skills-over-mcp-tasks-and-more) covers a broader product sweep: Claude's Tasks and Elicitation reached general availability, with file uploads slated for later rollout, while CLI v2.1.332 specifically ships remote Skills and that hook.

Hosting tool workflows on the server saves every client from maintaining duplicate playbooks. Trusting which guidance to load and approving tool calls or external writes stays strictly on the client side. Before rolling this out, test three edge cases explicitly: server version updates, mid-run waits for user input, and state recovery after a permission denial.

## Today's assessment

The sharp takeaway here sits in **resource accounting and acceptance criteria**, which tell you far more than headline multiples. Keep weight ownership separate from request-state ownership, and keep controller RPCs separate from training samples. When reporting serving benchmarks, pair counted DRAM capacity with both average throughput and the points that actually clear latency gates. Pair this with today's [three correctness gates for cache hits]({{ '/en/2026/11/26/ascend-kv-hit-correctness-gates/' | relative_url }}) to catch correctness bugs that throughput-only reviews miss.
