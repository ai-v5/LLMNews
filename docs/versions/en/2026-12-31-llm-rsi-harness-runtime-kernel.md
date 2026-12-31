---
title: "LLMRSIHarness: an auditable runtime for recursive self-improvement"
date: 2026-12-31T21:10:00+08:00
summary: "A Rust RSI kernel joins permissions, evaluation, crash recovery, rest/wake control, and observability while keeping verified features separate from prototype boundaries."
section: explainer
label: "RSI / Agent Runtime"
tags: [RSI, Agent, Rust, Evaluation, Reliability]
demo: false
sources:
  - title: "LLMRSIHarness interactive showcase"
    url: "https://ai-v5.github.io/LLMRSIHarness-public/"
  - title: "LLMRSIHarness-public GitHub"
    url: "https://github.com/ai-v5/LLMRSIHarness-public"
  - title: "LLMRSIHarness README"
    url: "https://github.com/ai-v5/LLMRSIHarness-public/blob/main/README.md"
layout: post
lang: en
version_of: /en/2026/12/31/llm-rsi-harness-runtime-kernel/
permalink: /en/2026/12/31/llm-rsi-harness-runtime-kernel/v1/
alternate: /2026/12/31/llm-rsi-harness-runtime-kernel/v1/
translated_on: "2026-12-31"
source_sha256: "60dcd913dbe2072c3e298549e973c94c22f61c37602085826c896b8f306fc1ac"
---
LLMRSIHarness turns “let agents keep improving” into a runtime that can be audited, recovered, and stopped. Written in Rust, the RSI (Recursive Self-Improvement) kernel puts goals, candidates, evaluation, budgets, permissions, and recovery state on one traceable path.

The [interactive showcase](https://ai-v5.github.io/LLMRSIHarness-public/) and [GitHub repository](https://github.com/ai-v5/LLMRSIHarness-public) are public under Apache-2.0. The showcase lists **177 Verified Tests**, **8 Crates**, **5 Core Tasks**, **10 Data Conduits**, **60 FPS Live**, and a **32 KiB Cap**. The README separates verified capabilities from mechanism-level validation and prototype boundaries.

## Keep the judge away from the candidate

The trusted authority plane and untrusted evolution plane are separated by **L4B_CORE_PREFIXES**. Control, storage, and evaluation paths use default-deny writes, while candidates work in isolated Git worktrees. **GoalContract**, **AgentCharter**, and **PackManifest** are frozen with Owner HMAC-SHA256. An encrypted **HoldoutVault** sends retained cases through **--holdout-stdin** only.

Promotion passes paired ABBA gates built from Mann-Whitney U, Bonferroni correction, and a non-regression holdout constraint. The candidate proposes changes; the control plane keeps authority over evaluation.

## Five interruption points have a recovery path

SQLite WAL is the authoritative ledger. **atomic_commit_candidate_decision** commits candidate decisions and pointer changes with one CAS transaction across **LockedParent**, **Dispatched**, **Evaluating**, **Post-Commit**, and **Paused**. Restarts read the ledger and idempotency keys before continuing, reducing blind replay of unknown external effects.

**Infinite Mode** makes rest an explicit stage: persist **Resting**, release locks, sleep for X minutes, then reread the database, change fingerprint, and **STOP** signal before choosing **Continue**, **RestAgain**, or **Stop**. Long operator searches and scheduler experiments benefit from this traceable rest semantics.

## Domain evaluation arrives through protocols

External **TOML/JSON DeclarativeDomainPack** files describe evaluation domains, while **rsi.provider.v1** connects execution backends over JSON-RPC stdio. Eight crates cover core entities, protocol, storage, evaluation, providers, runtime, dashboard, and CLI. **TASK-000** has run real cargo build / cargo test in a detached evaluation checkout, and **rsi-supervisor** can switch binaries and roll back a failed version. The evidence is for the repository's offline loop.

## Observation stays outside the critical lock

**rsi-dashboard** reads SQLite WAL read-only and serves **/api/stream** through zero-dependency HTTP/1.1 and SSE without taking **DataDirLock**. A **presenter** role converts domain metrics into **rsi.presenter.v1**. Execution prompts are capped at **32 KiB**, with raw and trimmed sizes plus SHA-256 recorded; repeated flat candidates receive **CandidateFeedback / AttemptFeedback** without changing evaluation or budget rules.

## The public matrix exposes the boundary

The README marks the WAL ledger, Owner HMAC and encrypted holdout, **L4B_CORE_PREFIXES**, five-point recovery, Dashboard/Presenter, and Infinite Mode as “Real (Verified).” DomainPack and Rubric are “Mechanism / Offline” within CPU or synthetic replay. OS-level multi-user sandboxing and an audited cryptographic library remain “Prototype Boundary”: application permissions, key-file ACLs, Git worktrees, and optional **ExternalSandbox** are present; **ed25519** and **chacha20poly1305** are not integrated.

My read is positive for a specific reason: the project packages trusted evaluation, idempotent recovery, and pluggable domains as control-plane primitives. For Ascend, GPU, or heterogeneous clusters, operators, communication policies, scheduler parameters, and compiler artifacts can become DomainPacks; MFU, P99, goodput, error rate, and rollback cost can enter a GoalContract. Production still needs OS-level sandboxing, key management, resource quotas, and hardware fault injection, but the engineering skeleton is already clear.

Source: [LLMRSIHarness interactive showcase](https://ai-v5.github.io/LLMRSIHarness-public/); [LLMRSIHarness-public GitHub](https://github.com/ai-v5/LLMRSIHarness-public); [README](https://github.com/ai-v5/LLMRSIHarness-public/blob/main/README.md).
