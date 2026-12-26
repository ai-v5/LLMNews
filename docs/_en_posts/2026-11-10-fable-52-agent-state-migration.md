---
title: "Java SDK 3.7.0 adds Fable 5.2: Check agent history when upgrading the model"
date: 2026-11-10T05:46:00+08:00
summary: "Anthropic Java SDK 3.7.0 recognizes Fable/Mythos 5.2, but recognizing a model name does not establish session compatibility. We examine history binding, fallback, dynamic tools and costs using the source diff and official migration documentation."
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
translated_on: '2026-12-26'
source_sha256: 396a5d0b6030b79965ed373d1e1c90eed7a96ecc6a950027e892fdbd75414c28
editorial_version: v2
last_modified_at: '2026-12-26'
---


**Information current through 05:46 Beijing time on November 10, 2026.** The new material in this edition is Anthropic's official Java SDK v3.7.0. The GitHub Release has a `published_at` of **2026-11-09T18:52:55Z**, or **02:52:55** Beijing time on November 10, within our 24-hour window. We examined the source diff and official API documentation. Anthropic dates its main model announcement November 9 without an exact time. The SDK timestamp cannot establish the model's first release time. We did not build the SDK, make live API calls or run production regression tests.

## What the SDK adds and what applications still need to handle

The [v3.7.0 release notes](https://github.com/anthropics/anthropic-sdk-java/releases/tag/v3.7.0) list `claude-fable-5-2` and `claude-mythos-5-2`. The tag points to commit `80c906a17bcefb4611ed39cce8ff1347b1e2e6b1`, allowing comparison with v3.6.0 independently of model launch materials.

The [Messages Model type](https://github.com/anthropics/anthropic-sdk-java/blob/80c906a17bcefb4611ed39cce8ff1347b1e2e6b1/anthropic-java-core/src/main/kotlin/com/anthropic/models/messages/Model.kt) adds constants for both models and wires them into string conversion, `Known`, and `Value` branches. The [Managed Agents model type](https://github.com/anthropics/anthropic-sdk-java/blob/80c906a17bcefb4611ed39cce8ff1347b1e2e6b1/anthropic-java-core/src/main/kotlin/com/anthropic/models/beta/agents/BetaManagedAgentsModel.kt) adds only Fable 5.2, so the two interfaces carry different enum lists.

Java code relying on known model constants can now name the new models explicitly and read their values without treating them as unknown. Client types and server capabilities remain distinct. On the wire, the class already lets you pass arbitrary strings via `of(String)` (`known()` throws on unknown values). Missing a new constant does not necessarily prevent sending a request, and updating the dependency does not grant Mythos access or every platform feature.

The [model support patch](https://github.com/anthropics/anthropic-sdk-java/commit/195b48862312e526d474f9a387a2d256326712d0) handles client-side recognition. It does not rewrite sessions for applications that construct their own history. The migration checks below connect the new client support to the server protocol. These protocols did not all originate in SDK 3.7.0. The Java SDK and the session-managing Agent SDK also operate at different levels.

## Beyond specs, check session history first

Anthropic says Fable 5.2 and Mythos 5.2 share an underlying model but differ in deployment safeguards and access conditions. For many teams building their own agents, the immediate question is whether a working conversation can continue after substituting `claude-fable-5-2` for the old model name. [Release announcement](https://www.anthropic.com/claude-fable-and-mythos-5-2)

The official specifications give Fable 5.2 a one-million-token context window and a maximum output of 128K tokens. Standard input and output prices are $8 and $40 per million tokens respectively. API effort defaults to high, distinct from the medium default for the Claude product in the announcement. [Model specifications](https://platform.claude.com/docs/en/models/fable-5-2/overview)

These numbers cannot replace migration tests. **The first thing we would examine is how the application stores, modifies and replays history.** A single-turn smoke test can easily miss the actual long-session failures. We focus on integrations that construct their own message histories. The vendor says Claude Code, claude.ai, Managed Agents and the Agent SDK already handle the relevant request construction. [Migration guide](https://platform.claude.com/docs/en/models/fable-5-2/migration-guide)

## 1. Thinking block binding: stop silently rewriting history

Preserved thinking carries earlier thinking blocks into subsequent requests. Each block binds to the request prefix present when it was generated—system prompt, tool definitions, and earlier messages included. It cannot be moved like independent text. Edits earlier in the prefix can invalidate that block and subsequent thinking blocks.

Fable 5.2 enforces this prefix check across all accounts. Fable 5.1 varied its default by account creation date, while Mythos 5.1 already enforced it everywhere. An old account that never saw an error with Fable 5.1 does not establish compatibility with the new model. The underlying mechanism predates this release. [What's new](https://platform.claude.com/docs/en/models/fable-5-2/whats-new-fable-5-2)

On a prefix mismatch, standard Messages requests return 400 by default. With the appropriate beta control, `drop_block` discards the invalid block and subsequent thinking blocks and continues. This can invalidate cache entries, require new reasoning and add latency. **Message Batches are an exception.** Without an explicit behavior setting, the documented default is to drop the blocks instead of returning an error for every item. [Thinking block binding](https://platform.claude.com/docs/en/build-with-claude/preserved-thinking)

At the application level, distinguish two operations:

- **Append a new fact.** A new user requirement or tool result belongs in a later message.
- **Rewrite an old fact.** Cleaning earlier tool output, re-encoding an image in history or modifying a tool definition can change the prefix on which a thinking block depends.

The latter can be a valid product requirement. Privacy cleanup or context trimming can be necessary. The application should then explicitly rebuild the session or handle dropped blocks instead of assuming old reasoning remains reusable. History preservation is a protocol constraint, not a requirement to store business data indefinitely.

## 2. Dynamic tools: record where changes happened

Plenty of agents rebuild the tool list on every turn. When top-level `tools` shifts with permissions, service discovery, or an MCP catalog, you hit cache hit rates and thinking-block binding along with tool visibility.

The existing mid-conversation system message mechanism records new instructions at the end of history. Corresponding content blocks can add or withdraw tools. The `inline-tools-2026-09-15` beta on the Claude API, Claude Platform on AWS, and Google Cloud (Anthropic managed) also lets you carry new tool definitions directly inside messages. Support for adding and removing by reference and for complete definitions varies across clouds. A single request format cannot be assumed portable. [Mid-conversation messages and tools](https://platform.claude.com/docs/en/build-with-claude/mid-conversation-system-messages)

The engineering implication is to **record a tool change as an event at a specific point in the conversation instead of replacing the opening tool list**. For example, if a session gains database read access halfway through, its history should preserve the difference between the two phases.

Showing a tool to the model does not grant business authorization. The server must still check the current user and each action's permissions. Cache optimization cannot replace access control. This is our engineering recommendation, beyond what the model API itself guarantees.

## 3. A fallback model can return success while discarding earlier reasoning

For the Claude API and Google Cloud (Google managed), the migration guide says Fable 5.2 can read Fable 5.1 thinking blocks. In the reverse direction, 5.1 cannot read 5.2 blocks. The API filters them before model input and the request can still succeed. The client's history remains intact. If the client keeps sending the full history unchanged, a compatible model can read the old blocks after switching back. Client-side deletion makes the loss permanent. [Migration guide](https://platform.claude.com/docs/en/models/fable-5-2/migration-guide), [model switching](https://platform.claude.com/docs/en/build-with-claude/preserved-thinking#switching-models-mid-conversation)

Account boundaries also matter. Only the originating account or a linked account can use 5.2 thinking blocks. Replaying them from an unlinked account silently discards them. [What's new](https://platform.claude.com/docs/en/models/fable-5-2/whats-new-fable-5-2)

A load balancer's success code therefore says little about session integrity. If rate limiting temporarily sends a session from 5.2 to 5.1 and then back, examine state, costs and task results through the entire round trip alongside whether routing recovered.

Regression samples should cover at least:

1. Resuming a long-running session after storage and restoration.
2. Mid-session changes to the tool catalog, system policy, or earlier messages.
3. Downgrading then upgrading the model, and handing a session across accounts.
4. Client-side history trimming and server-side compaction tested separately.

Track task pass rate, 400 error reasons, cache read/write volume, and end-to-end latency. For supported beta responses, log the drop reasons reported under `input_transformations`. Keep monitoring fields lean and avoid storing unnecessary user content just to debug.

Other migration requirements apply independently. The old `computer_20251124` tool needs the newer tool set on 5.2, with Amazon Bedrock a documented exception. Advisor configuration must also satisfy 5.2 compatibility requirements. Always-on thinking and the inability to force a specific tool already applied to 5.1. [Migration guide](https://platform.claude.com/docs/en/models/fable-5-2/migration-guide)

## 4. Fast mode: budget the whole task, not token rates

The vendor's “up to 2.5×” claim for fast mode refers to output token rate. It establishes neither first-token latency nor whole-agent speedup. Standard input/output prices are $8/$40 per million tokens, and fast prices are $16/$80. Fast also has separate capacity and rate limits. Current documentation explicitly excludes Fable 5.2 fast in Managed Agents. [Fast mode documentation](https://platform.claude.com/docs/en/build-with-claude/fast-mode)

As an illustrative calculation, suppose half the task's elapsed time is output generation, that half reaches exactly 2.5× speed, and everything else stays unchanged. The total speedup is only about 1.43×, from 1 ÷ (0.5 + 0.5 ÷ 2.5). This is arithmetic, not a measurement. Tool execution, network waits, retries and cache misses do not automatically shrink in proportion to generation time.

Compare options on cost and time per accepted task, with success rate right beside them. An older model might be cheaper, a newer model might need fewer retries, or fast mode might cost more while shortening waits. Each proposition needs testing on the same tasks. A price table alone cannot select the best policy.

## 5. Data retention is a migration requirement

Current docs apply a default 30-day data retention window to Fable/Mythos 5.2. Zero data retention requires explicit authorization and is not available out of the box for every account. The release describes a private Enterprise Frontier Safeguards preview as a path for eligible customers. Qualifying customers may also receive permission to continue using ZDR before deploying EFS. This does not establish that every ZDR workspace can call the model. [Model specifications](https://platform.claude.com/docs/en/models/fable-5-2/overview), [release announcement](https://www.anthropic.com/claude-fable-and-mythos-5-2)

EFS itself predates this release. EFS goes back to its original September 1 announcement covering customer-controlled storage, monitoring, and access arrangements. Deployment teams should check their data agreements and approved configurations before making changes. Lowering privacy requirements to clear a request error would defeat the purpose. [Original EFS announcement](https://www.anthropic.com/news/enterprise-frontier-safeguards)

## Our judgment and the limits of verification

Fable 5.2 illustrates a shift in the unit of a long-running agent upgrade: the model ID now travels with stored history and the tool protocol. Keeping history replayable, handling incompatible state explicitly, and pricing by accepted task will cut migration risk far more than chasing a single speed figure.

We did not test live accounts, cloud platforms or production workloads. Official documentation can change, especially for beta interfaces, and warrants a fresh check before deployment. We draw no safety capability conclusions from a system card we could not fully examine and treat the vendor's performance claims as vendor claims.
