---
title: "From FinFETs to Thousand-Accelerator Clusters: Why GPU and NPU Current Changes with the Workload"
permalink: /en/2026/11/20/gpu-npu-workload-current-from-finfet/v1/
date: 2026-11-20T00:45:00+08:00
summary: "Starting with a CMOS inverter, a zero-versus-random GEMM experiment, training iterations, and inference measurements separate three questions: average power, energy per token, and power-delivery transients."
section: explainer
label: "Chips and systems lecture"
tags: ["GPU", "NPU", "FinFET", "Power consumption", "PDN", "Performance engineering"]
demo: false
sources:
  - title: "Intel: 22 nm Tri-Gate device principles"
    url: "https://www.intc.com/news-events/press-releases/detail/655/intel-reinvents-transistors-using-new-3-d-structure"
  - title: "MIT 6.012: CMOS inverters and dynamic power"
    url: "https://ocw.mit.edu/courses/6-012-microelectronic-devices-and-circuits-fall-2005/resources/lec14/"
  - title: "SC25: Attributing GPU energy to operations, memory traffic, and input data"
    url: "https://escholarship.org/uc/item/6189368s"
  - title: "ASPLOS 2024: Measuring cloud LLM training and inference power"
    url: "https://www.microsoft.com/en-us/research/wp-content/uploads/2024/03/GPU_Power_ASPLOS_24.pdf"
  - title: "SC24: Measurement limits of built-in GPU power sensors"
    url: "https://arxiv.org/html/2312.02741v3"
  - title: "HPCA 2026: Power oscillations and voltage droop in LLM workloads"
    url: "https://lca.ece.utexas.edu/pubs/jiang_hpca26.pdf"
  - title: "MindStudio: msMonitor collection documentation"
    url: "https://mindstudio-docs-master.readthedocs.io/zh-cn/latest/msmonitor-whl/docs/zh/advanced_features/monitor_feature/"
translated_on: "2026-12-03"
source_sha256: 0c17c1c86819d6004f5c68a15c0fa80a313b3dc48740c243d12d6e5623a19909
layout: post
lang: en
version_of: /en/2026/11/20/gpu-npu-workload-current-from-finfet/
alternate: /2026/11/20/gpu-npu-workload-current-from-finfet/v1/
---

