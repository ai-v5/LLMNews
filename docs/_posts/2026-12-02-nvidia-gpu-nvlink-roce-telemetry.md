---
title: "GPU、NVLink 与 RoCE 的监控到底能多快？从 100 ms 仪表盘到 1 µs 硬件事件"
date: 2026-12-02T14:34:00+08:00
last_modified_at: '2026-12-26'
summary: "拆解 NVIDIA GPU、NVSwitch、ConnectX 和 Spectrum 的监控 API、实际采样、硬件打点、导出链路与资源代价。10 µs 能做局部剖析，约 1 µs 能做片上统计，但两者都不等于全网每微秒刷一次监控。"
section: explainer
label: "系统与互联"
tags: [NVIDIA, GPU, NVLink, RoCE, 遥测, 性能分析]
demo: false
sources:
  - title: "NVIDIA Nsight Systems 用户指南"
    url: "https://docs.nvidia.com/nsight-systems/UserGuide/index.html"
  - title: "NVIDIA CUPTI PM Sampling API"
    url: "https://docs.nvidia.com/cupti/api/group__CUPTI__PM__SAMPLING__API.html"
  - title: "NVIDIA DOCA Telemetry Diag 3.6"
    url: "https://networking-docs.nvidia.com/doca/archive/3-6-0/doca-telemetry-diag"
  - title: "Cumulus Linux 5.19 高频遥测"
    url: "https://docs.nvidia.com/networking-ethernet-software/cumulus-linux-519/Monitoring-and-Troubleshooting/High-Frequency-Telemetry/"
  - title: "Cumulus Linux 5.19 ASIC Monitoring"
    url: "https://docs.nvidia.com/networking-ethernet-software/cumulus-linux-519/Monitoring-and-Troubleshooting/ASIC-Monitoring/"
editorial_version: v2
---

10 µs 和 1 µs 监控都有用，前提是先问清三件事：哪个设备在计时、留下了什么数据、多久能读到。在 NVIDIA 现有的量产接口里，Nsight Systems GPU Metrics 可以请求 10 µs 周期，最快档位可配到 5 µs，实际稳定性取决于卡型、指标集和负载；Spectrum 则以 Cumulus 5.19 文档规定的 100 µs 为 HFT 逐点时序下限，同版 ASIC 微突发直方图默认内部采样为 1024 ns（约 1 µs），只存分桶计数；要逐点曲线仍需 HFT。另一条路用 GPU 核函数、NIC 完成或交换机异常的现场时间戳，晚几微秒读取也保留原始打点，只是告警或闭环反馈变慢。

截至 2026-12-02，以下证据分为厂商规格、源码可见行为和工程估算；目标硬件的最小可持续周期、端到端开销及钟差仍待实测，配置范围不能充当部署 SLA。还须逐项核对计数器、驱动、固件和拓扑。

## 1. 微秒级监控要先定清五种口径

| 口径 | 问什么 | 混淆后的误判 |
|---|---|---|
| 事件时间戳粒度 | 事件发生时，设备的计时器能区分多久？ | 时间戳字段用 ns，就认为测量精度和跨机误差也是 1 ns |
| 硬件样本间隔 / 统计窗口 | PMU 多久锁存一次？值是瞬时、累计、窗口平均还是峰值？ | 每 1 ms 重读功耗，就能看到 1 ms 电流毛刺 |
| API 调用延迟 / 数据新鲜度 | 一次读取耗多久？返回的样本实际有多旧？ | 调用 5 µs 返回，就认为拿到了过去 5 µs 的新数据 |
| 拉取与导出周期 | 环形缓冲多久被排空？多久到了存储和告警？ | 芯片以 1 µs 分桶，中心平台也能每 1 µs 查询原始样本 |
| 跨设备对齐误差 | GPU、CPU、NIC、交换机的时间能对到多准？ | 两条时间轴相差 1 µs，就判定谁先阻塞谁 |

下图展示 CPU 配置后异步解码的数据路径；硬件触发仍占计数器槽位、设备缓冲、DMA 带宽和主机算力。

