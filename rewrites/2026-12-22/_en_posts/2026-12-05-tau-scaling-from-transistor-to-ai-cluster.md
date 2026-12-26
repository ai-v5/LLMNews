---
title: "Tao (τ) scaling: where is time actually saved from transistor to AI cluster?"
date: 2026-12-05T18:50:00+08:00
last_modified_at: "2026-12-22"
summary: "A section-by-section reading of LogicFolding, Unified Bus, and Hi-ONE, clarifying which engineering metrics the Kirin data, 100 ns latency, and 2035 roadmap actually track."
section: explainer
label: "Chip and system design"
tags: [Tau scaling, Chips, Packaging, Interconnect, AI systems]
demo: false
permalink: /en/2026/12/05/tau-scaling-from-transistor-to-ai-cluster/
translated_on: "2026-12-22"
source_sha256: "2f4835c19a99c90612e6de3a248d5a531b6db634093c17529d77d330833318c1"
sources:
  - title: "Version of record PDF (pp. 1–10)"
    url: "https://scis.scichina.com/en/2026/183401.pdf"
  - title: "Springer journal record and license"
    url: "https://link.springer.com/article/10.1007/s11432-026-5028-5"
  - title: "ChinaXiv versions and topic index"
    url: "https://chinaxiv.org/topic/frontier"
  - title: "September thermal follow-up (separate paper)"
    url: "https://arxiv.org/html/2609.04287v1"
  - title: "CloudMatrix384 §3.1 access latency"
    url: "https://arxiv.org/html/2506.12708v1"
  - title: "UB-Mesh topology paper"
    url: "https://arxiv.org/abs/2503.20377"
  - title: "Moore 1965 original"
    url: "https://download.intel.com/newsroom/2023/manufacturing/moores-law-electronics.pdf"
  - title: "Dennard et al. original"
    url: "https://doi.org/10.1109/JSSC.1974.1050511"
  - title: "Elmore delay analysis"
    url: "https://doi.org/10.1063/1.1697872"
  - title: "Amdahl original"
    url: "https://www-inst.eecs.berkeley.edu/~n252/paper/Amdahl.pdf"
  - title: "IEEE IRDS More Moore"
    url: "https://irds.ieee.org/images/files/pdf/2024/2024IRDS_MM.pdf"
  - title: "imec hybrid-bonding research"
    url: "https://www.imec-int.com/en/articles/wafer-wafer-hybrid-bonding-pushing-boundaries-400nm-interconnect-pitch"
  - title: "Roofline original"
    url: "https://escholarship.org/uc/item/5tz795vq"
  - title: "Google The Tail at Scale"
    url: "https://research.google/pubs/the-tail-at-scale/"
---

## Bottom line

The most useful move in Tao (τ) scaling is reframing chip progress from “how much further can the transistor shrink?” to “what is the workload actually waiting on?” Tingbo He’s journal paper supplies one silicon case study on a mature node. Kirin 2026 folds part of its logic onto two active tiers; the author reports nearly 13% higher peak P-core frequency. At a separate iso-performance operating point specified in the paper, power drops to 0.59 of the previous generation and average power density to 0.944. Peak frequency, iso-performance power, and average power density per unit area are three distinct numbers—read them separately.

The AI cluster section is where readers most easily cross wires. Its three headline figures live on different layers: roughly 100 ns tracks the latency of one specific remote-access path; roughly 500× marks the order-of-magnitude gap against a TCP/IP-class path; and more than 100× by 2035 describes hardware integration on the roadmap.

