---
title: "How to Read NVIDIA Power Numbers, from GPUs to AI Factories"
date: 2026-12-05T12:16:00+08:00
last_modified_at: "2026-12-22"
summary: "Why GB200 held inference throughput when lowered from 1,200 W to 800 W, and how to read and accept GPU, server, rack, and facility power numbers."
section: explainer
label: "Infrastructure & Power"
tags: [NVIDIA, Power, Data Center, MaxLPS]
demo: false
permalink: /en/2026/12/05/nvidia-power-disclosure-maxlps/
translated_on: "2026-12-22"
source_sha256: "16e8f4f219fa48a373e5b6c240d416020e85c13737853539180e66131707437e"
sources:
  - title: "MaxLPS vendor results and Figure 4"
    url: "https://developer.nvidia.com/blog/?p=121508"
  - title: "NVIDIA DSX MaxLPS operations guide"
    url: "https://docs.nvidia.com/dsx/maxlps/overview"
  - title: "NVIDIA H100 product specs"
    url: "https://www.nvidia.com/en-us/data-center/h100/"
  - title: "DGX H100/H200 system specs"
    url: "https://docs.nvidia.com/dgx/dgxh100-user-guide/introduction-to-dgxh100.html"
  - title: "DGX B200 system specs"
    url: "https://docs.nvidia.com/dgx/dgxb200-user-guide/introduction-to-dgxb200.html"
  - title: "GB200/GB300 rack hardware guide"
    url: "https://docs.nvidia.com/dgx/dgxgb200-user-guide/hardware.html#power-shelves"
  - title: "GB300 reference architecture"
    url: "https://docs.nvidia.com/reference-architectures/nvl72-ai-factory/components"
  - title: "Vera Rubin reference architecture"
    url: "https://docs.nvidia.com/reference-architectures/vera-rubin-nvl72-ai-factory/system-hardware"
  - title: "NVIDIA SMI field definitions"
    url: "https://docs.nvidia.com/deploy/nvidia-smi/index.html"
  - title: "MLPerf data center power methodology"
    url: "https://mlcommons.org/benchmarks/inference-datacenter/"
  - title: "LBNL H100 single-node measurements"
    url: "https://arxiv.org/html/2412.08602v1"
  - title: "NLR 0.1-second workload traces"
    url: "https://arxiv.org/html/2604.07345v1"
---

## One rack can carry three valid power numbers at the same time

Build the facility for the design ceiling and fault envelope, run IT on enforceable budgets, and pay for what the utility meter actually integrates. NVIDIA product sheets, reference architectures, and benchmarks answer those three separate questions. A rack rated at 120 kW commonly runs with a 90 kW workload allocation; actual kilowatt-hours burned over a day live on the meter.

Below, public evidence is split into four buckets: product ratings, deployment guidance, vendor workload results, and independent measurements. Dimensional examples are labeled as illustrations; electrical, cooling, and protection designs follow the purchased SKU manual and OEM parameters.

