---
layout: post
permalink: /en/2026/11/27/ai-daily-parse-rankcast-rollout/
title: "AI Daily, November 27: Faster Nemotron Document Parsing and Phase-Aware MoE Routing"
date: 2026-11-27T05:34:28+08:00
last_modified_at: "2026-12-22"
summary: "Five public updates: NVIDIA releases data and DFlash2 for Nemotron Parse, Ascend tests a compact KV layout for DeepSeek V4.1, two papers reshape MoE routing and pipeline inference, and Libtt closes a four-chip GRPO loop."
section: daily
label: "AI news"
tags: ["Nemotron", "DeepSeek", "Ascend", "MoE", "Reinforcement learning", "Inference systems"]
demo: false
sources:
  - title: "NVIDIA: Nemotron 3.5 Parse data, training recipe, and DFlash2"
    url: "https://huggingface.co/blog/nvidia/building-on-nemotron-35-parse-open-data-fine-tunin"
  - title: "vLLM Ascend PR #23397: DeepSeek V4.1 Flash KV layout"
    url: "https://github.com/vllm-project/vllm-ascend/pull/23397"
  - title: "RankCast v1"
    url: "https://arxiv.org/html/2611.33542v1"
  - title: "PipeAxes v1"
    url: "https://arxiv.org/html/2611.34615v1#S7"
  - title: "Libtt v1: Miles reinforcement learning experiment"
    url: "https://arxiv.org/pdf/2611.34273v1#page=18"
translated_on: "2026-12-22"
source_sha256: "3830c95406c4d4f4a67e339b182476c691cd257b5d1371b8b89bcbedabb8480e"
---

This issue covers public updates from the 24 hours before 05:34 Beijing time on November 27. Preprints are dated by their first announcement, and engineering PRs report contributor test results.

## 1. NVIDIA releases synthetic data, a fine-tuning recipe, and DFlash2 for Nemotron 3.5 Parse

On November 26, NVIDIA published supporting materials for the existing Nemotron 3.5 Parse; model weights stay on the current generation. In the authors' development-checkpoint comparison, adding GRPO cut pages that triggered repetition detection from 126 to 29 and pages hitting the 9,000-token cap from 185 to 35, lifting the overall score from 66.24 to 71.38. That ablation ran on development checkpoints to measure the recipe's gain, separate from the final released model.

