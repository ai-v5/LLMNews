---
title: "How NVIDIA Reports Power, from GPUs to AI Factories"
date: 2026-12-05T12:16:00+08:00
last_modified_at: "2026-12-05"
summary: "Why GB200 held inference throughput at an 800 W GPU setting, which rack power numbers are estimates, and what customers should measure before sizing a site."
section: explainer
label: "Infrastructure & Power"
tags: [NVIDIA, Power, Data Center, MaxLPS]
demo: false
permalink: /en/2026/12/05/nvidia-power-disclosure-maxlps/v1/
translated_on: "2026-12-05"
source_sha256: df38fdda7dabeaafc1dda1e303ca3c9974afb3e6d78e23b0f1d58b890a7658ae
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
layout: post
lang: en
version_of: /en/2026/12/05/nvidia-power-disclosure-maxlps/
alternate: /2026/12/05/nvidia-power-disclosure-maxlps/v1/
---

## The short answer: one rack can have three valid power numbers

**Design the facility for the engineering and fault envelope, operate IT on enforceable allocations, and pay for the energy the meter actually records.** NVIDIA product sheets, reference architectures, tuning guides, and benchmarks answer different questions. A rack described as 120 kW and one given a 90 kW workload allocation are not necessarily two different racks. Neither implies that the rack consumes that many kilowatt-hours every hour.

This report distinguishes product ratings, deployment guidance, vendor workload results, and independent measurements. Worked examples are not electrical or cooling specifications for the purchased SKU.

