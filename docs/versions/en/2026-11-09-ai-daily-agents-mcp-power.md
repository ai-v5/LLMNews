---
title: "Daily AI News | Desktop Agents, MCP Connections, and Power Procurement"
permalink: /en/2026/11/09/ai-daily-agents-mcp-power/v1/
date: 2026-11-09T05:31:00+08:00
summary: "Open WebUI introduces a desktop companion, Activepieces updates MCP connections, LiteLLM and llama.cpp fix serving paths, and the FT reports a power equipment deal."
section: daily
label: "Daily AI News"
tags: [agents, open source, inference systems, data centers]
demo: false
sources:
  - title: "Open WebUI v0.13.2 patch"
    url: "https://github.com/open-webui/open-webui/releases/tag/v0.13.2"
  - title: "Open WebUI v0.13.1"
    url: "https://github.com/open-webui/open-webui/releases/tag/v0.13.1"
  - title: "Activepieces 0.93.0"
    url: "https://github.com/activepieces/activepieces/releases/tag/0.93.0"
  - title: "LiteLLM v1.108.3 LTS"
    url: "https://github.com/BerriAI/litellm/releases/tag/v1.108.3"
  - title: "llama.cpp b12208"
    url: "https://github.com/ggml-org/llama.cpp/releases/tag/b12208"
  - title: "Financial Times report on Anthropic's generation equipment deal"
    url: "https://www.ft.com/content/41bf5c6a-9735-4f1a-a8e3-2bcccad58ba0"
  - title: "Piper Sandler transaction record for OnePWR"
    url: "https://www.pipersandler.com/investment-banking-transactions/onepwr-solutions-20260901"
translated_on: "2026-12-03"
source_sha256: 961ad9c8add118c36eba8191e05f0aa1269c09888aebdb331c78d5ebc9342720
layout: post
lang: en
version_of: /en/2026/11/09/ai-daily-agents-mcp-power/
alternate: /2026/11/09/ai-daily-agents-mcp-power/v1/
---

This issue covers **November 8, 2026 at 05:31 through November 9 at 05:31 Beijing time**, with information current to the end of the window. We checked models, agents, chips and inference systems, open source, and industry applications. Five items offered a verifiable development. GitHub release times use the linked APIs' `published_at`, separate from commits and tags.

## 1. LiteLLM 1.108.3 LTS fixes large MCP returns and duplicate moderation

