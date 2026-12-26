---
layout: post
permalink: /en/2026/11/27/ai-daily-parse-rankcast-rollout/v1/
title: "AI Daily, November 27: Faster Nemotron Document Parsing and Phase-Aware MoE Routing"
date: 2026-11-27T05:34:28+08:00
last_modified_at: "2026-11-27"
summary: "Five public developments: NVIDIA releases data and DFlash2 for Nemotron Parse, Ascend tests a compact KV layout for DeepSeek V4.1, two papers revisit MoE routing and pipeline inference, and Libtt demonstrates a four-chip RL loop."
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
translated_on: "2026-12-03"
source_sha256: 18051f76a255ee91910552051ec9257837a700b6fc9057218939f0cffff0d1f7
lang: en
version_of: /en/2026/11/27/ai-daily-parse-rankcast-rollout/
alternate: /2026/11/27/ai-daily-parse-rankcast-rollout/v1/
---

Our 24-hour review window ended at **05:34 Beijing time on November 27**. Preprints are dated by their first public announcement. Engineering PRs are contributor reports. Their publication alone establishes neither merger nor production readiness.

## 1. NVIDIA releases synthetic data, a fine-tuning recipe, and DFlash2 for Nemotron 3.5 Parse

**On November 26, NVIDIA published supporting materials for its existing document parser, without a new generation of model weights.** In the authors’ comparison of development checkpoints, adding GRPO reduced the pages whose output triggered repetition detection from 126 to 29, and pages that reached the 9,000-token cap from 185 to 35. The overall score rose from 66.24 to 71.38. The final released model should be assessed separately from this pair of ablation checkpoints.

For inference on one H200 in BF16, using the same set of 2,078 pages in a single parsing workflow and Parse 3.5 without speculation as baseline, DFlash2 delivered **7.62× and 1.52×** page throughput at concurrency 1 and 512 respectively. The 32-token draft setting accepted about 14 draft tokens on average. Highly structured long outputs give speculative decoding room to work. The low-concurrency gain cannot represent saturated throughput. Compare correctly parsed pages/s, structural validation failures, and tail latency together. [NVIDIA release and methodology](https://huggingface.co/blog/nvidia/building-on-nemotron-35-parse-open-data-fine-tunin)

## 2. An Ascend KV layout test admits more DeepSeek V4.1 Flash requests without accelerating individual decode streams

**On November 26, vLLM Ascend opened PR #23397.** The contributor tested DeepSeek-V4.1-Flash-1017-W4A8 on eight 910B3 devices, TP4 × DP2, EP8. KV used BF16 and was artificially capped at 256 MiB per worker. At concurrency 8, the test rotated 16K prefixes and generated 32 tokens per request. At the same fork revision, the new layout reduced the reservation for historical KV per block ID from 540,928 B to 369,280 B. The sliding-window group’s layer count per ID also changed. Actual capacity gains depend on the mix of these two types of state.

| Rotating prefixes, two rounds combined | Original layout | Block-outer |
| --- | ---: | ---: |
| Total output throughput | 6.45 tok/s | 7.81 tok/s |
| P95 TTFT | 32.35 s | 26.10 s |
| Mean TPOT | 373 ms | 411 ms |

The author recorded peak execution concurrency rising from 4 to 6 and average queueing falling by about 7 seconds. **These figures support a capacity and queueing improvement. They do not show that decode operators ran 21% faster.** Two control runs with one fixed prefix and nearly full hits were inconsistent. A separate roughly 128K capacity figure was estimated under a different KV budget. End-to-end P/D, A3 hardware, and task quality lack corresponding measurements. Test the real budget and prefix locality when integrating, and recompute useful throughput under fixed TTFT/TPOT targets. [PR #23397 and experimental revision](https://github.com/vllm-project/vllm-ascend/pull/23397)

## 3. RankCast balances tokens in prefill and active experts in decode

**On November 26, arXiv cs.DC announced RankCast v1.** The authors tested phase-aware routing in SGLang and DeepEP. The router retains some of the experts it ranks most confidently and selects the remaining slots from candidates. Prefill prioritizes reducing token load on the busiest EP rank. Medium-batch decode prioritizes reducing how many distinct experts that rank must read. This changes expert selection per token, unlike schemes that rearrange expert replicas while keeping original routing.

On Qwen3-235B-A22B EP8 and Qwen3.5-397B-A17B EP16, the authors report more than 75% less excess prefill load at the busiest rank, up to 19% more input throughput, up to 10% lower decode TPOT, and less than one percentage point of reported quality loss. All results are specific to the paper’s configurations. Before enabling it, recheck the fraction of routes changed, quality by task group, communication metadata overhead, and the crossover at which decode becomes compute-bound rather than bandwidth-bound. [RankCast v1](https://arxiv.org/abs/2611.33542)

## 4. PipeAxes decouples operator batch width, layer slicing, and network packets in pipeline inference

**On November 26, arXiv cs.DC announced PipeAxes v1.** A conventional token chunk sets prefill batch width, uninterrupted compute occupancy, and cross-stage activation transfer size together. PipeAxes computes wider batches but advances only a few layers at a time, creating opportunities to interleave decode. Network packet size is chosen independently. The paper also evaluates INT4 activation transfer across nodes.

On two RTX 4090s with Qwen3-8B BF16, PP2, and the same replay at 6.45 requests/s, **135/188** PipeAxes requests met TTFT, TPOT, and per-request P95 ITL thresholds simultaneously. Fixed 512+Express met them for 112/188 and native vLLM V2 for 14/188. Total output rates were 472.3, 464.3, and 495.6 tok/s respectively. Native vLLM had the highest total rate and the fewest qualifying requests. This difference belongs in PP acceptance testing. The paper also includes a controlled degraded-TCP test, distinct from validation on a production RoCE/NVLink cluster. [PipeAxes v1, section 7, Table 1](https://arxiv.org/html/2611.34615v1#S7)

## 5. Libtt runs a small-model GRPO loop on four Tenstorrent Blackhole chips

**On November 26, arXiv cs.DC announced Libtt v1.** Using Miles, the authors ran Qwen3-0.6B on four Blackhole chips, two for FSDP2 training and two for TP generation. Three runs with different seeds each completed 90 steps, including a weight refresh at every step. Greedy GSM8K test accuracy rose from 58% to a mean of 73.3%. The 1,024-token limit applies to evaluation outputs. The paper does not report actual training trajectory lengths, and distributed checkpoint recovery remains unverified.

The corresponding public layout documentation shows that 32×32 tiling can inflate storage for flat parameter/gradient buffers and logits with singleton dimensions by 32×. The compiler and runtime use compact representations for shapes satisfying alignment and operator requirements. Even this small model requires an audit of physical tensor allocations. Extrapolation to longer sequences or larger models requires more than counting logical model size. [Libtt paper, section 9.5](https://arxiv.org/pdf/2611.34273v1#page=18) · [Pinned physical layout implementation notes](https://github.com/pcmoritz/libtt/blob/2c68912a946f557de33ca6d14f2a4e5f0669a66c/docs/physical-layouts.md)

Paper announcement dates are available in the [arXiv cs.DC listings](https://arxiv.org/list/cs.DC/recent). See today’s separate analysis of [how MoLT accounts separately for parameter count, training tokens, and FLOPs]({{ '/en/2026/11/27/molt-token-vs-flop-efficiency/' | relative_url }}).
