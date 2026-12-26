---
title: "DeepSeek Super-agent Source Deep Dive: From an Event Stream to Bounded Collaboration"
permalink: /en/2026/11/03/deepseek-superagent-source-analysis/
date: 2026-11-03T20:40:00+08:00
summary: "A close read of event intake, ticket authorization, concurrency, and recovery in DeepSeek's research prototype, paired with experiment data and field reports to weigh the gains, costs, and limits of long-running agents."
last_modified_at: "2026-12-22"
section: explainer
label: "Source analysis"
tags: ["DeepSeek", "Agents", "Open source"]
demo: false
sources:
  - title: "Project philosophy"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/000-philosophy.md"
  - title: "Pinned revision"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/tree/8c32a9dc5d72c033816c6a8110b37f40cf94fba4"
  - title: "Design article mirror"
    url: "https://xitter.cf/DeepSeekHarness/article/2116857257245987236"
  - title: "README, lines 3–9"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/README.md#L3-L9"
  - title: "Role model implementation"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/role-models.ts#L8-L43"
  - title: "Domain model"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/001-domain.md"
  - title: "Engine entry point"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/engine.ts#L19-L48"
  - title: "Trigger intake and fan-out"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/intake.ts#L19-L60"
  - title: "Admission and authorization code"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L167-L240"
  - title: "Authorization documentation"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/002-authorization.md"
  - title: "Default configuration"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L79-L95"
  - title: "Direction checks and assessment validation"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L18-L60"
  - title: "Default proactive rules"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L62-L65"
  - title: "Mandate data structure"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/model.ts#L125-L133"
  - title: "Validation before resumption"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/tickets.ts#L246-L269"
  - title: "Ownership of follow-up messages"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/002-authorization.md#subscriptions-continuing-existing-work"
  - title: "Policy change notification"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/tickets.ts#L196-L207"
  - title: "Revalidation implementation"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L213-L240"
  - title: "Executor implementation"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/executor/dsh.ts#L24-L110"
  - title: "Concurrency rules"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#concurrency"
  - title: "Execution and background tasks"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#the-executor"
  - title: "Main session tools and wait limits"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#main-session-tools"
  - title: "SQLite Store"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/store.ts#L51-L89"
  - title: "Persistent effects"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/effects.ts#L40-L68"
  - title: "Outbox"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/outbox.ts#L21-L51"
  - title: "GitHub channel"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/sources/github-channel.ts#L18-L46"
  - title: "Feishu channel"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/sources/feishu-channel.ts#L19-L27"
  - title: "Restart and recovery"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#restart"
  - title: "Ticket stages"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#ticket-stages"
  - title: "Persistence structure"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#persistence"
  - title: "Model read interface"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#read-resources"
  - title: "memory.ts"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/memory.ts#L1-L16"
  - title: "Current retention behavior"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#L482-L486"
  - title: "Commentary by Ruohang Feng"
    url: "https://vonng.com/ai/ds-super-agent/"
  - title: "Individual field report"
    url: "https://geekcoding101.com/posts/deepseek-dsh-superagent-deep-dive"
  - title: "Anthropic engineering article"
    url: "https://www.anthropic.com/research/managed-agents"
  - title: "Session permission settings"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/sessions.ts#L137-L154"
  - title: "Merge rules"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#merging"
  - title: "Independent deployment health check"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/006-deployment.md#L133-L141"
  - title: "Execution directory and process setup"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/executor/dsh.ts#L242-L261"
translated_on: "2026-12-22"
source_sha256: "c55fa84bbaa335e4fed6e87fe32714dcced50d1c1df68acb2a3b2a7b945b4e06"
---

DeepSeek's open-source `dsh-superagent-prototype` goes straight at a practical engineering bottleneck: once a coding agent can fix a bug alone, dispatching and coordination take over as the real drag on the team. Requests keep rolling in—who picks them up? How do an issue, a group chat, and a code review stay tied to the same piece of work? If feedback arrives days after completion, should the agent reopen the old task or file a new one? And after a restart, how do you stop duplicate replies and repeated edits?

