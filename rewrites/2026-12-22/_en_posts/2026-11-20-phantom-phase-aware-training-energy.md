---
title: "PHANTOM: Phase-Aware Clock Control Cuts GPU Energy by 20% on 16 H20s"
permalink: /en/2026/11/20/phantom-phase-aware-training-energy/
date: 2026-11-20T05:30:00+08:00
summary: "SC26's PHANTOM feeds training phases and hardware events into core-clock control. The full results on 8 and 16 H20s lay out the trade-offs across energy, runtime, and power swings, and draw a clear line between smooth GPU telemetry and rack-level power stability."
last_modified_at: "2026-12-22"
section: explainer
label: "Training systems and energy"
tags: [SC26, PHANTOM, DVFS, training performance, energy, measurement]
demo: false
sources:
  - title: "PHANTOM full paper from the authors"
    url: "https://rocky-lq.github.io/files/sc26_phantom.pdf"
  - title: "SC26 PHANTOM schedule and abstract"
    url: "https://sc26.conference-program.com/presentation/?id=pap117&sess=sess227"
  - title: "Grace Hopper cross-layer energy study v1"
    url: "https://arxiv.org/html/2605.01938v1"
  - title: "SC26 Grace Hopper study schedule"
    url: "https://sc26.conference-program.com/presentation/?id=pap448&sess=sess227"
translated_on: "2026-12-22"
source_sha256: "0e6431ef757920a3682791f508d482f9e7e0b0f0b8c1d1e88210927c73a6845f"
---

PHANTOM feeds "what training phase comes next" directly into GPU clock decisions. On its strongest two-node run, completing the same short batch of training steps took 20% less GPU energy for about 1% more runtime. Those numbers come from short dense training on two nodes and measure GPU energy itself; thousand-GPU MoE behavior and rail current spikes require separate tests.

The talk was scheduled at SC26 for November 19 at 10:30 Chicago CST (16:30 UTC, November 20 at 00:30 Beijing time). This breakdown draws from the authors' public full paper and the [official schedule](https://sc26.conference-program.com/presentation/?id=pap117&sess=sess227) abstract.

Our earlier [article on workload current from FinFETs to GPUs and NPUs]({{ '/en/2026/11/20/gpu-npu-workload-current-from-finfet/' | relative_url }}) covered where power comes from physically. Here we take the next step: turning observable training phases into a control policy with explicit costs and pass criteria.

## 1. It tunes core clocks and leaves memory fixed

PHANTOM's control loop has five steps:

```text
Training phase markers + GPU hardware events
        ↓
Predict GPU power about 100 ms ahead at different candidate frequencies
        ↓
Exclude candidates that violate phase duration constraints
        ↓
Choose a trade-off between energy and power changes
        ↓
Adjust SM/core frequency via NVML and limit successive frequency jumps
```

