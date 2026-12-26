---
title: "AI Daily: Claude Duet drops its waitlist, and Google speeds up small agent decisions"
date: 2026-12-11T05:34:00+08:00
summary: "Claude Duet opens to more than 150 countries, Google adds low-latency classifiers for agents, and AMD opens orders for its robot developer platform. Three open-source updates distinguish cache capacity, communication time, and the starting line for RL."
section: daily
label: "AI News"
tags: [AI, Agents, Robotics, Low precision, Training]
demo: false
permalink: /en/2026/12/11/ai-daily-claude-duet-adk-kria-fp4/v1/
translated_on: "2026-12-11"
source_sha256: 6a4cbc4089bfc868c0e50c5d7f70c321ea35dcfc9d1ae40a459123c596a6b1cb
sources:
  - title: "Anthropic: Claude Duet drops its waitlist"
    url: "https://claude.com/resources/articles/claude-duet-waitlist-lifted"
  - title: "Google Cloud: Decision models in ADK and benchmark results"
    url: "https://cloud.google.com/blog/topics/developers-practitioners/decision-models-in-adk"
  - title: "AMD: Kria AI Robotics Developer Platform opens for orders"
    url: "https://www.amd.com/en/blogs/2026/order-the-amd-kria-ai-robotics-developer-platform-now.html"
  - title: "SGLang: MXFP4 index-key cache at DCP1"
    url: "https://github.com/sgl-project/sglang/pull/53424"
  - title: "VeOmni: Intra-node BF16 ReduceScatter transport on Ascend"
    url: "https://github.com/ByteDance-Seed/VeOmni/pull/1419"
  - title: "verl: Step 0 controls for Score Centering"
    url: "https://github.com/verl-project/verl/pull/9166"
layout: post
lang: en
version_of: /en/2026/12/11/ai-daily-claude-duet-adk-kria-fp4/
alternate: /2026/12/11/ai-daily-claude-duet-adk-kria-fp4/v1/
---

Verification window: December 10, 05:34 to December 11, 05:34, Beijing time (UTC+8). Where vendors publish only a date, we retain the date shown on the original site. Merge times are converted to Beijing time.

## 1. Claude Duet drops the waitlist and expands access to its proactive work agent

**Anthropic announcement dated December 10.** Duet has left research preview and no longer requires a waitlist. Pro, Max, Ultra, and Team subscribers in more than 150 countries can use it on the web, iOS, Android, and Mac. The European Economic Area, the UK, and Switzerland are still excluded; Enterprise customers can request a private beta. Duet defaults to Claude Opus 5.5, can prepare work proactively from connected email and calendars, and shares plan limits with Claude and Claude Code.

**Why it matters:** A proactive agent may start work without a fresh instruction. Anthropic says the update reduces interruptions before routine work and adds visibility and takeover for the remote browser. A trial should establish which connectors allow reading, drafting, and sending, which actions need a human decision, and what can be audited afterward. The count of supported countries tells you little about those controls in a specific workflow.

## 2. Google ADK gives routing, labeling, and scoring their own decision models

**Google Cloud announcement dated December 10.** The experimental interface in ADK Python 2.16.0 exposes Choice, Binary, and Score questions, with multiple questions about one input supported in one call. Backends include Gemini Decision 1, OpenAI Decisions API, Jev, and a general LLM with structured output for prototyping. Across 265 hand-labeled cases, Google reports **99.4%** average accuracy across tasks for Gemini Decision 1, **205 ms** median latency, and **$0.027 per 1,000 calls**. The three LLM controls ranged from **99.6% to 100%**, **2,813 to 7,239 ms**, and **$0.86 to $4.19**, respectively.

**Why it matters:** When each step picks a queue or tool, skipping free-text generation may be more useful than swapping the main model. The **roughly 14–35×** difference is in median decision latency for this sample, not full-agent speed. Before deployment, measure low-confidence fallback, class-level false acceptance and rejection, and tail latency. Overall accuracy is no substitute for permissions on high-cost actions.

## 3. AMD opens orders for the Kria robotics developer platform

