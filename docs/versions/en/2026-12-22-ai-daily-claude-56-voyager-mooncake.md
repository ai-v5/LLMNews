---
title: "AI Daily: Claude 5.6 launches and GPT-Ada enters partner preview"
date: 2026-12-22T05:30:00+08:00
summary: "Claude keeps base prices, Voyager shows chip and serving experiments, and Mooncake and verl update metadata and training paths."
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
permalink: /en/2026/12/22/ai-daily-claude-56-voyager-mooncake/v1/
translated_on: "2026-12-22"
source_sha256: c40528348d9ba105deaf250464048270397cca5c1a878f5f5a5b37204d1aca5f
layout: post
lang: en
version_of: /en/2026/12/22/ai-daily-claude-56-voyager-mooncake/
alternate: /2026/12/22/ai-daily-claude-56-voyager-mooncake/v1/
---

Coverage: December 21 05:30 to December 22 05:30, Beijing time. Vendor date labels are retained where no time is given. Benchmark figures come from original reports or PRs, not independent reproduction.

## 1. Claude Opus 5.6 and Sonnet 5.6 are generally available

**Official release date: December 21.** The [Claude changelog](https://claude.com/changelog?stage=ga) announces both models. The [API specifications](https://platform.claude.com/docs/en/models/overview) list a 1M context, 128K maximum output, default medium effort and always-on adaptive thinking for each. Base prices per million input/output tokens remain **$4/$20** for Opus and **$2/$10** for Sonnet, unchanged from their respective 5.5 versions. An unchanged token rate is not an unchanged task bill. Hold effort fixed when measuring output lengths, verified success, and tool costs. Teams that use zero data retention should check the Opus requirements before migrating.

## 2. Voyager starts with partner access to GPT-Ada

**Official release date: December 21.** [OpenAI Voyager](https://openai.com/index/voyager/) lets participating companies and research organizations use GPT-Ada; it is not a generally available API release. One case optimized Kimi K3.1-Pro with AgentX 1.0 on systems including GB300 NVL72 and MI355X. OpenAI says benchmarks validated by SemiAnalysis imply a modeled hardware bill for the same traffic could drop from **$100M to as little as $28M**, depending on target generation speed. That is not a procurement invoice or a universal 72% saving. In a separate RV64GC design exercise, passing GPT-Ada designs averaged **5.0×** the reference core's estimated throughput, derived from simulated IPC and estimated frequency, not measured silicon.

## 3. Mooncake spreads TCP metadata RPCs across connections

**Merged December 21, 13:38 Beijing time.** [Mooncake #6678](https://github.com/kvcache-ai/Mooncake/pull/6678) allocates MasterClient TCP connections lazily, up to 512, and avoids pipelining multiple in-flight RPCs on one connection. With the same Master and three repeats per trace profile, contributor median throughput went **126.1k→165.2k** and **61.8k→91.9k ops/s**; corresponding Get P99 fell **5.16→3.40** and **11.91→9.22 ms**. This is metadata, not KV movement, RDMA, SSD bandwidth or production time to first token. Track active connections, server queueing and Get tails together.

## 4. verl speeds up multi-label cross-entropy, with shape-dependent gains

**Merged December 21, 18:49 Beijing time.** [verl #9403](https://github.com/verl-project/verl/pull/9403) refactors multi-label linear cross-entropy on CUDA and Ascend. On 950PR with TileLang/BF16, vocabulary 37,984 and K=257, contributor forward-plus-backward time went **25.23→2.38 ms** at 2,048×1,024 and **117.51→39.95 ms** at 8,192×5,120. A different large K=1 shape in the same table gained only about 1.01×. These are loss-kernel results, not training-step or MFU numbers. For multi-candidate distillation, measure how often real K, token count, and vocabulary shards hit the faster shapes before extrapolating.

## 5. verl can replay rollout expert routes in its FSDPTurbo actor

**Merged December 21, 11:04 Beijing time.** [verl #9102](https://github.com/verl-project/verl/pull/9102) adds R3: the actor uses expert choices recorded during rollout instead of selecting routes anew, and FSDPTurbo handles interception, fallback and recomputation snapshots. The author reports **five CPU tests passing**, including forward and backward with unmodified Hugging Face Qwen3 MoE. That verifies a route-metadata path, not accelerator or long-context cluster validation, convergence, throughput, or policy equivalence.
