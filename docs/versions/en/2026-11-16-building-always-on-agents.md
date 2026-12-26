---
title: "An Always-On Agent Can Sleep: Designing an Engineering Assistant That Knows When to Notify"
permalink: /en/2026/11/16/building-always-on-agents/v1/
date: 2026-11-16T14:53:00+08:00
summary: "Events, state, and permissions persist while the model sleeps. A GitHub CI observer illustrates a pilot-ready state machine, failure recovery, budgets, and acceptance criteria."
section: explainer
label: "Agent engineering"
tags: ["Agents", "Event-driven systems", "Engineering practice"]
demo: false
sources:
  - title: "Anthropic / William Hu：Building always-on agents（2026-11-13）"
    url: "https://claude.com/resources/articles/building-always-on-agents"
  - title: "Anthropic: Claude Managed Agents product page"
    url: "https://claude.com/platform/claude-managed-agents"
  - title: "Claude Code: Conditions for deferred tool calls"
    url: "https://code.claude.com/docs/en/hooks#defer-a-tool-call-for-later"
  - title: "Anthropic: Prompt caching documentation"
    url: "https://platform.claude.com/docs/en/build-with-claude/prompt-caching"
  - title: "GitHub Docs: Webhook best practices"
    url: "https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks"
  - title: "GitHub Docs: Actions workflow runs API"
    url: "https://docs.github.com/en/rest/actions/workflow-runs"
  - title: "AWS: Transactional outbox and duplicate delivery"
    url: "https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html"
  - title: "GitHub Docs: Handling failed webhook deliveries"
    url: "https://docs.github.com/en/webhooks/using-webhooks/handling-failed-webhook-deliveries"
translated_on: "2026-12-03"
source_sha256: 31cf3a45e7881f79665748acd9ae0dc847d5a8c6b571d1f8babd3dd58c0409b4
layout: post
lang: en
version_of: /en/2026/11/16/building-always-on-agents/
alternate: /2026/11/16/building-always-on-agents/v1/
---

A PR goes red and turns green a minute later. Should the assistant interrupt immediately or confirm that the failure persists? Suppose sending the notification times out. Did the recipient miss it, or was only the receipt lost? These questions are closer to the real difficulty than whether an agent can run 24 hours a day.