Inference ran on a single H200 in BF16 over the same 2,078-page single-pass workflow, using Parse 3.5 without speculation as baseline. DFlash2 delivered **7.62×** page throughput at concurrency 1 and **1.52×** at concurrency 512, accepting about 14 draft tokens on average under a 32-token draft setting. Highly structured, long outputs give speculative decoding real headroom here, though the gain narrows sharply by concurrency 512—size high-load capacity from the saturated number. When evaluating options, track correctly parsed pages/s, structural validation failures, and tail latency together. [NVIDIA release and methodology](https://huggingface.co/blog/nvidia/building-on-nemotron-35-parse-open-data-fine-tunin)

## 2. Ascend KV layout test: DeepSeek V4.1 Flash admits more requests, while single-stream decode slows down

On November 26, vLLM Ascend opened PR #23397. The contributor tested DeepSeek-V4.1-Flash-1017-W4A8 on eight 910B3 devices (TP4 × DP2, EP8), with BF16 KV cache artificially capped at 256 MiB per worker. Load ran at concurrency 8 with rotating 16K prefixes and 32 generated tokens per request. Comparing against the same fork revision, the new layout cut historical KV reservations per block ID from 540,928 B to 369,280 B. The sliding-window group's layer count per ID also shifted, so realized capacity depends on the mix of both states.

| Rotating prefixes, two rounds combined | Original layout | Block-outer |
| --- | ---: | ---: |
| Total output throughput | 6.45 tok/s | 7.81 tok/s |
| P95 TTFT | 32.35 s | 26.10 s |
| Mean TPOT | 373 ms | 411 ms |

Peak execution concurrency climbed from 4 to 6, and mean queueing dropped by about 7 seconds. The mechanism is straightforward: that 21% throughput gain and lower TTFT come from tighter KV packing admitting more concurrent work and trimming queue waits, while single-stream decode actually slowed (mean TPOT went from 373 ms to 411 ms). A control with one fixed prefix and near-total cache hits produced inconsistent results across two rounds, and a separate roughly 128K capacity estimate assumes a different KV budget. This PR tests only that 910B3 setup; end-to-end P/D, A3 hardware, and task quality still need measurements. Before integrating, rerun with real KV budgets and prefix locality, then recompute useful throughput under fixed TTFT/TPOT gates. [PR #23397 and experimental revision](https://github.com/vllm-project/vllm-ascend/pull/23397)

## 3. RankCast balances tokens in prefill and active experts in decode

On November 26, arXiv cs.DC announced RankCast v1. The authors implemented phase-aware routing on SGLang and DeepEP: keep a slice of the router's highest-confidence experts, then fill remaining slots from candidates. Prefill prioritizes trimming token load on the busiest EP rank; medium-batch decode prioritizes shrinking how many distinct experts that rank must read. That rewrites which experts each token selects, setting it apart from schemes that keep original routes intact and only rearrange expert replicas.

In the paper's Qwen3-235B-A22B (EP8) and Qwen3.5-397B-A17B (EP16) configurations, excess prefill load on the busiest rank fell by over 75%, input throughput rose by up to 19%, decode TPOT dropped by up to 10%, and reported quality loss stayed under one percentage point. Before turning it on, I would recheck four numbers: fraction of routes rewritten, quality broken down by task group, communication metadata overhead, and the crossover where decode shifts from bandwidth-bound to compute-bound. [RankCast v1](https://arxiv.org/abs/2611.33542)

## 4. PipeAxes decouples operator batch width, layer slicing, and network packets in pipeline inference

On November 26, arXiv cs.DC announced PipeAxes v1. A standard token chunk couples three knobs at once: prefill batch width, uninterrupted compute occupancy, and cross-stage activation transfer granularity. PipeAxes splits them apart—it runs wider batches through compute but advances only a few layers at a time so decode can slip in, and picks network packet size independently. The paper also tests INT4 activation transfer across nodes.

On two RTX 4090s running Qwen3-8B BF16 at PP2 and the same replay at 6.45 requests/s, **135/188** PipeAxes requests simultaneously cleared the TTFT, TPOT, and per-request P95 ITL thresholds, versus 112/188 for fixed 512+Express and 14/188 for native vLLM V2. Total output rates came in at 472.3, 464.3, and 495.6 tok/s—native vLLM V2 posted the highest raw rate while passing the fewest requests. That gap is stark enough that PP acceptance tests should track threshold pass rate alongside total tok/s. Cross-node tests so far used a controlled degraded-TCP environment; rerun under actual link conditions before deploying on a RoCE or NVLink cluster. [PipeAxes v1, section 7, Table 1](https://arxiv.org/html/2611.34615v1#S7)

## 5. Libtt runs a small-model GRPO loop on four Tenstorrent Blackhole chips

On November 26, arXiv cs.DC announced Libtt v1. Using Miles, the authors ran Qwen3-0.6B across four Blackhole chips—two doing FSDP2 training, two doing TP generation. Three different seeds each completed 90 steps with a weight refresh per step, lifting greedy GSM8K test accuracy from 58% to an average of 73.3%. The 1,024-token limit covers evaluation outputs; actual training trajectory lengths are not yet disclosed, and distributed checkpoint recovery remains untested.

The companion public layout documentation flags a sharp memory multiplier: 32×32 tiling can inflate flat parameter/gradient buffers and logits with singleton dimensions by 32×. The compiler and runtime apply compact representations only to shapes meeting alignment and operator constraints. Even a 0.6B model needs a tensor-by-tensor physical allocation audit—when sizing memory for longer sequences or larger models, budget from physical layouts rather than logical model size. [Libtt paper, section 9.5](https://arxiv.org/pdf/2611.34273v1#page=18) · [Pinned physical layout implementation notes](https://github.com/pcmoritz/libtt/blob/2c68912a946f557de33ca6d14f2a4e5f0669a66c/docs/physical-layouts.md)

Paper announcement dates appear in the [arXiv cs.DC listings](https://arxiv.org/list/cs.DC/recent). See today's separate analysis: [how MoLT accounts separately for parameter count, training tokens, and FLOPs]({{ '/en/2026/11/27/molt-token-vs-flop-efficiency/' | relative_url }}).
