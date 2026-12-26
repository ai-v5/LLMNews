---
title: "Java SDK 3.7.0 adds Fable 5.2: Check agent history before upgrading the model"
date: 2026-11-10T05:46:00+08:00
summary: "Anthropic Java SDK 3.7.0 adds model constants for Fable/Mythos 5.2, but the hard part of the upgrade sits in the server-side session protocol. Drawing on the source diff and official migration docs, we cover history binding, dynamic tools, model fallback, cost, and data retention."
last_modified_at: "2026-12-22"
section: explainer
label: "API and agent engineering"
tags: ["Anthropic", "Fable", "Java", "SDK", "Agent", "API"]
demo: false
sources:
  - title: "Anthropic Java SDK v3.7.0 official release"
    url: "https://github.com/anthropics/anthropic-sdk-java/releases/tag/v3.7.0"
  - title: "Source diff from v3.6.0 to v3.7.0"
    url: "https://github.com/anthropics/anthropic-sdk-java/compare/v3.6.0...v3.7.0"
  - title: "Anthropic announces Claude Fable 5.2 and Mythos 5.2"
    url: "https://www.anthropic.com/claude-fable-and-mythos-5-2"
  - title: "Fable 5.2 model specifications"
    url: "https://platform.claude.com/docs/en/models/fable-5-2/overview"
  - title: "Fable 5.2 migration guide"
    url: "https://platform.claude.com/docs/en/models/fable-5-2/migration-guide"
  - title: "What changed in Fable 5.2"
    url: "https://platform.claude.com/docs/en/models/fable-5-2/whats-new-fable-5-2"
  - title: "Preserved thinking documentation"
    url: "https://platform.claude.com/docs/en/build-with-claude/preserved-thinking"
  - title: "Mid-conversation system messages and tool changes"
    url: "https://platform.claude.com/docs/en/build-with-claude/mid-conversation-system-messages"
  - title: "Fast mode documentation"
    url: "https://platform.claude.com/docs/en/build-with-claude/fast-mode"
  - title: "Original Enterprise Frontier Safeguards announcement"
    url: "https://www.anthropic.com/news/enterprise-frontier-safeguards"
permalink: /en/2026/11/10/fable-52-agent-state-migration/
translated_on: "2026-12-22"
source_sha256: "5a581f899da791d272bc2535fbef5cbbc980701fd540bfc731ffa646c04ca81a"
---

The real hurdle in upgrading to Fable 5.2 isn't your dependency version—it's how you store, edit, and replay agent history. Anthropic Java SDK v3.7.0 shipped at `2026-11-09T18:52:55Z` (`02:52:55` Beijing time on November 10) with constants for the new models; Anthropic's main model announcement lists only November 9 with no exact timestamp. If you assemble message histories yourself, treat the upgrade unit as a bundle: model + history state + tool protocol.

## What the SDK changes and what stays with your app

