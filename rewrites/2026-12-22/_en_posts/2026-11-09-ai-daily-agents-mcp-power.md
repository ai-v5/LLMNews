---
title: "Daily AI News | Desktop Agents, MCP Connections, and Power Procurement"
permalink: /en/2026/11/09/ai-daily-agents-mcp-power/
date: 2026-11-09T05:31:00+08:00
summary: "Open WebUI ships a desktop companion, Activepieces adds MCP OAuth2, LiteLLM and llama.cpp fix gateway and kernel issues, and the FT reports an Anthropic power equipment deal."
last_modified_at: "2026-12-22"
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
translated_on: "2026-12-22"
source_sha256: "50fb021f2359cccff5825169f74f2666d0747c144511e1e450cfa23d88b857cc"
---

This issue covers November 8, 2026 at 05:31 through November 9 at 05:31 Beijing time. Screening spanned models, agents, chips and inference systems, open source, and industry applications. Only five items brought a concrete update, with nothing old padded in to hit a quota. GitHub release times follow each linked API's `published_at`.

## 1. LiteLLM 1.108.3 LTS fixes truncated MCP returns and duplicate moderation

If your agents pass large tool outputs through LiteLLM, regression-test this patch first. The [official release notes](https://github.com/BerriAI/litellm/releases/tag/v1.108.3) list three fixes: MCP tool results over 1 MiB could cut off an SSE stream early (a bug dating back to v1.103.0), model-level `post_call` guardrails inspected the same response twice and duplicated moderation-provider calls, and Bedrock deployments errored when `api_base` was an empty string.

This LTS patch follows yesterday's 1.108.2 and shipped on November 8 at 06:29:58 Beijing time (November 7 at 22:29:58 UTC). The [release API](https://api.github.com/repos/BerriAI/litellm/releases/tags/v1.108.3) marks it as a regular release. Dropping duplicate moderation cuts wasted calls immediately; how much that lowers bill and latency depends on your deployment.

## 2. llama.cpp b12208 makes tied Top-K selection more reproducible

[b12208](https://github.com/ggml-org/llama.cpp/releases/tag/b12208) includes a determinism update for CUDA/Metal radix Top-K ([PR #31084](https://github.com/ggml-org/llama.cpp/pull/31084)). It landed on November 8 at 23:47:03 Beijing time (15:47:03 UTC), marked as a prerelease in the [release API](https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/b12208).

Metal previously collected candidates with atomic counters, so whenever values tied at the threshold, both ordering and the chosen subset drifted with thread scheduling. The new path switches to deterministic ranking and writes and turns on the Metal backend's determinism self-check. The change sits in the Top-K primitive, making it useful for chasing down run-to-run diffs caused by ties.

One CUDA exception matters: as the PR notes, single- and two-row inputs on CCCL 3.4.3 and newer still route through DeviceTopK, where tie selection remains scheduling-dependent. The PR thread and release notes also document hardware-specific performance regressions and follow-up adjustments, so no single speedup figure is cited here.

## 3. FT reports Anthropic power deal: new disclosure, September agreement

What is new is the November 8 disclosure; according to the reporting, the agreement happened in late September. The Financial Times says Anthropic committed roughly $3.4 billion to acquire OnePWR Solutions' purchase commitments for 1.7 GW of gas-fired generators, pushing the compute buildout race from chip counts into power equipment delivery. A [same-day Reuters report](https://www.reuters.com/business/energy/anthropic-secures-34-billion-generator-deal-ai-data-centers-ft-reports-2026-11-08/) also attributed the story to the FT.

Adviser [Piper Sandler's public record](https://www.pipersandler.com/investment-banking-transactions/onepwr-solutions-20260901) lists a September 2026, $3.4 billion sale of the OnePWR generation platform, naming the buyer only as "a frontier AI lab" rather than Anthropic. That corroborates the month and size. Because the full FT and Reuters articles could not be read directly, reporting details rely on public index entries, with no contract or direct Anthropic confirmation obtained so far.

For dating purposes, the adviser record belongs to September while the FT and Reuters stories ran on November 8, 2026, making them a new disclosure in this window. Assuming the report holds, a purchase commitment is still far from live power: engineering, permits, fuel, and equipment delivery all sit in between.

## 4. Open WebUI 0.13.1 / 0.13.2: desktop agent entry point and HTTP patch

Open WebUI is pushing its chat UI further toward an execution workbench. The [0.13.1 release notes](https://github.com/open-webui/open-webui/releases/tag/v0.13.1) introduce Tether, a desktop companion for macOS, Windows, and Linux that connects local files, repositories, and tools to Open WebUI. On an Open Terminal offering agents, Claude Code, Codex, Pi, and others can appear straight in the model picker. It also adds an automatic tool permission mode, off by default: a reviewer model evaluates tool calls and falls back to user approval if review fails.

0.13.1 shipped on November 8 at 19:07:53 Beijing time (11:07:53 UTC), marked as a regular release in the [release API](https://api.github.com/repos/open-webui/open-webui/releases/tags/v0.13.1). Hooking into the local machine widens what the UI can touch. Auto-review also forwards tools, arguments, and recent messages to the configured scoring API, so nail down your data boundary before turning it on. Maintainers note the release includes security fixes, with details coming once CVEs are assigned.

**Follow-up check (November 9 at 05:35 Beijing time).** In the same window, [0.13.2](https://github.com/open-webui/open-webui/releases/tag/v0.13.2) followed roughly 46 minutes later (November 8 at 19:53:42 Beijing time / 11:53:42 UTC), marked as a regular release in the [release API](https://api.github.com/repos/open-webui/open-webui/releases/tags/v0.13.2). It fixes chats hanging on load with `crypto.randomUUID is not a function` when opened over plain HTTP at LAN or Docker addresses, fixes similar UUID errors in comments and Markdown edits with rendered blocks, and decouples the Side Chat permission toggle from Temporary Chat. I would treat 0.13.2 as mandatory when evaluating 0.13.1. Plain HTTP remains unencrypted traffic, so LAN deployments still need their own transport encryption.

## 5. Activepieces 0.93.0 adds MCP OAuth2 and bulk-action approval

For automation platforms, connection auth and write approval matter as much as model choice. The [0.93.0 release notes](https://github.com/activepieces/activepieces/releases/tag/0.93.0) add OAuth2 support for MCP clients, rework the connections page, and add entry points for five AI clients. Fixes cover requesting approval in chat before bulk actions modify data, plus some OAuth2 connection refresh issues.

This release landed on November 8 at 22:30:22 Beijing time (14:30:22 UTC), marked as a regular release in the [release API](https://api.github.com/repos/activepieces/activepieces/releases/tags/0.93.0). Self-hosted operators should read the project's breaking-change notes and regression-test existing workflows before upgrading.

## Editorial note

No major model or chip launch met this window's verification bar for inclusion. Selection dates strictly follow original publication times rather than refreshed aggregator pages. For instance, the [official OpenAI changelog](https://developers.openai.com/api/docs/changelog) lists Agents API automatic review on October 30 and Live API outbound SIP on November 2, so neither was re-reported as a November 8 launch.
