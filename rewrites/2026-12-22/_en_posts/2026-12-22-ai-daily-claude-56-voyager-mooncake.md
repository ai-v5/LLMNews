---
title: "AI Daily: Claude 5.6 launches, GPT-Ada opens to partners"
date: 2026-12-22T05:30:00+08:00
summary: "Opus and Sonnet 5.6 keep their prices; Voyager shows GPT-Ada on chip design and serving-cost optimization. Plus Mooncake metadata tail latency, verl multi-label cross-entropy and MoE routing replay."
last_modified_at: "2026-12-22"
section: daily
label: "AI News"
tags: [Models, Inference, Training, Claude, Mooncake]
demo: false
sources:
  - title: "Claude release notes"
    url: "https://claude.com/changelog?stage=ga"
  - title: "Claude model specifications"
    url: "https://platform.claude.com/docs/en/models/overview"
  - title: "OpenAI Voyager"
    url: "https://openai.com/index/voyager/"
  - title: "Mooncake #6678"
    url: "https://github.com/kvcache-ai/Mooncake/pull/6678"
  - title: "verl #9403"
    url: "https://github.com/verl-project/verl/pull/9403"
  - title: "verl #9102"
    url: "https://github.com/verl-project/verl/pull/9102"
permalink: /en/2026/12/22/ai-daily-claude-56-voyager-mooncake/
translated_on: "2026-12-22"
source_sha256: "58c23704c062a44267a94acce8fdba982bf3e09adb08460815e1d9a3022931f8"
---

This issue covers December 21, 05:30 to December 22, 05:30 Beijing time. Vendor announcements that give only a date are listed under that date.

## 1. Claude Opus 5.6 and Sonnet 5.6 are generally available

**December 21.** The [Claude changelog](https://claude.com/changelog?stage=ga) announces both models. Per the [API specifications](https://platform.claude.com/docs/en/models/overview), each has a 1M context window and 128K max output, defaults to medium effort, and keeps adaptive thinking on. Prices carry over from 5.5: per million input/output tokens, Opus is **$4 / $20** and Sonnet **$2 / $10**. Unchanged unit prices can still mean a different bill per task, so when migrating, pin effort and compare output length, verifiable success rate and tool-call count. Teams on zero data retention should confirm Opus eligibility and configuration first.

## 2. Voyager puts GPT-Ada in partners' hands first

**December 21.** [OpenAI Voyager](https://openai.com/index/voyager/) opens GPT-Ada to participating companies and research institutions, with no public API yet. One published case uses AgentX 1.0 to optimize Kimi K3.1-Pro deployment across configurations such as GB300 NVL72 and MI355X: under a same-traffic hardware cost scenario, depending on target generation speed, **a $100 million cost can drop as low as $28 million**, with benchmarks validated by SemiAnalysis. Another case is RV64GC chip design, where verified GPT-Ada designs average an estimated **5.0×** the reference core's throughput, based on simulated IPC and estimated frequency.

## 3. Mooncake: TCP metadata requests stop crowding one connection

**Merged 13:38 on the 21st.** [Mooncake #6678](https://github.com/kvcache-ai/Mooncake/pull/6678) lets in-flight RPCs on the TCP MasterClient path take connections on demand (pool capped at 512) instead of contending for one. With the Master fixed and two traces run three times each, median throughput rises from **126.1k to 165.2k** and **61.8k to 91.9k ops/s**, while Get P99 falls from **5.16 to 3.40 ms** and **11.91 to 9.22 ms**. The change touches only the Master metadata plane; KV data movement is unaffected. When load testing, watch active connections, server queue depth and Get tail latency together to see where the bottleneck moves.

## 4. verl: multi-label cross-entropy rewrite, gains depend on shape

**Merged 18:49 on the 21st.** [verl #9403](https://github.com/verl-project/verl/pull/9403) rewrites multi-label linear cross-entropy for CUDA and Ascend. On 950PR with TileLang/BF16, a 37,984-token vocabulary and K=257, forward plus backward drops from **25.23 to 2.38 ms** at 2,048×1,024 and from **117.51 to 39.95 ms** at 8,192×5,120; a large K=1 shape in the same table gains only about 1.01×. In other words, more candidates mean bigger gains. For multi-candidate distillation, first estimate this loss's share of a full step from your real K, token count and vocabulary sharding, then decide whether switching is worth it.

## 5. verl: FSDPTurbo actor replays rollout expert routing

**Merged 11:04 on the 21st.** [verl #9102](https://github.com/verl-project/verl/pull/9102) connects R3 to the FSDPTurbo actor: training reuses the expert choices recorded during rollout instead of re-routing, while interception, fallback and snapshot recomputation are handled by FSDPTurbo's execution plan. The author reports **all 5 CPU tests passing**, including forward and backward on stock Hugging Face Qwen3 MoE. What's wired up so far is the routing-metadata path; accelerator and cluster-scale RL runs come next.
