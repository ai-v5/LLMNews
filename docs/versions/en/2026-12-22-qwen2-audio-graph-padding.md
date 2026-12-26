---
title: "Why can CUDA Graphs make two short audio clips slower?"
date: 2026-12-22T05:30:00+08:00
summary: "Inside Qwen2-Audio graph replay: what stays eager, where padding comes from, and why encoder time and first-text latency can disagree."
section: explainer
label: "Multimodal inference"
tags: [Audio, Inference, CUDA Graph, vLLM]
demo: false
sources:
  - title: "vLLM #74883"
    url: "https://github.com/vllm-project/vllm/pull/74883"
  - title: "Qwen2-Audio merge source"
    url: "https://github.com/vllm-project/vllm/blob/9331e90a16faedf78f2ef09ecb5f0170625a3fec/vllm/model_executor/models/qwen2_audio.py"
permalink: /en/2026/12/22/qwen2-audio-graph-padding/v1/
translated_on: "2026-12-22"
source_sha256: 2b994545703c7b5c868e6263deaab8cc75c07f82ede8a7d39f9a3cd078e1f766
layout: post
lang: en
version_of: /en/2026/12/22/qwen2-audio-graph-padding/
alternate: /2026/12/22/qwen2-audio-graph-padding/v1/
---

Putting an audio encoder on a CUDA graph does not speed up the whole service. In the published Qwen2-Audio test, a 30-second clip took **12.0%** less median time in the full encoder, but first text over HTTP arrived only **1.3%–4.4%** sooner. Two 5-second clips took **20.4%** longer in the encoder. I would test by clip count and length before enabling replay for all traffic.

## Only the middle stage is captured

![From audio request to first text, only the middle 32 layers use the fixed graph]({{ '/assets/en/qwen2-audio-graph-padding.svg' | relative_url }})

[vLLM #74883](https://github.com/vllm-project/vllm/pull/74883) merged on December 21 at 18:56 Beijing time. The opt-in path captures the encoder's **32 transformer layers**. Convolutions, packing and position handling stay eager before replay; pooling, normalization and projection stay eager afterward. Audio decoding, feature extraction and the language model are not part of this graph. Inputs beyond the supported graph budget or clip limit fall back to normal eager execution.

Fewer kernel launches save submission overhead. Reusable graph shapes also require space for extra rows and handling to place real inputs in the replay buffers. Whether two short clips benefit depends on that trade-off for their shape.

## Why might 64 output tokens need 132 graph rows?

The [merged code](https://github.com/vllm-project/vllm/blob/9331e90a16faedf78f2ef09ecb5f0170625a3fec/vllm/model_executor/models/qwen2_audio.py) chooses a budget in tokens **after pooling**. With stride two, a clip producing b tokens can have 2b or 2b+1 rows before pooling. For output budget B and a cap C on positive-output clips, each clip can add at most one row and no more than B clips can consume the budget:

`reserved input rows = 2 × B + min(C, B)`

Take B=64 and four clips producing 16 tokens each. If all four have odd input lengths, they can require 33 rows each, totaling 132 rather than 128. This is a shape bound supported by code and tests. **Reserved rows are not actual attention lengths, HBM occupancy, or executed FLOPs.** Attention metadata still distinguishes true sequence lengths; other graph operations and buffers can be sensitive to the larger shape.

## The two stopwatches are not interchangeable

| Input | Full encoder P50, excluding CPU audio frontend and LM | Local HTTP to first text |
|---|---:|---|
| One 30-second clip | 18.468 → 16.255 ms | 1.3%–4.4% faster across three series |
| Two 5-second clips | 6.200 → 7.467 ms | Slower in six of eight matched server pairs |

The contributor reports BF16, TP1, concurrency one and FA2, using two RTX PRO 5000 72 GB cards in separate runs, not together. Encoder timings alternate paths in one worker with features already on-device. HTTP measurements come from separate fresh servers, not the same timed requests. Subtracting one table column from the other cannot isolate CPU, H2D or language-model time. HTTP first text is also not microphone-to-correct-action latency.

A counterexample from one additional comparison: with a two-second clip, reducing the clip cap from 64 to four cut capture rows **192→132** and encoder P50 **4.199→3.773 ms**. HTTP first-text P50 nonetheless went **26.777→27.213 ms**. That does not identify the cause of the HTTP difference; it shows a local improvement need not move the endpoint metric in the same direction. Performance runs preceded the rebase; the later backend tests are not a performance rerun.

## What to measure before enabling it

Use the same recording as **one 10-second clip versus two 5-second clips**, each with its own eager baseline, then sweep concurrency while holding clip composition fixed. Record actual and captured rows, hits/fallbacks, CPU decoding and features, H2D, encoder and LM prefill separately. Interleave matched replays and compare correct answers delivered within latency targets, alongside P95/P99, before selecting a path or a smaller bucket for each traffic shape. Do not transfer the long-clip result to continuous streaming or other hardware.

Quality needs a separate check: first-token text did not always match on short clips, and the samples lacked reference answers. That neither proves accuracy loss nor establishes equivalence. Use labeled audio understanding or QA tasks before rolling it out.

Evidence cutoff: December 22, 2026, 05:30 Beijing time. This analysis checks the merged source and public measurements; it is not an independent rerun.
