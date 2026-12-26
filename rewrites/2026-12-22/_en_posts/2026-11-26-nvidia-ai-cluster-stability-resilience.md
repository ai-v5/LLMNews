---
layout: post
permalink: /en/2026/11/26/nvidia-ai-cluster-stability-resilience/
title: "10,000-GPU Cluster Acceptance, Straggler Debugging, and Recovery: Inside NVIDIA's 31-Minute Talk"
date: 2026-11-26T11:42:47+08:00
last_modified_at: "2026-12-22"
summary: "A timestamped breakdown of NVIDIA China AI Infra Day's resilience talk—from the 23:29 acceptance checklist, kernel-to-NCCL debugging, and three restart tiers to practical training and inference recovery metrics."
section: explainer
label: "Cluster resilience"
tags: [NVIDIA, cluster acceptance, distributed training, RoCE, NCCL, inference]
demo: false
sources:
  - title: "NVIDIA: Improving Stability and Resilience in Large Training and Inference Clusters (original video)"
    url: "https://www.bilibili.com/video/BV1dT1xBkEKe/"
  - title: "Meta: The Llama 3 Herd of Models"
    url: "https://arxiv.org/html/2407.21783"
  - title: "DeepSeek-V3 technical report: inference and deployment"
    url: "https://arxiv.org/html/2412.19437#S3.SS4"
  - title: "NVIDIA Resiliency Extension"
    url: "https://github.com/NVIDIA/nvidia-resiliency-ext"
  - title: "NVIDIA NCCL Profiler plugin interface"
    url: "https://github.com/NVIDIA/nccl/blob/master/plugins/profiler/README.md"
  - title: "NVIDIA Dynamo Shadow Engine Recovery (later example, outside the talk)"
    url: "https://developer.nvidia.com/blog/restore-llm-inference-capacity-in-seconds-with-shadow-engine-recovery-in-nvidia-dynamo/"
translated_on: "2026-12-22"
source_sha256: "0f99b39d1f4e847a9015c58a0e58fa0ec23ebb70f1c5a96fc99e492af70db412"
---

