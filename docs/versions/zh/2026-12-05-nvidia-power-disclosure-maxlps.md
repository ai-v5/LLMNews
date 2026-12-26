---
title: "英伟达的功耗该怎么看？从 GPU 到整座机房"
date: 2026-12-05T12:16:00+08:00
last_modified_at: "2026-12-05"
summary: "拆清 GB200 从 1,200 W 降到 800 W 为什么还能保吞吐，以及 GPU、服务器、整柜和机房的功率该怎么读、怎么验收。"
section: explainer
label: "基础设施与功耗"
tags: [NVIDIA, 功耗, 数据中心, MaxLPS]
demo: false
sources:
  - title: "MaxLPS 图 4 与厂商案例"
    url: "https://developer.nvidia.com/blog/?p=121508"
  - title: "NVIDIA DSX MaxLPS 运行指南"
    url: "https://docs.nvidia.com/dsx/maxlps/overview"
  - title: "NVIDIA H100 产品规格"
    url: "https://www.nvidia.com/en-us/data-center/h100/"
  - title: "DGX H100/H200 系统规格"
    url: "https://docs.nvidia.com/dgx/dgxh100-user-guide/introduction-to-dgxh100.html"
  - title: "DGX B200 系统规格"
    url: "https://docs.nvidia.com/dgx/dgxb200-user-guide/introduction-to-dgxb200.html"
  - title: "GB200/GB300 机柜手册"
    url: "https://docs.nvidia.com/dgx/dgxgb200-user-guide/hardware.html#power-shelves"
  - title: "GB300 参考架构"
    url: "https://docs.nvidia.com/reference-architectures/nvl72-ai-factory/components"
  - title: "Vera Rubin 参考架构"
    url: "https://docs.nvidia.com/reference-architectures/vera-rubin-nvl72-ai-factory/system-hardware"
  - title: "NVIDIA SMI 字段定义"
    url: "https://docs.nvidia.com/deploy/nvidia-smi/index.html"
  - title: "MLPerf 数据中心功率测量"
    url: "https://mlcommons.org/benchmarks/inference-datacenter/"
  - title: "LBNL 的 H100 单节点实测"
    url: "https://arxiv.org/html/2412.08602v1"
  - title: "NLR 的 0.1 秒工作负载记录"
    url: "https://arxiv.org/html/2604.07345v1"
layout: post
lang: zh-CN
version_of: /2026/12/05/nvidia-power-disclosure-maxlps/
permalink: /2026/12/05/nvidia-power-disclosure-maxlps/v1/
alternate: /en/2026/12/05/nvidia-power-disclosure-maxlps/v1/
---

## 先说结论：一个机柜可以同时有三个正确的功率数

**机房按设计上限和故障工况建，IT 运营按可执行的预算管，电费按实际电表算。** NVIDIA 的产品规格、参考架构和跑分分别在回答这三个问题。一个写着 120 kW 的柜、一个给业务分配了 90 kW 的柜，不一定是两个不同的柜；更不能把 90 kW 当成全天每小时的耗电量。

本文把公开资料分为四类：**产品标称、部署设计、厂商负载案例、独立测量**。所有算例单独标注，不能代替所购 SKU 的电气、冷却和保护设计。

