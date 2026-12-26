---
title: "Inside Duo: Listening and speaking together is harder than adding a face"
permalink: /en/2026/11/14/duo-full-duplex-runtime/
date: 2026-11-14T05:36:00+08:00
summary: "Duo puts turn-taking decisions, audiovisual generation, and real-time scheduling on one timeline. Worth reading closely are its causal boundaries, history-commit rules, streaming deployment, and the gap between the paper, the preview code, and the demo numbers."
last_modified_at: "2026-12-22"
section: explainer
label: "Multimodal systems"
tags: [Duo, Full duplex, World models, Streaming inference, vLLM-Omni]
demo: false
sources:
  - title: "Duo's first public code commit"
    url: "https://github.com/inclusionAI/Duo/commit/b2f308cfcb483e42a8bb5573d09df250ab19a413"
  - title: "Duo technical report v1"
    url: "https://arxiv.org/html/2611.15131v1"
  - title: "Duo causality and commit protocol"
    url: "https://github.com/inclusionAI/Duo/blob/main/docs/architecture.md"
  - title: "vLLM-Omni online inference branch"
    url: "https://github.com/inclusionAI/Duo/tree/inference/vllm-omni-duo"
translated_on: "2026-12-22"
source_sha256: "23ea67bafcd1e38b97d8d985622ef0152c6843e0819e45cdf4bedf57162ed626"
---

This piece looks at Duo's first public commit, `b2f308c` (November 13, 2026, 09:13:02 UTC), the release notes published the same day, and the earlier v1 paper. All performance and evaluation figures come from the authors' reports.

## The real story is the interaction loop

Conventional video generation is like shooting a film: take a brief, deliver the cut. A standard voice assistant is like passing a microphone: you finish, then it takes a turn.

Duo targets a different setup. While it is speaking, you interrupt, look puzzled, or hold something up. The system has to keep taking input, decide whether to keep talking and what to say next, and keep audio and video moving in step.

After reading the repository, my take is straightforward: Duo's value comes from tying these modules into a loop that stays running under clear constraints; any single module is far less novel on its own. What landed publicly is still a preview of basic audiovisual conversation, well short of a mature general-purpose interactive world. [Project release notes](https://github.com/inclusionAI/Duo)

## What was open-sourced

On the weights side, the repo lists Duo 1.0 causal base, distilled, and quantized checkpoints, plus Duo 1.2 causal base. Code splits across three lines: the main branch runs an offline research pipeline, while two separate branches hook into vLLM-Omni and SGLang-Omni for online streaming. That integration code currently sits on Duo's own branches; check the vLLM-Omni and SGLang-Omni repositories separately for upstream merge progress.

