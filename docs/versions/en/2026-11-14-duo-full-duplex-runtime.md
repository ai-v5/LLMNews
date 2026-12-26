---
title: "Inside Duo: What it takes to listen and speak at the same time"
permalink: /en/2026/11/14/duo-full-duplex-runtime/v1/
date: 2026-11-14T05:36:00+08:00
summary: "Duo puts the decision to participate, audiovisual generation and real-time scheduling on one timeline. Its causal boundaries, history commits and streaming deployment explain how it works. The paper's design, the current preview and the demo metrics describe different stages."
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
translated_on: "2026-12-03"
source_sha256: c8fba9f480b365ea12fea96b8b1550515b0ea99f1e2047a46e009e4ab74a8854
layout: post
lang: en
version_of: /en/2026/11/14/duo-full-duplex-runtime/
alternate: /2026/11/14/duo-full-duplex-runtime/v1/
---

> Reporting cutoff: November 14, 2026, 05:36 Beijing time. This article draws on the code and release notes published on November 13 and the earlier v1 paper. The first code commit, `b2f308c`, is dated November 13 at 09:13:02 UTC. Performance and evaluation results are the authors'. We did not run the model.

## The interaction loop behind the “world model” label

Conventional video generation resembles making a short film: you provide instructions and receive the finished piece. A typical voice assistant works more like passing a microphone. You finish speaking, then it takes its turn.

Duo targets another situation. While it is answering, you interrupt, look puzzled or hold something up. The system must keep receiving input while deciding whether to keep speaking, what to say next and how to keep sound and picture in step.

In my view, **Duo's contribution lies in the constraints that let these modules run continuously together**. Individual modules need not be unprecedented. The release is still a preview of basic audiovisual conversation, some distance from a mature general-purpose interactive world. [Project release notes](https://github.com/inclusionAI/Duo)

## What is publicly available?

The repository lists causal base, distilled and quantized versions of Duo 1.0, plus Duo 1.2 causal base weights. The main branch provides an offline research workflow. Separate vLLM-Omni and SGLang-Omni branches implement online streaming execution.

**The main-branch demo accepts prerecorded video.** It performs speech recognition and alignment, followed in sequence by understanding, generation and decoding. That differs from a live video call. The offline default allocates two CUDA GPUs, while the online vLLM-Omni example targets eight NVIDIA GPUs.

