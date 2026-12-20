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
source_sha256: "1a8fc85d206c266ece1483759e8dc1061653319117e575e979f40f2a7dc8e75c"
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

## Sizing 100 live sessions with public Ascend 950DT specifications

**Compressed video is not what forces a 100GbE NIC. Sending raw decoded frames across hosts, or turning every frame into hundreds of context tokens, is what raises the requirements.** In the 100-session example below, 1080p30 at 2 Mb/s per stream needs **0.20 Gb/s** compressed ingress. Software decode and sampled-frame preprocessing budget **32–65 physical CPU cores**. Passing NV12 at five selected fps costs **1.56 GB/s H2D**, but at 256 tokens per selected frame the trunk receives **128,000 extra tokens/s**, the video-side arithmetic is **3.52–3.92 PFLOP/s**, and ten seconds of added visual KV can occupy **39–313 GiB**.

**These are calculations based on public information, not Skydive disclosures, Ascend system measurements, or model-specific claims about Terra or 1214.** The [Ascend 950 architecture white paper, Table 3-1](https://public-download.obs.cn-east-2.myhuaweicloud.com/ascend/%E6%98%87%E8%85%BE950%20NPU%E6%9E%B6%E6%9E%84%E7%99%BD%E7%9A%AE%E4%B9%A6.pdf#page=13) lists 96/144 GB memory, 4 TB/s on-chip memory bandwidth, BF16 Cube peaks of 378/432/486 TFLOP/s, PCIe up to Gen5 ×16, and shared UBoE ports. Here 432 TFLOP/s is a compute reference and 96 GB a capacity reference, not a claim about one orderable pairing, host topology or sustained bandwidth. [Huawei Cloud A5 documentation](https://support.huaweicloud.com/resmgmt-modelarts/resmgmt-a5_0002.html) describes a 96 GB form. External Ethernet, PCIe, on-device memory and UBoE are distinct paths. UBoE ports are not a host RoCE NIC, and 4 TB/s is not H2D. Network numbers are per direction; GB/s is decimal and KV uses GiB.

```text
Client: compressed 1080p30
  → Ethernet ingress → Host: unpack and decode reference chain → select freshest changed frame
  → local PCIe H2D → NPU: visual encoder → incremental trunk prefill → KV → action
  → optional cross-host boundary: prefer compressed video; send raw frames or KV only if needed
```

### NIC and H2D: decide where to decode first

At 1,920×1,080, tightly packed 8-bit NV12 4:2:0 is **3.11 MB/frame**, RGB8 **6.22 MB/frame**. A host-resized **448×448 RGB FP16** tensor is **1.20 MB/frame**. The estimates exclude stride padding, duplicate copies and replication. The sizing example adds 20% traffic allowance and targets 60% port load, for 2× average payload rate; measure burst tails separately.

| Path, 100 sessions | One-way payload | Sizing implication |
|---|---:|---|
| Ordinary ingress, compressed at 2 Mb/s/session | 0.20 Gb/s | 0.40 Gb/s planned; 10/25GbE provides room on a dedicated ingress port. Client media need not use RoCE. |
| Host and visual worker colocated; sampled 5 fps over H2D | NV12 **1.56 GB/s**; RGB8 **3.11 GB/s**; resized FP16 **0.60 GB/s** | Alternative representations, not additive. Video input alone does not require a whole ×16 link; test PCIe/root, NUMA and H2D P95. |
| Remote decode; selected 5 fps moves as raw pixels | NV12 **12.44 Gb/s**; RGB8 **24.88 Gb/s** | Plan **24.9 / 49.8 Gb/s** respectively. 25/50G is too close for comfort; test **50/100G**, or colocate decode. |
| All 30 fps moved raw before selection | NV12 / RGB8 **9.33 / 18.66 GB/s** | Across hosts: **74.65 / 149.30 Gb/s** payload, **149 / 299 Gb/s** planned, which leads to the **200G/400G** classes. Within one host that is H2D, not RoCE. |

[PCI-SIG](https://pcisig.com/sites/default/files/files/PCI-SIG-Seamless_Transition_to_PCIe_5.0_in_System_Implementations_FINAL.pdf#page=6) puts Gen5 ×16 at about **63 GB/s** theoretical per direction. If one shared root delivers **35–50 GB/s** effective H2D in a local test, a synchronized batch of one NV12 frame per session is **311 MB**, implying about **6–9 ms** of copy time. At nominal 50GbE line rate across one port, the same burst costs about **50 ms** before queueing. Stagger sampling, retain only the newest pending frame per session, use preallocated pinned rings and bind NIC, CPU and accelerator near the same NUMA node. Never execute an action from a stale frame.

**Price P/D KV handoff separately.** Sending each new visual KV entry once across the modeled node boundary, without redundant copies, is **33.6 Gb/s** payload / **67.1 Gb/s** planned at **32 KiB/token**, or **268.4 / 536.9 Gb/s** at **256 KiB/token**. One 400G port does not meet the latter sizing assumption. These are aggregate boundary rates, not a per-card port mandate; layout, bursts, retries and replay must be measured.

### CPU: the model can consume five fps while the codec still decodes 30

Inter-frame H.264 normally requires decoding reference frames before selecting frames for the model. At **3,000 decoded frames/s**, 500 selected frames/s, an illustrative **80–160 decoded fps per physical core**, and **0.5–2 core-milliseconds** of extra work per selected frame, the budget at 60% media-core utilization is `(3000 / per-core fps + 500 × preprocessing core-seconds) / 0.6`, or **32–65 physical cores**. It excludes the safety stack, RPC/crypto and retries. The [public single-thread FFmpeg comparison](https://github.com/go-avkit/decode/issues/2) used another machine and clip; it illustrates how to pin the test, not Kunpeng performance. I would initially reserve **48–80 physical cores per 100-session media ingress** and refine that with target-CPU measurements of actual screen streams, tail latency, RSS, memory bandwidth and coincident keyframes. Subtract preprocessing CPU work only if the stage is really moved off host.

The white paper reports **2,880/5,760 equivalent 1080p fps** for VPC preprocessing and **4,096 equivalent 1080p fps** for JPEGD. These are not H.264/H.265 stream decode rates. The 950DT entry in [CANN’s shared function documentation](https://www.hiascend.com/document/detail/en/CANNCommunityEdition/910/acce/dvpp/aclpythondevg_01_0492.html) specifies JPEGD channels; the API name alone does not prove supported video decode or throughput. Keep CPU or a separate media decoder until validated on the target SKU. An alternative is to send independent change-triggered JPEGs; assuming 50–150 KB each at 500 frames/s gives **25–75 MB/s** compressed, but requires a fresh check of text readability, change detection and multistream JPEGD+VPC performance.

### NPU and KV: count visual tokens, not packets

Assume an illustrative trunk with **8B active parameters per visual token, 40 layers, aggregate query width 4,096, 16,384 attended positions including text and video**, and a vision encoder using **0.2–1.0 TFLOP per selected frame**. This is a sensitivity calculation, not Terra on 950DT. For retained KV, use 10 seconds and two layout scenarios, **32 or 256 KiB/token**.

| Sampling into the model | Visual tokens/s, 100 sessions | Trunk linear layers only | Extra KV for 10 s: 32 / 256 KiB |
|---|---:|---:|---:|
| Change-triggered equivalent 2 fps × 128 tokens | 25,600 | 0.41 PFLOP/s | 7.8 / 62.5 GiB |
| Base 5 fps × 256 tokens | 128,000 | 2.05 PFLOP/s | 39.1 / 312.5 GiB |
| High 15 fps × 512 tokens | 768,000 | 12.29 PFLOP/s | 234.4 / 1,875 GiB |

Let `R = sessions × sampled fps × tokens/frame`. Linear layers cost about `2 × active parameters × R`; QK and AV add about `4 × layers × aggregate query width × attended positions × R`. In the base case, attention contributes **1.37 PFLOP/s** and the visual encoder **0.10–0.50 PFLOP/s**, totaling **3.52–3.92 PFLOP/s**. At an illustrative **40%** of 432 TFLOP/s, this is **21–23 arithmetic-only accelerator equivalents**. An eight-card host could cover the added video arithmetic of about **35–39 sessions** under those assumptions; I would start a pilot at **25–30 sessions/eight cards**, before counting ordinary text work, expert traffic, scheduling and memory limits. Even ideal eight-way sharing of the baseline with 256 KiB/token adds **39.1 GiB/card**; some layouts replicate state, and weights, workspace and text KV must fit too. At 60 seconds, base KV becomes **234.4 / 1,875 GiB**. At the high sampling rate, ten seconds of raw history already exceeds the illustrative 16K attended window; use explicit eviction, summaries or separate storage. At 20 generated tokens/s per session, attending back to the 12,800 added visual positions from the 10-second base case adds about **16.8 TFLOP/s** of text-decode attention math. If every decode step rereads all added visual KV without reuse, the logical read budget is `2,000 × 12,800 × KV bytes/token`, or **0.84 / 6.71 TB/s** in aggregate across devices. Physical HBM traffic depends on reuse, attention scope and sharding; neither the byte budget nor the FLOP count predicts per-token latency.

**Validate the minimum useful visual input before buying bigger links.** Compare fixed 2/5 fps, change-triggered bursts and fixed high sampling on the same desktop tasks. Include fresh pop-ups, scrolling small text, scaling and stale-frame cases. Measure screen-change-to-correct-action P95/P99, wrong clicks and takeovers, mean and busiest-second visual token rate, per-session KV and eligible completions per host. Fixed 5 fps can already wait 200 ms for the next frame. A roughly 300 ms interactive target favors promptly observing real changes, not increasing every stream’s bitrate.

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
