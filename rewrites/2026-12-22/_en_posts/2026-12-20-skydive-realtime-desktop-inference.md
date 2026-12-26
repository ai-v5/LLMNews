---
title: "Why Skydive can act before you finish speaking: inside OpenAI's real-time desktop loop"
date: 2026-12-20T12:25:00+08:00
summary: "The same GPT-6.1 Terra clicks 17–26× faster but finishes full tasks only about 5.5× faster. We take apart the real-time desktop pipeline, run the 950DT capacity math, and sketch an open-source alternative."
last_modified_at: "2026-12-22"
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
translated_on: "2026-12-22"
source_sha256: "744b94d6e88a30cf5c8b9949d560dc4f3465544cf72dea79d330fcae514c4113"
---

Skydive is not a new set of model weights. What OpenAI did was put **GPT‑6.1 Terra** inside a real-time desktop control loop where screen frames, voice, inference, and mouse actions no longer queue up behind each other. Changing only how the model runs made local click response 17–26× faster. On full desktop tasks, the speedup is about 5.5×. Once you take the pipeline apart, the gap between those two numbers shows exactly where the bottleneck is.

## What you actually get: faster reactions, task time held back elsewhere

| Metric | OpenAI reports | How to read it |
|---|---:|---|
| New information on screen → matching click | 17× Default, 26× Fastest | Baseline is the older ChatGPT computer-use harness on the same Terra Fast tier; this is interaction latency, not token/s |
| OSWorld 2.1 task time | ~11 → 2 min; similar accuracy | ~5.5×, about 82% less time; OpenAI gives no P95/P99 tail latency |
| Human reference time | ~1.6 hr median | Background context; a strict comparison against equally skilled users is a different thing |
| Pro 500 shared allowance spent entirely on Skydive | ~25 hr/wk Default, ~2.7 hr/wk Fastest | ~9.3× consumption ratio, set by quota policy |

