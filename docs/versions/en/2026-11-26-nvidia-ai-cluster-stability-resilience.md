---
layout: post
permalink: /en/2026/11/26/nvidia-ai-cluster-stability-resilience/v1/
title: "Accepting a 10,000-GPU Cluster, Finding Stragglers, and Restarting Training: NVIDIA's 31-Minute Resilience Talk"
date: 2026-11-26T11:42:47+08:00
last_modified_at: "2026-11-26"
summary: "A timestamped guide to NVIDIA China AI Infra Day's training and inference resilience talk, from the acceptance checklist at 23:29 to kernels, NCCL, and three restart levels, followed by measurable training and inference recovery criteria."
section: explainer
label: "Cluster resilience"
tags: [NVIDIA, cluster acceptance, distributed training, RoCE, NCCL, inference]
demo: false
sources:
  - title: "NVIDIA: Improving Stability and Resilience in Large Training and Inference Clusters (original video)"
    url: "https://www.bilibili.com/video/BV1dT1xBkEKe/"
  - title: "Meta：The Llama 3 Herd of Models"
    url: "https://arxiv.org/html/2407.21783"
  - title: "DeepSeek-V3 technical report: inference and deployment"
    url: "https://arxiv.org/html/2412.19437#S3.SS4"
  - title: "NVIDIA Resiliency Extension"
    url: "https://github.com/NVIDIA/nvidia-resiliency-ext"
  - title: "NVIDIA NCCL Profiler plugin interface"
    url: "https://github.com/NVIDIA/nccl/blob/master/plugins/profiler/README.md"
  - title: "NVIDIA Dynamo Shadow Engine Recovery (later example, outside the talk)"
    url: "https://developer.nvidia.com/blog/restore-llm-inference-capacity-in-seconds-with-shadow-engine-recovery-in-nvidia-dynamo/"
translated_on: "2026-12-03"
source_sha256: 46ad66fa74834c91d6d3734fba50f31cc3af47221a247fbf5bc7ba4ae19ab030
lang: en
version_of: /en/2026/11/26/nvidia-ai-cluster-stability-resilience/
alternate: /2026/11/26/nvidia-ai-cluster-stability-resilience/v1/
---