The [v3.7.0 release notes](https://github.com/anthropics/anthropic-sdk-java/releases/tag/v3.7.0) list `claude-fable-5-2` and `claude-mythos-5-2`. The tag points to commit `80c906a17bcefb4611ed39cce8ff1347b1e2e6b1`, so you can diff it directly against v3.6.0 to see the exact changes.

The [Messages Model type](https://github.com/anthropics/anthropic-sdk-java/blob/80c906a17bcefb4611ed39cce8ff1347b1e2e6b1/anthropic-java-core/src/main/kotlin/com/anthropic/models/messages/Model.kt) adds constants for both models and wires them into string conversion, `Known`, and `Value` branches. The [Managed Agents model type](https://github.com/anthropics/anthropic-sdk-java/blob/80c906a17bcefb4611ed39cce8ff1347b1e2e6b1/anthropic-java-core/src/main/kotlin/com/anthropic/models/beta/agents/BetaManagedAgentsModel.kt) adds only Fable 5.2, so the two interfaces carry different enum lists.

The practical payoff is straightforward: Java code that leans on known constants can reference the new models directly and read model values without falling through to the unknown branch. On the wire, the class already lets you pass arbitrary strings via `of(String)` (`known()` throws on unknown values). Upgrading the dependency handles client-side recognition, while Mythos access and platform features remain controlled by the server.

The [model support patch](https://github.com/anthropics/anthropic-sdk-java/commit/195b48862312e526d474f9a387a2d256326712d0) touches only model identification and leaves session rewriting to apps that build their own history. Most of the server-side protocols covered below predate SDK 3.7.0, and the Java SDK sits at a different layer from the session-managing Agent SDK.

## Beyond specs, check session history first

Anthropic says Fable 5.2 and Mythos 5.2 come from the same underlying model and differ in deployment safeguards and access conditions. [Release announcement](https://www.anthropic.com/claude-fable-and-mythos-5-2)

The [model specifications](https://platform.claude.com/docs/en/models/fable-5-2/overview) give three headline numbers:

- A 1-million-token context window and 128K-token max output. That fits long conversations and tool chains, while magnifying the risk of history-state drift.
- Standard pricing of $8 per million input tokens and $40 per million output tokens.
- Default API `effort` is `high`, whereas the Claude product defaults to `medium`. Keep those two separate.

After swapping the model string to `claude-fable-5-2`, a single-turn smoke test passes easily; the failures hide in long sessions. I would start by auditing how your app stores, mutates, and replays history. The sections below target integrations that build message histories manually; according to the [migration guide](https://platform.claude.com/docs/en/models/fable-5-2/migration-guide), Claude Code, claude.ai, Managed Agents, and the Agent SDK already handle request construction.

## 1. Thinking block binding: stop silently rewriting history

Preserved thinking carries earlier thinking blocks into subsequent requests. Each block binds to the request prefix present when it was generated—system prompt, tool definitions, and earlier messages included. Edit anything earlier in that prefix, and that block plus every later thinking block goes invalid.

Fable 5.2 enforces this prefix check across all accounts. Fable 5.1 varied its default by account creation date, while Mythos 5.1 already enforced it everywhere. Old accounts that stayed under Fable 5.1's legacy default will hit this rule immediately on 5.2, even though the mechanism predates this launch. [What's new](https://platform.claude.com/docs/en/models/fable-5-2/whats-new-fable-5-2)

On a prefix mismatch, standard Messages requests return 400 by default. Enabling the matching beta control lets you pick `drop_block`, which drops the invalid block and later thinking blocks so the call continues—at the cost of cache invalidation, re-reasoning, and higher latency. Message Batches are the exception: without an explicit setting, the docs specify dropping by default instead of failing every item. [Thinking block binding docs](https://platform.claude.com/docs/en/build-with-claude/preserved-thinking)

At the application layer, split writes into two camps:

- Append new facts: user follow-ups and fresh tool outputs go at the end as later messages.
- Rewrite old facts: scrubbing past tool output, re-encoding old images, or editing tool definitions alters the prefix that thinking blocks depend on.

Privacy cleanup and context trimming sometimes force you to rewrite old facts. When they do, rebuild the session explicitly or handle dropped blocks rather than expecting old reasoning to remain reusable. Preserving history is strictly an API protocol constraint; business data still follows your normal retention and cleanup schedule.

## 2. Dynamic tools: record where changes happened

Plenty of agents rebuild the tool list on every turn. When top-level `tools` shifts with permissions, service discovery, or an MCP catalog, you hit cache hit rates and thinking-block binding along with tool visibility.

Existing mid-conversation system messages let you record new instructions at the tail of history, and matching content blocks add or remove tools. The `inline-tools-2026-09-15` beta on the Claude API, Claude Platform on AWS, and Google Cloud (Anthropic managed) also lets you carry new tool definitions directly inside messages. Support for reference-based add/remove versus full definitions varies by cloud, so verify the exact request format for each target platform before shipping. [Mid-conversation messages and tools docs](https://platform.claude.com/docs/en/build-with-claude/mid-conversation-system-messages)

The clean engineering pattern is to log tool changes as positioned events inside the conversation, preserving the boundary between phases instead of overwriting the opening tool list. If database read access turns on halfway through a session, history should record that split.

Showing a tool to the model leaves business authorization entirely to your server. Validate the current user and each action's permissions on every call; cache optimization covers speed and hit rate, while access control stays solidly server-side.

## 3. Model fallback: HTTP 200 can still drop state

According to the [migration guide](https://platform.claude.com/docs/en/models/fable-5-2/migration-guide) and [model switching docs](https://platform.claude.com/docs/en/build-with-claude/preserved-thinking#switching-models-mid-conversation), on the Claude API and Google Cloud (Google managed), Fable 5.2 can read Fable 5.1 thinking blocks. Going the other way, 5.1 cannot read 5.2 blocks; the API filters them out before the model sees them and still returns success. Client history stays intact—keep sending the full unmodified history and 5.2 can reuse those blocks when you switch back. Delete them on the client and they're gone for good.

Account boundaries work the same way: 5.2 thinking blocks belong to the originating account or a linked account, and unlinked accounts silently drop them on replay. [What's new](https://platform.claude.com/docs/en/models/fable-5-2/whats-new-fable-5-2)

When rate limiting trips a 5.2 → 5.1 → 5.2 fallback, ignore load-balancer 200s as a health signal on their own. Inspect state integrity, cost, and task outcome across the entire round trip.

Build regression samples covering at least four cases:

1. Long-running sessions stored, restored, and resumed.
2. Mid-session changes to the tool catalog, system policy, or earlier messages.
3. Model downgrade followed by upgrade, plus cross-account session handoffs.
4. Client-side history trimming and server-side compaction tested separately.

Track task pass rate, 400 error reasons, cache read/write volume, and end-to-end latency. For supported beta responses, log the drop reasons reported under `input_transformations`. Keep monitoring fields lean and avoid storing unnecessary user content just to debug.

A few standalone compatibility rules apply as well: old `computer_20251124` needs to move to the newer tool set on 5.2 (Amazon Bedrock is the documented exception), and advisor settings need to meet 5.2 requirements. Always-on thinking and no forced tool selection carried over from 5.1. [Migration guide](https://platform.claude.com/docs/en/models/fable-5-2/migration-guide)

## 4. Fast mode: budget the whole task, not token rates

Anthropic's "up to 2.5×" headline for fast mode measures output token rate alone; time to first token and total agent task time are separate metrics. Standard pricing is $8/$40 per million input/output tokens, while fast doubles to $16/$80 with its own capacity and rate limits. Current docs also list Fable 5.2 fast as unavailable in Managed Agents. [Fast mode docs](https://platform.claude.com/docs/en/build-with-claude/fast-mode)

Run the math: if output generation takes half of a task's wall-clock time and hits the full 2.5× speedup while everything else stays flat, total speedup is only about 1.43× (`1 ÷ (0.5 + 0.5 ÷ 2.5)`). Tool execution, network waits, retries, and cache misses don't shrink in lockstep with output rate.

Compare options on cost and time per accepted task, with success rate right beside them. Older models cost less per token, newer ones may retry less, and fast mode costs more to cut waiting—test those trade-offs on the same task set instead of picking off the price sheet.

## 5. Data retention: don't relax privacy rules to clear errors

Current docs apply a default 30-day data retention window to Fable/Mythos 5.2. Zero data retention (ZDR) requires explicit authorization and opens only for approved accounts. The release announcement points to the Enterprise Frontier Safeguards (EFS) private preview as a path for eligible customers, who may also get approval to stay on ZDR before deploying EFS. Before calling 5.2 from a ZDR workspace, confirm that authorization is in place. [Model specifications](https://platform.claude.com/docs/en/models/fable-5-2/overview), [release announcement](https://www.anthropic.com/claude-fable-and-mythos-5-2)

EFS goes back to its original September 1 announcement covering customer-controlled storage, monitoring, and access arrangements. Verify your data agreements and approved configs ahead of migration; when a call fails, fix the permission or configuration instead of weakening privacy controls. [Original EFS announcement](https://www.anthropic.com/news/enterprise-frontier-safeguards)

## Takeaway

The engineering signal from Fable 5.2 is clear: for long-running agents, the upgrade unit is now a bundle of model, history state, and tool protocol. Keeping history replayable, handling incompatible state explicitly, and pricing by accepted task will cut migration risk far more than chasing a single speed figure. Before rolling out, check the latest official docs once more for beta interface parameters.