## 一、为什么 125→90 kW 还保住了吞吐？
{: #why-maxlps-keeps-throughput}

[NVIDIA 的 MaxLPS 技术博客图 4](https://developer.nvidia.com/blog/?p=121508)以 GB200 NVL72 上的 **Kimi-K2.5 FP4 推理**为例（Dynamo + TensorRT-LLM，图中标注 8K/1K）：**单 GPU 的 TGP 设定确实从 1,200 W 降到 800 W**，报告吞吐不变；每柜规划分配功率由 125 kW 降至 **90 kW（图中星号明确是估算）**，即少 35 kW、降 **28%**；只按这项预算算，同一配电额度理论可容纳 **125/90−1≈38.9%** 更多柜位，未扣网络、配电分区、散热和整数柜位等约束。这个算式不是节电比例。图里另报约 **1.5× 每瓦性能**，不能用 125/90 直接推出来，也不能据此倒算真实 AC 电表功率。图中另一个 136→101 kW 案例正文称 Vera Rubin，图注称 GB300；本文不为该数字绑定产品或作为设计输入。

多算一步：72 张 GPU 的 TGP 设定值总和从 **86.4 降到 57.6 kW**，相差 28.8 kW。这是设定值的算术，不是板卡或机柜 AC 的实测；不能把 35−28.8=6.2 kW 归给 CPU/交换机或某个策略，因为图没有对应的录表拆分。**最强证据不是“只少留冗余”，而是这项推理在 800 W 档位下没有丢厂商图里的吞吐。** 但没给吞吐绝对值、完整并发和 SLA、逐阶段功耗和时钟，无法判断 800 W 在多少时间真正限住 GPU。

要理解保吞吐，把三个层次分开：

1. **先回收原来为最坏工况预留、这项工作并没有用完的额度。** 静态 MaxP 按柜或组预留；动态电源软件 DPS 用所配置的配电拓扑、GPU/机柜遥测与策略来限制组预算并调整 GPU 上限。若负载原本就低于较低额度，把多分的预算收回不会让模型突然变慢。这是**分配效率**，不是等比例节电。同步训练中所有柜一起进入重计算阶段时，不能靠“别的柜刚好空闲”来兜底。
2. **再减少不在关键路径上的芯片功耗。** WPPS 是 NVIDIA 的预调工作负载档位，APPM 可把档位施加到参与的 GPU。以常见的访存受限 Decode 为例：操作每轮在等权重/KV 或通信，继续提高核心电压与频率，未必多出 token。若 HBM、互联与必要的计算仍喂得上，降低多余的核心工作点可能几乎不伤吞吐；如果降到关键段开始等计算，曲线就会折下去。Prefill、高并发 Decode、长上下文或不同 MoE 路由都可能改变拐点。**这是原理解释，不是 NVIDIA 对该 Kimi 测试披露的具体瓶颈或档位贡献。** [WPPS 文档](https://docs.nvidia.com/datacenter/dps/versions/latest/guides/concepts/workload-power-profiles.html) · [GB200 调优指南](https://docs.nvidia.com/multi-node-nvlink-systems/multi-node-tuning-guide/power-thermals.html)
3. **调度和功率平滑解决的是另外两件事。** 调度可以按功率空间和请求阶段放置负载；柜级平滑可缓冲短时功率变化，不能长时间补足算力，也不保证降低总能耗。公开案例没有逐项关闭 DPS、WPPS、Dynamo 或平滑后再测，因此不能给它们分摊收益，也不能保证这个结果适用于训练、某个并发或相同 P99 延时。[DSX MaxLPS 架构与控制](https://docs.nvidia.com/dsx/maxlps/overview) · [Rubin 调优指南](https://docs.nvidia.com/dccpu/vera-mn-perf-tuning-guide/power-thermals.html)

**怎么验证原因？** 同固件、同负载、同输入/输出长度与 SLA，先做固定配置的功率上限扫描，再只换 WPPS，最后让两个或多个柜在同一预算组中启用动态分配；分开记录**分配额度、强制上限、AC 实测**。同步采集核心/HBM 时钟、HBM 吞吐、通信等待、每 GPU 负载、输出 goodput、TTFT 和 TPOT 的尾部。若额度下降而实际功耗不变，是预留回收；若实际功耗降、性能仍平坦，是工作点改善的证据；若总吞吐不变但 P99 变差，不能称作同 SLO 保吞吐。公开案例未给足这组隔离实验、原始 AC 波形与完整业务配置。

![从芯片到机房：计量边界、控制面和验收数据流]({{ '/assets/nvidia-power-disclosure-flow.svg' | relative_url }})

## 二、NVIDIA 把什么数写在哪里？

| 哪里看 | 典型公开数字 | 不能拿来做什么 |
| --- | --- | --- |
| GPU 产品规格：最大 TDP | [H100](https://www.nvidia.com/en-us/data-center/h100/)：SXM 最高 **700 W**，NVL **350–400 W**，可配置 | 不能当 GPU 裸 die 的独立实测，更不能乘卡数就当墙上 AC。 |
| 服务器手册：系统最大输入 | [8 卡 DGX H100/H200](https://docs.nvidia.com/dgx/dgxh100-user-guide/introduction-to-dgxh100.html) **10.2 kW max**；[8 卡 DGX B200](https://docs.nvidia.com/dgx/dgxb200-user-guide/introduction-to-dgxb200.html) **14.3 kW max**；均为 **200–240 V AC** 表项 | 服务器包含主机、GPU、交换、存储、风扇和供电损耗；不能从两代整机差值推单卡耗电。6×3.3 kW 电源也不是 19.8 kW 工作功耗。 |
| 机柜手册/参考架构：柜级指标 | [DGX GB 通用手册](https://docs.nvidia.com/dgx/dgxgb200-user-guide/hardware.html#power-shelves) 写约 **120 kW**，介绍约 **50–51 V DC** 母排；[GB300 NVL72 企业参考架构](https://docs.nvidia.com/reference-architectures/nvl72-ai-factory/components) 写整柜**最高 142 kW**；[Vera Rubin NVL72 参考架构](https://docs.nvidia.com/reference-architectures/vera-rubin-nvl72-ai-factory/system-hardware) 写**最高 227 kW TDP** | 平台、配置、边界不同；通用手册不能覆盖 OEM BOM 差异，227 kW TDP 不是电表计量口径。查进线电压、持续负荷和丢一路时的剩余能力。 |
| 平台运行指南：策略与遥测 | [nvidia-smi](https://docs.nvidia.com/deploy/nvidia-smi/index.html) 列功率读数、配置/执行上限和支持型号的模块、内存字段 | Default/Max/Enforced limit 是限制项；不是观测值，也不是承诺不会出现任何瞬态。单 GPU 的板级值和包含 CPU 的模块值不能相加。 |
| 基准与论文：指定负载的功率和能耗 | [MLPerf Inference Power](https://mlcommons.org/benchmarks/inference-datacenter/) 在带 Power 的同一提交报告被测系统 AC；学术研究常发布节点或部件曲线 | 不把无功率提交的吞吐除以 TDP；不把节点直流读数或整站功率和墙上 AC 混做排名。 |

拆开测量边界：**设施进线 = IT + 设施开销**；IT 中除了 GPU 柜，还有 scale-out 交换机、网络和存储柜、管理服务器等。GPU 柜的进线依次经 PSU、DC 母排、托盘与板上供电，芯片之外还包括 HBM、CPU、NVSwitch、NIC 和其他部件。液冷带走大部分热，不代表 PSU、交换模块等没有空冷余热；CDU、泵和风机计入哪个分母，要按实际物理计量边界写清。PUE 是同边界能量比，做初步设施预算可用约定的设计 PUE，不能直接拿年度平均 PUE 充当短时峰值系数。

## 三、实际工作负载为何不同？公开测试看到什么？

从晶体管到服务器，动态功耗可粗略理解为 **α·C·V²·f**：切换活动、负载电容、电压和频率都在变，另有漏电和各供电域的固定负担。抬计算利用率、拉高 HBM 带宽、频繁集合通信，消耗的是不同部件的功率；一个 GPU “忙”百分比并不说是 Tensor Core 在乘，还是访存/通信拖着。

| 场景 | 重点观察 |
| --- | --- |
| 稳态预训练、GEMM 压测 | Tensor busy、核心/内存时钟、温度/降频与持续 PDU 功率；小心把训练迭代均值当持续热容。 |
| MoE、梯度同步、checkpoint 与全量恢复 | 算子、互联、CPU/NIC/SSD 活跃交错。尤其要观察同步起停、齐步从通信回算术时的跨柜相关性；功率快变和平均用电是两个量。 |
| Prefill、低/高并发 Decode | Prefill 往往有较集中算术段；Decode 的瓶颈可随 batch、KV 长度、权重/激活量化、专家路由和网络变化，不保证功率一定比 Prefill 低，或同一档位总是最合适。 |
| P/D 分离、Agent RL | 推理、沙盒/CPU、训练可能是不同池。需要按各池和网络分别对齐时钟并计量；一个池的节电不是整个作业的节电。 |

- **独立单节点实测。** [LBNL 团队 H100 HGX 论文](https://arxiv.org/html/2412.08602v1)的 8 GPU 节点跑 Llama2-13B，节点中位 **7.92 kW**、观察到的峰值 **8.42 kW**；CPU+GPU 同时压测峰值 **8.48 kW**。论文用 **10.2 kW** 作额定参考，不是说该节点或所有 H100 节点可以降额配置到 8.48 kW。相同 ResNet 任务在两个 batch 配置的实验里，较大 batch 的中位功率 **4.68→6.26 kW**，但总能量 **123→30 kWh**；电费取决于功率曲线积分，不是最高瓦数。
- **0.1 秒工作负载曲线。** [NLR 论文](https://arxiv.org/html/2604.07345v1)用 H100 集群比较训练、微调和推理，Llama-3 70B 的单节点离线推理在该工作负载约 325 个输入提示附近趋于 **2.8 kW**；输出上限还显著改变了运行时间。它是可复用的场景数据，不是 GB200/GB300 推理的功率表。论文整站结果来自模拟，也不能拿 **0.1 s** 数据证明捕获了亚毫秒尖峰。

## 四、封顶、能效档位、平滑和供电保护不是同一个开关

| 控制手段 | 实际作用 | 向供应商确认 |
| --- | --- | --- |
| GPU / 模块 power cap | 通过性能状态控制一定口径的功率；低于工作负载拐点会牺牲吞吐或尾延时 | 作用对象、窗口、范围、实际 enforced 值、策略冲突时优先级。 |
| WPPS / CPU-GPU Power Steering | 按负载调整工作点，或在共享预算内向当前更需要的域给额度 | 是否适用该产品、固件与调度器；是否影响 CPU 数据面、内存时钟和网络。 |
| DPS / 组预算 | 在已验证配电拓扑内重分配额度；控制层不是保护继电器 | 控制器失联/陈旧遥测、单路失效、同时上负载时的回退与降载。 |
| 柜级平滑 | 减缓进线功率的爬升/回落。短时储能可把负载与上游需求解耦一小段时间 | 上/下行斜率限制、支持时长、储能状态/充电、冷却异常和储能耗尽后的行为。 |
| DCGM Targeted Power + 设施保护 | 前者是持续功率健康测试；后者由配电器件与设施控制保证 | 不能只用持续矩阵压测验收启停冲击；需要约定瞬态工况和独立计量。 |

直觉算例：负载短时比进线多拿 **50 kW**，持续 **2 秒**，理想储能需补 **100 kJ≈27.8 Wh**。电量看着小，瞬时仍要输出 50 kW；连来多次、储能未回充，就可能失去平滑空间。它不是某款 NVIDIA 机柜的规格。[DCGM Targeted Power](https://docs.nvidia.com/datacenter/dcgm/latest/reference/diagnostics/plugins/targeted-power.html) · [DPS 控制与设施责任](https://docs.nvidia.com/dsx/maxlps/overview)

**遥测怎么接？** 板级 Average Power Draw 在支持设备上是过去 **1 秒**均值；Instant 是最新一次测量，不代表设成 1 ms 轮询就得到 1 ms 的独立样本。管理采集用 NVML/DCGM、BMC 和 PDU 比对秒级趋势；需要定位短瞬态的，另在柜进线用足够带宽且隔离的电能质量仪，板级 VR 轨的更快分析只能在厂商支持的测点进行。记录仪器带宽、采样和聚合窗口、时钟偏差，避免对 1 秒仪表做毫秒峰值结论。详见本站[监控颗粒度解读]({{ '/2026/12/02/nvidia-gpu-nvlink-roce-telemetry/' | relative_url }})。

## 实操补充：NVIDIA 开放了哪些可写接口？
{: #nvidia-power-control-interfaces}

**先区分四种动作：** 读功率是遥测；设上限是给固件设约束；选档位或斜率是调控制行为；通断电和保护属于另一条运维链路。NVIDIA 公开了前三类的多个入口，但**没有一个通用于所有 NVIDIA/OEM 设备、可以任意改整柜进线 kW、供电电压或断路保护值的接口**。下面是公开文档能核实的写入口，不是对实机做过写入测试。

| 层级 / 入口 | 能实际改什么 | 权限、范围与复核 |
| --- | --- | --- |
| **单卡，带内 CLI 和 NVML** | `nvidia-smi -i <GPU-UUID> -pl <W> --scope=0` 写 GPU ceiling；程序可用 `nvmlDeviceSetPowerManagementLimit_v2`，也有旧版 API。CLI 单位 **W**，NVML limit 参数的功率单位 **mW**。 | 仅支持的设备、root/admin、设备返回的允许范围内。先查询 `nvidia-smi -q -d POWER` 或 `nvmlDeviceGetPowerManagementLimitConstraints`，再读 requested、enforced/current 和实测 draw；不要把三者混用。NVML 文档说明写入不跨重启或驱动卸载持久化，persistence mode 只是避免空闲时驱动卸载，不等于跨重启。 |
| **Grace Blackwell / Grace Hopper 模块** | 在支持的平台上，`-pl … --scope=1` 对模块（含参与 power steering 的 CPU、GPU 等）设 ceiling；`--scope=2` 是 GPU base 的预留值，**不是上限**，设备可以借到预算超过 base、但仍受 ceiling 等约束。 | NVIDIA 推荐 Grace Hopper/Blackwell 优先看模块口径；查询本机驱动以及模块范围，不能把 GPU-only cap 或逐卡累加当整盘上限。手工锁核心/内存频率是另一套有型号限制的控制，Hopper 的内存锁频需看 deferred 路径；不可当成锁功耗。 |
| **整机，DGX B200 BMC 带外** | Redfish 可查询 GPU 的 `EnvironmentMetrics.PowerLimitWatts`；写整机分配策略走 OEM `/redfish/v1/Managers/BMC/NodeManager/Domains` 的自定义 policy，文档给出 **POST** 路径和 `Limit`、`PercentageOfDomainBudget`。B200 手册还给出厂商特定 IPMI 系统功率上限读/写示例。 | `Reading` 是测值、`SetPoint` 是设定，**能 GET 不代表该字段能 PATCH**。BMC 管理权限独立于 OS root；要查询域当前启用/生效状态、Min/Max；各分配百分比相加超过 100% 会报错，`PSUPolicies` **只读**，随有效 PSU 数匹配策略。不要把 B200 OEM 资源、域 ID 或 IPMI 命令复制到其他厂商或代际。 |
| **GPU/模块的平滑与负载档位** | `nvidia-smi power-smoothing` 可选 preset、启停特性，写 TMP floor 百分比、上下行斜率（**mW/s**）和下降迟滞（**ms**）。`nvidia-smi power-profiles` 可列出支持的 WPPS、写 requested profiles、读 enforced profiles；APPM/作业调度可代管档位。 | 支持与管理员权限需实机确认；平滑还有 0/1/2 带内权限级别，DCGM 相关字段要求 1/2（可由受支持的 Redfish 策略配置）。DCGM 字段是遥测，不因此成为平滑写 API。WPPS 写入需 root/admin 或专用 capability；有冲突时 requested 不等于 enforced。TMP floor 是相对模块 ceiling 的下限配置，不能当省电开关，也不能当柜进线波形的 SLA。 |
| **跨节点/柜组，DSX MaxLPS / DPS** | 在已经导入、激活的配电拓扑中，用 `dpsctl resource-group` 建组/启用/切换 policy bundle，`dpsctl gpu-policy` 可下发活动组内节点的每 GPU 上限。支持组共享 GPU 预算，或切换为 per-node cap；也有面向 Slurm 的集成。 | 需要认证的 DPS 与有效拓扑/权限。切换可异步；用 `--sync` 或查 operation ID，逐节点核对 `node_statuses`。扩组默认可能借用其他组的分配；验证时可选 `--strict-policy` 和 `--allow-reprovision=false`。控的是逻辑分组预算，不是写 UPS 或物理柜 AC 断路器。 |
| **物理机柜和供电设备，NVL72 / OEM** | Rubin 调优指南给出了柜级平滑与机柜电源控制器协同的原则。NVIDIA Infra Controller 公开了 RMS 到电源架控制器的 Redfish/HTTPS 链路，以及上层电源状态操作。 | **电源状态、棚架监控、柜进线限载是三件事。**公开 RMS 接口不能被当作通用的“任意写 90 kW AC”接口；其文档甚至明确电源架后端拒绝 `AcPowercycle`。柜控制器可配项、储能斜率范围、BMS/EPMS 联动和硬件保护，必须向所购 SKU 的 OEM 取受支持的接口、权限和失效说明。 |

依据：[nvidia-smi 选项与字段](https://docs.nvidia.com/deploy/nvidia-smi/index.html) · [NVML 设限与持久化](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceQueries.html) · [DGX B200 功耗封顶](https://docs.nvidia.com/dgx/dgxb200-user-guide/power-capping.html) · [DGX B200 Redfish](https://docs.nvidia.com/dgx/dgxb200-user-guide/redfish-api-supp.html#power-capping) · [DCGM 字段手册](https://docs.nvidia.com/datacenter/dcgm/latest/dcgm-api/dcgm-api-field-ids.html) · [DPS 资源组](https://docs.nvidia.com/datacenter/dps/versions/latest/guides/tasks/managing-resource-groups.html) · [Rubin 电源调优](https://docs.nvidia.com/dccpu/vera-mn-perf-tuning-guide/power-thermals.html) · [RMS 支持边界](https://docs.nvidia.com/infra-controller/documentation/architecture/backends/rms)。

面向程序的写入口还包括 [NVML 平滑 API](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlPowerSmoothing.html) 的 `nvmlDevicePowerSmoothingSetState`、`nvmlDevicePowerSmoothingActivatePresetProfile`、`nvmlDevicePowerSmoothingUpdatePresetProfileParam`，以及独立的 [NVML 负载档位 API](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlPowerProfiles.html) 中读当前档位的 `nvmlDeviceWorkloadPowerProfileGetCurrentProfiles` 和较新的写入口 `nvmlDeviceWorkloadPowerProfileUpdateProfiles_v1`。头文件有符号不等于部署的 SKU 支持或允许写。

### 一个典型误判：宿主机写成功，为什么还是更低？

以 DGX B200 为例，手册列出 **VBIOS 最大 TGP、带内 `nvidia-smi` 和带外 SMBPBI** 几个来源，GPU PMU 采用最保守的有效策略。举个例子：作业请求 800 W，机箱在当前供电条件下只分给该卡 562 W，那**写入成功不等于拿到 800 W**；也不是在 562 与 800 之间每秒取平均。562 W 是 B200 手册为整机封顶展示的读回示例，不是 800 W 对照试验。GPU 的软件窗口限制也不等于 AC 进线硬保护。另一个易误读的点：手册示例的 **200–1,000 W** 是该 B200 Redfish 资源示例范围，并提醒最低设定不等于墙上功率上界；不能拿它解释 GB200 NVL72 图中的 1,200 W。采购时用同一 BOM 的 firmware、拓扑、对象和测量窗口比。

### 推荐实施顺序：先读、再试、只让一个控制面写

1. **设备发现与基线**：按 GPU UUID/PCI ID、机箱资产和柜位建立映射；保存型号、VBIOS、驱动/BMC 版本以及 default、requested、enforced、实际 draw。确认 BMC 对象的可写 schema、RBAC，以及哪个 PSU 策略随 A/B 故障改变。启用证书校验，读写账号分离。
2. **实验柜小范围改**：先在非生产、获批窗口中，从厂商档位做可回退的单变量功率扫描；再单独验证模块 steering、主机档位或柜组动态分配。群集侧先验证配置和 [DPS Shadow Mode](https://docs.nvidia.com/datacenter/dps/versions/latest/guides/tasks/shadow-mode.html) 所算的上限（全局影子模式启动后不实际写硬件，不能拿它评估真实节电），再开启写控制。不要在同一设备上让 Slurm 作业、自动优化器和人工命令争抢写入口。
3. **同时验证上限、保护与恢复**：每次写后回读实际 enforced 值，并对齐 BMC/PDU 独立计量、SLO、告警和时钟；验证重启、驱动重新加载、控制器断连、失一路和冷却降额。把旧策略与授权回退路径写进 SOP。**只给作业选择获准档位；配电和保护由设施团队按厂商范围负责。** 不把 BMC 轮询或 API 应答当亚毫秒保护回路。

## 五、从公告数字到客户定容：三张要数表
{: #customer-checklist}

| 阶段 | 必须要到的数据与验收场景 | 判定结果 |
| --- | --- | --- |
| 方案设计 / 合同前 | 具体 OEM/BOM、机架进线 AC 持续功率、峰值/时长/上下行斜率、每相电流/PF、单路供电及 PSU 故障降额、配电温度条件；液侧进出水温/流量/压降、液热比例与空冷余热 | 由设计和设施团队签字的可研输入；没有故障下的持续额定，不用软件平均数砍配电。 |
| 部署前实验 / FAT | 同模型、精度、软件、并发、ISL/OSL、请求分布与质量；扫描功率上限。验持续压测、长训同步启动/暂停/恢复、MoE、P/D、缓存冷启动和网络压测 | 输出 SLO 合格的 tok/s/kW、训练 J/有效 token 或到目标质量的 kWh；记录 P50/P95/P99，别拿不同吞吐点的瓦数横比。 |
| 现场 / SAT | 确认正常/失一路/冷却降额/控制面失联/控制回退；保留上游与各分组同一时基 AC 曲线和每相 RMS/峰值；定期重放业务混部 | 锁定可执行的组预算与保守回退。负载变了要重验，不能只在单柜平均或均匀流量上通过。 |

**量纲校验，非选型建议。** 假设一柜输入实功率 142 kW、400 V 三相线电压、平衡、功率因数 0.95，线电流约 **216 A**（I = P/(√3×V×PF)）；这不是断路器选型。再假设有 **90%** 的 142 kW 作为热由常温水带走、温升 **10 K**，取 4.18 kJ/(kg·K)，流量约 **3.06 kg/s≈184 L/min**，其余约 **14.2 kW** 需要其他散热路径。真实设备需按冷媒、进水温度、压降、海拔、配电规范和厂商降额修正；不能把 90% 当某个 SKU 的公开指标。

**最后的判据：** 规格适合画上限，业务实测适合找最省电的工作点，故障和同步峰值测试决定这个工作点能不能写进容量计划。125→90 最值得学的是这套分层方法，不是抄走 90 kW。

资料核对截至 2026-12-05。本文是基于公开资料的 LLM 辅助技术分析；厂商案例、独立实测与假设推演分别标注，不替代 OEM 和有资质的电气/暖通设计。