Figures come from [OpenAI's launch page](https://openai.com/index/meet-skydive/) and [OSWorld 2.1](https://osworld-v2.xlang.ai/) and are vendor-reported.

This mode fits best when **a person is watching, the work is action-dense, and every change can be checked right away**: formatting a copy of a spreadsheet, say, or having it point you through a photo editor step by step. You can interrupt and take the mouse back at any moment instead of waiting for a full turn. Exports and renders, slow web pages, logins, and approval flows are a different story: no matter how fast the model clicks, the waiting stays. On long chains, watch misclick recovery closely. Three hundred fast clicks are wasted if the end result is wrong.

## From screenshot polling to a live loop

![Desktop control loop]({{ '/assets/en/skydive-realtime-desktop-inference.svg' | relative_url }})

The diagram shows the logical pipeline as described on the [launch page](https://openai.com/index/meet-skydive/) and in the [system card](https://deploymentsafety.openai.com/gpt-6-1-terra/skydive); OpenAI has not published its internal deployment topology. The old approach was "screenshot → upload → think → act → screenshot again." Skydive keeps receiving frames while it acts, and speech streams in as audio tokens instead of arriving as a transcript after the user finishes a sentence. Outputs include text, mouse and keyboard actions, and on-screen annotation overlays. The action protocol, image tiling, and sampling frame rate are not public.

Safety checks still sit in front of action release. The system card describes two synchronous tiers: a fast screen first, with escalation to a second review when needed, and a pause for user confirmation on high-risk steps. Moving the mouse takes top priority, so you can take over at any time, but actions already sent are not undone automatically. On privacy, OpenAI says raw screen images, video, and microphone audio are not retained; when a safety flag fires, transcripts, screen-text summaries, and action logs may be kept. That is a different thing from fully local processing.

## Model size, compute, and bandwidth math

Public material confirms only that the underlying model is **GPT‑6.1 Terra**. Parameter count, Dense vs. MoE, quantization, accelerator type, and parallelism are all undisclosed. The same model got 17–26× faster just by changing harness, which on its own shows that you cannot back out parameter count from latency. The [Terra API docs](https://developers.openai.com/api/docs/models/gpt-6.1-terra) list a 1,050,000-token context, 128,000 max output, and text and image input with no audio or video. Those are standard API specs; Skydive's streaming sessions run under a different set of capability limits.

If you want to build a similar real-time system, these four budgets give you a first estimate:

- **Weight memory**: For 100B / 300B / 1T total parameters at 1 byte/param, bare weights take roughly 100 / 300 / 1,000 GB (double that at 2 bytes). On cards with 192 GB of HBM, the weights alone need at least 1 / 2 / 6 cards, before KV, vision-encoder workspace, quantization scales, and headroom. In an MoE, active parameters set per-token compute, while total parameters still set resident memory and routing overhead.
- **Ingest bandwidth**: A raw 1080p RGB8 frame is about 6.22 MB. At 5 fps that is 31.1 MB/s per session, or 3.11 GB/s across 100 sessions. If the client compresses to 2 Mb/s per session first, 100 sessions need only about 200 Mb/s of uplink (decoded memory traffic counted separately). Mono 16 kHz / 16-bit PCM is just 256 kb/s; the hard part of audio is low jitter and no stalls, not byte count.
- **Session state**: At 5 fps and 256 visual tokens per frame, one video session adds 1,280 tokens/s: 76,800 tokens per minute, 384,000 over five minutes. With a standard GQA reference layout (64 layers, 8 KV heads, head dim 128, BF16, K+V), each token is about 256 KiB, so one minute of history takes 18.75 GiB per session. Without history compression or sliding windows, concurrency estimates based only on weights come out badly optimistic.
- **End-to-end latency**: If the target is under 300 ms from screen change to action, fixed 5 fps sampling alone can spend up to 200 ms (100 ms on average) waiting for the next frame, leaving very little for network, queueing, inference, safety checks, and input injection. Then apply Amdahl's law: if a slow web page takes half the task time, making the other half 17× faster only speeds up the whole task about 1.89×.

At 100 sessions: holding the full minute of state above for every session means about 1.83 TiB of KV alone; even capped at a 64K context, the same layout needs 16 GiB per session. For compute, estimate linear layers with `2 × active params × tokens/s entering the trunk`: at 40B active and 100 sessions each feeding the full 1,280 visual tokens/s, linear layers alone need about 10.24 PFLOP/s. So "capturing video continuously" and "running every frame through the full trunk" have to be kept apart. What sets the cost is how much screen change actually reaches the model.

## What's confirmed and what's an engineering candidate

Only three things are established: OpenAI changed the streaming audio/video input pipeline, rewrote the desktop connection and control software, and added synchronous two-tier safety checks.

OpenAI hasn't said how it saves compute. The engineering directions I consider reasonable: skip unchanged frames cheaply; keep high resolution only on changed regions; let new input and emergency stops preempt the queue; reuse encoding and history state for active sessions; deploy vision encoding and action generation separately; and run deadline-based micro-batching. Each has an easy counterexample to test: crop too hard and you miss pop-ups, compress too hard and small text becomes unreadable, stale actions click controls that have already moved, and stage splitting can add queueing and transfer overhead.

For acceptance testing, I'd group runs by network (local / slow), multi-monitor / high DPI, listen-only / rapid clicking, and routine / approval-gated, and look at only these core metrics: **time to the first correct committed action, P50/P95/P99 from screen change to feedback, stray actions after takeover, misclick retry rate, and how many valid tasks complete reliably within the latency budget.**

## Running the numbers on public 950DT specs: where 100 video sessions hit the wall first

Bottom line: **100 compressed video streams don't come close to needing a 100G NIC. Only two things push the spec up: moving decoded raw frames across machines, or turning every frame into hundreds of tokens in a long context.**

Take 100 sessions of 1080p30 at 2 Mb/s each. Compressed ingress is just **0.20 Gb/s**; CPU software decode plus frame sampling budgets **32–65 physical cores**; sampling down to 5 fps and moving NV12 over local PCIe takes only **1.56 GB/s**. But once each frame becomes 256 visual tokens, the trunk gains **128,000 tokens every second**, the extra video-side compute reaches **3.52–3.92 PFLOP/s**, and keeping just 10 seconds of visual KV takes **39–313 GiB**.

*What follows is conditional arithmetic from public parameters, sizing a hypothetical Skydive-like deployment on 950DT. [Ascend 950 NPU architecture white paper, Table 3-1](https://public-download.obs.cn-east-2.myhuaweicloud.com/ascend/%E6%98%87%E8%85%BE950%20NPU%E6%9E%B6%E6%9E%84%E7%99%BD%E7%9A%AE%E4%B9%A6.pdf#page=13) lists 96/144 GB of memory, 4 TB/s on-chip bandwidth, BF16 Cube at 378/432/486 TFLOP/s, up to PCIe 5.0 ×16, and reusable UBoE ports. Below we use **432 TFLOP/s** and **96 GB** ([Huawei Cloud A5 docs](https://support.huaweicloud.com/resmgmt-modelarts/resmgmt-a5_0002.html) list a 96 GB variant) as the arithmetic baseline. External network, PCIe, on-chip memory, and UBoE are separate paths; network rates are one-way, GB/s is decimal, and KV is in GiB.*

```text
Client: compressed 1080p30 stream
  → standard Ethernet ingress → Host: unpack / decode all reference frames → change detection / pick latest frame
  → local PCIe H2D → NPU: vision encoding → incremental trunk Prefill → KV → generate action
  → optional cross-host boundary: send compressed video first; send raw frames or KV only if roles must be split
```

### NIC and H2D: decide which side decodes first

Unpadded size of one 1080p (1,920×1,080) frame: about **3.11 MB** in NV12 (8-bit 4:2:0) and **6.22 MB** in RGB8. Resize on the host to **448×448 RGB FP16** first and the packed tensor is only **1.20 MB/frame**. Planned figures in the table assume **20% traffic headroom and 60% target port utilization** (i.e., average payload ×2):

| Data path (100 sessions total) | Payload | Sizing advice |
|---|---:|---|
| Ingress of 2 Mb/s compressed streams per session | 0.20 Gb/s | Plan 0.40 Gb/s; a dedicated 10/25GbE ingress is plenty, no need for RoCE |
| Same-host CPU decode, 5 fps sampled, then H2D | NV12 **1.56 GB/s**; RGB8 **3.11 GB/s**; 448² FP16 **0.60 GB/s** | Pick one. Video input alone won't fill a ×16 link; check shared PCIe, NUMA, and H2D P95 |
| Remote decode, 5 fps raw frames sent across hosts | NV12 **12.44 Gb/s**; RGB8 **24.88 Gb/s** | Plan **24.9 / 49.8 Gb/s**; 25G/50G sits right at the limit, so test **50G/100G** or move decode back onto the same host |
| No sampling, all 30 fps raw frames sent to inference | NV12 / RGB8 **9.33 / 18.66 GB/s** | Across hosts that is **74.65 / 149.30 Gb/s** of payload (plan **149 / 299 Gb/s**); only here do you need **200G/400G**. On the same host it is H2D only |

[PCI-SIG](https://pcisig.com/sites/default/files/files/PCI-SIG-Seamless_Transition_to_PCIe_5.0_in_System_Implementations_FINAL.pdf#page=6) puts Gen5 ×16 at about **63 GB/s** theoretical per direction. Low average bandwidth doesn't save you from synchronized bursts: if one root port delivers **35–50 GB/s** of effective H2D, 100 sessions each emitting one NV12 frame at once is **311 MB**, and the copy alone takes **6–9 ms**; pushed serially through a single 50GbE link, it takes about **50 ms** even at line rate. In practice, stagger the sampling phase, keep only the latest pending frame per session, preallocate a pinned ring buffer, and pin NIC/CPU/NPU to the same NUMA node.

If you split Prefill and Decode, price cross-host KV transfer separately. Sending each new visual KV entry once with no replication, 100 sessions of sustained traffic come to **33.6 Gb/s** of payload (plan **67.1 Gb/s**) at **32 KiB/token**; at **256 KiB/token** it is **268.4 / 536.9 Gb/s**, more than a single 400G port can carry.

### CPU: the model sees 5 fps, but H.264 still has to be decoded at 30 fps

H.264 with inter-frame references usually has to decode the whole dependency chain before the latest frame can be picked for the model. At 100×30 = **3,000 decoded frames/s** and 500 selected frames/s, assume **80–160 fps** of decode per physical core, another **0.5–2 core-ms per selected frame** of preprocessing, and a 60% target load on media threads. Then `(3000 ÷ per-core fps + 500 × preprocessing core-seconds) ÷ 0.6` comes to roughly **32–65 physical cores**, with safety review, RPC/encryption, and retries on top. The [public single-thread FFmpeg test](https://github.com/go-avkit/decode/issues/2) is useful for pinning down test methodology; on the target server you still need real desktop streams to measure p95, RSS, and keyframe bursts. To start, I would reserve **48–80 physical cores per 100 sessions**.

A common trap here: the white paper's **VPC 2,880/5,760 fps@1080p** and **JPEGD 4,096 fps@1080p** are preprocessing and still-image decode capacity, unrelated to real-time H.264/H.265 decode. The 950DT entry in the [CANN docs](https://www.hiascend.com/document/detail/en/CANNCommunityEdition/910/acce/dvpp/aclpythondevg_01_0492.html) likewise lists JPEGD channels. Until the target SKU is verified, keep the full CPU core budget for software decode. If the client switches to sending standalone JPEGs on change (assume 50–150 KB each at 500 per second, a **25–75 MB/s** payload), JPEGD+VPC is worth trying, but small-text legibility and multi-session concurrency need to be re-validated.

### NPU compute and KV: the real cost is new visual tokens per second

For a sensitivity analysis, take an example trunk: **8B active params per visual token, 40 layers, 4,096 total query-head width, 16,384 effective attended positions (text and video combined), and a vision encoder at 0.2–1.0 TFLOP/frame**. KV is kept for 10 seconds, at two sizes: **32 KiB/token** (compact layout) and **256 KiB/token** (larger reference layout):

| Sampling tier into the model | Visual tokens/s (100 sessions) | Trunk linear layers only | Extra 10 s KV (32 / 256 KiB) |
|---|---:|---:|---:|
| Change-triggered, equivalent to 2 fps × 128 tokens | 25,600 | 0.41 PFLOP/s | 7.8 / 62.5 GiB |
| Baseline 5 fps × 256 tokens | 128,000 | 2.05 PFLOP/s | 39.1 / 312.5 GiB |
| High 15 fps × 512 tokens | 768,000 | 12.29 PFLOP/s | 234.4 / 1,875 GiB |

Let `R = sessions × visual fps × tokens per frame`. Linear layers cost about `2 × active params × R`, and QK/AV attention about `4 × layers × total query width × effective context × R`. Breaking down the baseline tier:

- **Raw compute**: trunk linear layers **2.05 PFLOP/s** + attention **1.37 PFLOP/s** + vision encoding **0.10–0.50 PFLOP/s** = **3.52–3.92 PFLOP/s**. At 432 TFLOP/s per card and **40%** utilization, arithmetic alone needs about **21–23 cards**, with text tasks, MoE communication, and scheduling on top. One 8-card machine can in theory carry only **35–39 sessions** of extra video compute; for a small pilot I'd hold it to **25–30 sessions per 8 cards**.
- **KV memory**: At 256 KiB/token, even an ideal 8-way split puts the 10-second baseline at **39.1 GiB per card**. Stretch retention to 60 seconds and KV climbs to **234.4 / 1,875 GiB**; the high tier blows past the 16K effective window within 10 seconds, so truncation, summarization, or offloading is mandatory.
- **Decode-time overhead**: If each of the 100 sessions generates text at 20 tok/s while attending back over the 12,800 visual positions left by the 10-second baseline, that adds about **16.8 TFLOP/s** of attention compute. If every step reads the whole KV from HBM with no reuse, logical read bandwidth is `2,000 × 12,800 × KV bytes per token`, about **0.84 / 6.71 TB/s** across the cluster.

So the first thing to measure isn't a 400G NIC. It's **the minimum amount of screen the model needs to see while keeping actions accurate**. Run three setups (fixed 2/5 fps sampling, change-triggered extra frames, fixed high-frequency) on the same set of desktop tasks (pop-ups, scrolling small text, zooming, stale frames), and compare P95/P99 from screen change to correct action, misclick rate, and valid deliveries per machine.

## Building an open-source prototype with DeepSeek 1214

In one sentence: **1214 can stand in for the brain that looks at the screen and decides the next step; Skydive's continuous audio/video and low-latency desktop control stack you still have to build yourself.**

[DeepSeek's release page](https://api-docs.deepseek.com/news/news261214/) confirms that `deepseek-flash` points to 1214. The [vision guide](https://api-docs.deepseek.com/guides/vision/) and [Responses docs](https://api-docs.deepseek.com/api/create-response/) support `image_url`, `input_image`, returning screenshots inside tool results, and client-side function calls; the open-weight [encoding README](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/main/encoding/README.md) also supports interleaved images and tools. It is still a discrete image-request interface, with no continuous video stream and no native audio tokens. The published OSWorld 2.1 score of 83.3%* comes from an offline subset of 82 tasks without network access; it measures task capability, which is a different metric from Skydive's end-to-end real-time behavior.

- **Fastest way to start on Windows**: Use the official open-source [DeepSeek Harness (DSH)](https://github.com/deepseek-ai/deepseek-harness). The [official guide](https://api-docs.deepseek.com/guides/computer_use/) confirms that 1214 can inspect windows and issue click, type, and scroll requests inside DSH, on Windows 11 x64 and macOS 14+ (WSL not supported). Start with a single demo app in an isolated VM and grant access to that app only. If you want to write your own capture layer on Windows, use the [Graphics Capture system picker](https://learn.microsoft.com/en-us/windows/apps/develop/media-authoring-processing/screen-capture).
- **Minimum viable prototype**: Don't take over the whole desktop on day one; build a "scratch spreadsheet helper" first. In a test VM with no network, no credentials, and no host mounts, use [whisper.cpp's streaming example](https://github.com/ggml-org/whisper.cpp/tree/master/examples/stream) for local push-to-talk transcription, and authorize execution only after the user confirms the text. On Linux, use [XDG ScreenCast](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.ScreenCast.html) to capture only the demo window, with the [RemoteDesktop portal](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.RemoteDesktop.html) to carry out reversible actions. A local agent validates the window, snapshot freshness, target region, and allowlist; annotation-only is the default and clicking is enabled separately; actions run serially and the agent re-observes whenever the screen changes; pressing stop immediately revokes authorization and discards uncommitted actions.

```text
Push-to-talk → local ASR → confirmed text ┐
Isolated window → latest consented screenshot ─┼→ 1214 → one proposed action → local check/preview → controlled execution
User stop ─────────────────────────────────────────────→ cancel uncommitted actions
Isolated window state changes ←─────────────────────────────── re-verify after execution
```

For early validation, have a constrained host forward synthetic test images to the official API. For a fully local deployment, follow the SGLang path in the [official model card](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214) and match its version and vision/tool configuration. The [weight index](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/main/model.safetensors.index.json) shows about 510 GB (475 GiB) of model tensors; add vision, KV, and concurrency headroom and it is far beyond an ordinary laptop. Start by comparing three setups (screenshot + text, screenshot + local voice, change-triggered screenshots) on P95 correct-action latency, completion rate, and cost per success. Once that works, go after Skydive's tail latency and interruption feel.

As of December 20, 2026, the [launch page](https://openai.com/index/meet-skydive/) shows Skydive launched on Windows on December 18. The [help center](https://help.openai.com/en/articles/20001745-using-skydive-on-mac-and-windows) lists Mac/Windows permissions, region, and plan restrictions; eligible Plus/Business Standard users get a holiday trial rolled out in batches.
