---
title: "GPU、NVLink 与 RoCE 监控能有多快：从 100 ms 仪表盘到 1 µs 硬件事件"
date: 2026-12-02T14:34:00+08:00
last_modified_at: "2026-12-22"
summary: "拆解 NVIDIA GPU、NVSwitch、ConnectX 和 Spectrum 的监控 API、实际采样、硬件打点、导出链路与资源代价。10 µs 适合短窗口局部剖析，约 1 µs 适合片上分桶统计和设备侧打点。"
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
---

10 µs 和 1 µs 监控都有用，前提是先问清三件事：哪个设备在计时、留下了什么数据、多久能读到。在 NVIDIA 现有的量产接口里，Nsight Systems GPU Metrics 可以请求 10 µs 周期，最快档位可配到 5 µs，实际稳不稳取决于卡型、指标集和负载。Spectrum 交换机在 Cumulus 5.19 文档里的 HFT 逐点时序最低为 100 µs；同一版本的 ASIC 微突发直方图内部采样却是 1024 ns（约 1 µs），因为它只存分桶计数，输出的是分布，要逐点曲线就得回到 HFT。第三条路是在事件现场打点：GPU 核函数、NIC 完成或交换机异常触发时直接记录硬件时间戳，晚几微秒消费，原始时间依然准确，变慢的只是告警或闭环反馈。

## 1. 「微秒级」其实混着五个不同的量

| 维度 | 实际在问什么 | 常见误判 |
|---|---|---|
| 事件时间戳粒度 | 事件发生时，设备计时器能分辨多短的间隔 | 字段单位是 ns，就以为精度和跨机误差也有 1 ns |
| 硬件采样间隔 / 统计窗口 | PMU 多久锁存一次，值是瞬时、累计、窗口均值还是峰值 | 每 1 ms 读一次功耗，就指望抓到 1 ms 电流毛刺 |
| API 调用延迟 / 数据新鲜度 | 一次读取花多久，返回的样本实际有多旧 | 调用 5 µs 返回，就以为拿到最近 5 µs 的新样本 |
| 拉取与导出周期 | 环形缓冲多久排空，数据多久到存储和告警 | 芯片按 1 µs 分桶，就以为中心平台能每 1 µs 查到原始点 |
| 跨设备对齐误差 | GPU、CPU、NIC、交换机几套时钟能对到多准 | 两条时间轴差 1 µs，就断定谁先阻塞了谁 |

下图画的是数据走向。CPU 负责配置监控和事后解码，不必在每个采样点上同步调一次接口；硬件触发同样吃预算，计数器槽位、设备缓冲、DMA 带宽和主机消费都算在开销里。

![从 GPU PMU、NIC CQE 和交换机 ASIC 到采集器的数据流示意]({{ '/assets/nvidia-telemetry-data-path.svg' | relative_url }})

## 2. 时间尺度与接口总表

