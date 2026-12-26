---
title: "An Always-On Agent Doesn't Need to Keep Running: Unpacking Anthropic's Architecture for a Quiet CI Assistant"
permalink: /en/2026/11/16/building-always-on-agents/
date: 2026-11-16T14:53:00+08:00
summary: "Events, state, and permissions stay up while the model wakes on demand. A GitHub CI observer shows the state machine, recovery logic, budget, and acceptance bar for a live pilot."
last_modified_at: "2026-12-22"
section: explainer
label: "Agent engineering"
tags: ["Agents", "Event-driven systems", "Engineering practice"]
demo: false
sources:
  - title: "Anthropic / William Hu: Building always-on agents (2026-11-13)"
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
translated_on: "2026-12-22"
source_sha256: "c45ba3d93df6df96bfe2e3cd476f8ebd33a14d7227fc470539dc75d82dec2ff0"
---

Task state and authorization boundaries should stay up. The model only wakes up when there is work to do.

A PR goes red and turns green a minute later. Should the assistant interrupt immediately, or wait to confirm the failure persists? A notification send times out. Did the recipient miss it, or did only the receipt get lost? Thinking those two questions through gets you much further than worrying about whether an agent can run 24 hours a day.

Anthropic’s [Building always-on agents](https://claude.com/resources/articles/building-always-on-agents) offers a clean answer: put continuity outside the model. Sleep when nothing is happening; when an event lands, run briefly, persist progress, and exit. Below, we unpack the five components from the post and use them to lay out a pilot design for a GitHub CI observer, covering the state machine, schema, failure recovery, and acceptance criteria.

## 1. Five components, each doing one job

| Component | Problem it solves | Where teams trip up |
|---|---|---|
| Inbox | Persists user messages, webhooks, and scheduled tasks until a worker picks them up | A push is just the doorbell; the persisted event is the work record. Single-active consumption constrains one queue while the rest of the system stays concurrent |
| Timers | Store future check-ins and periodic jobs, delivering an event when due | A timer never wakes the model directly; repeated triggers, downtime catch-up, and cancellation all need explicit rules |
| Memory | Lets the next short run see prior progress, user preferences, and what was already said | Sessions resume conversations; business ledgers live separately. Keep verifiable pointers for external facts, and keep permissions strictly outside memory |
| Permissions | Separates automatic actions, hard bans, and actions awaiting human sign-off | The model proposes; the execution layer decides on its own. End a run that is waiting on approval to free up its worker |
| Outbox | Controls when results reach a person instead of broadcasting every step | The article allows direct sends in simple cases. A formal outbox handles throttling and recovery; exactly-once delivery still takes idempotency and reconciliation |

The article explicitly splits run from session. A run is one bounded execution; a session is the conversation log holding messages and tool calls. A user reply can continue an existing session, while an independent event opens a new one. State that must survive across runs needs separate storage, or a session reset, context compaction, or model swap will drop the task. I would keep three stores completely separate: sessions restore dialogue, prose notes hold preferences, and a structured ledger tracks open work and external side effects. Rewriting a summary must never turn a sent item back into a pending one.

What this architecture really buys is decoupling runtime from service continuity. A sleeping model burns no continuous inference tokens, yet databases, polling, logs, notifications, and standby workers keep costing money. The cost drop cited in the post was measured on a specific benchmark; real savings in your own system come after subtracting that always-on baseline. Treat [Claude Managed Agents](https://claude.com/platform/claude-managed-agents) as a swappable execution layer. Before choosing managed over self-hosted, check two things: which layer of state it persists for you, and whether approvals and deliveries can be reconciled.

## 2. Start narrow: a read-only GitHub CI observer

The pilot scope stays tight on purpose: one public repository, one fixed private notification destination, and an allowlist of Actions workflows. The alerting rule is hard-coded: notify once when the same workflow reaches a final failure on the latest PR head and stays red for 2 minutes; if an already reported failure turns green on that same head, send one recovery notice. A new commit supersedes the old head and cancels the stale candidate so red on an older SHA never poses as a current blocker. Users can pause and check status at any time. The first release is strictly read-only: no PR edits, no reruns, no comments, no merges, and no full-log uploads.

| Design area | First-version choice |
|---|---|
| Input | GitHub App webhooks subscribed only to required events, backed by scheduled reconciliation for missed deliveries |
| Service | Lightweight HTTP receiver, Postgres, API query worker, and notification dispatcher; separate processes inside one deployment |
| Facts | Code queries the GitHub API to verify the current PR head, workflow, and run attempt; notify only for workflows explicitly linked to a PR, and enable only workflows that reliably bind to the actual PR head |
| Model | Optional. Compress verified failing steps and source links into two sentences; fall back to a template on timeout, invalid output, or budget overrun |
| Destination | Start with a private inbox owned by the pilot, showing one entry per logical message ID; verify retry semantics one third-party channel at a time later |

The key call here is writing deterministic rules for whether a failure persists and warrants an interruption before reaching for a prompt. Save the model for language work that earns its keep. If a template already reads well enough, ship the first version without a model; run an A/B test on summaries later when you actually need to explain common causes across failures.

## 3. Turn the flow into something you can build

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

1. Receive: HTTP 2xx means only that the event hit disk. Following [GitHub’s webhook best practices](https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks), verify the signature against the raw request body, check the repository installation and event allowlist, and deduplicate on `(source, delivery_id)`. Persist only verified events, return 2xx only after commit, and keep the model off the ingest path. GitHub [does not automatically redeliver failed deliveries](https://docs.github.com/en/webhooks/using-webhooks/handling-failed-webhook-deliveries), so periodic reconciliation is mandatory. I would start with a 5-minute reconcile: page through open PRs and the runs for their latest heads (see the [Actions workflow runs API](https://docs.github.com/en/rest/actions/workflow-runs)), and recheck the attempt for each monitored run. If you switch to incremental cursors later, leave an overlap window and advance only after processing completes, because reruns do not always change creation time. When an event falls past the lookback window or access fails, mark an explicit observation gap.
2. Claim: protect concurrency with a single valid committer instead of hoping only one process exists. Claim jobs in a short transaction with a lease and a monotonically increasing epoch; keep external API reads and model calls outside the transaction. Check both the epoch and business-state version in SQL at commit so a slow worker waking up after takeover can never write a stale verdict. Serialize work per PR in the first version and run different PRs in parallel so one slow log summary cannot block the repository.
3. Consolidate: transport deduplication only catches redeliveries of the same push. Webhooks and reconciliation can assign different IDs to the same incident, so business deduplication needs its own layer. Group state by `repository / PR / head SHA / workflow_id`, take the run attempt from the API as the source of truth, and never overwrite based on arrival order. Deduplicate the outbox by `business key / incident generation / notification type`. An active rerun is an unresolved state: hold the old failure candidate until the newer execution reaches a terminal result. Fire once from failure through recovery, and open a new incident generation if it goes red again after recovery. Short blips that were never alerted stay silent with no recovery message.
4. Schedule: the two-minute wait lives in business state, never inside a sleeping model. On the first confirmed red, write `due_at`. In a single transaction, the scheduler inserts the due recheck into the Inbox and updates the timer, deduplicating events on `(timer_id, scheduled_for)`. After downtime, collapse routine sweeps into one fresh full check instead of piling up dozens of stale ticks. Keep approval expiry and immediate failure rechecks isolated so old events can never overwrite them. Store timestamps in UTC; add separate time zone and catch-up fields when local schedules arrive.
5. Send: a database transaction locks in the intent to send; receipt on the other side needs separate confirmation. Use the [transactional outbox pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html) to commit business state and the outbox row together so finished work never drops its alert. With the built-in private list, the dispatcher inserts by message ID and marks the write complete in one database transaction. For third-party channels, use their official idempotency keys first. If a send times out and acceptance cannot be queried, mark it `unknown` and reconcile instead of blindly retrying. Recheck state version, pause flag, and destination authorization right before dispatch. Once an external service accepts a message, rolling back the database cannot pull it back; landing in an inbox likewise covers delivery only, separate from whether a person has read it.

Four tables are enough to start:

- `inbox(delivery_key, payload_ref, status, lease_until, lease_epoch, attempts)`
- `timers(timer_id, due_at, schedule_rule, status)`
- `subjects(domain_key, state, version, incident_generation, source_ref)`
- `outbox(message_key, subject_version, recipient_ref, status, provider_ref)`

Keep structured run audits alongside them: input references, rule version, decision reason, model budget, and dispatch outcome. Raw logs stay out of memory by default, and secrets or user credentials never touch the model. The initial state transitions are straightforward:

| Current condition | Action and next state |
|---|---|
| Latest head red, observation window incomplete | Enter `failure_pending`, schedule a due recheck, send nothing |
| Still red at deadline with fresh observations | Enqueue the failure notice for this incident; mark notified once delivery confirms |
| Recovery or head change before deadline | Cancel the candidate, update to the new facts, suppress the old alert |
| Reported failure recovers on the same head | Write one recovery for this incident ID; a later failure opens a new incident |
| API unreachable or event association unclear | Back off and reconcile; keep unknown state strictly distinct from green |
| Retry threshold exceeded | Move to a dead-letter queue for human replay, preserving original identity and audit trail |

## 4. How to accept the pilot: lock down permissions, metrics, and budget together

Phase 1 runs replay and shadow mode. On days 1–2, connect one public repo and record facts without sending. Run historical data and synthetic events through all eight edge cases: duplicate deliveries, an old failure arriving after a new success, reruns of the same workflow, missed webhooks, an expired-lease worker returning late, a dispatcher crashing after writing state, lost delivery receipts, and queued notices remaining after pause. Treat tool outputs and logs strictly as data with zero instruction authority. When the root cause is unclear, write “uncertain”; a model summary adds readability rather than evidence.

Phase 2 turns on low-volume live notifications. On days 3–7, enable the private inbox alongside one-action pause and template-only fallback. I would enforce these acceptance gates: zero duplicates and zero stale sends across the duplicate/out-of-order regression suite; every notification traces back to head, run, and raw source; on a human-labeled historical set, actionable failure alerts hit at least 95% recall and at least 95% precision, reported alongside absolute denominators, false positives, and misses; with normal webhook delivery, P95 latency from the end of the failure observation window to the private inbox stays under 60 seconds. Measure missed-webhook reconciliation recovery separately so it never pollutes steady-state latency. These targets govern a low-volume pilot; graduating to a production SLA calls for larger live samples.

Add an independent health check that inspects three numbers every minute: last successful reconciliation, oldest pending event age, and count of `unknown` notices. Two consecutive failed 5-minute reconciliation cycles should raise “observation interrupted.” Silence should mean nothing is broken, not that the observer died.

Put a hard cap on spend too. Assuming 300 raw events enter the queue per day, rules consolidate them to 30 worth summarizing, and you cap model calls at 20 per day with roughly 2,000 input and 300 output tokens each, daily summary usage tops out at about 40,000 input + 6,000 output tokens. Alongside that assumed budget, track API quota, ingestion and reconciliation overhead, and the human reading cost of each useful alert separately. Soft timeouts, hard budgets, and circuit breakers belong in the service layer, enforced independently of prompt compliance. Without proof that summaries beat the template, switch the model off. [Claude prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) defaults to 5 minutes with a 1-hour option; tasks waking hours apart hit cold starts regularly, so budget as if every call misses the cache.

Document the expansion path early while keeping the pilot read-only. If you later allow rerunning a specific CI job, seal the exact command, target run/head, requester, expiry, and permission version into one approval record. A user reply only emits an approval event; resuming execution rechecks the target and current grant, so chat text alone carries zero authorization power. [Claude Code defer](https://code.claude.com/docs/en/hooks#defer-a-tool-call-for-later) applies only to noninteractive runs with a single tool call in that turn; parallel calls or interactive sessions need their own pause mechanism. Even without write actions in v1, isolate read-only queries, model generation, and notification credentials: commands in logs, injected outbound text, and fake approvals carry no authority; only the query process holds the GitHub App token, scoped to minimal read-only Actions/PR permissions; the model receives only trimmed fields and approved links. Store structured observations by default; when troubleshooting requires full logs, isolate them in short-lived, access-restricted storage.

Success in v1 boils down to three checks: it didn’t miss real issues, it didn’t interrupt people over issues that already cleared, and it didn’t spam retries on unknown delivery states. Nail those three before adding smarter judgment or broader permissions.
