---
title: "Fewer kernel launches, so why are two short audio clips slower?"
date: 2026-12-22T05:30:00+08:00
summary: "Inside Qwen2-Audio CUDA Graph replay: what still runs eagerly, where padding rows come from, and why a faster encoder doesn't always mean faster first text."
last_modified_at: "2026-12-22"
section: explainer
label: "Multimodal inference"
tags: [Audio, Inference, CUDA Graph, vLLM]
demo: false
sources:
  - title: "vLLM #74883"
    url: "https://github.com/vllm-project/vllm/pull/74883"
  - title: "Qwen2-Audio merge source"
    url: "https://github.com/vllm-project/vllm/blob/9331e90a16faedf78f2ef09ecb5f0170625a3fec/vllm/model_executor/models/qwen2_audio.py"
permalink: /en/2026/12/22/qwen2-audio-graph-padding/
translated_on: "2026-12-22"
source_sha256: "cd49a7364b1f756f27b46690c1d2623b82bf81d51fd1c37d35a288ed98173a12"
---

Wrapping an audio encoder in a CUDA Graph doesn't necessarily speed up the whole service. In the public Qwen2-Audio comparison, median encoder time for a 30-second clip drops about **12.0%**, yet HTTP time to first text improves only **1.3%–4.4%**, and two 5-second clips actually take **20.4%** longer in the encoder. The sensible approach is to find the break-even point by segment count and duration first, then decide which requests go through the graph instead of enabling it everywhere.

## Only the middle section is captured

![From request to first text, only the middle 32 layers use a fixed graph]({{ '/assets/en/qwen2-audio-graph-padding.svg' | relative_url }})

[vLLM #74883](https://github.com/vllm-project/vllm/pull/74883) merged at 18:56 Beijing time on December 21. It adds an optional path that captures the audio encoder's **32 Transformer layers** as a fixed graph; convolution, packing and positional processing run normally before it, and pooling, normalization and projection run normally after it. Audio decoding, feature extraction and the language model also stay outside the graph. When a request exceeds the graph budget or segment limit, it falls back to eager execution.

Fewer kernel launches save scheduling and submission overhead, but reusing a fixed-shape graph means reserving rows to a preset shape and copying inputs in. One side saves, the other spends; whether two short clips get faster or slower depends on which side wins for that shape.

## Why 64 output tokens can need 132 graph rows

The [merged code](https://github.com/vllm-project/vllm/blob/9331e90a16faedf78f2ef09ecb5f0170625a3fec/vllm/model_executor/models/qwen2_audio.py) picks a budget by token count **after pooling**. After one stride-2 pooling, a segment that outputs b tokens may have had 2b or 2b+1 rows. With an output budget B holding at most C non-empty segments, each segment adds at most one extra row, and no more than B segments can occupy the budget. The worst case is therefore:

`reserved input rows = 2 × B + min(C, B)`

Example: B=64 with four segments of 16 output tokens each. If all four have odd pre-pooling lengths, each is 33 rows, totaling 132 instead of 128; the code and tests cover this bound. Reserved rows aren't the same as attention length: attention metadata still distinguishes real sequences, but other operators and buffers in the graph execute at the reserved shape, and those extra rows are where the overhead comes from.

## Two stopwatches you can't subtract

| Input | Full encoder P50, excluding CPU audio frontend and LM | Local HTTP → first text |
|---|---:|---|
| One 30 s clip | 18.468 → 16.255 ms | 1.3%–4.4% faster in each of 3 series |
| Two 5 s clips | 6.200 → 7.467 ms | 6 of 8 paired service tests slower |

Test conditions: BF16, TP1, concurrency 1, FA2, on two RTX PRO 5000 72 GB cards run independently (not dual-GPU inference). The encoder comparison uses features already on device, alternating measurements in the same worker; the HTTP comparison runs a separate server. The two aren't sub-timings of the same requests, so subtracting one column from the other can't recover CPU, H2D or LM time.

A more direct counterexample: in the same additional comparison, cutting the segment limit from 64 to 4 for 2-second input reduces graph rows from **192 to 132** and encoder P50 from **4.199 to 3.773 ms**, yet HTTP first-text P50 rises from **26.777 to 27.213 ms**. Local tuning and end-to-end results don't always move together. The performance data was also collected before a rebase; after the rebase only backend functional tests were run.

## How to evaluate it

First, compare **one 10-second clip versus two 5-second clips** from the same audio to separate total duration from segment count, with a no-graph baseline for each. Second, fix segment composition and sweep concurrency. Record actual rows, captured rows, hits and fallbacks, CPU decode and features, H2D, encoder and LM prefill separately. Replay the same path alternately and count useful output that is **correct and within P95/P99 targets** before deciding which inputs use the graph and at what budget. Don't carry long-audio conclusions over to continuous streaming input or other hardware.

Quality needs checking too: in the author's short-audio comparison, first-token text differed, and with no reference answers for those samples, there's no telling yet whether accuracy went up or down. Run listening or QA tests with ground-truth answers first, then use end-to-end on-target throughput to choose a rollout policy.