It polls DCGM for hardware events every 50 ms, pairs them with phase markers, and runs a temporal convolutional network (TCN) for short-term power prediction. An offline-fitted phase-duration model caps the slowdown cost first; the controller then picks an operating point on the Pareto frontier between energy and predicted power change. Memory frequency stays locked throughout. Details are in [full paper §IV](https://rocky-lq.github.io/files/sc26_phantom.pdf).

The intuition is straightforward: compute-heavy phases lean heavily on core clocks, while waits and I/O often have slack. In practice, measure each phase on its own. Communication kernels burn compute cycles too, and once communication overlaps compute, tagging all of `BACKWARD` with a single label hides the operator actually on the critical path.

The authors report decision-to-clock-change latency of 11.0 ms at p50 and 30.1 ms at p99. That is why the 100 ms prediction window earns its keep: if a target phase only lasts a few milliseconds, even an accurate prediction lands after the phase has already moved on.

## 2. Put all four rows on the table, not just the abstract

The experiments run on 8 or 16 H20 GPUs using DeepSpeed ZeRO-3 data parallelism with gradient checkpointing enabled. Models are dense 1.3B and 6.7B variants from the DeepSeek-Coder family, at batch 128 and sequence length 4096, for 50 pretraining steps. That covers short dense runs; DS-V3 and long runs to convergence remain untested here.

The table below follows [Table III](https://rocky-lq.github.io/files/sc26_phantom.pdf), normalizing PHANTOM to each setup's default hardware DVFS. Lower is better in every column. The 8-GPU and 16-GPU rows each carry their own baseline, so dividing across GPU counts measures changes against separate defaults rather than scaling efficiency.

| Experiment | Time T | GPU energy E | NPSR | EDP | Mean power change derived from E/T |
| --- | ---: | ---: | ---: | ---: | ---: |
| 8×H20, 1.3B | 1.06 | 0.84 | 0.85 | 0.89 | About −20.8% |
| 8×H20, 6.7B | 1.05 | 0.85 | 0.91 | 0.90 | About −19.0% |
| 16×H20, 1.3B | 1.01 | 0.84 | 0.85 | 0.84 | About −16.8% |
| 16×H20, 6.7B | 1.01 | 0.80 | 0.88 | 0.81 | About −20.8% |

The last column is computed from the rounded `E/T` entries in the table. Since `EDP = E × T`, multiplying the displayed values can differ slightly in the last digit from the paper's reported EDP.

The abstract's 15%–16% energy cut and 10%–11% EDP gain reflect the two single-node (8-GPU) rows. Across all four rows, energy falls 15%–20%, runtime rises 1%–6%, and EDP improves roughly 10%–19%. Keep those scopes separate when quoting numbers, and keep best energy and best time tied to the exact row that produced them.

The baseline comparison matters just as much. In Table III, the energy-first policy EngOpt actually uses less energy than PHANTOM in some configs, at a steep runtime penalty. On single-node 1.3B, EngOpt trims energy to 0.82 but stretches time to 1.33×, pushing EDP up to 1.09. PHANTOM wins on balance across the metrics rather than topping every column alone.

A simple budget rule helps screen candidate clocks before launching a full run: for equal completed work and a fractional runtime stretch δ, saving energy demands a mean power ratio below `1/(1+δ)`; improving EDP demands a ratio below `1/(1+δ)²`. Keep in mind that 50 steps only measure step-level trade-offs—total energy to reach the same target quality (time-to-quality) needs its own convergence run.

## 3. What does NPSR actually smooth?

For each GPU, the paper averages the absolute difference between consecutive telemetry power samples, then divides by mean power:

```text
NPSR_g = mean(|P_g[k] − P_g[k−1]|) / mean(P_g[k])
```

It then aggregates across GPUs and normalizes to the default policy. What it captures is sample-to-sample fluctuation along that telemetry chain. It is dimensionless, with no division by time step, so its units are neither amperes per second nor a physical slew rate. Change the polling interval, sensor averaging window, or update rate and the number shifts. See [full paper §V-A](https://rocky-lq.github.io/files/sc26_phantom.pdf).

A 12% drop in NPSR shows smoother readings on the same telemetry path. Three larger claims each need their own direct measurements:

- A 12% drop in peak core-rail current or voltage droop;
- A 12% drop in rack AC input power ramp;
- A 12% drop in regulator or training failure rates.

Rack power follows `P_rack(t)=ΣP_g(t)+other loads`. GPUs with matching local variation can produce very different rack waveforms depending on whether their swings line up in phase or offset each other. Aggregating per-GPU NPSR discards cross-GPU phase relationships, so moving from single-card control to supernode power planning calls for synchronized multi-GPU sampling.

The authors state their limits plainly: they did not independently calibrate the H20 power sensor's update period, averaging window, or frequency response, and testing stops at two nodes, leaving longer runs and other parallelism schemes for later work. A software read every 50 ms sets the polling schedule; the physical sensor's real bandwidth still needs calibration.

## 4. GH200 evidence: shift the meter boundary and the picture moves

Another [Grace Hopper cross-layer energy study](https://arxiv.org/html/2605.01938v1) at the same conference is an independent piece of work that sharpens the metering boundary lesson. Its v1 appeared on May 3, and the November 19 SC26 slot puts both papers side by side. It reads GPU power alongside the wider GH200 module input power, which already covers CPU, GPU, memory, and interconnect. Because the GPU sits inside the module boundary, keep the two values separate: adding them double-counts energy, and subtracting GPU from module yields more than CPU power alone.

In the 72B activation asynchronous offload comparison (`A7→A9`), rounded labels in Figure 6 show GPU power rising from roughly 422 to 426 W while module power drops from roughly 547 to 532 W. Runtime falls from 25.6 to 22.9 minutes, and the authors report node energy dropping from 3367.6 to 2921.3 kJ—about 13.25% lower from the printed values. Keep rows straight: synchronous A8's ~571 W belongs to a separate run, so multiplying it by async A9's 22.9 minutes invents an experiment that never happened. See §III-B for the config mapping, plus §IV-B and Figure 6.

Here "node energy" comes from the module sensor rather than a facility wall meter. The takeaway carries over cleanly: watching GPU mean watts alone hides offload overhead, CPU/memory draw, and elapsed time. Other optimizer-offload comparisons also change local batch size, so match workload volume before quoting an equal-work saving.

## 5. Experiments I would run before moving to MoE, H-FSDP, or NPUs

Below is the validation checklist I recommend running before porting the idea, to scope trials and lock down acceptance criteria.

| Validation layer | What to fix or record | Misread to rule out |
| --- | --- | --- |
| Workload | Effective tokens, sequence distribution, optimizer updates, checkpoint/recompute settings; match quality on long runs | Passing off less work or smaller batches as energy savings |
| Control cost | Timestamps for sampling, inference, driver calls, and actual clock changes; p99 actuation latency | Treating model prediction latency as end-to-end action latency |
| Critical path | Operator and communication markers per rank, actual frequency, step p95/p99, slowest rank | Average GPU saves energy while the slowest rank stretches the whole job |
| Counters | GEMM activity, actual HBM/interconnect bytes, communication waits and overlap | Reading utilization percentages as true bandwidth |
| Energy boundary | Separate GPU/NPU, module, and server/PDU meters over a matched integration window | Equating device savings with data center savings |
| Power waveform | Synchronized multi-GPU samples, multi-window peaks and ramps, cross-rank correlation | Inferring rack transients from mean NPSR |

Across parallelism schemes: for EP, check whether lower clocks slow dispatch/combine or the slowest expert; for CP, separate attention from overlapping KV communication; for H-FSDP, verify that parameter prefetch and compute still hide each other. Matching macro phase names can mask completely different critical paths. Dynamic sequence lengths, load imbalance, and new communication topologies also chip away at the premise that the next iteration looks like the last.

Keep at least four arms in the trial: default policy, fixed clock, phase-only rules, and predictive control. Validate telemetry and clock-write hooks in an approved test environment before ramping up frequency changes. Compare energy and slowest step at equal work instead of judging a controller on one flattering smooth trace.

On NPUs, carry over the framework—phase semantics, short-term prediction, and constrained optimization—and re-measure everything hardware-specific: clock tables, savings numbers, and sensor time constants. Even prediction without actuation pays off early by showing which phases tolerate lower clocks without shifting the critical path before you commit to closing the loop.

## Conclusion

PHANTOM proves out a practical path: exploit repeatable training phases to cut GPU energy under a tight slowdown budget and smooth sample-to-sample readings on the same telemetry chain. Rather than repeating "20% savings" out of context, the real work ahead is closing five gaps: long-run equal-quality convergence, critical ranks, true sensor response, cross-GPU phase alignment, and wider energy boundaries. Once those five are nailed down, phase-aware clock control belongs in supernode capacity and power budgets.
