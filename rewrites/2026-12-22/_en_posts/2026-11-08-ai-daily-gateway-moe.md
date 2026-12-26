---
title: "AI Daily, November 8: LiteLLM patches gateway boundaries, llama.cpp adds CPU sharing for local MoE"
date: 2026-11-08T05:29:03+08:00
summary: "Two verifiable open-source updates: LiteLLM 1.108.2 fixes credential selection, transcription error reporting, and routing; llama.cpp b12191 adds CPU sharing and a tuning script for its MoE cache."
last_modified_at: "2026-12-22"
section: daily
label: "AI daily"
tags: ["Open source","Inference","Agents","Security","MoE"]
demo: false
sources:
  - title: "Official LiteLLM v1.108.2 release notes"
    url: "https://github.com/BerriAI/litellm/releases/tag/v1.108.2"
  - title: "Official llama.cpp b12191 release record"
    url: "https://github.com/ggml-org/llama.cpp/releases/tag/b12191"
  - title: "llama.cpp b12191 MoE cache documentation"
    url: "https://github.com/ggml-org/llama.cpp/blob/b12191/docs/moe-cache.md"
permalink: /en/2026/11/08/ai-daily-gateway-moe/
translated_on: "2026-12-22"
source_sha256: "ee07f7deaee2d5a14ba92027f2bdc07ede94d6cba61d4c62ba4dd75fb8ff9fca"
---

This issue covers only two open-source releases with clear version numbers and public timestamps—no filler, no recycled news. The 24-hour search window covers November 7 at 05:29:03 to November 8 at 05:29:03 Beijing time (November 6 at 21:29:03 to November 7 at 21:29:03 UTC), spanning models, agents, chips and systems, open source, and industry applications. No new model or chip release could be reliably placed inside that window; everything below comes from official release records and versioned documentation.

## 1. LiteLLM 1.108.2: tightening gateway credential and error handling

If you already run LiteLLM, put this release on your regression list. LiteLLM 1.108.2 LTS merges 12 changes, led by two boundary fixes. OpenAI-routed deployments previously used an admin key as the bearer token when the API key was empty; that is now fixed. Speech transcription errors also no longer send the provider's full response—including transcribed text—back to clients and logs. The remaining fixes cover Bedrock service tiers, JSON format compatibility, cache routing, and usage recording during database restarts.

A unified model gateway is more than an API format translator; it sits at the intersection of credentials, content, and billing data. For teams running LiteLLM, the value of this release is shutting down unintended data flows and stray configuration behavior, not moving model scores. These fixes address specific configurations and error paths, so whether a given deployment was affected depends on its setup, with no evidence pointing to active exploitation. The release notes say upgrading needs no extra action, but I would still run a regression pass against your own production configuration, checking credential selection, log handling, routing, and usage recording.

Published November 6 at 22:07:43 UTC (November 7 at 06:07:43 Beijing time), based on GitHub Release `published_at` rather than commit time. [Official release notes](https://github.com/BerriAI/litellm/releases/tag/v1.108.2)

## 2. llama.cpp b12191: adding a CPU-share knob to the MoE cache

If device memory is tight and your MoE experts cannot all stay resident, llama.cpp's b12191 build (marked pre-release on GitHub) is worth testing. It adds `--moe-cache-cpu-share`: when MoE expert weights reside in host memory and the device cache is full, the CPU can compute some missed experts while the device continues with cache hits and remaining experts that need uploading. It also ships `scripts/moe-cache-tune.py`, which benchmarks different cache sizes and CPU shares, fits the machine's transfer and compute rates, and recommends parameters.

When running large MoE models, the bottleneck is often moving expert weights between host and device rather than raw compute alone. This parameter lets you split work between CPU and device based on your hardware, and the optimal share varies by machine, model, and cache size. Fast host memory paired with a slow upload link tends to favor CPU sharing. When expert weights use pinned memory and transfers already saturate available bandwidth, shifting work to the CPU usually brings little benefit. The cache mainly targets small batches such as decode and speculative decode, while large batches still upload the experts they need. Caching defaults to off and the CPU share defaults to zero, so you need to enable and tune it explicitly.

Published November 7 at 21:11:11 UTC (November 8 at 05:11:11 Beijing time), based on GitHub Release `published_at`, distinct from tag or commit time. [Official build record](https://github.com/ggml-org/llama.cpp/releases/tag/b12191) · [b12191 MoE cache docs](https://github.com/ggml-org/llama.cpp/blob/b12191/docs/moe-cache.md)

## Today's observation

Both updates improve the runtime conditions around the model. LiteLLM tightens the gateway's data and configuration boundaries; llama.cpp rebalances how expert weights move and where they compute. Regression checks should decide the gateway upgrade, while measurements on real hardware and workloads should decide whether CPU sharing pays off. Both improve operating boundaries and scheduling efficiency, not model intelligence.