The [NVIDIA talk, "Improving Stability and Resilience in Large Training and Inference Clusters,"](https://www.bilibili.com/video/BV1dT1xBkEKe/) runs 31:25, and the slide to jump to first is at [23:29](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=1409). It lays out a crisp acceptance order: **on a single node, pass compute, PCIe, NCCL, and burn-in first; across nodes, scale up gradually, testing communication before running GPT training at the application layer.** That rule holds for modern multiplane RoCE clusters too—until each host and port clears its own baseline, average bandwidth across 10,000 GPUs only hides the root cause.

The first half walks through the talk by timestamp. The second turns those ideas into engineering acceptance gates and measurable metrics.

## 1. Timeline walkthrough of the talk (31:25)

Timestamps follow approximate slide transitions. The talk was recorded on October 24, 2025, at China AI Infra Day and posted to Bilibili on November 5, 2025; the speaker is NVIDIA solutions architect Yang Guanglou. Notes draw from legible slides and video frames, with key figures cross-checked against primary papers and documentation. Software versions and roadmaps reflect October 2025.

### [00:00–05:04 | Opening and AI Factory infrastructure](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=0)

The opening frames the core problem: once scale explodes, can the cluster stay both stable and fast? Around 00:47, an AI factory diagram builds from the ground up: power distribution, liquid cooling and thermals, rack layout and cabling, host CPU/memory/PCIe, GPU/NVSwitch/NVLink, then east–west compute fabric, north–south service networking, storage, and out-of-band management. Three networks carry distinct roles:

- East–west carries internode training and inference traffic over a rail-optimized fat tree, typically InfiniBand or RDMA.
- North–south runs on dedicated BlueField SmartNICs for storage, multitenancy, offload, and isolation.
- Out-of-band management operates independently of workload processes for monitoring and intervention.

The slides describe hundreds of thousands of GPUs as a build-out assembled from scalable units and fabric layers, focusing on infrastructure layering rather than a single giant job's topology or benchmark.

### [05:04–08:08 | Two pain points in large training runs: downtime and slow nodes](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=304)

Moving from billions to trillions of parameters multiplies hardware parts—power, CPU, GPU, memory, software, networking, and cables can all knock a run down. Worse is the silent failure mode: a degraded component throws no error yet drags every live rank behind a synchronization barrier. Factor in manual triage, restart, and rollback, and the metric that actually drives output is effective training time, not FLOPs during healthy steps.

One slide is easy to misread: it places a GPT-175B parallelism diagram (TP inside an 8-GPU node, PP across 6 nodes, 64 DP groups) beside the figures 3,072 GPUs and 502 PFLOPS. The [original Megatron-LM paper](https://arxiv.org/abs/2104.04473) abstract ties 502 PFLOP/s to trillion-parameter model training iterations, so read the diagram and that headline number separately.

### [08:08–10:04 | Disaggregated prefill/decode and large EP turn inference into a multinode system](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=488)

Once prefill and decode are split, they can run on homogeneous or heterogeneous pools: prefill builds the KV cache, and decode has to receive it reliably and keep going. The KV handoff isn't the only hot spot—each side's internal parallel domain demands high-performance networking too.

The talk cites DeepSeek-V3 production deployment units: at least 4 nodes / 32 GPUs for prefill and 40 nodes / 320 GPUs for decode, matching [DeepSeek-V3 technical report §3.4](https://arxiv.org/html/2412.19437#S3.SS4). A [later V3/R1 inference system write-up](https://github.com/deepseek-ai/open-infra-index/blob/main/202502OpenSourceWeek/day_6_one_more_thing_deepseekV3R1_inference_system_overview.md) shows a different setup with an 18-node EP144 decode unit. Each pair reflects its own LargeEP deployment configuration; real-world P:D ratios and minimum GPU counts need to be sized for your own traffic and architecture.

### [10:04–11:43 | Related work: which layer each tool watches](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=604)

The speaker maps tools across the industry: Meta's OPT and Llama 3 reports and training logs, ByteDance's MegaScale and veScale, Ant's DLRover and xpu_timer, Alibaba's AICB and C4D, Tencent's CUDA hooks for slow/hung GPUs and TCCL, Shanghai AI Lab's datacenter LLM workload study, Microsoft's NPKit, and NVIDIA's NVRx and NCCL profiler. Together they span failure characterization, scheduling and recovery, communication simulation/benchmarking, and operator/communication event tracing. This section serves as a layer-by-layer map rather than a head-to-head benchmark.

### [11:43–16:01 | Meta's playbook: keep spares ready, turn troubleshooting into process](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=703)

- **OPT-175B:** Roughly 1,000 A100s saw over 40 restarts across ECC, IB, NCCL, dropped GPUs, hung jobs, and config drift. Meta got through it with spare nodes, scripted node swaps, GPU burn-in, automated IB checks, and log scanners catching loss spikes and hangs (see the [OPT paper and logs](https://arxiv.org/abs/2205.01068)).
- **Llama 3:** At roughly 16K H100s, attention shifted from preventing every fault to how fast a job comes back up. The speaker highlights faster startup, checkpointing, and triage, using Meta's NCCLX and PyTorch Flight Recorder to catch failed or stalled collectives and compare rank progress. The analysis below separates planned and unplanned interruptions using Meta's report; the talk's casual use of "restarts" bundles multiple causes that should be split apart when tracking hardware failure rates.

### [16:01–18:23 | Training workflow: put hardware and software faults on separate tracks](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=961)

New platforms enter the production pool only after onboarding, stress benchmarks, design, and acceptance. Live jobs run continuous in-band and out-of-band monitoring alongside checkpointing. When a run fails, triage and verify first, then branch: software bugs get fixed, regression-tested, and scheduled for restart; hardware, firmware, and driver issues drain the node for diagnosis and repair, followed by full revalidation before re-entry. Meanwhile, healthy nodes launch fresh work right away instead of waiting on bad hardware. The key takeaway from the flowchart is splitting "get the job running again" and "fix the broken node" into two parallel tracks.

### [18:23–22:41 | Resilience profiling: put every wall-clock second on the ledger](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=1103)

Wall-clock time breaks down into admission checks, scheduling, container startup, framework/communication init, checkpoint load, steady training, saves, rollback loss after failure, shutdown, and health checks. The slide groups optimization levers into five buckets: cluster delivery (architecture, topology, storage, software/hardware consistency, burn-in, and GEMM/comm/app benchmarks); runtime detection of hangs, loss anomalies, and GPU/network signals; failure-specific diagnostics; Kubernetes, framework, and process-level startup/restart; and distributed parallel or async saves plus hierarchical checkpoints from host memory to global storage. Minute and second marks on the diagram represent design targets for each layer to steer engineering effort.

### [22:41–23:39 | Stability: deployment order and the 23:29 acceptance sheet](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=1361)

The preceding slide lays out a reference bring-up sequence: network first, then environment setup, Kubernetes installation, training and inference workloads on top, and performance validation last. Named components include BF3/DOCA, RoCE and GPUDirect RDMA, GPU drivers, Fabric Manager, containers, and DCGM, topped by NeMo, Triton, TensorRT-LLM, and their benchmarks.

[23:29](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=1409) is the most concrete slide in the deck. The left half runs distributed checks across every node and aggregates the results—versions, enumeration, memory, and interconnect config—to surface outliers. The right splits stress testing into two tiers:

| Acceptance level on slide | Verifiable items on the right |
|---|---|
| Single node | Peakperf for BF16, FP32, and TF32 compute; PCIe bandwidth check, single-node NCCL test, and sustained GPU Burn |
| Multinode, small to large | Validate the fabric with NCCL first, then run GPT training for application-level validation |

The bottom shows an example cluster summary. Video resolution makes individual commands, host rows, and thresholds on the left unreadable, so only the verified tiers and test items are listed here.

### [23:39–24:53 | Monitoring stack and two troubleshooting slides](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=1419)

- **Monitoring stack:** Out-of-band SMBPBI watches links, power, temperature, clocks, and ECC; DCGM Exporter feeds Prometheus with GPU runtime metrics; system logs catch driver modules, Fabric Manager, D-state hung processes, and Xids missed by single metrics. InfiniBand clusters use UFM/Grafana for port traffic and error counters, while Ethernet/RoCE clusters rely on their own Ethernet telemetry counters.
- **Troubleshooting set 1:** Separate NVLink/NVSwitch faults, driver anomalies, performance drops, and GPU silent data corruption. Typical clues are SXids or bus errors, driver hangs or dropped GPUs, misdetected topology / throttling / PCIe settings / GDR paths, and NaNs during training. Narrow the cause step by step with logs, single- and multinode AllReduce, targeted diagnostics, and loss/gradient consistency checks. A NaN is a symptom—finish the elimination chain before blaming hardware.
- **Troubleshooting set 2:** Plan for dropped GPUs, ECC/UCE, hung jobs, network link flaps, and jitter caused by observation tools themselves. Mitigations cover prelaunch config checks, runtime progress and syslog checks, timeout/exit handling, and restarting with bad nodes drained. Specific Xid meanings, firmware, and driver versions depend heavily on hardware generation and release cycle; check official support docs for your target GPU, firmware, or NIC.

### [24:53–28:08 | Tracing from GPU kernels to NCCL and network events](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=1493)

- **24:53, GPU kernel level.** MegaScale instruments key ops with CUDA events and plots TP/PP/DP heatmaps to pinpoint slow ranks and cross-rank dependencies (see the [MegaScale paper](https://arxiv.org/abs/2402.15627)). xpu_timer hooks CUDA Runtime, cuBLAS, and NCCL interfaces to inspect timelines and stacks across healthy, degraded, and hung states.
- **26:01, NVRx straggler detection.** For PyTorch distributed jobs, it starts with CPU wall time per region and optionally aggregates GPU kernel time via CUPTI. The slides split the check into two lenses: comparing against the fastest current peer ("falling behind peers?") and comparing against a rank's own history ("degrading over time?").
- **26:44, network kernel level.** NPKit puts NCCL's GPU transfers and CPU send/receive events onto a single timeline, sliceable by channel and message size. C4D slices across communication domain, rank, device, and collective type/algorithm to build diagnostic matrices for slowdowns, hangs, and faults.
- **27:36, NCCL Profiler plugin.** The plugin creates a context per communicator, logs start/stop and progress events, and filters capture scope via event masks. Breaking down group/collective, P2P, proxy, and network-plugin layers turns a vague "waiting on comm" stall into pinpointable stages. Environment variables and event coverage evolve with NCCL versions; check the [plugin interface docs](https://github.com/NVIDIA/nccl/blob/master/plugins/profiler/README.md) before integrating.

### [28:08–30:19 | NVRx and three restart tiers](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=1688)

The slides present NVRx as an open-source Python extension bundling four capabilities: automatic restart, hierarchical checkpointing, failure detection, and GPU/NVLink/NIC health checks. Automatic restart lists three target recovery tiers:

| Level | Slide target | Applicable failure boundary |
|---|---|---|
| In-process | ~10–20 seconds | Restart the training loop when the process stays trustworthy, e.g., Python CPU exceptions or transient network blips |
| In-job | ~1–2 minutes | Keep the allocation and recreate worker processes, optionally using hot spares, e.g., process exit or fresh CUDA context needed |
| Job restart | Several minutes | Scheduler restarts the job for persistent faults that can't recover in place |

The flow starts with health checks and healthy-worker rendezvous, then chooses hot spares, batch-size reduction if the framework permits, or escalation to an outer restart. The in-process path wraps the job in Python to notify ranks, tear down the old process group, stop the target function, run checks, reassign ranks, and re-enter—backed by a distributed store and timeouts. The in-job path assumes the original process may be dead: a modified Torch Elastic launcher plus rank-monitor client/server triggers diagnosis on missed heartbeats or hangs, rebuilds CUDA contexts if needed, and resumes from the last valid checkpoint. Timeouts can auto-calibrate from observed step time or be set manually alongside GPU/NIC checks. Whether parallel sharding stays intact across hot spares or node shrink depends on the framework's remapping support.

### [30:19–31:25 | OAIC and the October 2025 roadmap](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=1819)

The closing segment introduces OAIC (Open AI Cloud), packaging bare metal/virtualization, OpenStack/Kubernetes, scheduling and job management, monitoring, performance, and effective training-time targets as a deployable software stack. The final slide splits planned work across IaaS, PaaS, stability, and frameworks, calling out GB200 enablement, monitoring/health checks, training, and disaggregated prefill/decode with LargeEP. Keep **OAIC roadmap v0.4** separate from the **NVRx open-source project**—both reflect October 2025 status. The talk closes with links to a GPU systems knowledge base and companion materials.

## 2. Engineering take: turning stability and resilience into acceptance metrics

### 1. Measure useful work left after a fault, not just whether nodes came back

Stability reduces fault frequency and blast radius; resilience shrinks downtime and rollback while keeping post-recovery results correct. Adding more GPUs helps neither on its own. Training dashboards commonly miss the gap after the network looks green again, while jobs still wait on a peer rank, rebuild communicators, reload optimizer state, or replay an uncommitted step. Inference hits the mirror problem: healthy replicas start accepting new traffic even as existing streams drop or KV state from a prefill/decode handoff goes stale.

I'd grade recovery with four timestamps and two loss counters. Track **alarm detection, traffic restoration, first correct collective or training step, and return to target throughput or SLO**. Alongside them, record **discarded training tokens/steps** and the **share of in-flight inference requests that finish without client retries**. Keep effective training time separate from MFU: effective training time puts scheduling, downtime, recovery, and replay in the denominator, whereas MFU measures steady-step useful FLOPs and hides those losses. At 45% steady MFU and 90% effective training time, long-run effective compute utilization is roughly 40.5%.

The [Meta Llama 3 technical report §3.3.4](https://arxiv.org/html/2407.21783#S3.SS3.SSS4) offers a concrete benchmark: over 54 days on 16K GPUs, there were 466 job interruptions—47 planned and 419 unplanned—averaging one unplanned interruption every **3.09 hours**. Hitting over 90% effective training time didn't come from zero faults; automation, fast diagnosis, and short recovery windows kept the bill low. GPU issues drove roughly 58.7% of those 419 unplanned events, a breakdown tied to that 16K cluster. Don't extrapolate to 400K GPUs by simply dividing 3.09 hours linearly—correlated failures, job sharding, hot spares, and facility-level common causes all change the math.

A first-order formula gives a fast sanity check. Let M be the mean interval between relevant failures, T the durable checkpoint interval, C the synchronous foreground stall, and R the time to the first correct step after failure. When failures are roughly independent, per-event loss is small, and failures land uniformly within a checkpoint window, long-run loss is roughly **C/T + (R + T/2)/M**, with optimal interval **√(2CM)**. For async saves, count only the critical-path stall in C; an undurable copy doesn't count as a valid checkpoint. Plugging in illustrative numbers—**M=3 hours, C=20 seconds, R=120 seconds**—yields T around 11 minutes and roughly 7.2% expected loss: 3.0% from foreground checkpoint stalls, 3.0% from rollback, and 1.1% from recovery. Once rack/power common causes dominate, snapshot writes queue up, or cascading restarts appear, replace the formula with measured distributions and fault-domain simulation.

### 2. Accept clusters in topology-sized steps, testing the worst path first

The smartest choice on the 23:29 slide is putting delivery acceptance ahead of recovery mechanics. Keep raw artifacts at every gate alongside software versions, rank→GPU→NIC→switch-port mappings, cable/transceiver models, and the stress matrix. Here is a five-gate template (separate from the speaker's original table):

| Gate | What to run | Failures averages hide |
|---|---|---|
| Node and rack | GPU/HBM, PCIe, NVLink/NVSwitch, power and thermal steady state; repeated cold boots and sustained load | Single-GPU throttling, reduced link width, climbing correctable error rates |
| NIC and link | Actual lanes, FEC and correctable/uncorrectable errors, optical power, port speeds; both directions and multiple message sizes | One-way packet errors, dual breakout failures sharing a physical cage |
| Rail/plane/pod | Test each rail or plane separately across short/long paths, building boundaries, hotspots, and backpressure; inspect QoS, ECN/PFC, and queues | Traffic skew, upstream PFC propagation, hash collisions, slow ranks |
| Job and service | AllReduce, AllGather, ReduceScatter, AllToAll, then real EP/CP/PP/DP or disaggregated prefill/decode; compare before and after failure | Smooth AllReduce hiding EP incast and runaway P99; communicator reforms while runtime fails to restore state |
| Failure retest | Controlled drills for single-link/plane loss, process exit, and GPU/node faults; verify state consistency | Routes fail over while communicator hangs; restart succeeds with inconsistent steps or dropped in-flight requests |

[NVIDIA's subsequent cluster-validation write-up](https://developer.nvidia.com/blog/validate-gpu-cluster-readiness-before-ai-workloads-land) (published after the talk) likewise separates DCGM diagnostics, multiple NCCL collectives, and real NeMo training. Saturating the data plane isn't enough: split reports into algorithm bandwidth, busbw, port line rate, and effective payload, with decimal units and explicit unidirectional/bidirectional labels—never pass off bidirectional throughput as a one-way ceiling. At 400K GPUs, sample by pod, building, plane, and rail before running cross-domain concurrency and fault drills; clean 256- or 512-GPU numbers won't carry across the whole fabric. Remember too that two planes share the same reachable set, whereas isolated multi-rail designs only connect natively within a rail, so measure NIC and local-interconnect overhead for proxy paths like PXN separately. For fabric capacity and port math, see our [400K-GPU RoCE design walkthrough](https://ai-v5.github.io/LLMNews/en/2026/11/25/roce-400k-xai-clos-design/).

### 3. Correlate traces across layers before swapping optics for an NCCL stall

A diagnostic trace needs to connect `job → step → rank → kernel/collective → communicator/channel → physical port`. The triage rule is simple: **check who entered late before checking who exited late.** Late entry usually points to data loading, CPU scheduling, model branching, or MoE expert skew. When all ranks arrive together and a few tails drag on, inspect networking, queues, retries, FEC, PCIe, or NVLink. A GPU stuck inside a communication kernel is often the victim—kernel duration tells you where it waited, while cross-rank timelines and network events tell you who stalled it.

Run low-overhead rank/step percentiles and topology counters continuously, then trigger sampled traces or profilers on demand so always-on capture doesn't perturb the workload or flood storage. [NCCL RAS](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/troubleshooting/ras.html) handles communicator state and hang diagnosis; the [NCCL Profiler plugin](https://github.com/NVIDIA/nccl/blob/master/plugins/profiler/README.md) handles event timelines. Both observe and localize—automated recovery belongs to orchestration or NVRx. For training stragglers, track both peer-relative lag and drift against a rank's own history, with separate thresholds per PP stage, expert load, and GPU clock band. Cross-check against process progress, fault counters, and topology proximity so pointless restarts don't mask normal load variance.

### 4. Test recovery separately across process, job, network, and request boundaries

| Recovery boundary | What survives | What to verify |
|---|---|---|
| In-process restart | Job allocation and a usable outer process | Old comm/device contexts clean up; all ranks return to a shared state |
| In-job restart | Scheduler allocation retained, workers recreated; node swap depends on orchestration and spares | Rank remapping, rollback time, checkpoint readability, no repeat landing on the same bad node |
| Job-level restart | Only durable checkpoints and external scheduler state | Requeue, node isolation, new topology bandwidth, and first correct step |
| Inference capacity recovery | Available replicas or hot spares resume taking traffic | Remaining capacity headroom, cold-prefix impact on TTFT tail |
| In-flight request recovery | Migration or reconstruction of request state, including tools and streaming output | Duplicate or missing tokens, client retries, end-to-end SLO attainment |

Network-plane failover, NCCL communicator reformation, and job-state rollback live at three separate layers. The [NCCL communicator API](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/api/comms.html#ncclcommshrink) lets surviving ranks form a new communicator, while the runtime still owns remapping and resuming TP/EP/PP model and optimizer shards across fewer GPUs. Check [NVRx](https://github.com/NVIDIA/nvidia-resiliency-ext) feature support against the exact version and backend you deploy, treating the 2025 talk roadmap strictly as historical context.

**Disaggregated prefill/decode adds three more edges to test.** On P failure, rerouting and recomputing prefill hinges on retained inputs, spare P capacity, and the TTFT budget. On P→D transfer failure, verify KV handoff completion markers, destination layout, and retry deduplication. On D failure, even a healthy P may not keep generated tokens, sampling state, session state, or stream boundaries. In monitoring, split KV-transfer P99 from decode-side EP A2A P99—both look like stalled long outputs, yet they point at entirely different pools.

One post-talk inference case illustrates why labeling matters: in [NVIDIA Dynamo's GLM-5.2 dual-worker B200 test](https://developer.nvidia.com/blog/restore-llm-inference-capacity-in-seconds-with-shadow-engine-recovery-in-nvidia-dynamo/), killing a worker cut the second worker's return to service from **283 seconds** (cold start) to **7.3 seconds** using a preinitialized shadow process and shared weights on the same healthy GPUs. The [version docs](https://docs.nvidia.com/dynamo/v1.6.1/kubernetes/fault-tolerance/shadow-engine-failover) draw the line clearly: it covers process failures, routes GPU or node failures elsewhere, and makes no lossless guarantee for in-flight requests or their KV cache. Put "capacity restored in 7.3s" on the scorecard, and grade in-flight request survival separately.

Bottom line: **recovery acceptance ends at the first correct step—or enough correct, SLO-compliant requests—and proof that throughput holds steady afterward.** A single "recovery time" column on a delivery report can't tell whether routes merely flipped, workers started answering, or the actual workload recovered.
