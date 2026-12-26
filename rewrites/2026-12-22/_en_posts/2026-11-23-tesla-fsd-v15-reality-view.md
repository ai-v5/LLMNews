---
title: "Tesla FSD v15 Reality View: How Half an AI4 TRIP Runs a 1B Onboard Video Generator"
date: 2026-11-23T19:23:00+08:00
last_modified_at: "2026-12-22"
layout: post
summary: "Checking Musk's remarks on UVE, conditional MeanFlow, four-cycle scheduling, and AI4's integer accelerator, separating 36 fps playback from perception latency, and sizing onboard feasibility with reproducible compute, memory, and thermal budgets."
section: explainer
label: "In-vehicle AI"
tags: ["Tesla","FSD","AI4","World models","Video generation","Inference systems"]
demo: false
sources:
  - title: "Tesla: Initial FSD v15 and Reality View rollout"
    url: "https://x.com/Tesla/status/2124222447855743019"
  - title: "Elon Musk: Reality View model and scheduling details"
    url: "https://x.com/elonmusk/status/2124458557525397780"
  - title: "Elon Musk: SoC B, TRIP, SRAM and Softmax"
    url: "https://x.com/elonmusk/status/2124459444620628193"
  - title: "Tesla: HW3 Full Self-Driving Computer, Hot Chips 31"
    url: "https://old.hotchips.org/hc31/HC31_2.3_Tesla_Hotchips_ppt_Final_0817.pdf"
  - title: "Tesla Q4 2025 Quarterly Update: AI5 targets"
    url: "https://assets-ir.tesla.com/tesla-contents/IR/TSLA-Q4-2025-Update.pdf"
  - title: "Mean Flows for One-step Generative Modeling"
    url: "https://arxiv.org/abs/2505.13447"
permalink: /en/2026/11/23/tesla-fsd-v15-reality-view/
translated_on: "2026-12-22"
source_sha256: "4f21ce42cbc765b320be51f0d30d4da1c9805af0efd5c3af9cdfd786b0c68d1c"
---

Tesla skips running a second world model from raw camera input inside the car. In Musk's description, the cabin renderer forks straight off the visual features already computed for driving and runs a separate diffusion model of roughly one billion parameters. Every four 18 Hz cycles, it outputs an eight-frame clip played at 36 fps. The timing math closes cleanly, provided you keep the metrics straight: 36 fps governs playback smoothness, perception keeps updating at 18 Hz, and end-to-end latency needs to be measured across the full pipeline.

Below we check the rollout post and Musk's exact remarks, then walk through a transparent back-of-the-envelope budget to see where compute, memory traffic, and latency actually pinch.

## 1. What shipped?

