---
title: "Tesla FSD v15 Reality View: How can half an AI4 TRIP run a billion-parameter video generator in a car?"
date: 2026-11-23T19:23:00+08:00
last_modified_at: "2026-11-24"
layout: post
summary: "Musk's remarks on UVE, conditional MeanFlow, four-cycle scheduling and AI4's integer accelerator distinguish 36 fps from perception latency. Reproducible compute, memory and thermal budgets help assess feasibility on board."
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
permalink: /en/2026/11/23/tesla-fsd-v15-reality-view/v1/
translated_on: "2026-12-03"
source_sha256: be932778aa4e97874e6816a42fec7842d73069ae541c1007fb15ecb8fdc219df
lang: en
version_of: /en/2026/11/23/tesla-fsd-v15-reality-view/
alternate: /2026/11/23/tesla-fsd-v15-reality-view/v1/
---

**Tesla's car reuses the driving branch's visual features for video generation.** In Musk's description, a separate diffusion model with approximately one billion parameters branches off those features and generates the cabin display. Every four 18 Hz cycles it produces an eight-frame clip played at 36 fps. The arithmetic fits. **36 fps describes playback. It establishes neither fresh perception at 36 Hz nor 27.8 ms end-to-end latency.** The car avoids running another full world model from raw camera input.

This article checks the release and Musk's statements, then estimates compute, memory and latency on paper. Architectural assumptions are ours. The estimates are separate from AI4 measurements.

## 1. What shipped?

