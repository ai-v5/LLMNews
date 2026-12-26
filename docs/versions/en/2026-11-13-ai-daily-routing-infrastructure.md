---
title: "AI Daily: NVIDIA Leadership Transition, a Manufacturing Plugin and Inference Cache Optimizations"
date: 2026-11-13T05:39:02+08:00
summary: "NVIDIA announces an interim CEO and Claude adds a manufacturing plugin. SGLang proposes FP8 KV context parallelism and session routing. A vLLM-Ascend report illustrates the difference between diagnosing a possible cause and verifying a performance fix."
section: daily
label: "AI Daily"
tags: ["Industry", "Agents", "Inference systems", "Ascend", "Open source"]
demo: false
sources:
  - title: "Anthropic manufacturing plugin"
    url: "https://github.com/anthropics/claude-plugins-official/commit/e0ab6e51219eef74e417a0e1d89e5d53e5e763d4"
  - title: "NVIDIA CEO transition"
    url: "https://nvidianews.nvidia.com/news/nvidia-announces-ceo-transition"
  - title: "SGLang FP8 KV PCP"
    url: "https://github.com/sgl-project/sglang/pull/50096"
  - title: "SGLang FP8 KV DCP"
    url: "https://github.com/sgl-project/sglang/pull/50097"
  - title: "vLLM-Ascend ACLNN host overhead"
    url: "https://github.com/vllm-project/vllm-ascend/issues/21741"
  - title: "SGLang session routing"
    url: "https://github.com/sgl-project/sglang/pull/50180"
permalink: /en/2026/11/13/ai-daily-routing-infrastructure/v1/
translated_on: "2026-12-03"
source_sha256: 02f176334e035bdb0a0228507289c90505ea52abd4e29aa8092f7ba94f5c1988
layout: post
lang: en
version_of: /en/2026/11/13/ai-daily-routing-infrastructure/
alternate: /2026/11/13/ai-daily-routing-infrastructure/v1/
---

This edition covers **05:39 Beijing time on November 12, 2026, through 05:39 on November 13**. Information and development status are current through the end of the window. Five public events span industry applications, agents and inference systems. We omitted older launches included merely to fill categories. Development proposals below have not shipped as features. Performance figures come from their authors, without hardware replication by this publication.

## 1. NVIDIA announces a leadership transition. Roadmap continuity remains to be verified