## 1. Why throughput held when racks dropped from 125 to 90 kW
{: #why-maxlps-keeps-throughput}

[Figure 4 of NVIDIA's MaxLPS technical blog](https://developer.nvidia.com/blog/?p=121508) walks through a GB200 NVL72 inference run: Kimi-K2.5 FP4 on Dynamo and TensorRT-LLM, marked 8K/1K in the chart. Per-GPU TGP drops from 1,200 W to 800 W while reported throughput stays flat. Planned rack allocation falls from 125 kW to 90 kW (marked with an asterisk as an estimate), down 35 kW or 28%.

On paper, that budget fits 125/90−1≈38.9% more racks under the same power allocation before subtracting networking, power-zone boundaries, cooling limits, and integer rack rounding. That measures rack density rather than energy saved; actual utility savings come from metered load. The post also cites roughly 1.5× performance per watt, an independent figure separate from 125/90 and actual AC meter power. A second 136→101 kW case names Vera Rubin in the prose and GB300 in the caption. Because the platform attribution contradicts itself, we set it aside here without tying it to hardware or feeding it into design inputs.

Check the arithmetic on the 72 GPUs: summing TGP settings goes from 86.4 kW to 57.6 kW, a 28.8 kW drop in configured limits. With no tabular breakdown in the post, the remaining 35−28.8=6.2 kW lacks attribution to CPUs, switches, or any single policy. The strongest evidence in the figure is simple: Kimi-K2.5 FP4 kept its throughput at the 800 W setting. What remains unpublished—absolute throughput, full concurrency and SLA, per-phase power and clocks—leaves open how often 800 W actually constrained the GPUs.

Three layers explain how throughput can survive a tighter cap:

1. **Reclaim unused reserve first.** Static MaxP reserves headroom per rack or group. Dynamic Power Software (DPS) watches the configured power topology, GPU/rack telemetry, and policies to bound group budgets and tune GPU limits. When a workload sits below its prior allocation, pulling back the extra headroom leaves speed untouched. That improves allocation efficiency; the electricity bill still tracks actual draw. During synchronized training, when every rack hits heavy compute together, neighbors lack spare headroom to lend.
2. **Cut chip power off the critical path.** WPPS ships pretuned workload power profiles, and APPM applies them to participating GPUs. In memory-bound decode, each step waits on weights, KV cache, or communication, so pushing core voltage and frequency higher yields few extra tokens. As long as HBM, interconnects, and required compute keep up, dialing back excess core headroom costs almost nothing; push past the knee where the critical path waits on compute, and performance bends down sharply. Prefill, high-concurrency decode, long contexts, and different MoE routing all move that knee. That is the general mechanism; Kimi's exact bottleneck and per-knob share await vendor disclosure. [WPPS guide](https://docs.nvidia.com/datacenter/dps/versions/latest/guides/concepts/workload-power-profiles.html) · [GB200 tuning guide](https://docs.nvidia.com/multi-node-nvlink-systems/multi-node-tuning-guide/power-thermals.html)
3. **Scheduling and smoothing handle separate jobs.** Scheduling places requests and phases against available budget. Rack smoothing softens short power swings; sustained compute needs hard power delivery, and lower total energy needs better operating points. Because the public case omits ablations turning off DPS, WPPS, Dynamo, or smoothing individually, per-feature shares plus training, alternate concurrencies, and P99 impact remain to be isolated in testing. [DSX MaxLPS overview](https://docs.nvidia.com/dsx/maxlps/overview) · [Rubin tuning guide](https://docs.nvidia.com/dccpu/vera-mn-perf-tuning-guide/power-thermals.html)

**How I would isolate the cause:** pin firmware, workload, input/output lengths, and SLA, then run three steps in order—sweep fixed power caps, swap only WPPS, and enable dynamic group allocation across two or more racks under one budget. Log **allocation, enforced limit, and metered AC** separately, aligned with core/HBM clocks, HBM throughput, communication wait, per-GPU load, output goodput, TTFT, and TPOT tails. The read is straightforward: lower allocation with flat metered power means reclaimed reserve; lower metered power with flat throughput means a better operating point; flat aggregate throughput with worse P99 misses the same-SLO bar. Those controlled ablations, raw AC waveforms, and full serving configs are the pieces missing from the public blog.

![From chip to facility: metering boundaries, controls, and acceptance signals]({{ '/assets/en/nvidia-power-disclosure-flow.svg' | relative_url }})

## 2. Where NVIDIA puts each kind of number

| Source | Typical published figure | Reading boundary |
| --- | --- | --- |
| GPU spec sheet: max TDP | [H100](https://www.nvidia.com/en-us/data-center/h100/): SXM up to 700 W, NVL 350–400 W, configurable | Single-card rated ceiling; wall AC comes from server or rack measurement. |
| Server manual: max system input | 8-GPU [DGX H100/H200](https://docs.nvidia.com/dgx/dgxh100-user-guide/introduction-to-dgxh100.html) 10.2 kW max; 8-GPU [DGX B200](https://docs.nvidia.com/dgx/dgxb200-user-guide/introduction-to-dgxb200.html) 14.3 kW max; both at 200–240 V AC | Covers host, GPU, switches, storage, fans, and conversion losses; generation-over-generation deltas mix in non-GPU changes. Six 3.3 kW PSUs provide 19.8 kW of redundant capacity rather than operating draw. |
| Rack guide / reference architecture | [Generic DGX GB hardware guide](https://docs.nvidia.com/dgx/dgxgb200-user-guide/hardware.html#power-shelves) cites ~120 kW and a 50–51 V DC busbar; [GB300 NVL72 enterprise RA](https://docs.nvidia.com/reference-architectures/nvl72-ai-factory/components) cites up to 142 kW full rack; [Vera Rubin NVL72 RA](https://docs.nvidia.com/reference-architectures/vera-rubin-nvl72-ai-factory/system-hardware) cites up to 227 kW TDP | Different platforms, configs, and boundaries; procurement follows the OEM BOM, and 227 kW is a TDP figure separate from AC metering. Check inlet voltage, continuous load, and capacity after losing a feed. |
| Operations docs: policy and telemetry | [nvidia-smi](https://docs.nvidia.com/deploy/nvidia-smi/index.html) reports power draw, configurable/enforced limits, and module and memory fields on supported SKUs | Default/Max/Enforced limits are firmware control thresholds; check meters for actual draw and fast transients. Module readings already include CPUs, so read module and board figures separately to avoid double-counting. |
| Benchmarks and papers: workload power and energy | [MLPerf Inference Power](https://mlcommons.org/benchmarks/inference-datacenter/) logs system-under-test wall AC in power-enabled submissions; papers publish node or component traces | Match boundaries when computing efficiency: pair throughput with AC from power-submitted runs, and rank DC node traces, wall AC, and site power in separate lanes. |

Keep the metering boundary explicit: **facility inlet = IT + facility overhead**. IT spans scale-out switches, network and storage racks, and management hosts alongside GPU racks. Inside a GPU rack, power passes through PSUs, the DC busbar, trays, and board regulators, feeding HBM, CPUs, NVSwitches, and NICs beyond the GPU dies. Liquid cooling pulls most of the heat, while PSUs and switch modules still leave residual air load; assign CDUs, pumps, and fans to their actual metered denominator. PUE is a matched-boundary energy ratio: design PUE works for initial site budgets, whereas short transient multipliers require dedicated dynamic measurement.

## 3. Why power profiles diverge across workloads

Dynamic power from transistors to servers roughly tracks **α·C·V²·f** (switching activity, capacitance, voltage, and frequency), plus leakage and fixed domain overheads. Tensor Core compute, HBM bandwidth, and frequent collectives heat different parts of the box. A bare GPU "busy" percentage hides whether arithmetic is running or memory and network stalls are holding the line.

| Workload | What to watch |
| --- | --- |
| Steady pretraining, GEMM stress | Tensor busy, core/memory clocks, thermal/throttling events, and sustained PDU draw; size continuous cooling from steady full load rather than iteration averages. |
| MoE, gradient sync, checkpoint and full restart | Interleaved compute, fabric, CPU, NIC, and SSD activity. Watch cross-rack correlation on synchronized starts, stops, and shifts back from comms to compute; separate fast ramps from average energy. |
| Prefill, low/high-concurrency decode | Prefill concentrates arithmetic. Decode swings with batch, KV length, weight/activation quantization, expert routing, and network; power can match or exceed prefill, and the best profile shifts with it. |
| Disaggregated P/D and agent RL | Inference, sandboxes/CPU, and training may occupy separate pools. Time-align and meter every pool and fabric separately to see total job energy. |

- **Independent single-node measurement:** The [LBNL H100 HGX paper](https://arxiv.org/html/2412.08602v1) measured Llama2-13B on an 8-GPU node at 7.92 kW median and 8.42 kW observed peak; simultaneous CPU+GPU stress peaked at 8.48 kW. The paper used 10.2 kW as its rated reference, leaving rated margin in node supply design. On paired ResNet runs, a larger batch pushed median power from 4.68 kW to 6.26 kW yet cut total energy from 123 kWh to 30 kWh. Bills integrate power over time, so faster, higher-watt runs can use far less energy.
- **0.1-second workload traces:** The [NLR paper](https://arxiv.org/html/2604.07345v1) compared training, fine-tuning, and inference on an H100 cluster. Single-node offline Llama-3 70B inference flattened near 2.8 kW around 325 input prompts, with output caps shifting runtime sharply. Those numbers characterize H100 workloads (re-measure for GB200/GB300). Whole-site figures in the paper are simulated, and 0.1 s sampling tracks hundred-millisecond swings; sub-millisecond spikes call for faster instruments.

## 4. Caps, profiles, smoothing, and protection are separate knobs

| Control | Mechanism | What to verify with the vendor |
| --- | --- | --- |
| GPU / module power cap | Uses performance states to constrain a scoped power metric; dipping below the workload knee cuts throughput or inflates tail latency | Target scope, window, range, enforced value, and precedence under conflicting policies. |
| WPPS / CPU–GPU Power Steering | Picks workload operating points or shifts a shared budget toward the domain that needs it most | Supported products, firmware, and schedulers; impact on CPU data path, memory clocks, and networking. |
| DPS / group budgets | Reallocates power inside a validated topology; control software handles budgets while relays and switchgear handle protection | Fallback and shedding behavior on controller loss, stale telemetry, single-feed loss, and synchronized ramps. |
| Rack smoothing | Limits inlet ramp-up and drop-off slew rates; short-term storage bridges a few seconds of load-versus-grid gap | Up/down slew limits, hold-up duration, state of charge and recharge, thermal faults, and depleted-storage behavior. |
| DCGM Targeted Power + facility protection | The former validates sustained power health; switchgear and facility controls safeguard the plant | Add dedicated start/stop transient scenarios and independent metering; sustained matrix stress covers steady-state health. |

Quick dimensional math (illustrative): if load temporarily draws 50 kW above the inlet for 2 s, ideal storage supplies 100 kJ≈27.8 Wh. Energy sounds tiny, yet peak output still has to hold 50 kW; back-to-back events before recharge drain smoothing headroom fast. [DCGM Targeted Power](https://docs.nvidia.com/datacenter/dcgm/latest/reference/diagnostics/plugins/targeted-power.html) · [DPS and facility responsibilities](https://docs.nvidia.com/dsx/maxlps/overview)

**Telemetry hookup:** on supported hardware, board Average Power Draw reports the trailing 1 s mean. Instant returns the latest cached reading, so polling at 1 ms repeats samples. Use NVML/DCGM, BMC, and PDU data to cross-check second-level trends; put an isolated, bandwidth-specified power-quality analyzer at the rack inlet for short transients, and use vendor-supported test points for board VR rails. Log bandwidth, sampling and aggregation windows, and clock skew so instrument response matches the transients you care about. For details, see the [LLMNews telemetry explainer]({{ '/en/2026/12/02/nvidia-gpu-nvlink-roce-telemetry/' | relative_url }}).

## Practical guide: which write interfaces NVIDIA exposes
{: #nvidia-power-control-interfaces}

Separate four actions up front: reading power is telemetry, setting a cap constrains firmware, picking a profile or slew rate tunes control behavior, and switching power or tripping circuits sits on a separate operations plane. NVIDIA documents entry points for the first three; rack AC kW caps, supply voltage, and breaker protection stay OEM-managed without a universal cross-vendor write interface. The matrix below summarizes published documentation:

| Layer / entry point | What it changes | Permissions, scope, and checks |
| --- | --- | --- |
| **GPU, in-band CLI and NVML** | `nvidia-smi -i <GPU-UUID> -pl <W> --scope=0` sets the GPU ceiling; code calls `nvmlDeviceSetPowerManagementLimit_v2` or the legacy API. CLI takes **W**; NVML limit takes **mW**. | Supported devices, root/admin, and device-reported range only. Read `nvidia-smi -q -d POWER` or `nvmlDeviceGetPowerManagementLimitConstraints` first, then track requested, enforced/current, and measured draw separately. Writes live for the current driver load and vanish on reboot or unload; persistence mode only keeps the driver resident while idle. |
| **Grace Blackwell / Grace Hopper module** | On supported platforms, `-pl … --scope=1` sets the module ceiling (CPUs, GPUs, and participating parts under steering); `--scope=2` sets the GPU base reservation, letting GPUs borrow above base up to the ceiling. | NVIDIA recommends the module scope on Grace Hopper/Blackwell. Check the local driver and module range; use the module figure for tray ceilings rather than summing GPU caps. Locking core/memory clocks is a separate, model-restricted control (Hopper memory lock uses a deferred path) and locks frequency alone. |
| **Server, DGX B200 out-of-band BMC** | Redfish reads GPU `EnvironmentMetrics.PowerLimitWatts`; system allocation policy writes use OEM `/redfish/v1/Managers/BMC/NodeManager/Domains`, which documents a **POST** path plus `Limit` and `PercentageOfDomainBudget`. The B200 guide also lists vendor-specific IPMI system-cap read/write examples. | `Reading` is measured and `SetPoint` is configured; check docs for PATCH support since GET implies readability only. BMC privileges sit apart from OS root. Inspect domain enable/active state and Min/Max; allocation shares above 100% error out. `PSUPolicies` is read-only and tracks active PSU count. OEM paths, domain IDs, and IPMI commands apply specifically to that B200 model. |
| **GPU/module smoothing and workload profiles** | `nvidia-smi power-smoothing` picks presets, toggles the feature, and edits TMP floor percentage, up/down ramps (**mW/s**), and downward hysteresis (**ms**). `nvidia-smi power-profiles` lists WPPS, writes requested profiles, and reads enforced profiles; APPM or schedulers can manage them. | Confirm hardware support and admin access on the target box. Smoothing uses in-band privilege levels 0/1/2; related DCGM telemetry fields require 1/2 (configurable via supported Redfish policy). WPPS writes need root/admin or a dedicated capability; conflicts separate requested from enforced. TMP floor sets a floor relative to module ceiling. |
| **Node and rack groups, DSX MaxLPS / DPS** | On an imported, active power topology, `dpsctl resource-group` creates/enables groups and switches policy bundles, while `dpsctl gpu-policy` pushes per-GPU ceilings inside an active group. Supports shared group GPU budgets or per-node caps, plus Slurm integration. | Requires authenticated DPS and valid topology/permissions. Calls can be asynchronous: pass `--sync` or poll the operation ID and check `node_statuses` per node. Expanding a group may borrow from other groups by default; during validation, add `--strict-policy` and `--allow-reprovision=false`. Targets logical group budgets, leaving physical breakers and UPS systems to facility gear. |
| **Physical rack and power hardware, NVL72 / OEM** | The Rubin tuning guide outlines coordination between rack smoothing and the rack power controller. NVIDIA Infra Controller documents the Redfish/HTTPS path from RMS to the power-shelf controller plus high-level power-state calls. | Power state, shelf telemetry, and rack inlet capping are three distinct jobs. The RMS power-shelf backend explicitly rejects `AcPowercycle`. Ask the SKU's OEM directly for supported rack-controller hooks, storage slew limits, BMS/EPMS integration, permissions, and fault behavior. |

References: [nvidia-smi options and fields](https://docs.nvidia.com/deploy/nvidia-smi/index.html) · [NVML limits and persistence](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceQueries.html) · [DGX B200 power capping](https://docs.nvidia.com/dgx/dgxb200-user-guide/power-capping.html) · [DGX B200 Redfish](https://docs.nvidia.com/dgx/dgxb200-user-guide/redfish-api-supp.html#power-capping) · [DCGM field IDs](https://docs.nvidia.com/datacenter/dcgm/latest/dcgm-api/dcgm-api-field-ids.html) · [DPS resource groups](https://docs.nvidia.com/datacenter/dps/versions/latest/guides/tasks/managing-resource-groups.html) · [Rubin power tuning](https://docs.nvidia.com/dccpu/vera-mn-perf-tuning-guide/power-thermals.html) · [RMS support boundaries](https://docs.nvidia.com/infra-controller/documentation/architecture/backends/rms).

Programmatic interfaces also include the [NVML smoothing API](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlPowerSmoothing.html) (`nvmlDevicePowerSmoothingSetState`, `nvmlDevicePowerSmoothingActivatePresetProfile`, `nvmlDevicePowerSmoothingUpdatePresetProfileParam`) and the separate [NVML workload power profile API](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlPowerProfiles.html) (`nvmlDeviceWorkloadPowerProfileGetCurrentProfiles` for reads and the newer `nvmlDeviceWorkloadPowerProfileUpdateProfiles_v1` for writes). Confirm actual SKU write support directly on the deployed host.

### Why a successful host write still lands at a lower limit

On DGX B200, NVIDIA documents three limit sources: VBIOS max TGP, in-band `nvidia-smi`, and out-of-band SMBPBI. The GPU PMU enforces the most conservative one. If a job asks for 800 W while current chassis supply allows that card 562 W, 562 W wins immediately—firmware takes the minimum rather than averaging the two. That 562 W figure comes from the B200 guide's system-capping readback example.

Two other boundaries get conflated often: GPU software windows govern board power, while upstream switchgear handles AC hard protection. The B200 Redfish example shows a 200–1,000 W resource range, noting that its minimum setting leaves wall AC unbounded; it applies to that B200 example, whereas the GB200 NVL72 chart's 1,200 W sits on a different platform. Always compare matching BOMs, firmware, topologies, scopes, and measurement windows.

### Rollout order: read first, test small, keep one writer

1. **Discover and baseline:** map GPU UUID/PCI IDs to chassis assets and rack positions; capture model, VBIOS, driver/BMC versions, plus default, requested, enforced, and measured draw. Check writable BMC schemas, RBAC, and how PSU policies shift on A/B feed loss. Turn on certificate verification and split read and write accounts.
2. **Test on a small lab rack:** inside an approved non-production window, run reversible single-variable power sweeps from vendor presets, then validate module steering, host profiles, and group allocation separately. At cluster scale, verify configs and caps computed by [DPS Shadow Mode](https://docs.nvidia.com/datacenter/dps/versions/latest/guides/tasks/shadow-mode.html)—enabled at startup, global Shadow Mode computes limits without writing hardware, so real energy savings get measured once writes turn on—before opening write control. Leave one writer per device so Slurm jobs, auto-optimizers, and manual commands stay out of each other's way.
3. **Verify limits, protection, and recovery together:** read back enforced limits after every write, align independent BMC/PDU metering, SLOs, alarms, and clocks, and drill reboots, driver reloads, controller disconnects, single-feed loss, and cooling derating. Record legacy policies and authorized rollback paths in the SOP. Expose approved profiles to jobs; keep power distribution and sub-millisecond hardware protection with the facilities team within vendor ratings.

## 5. From press numbers to site sizing: three-stage acceptance checklist
{: #customer-checklist}

| Stage | Required data and test cases | Exit criterion |
| --- | --- | --- |
| Design / pre-contract | Exact OEM/BOM, continuous rack AC input, peaks/durations/up-down ramps, per-phase current and PF, single-feed and PSU fault derating, ambient power conditions; liquid inlet/outlet temps, flow, pressure drop, liquid heat share, and residual air heat | Signed feasibility inputs from design and facilities teams; power paths sized to continuous fault-condition ratings. |
| Lab / FAT | Same model, precision, software, concurrency, ISL/OSL, request mix, and quality; power-cap sweeps. Sustained stress, synchronized start/pause/resume on long training, MoE, P/D, cold cache starts, and network stress | SLO-compliant tok/s/kW, useful J/training token, or kWh to target quality with P50/P95/P99; compare watts at matched throughput points. |
| Site / SAT | Normal, feed loss, cooling derating, control-plane loss, and fallback; synchronized upstream and group AC traces plus phase RMS and peaks; periodic mixed-workload replay | Locked enforceable group budgets and conservative fallback. Re-verify whenever workload mix shifts, covering multi-rack concurrency and co-location. |

**Dimensional check (illustrative):** suppose a rack draws 142 kW active AC on balanced 400 V three-phase power at PF 0.95. Line current `I = P/(√3×V×PF)` comes out to roughly **216 A** (breaker sizing adds margin and code requirements). Assuming 90% of that heat goes into ambient-temperature water across a 10 K rise at 4.18 kJ/(kg·K), flow is roughly **3.06 kg/s ≈ 184 L/min**, leaving **14.2 kW** for other heat paths. Actual designs adjust for coolant, inlet temperature, pressure drop, altitude, electrical codes, and OEM derating.

Specs draw the ceiling, workload tests find the cheapest operating point, and fault plus synchronized-peak tests decide whether that point belongs in the capacity plan. The transferable takeaway from 125→90 is that layered method, not the 90 kW number itself.