![从 GPU PMU、NIC CQE 和交换机 ASIC 到采集器的数据流示意]({{ '/assets/nvidia-telemetry-data-path.svg' | relative_url }})

## 2. 逐点采样和事件打点有不同接口

| 对象与 API | 有公开依据的周期 / 分辨率 | 数据是什么、不是什么 |
|---|---|---|
| GPU 管理：NVML / nvidia-smi | 传统 GPU 利用率窗口约 167 ms–1 s，SKU 相关；新版 GPM 两次设备/MIG 取样应隔 **超过 100 ms** | 利用率、状态、温度和功耗；不同字段独立更新。指定 `nvidia-smi -lms 10` 只增加轮询 |
| DCGM / dcgm-exporter | DCGM profiling 文档 **100 ms** 下限；dcgm-exporter 本版默认采集 **30 s**，与 Prometheus scrape 独立 | 集群运维/KPI；PM 计数资源会与开发工具冲突；不是 1 ms 硬件探针 |
| GPU 性能：Nsight Systems GPU Metrics | **100 µs 默认**；配置 **10 Hz–200 kHz**，可请求 10 µs，最快档 **5 µs** | 支持的 SM、Tensor、DRAM、PCIe/NVLink 指标集；按 GPU/metric set 实测有效周期及丢样，不是全部字段 |
| GPU 性能：CUPTI PM Sampling | 触发间隔参数可按 ns 或 SYSCLK 周期表示；官方 Python 示例默认 **10 µs**（GPU_TIME 模式）；**未找到通用 1 µs 保证** | 设备侧周期采样并缓冲；GPU_TIME 触发不支持 Turing、GA100，其他限制按组合查询 |
| GPU/NCCL 事件：CUDA events、CUPTI Activity、NCCL profiler | CUDA event 间隔的文档分辨率约 **0.5 µs**；CUPTI/NCCL 事件可用 ns 表示 | 核函数、队列或 collective 的事件边界，不是每 0.5 µs 读取 SM 活跃率 |
| GPU NVLink 端点 / NVSwitch | NVML、DCGM、NVSDM 为计数器/状态读取；**未找到全部逐端口 10/1 µs 逐点刷新保证** | GPU 端聚合吞吐与交换芯片端口不是同一视角。Nsight 可给支持的 GPU 端点高频指标，不等于整柜 NVSwitch |
| ConnectX / RoCE 常规 | Linux RDMA `hw_counters/lifespan` 默认 **10 ms**；是软件缓存期限，不保证精确的 10 ms 周期 | QP/功能/端口统计；`ethtool -S` 可能读另一组统计。不是线速逐包记录 |
| ConnectX / BlueField 诊断：DOCA Telemetry Diag/DTS | 硬件周期可设置、实际周期必须回读；DTS 的批次周期与固件内样本周期独立 | 选定数据 ID 的固件环缓冲；不能仅凭 API 有 ns 参数宣称 10 µs 或 1 µs RoCE 指标普遍可用 |
| ConnectX 事件：libibverbs/mlx5 扩展 CQ | 硬件 completion 时间戳；可读原始 tick 或支持的 wall-clock ns | 有 CQE 的完成事件，能观察 µs 级分布；**不是**每个 RoCE frame、端到端完整链路或每个未请求完成通知的 WQE 的探针 |
| Spectrum-4+ / Cumulus 5.19 HFT | 默认 **5 ms**，配置 **100–12,750 µs**，步长 50 µs；特定 8-lane 端口须 breakout | 逐点 RX/TX、队列/水位或 PFC 等受支持计数；OTLP/IPFIX/本地文件，不是 10 µs 时序 |
| Spectrum / ASIC microburst histogram、WJH | 5.19 直方图默认 **1024 ns** 内部采样；WJH 为条件触发并带硬件时间戳 | 前者输出分布，后者输出选定异常；**都不是**每微秒无损输出全部队列状态 |