## 1. Why did throughput survive the move from 125 to 90 kW?
{: #why-maxlps-keeps-throughput}

[NVIDIA's MaxLPS technical blog, Figure 4](https://developer.nvidia.com/blog/?p=121508), gives the GB200 NVL72 example: **Kimi-K2.5 FP4** under Dynamo and TensorRT-LLM, with the figure marked 8K/1K. It explicitly lowers the **per-GPU TGP setting from 1,200 W to 800 W** while showing the same throughput. Provisioned rack power drops from 125 kW to **90 kW, explicitly an estimate in the figure's footnote**. This is 35 kW or **28%** less allocation, equivalent to **125/90−1≈38.9%** more theoretical rack slots within the same allocation, before networking, power groups, cooling, and integer constraints. It is not a metered energy reduction. The prose also reports about **1.5×** performance per watt, a different result that cannot be derived from 125/90 or used to reconstruct actual AC watts. For the separate 136→101 kW example the prose says Vera Rubin and the figure says GB300. We do not attach a hardware identity to that result or use it as a design input.

The sum of the 72 GPU TGP settings is **86.4→57.6 kW**, a 28.8 kW change. That is arithmetic on settings, not board or AC measurement. The remaining 35−28.8=6.2 kW cannot be attributed to CPUs, switches, or any policy without a measured breakdown. **The strongest evidence is not merely that some reserve was removed: the figure shows that its inference workload held throughput at the 800 W setting.** It does not disclose absolute throughput, full concurrency and SLO, per-phase power and clocks, or how often the 800 W setting actually constrained a GPU.

Three mechanisms explain how the outcome can happen:

1. **Recover allocation the workload was not using.** Static MaxP reserves headroom by rack or group. Dynamic Power Software (DPS) tracks the configured power topology and GPU/rack telemetry and enforces policy through group budgets and GPU limits. If the workload already fits below the smaller allocation, recovering the unused headroom need not slow it. That is better provisioning, not proportional energy savings. Synchronized training cannot depend on neighboring racks being idle when they all enter a heavy phase.
2. **Cut power outside the application critical path.** NVIDIA's workload profiles (WPPS) provide pretuned operating points; APPM can apply them to participating GPUs. In a common memory-bound decode regime, tokens are waiting for weights, KV, or communication, so a higher core frequency and voltage may buy little throughput. A lower core operating point can help if memory, interconnect, and necessary compute remain sufficiently fast. Past the knee, throughput or tail latency degrades. Prefill, heavy batching, long contexts, and MoE routing change the knee. **This is a mechanism, not disclosure of the Kimi run's bottleneck profile or its individual gains.** [WPPS guide](https://docs.nvidia.com/datacenter/dps/versions/latest/guides/concepts/workload-power-profiles.html) · [GB200 tuning](https://docs.nvidia.com/multi-node-nvlink-systems/multi-node-tuning-guide/power-thermals.html)
3. **Scheduling and smoothing solve different problems.** Scheduling can map phases and requests to available budget; rack smoothing buffers short input-power changes but cannot supply sustained compute or guarantee lower energy. No public ablation isolates DPS, WPPS, Dynamo, or smoothing in this comparison. The result is not a promise of identical training performance, arbitrary concurrency, or the same P99 SLO. [DSX MaxLPS controls](https://docs.nvidia.com/dsx/maxlps/overview) · [Rubin tuning](https://docs.nvidia.com/dccpu/vera-mn-perf-tuning-guide/power-thermals.html)

**How to test the cause:** fix firmware, workload, lengths and SLO. Sweep caps with the original profile, change only WPPS next, and then enable dynamic allocation across multiple racks under the same power group. Record **allocation, enforced limit, and metered AC power separately**. Align clocks, HBM throughput, communication wait, GPU load, goodput and tail TTFT/TPOT. A lower allocation with unchanged actual draw is recovered reserve; less metered power with a flat throughput curve supports an improved operating point. Unchanged aggregate throughput with worse P99 is not a same-SLO win. The public comparison does not include these full ablations, raw AC waveforms, or the complete serving setup.

![From chip to facility: metering boundaries, controls, and acceptance signals]({{ '/assets/en/nvidia-power-disclosure-flow.svg' | relative_url }})

## 2. Where NVIDIA publishes each number

| Public source | Example | What it does not mean |
| --- | --- | --- |
| GPU product specification: maximum TDP | [H100](https://www.nvidia.com/en-us/data-center/h100/): SXM up to **700 W**, NVL **350–400 W**, configurable. | Not a standalone bare-die measurement or a whole-system wall number. |
| Server manual: maximum system input | Eight-GPU [DGX H100/H200](https://docs.nvidia.com/dgx/dgxh100-user-guide/introduction-to-dgxh100.html) **10.2 kW max** and eight-GPU [DGX B200](https://docs.nvidia.com/dgx/dgxb200-user-guide/introduction-to-dgxb200.html) **14.3 kW max**, both specified under **200–240 V AC** input. | Includes host, GPU, switches, storage, fans, and power conversion. Their difference is not a per-GPU measurement. Six 3.3 kW PSUs do not mean 19.8 kW in operation. |
| Rack manual/reference architecture | The [generic DGX GB hardware guide](https://docs.nvidia.com/dgx/dgxgb200-user-guide/hardware.html#power-shelves) states about **120 kW** and describes a **50–51 V DC** busbar. The [GB300 NVL72 enterprise RA](https://docs.nvidia.com/reference-architectures/nvl72-ai-factory/components) says **up to 142 kW** for the full rack. The [Vera Rubin NVL72 RA](https://docs.nvidia.com/reference-architectures/vera-rubin-nvl72-ai-factory/system-hardware) says **up to 227 kW TDP**. | Different platforms, configurations, and boundaries. A generic guide cannot cover every OEM BOM; 227 kW TDP is not an AC meter reading. Confirm the inlet voltage, continuous draw, and capacity after losing a feed. |
| Operations documentation: policy and telemetry | [nvidia-smi](https://docs.nvidia.com/deploy/nvidia-smi/index.html) lists measured draw, configurable/enforced limits, and supported module and memory fields. | Default, max, and enforced limits are control values, not measured draws or proof that no short transient occurs. Do not add board power to a module reading that already includes it. |
| Benchmarks and papers: workload power and energy | [MLPerf Inference Power](https://mlcommons.org/benchmarks/inference-datacenter/) reports system-under-test wall AC for submissions with power data. Research may publish node or component traces. | Do not divide throughput from a non-power submission by TDP, or rank DC-node and site-level figures against wall-AC results. |

The **facility inlet** covers IT plus facility overhead. IT also includes scale-out switches, standalone network and storage racks, and management equipment. In the GPU rack, power flows through the shelf, DC busbar, trays and board regulators; CPUs, HBM, NVSwitches and NICs consume power alongside the GPU dies. Direct liquid cooling does not imply zero residual air load from power shelves, switching or other components. Account for CDUs, pumps and fans at the actual meter boundary. PUE is a ratio of energies across matched boundaries; a specified design PUE may inform an initial site budget, but annual PUE is not a transient multiplier.

## 3. Why workloads draw differently, and what tests show

Dynamic switching power is roughly **α·C·V²·f**, with activity, capacitance, voltage and frequency all in play, plus leakage and fixed domain overheads. High Tensor Core occupancy, saturating HBM, and frequent network collectives stress different components. A GPU “busy” percentage does not tell you which one is working or what is stalling.

| Workload | What to observe |
| --- | --- |
| Steady pretraining and GEMM stress | Tensor activity, core and memory clocks, thermal/throttle events, sustained PDU readings. Iteration-average power does not by itself characterize sustained cooling demand. |
| MoE, gradient sync, checkpoint and full restart | Compute, fabrics, CPU, NIC and SSD alternate. Observe correlated rack changes on job start/stop and when ranks move from communication to computation together. Fast variations and average energy are separate. |
| Prefill and low/high-concurrency decode | Prefill often concentrates arithmetic. Decode may shift with batch, KV length, quantization, expert routing and network. It is not always lower power, and a single profile need not win everywhere. |
| Disaggregated prefill/decode and agent RL | Inference, sandbox/CPU and training can be separate pools. Align and meter pools and networking separately: savings in one pool are not savings for the entire job. |

- **Independent single-node test.** The [LBNL team's eight-GPU H100 HGX study](https://arxiv.org/html/2412.08602v1) measured **7.92 kW** median and **8.42 kW** observed maximum for Llama2-13B; concurrent CPU and GPU stress had an **8.48 kW** observed maximum. The paper's rated reference was **10.2 kW**, not permission to size every H100 node at 8.48 kW. For its paired ResNet runs, a larger batch increased median power from **4.68 to 6.26 kW** while total energy fell from **123 to 30 kWh**. The bill follows the integral, not the highest reading.
- **0.1-second workload traces.** The [NLR paper](https://arxiv.org/html/2604.07345v1) samples H100 training, fine-tuning, and inference. Its single-node offline Llama-3 70B workload approached **2.8 kW** around 325 prompts; the output token limit also materially affected runtime. These are available workload profiles, not a GB200/GB300 power table. Whole-site results in the paper are simulations, and a **0.1 s** trace does not establish sub-millisecond spikes.

## 4. Caps, profiles, smoothing, and electrical protection are different controls

| Control | What it does | What to ask the vendor |
| --- | --- | --- |
| GPU/module power cap | Manages performance states against a power limit; caps below the workload knee can reduce throughput or worsen tail latency. | Scope, window, range, enforced limit, and precedence when policies conflict. |
| WPPS / CPU–GPU power steering | Chooses workload-specific operating points or shifts a shared budget across domains. | Supported product, firmware and scheduler; CPU data path, memory clock and network effects. |
| DPS / group budgets | Reallocates capacity within a validated power topology. It is not a protective relay. | Fallback on control loss, stale telemetry, feed failure, and synchronized ramp. |
| Rack smoothing | Limits input ramps and drops. Temporary energy storage can decouple load from upstream demand briefly. | Up/down slew, duration, state of charge, recharge, and depleted/fault behavior. |
| DCGM Targeted Power and facility protection | The former tests sustained power health; facility controls and physical protection safeguard the electrical system. | Sustained matmul is not a start/stop transient test. Agree on transient scenarios and independent metering. |

A sizing intuition, not an NVIDIA specification: if the load temporarily needs **50 kW** more than the input can supply for **2 seconds**, storage must ideally provide **100 kJ≈27.8 Wh**. The energy looks small, but it still needs to supply 50 kW; repeated events before recharge can exhaust the margin. [DCGM Targeted Power](https://docs.nvidia.com/datacenter/dcgm/latest/reference/diagnostics/plugins/targeted-power.html) · [DPS and facility responsibilities](https://docs.nvidia.com/dsx/maxlps/overview)

**Metering and telemetry:** on supported devices, board Average Power Draw covers the last **one second**. Instant is the latest measurement, not a stream of independent 1 ms readings just because it is polled at 1 ms. Compare NVML/DCGM, BMC, and PDU for operational trends. Use an appropriately isolated, specified-bandwidth power-quality instrument at the rack inlet for fast transients; internal VR rails need vendor-supported test points. Record instrument bandwidth, sample and aggregation windows and clock alignment. See the [LLMNews telemetry explainer]({{ '/en/2026/12/02/nvidia-gpu-nvlink-roce-telemetry/' | relative_url }}).

## Practical guide: which NVIDIA interfaces can write settings?
{: #nvidia-power-control-interfaces}

**Differentiate four operations:** reading power is telemetry; setting a limit constrains firmware; changing a profile or slew rate modifies control behavior; switching feeds and protecting circuits belong to a separate operational path. NVIDIA documents several ways to do the former, but **does not offer a cross-OEM universal interface for arbitrary rack AC kW, input voltage, or electrical protection settings**. This is a review of documented interfaces, not a report of writes to live hardware.

| Layer and entry point | What it can change | Access, scope and verification |
| --- | --- | --- |
| **GPU, in-band CLI and NVML** | `nvidia-smi -i <GPU-UUID> -pl <W> --scope=0` writes the GPU ceiling. Software can call `nvmlDeviceSetPowerManagementLimit_v2` or the older API. The CLI takes **W**; the NVML limit value uses **mW**. | Supported devices, root/admin, and device-reported allowed range only. Query `nvidia-smi -q -d POWER` or `nvmlDeviceGetPowerManagementLimitConstraints`. Read requested, enforced/current, and measured draw separately. NVML documents that the change does not survive reboot or driver unload; persistence mode prevents idle driver unload, not loss on reboot. |
| **Grace Blackwell / Grace Hopper module** | On supported platforms, `-pl … --scope=1` sets a whole-module ceiling across participating CPUs, GPUs, and other components. `--scope=2` sets GPU base reservation, **not a ceiling**: power steering can allocate above base subject to ceiling and other limits. | NVIDIA recommends the module scope on Grace Hopper/Blackwell. Check the installed module and driver, and do not mistake a GPU-only cap or the sum of GPU limits for a tray cap. Locking core/memory clocks is a separate platform-specific feature; Hopper uses a deferred memory-lock path. Clock locking is not power locking. |
| **Server, DGX B200 out-of-band BMC** | Redfish can read `EnvironmentMetrics.PowerLimitWatts` for a GPU. Its OEM `/redfish/v1/Managers/BMC/NodeManager/Domains` documents a **POST** for custom allocation policies and fields such as `Limit` and `PercentageOfDomainBudget`. The B200 guide also documents vendor-specific system cap reads/writes via IPMI. | `Reading` is measured and `SetPoint` is a setting; **GET does not prove a field is PATCHable**. BMC management permissions are separate from OS root. Verify active/enforced policy and the domain min/max; shares over 100% cause errors. `PSUPolicies` is **read-only** and policies depend on active PSUs. Do not reuse OEM paths, domain IDs, or IPMI commands on other generations or vendors. |
| **GPU/module smoothing and workload profiles** | `nvidia-smi power-smoothing` selects presets, enables/disables the feature and edits TMP floor percentage, up/down ramps (**mW/s**) and downward hysteresis (**ms**). `nvidia-smi power-profiles` discovers WPPS, writes requested profiles, and reads enforced profiles. APPM or schedulers can manage profiles. | Check hardware and administrator access. Smoothing also has in-band privilege levels 0/1/2; relevant DCGM fields require 1/2, configurable through supported Redfish policy. Those DCGM fields are telemetry, not setters. WPPS writes need root/admin or the dedicated capability; requested and enforced profiles can differ. TMP floor is relative to the module ceiling, not an energy-saving switch or a rack-input waveform SLA. |
| **Node groups and rack groups, DSX MaxLPS / DPS** | On an active imported power topology, `dpsctl resource-group` creates/activates groups and switches policy bundles. `dpsctl gpu-policy` can set per-GPU ceilings for a node in an active group. Shared GPU budgets or per-node caps are supported; there is also Slurm integration. | Requires authenticated DPS and configured topology/access. Operations may be asynchronous; use `--sync` or read the operation ID and each node in `node_statuses`. Additions may reprovision other groups by default. Test with `--strict-policy` and `--allow-reprovision=false` when appropriate. This is a logical budget, not a write to the physical rack breaker or UPS. |
| **Physical rack and power equipment, NVL72 / OEM** | The Rubin tuning guide describes coordination between rack smoothing and the rack power controller. NVIDIA Infra Controller documents RMS talking Redfish/HTTPS to the power-shelf controller and higher-level power-state operations. | **Power state, shelf monitoring, and rack input capping are three distinct operations.** The public RMS documentation does not establish a universal “write 90 kW AC” interface; its power-shelf backend explicitly rejects `AcPowercycle`. Request supported OEM interfaces, rights and failure behavior for the exact rack controller, storage slew limits, BMS/EPMS integration, and hardware protection. |

Sources: [nvidia-smi options and fields](https://docs.nvidia.com/deploy/nvidia-smi/index.html) · [NVML limit writing and persistence](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceQueries.html) · [DGX B200 power capping](https://docs.nvidia.com/dgx/dgxb200-user-guide/power-capping.html) · [DGX B200 Redfish](https://docs.nvidia.com/dgx/dgxb200-user-guide/redfish-api-supp.html#power-capping) · [DCGM fields](https://docs.nvidia.com/datacenter/dcgm/latest/dcgm-api/dcgm-api-field-ids.html) · [DPS resource groups](https://docs.nvidia.com/datacenter/dps/versions/latest/guides/tasks/managing-resource-groups.html) · [Rubin power tuning](https://docs.nvidia.com/dccpu/vera-mn-perf-tuning-guide/power-thermals.html) · [RMS support boundaries](https://docs.nvidia.com/infra-controller/documentation/architecture/backends/rms).

For programmatic profile management, NVML also documents [smoothing state, preset activation and parameter updates](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlPowerSmoothing.html): `nvmlDevicePowerSmoothingSetState`, `nvmlDevicePowerSmoothingActivatePresetProfile`, and `nvmlDevicePowerSmoothingUpdatePresetProfileParam`. The separate [workload power profile API](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlPowerProfiles.html) lists `nvmlDeviceWorkloadPowerProfileGetCurrentProfiles` and the newer `nvmlDeviceWorkloadPowerProfileUpdateProfiles_v1`. Presence in a header or SDK does not establish support or write privileges on the deployed SKU.

### Why can the host write succeed but the effective limit still be lower?

For DGX B200, NVIDIA documents **maximum VBIOS TGP, in-band nvidia-smi, and out-of-band SMBPBI** as sources. The GPU PMU picks the most conservative effective policy. For example, if a job requests 800 W but the chassis allows a GPU 562 W under current conditions, **acceptance does not grant 800 W** and the firmware does not average the two caps. 562 W is an actual readback example in the B200 guide for system capping, not a measured comparison against 800 W. GPU software limits do not replace AC protection. The guide's **200–1,000 W** Redfish example is a resource range for that B200 example; the guide warns that the minimum setting does not bound measured consumption. It does not explain the GB200 NVL72 figure's 1,200 W setting. Compare matching BOM, firmware, scope and window.

### Recommended rollout: read first, test narrowly, and use one policy writer

1. **Discover and baseline.** Map GPU UUIDs/PCI IDs to chassis and rack locations. Record VBIOS, driver and BMC versions, defaults, requested and enforced limits, and measured draw. Confirm writable BMC schema, role based access, and what PSU policy changes upon A/B failure. Verify certificates and split read and write accounts.
2. **Stage on a small, approved non-production group.** Start from vendor presets and sweep one knob at a time with rollback. Test module steering, workload profiles, and group allocation separately. Validate configuration and [DPS Shadow Mode](https://docs.nvidia.com/datacenter/dps/versions/latest/guides/tasks/shadow-mode.html) before granting write control. Global Shadow Mode is chosen at startup and calculates settings without writing them, so it does not measure real savings. Do not let Slurm jobs, an optimizer, and manual commands compete for the same devices.
3. **Verify enforcement, protection, and recovery.** Read back after writing, align independent BMC/PDU readings, SLO, alarms and clocks, and test driver reload/reboot, controller loss, single-feed loss and cooling derating. Document previous policy and authorized rollback. **Expose only approved profiles to jobs.** Facilities own electrical protection and power distribution; an API acknowledgment or BMC polling is not sub-millisecond protection.

## 5. What customers should ask for and verify
{: #customer-checklist}

| Stage | Required evidence and cases | Decision |
| --- | --- | --- |
| Design and contracting | Exact OEM/BOM; sustained rack input AC, excursions/durations and up/down ramp; per-phase current and PF; feed or PSU loss derating; inlet temperatures, coolant flow, pressure drop, liquid heat share and residual air heat. | Facility and engineering teams own the design inputs. Without continuous ratings under faults, do not shrink power paths from a software average. |
| Lab acceptance / FAT | Same model, precision, software, concurrency, ISL/OSL, request mix and quality. Sweep caps; test sustained stress, synchronized start/pause/restart, MoE, P/D, cold caches and network load. | Report SLO-compliant tok/s/kW, useful J/training token or kWh to target quality, with P50/P95/P99. Do not compare watts at different throughputs. |
| Site acceptance / SAT | Normal, feed loss, cooling derate, control loss, and fallback. Synchronized upstream and group AC traces, plus phase RMS and peaks; replay realistic workload mixes. | Sign off enforceable group budgets and conservative fallback. Revalidate when workload mix changes; a single rack average or smooth load is insufficient. |

**Dimensional check, not equipment selection.** Assume a rack takes 142 kW active AC, balanced three-phase 400 V line-to-line, PF 0.95. I = P/(√3×V×PF) gives about **216 A** per phase, not a breaker rating. Assume **90%** of 142 kW is captured as heat by water across **10 K**, at 4.18 kJ/(kg·K). The flow is about **3.06 kg/s≈184 L/min**, with **14.2 kW** still requiring another heat path. Coolant, inlet conditions, pressure drop, altitude, codes and vendor derating change the real design; 90% is not a published SKU specification.

**The decision rule:** use specifications for the envelope, workload traces to find the efficient point, and synchronized peaks and failure tests to decide whether that point may enter the capacity plan. Adopt the method behind 125→90, not the 90 kW number itself.

Sources checked through December 5, 2026. This LLM-assisted technical analysis distinguishes vendor reports, independent measurements, and hypothetical calculations. It does not replace OEM guidance or qualified electrical and cooling design.
