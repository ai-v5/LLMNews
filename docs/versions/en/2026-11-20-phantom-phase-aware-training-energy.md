---
title: "PHANTOM Changes Clock Speed by Training Phase: How 16 H20s Used 20% Less GPU Energy"
permalink: /en/2026/11/20/phantom-phase-aware-training-energy/v1/
date: 2026-11-20T05:30:00+08:00
summary: "SC26's PHANTOM uses training phases and hardware events to select core frequency in advance. Full results on 8 and 16 H20s reveal trade-offs in energy, time, and variability, and why smoother GPU telemetry cannot establish rack or power-rail stability."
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
translated_on: "2026-12-03"
source_sha256: 76417b85275dc396b20a9080fc99dad8b9da45513de1907add1e7018a7dbe1fd
layout: post
lang: en
version_of: /en/2026/11/20/phantom-phase-aware-training-energy/
alternate: /2026/11/20/phantom-phase-aware-training-energy/v1/
---

**PHANTOM uses the upcoming training phase to decide GPU frequency.** Its strongest two-node result consumed 20% less GPU energy while taking about 1% longer to finish the same short training run. That result does not establish gains for a thousand-GPU MoE or a 20% drop in power-rail current spikes.

Sources were checked through 05:40 Beijing time on November 20. The PHANTOM technical presentation at SC26 was scheduled for **November 19 at 10:30 Chicago CST, 16:30 UTC, or November 20 at 00:30 Beijing time**. We used the authors' public paper and conference abstract. We did not watch the registration-restricted recording. The presentation date is distinct from the paper's original online publication. [Official schedule](https://sc26.conference-program.com/presentation/?id=pap117&sess=sess227)

Our [article on workload current from FinFETs to GPUs and NPUs]({{ '/en/2026/11/20/gpu-npu-workload-current-from-finfet/' | relative_url }}) explained the physical sources of power. Here the question is how observable training phases can guide a control policy with explicit costs and acceptance criteria.

## 1. Core frequency is the control input

PHANTOM's loop works as follows:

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

The paper requests DCGM event samples every 50 ms. A temporal convolutional network (TCN) combines these with phase markers for short-term prediction. The policy first constrains the slowdown from reduced clocks using an offline-fitted phase-duration model. It then chooses a point on the Pareto frontier for energy and predicted power change. **Memory frequency stays fixed.** [Full paper §IV](https://rocky-lq.github.io/files/sc26_phantom.pdf)

Compute-heavy phases tend to depend more on core frequency, while waits or I/O may be insensitive. Validate this per phase. Communication kernels can use compute resources themselves, and overlapping communication and computation makes a single label for all of BACKWARD particularly misleading.

The authors report about 11.0/30.1 ms p50/p99 from decision to completed clock transition. The 100 ms lookahead matters because the action must take effect within the useful window. Even a correct prediction for a phase lasting only a few milliseconds may arrive too late for the hardware.

## 2. All four results behind the abstract

The experiment used **8 or 16 H20s, DeepSpeed ZeRO-3 data parallelism, and gradient checkpointing** with dense 1.3B and 6.7B DeepSeek-Coder-family models. The paper specifies batch 128, sequence length 4096, and 50 pretraining steps. It tested neither DS-V3 nor a long run to convergence.

The values in [Table III](https://rocky-lq.github.io/files/sc26_phantom.pdf) normalize PHANTOM against each setup's default hardware DVFS. Lower is better in every column. GPU counts have separate baselines, so the rows do not yield scaling efficiency.

| Experiment | Time T | GPU energy E | NPSR | EDP | Mean power change derived from E/T |
| --- | ---: | ---: | ---: | ---: | ---: |
| 8×H20, 1.3B | 1.06 | 0.84 | 0.85 | 0.89 | About −20.8% |
| 8×H20, 6.7B | 1.05 | 0.85 | 0.91 | 0.90 | About −19.0% |
| 16×H20, 1.3B | 1.01 | 0.84 | 0.85 | 0.84 | About −16.8% |
| 16×H20, 6.7B | 1.01 | 0.80 | 0.88 | 0.81 | About −20.8% |

We recomputed the last column from rounded table entries. It is not an additional sensor measurement. `EDP = E × T`. Multiplying displayed numbers may differ slightly from the reported EDP because of rounding.

The abstract's 15%–16% energy reduction and 10%–11% EDP improvement cover the single-node results. Across all rows, **energy fell 15%–20%, time rose 1%–6%, and EDP improved about 10%–19%**. Keep these scopes separate and avoid combining the best energy and time values from different configurations.

Baseline choice matters too. Table III's energy-first EngOpt saves more energy than PHANTOM in some cases at greater cost in time. On single-node 1.3B, EngOpt used 0.82 times the energy but took 1.33 times the time, yielding EDP 1.09. PHANTOM offers a trade-off across metrics.

**Engineering interpretation.** For equal completed work and a fractional increase δ in time, saving energy requires a mean power ratio below `1/(1+δ)`. Improving EDP requires a ratio below `1/(1+δ)²`. This simple budget can screen frequency settings before a full training experiment. Time-to-quality needs separate measurement. Fifty steps do not establish total energy to reach the same target quality.

## 3. What does NPSR actually smooth?

For each GPU, the paper takes the mean absolute difference between successive telemetry power samples and divides by mean power:

```text
NPSR_g = mean(|P_g[k] − P_g[k−1]|) / mean(P_g[k])
```

It then aggregates across GPUs and normalizes against the default policy. This describes **power fluctuations visible through that sampling chain**. Its units are not amperes per second, and the calculation does not divide by the time interval to obtain a physical slope. Sampling interval, sensor averaging window, and update rate can all change the metric. [Full paper §V-A](https://rocky-lq.github.io/files/sc26_phantom.pdf)

A 12% NPSR reduction supports smoother samples under the same telemetry method. It does not directly establish any of the following:

- A 12% reduction in peak core-rail current or voltage droop.
- A 12% reduction in rack AC input power ramp.
- A 12% reduction in regulator failures or training failures.

Rack power is `P_rack(t)=ΣP_g(t)+other loads`. GPUs with similar local variation can produce very different total waveforms depending on whether rises and falls align. **Aggregating per-GPU NPSR cannot recover cross-GPU phase relationships.** Supernode planning therefore requires additional synchronized measurements.

The authors acknowledge that they did not independently calibrate the H20 power sensor's update period, averaging window, or frequency response. They validated up to two nodes, leaving longer training and other parallelism strategies for later. A software read every 50 ms does not establish a physical power sensor with matching temporal bandwidth.

## 4. GH200 evidence: a different measurement boundary can change the conclusion

Another [Grace Hopper cross-layer energy study](https://arxiv.org/html/2605.01938v1) presented at the conference illustrates this point. Its v1 first appeared May 3. The November 19 presentation prompted this reread. The study reads GPU power and the input power of the wider GH200 module. The module includes CPU, GPU, memory, and interconnect. Adding module and GPU values would double-count energy, and their difference cannot be labeled CPU power.

For 72B activation asynchronous offload, comparing A7→A9, rounded labels in Figure 6 show about 422→426 W GPU power and 547→532 W module power. Runtime went from 25.6→22.9 minutes, and the authors report node energy of 3367.6→2921.3 kJ, about 13.25% lower using the printed figures. **Multiplying the synchronous A8 value of about 571 W by asynchronous A9's 22.9 minutes would invent an experiment.** See the configuration mapping in §III-B, §IV-B, and Figure 6.

This is independent evidence, outside a PHANTOM replication. Its “node energy” uses module sensors, not a data center wall meter. GPU mean watts alone miss offload, CPU/memory activity, and elapsed time. Other optimizer-offload comparisons also change local batch size. Check workload equivalence before interpreting them as equal-work energy savings.

## 5. Which experiments should precede transfer to MoE, H-FSDP, or NPUs?

The following checks are our proposed experiments. The paper has not performed them or provided immediately usable frequency settings for these targets.

| What to validate | What to fix or record | Misinterpretation to exclude |
| --- | --- | --- |
| Workload | Effective tokens, sequence distribution, optimizer updates, checkpoint/recompute settings. Match quality for long runs. | Reporting less work or smaller batches as energy savings |
| Control cost | Timestamp sampling, inference, driver calls, and actual clock changes. Record p99 actuation latency. | Treating prediction latency as end-to-end action latency |
| Critical path | Operator and communication markers per rank, actual frequency, step p95/p99, slowest rank | Lower mean GPU power while the slowest GPU prolongs the whole job |
| Counters | GEMM activity, actual HBM/interconnect bytes, communication waits and overlap | Reading utilization percentages as actual bandwidth |
| Energy boundary | Separate GPU/NPU, module, and server/PDU measurements over the same integration window | Equating device savings with data center savings |
| Power waveform | Synchronized multi-GPU samples, peaks and ramps over several windows, cross-rank correlation | Inferring rack transients from mean NPSR |

For **EP**, check whether lower clocks delay dispatch/combine or the slowest expert. For **CP**, separate attention from overlapping KV communication. For **H-FSDP**, check whether parameter prefetch and compute still hide each other. Identical phase names do not guarantee an identical critical path. Dynamic sequences, imbalanced workloads, and different communication topologies weaken the premise that the next iteration resembles the previous one.

Keep at least four groups: default policy, fixed frequency, phase-only rules, and predictive control. Verify telemetry and control interfaces in an approved test environment before gradually enabling frequency changes. Compare energy and longest step at equal work, beyond a short smooth waveform favored by the controller.

For NPUs, the transferable idea is phase semantics plus short-term prediction and constrained optimization. The H20 frequency table, 20% gain, and sensor time constants need new evidence. Prediction alone can help identify phases whose frequency changes leave the critical path unaffected before deciding whether to close the loop.

## Conclusion

PHANTOM shows that repeatable training phases can reduce GPU energy under short-horizon runtime constraints and smooth power on the same telemetry chain. To use such policies in supernode capacity and power budgets, the next evidence must cover **long-run equal quality, critical ranks, actual sensor response, cross-GPU phase relationships, and wider energy boundaries**. A smoother single-GPU trace alone cannot supply it.
