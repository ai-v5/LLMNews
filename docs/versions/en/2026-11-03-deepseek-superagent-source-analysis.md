---
title: "Inside DeepSeek Super-agent: From an Event Stream to Collaboration with Explicit Authority"
permalink: /en/2026/11/03/deepseek-superagent-source-analysis/v1/
date: 2026-11-03T20:40:00+08:00
summary: "Event handling, ticket authorization, concurrency, and recovery in DeepSeek’s research prototype. Experiments and community reports shed light on the value, costs, and limits of long-running agents."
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
translated_on: "2026-12-03"
source_sha256: 7caf05e3662353de698c908eb0a9127fd352738f0a1b3782ce211698f0427d02
layout: post
lang: en
version_of: /en/2026/11/03/deepseek-superagent-source-analysis/
alternate: /2026/11/03/deepseek-superagent-source-analysis/v1/
---

Once a coding agent can fix a problem on its own, a team runs into another set of questions. Who assigns the incoming requests? How does an issue stay connected to a group chat and a code review? If new feedback arrives days after completion, should the agent resume the old task or accept a new one? How can it avoid duplicate replies and actions after a machine restarts?

DeepSeek’s public `dsh-superagent-prototype` brings those questions into one engineering prototype. Its most interesting decision is to model **work state, the grounds for authorization, and human attention** explicitly. Which messages deserve action, why work can begin, who owns follow-up information, and when a person needs to intervene no longer depend entirely on a judgment made in a chat window. [Project philosophy](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/000-philosophy.md)

This approach points to a competitive question for agent products. Can a system organize things a model already knows how to do into sustained, traceable workflows that interrupt people less often?

