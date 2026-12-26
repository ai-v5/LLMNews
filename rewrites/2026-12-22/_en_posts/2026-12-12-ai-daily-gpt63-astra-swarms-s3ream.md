---
title: "AI Daily: GPT‑6.3 Astra rolls out. How to evaluate long jobs and audio-video understanding"
date: 2026-12-12T05:36:00+08:00
summary: "OpenAI releases GPT‑6.3 Astra; Anthropic updates its risk assessment for internal models; Hugging Face publishes a multi-agent communication comparison and a 1,017 TiB cross-cloud migration test. Plus engineering updates from verl and Codex."
last_modified_at: "2026-12-22"
section: daily
label: "AI News"
tags: [Models, Agents, Training, Data engineering]
demo: false
permalink: /en/2026/12/12/ai-daily-gpt63-astra-swarms-s3ream/
translated_on: "2026-12-22"
source_sha256: "33606290e6b75754bd4c3e93f5e13b9128e5bde610854c40cbd4a75f82a8fba0"
sources:
  - title: "OpenAI: Introducing GPT‑6.3 Astra"
    url: "https://openai.com/index/introducing-gpt-6-3-astra/"
  - title: "OpenAI API: GPT‑6.3 Astra specification and pricing"
    url: "https://developers.openai.com/api/docs/models/gpt-6.3-astra"
  - title: "Anthropic: Updated risk assessments for internal models"
    url: "https://www.anthropic.com/news/risk-report-updates"
  - title: "Hugging Face: Swarm communication protocols and controls"
    url: "https://huggingface.co/blog/training-swarms-part-2"
  - title: "Hugging Face: Parallel copying from S3 to HF Buckets"
    url: "https://huggingface.co/blog/hf-s3ream"
  - title: "verl: Exclude sequences without valid tokens"
    url: "https://github.com/verl-project/verl/pull/9184"
  - title: "Codex CLI 0.177.0: Official release notes"
    url: "https://github.com/openai/codex/releases/tag/rust-v0.177.0"
---

This issue covers December 11 at 05:36 to December 12 at 05:36 Beijing time (UTC+8). Where a vendor announcement carries only a date, we use the date on the original site; GitHub release and PR times are given in Beijing time.

## 1. GPT‑6.3 Astra: native audio-video understanding, plus a new reasoning mode for long jobs

**OpenAI released it on December 11.** The model is rolling out in stages to Plus, Pro, Business, Edu, and Enterprise users in ChatGPT and Codex. The API model ID is `gpt-6.3-astra`.

Audio-video support depends on the endpoint. The API spec describes two paths: Responses takes audio directly, and uploaded footage is read through the video understanding tool. Endpoints do not all accept the same audio and video inputs, so check each one before you integrate.

On specs: the context limit is **1.05 million tokens**, with a maximum of **922,000** input and **128,000** output tokens. Standard text API pricing is unchanged at **$8** input, **$0.40** cached input, and **$40** output per million tokens.

**Why it matters:** Codex and the Responses API gain a Persistent mode that lets the model spend longer iterating on a single task. On OpenAI's internal KernelGen 1P comparison, Persistent scored **76.5%** against **60.8%** at fixed max effort. The gap is in evaluation score, which measures how much gets solved and says nothing about speed; whether routine work can run reliably for a full day needs its own testing. When I run long-job comparisons, I put final pass rate, wall-clock time, call cost, and number of manual corrections in the same table.

## 2. Anthropic updates its automated R&D risk assessment; Model 7 stays internal

**Anthropic's site dates it December 10; [its official account](https://x.com/AnthropicAI/status/2131186019987063040) posted it on December 11 at 08:35 Beijing time.** For the internal Model 7, catastrophic risk from automated AI R&D moves from "low" to "uncertain". Misalignment risk stays "low", though the company considers it higher than in August. The change was not triggered by any internal incident.

Anthropic reaffirmed that its next frontier-model pretraining run is pushed to **January 2027**, depending on progress in weight security and alignment work. Small-scale R&D, experimental pretraining, and post-training on existing base models continue as normal.

