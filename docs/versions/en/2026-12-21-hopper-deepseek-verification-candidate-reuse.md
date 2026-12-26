---
title: "Four layers share candidate blocks. Why must they score them separately?"
date: 2026-12-21T05:30:00+08:00
summary: "How H200 verification reuses index work, what drove serving throughput, and what GPU Engram costs in KV capacity."
section: explainer
label: "Speculative decoding and inference"
tags: [DeepSeek, H200, DSpark, SGLang]
demo: false
sources:
  - title: "SGLang #59930"
    url: "https://github.com/sgl-project/sglang/pull/59930"
  - title: "SGLang #57808"
    url: "https://github.com/sgl-project/sglang/pull/57808"
  - title: "SGLang #54934"
    url: "https://github.com/sgl-project/sglang/pull/54934"
permalink: /en/2026/12/21/hopper-deepseek-verification-candidate-reuse/v1/
translated_on: "2026-12-21"
source_sha256: fa0dc341624f6f126916b8a418d741f951dc5a9227e9dbba5fb787b80029329e
layout: post
lang: en
version_of: /en/2026/12/21/hopper-deepseek-verification-candidate-reuse/
alternate: /2026/12/21/hopper-deepseek-verification-candidate-reuse/v1/
---

In DeepSeek-V4.1-Flash verification, four layers touch the same candidate blocks. The new H200 path **prepares the candidate columns once but computes scores separately per layer**. That is not equivalent to turning four layers into one. The serving result has a second lesson: the full package improved synthetic throughput by about a third, but the final GPU Engram arm gained only **0.59%** over the CPU arm on the same schedule while the reported per-rank KV capacity fell **37.2%**. Peak tokens per second are not enough to pick a long-session deployment.

## Share columns first, then compute each layer's scores

![Shared block union, per-layer score overwrite, and per-layer top-k]({{ '/assets/en/hopper-deepseek-verification-candidate-reuse.svg' | relative_url }})

DSpark proposes tokens, and the target processes several verification rows together. The indexer searches visible candidate blocks in long context. Taking the union of blocks used by the rows creates a shared column map for this step, not shared attention results.

In [SGLang #59930](https://github.com/sgl-project/sglang/pull/59930) and [the candidate-union proposal](https://github.com/sgl-project/sglang/pull/57808), the first consumer compacts the columns and initializes scratch space. Each consumer uses its own queries and row masks to write the visible scores before its own top-k. Reusing a score buffer is not reusing another layer's scores: layers can disagree on relevance, and rows can differ in visibility. Graph replay also reads live device lengths rather than treating capture capacity as actual context length.

## A 73.62% local time reduction is not a serving speedup

At **128K/192K/240K** context and six verification rows per request, the four masked ratio-1 consumers took **73.62%** less GPU time, based on geometric means of per-shape median ratios. At 128K graph capacity with only 8K live context, ratio 1 took just **1.66%** less time and ratio 2 took **4.96%** more. Ratio 2 is not this Flash model's masked setting.

For scale, if this work previously occupied 10% of the end-to-end critical path and everything else stayed fixed, removing 73.62% of it would leave 92.64% of total time, or about **1.08×** throughput at most in that simple model. Overlap can expose less of the gain. Benchmark by short, long, and skewed-length batches instead of deciding from one mean.

## Which changes moved the whole server?

Contributor results on one 8×H200 server and 200 synthetic long sessions:

| Arm | Output tok/s | P95 TTFT | Change from prior arm |
|---|---:|---:|---|
| SGLang main | 8,534.27 | 5.035 s | Baseline |
| Three indexer and mHC changes | 9,519.12 | 4.300 s | +11.54%, not one kernel |
| New MegaMoE, CPU Engram | 11,348.72 | 3.273 s | +19.22%, newer dependency |
| GPU Engram configuration | 11,415.27 | 3.308 s | +0.59%, static memory fraction also changed |

MegaMoE tightens the execution path across dispatch, expert compute and combine. This uses the [Hopper FP8-activation and MXFP4-weight adaptation](https://github.com/sgl-project/sglang/pull/54934) and needs the newer DeepGEMM build specified by the PR. The weight format does not imply native Hopper FP4 matrix multiply; a merge does not mean the stock image has enabled the path.

The closed-loop simulation starts sessions around 128K and includes tool waits, but fixes appended text and output lengths. Generated content does not drive the next turn. Each configuration ran once on the tuning workload. The vLLM comparator used two four-GPU engines and achieved 9,479.83 tok/s with **2.477 s** P95 TTFT. It exposes a different latency-throughput point, not an apples-to-apples engine ranking.

## Before moving the table into HBM, price the KV headroom

The CPU arm used a static memory fraction of **0.80**; the GPU arm used **0.84** and NVLink peer reads. Reported KV capacity moved from **31,092,480 to 19,516,160 token slots per rank**. These are not resident tokens or a proportional concurrency forecast. Prefix sharing, a constrained hybrid cache group, and sticky routing can all change where pressure appears. There is no placement-only comparison at fixed static fraction.

An illustrative break-even is useful: if useful output were raw output throughput times its qualifying share, a relative fall in that share of more than **0.58%** would erase the GPU arm's advantage (11,348.72 ÷ 11,415.27). This is not a measured pass rate. Count tasks that satisfy first-token latency, streaming latency, and correctness **jointly** at the same output constraints, rather than applying each percentile separately.

Audit accuracy separately. The matching visible FP4 scores cover the tested indexer cases only. At service level, GSM8K correct counts moved **12,763→12,754 out of 13,190** with a difference interval crossing zero, but reasoning reached the output cap **28→48** times. An inconclusive accuracy change can coexist with a change in the output tail.

I would start with CPU Engram and the kernel bundle for long sessions, then change only placement with the same snapshot, schedule and memory budget before comparing tuned variants. Replay across context and KV occupancy buckets, preserving real outputs, tool waits, evictions and restores. If GPU Engram wins only with spare HBM, use it for that traffic rather than making it the default. Evidence cutoff: December 21, 2026, 05:30 Beijing time; no independent rerun.