The main-branch demo takes prerecorded video through a serial batch pipeline: speech recognition and alignment first, then understanding, generation, and decoding, defaulting to two CUDA GPUs. The online vLLM-Omni example targets eight NVIDIA GPUs and runs the live stream. When sizing hardware, price those two paths separately. [Main branch](https://github.com/inclusionAI/Duo) · [Online branch](https://github.com/inclusionAI/Duo/tree/inference/vllm-omni-duo)

## First layer: turning “when to speak” into an explicit decision

Duo splits the system into Intent and Realization. Intent decides how to participate in the conversation. Realization turns that choice into audio and video.

The timeline advances in fixed chunks: 17 frames at 24 FPS, roughly 708 milliseconds each. A chunk can cut mid-sentence or even mid-word. Given the visible user video, speech transcript, and history, Intent chooses to speak or wait, then passes the matching hidden states to Realization—far richer conditioning than handing over plain text.

That split changes a core design assumption: silence becomes an explicit action. When the user is still talking, listening beats jumping in after every small input fragment. [Architecture documentation](https://github.com/inclusionAI/Duo/blob/main/docs/architecture.md)

In engineering terms, chunk length and response latency are separate numbers. Those 708 milliseconds cover one slice of audio and video; user-perceived wait also stacks input processing, scheduling queues, generation, decoding, and playback. Judge conversational feel by three metrics: first-packet latency, interrupt recovery time, and stability across continuous sessions.

## Second layer: holding the causal line with visibility and commit rules

Offline training data holds the whole video and the lines that come later. Live systems only have what has already happened. Leak a second of the future into training and the model scores nicely offline while falling apart in production.

The architecture docs lock down visibility tightly: generating the current chunk may read references, current intent, and completed history. The current clean target and future chunks stay hidden.

State splits into two tiers as well:

- **Intermediate generation state.** The current chunk is still denoising and can be revised repeatedly.
- **Committed clean history.** Only once finished does a chunk pass forward as a dependency for what comes next.

Think of a draft versus a published doc. Letting downstream readers treat every keystroke as final turns the whole workflow into noise.

The codec adds one more boundary. Finished latents can still wait on later latents before the codec can reconstruct earlier frames or audio. A single `push()` call may emit nothing playable yet or emit several chunks at once, and streams close with `flush()`. For playback quality, model frames per second and smooth delivery are two separate problems. [Causality and media publication protocol](https://github.com/inclusionAI/Duo/blob/main/docs/architecture.md)

## Third layer: a deadline-driven pipeline

The vLLM-Omni online branch ships with this configuration: Intent TP4, Realization TP8, parallel audio and video decoding, four-step sampling, and bounded KV history. It accepts live camera and mic feeds, recordings, and reference-image updates. [Online implementation](https://github.com/inclusionAI/Duo/tree/inference/vllm-omni-duo)

Local optima kill systems like this. Fast audio generation still stutters if the decoder hiccups. Buffering too many chunks ahead leaves a queue of stale answers the moment a user cuts in.

This looks less like maximizing offline throughput and more like continuous scheduling under deadlines. I would start with three questions: inside each time budget, which stages can overlap? Which ones have to wait for a committed predecessor? And how far ahead may output run past playback?

Quantization splits along the same lines. The online docs keep FP8 linear compute and FP8 attention as separate setups: weights and scales for the first do nothing for calibrating the second. An attention profile also has to match the weights, parallel layout, geometry, and sampling settings. With a quantized checkpoint in hand, verify which attention layers actually run in FP8. [FP8 configuration notes](https://github.com/inclusionAI/Duo/blob/inference/vllm-omni-duo/docs/fp8.md)

## The training idea worth reading closely

During training, models usually see ground-truth answers and clean history. Live, they inherit their own output: drift slightly on one line and the next has to pick up from there; warp one frame and the next builds on the error.

Duo's dual rollout distillation tackles both gaps at once, training on model-generated Intent outputs and Realization-generated audiovisual history. Pairing that with distribution-matching distillation yields the four-step streaming generator.

The authors report an evaluation on 30 real-time interaction cases with 6 binary checks each, passing 168/180 (93.3%). Broken out, content responsiveness passed 22/30 (73.3%). [Training and evaluation in the technical report](https://arxiv.org/html/2611.15131v1)

That 93.3% covers all 180 binary checks in one denominator; mixing basic audiovisual quality with content understanding makes weak spots easy to miss. Read side by side, the two figures mark the current boundary: clear speech, stable identity, and AV sync carry the impression first, while catching sarcasm, complaints, hints, and linking what is on screen to what was said remain a separate hurdle.

## Three boundaries that are easy to misread

First, the paper architecture differs from the v1 offline code. On paper, user audio and video route straight into Realization. In the repo, v1 offline code and checkpoints leave that path turned off, so user input influences generation indirectly through Intent. Direct audiovisual conditioning is planned work; evaluate today's release along the indirect path. [Architecture notes](https://github.com/inclusionAI/Duo/blob/main/docs/architecture.md)

Second, the showcase mixes in scripted footage. The paper notes that some examples come from scripted offline paired-video data—useful for illustrating target scenarios. Judging autonomous planning, collaboration, or complex visual interaction takes unscripted live tests. [Examples in the paper](https://arxiv.org/html/2611.15131v1)

Third, the online branch carries demo-grade service limits. Each replica takes one active session by default. A session-key guard also blocks stale requests from contaminating new sessions: once active plus retired keys hit the default cap, new keys are rejected until restart. Dropping the guard simply reopens the stale-stream contamination risk. [Online branch](https://github.com/inclusionAI/Duo/tree/inference/vllm-omni-duo) · [Known limitations](https://github.com/inclusionAI/Duo/blob/inference/vllm-omni-duo/docs/limitations.md)

## What the next round of data should answer

For researchers, a few reproducible comparisons beat another batch of polished clips: how much do long sessions degrade with dual rollout turned off? How does recovery time shift across interruption points in a sentence? At fixed hardware, resolution, and precision, what do the first-packet and steady-state latency distributions look like?

For deployers, the hard questions sit around cancellation and session switching. Can old chunks leak into a new session and keep playing? What happens to existing history after a reference-image update? On network jitter, does playback pause, catch up, or drop stale output? Beyond speedups, how much do voice, lip sync, and response quality move after quantization?

Duo's most concrete contribution in this release is putting simultaneous listening and speaking onto an inspectable timeline, history-commit rule, and streaming execution protocol. I would treat it as a research system worth tracking: look past broad “world model” claims and trace three lines layer by layer—what each stage may see, when output is truly committed, and how the system keeps going after delay or misunderstanding.
