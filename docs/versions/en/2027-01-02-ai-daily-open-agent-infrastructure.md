---
title: "January 2 AI Daily: Sparse MoE, Agent Discovery, and Persistent Sandboxes"
date: 2027-01-02T07:30:00+08:00
summary: "By the 05:30 Beijing cutoff on January 2, River-1-Base, ARD 1.0, the Cube Sandbox 1.0 preview, and MAI Cyber 2 Flash connected sparsity, tool discovery, execution state, and task cost."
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
layout: post
lang: en
version_of: /en/2027/01/02/ai-daily-open-agent-infrastructure/
permalink: /en/2027/01/02/ai-daily-open-agent-infrastructure/v1/
alternate: /2027/01/02/ai-daily-open-agent-infrastructure/v1/
translated_on: "2027-01-02"
source_sha256: "0707a731b418abe36efa920cacd8ab59087a6ed1b0d07ba19b28c1e442627748"
---

Using a hard cutoff of **05:30 Beijing time on January 2, 2027**, this list keeps four updates with primary-source support and real consequences for model or agent systems. The common thread is a shift in the system boundary toward sparse routing, runtime discovery, execution state, and cost per successful task.

## River-1-Base pushes sparse MoE to 2.66T

River AI released River-1-Base on December 31 as an open-weight base model with **2.66T** total parameters, **52.8B** active per token, and a native 1M context. Its architecture table lists 1,536 routed experts per layer, top-16 routing, and Engram conditional memory. River also reports training on 2,304 NVIDIA GB300 GPUs at 57.3% MFU over 15.42T tokens. These training and evaluation figures come from the publisher and should be read as public claims for now.

## Hugging Face moves agent discovery to 1.0

On December 31, Hugging Face released Agentic Resource Discovery 1.0 and connected Banyan to Hugging Face Discover. ARD uses a shared ai-catalog.json entry model, JSON-LD vocabularies, and federated POST /search so agents can discover MCP services, Skills, and data catalogs at runtime instead of carrying a hard-coded tool list in context. Banyan currently covers more than 125,000 public variables. Across 18 multi-step public-data questions and 720 attempts, Hugging Face reports average wall time falling from 130.8 seconds to 45.9 seconds, agent context and output tokens from 41.2k to 18.3k, and average inference cost from 4.30 cents to 2.15 cents; those are project-run experiments.

## Cube Sandbox 1.0 gives agent workspaces a longer life

Tencent Cloud previewed Cube Sandbox 1.0 on December 31, combining persistent execution environments with production sandbox-cluster operations. Built on RustVMM and KVM, it runs each sandbox in a microVM with a dedicated kernel. The announcement cites average cold starts below 60 ms and hundred-millisecond-scale snapshot, pause, and local-resume tests. For long-running agents, the key move is releasing idle compute while preserving files and runtime state for recovery on a compatible node. This remains a GA preview, so the final release boundary is still pending.

## MAI Cyber 2 Flash trades specialization for scan economics

Microsoft announced on December 31 that MAI Cyber 2 Flash was available to preview customers in selected MDASH regions, with Microsoft Perception targeted for Q1 2027. Microsoft’s internal MDASH evaluation reports an 85.14% vulnerability-discovery success rate versus 90.70% for GPT-6 Cyber, at about 11% of the model inference cost; the result is internal to Microsoft. In web-application penetration testing, Microsoft also reports that multiple models raised white-box verified exploit coverage from 42.9% to 53.6%, alongside an estimated 25–70x model-cost difference.

## Engineering read

Together these updates move the agent-system target beyond choosing a larger model. Platforms now need to manage expert residency and routing, discovery requests, workspace pause and recovery, and cost per successful task. Training and inference acceptance should track expert activity, discovery overhead, recovery time, and useful-task unit cost in one contract.
