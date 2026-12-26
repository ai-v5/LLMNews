---
title: "AI Daily | November 3: vLLM updates its inference stack, edge chips and 800V power enter deployment"
date: 2026-11-03T08:00:00+08:00
summary: "Four developments from the past 24 hours cover vLLM 0.33.0, edge chips from Ceva and Mobilint, Envision’s 800V power system and Tripo’s reusable 3D workflows."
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
permalink: /en/2026/11/03/ai-daily-inference-edge-power/v1/
translated_on: "2026-12-03"
source_sha256: 97c80c2e90321a04566142a9b9392f6efd25875a310fef40e93bad7e9f282029
layout: post
lang: en
version_of: /en/2026/11/03/ai-daily-inference-edge-power/
alternate: /2026/11/03/ai-daily-inference-edge-power/v1/
---

The reporting window runs from **07:30 on November 2 to 07:30 on November 3, 2026, Beijing time** (23:30 November 1 to 23:30 November 2 UTC). All four items qualify by their original release records. Republication dates do not establish when an event took place. Specifications and deployment claims are attributed to the publishers. We did not test them independently.

## 1. vLLM 0.33.0 updates dependencies and tightens upgrade requirements

**Facts and timing.** The [project release record](https://github.com/vllm-project/vllm/releases/tag/v0.33.0rc3) was published at 10:10:05 UTC on November 2 (18:10:05 Beijing time) under the release name v0.33.0. At verification, the GitHub tag was still `v0.33.0rc3`, while the release record had `prerelease` set to false. Our link points to that record. The time above is the release time, distinct from the tag creation time.

The update moves to PyTorch 2.14.0 and discontinues the additional CUDA 12.9 wheels and images. CUDA 13.0 was already the default variant before this release. The release also adds FLy, an opt-in lossy speculative verification policy, and raises the NIXL connector's minimum dependency to NIXL 1.5.

**Why it matters (analysis).** Throughput is only one consideration in an inference engine upgrade. Dependencies, image tags and output semantics also determine readiness for production. Enabling FLy by default on the assumption that it delivers lossless acceleration would be a mistake. The changes described here come from the release notes. The performance gain for any given deployment remains unverified.

## 2. Ceva and Mobilint report production and shipment milestones for REGULUS

**Facts and timing.** At 00:00 US Eastern time on November 2 (05:00 UTC, 13:00 Beijing time), Ceva [announced](https://www.prnewswire.com/news-releases/ceva-and-mobilint-advance-physical-ai-with-regulus-edge-ai-soc-302925294.html) that Mobilint's REGULUS edge AI SoC integrates its SensPro AI DSP and NeuPro-Nano NPU. Ceva described this as the NeuPro NPU family's first production deployment. According to the announcement, the REGULUS-based MLD-R1 USB accelerator has shipped.

The vendors specify 10 TOPS, power consumption below 3W and support for up to 8GB of memory. These are published specifications. We have not measured performance under sustained load.

**Why it matters (analysis).** Beyond peak compute, the question worth tracking is whether perception, signal processing and neural inference can run together on the target device. Evaluating an application requires the precision, model, operator coverage and end-to-end power draw. TOPS alone cannot be converted into an LLM generation rate.

## 3. Envision says an 800V DC system is powering real AI workloads

**Facts and timing.** At 02:42 US Eastern time on November 2 (07:42 UTC, 15:42 Beijing time), Envision [announced](https://www.prnewswire.com/news-releases/envision-achieves-worlds-first-commercial-deployment-of-integrated-800v-dc-sst-based-power-system-in-large-scale-ai-data-center-302926109.html) that its 800V DC power system, which integrates solid-state transformers, energy storage and controls, was supplying live compute workloads at the Galaxy AI data center campus in Ulanqab.

“World's first” is the company's characterization. We have not independently verified the global order of deployment. The campus's **3GW figure is planned capacity**. It gives neither the capacity commissioned in this deployment nor the number of accelerators currently in operation.

**Why it matters (analysis).** High-density computing puts power conversion and response to transient loads in the foreground. Commercial operation is worth tracking. Whether it delivers a cost advantage will depend on actual efficiency, reliability, maintenance costs and long-term operating data. Voltage alone cannot settle the question.

## 4. Tripo extends one-off 3D generation into an inspectable workflow

**Facts and timing.** Tripo [released Agentic Canvas](https://www.prnewswire.com/news-releases/tripo-ai-unveils-agentic-canvas-to-make-ai-3d-more-accessible-and-scalable-302926715.html) at 12:08 US Eastern time on November 2 (17:08 UTC, 01:08 Beijing time on November 3). According to the announcement, users can have AI build node-based 3D workflows, inspect and edit nodes, connect generation, texturing, retopology, rigging and export, and save, duplicate and reuse workflows in batches.

**Why it matters (analysis).** The change makes a production process editable and reusable. A leap in generation quality has yet to be demonstrated. Whether it eliminates rework requires checking the topology, materials, rigging and import results of the target assets. A product announcement cannot substitute for production acceptance tests.

## Today's observation

These stories span inference software, edge computing, data center power and content tools. Across all four, the question has shifted from whether AI can generate something to whether a system can keep delivering under defined cost, quality and operating conditions. That is our editorial interpretation. The commercial impact and performance of each development still need to be verified individually.