The availability of runnable code does not mean any pair of GPUs will deliver the online demo experience. Nor do the integration branches establish that all the code has merged into upstream vLLM-Omni or SGLang-Omni. [Main branch](https://github.com/inclusionAI/Duo) · [Online branch](https://github.com/inclusionAI/Duo/tree/inference/vllm-omni-duo)

## First, decide when to speak

Duo splits the job into Intent and Realization. Intent decides how to participate. Realization turns that decision into sound and pictures.

Interaction advances in fixed chunks of 17 frames at 24 FPS, about 708 milliseconds. A chunk need not contain a sentence or even a whole word. From the visible user video, speech transcript and history, Intent chooses to speak or wait. It passes the corresponding hidden states to Realization, giving it more than just text.

**Silence can be an explicit action.** When a user has more to say, continuing to listen can be preferable to interrupting with an answer after each new input fragment. [Architecture documentation](https://github.com/inclusionAI/Duo/blob/main/docs/architecture.md)

That 708 milliseconds is the chunk length. It does not measure end-to-end response latency. Input processing, scheduling, generation, decoding and playback all add potential delays. First-packet latency, interrupt recovery and continuous-session tests would show how natural the interaction feels.

## Second, prevent the model from seeing the future

Offline training data contains the entire video and the dialogue that follows. A live system can use only what has happened. A model that sees into the next second during training might score well offline and fail during deployment.

Duo's architecture specifies what is visible: generation of the current chunk can use references, current intent and completed history. It cannot see the current clean target or future chunks.

The design also separates two kinds of state.

- **Intermediate generation state.** The current audiovisual chunk may be revised repeatedly during denoising.
- **Committed clean history.** Only after completion does the chunk pass to the next one as a dependency for subsequent generation.

Think of a document's draft and published versions. Readers downstream should not treat each keystroke as the final record.

There is a further boundary. A completed latent does not guarantee playable media. A codec may need later latents to reconstruct earlier pictures or sounds. A `push()` may produce nothing publishable yet, or several chunks. The stream needs a final `flush()`. Model frames per second and smooth playback therefore answer different questions. [Causality and media publication protocol](https://github.com/inclusionAI/Duo/blob/main/docs/architecture.md)

## Third, schedule the entire pipeline for real time

The online configuration includes Intent TP4, Realization TP8, parallel audio and video decoding, four-step sampling and a bounded KV history. It supports live camera and microphone input, recordings and reference-image updates. [Online implementation](https://github.com/inclusionAI/Duo/tree/inference/vllm-omni-duo)

Optimizing individual modules in isolation can miss the user experience. Audio generation can be fast while a decoder stall breaks playback. Generating many chunks ahead can also leave a queue of inappropriate responses after a user interjects.

The engineering question is **which work can overlap within each time budget, which stage requires a committed predecessor, and how far output may run ahead of playback**. This is continuous scheduling with deadlines, distinct from maximizing offline throughput.

Quantization has separate requirements as well. The online documentation distinguishes FP8 linear computation from FP8 attention. Weights and scales for the former do not supply calibration for the latter. An attention profile must match the weights, parallel layout, geometry and sampling settings. A quantized checkpoint alone does not establish that all attention runs in FP8. [FP8 configuration notes](https://github.com/inclusionAI/Duo/blob/inference/vllm-omni-duo/docs/fp8.md)

## The training idea worth a closer look

During training, models often see ideal answers and clean history. In use, they inherit their own output. They must keep speaking after a slightly off-target sentence and generate future frames from pictures that already contain small errors.

Duo's dual rollout distillation addresses both gaps by training with Intent outputs generated by the model and audiovisual history generated by Realization. The paper combines this with distribution-matching distillation to produce a four-step streaming generator.

The authors report six binary checks on 30 real-time interaction cases. The system passed 168/180 checks (93.3%), but content responsiveness passed in only 22/30 cases (73.3%). **The 93.3% figure counts checks. It measures neither the percentage of successful conversations nor general intelligence.** [Training and evaluation in the technical report](https://arxiv.org/html/2611.15131v1)

I read this result as the distance between looking conversational and picking up what someone means. Clear speech, stable identity and synchronized audio and video can work well while sarcasm, complaints, hints and the relationship between a remark and the visible scene remain difficult.

## Where claims can run ahead of the release

**First, distinguish the paper's design from released features.** The paper's formulation routes user audio and video directly into Realization. The repository says the v1 offline code and checkpoints do not enable that connection. User input influences generation through Intent. Direct audiovisual conditioning remains planned work. [Architecture notes](https://github.com/inclusionAI/Duo/blob/main/docs/architecture.md)

**Second, distinguish illustrative footage from autonomous real-time success.** The paper identifies some examples as scripted, offline paired-video data. They illustrate intended scenarios but do not establish autonomous planning, collaboration or complex visual interaction. [Examples in the paper](https://arxiv.org/html/2611.15131v1)

**Third, a usable demo still has service limits.** The online default allows one active session per replica. A session-key guard prevents stale requests from contaminating new sessions. Once active and retired keys reach the default cap, new keys are rejected until restart. Simply removing the guard sacrifices its protection. [Online branch](https://github.com/inclusionAI/Duo/tree/inference/vllm-omni-duo) · [Known limitations](https://github.com/inclusionAI/Duo/blob/inference/vllm-omni-duo/docs/limitations.md)

## Questions for the next round

For researchers, reproducible comparisons would tell us more than additional polished clips. How much do long sessions degrade with dual rollout disabled? How does recovery time vary with the point of interruption? On the same hardware, at the same resolution and precision, what are the first-packet and steady-state latency distributions?

For deployers, cancellation and session switching matter. Can an old chunk still play in a new session? What happens to existing history after a reference-image update? During network jitter, does playback pause, catch up or drop stale output? After quantization, do voice, lip sync or response content deteriorate even if generation gets faster?

**Duo makes simultaneous listening and speaking inspectable through a timeline, a history-commit rule and a streaming execution protocol.** It is a research system worth following, with broader video-assistant claims still awaiting validation. The most revealing questions concern what each stage may see, when its output is actually complete, and how the system continues after delay or misunderstanding.