**Why it matters:** What is new this round is the risk judgment and the evidence behind it. The delay was announced earlier, and Model 7 has not shipped. Anthropic says a few improvements have been completed independently by models and can go straight to production; having a model independently build its successor from scratch is still out of reach. When assessing R&D automation, keep two things apart: one improvement passing review, and the whole R&D pipeline closing the loop on its own.

## 3. Multi-agent collaboration: first ask whether the evidence is scattered

**Hugging Face published a research write-up and reproducible experiment on December 11.** It revisits the split-evidence task in HiddenBench from a [previous paper](https://arxiv.org/abs/2611.32606): four Qwen3.8-27B agents each hold part of the evidence.

- Ordinary shared message board: **36.9%** accuracy.
- A protocol that explicitly requires forwarding facts: **95.9%**, at a generation budget of roughly **6.2 independent attempts**.
- A single agent with the same budget and all the evidence from the start: **94.2%**.

The gain comes from a protocol built for exchanging facts, on this kind of split-evidence task; dropping agents into a group chat will not get you there. A 1.7-point gap between group and single agent is not grounds for calling the group stronger.

**Why it matters:** If one agent can comfortably read all the material, test a single agent with long reasoning plus independent sampling first. Only when evidence is inherently scattered by permissions, input budgets, or tool windows is a dedicated evidence-exchange scheme worth testing. A fair comparison tracks three things together: generation budget, the slowest dependency chain, and the cost of picking the final answer.

## 4. Hugging Face: 1,017 TiB of checkpoints copied across clouds in 5 hours 40 minutes

**Hugging Face released hf-s3ream on December 11.** The tool splits an Amazon S3 to HF Buckets transfer across multiple HF Jobs running in parallel, so the data never passes through the operator's machine.

The maintainers reported one cold-destination run: **11.7 million files, 1,017 TiB**, taking **5 hours 40 minutes** from planner start to completion. Concurrent copy jobs went from **16** to **64**, with average aggregate throughput of about **50 GiB/s**. The "under **$1/TiB**" figure counts HF Jobs only; AWS egress, request charges, and destination storage are billed separately.

**Why it matters:** With lots of small files, the bottleneck can be how many files per second the destination can register, not NIC bandwidth. The tool verifies mainly by file count and byte count, and can pinpoint filename and size mismatches when needed; it does not check content file by file. When moving training data or checkpoints, I recommend verifying a content manifest or hashes separately before switching read traffic, and doing an actual restore.

## 5. verl proposes fixing the sequence denominator in RL losses

**verl received PR #9184 on December 11 at 11:38; it has not been merged yet.** The problem sits in some per-sequence-averaged `seq-mean-*` paths: fully masked rows are left out of the numerator, but the denominator is still the nominal mini-batch size. For example, if 2 of 8 slots have an all-zero loss mask, the current code divides the valid numerator by 8 when the right denominator is 6.

The fix packs valid token count and valid sequence count into a single data-parallel reduction, and floors the denominator at 1 for fully masked batches to avoid 0/0. The author reports **143 CPU tests passing**. The bypass path that builds masks dynamically during the forward pass is untouched.

**Why it matters:** When the rejection-sampling or padding ratio shifts, gradient scale can shift with it. When debugging RL curves, I suggest logging nominal batch size, valid sequence count, and valid token count separately before comparing gradients. For now the PR stops at CPU unit tests; there is no production convergence or speedup data.

## 6. Codex CLI 0.177.0: live output survives switching work items

**GitHub marked the stable release on December 11 at 08:32.** The new terminal UI keeps live output and editor state when you switch between conversations, side chats, and Command Center work items. Cloud's `/plugins` can search the ChatGPT plugins installed on the account and reference them with autocomplete. The wait limit for loading project instructions goes up to **5 minutes**.

**Why it matters:** In parallel development, not losing context when switching views is far more useful than another shortcut key. The release notes cover interface state and loading behavior; remote process recovery and the context window are outside the scope of this update.
