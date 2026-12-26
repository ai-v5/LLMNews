---
layout: post
title: "Is Gemini 4 Faster Because It Runs Fewer Loops?"
date: 2026-12-03T15:43:04+08:00
summary: "Recomputing the 2.1T looped-MoE hypothesis from Louis Mullie’s post and 11 follow-ups, separating weights, HBM bandwidth, and API speed, and pinpointing the strongest counterevidence."
last_modified_at: "2026-12-22"
section: explainer
label: "Model architecture"
tags: [Gemini 4, Loop Transformer, MoE, TPU, Inference performance]
demo: false
permalink: /en/2026/12/03/gemini-4-loop-moe-evidence/
translated_on: "2026-12-22"
source_sha256: "ecf6284969a6c4fffd90ab660eb1bd28875768d2d3a8798de4b42c52d97ca837"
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
---

Use the same weights once on an easy prompt and several times on a hard one—no retraining a separate model for every price tier, just dial compute up or down at inference time. In late November, an X post applied this real research idea to Gemini 4 and even worked out output speeds for several variants.

**The engineering idea holds water, but the evidence for Gemini 4 using it is thin.** Google has publicly confirmed only the model lineage. The 2.1T unique weights, six-pass parent, and FP4/FP8 tier assignments remain guesswork. The sharper technical question is why a neat fit to API speeds fails to recover those architectural parameters.

## How it started: three releases in eight days and a periodic table

