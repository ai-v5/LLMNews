---
title: "Why Skydive can act before you finish speaking"
date: 2026-12-20T12:25:00+08:00
summary: "Why the same Terra reacts 17–26× faster but finishes tasks about 5.5× faster, and how to size a similar real-time service."
last_modified_at: "2026-12-20"
section: explainer
label: "Deep dive"
tags: [Real-time inference, Computer use, Systems]
demo: false
sources:
  - title: "OpenAI launch and measurements"
    url: "https://openai.com/index/meet-skydive/"
  - title: "Terra system card"
    url: "https://deploymentsafety.openai.com/gpt-6-1-terra/skydive"
  - title: "OSWorld 2.1"
    url: "https://osworld-v2.xlang.ai/"
  - title: "Desktop help"
    url: "https://help.openai.com/en/articles/20001745-using-skydive-on-mac-and-windows"
permalink: /en/2026/12/20/skydive-realtime-desktop-inference/
translated_on: "2026-12-20"
source_sha256: "235092aa40475a9f7bc237b71f5e0479559ca278590d2d900f203d27f7282bcc"
---

OpenAI’s Skydive is a desktop product around **GPT‑6.1 Terra**, not a newly disclosed checkpoint. The interesting change is the control loop: screen observation, speech, inference and computer actions no longer take turns waiting on each other.

## How fast, and at what?

| Metric | OpenAI reports | What it means |
|---|---:|---|
| New visual information to a responsive click | 17× Default; 26× Fastest | Relative to the existing ChatGPT computer-use harness using Terra Fast, not model token throughput |
| OSWorld 2.1 task runtime | About 11→2 minutes; similar accuracy by the vendor’s account | About 5.5× end-to-end, or 82% less time; not an accuracy gain or a tail-latency result |
| Human reference | Median about 1.6 hours | Benchmark context, not a matched comparison against the same user or expertise |
| Pro 500 if the shared allowance is spent entirely on Skydive | About 25 hours/week Default vs 2.7 Fastest | Approximate usage allowance ratio of 9.3×, not a hardware or cost measurement |

