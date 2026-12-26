---
title: "AI Daily: GPT‑6.3 Astra rolls out. How should we test long jobs and audio-video reasoning?"
date: 2026-12-12T05:36:00+08:00
summary: "OpenAI releases GPT‑6.3 Astra; Anthropic revises its internal model risk assessment; Hugging Face examines swarm communication and reports a 1,017 TiB migration. Plus engineering updates from verl and Codex."
section: daily
label: "AI News"
tags: [Models, Agents, Training, Data engineering]
demo: false
permalink: /en/2026/12/12/ai-daily-gpt63-astra-swarms-s3ream/v1/
translated_on: "2026-12-12"
source_sha256: ea8816d18de4d29036486b5d1769dea9be702391c0b1e8d436d2322090c71619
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
layout: post
lang: en
version_of: /en/2026/12/12/ai-daily-gpt63-astra-swarms-s3ream/
alternate: /2026/12/12/ai-daily-gpt63-astra-swarms-s3ream/v1/
---

Verification window: December 11 at 05:36 to December 12 at 05:36 Beijing time (UTC+8). Announcements that provide only a date retain the original site's date. GitHub release and PR times are shown in Beijing time.

## 1. GPT‑6.3 Astra adds native audio-video understanding and a mode for longer jobs

**OpenAI released the model on December 11.** Rollout started for Plus, Pro, Business, Edu, and Enterprise users in ChatGPT and Codex. The API model ID is `gpt-6.3-astra`. Announcement and availability are separate: the API specification explicitly says Responses can take direct audio and use the video understanding tool for uploaded footage. That does not make audio and video inputs identical across endpoints. The model lists **1.05 million** context tokens, with **922,000** maximum input and **128,000** maximum output tokens. Standard text API prices per million tokens remain **$8 input, $0.40 cached input, and $40 output**.

**Why it matters:** Codex and the Responses API add Persistent mode, which gives the model longer to iterate on one task. On OpenAI's internal KernelGen 1P evaluation, Persistent scored **76.5%** versus **60.8%** at fixed max effort. This is a score difference on that test, not a speedup or a guarantee that routine work can run unattended for a day. Long-job trials should report final pass rate, wall-clock time, call costs, and manual interventions together.

## 2. Anthropic revises automated R&D risk; Model 7 remains internal

**Anthropic's site dates the update December 10; [its official account](https://x.com/AnthropicAI/status/2131186019987063040) publicized it on December 11 at 08:35 in Beijing.** For internal Model 7, Anthropic moved its catastrophic-risk assessment for automated AI R&D from low to uncertain. It still rates catastrophic misalignment risk as low, but higher than in August, and says the change does not stem from a particular internal incident. The company reaffirmed that the next frontier-model pretraining run is delayed until **January 2027**, conditional on weight security and alignment work. Smaller R&D, experimental pretraining, and post-training on existing base models continue.

**Why it matters:** The new material is the risk assessment and its reasoning, not a second delay or the release of Model 7. Anthropic reports isolated improvements that models developed independently and that could be used in production; it does not report an autonomous system building a successor from scratch. One accepted improvement and a fully autonomous R&D loop are different milestones.

## 3. For a swarm, ask whether the evidence is scattered

**Hugging Face published an analysis and reproducible exercise on December 11.** It revisits HiddenBench from a [previous paper](https://arxiv.org/abs/2611.32606), where four Qwen3.8-27B agents start with different pieces of evidence. The ordinary shared board attained **36.9%** accuracy; a protocol that specifically forwarded facts reached **95.9%**, on roughly the generation budget of **6.2 independent attempts**. A single agent given all evidence up front reached **94.2%** at equal budget. These are results for a specific task, not a generic benefit from adding a shared chat. The 1.7-point difference is not enough to conclude that the group is stronger.

**Why it matters:** If one agent can read everything, first test a longer solo run and independent sampling. If permissions, input budgets, or tool windows leave evidence scattered, test a protocol for exchanging the evidence itself. Compare generation budgets, the longest dependency chain, and the cost of selecting the final answer.

## 4. Hugging Face reports a 1,017 TiB checkpoint transfer in 5 hours 40 minutes

**Hugging Face introduced hf-s3ream on December 11.** It breaks a copy from Amazon S3 to HF Buckets across multiple HF Jobs without routing the data through the operator's computer. In a single contributor-reported test with a cold destination, **11.7 million files totaling 1,017 TiB** took **5 hours 40 minutes** from planner start to finish. Concurrent copy jobs increased from **16 to 64**, averaging about **50 GiB/s** in aggregate. The reported figure of **less than $1/TiB** covers HF Jobs only. AWS data transfer, requests, and destination storage are billed separately.

**Why it matters:** For small files, destination registration rate can matter more than network bandwidth. The tool chiefly checks file and byte counts and looks for name and size differences when needed; it does not checksum each file. Before switching production readers to migrated training material or checkpoints, independently verify a content manifest or hashes and test restore.

## 5. verl proposes fixing the sequence denominator in RL losses

**The verl project received PR #9184 on December 11 at 11:38; it was open at cutoff.** Some `seq-mean-*` losses omit all-masked rows from the numerator but still divide by nominal mini-batch size. For example, if two of eight slots have an all-zero loss mask, the existing path under that assumption divides the valid numerator by eight instead of six. The proposal packs valid token and sequence counts into one data-parallel reduction, and clamps the denominator to at least one for a fully masked batch to avoid division by zero. The contributor reports **143 CPU tests passed**. The bypass path that creates a dynamic mask during forward is unchanged.

**Why it matters:** A changing rejection-sampling or padding fraction can also change gradient scale. Record nominal batch size, valid sequences, and valid tokens separately before comparing gradients. This is not a released fix, and the PR does not establish convergence or acceleration in production.

## 6. Codex CLI 0.177.0 keeps live output when switching work items

**GitHub marked the stable release on December 11 at 08:32.** The terminal UI retains live output and editor state when switching among conversations, side chats, or Command Center tasks. Cloud's `/plugins` can search installed ChatGPT plugins for the account and autocomplete references to them. The release notes also extend the project-instruction loading limit to **five minutes**.

**Why it matters:** For parallel development, keeping view state between tasks is more useful than another keystroke. The release notes support claims about interface state and loading behavior, not remote-process recovery or a larger model context window.