The public launch schedule moved fast. Argon opened in October, followed by Carbon, Hydrogen, and Neon on November 10, 12, and 18. On November 18, Gemini team member [Logan Kilpatrick replied to a naming complaint](https://x.com/OfficialLoganK/status/2123169563017949581). The next day he said [the periodic table was live in AI Studio](https://x.com/OfficialLoganK/status/2123216422122016965), treating it as a fun meme without linking elements to architecture.

Two separate threads had already surfaced online. On November 17, [AI Dance](https://x.com/AI_Whisper_X/status/2122677883969663151) posted in Chinese claiming Argon and Carbon share one architecture—12T total, 555B active—with different post-training teams. A [reply](https://x.com/chaconnewu/status/2122809490668233154) pushed back immediately, and neither side offered verifiable specs. On November 26, [Quan Nguyen](https://x.com/stablequan/status/2126011563169714497) floated a different idea: frontier labs could tier products by running one base model at different loop depths. One post passed along rumored numbers; the other proposed a mechanism. They came from separate corners and spoke past each other.

On November 28, Louis Mullie stitched the two together in [his original X post](https://x.com/LouisMullie/status/2126480165035298945):

> hypothesis: they pretrained one ~2.1T looped MoE at 6× depth (~12T / 555B unrolled), then turned loop count and precision into multiple models

In short: suppose they pretrained one ~2.1T MoE with six loop passes (~12T/555B unrolled), then sliced loop count and precision into multiple products. Mullie labeled it a bold guess himself. [His original figure](https://pbs.twimg.com/media/HYK8K6hWwAAO36H.png?name=orig) plots predicted speeds against observed ranges. A [public mirror of the thread](https://www.nitter.gq/LouisMullie/status/2126480165035298945) captures all 11 follow-ups. He later [quoted his own thread under Quan’s post](https://x.com/LouisMullie/status/2126798153529630776), which leaves the claim with a single author.

The follow-ups sketch out the full story: Barium as a six-pass FP8 parent, Argon cut to three passes in FP4, Carbon running two passes in FP8, and Hydrogen and Neon dropping further in loop count with FP4 quantization-aware training (QAT) to hit the fast tiers. Mullie also argues the layout pays off during TPU-cluster training. The product mapping, training sequence, and QAT are all extrapolations inside that story. [Parameter thread](https://x.com/LouisMullie/status/2126480169044987968) · [Deployment thread](https://x.com/LouisMullie/status/2126480181653090328) · [Predictions](https://x.com/LouisMullie/status/2126480185683849571)

## First ledger: store the weights once, count passes separately

Split the model into three pieces: an input stage, a shared recurrent block, and an output stage. Hidden states update on every pass, yet the recurrent block reads from the same weights. Unique parameters equal `input + recurrent + output`; unrolled parameter positions equal `input + passes × recurrent + output`. Six passes hit **12.6T** unrolled positions only if all 2.1T sit inside the shared block. Any non-looped layers count once. And because this is an MoE, each token activates only a fraction of experts per pass—far below 12.6T dense weights.

![One shared expert bank, two loop passes, three different counts]({{ '/assets/en/gemini4-loop-weight-routing.svg' | relative_url }})

*Figure 1. Conceptual diagram: equally sized experts with shared layers omitted. One token can pick different experts across the two passes.*

If 555B refers to total active parameter calls summed across six passes, that works out to **92.5B per pass**. Three distinct figures sit here: 92.5B active per pass, 555B cumulative calls across six passes, and the deduplicated set of unique weights touched across all six passes. Take two passes picking two experts each: A+B then B+C. That is four expert calls, touching three unique experts. Real routing often overlaps even less: [a looped-MoE study](https://arxiv.org/html/2605.09165v3#S6.SS1) tested a small two-pass, top-2-of-8 model and found that 25%–53% of tokens picked completely disjoint expert pairs in seven physical layers, versus 3% in one other layer. On that small model, call counts and unique-weight counts diverge sharply.

## Second ledger: the speeds fit, yet no unique inverse exists

Mullie assigns 1.1 ms of fixed overhead per token, plus 4.5 ms per FP4 pass or 9.0 ms per FP8 pass. Inverting milliseconds gives `1000 ÷ ms/token`:

| Model | Mullie’s assumption | Recomputed ms/token | Recomputed tok/s | Range in the post |
|---|---|---:|---:|---|
| Hydrogen | 1 pass, FP4 | 5.60 | 178.57 | 175–183 |
| Neon | 2 passes, FP4 | 10.10 | 99.01 | 95–110 |
| Carbon | 2 passes, FP8 | 19.10 | 52.36 | 50–59 |
| Argon | 3 passes, FP4 | 14.60 | 68.49 | 66–78 |
| Krypton | 4 passes, FP4 | 19.10 | 52.36 | None; prediction |
| Barium | 6 passes, FP8 | 55.10 | 18.15 | None; assumed parent |

All four observed models do fall inside Mullie’s ranges. The catch is identifiability: **with FP8 priced at twice FP4 per pass, two FP8 passes and four FP4 passes mathematically collide at the exact same speed** (19.10 ms / 52.36 tok/s). Parameter count never even enters the formula, so it cannot solve for 2.1T. And the three timing constants lack hardware-side calibration independent of the fit—this is a curve fitted back onto known API speeds.

Production serving adds another layer of variables. A request spends time in queueing and prefill before multi-step decode begins. Each decode step mixes weight and KV reads, compute, collectives, and scheduling, and speculative decoding can commit multiple tokens per verification pass. [Artificial Analysis’s methodology](https://artificialanalysis.ai/methodology) divides output tokens (reasoning tokens included) by total request time, including time to first token. That captures end-to-end API feel, several layers removed from a single TPU loop pass. The post also omits per-request logs, matched effort settings, hardware placement, and load for its four ranges, leaving them short of a controlled apples-to-apples run on one platform.

## Bandwidth and training: plausible scale, easy assumptions to miss

Check the ballpark against [Google’s Ironwood specs](https://docs.cloud.google.com/tpu/docs/tpu7x): 64 chips at roughly 7.37 TB/s of HBM each give about **472 TB/s** ideal aggregate bandwidth. If 2.1T raw FP4 weights sit evenly sharded, reading the full model once per pass moves **1.05 TB**, setting a theoretical floor of **2.23 ms**. FP8 doubles that to **2.10 TB** and **4.45 ms**. In this simplified picture, Mullie’s 4.5 and 9.0 ms imply roughly **233 TB/s**, or **49.5%** of peak bandwidth. Nearly 50% effective bandwidth is a realistic figure for large-model inference, derived directly by back-solving the assumed timings.

- **One batch shares a single weight read.** When a batch is wide enough to route across all experts, 1.05 TB covers weight traffic for the entire batch in one pass, reused by every token in it. Low concurrency may touch fewer experts; long contexts push KV reads, inter-chip communication, and synchronization onto the critical path. Quantization scales, unpacking, and kernel behavior also eat into bit-width gains, so FP4 rarely locks in a clean 2× speedup over FP8.
- **Physical capacity loses room to runtime overhead.** Sixty-four chips × 192 GiB equals 12 TiB of physical HBM. After fitting raw weights, you still need budget for expert replicas, KV caches, activations, workspaces, and uneven sharding; whatever remains caps concurrent long-context traffic. Public docs leave unconfirmed whether the live API even runs on this 64-chip slice.
- **Gradient sync scales with unique weights; the rest of communication stays.** Given identical sharding, precision, and sync frequency—and assuming per-pass gradients accumulate before reduction—data-parallel gradient bytes follow unique parameter count, dodging the unroll multiplier. End-to-end training communication drops nowhere near 6×: per-pass expert dispatch, activation transfers, pipeline scheduling, and bubbles stay put. Even with torus wraparound links, adjacent pipeline stages can sit multiple hops apart and pay real transfer costs.

## The strongest rebuttal breaks the inference, leaving the architecture open

[Loop Behind](https://xijiegong.com/loopbehind.pdf) delivers a crisp counterexample. Table 3 reports mean accuracy across 12 tasks alongside decode timings for the same Dory-4B checkpoint on one H100 at 8K context and batch 32:

| Four-pass scheme | Mean accuracy on 12 benchmarks | Decode time / native one-pass | KV / native one-pass |
|---|---:|---:|---:|
| Native, separate per-pass cache | 49.3% | 2.300× | 2.67× |
| Native, last-pass cache only | 48.5% | 2.328× | 1.00× |
| Loop Behind | 48.3% | 1.037× | 1.00× (plus about 47 MiB in-flight state) |

![Native recurrent decoding versus the current-token critical path in Loop Behind]({{ '/assets/en/gemini4-loop-critical-path.svg' | relative_url }})

*Figure 2. While reading out the current token, deeper states for earlier tokens advance in the same batch. The diagram omits the input and output stages, part of the loop stack, and cache connections.*

Loop Behind emits the current token early and pushes its remaining deep passes onto later steps alongside newer tokens. Changing the forward path shifts predictions, so the speedup is lossy, and prefill still runs at about 2.63× native one-pass time. The lesson is sharp: **identical nominal loop depth can yield more than a 2× swing in critical path, KV footprint, and decode speed.** [Speculative Loop](https://arxiv.org/html/2612.00989v1) makes the same point from another angle by fixing final verification depth and drafting from shallow states of the same weights. On Huginn HumanEval (one L20, BF16, greedy, batch 1, draft window 6), raising draft depth from 4 to 8 lifted emitted tokens per step from 4.89 to 6.03, yet cut actual speedup from 2.302× to 2.057×. Scheduling and useful output per step reshape the curve just as much as depth.

Back on Gemini 4, competing explanations look equally plausible. [Jeffrey Emanuel](https://x.com/doodlestein/status/2126322281286897831) suggested Carbon may simply be a larger model; [Ruchir](https://x.com/heyruchir/status/2126036497539514446) pointed out that scale and loop depth can move together. Like Mullie’s thread, both lack internal sources. Trying to rule out 555B from promotional API pricing or recover 2.1T from factual QA falls flat too: pricing tracks commercial strategy, and benchmark scores mix data, post-training, inference settings, and answering strategy. [Business Insider](https://www.businessinsider.com/google-employees-test-new-gemini-4-model-argon-barium-carbon-2026-10) saw documents linking **Barium-B** to public Argon—confirming internal codenames can diverge from launch names, well short of proving a separate six-pass Barium parent.

## Verdict: lineage confirmed, loop specs still guesswork

| Claim | Assessment from public sources (December 3) |
|---|---|
| Argon is a sparse MoE; Carbon builds on Argon; Neon and Hydrogen adapt Carbon | **Officially confirmed** |
| Products may reuse some layers, weights, or training work | **Plausible**; public wording leaves the mechanism and extent unspecified |
| ~2.1T unique weights, 6 passes, ~12T/555B unrolled, with element names encoding precision | **Weak evidence**; both the speed fit and bandwidth ballpark are indirect guesses |
| Evidence ruling out a looped Transformer in Gemini | **None found**; the rebuttals break the inference logic while leaving the architecture open |

If I were testing this hypothesis, I would lock down the experiment before any new numbers arrive. Once Krypton ships, hit the same API with fixed effort, input length, concurrency, and cache state; separate time to first token, streaming decode, and reasoning tokens; and check whether it lands inside Mullie’s **50–55 tok/s** band. Even a hit just adds one more matched speed point. Proving loop count and precision directly requires public weights, repeat-block execution traces, or an official disclosure. For historical comparisons, watch a cutover date: per [Google’s December 1 changelog](https://ai.google.dev/gemini-api/docs/changelog#12-01-2026), **starting December 15, the legacy Argon ID in the Gemini Developer API routes to Carbon**, and Argon leaves AI Studio. I recommend archiving pre- and post-cutover runs separately.

The real habit worth keeping from this debate is splitting three ledgers apart: **how many weights the model stores, how much work each token runs, and how long the user waits.** They interact, yet trying to invert one number into the other two almost always misfires.