Try this question first. On the same A100 running FP16 matrix multiplication, what happens to the power reading if the input changes from all zeros to random values? [Table 2 of the SC25 paper](https://escholarship.org/content/qt6189368s/qt6189368s_noSplash_8589457fdac04188de748390daac1128.pdf) reports **271 W rising to 400 W, while throughput falls from 291 to 263 TFLOP/s.**

GPU utilization is too coarse a starting point. Ask instead: **Which circuits did the instructions switch, how much did they switch, and how tightly was the activity concentrated in time?** Those questions lead to average power, energy efficiency, and power-delivery reliability.

## Lesson 1. The FinFET is a switch. The workload assigns it work

Picture a typical tri-gate FinFET as an upright silicon fin. Source and drain sit at the ends of the channel. Across an insulating dielectric, the gate controls the top and both sides of the fin. In an NMOS device, raising gate voltage relative to the source makes the channel more conductive. Charge mainly travels along the source–drain channel. **It need not pass through the gate insulator into the channel.** The gate itself has capacitance that the preceding circuit must charge and discharge. Three-sided control improves electrostatics, suppressing short-channel effects and improving the trade-off among conduction, leakage, and voltage at the design operating point. It does not specify the current for a GEMM. [Intel device description](https://www.intc.com/news-events/press-releases/detail/655/intel-reinvents-transistors-using-new-3-d-structure)

Connect PMOS and NMOS devices as a CMOS inverter. The node load capacitance C includes the next gate’s capacitance and wiring and other parasitics. First assume a full output swing between 0 and VDD.

```text
Input goes low: PMOS conducts, supply → output node, charging C
Input goes high: NMOS conducts, output node → ground, discharging C

One charge: the supply delivers Q = C × VDD
Work by supply: VDD × Q = C × VDD²
```

At the end of charging, only ½CVDD² is stored in the capacitance. The charging path dissipated the other half. Discharge then dissipates the stored half. **For ideal CMOS, a full 0→1→0 cycle draws CVDD² from the supply rather than only ½CVDD².** Define the activity factor α as the average number of **0→1 charging transitions** per cycle. With frequency f and other terms omitted:

```text
I_switch ≈ α × C × VDD × f
P_switch ≈ α × C × VDD² × f
```

This is the average for a single node. Sum node contributions on the same rail. Calculate domains with different voltages or frequencies separately. Real devices also have leakage, brief through-current as both transistors conduct during an input transition, and background costs from clocks, retention, and refresh. Clock gating reduces switching in idle circuitry. Stopping a clock leaves leakage. [MIT 6.012 on CMOS dynamic power](https://ocw.mit.edu/courses/6-012-microelectronic-devices-and-circuits-fall-2005/resources/lec14/)

**Class exercise.** With C = 10 fF, VDD = 0.8 V, and f = 1 GHz, raising α from 0.1 to 0.4 increases average switching current from 0.8 μA to 3.2 μA. Reducing 0.8 V to 0.7 V at fixed activity and frequency reduces dynamic power by about 23%. These illustrative values are not parameters for a modern chip node. Real voltage reductions often require a frequency change. The square law alone cannot predict board-wide savings.

## Lesson 2. A Tensor Core or Cube instruction has no fixed internal switching count

A matrix-multiply instruction can trigger register and SRAM reads, operand movement, the multiply array, reduction or accumulation, and writeback. Changing the inputs can alter partial products, carries, mantissas, and accumulator bit patterns. Different numbers of nodes can switch in the same circuit on successive cycles. **The relevant quantity is the change between states, rather than the number of ones in a single value.** Repeatedly sending the same all-ones word need not toggle the data lines. Alternating values can toggle many bits every cycle. Carries, glitches, encoding, and gating complicate internal activity, so input Hamming distance is a clue without a direct conversion to power.

At the next level, a new request might fetch data from HBM through caches, an on-chip network, shared memory, or registers, or reuse data already on chip. Identical FLOP counts can follow different physical paths and generate different activity. A fit-able engineering approximation is:

```text
Device power ≈ background power(temperature, voltage, frequency)
             + matrix execution rate × effective J/op
             + vector execution rate × effective J/op
             + actual HBM read/write rate × effective J/byte
             + actual link transmit/receive rate × effective J/byte + residual
```

This model applies **on the same platform, at the same measurement boundary and near the fitted operating point**. Distinguish executed work from useful work. Padding, partially filled tiles, rejected speculative tokens, and recomputation consume hardware resources without necessarily generating useful tokens. Coefficients combine activity across correlated paths, as opposed to metering each unit directly. Power limits, frequency changes, and contention can alter coefficients and activity rates. [SC25 activity-rate modeling and attribution](https://escholarship.org/uc/item/6189368s)

Return to the opening question. The paper monitored device-reported power with vendor tools at roughly one-second intervals. The table below draws only on FP16 HGEMM in Table 2. Energy comes from reported power divided by nominal FLOP rate. It does not isolate energy in the matrix unit.

| Platform | All zeros: W / TFLOP/s | Random: W / TFLOP/s | Random vs. zeros, J/nominal FLOP |
|:--|--:|--:|--:|
| NVIDIA A100 | 271 / 291 | 400 / 263 | 1.63× |
| NVIDIA GH200 | 578 / 875 | 854 / 757 | 1.71× |
| AMD MI300A | 550 / 463 | 550 / 355 | 1.30× |

**Look closely at the MI300A row.** Power is identical, yet the same nominal work costs about 30% more energy because throughput drops and execution takes longer. The A100 and GH200 observations are consistent with data-dependent switching and power constraints changing the operating point. The table cannot assign the extra energy to particular modules. All-zero input neither predicts actual model behavior nor demonstrates sparse acceleration.

## Lesson 3. Start with the domain the workload keeps busy

The following are **expected activity patterns on the same platform**. They do not rank power consumption across devices. A communication-bound job may lower core current while increasing I/O load. An HBM-bound job may also approach the board power limit.

| Workload | Circuit activity and timing | Signals to examine together |
|:--|:--|:--|
| Large GEMM or full matrix phases in training | Continuous matrix-array, register, and on-chip traffic can sustain a high core plateau. Tail tiles, small shapes, and gaps in operand delivery change it | Actual matrix execution rate, device/core frequency, temperature, power-limiting state |
| Vector operations, reductions, optimizer updates | Matrix arrays may idle while vectors, on-chip caches, HBM, or synchronization paths stay active. Fusion changes intermediate reads/writes and the waveform | Vector execution rate, actual HBM R/W bytes, kernel boundaries |
| Long-prompt prefill | Many tokens run together, improving weight reuse and often concentrating matrix and attention activity. Length and attention implementation can change the bottleneck | Prompt length, actual computation/memory traffic, TTFT |
| Small-batch decode | Each step produces few new tokens. Weight reads and KV access that grows with context may dominate. Core activity is often intermittent, and step latency matters | Batch, context, actual reads/writes, TPOT, J/output token |
| Large-batch, MoE, or speculative decode | Batching improves weight reuse. MoE routing and EP transfers increase imbalance. Multi-token verification can reactivate the matrix domain | Useful/padded/executed rows per rank, link bytes, committed tokens, p95 TPOT |
| AllReduce, EP All-to-All, CP exchanges | DMA, link PHYs, or cores running communication kernels may participate. Overlap with GEMM can activate several domains simultaneously | Bidirectional link bytes per rank, wait/overlap intervals, peak rank |
| PP bubbles, barriers, empty traffic | Computation stops while the device can remain powered. Clocking, HBM refresh, and background I/O continue | Idle baseline, stall duration, rank synchronization |

How can model parameters give a first estimate? Start with arithmetic intensity: **actual FLOPs executed ÷ bytes actually moved**. A weight read serving more tokens is more likely to keep compute units fed than repeatedly reading the same weights for individual small requests. In an ideal BF16 linear layer each weight occupies 2 bytes and each token performs one multiply-add (2 FLOPs) on it. Ignore activations, outputs, and KV traffic. If one HBM read serves B tokens, arithmetic intensity relative to weight traffic is about B FLOP/byte: about 1 for B = 1 and 32 for B = 32. Actual estimates must account for other traffic, tile rereads, and cache hits.

A Roofline model identifies a potential throughput limit. It does not give a power curve. Two decode workloads can both be HBM-bound while one scans a long KV context and another serves more requests from cache. Their memory and link activity may differ.

**What do measurements support?** In [ASPLOS 2024, section 4 and figures 4, 6–8](https://www.microsoft.com/en-us/research/wp-content/uploads/2024/03/GPU_Power_ASPLOS_24.pdf), A100 training power at iteration boundaries fell to about 75%, 50%, and 20% of TDP for RoBERTa, GPT-NeoX, and Flan-T5 respectively. Separate inference experiments observed higher power in the prompt phase, followed by lower, steadier generation power. Larger batches also raised average power in those tests. **20% is not a fixed communication-phase power, and 75% does not attribute that share of power to communication.** Both include other device activity still underway. The workload, parallel strategy, and phase boundaries matter.

Two engineering implications follow.

- **Higher average wattage can still save energy.** Suppose both designs produce 10,000 tokens. A consumes 300 W × 10 s = 3,000 J. B consumes 360 W × 7 s = 2,520 J. B cuts J/token by 16% while requiring a higher local power-delivery and cooling budget. The comparison requires equal output quality, service conditions, and measurement boundaries.
- **Halving bit width does not imply halving board current.** Lower precision can reduce some weight traffic and switching, yet require dequantization, scales, layout conversion, wider accumulation, or extra communication. Higher efficiency can issue more operations per unit time and raise average watts. Report watts at matched throughput, plus throughput, quality, and J/token under a matched power limit.

## Lesson 4. How can core current reach 500 A while the board input draws only a dozen amperes?

First draw the measurement boundaries.

```text
Rack/server supply → module input → VRM/regulation → core, HBM, I/O, and other rails
     PDU              input meter                    measurement points near the chip
```

Suppose **the core rail alone** uses 400 W at 0.8 V. In steady state, its current is 500 A. Board telemetry of 400 W cannot establish this. Now suppose the whole module takes 600 W at 48 V. Its input current is 12.5 A. Both can hold because regulators convert voltage and current, and other loads and conversion losses exist. Sum energy or power across different-voltage rails. Adding rail amperages directly will not predict input current. A PDU may also include CPU, fans, and other loads. Specify the line and the observation window where possible.

Beyond averages lie transients. If many compute blocks leave a wait and begin arithmetic together, the current slew rate di/dt can rise sharply. Decoupling capacitors supply charge first and the regulation loop follows. A simple picture includes resistive I·R drop, inductive L·di/dt, and capacitor discharge. The charge deficit before replenishment is roughly ∫ΔI dt, and voltage change is approximately this charge divided by effective C. A real power delivery network (PDN) requires frequency-domain impedance. In a small-signal approximation, multiplying the current disturbance at a given frequency by impedance at that frequency gives the corresponding voltage disturbance amplitude. Waveforms with the same ΔI but different spectra can produce different maximum droops.

| Timescale (illustrative) | Question | Suitable verification |
|:--|:--|:--|
| Chip/package transients, ns–µs | Which regions starting together cause droop? Is timing margin sufficient? | Platform-approved on-chip detection or dedicated high-speed rail probing with a PDN model |
| Kernel/device activity, µs–s | Which phase becomes active, hits power limits, or changes J/token? | Align kernel markers, board energy, and counters. Use repeated controlled experiments for slow sensors |
| Server/rack, ms to seconds and slower | Do cards rise and fall in sync? How should power and cooling be planned? | Synchronized module/server/PDU power series, with peak and ramp over the relevant window |

Evidence often crosses these boundaries incorrectly. [HPCA 2026](https://lca.ece.utexas.edu/pubs/jiang_hpca26.pdf) reports both device-telemetry phase changes on A100 and a simulation-based analysis of MHz kernel power oscillations and PDN droop. **The MHz waveform and SPICE-derived droop are not oscilloscope measurements of an A100 rail.** Conversely, a 10 ms or 100 ms board power reading that misses a transition cannot establish that faster on-chip spikes did not occur. Clusters add another scale. Ranks leaving PP bubbles, finishing barriers, or changing RL phases together may combine into steeper rack power ramps. A single-card mean or chip PDN model cannot stand in for rack measurements.

## Lesson 5. Designing an experiment that works on both GPUs and NPUs

**Calibrate the instrument before interpreting the workload.** A [study at SC24, section 5.1 and figure 17](https://arxiv.org/html/2312.02741v3#S5), found that the instantaneous-power field on some tested A100/H100 devices had an observation window of about 25 ms and updated approximately every 100 ms. On one A100 with a 100 ms periodic workload, the standard deviation of energy error reached about 30%. Deliberately shifting the phase of the repeated task relative to the sampling window reduced it below 5%. This is **dispersion of error in that experiment**, not a universal ±5% meter guarantee. Polling an API every 5 ms instead of 100 ms neither changes the sensor window nor reconstructs missing waveforms.

Start with a minimal test matrix before running an actual model.

1. **Idle → matrix → HBM → interconnect.** Stabilize temperature, record frequency and power limit, and measure idle. Fix shape, precision, and actual kernel for the matrix tests, comparing zeros, random inputs, and representative model data. For memory, compare L2-resident and distinctly larger-than-L2 sets, reads and writes. For communication, record node boundaries, directional bytes per rank, and waits.
2. **Pair serial and overlapped runs.** Compare the same quantity of GEMM and communication executed serially and overlapped. Verify completed work and actual execution rates. With comparable conditions and completion rates, `P_overlap − P_compute − P_comm + P_idle` estimates a nonadditive residual. Otherwise report aggregate energy and throughput differences only. The residual is not the power of a physical module.
3. **Then run real training, prefill, and decode.** Mark forward, backward, gradient communication, and optimizer steps. For separate RL pools, report rollout, training, and weight synchronization separately and aggregate energy in one job window. Sweep inference batch size, input and output lengths, and arrival patterns. Record TTFT, TPOT, throughput, and useful output tokens. For MoE, record the slowest rank alongside the eight-card mean.
4. **Report on a common timeline.** Synchronize device and external power meters where possible. Record the sample field, actual update cadence, averaging window, and query overhead. Measure long steady states, then repeat multiple periods with phase offsets. Capture the original workload separately without a phase change if its real waveform matters. At minimum, report mean watts, windowed p95/peak and ramp, whole-device J/useful token, and frequency and bandwidth over the same window. Repeat and report dispersion. Without rail-level probing, leave peak core amperes unspecified.

On Ascend, [MindStudio msMonitor](https://mindstudio-docs-master.readthedocs.io/zh-cn/latest/msmonitor-whl/docs/zh/advanced_features/monitor_feature/) can align Kernel, Communication, and Marker events with DCMI device/AICore/HBM metrics. The documented collection interval is a software setting. **Device power in W differs from core-rail A, and HBM utilization percentage does not measure bytes read or written.** Attributing current to HBM or interconnect still requires checking supported counters and external measurement points. We have no comparable public core-rail measurements for Ascend 950. GPU amperage, power fractions, and droop figures should not be transferred to it.

---

**Homework. Can two training jobs with equal average power share a power-delivery conclusion?** More evidence is needed. Compare the time for equal work to determine energy. Examine peak and slew on the same rail to evaluate local transients. Then inspect phase alignment between neighboring cards and racks to budget cluster power. **The causal chain from FinFET to cluster is consistent: devices supply switches, workloads schedule circuit activity, and the power delivery network converts that activity into current and voltage waveforms on different scales.**
