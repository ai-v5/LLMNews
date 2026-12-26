---
title: "Tao (τ) scaling: where is time actually saved from transistor to AI cluster?"
date: 2026-12-05T18:50:00+08:00
last_modified_at: '2026-12-26'
summary: "A section-by-section audit of LogicFolding, Unified Bus and Hi-ONE, separating Kirin measurements, the 100 ns claim, and the 2035 integration roadmap."
section: explainer
label: "Chip and system design"
tags: [Tau scaling, Chips, Packaging, Interconnect, AI systems]
demo: false
permalink: /en/2026/12/05/tau-scaling-from-transistor-to-ai-cluster/
translated_on: '2026-12-26'
source_sha256: 6852ec88b0ce156f44d49dbeae93aa7b6a73477a4c454c0054cbfcf3fdc451fb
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
editorial_version: v2
---


## Bottom line

**The useful move in Tao (τ) scaling is to ask what the workload is waiting for, not only whether the transistor can shrink.** Tingbo He's journal paper gives a silicon example at the same mature node. Kirin 2026 folds part of its logic onto two tiers. The author reports nearly 13% higher maximum P-core frequency; at the paper's separate matched-performance operating point, power is 0.59 of the previous generation and average power density is 0.944. Those are three different measurements.

The AI numbers are easier to misuse. **Approximately 100 ns is the author's reported latency for a particular remote-access path, not all cluster communication. Approximately 500× is an order-of-magnitude comparison with a TCP/IP-class path, not a training speedup. More than 100× by 2035 is a hardware-integration projection, not tokens per second.**

