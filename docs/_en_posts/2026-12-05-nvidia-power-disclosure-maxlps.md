---
title: "How NVIDIA Reports Power, from GPUs to AI Factories"
date: 2026-12-05T12:16:00+08:00
last_modified_at: '2026-12-26'
summary: "Why GB200 held inference throughput at an 800 W GPU setting, which rack power numbers are estimates, and what customers should measure before sizing a site."
section: explainer
label: "Infrastructure & Power"
tags: [NVIDIA, Power, Data Center, MaxLPS]
demo: false
permalink: /en/2026/12/05/nvidia-power-disclosure-maxlps/
translated_on: '2026-12-26'
source_sha256: 818b1e62b57e5ce170a3f1b6776a1b9948b91945ba6a617899180ca6f0647937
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
editorial_version: v2
---

## Three rack power figures serve design, operations and billing

Build the facility for its engineering and fault envelope, run IT on enforceable budgets, and pay for metered energy. NVIDIA's product sheets, reference architectures, tuning guides and benchmarks cover those distinct questions: the same rack can be rated at 120 kW and given a 90 kW workload allocation without either figure describing actual kilowatt-hours burned each hour.

Keep product ratings, deployment guidance, vendor workload results and independent measurements separate. The worked examples here illustrate dimensions; electrical and cooling designs follow the purchased SKU.

