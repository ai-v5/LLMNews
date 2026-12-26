---
title: "AI Daily | November 3: vLLM 0.33.0 updates dependencies as REGULUS and 800V DC power enter deployment"
date: 2026-11-03T08:00:00+08:00
summary: "Four engineering updates from the past 24 hours: vLLM 0.33.0 tightens dependencies and adds a lossy speedup option, Ceva and Mobilint ship an edge SoC, Envision runs an 800V DC system under live load, and Tripo turns 3D generation into reusable workflows."
last_modified_at: "2026-12-22"
section: daily
label: "AI Daily"
tags: ["Inference", "Edge AI", "Data centers", "3D generation"]
demo: false
sources:
  - title: "vLLM v0.33.0 release notes"
    url: "https://github.com/vllm-project/vllm/releases/tag/v0.33.0rc3"
  - title: "Ceva and Mobilint announce REGULUS"
    url: "https://www.prnewswire.com/news-releases/ceva-and-mobilint-advance-physical-ai-with-regulus-edge-ai-soc-302925294.html"
  - title: "Envision announces deployment of its 800V DC system"
    url: "https://www.prnewswire.com/news-releases/envision-achieves-worlds-first-commercial-deployment-of-integrated-800v-dc-sst-based-power-system-in-large-scale-ai-data-center-302926109.html"
  - title: "Tripo announces Agentic Canvas"
    url: "https://www.prnewswire.com/news-releases/tripo-ai-unveils-agentic-canvas-to-make-ai-3d-more-accessible-and-scalable-302926715.html"
permalink: /en/2026/11/03/ai-daily-inference-edge-power/
translated_on: "2026-12-22"
source_sha256: "e4edb6cde794de833a1c7d4aba5b3e0abff8c32f4564f8375bd09d5afc0fe0e4"
---

Over the past 24 hours, four public updates landed across inference software, edge silicon, data center power, and 3D production pipelines. They point to the same engineering shift: attention is moving from getting models to run to delivering reliably under fixed cost, quality, and operating constraints. The reporting window runs from 07:30 on November 2 to 07:30 on November 3, 2026, Beijing time (23:30 November 1 to 23:30 November 2 UTC). All four items draw from original release records, with specs and deployment status attributed to the publishers.

## 1. vLLM 0.33.0: upgraded dependencies, tighter rollout gates

vLLM released v0.33.0 at 10:10:05 UTC on November 2 (18:10:05 Beijing time; [project release record](https://github.com/vllm-project/vllm/releases/tag/v0.33.0rc3)). When checked, the GitHub tag was still `v0.33.0rc3`, while the release record had `prerelease` set to `false`. The timestamp above reflects the release record rather than the tag creation time.

This release moves the stack to PyTorch 2.14.0 and drops the extra CUDA 12.9 wheels and images; CUDA 13.0 was already the default variant beforehand. It also adds FLy, an opt-in lossy speculative verification policy, and raises the NIXL connector's minimum dependency to NIXL 1.5.

Throughput is only one variable in an inference engine upgrade. Dependencies, image tags, and output semantics are just as critical to production readiness. I would tag FLy explicitly as an optional lossy policy so nobody enables it by default expecting lossless speedups. If your team plans to move to 0.33.0, verify your CUDA 13.0 image tags and the NIXL 1.5 dependency requirement first.

## 2. Ceva and Mobilint: REGULUS enters production as MLD-R1 ships

At 00:00 US Eastern time on November 2 (05:00 UTC, 13:00 Beijing time), Ceva [announced](https://www.prnewswire.com/news-releases/ceva-and-mobilint-advance-physical-ai-with-regulus-edge-ai-soc-302925294.html) that Mobilint's REGULUS edge AI SoC integrates its SensPro AI DSP and NeuPro-Nano NPU. According to Ceva, this marks the NeuPro NPU family's first production deployment, and the REGULUS-based MLD-R1 USB accelerator is now shipping.

The published specs list 10 TOPS, under 3W of power, and up to 8GB of memory. Those numbers describe a low-power edge envelope; peak TOPS alone says little about LLM token generation speed. When evaluating the part, focus on whether perception, signal processing, and neural inference can run together on the target device, and weigh precision, target models, operator coverage, and end-to-end power draw together.

## 3. Envision: 800V DC power system carries live AI workloads

At 02:42 US Eastern time on November 2 (07:42 UTC, 15:42 Beijing time), Envision [announced](https://www.prnewswire.com/news-releases/envision-achieves-worlds-first-commercial-deployment-of-integrated-800v-dc-sst-based-power-system-in-large-scale-ai-data-center-302926109.html) that its 800V DC power system—combining solid-state transformers, energy storage, and controls—is supplying live compute workloads at the Galaxy AI data center campus in Ulanqab. Envision calls it the world's first commercial deployment. The 3GW figure in the announcement refers to the campus's planned total capacity; actual commissioned capacity and the number of accelerators online require separate figures.

High-density compute puts power conversion and transient load response straight on the critical path. Putting this architecture under live workloads is a milestone worth tracking. Whether it yields a cost advantage hinges on measured efficiency, reliability, maintenance costs, and long-term operating data—voltage level alone settles very little.

## 4. Tripo: turning one-off 3D generation into an editable workflow

At 12:08 US Eastern time on November 2 (17:08 UTC, 01:08 Beijing time on November 3), Tripo [released Agentic Canvas](https://www.prnewswire.com/news-releases/tripo-ai-unveils-agentic-canvas-to-make-ai-3d-more-accessible-and-scalable-302926715.html). According to the announcement, users can prompt AI to assemble node-based 3D workflows, inspect and edit individual nodes, chain generation, texturing, retopology, rigging, and export, and save, duplicate, and reuse workflows in batches.

The real gain here is an editable, repeatable pipeline; any leap in base generation quality remains to be shown. To judge how much rework it actually cuts, I would run target assets through full acceptance checks covering topology, materials, rigging, and import results.

## Today's observation

Put side by side, these four updates highlight concrete production bottlenecks: dependencies, image tags, and lossy semantics flags in inference software; concurrent workloads and real-operator power draw in edge silicon; long-term efficiency, reliability, and maintenance costs in data center power; and downstream asset acceptance in 3D tooling. Models and hardware keep advancing, yet these hard constraints still decide what makes it into production.
