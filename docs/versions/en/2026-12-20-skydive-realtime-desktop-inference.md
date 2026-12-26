---
title: "Why Skydive can act before you finish speaking"
date: 2026-12-20T12:25:00+08:00
summary: "Why the same GPT-6.1 Terra reacts 17–26× faster yet finishes tasks about 5.5× faster, plus a 950DT sizing breakdown and an open-source prototype path."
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
permalink: /en/2026/12/20/skydive-realtime-desktop-inference/v1/
translated_on: "2026-12-20"
source_sha256: c39f8f2a154ebec1d6945b969d8ac8a72e3490a280c2cf15ce8f6b0874188166
layout: post
lang: en
version_of: /en/2026/12/20/skydive-realtime-desktop-inference/
alternate: /2026/12/20/skydive-realtime-desktop-inference/v1/
---

Skydive isn't a new model checkpoint from OpenAI. It wraps **GPT‑6.1 Terra** in a streaming desktop control loop where the screen, voice, inference, and mouse no longer wait turns on each other. Just changing how the model runs speeds up local click reaction by 17–26× according to OpenAI, though full desktop tasks drop to roughly 5.5× faster. That gap tells you where the real bottlenecks live.

## Actual gains: faster reflexes, slower everything else

| Metric | OpenAI reports | How to read it |
|---|---:|---|
| New visual info → responsive click | 17× Default, 26× Fastest | vs. the older ChatGPT computer-use harness on Terra Fast; interaction latency, not token/s |
| OSWorld 2.1 task time | ~11 → 2 min; similar accuracy | ~5.5× end-to-end (~82% less time); no P95/P99 tail latency reported |
| Human reference time | ~1.6 hr median | Benchmark context, not a matched user comparison |
| Pro 500 shared allowance spent purely on Skydive | ~25 hr/wk Default vs. ~2.7 hr/wk Fastest | ~9.3× quota ratio, reflecting allowance policy rather than hardware cost |

