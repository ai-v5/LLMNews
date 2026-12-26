---
layout: post
title: "Is Gemini 4 Faster Because It Runs Fewer Loops?"
date: 2026-12-03T15:43:04+08:00
summary: "Follow Louis Mullie’s original post and 11 follow-ups, reproduce the 2.1T looped-MoE hypothesis, and separate weight counts, memory bandwidth, and API speed."
section: explainer
label: "Model architecture"
tags: [Gemini 4, Loop Transformer, MoE, TPU, Inference performance]
demo: false
permalink: /en/2026/12/03/gemini-4-loop-moe-evidence/
translated_on: '2026-12-26'
source_sha256: 04df35b0312eb5b51a53bbf4edbcb1acc1733a4d74eefbb5304b8d7278ac27a4
sources:
  - title: "Louis Mullie’s original X post"
    url: "https://x.com/LouisMullie/status/2126480165035298945"
  - title: "Google DeepMind: Gemini 4 Argon model card"
    url: "https://deepmind.google/models/model-cards/gemini-4-argon/"
  - title: "Google DeepMind: Gemini 4 Carbon model card"
    url: "https://deepmind.google/models/model-cards/gemini-4-carbon/"
  - title: "Google DeepMind: Gemini 4 Hydrogen model card"
    url: "https://deepmind.google/models/model-cards/gemini-4-hydrogen/"
  - title: "Google DeepMind: Gemini 4 Neon model card"
    url: "https://deepmind.google/models/model-cards/gemini-4-neon/"
  - title: "Artificial Analysis: API speed measurement"
    url: "https://artificialanalysis.ai/methodology"
  - title: "Google Cloud: Ironwood chips and 64-chip topology"
    url: "https://docs.cloud.google.com/tpu/docs/tpu7x"
  - title: "Loop Behind: public latency and cache experiments"
    url: "https://xijiegong.com/loopbehind.pdf"
  - title: "Speculative Loop: draft depth and throughput"
    url: "https://arxiv.org/html/2612.00989v1"
  - title: "Measured expert routing across loop passes"
    url: "https://arxiv.org/html/2605.09165v3"
  - title: "Google Gemini API: December 1, 2026 changelog"
    url: "https://ai.google.dev/gemini-api/docs/changelog#12-01-2026"
editorial_version: v2
last_modified_at: '2026-12-26'
---


> This is a technical analysis of public sources, not an architectural disclosure from Google. It uses no internal material and includes no Gemini service testing of our own. Sources checked through December 3, 2026.

Use the same weights once for an easy task and several times for a hard one. That could let a lab vary inference compute without retraining a separate model for every price tier. In late November, an X post applied this real research idea to Gemini 4 and even worked out output speeds for several variants.

**The engineering idea holds water, but the evidence for Gemini 4 using it is thin.** Google has publicly confirmed only the model lineage. The specifics of the theory, including approximately 2.1T unique weights, a six-pass parent, and the FP4/FP8 tier assignments, remain speculative. The interesting question is why a close fit to output speed does not recover those quantities.

## How it started: three releases in eight days and a periodic table

