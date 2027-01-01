---
title: "Four Engineering Signals: Sparse Experts, Runtime Discovery, and Durable Workspaces"
date: 2027-01-02T07:30:00+08:00
summary: "By the 05:30 Beijing cutoff on January 2, four public updates tied model scale to tool discovery, agent state, and the cost of security work."
section: daily
label: "AI News"
tags: [Models, MoE, Agents, Inference, Open Source]
demo: false
sources:
  - title: "River-1-Base official release"
    url: "https://river.ai/river-1-base"
  - title: "Hugging Face ARD 1.0 and Banyan"
    url: "https://huggingface.co/blog/agentic-resource-discovery"
  - title: "Tencent Cloud Cube Sandbox 1.0 preview"
    url: "https://www.prnewswire.com/news-releases/tencent-cloud-previews-cube-sandbox-1-0--an-open-source-sandbox-platform-for-ai-agents-at-scale-302975794.html"
  - title: "Microsoft MAI Cyber 2 Flash"
    url: "https://www.microsoft.com/en-us/security/blog/2026/12/31/changing-the-economics-of-agentic-cybersecurity-with-mai-cyber-2-flash/"
editorial_version: v2
permalink: /en/2027/01/02/ai-daily-open-agent-infrastructure/
translated_on: "2027-01-02"
source_sha256: "b092d8efa30d8ddc987a923dbd61b0a7f564c9e0cafac1f012ba9ff19d8807d7"
---

By the 05:30 Beijing cutoff on January 2, 2027, only four updates clear today’s bar, and they form a coherent systems picture: 2.66T-scale sparse models separate capacity from per-token compute, agents move tool and data discovery out of static context, execution environments retain state across steps, and specialized security models buy down task cost.

## River-1-Base pushes sparse capacity further

River AI published River-1-Base on December 31 with **2.66T** total parameters, **52.8B** active per token, and a native 1M context. Each layer has 1,536 routed experts, top-16 selection, and Engram conditional memory. River says the run used 2,304 NVIDIA GB300 GPUs and 15.42T tokens at 57.3% MFU; those figures come from River’s own record.

## ARD 1.0 lets agents find tools and data at runtime

Hugging Face moved Agentic Resource Discovery to 1.0 on December 31 and connected Banyan to Discover. A shared ai-catalog.json model, JSON-LD metadata, and federated POST /search put MCP services, Skills, and data catalogs behind one discovery layer. Banyan now covers more than 125,000 public variables. In 18 multi-step public-data questions and 720 attempts, Hugging Face reports wall time falling from 130.8 seconds to 45.9 seconds, agent context and output tokens from 41.2k to 18.3k, and average inference cost from 4.30 cents to 2.15 cents; the experiment belongs to the project team.

## Cube Sandbox 1.0 previews durable agent workspaces

Tencent Cloud previewed Cube Sandbox 1.0 on December 31. The RustVMM and KVM platform gives each sandbox a microVM with its own kernel, aiming to release idle compute while retaining files and runtime state for recovery on compatible nodes. The announcement cites average cold starts below 60 ms and hundred-millisecond-scale snapshot, pause, and local-resume results. It is still a GA preview, so the final production boundary awaits the release.

## MAI Cyber 2 Flash makes security scanning more specialized

Microsoft announced MAI Cyber 2 Flash for selected MDASH preview regions on December 31 and targets Microsoft Perception for Q1 2027. Its internal results report 85.14% vulnerability-discovery success versus 90.70% for GPT-6 Cyber, at about 11% of the latter’s model inference cost. In web penetration testing, Microsoft reports a multi-model setup lifting white-box verified exploit coverage from 42.9% to 53.6% and estimates model costs 25–70x lower.

## The shared systems lesson

These stories weaken the idea that a larger model alone solves the problem. Platforms must coordinate expert routing, discovery traffic, workspace recovery, and cost per successful task. Acceptance metrics should put expert activity, discovery overhead, recovery time, and useful-task unit cost on the same sheet.