## 1. Throughput held as allocation fell from 125 to 90 kW
{: #why-maxlps-keeps-throughput}

Per-GPU TGP drops from 1,200 W to 800 W in [NVIDIA's MaxLPS technical blog, Figure 4](https://developer.nvidia.com/blog/?p=121508), which reports unchanged throughput for GB200 NVL72 inference running Kimi-K2.5 FP4 under Dynamo and TensorRT-LLM (figure label 8K/1K). The planned rack allocation falls from 125 kW to 90 kW, explicitly an estimated value in the footnote: 35 kW or 28% less allocation fits 125/90−1≈38.9% more theoretical rack slots within the same budget, prior to networking, power-group boundaries, cooling and integer-slot constraints.

That calculation addresses rack capacity; energy savings depend on measurements. The post separately reports about 1.5× performance per watt, which 125/90 cannot yield and from which actual AC watts cannot be recovered. A separate 136→101 kW example names Vera Rubin in the prose and GB300 in the figure, so its hardware attribution is unclear and we leave it out of the design input.

The 72 GPU settings add to 86.4→57.6 kW, a 28.8 kW difference on configured values alone; lacking a measured board or AC breakdown, the remaining 35−28.8=6.2 kW cannot be assigned to CPUs, switches or a given policy. Beyond the allocation reduction, the compelling evidence is unchanged throughput for this inference workload at 800 W, though absolute throughput, full concurrency and SLO, per-phase power and clocks are undisclosed, leaving how often 800 W actually limited GPUs unresolved.

Three mechanisms can account for the outcome:

1. **Reclaim unused headroom.** Static MaxP reserves budget per rack or group, while Dynamic Power Software (DPS) uses the configured topology, GPU/rack telemetry and policies to constrain group budgets and GPU caps. If a workload fits the reduced allocation already, reclaiming its headroom need not cost speed; that's improved provisioning efficiency, with the energy bill dependent on draw. In synchronized training, all racks enter heavy phases together, precluding reliance on idle neighbors.
2. **Reduce power beyond the critical path.** NVIDIA's WPPS provides pretuned workload profiles, which APPM can apply to participating GPUs. Memory-bound decode can wait on weights, KV or communication each step, so lifting core voltage and frequency may yield little throughput; backing down the core helps when HBM, interconnects and required computation keep up, yet throughput or tail latency degrades past the knee. Prefill, heavy batching, long contexts and MoE routing can shift that knee. This is a mechanism; NVIDIA has not disclosed the Kimi run's bottleneck profile or the separate gains. [WPPS guide](https://docs.nvidia.com/datacenter/dps/versions/latest/guides/concepts/workload-power-profiles.html) · [GB200 tuning](https://docs.nvidia.com/multi-node-nvlink-systems/multi-node-tuning-guide/power-thermals.html)
3. **Schedule phases; cushion power swings.** Scheduling places phases and requests within available budgets, while rack smoothing cushions short input-power changes, with no sustained compute supply or guaranteed energy reduction. The public comparison lacks ablations isolating DPS, WPPS, Dynamo and smoothing, leaving the gains of each and suitability for training, arbitrary concurrency or the same P99 SLO for further testing. [DSX MaxLPS controls](https://docs.nvidia.com/dsx/maxlps/overview) · [Rubin tuning](https://docs.nvidia.com/dccpu/vera-mn-perf-tuning-guide/power-thermals.html)

To isolate cause, pin firmware, workload, input/output lengths and SLO, sweep power caps in the fixed configuration, then swap WPPS alone and finally enable dynamic allocation within one group of multiple racks. Log allocation, enforced limit and metered AC separately, aligned with clocks, HBM throughput, communication wait, GPU load, goodput and tail TTFT/TPOT. Lower allocation with unchanged draw shows recovered reserve; lower metered power with flat throughput supports an improved operating point; flat aggregate throughput with worse P99 fails the same-SLO test. The public comparison lacks those controlled ablations, raw AC waveforms and full serving settings.

![From chip to facility: metering boundaries, controls, and acceptance signals]({{ '/assets/en/nvidia-power-disclosure-flow.svg' | relative_url }})

## 2. NVIDIA's figures follow distinct metering boundaries

| Public source | Example | What it does not mean |
| --- | --- | --- |
| GPU product specification: maximum TDP | [H100](https://www.nvidia.com/en-us/data-center/h100/): SXM up to **700 W**, NVL **350–400 W**, configurable. | Not a standalone bare-die measurement or a whole-system wall number. |
| Server manual: maximum system input | Eight-GPU [DGX H100/H200](https://docs.nvidia.com/dgx/dgxh100-user-guide/introduction-to-dgxh100.html) **10.2 kW max** and eight-GPU [DGX B200](https://docs.nvidia.com/dgx/dgxb200-user-guide/introduction-to-dgxb200.html) **14.3 kW max**, both specified under **200–240 V AC** input. | Includes host, GPU, switches, storage, fans, and power conversion. Their difference is not a per-GPU measurement. Six 3.3 kW PSUs do not mean 19.8 kW in operation. |
| Rack manual/reference architecture | The [generic DGX GB hardware guide](https://docs.nvidia.com/dgx/dgxgb200-user-guide/hardware.html#power-shelves) states about **120 kW** and describes a **50–51 V DC** busbar. The [GB300 NVL72 enterprise RA](https://docs.nvidia.com/reference-architectures/nvl72-ai-factory/components) says **up to 142 kW** for the full rack. The [Vera Rubin NVL72 RA](https://docs.nvidia.com/reference-architectures/vera-rubin-nvl72-ai-factory/system-hardware) says **up to 227 kW TDP**. | Different platforms, configurations, and boundaries. A generic guide cannot cover every OEM BOM; 227 kW TDP is not an AC meter reading. Confirm the inlet voltage, continuous draw, and capacity after losing a feed. |
| Operations documentation: policy and telemetry | [nvidia-smi](https://docs.nvidia.com/deploy/nvidia-smi/index.html) lists measured draw, configurable/enforced limits, and supported module and memory fields. | Default, max, and enforced limits are control values, not measured draws or proof that no short transient occurs. Do not add board power to a module reading that already includes it. |
| Benchmarks and papers: workload power and energy | [MLPerf Inference Power](https://mlcommons.org/benchmarks/inference-datacenter/) reports system-under-test wall AC for submissions with power data. Research may publish node or component traces. | Do not divide throughput from a non-power submission by TDP, or rank DC-node and site-level figures against wall-AC results. |

The facility inlet covers IT and facility overhead, with IT spanning scale-out switches, separate network and storage racks and management equipment alongside GPUs. Power in a GPU rack flows through shelves, the DC busbar, trays and board regulators, supplying CPUs, HBM, NVSwitches and NICs in addition to the dies; liquid cooling can still leave residual air heat from power shelves, switches and other components. Assign CDUs, pumps and fans to their physical meter boundary. PUE is a matched-boundary energy ratio: a specified design PUE serves an initial site budget; short-transient sizing cannot use an annual average PUE.

## 3. Different workloads draw from different hardware domains

Switching activity, capacitance, voltage and frequency determine approximate dynamic power, α·C·V²·f, alongside leakage and fixed domain overheads. High Tensor Core occupancy, saturating HBM bandwidth and frequent collectives stress different components; a bare GPU “busy” percentage hides whether arithmetic is running or memory and network stalls are holding it up.

| Workload | What to observe |
| --- | --- |
| Steady pretraining and GEMM stress | Tensor activity, core and memory clocks, thermal/throttle events, sustained PDU readings. Iteration-average power does not by itself characterize sustained cooling demand. |
| MoE, gradient sync, checkpoint and full restart | Compute, fabrics, CPU, NIC and SSD alternate. Observe correlated rack changes on job start/stop and when ranks move from communication to computation together. Fast variations and average energy are separate. |
| Prefill and low/high-concurrency decode | Prefill often concentrates arithmetic. Decode may shift with batch, KV length, quantization, expert routing and network. It is not always lower power, and a single profile need not win everywhere. |
| Disaggregated prefill/decode and agent RL | Inference, sandbox/CPU and training can be separate pools. Align and meter pools and networking separately: savings in one pool are not savings for the entire job. |

- Independent single-node evidence: the [LBNL team's eight-GPU H100 HGX study](https://arxiv.org/html/2412.08602v1) recorded Llama2-13B at 7.92 kW median and 8.42 kW observed peak, with concurrent CPU/GPU stress topping out at 8.48 kW. The paper used 10.2 kW as its rated reference; sizing that node or every H100 node at 8.48 kW remains unjustified. Paired ResNet runs showed that a larger batch raised median draw from 4.68 to 6.26 kW yet cut energy from 123 to 30 kWh: bills follow the power integral.
- 0.1-second traces: the [NLR paper](https://arxiv.org/html/2604.07345v1) sampled H100 cluster training, fine-tuning and inference. Offline single-node Llama-3 70B inference leveled near 2.8 kW around 325 prompts, with output caps materially changing runtime; this workload data needs remeasurement for GB200/GB300. Site-wide results were simulated, and a 0.1 s trace leaves sub-millisecond spikes unestablished.

## 4. Caps limit draw; profiles and smoothing govern operation

| Control | What it does | What to ask the vendor |
| --- | --- | --- |
| GPU/module power cap | Manages performance states against a power limit; caps below the workload knee can reduce throughput or worsen tail latency. | Scope, window, range, enforced limit, and precedence when policies conflict. |
| WPPS / CPU–GPU power steering | Chooses workload-specific operating points or shifts a shared budget across domains. | Supported product, firmware and scheduler; CPU data path, memory clock and network effects. |
| DPS / group budgets | Reallocates capacity within a validated power topology. It is not a protective relay. | Fallback on control loss, stale telemetry, feed failure, and synchronized ramp. |
| Rack smoothing | Limits input ramps and drops. Temporary energy storage can decouple load from upstream demand briefly. | Up/down slew, duration, state of charge, recharge, and depleted/fault behavior. |
| DCGM Targeted Power and facility protection | The former tests sustained power health; facility controls and physical protection safeguard the electrical system. | Sustained matmul is not a start/stop transient test. Agree on transient scenarios and independent metering. |

A dimensional illustration outside NVIDIA's published specifications: if load exceeds inlet supply by 50 kW for 2 seconds, storage ideally contributes 100 kJ≈27.8 Wh. A small energy quantity still requires 50 kW of instantaneous output, and repeated events before recharge can exhaust smoothing headroom. [DCGM Targeted Power](https://docs.nvidia.com/datacenter/dcgm/latest/reference/diagnostics/plugins/targeted-power.html) · [DPS and facility responsibilities](https://docs.nvidia.com/dsx/maxlps/overview)

On supported devices, board Average Power Draw averages the preceding one second and Instant returns the latest measurement; independent 1 ms readings are not guaranteed by polling at 1 ms. Compare NVML/DCGM, BMC and PDU trends, using an isolated power-quality instrument of adequate bandwidth at the rack inlet for fast transients and vendor-supported test points for internal VR rails. Record bandwidth, sample and aggregation windows and clock alignment; see the [LLMNews telemetry explainer]({{ '/en/2026/12/02/nvidia-gpu-nvlink-roce-telemetry/' | relative_url }}).

## NVIDIA write interfaces split telemetry from power control
{: #nvidia-power-control-interfaces}

Reading power is telemetry; setting a cap constrains firmware; selecting a profile or slew rate adjusts control behavior; power switching and circuit protection use separate operational paths. NVIDIA documents entry points for the first three without a universal cross-OEM interface for arbitrary rack AC kW, inlet voltage or protection settings; the matrix below describes published interfaces that have not been tested on live hardware here.

| Layer and entry point | What it can change | Access, scope and verification |
| --- | --- | --- |
| **GPU, in-band CLI and NVML** | `nvidia-smi -i <GPU-UUID> -pl <W> --scope=0` writes the GPU ceiling. Software can call `nvmlDeviceSetPowerManagementLimit_v2` or the older API. The CLI takes **W**; the NVML limit value uses **mW**. | Supported devices, root/admin, and device-reported allowed range only. Query `nvidia-smi -q -d POWER` or `nvmlDeviceGetPowerManagementLimitConstraints`. Read requested, enforced/current, and measured draw separately. NVML documents that the change does not survive reboot or driver unload; persistence mode prevents idle driver unload, not loss on reboot. |
| **Grace Blackwell / Grace Hopper module** | On supported platforms, `-pl … --scope=1` sets a whole-module ceiling across participating CPUs, GPUs, and other components. `--scope=2` sets GPU base reservation, **not a ceiling**: power steering can allocate above base subject to ceiling and other limits. | NVIDIA recommends the module scope on Grace Hopper/Blackwell. Check the installed module and driver, and do not mistake a GPU-only cap or the sum of GPU limits for a tray cap. Locking core/memory clocks is a separate platform-specific feature; Hopper uses a deferred memory-lock path. Clock locking is not power locking. |
| **Server, DGX B200 out-of-band BMC** | Redfish can read `EnvironmentMetrics.PowerLimitWatts` for a GPU. Its OEM `/redfish/v1/Managers/BMC/NodeManager/Domains` documents a **POST** for custom allocation policies and fields such as `Limit` and `PercentageOfDomainBudget`. The B200 guide also documents vendor-specific system cap reads/writes via IPMI. | `Reading` is measured and `SetPoint` is a setting; **GET does not prove a field is PATCHable**. BMC management permissions are separate from OS root. Verify active/enforced policy and the domain min/max; shares over 100% cause errors. `PSUPolicies` is **read-only** and policies depend on active PSUs. Do not reuse OEM paths, domain IDs, or IPMI commands on other generations or vendors. |
| **GPU/module smoothing and workload profiles** | `nvidia-smi power-smoothing` selects presets, enables/disables the feature and edits TMP floor percentage, up/down ramps (**mW/s**) and downward hysteresis (**ms**). `nvidia-smi power-profiles` discovers WPPS, writes requested profiles, and reads enforced profiles. APPM or schedulers can manage profiles. | Check hardware and administrator access. Smoothing also has in-band privilege levels 0/1/2; relevant DCGM fields require 1/2, configurable through supported Redfish policy. Those DCGM fields are telemetry, not setters. WPPS writes need root/admin or the dedicated capability; requested and enforced profiles can differ. TMP floor is relative to the module ceiling, not an energy-saving switch or a rack-input waveform SLA. |
| **Node groups and rack groups, DSX MaxLPS / DPS** | On an active imported power topology, `dpsctl resource-group` creates/activates groups and switches policy bundles. `dpsctl gpu-policy` can set per-GPU ceilings for a node in an active group. Shared GPU budgets or per-node caps are supported; there is also Slurm integration. | Requires authenticated DPS and configured topology/access. Operations may be asynchronous; use `--sync` or read the operation ID and each node in `node_statuses`. Additions may reprovision other groups by default. Test with `--strict-policy` and `--allow-reprovision=false` when appropriate. This is a logical budget, not a write to the physical rack breaker or UPS. |
| **Physical rack and power equipment, NVL72 / OEM** | The Rubin tuning guide describes coordination between rack smoothing and the rack power controller. NVIDIA Infra Controller documents RMS talking Redfish/HTTPS to the power-shelf controller and higher-level power-state operations. | **Power state, shelf monitoring, and rack input capping are three distinct operations.** The public RMS documentation does not establish a universal “write 90 kW AC” interface; its power-shelf backend explicitly rejects `AcPowercycle`. Request supported OEM interfaces, rights and failure behavior for the exact rack controller, storage slew limits, BMS/EPMS integration, and hardware protection. |

Sources: [nvidia-smi options and fields](https://docs.nvidia.com/deploy/nvidia-smi/index.html) · [NVML limit writing and persistence](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceQueries.html) · [DGX B200 power capping](https://docs.nvidia.com/dgx/dgxb200-user-guide/power-capping.html) · [DGX B200 Redfish](https://docs.nvidia.com/dgx/dgxb200-user-guide/redfish-api-supp.html#power-capping) · [DCGM fields](https://docs.nvidia.com/datacenter/dcgm/latest/dcgm-api/dcgm-api-field-ids.html) · [DPS resource groups](https://docs.nvidia.com/datacenter/dps/versions/latest/guides/tasks/managing-resource-groups.html) · [Rubin power tuning](https://docs.nvidia.com/dccpu/vera-mn-perf-tuning-guide/power-thermals.html) · [RMS support boundaries](https://docs.nvidia.com/infra-controller/documentation/architecture/backends/rms).

For software, NVML documents [smoothing state, preset activation and parameter updates](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlPowerSmoothing.html) through `nvmlDevicePowerSmoothingSetState`, `nvmlDevicePowerSmoothingActivatePresetProfile` and `nvmlDevicePowerSmoothingUpdatePresetProfileParam`; the [workload power profile API](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlPowerProfiles.html) separately lists `nvmlDeviceWorkloadPowerProfileGetCurrentProfiles` and newer writer `nvmlDeviceWorkloadPowerProfileUpdateProfiles_v1`. Header or SDK availability alone says little about supported hardware and access; check the deployed SKU for both.

### The PMU enforces the most conservative policy even after a successful host write

On DGX B200, NVIDIA documents maximum VBIOS TGP, in-band nvidia-smi and out-of-band SMBPBI; the GPU PMU takes the most conservative effective policy. A job may successfully request 800 W while the chassis currently permits 562 W, leaving its effective limit below 800 W without averaging the caps. The 562 W comes from a system-capping readback in the B200 guide, not a matched measurement against 800 W. AC protection needs its own hardware, and the guide's 200–1,000 W Redfish range applies to that B200 example, with the minimum setting unable to bound measured consumption. Its range leaves the GB200 NVL72 chart's 1,200 W unexplained; compare matching BOM, firmware, scope and window.

### Build a baseline, stage changes and leave one writer

1. Map GPU UUIDs/PCI IDs to chassis and rack positions, capture VBIOS, driver and BMC versions and default, requested, enforced and measured draw. Check writable BMC schema, role-based access and PSU policy changes on A/B feed loss; verify certificates and split read/write accounts.
2. Start on a small approved non-production group, sweep a single knob from vendor presets with rollback, and validate module steering, workload profiles and group allocation separately. Verify configuration and [DPS Shadow Mode](https://docs.nvidia.com/datacenter/dps/versions/latest/guides/tasks/shadow-mode.html) before enabling writes; global Shadow Mode is set at startup and computes settings without writing hardware, so real energy savings require subsequent measurement. Avoid competing writes by Slurm jobs, optimizers and manual commands on the same devices.
3. Read back enforcement after each write, align independent BMC/PDU metering, SLO, alarms and clocks, and test driver reload/reboot, controller loss, single-feed failure and cooling derating. Record previous policy and authorized rollback, expose only approved profiles to jobs, and leave distribution and circuit protection to facilities; an API ACK or BMC poll cannot furnish sub-millisecond protection.

## 5. Evidence checklist for customer capacity planning
{: #customer-checklist}

| Stage | Required evidence and cases | Decision |
| --- | --- | --- |
| Design and contracting | Exact OEM/BOM; sustained rack input AC, excursions/durations and up/down ramp; per-phase current and PF; feed or PSU loss derating; inlet temperatures, coolant flow, pressure drop, liquid heat share and residual air heat. | Facility and engineering teams own the design inputs. Without continuous ratings under faults, do not shrink power paths from a software average. |
| Lab acceptance / FAT | Same model, precision, software, concurrency, ISL/OSL, request mix and quality. Sweep caps; test sustained stress, synchronized start/pause/restart, MoE, P/D, cold caches and network load. | Report SLO-compliant tok/s/kW, useful J/training token or kWh to target quality, with P50/P95/P99. Do not compare watts at different throughputs. |
| Site acceptance / SAT | Normal, feed loss, cooling derate, control loss, and fallback. Synchronized upstream and group AC traces, plus phase RMS and peaks; replay realistic workload mixes. | Sign off enforceable group budgets and conservative fallback. Revalidate when workload mix changes; a single rack average or smooth load is insufficient. |

Dimensional illustration only: a rack draws 142 kW of active AC with balanced three-phase 400 V line-to-line and PF 0.95. I = P/(√3×V×PF) yields about 216 A per phase; breaker selection requires separate sizing. Suppose 90% of the 142 kW leaves as water-captured heat across 10 K at 4.18 kJ/(kg·K): flow is roughly 3.06 kg/s≈184 L/min with 14.2 kW still needing another heat path. The real design depends on coolant, inlets, pressure drop, altitude, codes and vendor derating; the 90% is an assumption rather than a published SKU specification.

Specs draw the envelope, workload traces find the efficient operating point, and synchronized peak and failure tests determine whether that point belongs in the capacity plan. Take the 125→90 method to a new site, leaving the 90 kW behind.

Public material checked through December 5, 2026 underpins this LLM-assisted analysis; vendor reports, independent measurements and hypothetical calculations are kept separate, while OEM guidance and qualified electrical and cooling design still govern deployments.
