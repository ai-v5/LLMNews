---
title: "From FinFETs to Thousand-Accelerator Clusters: Why GPU and NPU Current Changes with the Workload"
permalink: /en/2026/11/20/gpu-npu-workload-current-from-finfet/
date: 2026-11-20T00:45:00+08:00
summary: "Starting from a CMOS inverter, this guide uses zero-versus-random FP16 GEMM comparisons and LLM training and inference measurements to separate average power, energy per token, and power-delivery transients."
last_modified_at: "2026-12-22"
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
translated_on: "2026-12-22"
source_sha256: "ee9a2fcfe91fb76d139049aa11386a1317c94f96fad2db63443514eab19ad008"
---

On the same A100 running FP16 matrix multiplication, switching the inputs from all zeros to random values pushes reported power from 271 W to 400 W while dropping throughput from 291 to 263 TFLOP/s ([Table 2 of the SC25 paper](https://escholarship.org/content/qt6189368s/qt6189368s_noSplash_8589457fdac04188de748390daac1128.pdf)).

GPU utilization is too blunt to explain that jump. One layer down, three questions govern what happens: which circuits switch under these instructions, how many transitions occur, and how tightly they bunch together in time. They map directly to average power, energy per token, and power-delivery reliability.

## 1. The FinFET is a switch; the workload sets how hard it runs

Picture a typical tri-gate FinFET as an upright silicon fin. Source and drain sit at the ends of the channel, and the gate wraps the top and both sides of the fin across an insulating dielectric. In an NMOS device, raising gate voltage relative to the source turns the channel on; charge travels mainly from source to drain. The gate itself has capacitance that the previous stage has to charge and discharge. Three-sided control strengthens electrostatics, curbs short-channel effects, and improves the trade-off among conduction, leakage, and voltage at the design operating point. How many amperes a GEMM actually draws depends on how many switches toggle across the circuit and how fast ([Intel device description](https://www.intc.com/news-events/press-releases/detail/655/intel-reinvents-transistors-using-new-3-d-structure)).

Wire a PMOS and an NMOS together as a CMOS inverter. The node load capacitance C covers the next gate’s capacitance, interconnects, and other parasitics. Assuming a full swing between 0 and VDD:

```text
Input goes low: PMOS conducts, supply → output node, charging C
Input goes high: NMOS conducts, output node → ground, discharging C

One charge: the supply delivers Q = C × VDD
Work by supply: VDD × Q = C × VDD²
```

At the end of charging, only ½CVDD² sits in the capacitor; the other half burned off in the charging path. Discharging then burns off the stored half in the discharge path. For ideal CMOS, a complete 0→1→0 cycle pulls CVDD² from the supply. Define the activity factor α as the average number of 0→1 charging transitions per cycle and frequency as f. Ignoring secondary terms:

```text
I_switch ≈ α × C × VDD × f
P_switch ≈ α × C × VDD² × f
```

That gives the average for one node. Sum nodes sharing a rail, and compute domains with different voltages or frequencies separately. Real chips add leakage, brief short-circuit current while both transistors conduct during a transition, plus background draw from clock trees, state retention, and refresh. Clock gating quiets switching in idle blocks; leakage persists as long as the rail stays powered ([MIT 6.012 on CMOS dynamic power](https://ocw.mit.edu/courses/6-012-microelectronic-devices-and-circuits-fall-2005/resources/lec14/)).

**Worked example:** Take illustrative parameters C = 10 fF, VDD = 0.8 V, and f = 1 GHz. Raising α from 0.1 to 0.4 lifts average switching current from 0.8 μA to 3.2 μA—a 4× jump. Dropping VDD from 0.8 V to 0.7 V at fixed activity and frequency cuts dynamic power by roughly 23%. On real silicon, voltage scaling usually pairs with frequency scaling, so estimating board-level savings requires folding in the V/f curve and static power.

## 2. One matrix instruction has no fixed switching count

A Tensor Core or Cube matrix-multiply instruction drives register and SRAM reads, operand transport, the multiply array, reduction and accumulation, and writeback. Changing the inputs alters partial products, carries, mantissas, and accumulator bit patterns, changing how many internal nodes toggle between consecutive cycles. Switching power tracks transitions between adjacent states, not the count of ones in a single number. Streaming the same all-ones word repeatedly leaves data lines mostly still; alternating between two values flips many bits every cycle. Real circuits add carries, glitches, encoding, and gating, so input Hamming distance works as a qualitative cue while exact power requires internal activity.

One level up, a new request might pull operands from HBM across caches, the on-chip network, shared memory, and registers—or reuse data already on chip. Identical FLOP counts traversing different physical paths generate different total activity. In practice, you can fit an engineering approximation:

```text
Device power ≈ background power(temperature, voltage, frequency)
             + matrix execution rate × effective J/op
             + vector execution rate × effective J/op
             + actual HBM read/write rate × effective J/byte
             + actual link transmit/receive rate × effective J/byte + residual
```

This model holds for one platform, one measurement boundary, and a local operating point. Keep executed hardware work separate from useful work: padding, partially filled tiles, rejected speculative tokens, and recomputation all burn power without necessarily producing extra useful tokens. Fitted coefficients bundle activity across correlated paths; hit a power cap, change clock speed, or trigger contention, and both coefficients and activity rates shift ([SC25 activity-rate modeling and attribution](https://escholarship.org/uc/item/6189368s)).

Back to the opening experiment. The authors logged device-reported power with vendor tools at roughly 1-second intervals. The table below pulls only FP16 HGEMM from Table 2, with energy derived by dividing whole-device reported power by the nominal FLOP rate.

| Platform | All zeros: W / TFLOP/s | Random: W / TFLOP/s | Random vs. zeros, J/nominal FLOP |
|:--|--:|--:|--:|
| NVIDIA A100 | 271 / 291 | 400 / 263 | 1.63× |
| NVIDIA GH200 | 578 / 875 | 854 / 757 | 1.71× |
| AMD MI300A | 550 / 463 | 550 / 355 | 1.30× |

**Pay close attention to the MI300A row.** Power sits pinned at 550 W, yet throughput drops from 463 to 355 TFLOP/s. Finishing the same nominal work takes longer, inflating energy per FLOP by about 30%—an easy trap if you watch wattage alone. The A100 and GH200 swings fit data-dependent switching combined with power limits shifting the operating point. This table stops at whole-device readings; breaking extra energy down by block takes domain-level measurement, and evaluating production models or sparse acceleration takes real model inputs.

## 3. When reading a workload, ask which hardware domain is busy

The table below maps typical activity profiles on the same platform. A communication-bound job often lowers core current while pushing I/O load up; an HBM-bound job can still press close to the board power cap.

| Workload | Circuit activity and timing | Signals to inspect together |
|:--|:--|:--|
| Large GEMM or full matrix phases in training | Continuous matrix-array, register, and on-chip traffic sustains a high core plateau; tail tiles, small shapes, and operand stalls reshape it | Actual matrix execution rate, device/core frequency, temperature, power-limit state |
| Vector ops, reductions, optimizer updates | Matrix arrays may sit idle while vectors, on-chip caches, HBM, or sync paths stay busy; fusion changes intermediate traffic and the waveform | Vector execution rate, actual HBM R/W bytes, kernel boundaries |
| Long-prompt prefill | Many tokens execute together, improving weight reuse and concentrating matrix and attention activity; length and attention implementation shift the bottleneck | Prompt length, actual compute/memory traffic, TTFT |
| Small-batch decode | Each step emits a handful of new tokens; weight reads and context-scaling KV traffic dominate, leaving core activity intermittent and step latency sensitive | Batch, context, actual reads/writes, TPOT, J/output token |
| Large-batch, MoE, or speculative decode | Batching boosts weight reuse; MoE routing and EP traffic add skew; multi-token verification wakes the matrix domain back up | Useful/padded/executed rows per rank, link bytes, committed tokens, p95 TPOT |
| AllReduce, EP All-to-All, CP exchanges | DMA, link PHYs, or cores running comm kernels take part; overlap with GEMM lights up several domains at once | Bidirectional link bytes per rank, wait/overlap windows, peak rank |
| PP bubbles, barriers, idle traffic | Compute halts while the device stays powered; clocks, HBM refresh, and background I/O keep drawing current | Idle baseline, stall duration, rank synchronization |

To size a model from its parameters, I start with arithmetic intensity: **actual FLOPs executed ÷ bytes actually moved**. The more tokens reuse each weight read, the easier it is to keep compute units fed. Take an ideal BF16 linear layer: 2 bytes per weight, one multiply-add (2 FLOPs) per token per weight. Leaving activations, outputs, and KV traffic aside, reading a weight once from HBM across B tokens yields roughly B FLOP/byte—about 1 at B = 1, and 32 at B = 32. For real estimates, fold activations, KV traffic, tile rereads, and cache hits back in.

Roofline locates the throughput bottleneck. Power behaves differently: two HBM-bound decode workloads—one sweeping a long KV cache, the other absorbing most requests in cache—still produce very different memory and link activity.

Field measurements show wide swings too. [ASPLOS 2024 (section 4 and figures 4, 6–8)](https://www.microsoft.com/en-us/research/wp-content/uploads/2024/03/GPU_Power_ASPLOS_24.pdf) reports A100 training power dipping at iteration boundaries to roughly 75% of TDP (RoBERTa), 50% (GPT-NeoX), and 20% (Flan-T5). In separate inference runs, prefill ran hotter while decode stayed lower and steadier, and larger batches lifted average power. Those percentages capture total device draw during each phase (clocks, refresh, and background work included), shifting with the parallelism layout and how phases are sliced.

Two practical takeaways follow:

- **Higher average watts can use less energy.** Producing 10,000 tokens, Option A draws 300 W × 10 s = 3,000 J, while Option B draws 360 W × 7 s = 2,520 J. Option B cuts J/token by 16% at the cost of higher peak local power and cooling headroom. Line up output quality, SLA targets, and measurement boundaries before making the call.
- **Halving bit width rarely halves board current.** Lower precision trims part of the weight traffic and switching, yet dequantization, scales, layout conversions, wider accumulation, or extra communication claw some of it back. Higher efficiency also lets the chip issue more operations per second, which can push average watts upward. I recommend reporting both numbers side by side: watts at matched throughput, plus throughput, quality, and J/token under a matched power cap.

## 4. How core current hits 500 A while the board draws 12.5 A

Draw the measurement boundaries first:

```text
Rack/server supply → module input → VRM/regulation → core, HBM, I/O, and other rails
     PDU              input meter                    measurement points near the chip
```

Suppose the core rail itself pulls 400 W at 0.8 V. In steady state that rail carries 500 A—its own measurement point, separate from board telemetry. Meanwhile, suppose the full module takes 600 W at 48 V: input current is just 12.5 A. Both hold at once because the VRM converts voltage and current while the input also carries other rails and conversion losses. Across different-voltage rails, sum power or energy; amperes only make sense inside a single rail. PDU readings usually bundle CPU, fans, and chassis loads too, so state the exact feed and time window.

Beyond averages lie transients. When large compute blocks exit a wait into arithmetic together, di/dt spikes sharply. Decoupling capacitors cover the first instant while the regulator loop catches up. Roughly, voltage deviation combines resistive I·R drop, inductive L·di/dt, and capacitor discharge (missing charge ∫ΔI dt before replenishment, divided by effective C). On a real power delivery network (PDN), work in frequency-domain impedance: in a small-signal approximation, each frequency component of current disturbance times impedance at that frequency sets the voltage disturbance. Two waveforms with identical ΔI but different spectra can trigger very different maximum droops.

| Timescale (illustrative) | Question | Suitable verification |
|:--|:--|:--|
| Chip/package transients, ns–µs | Which blocks starting together drive droop? Does timing margin hold? | Platform-approved on-chip detectors or dedicated high-speed rail probing with a PDN model |
| Kernel/device activity, µs–s | Which phase wakes up, hits power caps, or shifts J/token? | Aligned kernel markers, board energy, and counters; controlled repeated runs for slow sensors |
| Server/rack, ms to seconds and slower | Do cards ramp together? How should power and cooling be sized? | Synchronized module/server/PDU power series, with peak and ramp over the target window |

Good power debugging keeps evidence pinned to its own timescale. [HPCA 2026](https://lca.ece.utexas.edu/pubs/jiang_hpca26.pdf) pairs A100 device-telemetry phase shifts with simulation-based MHz kernel power oscillations and SPICE PDN droop analysis. Those MHz waveforms and droop depths come from simulation; real rail transients need on-chip detectors or high-speed probes. Board sensors averaging over 10 ms or 100 ms naturally smooth out faster spikes. At cluster scale, many ranks exiting PP bubbles, clearing barriers, or switching RL phases in lockstep stack into far steeper rack ramps—size power there from synchronized rack/PDU traces.

## 5. A measurement recipe for both GPUs and NPUs

Calibrate the meter before interpreting the workload. [SC24 (section 5.1 and figure 17)](https://arxiv.org/html/2312.02741v3#S5) found that the instantaneous-power field on some tested A100/H100 GPUs spans roughly a 25 ms observation window and updates about every 100 ms. On one A100 running a 100 ms periodic load, energy-error standard deviation reached about 30%. Deliberately shifting the task phase relative to the sampling window brought that standard deviation under 5%—measuring error dispersion in that experiment. Polling the API every 5 ms instead of 100 ms simply rereads the same 25 ms window; missed waveform detail stays missed.

Start with a minimal matrix before running full models:

1. **Idle → matrix → HBM → interconnect.** Warm the chip to steady temperature, record clock speed and power cap, and log idle. Fix shape, precision, and actual kernel for the matrix suite across zeros, random values, and representative model data. For memory, test L2-resident against well-above-L2 working sets, separating reads and writes. For communication, mark intra-node versus cross-node traffic, directional bytes per rank, and wait times.
2. **Pair serial and overlapped runs.** Execute the same volume of GEMM and communication serially and overlapped, confirming completed work and execution rates. When conditions and completion rates match, compute `P_overlap − P_compute − P_comm + P_idle` to inspect the nonadditive residual (capturing overlap interaction effects). Otherwise report total energy and throughput differences directly.
3. **Run real training, prefill, and decode last.** Tag forward, backward, gradient comm, and optimizer steps in training. For disaggregated RL pools, report rollout, training, and weight sync separately while rolling total energy up over one job window. Sweep inference batch size, input and output lengths, and arrival patterns, logging TTFT, TPOT, throughput, and useful output tokens. On MoE, break out the slowest rank so the eight-card mean never hides the straggler.
4. **Report on a shared timeline.** Sync device telemetry with external power meters where possible, noting the field name, real update interval, averaging window, and query overhead. Capture long steady states first, then phase-shifted multi-period repeats; when raw waveforms matter, capture the unshifted original workload separately. Include at minimum mean watts, windowed p95/peak and ramp rate, whole-device J/useful token, plus frequency and bandwidth over the same window. Run multiple repeats and report dispersion; fill in “peak core A” only once rail-level probes are wired up.

On Ascend, [MindStudio msMonitor](https://mindstudio-docs-master.readthedocs.io/zh-cn/latest/msmonitor-whl/docs/zh/advanced_features/monitor_feature/) aligns Kernel, Communication, and Marker events with DCMI device/AICore/HBM metrics. The documented collection interval is a software setting; DCMI device power is in watts and HBM utilization is a percentage, so analyzing core-rail amperes and actual read/write bytes requires matching platform counters and external meters. Public core-rail measurements comparable to these GPU tests are not yet available for Ascend 950; the amperages, power fractions, and droop figures above apply strictly to their original GPU platforms.

---

**Homework: Two training jobs share the same average power—can they share one power-delivery sign-off?** No. Check how long each takes to finish equal work to get total energy. Check peak current and di/dt on the same rail to size local transients. Then check whether neighboring cards and racks move in phase to set the cluster power budget. From FinFET to cluster, one causal chain holds throughout: devices provide switches, workloads schedule transitions, and the power delivery network turns that activity into current and voltage waveforms across timescales.
