---
title: "GPU、NVLink 与 RoCE 的监控到底能多快？从 100 ms 仪表盘到 1 µs 硬件事件"
date: 2026-12-02T14:34:00+08:00
last_modified_at: "2026-12-02"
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
layout: post
lang: zh-CN
version_of: /2026/12/02/nvidia-gpu-nvlink-roce-telemetry/
permalink: /2026/12/02/nvidia-gpu-nvlink-roce-telemetry/v1/
alternate: /en/2026/12/02/nvidia-gpu-nvlink-roce-telemetry/v1/
---

**先给结论：10 µs 和 1 µs 都有用，但要问「谁在那里计时、留下什么、多久能读到」。** NVIDIA 的量产接口里，GPU 的 Nsight Systems GPU Metrics 可以请求 10 µs 周期，工具最快可配置到 5 µs，是否稳定取决于卡型、指标集和负载。Spectrum 交换机的 HFT 逐点时序在 Cumulus 5.19 文档里最低是 **100 µs**；同版 ASIC 微突发直方图的内部采样却有 **1024 ns**，默认约 1 µs。因为它只保留分桶统计，不会给你一条每微秒一个点的曲线。第三种方式是 GPU 核函数、NIC 完成或交换机异常出现时就地打点，几微秒后才被消费也不影响原始时间戳，但影响告警或控制的时效。

> **证据边界**：截至 2026-12-02。以下区分厂商公开规格、源码可见行为与工程估算。没有用目标硬件实测最小可持续周期、端到端开销或时钟误差；文档中的配置范围不是部署 SLA。计数器、驱动、固件和拓扑要逐项核对。

## 1. 「微秒级」至少涉及五个不同的量

| 口径 | 问什么 | 混淆后的误判 |
|---|---|---|
| 事件时间戳粒度 | 事件发生时，设备的计时器能区分多久？ | 时间戳字段用 ns，就认为测量精度和跨机误差也是 1 ns |
| 硬件样本间隔 / 统计窗口 | PMU 多久锁存一次？值是瞬时、累计、窗口平均还是峰值？ | 每 1 ms 重读功耗，就能看到 1 ms 电流毛刺 |
| API 调用延迟 / 数据新鲜度 | 一次读取耗多久？返回的样本实际有多旧？ | 调用 5 µs 返回，就认为拿到了过去 5 µs 的新数据 |
| 拉取与导出周期 | 环形缓冲多久被排空？多久到了存储和告警？ | 芯片以 1 µs 分桶，中心平台也能每 1 µs 查询原始样本 |
| 跨设备对齐误差 | GPU、CPU、NIC、交换机的时间能对到多准？ | 两条时间轴相差 1 µs，就判定谁先阻塞谁 |

下图看的是**数据走向**。CPU 配置监控并最终解码，并不意味着 CPU 每个采样点都在同步调用一次。硬件触发也不等于零开销：计数器资源、设备缓冲、DMA、主机消费都有成本。

![从 GPU PMU、NIC CQE 和交换机 ASIC 到采集器的数据流示意]({{ '/assets/nvidia-telemetry-data-path.svg' | relative_url }})

## 2. 时间尺度与接口总表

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

## 3. GPU 芯片：三条路径解决三类问题