[Tesla's official post](https://x.com/Tesla/status/2124222447855743019) went out on November 21 local time in the Americas (19:24 UTC, November 22 at 03:24 Beijing time), kicking off the FSD v15 rollout with a Reality View demo. Where the cabin screen previously drew discrete lane lines and car meshes, it now shows a continuous generated image from a virtual camera that overlays driving intent. In [another post](https://x.com/elonmusk/status/2124238164512714925), Musk compared turn prompts to floating arrows in a video game and said drivers can tap a destination directly on the rendered view. How screen pixels map into planner constraints, and what the planner does with unreachable targets, remains undisclosed. The UI interaction alone gives no indication that the car drives off generated pixels. The broad rollout date was a [target schedule at the time](https://x.com/elonmusk/status/2124042864891982292); actual availability varies by vehicle and region.

Tesla also touted a 25x improvement in handling safety-critical situations in v15. Without sample composition, exposure mileage, event definitions, or the comparison build, that headline stays unquantifiable: it cannot be converted into crash-risk reduction or pinned on Reality View. Consumer FSD (Supervised) still requires active driver supervision and does not make the car autonomous. [Tesla support](https://www.tesla.com/support/fsd)

## 2. Musk's remarks: Four clues side by side

Links go to the original X posts. If login gates get in the way, check the [public text mirror of the technical post](https://www.nitter.gq/elonmusk/status/2124458557525397780) and the [archived hardware reply](https://elonmuskarchive.org/posts/2124459444620628193). Here are the key excerpts and what each says.

### 1. The live base image comes from AI video generation, bypassing a game engine

> “This is real-time AI video generation (no gaming engine!) using just half of one AI4 TRIP accelerator.”

Musk specifies half of one AI4 TRIP accelerator for real-time video generation with no game engine. [Musk's November 21 post](https://x.com/elonmusk/status/2124270426402836626)

"Half" refers strictly to a nominal split of one TRIP accelerator, separate from half an AI4 SoC, half a dual-SoC board, or a measured 50% utilization figure. AI generates the base scene; the cockpit can keep conventional compositing, arrows, and interaction layers on top. Upstream visual features are shared, while driving execution stays independent.

### 2. Separate budgets for the data-center world model and the onboard generator

> “We fork off from these UVE features, then run a separate ~1B diffusion model.”

The video branch splits off from UVE features and runs its own roughly 1B-parameter diffusion model. [Musk's November 22 technical post](https://x.com/elonmusk/status/2124458557525397780)

The same post adds three details:

- Tesla says it has run a near-pixel-realistic world model for synthetic data since last year. That is the company's qualitative claim; pixelwise error, scene coverage, onboard viability, and whether the car model was distilled from it all remain undisclosed.
- Onboard Reality View uses conditional MeanFlow fed by a recent window of Tesla Universal Vision Encoder (UVE) features. Those same features feed a roughly 3B-parameter driving action encoding model—the 3B count applies to the action encoder itself, separate from UVE, the full FSD stack, or active parameters per cycle.
- The video branch noises the previous generated clip and denoises it conditioned on new visual features, emitting an 8-frame, 36 fps clip at UI screen resolution. Pixel- versus latent-space noising, latent dimensions, denoising forward count, sparse or tiled attention, and per-region resolution budgets remain undisclosed.

MeanFlow learns average velocity over a time interval so generation can cross the interval in fewer steps. The [MeanFlow paper](https://arxiv.org/abs/2505.13447) explores few-step and even one-step setups, pointing to the algorithmic direction while leaving Tesla's actual step count undisclosed. Warm-starting from the preceding clip skips starting from pure noise every cycle, at the risk of carrying forward stale errors or suppressing newly visible objects. For evaluation, I would watch appearance latency after occlusion, rapid viewpoint shifts, and temporal smearing alongside still-frame sharpness.

### 3. 18 Hz, four cycles, eight frames, and 36 fps balance the same clock

![Original Reality View timeline showing shared UVE features, model branching and generation of eight frames]({{ '/assets/en/tesla-reality-timeline.svg' | relative_url }})

Figure. Drawn from the original post. At 18 Hz, one cycle lasts about 55.6 ms and four cycles span 222.2 ms. At 36 fps, frame spacing is about 27.8 ms, so eight playback slots also fill 222.2 ms (first-to-last timestamps span seven intervals). Deliver one non-overlapping clip every four cycles and play it once, and steady state lands right on 4.5 clips/s × 8 frames = 36 fps. The clock balances; whether the system waits for four frames before firing or scans out early frames before completion stays undisclosed. Four UVE cycles track feature cadence—diffusion denoising iterations are counted separately.

Between a camera capturing a new object and the screen showing it sit exposure and sensor sync, ISP, waiting for the next UVE update, whichever layer consumes conditioning, generation and queueing, compositing, and scanout. Because old context can keep playing smoothly at 36 fps, smoothness, content freshness, and event appearance latency belong in three separate buckets. Musk floated one optimization: interleaving newer UVE features across diffusion Transformer layers to shave roughly 35% off latency. That proposal lacks baseline definitions, percentiles, and shipped data; it targets the wait for the next clip's conditioning rather than cutting NPU FLOPs by 35%.

### 4. Hardware clues: SoC B, SRAM, and 28-step emulated Softmax

> “TRIP basically only handles 8-bit int and has to run softmax in emulation mode in 28 steps.”

TRIP runs almost exclusively 8-bit integer ops and emulates Softmax across 28 steps. [Musk's follow-up post](https://x.com/elonmusk/status/2124459444620628193)

The same reply says a small decoder moved into SRAM, Reality View uses half of one of the three TRIPs on SoC B, and AI5 targets roughly 12x current compute. Assuming three identical TRIPs, half of one is a nominal 1/6 slice of SoC B compute, leaving DRAM bandwidth allocation and SoC A separate. Putting the decoder in SRAM cuts external traffic on part of the critical path, though exact residency—full decoder, specific subgraphs, or byte count—remains undisclosed, and the 1B trunk stays in external memory.

Softmax needs row max, subtraction, exponentiation, reduction, and normalization—a poor match for INT8 matrix arrays. Without native hardware support, quant/dequant, table lookups or approximations, reductions, scratch buffers, and scheduling pull realized utilization down. "28 steps" refers strictly to the Softmax emulation path, independent of diffusion forwards, clock cycles, or standalone latency. At small batches with many tiles and repeated attention calls, reduction throughput and SRAM capacity can outweigh peak TOPS.

## 3. Onboard hardware: Which specs are documented?

| Platform | Public evidence | Modeling use and boundaries |
| --- | --- | --- |
| HW3 / AI3 | [Tesla Hot Chips 31](https://old.hotchips.org/hc31/HC31_2.3_Tesla_Hotchips_ppt_Final_0817.pdf): two 36.8 INT8 TOPS accelerators per SoC, 96×96 matrix array at 2 GHz, 32 MB SRAM per accelerator, 68 GB/s external bandwidth per SoC; roughly 72 W for the full FSD computer on the old stack. | 2019 historical anchor (2 ops per MAC). Dual SoCs carry independent memory for redundancy, so each task budgets against one side. Figures serve as reference only; AI4 arrays, clocks, SRAM, and power require separate sizing. |
| AI4 / HW4 | Musk places three TRIPs on SoC B, with half of one for visualization. Tesla's [2026 Q1 earnings call](https://ir.tesla.com/webcast-2026-04-22) describes current AI4 as 16 GB per side. [Pages 10–12 of a hardware teardown](https://www.ruhrsec.de/downloads/slides/Glitching-AP4-A-Technical-Deep-Dive-Into-Teslas-Autopilot-Computer-Niclas-Kuehnapfel-RuhrSec.pdf#page=12) show local memory per SoC on the examined board, reporting 16 GB GDDR6 per side and three TRIPs around 2.2 GHz. The [Model Y service manual](https://service.tesla.com/docs/ModelY/ServiceManual/en-us/GUID-A6DACB8D-B011-4A65-BBC8-71E0EBF55DE7.html) confirms liquid cooling for that computer version. | Teardown notes reflect the inspected board; fleet-wide BOM and array dimensions stay undisclosed. Budget capacity per 16 GB side after reservations and co-tenants. Official sustained INT8 TOPS per TRIP, visualization DRAM bandwidth, and thermal headroom remain unavailable, so the budget below uses a sensitivity sweep. |
| AI4.5 / AI5 | Musk mentions [AI4.5 moving to LPDDR5X](https://x.com/elonmusk/status/2124585347929767967) and [weighs 24 GB trade-offs](https://x.com/elonmusk/status/2124631858340049214). [Page 10 of Tesla's Q4 2025 materials](https://assets-ir.tesla.com/tesla-contents/IR/TSLA-Q4-2025-Update.pdf#page=10) lists AI5 targets vs. AI4: 10× raw compute, 9× memory capacity, hardened block quantization/Softmax, and a 50× combined target; Musk later cited ~12× compute. | Design targets and proposals from separate dates awaiting production-board measurements; the 24 GB post omits config details, and capacity says little about bandwidth. Each multiplier carries its own basis—keep them unmultiplied, separate from Reality View latency, and separate from upgrade promises for existing cars. |

The core constraint is straightforward: visualization lives inside SoC B's spare headroom while competing with driving, codecs, and graphics for arithmetic units, memory, interconnect, and thermal budget. Rule one in engineering is simple—visualization yields first so driving deadlines hold.

## 4. Beyond 1B parameters: Back-solving compute, memory, and latency

### 4.1 Compute: Compress 1080p into a handful of spatiotemporal positions first

Count a multiply-add in dense linear layers as 2 operations. Let P be their parameter count, N the effective positions entering those layers per forward (across the whole clip), and K the equivalent full forwards per clip. For an order-of-magnitude check:

`Leading linear OP/clip ≈ 2 × P × N × K`

A tighter accounting sums per layer, `2 Σ(P_l × N_l × K_l)`, booking attention `QK^T` and `AV`, Softmax, activations, layout rearrangements, scheduling, and the decoder separately to avoid double-counting parameters. Full, nonsparse dense self-attention with total channel width d adds roughly `4N²d` dot-product ops per layer; windowed, block-sparse, or bounded cross-attention trims that term. Setting P=1B conservatively prices the linear trunk at the disclosed parameter scale.

Let R TOPS be the assumed rating of one full TRIP and η its sustained realization. If every clip gets the full 4/18 seconds and holds half a TRIP throughout:

`Budget in TOp/clip = 0.5 × R × η × (4/18)`

Here is a sensitivity sweep across assumed R inputs to map the boundaries, using η=45% and setting aside 25% for decoding and extra attention so the rest funds the linear trunk.

| Assumed full TRIP rating R | Effective half TRIP at thermal steady state | Total budget per clip | Linear budget after 25% reserve | Approximate N×K cap at P=1B |
| ---: | ---: | ---: | ---: | ---: |
| 30 TOPS | 6.75 TOPS | 1.50 TOp | 1.13 TOp | 563 |
| 50 TOPS | 11.25 TOPS | 2.50 TOp | 1.88 TOp | 938 |
| 70 TOPS | 15.75 TOPS | 3.50 TOp | 2.63 TOp | 1,313 |

Take the middle row: N=256, K=2 needs 1.024 TOp/clip (~4.61 TOPS sustained), leaving room for other operators. N=256, K=4 climbs to 2.048 TOp/clip and blows past the 1.88 TOp linear budget. Trim to N=192, K=4 and it drops to 1.536 TOp/clip, fitting back inside the paper envelope. Those N and K pairs narrow down what to benchmark on real silicon. Tough scenes, poor INT8 utilization, repeated weight reloads, or bandwidth contention with driving can still break a paper fit under thermal steady state.

Now test a counterexample: patch an illustrative 1920×1080 frame at 16×16. After padding that gives 120×68=8,160 positions per frame, or 65,280 positions across eight frames. Run all of them through a dense 1B trunk and a single linear forward costs ~130.6 TOp/clip—588 TOPS at 4.5 clips/s, before quadratic attention. Heavy latent compression, spatiotemporal tiling, or hierarchical resolution must happen up front; full screen resolution belongs only in the final decoder.

### 4.2 Memory and DRAM: Fitting weights is half the battle—reading them on time is the other

The ideal storage floor for 1B weights is ~1 GB in INT8 or ~2 GB in FP16. INT4 would halve that to ~0.5 GB, yet with no verified native INT4 path on AI4, compute budgets stay conservatively at INT8. Real footprints also include quantization scales, packing and padding, mixed-precision layers, activations, cross-clip state, queued requests, compiler workspace, and existing driving tasks. For the ~3B driving action model, all-INT8 storage starts at a 3 GB ideal floor. Both branches squeeze into SoC B's limited local memory rather than claiming an isolated 4 GB pool or borrowing idle DRAM from SoC A.

At a 1 GB effective weight working set for the 1B INT8 branch, 1, 2, or 4 DRAM reads per clip burn 4.5, 9, or 18 GB/s in weight traffic alone. Pack those reads into a 111 ms active window inside the 222 ms cycle and bandwidth demand doubles. Quantization, tiled fusion, and SRAM residency for the small decoder all cut off-chip traffic. Fitting 1 GB in DRAM differs sharply from pinning it in SRAM; conversely, residency, staged reuse, and smarter layouts can pull actual bytes read per clip below 1 GB.

Easy-to-miss traffic adds up too. Take an illustrative camera setup: eight streams of tightly packed 1080p30 RAW12 carry ~0.75 GB/s of active pixels, or ~1.49 GB/s unpacked to RGB8 (before alignment, ISP, repeated writes, and framebuffers). A full-screen read of 1080p RGBA8 at 36 fps runs ~0.30 GB/s; one read/write compositing pass takes ~0.60 GB/s (before extra passes and scanout). The real bandwidth hog is repeated off-chip writes of large features: a 40 MB intermediate tensor read and written eight times per group totals 0.64 GB/group, or ~11.5 GB/s at 18 Hz. Diagnose bottlenecks directly from measured DRAM transaction bytes.

A [Roofline check](https://escholarship.org/uc/item/5tz795vq) gives a clean lower bound. For work F, external bytes M, thermally sustained compute Q, and available bandwidth W, ideal overlap takes at least `max(F/Q, M/W)`; serial execution approaches their sum (before queueing and launch overhead). Plug in a 1.5 TOp, 2 GB clip with Q=11.25 TOPS and W=20 GB/s: compute takes 133 ms and memory takes 100 ms. Full overlap clears the 222 ms clip slot; pure serial hits ~233 ms and misses. Layered pipelining and overlap decide feasibility here.

### 4.3 Sizing the driving branch on its own

Running a rough dense-linear estimate on Musk's 3B model at one forward per 18 Hz cycle with 32, 64, or 256 effective positions yields ~3.46, 6.91, or 27.65 TOPS (excluding UVE, temporal fusion, action heads, and safety components). That spread highlights an order-of-magnitude gap between compressing into tens of UVE positions with shared history versus shoving every camera patch into a dense Transformer. Actual action-network frequency, position count, and per-cycle weight reads stay undisclosed; 18 Hz describes UVE feature cadence, separate from the steering control loop.

For a real-world anchor, look at [NVIDIA Alpamayo 2 Edge](https://developer.nvidia.com/blog/running-av-reasoning-models-within-onboard-compute-and-latency-limits/): a 2B reasoning backbone plus diffusion action expert running TensorRT/DFlash2 on DRIVE AGX Thor reports ~160–190 ms pixel-to-trajectory latency depending on reasoning effort. The team's [reproducible recipe](https://github.com/NVlabs/alpamayo-recipes/blob/main/recipes/alpamayo2edge_edgellm/README.md) also gives an example around 220 ms, showing how reasoning effort, sync, and timers move the number. It predicts trajectories rather than UI video on AI4, yet it underscores the rule: across billion-parameter models, output cadence, task, and latency never interchange. Another data point is [Fast-BEV++ v4](https://arxiv.org/html/2512.08237v4): figure 1 shows FP16 throughput on the same Orin X jumping from 16.6 to 64.5 FPS after changes including a compiler-friendly index/gather view transform. That measures detector throughput (distinct from live perception latency), and view selection carries redundancy trade-offs.

## 5. Which design would I pick?

| Approach | My take | What must be measured |
| --- | --- | --- |
| AI4: shared UVE + few positions, few-step clip + small decoder | Closest to what was disclosed and the first choice. Condition on existing features, schedule independently, and cap weight traffic, window length, and thermal power. Under overload, drop image quality, lower rate, or fall back to a clearly marked simplified view to protect driving deadlines. | With driving, cameras, UI, and logging all live, log separate P50/P95/P99 for display and driving; break out effective TOPS, off-chip R/W, Softmax, SRAM thrashing, and MTE/scheduler waits per layer. |
| Onboard hybrid: structured lanes/trajectories over a low-res generated background | Incremental option (Tesla's adoption is unconfirmed). Drive intent from validated sources and leave generated video as readable background to contain visual errors. | Display timestamps and invalid states; quantify fidelity across occlusion, rainy nights, high-speed turns, and sudden obstacles, keeping visual errors and missed objects strictly isolated from planning. |
| Stronger specialized silicon: wider latent space, shorter conditioning window | Wait for sustained compute, bandwidth, and hardened-op measurements before committing. Hardened ops, fusion, and local residency come first for Softmax or memory bottlenecks; scale positions or steps only once linear compute truly caps throughput. | Benchmark thermal steady-state ratios on identical models and loads instead of headline multipliers; track version consistency, stale-frame rate, fallback, and end-to-end deadlines. Keep the data-center high-fidelity model for synthetic data and offline evaluation. |

For acceptance testing, log exposure, UVE publish, which feature frames the model consumed, generation completion, and display scanout on one shared clock, then time tail latency to the first visible frame on real scene changes. Run thermal steady state, long continuous sequences, and scheduler congestion, reporting dropped clips and consecutive stale outputs separately. Measure end-to-end P99 directly instead of summing stage P99s. Pair 18 Hz conditioning and 36 fps rendering with *display FPS*, *age of the latest actual observation*, and *driving critical-path deadline attainment*—together they tell you whether the system works.

On thermal runs, separate average power from transient supply stress. [Why GPU and NPU current changes with workload]({{ '/en/2026/11/20/gpu-npu-workload-current-from-finfet/' | relative_url }}) uses input and load comparisons to show why both need dedicated measurements.

My take: the AI4 design hangs together because it reuses existing visual features, shrinks generator positions and equivalent forwards, and spreads four cycles of compute across one continuously playable clip. Roughly 1B parameters and 36 fps can coexist on paper; absolute TOPS, usable DRAM bandwidth, and end-to-end latency still have to be proven on hardware. In the next public test, two numbers matter most: P99 from a new object appearing to showing up on screen, and whether driving deadlines stay untouched under heavy load.
