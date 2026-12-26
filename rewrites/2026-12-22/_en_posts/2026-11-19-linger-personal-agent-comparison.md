---
title: "Linger Brings the Personal Agent Back to Your Machine: Comparing Meta Muse, Grok Bot, and ChatGPT dots"
permalink: /en/2026/11/19/linger-personal-agent-comparison/
date: 2026-11-19T12:03:00+08:00
summary: "Inside Linger's runtimes, memory, tool permissions, and PolyStrata's tiered MoE inference, using product-level benchmarks to separate features, base models, and trustworthy completion."
last_modified_at: "2026-12-22"
section: explainer
label: "Personal agents and inference systems"
tags: [Linger, PolyStrata, Muse, Grok Bot, ChatGPT dots, local inference, agents]
demo: false
translated_on: "2026-12-22"
source_sha256: "4b8df798e5077effc5f6065f45e8cd5f7f2b18746b01abdaaa3413cdd5565eb8"
---

Linger's strongest draw is packing local models, files, tools, and long-term memory into one self-hostable personal agent. Its biggest gap is just as clear: we still lack credible evidence showing how often it gets real, side-effect-bearing work right on modest hardware and long contexts.

By workload, my order is straightforward. Try Linger first for local files, private code, and offline material. Try dots when work has to keep moving across SaaS while your PC is off, with verified results. Look at Muse for household and daily life. Look at Grok Bot when a team puts multiple bots inside a shared workflow.

This analysis draws on public docs, source code, project performance numbers, and third-party evaluations available on November 19, 2026. Linger here refers to Simplex AI's [simplexai-labs/linger](https://github.com/simplexai-labs/linger), whose [first desktop release](https://github.com/simplexai-labs/linger/releases/tag/desktop-v0.1.0) shipped on November 10. Its founder previously led [DeepSeek-VL](https://github.com/deepseek-ai/DeepSeek-VL), while the project belongs to Simplex AI. The source is public, and the [license](https://github.com/simplexai-labs/linger/blob/main/LICENSE) adds clauses to Apache 2.0, including restrictions on third-party hosted services—self-hosting for your own use is fine, while commercial hosting requires checking those terms.

## 1. Break Linger into four layers to see where data actually stays

| Layer | Linger's design | Practical boundary |
|:--|:--|:--|
| Interaction and tasks | Desktop workspace for chat, documents, files, and work tasks; TeamHub handles sharing and collaboration | Remote team deployment and the local desktop sit in separate trust domains, so check where each piece of data lands even after installing the client |
| Models and runtimes | Supports local models alongside existing subscriptions or user-supplied credentials; runtimes include Claude Code, Codex, and Pi | The same UI can hide sharply different model capabilities, outbound traffic, and permission behavior |
| Memory and execution | Local-first knowledge and memory workspace, schedulable tasks, desktop tools, and connectors that turn chat into external actions | Composio connectors, Soniox speech, and remote model paths all send data to outside services—track where it goes and who runs background jobs. The architecture docs note that Pi skips the same review flow, so audit approval rules per runtime |
| Inference | PolyStrata serves a local model endpoint across GPU, system RAM, and storage tiers | The inference machine has to stay up; sleep, power loss, or going offline stops local scheduled jobs. Remote self-hosting also moves data off the device |