Anthropic’s [Building always-on agents](https://claude.com/resources/articles/building-always-on-agents) proposes **waking the model on demand and keeping continuity outside it**. Sleep when nothing needs attention. When an event arrives, run briefly, persist progress, and exit. We examine that architecture and apply it to a GitHub CI observer. Anthropic’s article is a design guide. The metrics, schemas, and failure handling below are our recommendations, without deployment or measurement to establish their reliability.

## 1. Five components, each responsible for one job

| Component | Problem it solves | Engineering nuance |
|---|---|---|
| **Inbox** | Persists user messages, webhooks, and scheduled tasks before a worker picks them up | A push rings the doorbell. The persistent event records the work. A single active consumer for one queue does not imply a single-threaded system |
| **Timers** | Store future check-ins and periodic tasks, then deliver events when due | A timer does not directly launch the model. Repeated triggers, catch-up after downtime, and cancellation need rules |
| **Memory** | Gives the next run prior progress, user preferences, and a record of what was communicated | Conversation history cannot serve as a business ledger. Keep verifiable references for external facts. Never infer permissions from memory |
| **Permissions** | Distinguish automatic actions, prohibited actions, and actions requiring confirmation | The model can propose actions. The execution layer decides independently. End a run awaiting approval to release its worker |
| **Outbox** | Controls when results reach a person without broadcasting every step | The article allows direct sends for simple cases. A formal outbox supports throttling and recovery, but alone cannot ensure exactly-once delivery |

The article distinguishes a **run**, one execution with a beginning and end, from a **session**, a conversation record of messages and tool calls. A user reply may continue a session, while an independent event may open a new one. State that must survive runs needs separate storage, or a session change, context compaction, or model replacement can lose the task. Three forms of information are especially distinct. A session restores a conversation, prose notes record preferences, and a structured ledger records outstanding work and external action outcomes. Changing a summary must never turn a sent message back into a pending one.

The design separates **execution time** from **service continuity**. A sleeping model consumes no continuous inference tokens, while databases, polling, logging, notifications, and standby workers still cost money. The cited model-cost improvement comes from a particular benchmark. An arbitrary always-on system cannot assume the same savings. A managed agent is also a replaceable execution layer. Before migrating to a [managed service](https://claude.com/platform/claude-managed-agents) or self-hosting, establish which state it persists and whether approvals and deliveries can be reconciled.

## 2. Start with a narrow task: a read-only GitHub CI observer

**Pilot setup.** Monitor allowlisted Actions workflows in one public repository, with one fixed private notification destination. Notify once when the same workflow has a final failure on the latest PR head and the failure lasts 2 minutes. If an already reported failure turns green on the same head, send one recovery notice. A new commit cancels the old candidate so that red on a superseded SHA never becomes a current blocker. The user can pause and inspect status. The first version makes no PR changes, reruns, comments, merges, or full-log uploads.

| Design area | First-version choice |
|---|---|
| Input | GitHub App webhooks subscribed only to required events, plus periodic reconciliation to catch missed deliveries |
| Service | A small HTTP receiver, Postgres, an API query worker, and a notification dispatcher. These can be separate processes in one deployment |
| Facts | Code checks the GitHub API against the current PR head, workflow, and run attempt. Notify only for unambiguous PR associations. Enable only workflows that reliably map to the actual PR head |
| Model | Optionally condense verified failed steps and source links into two sentences. Use a template if the model times out, returns invalid output, or exceeds budget |
| Destination | A private inbox owned by the pilot displays one entry per logical message ID. Verify retry semantics for each third-party destination before integrating it |

The decisive choice is to **write rules for whether a failure persists and merits an interruption before turning to a model prompt**. Reserve the model for worthwhile language work. If the rule-based template suffices, start with it. An A/B test can later evaluate summaries explaining common causes across failures.

## 3. An implementable workflow

```text
Webhook → verify signature → persist in Inbox → acknowledge promptly
Scheduled scan / reconciliation ──────────┘
          ↓
Worker acquires valid lease → query current PR head and workflow conclusion
          ↓
One transaction: update event and state, schedule recheck, create notification intent, or stay silent
          ↓
Outbox → dispatch / reconcile → private notification list
```

1. **Receive. HTTP success means the event was persisted.** Follow the [GitHub webhook guidance](https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks) to verify the raw request body, check repository installation and the event allowlist, and deduplicate on `(source, delivery_id)`. Write only verified events and return 2xx only after persistence. Keep the model off the receive path. GitHub [does not automatically redeliver failed deliveries](https://docs.github.com/en/webhooks/using-webhooks/handling-failed-webhook-deliveries), so reconcile periodically. Start every 5 minutes by paging through open PRs and relevant runs for the latest heads (see the [Actions API](https://docs.github.com/en/rest/actions/workflow-runs)). Recheck the attempt for each monitored run. If adopting incremental cursors, overlap the lookup window and advance only after processing. A rerun need not change creation time. Mark observations incomplete when access fails or an event falls outside the lookback window.
2. **Claim. Allow only one valid committer, even when several processes exist.** Claim work in a short transaction, setting a lease and an incrementing generation. Perform external reads and model calls outside the transaction. At commit, check the generation and business-state version in SQL. After takeover, a revived older worker cannot write a stale conclusion. Serialize work within a PR for the first release while allowing different PRs to run concurrently. A log explanation must not hold up the whole repository.
3. **Consolidate. Transport deduplication and business deduplication solve different problems.** Inbox deduplication handles repeated arrival of the same delivery. A webhook and reconciliation can use different IDs for one incident. Group business state by `repository / PR / head SHA / workflow_id`, recheck attempts via the API, and avoid overwriting facts by event arrival order. Deduplicate the outbox on `business key / incident generation / notification type`. An active rerun is not a recovery. Suspend the old failure candidate until the newer execution reaches a definite terminal state. Notify once between failure and recovery, and open a new incident if it turns red again after recovery. A short-lived failure that was never reported needs no recovery notice.
4. **Schedule. Store the two-minute wait in business state.** On confirming a failure, write `due_at`. The scheduler writes the due recheck into the Inbox and updates the timer in one transaction. Deduplicate events on `(timer_id, scheduled_for)`. After downtime, routine inspections can coalesce into one fresh full check rather than dozens of stale ticks. An old event must not overwrite approval expiry or an immediate failure recheck. Store timestamps in UTC. If local schedules are later introduced, also store time zone and catch-up semantics.
5. **Send. A database transaction guarantees intent, not receipt.** Under the [transactional outbox pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html), commit business state and the outbox entry together so completed work cannot be left with no send intent. For a built-in private list, the dispatcher can insert by message ID and mark the write complete in one database transaction. Prefer official idempotency keys for third-party services. If a send times out and acceptance cannot be queried, mark it `unknown` and reconcile rather than resending blindly. Immediately before sending, recheck state version, pause status, and destination authorization. A database rollback cannot recall a message an external service has accepted. Writing to an inbox does not establish that the user read it.

**Minimal tables.** `inbox(delivery_key, payload_ref, status, lease_until, lease_epoch, attempts)`, `timers(timer_id, due_at, schedule_rule, status)`, `subjects(domain_key, state, version, incident_generation, source_ref)`, and `outbox(message_key, subject_version, recipient_ref, status, provider_ref)`. Keep structured run audits with input references, rule version, decision reason, model budget, and dispatch outcome. Keep raw logs out of memory by default and keep keys and user credentials away from the model. The initial state transitions can be expressed as follows.

| Current condition | Action and next state |
|---|---|
| Latest head red, observation period incomplete | Set `failure_pending` and register a due recheck without sending |
| Still red at deadline with fresh observations | Enqueue this incident’s failure notice. Mark notified after confirmed delivery |
| Recovery or head change before deadline | Cancel the candidate and update to the new facts without sending the old alert |
| Reported failure recovers on the same head | Write one recovery for the incident ID. A later failure starts a new incident |
| API unreachable or event association unclear | Back off and reconcile. Unknown does not count as green |
| Retry threshold exceeded | Move to a dead-letter queue for human replay, preserving identity and audit history |

## 4. Accept the pilot against permission, metric, and cost criteria

**Phase 1. Replay and shadow operation.** On days 1–2, connect one public repository and collect facts without sending. Test historical and synthetic duplicate events, old failure arriving after new success, reruns of the same workflow, missing webhooks, obsolete workers returning after lease expiry, dispatcher crashes after state writes, lost delivery receipts, and queued notices left after pause. Treat tools and logs as data, with no authority to issue instructions. Record uncertainty when the cause is unknown. A model summary is not evidence.

**Phase 2. Low-volume live notification.** On days 3–7, enable private notices with one-action pause and template-only fallback. Suggested pilot criteria are zero duplicates and stale sends on duplicate/out-of-order regression cases, and traceability from every notice to head, run, and original source. On human-labeled historical examples, require at least 95% recall and 95% precision for actionable failure alerts, reporting absolute denominators, false positives, and misses. With normal webhook delivery, P95 time from the end of the failure observation window to the private inbox should be under 60 seconds. Test missed-delivery reconciliation separately from normal latency. With little data, these are pilot criteria rather than a demonstrated production SLA. An independent health check should inspect the last successful reconciliation, oldest pending event, and unknown notice count every minute. After two unsuccessful consecutive 5-minute reconciliation cycles, show “observation interrupted.” Silence should mean there is nothing to report, rather than a broken observer.

**Cap costs too.** Suppose 300 raw events enter the queue daily and rules consolidate these into 30 worth summarizing. Allow model calls on at most 20, each capped at roughly 2,000 input and 300 output tokens. The 20 summaries then have a daily budget of approximately **40,000 input + 6,000 output tokens**. This is a hypothetical budget rather than a measured price. Also track API quota, ingestion and reconciliation costs, and reading cost per useful notice. The service enforces per-task soft timeouts, hard budgets, and circuit breakers independently of the prompt. Disable the model absent evidence that its summaries outperform the template. [Claude prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) defaults to 5 minutes with a 1-hour option. Tasks waking hours apart should budget for cache misses.

**Describe future expansion while keeping the pilot read-only.** To allow a particular CI rerun later, record the exact command, target run/head, requester, expiry, and permission version in one approval. A user reply creates an approval event. On resumption, recheck the target and current authorization. Conversation text alone cannot authorize execution. [Claude Code defer](https://code.claude.com/docs/en/hooks#defer-a-tool-call-for-later) has specific conditions, including a noninteractive run and a single tool call that turn. It cannot be assumed to pause every session or parallel call. Even without that extension, isolate read-only queries, model generation, and notification credentials. Commands in logs, instructions to send text externally, and apparent approvals carry no authority. Only the query process holds the GitHub App token, scoped to minimal read-only Actions/PR access. Give the model simplified fields and approved links only. Retain structured observations by default. If troubleshooting requires full logs, keep them temporarily with restricted access.

The central judgment is that **task state and authorization boundaries persist while the model runs only when needed**. Judge the first release on three outcomes. It catches issues that genuinely need attention, avoids interrupting people about issues that have disappeared, and handles unknown delivery status without careless retries. More sophisticated judgments or broader permissions can follow those results.