| 对象与 API | 公开周期 / 分辨率 | 实际产出与适用范围 |
|---|---|---|
| GPU 管理：NVML / nvidia-smi | 传统利用率窗口约 167 ms–1 s（SKU 相关）；新版 GPM 两次设备/MIG 取样建议隔 > 100 ms | 利用率、状态、温度和功耗，各字段独立更新；`nvidia-smi -lms 10` 只加快轮询频率 |
| DCGM / dcgm-exporter | DCGM profiling 文档下限 100 ms；当前 exporter 默认采集 30 s，与 Prometheus scrape 独立 | 集群运维和 KPI；PM 计数资源会与开发工具冲突，做 1 ms 级探测要换设备侧接口 |
| GPU 性能：Nsight Systems GPU Metrics | 默认 100 µs，配置范围 10 Hz–200 kHz；可请求 10 µs，最快档 5 µs | 覆盖受支持的 SM、Tensor、DRAM、PCIe/NVLink 指标集；有效周期和丢样率按卡型与指标集实测 |
| GPU 性能：CUPTI PM Sampling | 触发间隔按 ns 或 SYSCLK 周期设定；官方 Python 示例默认 10 µs（GPU_TIME 模式），无通用 1 µs 规格 | 设备侧周期采样并写入缓冲；GPU_TIME 触发不支持 Turing 和 GA100，其余限制按软硬件组合查询 |
| GPU/NCCL 事件：CUDA events、CUPTI Activity、NCCL profiler | CUDA event 间隔文档分辨率约 0.5 µs；CUPTI/NCCL 事件以 ns 表示 | 核函数、队列和 collective 的事件边界；SM 活跃率时序要走 PM Sampling |
| GPU NVLink 端点 / NVSwitch | NVML、DCGM、NVSDM 读计数器与状态；无全端口 10/1 µs 逐点刷新规格 | GPU 端聚合吞吐与交换芯片端口是两个视角；Nsight 高频指标覆盖的是受支持的 GPU 端点，整柜端口要看交换机侧接口 |
| ConnectX / RoCE 常规 | Linux RDMA `hw_counters/lifespan` 默认 10 ms（软件缓存期限，实际刷新非严格 10 ms） | QP、功能和端口统计；`ethtool -S` 可能读另一组计数，线速逐包采集要走其他路径 |
| ConnectX / BlueField 诊断：DOCA Telemetry Diag/DTS | 硬件周期可设，实际值须回读；DTS 外层批次周期与固件内采样周期独立 | 选定数据 ID 的固件环形缓冲；API 接受 ns 参数，具体 RoCE 指标能否跑出 10 µs 或 1 µs 要按配置验证 |
| ConnectX 事件：libibverbs/mlx5 扩展 CQ | 硬件 completion 时间戳，可读原始 tick 或受支持的 wall-clock ns | 记录带 CQE 的完成事件，适合看 µs 级分布；视角聚焦在请求了完成通知的 WQE，单帧细节和端到端全程要靠其他探针 |
| Spectrum-4+ / Cumulus 5.19 HFT | 默认 5 ms，配置范围 100–12,750 µs，步长 50 µs；特定 8-lane 端口须 breakout | 逐点 RX/TX、队列水位或 PFC 等受支持计数，经 OTLP/IPFIX/本地文件导出，最低 100 µs |
| Spectrum / ASIC microburst histogram、WJH | 5.19 直方图默认 1024 ns 内部采样；WJH 按条件触发并附硬件时间戳 | 直方图输出流量分布，WJH 输出选定异常，保留的是聚合统计与触发样本 |