My take is straightforward: **τ is a practical cross-layer design method, one step short of a predictive law calibrated on public data.** To put it to a real test, I would hold the task, output quality, and power cap fixed, then measure end-to-end critical-path time, tail latency, and energy per useful unit of work. The [appendix](#paper-appendix) walks through the journal version in order, covering all eight sections, six figures, two tables, and the reference index.

> **Edition.** Tingbo He (Huawei), [journal PDF](https://scis.scichina.com/en/2026/183401.pdf), *Science China Information Sciences* 69(8), 183401:1–10, [DOI](https://link.springer.com/article/10.1007/s11432-026-5028-5). The journal classifies it as a Position Paper. [ChinaXiv v1](https://chinaxiv.org/abs/202605.00224v1) appeared on May 25, 2026 and [v2](https://chinaxiv.org/abs/202605.00224v2) on July 3; the journal version went online July 21 in the August issue. The [September thermal analysis](https://arxiv.org/abs/2609.04287) is a separate paper by the same author, and its figures are cited separately.

## 1. Turning τ into measurable metrics from transistor to training step
{: #what-tau-means}

Start with a single inverter. For a fixed voltage swing ΔV, the transistor has to move charge C·ΔV; less drive current means slower switching. First-order scaling gives t ≈ C·ΔV/I, or an effective RC. Real devices shift further with rising versus falling edges, temperature, supply voltage, and loading.

At the circuit level, the register-to-register critical path sets the usable clock. A setup budget packs clock-to-Q, combinational logic, interconnect, setup time, and clock uncertainty; hold timing is signed off separately. For a uniform, unrepeated distributed wire, simplified delay scales roughly as L² with length. Once you add buffers, branching, loading, and vertical vias, the exponent moves away from 2. Move up to chips and clusters and delays often run in parallel. Map the dependency graph first so you know what adds in series, what takes a maximum, what hides behind pipelining, and where P99 governs. [Elmore](https://doi.org/10.1063/1.1697872) · [Amdahl](https://www-inst.eecs.berkeley.edu/~n252/paper/Amdahl.pdf)

![Four levels of τ: switching, critical path, chip memory, and system synchronization]({{ '/assets/en/tau-critical-path.svg' | relative_url }})

| Level | What to measure | Common false proxy |
| --- | --- | --- |
| Device | Switching delay at fixed voltage, temperature, input slew, and load, split by rise and fall | Process node name |
| Circuit | Critical path at PVT corners, setup/hold margin, parasitic RC, and clock skew | One short wire delay standing in for the full path |
| Chip | Cache/HBM load–latency and bandwidth curves, pipeline behavior, and energy | Taking inverse GB/s as single-request latency without size and concurrency |
| System | Collective/microbatch critical paths, sync, queuing, retries, TTFT/TPOT, or time to quality | Raw link latency or peak bandwidth standing in for end-to-end runtime |

The paper writes τ = f(τdevice, τcircuit, τchip, τsystem) and τₙ₊₁ = τₙ / α, stopping at a conceptual frame: it leaves out a portable function f, a shared denominator, fitting error, and public predictive backtests. In practice, α works well for tracking generational change in one clearly defined metric. Inverse frequency 1/f is a clock period; under concurrency, inverse throughput typically sits far below single-request latency. Over the next decade, the author projects annual α factors of roughly 1.3 for mobile, 1.5 for autonomous driving, and up to 10 for AI token generation. Quick compounding exposes the gap: 10× over nine intervals yields 10⁹×, while 100× hardware integration from 2026 to 2035 averages roughly 1.67× per year. The two metrics measure entirely different KPIs, and the paper supplies no conversion between them.

Historical benchmarks deserve the same precision. Moore’s 1965 paper talked about minimum-cost complexity, estimating roughly yearly doubling at the time; roughly two years became the industry shorthand later. The eighteen-month phrasing in the introduction and the two-year phrasing in §2 reflect later retellings. Dennard set out constant-field scaling rules pairing device geometry with power density. Shrinking transistors still trims delay and raises density; τ scaling is useful as a reminder that engineers have levers across multiple layers beyond geometry. [Moore original](https://download.intel.com/newsroom/2023/manufacturing/moores-law-electronics.pdf) · [Dennard original](https://doi.org/10.1109/JSSC.1974.1050511) · [IEEE IRDS](https://irds.ieee.org/images/files/pdf/2024/2024IRDS_MM.pdf)

## 2. Why LogicFolding requires cross-layer accounting
{: #logic-folding}

LogicFolding splits selected long horizontal wires into shorter horizontal segments plus a short vertical link. Rather than lifting whole IP blocks onto another die, it routes registers, combinational logic, and caches across tiers at finer granularity. If bonding pitch gets too coarse, fanout around the vertical ports eats back the RC savings. The paper defines gear ratio = hybrid-bond pitch / top-metal pitch. Plugging in 1.5 µm and 720 nm yields about 2.08—an order-of-magnitude example rather than a uniform spec across the entire die. Pushing gear ratio below roughly 3, ideally near 1, still leaves routing congestion, yield, and rework costs on the bill.

Check the math in an ideal unrepeated L² model: shrinking wire length to 0.7× cuts the wire term to 0.49×. Add vertical crossing and detour overhead equal to 0.6× the original wire delay, and total delay rises to 1.09×—slower than before. Sign-off has to walk through bonds/TSVs, drivers, clock trees, PVT corners, reliability, and whether the critical path migrates onto another branch. On process flow, the paper separates sequential monolithic 3D from wafer-to-wafer hybrid bonding: the former promises finer granularity, while upper-layer thermal budgets threaten lower-tier devices; the Kirin case uses the latter. [IRDS](https://irds.ieee.org/images/files/pdf/2024/2024IRDS_MM.pdf) and [imec’s 400 nm demo](https://www.imec-int.com/en/articles/wafer-wafer-hybrid-bonding-pushing-boundaries-400nm-interconnect-pitch) provide research context; production volume and yield require separate evaluation.

![Illustrative comparison of a long planar path and a shorter two-tier hybrid-bonded path]({{ '/assets/en/tau-folding-layout.svg' | relative_url }})

| Paper figure | Recalculation and reading boundary |
| --- | --- |
| 155 → 238 MTr/mm²; abstract says +55% | Direct recalculation from the two rounded integers gives +53.55%. The paper reports density via CPP, cell height, and 68% area utilization with unrounded decimals undisclosed; both figures are kept here as stated. |
| Peak P-core 2.75 → 3.1 GHz | +12.73% frequency, −11.29% cycle time. Keep this peak-clock pair separate from Table 1’s 2.75 → 2.5 GHz iso-performance point; raw IPC, workload, and attribution data are undisclosed. |
| Iso-performance power 1 → 0.59 | −41% power. At equal performance and measurement boundaries, perf/W is 1/0.59 ≈ 1.695× (often misread as +41%). |
| Iso-performance area 1 → 0.625; density 1 → 0.944 | 0.59/0.625 = 0.944, a 5.6% drop in average power density across the block; local hotspot junction temperatures require dedicated thermal modeling and measurement. |
| Iso-performance 1.1 → 0.9 V, 2.75 → 2.5 GHz | Holding activity factor and capacitance constant gives a dynamic V²·f ratio of roughly 0.609. Useful intuition, though folding itself shifts capacitance, activity, and leakage. |

Thermals sharpen the trade-off. [Figs. 1–2 of the author’s September thermal analysis](https://arxiv.org/html/2609.04287v1) include both strong wins and a counterexample. At equal 29 TOPS, an NPU drops frequency 63%, voltage from 0.85 to 0.55 V, power 66%, and average power density 73%; in one GPU rendering scene at equal 61 FPS, voltage drops 200 mV and power 58%. By contrast, a first-generation folded DSP cuts power 25% and area 40% at equal performance, yet average power density climbs 24%; turbo bursts also exceed planar power density. Averages hide hotspots, so you have to inspect interlayer thermal coupling, steady-state versus transient loads, and cooling together. “Near 100%” under the paper’s smart-redundancy metric describes a repair-adjusted local figure; full stacked known-good-die yield needs its own tracking.

## 3. AI stack: what semantics, optics, and packaging each change
{: #ai-fabric}

1. **Unified Bus changes the access path.** Native load/store, messages, and uRPC bypass software stacks, protocol conversions, DMA staging, and redundant handshakes. Comparing 50 µs against 100 ns indeed lands at 500×. Now put that next to the same vendor’s [CloudMatrix384 §3.1 Table 1](https://arxiv.org/html/2506.12708v1): 512 B/die NPU↔NPU reads take 1.2 µs intra-node and 1.9 µs inter-node; writes take 1.3 µs and 2.1 µs. That ~100 ns targets a specific low-level primitive, whereas software-visible cross-node accesses land in the microsecond range. For a fair UB benchmark, I would pit it against tuned RoCE/RDMA with matched read/write semantics, topology, message size, load, congestion, and tail metrics rather than a generic TCP baseline. [UB-Mesh topology](https://arxiv.org/abs/2503.20377)
2. **Hi-ONE shortens high-bandwidth electrical traces.** It pulls electrical SerDes reach from roughly 100 cm down to 5 cm and stretches panel-to-panel reach from under 1 m to 100 m. At roughly 2×10⁸ m/s in fiber, 100 m of glass alone costs ~500 ns one way before either endpoint. An 8 Tb/s module converts nominally to about 1 TB/s; even treating all of it as payload, serializing 1 MiB takes ~1.05 µs. Dropping heavy DSP in favor of linear equalization, drivers, and TIAs shifts tolerance for higher bit error rates onto the protocol layer. Before deploying, I would ask for FEC/retry overhead, delivered payload bandwidth, tail latency, error detection coverage, bit/J, and field serviceability. Because directionality and Tx/Rx conventions are left unstated, ranking the module against per-GPU aggregate links from other vendors stays premature.
3. **3D Folding spreads I/O from the perimeter onto the surface.** On an idealized fixed-density die ringed by one row of fixed-pitch I/O, doubling side length quadruples area while only doubling edge ports; moving to a surface array lets ports scale 4× in principle. Practical 2.5D designs already employ multilayer redistribution, area-array power, and chiplets, making N and N² simplified bounds. A 3D surface stays crowded too—power delivery, signals, cooling, and redundancy all compete for the same footprint. Extra geometric ports still take substantial engineering to convert into higher bisection bandwidth, HBM capacity, thermal headroom, and yield.

### From microbenchmarks to training and serving

Model a single message as fixed overhead + useful bytes/effective bandwidth + propagation + queuing + sync/retry, avoiding double-counting endpoints or transit if already folded into the intercept. Across a whole job, runtime tracks the exposed critical path and the slowest rank. Take an illustrative 40 ms MoE step where 8 ms (20%) is both exposed and eligible for acceleration: even a 500× speedup on that slice drops the step from 40 ms to 32.016 ms, or ~1.249× overall. Shrink the affected slice to 5% and the ceiling falls to ~1.053×.

Message size shifts the lever just as sharply. Hold effective bandwidth at 200 GB/s and cut launch overhead from 5 µs to 1 µs: 4 KiB transfers speed up ~4.92×, 1 MiB ~1.64×, and 64 MiB just ~1.012×. Low latency helps small-message decode synchronization; large EP/CP transfers still demand bandwidth, and raw bandwidth alone never hides frequent small-packet launch delays. Both sets are back-of-the-envelope examples separate from UB or Hi-ONE measurements.

| Acceptance test | Hold fixed | Recommended report |
| --- | --- | --- |
| EP all-to-all | Expert count, TopK, bytes/rank, routing distribution, EP domain, precision, concurrency | Dispatch and Combine separately; P50/P99, bisection bandwidth, slowest rank, compute–comm overlap |
| CP/H-FSDP training | Sequence distribution, parallel split, recompute/checkpointing, recovery setup | KV/weight sync time, stalls, useful training tokens, time to quality/kWh |
| Disaggregated PD serving | Model, precision, concurrency, context/output lengths, matched SLO | KV submit-to-consumable time, TTFT/TPOT tails, SLO goodput, emitted tokens/J |
| 2.5D vs 3D | Identical function and workload; iso-performance, iso-power, and fixed package budget runs | B/FLOP, bit/J, hotspots/PDN margin, yield, maintenance cost, cost per qualified throughput |

Backside power delivery, hybrid bonding, and co-packaged optics belong to the industry’s shared toolkit. Evaluating this roadmap comes down to whether combining them across layers yields repeatable system gains. In practice, I would start with [Roofline](https://escholarship.org/uc/item/5tz795vq) to separate compute from bandwidth limits, then apply [The Tail at Scale](https://research.google/pubs/the-tail-at-scale/) to squeeze synchronization tails. Turning τ into a predictive law starts with stating workloads, measurement boundaries, denominators, and uncertainty upfront, followed by independent validation across generations.

## Appendix: a section-by-section reading of the journal paper
{: #paper-appendix}

Below is a section-by-section log of the paper’s technical claims, explicit numbers, and measurement conditions; figures printed inside graphics were checked visually against the PDF. Page numbers follow the article pagination (Figure 1 is on page 3). “Measured” refers to measurements reported by the author; roadmaps, judgments, and schematics are labeled as such. Reference numbers, volumes, pages, and venues sit in the [download table](#download), and figure links point directly to the original PDF.

### Abstract and metadata, page 1

Author Tingbo He, Huawei Technologies Co., Ltd. (Shenzhen 518129). Classified as a Position Paper. Received May 25, revised June 18, accepted July 1, and published online July 21, 2026 in volume 69, issue 8 (August), article 183401:1–10, DOI 10.1007/s11432-026-5028-5. The abstract summarizes roughly six decades of Moore-era scaling, notes leading-edge single-die design budgets above $1 billion and flattening or stalled cost-per-transistor drops, and proposes a time target spanning 12 orders of magnitude from devices to data centers. Two anchors support the pitch: a fixed-node mobile SoC (+55% density, −41% iso-performance power) and an AI stack of UB, Hi-ONE, and 3D Folding projected at >100× hardware integration by 2035. The author positions this as the first shared full-stack optimization target since Dennard.

### §1. Introduction, page 1

Opening from the mid-1960s and an ~18-month industry cadence, the paper argues that pure geometric shrinking beyond 7 nm brings weaker returns under lithography, EUV depreciation, transistor-cost, and tool-access pressures. Over about six years studying mobile SoCs, AI accelerators, interconnects, and packaging, the team advocates pivoting the next decade’s primary goal from geometry to time—spanning picosecond transistor switching to second-scale data-center workloads. The engineering backdrop draws on 381 production chips shipped between May 2020 and May 2026, reflecting the breadth of the product portfolio.

### §2. Limits of geometric scaling, pages 1–2

This section links Moore’s 1965 observation (cited here as roughly two-year density doubling) and Dennard constant-field scaling roughly a decade later into nearly five decades of performance/W and performance/dollar gains. It splits the slowdown into two stages: voltage stopped scaling proportionally around 2005, ushering in dark silicon; FinFET and GAA extended geometry, yet past 7 nm velocity saturation shifted intrinsic delay versus channel length from roughly quadratic to linear, local interconnect RC gained share, and EUV/mask/rule costs pushed 2 nm design budgets past $1 billion (author’s judgment). Unit transistor cost may no longer decline each node. Tool restrictions forced Huawei into this wall earlier, prompting the six-year lookback. The underlying shift is a reordering of where scaling gains come from.

### §3. Time as the shared objective, pages 2–3

The paper sets out four layers: transistor switching (mobility, strain, high-κ/metal gate, GAA, and local R/C, with parasitics said to exceed intrinsic transit time several-fold); circuit (low-resistance conductors, low-κ dielectrics, wire length); chip (architecture, pipeline, memory, and NoC); and system (topology, protocol, synchronization). Each layer folds in the layers below alongside its own organization and communication overhead. Equations read τ=f(τtransistor, τcircuit, τchip, τsystem) and τₙ₊₁=τₙ/α across adjacent generations n and n+1. Projected annual α targets over the next decade are roughly 1.3 (mobile), 1.5 (autonomous driving), and up to 10 (AI token generation)—the first two bound by power/thermals and real-time safety, the third pulled by the economics of throughput. The section advocates translating frequency, latency, bandwidth, and throughput into one time budget after fixing each workload.

[Figure 1](https://scis.scichina.com/en/2026/183401.pdf#page=3): schematic of the four layers. Vertical ticks span nm, µm, mm, m, and km grouped into nm, µm–cm, and m–km; horizontal bands mark ps–ns, ns–µs, µs–ms, and ms–s, covering roughly 12 orders of magnitude on each axis as an order-of-magnitude map.

### §4. LogicFolding mobile proof point, pages 3–6

- **Constraint and Definition 1.** A smartphone SoC operates inside a few-watt handheld thermal envelope with no thousand-node fabric to hide slow links. Since 2020 the focus shifted to fixed-node generational gains. LogicFolding partitions digital, analog, and memory circuits across stacked active tiers to co-optimize PPA. Register-to-combinational critical paths can span two tiers today and more later, trimming RC and clock skew while lifting clock frequency. The paper describes cell-level co-placement at fine bonding pitch as “continuous,” contrasted with earlier coarse discrete macro partitioning.
- **Process window.** Gear ratio below ~3; top-metal pitch ~720 nm; hybrid bonding <2 µm, ideally near a ratio of 1; overlay <0.5 µm; through-silicon via (TSV) CD and keep-out zone (KOZ) <1.5 µm, pitch <6 µm. A highlight box cites <100 ppm failure rate, 99.9% repair rate, and ~100% yield under smart redundancy (whole-wafer/package denominators are omitted). Sequential 3D offers finer theoretical granularity while constraining lower-tier thermal budgets; the current design relies on wafer-to-wafer hybrid bonding backed by years of supply-chain development.
- **Same mature node: 2025 Kirin 9030 Pro vs 2026 Kirin.** Density climbs 155→238 MTr/mm² via 2/(CPP×cell height) (contacted gate pitch CPP, standard-cell height) at 68% area utilization, framed as equivalent to ~3 years of prior geometric scaling. At ambient temperature and 1.1 V, peak P-core frequency rises nearly 13%; a two-tier high-speed NoC data path cuts footprint 55% with steadier power delivery; separate post-silicon deskew adds >5% SoC performance; SRAM frequency increases >40% with lower energy/bit (unquantified). On a representative two-tier core, clock buffers drop >50%, clock skew 25%, and wire length ~30%. Thermal-aware partitioning avoids folding high-power blocks and keeps hotspots separated. The highlight box lists P-core efficiency/frequency as “+41% / +13%”; Table 1 holds the exact power denominator.
- **Today and roadmap.** Current builds use 1.5 µm bonding, land TSVs one layer below top metal, fold selected critical paths, and reach 3.1 GHz on the P-core. Over the next decade, the author targets three, four, or more active tiers, lower-temperature bonding to loosen thermal budgets, and TSV landing at M6 to free >30% of upper routing tracks. Section 4 puts 400+ MTr/mm² and ≥4 GHz in a 2026–2035 window, while Figure 4 and §8 place the 400+ MTr/mm² density point at 2031. Cost viability is stated as the author’s judgment with no standalone cost table.

[Figure 2](https://scis.scichina.com/en/2026/183401.pdf#page=4): two-tier registers FF0–FF3, combinational blocks Comb/Comb1–3, and lower Cache, with red lines illustrating candidate cross-tier paths. [Figure 3](https://scis.scichina.com/en/2026/183401.pdf#page=5): (a) new Kirin SoC architecture schematic; (b) Layer 1 / Hybrid bonding / Layer 2 cross-section, with numeric dimensions given in the text.

**Table 1, page 5: iso-performance operating point (read separately from peak clocks)**

| Metric | Kirin 9030 Pro | Kirin 2026 |
| --- | ---: | ---: |
| Temperature, °C | 25 | 25 |
| Voltage, V | 1.1 | 0.9 |
| Frequency, GHz | 2.75 | 2.5 |
| Normalized power | 1 | 0.59 |
| Normalized area | 1 | 0.625 |
| Normalized average power density | 1 | 0.944 |

**Table 2 and Figure 4, page 6: complete frequency and density readouts.** In Table 2, “Silicon” marks returned silicon and “Pre-silicon” marks the design stage; 2030 and 2031 appear solely on the Figure 4 roadmap.

| Year | Table 2 model / architecture / stage | P-core GHz | Figure 4 density MTr/mm² |
| --- | --- | ---: | ---: |
| 2023 | Kirin 9000s / planar / mass product | 2.6 | 126 |
| 2024 | Kirin 9020 / planar / mass product | 2.65 | 126 |
| 2025 | Kirin 9030 Pro / planar / mass product | 2.75 | 155 |
| 2026 | Kirin 2026 / LogicFolding / silicon | 3.1 | 238 |
| 2027 | Kirin 2027 / LogicFolding / silicon | 3.39 | 252 |
| 2028 | Kirin 2028 / LogicFolding / pre-silicon | 3.71 | 266 |
| 2029 | Kirin 2029 / LogicFolding / pre-silicon | 4.0 | 277 |
| 2030 | Figure 4 only, roadmap | 4.3 | 292 |
| 2031 | Figure 4 only, roadmap | 5.0 | 400+ |

![Table 2 and Figure 4 redrawn by evidence status]({{ '/assets/en/tau-kirin-roadmap.svg' | relative_url }})

### §5. AI data-center overview, pages 5–6

The scope jumps from milliwatt mobile budgets to gigawatt clusters as AI scales from single chips to dozens, hundreds, thousands, and tens of thousands. The author puts aggregate compute growth over the past decade at roughly six orders of magnitude, citing >80% of cluster energy going to data movement and >70% of system cost to storage (refs. [25–27] back the importance of data movement; facility-level ledgers are omitted). The response spans three layers: interconnect semantics, near-package optics, and edge-to-surface packaging.

### §5.1. Unified Bus, pages 6–7

The baseline runs PCIe to a host, NVLink/proprietary fabrics inside the chassis, and Ethernet/InfiniBand across chassis plus software remote access—piling up protocol conversion, extra serialization, DMA buffering, and handshakes. UB proposes one peer-to-peer protocol inside and outside the chassis, handing software-driven transfers over to hardware-managed coherence. Comparing TCP/IP-class tens of microseconds with ~100 ns, the author describes a ~2-order-of-magnitude reduction, cites ~500× on the main communication axis, and pitches a rack-to-multi-rack System-as-One-Chip vision. Latency distributions across message sizes, distances, and topologies are omitted.

[Figure 5](https://scis.scichina.com/en/2026/183401.pdf#page=7): (a) Switch/OCS, CPU/NPU/GPU/MEM/DPU, UB and UBoE covering memory access, messages, uRPC, and pooling; (b) AIC/AIV issuing Store across UB Fabric to peer Load, mapped to L2 Cache and HBM. Measured latency numbers and coherence-domain caps are not annotated inside the figure.

### §5.2. Hi-ONE, page 7

The paper treats copper as workable at 400 Gb/s per chip and strained at multiple Tb/s per chip, where electrical SerDes reach, cabling, faceplate space, thermals, and power tighten. Each Hi-ONE module targets 8 Tb/s to match one AI chip’s UB bandwidth, cutting electrical SerDes reach from ~100 cm to 5 cm while expanding panel-to-panel reach from <1 m to 100 m for dense, gigawatt-class deployments. Heavy DSP is dropped in favor of linear equalization drivers and TIAs, letting the protocol tolerate looser bit error rates (BER). Numeric BER, power, thermal, FEC, and goodput figures remain unpublished. [Figure 6](https://scis.scichina.com/en/2026/183401.pdf#page=7) labels the module 8T and diagrams optical connector/fiber, silicon photonics chip, and integrated light source.

### §5.3. N² versus N, pages 7–8

In the ideal 2.5D model, a logic die of side N flanked by HBM/SerDes and regulators scales compute by area (N²) while perimeter-bound bandwidth, I/O, and current grow only as N. Moving backside power/integrated conversion, bonded high-speed memory, and near-package optics onto the surface aims to keep them scaling with N². Through roughly 2030, the paper lines up Ascend 910C (2025), 950 (2026), and follow-on 990 using chiplets, 2.5D, and microbump/standard-pitch hybrid bonding; around 2030, 990 introduces LogicFolding, setting 3D Folding as a core path toward 2035. The highlight box reiterates ~100 ns/~500×, 8 Tb/s, 100→5 cm, <1→100 m, N² vs N, and >100× hardware integration from 2026 to 2035 (how integration is calculated is not specified in the paper; the figure is a roadmap target).

### §6. Re-coupling logic and memory, page 8

Tracing back to standardized buses of the 8086 era, logic and memory evolved independently for decades. AI bandwidth, latency, power, and packaging limits now pull HBM, on-/near-die memory, and stacked SRAM back into close physical proximity. The author expects memory and packaging suppliers to gain leverage, leaving investment sharing and value capture across the next decade an open industry question. This section maps strategic direction rather than adding new cost-share numbers.

### §7. Open problems, pages 8–9

- **EDA:** shift from 2D block-by-block layout with separate area/power/timing optimization to 3D volumetric cell-level partitioning, cross-wafer path optimization, multiphysics analysis, and unified sign-off. The author cites preliminary internal results slated for disclosure in the coming months and flags open, native 3D toolchains as a decade-long investment priority.
- **Wafer variation:** lot-to-lot or node differences in Vth, drive current, and interconnect RC perturb clocking and hold, calling for redundancy, adaptive compensation, and cross-tier sign-off.
- **Vertical interconnect overhead:** every bond/TSV adds parasitic RC and KOZ consumes area. The paper states a qualitative inequality: τ_Benefit (effective silicon area, shorter wires) > τ_Penalty (vertical parasitic RC); engineering teams must translate area savings into time under equal load. The author notes select mobile critical paths and memory designs already clear this bar, with thresholds shifting by workload and pitch.
- **Energy:** running 10× faster at 10× power obeys the time frame while hitting grid and thermal ceilings. Companion moves include memory semantics, pJ/bit optimization on co-packaged optics, backside power, near/in-memory compute, and DVFS trading spare latency margin for energy.
- **Benchmarks:** scalar scores from Linpack, MLPerf, and SPEC struggle to pinpoint bottlenecks across layers; the paper suggests reporting a τ vector profile and per-layer headroom. In engineering practice, I would also track tails, communication overlap, output quality, and cost.

### §8. Six-year lookback and ten-year outlook, pages 9–10

The conclusion recaps 381 production chips from May 2020 through May 2026 across mobile, AI, automotive, industrial, and infrastructure lines. Density moves from 155 toward 400+ MTr/mm² by 2031; the chip side highlights fixed-node gains in frequency, density, and efficiency; on the system side the phrasing shifts to hundreds of µs → hundreds of ns (differing slightly from §5.1’s tens of µs → ~100 ns). Roadmap goals cite ≥4 GHz P-cores in 2029, >2× typical-use Kirin efficiency in 3–5 years, and >100× AI hardware integration by 2035. The author calls for heavier capital priority on packaging, memory, and fabric, expects organizations adopting this approach over the next 6–10 years to shape the following decade, and invites collaboration on tools, standards, benchmarks, physics, and economic models.

Acknowledgments credit six years of work by thousands of engineers and partners. The paper ships under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with third-party material credited separately. Thirty-two references span Moore/Dennard and IRDS, interconnects and stacking, training/serving systems, energy, and silicon photonics.

### Downloads
{: #download}

- [Figure 4 data and Table 2 status, CSV]({{ '/assets/tau-kirin-roadmap.csv' | relative_url }}): all 2023–2031 readings.
- [Bibliographic number index for all 32 references, CSV]({{ '/assets/tau-reference-index.csv' | relative_url }}): entries [1]–[32] listing first author/institution, year, volume/issue, page or article ID, conference edition, and arXiv ID where available; see [journal page 10](https://scis.scichina.com/en/2026/183401.pdf#page=10) for full titles and author lists.
- All three inline figures are editorial redraws based on paper data and this analysis.