**Facts.** The [official release notes](https://github.com/BerriAI/litellm/releases/tag/v1.108.3) list three fixes: MCP results over 1 MiB could end an SSE stream early, model-level `post_call` guardrails checked the same response twice and duplicated moderation-provider calls, and Bedrock deployments errored when `api_base` was an empty string. The MCP issue reportedly dated to v1.103.0. This LTS patch follows yesterday's 1.108.2.

**Release time.** November 8 at 06:29:58 Beijing time (November 7 at 22:29:58 UTC). The [release API](https://api.github.com/repos/BerriAI/litellm/releases/tags/v1.108.3) marks it as a regular release.

**Analysis and limits.** Agent applications sending larger tool results through a gateway have a direct regression case to test. Eliminating duplicate moderation may remove wasted requests, though cost and latency effects depend on the deployment. These are maintainer-reported changes. We did not run upgrade tests, and they do not establish a model capability gain.

## 2. llama.cpp b12208 makes selection among tied Top-K candidates more reproducible

**Facts.** The [b12208 release record](https://github.com/ggml-org/llama.cpp/releases/tag/b12208) includes a CUDA/Metal radix Top-K determinism update ([PR #31084](https://github.com/ggml-org/llama.cpp/pull/31084)). Maintainers explain that Metal previously gathered candidates with atomic counters. When values tied at the threshold, thread scheduling could affect both order and the selected subset. The new ranking and write scheme is deterministic, and the Metal backend determinism self-check is enabled.

**Release time.** November 8 at 23:47:03 Beijing time (15:47:03 UTC). The [release API](https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/b12208) marks it as a **prerelease**.

**Analysis and limits.** This improves reproducibility of an inference primitive and helps diagnose differences caused by ties. It does not make whole-model generation deterministic or guarantee performance across every shape and backend. The PR states that CUDA single- or two-row inputs with CCCL 3.4.3 or later still use DeviceTopK, where tie selection can remain nondeterministic. The discussion and release records cover regressions on different hardware and subsequent adjustments. We did not retest and give no single speedup percentage.

## 3. FT reports Anthropic generation equipment deal agreed earlier

**Reported facts.** On November 8 the Financial Times reported that in late September Anthropic paid approximately **$3.4 billion** to acquire OnePWR Solutions' **purchase commitments for 1.7 GW of gas-fired generators**. A [same-day Reuters report](https://www.reuters.com/business/energy/anthropic-secures-34-billion-generator-deal-ai-data-centers-ft-reports-2026-11-08/) attributed the information to the FT and did not independently verify it. This is a new disclosure of a past transaction. It does not establish a new contract today or power already in operation.

**Supporting record and limits.** Transaction adviser [Piper Sandler's public record](https://www.pipersandler.com/investment-banking-transactions/onepwr-solutions-20260901) lists a September 2026, $3.4 billion sale of the OnePWR generation platform. It identifies the buyer only as “a frontier AI lab.” This corroborates the month and scale, without independently confirming the reported buyer or all equipment details. We could not directly read the full FT and Reuters reports and checked public index entries. We obtained neither the contract nor direct Anthropic confirmation.

**Publication date.** The FT and Reuters reports both appeared November 8, 2026, within this issue's window. The adviser's record relates to September and is not a new announcement today.

**Analysis.** If confirmed, the deal puts delivery of power equipment alongside chip counts in the competition to expand compute. A purchase commitment does not deliver usable electricity by itself. Engineering, permits, fuel, and delivery conditions remain relevant.

## 4. Open WebUI 0.13.1 / 0.13.2 adds a desktop agent entry point and an HTTP compatibility patch

**Facts.** The [official release notes](https://github.com/open-webui/open-webui/releases/tag/v0.13.1) introduce Tether, a desktop companion for macOS, Windows, and Linux that connects local files, repositories, and tools to Open WebUI. On an Open Terminal that provides agents, Claude Code, Codex, Pi, and others can appear in the model picker. The release adds an automatic tool permission mode, off by default. A reviewer model assesses tool requests. If it cannot complete the review, the system asks the user for approval.

**Release time.** November 8 at 19:07:53 Beijing time (11:07:53 UTC). The [release API](https://api.github.com/repos/open-webui/open-webui/releases/tags/v0.13.1) marks it as a regular release.

**Analysis and limits.** This brings execution closer to the chat interface and expands the range of local actions. Automatic review sends tools, arguments, and recent messages to the configured scoring API, so deployers need to evaluate the data boundary. The publisher also notes security fixes and plans disclosure after CVE assignment. We conducted neither a security audit nor a client test.

**Follow-up check, November 9 at 05:35 Beijing time.** [0.13.2](https://github.com/open-webui/open-webui/releases/tag/v0.13.2), released later in the same window, fixes chats stuck loading with `crypto.randomUUID is not a function` when accessed via plain HTTP at LAN or Docker addresses. Comments and Markdown edits containing rendered blocks also received fixes for similar UUID errors. The Side Chat permission toggle now works independently of Temporary Chat. The [release API](https://api.github.com/repos/open-webui/open-webui/releases/tags/v0.13.2) gives November 8 at 19:53:42 Beijing time (11:53:42 UTC), regular release. Consider this patch when evaluating the 0.13.1 features. Plain HTTP still lacks transport encryption, and we did not retest the fixes.

## 5. Activepieces 0.93.0 adds MCP OAuth2 and bulk-action approval

**Facts.** The [official release record](https://github.com/activepieces/activepieces/releases/tag/0.93.0) adds OAuth2 support for MCP clients, revises the connections page, and adds entry points for five AI clients. Fixes include requesting approval in chat before bulk actions modify data and addressing some OAuth2 connection refresh issues.

**Release time.** November 8 at 22:30:22 Beijing time (14:30:22 UTC). The [release API](https://api.github.com/repos/activepieces/activepieces/releases/tags/0.93.0) marks it as a regular release.

**Analysis and limits.** For automation platforms, connection authentication and approval for writes matter alongside model selection. These features and fixes come from release notes. Compatibility with every MCP service remains unestablished. Self-hosted operators should check the project's breaking changes and regression-test existing workflows.

## Editorial note

We verified no major new model or chip launch within the window that met this issue's inclusion threshold. Updates in those areas may still have occurred. A refreshed aggregation page does not establish an original publication date. For example, the [official OpenAI changelog](https://developers.openai.com/api/docs/changelog) lists Agents API automatic review on October 30 and Live API outbound SIP on November 2, so neither is repeated as a November 8 feature.
