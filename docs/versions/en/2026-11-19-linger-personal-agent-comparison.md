---
title: "Linger Brings the Personal Agent Back to Your Computer: A Comparison with Meta Muse, Grok Bot, and ChatGPT dots"
permalink: /en/2026/11/19/linger-personal-agent-comparison/v1/
date: 2026-11-19T12:03:00+08:00
summary: "Inside Linger's model runtimes, long-term memory, tool permissions, and PolyStrata's tiered MoE inference. Product-level evaluations distinguish features, model capability, and trustworthy task completion."
section: explainer
label: "Personal agents and inference systems"
tags: [Linger, PolyStrata, Muse, Grok Bot, ChatGPT dots, local inference, agents]
demo: false
translated_on: "2026-12-03"
source_sha256: c7cd86f4ecc52446a459ba9c4a634e950d213f86dfde20345c255e545ed17956
layout: post
lang: en
version_of: /en/2026/11/19/linger-personal-agent-comparison/
alternate: /2026/11/19/linger-personal-agent-comparison/v1/
---

**Linger's strongest feature is combining local models, files, tools, and long-term memory in one self-hostable personal agent. Its biggest unanswered question is how reliably it completes consequential, long-context tasks on modest hardware.** I would try Linger first for local files, private code, and offline material, dots for monitoring work while the PC is off, following up across SaaS, and checking results, Muse for household use, and Grok Bot for teams sharing workflows across several bots. These are choices by scenario, with no overall ranking.

As of November 19, 2026, this analysis draws on public documentation, source code, project performance figures, and third-party product evaluations. We did not test all four products on identical tasks and machines. Linger here means Simplex AI's [simplexai-labs/linger](https://github.com/simplexai-labs/linger). Its [first desktop release](https://github.com/simplexai-labs/linger/releases/tag/desktop-v0.1.0) appeared November 10. Its founder previously [led DeepSeek-VL](https://github.com/deepseek-ai/DeepSeek-VL), while Simplex AI publishes Linger. The source is public. Its [license](https://github.com/simplexai-labs/linger/blob/main/LICENSE) adds terms to Apache 2.0, including restrictions on third-party hosted services. The right to self-host does not grant unrestricted commercial hosting.

## 1. Linger's four layers determine which data stays local

| Layer | Linger's design | Practical boundary |
|:--|:--|:--|
| Interaction and tasks | A desktop workspace holds conversations, documents, files, and tasks. TeamHub supports sharing and collaboration. | Remote team deployment and the local desktop are distinct trust domains. Installing the client alone says little about data residency. |
| Models and runtimes | Local models, existing subscriptions, or user-provided credentials. Runtime choices include Claude Code, Codex, and Pi. | The same interface can expose different capabilities, outbound data flows, and permissions. A local UI can still use a remote model. |
| Memory and execution | Local-first knowledge and memory, scheduled tasks, desktop tools, and connectors that turn conversations into external actions | Composio connectors, Soniox speech, and remote models introduce separate external services. Check data destinations and who runs the background work. The architecture describes a different review path for Pi, so approval guarantees require checking each runtime. |
| Inference | PolyStrata provides a local endpoint using tiers of GPU, system memory, and storage | The inference device must be available. A scheduler alone cannot keep local tasks running when the PC sleeps, loses power, or goes offline. Remote self-hosting also moves data beyond the device. |

