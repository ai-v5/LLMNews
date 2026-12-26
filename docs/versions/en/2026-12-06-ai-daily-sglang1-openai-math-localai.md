---
title: "AI Daily: SGLang 1.0, OpenAI's four-sphere claim, and a checkable Dot result"
date: 2026-12-06T05:30:00+08:00
summary: "Why SGLang's 59% gain came from preventing a cache collapse, and what two AI math results actually establish."
section: daily
label: "AI News"
tags: ["Inference","AI for mathematics","Agents"]
demo: false
permalink: /en/2026/12/06/ai-daily-sglang1-openai-math-localai/v1/
translated_on: "2026-12-06"
source_sha256: 9e50851083bd645769b44028dd8253d9417b84916a4375af6087654d9c1d8406
sources:
  - title: "SGLang v1.0.0 release notes"
    url: "https://github.com/sgl-project/sglang/releases/tag/v1.0.0"
  - title: "SGLang P/D scheduler change and its benchmarks"
    url: "https://github.com/sgl-project/sglang/pull/46812"
  - title: "OpenAI math repository release PR"
    url: "https://github.com/openai/math/pull/7"
  - title: "Formalization scope for OpenAI result family 381"
    url: "https://github.com/openai/math/blob/231fff3/lean/docs/381.md"
  - title: "Clay Mathematics Institute: the three-dimensional Poincaré conjecture"
    url: "https://www.claymath.org/millennium/poincare-conjecture/"
  - title: "Firsthand account from a Dot user"
    url: "https://echo.ls/dots-cwc/"
  - title: "Brouwer’s public constant-weight code tables"
    url: "https://aeb.win.tue.nl/codes/Andw.html"
  - title: "Stapleton’s 630-codeword seed"
    url: "https://aeb.win.tue.nl/codes/cwc/d12/a32.12.15.630H"
  - title: "The 640-codeword construction listed in the table"
    url: "https://aeb.win.tue.nl/codes/cwc/d12/a32.12.15.640H"
  - title: "Joint statement from OpenAI and Anthropic"
    url: "https://openai.com/index/joint-statement-recent-advances-cryptography/"
  - title: "LocalAI v5.2.0 release notes"
    url: "https://github.com/mudler/LocalAI/releases/tag/v5.2.0"
layout: post
lang: en
version_of: /en/2026/12/06/ai-daily-sglang1-openai-math-localai/
alternate: /2026/12/06/ai-daily-sglang1-openai-math-localai/v1/
---

**What to watch:** One of SGLang 1.0's throughput gains comes from preventing a cache collapse under load. In OpenAI's four-dimensional math release, making proof artifacts available is a different step from obtaining independent verification.

**Reporting cutoff:** December 6, 05:30 Beijing time, covering the preceding 24 hours. Sources without a public time are labeled by their page date.

## 1. SGLang 1.0: the 59% throughput gain came from preventing a cache collapse

**What happened (December 5, 06:25 Beijing time):** [SGLang 1.0](https://github.com/sgl-project/sglang/releases/tag/v1.0.0) removes some options already deprecated in 0.5. Some configurations that previously generated warnings now fail at startup or when a request arrives. The Rust router sgl-router 0.1.0 replaces the old gateway; the experimental Rust HTTP frontend remains off by default. The release also lists new model support, including Kimi K3.1 Pro.

**Why it matters:** The [scheduler comparison](https://github.com/sgl-project/sglang/pull/46812) used GB300, FP4 DeepSeek-V4.1-Flash, and an agentic multiturn replay at 7,480 concurrent sessions. When decode slots filled, requests waited in the prefill bootstrap queue. Their prefixes could be evicted from device memory, and reloading them from an external cache slowed prefill further. Adding this queue to prefix refresh raised the share of prompt tokens served by the device cache from 20.5% to 73% and lowered the L3 share from 74% to 22%. P90 time to first token fell from 147 to 59.8 seconds. The release's up-to-59% throughput gain is from this congested case; throughput was down 2.5% in the healthy control, which the author regarded as noise. Check old launch options and rerun tests at your own concurrency, prefix reuse, and P90 latency targets before upgrading.

## 2. OpenAI releases manuscripts claiming a counterexample to smooth four-dimensional Poincaré

**What happened (December 5, 09:03 Beijing time, repository merge):** The [OpenAI math repository](https://github.com/openai/math/pull/7) published six manuscripts and Lean artifacts. The authors claim there is a smooth manifold homeomorphic to the standard four-sphere but not diffeomorphic to it. The two agree as topological spaces but, under the claim, not as smooth spaces. This does not overturn the [three-dimensional Poincaré conjecture](https://www.claymath.org/millennium/poincare-conjecture/) proved by Perelman.

**Why it matters:** The [repository's scope notes](https://github.com/openai/math/blob/231fff3/lean/docs/381.md) limit the machine-checking target to the negation of the smooth four-dimensional conjecture. Other manuscript claims, such as an exact Yamabe invariant and infinitely many examples, are outside that target. The release PR says Lean and Comparator were not run while that merge was being prepared. The availability of a formal artifact, actual checker runs, and peer review of each manuscript are separate kinds of evidence.

## 3. A persistent agent supplies 633 constant-weight codewords; the public table now lists 640

**What happened (firsthand post dated December 4; later table update December 5):** A user [reported](https://echo.ls/dots-cwc/) asking a Dot only to follow a topic and later receiving a construction of size 633 derived from a 630-word seed. We applied the published patch to the [630-word seed](https://aeb.win.tue.nl/codes/cwc/d12/a32.12.15.630H). All 633 words were distinct, each 32-bit word had exactly 15 ones, and the minimum Hamming distance across 200,028 pairs was 12. [Brouwer's public table](https://aeb.win.tue.nl/codes/Andw.html) now lists another contributor's [640-word construction](https://aeb.win.tue.nl/codes/cwc/d12/a32.12.15.640H), which passed the same checks.

**Why it matters:** The 633 construction is no longer the table's strongest lower bound, and 640 is not an optimality proof. The construction is verifiable; how the agent decided to search in the background is based on the user's account. This is a useful example of a persistent agent producing a small checkable result, not evidence for general autonomous research ability.

## 4. OpenAI and Anthropic pull their post-quantum migrations forward to the first half of 2027

**What happened (December 5, statement date):** In a [joint statement](https://openai.com/index/joint-statement-recent-advances-cryptography/), the companies said internal testing of unreleased models found weaknesses in some existing cryptography and that they reported the findings to the U.S. government. They said the findings do not affect NIST's post-quantum standards and do not pose an immediate threat to the public. They plan to migrate their own systems in the first half of 2027, with critical systems moving earlier.

**Why it matters:** This is a migration plan for two companies, not an industry deadline or evidence of widespread compromise. For infrastructure teams, a practical first step is to inventory who owns certificates, key management, and third-party dependencies, then plan migration rehearsals and rollback.

## 5. LocalAI 5.2.0 adds both inference controls and a place to pause for approval

**What happened (December 5, 17:08 Beijing time):** [LocalAI v5.2.0](https://github.com/mudler/LocalAI/releases/tag/v5.2.0) updates the llama.cpp path to adapt drafting to queued load and stream model experts when GPU memory is tight. Workflows can start when a file arrives, on an event, or on a schedule, and can pause for human approval before sending their results.

**Why it matters:** Streaming experts trades data movement for capacity. Measure sustained throughput and tail latency as well as whether the model starts. Likewise, triggering a workflow, reading inputs, and sending results are distinct permissions; automation does not by itself authorize external actions.