The public release schedule was tight. Argon opened in October, followed by Carbon, Hydrogen, and Neon on November 10, 12, and 18. On November 18, Gemini team member [Logan Kilpatrick replied to a naming complaint](https://x.com/OfficialLoganK/status/2123169563017949581). The following day he said [the periodic table was live in AI Studio](https://x.com/OfficialLoganK/status/2123216422122016965), describing it as a meme worth using. He made no claim that the elements mapped to architecture.

On November 17, [AI Dance](https://x.com/AI_Whisper_X/status/2122677883969663151) posted in Chinese claiming Argon and Carbon share one architecture—12T total, 555B active—with different post-training teams. Another poster [challenged the claims](https://x.com/chaconnewu/status/2122809490668233154). Neither provided independently verifiable specifications. On November 26, [Quan Nguyen](https://x.com/stablequan/status/2126011563169714497) floated a different idea: frontier labs could tier products by running one base model at different loop depths. One post passed along rumored numbers; the other proposed a mechanism. They did not independently corroborate each other.

On November 28, Louis Mullie put the two ideas together in [the original X post](https://x.com/LouisMullie/status/2126480165035298945):

> hypothesis: they pretrained one ~2.1T looped MoE at 6× depth (~12T / 555B unrolled), then turned loop count and precision into multiple models

Mullie explicitly framed it as speculation. [His original figure](https://pbs.twimg.com/media/HYK8K6hWwAAO36H.png?name=orig) compares predicted speeds with reported ranges. A [public mirror of the thread](https://www.nitter.gq/LouisMullie/status/2126480165035298945) includes 11 follow-ups. Mullie later [quoted his own thread in a reply to Quan](https://x.com/LouisMullie/status/2126798153529630776), which is not a second source for the claim.

The follow-ups sketch out the full story: Barium as a six-pass FP8 parent, Argon cut to three passes in FP4, Carbon running two passes in FP8, and Hydrogen and Neon dropping further in loop count with FP4 quantization-aware training (QAT) to hit the fast tiers. Mullie also argues that the design could be attractive for TPU training. The assignments, training chronology, and QAT are conjectures, not official disclosures. [Parameter thread](https://x.com/LouisMullie/status/2126480169044987968) · [Deployment thread](https://x.com/LouisMullie/status/2126480181653090328) · [Predictions](https://x.com/LouisMullie/status/2126480185683849571)

## First ledger: store the weights once, count passes separately

Split the model into three pieces: an input stage, a shared recurrent block, and an output stage. Hidden states update on every pass, yet the recurrent block reads from the same weights. Unique parameters equal the sum of the three blocks. Unrolled parameter slots count the shared block once per pass. Six passes give **12.6T unrolled parameter slots** only if all 2.1T belong to the repeated block. If the 2.1T includes untied parts, those are added once. Nor does every token execute 12.6T dense weights: a mixture-of-experts model selects only some experts each pass.

![One shared expert bank, two loop passes, three different counts]({{ '/assets/en/gemini4-loop-weight-routing.svg' | relative_url }})

*Figure 1. An illustration, not Gemini’s architecture. Conceptual diagram: equally sized experts with shared layers omitted. One token can pick different experts across the two passes.*

If 555B refers to total active parameter calls summed across six passes, that works out to **92.5B per pass**. Neither is the number of unique active weights across the six passes. Two passes selecting A+B and B+C invoke four experts but touch three distinct experts. This is not just a bookkeeping possibility: [a looped-MoE study](https://arxiv.org/html/2605.09165v3#S6.SS1) found that a small two-pass, top-2-of-8 MoE chose entirely disjoint expert pairs on 25%–53% of tokens in seven physical layers, versus 3% in one other layer. This is measured routing in a research model, not in Gemini.

## Second ledger: the speeds fit, yet no unique inverse exists

Mullie assumes 1.1 ms of fixed overhead per token, then 4.5 ms for each FP4 pass or 9.0 ms for each FP8 pass. Converting milliseconds to tokens per second gives 1000 ÷ ms/token:

| Model | Mullie’s assumption | Recomputed ms/token | Recomputed tok/s | Range in the post |
|---|---|---:|---:|---|
| Hydrogen | 1 pass, FP4 | 5.60 | 178.57 | 175–183 |
| Neon | 2 passes, FP4 | 10.10 | 99.01 | 95–110 |
| Carbon | 2 passes, FP8 | 19.10 | 52.36 | 50–59 |
| Argon | 3 passes, FP4 | 14.60 | 68.49 | 66–78 |
| Krypton | 4 passes, FP4 | 19.10 | 52.36 | No reading; prediction |
| Barium | 6 passes, FP8 | 55.10 | 18.15 | No reading; hypothetical parent |

The first four values do land in his ranges. But **two FP8 passes inevitably match four FP4 passes**, because the assumed per-pass cost doubles. The equation has no parameter-count term and cannot yield 2.1T. The post does not establish that the three time constants were independently calibrated on the target hardware before looking at these results. The fit is to known service speeds, not an independent measurement of loops, formats, or model identities.

A service request includes queueing and prefill, followed by generation steps affected by weight and KV traffic, compute, collectives, and scheduling. Speculative decoding can commit more than one token per verification step. [Artificial Analysis’s methodology](https://artificialanalysis.ai/methodology) uses total request duration, including time to first token, and counts reasoning tokens in output. That is a useful answer to how fast the API is, not a direct timing of one TPU loop. The post does not provide request logs, matched effort, hardware placement, or load settings for its four ranges, so they cannot be treated as four controlled runs of the same system.

## The bandwidth and training arguments pass a plausibility check, not an evidence check

Take [Google’s Ironwood specifications](https://docs.cloud.google.com/tpu/docs/tpu7x): 64 chips at about 7.37 TB/s of HBM per chip yield an ideal aggregate of roughly **472 TB/s**. If a 2.1T model is evenly sharded and all raw FP4 weights are fetched from HBM every pass, that is **1.05 TB** and an ideal floor of **2.23 ms**. FP8 gives 2.10 TB and **4.45 ms**. The assumed 4.5 and 9.0 ms correspond to about **233 TB/s** in either case, or **49.5%** of the ideal aggregate. That is a plausible order of magnitude, but comes from assumptions, not Gemini hardware counters.

- **A batch fetch is not a fetch for every output token.** If the whole batch covers all experts, 1.05 TB is the weight traffic for one full pass of that batch; multiple tokens can reuse weight blocks. A low-concurrency workload may touch fewer experts. Long contexts can add KV traffic, inter-chip communication, or synchronization to the critical path. Quantization scales, unpacking, and the actual hardware kernels also matter; half the bits does not guarantee twice the speed.
- **Physical capacity is not usable KV capacity.** 64 × 192 GiB is 12 TiB of physical HBM. Fitting raw weights says little about concurrency after expert replication, caches, activations, workspaces, and uneven placement. There is no public evidence these endpoints are served on that particular slice.
- **Weight tying lets gradients accumulate before a single synchronization.** With the same sharding, precision, and synchronization frequency, and assuming contributions from all passes can be accumulated before reduction, data-parallel gradient bytes can follow unique parameter count rather than unrolled parameter count. That is a design motivation, not a sixfold reduction in end-to-end training communication. Expert dispatch, activation transfers, pipeline scheduling and bubbles remain. A torus wraparound link alone does not make adjacent pipeline stages one hop apart or their transfers free.

## The strongest rebuttal breaks the inference, leaving the architecture open

[Loop Behind](https://xijiegong.com/loopbehind.pdf) delivers a crisp counterexample. Table 3 reports mean accuracy across 12 tasks alongside decode timings for the same Dory-4B checkpoint on one H100 at 8K context and batch 32:

| Four-pass execution | Mean accuracy on 12 benchmarks | Decode time / native one-pass | KV / native one-pass |
|---|---:|---:|---:|
| Native, separate per-pass cache | 49.3% | 2.300× | 2.67× |
| Native, last-pass cache only | 48.5% | 2.328× | 1.00× |
| Loop Behind | 48.3% | 1.037× | 1.00× (plus about 47 MiB in-flight state) |

![Native recurrent decoding versus the current-token critical path in Loop Behind]({{ '/assets/en/gemini4-loop-critical-path.svg' | relative_url }})

*Figure 2. While reading out the current token, deeper states for earlier tokens advance in the same batch. The diagram illustrates three passes and omits the input and output blocks and complete cache dependencies.*

Loop Behind emits the current token early and pushes its remaining deep passes onto later steps alongside newer tokens. It changes predictions, so it is not a lossless acceleration; prefill still takes about 2.63× the native one-pass time. The important result is specific: **the same nominal depth can come with very different critical paths, KV footprints, and speeds**. A separate study, [Speculative Loop](https://arxiv.org/html/2612.00989v1), drafts from a shallow state of the same checkpoint and keeps the full-depth verifier fixed. On Huginn HumanEval, with one L20, BF16, greedy decoding, batch one, and a draft window of six, changing draft depth from four to eight raised emitted tokens per verification round from 4.89 to 6.03 yet reduced speedup from 2.302× to 2.057×. How the work is scheduled and how much useful output each step commits can change the result.

For Gemini specifically, [Jeffrey Emanuel](https://x.com/doodlestein/status/2126322281286897831) proposed that Carbon might simply be bigger than Neon, while [Ruchir](https://x.com/heyruchir/status/2126036497539514446) noted that size and loops could both vary. These are competing explanations, not insider testimony. Likewise, a promotional API price cannot rule out 555B, and factual QA scores cannot recover 2.1T: prices are not costs, and benchmark scores depend on data, post-training, inference settings, and response strategy. [Business Insider](https://www.businessinsider.com/google-employees-test-new-gemini-4-model-argon-barium-carbon-2026-10) reported that documents identified **Barium-B** with public Argon. That supports a distinction between internal and public names, not a separate six-pass Barium parent.

## Verdict: lineage confirmed, loop specs still guesswork

| Claim | Evidence through December 3 |
|---|---|
| Argon is a sparse MoE; Carbon is based on Argon; Neon and Hydrogen are adapted from Carbon | **Officially confirmed** |
| Products may reuse some layers, weights, or training work | **Plausible**; public wording does not specify how or how much |
| About 2.1T unique weights, six passes, approximately 12T/555B unrolled, with elements encoding precision | **Weak evidence**; neither the fit nor the bandwidth estimate measures the architecture independently |
| Gemini cannot be a looped Transformer | **No evidence found**; the rebuttals defeat the inference, not the possibility |

A stronger test would be specified in advance. If Krypton officially ships, measure it on the same API, at matched effort, input length, concurrency, and cache state, and report first-token delay, streaming decode, and reasoning tokens separately. Then compare with Mullie’s **50–55 tok/s** prediction. Even a match would only support another speed prediction. Proving loop count and precision directly requires public weights, repeat-block execution traces, or an official disclosure. For a comparison with old Argon, note that [Google’s December 1 changelog](https://ai.google.dev/gemini-api/docs/changelog#12-01-2026) says that **from December 15, the old Gemini Developer API ID will route to Carbon**, and Argon will no longer be selectable in AI Studio. Treat post-cutover measurements accordingly.

The lasting point is to track three things separately: **how many weights the model stores, how much work it does per token, and how long the user waits**. They are related, but one alone seldom tells us the other two.
