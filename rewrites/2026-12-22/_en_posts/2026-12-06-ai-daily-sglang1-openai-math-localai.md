---
title: "AI Daily: SGLang 1.0 stops a cache collapse, OpenAI posts 4D Poincaré drafts, and Dot's code checks out"
date: 2026-12-06T05:30:00+08:00
summary: "SGLang's 59% throughput gain comes from keeping prefix caches alive under congestion, while two AI math items each back only part of the headline."
last_modified_at: "2026-12-22"
section: daily
label: "AI News"
tags: ["Inference","AI for mathematics","Agents"]
demo: false
permalink: /en/2026/12/06/ai-daily-sglang1-openai-math-localai/
translated_on: "2026-12-22"
source_sha256: "bec093729c21235e718712c4f9167c5694e4035765ba2a36f8ad8d4daa37674f"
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
---

Two stories lead today's list. SGLang 1.0's headline 59% speedup comes down to stopping a cache collapse under heavy load. OpenAI's four-dimensional math release puts proof artifacts in the open, leaving actual checker runs and peer review still ahead. Everything below covers the 24 hours ending December 6, 05:30 Beijing time; sources without a published timestamp use the date shown on the page.

## 1. SGLang 1.0: the 59% speedup comes from stopping a cache collapse

[SGLang 1.0](https://github.com/sgl-project/sglang/releases/tag/v1.0.0) shipped on December 5 at 06:25 Beijing time. It removes several flags deprecated back in 0.5, so configs that previously emitted warnings now fail outright at startup or request entry. The Rust router `sgl-router 0.1.0` replaces the old gateway, while the experimental Rust HTTP frontend stays off by default. On the model side, the release adds support for Kimi K3.1 Pro and others.

The up-to-59% throughput claim in the release notes traces back to a [P/D scheduler change benchmark](https://github.com/sgl-project/sglang/pull/46812). It runs FP4 DeepSeek-V4.1-Flash on GB300, replaying multiturn agentic traffic across 7,480 concurrent sessions. Previously, once decode slots filled up, requests sat in the prefill bootstrap queue with no cache refresh; their prefixes got evicted from GPU memory, the next turn pulled them back from external cache, and prefill bogged down further. The patch makes one targeted change: refresh queued prefixes too.

The numbers move sharply:
- Device prefix hits rose from 20.5% to 73% of prompt tokens—more than 3.5x the original rate. L3 share dropped from 74% to 22%, taking over half of prompt tokens off external cache reloads.
- P90 time to first token fell from 147 seconds to 59.8 seconds, cutting nearly 60% off the congestion tail.
- That +59% throughput figure comes straight from this congested scenario; throughput in the healthy control moved by −2.5%, which the author treated as noise.

The gain depends on high-concurrency congestion and multiturn prefix reuse. Before upgrading, I would run a dedicated pass over legacy launch flags, then re-benchmark against your own concurrency, prefix-reuse rate, and P90 latency target.

## 2. OpenAI releases counterexample drafts for smooth 4D Poincaré

On December 5 at 09:03 Beijing time, the [OpenAI math repository](https://github.com/openai/math/pull/7) merged six manuscripts plus Lean artifacts claiming a smooth manifold that is homeomorphic to the standard four-sphere yet not diffeomorphic to it. Under continuous deformation alone, the two count as the same space; once smooth structure matters, they part ways. This is a distinct proposition from the [three-dimensional Poincaré conjecture](https://www.claymath.org/millennium/poincare-conjecture/) solved by Perelman, whose 3D result stands untouched.

Start by reading the exact boundary. The [formalization scope notes](https://github.com/openai/math/blob/231fff3/lean/docs/381.md) restrict the machine-checking target to the negation of the smooth four-dimensional conjecture. Other manuscript claims—such as an exact Yamabe invariant and infinitely many counterexamples—sit outside that target. The release PR also states explicitly that Lean and Comparator were not run while preparing the merge.

So these materials are currently public and waiting on verification runs. Judge progress along three separate tracks: what formal artifacts sit in the repo, what Lean and Comparator actually output when run, and how peers review each manuscript individually.

## 3. A persistent agent produces 633 constant-weight codewords; the table has since hit 640

In a December 4 [write-up](https://echo.ls/dots-cwc/), a user reports asking Dot only to track new developments on the problem and later receiving a 633-codeword construction derived from a 630-codeword seed. We applied the published patch to the [630-codeword seed](https://aeb.win.tue.nl/codes/cwc/d12/a32.12.15.630H) and rebuilt the candidate. All three checks pass: 633 distinct codewords, exact weight 15 in every 32-bit word, and a minimum Hamming distance of 12 across all 200,028 pairs.

By December 5, [Brouwer's public table](https://aeb.win.tue.nl/codes/Andw.html) had already moved on to another contributor's [640-codeword construction](https://aeb.win.tue.nl/codes/cwc/d12/a32.12.15.640H), which passes the same three checks. So 633 has already been beaten, and 640 itself is simply the current best lower bound rather than an optimality proof.

The construction itself is straightforward to verify from scratch; how Dot steered its search in the background rests solely on the user's firsthand account. It works well as a case study of a persistent agent delivering a small, checkable result—claiming general autonomous research capability will take stronger evidence.

## 4. OpenAI and Anthropic pull post-quantum migration forward to H1 2027

In a December 5 [joint statement](https://openai.com/index/joint-statement-recent-advances-cryptography/), both companies said internal testing of unreleased models turned up weaknesses in some existing cryptography and that they reported the findings to the U.S. government. According to the statement, NIST's post-quantum standards are unaffected and there is no immediate threat to the public. Both plan to finish migrating their own systems in the first half of 2027, starting earlier on critical systems.

That timeline governs those two companies' infrastructure alone; externally, there is no industry-wide deadline yet and no sign of widespread impact on public systems. For infrastructure teams, I would map out ownership now—certificates, key management, and third-party dependencies—and fold migration rehearsals and rollback paths into upcoming upgrade plans.

## 5. LocalAI 5.2.0: VRAM streaming for inference, human approval for workflows

[LocalAI v5.2.0](https://github.com/mudler/LocalAI/releases/tag/v5.2.0) shipped on December 5 at 17:08 Beijing time. On the inference side, the updated `llama.cpp` path adjusts drafting based on queued load and streams model experts when GPU memory runs tight. On the workflow side, runs can trigger on file arrival, an event, or a schedule, then pause for human approval before sending results out.

Expert streaming is a simple trade: data movement buys VRAM capacity. Don't stop acceptance testing at startup—run sustained load and watch both throughput and tail latency. Draw clean lines on workflow permissions too: triggering, reading inputs, and sending externally are three separate capabilities, so keep outbound actions behind explicit sign-off even when the rest of the workflow runs automatically.