**Facts.** [NVIDIA's board](https://nvidianews.nvidia.com/news/nvidia-announces-ceo-transition) said Jensen Huang resigned as president, CEO and director, effective immediately. CFO Colette Kress became interim CEO while retaining her existing role, and Harvey C. Jones became board chair. The board began a search for a permanent CEO and said it expected continuity in operations, customer commitments and the product roadmap. The company still planned to report quarterly results on November 17.

**Publication time.** The company's [original GlobeNewswire release](https://www.globenewswire.com/de/news-release/2026/11/12/3401635/0/en/nvidia-announces-ceo-transition.html) gives **November 12 at 08:48 ET, or 13:48 UTC and 21:48 Beijing time**, matching the date and appointments on NVIDIA's news page.

**Why it matters.** AI infrastructure buyers and system planners can check product deliveries, software support and roadmap commitments as evidence emerges. A personnel change alone does not indicate a delay to a particular generation of hardware. The board expressed an expectation, which does not guarantee every future delivery. We draw no inference about reasons absent from the announcement.

## 2. Claude's manufacturing plugin focuses on factory knowledge work

**Facts.** Anthropic's official plugin repository [added version 1.0.0 of `claude-for-manufacturing`](https://github.com/anthropics/claude-plugins-official/commit/e0ab6e51219eef74e417a0e1d89e5d53e5e763d4). It contains 17 skills covering RFQ quoting, nonconformance records and corrective action, troubleshooting and daily production reports. Its main purpose is to organize existing documents and system data into knowledge-work processes. It does not directly control equipment.

**Publication time.** The addition was committed on **November 12 at 06:06:30 UTC, or 14:06:30 Beijing time**. This is the repository date. A later product webinar is a separate event.

**Why it matters.** Industry plugins focus general-purpose agents on workflows with identifiable inputs, steps and deliverables. The [version's README](https://github.com/anthropics/claude-plugins-official/blob/e0ab6e51219eef74e417a0e1d89e5d53e5e763d4/plugins/claude-for-manufacturing/README.md) calls this a reference implementation, provided as is without active maintenance or monitoring. Business writes and sends require user approval. An official repository listing gives no production-control reliability guarantee. We did not validate the connectors, factory data quality or safety.

## 3. SGLang advances FP8 KV context parallelism on Ascend 950

**Facts.** [PR #50096](https://github.com/sgl-project/sglang/pull/50096) connects packed FP8 KV indexing and attention to GLM-5.2 DSA prefill context parallelism on Ascend 950. [PR #50097](https://github.com/sgl-project/sglang/pull/50097) extends decode context parallelism and depends on the former plus a separate NPU operator. Each rank returns local softmax statistics for the existing cross-rank LSE merge, avoiding direct addition of locally normalized results.

**Time and status.** The PRs were created on **November 12 at 11:34:57 and 11:35:19 UTC**, or **19:34:57 and 19:35:19 Beijing time**. Both remained open and unmerged at verification, at heads `1eb151f` and `517bb1e`. DCP's [Base CI](https://github.com/sgl-project/sglang/actions/runs/43239194987) failed at a rate-limit gate for lower-permission contributors. Later build and test jobs were skipped. This neither records an NPU algorithm test failure nor verifies the hardware path.

**Why it matters.** KV quantization affects indexing, paging metadata, speculative verification and cross-device normalization as well as storage. At batch 1, 64k input and 32 output tokens with DCP2, the author reports 130.106 ms with BF16 KV and 122.911 ms with C8 KV. These timings apply only to that setting and do not establish a serving throughput gain. The PCP table cites a combined branch, so its results cannot be attributed directly to the current split commit. Deployment still needs precision, operator version and workload coverage checks.

## 4. vLLM-Ascend reports host overhead and a suspected mechanism. A fix remains unverified

**Facts.** [Issue #21741](https://github.com/vllm-project/vllm-ascend/issues/21741) reports more host workspace/tiling work for Qwen3.6 with Model Runner V2, speculative decoding and ACL Graph, while NPU kernel time did not deteriorate correspondingly. Across six paired tests at 2,048 tokens and batch 4, the author reports a mean relative difference of **2.59% slower** for MRV2, with roughly 4–5% variation in individual runs.

**Time and status.** The issue was opened on **November 12 at 14:14:46 UTC, or 22:14:46 Beijing time**. [PR #21748](https://github.com/vllm-project/vllm-ascend/pull/21748), opened two minutes later, adds `ACLNN_CACHE_LIMIT` documentation, a startup hint and tests. It remained unmerged at head `2756c27` when checked. No fix had shipped.

**Why it matters.** The author saw the descriptor cache approach its default limit, but a small A/B comparison raising the limit from 10,000 to 100,000 did not establish a benefit. The PR therefore offers a diagnostic hint and leaves the value alone. Performance modeling should measure host dispatch, device execution and end-to-end queuing separately. A nearly full cache is insufficient to establish the cause of the regression or assign a separate long-context regression to it.

## 5. SGLang proposes keeping sessions on a DP rank to reuse cache across turns

**Facts.** [PR #50180](https://github.com/sgl-project/sglang/pull/50180) introduces DP affinity by session routing key. An existing key preferentially returns to its original rank, while a new key or stale mapping selects a rank by request load. It addresses independent prefix caches on ranks in one engine. It neither adds model capability nor automatically migrates KV.

**Time and status.** The PR opened on **November 12 at 20:33:15 UTC, or November 13 at 04:33:15 Beijing time**. At verification it was unmerged at head `419c827`. A label gate had not been satisfied and subsequent tests were skipped, so the feature had not passed CI.

**Why it matters.** In one experiment with four H200s and 64 eight-turn sessions, the author reported that the fraction of tokens hitting cache in turns 2–8 rose from 54.1% to 83.6%, and total runtime fell from 43.8 to 34.5 seconds. Fixed routing may also amplify load imbalance. A higher hit rate cannot guarantee lower tail latency for each user. For routing boundaries, parameters and limitations see [today's analysis of SGLang's sticky DP routing proposal]({{ '/en/2026/11/13/sglang-session-routing-cache/' | relative_url }}).

## Editorial note

This edition distinguishes company announcements, code proposals, author tests and our analysis. PR status reflects the reporting cutoff. Historical tests, the latest head, completed CI and a released version constitute distinct evidence.
