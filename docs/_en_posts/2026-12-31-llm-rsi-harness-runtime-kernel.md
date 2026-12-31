---
title: "LLMRSIHarness: the control plane for evidence-backed RSI"
date: 2026-12-31T21:10:00+08:00
summary: "A Rust runtime gives recursive improvement an authority boundary, statistical promotion gates, crash recovery, and pluggable domain adapters."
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
editorial_version: v2
permalink: /en/2026/12/31/llm-rsi-harness-runtime-kernel/
translated_on: "2026-12-31"
source_sha256: "de568f5d0baa25ebf1cb4e76307f5360e6736e51a478634b43445840e9fb2ba0"
---
LLMRSIHarness upgrades “an agent that keeps trying” into a runtime with authority boundaries, evaluation evidence, and crash recovery. Its Rust RSI (Recursive Self-Improvement) kernel ties goal contracts, candidate versions, evaluation, budgets, permissions, and runtime state into one auditable path.

The [interactive showcase](https://ai-v5.github.io/LLMRSIHarness-public/) and [GitHub repository](https://github.com/ai-v5/LLMRSIHarness-public) are public under Apache-2.0. The showcase reports **177 Verified Tests**, **8 Crates**, **5 Core Tasks**, **10 Data Conduits**, **60 FPS Live**, and a **32 KiB Cap**; the README keeps verified features, mechanism validation, and prototype boundaries separate.

## Candidates lose the right to rewrite the rules

**L4B_CORE_PREFIXES** separates a trusted authority plane from an untrusted evolution plane and applies default-deny writes to control, storage, and evaluation paths. Candidates evolve in isolated Git worktrees. Owner HMAC-SHA256 freezes **GoalContract**, **AgentCharter**, and **PackManifest**, while an encrypted **HoldoutVault** sends retained cases through **--holdout-stdin** only.

Promotion uses paired ABBA gates: Mann-Whitney U, Bonferroni correction, and a non-regression holdout constraint. The control plane owns the judge.

## Five interruptions are part of the state machine

SQLite WAL is the source of truth. **atomic_commit_candidate_decision** commits candidate decisions and pointers in one CAS transaction across **LockedParent**, **Dispatched**, **Evaluating**, **Post-Commit**, and **Paused**. A restart reads the ledger and idempotency keys before acting.

**Infinite Mode** persists **Resting**, releases locks, sleeps for X minutes, and wakes against the latest database, change fingerprint, and **STOP** signal. It then chooses **Continue**, **RestAgain**, or **Stop**—a useful shape for long operator searches and scheduler experiments.

## Domain packs keep one kernel reusable

External **TOML/JSON DeclarativeDomainPack** files describe evaluators, and **rsi.provider.v1** attaches execution backends over JSON-RPC stdio. Eight crates divide core entities, protocol, storage, evaluation, providers, runtime, dashboard, and CLI. The public **TASK-000** path has run real cargo build / cargo test in a detached checkout; **rsi-supervisor** switches binaries and rolls back failed candidates. That is evidence for an offline repository loop.

## The dashboard stays outside the lock

**rsi-dashboard** reads SQLite WAL read-only and serves **/api/stream** through zero-dependency HTTP/1.1 and SSE without taking **DataDirLock**. A **presenter** role emits **rsi.presenter.v1**. Execution prompts are capped at **32 KiB**, with raw and trimmed sizes plus SHA-256 recorded. Repeated flat candidates get **CandidateFeedback / AttemptFeedback** without changing evaluation, promotion, or budget invariants.

## The matrix shows what is ready

The README calls the WAL ledger, Owner HMAC and encrypted holdout, **L4B_CORE_PREFIXES**, five-point recovery, Dashboard/Presenter, and Infinite Mode “Real (Verified).” DomainPack and Rubric are “Mechanism / Offline” for CPU or synthetic replay. OS-level multi-user sandboxing and an audited cryptographic library remain “Prototype Boundary”: application permissions, key-file ACLs, Git worktrees, and optional **ExternalSandbox** exist; **ed25519** and **chacha20poly1305** are not integrated.

That separation is the project's strongest editorial choice. A passing test, an offline self-build, and production isolation are different milestones. For Ascend, GPU, or heterogeneous clusters, operators, communication policies, scheduler parameters, and compiler artifacts can become DomainPacks, while MFU, P99, goodput, error rate, and rollback cost live in a GoalContract. OS sandboxing, key management, quotas, and hardware fault injection remain the next engineering work.

Source: [LLMRSIHarness interactive showcase](https://ai-v5.github.io/LLMRSIHarness-public/); [LLMRSIHarness-public GitHub](https://github.com/ai-v5/LLMRSIHarness-public); [README](https://github.com/ai-v5/LLMRSIHarness-public/blob/main/README.md).