[Tesla's official announcement](https://x.com/Tesla/status/2124222447855743019) on November 21 local time in the Americas (19:24 UTC, November 22 at 03:24 Beijing time) announced the start of the FSD v15 rollout with a Reality View demo. The continuous generated view, which can be seen from a virtual camera, replaces a representation built from discrete lane lines, cars and other graphical elements. It can show driving intent. In [another post](https://x.com/elonmusk/status/2124238164512714925), Musk compared turn prompts to floating arrows in a game and said users could select a destination on the rendered image. How pixels map to constraints and how the planner handles unreachable targets remain undisclosed. Selection on the screen does not imply that the vehicle drives from generated pixels. The broad rollout date was [a plan at the time](https://x.com/elonmusk/status/2124042864891982292). Availability across all vehicles and regions was not established.

Tesla also claimed a 25-fold improvement in handling safety-critical situations with v15. The release supplied no independently reproducible sample composition, exposure mileage, event definition or comparison version. The claim cannot be converted into a 25-fold reduction in crash risk or attributed to Reality View. **Consumer FSD (Supervised) requires active driver supervision and does not make the vehicle autonomous.** [Tesla support](https://www.tesla.com/support/fsd)

## 2. What do Musk's four disclosures tell us?

The original X posts are linked below. If login is required, see the [public text mirror of the technical post](https://www.nitter.gq/elonmusk/status/2124458557525397780) and the [archived hardware reply](https://elonmuskarchive.org/posts/2124459444620628193). The excerpts and explanations cover individual points.

### 1. The in-car real-time path generates its base image without a conventional game engine

> “This is real-time AI video generation (no gaming engine!) using just half of one AI4 TRIP accelerator.”

Musk specifies half of one AI4 TRIP for real-time video generation. [Musk's November 21 post](https://x.com/elonmusk/status/2124270426402836626)

“Half” qualifies **one TRIP**. It gives neither half the AI4 SoC, half of a dual-SoC board nor a measured 50% average utilization. Generating the base image without traditional scene rendering still permits conventional compositing, arrows and an interaction layer. Sharing driving features also leaves the driving execution path independent of the render branch.

### 2. The data-center world model and in-car generator have different budgets

> “We fork off from these UVE features, then run a separate ~1B diffusion model.”

The video branch takes the UVE features and runs its own roughly billion-parameter diffusion model. [Musk's November 22 technical post](https://x.com/elonmusk/status/2124458557525397780)

The same post adds several details:

- Tesla says it has had a nearly pixel-realistic world model for synthetic data since last year. That is the publisher's characterization. It provided no pixelwise error, coverage or evidence of on-device execution, and did not describe a particular distillation process linking it to the vehicle model.
- In-car Reality View uses conditional **MeanFlow** with a recent sequence of Tesla Universal Vision Encoder (UVE) features. These also feed what Musk describes as a **roughly three-billion-parameter driving action encoding model**. That count does not describe UVE itself, the whole FSD stack or active parameters per driving cycle.
- The video branch adds noise to the previous generated clip and denoises it conditioned on new visual features. The output is a short clip of **8 frames, 36 fps, at UI screen resolution**. The post leaves open pixel-space versus latent-space noising, internal latent size, the number of distinct denoising forwards, sparse or tiled attention, and whether screen regions have different resolution budgets.

MeanFlow methods learn average velocity over a time interval in addition to the notion of instantaneous velocity, aiming to span the transformation in fewer generation steps. The [MeanFlow paper](https://arxiv.org/abs/2505.13447) studies few-step and even one-step generation. **The paper's one-step configuration cannot identify Tesla's implementation.** Warm-starting from the preceding clip avoids beginning each time from unstructured noise. It may also perpetuate a prior error or obscure a newly visible object. Measure appearance latency after occlusion, abrupt viewpoint changes and temporal trails as well as still-image realism.

### 3. The relationship between 18 Hz, four cycles, eight frames and 36 fps

![Original Reality View timeline showing shared UVE features, model branching and generation of eight frames]({{ '/assets/en/tesla-reality-timeline.svg' | relative_url }})

**Figure.** Based on the original post. At 18 Hz a cycle lasts about **55.6 ms** and four cycles last **222.2 ms**. At 36 fps, frame spacing is about **27.8 ms**. Eight playback slots cover **222.2 ms** (first-to-last timestamps span seven intervals). If a clip arrives every four cycles and each clip plays once without overlap, steady state gives about **4.5 clips/s × 8 frames = 36 frames/s**. This reconciles timing without establishing that the system waits to accumulate four input frames or that a particular frame can be displayed before generation finishes. Four UVE cycles do not entail four diffusion iterations.

From a camera seeing a new object to its appearance on screen, the path includes exposure and sensor synchronization, ISP, waiting for UVE updates, the layer at which the visual condition is consumed, generation and queueing, compositing and scanout. A screen can play old context at 36 fps. Report **smoothness, content freshness and event appearance latency** separately. Musk suggested interleaving newer UVE features at different diffusion Transformer layers for an expected latency reduction of about **35%**. This proposed change comes without a baseline definition, percentiles or deployment data. It might especially shorten the wait for new conditioning to take effect in the next clip. It implies no 35% reduction in NPU FLOPs.

### 4. The hardware clues: SoC B, SRAM and INT8 Softmax

> “TRIP basically only handles 8-bit int and has to run softmax in emulation mode in 28 steps.”

Musk describes an essentially integer-only 8-bit accelerator with a 28-step emulated Softmax path. [Musk's follow-up post](https://x.com/elonmusk/status/2124459444620628193)

The same reply says a small decoder has moved to SRAM, Reality View gets **half of one of the three TRIPs on SoC B**, and AI5 has about 12 times the current computing capacity. Even with three identical TRIPs, half of one is only **1/6** of the SoC's nominal compute. No corresponding DRAM bandwidth share or access to the other SoC follows. SRAM residency reduces external transfers for some critical weights or intermediates. The disclosure leaves open whether the full decoder, particular subgraphs or how many bytes reside there. It does not place the entire 1B model in SRAM.

Softmax uses a row maximum, subtraction, exponentiation, reduction and normalization. These primitives behave differently from INT8 matrix multiplication. Without suitable kernels or hardware, quantization and dequantization, table lookups or approximations, reductions, temporary transfers and scheduling can lower realized utilization. The “28 steps” describe **Softmax emulation**. They do not specify diffusion forwards, clock cycles or latency by themselves. At small batch sizes with many tiles and repeated attention calls, reduction performance and SRAM capacity may matter more than peak TOPS.

## 3. Which onboard resources have public specifications?

| Platform | Public evidence | Modeling use and limitations |
| --- | --- | --- |
| HW3 / AI3 | [Tesla Hot Chips 31](https://old.hotchips.org/hc31/HC31_2.3_Tesla_Hotchips_ppt_Final_0817.pdf) reports two 36.8 INT8 TOPS accelerators per SoC, 96×96 matrix arrays at 2 GHz, 32 MB SRAM per accelerator and 68 GB/s external bandwidth per SoC. The paper/presentation gives about 72 W for the whole FSD computer on the old stack. | A 2019 historical reference counting a multiply-add as 2 ops. The two SoCs have separate memories and provide redundancy. Their combined peak is unavailable as one task's budget. These figures do not specify AI4 arrays, frequency, SRAM or watts. |
| AI4 / HW4 | Musk specifies **three TRIPs on SoC B** and about half of one for visualization. Tesla's [2026 Q1 earnings call](https://ir.tesla.com/webcast-2026-04-22) describes current AI4 as having 16 GB per side. [Pages 10–12 of a hardware teardown](https://www.ruhrsec.de/downloads/slides/Glitching-AP4-A-Technical-Deep-Dive-Into-Teslas-Autopilot-Computer-Niclas-Kuehnapfel-RuhrSec.pdf#page=12) show local memory for each SoC on the board examined and report 16 GB GDDR6 per side and three TRIPs around 2.2 GHz. These observations leave model-specific bills of materials and undisclosed array dimensions open. The [Model Y service manual](https://service.tesla.com/docs/ModelY/ServiceManual/en-us/GUID-A6DACB8D-B011-4A65-BBC8-71E0EBF55DE7.html) confirms liquid cooling for that version of the vehicle computer. | Capacity depends on the individual side, reservations and other tasks. The board is not a unified 32 GB pool. No official **sustained INT8 TOPS per TRIP, DRAM bandwidth available to visualization or thermal headroom** was found for this budget. Whole-board TOPS rumors, total memory and teardown clocks do not establish schedulable resources. |
| AI4.5 / AI5 | Musk also said [AI4.5 uses LPDDR5X](https://x.com/elonmusk/status/2124585347929767967) and [discussed the trade-offs around 24 GB](https://x.com/elonmusk/status/2124631858340049214). [Page 10 of Tesla's official Q4 2025 materials](https://assets-ir.tesla.com/tesla-contents/IR/TSLA-Q4-2025-Update.pdf#page=10) lists AI5 targets versus AI4: 10× raw compute, 9× memory capacity, hardened quantization/Softmax blocks and a 50× combined target. Musk later described compute as about 12×. | These targets at different dates lack production-board measurements. The 24 GB post omits detailed configurations, and capacity does not determine bandwidth. There is no basis to multiply factors such as 10, 9 and 5 arbitrarily, apply 50× to Reality View latency or treat it as an upgrade commitment for existing vehicles. |

**Visualization runs within limited headroom on SoC B. Driving, codecs and graphics can share memory, interconnect and thermal budgets as well as arithmetic units.** An implementation should let visualization yield resources to preserve driving deadlines.

## 4. From parameters to operations: Count positions and forwards

### 4.1 Compute: Compressing a 1080p clip into a small number of spatiotemporal positions

For dense linear layers, count a multiply-add as two operations. Let **P** be their parameter count, **N** the effective positions entering these layers per forward across the entire clip, and **K** the equivalent full forwards per clip. For an order-of-magnitude estimate:

`Leading linear OP/clip ≈ 2 × P × N × K`

A more precise layerwise expression is `2 Σ(P_l × N_l × K_l)`. Include attention (QK^T) and (AV), Softmax, activations, rearrangements, scheduling and decoder work separately, avoiding double-counting parameters. Additional dot products for dense self-attention cost approximately **4N²d** operations per layer for full, nonsparse attention of total channel width d. Windows, block sparsity and bounded cross-attention change this term. P=1B conservatively treats the disclosed count as the scale of the linear work. Actual forwards need not use every parameter.

Let a whole TRIP be rated at **R TOPS**, with sustained realization **η**. Assume each clip gets the full 4/18 seconds and continuously holds half a TRIP:

`Budget in TOp/clip = 0.5 × R × η × (4/18)`

The following is a sensitivity analysis, **not an AI4 specification**. For example, use η=45% and reserve 25% for decoding, additional attention and other work. The rest goes to linear layers.

| Assumed R for one full TRIP | Effective half TRIP at thermal steady state | Total budget per clip | Linear budget after 25% reserve | Approximate N×K limit at P=1B |
| ---: | ---: | ---: | ---: | ---: |
| 30 TOPS | 6.75 TOPS | 1.50 TOp | 1.13 TOp | 563 |
| 50 TOPS | 11.25 TOPS | 2.50 TOp | 1.88 TOp | 938 |
| 70 TOPS | 15.75 TOPS | 3.50 TOp | 2.63 TOp | 1,313 |

In the middle case, **N=256, K=2** requires 1.024 TOp/clip or about 4.61 TOPS, leaving headroom for other operators. **N=256, K=4** needs 2.048 TOp/clip, over the illustrative linear budget. **N=192, K=4** needs 1.536 TOp/clip and fits on paper. These N and K values identify combinations worth measuring. They are not leaked model settings. Complex scenes, low realized INT8 performance, repeated weight reads or bandwidth contention with driving could still cause a missed hot-state deadline.

For a counterexample, tile an illustrative 1920×1080 frame into 16×16 patches. After padding this gives **120×68=8,160 positions/frame** and **65,280 positions** for eight frames. Passing all of them through a dense 1B backbone would need about **130.6 TOp/clip** for linear work alone in one forward, or **588 TOPS** at 4.5 clips/s, before quadratic attention. Feasible designs need strong latent compression, spatiotemporal tiling, hierarchical resolution or other workload reduction. **Decoding at screen resolution allows the backbone to work at a much lower resolution.**

### 4.2 Device and external memory: Fitting weights versus reading them in time

The ideal storage floor for 1B weights is **about 1 GB in INT8 or 2 GB in FP16**. INT4 storage would be about 0.5 GB, but a native AI4 INT4 path is unverified, so a compute doubling cannot be assumed. Actual use also includes quantization scales, packing and padding, mixed-precision layers, activations, cross-clip state, pending requests, compiler workspace and existing driving tasks. For the roughly 3B driving action model, all-INT8 storage would give only a **3 GB ideal lower bound**. Adding the two branches does not establish 4 GB as an independently accessible allocation. Idle memory on SoC A cannot simply be assigned to SoC B.

With a 1 GB effective weight working set in the 1B INT8 branch, **1, 2 or 4** average external reads per clip yield **4.5, 9 or 18 GB/s** in weight traffic alone. If reads take place within just 111 ms of the 222 ms interval, bandwidth during that window doubles. Quantization, tiled fusion and placing a critical small decoder in SRAM can reduce external traffic. Fitting 1 GB somewhere does not imply SRAM residency. Conversely, a 1 GB weight set need not require a 1 GB external read every clip. Residency, staged reuse and layout change traffic.

Other traffic is easy to miss. As an illustration, eight streams of tightly packed 1080p30 RAW12 carry about **0.75 GB/s** of active pixels or **1.49 GB/s** expanded to RGB8, excluding alignment, ISP, repeated writes and framebuffers. This is not Tesla's camera configuration. A full-screen read of 1080p RGBA8 at 36 fps costs about **0.30 GB/s**, with a single read/write compositing pass at **0.60 GB/s** before extra passes and scanout. **Repeated off-chip writes of large features** can dominate. Reading and writing a 40 MB intermediate eight times per group takes 0.64 GB/group, about 11.5 GB/s at 18 Hz. Measure DRAM transaction bytes directly rather than treating camera payload as total DRAM pressure. A [Roofline estimate](https://escholarship.org/uc/item/5tz795vq) gives a lower-bound screen: for work F, actual external bytes M, thermally sustained compute Q and available bandwidth W, perfect overlap still needs at least max(F/Q, M/W). Without overlap the times approximately add before queueing and launch. A 1.5 TOp, 2 GB clip at Q=11.25 TOPS and W=20 GB/s needs 133 and 100 ms respectively. Ideal overlap fits, but serial execution takes about 233 ms and exceeds 222 ms. Layered pipelines and overlap may therefore determine feasibility.

### 4.3 Assessing the driving branch separately

For a rough dense-linear approximation of Musk's 3B model, assume one forward per 18 Hz cycle and 32, 64 or 256 effective positions. The leading linear term would require about **3.46, 6.91 or 27.65 TOPS**, excluding UVE, temporal fusion, action heads and safety-related components. A control branch using UVE to compress to tens of positions and sharing historical state can differ by an order of magnitude from a dense Transformer reprocessing patches from every camera. The post omits actual action network frequency, input positions and per-cycle weight reads. **UVE at 18 Hz does not determine steering control loop frequency.**

A real comparison point is [NVIDIA Alpamayo 2 Edge](https://developer.nvidia.com/blog/running-av-reasoning-models-within-onboard-compute-and-latency-limits/), a 2B reasoning backbone with a diffusion action expert. For a TensorRT/DFlash2 recipe on DRIVE AGX Thor, the vendor reports about **160–190 ms** from pixels to trajectory inference, depending on reasoning effort. The team's [reproducible recipe](https://github.com/NVlabs/alpamayo-recipes/blob/main/recipes/alpamayo2edge_edgellm/README.md) also gives an example around 220 ms, showing the influence of reasoning, synchronization and timer setup. It outputs trajectories, separate from UI generation or an AI4 benchmark. Even among billion-parameter models, **output cadence, task and actual latency** cannot substitute for one another. [Fast-BEV++ v4](https://arxiv.org/html/2512.08237v4) provides another reference: figure 1 reports model throughput from **16.6 to 64.5 FPS** on the same Orin X at FP16, with changes including a compiler-friendly indexing/aggregation path for view transformation. That measures detector throughput, distinct from live perception latency. View selection also trades off redundancy.

## 5. Which implementation would make sense?

| Approach | Assessment | What to verify |
| --- | --- | --- |
| **AI4: shared UVE, short clips with few positions and steps, small decoder** | Closest to the disclosed design and the first choice. Condition the visual branch on existing features, schedule it independently and bound weight traffic, window length and thermal power. Under overload, reduce visualization quality or frequency or fall back to a clearly identified simpler view while protecting driving deadlines. | With driving, cameras, UI and logging active, report separate P50/P95/P99 for the display and driving. Inspect effective TOPS, off-chip reads/writes, Softmax, SRAM swaps and MTE/scheduling waits layer by layer. |
| **Onboard hybrid: structured lanes/trajectories over a low-resolution generated background** | An incremental option. Show driving intent from validated sources and use generated imagery as a readable background to limit the impact of visual errors. Tesla's use of this design is unconfirmed. | Show timestamps and invalid states. Quantify fidelity under occlusions, rainy nights, high-speed turns and newly visible objects. Generated objects or erroneous disappearances must not influence actual planning. |
| **Stronger specialized hardware: widen the latent space and shorten the conditioning update window** | Decide when sustained compute, bandwidth and hardened operator figures are available. If Softmax or memory is limiting, prioritize hardened operators, fusion and local residency. Add positions or steps if linear compute is demonstrably limiting. | Measure thermal steady-state ratios on the same model and load rather than applying AI5 headline multipliers. Monitor version consistency, stale views, exception fallback and end-to-end deadlines. The data-center high-fidelity model remains better suited to synthetic data and offline evaluation. |

For acceptance, record **exposure, UVE feature publication, which frames' features the model consumed, generation completion and display time** on a common clock. Use real scene changes to measure tail latency to the first visible frame. Test thermal steady state, long continuous sequences and scheduler congestion, reporting dropped clips and consecutive stale outputs separately. Summing stage P99s cannot give end-to-end P99. With 18 Hz conditioning and 36 fps rendering, report *display FPS*, *age of the latest actual observation* and *driving critical-path deadline attainment*. Together these determine usability.

Thermal testing can also separate average power from short-term supply stress. [Why GPU and NPU current changes with workload]({{ '/en/2026/11/20/gpu-npu-workload-current-from-finfet/' | relative_url }}) uses input and workload comparisons to explain why each needs its own measurement.

**Assessment.** AI4 feasibility rests on **reusing visual features, reducing generator-backbone positions and equivalent forwards, and spreading four cycles of work across one continuously playable clip**. About 1B parameters and 36 fps can coexist. Public material supports the order of magnitude while leaving absolute TOPS, DRAM bandwidth and end-to-end latency unproven. The most informative next public tests would report **P99 from a new object's appearance to its display, and whether visualization displaces driving deadlines under heavy load**.
