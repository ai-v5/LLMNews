---
title: 'DFlash2 Gets Faster Without Better Drafts: How A3 and A5 Skip a CPU Wait'
date: '2026-12-13T05:34:54+08:00'
summary: How verified sequence lengths reach the next attention step, the two A3/A5 tiling paths, and what the author's measurements say about throughput and correctness.
last_modified_at: "2026-12-22"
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
translated_on: "2026-12-22"
source_sha256: "67bbe1917a7b8b614c21ee8ba2ee6ae10ed75030f0e72928033457ee592e85be"
---

DFlash2 still advances an average of **3.280 output tokens per verification step**, yet single-request throughput climbs from **132.42 to 170.11 tok/s**. [vLLM Ascend #25839](https://github.com/vllm-project/vllm-ascend/pull/25839) explains why in concrete terms: on Atlas A5 paths that can read sequence lengths directly on the device, the runner no longer waits each step for the host to receive a length snapshot. **Each step waits once less; the draft is not guessing any better.** A later commit extends the same idea to A3, but the two generations hand off lengths at different points.

![How verified DFlash2 sequence lengths reach the next attention step]({{ '/assets/en/a5-dflash2-device-lengths.svg' | relative_url }})

The change still sits in an open PR and has not shipped in a release. The latest code reviewed here is `44e05e4`, and every number comes from the author's reports in the PR. The A5 and A3 data come from different hardware and different patch stages, so the sections below treat them by commit.

## 1. Which length does a rejected draft token change?

Speculative decoding proposes a few candidate tokens each step and hands them to the target model for verification. Say the draft proposes A, B and C: A passes, B is rejected, and C can no longer be committed along that branch. **The length the next attention step needs is set by actual progress after verification.** The width of the candidate tensor and the committed length are different things. Only length metadata moves here; the KV cache stays on the device.

Supported MTP configurations already had a path that skips the sync. On this DFlash2 path, A5's CANN FlashAttention could already read rejection-corrected lengths on the device, yet the runner still waited for a synchronized host copy. The PR widens the initialization-time check so that eligible DFlash2 combinations reuse the existing tiling and graph replay: **A5 uses CANN FlashAttention to update the plan inside the graph; A3 uses FA3 to rebuild tiling before graph replay.** Both read the exact corrected lengths from the device. Lengths stay exact, and the target model's sampling rules are untouched. What goes away is **one host-wait dependency in the hot path**; the rest of the decode loop still relies on the CPU as before.

### Why check both the target and the drafter?

If any attention builder group on a rank still needs exact CPU lengths, the per-step host snapshot stays, even when another group can already use device data. So the PR inspects the runner inventory and the draft groups. The conditions: the target includes QSA; the relevant target and draft builders pass their checks; and the draft uses a FlashAttention backend and builder that match its update mode. Context parallelism, sparse offloading, KV transfer, real-time media and unsupported builders keep the fallback path. **It is a capability check that applies only to qualifying combinations, not a speedup switch flipped on for every A5 configuration.** For the groundwork, see the [Host Tiling RFC #19523](https://github.com/vllm-project/vllm-ascend/issues/19523).

## 2. Four A5s: throughput moved, progress per step did not

The setup was **4× Atlas A5, TP4, with prefill and decode colocated**: a Qwen3.8 Flash Next W8A8 target, a BF16 DFlash2 draft, three proposed tokens per step, `FULL_DECODE_ONLY`, and prefix caching off. Both DFlash2 runs used the same sampling settings and prompt order; request seeds were not fixed. Throughput is **total output tokens divided by whole-run wall time**, tail requests included. It measures end-to-end serving throughput, not pure decode kernel time at a fixed output length.

| Concurrency | Requests | Output tokens, before→after | Output tok/s, before→after | Gain |
|---:|---:|---:|---:|---:|
| 1 | 128 | 58,335→58,371 | 132.42→170.11 | +28.46% |
| 8 | 1,024 | 466,799→469,151 | 534.01→702.14 | +31.48% |
| 32 | 1,024 | 458,091→456,238 | 1,555.94→1,769.47 | +13.72% |

Working back from output volume, the C1 run drops from about **440.5 to 343.1 seconds (−22.1%)**. That is the change in whole-run time, which also covers per-request metric reads; the sync call itself costs less than that. The mean progress per request at C1 is still **3.280 output tokens per verification step**, so the whole gain comes from faster steps. The author also supplied an MTP control, but it used the default greedy drafter, which samples drafts differently from DFlash2, so it cannot isolate a net algorithmic gain. The relative gain shrinks noticeably at C32. That could mean serial waiting takes a smaller share of the critical path, or it could come from how batches form and the run window; the current data cannot tell the two apart.

## 3. A3 is not a copy of A5: update before replay, still no host wait

On **8× A3, TP8**, the author compared `6c6619a` with `44e05e4`. In both versions FA3 rebuilds tiling before replay; the difference is that the new policy stops all eight workers from copying and waiting on the CPU length copy. The model is again Qwen3.8 Flash Next + DFlash2, but each concurrency level ran once, the samples overlap across levels, and they cover only 96 distinct questions in total. A3 progress is defined as **1 + accepted draft tokens / draft rounds** (verification token included). That is a different definition from the per-request mean in the A5 table, so the two should not be compared side by side.

| Concurrency / requests | Output tok/s, before→after | Gain | Progress, before→after | Correct, before→after |
|---|---:|---:|---:|---:|
| 1 / 12 | 86.54→103.75 | +19.88% | 3.301→3.168 | 11→11 |
| 8 / 48 | 241.20→247.59 | +2.65% | 2.983→2.995 | 46→45 |
| 32 / 96 | 595.74→667.29 | +12.01% | 2.969→3.011 | 92→93 |

The strongest part of this data is the layered verification. At the operator level, standalone FA3 fed the same device lengths to eager execution and 12 graph replays across six rejection, padding and boundary cases, and the active-row outputs matched bit for bit. At the engine level, 28 fixed tokenized inputs ran a sync/skip/skip/sync sequence: the two skip passes agreed, while the two sync passes differed from each other on two requests. **Bitwise agreement at the operator and bitwise reproducibility in end-to-end serving are conclusions at two different layers.** This single-run, small-sample A3 data supports neither a steady-state speedup nor accuracy equivalence, and it cannot borrow the A5 sample size to boost confidence.

## 4. Fast is not correct: how to sign off before production

A5 also ran a full 1,319-question GSM8K pass: correct answers went **1,288→1,279** (about **−0.68 percentage points**), and wrong answers that hit the output cap rose from **8 to 15**. These are two separate single stochastic runs; the sample is too small to pin down a cause for the drop, and too small to declare accuracy equivalent. Questions repeat across the three concurrency levels, so they cannot be added up as independent quality samples. There is no performance data yet for A2, disaggregated P/D deployment or multimodal workloads.

I would do this in two steps. Correctness first: fix the token IDs, cover the acceptance/rejection patterns (all accepted, first token rejected, mixed requests in one batch), and match committed length, state and next-step logits step by step; then run interleaved A/B/A with fixed seeds. On performance, time **waits, device attention, KV/state updates, queueing and tail requests** separately, and report throughput of correct output plus P95/P99 latency at the same budget. If the goal is to sign off on the real gain from speculative decoding, first establish whether each step goes further or the same number of steps simply runs faster. Only then talk about how many cards it saves.