As of November 3, 2026, this analysis covers public repository commit `8c32a9dc5d72c033816c6a8110b37f40cf94fba4`. We read the source and documentation without independently deploying the code or running tests. We consulted a public third-party English mirror of the design article, identified on the page as a machine translation of the Chinese original. We distinguish the open implementation, proposed designs, authors’ experiments, and community experience. [Pinned revision](https://github.com/deepseek-ai/dsh-superagent-prototype/tree/8c32a9dc5d72c033816c6a8110b37f40cf94fba4) · [Design article mirror](https://xitter.cf/DeepSeekHarness/article/2116857257245987236)

## 1. The model, the Harness, and the prototype

The repository makes its scope explicit. This is a research prototype for reference. DeepSeek does not present it as an official product or as production-ready software. The public code was cleaned up and differs from the internal version and the accompanying design article. Some ideas in the article remain unimplemented. [README, lines 3–9](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/README.md#L3-L9)

Three layers help explain the project.

- The **model** provides comprehension, reasoning, and generation. The repository releases no new foundation-model weights and reports no model-training result.
- **DeepSeek Harness** provides the facilities for running agents, including sessions, tools, model calls, and background tasks.
- **dsh-superagent** is a bundle running on the Harness. It receives events associated with one GitHub repository and can also connect to Feishu. It turns messages into authorized tickets and coordinates execution and replies.

The model configuration illustrates the division. In `src/app/role-models.ts` the host resolves the provider, model, and reasoning effort and sets the role model for a new session, leaving the global default intact. Coordination and execution can use different configurations. The models available ultimately depend on the actual connections and capabilities of the Harness. [Role model implementation](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/role-models.ts#L8-L43)

Better concurrent scheduling would tell us little by itself about a model’s coding ability. Nor does an architectural exploration establish the features of a commercial service. Our concern here is what verifiable capabilities this software layer adds around existing models.

## 2. A ticket ledger at the center of the code

A diagram with two boxes labeled Router and Worker would miss much of the engineering.

`docs/001-domain.md` defines objects used across code, tools, and the interface. A Source supplies external events. A Trigger is an immutable event. A Thread orders events in the same discussion. A Ticket represents authorized work. A Mandate records the scope and basis of authorization. An Assignment gives a ticket to an executor. A Subscription links a ticket to a discussion. [Domain model](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/001-domain.md)

The central distinction is that **a ticket, a discussion, and a model session each have their own identity.**

One discussion may produce several jobs and one ticket may follow several related discussions. A ticket can be assigned more than once and resumed after completion. The end of a model turn does not establish that the business task has ended. Independent Ticket state expresses these relationships without making Session state stand in for project status.

This addresses an easily overlooked issue. Facts about the work should determine an agent’s progress. Whether the model has stopped generating output is only one signal. Code ready for review and a completed task are different states. Conflating them leaves a person to reinterpret approvals, CI changes, and follow-up comments.

A complete event path runs through `src/core/engine.ts` and `src/core/intake.ts`.

1. A Source converts a platform event into a Trigger. The entry point checks duplicates and source scope first.
2. The system records the Trigger and delivers it as follow-up context to tickets subscribed to the relevant Thread.
3. Human messages that a ticket executor has not taken up, and other events that need independent judgment, enter the Eval path.
4. When admission succeeds, the system creates a Ticket with a Mandate, then launches an executor through an Assignment.
5. Execution produces a structured report, which the system uses to organize the reply and subsequent state.

Delivery to subscribers precedes the decision to create new work. An existing task can therefore receive successive review comments, CI events, and discussion updates without a new dispatch decision for each message. [Engine entry point](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/engine.ts#L19-L48) · [Trigger intake and fan-out](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/intake.ts#L19-L60)

In my view, this comes closer to reusable infrastructure than having multiple agents chat. The models doing the work may change. A team still needs to see where each request went, why it was accepted, and who owns it now.

## 3. Proactive work combines admission rules with semantic judgment

It is easy to read “proactive” as giving the model discretion to act on anything it sees. The public implementation has a much narrower default.

The first gate is deterministic. It checks the source, sender, direct mentions of the agent, allowlists, bot identity, and source admission settings. Only then does the model assess meaning. Is this a concrete request? Is the direction clear? Does it satisfy the team’s written rules? Explicit requests and inferred candidates take distinct paths. A bot cannot qualify as an explicit requester simply by emitting instruction-like text. [Admission and authorization code](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L167-L240)

There are three modes for inferred candidates. `off` rejects them, `observe` records the decision, and `auto` lets qualifying candidates proceed to execution. **The default is observe.** Eligible explicit requests still work. The team can first see what the system would accept before enabling proactive execution. [Authorization documentation](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/002-authorization.md) · [Default configuration](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L79-L95)

For a full assessment of an inferred candidate, `directionAllowed()` contains more specific constraints. The model must provide a structured judgment that there is intent to implement, that the goal is settled, and that no outstanding design decision is required. Admission also requires a match to at least one enabled rule and evidence of intent. The host validates that the rule assessment is complete. A bare assertion of merit is insufficient. The `orchestrator_route` can directly admit an eligible explicit request without matching these proactive rules individually. [Direction checks and assessment validation](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L18-L60)

The defaults cover a small set of corrections to wording, punctuation, existing translations, or narrowly specified visual details. The code distinguishes a complaint that something looks bad from an actionable change. The former cannot automatically expand into a product redesign. [Default proactive rules](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L62-L65)

This division puts checkable conditions around probabilistic judgments. Code can establish identity, mode, and structural validity. A model can interpret intent and context. Each supplies something the other lacks.

Structured fields make a decision inspectable without guaranteeing that the model understood the request. The model must still interpret whether a goal is settled. Observe mode therefore gives the team a period in which to collect misclassifications, adjust rules, and test their boundaries.

## 4. The Mandate carries authorization across the task lifecycle

The source goes further than a typical agent demo in explaining how permission changes after a task is accepted.

A Mandate stores the policy version at intake, work scope, request strength, matched rules, and details such as the sender’s identity at the source. Completion preserves that evidence. A later human message can resume an eligible closed ticket after revalidation against the current policy. A human stop withdraws authorization. The old ticket no longer resumes automatically, and continuing requires fresh admission. [Mandate data structure](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/model.ts#L125-L133) · [Validation before resumption](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/tickets.ts#L246-L269)

The system both remembers what it was asked to do and checks whether the authorization still holds. That fits coding work spanning days and several review rounds better than starting from zero on every message.

At the same time, **receiving more context does not extend the authorization.** Bot messages, CI results, and ordinary discussion in a subscribed thread can reach the executor as context. The ticket remains bound by its original scope. If the executor believes a new request exceeds that scope, it must return the message to the main session for routing. The message goes back to evaluation only if no other ticket still owns it.

This design also keeps coordinator and executor from answering the same follow-up. Once an executor owns a human follow-up, the main session cannot independently accept, attach, ignore, or reassess it. The system explicitly assigns ownership of the next decision. [Ownership of follow-up messages](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/002-authorization.md#subscriptions-continuing-existing-work)

A policy change invalidates and requeues candidates under evaluation and notifies affected active tickets. **It does not immediately force all work in flight to stop.** A closed ticket undergoes the relevant Mandate revalidation when it resumes. This is a ticket-level authorization lifecycle. It falls short of a capability system that revokes each tool call in real time. [Policy change notification](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/tickets.ts#L196-L207) · [Revalidation implementation](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L213-L240)

For engineering teams, this calls for several layers. The business layer retains the basis for authorization, the execution layer constrains actual capabilities, and the code-hosting platform enforces review and merge requirements. Relying on prompts for all three can leave an apparently complete workflow without enforceable constraints.

## 5. Concurrency gives human follow-ups priority over new jobs

Each Ticket gets its own Executor Session and working directory. The executor handles task details while the main session coordinates. The default allows 3 ordinary workers concurrently and reserves an extra slot for a human follow-up or status request. New jobs cannot continually fill every slot and prevent someone from continuing existing work. [Executor implementation](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/executor/dsh.ts#L24-L110) · [Concurrency rules](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#concurrency)

The priority matters. The system leaves room for corrections and decisions as well as trying to keep machines busy. An agent with high throughput that is perpetually too busy to respond to “hold on” makes a poor collaborator.

Long commands also count as a responsiveness issue. Router and worker presets limit a foreground shell wait to 5 seconds. Longer commands move to the background and return results as events. Subsequent model steps can then handle new input before the command finishes. Responsiveness still depends on the current inference step and scheduling opportunity. It does not imply that a model computation can be interrupted at any instant. [Execution and background tasks](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#the-executor)

The main session has wait limits too. The instruction that the coordinator should avoid reading code and doing heavy work itself is only partly enforced by tool permissions. The public main session retains some shell and read tools, and the documentation acknowledges the role of prompt rules. To understand a division of responsibilities in a diagram, one has to ask which parts code, presets, and prompts actually enforce. [Main session tools and wait limits](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#main-session-tools)

## 6. Reliability depends on durable effects and visible failures

Demos often hide the problems that occur after a multi-agent system has already made its decision.

If the system crashes between accepting a ticket and starting an executor, will the task remain unattended forever? If the network drops after a reply is sent, will a retry send it twice? If the work has finished but its result has not been recorded, will restarting repeat the modification?

The prototype persists state and queues side effects. `src/app/store.ts` uses SQLite with WAL and `synchronous=FULL`. It records business state and pending effects in a transaction, then performs external actions after commit. `src/app/effects.ts` handles keyed coalescing, generation checks, retries, and backoff. [SQLite Store](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/store.ts#L51-L89) · [Persistent effects](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/effects.ts#L40-L68)

External replies have a separate Outbox that tracks pending, sent, and dropped states, among others. Messages from one ticket to the same conversation normally wait in order. After three consecutive failures, an earlier message is flagged and stops blocking later messages. The GitHub channel checks message markers, while Feishu uses idempotency identifiers to reduce duplicate sends during retries. [Outbox](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/outbox.ts#L21-L51) · [GitHub channel](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/sources/github-channel.ts#L18-L46) · [Feishu channel](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/sources/feishu-channel.ts#L19-L27)

These mechanisms have real engineering value, but they do not guarantee exactly-once execution for all external actions. Posting a comment, pushing code, and calling a remote service cross boundaries outside the local database transaction. An uncertain outcome requires checking external facts. The recovery instructions tell executors to inspect the directory, Git history, and GitHub before deciding whether to repeat an action. [Restart and recovery](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#restart)

Another deliberate choice makes failure visible. `ready`, `blocked`, `failed`, waiting for an answer, and delivery failure mean different things. The panel uses structured records to determine what needs a person. A failure cannot become a success simply because the agent can keep generating text.

This creates an operational view. People should be able to distinguish work awaiting review, work that needs additional information, and work progressing normally in the background without reading every session in full. [Ticket stages](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#ticket-stages)

## 7. Retaining business facts and building long-term memory

The project invites claims that agents now have permanent memory. The code supports a more specific conclusion.

The public version stores business state including Triggers, Threads, Tickets, Decisions, authorization grounds, delivery receipts, and versioned configuration. The Harness manages session history. The model can also read relevant tickets, messages, threads, and reports by resource identifier. Compact previews and pagination limit how much enters context at once. [Persistence structure](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#persistence) · [Model read interface](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#read-resources)

These facilities allow work to continue across turns. Long-term knowledge integration remains an open problem. In particular, `src/core/memory.ts` implements an in-memory store for domain tests and temporary Engine instances. It is not a learned long-term memory system. [memory.ts](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/memory.ts#L1-L16)

The documentation explicitly records the absence of an old-record cleanup mechanism. Several types of state keep growing, exposing a practical issue for prolonged operation. [Current retention behavior](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#L482-L486)

The broader point applies across vendors. **Keeping the full history answers whether data still exists. Long-term memory also requires deciding what to retrieve, what has expired, and what cannot be used across a boundary.** As a system runs longer, retrieval quality, conflict resolution, forgetting, and permission changes matter more. More context alone cannot ensure better judgment.

## 8. Experiments show both scheduling gains and a token cost

The design article reports end-to-end experiments with about 300 messages per round, including around 20 work requests. Each design ran 5 times. A time-consuming tool simulated coding. Completion time ran from the work request to the result message, while cache-read tokens were aggregated across all sessions. The experiment therefore tests scheduling and coordination. It does not measure real code quality. [Experiment, section 7.1, third-party mirror](https://xitter.cf/DeepSeekHarness/article/2116857257245987236)

| Design | Completion time p50 | Completion time p95 | Cache-read tokens per round |
| --- | ---: | ---: | ---: |
| Super-agent | 12.4 min | 15.7 min | 23.2M |
| Without direct delivery | 12.6 min | 15.5 min | 31.8M |
| Single session with subagent, neutral prompt | 20.4 min | 29.5 min | 6.1M |
| Single session with subagent, delegation-first prompt | 13.8 min | 29.0 min | 10.8M |

First, reliable delegation is itself part of system performance. User-visible latency depends on generation speed, on whether requests stall in the coordinating session, and on whether irrelevant messages repeatedly interrupt execution.

Second, latency alone favors an incomplete reading. Separate sessions carry a context cost, and the Super-agent design consumed more cache-read tokens. **Time to completion and resource consumption are separate metrics.** Cache reads alone cannot establish total cost. Output tokens, uncached inputs, model pricing, and other tool costs are missing.

Third, the table does not establish that direct delivery accelerates completion. The two Super-agent variants have similar times. Removing direct delivery mainly raises cache reads. From the table, enabling it reduces reads by about 27%. With the other denominator, disabling it increases reads by about 37%. Both describe the same observations and require different wording.

The sample size and simulated tasks limit generalization. Establishing an engineering benefit would require correctness, regressions, human review time, rework, and total cost in real repositories. Establishing attention savings would require counting interruptions, human takeovers, and false alerts directly. p95 latency is a poor substitute.

## 9. The community debate centers on how explicitly work context is represented

Most relevant external discussion consists of architectural commentary and small trials. It does not yet establish industry consensus.

Ruohang Feng acknowledges the engineering value of asynchronous dispatch but argues for making work context visible. A global Router should not have to infer the repository, machine, rules, permissions, and history of decisions. He proposes holding context in group chats or project spaces and letting different models collaborate through portable shared state. This is his architectural position, rather than a controlled comparison of the prototype. [Commentary by Ruohang Feng](https://vonng.com/ai/ds-super-agent/)

The criticism points to a product principle worth keeping. Users can be spared the details of managing Sessions while retaining visibility into the project, execution environment, and permissions for the current work. Hiding implementation details is compatible with showing business boundaries.

The code also rules out saying that one Router guesses everything. It already has explicit Sources, Threads, Tickets, Mandates, and Subscriptions. Will the mapping and authorization stay clear as one repository expands to multiple projects and teams? How much explicit interface support and how many deterministic rules will the model need to judge scope? Those product and engineering questions follow from the implementation.

GeekCoding101 reports a small-repository trial on an Apple Silicon Mac. The first ticket took about 25 minutes. A PR with a regression test took about 1 minute 42 seconds, and the author reports total API spending of $0.06. The trial used a few preconfigured issues and pinned `6337fc8`, different from the snapshot examined here. It is one account, insufficient to establish typical cost or performance against competitors. [Individual field report](https://geekcoding101.com/posts/deepseek-dsh-superagent-deep-dive)

The report shows that someone tried the actual path from admission through repair, follow-up, and resumption. It supplies insufficient evidence that a complex repository would sustain the same speed. Changes in task size, verification difficulty, and cache conditions also prevent carrying the reported costs and times over unchanged.

Anthropic’s April 2026 engineering article on Managed Agents likewise separates durable session logs, the Harness, and the execution environment. It emphasizes independent component recovery and keeping credentials outside the execution environment. [Anthropic engineering article](https://www.anthropic.com/research/managed-agents)

One limited industry inference follows. Engineering long-running agents increasingly encompasses state, execution environments, and identity boundaries beyond the session. Products can expose different entry points yet face similar recovery and isolation problems. That commonality does not establish a winning architecture.

## 10. Security boundaries determine where the prototype can work

The public prototype describes the risks plainly. The Executor runs commands with the operator’s OS identity without requesting approval per command. Working directories and command wrappers supply defaults, with no security isolation. The source configures a corresponding broad-permission execution mode. [Execution documentation](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#the-executor) · [Session permission settings](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/sessions.ts#L137-L154)

Merge rules also have soft and hard boundaries. Delivery instructions can require review and limit automatic merges, but the host has no separate merge-specific decision logic. Platform features such as branch protection should enforce mandatory approval. [Merge rules](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#merging)

The project does address permissions. Admission, Mandates, version checks, and audit records cover important ground. They chiefly explain why a job is permitted. Machine isolation must also bound what the job can reach when the decision is wrong.

Teams evaluating this kind of prototype should therefore define the trusted scope, use isolated environments and least-privilege accounts, separate production credentials from executing code, and subject high-impact actions to controls outside the model. Security evaluation should cover how external messages are handled in context, information boundaries between tasks, and whether stopping work or revoking authority actually prevents subsequent actions. These predeployment defenses require more than trusting the agent to obey a prompt.

Likewise, a functioning recovery queue and a live process cannot establish that work is heading in the right direction. A technically healthy agent may repeat ineffective attempts. Operational reliability and meaningful progress need separate observation.

## 11. Future development should address verifiable gaps

The design article explores an independent Watchdog, separating execution from state, scaling the Router, long-term memory, and collaboration across agent boundaries. These directions go beyond the capabilities delivered in the public bundle. [Design article, sections 5–8, third-party mirror](https://xitter.cf/DeepSeekHarness/article/2116857257245987236)

Two distinctions matter. The public version already has health status, retries, and background-task controls. The deployment documentation even describes an hourly health check in another Harness profile. Monitoring exists, though full supervision of meaningful progress remains unproven. Similarly, the public plugin demonstrates local working directories and process execution. It does not show a complete control plane for remote-machine registration, offline reconnection, and cross-device scheduling. That observation cannot establish the limits of the whole Harness. [Independent deployment health check](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/006-deployment.md#L133-L141) · [Execution directory and process setup](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/executor/dsh.ts#L242-L261)

The source suggests five questions worth following ahead of how many more agents one can add. These are engineering judgments in this article, with no implied project release schedule.

**First, progress detection beyond recovery.** The state machine records failure, retries, and waits. A next step is to detect drift from the goal and low-value loops. Supervisors need their own limits on authority, judgment errors, and stopping conditions or monitoring will add another layer of automated noise.

**Second, explicit workspaces beyond a single repository.** Each workspace should clearly bind its repository, execution location, human permissions, and delivery rules. Cross-project tasks need auditable handoffs. A longer Router context alone cannot provide that. Sharing and isolation deserve explicit design as the system grows.

**Third, execution constraints alongside ticket authorization.** Recording a Mandate matters. High-risk actions also need independent permission checks, reliable revocation, and credential isolation. When recorded authority diverges from execution capabilities, the system may know it should refrain from acting while still having the means to act.

**Fourth, governance for long-lived state.** Retention, archiving, retrieval, obsolete knowledge, and changing permissions need rules. Whether a replacement model or executor can accurately interpret past work is also a test of portability.

**Fifth, end-to-end value beyond scheduling experiments.** A subsequent public evaluation should report success, human intervention, rework, latency, and full cost together. It should cover cancellation, permission changes, outages, and cross-thread collaboration. Measuring failure paths alongside success paths can show which added complexity earns its keep.

## Conclusion

`dsh-superagent-prototype` offers a revealing engineering example. It turns a continuing stream of external messages into work with a source, scope, and state, and defines explicit paths for follow-up questions, recovery, and human intervention.

The prototype has yet to demonstrate that complex development can run without human management or to deliver a general autonomous system for every setting. The code does advance the question. Teams need a model that can call tools and a system that can retain the basis for authorization, assign responsibility, handle recovery, and surface problems when people need to see them.

Future comparisons should ask who can solve harder individual tasks and who can consistently deliver useful results over longer periods in more complex environments, with lower and more predictable management costs for people.
