---
title: "Qwen4 on MI350X: Why Fused Decode Wins at Four Requests but Not Sixteen"
date: 2026-12-07T05:30:00+08:00
summary: "A vLLM patch cuts small-batch decode latency by fusing verification work. The row limit, not a longer accepted draft, explains the crossover."
section: explainer
label: "Inference systems"
tags: [Qwen4, vLLM, ROCm, MTP]
demo: false
sources:
  - title: "vLLM #71973: implementation and author benchmarks"
    url: "https://github.com/vllm-project/vllm/pull/71973"
  - title: "vLLM #71659: upstream Qwen4 model integration"
    url: "https://github.com/vllm-project/vllm/pull/71659"
  - title: "vLLM #71967: separate drafter quantization config fix"
    url: "https://github.com/vllm-project/vllm/pull/71967"
permalink: /en/2026/12/07/qwen4-flydsl-decode-verifier-rows/v1/
translated_on: "2026-12-07"
source_sha256: bf1e96457aadbfbed179ffdfd01015959d46380615d560e0ec419195444a3aa6
layout: post
lang: en
version_of: /en/2026/12/07/qwen4-flydsl-decode-verifier-rows/
alternate: /2026/12/07/qwen4-flydsl-decode-verifier-rows/v1/
---

## A speedup with a well-defined boundary

On one MI350X running Qwen4-35B-A3B at concurrency 1, vLLM's specialized decode path reduced mean time per output token (TPOT) from about **2.11 to 1.40 ms** and raised aggregate output throughput from **451 to 663 tokens/s**. The gain persisted at concurrency 4 and largely disappeared at 16. This is the authors’ comparison for [vLLM PR #71973, merged into main on December 6](https://github.com/vllm-project/vllm/pull/71973), not a stable release guarantee or a comparison between AMD devices.

Read the result as **cheaper verification rounds at low concurrency and small row counts, not longer MTP acceptance**. The performance test imposed the same synthetic acceptance length on all arms, separating those effects. Research cutoff: December 7 at 05:30 Beijing time.

## What the specialized path actually fuses

The general path launches work for different phases of model layers separately. Qwen4's implementation combines gated recurrent layers (GDN), sparse attention (QSA), PLE, residual mixing and MoE. At the few input rows common in decode, launches, synchronization and intermediate memory traffic are hard to amortize. Persistent device kernels put sequences of operations into fewer, longer launches. They do not turn the entire model into one GPU call.

![Work split and fallback conditions for two specialized Qwen4 decode paths]({{ '/assets/en/qwen4-flydsl-path.svg' | relative_url }})

- **Split mode, up to 16 rows:** 12 persistent FlyDSL launches cover consecutive GDN layers and those operations in adjacent QSA layers that do not directly touch KV. QSA attention, PLE and other work remain separate operators in the same full graph. Twelve is not the total count of all kernels in the round.
- **Full mode, up to 20 rows:** 11 persistent backbone launches also cover QSA attention, PLE and the final mixer. This requires supported BF16/FP8 QSA caches, fused QSA preparation and a configured maximum length of at most 294,912, not a benchmark at that length. The MTP drafter has a distinct capture path and is not included in the backbone count of 11.
- **Precision and memory:** The benchmark starts with a BF16 checkpoint and quantizes routed expert weights to MXFP4 online. The shared expert and projections remain BF16; the authors report roughly 2.5 GB of packed copies. MXFP4 is the routed-expert weight format, not a label for the whole model or its accumulators.

The flag is opt-in for one gfx950 device at TP1. Prefill, mixed steps, steps wider than the limit and PIECEWISE graphs use the general path. Incompatible deployments with the flag enabled, including tensor, pipeline or data parallelism above one or EP, are rejected at startup rather than silently falling back. See the [PR implementation notes and configuration](https://github.com/vllm-project/vllm/pull/71973).

## Concurrency is not the verifier row count

In this MTP-3 test an active sequence can contribute **one base position plus three draft positions** to a target round. Four uniform sequences use 16 rows, within the special path. Sixteen can use 64, above the full-mode limit of 20, so execution goes back to the stock path. Real services have arrivals and completions, chunked prefill and irregular inputs; concurrency is not a reliable substitute for the actual verification shape.

| Concurrency | Main TPOT / output throughput | With #71973 and the flag | With the separate drafter config fix |
| ---: | ---: | ---: | ---: |
| 1 | 2.11 ms / 451 tokens/s | ~1.40 ms / 663 tokens/s | ~1.32 ms / 703 tokens/s |
| 4 | ~2.58 ms / 1,425 tokens/s | ~1.92 ms / 1,890 tokens/s | ~1.84 ms / 1,951 tokens/s |
| 16 | 3.56 ms / 4,145 tokens/s | ~3.54 ms / 4,169 tokens/s | ~3.54 ms / 4,161 tokens/s |

The four arms used one full MI350X each on the same node and image, random 1,024-input/1,024-output requests with EOS ignored, and three runs after warm-up. Throughput is aggregate, not per user, and the timings are approximate from the three runs. All performance rows use synthetic acceptance. Separate GSM8K runs with real rejection sampling check one dataset, not exact output parity, all tasks, or long-context quality. The drafter fix is [a separate PR, #71967, merged the same day](https://github.com/vllm-project/vllm/pull/71967): inheriting the target quantization method but not its exceptions quantized linear layers intended to stay BF16, which made the specialized drafter decline while the backbone stayed accelerated. Do not credit the third comparison solely to #71973.

## How to use these results

For interactive inference, record the **distribution of verification rows and the fraction that use the special path** before trading memory for lower TPOT. A minimal comparison holds model, precision and request trace fixed and evaluates regular decode, general MTP and fused verification. Run both fixed synthetic and real acceptance. Report committed tokens per round, mean and tail TPOT, SLO-compliant goodput, TTFT, peak memory and startup cost. If the trace frequently exceeds the row limit, optimize scheduling and fallback rather than baking a 33% improvement into the capacity plan.
