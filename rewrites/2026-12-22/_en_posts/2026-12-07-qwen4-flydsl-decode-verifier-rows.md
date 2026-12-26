---
title: "Qwen4 on MI350X: Why Concurrency 4 Gets Faster and Concurrency 16 Doesn't"
date: 2026-12-07T05:30:00+08:00
summary: "vLLM uses persistent FlyDSL kernels to fuse small-batch verification and cut low-concurrency decode latency. The speedup comes from cheaper rounds, and steps past the row cap fall back to the stock path."
last_modified_at: "2026-12-22"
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
permalink: /en/2026/12/07/qwen4-flydsl-decode-verifier-rows/
translated_on: "2026-12-22"
source_sha256: "30517c40528e607164dcf13f61315de9593f17121629167e9baa25160056d9a2"
---

## Big gains at low concurrency, flat at 16

On a single MI350X running Qwen4-35B-A3B at concurrency 1, turning on vLLM's specialized decode path drops mean time per output token (TPOT) from 2.11 ms to about 1.40 ms and pushes aggregate output throughput from 451 to 663 tokens/s. Concurrency 4 keeps a solid edge. At concurrency 16, the gain is basically gone.

These numbers come from the authors' comparison in [vLLM PR #71973, merged into main on December 6](https://github.com/vllm-project/vllm/pull/71973), covering a single MI350X. The benchmark forces every arm to run with the same synthetic acceptance length, isolating one effect: fused kernels make each verification round cheaper. Longer MTP draft acceptance plays no part in this speedup.

## What the specialized path actually fuses

The stock execution path launches separate kernels for each stage inside a layer. Qwen4 combines gated recurrent layers (GDN), sparse attention (QSA), PLE, residual mixing, and MoE. When a decode step only carries a few input rows, there isn't enough compute to hide repeated kernel launches, synchronization, and intermediate memory traffic. Persistent device kernels pack consecutive stages into fewer, longer launches to cut down on round-trip overhead.

![Work split and fallback conditions for two specialized Qwen4 decode paths]({{ '/assets/en/qwen4-flydsl-path.svg' | relative_url }})

- Split mode (up to 16 rows): 12 persistent FlyDSL launches cover consecutive GDN layers plus ops in adjacent QSA layers that don't touch KV directly. QSA attention, PLE, and other ops still run as separate launches in the same full execution graph; the 12 count covers only the persistent FlyDSL slice.
- Full mode (up to 20 rows): the backbone runs in 11 persistent launches, folding in QSA attention, PLE, and the final mixer. It requires supported BF16/FP8 QSA caches, the fused QSA prep path, and a configured max length of at most 294,912 (that's an enablement threshold). The MTP drafter uses a separate capture path outside those 11 backbone launches.
- Precision and memory cost: the run loads a BF16 checkpoint and quantizes routed expert weights to MXFP4 online, adding roughly 2.5 GB of packed copies. Shared experts and projections stay BF16, so MXFP4 covers routed experts alone; whole-model and accumulator precision should be tracked separately.

The path is opt-in and targets single-GPU TP1 on gfx950. Prefill, mixed steps, steps past the row cap, and PIECEWISE graphs all fall back to the stock path. If you enable the flag on an unsupported layout—TP, PP, or DP above 1, or EP turned on—vLLM rejects the config at startup. See the [PR implementation notes and configuration](https://github.com/vllm-project/vllm/pull/71973) for the exact switches and mode gates.

## Verifier row count is the real switch, not concurrency

In this MTP-3 setup, each active sequence takes **1 base position + 3 draft positions** in a target step. Four uniform requests hit 16 rows and stay inside the specialized path. Sixteen uniform requests jump to 64 rows, blowing past the 20-row full-mode cap and dropping straight back to stock execution. Production traffic brings arrivals, completions, chunked prefill, and ragged shapes—watch the verifier row count directly, and treat concurrency as a rough proxy at best.

| Concurrency | Main TPOT / output throughput | With #71973 and the flag | Plus drafter config fix |
| ---: | ---: | ---: | ---: |
| 1 | 2.11 ms / 451 tokens/s | ~1.40 ms / 663 tokens/s | ~1.32 ms / 703 tokens/s |
| 4 | ~2.58 ms / 1,425 tokens/s | ~1.92 ms / 1,890 tokens/s | ~1.84 ms / 1,951 tokens/s |
| 16 | 3.56 ms / 4,145 tokens/s | ~3.54 ms / 4,169 tokens/s | ~3.54 ms / 4,161 tokens/s |

With #71973, TPOT drops by about 0.71 ms at concurrency 1 and about 0.66 ms at concurrency 4 (pushing throughput from 1,425 to 1,890 tokens/s). At concurrency 16 the delta is roughly 0.02 ms—essentially noise, right in line with the 20-row cap.

All four arms ran on the same node and image, each with one full MI350X, using random 1,024-input/1,024-output requests, EOS ignored, and three runs after warm-up. Table timings are three-run approximations, throughput is aggregate tokens/s for the whole batch, and every performance row runs under fixed synthetic acceptance.

On quality, the authors ran a separate GSM8K check with real rejection sampling covering that dataset. If you care about exact token parity, other tasks, or long-context behavior, I'd run those regressions yourself. The extra latency trim in the third column belongs to [a separate PR, #71967, merged the same day](https://github.com/vllm-project/vllm/pull/71967): the drafter inherited the target's quantization method without its exception list, quantizing linear layers meant to stay BF16. That caused the specialized drafter path to bail out while the backbone kept running fast. Once that config inheritance bug was fixed, concurrency 1 and 4 dropped further to about 1.32 ms and 1.84 ms.

## Putting these numbers to work

For interactive serving, I'd start by logging the live **verifier row distribution and specialized-path hit rate** before deciding whether roughly 2.5 GB of extra packed memory is worth the lower TPOT.

A minimal benchmark holds model, precision, and request trace constant across regular decode, stock MTP, and fused verification, running both fixed synthetic and real acceptance. Report committed tokens per round, mean and tail TPOT, SLO-compliant goodput, TTFT, peak memory, and startup cost together. If real traffic routinely slams into the 20-row cap, spend your engineering time on scheduling and the fallback path—don't plug that 33% low-concurrency win into your capacity model.