**AMD announcement dated December 10.** The previously announced platform is now available to order. It combines a Ryzen AI Embedded X199, 16-core CPU, integrated GPU with up to 40 compute units, an NPU rated at up to 50 TOPS, and **128 GB of unified LPDDR5X memory**. The carrier adds a Spartan UltraScale+ FPGA, EtherCAT/TSN, CAN-FD, and GMSL camera interfaces. The software stack uses ROCm and ROS 2.

**Why it matters:** A robot has to run inference, take sensor input, and meet control-loop deadlines. This platform puts several kinds of compute in one developer system. Useful acceptance metrics are camera-to-action tail latency, plus jitter, memory contention, and power while vision, inference, and control run concurrently. The 50 TOPS rating does not establish those results.

## 4. SGLang fits a larger Kimi KV pool on MI355X without consistently faster decoding

**December 10 at 13:42, PR #53424 merged.** The MXFP4 path that previously required sharding now supports DCP=1. It compresses **index K**, which DSA uses to select positions in the history, not the main attention KV. On **8×MI355X, Kimi-K3.1-Pro, TP8**, the contributor reports rank 0 target-model KV capacity growing from **1,491,904** to **1,605,056** token slots (**+7.6%**). With the monolithic path off, median inter-token latency stayed at **2.93 ms** for random 4K inputs, 1K outputs, and concurrency 4. At 16K/1K and the same concurrency, output rate was essentially unchanged at **593.5→593.1 tok/s**. HiCache and prefill/decode disaggregation are explicitly unsupported on this DCP1 path.

**Why it matters:** The memory savings primarily buy slots. To establish higher serving capacity, measure the largest admitted load under a fixed tail-latency target, and check long-context quality and time to first token.

## 5. VeOmni sends large Ascend FSDP2 buckets in BF16 and keeps small ones in native FP32

**December 10 at 12:12, PR #1419 merged.** The option is off by default and applies to eligible node-local HCCL shard groups. When enabled, the default cutoff is **64 MiB** of padded FP32 input per rank. Smaller buckets use native FP32 ReduceScatter; larger buckets exchange BF16 shards and accumulate straight into FP32 output. In the contributor's eight-device A3 microbenchmark, the 64 MiB bucket went from **0.489 to 0.378 ms** (about **−23%**). The revised path allocated **64 MiB/rank** less scratch memory than the first BF16 version, but still **64 MiB/rank** more than the native path.

**Why it matters:** A 23% gain for one bucket size is not a whole-step estimate. In the contributor's small randomly initialized four-layer Qwen3-MoE run with EP2 × expert FSDP4, median step time was **0.2% and 4.6%** lower than native in two comparisons; the revised path added about **56 MiB/rank** of incremental peak allocation versus native. For deployment, track dense and expert bucket distributions separately, along with exposed critical-path time, peak allocation per device, and update parity. The node-local tests do not establish multi-node speed or long-run convergence.

## 6. verl adds an RL starting point: same Pass@32, different single-response success

**December 10 at 17:47, PR #9166 merged.** This adds measurements and updates the 32K AIME figure for Score Centering; it does not introduce a training algorithm. The contributor evaluated the same Qwen3-30B-A3B-Base at offline Step 0 on **8×H100**, covering all **90 AIME 2024–2026 problems × 32 samples, or 2,880 trajectories per stack**. FP8_BLOCK W8A8 plus BF16 KV (TP4/EP4) and MXFP4A16 W4A16 plus calibrated FP8 KV (TP4) both reached **37.78% Pass@32** (at least one correct answer). But Mean@32 was **9.27% versus 7.81%** (**267 versus 225** correct responses), and Maj@32 was **18.33% versus 12.59%**.

**Why it matters:** Looking only at whether any of 32 responses was right hides a difference in available correct samples before training starts. Compare each low-precision stack with its own Step 0 and report output lengths and truncations alongside scores. The stacks differ in weight, activation, and KV precision as well as parallelism, so the result cannot isolate FP4 or FP8 KV effects.