相关一手依据：[NVML 利用率](https://docs.nvidia.com/deploy/nvml-api/620/api/structnvmlUtilization__t.html)、[NVML GPM](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlGpmFunctions.html)、[DCGM profiling](https://docs.nvidia.com/datacenter/dcgm/latest/user-guide/feature-overview.html)、[Nsight Systems GPU Metrics 和 NIC Metrics](https://docs.nvidia.com/nsight-systems/UserGuide/index.html)、[CUPTI Python 样例](https://docs.nvidia.com/cupti-python/samples.html)、[CUDA driver events](https://docs.nvidia.com/cuda/cuda-driver-api/cuda_driver_api/group__CUDA__EVENT.html)、[Cumulus HFT](https://docs.nvidia.com/networking-ethernet-software/cumulus-linux-519/Monitoring-and-Troubleshooting/High-Frequency-Telemetry/)、[Cumulus ASIC Monitoring](https://docs.nvidia.com/networking-ethernet-software/cumulus-linux-519/Monitoring-and-Troubleshooting/ASIC-Monitoring/)。

## 3. GPU 用管理查询、PMU 和事件测量不同对象

应用或 exporter 的管理查询走 NVML / DCGM hostengine：开源 [DCGM 4.7.0 的缓存管理器](https://github.com/NVIDIA/DCGM/blob/9fae2867e6e5264fa0fca22a07dc898d591baa21/dcgmlib/src/DcgmCacheManager.cpp#L7920-L7980) 按设备向 NVML 拉一批字段；[GPM 管理器](https://github.com/NVIDIA/DCGM/blob/9fae2867e6e5264fa0fca22a07dc898d591baa21/dcgmlib/src/DcgmGpmManager.cpp#L273-L331) 留下时间窗口两端的样本，再让 NVML 算指标；而下游 [exporter 默认值](https://github.com/NVIDIA/dcgm-exporter/blob/517dd340bea6a7af9688a0f39992b203aec21bfe/internal/pkg/appconfig/defaults.go#L21-L31) 和服务端抓取各有周期。NVML 字段自带[微秒时间戳与更新耗时字段](https://docs.nvidia.com/deploy/nvml-api/620/api/structnvmlFieldValue__t.html)，这些字段不揭示传感器采样周期；开源证据止于 DCGM 调 NVML，内部寄存器访问及固件/传感器调度未公开。

功耗查询也有窗口：`nvmlDeviceGetPowerUsage` 在 Ampere（GA100 除外）及更新 GPU 上按文档可返回 1 s 均值；虽另有 average/instant 字段，但文档并未公开 instant 背后的 ADC 采样周期。测 µs 级供电跃迁须在板级轨路选带宽匹配的电流/电压探头或高速采集，并与负载触发对齐；NVML 只显示整卡功耗，片内单轨电流需另测。详见 [NVML 电源查询](https://docs.nvidia.com/deploy/archive/R550/nvml-api/group__nvmlDeviceQueries.html) 和 [nvidia-smi 指南](https://docs.nvidia.com/deploy/nvidia-smi/index.html)。

设备侧 PM 采样先由 CUPTI 配置芯片/指标、硬件缓冲及触发类型，再调 `cuptiPmSamplingSetConfig` 后启动，GPU 周期性向设备缓冲写原始数据，无需 CPU 逐 tick 请求；随后 `cuptiPmSamplingDecodeData` 解码进主机 counter-data image，取 sample info 再算派生指标；须区分硬件缓冲 overflow 与目标 counter-data image full；Nsight 按卡选指标集和频率，无溢出上限受 SM 规模及整机负载约束。多 pass 指标需分批运行或精简，各 pass 对应独立窗口；CUPTI PM Sampling 的时间采样区别于 [Nsight Compute 对不兼容指标做 kernel replay](https://docs.nvidia.com/nsight-compute/ProfilingGuide/index.html) 的方式。详见 [CUPTI Usage](https://docs.nvidia.com/cupti/main/main.html)、[PM Sampling API](https://docs.nvidia.com/cupti/api/group__CUPTI__PM__SAMPLING__API.html) 和 [设备缓冲到 host 的样例](https://docs.nvidia.com/cupti-python/tutorials/tutorials.html)。

CUDA event 放在 stream 边界上测两点之间的耗时（可能包含其他工作）；应先入队、结束后查询或批量排空，以免逐次同步。CUPTI Activity 经缓冲回调吐出 kernel/memcpy 记录，并做 GPU 与 CPU 时钟换算，分析时用换算后的事件时间。CUPTI Python 样例的 HES（Hardware Event System）开关会在不支持的设备上退回软件 trace，须看实际 trace 确认硬件路径。适合拿它抓 1–10 µs 核函数的起止；要排两个 1 µs 核函数的先后或断言计时精度，须核算 event 分辨率、对齐误差和插桩开销。测同类短核均值时，用一对事件包住一批 launch；追单个核函数的 IRQ 或依赖抖动，就上 activity trace。详见 [CUPTI Activity API](https://docs.nvidia.com/cupti/api/group__CUPTI__ACTIVITY__API.html)。

## 4. NVLink 与 NVSwitch 需对齐端点、端口和 collective

- **GPU 端**：NVML 建议按代际用 `nvmlDeviceGetFieldValues` 读 link 级别字段，旧 utilization counter 查 deprecation 表；DCGM 4.6+ 按 NVLink 代际提供不同字段，累计 COUNT 与已归一化 PROF 字节速率分开计算，累计量速率用 `(C1−C0)/(t1−t0)`，按实际间隔计算，并处理 link reset、计数器类型和有效性标记。Nsight 所选 GPU 指标集里的 NVLink IO 给的是 GPU 端点视角。详见 [NVML NvLink](https://docs.nvidia.com/deploy/nvml-api/620/api/group__NvLink.html) 和 [DCGM Topology and NVLink](https://docs.nvidia.com/datacenter/dcgm/latest/learn/core-services/topology-and-links.html)。
- **交换芯片端**：Blackwell NVSwitch 的公开 port telemetry 走 [NVSDM](https://docs.nvidia.com/datacenter/tesla/nvsdm/index.html)。[DCGM 4.7 模块源码](https://github.com/NVIDIA/DCGM/tree/9fae2867e6e5264fa0fca22a07dc898d591baa21/modules/nvswitch) 给出 NVSDM/NSCQ 分工，未确定内部传输与采样的 MMIO 路线；[Fabric Manager 指南](https://docs.nvidia.com/datacenter/tesla/fabric-manager-user-guide/) 记载 DGX/HGX B200/B300 交换机错误报告由 SXid 转为 NVSDM/DCGM。即便 NVL72 上能每 10 µs 剖析 GPU 端点，交换芯片逐端口的 10 µs 流量也须单独取数。
- **软件通信端**：NCCL API enqueue、GPU kernel/channel 执行、proxy 等待 GPU、NIC completion 各有边界；NCCL [2.32.6 profiler v8](https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2326/release-notes/rel_2-32-6.html) 新增可选 CPU/GPU 时间戳，[2.32.7 源码](https://github.com/NVIDIA/nccl/blob/351f33fd087e0c4d0cfb99f1c61dc13da7996c28/src/device/kernel_profiler.cuh#L16-L66) 中每个 channel 仅一个线程读 `%globaltimer`，按 work counter 对有限槽位取模写入 workStarted/workCompleted，额外阶段发布时加 system fence。它的 [host 校时实现](https://github.com/NVIDIA/nccl/blob/351f33fd087e0c4d0cfb99f1c61dc13da7996c28/src/plugin/profiler.cc#L298-L396) 用单线程探针写 host-pinned 缓冲，取最短 CPU 前后夹逼区间的中点做映射，半宽即无法靠密集打点消除的不确定度。[插件约定](https://github.com/NVIDIA/nccl/blob/351f33fd087e0c4d0cfb99f1c61dc13da7996c28/plugins/profiler/README.md) 也单独区分了 collective 的 host stop 和设备完成。

比如 AllToAll 慢了 30 µs，先查相关 rank/channel 是否 late arrival、GPU 等数据或 proxy/NIC 尾巴，再核对受支持的 NVLink/HBM 端点曲线和交换端口异常。100 ms 吞吐曲线可能抹掉阻塞；单卡 10 µs 曲线只覆盖本卡，其余链路须看对应端口。

## 5. ConnectX、BlueField 与 Spectrum 的 RoCE 监控分四路

### 5.1 高频读取 sysfs 只会加重管理面负担

Linux [RDMA sysfs](https://github.com/torvalds/linux/blob/693c2e04e3f1d4c59af236e1211b7b8cb165a790/drivers/infiniband/core/sysfs.c#L762-L838) 的 `show_hw_stats` 持锁查缓存是否过期，过期调用驱动 `get_hw_stats`；[默认 lifespan](https://github.com/torvalds/linux/blob/693c2e04e3f1d4c59af236e1211b7b8cb165a790/include/rdma/ib_verbs.h#L628-L638) 是 10 ms，按 jiffies 实现，缓存时间更新取决于驱动是否返回整组计数；[mlx5_ib](https://github.com/torvalds/linux/blob/693c2e04e3f1d4c59af236e1211b7b8cb165a790/drivers/infiniband/hw/mlx5/counters.c#L295-L320) 相关 Q-counter 走 `mlx5_cmd_exec_inout`，[mlx5e](https://github.com/torvalds/linux/blob/693c2e04e3f1d4c59af236e1211b7b8cb165a790/drivers/net/ethernet/mellanox/mlx5/core/en_stats.c#L882-L935) 的物理端口相关统计走 PPCNT 寄存器。每 µs 读 sysfs 只会增加用户/内核态切换、锁争用和固件命令；关缓存不会加快硬件采样。查计数器前先对清层次和窗口：物理口 bytes、某 PCP 的 PFC pause、RDMA QP 序列错误、CNP 收发、ECN 标记包，各自落在不同层。

### 5.2 固件先采样，再由主机批量搬运

[DOCA 3.6 Telemetry Diag](https://networking-docs.nvidia.com/doca/archive/3-6-0/doca-telemetry-diag) 先注册设备和数据 ID，选 On-demand / Single / Repetitive 模式及 layout，由设备定时写固件环形缓冲；数据 ID 数量与类型约束可达周期，启动后用 `doca_telemetry_diag_get_sample_period` 确认实际值。layout 可共享样本时间戳或按计数器打点，须确认是否同拍锁存；Synchronized start 采集窗口会停计数，速率归一化须扣除这一时段。文档建议缓冲至少容纳平均读出间隔样本量的两倍。

[DOCA Telemetry Service](https://networking-docs.nvidia.com/doca/archive/3-6-0/doca-telemetry-service-guide) 的 `sample-time-us` 管外层迭代，诊断 provider 有独立的内层样本周期和每批样本数；忙等比 sleep 抖动低，却占 CPU。外层 10 ms 和内层固件周期各算各的，内部 ns 参数也不保证厂商已实测 1 µs。Nsight 直接跑 `--nic-metrics=hf` 时要求 ConnectX-7 / BF3+、对应固件和 `mlx5_fwctl`，且明确不含 RoCE、IPoIB 和 Send Waits 计数；`hf-via-dts` 走的是另一条采集路径，逐字段核验。[Nsight NIC Metrics](https://docs.nvidia.com/nsight-systems/UserGuide/index.html)。

### 5.3 completion / 端口时间戳绕过逐次 syscall

建扩展 CQ 并请求 `IBV_WC_EX_WITH_COMPLETION_TIMESTAMP` 或对应的 wall-clock 选项后，NIC 在完成事件处写 CQE，软件直接轮询映射好的 CQ。rdma-core [mlx5 provider](https://github.com/linux-rdma/rdma-core/blob/4b7b208c6ba521aef52c6d6205677cd70942dafd/providers/mlx5/cq.c#L1577-L1591) 直接转出 CQE 的 64-bit big-endian 时间戳，需要 ns 时再按 clock info 换算；[选择读函数](https://github.com/linux-rdma/rdma-core/blob/4b7b208c6ba521aef52c6d6205677cd70942dafd/providers/mlx5/cq.c#L1697-L1718) 取决于 flags 和设备能力。轮询省去逐 completion ioctl 但仍占核、cache line 与内存带宽，能看到 WQE 完成尾延迟；消息拆出的多帧、unsignaled WQE 和远端应用消费 RDMA WRITE 的时刻须另测。要做包级单向时延，须明确物理端口打点位置：部分 ConnectX 以太网路径里 RX 时间戳和 CQE 压缩互斥，端口级 TX 打点和 CQE 生成也发生在两个时刻。详见 [NVIDIA 时间戳说明](https://docs.nvidia.com/doca/doca-documentation-v2-10-0.pdf#page=967)。

### 5.4 交换机 ASIC 用 100 µs 采曲线、约 1 µs 分桶

对逐点曲线，Cumulus 5.19 的 [HFT](https://docs.nvidia.com/networking-ethernet-software/cumulus-linux-519/Monitoring-and-Troubleshooting/High-Frequency-Telemetry/) 在受支持的 Spectrum-4+ 端口采 TX/RX bytes、TC/PG 队列占用或水位，按数据类型经 OTLP、IPFIX 或本地文件导出，也可以让交换机只吐派生的 step-time 结果。Nsight 集成 Spectrum-X 时，由 DTS 向交换机下发 HFT/IPFIX 配置、收数据再对齐应用 trace；文档提到首次配置和模板交换约需 25 s，单次采集最长 10 分钟——初始化和导出耗时与采样周期本身完全独立。[Nsight Systems Ethernet Switch Metrics](https://docs.nvidia.com/nsight-systems/UserGuide/index.html)。

分布则用 [Cumulus 5.19 Microburst Histogram](https://docs.nvidia.com/networking-ethernet-software/cumulus-linux-519/Monitoring-and-Troubleshooting/ASIC-Monitoring/#microburst-histogram) 按端口 RX/TX 对包数或字节数的突增分桶，默认 1024 ns 内部采样。采集端每窗口只拿各桶计数，部分字段读后按窗口重置；约 1 µs 高流量窗口的数量可见，无法找出具体哪个 1 µs、某队列多深；队列长度与微突发吞吐直方图各有用途。定位具体时刻需配合 [WJH](https://developer.nvidia.com/blog/diagnosing-network-issues-faster-with-wjh) 的延迟/拥塞阈值、丢包原因、端口和硬件时间戳——能看见多少取决于阈值、限速和导出策略，用于筛选异常，覆盖范围小于无损包捕获。其中的 1024 ns 适用于指定功能版本和配置，其他 Spectrum 设备监控 SLA 另行验收。

## 6. 10 µs 定位故障、1 µs 放在设备侧

1. **10 µs 做手术刀式定位。** 只对出问题的节点或几张卡开 GPU PM，压紧指标集和时长，再叠上 NCCL/NVTX step 标记，看 EP dispatch、GEMM overlap、combine 和配套 DMA 有没有错位。~1 µs 短核换设备事件去拆，10 µs PM 桶颗粒度太粗。生产上常用的另一招是 [PyTorch Flight Recorder](https://pytorch.org/blog/flight-recorder-a-new-lens-for-understanding-nccl-watchdog-timeouts/)：有限环形缓冲保留 collective 历史，卡住时捞最近窗口对比各 rank 序号与时刻；它不同于 GPU PMU，要区分 enqueue 与 complete。
2. **约 1 µs 放在设备侧检测、局部采样和反馈控制。** 400/800 Gb/s 线速在 1 µs 内分别送约 50/100 kB；若两条 800 Gb/s ingress 同时灌进一条 800 Gb/s egress 且没有提前限速，积压按 100 kB/µs 增长，10 µs 就到 1 MB。用 100 µs 均值去看，持续 1 µs 的增量会被摊薄 100 倍；累计计数里总字节还是多了，丢掉的是峰值和事件顺序。要看原始细节，就用 WJH 筛选事件、NIC CQE/PHC、小规模主动探针，或端口镜像加专用采集；要在线决策，就放在设备旁边跑。
3. **控制面和观测面拆开。** [DOCA PCC](https://networking-docs.nvidia.com/doca/archive/3-6-0/doca-pcc-application-guide) 让 NIC 硬件在数据/ACK/NACK/CNP/RTT 事件上触发 DPA 算法，看 per-flow 状态直接反馈速率，中心平台不进闭环。Meta 的 [MetaRoCE](https://engineering.fb.com/2026/08/24/networking-traffic/metaroce-rdma-transport-ai-ethernet/) 同样把 per-path RTT/ECN/利用率交给端点处理，这是 Meta 自己的传输方案，区别于 NVIDIA 原生 RoCE 配置；[HPCC](https://dspace.mit.edu/entities/publication/2414a72f-069e-4df4-bc0e-b0db4474c959) 作为学术与业界的机制参照，让选定报文携带逐跳 INT 信息供端点反馈，Spectrum SKU 支持情况须另查。
4. **时钟同步比时间戳单位更要紧。** GPU 时钟靠 CPU 时间锚点拟合；NIC 可能是 RTC 或自由运行计数器；交换机跨设备对齐优先硬件 PTP。落盘保留原始时钟、时钟域、换算版本和误差界。两台设备误差上界各 1 µs，差值不确定度就已经到了 ±2 µs，还没算打点位置、量化和排队；这时两条记录差 1 µs，根本排不出先后。光纤单程传播约 5 µs/km，跨机房闭环无法一概设定为 1 µs。

## 7. CPU、GPU、DPU/NPU 的开销集中在搬运、解码和插桩

| 方案 | 计算开销在哪里 | 数据与扰动 |
|---|---|---|
| NVML/DCGM、sysfs/ethtool 逐次问 | 用户/kernel 切换、锁、driver/固件 round-trip；轮询进程占核 | 频繁读取可能重读同样本、放大管理命令和争用 |
| GPU PMU 采到设备缓冲 | PM 触发和硬件计数器选择，CPU 批量拉取和解码；不等于每个 tick 起一个 CUDA kernel | 有限 counter mux / trace buffer，读出与拷贝消耗共享路径；不同配置会丢样或影响负载，未公开统一百分比 |
| GPU/NPU 插桩 | 设备指令读时钟、写槽；记录多个阶段还可能发 fence；CPU drain | 消耗指令槽、cache/片上缓冲、HBM/总线；只选 CTA/lane、减少栈采样与事件率 |
| NIC CQE / firmware / DPU | NIC 写 CQE 或固件采样；host/DPU poll/解码，PCC 另占 DPA 可编程资源 | 高 CQE 频率、DMA/PCIe、CQ cache 读及压缩取舍；offload 只换承担者 |
| 交换机 ASIC bins / 异常导出 | ASIC 先聚合或触发；switch CPU/本地 agent 序列化与发出 | 窗口化丢掉顺序，镜像可能增带宽；限定端口/TC 以及装载窗口 |

按单设备每条记录 64 B 做估算：10 µs 是 100k records/s、6.4 MB/s；1 µs 是 1M records/s、64 MB/s。72 台设备达到 0.461 GB/s 和 4.608 GB/s（未计封包、压缩、复制），100,000 台设备若全开 1 µs，原始流达 6.4 TB/s，按十进制算每天约 553 PB。若每条记录耗 2 µs CPU 时间，单设备分别吃掉 0.2 核和 2 核；批处理和按字段筛选能压低单条成本，忙等则是没新数据也占核。64 B 是本文假设；Cumulus 文档举过 100 µs、单端口单计数、10 s 约 90 MB 的例子。缓冲容量也有限：1 µs、64 B、16 MiB 环形缓冲单设备只够留约 262 ms，消费跟不上就得定好覆盖、背压或丢弃策略；选丢弃保性能时必须上报 drop 计数。

NPU 侧遵循同一套逻辑。[CANN 9.1 msprof](https://www.hiascend.com/doc_center/source/en/CANNCommunityEdition/910/devaids/Profiling/atlasprofiling_16_0011.html) 区分 AI Core 的 task-based 与 sample-based：后者 `--aic-freq` 是 1–100 Hz；950PR/950DT 的 `--sys-hardware-mem-freq` 对 QoS/SoC 部分可达 10 kHz（100 µs），其余对应项上限仍是 100 Hz；950 的 block-level profiling 走事件路径，全部 AI Core 指标的 100 µs 周期仍待各项核实；NPU 微秒规格按 SKU、指标和工具版本核实，优先复用独立计时器/计数器、就地写批量环缓冲。CPU 侧的 [Grace 硬件 PMU/perf](https://docs.nvidia.com/dccpu/grace-perf-tuning-guide/measuring-performance.html) 也和周期读功耗分开：采样溢出中断和栈回溯本身会抢 CPU。

## 8. 全集群常开低频、局部触发高频并验收

- **常开层（秒级到分钟级）**：DCGM/NVML GPU 状态、DCGM exporter、RoCE 端口/队列与错误滑窗，同时上报 drop/gap 指标。落盘 P95/P99、最大值和覆盖率；缺失数据标缺口，别补 0。
- **诊断层（10 ms → 1 ms → 100 µs）**：先固定 NIC/交换机端口、priority、rank 和 collective 序号，对比流量、CNP/PFC、设备忙时和 step 抖动。受支持的 Spectrum 端口用 HFT；高频 NIC 挑一小批计数器，启动后回读 actual period。
- **局部事件层（10 µs → 1 µs）**：只对少数节点或端口开短时 PM/事件/NCCL channel trace 或交换机 ASIC 直方图，留出有界的触发前后窗口。多平面、多轨组网要记清 `rail_id` 与 `plane_id` 各自含义、GPU/NIC/port 映射和实际路径，避免将单端口证据外推全网。
- **上生产前验收**：同一模型同一批量依次跑无监控、仅事件、仅 PM/网络及组合全开，至少对比 tokens/s、step p50/p99、CPU core time、PCIe/DMA、buffer overflow 和时钟偏移残差。对 10 ms/1 ms/100/10/1 µs 候选档位，查原始设备时间戳的相邻差值分布、重复时间戳、序号缺口、时钟误差和样本到达延迟；平稳负载下计数值连续相等很正常，还需核对时间戳、差值分布才能判断缓存。注入已知时间和强度的脉冲验证短 burst 识别、公开打点定义和误差界；可用“吞吐回退 ≤2%、step p99 回退 ≤5%”当工程预算门槛，由业务容忍度定，非 NVIDIA 承诺。

最小验证从 GPU 0、约 5 秒、请求 10 µs 开始，先跑 `--gpu-metrics-set=help` 确认目标硬件指标集合，并确认没有其他工具占用 PMU：

```bash
nsys profile --trace=cuda,nvtx --sample=none --cpuctxsw=none \
  --gpu-metrics-devices=0 --gpu-metrics-frequency=100000 \
  --duration=5 -o gpu-10us ./representative_workload
```

100000 Hz 只是请求值：同一负载先跑 10000 Hz 基线，与 100000 Hz 对照，查实际 trace 时间戳及 overflow 后决定是否试 200000 Hz。网络的 1 µs 直方图另做短窗口对照，按分布和事件去关联，别强行和 GPU 的逐点样本按行 join。

十万卡采购应避免无法验收的“全量 1 µs 监控”，改成四项可验证指标：哪些事件在设备侧保留时间戳，哪些状态在本地做约 1 µs 量级统计，哪些 10 µs 逐点指标必须在短窗口内无丢样，以及由谁负责把几套时钟对齐。落实四项，比调快仪表盘刷新率更利于定位问题。