相关一手依据：[NVML 利用率](https://docs.nvidia.com/deploy/nvml-api/620/api/structnvmlUtilization__t.html)、[NVML GPM](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlGpmFunctions.html)、[DCGM profiling](https://docs.nvidia.com/datacenter/dcgm/latest/user-guide/feature-overview.html)、[Nsight Systems GPU Metrics 和 NIC Metrics](https://docs.nvidia.com/nsight-systems/UserGuide/index.html)、[CUPTI Python 样例](https://docs.nvidia.com/cupti-python/samples.html)、[CUDA driver events](https://docs.nvidia.com/cuda/cuda-driver-api/cuda_driver_api/group__CUDA__EVENT.html)、[Cumulus HFT](https://docs.nvidia.com/networking-ethernet-software/cumulus-linux-519/Monitoring-and-Troubleshooting/High-Frequency-Telemetry/)、[Cumulus ASIC Monitoring](https://docs.nvidia.com/networking-ethernet-software/cumulus-linux-519/Monitoring-and-Troubleshooting/ASIC-Monitoring/)。

## 3. GPU 芯片：三条路径解决三类问题

**管理面。** 应用或 exporter 通过 NVML / DCGM hostengine 发查询。开源 [DCGM 4.7.0 缓存管理器](https://github.com/NVIDIA/DCGM/blob/9fae2867e6e5264fa0fca22a07dc898d591baa21/dcgmlib/src/DcgmCacheManager.cpp#L7920-L7980) 按设备向 NVML 拉一批字段；[GPM 管理器](https://github.com/NVIDIA/DCGM/blob/9fae2867e6e5264fa0fca22a07dc898d591baa21/dcgmlib/src/DcgmGpmManager.cpp#L273-L331) 留下时间窗口两端的样本，再让 NVML 算指标。下游 [exporter 默认值](https://github.com/NVIDIA/dcgm-exporter/blob/517dd340bea6a7af9688a0f39992b203aec21bfe/internal/pkg/appconfig/defaults.go#L21-L31) 和服务端抓取各走各的周期。NVML 字段自带[微秒时间戳与更新耗时](https://docs.nvidia.com/deploy/nvml-api/620/api/structnvmlFieldValue__t.html)，它反映的是 API 更新时刻，传感器本身多久采一次要看厂商规格。开源代码只覆盖到 DCGM 调用 NVML 这一层，NVML 内部的寄存器访问和固件调度是闭源的。

功耗还要再拆一层：`nvmlDeviceGetPowerUsage` 在 Ampere（GA100 除外）及更新 GPU 上按文档可返回 1 s 均值；虽另有 average/instant 字段，但文档并未公开 instant 背后的 ADC 采样周期。真要测 µs 级供电跃迁，应该在板级轨路上接带宽匹配的电流/电压探头或高速采集设备，并跟负载触发对齐；NVML 显示的是整卡功率，跟片内某个电源轨的瞬态电流是两码事。详见 [NVML 电源查询](https://docs.nvidia.com/deploy/archive/R550/nvml-api/group__nvmlDeviceQueries.html) 和 [nvidia-smi 指南](https://docs.nvidia.com/deploy/nvidia-smi/index.html)。

**设备侧周期采样。** 用 CUPTI 时，先配好芯片/指标、硬件缓冲和触发类型，调 `cuptiPmSamplingSetConfig` 后启动。GPU 自己按周期往设备缓冲里写原始数据，CPU 不必每个 tick 发请求。事后由 `cuptiPmSamplingDecodeData` 解码进主机 counter-data image，取 sample info 再算派生指标；排障时要把硬件缓冲 overflow 和目标 counter-data image full 分开看。Nsight 支持按卡选指标集和频率，SM 规模与整机负载决定了无溢出的频率上限。遇到要分多个 pass 的指标集，就分批跑或精简指标，每个 pass 抓到的都是各自运行窗口的数据。CUPTI PM Sampling 做的是时间采样，区别于 [Nsight Compute 靠 kernel replay 处理不兼容指标](https://docs.nvidia.com/nsight-compute/ProfilingGuide/index.html) 的方式。详见 [CUPTI Usage](https://docs.nvidia.com/cupti/main/main.html)、[PM Sampling API](https://docs.nvidia.com/cupti/api/group__CUPTI__PM__SAMPLING__API.html) 和 [设备缓冲到 host 的样例](https://docs.nvidia.com/cupti-python/tutorials/tutorials.html)。

**事件时间线。** CUDA event 放在 stream 的两个边界上，量的是流执行到两点间的耗时，中间可能夹着别的工作。习惯上先批量入队，结束后再查询或排空，免得插一次同步一次。CUPTI Activity 经缓冲回调吐出 kernel/memcpy 记录，并做 GPU 与 CPU 时钟换算，分析时用换算后的事件时间。CUPTI Python 样例还带 HES（Hardware Event System）开关，设备不支持时会退回软件 trace，跑完得看 trace 确认实际走了哪条路径。拿它抓 1–10 µs 核函数的起止很合适；如果要判两个 1 µs 核函数的先后或断言计时精度，先把 event 分辨率、对齐误差和插桩开销算清楚。测同类短核均值时，用一对事件包住一批 launch；追单个核函数的 IRQ 或依赖抖动，就上 activity trace。详见 [CUPTI Activity API](https://docs.nvidia.com/cupti/api/group__CUPTI__ACTIVITY__API.html)。

## 4. NVLink 与 NVSwitch：端点吞吐、交换端口、collective 是三张图

- **GPU 端**：NVML 建议按代际用 `nvmlDeviceGetFieldValues` 读 link 级别字段，旧的 utilization counter 先查当前 deprecation 表。DCGM 4.6+ 对新旧 NVLink 代际拆了不同字段，累计 `COUNT` 和已归一化的 `PROF` 字节速率要分开算。累计量算速率一律用 `(C1−C0)/(t1−t0)`，除数用实际间隔而非配置周期，同时处理好 link reset、计数器类型和有效性标记。Nsight 所选 GPU 指标集里的 NVLink IO 给的是 GPU 端点视角。详见 [NVML NvLink](https://docs.nvidia.com/deploy/nvml-api/620/api/group__NvLink.html) 和 [DCGM Topology and NVLink](https://docs.nvidia.com/datacenter/dcgm/latest/learn/core-services/topology-and-links.html)。
- **交换芯片端**：Blackwell NVSwitch 的公开 port telemetry 走 [NVSDM](https://docs.nvidia.com/datacenter/tesla/nvsdm/index.html)。[DCGM 4.7 模块源码](https://github.com/NVIDIA/DCGM/tree/9fae2867e6e5264fa0fca22a07dc898d591baa21/modules/nvswitch) 公开了 NVSDM 和 NSCQ 两个后端的分工，内部传输和采样封装在后端之下。[Fabric Manager 指南](https://docs.nvidia.com/datacenter/tesla/fabric-manager-user-guide/) 明确写了 DGX/HGX B200/B300 的交换机告警从早期的 SXid 切到了 NVSDM/DCGM。哪怕在 NVL72 上能每 10 µs 剖析 GPU 端点，交换芯片逐端口的 10 µs 流量仍是另一份数据。
- **软件通信端**：NCCL API enqueue、GPU kernel/channel 执行、proxy 等待 GPU、NIC completion 是四个独立边界。NCCL [2.32.6 profiler v8](https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2326/release-notes/rel_2-32-6.html) 加了可选的 CPU/GPU 时间戳。在 [2.32.7 源码](https://github.com/NVIDIA/nccl/blob/351f33fd087e0c4d0cfb99f1c61dc13da7996c28/src/device/kernel_profiler.cuh#L16-L66) 里，每个 channel 只有选定的一个线程读 `%globaltimer`，按 work counter 对有限槽位取模写入 `workStarted`/`workCompleted`，额外阶段发布时加 system fence。它的 [host 校时实现](https://github.com/NVIDIA/nccl/blob/351f33fd087e0c4d0cfb99f1c61dc13da7996c28/src/plugin/profiler.cc#L298-L396) 用单线程探针写 host-pinned 缓冲，取最短 CPU 前后夹逼区间的中点做映射，并保留半宽作为不确定度——打点再密，这部分不确定度也不会消失。[插件约定](https://github.com/NVIDIA/nccl/blob/351f33fd087e0c4d0cfb99f1c61dc13da7996c28/plugins/profiler/README.md) 也单独区分了 collective 的 host stop 和设备完成。

举个排障例子：某个 AllToAll 慢了 30 µs，先查相关 rank/channel 是 late arrival、GPU 等数据，还是 proxy/NIC 尾巴，再去对齐受支持的 NVLink/HBM 端点曲线和交换端口异常。100 ms 吞吐曲线很容易把这次 30 µs 阻塞抹平；单张卡的 10 µs 曲线覆盖的也只是这张卡，整柜其余链路得看对应端口的数据。

## 5. ConnectX、BlueField 与 Spectrum：同一条 RoCE 链路，四条不同路径

### 5.1 管理查询：别指望靠狂读 sysfs 拿到微秒曲线

Linux [RDMA sysfs](https://github.com/torvalds/linux/blob/693c2e04e3f1d4c59af236e1211b7b8cb165a790/drivers/infiniband/core/sysfs.c#L762-L838) 的 `show_hw_stats` 持锁查缓存是否过期，过期才调驱动的 `get_hw_stats`；[默认 lifespan](https://github.com/torvalds/linux/blob/693c2e04e3f1d4c59af236e1211b7b8cb165a790/include/rdma/ib_verbs.h#L628-L638) 是 10 ms，按 jiffies 实现，缓存时间戳要不要刷新还得看驱动是否返回了整组计数。[mlx5_ib](https://github.com/torvalds/linux/blob/693c2e04e3f1d4c59af236e1211b7b8cb165a790/drivers/infiniband/hw/mlx5/counters.c#L295-L320) 的相关 Q-counter 走 `mlx5_cmd_exec_inout`，[mlx5e](https://github.com/torvalds/linux/blob/693c2e04e3f1d4c59af236e1211b7b8cb165a790/drivers/net/ethernet/mellanox/mlx5/core/en_stats.c#L882-L935) 的相关物理端口统计走 PPCNT 寄存器。每 µs 刷一次 sysfs，换来的只是用户/内核态切换、锁争用和固件命令堆积；关掉缓存也改变不了硬件自身的采样节拍。查计数器前先对清层次和窗口：物理口 bytes、某 PCP 的 PFC pause、RDMA QP 序列错误、CNP 收发、ECN 标记包，各自落在不同层。

### 5.2 固件周期诊断：设备先快采，主机按批次搬

[DOCA 3.6 Telemetry Diag](https://networking-docs.nvidia.com/doca/archive/3-6-0/doca-telemetry-diag) 的用法是注册设备和数据 ID，选 On-demand / Single / Repetitive 模式和 layout，由设备定时写固件环形缓冲。数据 ID 的数量和类型会卡住最短可达周期，配完启动后必须用 `doca_telemetry_diag_get_sample_period` 回读实际值。不同 layout 的打点规则也不一致，有的共享样本时间戳，有的按计数器单独打点，分析前要核对是否同一拍锁存。Synchronized start 模式会在采集窗口停计数，算速率时扣掉这段时间。文档建议缓冲容量至少留出平均单次读出间样本量的两倍。

[DOCA Telemetry Service](https://networking-docs.nvidia.com/doca/archive/3-6-0/doca-telemetry-service-guide) 在外面又包了一层：`sample-time-us` 控的是外层轮询迭代，诊断 provider 另有独立的内部采样周期和每批样本数。把 sleep 换成忙等能压低主机调度抖动，代价是吃满 CPU 核。外层 10 ms 和内层固件周期各算各的，内部 ns 参数能兑现多少以回读结果为准。Nsight 直接跑 `--nic-metrics=hf` 时要求 ConnectX-7 / BF3+、对应固件和 `mlx5_fwctl`，且明确不含 RoCE、IPoIB 和 Send Waits 计数；`hf-via-dts` 走的是另一条采集路径，字段支持情况要逐项查表。[Nsight NIC Metrics](https://docs.nvidia.com/nsight-systems/UserGuide/index.html)。

### 5.3 完成与端口时间戳：绕开逐次 syscall

建扩展 CQ 并请求 `IBV_WC_EX_WITH_COMPLETION_TIMESTAMP` 或对应的 wall-clock 选项后，NIC 在完成事件处写 CQE，软件直接轮询映射好的 CQ。rdma-core [mlx5 provider](https://github.com/linux-rdma/rdma-core/blob/4b7b208c6ba521aef52c6d6205677cd70942dafd/providers/mlx5/cq.c#L1577-L1591) 的读法是转出 CQE 里的 64-bit big-endian 时间戳，需要 ns 时再按 clock info 换算；[选哪个读函数](https://github.com/linux-rdma/rdma-core/blob/4b7b208c6ba521aef52c6d6205677cd70942dafd/providers/mlx5/cq.c#L1697-L1718) 取决于 flags 和设备能力。这条路免去了每个 completion 一次 ioctl，但轮询本身仍占核、cache line 和内存带宽。用它看 WQE 完成尾延迟很顺手；至于消息拆出的多帧、unsignaled WQE，或远端应用实际消费一次 RDMA WRITE 的时刻，都要另行测量。要做包级单向时延，得钉死物理端口打点位置：部分 ConnectX 以太网路径里 RX 时间戳和 CQE 压缩互斥，端口级 TX 打点和 CQE 生成也发生在两个时刻。详见 [NVIDIA 时间戳说明](https://docs.nvidia.com/doca/doca-documentation-v2-10-0.pdf#page=967)。

### 5.4 交换机 ASIC：100 µs 逐点曲线和约 1 µs 直方图各干各的

**逐点曲线。** Cumulus 5.19 的 [HFT](https://docs.nvidia.com/networking-ethernet-software/cumulus-linux-519/Monitoring-and-Troubleshooting/High-Frequency-Telemetry/) 在受支持的 Spectrum-4+ 端口采 TX/RX bytes、TC/PG 队列占用或水位，按数据类型经 OTLP、IPFIX 或本地文件导出，也可以让交换机只吐派生的 step-time 结果。Nsight 集成 Spectrum-X 时，由 DTS 向交换机下发 HFT/IPFIX 配置、收数据再对齐应用 trace；文档提到首次配置和模板交换约需 25 s，单次采集最长 10 分钟——初始化和导出耗时与采样周期本身完全独立。[Nsight Systems Ethernet Switch Metrics](https://docs.nvidia.com/nsight-systems/UserGuide/index.html)。

**分布直方图。** [Cumulus 5.19 Microburst Histogram](https://docs.nvidia.com/networking-ethernet-software/cumulus-linux-519/Monitoring-and-Troubleshooting/ASIC-Monitoring/#microburst-histogram) 按端口 RX/TX 对包数或字节数的突增分桶，默认 1024 ns 内部采样。采集端每个窗口拿到的是各桶计数，部分字段读取后按窗口重置。它回答的是“这个窗口里有几个约 1 µs 小窗冲过了高流量档”；队列长度直方图和微突发吞吐直方图各看各的维度。真要定位具体时刻和异常队列，得配合 [WJH](https://developer.nvidia.com/blog/diagnosing-network-issues-faster-with-wjh) 的延迟/拥塞阈值、丢包原因、端口和硬件时间戳——能看见多少取决于阈值、限速和导出策略，适合当精准异常快照。这里的 1024 ns 是 Cumulus 5.19 该直方图功能的默认内部分桶周期，按版本和配置生效。

## 6. 业界怎么落地 10 µs 和 1 µs

1. **10 µs 做手术刀式定位。** 只对出问题的节点或几张卡开 GPU PM，压紧指标集和时长，再叠上 NCCL/NVTX step 标记，看 EP dispatch、GEMM overlap、combine 和配套 DMA 有没有错位。~1 µs 短核换设备事件去拆，10 µs PM 桶颗粒度太粗。生产上常用的另一招是 [PyTorch Flight Recorder](https://pytorch.org/blog/flight-recorder-a-new-lens-for-understanding-nccl-watchdog-timeouts/)：用有限环形缓冲存 collective 历史，挂住时捞出最近窗口比各 rank 的序号和时刻，同时分清它看的是 collective 记录里的 enqueue 和 complete 两个边界。
2. **约 1 µs 放在设备侧检测、局部采样和反馈控制。** 线速下 400/800 Gb/s 在 1 µs 里能分别送出约 50/100 kB。假设两条 800 Gb/s ingress 同时灌进一条 800 Gb/s egress 且没有提前限速，积压按 100 kB/µs 增长，10 µs 就到 1 MB。用 100 µs 均值去看，持续 1 µs 的增量会被摊薄 100 倍；累计计数里总字节还是多了，丢掉的是峰值和事件顺序。要看原始细节，就用 WJH 筛选事件、NIC CQE/PHC、小规模主动探针，或端口镜像加专用采集；要在线决策，就放在设备旁边跑。
3. **控制面和观测面拆开。** [DOCA PCC](https://networking-docs.nvidia.com/doca/archive/3-6-0/doca-pcc-application-guide) 让 NIC 硬件在数据/ACK/NACK/CNP/RTT 事件上触发 DPA 算法，看 per-flow 状态直接反馈速率，中心平台不进闭环。Meta 的 [MetaRoCE](https://engineering.fb.com/2026/08/24/networking-traffic/metaroce-rdma-transport-ai-ethernet/) 同样把 per-path RTT/ECN/利用率交给端点处理，这是 Meta 自己的传输方案，和 NVIDIA 原生 RoCE 配置各算各的。[HPCC](https://dspace.mit.edu/entities/publication/2414a72f-069e-4df4-bc0e-b0db4474c959) 则让选定报文携带逐跳 INT 信息供端点反馈，属于机制参照，具体到某个 Spectrum SKU 要看实际支持清单。
4. **时钟同步比时间戳单位更要紧。** GPU 时钟靠 CPU 时间锚点拟合；NIC 可能是 RTC 或自由运行计数器；交换机跨设备对齐优先硬件 PTP。落盘时把原始时钟、时钟域、换算版本和误差界一并保留。两台设备误差上界各 1 µs，差值不确定度就已经到了 ±2 µs，还没算打点位置、量化和排队；这时两条记录差 1 µs，根本排不出先后。光纤单程传播约 5 µs/km，跨机房闭环预算也得按物理时延算。

## 7. CPU、GPU、DPU/NPU 到底付了什么成本

| 方案 | 开销落在哪里 | 数据副作用与扰动 |
|---|---|---|
| NVML/DCGM、sysfs/ethtool 逐次查 | 用户/内核态切换、锁、驱动/固件往返，轮询进程占核 | 频度过高会重复读到同样本，放大管理命令与锁争用 |
| GPU PMU 写设备缓冲 | PM 触发与硬件计数器选路，CPU 批量拉取解码（并非每 tick 起 CUDA kernel） | 受限于 counter mux 与 trace 缓冲，导出和拷贝吃共享路径；丢样率与扰动随配置变化，厂商无统一百分比 |
| GPU/NPU 插桩 | 设备指令读时钟、写槽位；多阶段发布可能加 fence，CPU 负责排空 | 耗指令槽、cache/片上缓冲及 HBM/总线；需限定 CTA/lane，控住栈采样和事件率 |
| NIC CQE / 固件 / DPU | NIC 写 CQE 或固件采样，host/DPU 轮询解码；PCC 另占 DPA 可编程资源 | 涉及 CQE 频率、DMA/PCIe、CQ cache 读和压缩取舍；offload 只是换了谁来买单 |
| 交换机 ASIC 分桶 / 异常导出 | ASIC 先聚合或触发，switch CPU/本地 agent 序列化发出 | 窗口化会丢顺序，镜像会增带宽；需限定端口、TC 与采集窗口 |

按每台设备每条记录 64 B 粗算一笔账：10 µs 是 100k records/s、6.4 MB/s；1 µs 是 1M records/s、64 MB/s。放大到 72 台设备就是 0.461 GB/s 和 4.608 GB/s（未计封包、压缩、复制）。十万台设备全开 1 µs，原始流达 6.4 TB/s，按十进制算每天约 553 PB。若每条记录耗 2 µs CPU 时间，单设备分别吃掉 0.2 核和 2 核；批处理和按字段筛选能压低单条成本，忙等则是没新数据也占核。实际厂商格式和这里的 64 B 假设不同——Cumulus 文档举过 100 µs、单端口单计数、10 s 约 90 MB 的例子。缓冲也扛不了多久：1 µs、64 B、16 MiB 环形缓冲单设备只够留约 262 ms，消费跟不上就得定好覆盖、背压或丢弃策略；选丢弃保性能时必须上报 drop 计数。

NPU 侧遵循同一套逻辑。[CANN 9.1 msprof](https://www.hiascend.com/doc_center/source/en/CANNCommunityEdition/910/devaids/Profiling/atlasprofiling_16_0011.html) 区分 AI Core 的 task-based 与 sample-based：后者 `--aic-freq` 是 1–100 Hz；950PR/950DT 的 `--sys-hardware-mem-freq` 对 QoS/SoC 部分可达 10 kHz（100 µs），其余对应项上限仍是 100 Hz；950 的 block-level profiling 走的是事件路径。给 NPU 写微秒规格前，先按 SKU、指标项和工具版本逐项核实，架构上同样优先复用独立计时器/计数器、就地写批量环缓冲。CPU 侧的 [Grace 硬件 PMU/perf](https://docs.nvidia.com/dccpu/grace-perf-tuning-guide/measuring-performance.html) 也和周期读功耗分开：采样溢出中断和栈回溯本身会抢 CPU。

## 8. 可落地的集群分层与验收

- **常开层（秒级到分钟级）**：DCGM/NVML GPU 状态、DCGM exporter、RoCE 端口/队列与错误滑窗，同时上报 drop/gap 指标。落盘 P95/P99、最大值和覆盖率；缺失的细粒度数据保留缺口标记，别补零。
- **诊断层（10 ms → 1 ms → 100 µs）**：先固定 NIC/交换机端口、priority、rank 和 collective 序号，对比流量、CNP/PFC、设备忙时和 step 抖动。受支持的 Spectrum 端口用 HFT；高频 NIC 挑一小批计数器，启动后回读 actual period。
- **局部事件层（10 µs → 1 µs）**：只对少数节点或端口开短时 PM/事件/NCCL channel trace 或交换机 ASIC 直方图，留出有界的触发前后窗口。多平面、多轨组网要记清 `rail_id` 与 `plane_id` 各自含义、GPU/NIC/port 映射和实际路径，让每份证据只代表它所在的端口。
- **上生产前验收**：同一模型同一批量依次跑四组——无监控、仅事件、仅 PM/网络、组合全开。至少比 tokens/s、step p50/p99、CPU core time、PCIe/DMA、buffer overflow 和时钟偏移残差。对 10 ms/1 ms/100/10/1 µs 候选档位，查原始设备时间戳的相邻差值分布、重复时间戳、序号缺口、时钟误差和样本到达延迟；平稳负载下计数值连续相等很正常，判断有没有命中缓存得靠时间戳和差值分布。再用已知时间、已知强度的脉冲验证短 burst 能不能被认出来，上线时连同打点定义和误差界一并公开。我会先用“吞吐回退 ≤2%、step p99 回退 ≤5%”当工程预算门槛，具体数值按业务容忍度定。

最小验证可以从 GPU 0、约 5 秒、请求 10 µs 开始。启动前先跑 `--gpu-metrics-set=help` 确认目标硬件指标集合，并确认没有其他工具占用 PMU：

```bash
nsys profile --trace=cuda,nvtx --sample=none --cpuctxsw=none \
  --gpu-metrics-devices=0 --gpu-metrics-frequency=100000 \
  --duration=5 -o gpu-10us ./representative_workload
```

这里的 100000 Hz 是请求值。同一个负载先跑一轮 10000 Hz 基线，再跑 100000 Hz 做 A/B，检查 trace 里的实际时间戳间隔和 overflow 后再决定要不要试 200000 Hz。网络的 1 µs 直方图另做短窗口对照，按分布和事件去关联，别强行和 GPU 的逐点样本按行 join。

到了十万卡规模，我不会在需求单里写“全量 1 µs 监控”这种没法验收的指标。真正该写清楚的是四件事：哪些事件在设备侧保留时间戳，哪些状态在本地做约 1 µs 量级统计，哪些 10 µs 逐点指标必须在短窗口内无丢样，以及由谁负责把几套时钟对齐。把这四项落实，比单纯调快仪表盘刷新率管用得多。