The [original talk, “Improving Stability and Resilience in Large Training and Inference Clusters,”](https://www.bilibili.com/video/BV1dT1xBkEKe/) runs **31:25**. At [23:29](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=1409), NVIDIA's acceptance slide gives a sequence: **on one machine, validate compute, PCIe, NCCL, and burn-in. Across machines, scale up gradually, testing communication first and then GPT training at the application layer.** That order still fits today's multiplane RoCE clusters. When host and port performance fall short of their individual baselines, averages over 10,000 GPUs reveal little about the cause.

The first half follows the video timeline. The second translates its methods into engineering acceptance tests and quantitative metrics. The original recording is linked above. We do not reproduce the whole transcript or slide deck.

## 1. A guided timeline of the 31-minute, 25-second talk

The approximate timestamps follow visible slide changes. This account uses the video and legible slide content, with numerical claims cross-checked against primary sources. Unverifiable spoken asides and small print are omitted. The talk was recorded at China AI Infra Day on October 24, 2025, and published on Bilibili on November 5, 2025. The opening credits name NVIDIA solutions architect Yang Guanglou. Software versions and roadmaps are contemporary to the talk.

### [00:00–05:04 | Opening and AI Factory infrastructure](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=0)

The opening asks whether systems can run reliably and efficiently as they grow. Starting around 00:47, the AI factory diagram builds from power distribution, liquid cooling, and heat removal through rack layout and cabling, host CPU/memory/PCIe, GPU/NVSwitch/NVLink, and finally east–west compute networking, north–south service networking, storage, and management. East–west traffic carries internode training and inference communication over rail-optimized fat trees, with InfiniBand or RDMA networks as examples. A separate BlueField SmartNIC handles north–south storage, multitenancy, offload, and isolation. Out-of-band management enables monitoring and intervention independently of application processes. Hundreds of thousands of GPUs are presented as a build-out across scalable units and networks. The slides give neither a single-job topology nor measured results for one job of that size.

### [05:04–08:08 | Two problems in large training runs: downtime and slow machines](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=304)

As models grow from billions to trillions of parameters, machine count rises. Power, CPU, GPU, memory, software, networking, or cables can interrupt a run. Other problems raise no immediate error: a degraded component slows every live rank that synchronizes with it. Manual diagnosis, recovery, and rollback also consume progress. Useful training time therefore matters alongside FLOPs during active training. One illustration places a GPT-175B parallelism diagram (TP within eight-GPU nodes, PP across six nodes, 64 DP groups) alongside 3,072 GPUs and 502 PFLOPS. Read them separately. The [original Megatron-LM paper's](https://arxiv.org/abs/2104.04473) abstract attributes 502 PFLOP/s to training iterations of a trillion-parameter model, not 175B.

### [08:08–10:04 | Disaggregated prefill/decode and large EP make inference a multinode system](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=488)

Prefill and decode can occupy separate homogeneous or heterogeneous pools. Decode must reliably receive and use the KV built at prefill. Each pool's parallel groups may also need a high-performance network, beyond the intervening KV transfer. The talk cites DeepSeek-V3 production units with a minimum four nodes/32 GPUs for prefill and 40 nodes/320 GPUs for decode. See [DeepSeek-V3 technical report §3.4](https://arxiv.org/html/2412.19437#S3.SS4). The [later V3/R1 inference system account](https://github.com/deepseek-ai/open-infra-index/blob/main/202502OpenSourceWeek/day_6_one_more_thing_deepseekV3R1_inference_system_overview.md) describes a different deployment with an 18-node EP144 decode unit. These are units for a particular LargeEP deployment. They neither establish a universal minimum for DeepSeek or later products nor an optimal fixed ratio of 32 prefill GPUs to 320 decode GPUs.

### [10:04–11:43 | Related work and which layers the tools observe](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=604)

The survey extends beyond NVIDIA: Meta's OPT and Llama 3 reports and training logs, ByteDance's MegaScale and veScale, Ant's DLRover and xpu_timer, Alibaba's AICB and C4D, Tencent's CUDA hooks for slow/hung GPUs and TCCL, Shanghai AI Lab's study of data-center LLM development workloads, Microsoft's NPKit, and NVIDIA's NVRx and NCCL profiler. They cover failure characterization, scheduling and recovery, communication simulation/benchmarking, and operator/communication event diagnosis. This segment maps the literature without benchmarking every tool in a common scenario.

### [11:43–16:01 | Meta's experience: spares and repeatable troubleshooting](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=703)

- **OPT-175B.** The talk revisits training on approximately 1,000 A100s, listing over 40 restarts and problems involving ECC, IB, NCCL, dropped GPUs, hung jobs, and inconsistent configuration. Responses included spare nodes, scripted replacement, GPU burn-in, automatic IB tests, and scanning logs for loss spikes and hangs. See the [OPT paper and training logs](https://arxiv.org/abs/2205.01068).
- **Llama 3.** At roughly 16K H100s, getting a job going again mattered alongside failure counts. The speaker stresses faster startup, checkpoints, and diagnosis. Meta's NCCLX and PyTorch Flight Recorder illustrate how to inspect failed or incomplete collectives and compare progress between ranks. The analysis below separates planned and unplanned interruptions using Meta's report. The talk's informal “restarts” do not directly measure any particular hardware failure rate.

### [16:01–18:23 | Training workflow: separate hardware and software failures](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=961)

The sequence starts with platform introduction, stress benchmarks, infrastructure design, and delivery acceptance. Passing nodes enter the resource pool. In-band and out-of-band monitoring and checkpointing continue during jobs. On failure, locate and verify the cause. After a software fix, run regression checks before restarting. Hardware, firmware, and driver problems enter a diagnosis and repair path with affected nodes removed. Revalidate repaired nodes before returning them to the pool. Healthy resources can start a new job while repairs proceed. The diagram treats job resumption and final node repair as parallel lines of work.

### [18:23–22:41 | Resilience profiling: account for the whole wall-clock interval](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=1103)

The timeline covers admission health checks, scheduling, container startup, framework/communication initialization, checkpoint loading, steady training, saves, work lost after a failure, shutdown, and health checks. The slides group opportunities into five areas: cluster delivery (architecture, topology, storage, software/hardware consistency, burn-in, and GEMM/communication/application benchmarks), runtime monitoring of hangs, loss, and GPU/network signals, failure-specific health diagnostics, startup and restart at Kubernetes/framework/process levels, and distributed parallel or asynchronous saves with hierarchical checkpoints from memory to global storage. Minutes and seconds in the diagrams illustrate design targets at different levels, without promising measured times at arbitrary scale.

### [22:41–23:39 | Stability: from deployment order to the 23:29 acceptance checklist](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=1361)

The preceding slide covers network bring-up, environment deployment, Kubernetes installation, training/inference on Kubernetes, and performance validation. It includes BF3/DOCA, RoCE and GPUDirect RDMA, GPU drivers, Fabric Manager, containers, DCGM, then NeMo, Triton, TensorRT-LLM, and relevant benchmarks. It provides a reference deployment sequence for its time.

The [23:29 frame](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=1409) shows delivery checks and tests. The left side covers **distributed checks on every node and aggregation of results**, including versions, enumeration, memory, and interconnect configuration to identify outliers. The right groups tests into two levels:

| Acceptance level on slide | Verifiable items on the right |
|---|---|
| Single node | Peakperf checks BF16, FP32, and TF32 compute. Check PCIe bandwidth, run single-node NCCL performance tests, and stress GPUs continuously with GPU Burn. |
| Multinode, small to large | Validate networking with NCCL, then use GPT training to check application-level behavior. |

The bottom shows example cluster-wide results. The video resolution does not permit reliable transcription of every command, machine row, or threshold on the left. The slide establishes what to test and at which level. It provides no acceptance evidence for a particular 400K-GPU network.

### [23:39–24:53 | Monitoring suite and two troubleshooting slides](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=1419)

- **Monitoring.** Out-of-band SMBPBI checks links, power, temperature, clocks, and ECC. DCGM Exporter feeds GPU runtime metrics into Prometheus. Inspect system logs for driver modules, Fabric Manager, processes stuck in D state, and Xids invisible to a single metric. In IB environments, UFM/Grafana supplies port traffic and error counts. Ethernet/RoCE needs counters appropriate to its own equipment.
- **First set of cases.** Handle NVLink/NVSwitch faults, driver issues, abnormal performance, and GPU silent data corruption separately. Examples include SXids or bus errors, driver hangs or disappearing devices, misidentified topology/low clocks/PCIe settings/GDR paths, and NaNs during training. Narrow the cause using logs, single- and multinode AllReduce, targeted diagnostics, and application loss/gradient consistency. A NaN alone does not identify hardware damage.
- **Second set.** Consider dropped GPUs, ECC/UCE, job hangs, network link flaps, and jitter introduced by observation tools. Examples include prelaunch configuration checks, runtime progress and system-log checks, timeout/exit mechanisms, and restarting with problem nodes removed. Xid, firmware, and driver examples depend on the period and platform. Consult support guidance for the actual GPU, firmware, or NIC before applying version-specific instructions.

### [24:53–28:08 | From GPU kernels to NCCL and network events](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=1493)

- **24:53, GPU kernels.** MegaScale records key operations with CUDA events and uses TP/PP/DP heatmaps to locate slow ranks and inter-rank dependencies. See [the MegaScale paper](https://arxiv.org/abs/2402.15627) for context. xpu_timer records compute and communication through CUDA Runtime, cuBLAS, NCCL, and other interfaces, helping inspect healthy, degraded, or hung timelines and stacks.
- **26:01, NVRx straggler detection.** For PyTorch distributed jobs, first inspect CPU wall time in selected regions. GPU kernel times can optionally be aggregated via CUPTI. The slides distinguish performance relative to the fastest current rank from performance against a rank's own history. These answer “behind peers?” and “slower than before?” respectively.
- **26:44, network kernels.** NPKit places GPU transport and CPU send/receive events in NCCL on one timeline, allowing comparisons by channel and size. C4D locates slowdowns, hangs, and failures by communication domain, rank, device, collective type/algorithm, and other dimensions, producing diagnostic matrices.
- **27:36, NCCL Profiler plugin.** The slide shows a context per communicator, start/end and progress events, and an event mask selecting what to collect. The group/collective, P2P, proxy, and network-plugin layers break a long communication wait into diagnosable stages. Check environment variables and event coverage against the actual NCCL version and [plugin interface documentation](https://github.com/NVIDIA/nccl/blob/master/plugins/profiler/README.md).

### [28:08–30:19 | NVRx and three levels of restart](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=1688)

The slides describe NVRx as an open-source Python extension with four capabilities: automatic restart, hierarchical checkpoints, failure detection, and GPU/NVLink/NIC health checks. The restart diagram gives three **target time ranges**:

| Level | Slide target | Applicable failures |
|---|---|---|
| In-process | About 10–20 seconds | Restart the training loop when the process remains trustworthy, e.g., a Python CPU exception or transient network failure. |
| In-job | About 1–2 minutes | Retain the allocation and recreate training processes, potentially using hot spares, e.g., when a process exited or a fresh CUDA context is needed. |
| Job restart | Several minutes | The scheduler restarts the job for persistent failures that are harder to recover from. |

The policy begins with health checks and rendezvous of healthy workers. Depending on circumstances, use hot spares, reduce batch size if the framework permits, or escalate to an outer restart. The in-process example uses a Python wrapper to notify ranks, destroy the old process group, stop the target function, run checks, reassign ranks, and re-enter the target. A distributed store and timeouts support the sequence. The in-job example makes no assumption that the original process survives. A modified Torch Elastic launcher and rank-monitor client/server use periodic heartbeats, loss of contact, and hangs to trigger diagnosis. If necessary they rebuild CUDA contexts and resume from the last valid checkpoint. Timeouts can follow observed iteration times or manual settings, alongside GPU/NIC checks. Switching to spares or fewer GPUs cannot automatically preserve an arbitrary parallel partition.

### [30:19–31:25 | OAIC and the roadmap at the time](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=1819)

The closing OAIC (Open AI Cloud) discussion describes a deployable software stack spanning bare metal/virtualization, OpenStack/Kubernetes, scheduling and job management, monitoring, performance, and useful training-time goals. The last slide divides plans among IaaS, PaaS, stability, and frameworks, including GB200 support, monitoring/health checks, training, disaggregated prefill/decode, and LargeEP. **OAIC roadmap v0.4** and the earlier **NVRx open-source version** have different contexts. Neither establishes current availability. The talk closes with links to a GPU systems knowledge base and supporting materials.

## 2. Turning stability and resilience into acceptance metrics

### 1. How much useful work survives a failure?

Stability reduces the incidence and spread of faults. Resilience cuts downtime and rollback while preserving correctness after recovery. Simply accommodating more GPUs guarantees neither. Training dashboards may report a healthy network while ranks still wait on peers, rebuild communicators, reload optimizer state, or replay an uncommitted step. Inference has the converse blind spot: a healthy replica may accept new requests while old streams disconnect or KV state becomes invalid during prefill/decode handoff.

Record four timestamps: **alarm detection, traffic restoration, first correct collective/training step, and return to target throughput or SLO**. Track two losses as well: computed training tokens/steps discarded, and the fraction of in-flight inference requests completed without client retry. Separate “useful training time” from MFU. The former includes scheduling, downtime, recovery, and replay in the denominator. MFU based on useful FLOPs in steady steps omits those losses. At 45% steady MFU and 90% useful training time, long-run effective compute utilization is approximately 40.5%.

The [Meta Llama 3 report §3.3.4](https://arxiv.org/html/2407.21783#S3.SS3.SSS4) provides a checkable scale. Over 54 days on 16K GPUs, it recorded 466 job interruptions, 47 planned and 419 unplanned. The window-average unplanned interruption interval was about **3.09 hours**. The paper reports over 90% useful training time, showing how automation, fast diagnosis, and recovery limited failure cost. GPU issues accounted for approximately 58.7% of unplanned interruptions. That denominator excludes planned events and the fraction is specific to this cluster. Linearly extrapolating the interval to 400K GPUs ignores correlated failures, job partitioning, hot spares, and facility-level common causes.

A first-order model makes the assumptions explicit. Let M be the mean interval between relevant failures, T the interval between successful durable checkpoints, C the synchronous foreground cost, and R the time from failure to the first correct step. For approximately independent failures, small losses, and uniform failure times within a checkpoint interval, long-run loss is roughly **C/T + (R + T/2)/M**, with optimal interval about **√(2CM)**. For async writes, C counts only stalls exposed on the critical path. An undurable async copy is not yet a successful checkpoint. When rack/power common causes dominate, snapshot writes queue, or repeated failures trigger multiple restarts, use measured distributions and failure-domain simulations. For **M=3 hours, C=20 seconds, R=120 seconds**, the model yields T of about 11 minutes and expected loss near 7.2%, including about 3.0% each for foreground checkpoint stalls and rollback, plus about 1.1% for recovery. These are illustrations, not Meta or NVIDIA measurements.

### 2. Accept clusters in topology-sized increments and check the worst path first

The value of the 23:29 slide is its placement of delivery checks before recovery. Each level should have pass criteria with retained raw results, software versions, rank→GPU→NIC→switch-port mappings, cable/transceiver models, and the stress matrix. The following is our engineering template, separate from the speaker's slide.

| Gate | What to run | Failures averages can hide |
|---|---|---|
| Node and rack | GPU/HBM, PCIe, NVLink/NVSwitch, power and thermal steady state. Repeat cold starts and sustained loads. | One GPU throttles, link width falls, or correctable error rate increases. |
| NIC and link | Verify actual lanes, FEC and correctable/uncorrectable errors, optical power, port rates, both directions, and varying message sizes. | Errors in one direction, or both breakouts under one physical cage fail together. |
| Rail/plane/pod | Test each rail or plane separately, including short/long paths, building boundaries, hotspots, and backpressure. Inspect QoS, ECN/PFC, and queues. | Traffic skew, upstream PFC propagation, hash collisions, slow ranks. |
| Job and service | AllReduce, AllGather, ReduceScatter, AllToAll, then real EP/CP/PP/DP or disaggregated prefill/decode. Compare before and after failure. | Stable AllReduce hides EP incast and runaway P99. A usable communication domain forms but the runtime cannot restore state. |
| Failure retest | In a controlled acceptance environment, exercise loss of a link or plane, process exit, and GPU/node failures. Check state consistency. | Routes switch but the communicator hangs. Restart succeeds with inconsistent steps or total loss of in-flight requests. |

[NVIDIA's subsequent cluster acceptance tooling](https://developer.nvidia.com/blog/validate-gpu-cluster-readiness-before-ai-workloads-land) also separates DCGM diagnostics, several NCCL communication types, and actual NeMo training. It postdates the talk. Saturating the data plane is insufficient. Report algorithm bandwidth, busbw, port line rate, and effective payload separately, with decimal units and unidirectional/bidirectional conventions. A bidirectional figure is not a one-way ceiling. For 400K GPUs, sample by pod, building, plane, and rail, then exercise cross-domain concurrency and failures. A good 256/512-GPU result cannot be extrapolated directly. Two planes cover the same reachable population. Isolated rails provide native direct access only within a rail, so measure NIC and local interconnect costs of proxy paths such as PXN separately. See our [400K-GPU RoCE design calculation](https://ai-v5.github.io/LLMNews/en/2026/11/25/roce-400k-xai-clos-design/) for topology capacity and port accounting.

### 3. Correlate layers before attributing an NCCL wait to an optic

A useful trace connects job → step → rank → kernel/collective → communicator/channel → physical port. **First see who entered late, then who entered on time but failed to exit promptly.** Late entry commonly comes from data loading, CPU scheduling, model branches, or MoE expert skew. When all ranks enter together but a few paths have long tails, inspect networking, queues, retries, FEC, PCIe, or NVLink. A GPU waiting in a communication kernel may be the victim. Kernel duration shows where it waited. Cross-rank timelines and network events reveal what caused the wait.

Continuously collect low-overhead rank/step percentiles and topology counters. Trigger sampled traces or a profiler as needed so continuous full capture does not change the workload or bottleneck storage. [NCCL RAS](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/troubleshooting/ras.html) emphasizes communicator state and hang diagnosis. The [NCCL Profiler plugin](https://github.com/NVIDIA/nccl/blob/master/plugins/profiler/README.md) emphasizes event timelines. Neither performs automatic recovery. Compare training stragglers against comparable ranks and their own histories. Different PP stages, expert loads, and GPU frequency ranges need different thresholds. Corroborate with process progress, fault counters, and topology proximity so a restart does not mask normal model-load variation.

### 4. Test recovery at the process, job, network, and request boundaries

| Recovery boundary | What survives | What to verify |
|---|---|---|
| In-process restart | Job allocation and a usable outer process | Can old communication/device contexts be cleaned up? Do all ranks return to common state? |
| In-job restart | Scheduler allocation retained, worker processes recreated. Node replacement depends on orchestration and spare capacity. | Rank remapping, rollback time, readable checkpoint, and no repeated restart on the same bad node. |
| Job-level restart | Only durable checkpoints and external scheduler state are assumed. | Requeue, node isolation, new topology bandwidth, and first correct step. |
| Inference capacity recovery | Available replicas or hot spares admit traffic again. | Can remaining capacity handle load? Do cold prefixes inflate the TTFT tail? |
| In-flight request recovery | Migration or reconstruction of request state, including tools or streaming output | Duplicate/missing tokens, client retries, and end-to-end SLO attainment. |

Network plane failover, NCCL communicator reformation, and job-state rollback occur at different layers. The [NCCL communicator API](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/api/comms.html#ncclcommshrink) allows surviving ranks to form a new communicator, but does not establish correct TP/EP/PP model or optimizer sharding on fewer GPUs. Remapping and restoration remain runtime responsibilities. Check [NVRx](https://github.com/NVIDIA/nvidia-resiliency-ext) against the actual version and backend. A 2025 roadmap slide cannot serve as today's support matrix.

**Disaggregated prefill/decode recovery needs checks at three boundaries.** After P fails, re-routing and repeating prefill depend on retained input, spare P capacity, and the TTFT budget. On P→D transfer failure, verify KV handoff completion markers, destination layout, and retry deduplication. When D fails, even a surviving P need not retain generated tokens, sampling state, session state, or the stream boundary. Measure KV transfer P99 separately from decode-side EP A2A P99. Both can look like a stalled long response, but point to different pools.

A later inference example **outside the talk** is [NVIDIA Dynamo's GLM-5.2 two-worker B200 experiment](https://developer.nvidia.com/blog/restore-llm-inference-capacity-in-seconds-with-shadow-engine-recovery-in-nvidia-dynamo/). After killing a worker, the second worker restored service in **7.3 seconds**, compared with **283 seconds** for cold start. This relied on a preinitialized shadow process and shared weights on the same healthy GPUs. The [version documentation](https://docs.nvidia.com/dynamo/v1.6.1/kubernetes/fault-tolerance/shadow-engine-failover) distinguishes process failure from GPU/node failure. It does not promise lossless preservation of those in-flight requests or their KV. The measured claim is “capacity restored in 7.3 seconds,” with in-flight correctness a separate criterion.

Ultimately, **acceptance should reach the first correct step or sufficient correct requests within target, and then verify sustained operation**. A report with one “recovery time” column cannot distinguish a route change, a worker accepting traffic, and an actually recovered application.