See [OpenAI’s release and demos](https://openai.com/index/meet-skydive/) and [OSWorld 2.1](https://osworld-v2.xlang.ai/). These are vendor results, not our replication. For practical use, the best initial cases are supervised, action-heavy and reversible: formatting a copy of a spreadsheet or learning where to find a photo editor’s controls. A remote website, export job or approval can still dominate completion time. Count time spent detecting and fixing mistakes, not just time spent moving the pointer.

## The desktop is now a live input

![Desktop control loop ]({{ '/assets/en/skydive-realtime-desktop-inference.svg' | relative_url }})

This is a functional diagram, not a vendor deployment topology. The old loop requested a screenshot, waited for it, chose an action and asked for another screenshot. Skydive sees the live desktop during actions and ingests speech as audio tokens. It can begin a partial request without waiting for a completed turn. The actual sampled frame rate, image tiling and action protocol are undisclosed. [Release details](https://openai.com/index/meet-skydive/).

The [system card](https://deploymentsafety.openai.com/gpt-6-1-terra/skydive) describes fast probes and a second reasoning tier for escalations. The checks run synchronously; the guard can stop an action before it executes, and some consequential actions prompt a review. User priority protects takeover, not rollback. OpenAI says it does not retain raw screen images, video or microphone audio, but may retain text transcripts, a screen summary and action records when checks flag a concern. That is not an on-device processing claim.

## What size model and inference hardware?

Terra is confirmed. Total and active parameters, Dense versus MoE, deployment precision, accelerator model and parallelism are not. A latency ratio between harnesses cannot identify a hidden checkpoint. The [public Terra API](https://developers.openai.com/api/docs/models/gpt-6.1-terra) lists a 1,050,000-token context, 128,000 max output, text and image input, and no audio/video modalities. Those public API limits are not a specification for Skydive sessions.

For sizing a **hypothetical similar service**, four constraints are worth modeling:

- **Weights:** 100B/300B/1T parameters at one byte per parameter require 100/300/1,000 GB decimal, or theoretical minima of 1/2/6 devices with 192 GB each. Two-byte weights double the raw capacity. The calculation excludes runtime state and scratch, and does not guarantee an action-latency target. In MoE, active weights matter for compute while total weights still matter for resident capacity and routing.
- **Ingest:** 1080p RGB8 at five frames per second is 31.1 MB/s per session in raw buffers. A hypothetical 2 Mb/s compressed stream across 100 sessions needs about 200 Mb/s ingress; raw decoded buffers total 3.11 GB/s at that rate. Mono 16 kHz/16-bit PCM is 256 kb/s. Neither the sampling numbers nor transport settings are OpenAI disclosures.
- **Session state:** Five frames/sec at 256 retained tokens each would yield 76,800 tokens per minute or 384,000 in five minutes. A hypothetical BF16 GQA cache with 64 layers, eight KV heads and head dimension 128 uses 256 KiB/token for K+V, or 18.75 GiB at 76,800 positions. Attention design, compression, retention and unchanged-frame handling change that result substantially. This is why a weight-only concurrency estimate is incomplete.
- **Time:** At fixed 5 fps, waiting for the next frame alone can cost up to 200 ms, averaging 100 ms for independent arrivals. Under an illustrative 300 ms screen-to-action target the rest goes to network, queue, inference, checks and event injection. If half of a task is application wait, accelerating the other half 17× yields only about 1.89× overall.

At 100 sessions, one minute of the illustrative retained history leaves about 1.83 TiB of KV alone. At a 64K-token context and the same geometry, it is 16 GiB per session. Count sessions whose state must remain resident, not just those currently issuing an action. For compute, estimate linear-layer work as `2 × active parameters × new tokens through the trunk per second`, then add vision encoding, attention and guard checks. With a hypothetical 40B active model, 100 sessions each processing all 1,280 visual tokens/s would contribute about 10.24 PFLOP/s in linear layers alone. That is neither an accelerator count nor a Terra measurement. Continuous capture does not imply every frame is passed through the entire model; measure that rate first.

## Confirmed optimizations, and design candidates

OpenAI confirms changes to streaming ingest, the desktop bridge, and synchronous safeguards. Reusing unchanged-frame work, prioritizing fresh observations, preserving session state, scheduling small batches by deadline, and separating vision processing from action generation are plausible designs, **not vendor disclosures**. Test the downside as well: small text can be lost, a changed popup can invalidate an action, and a disaggregated pipeline can add queues.

For acceptance, compare matched tasks, permissions and success criteria on local and slow links, multi-display and high-DPI setups, passive listening and active clicks, and ordinary versus approval-gated actions. Log time to the **first correct committed action**, P50/P95/P99 feedback time, late actions after takeover, retries and acceptable tasks per hour or joule. The decision metric is correct, useful work within the latency budget.

## Could DeepSeek Flash 1214 power an open-source alternative?

**Yes as the visual planner; no as a drop-in replacement for Skydive’s streaming system.** [DeepSeek’s release](https://api-docs.deepseek.com/news/news261214/) maps the hosted `deepseek-flash` alias to 1214. Its [vision guide](https://api-docs.deepseek.com/guides/vision/) specifies `image_url` for Chat Completions and `input_image` for Responses; Responses also accepts image data in function results. Its [function API](https://api-docs.deepseek.com/api/create-response/) allows caller-executed tools, and the [open-weight encoding guide](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/main/encoding/README.md) describes image blocks and tool calls. This is evidence for discrete screenshot-based interaction, not an exposed continuous desktop-video or audio-token input path. Streaming output does not imply streaming input. DeepSeek’s starred 83.3% on OSWorld 2.1 refers to an 82-task offline subset, not a Skydive latency comparison.

**On Windows, start with the open-source [DeepSeek Harness (DSH)](https://github.com/deepseek-ai/deepseek-harness) rather than writing a controller first.** The [official guide](https://api-docs.deepseek.com/guides/computer_use/) confirms that 1214 can observe an application window and request clicks, typing or scrolling, which the client executes and reports back. Supported desktop targets are Windows 11 x64 and macOS 14+; WSL is unsupported for this feature. Start in an isolated Windows VM with one demo app, grant only that app, leave additional system mouse and keyboard access off, and do not enable unattended control of a real desktop. This gives a desktop interaction baseline, not Skydive’s continuous speech, overlays or latency design. For a custom interaction layer, use the [Windows Graphics Capture system picker](https://learn.microsoft.com/en-us/windows/apps/develop/media-authoring-processing/screen-capture) to select a window on Windows; the portal route below covers a Linux demo.

Start with a scratch spreadsheet in an offline VM without credentials or host mounts. [whisper.cpp’s microphone streaming example](https://github.com/ggml-org/whisper.cpp/tree/master/examples/stream) provides a local push-to-talk ASR option; use only a confirmed transcript to authorize actions. [XDG ScreenCast](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.ScreenCast.html) can deliver a designated, consented demo window, and the [RemoteDesktop portal](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.RemoteDesktop.html) can deliver explicitly permitted actions. Start in annotation-only mode. For an authorized change, the local controller should validate window, screenshot freshness, target area and an allowlist, preview the reversible step and execute it serially. Reobserve after each change. Stop revokes execution permission and discards pending actions. Exclude shell, arbitrary files, network, clipboard, settings and real accounts. Parallel tool proposals do not make conflicting UI edits safe to run in parallel.

```text
Push-to-talk → local ASR → confirmed text ┐
Demo window → next consented screenshot ─┴→ 1214 → proposed step → local preview/check → VM action
Human stop ───────────────────────────────────────────────────────────────→ cancel unsent actions
Updated demo state ←─────────────────────────────────────────────────────────────── recheck
```

For a quick proof of concept, send only synthetic test images approved for egress to the hosted API via a constrained host relay, keeping the guest offline. For self-hosting, validate the precise SGLang version and image-plus-tool combination described by the [model card](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214). The [public weight index](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/main/model.safetensors.index.json) describes about 510 GB (475 GiB) of model tensors, not runtime VRAM or a laptop configuration. Allow for visual encoding, session KV and working buffers. Compare typed screenshot requests, screenshots with local ASR, and event-triggered screenshots under the same task and approval rules. Measure P95 correct-action latency, completion, takeover and cost per success. Demonstrating this prototype would establish feasibility, not Skydive parity. No deployment or benchmark was run for this article.

As of December 20, 2026, [the launch page](https://openai.com/index/meet-skydive/) records Windows availability as of December 18. [The help center](https://help.openai.com/en/articles/20001745-using-skydive-on-mac-and-windows) describes current eligibility, permissions and a limited holiday trial for eligible plans, not a blanket rollout.