**第一条是管理面。** 应用或 exporter 通过 NVML / DCGM hostengine 发出查询。开源 [DCGM 4.7.0 的缓存管理器](https://github.com/NVIDIA/DCGM/blob/9fae2867e6e5264fa0fca22a07dc898d591baa21/dcgmlib/src/DcgmCacheManager.cpp#L7920-L7980) 能看见按设备向 NVML 拉一批字段；[GPM 管理器](https://github.com/NVIDIA/DCGM/blob/9fae2867e6e5264fa0fca22a07dc898d591baa21/dcgmlib/src/DcgmGpmManager.cpp#L273-L331) 保留时间窗口两端的样本再请 NVML 计算指标。下游 [exporter 默认值](https://github.com/NVIDIA/dcgm-exporter/blob/517dd340bea6a7af9688a0f39992b203aec21bfe/internal/pkg/appconfig/defaults.go#L21-L31) 和服务端抓取是两个独立周期。NVML 字段里的[微秒时间戳与更新耗时字段](https://docs.nvidia.com/deploy/nvml-api/620/api/structnvmlFieldValue__t.html) 不能倒推传感器采样频率。闭源 NVML 内部的寄存器、固件/传感器调度不由这些开源调用点证明。

功耗还要再拆一层：`nvmlDeviceGetPowerUsage` 在 Ampere（GA100 除外）及更新 GPU 按文档可返回 1 s 平均；另有 average/instant 字段，但 **instant ≠ ADC 周期已披露**。测 µs 级供电跃迁应该按板级轨路选合适带宽的电流/电压探头或高速采集，跟工作负载触发对齐。不要将 NVML 显示的整卡瓦数当成芯片内部某个电源轨的电流。见 [NVML 电源查询](https://docs.nvidia.com/deploy/archive/R550/nvml-api/group__nvmlDeviceQueries.html) 和 [nvidia-smi 指南](https://docs.nvidia.com/deploy/nvidia-smi/index.html)。

**第二条是设备侧周期采样。** 按 CUPTI API 先建立芯片/指标配置、指定硬件缓冲及触发类型，`cuptiPmSamplingSetConfig` 后 Start；GPU 周期性把原始数据放入设备缓冲，CPU 不需要跟着每个 tick 发请求。随后 `cuptiPmSamplingDecodeData` 读入 host counter-data image，取 sample info、评估派生指标；区分硬件缓冲 overflow 和解码目的地 counter-data image full。Nsight 可选指标集、逐卡频率；SM 实例规模和整机负载影响无溢出上限。若某套指标要多个 pass，再分别运行或减少指标，不能把分开的 pass 当同一时刻。CUPTI PM Sampling 是时间采样，不是 [Nsight Compute 对不兼容指标做 kernel replay](https://docs.nvidia.com/nsight-compute/ProfilingGuide/index.html) 的同一口径。见 [CUPTI Usage](https://docs.nvidia.com/cupti/main/main.html)、[PM Sampling API](https://docs.nvidia.com/cupti/api/group__CUPTI__PM__SAMPLING__API.html) 和 [设备缓冲到 host 的样例](https://docs.nvidia.com/cupti-python/tutorials/tutorials.html)。

**第三条是事件时间线。** CUDA event 放在 stream 的两个边界，测的是执行到边界之间的时间，可能夹进其他工作；需要避免每次插事件马上同步，先入队，结束后查询或分批排空。CUPTI Activity 通过缓冲回调给出 kernel/memcpy 活动，GPU 时间和 CPU 时间做转换，不能把回调时间当事件时间。CUPTI Python 样例还提供 HES（Hardware Event System）开关，设备不支持时回退软件 trace，不能只看设置就断定硬件路径已启用。用它抓 1–10 µs kernel 的开始/结束是合理的；若要断言计时精度或两个 1 µs kernel 的先后，仍须看 event 分辨率、对齐误差和测量开销。比如测同类短核平均耗时，可用一对事件包住一批 launch；测每个核的 IRQ/依赖抖动，改用活动 trace。见 [CUPTI Activity API](https://docs.nvidia.com/cupti/api/group__CUPTI__ACTIVITY__API.html)。

## 4. NVLink 与 NVSwitch：端点吞吐、交换端口、collective 是三张图

- **GPU 端**：NVML 首选按代际使用 `nvmlDeviceGetFieldValues` 查 link scope 的字段，旧 utilization counter 方法看当前 deprecation 表；DCGM 4.6+ 对新旧 NVLink 代际走不同字段，累计 COUNT 和已归一化 PROF bytes rate 不要混算。累计量的速率是 `(C1−C0)/(t1−t0)`，不是除以配置间隔；link reset、计数器类型和有效状态要处理。Nsight 所选 GPU set 可见的 NVLink IO 是 GPU 端点视角。见 [NVML NvLink](https://docs.nvidia.com/deploy/nvml-api/620/api/group__NvLink.html)、[DCGM Topology and NVLink](https://docs.nvidia.com/datacenter/dcgm/latest/learn/core-services/topology-and-links.html)。
- **交换芯片端**：Blackwell NVSwitch 的公开监控是 [NVSDM](https://docs.nvidia.com/datacenter/tesla/nvsdm/index.html)，可查 port telemetry；[DCGM 4.7 模块源码](https://github.com/NVIDIA/DCGM/tree/9fae2867e6e5264fa0fca22a07dc898d591baa21/modules/nvswitch) 公开了 NVSDM/NSCQ 后端分工，不能把内部传输和采样一概假定为某种具体 MMIO 路线。[Fabric Manager 指南](https://docs.nvidia.com/datacenter/tesla/fabric-manager-user-guide/) 对 DGX/HGX B200/B300 的 switch errors 明确说明了从以往 SXid 到 NVSDM/DCGM 的变化。即便使用 NVL72，能够每 10 µs 剖析端点，也不等于已得到每条 Switch port 的 10 µs 流量。
- **软件通信端**：NCCL API enqueue、GPU kernel/channel 实际运行、proxy 等待 GPU、NIC completion 分别是不同边界。NCCL [2.32.6 profiler v8](https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2326/release-notes/rel_2-32-6.html) 加入可选的 CPU/GPU 时间戳。在 [2.32.7 源码](https://github.com/NVIDIA/nccl/blob/351f33fd087e0c4d0cfb99f1c61dc13da7996c28/src/device/kernel_profiler.cuh#L16-L66) 中，channel 的一个线程读取 `%globaltimer`，以 work counter 对有限槽位取模，写 workStarted/workCompleted，额外阶段的发布有 system fence；不是每个线程都上报。其 [host 校时实现](https://github.com/NVIDIA/nccl/blob/351f33fd087e0c4d0cfb99f1c61dc13da7996c28/src/plugin/profiler.cc#L298-L396) 用单线程探针写 host-pinned buffer，取最短 CPU 前后夹逼的中点做映射，并保留半宽不确定度。更短的打点间隔不能消除这个不确定度。[插件约定](https://github.com/NVIDIA/nccl/blob/351f33fd087e0c4d0cfb99f1c61dc13da7996c28/plugins/profiler/README.md) 还特别区分 collective 的 host stop 和设备完成。

诊断例：一个 AllToAll 慢了 30 µs，先看关联 rank/channel 是 late arrival、GPU 等数据还是 proxy/NIC 尾巴；再看受支持的 NVLink/HBM 端点曲线和交换端口异常。仅看 100 ms 吞吐时序，可能完全看不见这次阻塞；仅看某张卡的 10 µs 曲线，又不能宣称整柜所有链路都空闲。

## 5. ConnectX、BlueField 与 Spectrum：同为 RoCE，起码四条不同路径

### 5.1 管理查询：不是 CPU 直接在读每一帧

Linux [RDMA sysfs](https://github.com/torvalds/linux/blob/693c2e04e3f1d4c59af236e1211b7b8cb165a790/drivers/infiniband/core/sysfs.c#L762-L838) 的 `show_hw_stats` 持锁判断缓存有效性，过期后调用驱动 `get_hw_stats`；[默认 lifespan](https://github.com/torvalds/linux/blob/693c2e04e3f1d4c59af236e1211b7b8cb165a790/include/rdma/ib_verbs.h#L628-L638) 为 10 ms，按 jiffies 实现，缓存时间更新还取决于驱动是否返回整组计数。[mlx5_ib](https://github.com/torvalds/linux/blob/693c2e04e3f1d4c59af236e1211b7b8cb165a790/drivers/infiniband/hw/mlx5/counters.c#L295-L320) 的相关 Q-counter 走 `mlx5_cmd_exec_inout`；[mlx5e](https://github.com/torvalds/linux/blob/693c2e04e3f1d4c59af236e1211b7b8cb165a790/drivers/net/ethernet/mellanox/mlx5/core/en_stats.c#L882-L935) 的相关物理端口统计则走 PPCNT 寄存器访问。**每 µs 读一次 sysfs，只会多做用户态/内核开销、争锁或打固件命令；关缓存也不是加速硬件采样。** 计数器先按语义核验：物理口 bytes、某 PCP 的 PFC pause、RDMA QP 序列错误、CNP 收发、ECN 标记包，不应当成同一层同一窗口。

### 5.2 固件周期诊断：先设快时钟，再按批次搬走

[DOCA 3.6 Telemetry Diag](https://networking-docs.nvidia.com/doca/archive/3-6-0/doca-telemetry-diag) 的公开路径是注册设备与数据 ID，选择 On-demand / Single / Repetitive 模式和 layout，设备定时采样写**固件环形缓冲**。数据 ID 数量和类型影响可实现周期，配置并启动后用 `doca_telemetry_diag_get_sample_period` 再确认；指定更小值不保证兑现。有些 layout 共享样本时间戳，有些按计数器带时间戳，不能假设永远同一拍锁存。Synchronized start 模式在采集窗口会停计数，做速率归一化时需扣除该段时间。文档建议缓冲留出至少平均单次读出间产生样本量的两倍。

[DOCA Telemetry Service](https://networking-docs.nvidia.com/doca/archive/3-6-0/doca-telemetry-service-guide) 又加了一层：`sample-time-us` 控制外层迭代，诊断 provider 有独立的内部样本周期与每批样本数。忙等替代 sleep 能降低 host 调度抖动，却会吃 CPU；不该拿外层 10 ms 当内层上限，也不该把内部 ns 参数当厂商实测 1 µs。Nsight 直接 `--nic-metrics=hf` 的文档对 ConnectX-7 / BF3+、固件及 `mlx5_fwctl` 有要求，**明确不含 RoCE、IPoIB 和 Send Waits 那些计数**；`hf-via-dts` 是另一采集路径，要逐字段核验支持，不仅是参数换个名字。[Nsight NIC Metrics](https://docs.nvidia.com/nsight-systems/UserGuide/index.html)。

### 5.3 completion / 端口时间戳：低时延路径不经逐次 syscall

创建扩展 CQ 并请求 `IBV_WC_EX_WITH_COMPLETION_TIMESTAMP` 或适用的 wall-clock 选项后，NIC 在相应完成事件处写 CQE，软件轮询已经映射的 CQ。rdma-core [mlx5 provider](https://github.com/linux-rdma/rdma-core/blob/4b7b208c6ba521aef52c6d6205677cd70942dafd/providers/mlx5/cq.c#L1577-L1591) 的读法就是把 CQE 内 64-bit big-endian timestamp 转出来，若需换成 ns 使用 clock info；[选择读函数](https://github.com/linux-rdma/rdma-core/blob/4b7b208c6ba521aef52c6d6205677cd70942dafd/providers/mlx5/cq.c#L1697-L1718) 取决于 flags 和设备能力。不必每个 completion 发 ioctl，但 poller 仍消耗核、cache line 和内存带宽。用 CQE 可看 WQE 的完成尾延迟；被拆成多帧的消息、unsignaled WQE、一次 RDMA WRITE 被远端应用实际消费的时刻，不能从一个本地 CQE 还原。做包级单向时延要明确物理端口 timestamp 点，一些 ConnectX Ethernet RX timestamp 与 CQE 压缩互斥，且端口级 TX 打点和 CQE 生成时刻不同，见 [NVIDIA 时间戳说明](https://docs.nvidia.com/doca/doca-documentation-v2-10-0.pdf#page=967)。

### 5.4 交换机 ASIC：100 µs 的曲线与约 1 µs 的直方图可以同时是真的

**逐点曲线**：Cumulus 5.19 的 [HFT](https://docs.nvidia.com/networking-ethernet-software/cumulus-linux-519/Monitoring-and-Troubleshooting/High-Frequency-Telemetry/) 在支持的 Spectrum-4+ 端口采 TX/RX bytes、TC/PG occupancy 或水位等。按所选数据走 OTLP、IPFIX 或本地文件，交换机也可以只出派生 step-time 结果。Nsight 的 Spectrum-X 集成由 DTS 请求交换机配置 HFT/IPFIX、收数据并对齐应用 trace；文档提示首次配置/模板交换可能耗约 25 s，单次交换机指标最多 10 分钟。这是**初始化/导出延迟与捕获周期彼此独立**的例子。[Nsight Systems Ethernet Switch Metrics](https://docs.nvidia.com/nsight-systems/UserGuide/index.html)。

**分布而非曲线**：[Cumulus 5.19 Microburst Histogram](https://docs.nvidia.com/networking-ethernet-software/cumulus-linux-519/Monitoring-and-Troubleshooting/ASIC-Monitoring/#microburst-histogram) 支持按端口 RX/TX 对包数或字节数的 burst 分桶，默认 1024 ns。CPU/collector 拿的是每个集合窗口里各桶计数，有的导出字段读后按窗口重置。它能回答「这一窗口多少个约 1 µs 小窗出现高流量」，不能回答「是哪 1 µs、哪队列堆了多少」；队列长度直方图和微突发吞吐直方图也是两种。要补事件定位，配合 [WJH](https://developer.nvidia.com/blog/diagnosing-network-issues-faster-with-wjh) 的延迟/拥塞阈值、丢包原因、端口及硬件时间戳，阈值、速率限制和导出机制决定可见性，不当作无损包捕获。1024 ns 是指定功能版本/配置的内部分桶，不是所有 Spectrum 设备通用监控 SLA。

## 6. 业界怎么用 10 µs、1 µs

1. **10 µs 用于手术刀式定位。** 对选中的一个节点或几张卡开 GPU PM、限制计数器与短窗口，再配 NCCL/NVTX step 标记，观察 EP dispatch、GEMM overlap、combine、配套 DMA 是否错位。对 ~1 µs kernel 改用设备事件，不拿 10 µs PM 桶解释它内部每段动作。生产上常见的另一招是 [PyTorch Flight Recorder](https://pytorch.org/blog/flight-recorder-a-new-lens-for-understanding-nccl-watchdog-timeouts/) 以有限环形缓冲记录 collective 历史，卡住时取最近窗口，对比各 rank 的序号与时刻。不要把它当 GPU PMU，也别把 enqueue 当 complete。
2. **约 1 µs 更适合设备侧检测、局部取样或反馈控制。** 400/800 Gb/s 满速在 1 µs 分别可送约 **50/100 kB**。假设两个 800 Gb/s ingress 同时冲向一个 800 Gb/s egress 且没有早期限速，积压按 **100 kB/µs** 增加，10 µs 可到 **1 MB**。100 µs 均值会把持续 1 µs 的增量摊薄 100 倍；但累计计数仍看得见字节增量，丢掉的是**峰值和发生顺序**。需要原始细节，用 WJH 选事件、NIC CQE/PHC、小规模主动探针，或端口镜像/专用采集；需要在线做决定，就在设备附近处理。
3. **控制面和观测面不要串在一起。** [DOCA PCC](https://networking-docs.nvidia.com/doca/archive/3-6-0/doca-pcc-application-guide) 的 NIC 硬件按数据/ACK/NACK/CNP/RTT 等事件触发 DPA 算法，算法看 per-flow 状态再反馈速率；中心平台不在闭环里。Meta [MetaRoCE](https://engineering.fb.com/2026/08/24/networking-traffic/metaroce-rdma-transport-ai-ethernet/) 也是把 per-path RTT/ECN/利用率交给端点，不等价于 Nvidia 原生 RoCE 开启某个配置。学术与业界 [HPCC](https://dspace.mit.edu/entities/publication/2414a72f-069e-4df4-bc0e-b0db4474c959) 让选定报文携带逐跳 INT 信息，由端点提取反馈；这是机制参照，不代表通用 Spectrum SKU 开了 HPCC。
4. **同步比时间戳单位重要。** GPU 时钟用 CPU 时间锚点拟合；NIC 可能是 RTC 或 free-running counter；交换机跨设备对齐优先硬件 PTP。保存原始时钟、时钟域、转换版本和误差。若两个设备误差上界各为 1 µs，跨设备差值不确定度已有 ±2 µs，尚未计入打点位置、量化和排队。此时两事件显示相差 1 µs，不能排先后。光纤传播本身约 5 µs/km 单程，所以整个多机房闭环也不能假设 1 µs 内完成。

## 7. CPU、GPU、DPU/NPU 到底花了什么

| 方案 | 计算开销在哪里 | 数据与扰动 |
|---|---|---|
| NVML/DCGM、sysfs/ethtool 逐次问 | 用户/kernel 切换、锁、driver/固件 round-trip；轮询进程占核 | 频繁读取可能重读同样本、放大管理命令和争用 |
| GPU PMU 采到设备缓冲 | PM 触发和硬件计数器选择，CPU 批量拉取和解码；不等于每个 tick 起一个 CUDA kernel | 有限 counter mux / trace buffer，读出与拷贝消耗共享路径；不同配置会丢样或影响负载，未公开统一百分比 |
| GPU/NPU 插桩 | 设备指令读时钟、写槽；记录多个阶段还可能发 fence；CPU drain | 消耗指令槽、cache/片上缓冲、HBM/总线；只选 CTA/lane、减少栈采样与事件率 |
| NIC CQE / firmware / DPU | NIC 写 CQE 或固件采样；host/DPU poll/解码，PCC 另占 DPA 可编程资源 | 高 CQE 频率、DMA/PCIe、CQ cache 读及压缩取舍；offload 只换承担者 |
| 交换机 ASIC bins / 异常导出 | ASIC 先聚合或触发；switch CPU/本地 agent 序列化与发出 | 窗口化丢掉顺序，镜像可能增带宽；限定端口/TC 以及装载窗口 |

**算一笔 CPU 和缓冲账**（模型，不是实测）。单设备 64 B/记录；10 µs 是 100k records/s、6.4 MB/s，1 µs 是 1M records/s、64 MB/s。72 设备分别是 **0.461 GB/s / 4.608 GB/s**，未计封包、压缩、复制。100,000 设备在 1 µs 全量为 **6.4 TB/s** 原始数据，约 **553 PB/天**（十进制）。如果单记录处理成本 2 µs，单设备分别需要 **0.2 个核 / 2 个核** 的 CPU 时间；批量与按字段筛选能降每条开销，忙等即使没新数据也会占核。Cumulus 文档还举过 100 µs、一个端口一个计数、10 s 约 90 MB 的实际格式体量示例，不能把这里假设的 64 B/记录当厂商格式。1 µs、64 B、16 MiB 环形缓冲单设备只保留约 **262 ms**，超时需要覆盖/背压/丢弃策略；以丢弃换性能时必须上报 drop 计数。

**NPU 对照**：[CANN 9.1 msprof](https://www.hiascend.com/doc_center/source/en/CANNCommunityEdition/910/devaids/Profiling/atlasprofiling_16_0011.html) 明确区分 AI Core task-based 与 sample-based：后者 `--aic-freq` 1–100 Hz；950PR/950DT 的 `--sys-hardware-mem-freq` 对 **QoS/SoC** 部分可达 10 kHz（100 µs），其余相应项目仍为 100 Hz 上限。950 的 block-level profiling 是事件路径，不能说成「全部 AI Core 指标支持 100 µs」。设计 NPU 方案同理：优先复用独立计时器/计数器、就地写批量环缓冲；只有目标 SKU、指标、工具版本确认才写微秒规格。CPU 侧 [Grace 硬件 PMU/perf](https://docs.nvidia.com/dccpu/grace-perf-tuning-guide/measuring-performance.html) 也不同于高频读取 CPU 功耗；采样溢出中断和栈回溯本身会抢 CPU。

## 8. 可落地的集群分层与验收

- **常开层（秒级到分钟级）**：DCGM/NVML GPU 状态、DCGM exporter、RoCE 端口/队列与错误滑窗，保持有 drop/gap 指标。存 P95/P99、最大值与覆盖率，不用细时钟虚构「0」。
- **诊断层（10 ms → 1 ms → 100 µs）**：先固定 NIC/交换机端口、priority、rank、collective 序号，比较流量、CNP/PFC、设备 busy 与 step 抖动。受支持的 Spectrum ports 用 HFT，高频 NIC 先回读 actual period，select 一小批 counters。
- **局部事件层（10 µs → 1 µs）**：只对几个节点/端口开短时 PM/事件/NCCL channel trace 或交换 ASIC histogram，保留有限的触发前后窗口。对多平面、多轨组网，记录 `rail_id` 与 `plane_id` 各自含义、GPU/NIC/port mapping 和实际路径，不能用一个 port 的证据替全网。
- **上生产前**：同一模型同一批量依次跑无监控、仅事件、仅 PM/网络和组合开启，至少比较 tokens/s、step p50/p99、CPU core time、PCIe/DMA、buffer overflow、对 clock offset 的残差。对 10 ms/1 ms/100/10/1 µs 候选，检查设备原始时间戳的相邻差值分布、重复时间戳、序号缺口、时钟误差、样本到达延迟；不要把平稳 workload 下两次相同计数值认成缓存。用已知时间、负载强度的脉冲验证短 burst 能否被识别，发布时公开打点定义及误差。示例验收门槛可选「吞吐回退 ≤2%、step p99 回退 ≤5%」，是业务预算，不是 NVIDIA 承诺。

最小复现可从 GPU 0、单次约 5 秒、10 µs 配置开始（先用 `--gpu-metrics-set=help` 确认所需硬件指标集合，并确认没有其他 PMU owner）：

```bash
nsys profile --trace=cuda,nvtx --sample=none --cpuctxsw=none \
  --gpu-metrics-devices=0 --gpu-metrics-frequency=100000 \
  --duration=5 -o gpu-10us ./representative_workload
```

这里 100000 Hz 是**请求值**。同一个 workload 先以 10000 Hz 跑参考组，再对 100000 Hz 跑 A/B，读取 trace 实际时间戳和 overflow 后再决定是否尝试 200000 Hz；网络的 1 µs 直方图另做短窗口对照，不将其与 GPU 的逐点样本强行按行 join。

**最后的设计判断**：对十万卡，不应采购「全量 1 µs 监控」这种没有定义的指标。可验收的需求是**哪些事件在设备侧保留时间戳，哪些状态在本地做 1 µs 量级统计，哪些 10 µs 点必须在短窗口无丢样，以及谁负责把几套时钟对齐**。这四项比把 dashboard 的刷新时间调快更能定位问题。