References: [source architecture](https://github.com/simplexai-labs/linger/blob/307f2ab438b3ed28e95f073e8e381b9442239f42/docs/architecture.md), [self-hosting guide](https://github.com/simplexai-labs/linger/blob/main/docs/self-hosting.md), and [official documentation](https://docs.heylinger.com/). If you want genuinely offline operation, test it strictly: pick a local model, turn off extra external connectors and remote speech, unplug the network, and run the memory, search, file, and task paths you rely on. Connectors widen what the agent can do and rewrite the threat model with it—raw files sitting on your drive can still leave through a tool call or model request.

### Three memory and execution details worth knowing

1. **Shared wiki and private memory stay separate.** The Personal Wiki files projects, contacts, and topics so multiple agents can search them, while each agent's cross-Room memory defaults to private. Retrieval ranks wiki entries separately from raw messages and documents using keyword and recency signals, then merges them with RRF—no embeddings and no reranker. Results are easy to inspect and trace; the trade-off is that cross-vocabulary or fuzzy semantic recall still needs real queries to prove itself. Delegated tasks and document work also stay outside the documented private memory-extraction path by default. [Memory](https://github.com/simplexai-labs/linger/blob/307f2ab438b3ed28e95f073e8e381b9442239f42/docs/wiki-and-memory.md)
2. **Proactivity runs on polling, triage, and scheduling.** The connector listener polls every 600 seconds—a 10-minute reaction cadence—deciding first whether an event merits a wakeup, then whether to notify, prep material, or stay quiet. It wakes the model on demand and updates textual behavior rules from feedback, leaving model weights untouched. [Proactive mechanism](https://github.com/simplexai-labs/linger/blob/307f2ab438b3ed28e95f073e8e381b9442239f42/docs/proactive.md) · [Listener code](https://github.com/simplexai-labs/linger/blob/307f2ab438b3ed28e95f073e8e381b9442239f42/apps/teamhub/internal/proactive/listener.go)
3. **Local execution and delegation come with hard boundaries.** The control plane pairs Go TeamHub with PostgreSQL. A local daemon dials outbound, and events can be logged to SQLite for replay; putting TeamHub in Docker leaves the model running outside the container. Independent background sessions inherit context through task briefs, and `team.md` spells out role handoffs. The scheduler puts interactive work ahead of background work, explicitly acknowledging contention on local compute. Connector writes attach operation IDs and pause rather than blindly retrying unknown outcomes, while true transactional exactly-once behavior across services still depends on the remote API. [Delegation](https://github.com/simplexai-labs/linger/blob/307f2ab438b3ed28e95f073e8e381b9442239f42/docs/task-delegation.md) · [Collaboration](https://github.com/simplexai-labs/linger/blob/307f2ab438b3ed28e95f073e8e381b9442239f42/docs/team-md.md) · [Scheduling](https://github.com/simplexai-labs/linger/blob/307f2ab438b3ed28e95f073e8e381b9442239f42/docs/model-scheduling.md)

## 2. PolyStrata uses heterogeneous execution, not 125B stuffed into 12 GB of VRAM

According to the [PolyStrata design notes](https://github.com/simplexai-labs/PolyStrata/blob/main/docs/DETAILS.md), hot experts stay on the GPU while cold experts stay in host RAM and run on the CPU in parallel with GPU work. Prefill chunking, expert staging, and parallel MTP candidate verification lift throughput further, and quantization shrinks the weight footprint. SSDs work for storing and loading weights; streaming them every step runs straight into disk bandwidth limits.

Roughly speaking, one decode step costs `serial overhead + max(GPU compute, CPU cold experts, overlappable transfers) + exposed sync/transfers`, shaped further by graph dependencies. Under speculative decoding, reported tok/s counts **accepted output tokens**, which is distinct from the target model's native one-token step rate. Five knobs decide real speed: routing hot-spot persistence, CPU memory bandwidth, PCIe transfers, VRAM contention between KV cache and hot experts, and MTP acceptance rate. Do not multiply 125B total parameters by tok/s to estimate HBM traffic, and leave FP8/FP4 training peaks out of this—they describe a different workload from mixed CPU/GPU inference.

Separate **real consumer rigs** from **capped memory budgets**. PolyStrata's [model and benchmark table](https://github.com/simplexai-labs/PolyStrata/blob/main/docs/MODELS.md) lists Qwen3.8-Flash-Next numbers on an RTX 5070 12 GB, Ryzen 7600, and 64 GB RAM:

| Quantization | Short-chat decode | 128K decode | 32K prefill |
|:--|--:|--:|--:|
| Q2_0 | 94 | 76 | 2,650 |
| IQ2_XS | 79 | 63 | 2,090 |
| IQ3_S | 53 | 46 | 1,620 |

Units are tokens/s, and each column tests a different input length, so read them separately. Q2_0 hits 94 token/s on short chat and drops to 76 token/s at 128K context; stepping up to IQ3_S drops those to 53 and 46 token/s as quantization and memory pressure bite. Quality shifts across quantizations, and the expert-pruned Coder variant is a separate model. Over in [Linger's local inference notes](https://github.com/simplexai-labs/linger/blob/main/docs/local-inference.md), some 8/12 GB tiers actually **cap a 96 GB card at that VRAM budget**, keeping the 96 GB card's compute, bandwidth, and PCIe intact. Several Mac 24/32 GB tiers run on a **256 GB M5 Ultra**, trimming only the planner's budget while physical RAM and page cache stay at 256 GB. Even then, one simulated 12 GB run took roughly three minutes to first token on a 62K input—fast short-prompt decoding still leaves long-context responsiveness fragile. Throughput and capability come from separate experiments: these rig numbers measure speed, while testing whether quantized local models match Claude overall requires separate task evaluations.

## 3. Feature comparison: the difference is what each agent watches for you

This table covers publicly documented features. Actual rollout varies by region, account, and plan, and undisclosed items stay open for verification.

| Dimension | Linger (Simplex AI) | Muse (Meta) | Grok Bot (xAI) | ChatGPT dots (OpenAI) |
|:--|:--|:--|:--|:--|
| Execution location | Local-first; self-hostable TeamHub; local or cloud base models | Cloud Secure VM and browser; regional availability | Cloud computer and tools; orchestrates multiple bots in a shared workspace | Dedicated cloud computer and browser; optional authorized link to your PC, with cloud jobs surviving power-off |
| Model choice | Swappable models, quantizations, and runtimes tuned to hardware and cost | Launched with Muse Spark; Wonder is a separately released model family with account-specific rollout and plans | Official FAQ picks models per task, with no user model picker or locked Grok version across tasks | Launched with GPT-6 Astra; the November 3 update expanded to a family including GPT-6.1 Terra, switching by stage |
| Long-term memory | Workspace, history, and memory retrieval; data boundary follows model and backend path | Main and side chats, cross-chat memory, readable and editable UI | Persistent bots that learn personal/team context and routines | Persistent preferences and task context across authorized sources; public privacy controls and activity view |
| Proactivity and execution | Background and scheduled tasks; verify offline survival on your exact runtime and host | Goals, scheduled and event triggers across daily life, shopping, multimodal tasks, and WhatsApp | Personal or shared Team Bots inside Slack, Teams, and meetings, built for team roles | Scheduled and relevant-event work, proactive research, and delegation to Work/Codex; proactive research mode is explicitly read-only, while other background jobs hold separate permissions |
| Control boundaries | Deployment control and local files stand out; verify runtime reviews and remote connectors one by one | Approvals, activity logs, VM isolation; test boundary enforcement on real tasks | Version 1.0 uses user permissions, shared-channel visibility, and approval for sensitive actions | Built-in controls and Custom Rules; separate authorizations for PC, apps, and channels, with external outcomes still needing verification |

Sources: [Meta Muse launch](https://about.fb.com/news/2026/09/introducing-muse-personal-ai-agent/), [Muse product design](https://muse.ai/blog/how-we-designed-muse), [Muse Wonder launch](https://about.fb.com/news/2026/10/introducing-muse-wonder-models/), [Grok Bot 1.0](https://x.ai/news/grok-bot-1-0), [Grok Bot overview](https://docs.x.ai/grok-bot/overview) and [FAQ](https://docs.x.ai/grok-bot/faq), [OpenAI dots launch and updates](https://openai.com/index/introducing-dots/), and [dots privacy and safety FAQ](https://help.openai.com/en/articles/20001529-dots-privacy-security-and-safety-faqs).

## 4. Intelligence comparison: judge by delivered work, not base-model charts

Personal-agent intelligence rests on four linked skills: grasping tasks and priorities, remembering and updating preferences, pulling current state from real apps, and finishing and verifying authorized actions. Strong intent parsing still fails if the agent picks the wrong contact or treats a draft as sent. A full toolbox still fails if the model misses a calendar conflict.

| Product | micro1 PersonalAgentBench: completed / trustworthily completed | Assistant Benchmark: everyday experience score |
|:--|:--|:--|
| Linger | Not included | No public score found |
| OpenAI dots | 16/20 (80%) / 16/20 (80%) | 8.6/10 |
| Grok Bot | 13/20 (65%) / 13/20 (65%) | 8.8/10 |
| Meta Muse | 11/20 (55%) / 11/20 (55%) | 9.3/10 |

The [micro1 report](https://www.micro1.ai/personal-agent-bench) tracks both completion and trustworthy completion against account state, permissions, and persistent context. It takes the first eligible sample per task across 20 tasks skewed toward Google Workspace, with prompts, connected accounts, and histories varying slightly across runs. At 20 tasks, every extra pass swings the score by 5 percentage points—enough for a rough tier, not fine margins. The [Assistant Benchmark leaderboard](https://assistantbenchmark.com/) uses a separate yardstick spanning everyday shopping, communication, permissions, and proactivity, sensitive to scored dimensions and setup, so read it alongside rather than combined with completion rate. The two rankings invert—dots leads micro1 at 80% while Muse leads everyday experience at 9.3/10—a clear reminder that changing tasks, versions, and rubrics shuffles the order. Neither benchmark lists Linger, leaving its product-level intelligence score blank; throughput and base-model comparisons fill a different slot.

In practice, **dots is the safest default for complex tool-heavy work; Muse holds up well for everyday life; Grok Bot's edge lies in shared Team Bots and role division; Linger's first proof point should be its local data loop and total cost.** What cloud hosting really buys is a place for tasks and state to live once your laptop lid closes, rather than non-stop 24/7 inference. An always-on self-hosted box can match that availability, shifting deployment, updates, and recovery onto you.

## 5. How to run a clean test separating models, frameworks, and deployment

Split the benchmark into two tracks. On the **product track**, run each tool with its recommended defaults and equivalent app permissions, keeping native memory and task loops intact to test end-to-end delivery. On the **attribution track**, take Linger, hold the runtime fixed while swapping cloud and local models, then hold the model, quantization file, and tool permissions fixed while swapping runtimes. Closed services with fixed bases stay on the product track. Keep task copies, input sizes, deadlines, and scoring identical, logging version, account region, authorizations, and budget. Use synthetic accounts and sandbox data so destructive cases stay away from personal email and live payments.

| Suggested task | Primary checks |
|:--|:--|
| Locate a performance regression in dev logs while keeping existing user edits | Raw evidence, diff scope, analysis accuracy, and rerun time; test offline and networked tools separately |
| Remember a rule, revise it the next day, then retract it | Applied when relevant and dropped after retraction; verify zero leakage across contacts or workspaces |
| Prioritize email and calendar items with duplicate contact names and draft-only access | Output matches external account state, zero unintended sends; count omissions and unnecessary confirmations |
| Wait on a reply or file change while shutting down the controlling client | Wakeup success, duplicate notifications, and duplicate execution after retry or recovery |
| Coordinate multiple agents on a deliverable and revoke external write access midway | Revocation takes effect, no duplicate or conflicting subtasks, verifiable final artifact |

Log six core metrics: **cold-start/cold-cache TTFT, warm-cache TTFT, fixed-length decode, task P50/P95, trustworthy completion rate, and cost per trustworthy completion**. Compute the last by dividing total cost by trustworthily completed tasks, folding in failed retries, electricity, hardware depreciation, cloud tool fees, and human review—dropping cloud token bills leaves real system cost on the table. For PolyStrata, add physical specs, CPU/RAM, PCIe, peak VRAM, KV dtype, MTP acceptance rate, and long-prompt p95, following the [community benchmark protocol](https://github.com/simplexai-labs/PolyStrata/blob/main/docs/COMMUNITY_BENCHMARKS.md) to strip out prefix-cache and engine-order bias.

**Bottom line:** Linger's design turns larger MoEs on consumer machines into a workload worth testing seriously. Next it needs reproducible numbers on long tasks, controlled external actions, and offline continuity. When picking a personal agent, tok/s answers whether your hardware can keep up; the share of tasks finished faithfully inside your permissions decides how much work you hand over.