My assessment: **τ is a useful full-stack design method, not yet a universal predictive law calibrated with public data.** A test must hold work, quality, and power constraints fixed and measure critical-path time, tail latency, and energy per useful result. The [appendix](#paper-appendix) walks through the journal version in order, covering all eight sections, six figures, two tables, and the reference index.

> **Edition.** Tingbo He (Huawei), [journal PDF](https://scis.scichina.com/en/2026/183401.pdf), *Science China Information Sciences* 69(8), 183401:1–10, [DOI](https://link.springer.com/article/10.1007/s11432-026-5028-5). It is labeled a position paper rather than an independent audit. [ChinaXiv v1](https://chinaxiv.org/abs/202605.00224v1) is dated May 25, 2026, [v2](https://chinaxiv.org/abs/202605.00224v2) July 3, and the journal version appeared online July 21 in the August issue. The [September thermal follow-up](https://arxiv.org/abs/2609.04287) is a separate paper by the same author, not additional data in the journal article.

## 1. From transistor switching to a measurable training step

{: #what-tau-means}

An inverter must move charge C·ΔV for a voltage swing ΔV. First-order scaling gives t ≈ C·ΔV/I, or an effective RC. This is not a complete device model: rising and falling transitions, temperature, supply and loading change the result.

A circuit's register-to-register critical path, not just one device, sets the usable frequency. A setup budget includes clock-to-Q, logic, wire, setup, and clock uncertainty; hold is a separate check. The self-delay term of a simplified uniform, unrepeated distributed wire scales approximately as **L²**. Repeaters, branches, loads, and vertical links change that relationship. At chip and system levels, components do not all occur in series. The dependency graph determines what adds, what overlaps, what takes a maximum, and what needs a P99 measurement. [Elmore](https://doi.org/10.1063/1.1697872) · [Amdahl](https://www-inst.eecs.berkeley.edu/~n252/paper/Amdahl.pdf)

![Four levels of τ: switching, critical path, chip memory and system synchronization]({{ '/assets/en/tau-critical-path.svg' | relative_url }})

| Level | What to measure | What does not substitute |
| --- | --- | --- |
| Device | Switching under specified voltage, temperature, input transition and load, separately by direction | Node label |
| Circuit | Critical path, setup/hold margins, parasitic RC and skew at process/voltage/temperature corners | A single wire delay in place of a full path |
| Chip | Cache/HBM load–latency and bandwidth curves, pipeline behavior and energy | Inverse GB/s is not request latency without size and concurrency |
| System | Critical paths of a collective or microbatch, synchronization, queues, retries, TTFT/TPOT or time to quality | Raw link latency or peak bandwidth in place of the full workload |

The article writes **τ = f(τdevice, τcircuit, τchip, τsystem)** and **τₙ₊₁ = τₙ / α** without giving a transferable f, common denominator, uncertainty, or a public predictive test. α can characterize change in a defined metric; it is not a measured physical constant. Inverse frequency gives period, but inverse throughput under concurrency is generally not an individual request's latency. Over the next decade, the author projects annual α factors of roughly 1.3 for mobile, 1.5 for autonomous driving, and up to 10 for AI token generation. A 10× factor compounded across nine years would be 10⁹×; a 100× integration increase over nine intervals is about 1.67× a year. **They are different KPIs with no conversion supplied.**

Moore’s 1965 paper talked about minimum-cost complexity, estimating roughly yearly doubling at the time; roughly two years became the industry shorthand later. Neither the journal's eighteen-month introduction nor its two-year statement should be attributed verbatim to 1965. Dennard addressed constant-field scaling, not a guarantee of per-generation performance. Dimensions still matter; they are not the only lever. [Moore original](https://download.intel.com/newsroom/2023/manufacturing/moores-law-electronics.pdf) · [Dennard original](https://doi.org/10.1109/JSSC.1974.1050511) · [IEEE IRDS](https://irds.ieee.org/images/files/pdf/2024/2024IRDS_MM.pdf)

## 2. Why LogicFolding requires cross-layer accounting

{: #logic-folding}

LogicFolding splits selected long horizontal wires into shorter horizontal segments plus a short vertical link. The distinction is finer-grained placement of registers, combinational logic and memory, not merely moving a complete IP block to another die. Coarse vertical pitch requires extra fanout and can erase the RC saving. **Gear ratio = hybrid-bond pitch / top-metal pitch.** Dividing the paper's illustrative 1.5 µm and 720 nm gives about 2.08, not a definitive parameter for all interconnects in the product. The proposed threshold is below about 3, ideally near 1. Pitch parity does not remove routing, yield or rework costs.

In an ideal unrepeated L² model, reducing a wire to 0.7 of its length gives a wire term of 0.49 of the old delay. If the new crossing and routing add 0.6 of the original wire term, that path regresses. Sign off the bond/TSV, driving circuits, clock, PVT, reliability and any reassignment of the critical path. Sequential monolithic 3D offers finer theoretical granularity but can expose lower tiers to a difficult thermal budget; wafer-to-wafer hybrid bonding is the method used here. [IRDS](https://irds.ieee.org/images/files/pdf/2024/2024IRDS_MM.pdf) and [imec's 400 nm research demonstration](https://www.imec-int.com/en/articles/wafer-wafer-hybrid-bonding-pushing-boundaries-400nm-interconnect-pitch) are context, not comparable production yield or maturity.

![An illustrative long planar path and a shorter path crossing two bonded tiers]({{ '/assets/en/tau-folding-layout.svg' | relative_url }})

| Paper figure | Recalculation and boundary |
| --- | --- |
| 155 → 238 MTr/mm²; +55% in the abstract | Rounded inputs give **+53.55%**. Keep both rather than invent more precise inputs. The author supplies CPP/cell height and 68% area utilization, not sufficient data to infer total die transistor count. |
| Maximum P-core 2.75 → 3.1 GHz | +12.73% frequency and −11.29% period; not Table 1's **2.75 → 2.5 GHz iso-performance point**. The raw data to attribute IPC, workload or particular changes are not disclosed. |
| Iso-performance power 1 → 0.59 | −41% power. At genuinely equal performance and a matched measurement boundary, perf/W is **1/0.59 ≈ 1.695×**, not +41% perf/W. |
| Area 1 → 0.625; density 1 → 0.944 | 0.59/0.625=0.944, −5.6% **average** power density, not −5.6% in hotspot temperature. |
| At iso-performance, 1.1 → 0.9 V, 2.75 → 2.5 GHz | Fixed activity and capacitance would give a dynamic V²·f factor of about **0.609**. A teaching calculation, not a causal decomposition: folding changes capacitance, activity and leakage. |

The [same author's September follow-up, Figs. 1–2](https://arxiv.org/html/2609.04287v1), provides both a positive case and a counterexample. For equal **29 TOPS** the NPU is reported at −63% frequency, 0.85→0.55 V, −66% power and −73% average power density. At equal **61 FPS**, one GPU rendering workload drops 200 mV and 58% power. By contrast, a first-generation folded DSP cuts power 25% and area 40% at equal performance, yet average power density climbs 24%; turbo bursts also exceed planar power density. You need a thermal map, coupling between tiers, duty-cycle transients and matched cooling. Close to 100% under the paper's redundancy metric is not packaged-composite yield.

## 3. What do semantics, optics, and packaging each change?

{: #ai-fabric}

1. **Unified Bus changes the access path.** Native load/store, messages, and uRPC bypass software stacks, protocol conversions, DMA staging, and redundant handshakes. Tens of microseconds for TCP/IP-class access versus approximately 100 ns is roughly 500× if 50 µs is chosen as the baseline. The same vendor's [CloudMatrix384 §3.1 Table 1](https://arxiv.org/html/2506.12708v1) reports 512 B/die NPU↔NPU read at 1.2 µs within a node and 1.9 µs between nodes; writes are 1.3/2.1 µs. Different boundaries do not refute a specific 100 ns primitive, but they do rule out treating it as generic software-visible access latency. Compare with a tuned RDMA/RoCE path at matched semantics, topology, messages, congestion and tail metric, not an unoptimized TCP strawman. [UB-Mesh](https://arxiv.org/abs/2503.20377)
2. **Hi-ONE changes where high-bandwidth I/O is feasible.** The electrical SerDes path is about 100→5 cm; panel-to-panel reach is <1→100 m. At roughly 2×10⁸ m/s in fiber, 100 m of glass alone costs ~500 ns one way before either endpoint. 8 Tb/s corresponds to about 1 TB/s at the stated raw rate. Even at that payload rate, 1 MiB takes **about 1.05 µs** just to serialize. A linear driver/equalizer/TIA replaces heavy DSP, with a cross-layer trade for a more relaxed BER. Qualification still needs forward error correction (FEC)/replay, payload bandwidth, tail latency, detectable errors, bit/J, and serviceability. Direction and useful bandwidth are not specified well enough to rank this module against per-GPU aggregate links elsewhere.
3. **3D Folding changes edge-bound resources into surface-distributed ones.** At fixed compute density and one ring of fixed-pitch I/O, doubling the side length quadruples area but only doubles edge ports; an ideal surface array could support 4× ports. Real 2.5D already uses redistribution, area-array power and chiplets, so N and N² are not unconditional bounds. A real 3D surface is shared by power, signals, cooling and redundancy. Port count is not delivered bisection bandwidth and cannot replace HBM, thermal margin, or yield.

### From microbenchmarks to training and serving

A message model can start with fixed overhead + useful bytes/effective bandwidth + propagation + queues + synchronization/retry. Do not double count endpoints or propagation if included in the intercept. Across a whole job, runtime tracks the exposed critical path and the slowest rank. With an illustrative **40 ms MoE step**, if 8 ms (20%) is both exposed and accelerated 500×, the step becomes **32.016 ms, about 1.249×**. If the affected fraction is 5%, the maximum at that local speedup is about **1.053×**.

Holding effective bandwidth at 200 GB/s, lowering the intercept from 5→1 µs gives approximately **4.92× at 4 KiB**, **1.64× at 1 MiB**, and **1.012× at 64 MiB**. Fast small-message decode synchronization is not a remedy for large EP/CP transfers. High bandwidth does not remove a small-message launch bottleneck either. These are examples, not UB or Hi-ONE measurements.

| Acceptance test | Hold fixed | Report |
| --- | --- | --- |
| EP all-to-all | Expert count, TopK, per-rank bytes, routing distribution, EP domain, precision and concurrency | Dispatch/Combine separately; P50/P99, bisection, slowest rank, overlap |
| CP/H-FSDP training | Sequence distribution, parallel layout, recomputation, checkpoints and recovery | Exposed KV/weight sync, useful training tokens, time to quality and kWh |
| Disaggregated prefill/decode | Model, precision, concurrency, context/output lengths and identical SLO | KV time from submit to consumable, TTFT/TPOT tails, SLO goodput and emitted tokens/J |
| 2.5D vs 3D | Equal function/workload; iso-performance, iso-power and fixed package budget families | B/FLOP, bit/J, hotspots, PDN margin, yield, maintenance and cost per qualified throughput |

Backside power, hybrid bonding and package optics are not exclusive to this roadmap. Judge the cross-layer combination by repeatable gains. Use [Roofline](https://escholarship.org/uc/item/5tz795vq) to characterize compute/memory limits and [The Tail at Scale](https://research.google/pubs/the-tail-at-scale/) for tail synchronization. A predictive claim needs a declared workload, boundary and uncertainty, then an independent holdout across generations. The best local microbenchmark does not stand in for the entire system.

## Appendix: a section-by-section reading of the journal paper

{: #paper-appendix}

Numerical claims and their conditions are mapped below, including numbers printed only inside the figures. “Measured” means reported by the author, not independently replicated. Roadmap, argument and schematic are marked separately. Page numbers are the PDF's article pages. The [download](#download) includes bibliographic numbers separately from the technical data. The linked figures remain in the original PDF.

### Abstract and metadata, page 1

Author Tingbo He, Huawei Technologies Co., Ltd. (Shenzhen 518129). Position paper received May 25, revised June 18, accepted July 1, and online July 21, 2026. August issue, volume 69, issue 8, 183401:1–10, DOI 10.1007/s11432-026-5028-5. The abstract summarizes approximately **six decades** of geometric scaling, design budgets **above $1 billion** per leading-edge chip, and a flattening cost per transistor. It proposes a time target across **12 orders of magnitude**. Two anchors support the pitch: a fixed-node mobile SoC (+55% density, −41% iso-performance power) and an AI stack of UB, Hi-ONE, and 3D Folding projected at >100× hardware integration by 2035. The claim that this is the first such full-stack goal since Dennard is the author's position, not a demonstrated uniqueness result.

### §1. Introduction, page 1

The introduction uses the **mid-1960s** and **eighteen-month** industry cadence, then argues that pure shrinking beyond **7 nm** offers weaker returns under lithography, EUV depreciation, transistor-cost and tool-access constraints. Over about six years studying mobile SoCs, AI accelerators, interconnects, and packaging, the team advocates pivoting the next decade’s primary goal from geometry to time—spanning picosecond transistor switching to second-scale data-center workloads. It draws experience from **381 chips** put into volume production between **May 2020 and May 2026**. The portfolio count is not a count of controlled experiments.

### §2. Limits of geometric scaling, pages 1–2

The paper attributes roughly **two-year** density doubling to Moore's **1965** observation, then places Dennard constant-field scaling about **one decade later**, followed by **nearly five decades** of performance/W and performance/dollar improvements. Voltage failed to scale proportionally around **2005**, leading to dark silicon. FinFET and GAA extended geometry, but beyond **7 nm**, velocity saturation reduces the intrinsic delay relation from roughly quadratic to linear with length, local interconnect RC grows in importance, and rule/mask/EUV costs help push a **2 nm** leading-edge design budget past **$1 billion**, according to the paper. It argues that unit transistor cost can stop falling; Huawei's tool restriction made the pressure arrive earlier, in a lookback of **six years**. These are shifts in returns, not the cessation of every improvement at every node.

### §3. Time as the shared objective, pages 2–3

The paper sets out four layers: transistor switching (mobility, strain, high-κ/metal gate, GAA, and local R/C, with parasitics said to exceed intrinsic transit time several-fold); circuit (low-resistance conductors, low-κ dielectrics, wire length); chip (architecture, pipeline, memory, and NoC); and system (topology, protocol, synchronization). Each includes its lower layers plus its own organization and communication. The relations are **τ=f(τtransistor, τcircuit, τchip, τsystem)** and **τₙ₊₁=τₙ/α**, where n and n+1 denote adjacent generations. The author's annual projections for the next **decade** are about **1.3 mobile**, **1.5 autonomous driving**, and **up to 10 AI token generation**. Mobile is power/thermal constrained, driving is safety/latency constrained, and token throughput has direct economic value. The paper argues for one cross-layer language for frequency, latency, bandwidth and throughput.

[Figure 1](https://scis.scichina.com/en/2026/183401.pdf#page=3): four layers, spatial ticks nm/µm/mm/m/km and bands nm, µm–cm and m–km; temporal labels ps–ns, ns–µs, µs–ms and ms–s. The figure describes about **12 orders of magnitude** on each scale. It is schematic, not a fitted trend.

### §4. LogicFolding mobile proof point, pages 3–6

- **Constraint and Definition 1.** A smartphone SoC operates inside a few-watt handheld thermal envelope with no thousand-node fabric to hide slow links. After **2020**, it emphasizes improving across generations at a fixed node. LogicFolding partitions digital, analog, and memory circuits across stacked active tiers to co-optimize PPA. A critical path between registers can cross **two tiers**, eventually more. Shorter wires can reduce parasitics and clock skew. Fine pitch changes coarse discrete macro partitioning into joint cell-level optimization, called “continuous” by the author; it does not remove physical placement granularity.
- **Process window.** Gear ratio **below about 3**; top-metal pitch **about 720 nm**; hybrid bonding **<2 µm**, ideally a ratio near **1**; overlay **<0.5 µm**; through-silicon via (TSV) critical dimension/keep-out zone **<1.5 µm** and pitch **<6 µm**. The highlight states **<100 ppm** failure, **99.9%** repair, and approximately **100%** yield with smart redundancy. No denominator supports applying the last number to total package yield. Sequential 3D can be finer but faces thermal limits for underlying devices. Wafer-to-wafer hybrid bonding and multi-year ecosystem work enable the case.
- **Same mature node: 2025 Kirin 9030 Pro versus 2026 Kirin.** **155→238 MTr/mm²**, with **2/(CPP×cell height)** (CPP is contacted gate pitch, cell height is standard-cell height) and **68%** area utilization reported; the author compares the step to roughly **three years** of previous geometric scaling. Near **+13%** maximum P-core frequency at ambient and **1.1 V**. A two-tier high-speed NoC path saves **55%** footprint and is reported to improve power stability. Post-silicon deskew contributes **>5%** SoC performance separately. SRAM frequency rises **>40%** with energy/bit said to fall but not quantified. For a representative two-layer core, clock buffers fall **>50%**, clock skew **25%**, and wire length **about 30%**. Thermal-aware partitioning avoids folding high-power blocks and keeps hotspots separated. The highlight uses “+41% / +13%” for power-efficiency/frequency; Table 1 defines the actual power denominator.
- **Implementation versus roadmap.** **1.5 µm** bond pitch; TSV landing only **one level** below the top metal; selective folding; P-core **3.1 GHz**. Over the next decade, the author targets three, four, or more active tiers, lower-temperature bonding to loosen thermal budgets, and TSV landing at M6 to free >30% of upper routing tracks. Section 4 presents **2026–2035** as a roadmap window toward **400+ MTr/mm² and 4 GHz or more**; Figure 4 and §8 put the density endpoint in **2031**. Economic feasibility is asserted, not substantiated with an independently auditable cost table.

[Figure 2](https://scis.scichina.com/en/2026/183401.pdf#page=4): two layers, FF0–FF3, Comb/Comb1–3 and lower Cache. Lines show possible paths, not timings. [Figure 3](https://scis.scichina.com/en/2026/183401.pdf#page=5): (a) concept drawing, (b) Layer 1 / hybrid bond / Layer 2 cross-section, without a numerical scale beyond the accompanying text.

**Table 1, page 5. Matched performance, not maximum clocks.**

| Metric | Kirin 9030 Pro | Kirin 2026 |
| --- | ---: | ---: |
| Temperature, °C | 25 | 25 |
| Voltage, V | 1.1 | 0.9 |
| Frequency, GHz | 2.75 | 2.5 |
| Normalized power | 1 | 0.59 |
| Normalized area | 1 | 0.625 |
| Normalized average power density | 1 | 0.944 |

**Table 2 and Figure 4, page 6.** The table's “Silicon” is not proof of shipment; “Pre-silicon” is not a device measurement. The last two years only appear in the graph.

| Year | Table 2 SoC / architecture / state | P-core GHz | Figure 4 density MTr/mm² |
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

![Table 2 and Figure 4 redrawn with evidence status]({{ '/assets/en/tau-kirin-roadmap.svg' | relative_url }})

### §5. AI data-center overview, pages 5–6

The paper moves from milliwatt-class mobile language to gigawatt-class AI infrastructure, and from one chip to dozens, hundreds, thousands and tens of thousands. It claims aggregate compute grew about **six orders of magnitude in one decade**, large-cluster data movement uses **more than 80% of energy**, and storage accounts for **more than 70% of cost**. References 25–27 support the importance of data movement, not an auditable fleet-wide breakdown of those shares. Its three stacked responses are memory-semantic UB, near-package Hi-ONE and edge-to-surface 3D Folding.

### §5.1. Unified Bus, pages 6–7

The baseline is PCIe to a host, NVLink/proprietary fabrics in the chassis, Ethernet/InfiniBand between chassis, and a software remote-access layer. Transitions can add conversion, serialization, buffering and handshakes. UB instead proposes one peer-to-peer protocol across boundaries with native memory semantics and hardware-managed coherence for its stated use. The paper compares **tens of microseconds to around 100 ns**, characterizing this as roughly **two orders of magnitude** and also as **about 500×** for the main communication axis. Its rack-scale aim is System-as-One-Chip. It does not give a latency distribution for arbitrary sizes, distances and paths.

[Figure 5](https://scis.scichina.com/en/2026/183401.pdf#page=7): (a) Switch/OCS, CPU/NPU/GPU/MEM/DPU, UB/UBoE, memory access, message passing, uRPC and pooling; (b) AIC/AIV store, traversal of UB fabric, remote load, with L2 and HBM shown. No numerical path test or precise system-wide coherence domain is specified by the figure.

### §5.2. Hi-ONE, page 7

The paper considers copper workable at **400 Gb/s per chip** but physically difficult at **multiple Tb/s per chip**. It specifies **8 Tb/s per module**, said to match chip-level UB bandwidth, **about 100→5 cm** electrical SerDes reach, and **<1 m→100 m** panel reach, with an aim of dense gigawatt-class distributed facilities. Linear equalization, driver and TIA replace heavy DSP in the author’s design, and the protocol accepts more relaxed error conditions. No numeric BER, power, FEC or delivered-throughput data are supplied. [Figure 6](https://scis.scichina.com/en/2026/183401.pdf#page=7) labels the module **8T**, and shows the connector/fiber, silicon photonics chip, and integrated light source.

### §5.3. N² versus N, pages 7–8

The idealized die of side N has area-bound compute **N²** and perimeter-bound bandwidth, I/O and current **N**. Moving backside power/integrated conversion, bonded high-speed memory, and near-package optical I/O onto surfaces aims to make them scale as **N²** too. Through approximately **2030**, the paper places Ascend **910C (2025)**, **950 (2026)** and the subsequent **990** along a trajectory of chiplets, 2.5D, microbumps and standard-pitch hybrid bonding. It lists **around 2030** for introducing LogicFolding in **990**, then 3D Folding toward **2035**. The highlight repeats **~100 ns/~500×**, **8 Tb/s**, **100→5 cm**, **<1→100 m**, N² versus N, and **2026→2035 >100× hardware integration**. Integration is not defined as normalized useful throughput, and the schedule is a projection.

### §6. Re-coupling logic and memory, page 8

In the **8086** era standardized buses divided processors from memory. AI bandwidth, latency, power and packaging motivate integration again: HBM, hybrid bonding and stacked SRAM are examples. The author expects more influence for memory and packaging suppliers. Sharing investment and the gains over the next **decade** is an industrial problem still open; the section supplies no new cost-share figure.

### §7. Open problems, pages 8–9

- **EDA:** move from separately optimizing area/time/power in **2D** toward **3D** cell-level partitioning, volumetric placement, and cross-wafer multi-physics closure. Internal results are described as preliminary, with more planned in the following months. Native/open 3D tooling is called a priority for the **next decade**.
- **Variation:** lots/nodes may differ in Vth, drive and interconnect RC, affecting clocking and hold. The author recommends redundancy, adaptation and sign-off across layers.
- **Vertical interconnect overhead:** every bond/TSV adds parasitic RC and KOZ consumes area. The paper expresses **τ_Benefit (effective area, shorter wires) > τ_Penalty (vertical RC)**. A practical test has to convert area and timing gains into a common criterion. It says the threshold has been crossed for some mobile paths and memory, and is workload-/pitch-dependent.
- **Energy:** a node **10× faster at 10× power** can obey time scaling yet overrun its grid. The proposed companion measures include fabric overhead, package optics in pJ/bit, backside power, near/in-memory compute and DVFS trading timing headroom for energy.
- **Benchmarks:** Linpack, MLPerf and SPEC scalar results do not diagnose every layer; the proposal is to report a vector of τ values and headroom. This report adds the need to check tails, overlap, quality and cost.

### §8. Six-year lookback and ten-year outlook, pages 9–10

**May 2020 to May 2026, 381 production chips** spanning mobile, AI, cars, industry and infrastructure. Device/circuit density is characterized as **155 toward 400+ MTr/mm² by 2031**, and fixed-node P-core efficiency and frequency are presented as progress. The system wording here is **hundreds of µs to hundreds of ns**, not §5.1's tens of µs to around 100 ns. The author expects a **4 GHz or higher P-core by 2029**, **more than 2× typical-use Kirin efficiency in 3–5 years**, and **>100× AI hardware integration by 2035**. The author calls for heavier capital priority on packaging, memory, and fabric, expects organizations adopting this approach over the next 6–10 years to shape the following decade, and invites collaboration on tools, standards, benchmarks, physics, and economic models. These are roadmap judgments rather than observations to date.

The acknowledgments credit **six years** of work by thousands of engineers and ecosystem partners. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) applies, subject to third-party credits. The **32 references** cover Moore/Dennard/IRDS, wires and 3D integration, training/serving, energy and photonics. They are background, not independent confirmation of individual product numbers.

### Downloads

{: #download}

- [Figure 4 data and Table 2 status, CSV]({{ '/assets/tau-kirin-roadmap.csv' | relative_url }}): all 2023–2031 points.
- [Bibliographic number index for all 32 references, CSV]({{ '/assets/tau-reference-index.csv' | relative_url }}): reference number, first author/institution, year, volume/issue, pages/article ID, meeting edition and arXiv ID where supplied. See [journal page 10](https://scis.scichina.com/en/2026/183401.pdf#page=10) for full titles and author lists.
- All three inline figures are editorial redraws based on paper data and this analysis. Technical numbers and contexts are listed above; the original text and titles have not been reproduced verbatim.
