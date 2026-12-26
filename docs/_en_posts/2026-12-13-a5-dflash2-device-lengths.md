---
title: 'DFlash2 Can Get Faster Without Better Drafts: How A3 and A5 Skip a CPU Wait'
date: '2026-12-13T05:34:54+08:00'
summary: A data-flow explainer on verified lengths, two attention tiling paths, throughput and correctness.
section: explainer
label: Inference systems
tags:
- vLLM Ascend
- DFlash2
- Speculative Decoding
- Qwen
demo: false
sources:
- title: 'vLLM Ascend #25839: patch and author tests'
  url: https://github.com/vllm-project/vllm-ascend/pull/25839
- title: 'Device-length eligibility: pinned source'
  url: https://github.com/sunny-rain-63/vllm-ascend/blob/44e05e4820681c4d9f4acc77ec21047094b5acf7/vllm_ascend/models/qwen4_exp/cpu_length_sync.py
- title: 'vLLM Ascend #19523: Host Tiling roadmap'
  url: https://github.com/vllm-project/vllm-ascend/issues/19523
permalink: /en/2026/12/13/a5-dflash2-device-lengths/
translated_on: '2026-12-26'
source_sha256: 24b5fb3c2d367e0d09add07401a26517d33967681e0521d3163db2ca6bb6763a
editorial_version: v2
last_modified_at: '2026-12-26'
---


DFlash2 advanced by the same **3.280 output tokens per verification step**, so why did single-request throughput rise from **132.42 to 170.11 tok/s**? [vLLM Ascend #25839](https://github.com/vllm-project/vllm-ascend/pull/25839) proposes removing a per-step host wait on Atlas A5 configurations whose attention backends can consume device-resident sequence lengths. **Steps got faster; the draft did not start guessing better.** A later commit extends the idea to A3, but the two platforms update the attention plan at different points. The tests are author-reported and are not an independent reproduction or proof of release.

![How verified DFlash2 sequence lengths reach the next attention step]({{ '/assets/en/a5-dflash2-device-lengths.svg' | relative_url }})

Source cutoff: December 13, 2026, 05:34 Beijing time. The PR remained open at checked head `44e05e4`; A5 and A3 measurements come from different hardware and patch stages.

## 1. Which length changes after a rejected draft token?

Speculative decoding proposes a few candidate tokens each step and hands them to the target model for verification. If the draft proposes A, B and C and A passes but B is rejected, C cannot be committed along that draft branch. **The next attention step needs the length after verification**, not the width of the proposed-token tensor. This is metadata; it does not involve moving the entire KV cache to the CPU.

Supported MTP configurations already had a path that skips the sync. On this DFlash2 path, A5's CANN FlashAttention could already read rejection-corrected lengths on the device, yet the runner still waited for a synchronized host copy. The PR extends the initialization policy to bypass that wait in eligible paths: **A5’s CANN FlashAttention updates its plan inside the graph; A3’s FA3 rebuilds tiling before graph replay.** Both read the exact corrected lengths from the device. It does not approximate lengths or change target sampling. It removes **one host dependency in the hot path**, not the CPU from the entire decode loop.

### Why check both the target and the drafter?

If any attention builder on a rank still requires exact CPU lengths, device support in another group cannot eliminate the host snapshot. The PR checks the runner inventory and the draft groups: the target must include QSA, relevant builders must pass the checks, and the draft must use the FlashAttention backend and builder that match its update mode. Context parallelism, sparse offloading, KV transfer, real-time media and unsupported builders retain fallback. **This is a capability check, not an A5-wide switch.** See the [Host Tiling RFC #19523](https://github.com/vllm-project/vllm-ascend/issues/19523) for preceding work.

## 2. Four A5s: throughput moved, progress per step did not

The setup was **4× Atlas A5, TP4, with prefill and decode colocated**: a Qwen3.8 Flash Next W8A8 target, a BF16 DFlash2 draft, three proposed tokens per step, `FULL_DECODE_ONLY`, and prefix caching off. Both DFlash2 runs used the same sampling settings and prompt order; request seeds were not fixed. Throughput is **total output tokens divided by whole-run wall time**, tail requests included. It measures end-to-end serving throughput, not pure decode kernel time at a fixed output length.

| Concurrency | Requests | Output tokens, before→after | Output tok/s, before→after | Gain |
|---:|---:|---:|---:|---:|
| 1 | 128 | 58,335→58,371 | 132.42→170.11 | +28.46% |
| 8 | 1,024 | 466,799→469,151 | 534.01→702.14 | +31.48% |
| 32 | 1,024 | 458,091→456,238 | 1,555.94→1,769.47 | +13.72% |

At C1, totals imply **440.5→343.1 seconds (−22.1%)** for the whole run. That is not the duration of the removed synchronization, and includes per-request metric reads. The reported mean across requests remains **3.280 completion tokens per verification step**. The optional MTP control used greedy drafting, unlike the DFlash2 runs, so it does not isolate an algorithmic gain. The smaller relative C32 gain might indicate less serialized waiting as a fraction of the critical path, or reflect scheduling and run shape; the results do not separate causes.

## 3. A3 has a different handoff: update before replay without waiting for the host

On **8× A3, TP8**, the author compared `6c6619a` with `44e05e4`. In both versions FA3 rebuilds tiling before replay; the difference is that the new policy stops all eight workers from copying and waiting on the CPU length copy. These were also Qwen3.8 Flash Next with DFlash2, but each concurrency was run once, and the overlapping samples covered just 96 distinct questions. A3 progress is defined as **1 + accepted draft tokens / draft rounds** (verification token included). Do not compare it directly with the A5 per-request mean.

| Concurrency / requests | Output tok/s, before→after | Gain | Progress, before→after | Correct, before→after |
|---|---:|---:|---:|---:|
| 1 / 12 | 86.54→103.75 | +19.88% | 3.301→3.168 | 11→11 |
| 8 / 48 | 241.20→247.59 | +2.65% | 2.983→2.995 | 46→45 |
| 32 / 96 | 595.74→667.29 | +12.01% | 2.969→3.011 | 92→93 |

The most useful result is the distinction between layers of evidence. At the operator level, standalone FA3 fed the same device lengths to eager execution and 12 graph replays across six rejection, padding and boundary cases, and the active-row outputs matched bit for bit. In the engine, a sync/skip/skip/sync sweep on 28 fixed tokenized inputs gave matching skip passes, but the sync passes themselves differed on two requests. **Matching an operator is not the same as bitwise reproducibility in serving.** The A3 results establish neither steady-state speedup nor accuracy equivalence, and cannot borrow the wider A5 sample.

## 4. Fast is not correct: how to sign off before production

A separate A5 1,319-question GSM8K run went from **1,288 to 1,279 correct** (about **−0.68 percentage points**). Wrong answers at the output cap went from **8 to 15**. Separate single stochastic runs neither isolate a quality regression nor establish equivalence. Question IDs repeat across the throughput concurrency sweeps, so they are not independent quality samples. There is no performance data yet for A2, disaggregated P/D deployment or multimodal workloads.

First fix token IDs and exercise acceptance patterns: all accepted, first rejected and mixed cases within a batch. Compare committed lengths, state and next-step logits. Then interleave seeded A/B/A runs. On performance, time **waits, device attention, KV/state updates, queueing and tail requests** separately, and report throughput of correct output plus P95/P99 latency at the same budget. For capacity planning, first distinguish doing more useful work per step from doing the same work in fewer seconds.