Data comes from [OpenAI's launch page](https://openai.com/index/meet-skydive/) and [OSWorld 2.1](https://osworld-v2.xlang.ai/). These are vendor results, not independent replications.

The sweet spot is **supervised, action-heavy work with immediate visual feedback**—formatting a copy of a spreadsheet or walking through controls in a photo editor. You can interrupt and take back the mouse without waiting for a full turn to finish. By contrast, exports, slow web apps, logins, and approvals still dominate wall-clock time no matter how fast the model clicks. On long chains, track recovery from misclicks—300 fast clicks mean little if the final file is wrong.

## From screenshot polling to a live loop

![Desktop control loop]({{ '/assets/en/skydive-realtime-desktop-inference.svg' | relative_url }})

The diagram maps the logical flow from the [launch page](https://openai.com/index/meet-skydive/) and [system card](https://deploymentsafety.openai.com/gpt-6-1-terra/skydive), not OpenAI's physical topology. Previously, the loop requested a screenshot, uploaded it, thought, acted, and asked for another screenshot. Skydive keeps streaming the screen during actions and feeds speech in as audio tokens without waiting for a completed sentence. Outputs cover text, mouse/keyboard events, and overlay annotations; exact action protocols, tiling, and frame sampling rates remain undisclosed.

Safety checks still sit ahead of execution. The system card describes synchronous fast probes plus a second reasoning tier for escalations, pausing for user review on higher-risk steps. Moving the mouse gives you immediate takeover priority, though already-committed actions can't be undone automatically. OpenAI says raw screen images, video, and mic audio aren't retained; flagged sessions may keep transcripts, screen text summaries, and action logs—which is distinct from fully local processing.

## Model size, compute, and bandwidth math

Public docs confirm only **GPT‑6.1 Terra**. Parameters, Dense vs. MoE, quantization, accelerator type, and parallelism are undisclosed, and a 17–26× speedup between harnesses on the same model proves latency can't reveal hidden parameter counts. The [Terra API docs](https://developers.openai.com/api/docs/models/gpt-6.1-terra) list a 1,050,000-token context, 128,000 max output, and text/image input with no audio or video—standard API limits that don't describe Skydive's streaming sessions.

To size a comparable real-time service, four back-of-the-envelope budgets matter:

- **Weight memory**: At 1 byte/parameter, 100B / 300B / 1T models take roughly 100 / 300 / 1,000 GB decimal (double at 2 bytes). On 192 GB HBM cards, bare weights alone need at least 1 / 2 / 6 GPUs before KV cache, vision buffers, quantization scales, and headroom. In an MoE, active parameters govern per-token compute while total parameters still dictate resident memory and routing.
- **Ingest bandwidth**: Uncompressed 1080p RGB8 is ~6.22 MB/frame. Five fps equals 31.1 MB/s per session, or 3.11 GB/s for 100 sessions. Compress client streams to 2 Mb/s each and 100-session ingress drops to ~200 Mb/s (decoded memory traffic is separate). Mono 16 kHz/16-bit PCM is just 256 kb/s; low jitter matters more than bytes.
- **Session state**: At 5 fps and 256 visual tokens per frame, one session adds 1,280 token/s—76,800 per minute or 384,000 over five minutes. With a reference BF16 GQA layout (64 layers, 8 KV heads, head dim 128, K+V = 256 KiB/token), one minute of history takes 18.75 GiB per session. Without history eviction or sliding windows, weight-only concurrency math falls apart.
- **Latency budget**: Targeting 300 ms from screen change to action leaves little slack once fixed 5 fps sampling alone adds up to 200 ms of wait (100 ms average) before network, queueing, inference, safety checks, and input injection. By Amdahl's law, if a slow web page takes half the task, accelerating the other half 17× only gives ~1.89× overall.

Scale that to 100 sessions: keeping a full minute of the reference KV eats ~1.83 TiB; even at a 64K context it's 16 GiB/session. On compute, `2 × active params × tokens/s into the trunk` for a hypothetical 40B-active model eating all 1,280 visual tokens/s across 100 sessions reaches ~10.24 PFLOP/s in linear layers alone. Continuous capture does not mean every frame hits the full backbone—filtering visual churn is the lever that keeps costs sane.

## Confirmed optimizations vs. engineering candidates

Three things are confirmed publicly: streaming audio/video ingest, a rebuilt desktop bridge and controller, and synchronous two-tier safety checks.

Likely engineering candidates (unconfirmed by OpenAI) include cheaply skipping unchanged frames, keeping high resolution only on changed regions, letting fresh inputs or stop signals preempt queued work, reusing session encoding/history state, splitting vision encoding from action generation, and deadline-aware micro-batching. Each carries concrete failure modes to test: aggressive cropping drops pop-ups, heavy compression blurs small text, stale actions click moved widgets, and disaggregation can introduce extra queues.

When benchmarking, slice tests by local vs. slow network, multi-display/high-DPI, passive listening vs. rapid clicks, and routine vs. approval-gated actions. Measure **time to first correct committed action, P50/P95/P99 screen-to-feedback latency, stray actions after takeover, misclick/retry rate, and valid tasks completed within the latency budget.**

## Sizing 100 live sessions on public Ascend 950DT specs

The takeaway is straightforward: **100 compressed video streams do not need a 100GbE NIC. What blows up the BOM is either shipping raw decoded frames across hosts or turning every frame into hundreds of context tokens.**

For 100 sessions of 1080p30 at 2 Mb/s each, compressed ingress is just **0.20 Gb/s**. Software decode plus sampling budgets **32–65 physical CPU cores**, and pushing 5 fps NV12 over local PCIe costs **1.56 GB/s H2D**. Yet at 256 visual tokens per selected frame, the trunk absorbs **128,000 extra tokens/s**—requiring **3.52–3.92 PFLOP/s** in video-side arithmetic and **39–313 GiB** of extra visual KV for just 10 seconds of retention.

*Note: These are conditional calculations from public specs, not Skydive disclosures or Ascend 950DT system measurements. [Ascend 950 architecture white paper Table 3-1](https://public-download.obs.cn-east-2.myhuaweicloud.com/ascend/%E6%98%87%E8%85%BE950%20NPU%E6%9E%B6%E6%9E%84%E7%99%BD%E7%9A%AE%E4%B9%A6.pdf#page=13) lists 96/144 GB memory, 4 TB/s on-chip bandwidth, BF16 Cube 378/432/486 TFLOP/s, PCIe up to Gen5 ×16, and shared UBoE ports; below we use **432 TFLOP/s** and **96 GB** ([Huawei Cloud A5 docs](https://support.huaweicloud.com/resmgmt-modelarts/resmgmt-a5_0002.html) list a 96 GB form) as arithmetic anchors. Ethernet, PCIe, HBM, and UBoE are distinct paths; network rates are one-way, GB/s is decimal, and KV is GiB.*

```text
Client: compressed 1080p30
  → Ethernet ingress → Host: unpack and decode reference chain → select freshest changed frame
  → local PCIe H2D → NPU: visual encoder → incremental trunk prefill → KV → action
  → optional cross-host boundary: prefer compressed video; send raw frames or KV only if split
```

### NIC and H2D: pick where decoding happens first

Packed 1080p (1,920×1,080) frames take **3.11 MB** (8-bit NV12 4:2:0) or **6.22 MB** (RGB8); a host-resized **448×448 RGB FP16** tensor is **1.20 MB**. Planned figures below assume **20% headroom at 60% target port load** (2× average payload):

| Path (100 sessions total) | Payload | Sizing note |
|---|---:|---|
| Compressed ingress at 2 Mb/s/session | 0.20 Gb/s | 0.40 Gb/s planned; dedicated 10/25GbE has ample room—no RoCE needed |
| Colocated CPU decode, 5 fps over H2D | NV12 **1.56 GB/s**; RGB8 **3.11 GB/s**; 448² FP16 **0.60 GB/s** | Pick one. Video alone won't saturate ×16; check shared PCIe, NUMA, and H2D P95 |
| Remote decode, 5 fps raw over network | NV12 **12.44 Gb/s**; RGB8 **24.88 Gb/s** | **24.9 / 49.8 Gb/s** planned; 25/50G is tight—test **50/100G** or colocate decode |
| All 30 fps moved raw before selection | NV12 / RGB8 **9.33 / 18.66 GB/s** | Cross-host: **74.65 / 149.30 Gb/s** (**149 / 299 Gb/s** planned), hitting **200G/400G**; local is H2D only |

[PCI-SIG](https://pcisig.com/sites/default/files/files/PCI-SIG-Seamless_Transition_to_PCIe_5.0_in_System_Implementations_FINAL.pdf#page=6) puts Gen5 ×16 at ~**63 GB/s** theoretical per direction. Even low average bandwidth can queue on synchronized bursts: if a shared root delivers **35–50 GB/s** effective H2D, 100 simultaneous NV12 frames total **311 MB** (~**6–9 ms** copy time), or ~**50 ms** at 50GbE line rate before queueing. Stagger sampling phases, retain only the latest pending frame per session, preallocate pinned ring buffers, and pin NIC/CPU/NPU to the same NUMA node.

If you split Prefill and Decode across nodes, price KV separately. Sending each new visual KV entry once with no replication across 100 sessions is **33.6 Gb/s** payload (**67.1 Gb/s** planned) at **32 KiB/token**, or **268.4 / 536.9 Gb/s** at **256 KiB/token**—more than a single 400G port can carry.

### CPU: feeding 5 fps to the model still decodes 30 fps of H.264

Inter-frame H.264 normally requires decoding the reference chain before picking frames. At 100×30 = **3,000 decoded fps** and 500 selected fps, assuming **80–160 decoded fps per physical core**, **0.5–2 core-ms** of preprocessing per selected frame, and 60% media-thread utilization, `(3000 / core fps + 500 × preproc core-s) / 0.6` yields **32–65 physical cores** (excluding safety checks, RPC/crypto, and retries). The [public single-thread FFmpeg comparison](https://github.com/go-avkit/decode/issues/2) helps frame the benchmark, though actual sizing needs real desktop streams on the target CPU. I would budget **48–80 physical cores per 100 sessions** initially.

Watch one common spec trap: the white paper's **VPC 2,880/5,760 fps@1080p** and **JPEGD 4,096 fps@1080p** measure preprocessing and still-image decode, not H.264/H.265 video streams. The 950DT entry in [CANN's docs](https://www.hiascend.com/document/detail/en/CANNCommunityEdition/910/acce/dvpp/aclpythondevg_01_0492.html) specifies JPEGD channels, so keep CPU decode budgeted until verified on the target SKU. Sending change-triggered JPEGs (50–150 KB each at 500 fps = **25–75 MB/s**) lets you test JPEGD+VPC, provided small-text readability holds up.

### NPU compute and KV: visual tokens drive the real bill

Consider an illustrative trunk with **8B active params per visual token, 40 layers, 4,096 aggregate query width, 16,384 effective attended positions (text + video), and a 0.2–1.0 TFLOP/frame vision encoder**, holding 10 seconds of KV at **32 KiB/token** (compact) or **256 KiB/token** (larger reference layout):

| Sampling into model | Visual tokens/s (100 sessions) | Trunk linear layers only | Extra 10 s KV (32 / 256 KiB) |
|---|---:|---:|---:|
| Change-triggered equiv. 2 fps × 128 tok | 25,600 | 0.41 PFLOP/s | 7.8 / 62.5 GiB |
| Base 5 fps × 256 tok | 128,000 | 2.05 PFLOP/s | 39.1 / 312.5 GiB |
| High 15 fps × 512 tok | 768,000 | 12.29 PFLOP/s | 234.4 / 1,875 GiB |

With `R = sessions × fps × tokens/frame`, linear layers take `2 × active × R` and QK/AV attention takes `4 × layers × Q_width × ctx × R`. Breaking down the base tier:

- **Compute**: Linear layers (**2.05 PFLOP/s**) + attention (**1.37 PFLOP/s**) + vision encoding (**0.10–0.50 PFLOP/s**) = **3.52–3.92 PFLOP/s**. At **40%** utilization of 432 TFLOP/s, that is **21–23 arithmetic-only cards** (before text work, MoE traffic, and scheduling). An 8-card host covers ~**35–39 sessions** on paper; start pilots at **25–30 sessions per 8 cards**.
- **KV memory**: At 256 KiB/token, an ideal 8-way split still adds **39.1 GiB/card** for 10 seconds. Stretch retention to 60 seconds and base KV jumps to **234.4 / 1,875 GiB**. High sampling already overflows the 16K window inside 10 seconds, requiring eviction, summaries, or offloading.
- **Decode overhead**: At 20 generated tokens/s per session across 100 sessions, attending back to 12,800 visual positions from the 10-second base window adds ~**16.8 TFLOP/s** of attention math. Without reuse, rereading that KV from HBM every step creates a logical read budget of `2,000 × 12,800 × KV bytes/token`—roughly **0.84 / 6.71 TB/s** cluster-wide.

Validate **the minimum visual input that preserves accuracy** before buying bigger links. Pit fixed 2/5 fps, change-triggered bursts, and fixed high sampling against each other on pop-ups, scrolling small text, scaling, and stale-frame cases, measuring screen-change-to-correct-action P95/P99, misclicks, and valid completions per host.

## Building an open-source prototype with DeepSeek 1214

In short: **1214 can replace the "look and decide" brain, not Skydive's continuous audio/video streaming and low-latency desktop stack.**

[DeepSeek's release notes](https://api-docs.deepseek.com/news/news261214/) map `deepseek-flash` to 1214. The [vision guide](https://api-docs.deepseek.com/guides/vision/) and [Responses API docs](https://api-docs.deepseek.com/api/create-response/) support `image_url`, `input_image`, images inside tool results, and caller-executed functions; the open-weight [encoding README](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/main/encoding/README.md) confirms interleaved images and tools. Still, these are discrete image calls—not continuous desktop video plus native audio tokens. The starred 83.3% OSWorld 2.1 score comes from an 82-task offline subset, not a Skydive latency comparison.

- **Fastest start on Windows**: Use the open-source [DeepSeek Harness (DSH)](https://github.com/deepseek-ai/deepseek-harness). Per the [official guide](https://api-docs.deepseek.com/guides/computer_use/), 1214 runs inside DSH on Windows 11 x64 and macOS 14+ (WSL unsupported) to inspect a window and request clicks, typing, or scrolling. Trial it in an isolated VM with a single demo app. For a custom capture layer on Windows, use the [Graphics Capture system picker](https://learn.microsoft.com/en-us/windows/apps/develop/media-authoring-processing/screen-capture).
- **Minimal safe prototype**: Start with a scratch spreadsheet helper rather than full desktop control. Inside an offline VM with no credentials or host mounts, run [whisper.cpp's streaming example](https://github.com/ggml-org/whisper.cpp/tree/master/examples/stream) for local push-to-talk ASR (authorizing actions only from confirmed transcripts). On Linux, grab only the demo window via [XDG ScreenCast](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.ScreenCast.html) and run reversible steps through the [RemoteDesktop portal](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.RemoteDesktop.html). Keep annotation on by default, gate clicks separately, validate window/freshness/allowlists locally, execute serially, re-observe after every screen change, and make stop immediately cancel pending actions.

```text
Push-to-talk → local ASR → confirmed text ┐
Demo window → next consented screenshot ─┴→ 1214 → proposed step → local preview/check → VM action
Human stop ───────────────────────────────────────────────────────────────→ cancel unsent actions
Updated demo state ←─────────────────────────────────────────────────────────────── recheck
```

For quick tests, let a constrained host relay forward synthetic images to the official API while keeping the guest offline. For full self-hosting, match the SGLang version and image+tool setup in the [model card](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214). The [weight index](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/main/model.safetensors.index.json) totals ~510 GB (475 GiB) of tensors—plus vision, KV, and concurrency buffers, well beyond laptop hardware. Compare screenshot+text, screenshot+local ASR, and change-triggered screenshots on P95 correct-action latency, completion rate, and cost per success before chasing Skydive-level tail latency or interrupt feel.

As of December 20, 2026, the [launch page](https://openai.com/index/meet-skydive/) lists Windows availability starting December 18. The [help center](https://help.openai.com/en/articles/20001745-using-skydive-on-mac-and-windows) details Mac/Windows permissions, region and plan eligibility, and a limited holiday trial for qualifying Plus/Business Standard plans.