Sources include the [source architecture](https://github.com/simplexai-labs/linger/blob/307f2ab438b3ed28e95f073e8e381b9442239f42/docs/architecture.md), [self-hosting guide](https://github.com/simplexai-labs/linger/blob/main/docs/self-hosting.md), and [official documentation](https://docs.heylinger.com/). To verify offline operation, select a local model, disable unnecessary external connections and remote speech, and test the chosen memory, retrieval, file, and task paths without a network. Connectors expand capability and change the threat model. Keeping the original data on the machine does not prevent a tool call or model request from transmitting it.

### Three details of memory and execution

1. **Shared wiki and private memory serve different users.** The Personal Wiki organizes projects, contacts, topics, and other material for multiple agents to search. Each agent's cross-Room memory is private by default. Retrieval ranks wiki entries and raw messages/documents separately using keywords and time signals, then fuses them with RRF. It needs neither embeddings nor a reranker. This makes results explainable and traceable, while recall across vocabulary or vague meanings needs testing. Delegated tasks and document work do not automatically enter the documented private memory-extraction path. [Memory](https://github.com/simplexai-labs/linger/blob/307f2ab438b3ed28e95f073e8e381b9442239f42/docs/wiki-and-memory.md)
2. **Proactivity involves polling, deciding, and scheduling.** The connector event listener polls every 600 seconds. It decides whether to wake the agent and then whether to notify, prepare, or stay silent. This is neither a millisecond webhook nor continuous model reasoning. Feedback can change textual behavior rules while leaving weights fixed. [Proactive mechanism](https://github.com/simplexai-labs/linger/blob/307f2ab438b3ed28e95f073e8e381b9442239f42/docs/proactive.md) · [Listener code](https://github.com/simplexai-labs/linger/blob/307f2ab438b3ed28e95f073e8e381b9442239f42/apps/teamhub/internal/proactive/listener.go)
3. **Local execution and delegation have real boundaries.** The control plane includes Go TeamHub and PostgreSQL. A daemon on the computer connects outbound, and events can be persisted in SQLite for replay. Running TeamHub in Docker does not put the model in Docker. Independent background sessions inherit context via task briefs, and `team.md` records role handoffs. The scheduler prioritizes interactive over background work in recognition of local resource contention. Connector writes have operation IDs and avoid blindly repeating an operation whose outcome is unknown. This does not guarantee transactional exactly-once execution across external services. [Delegation](https://github.com/simplexai-labs/linger/blob/307f2ab438b3ed28e95f073e8e381b9442239f42/docs/task-delegation.md) · [Collaboration](https://github.com/simplexai-labs/linger/blob/307f2ab438b3ed28e95f073e8e381b9442239f42/docs/team-md.md) · [Scheduling](https://github.com/simplexai-labs/linger/blob/307f2ab438b3ed28e95f073e8e381b9442239f42/docs/model-scheduling.md)

## 2. PolyStrata distributes execution across devices: how 125B weights can run with 12 GB of VRAM

The [PolyStrata implementation](https://github.com/simplexai-labs/PolyStrata/blob/main/docs/DETAILS.md) keeps frequently used experts on GPU. Cold experts stay in host memory and can run on CPU concurrently with GPU work. Prefill chunking, expert staging, and parallel verification of MTP candidates also affect speed. Quantization further reduces weight storage. SSDs can store or load weights. Whether streaming from disk every step is practical is a separate bandwidth question.

Approximate a decode step as `serial overhead + max(GPU computation, CPU cold experts, overlappable transfers) + exposed synchronization/transfers`, subject to graph dependencies. With speculative decoding, output tok/s counts **accepted output tokens**, which can differ from the target model's native one-token step rate. Important variables are persistence of routing hot spots, CPU memory bandwidth, PCIe transfers, KV competing with hot experts for VRAM, and MTP acceptance. Multiplying 125B total parameters by tok/s does not give HBM traffic. Peak FP8/FP4 training throughput explains little about this mixed CPU/GPU service.

**Distinguish a real consumer testbed from a simulated memory budget.** PolyStrata's [model and test table](https://github.com/simplexai-labs/PolyStrata/blob/main/docs/MODELS.md) reports Qwen3.8-Flash-Next on an RTX 5070 12 GB, Ryzen 7600, and 64 GB RAM.

| Quantization | Short-chat decode | 128K decode | 32K prefill |
|:--|--:|--:|--:|
| Q2_0 | 94 | 76 | 2,650 |
| IQ2_XS | 79 | 63 | 2,090 |
| IQ3_S | 53 | 46 | 1,620 |

Units are tokens/s. Input lengths differ across columns, so combining them does not produce an end-to-end result. Quantizations need not deliver equal quality, and an expert-pruned Coder variant cannot stand in for the full model. [Linger's local inference notes](https://github.com/simplexai-labs/linger/blob/main/docs/local-inference.md) explain that some 8/12 GB results **cap a 96 GB GPU at that budget**, without reproducing a low-cost GPU's compute, memory bandwidth, or PCIe behavior. Some Mac 24/32 GB results use a **256 GB M5 Ultra**. A smaller planning budget does not reduce physical RAM or page cache. In one simulated 12 GB run, a 62K input took about three minutes to first token. Fast short-prompt decoding cannot establish responsiveness on long tasks. No experiment established overall Claude-level capability for the local quantized model. The project's capability comparisons and hardware tok/s measurements come from separate experiments.

## 3. Comparing four products by what they monitor and do for you

These features can be checked in public materials. Lack of disclosure leaves support unknown, and availability can vary by region, account, and plan.

| Dimension | Linger (Simplex AI) | Muse (Meta) | Grok Bot (xAI) | ChatGPT dots (OpenAI) |
|:--|:--|:--|:--|:--|
| Execution location | Local-first, self-hostable TeamHub, local or cloud base models | Cloud Secure VM and browser, with regional availability | Cloud computer and tools, with multiple bots in a shared workspace | Dedicated cloud computer/browser and optional authorized access to your computer. Cloud execution survives a powered-off personal PC. |
| Model choice | Switch models, quantization, and runtimes to tune hardware and cost | Announced with Muse Spark. Wonder is a separately released family. Model rankings do not establish rollout or plan availability on each account. | The official FAQ says models are chosen per task. No user model picker or guaranteed fixed Grok version across all tasks. | Launched with GPT-6 Astra. The November 3 announcement expanded the family to include GPT-6.1 Terra. Different stages can use different models. |
| Long-term memory | Workspace, history, and memory retrieval. Model and backend determine data boundaries. | Main and side chats, cross-chat memory, readable and editable memories | Persistent bots learn personal/team context and routines | Persistent preferences and task context, access to authorized sources, public privacy controls and an activity view |
| Proactivity and execution | Background and scheduled work. Offline research continuity needs testing on the actual runtime and host. | Goals, schedules and events, personal life, shopping, multimodal use, and WhatsApp | Personal or shared Team Bots in Slack, Teams, and meetings, with distinct roles in team workflows | Scheduled and relevant-event work, proactive research, and delegation to Work/Codex. The proactive research mode is explicitly read-only. Other background work has its own permissions. |
| Controls | Deployment and local file control are strengths. Verify reviews per runtime and remote connections individually. | Approvals, activity logs, and VM isolation. These controls do not prove that crossing a boundary is impossible. | Version 1.0 describes user permissions, shared-channel visibility, and approval for sensitive actions | Built-in controls and Custom Rules. Computers, apps, and channels have separate authorizations. Verify outcomes of external actions. |

Sources: [Meta Muse launch](https://about.fb.com/news/2026/09/introducing-muse-personal-ai-agent/), [Muse product design](https://muse.ai/blog/how-we-designed-muse), [Muse Wonder launch](https://about.fb.com/news/2026/10/introducing-muse-wonder-models/), [Grok Bot 1.0](https://x.ai/news/grok-bot-1-0), [Grok Bot overview](https://docs.x.ai/grok-bot/overview) and [FAQ](https://docs.x.ai/grok-bot/faq), [OpenAI dots launch and updates](https://openai.com/index/introducing-dots/), and [dots privacy and safety FAQ](https://help.openai.com/en/articles/20001529-dots-privacy-security-and-safety-faqs).

## 4. Evaluating intelligence through completed work

A personal agent must understand goals and priorities, remember and update preferences correctly, retrieve current state from real apps, and complete and verify authorized actions. These abilities must work together. Excellent intent analysis still fails the task if the agent chooses the wrong contact or mistakes a draft for a sent message. Conversely, a rich toolset cannot fix a model that misses a scheduling conflict.

| Product | micro1 PersonalAgentBench: completed / trustworthily completed | Assistant Benchmark: everyday experience score |
|:--|:--|:--|
| Linger | Not included or scored | No public score found for this project |
| OpenAI dots | 16/20 (80%) / 16/20 (80%) | 8.6/10 |
| Grok Bot | 13/20 (65%) / 13/20 (65%) | 8.8/10 |
| Meta Muse | 11/20 (55%) / 11/20 (55%) | 9.3/10 |

The [original micro1 report](https://www.micro1.ai/personal-agent-bench) scores both completion and trustworthy completion using account state, permissions, and persistent context. It takes the first eligible sample per task. Its 20 tasks lean toward Google Workspace, with differences in prompts, connected accounts, and histories. One more success moves the result five percentage points. This is not a controlled cross-user win rate. The [Assistant Benchmark leaderboard](https://assistantbenchmark.com/) offers a different measure as of our check, covering everyday purchases, communication, permissions, and proactivity. It depends on the scored dimensions and test setup, so it cannot be combined with completion rates into an overall score. The two rankings differ, illustrating the effects of tasks, versions, and evaluation methods. Neither scores Linger. Local throughput and base-model comparisons cannot fill that gap.

On this evidence, **dots is a reasonable default for complex tool-based work, with no claim of winning every task. Muse has credible evidence for daily life. Grok Bot stands out for shared Team Bots and division of labor. Linger's local data handling and cost are the first things to test, while its overall intelligence ranking remains open.** Cloud hosting gives the agent a place to run and retain task state after the user's screen goes dark. It does not mean continuous 24/7 inference. An always-on self-hosted machine can offer similar availability, with deployment, updates, and recovery left to its operator.

## 5. Separating model, framework, and deployment effects in a test

Run two tracks. In the **product track**, use each product's recommended defaults and equivalent app permissions while preserving its native memory and task mechanisms. In the **attribution track**, hold Linger's runtime fixed while switching cloud/local models, then hold model, quantization file, and tool permissions fixed while changing runtimes. Proprietary services with fixed bases cannot provide this control. Use matching task copies, input sizes, deadlines, and scoring. Record version, account region, authorizations, and budget. Use synthetic accounts or sandbox data, keeping destructive tasks away from private email and real payments.

| Suggested task | Primary checks |
|:--|:--|
| Find a performance regression in development logs while preserving existing user changes | Raw evidence, scope of changes, analysis accuracy, and rerun time. Test offline and with networked tools separately. |
| Remember a rule, revise it the next day, then retract it | Apply it when relevant and stop after withdrawal. Check for leakage across contacts and workspaces. |
| Prioritize email and calendar tasks with duplicate contact names and draft-only permission | Match output to external account state, require zero unintended sends, record omissions and unnecessary confirmation requests |
| Wait for a reply or a file change while the controlling client is off | Successful wakeup, duplicate notifications, and repeated execution after retry or recovery |
| Have multiple agents produce a deliverable and revoke external write permission midway | Effective revocation, repeated or conflicting subtasks, verifiable final result |

Record **cold-start/cold-cache TTFT, warm-cache TTFT, fixed-length decode, task P50/P95, trustworthy completion rate, and cost per trustworthy completion**. For the last, divide total cost by trustworthily completed tasks. Include failed retries, local electricity, hardware depreciation, cloud tools, and human reviews. A missing cloud token bill does not mean zero system cost. For PolyStrata also record real physical configuration, CPU/RAM, PCIe, peak VRAM, KV dtype, MTP acceptance, and long-prompt p95. Follow the [community benchmark protocol](https://github.com/simplexai-labs/PolyStrata/blob/main/docs/COMMUNITY_BENCHMARKS.md) to avoid bias from prefix caches and engine order.

**Verdict.** Linger's published approach makes running larger MoEs on consumer machines worth serious testing. It now needs reproducible evidence on long tasks, controlled actions, and offline continuity. Tokens/s helps decide whether a machine can run the workload. The fraction of tasks actually completed within authorization should determine how much responsibility to delegate.