The sharpest move in this prototype is modeling **work state, authorization grounds, and human attention** directly in data. Which messages warrant action, why work is allowed to start, who owns follow-ups, and when a person has to step in all sit in explicit structures. Improvising inside a chat window collapses under that load. [Project philosophy](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/000-philosophy.md)

That points to the next fault line for agent products. Raw model capability is already on the table; the winner will be the system that turns it into durable, traceable workflows that interrupt people less often.

This walkthrough is a static reading of source and docs at commit `8c32a9dc5d72c033816c6a8110b37f40cf94fba4`. For the accompanying design article, I used a public third-party English mirror marked as a machine translation of the Chinese original. [Pinned revision](https://github.com/deepseek-ai/dsh-superagent-prototype/tree/8c32a9dc5d72c033816c6a8110b37f40cf94fba4) · [Design article mirror](https://xitter.cf/DeepSeekHarness/article/2116857257245987236)

## 1. Separate the model, the Harness, and the prototype

The repository README is blunt: this is a reference research prototype, neither an official DeepSeek product nor production-ready software. The public code has been cleaned up, diverges from both the internal version and the design article, and leaves part of the article unimplemented. [README, lines 3–9](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/README.md#L3-L9)

Split the stack into three layers before reading code:

- **Model**: handles comprehension, reasoning, and generation. This repo ships no new weights and involves no training.
- **DeepSeek Harness**: the runtime layer providing sessions, tools, model calls, and background tasks.
- **dsh-superagent**: a bundle running on the Harness that listens to one GitHub repository (with optional Feishu support), turns messages into authorized tickets, and coordinates execution and replies.

`src/app/role-models.ts` reinforces that boundary: the host resolves provider, model, and reasoning effort to set a role model for each new session while leaving the global default untouched. Coordination and execution can run on different models, bounded by whatever connections the Harness actually provides. [Role model implementation](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/role-models.ts#L8-L43)

Scheduling quality measures the software shell wrapped around the model, entirely separate from whether the model itself got better at coding. What follows is what that shell concretely adds.

## 2. A ticket ledger sits at the center of the code

Draw two boxes labeled Router and Worker and you miss where the engineering weight actually sits.

`docs/001-domain.md` defines a domain model shared across code, tools, and UI: a Source feeds external events, a Trigger is an immutable event, a Thread orders events inside one discussion, a Ticket is an authorized unit of work, a Mandate records the scope and basis of authorization, an Assignment hands a ticket to an executor, and a Subscription binds a ticket to a discussion. [Domain model](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/001-domain.md)

The core design move is **decoupling tickets, discussions, and model sessions**.

One thread can spawn several jobs, and one ticket can subscribe to several threads. A ticket can take multiple assignments and resume after completion. A model session finishing a turn says little about whether the real task is done, so Ticket state tracks progress independently instead of reusing Session state as a project tracker.

That fixes a common failure mode: work status should follow business facts, not whether the model stopped streaming tokens. Code sitting in review and a finished task are distinct states. Blur them together and a human has to re-parse every approval, CI ping, and follow-up comment by hand.

Tracing `src/core/engine.ts` and `src/core/intake.ts` gives the full event pipeline:

1. A Source converts a platform event into a Trigger; intake deduplicates and checks source scope first.
2. The Trigger is persisted and fanned out to tickets subscribed to that Thread as follow-up context.
3. Human messages unclaimed by an executor, plus other events needing independent judgment, enter the Eval path.
4. Once admitted, the system creates a Ticket with a Mandate and launches an executor through an Assignment.
5. Execution writes back a structured report that drives outgoing replies and state transitions.

Step 2 deliberately runs before deciding whether to open new work. Code review notes, CI events, and follow-up chat go straight to active tickets instead of paying for a fresh dispatch pass on every message. [Engine entry point](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/engine.ts#L19-L48) · [Trigger intake and fan-out](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/intake.ts#L19-L60)

In my view, this ledger beats "multiple agents chatting in a room" by a wide margin. Models churn fast; a team always needs to trace where a request went, why it got accepted, and who owns it right now.

## 3. Proactive work splits deterministic gates from semantic judgment

"Proactive" sounds like letting the model act on whatever catches its eye. The public default is far tighter.

The first gate is deterministic code: source, sender, direct `@` mention, allowlists, bot identity, and source admission settings. Only messages that clear it reach the model for semantic judgment: is this a concrete request, is the direction settled, and does it match written team rules? Explicit requests and inferred candidates travel separate paths—a bot emitting instruction-like text fails the identity gate and never acquires explicit-requester status. [Admission and authorization code](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L167-L240)

Inferred candidates support three modes: `off` drops them, `observe` logs the verdict without executing, and `auto` lets qualifying ones run. **The default is `observe`.** Eligible explicit requests still execute normally, so a team can watch what the system would have picked up before turning on proactive runs. [Authorization documentation](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/002-authorization.md) · [Default configuration](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L79-L95)

`directionAllowed()` holds the stricter bar for inferred candidates. The model must supply a structured verdict confirming intent to implement, a settled goal, and zero open design decisions, while matching at least one enabled rule with intent evidence. The host validates field completeness; a bare "seems worth doing" gets rejected. Eligible explicit requests bypass individual proactive-rule matching through `orchestrator_route`. [Direction checks and assessment validation](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L18-L60)

The default proactive rules stay just as narrow: copy tweaks, punctuation, fixes to existing translations, and narrowly specified visual adjustments. The code explicitly separates "someone thinks this looks ugly" from "there is an actionable fix," stopping the model from turning a gripe into a redesign. [Default proactive rules](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L62-L65)

That split is clean engineering: code enforces identity, mode, and schema completeness; the model handles intent and context, boxing probabilistic calls inside inspectable checks. Structured fields make every decision auditable, while accuracy still rides on how well the model judges whether a goal is truly settled—which is exactly why `observe` mode earns its keep as a calibration phase for collecting false positives and tightening rules.

## 4. A Mandate carries authorization across the task lifecycle

Where this repo leaves typical agent demos behind is how permission behaves after a ticket starts.

A Mandate captures the policy version at intake, scope of work, request strength, matched rules, and source sender identity. Closing the ticket keeps that record intact. A later human message can resume an eligible closed ticket once it passes revalidation against current policy. A human stop revokes the Mandate on the spot; resuming requires fresh admission. [Mandate data structure](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/model.ts#L125-L133) · [Validation before resumption](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/tickets.ts#L246-L269)

The system remembers what you asked for and checks whether that approval still holds before restarting old work. On coding tasks that stretch across days and review cycles, that beats re-evaluating every message from scratch.

The companion rule is strict: **new context leaves authorization unchanged.** Bot comments, CI results, and casual discussion in a subscribed thread reach the executor strictly as context inside the original ticket scope. If the executor decides a new request spills outside scope, it sends the message back to the main session to re-route; it only re-enters Eval once no other ticket claims ownership.

Explicit ownership also kills double handling. Once an executor owns a human follow-up, the main session is locked out of independently accepting, attaching, ignoring, or re-evaluating it—one owner decides the next move. [Ownership of follow-up messages](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/002-authorization.md#subscriptions-continuing-existing-work)

Watch the exact behavior on policy updates: candidates mid-evaluation are invalidated and requeued, and affected active tickets get a change notice, while in-flight tasks run to their natural stopping point. Closed tickets hit Mandate revalidation when someone tries to resume them. So this manages ticket-level authorization lifecycle; tool-call-level real-time revocation lives outside this layer. [Policy change notification](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/tickets.ts#L196-L207) · [Revalidation implementation](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L213-L240)

I would enforce permissions in three separate layers: business state keeps the authorization record, the execution runtime bounds real capabilities, and the code host enforces review and merge gates. Handing all three to prompts gives you a nice diagram with zero real teeth.

## 5. Concurrency puts human interruptions ahead of new jobs

Each Ticket gets its own Executor Session and working directory; executors handle implementation details while the main session coordinates. The default caps ordinary workers at 3 and reserves 1 dedicated slot for human follow-ups or status checks, so a flood of new jobs can never starve a person trying to steer an existing task. [Executor implementation](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/executor/dsh.ts#L24-L110) · [Concurrency rules](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#concurrency)

That is the right trade-off. High throughput buys you nothing if saying "hold on" hits a busy signal every time.

Long shell commands get treated as a responsiveness problem too. Router and worker presets cap foreground shell waits at 5 seconds; anything slower drops into the background and reports back as an event. New input gets picked up at the next inference step and scheduling tick instead of waiting behind a long build. [Execution and background tasks](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#the-executor)

The main session carries wait limits too, though "coordinator stays out of heavy code reading" is enforced softly: the public main session still keeps some shell and read tools, and the docs openly note prompt rules play a part. Whenever you read an agent architecture diagram, check which boundaries are enforced by code, by presets, or just by prompts. [Main session tools and wait limits](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#main-session-tools)

## 6. Reliability rests on durable side effects and visible failures

Most multi-agent failures happen after the model finishes deciding—the exact part demos sweep under the rug. Crash between accepting a ticket and spawning an executor: does the job vanish? Lose the network after posting a reply: does a retry send a duplicate? Finish the patch before recording completion: does restarting redo the edit?

The prototype answers with transactional state and an effect queue. `src/app/store.ts` runs SQLite with WAL and `synchronous=FULL`, committing business state and pending effects in one transaction before touching external systems. `src/app/effects.ts` handles keyed coalescing, generation checks, retries, and backoff. [SQLite Store](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/store.ts#L51-L89) · [Persistent effects](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/effects.ts#L40-L68)

Outgoing messages pass through a separate Outbox tracking pending, sent, and dropped states, among others. Messages from the same ticket to the same conversation normally drain in order; once a head message fails 3 times in a row, it gets flagged so it stops head-of-line blocking later replies. GitHub checks message markers and Feishu passes idempotency IDs to drive down duplicate sends on retry. [Outbox](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/outbox.ts#L21-L51) · [GitHub channel](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/sources/github-channel.ts#L18-L46) · [Feishu channel](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/sources/feishu-channel.ts#L19-L27)

Comments, git pushes, and remote API calls still sit outside the local SQLite transaction boundary. When a network blip leaves the outcome ambiguous, recovery has to check external truth. The repo's own restart docs tell executors to inspect the working directory, git history, and GitHub before repeating any action. [Restart and recovery](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#restart)

Equally practical is making failures loud. `ready`, `blocked`, `failed`, waiting for an answer, and delivery failure stay distinct states; the panel reads structured records to decide what needs a human. A failed step stays failed—no amount of smooth follow-up prose flips it green. Operators can glance at the board and tell what awaits review, what needs input, and what is humming along in the background without reading entire session transcripts. [Ticket stages](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#ticket-stages)

## 7. Storing business facts and building long-term memory are separate problems

Skip the "permanent memory" hype—what the code actually implements is much more specific.

The public build persists business records: Triggers, Threads, Tickets, Decisions, authorization grounds, delivery receipts, and versioned configuration. Session history stays inside the Harness. The model fetches tickets, messages, threads, and reports by resource ID using compact previews and pagination so one lookup stays out of the context ceiling. [Persistence structure](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#persistence) · [Model read interface](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#read-resources)

That handles resuming work across turns cleanly, while leaving long-term knowledge synthesis unsolved. One quick gotcha in the tree: `src/core/memory.ts` is an in-memory repository for domain tests and ephemeral Engine instances, unrelated to learned long-term memory. [memory.ts](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/memory.ts#L1-L16)

The docs are upfront about retention too: no cleanup job exists yet, so several state tables grow without bound—an ops bill waiting to arrive in long-running deployments. [Current retention behavior](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#L482-L486)

Keeping every record forever only answers "is the data still there?" Real long-term memory has to crack retrieval, expiration, and boundaries: what to pull back, what went stale, and what stays fenced off across permissions. The longer a system runs, the harder conflict resolution, forgetting, and permission drift bite; stuffing more context into the prompt won't buy better judgment.

## 8. Experiments show scheduling gains—and a token bill

Section 7.1 of the design article reports end-to-end scheduling runs: roughly 300 messages per round with about 20 work requests, 5 runs per design, and a time-consuming tool standing in for coding. Completion time runs from request to result message, and cache-read tokens sum across every session. The benchmark tests orchestration and scheduling; real code quality sits outside what it measures. [Experiment, section 7.1, third-party mirror](https://xitter.cf/DeepSeekHarness/article/2116857257245987236)

| Design | Completion time p50 | Completion time p95 | Cache-read tokens per round |
| --- | ---: | ---: | ---: |
| Super-agent | 12.4 min | 15.7 min | 23.2M |
| Without direct delivery | 12.6 min | 15.5 min | 31.8M |
| Single session with subagent, neutral prompt | 20.4 min | 29.5 min | 6.1M |
| Single session with subagent, delegation-first prompt | 13.8 min | 29.0 min | 10.8M |

First takeaway: **reliable delegation is performance**. With a neutral prompt, the single-session design drags p50 to 20.4 min and p95 to 29.5 min. Push delegation in the prompt and p50 drops to 13.8 min, yet the p95 tail stays stuck at 29.0 min. User-facing latency tracks more than token speed; requests stalling inside a coordinator session and unrelated chatter interrupting work dominate the tail.

Second, read the cost column alongside latency. Dedicated sessions burn context: Super-agent cuts p95 to 15.7 min at the price of 23.2M cache-read tokens per round, more than double the delegation-first single session. Speed and resource efficiency are separate axes. Pricing the real bill also needs output tokens, uncached input, model rates, and external tool costs missing from this table.

Third, watch direct delivery closely. Completion times with (12.4 / 15.7 min) and without (12.6 / 15.5 min) direct delivery are essentially tied; the entire win shows up in cache reads. Measured against the without-direct-delivery baseline, enabling it trims reads by about 27%. Flip the denominator to the with-direct-delivery figure and turning it off adds about 37%—same numbers, so keep the denominator straight when quoting them.

Five simulated runs only take you so far. For real engineering adoption, I would track correctness, regressions, human review time, rework rate, and total cost on live repositories. To measure human attention saved, count interruptions, takeovers, and false alerts directly rather than using p95 latency as a rough proxy.

## 9. Community debate hinges on how explicit work context stays

External discussion so far consists of architectural essays and small trials—early days, with zero consensus.

Ruohang Feng gives asynchronous dispatch its due, then pushes for explicit work context: a global Router should not be left guessing repository, machine, rules, permissions, and decision history. He favors anchoring context in group chats or project spaces and having multiple models collaborate around portable shared state. [Commentary by Ruohang Feng](https://vonng.com/ai/ds-super-agent/)

The product instinct is sharp. You can hide raw Sessions from users while keeping project, runtime environment, and permissions front and center. Hiding plumbing and exposing business boundaries fit together fine.

Checking the source, though, the prototype already goes past "one Router guessing everything"—Sources, Threads, Tickets, Mandates, and Subscriptions are explicit objects. The harder question shows up at scale: when one repo grows into multiple projects and teams, do those mappings and permissions stay legible? How much explicit UI and deterministic policy will the model need to hold scope straight?

GeekCoding101 published a small-repo trial run on an Apple Silicon Mac: about 25 minutes to the first ticket, about 1 minute 42 seconds for a PR with a regression test, and $0.06 in self-reported API spend. The trial ran a handful of preset issues against commit `6337fc8`, earlier than the snapshot analyzed here. [Individual field report](https://geekcoding101.com/posts/deepseek-dsh-superagent-deep-dive)

It confirms the loop—intake, fix, follow-up, resume—works end to end. Move to a larger repo and task size, verification effort, and cache behavior shift, so both runtime and cost need to be measured fresh.

On the vendor side, Anthropic's April 2026 Managed Agents engineering post draws a parallel split across durable session logs, the Harness, and the execution environment, stressing independent component recovery and keeping credentials outside the execution environment. [Anthropic engineering article](https://www.anthropic.com/research/managed-agents)

The industry convergence is hard to miss: long-running agent engineering is migrating toward state, execution environments, and identity boundaries outside the session. Products pick different entry points and still collide with the same recovery and isolation problems. Picking a winning architecture is still premature.

## 10. Security boundaries decide where this prototype fits

The public repo lays out the risk plainly: the Executor runs commands under the operator's OS identity with per-command approval off. Working directories and command wrappers act as default environments with zero security isolation, matching the broad-permission execution mode wired up in code. [Execution documentation](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#the-executor) · [Session permission settings](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/sessions.ts#L137-L154)

Merge policy splits along soft and hard lines too. Delivery instructions can ask for review and restrict auto-merges, yet the host ships zero dedicated merge-decision logic. Real enforcement belongs in repository branch protection and platform controls. [Merge rules](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#merging)

Admission checks, Mandates, version stamps, and audit logs answer "why was this job allowed?" Machine isolation answers the harder question: "when the decision goes wrong, what is the blast radius?"

If your team evaluates a prototype like this, fence off the trusted scope first: run inside isolated environments under least-privilege accounts, strip production credentials out of the executor, and gate high-impact actions outside the model. Stress-test three spots before rollout: how untrusted external messages behave inside context, whether data leaks across tasks, and whether stop or revocation actually halts subsequent actions. Build hard walls instead of betting on prompt compliance.

Keep health metrics separate too. A live process and a working recovery queue only verify the plumbing; an agent can stay technically healthy while spinning in futile loops. Track operational uptime and actual semantic progress on separate gauges.

## 11. Next steps should target verifiable gaps

The design article sketches an independent Watchdog, decoupled execution and state, Router scaling, long-term memory, and cross-boundary agent collaboration—all beyond what the public bundle currently ships. [Design article, sections 5–8, third-party mirror](https://xitter.cf/DeepSeekHarness/article/2116857257245987236)

Two specifics are worth getting straight. The public build already includes health status, retries, and background-task controls, and the deployment guide walks operators through scheduling an hourly health check in a separate Harness profile. Ops monitoring is there; semantic progress supervision is still missing. Likewise, the public plugin executes inside local directories and local processes with no control plane for remote-machine registration, offline reconnect, or cross-device scheduling—leaving what the full Harness supports outside the view of this bundle. [Independent deployment health check](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/006-deployment.md#L133-L141) · [Execution directory and process setup](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/executor/dsh.ts#L242-L261)

Reading the gaps straight out of the source, five tracks matter more than asking how many extra agents you can stack:

**First, move from recovery to progress detection.** Today's state machine logs failures, retries, and waits; next it needs to spot goal drift and low-value loops. Bound the supervisor's own authority, error rate, and stop conditions too, or monitoring just piles on fresh automated noise.

**Second, move from single-repo context to explicit workspaces.** Bind repository, execution host, human permissions, and delivery rules cleanly to each workspace. Cross-project handoffs need audit trails rather than a bloated Router context; design sharing and isolation as first-class primitives.

**Third, pair ticket authorization with execution capability limits.** Recording a Mandate is step one; high-risk actions need independent permission checks, reliable revocation, and credential isolation. Whenever the ledger diverges from runtime capability, the system can know it should stop and still hold the keys to keep going.

**Fourth, add governance to long-lived state.** Retention windows, archiving, retrieval, stale knowledge, and permission drift all need explicit rules. Portability gets tested the day you swap the model or executor and ask whether it can still read past work accurately.

**Fifth, widen evaluation from scheduling to end-to-end value.** The next public benchmark should put success rate, human intervention, rework, latency, and full cost on one table—covering cancellations, policy shifts, outages, and cross-thread coordination. Measuring failure paths beside happy paths tells you which complexity pays for itself.

## Conclusion

`dsh-superagent-prototype` is a sharp engineering specimen: it turns a nonstop stream of external messages into sourced, scoped, stateful tickets, with clear lanes for follow-ups, failure recovery, and human takeover.

Hands-off complex software development and universal autonomy remain well ahead. Still, the code moves the conversation forward: teams need far more than a model that calls tools. They need a system that keeps authorization grounds intact, assigns clear ownership, survives crashes, and surfaces trouble the moment a person should look.

Going forward, the real contest goes beyond who solves the hardest one-shot prompt. It belongs to whoever delivers steady results over longer horizons and messier environments—with lower, more predictable management overhead for the humans on the hook.
