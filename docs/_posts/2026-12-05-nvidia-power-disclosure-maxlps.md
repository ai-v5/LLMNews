---
title: "英伟达的功耗该怎么看？从 GPU 到整座机房"
date: 2026-12-05T12:16:00+08:00
last_modified_at: '2026-12-26'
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
editorial_version: v2
---

## 设计、运营、电费，三账各有功率

设施设计看上限和故障工况，IT 运营看可执行预算，电费看电表积分。NVIDIA 的规格、参考架构和跑分对应这三本账：同一台标称 120 kW 的柜子也可能分到 90 kW 的预算；90 kW 并不说明它全天每小时耗多少电。

本文分别考察产品标称、部署设计、厂商负载案例、独立测量，单列量纲算例；电气、冷却和保护设计仍以采购 SKU 为准。

## 一、125→90 kW，保住吞吐须拆开三层机制
{: #why-maxlps-keeps-throughput}

单 GPU 的 TGP 设定从 **1,200 W 降到 800 W**，吞吐仍持平。[NVIDIA 的 MaxLPS 技术博客图 4](https://developer.nvidia.com/blog/?p=121508)报告的是 GB200 NVL72 上的 Kimi-K2.5 FP4 推理（Dynamo + TensorRT-LLM，图标 8K/1K）：每柜规划分配功率从 125 kW 降到 **90 kW（星号标为估算）**，少 35 kW，即 28%，同一配电额度理论能多排 125/90−1≈38.9% 的柜位，未计网络、配电分区、散热和整数柜位约束。

这算的是柜位密度，节电要另看电表；博客还报告约 1.5× 每瓦性能，125/90 推不出这一数字，也无法据此还原真实 AC 功率。另一个 136→101 kW 案例正文写 Vera Rubin、图注写 GB300，平台归属矛盾，暂不绑定产品或用于设计。

把 72 张 GPU 的 TGP 设定相加，从 86.4 降到 57.6 kW，相差 28.8 kW；这只是设定值，板卡和机柜 AC 读数未给，35−28.8=6.2 kW 也就无从分摊给 CPU/交换机或某个策略。图的关键证据是推理在 800 W 仍能保住厂商报告的吞吐，超出了单纯回收冗余额度的意义；但缺少吞吐绝对值、完整并发与 SLA、各阶段功耗和时钟，800 W 实际卡住 GPU 多久尚不得而知。

拆开机制看，保吞吐有三层道理：

1. **先收回用不完的预留。** 静态 MaxP 按柜或组预留最坏工况余量；DPS 动态电源软件结合配置的配电拓扑、GPU/机柜遥测和策略管住组预算、调整 GPU 上限。工作负载本就低于调低后的额度，收回余量不会掉速；提高的是分配效率，节电幅度另算。同步训练各柜齐步进入重计算时，都需要功率余量，难以指望邻柜空闲兜底。
2. **压低关键路径以外的芯片功耗。** NVIDIA 的 WPPS 提供预调工作负载档位，APPM 可把它施加到参与 GPU。常见访存受限 Decode 每轮等权重、KV 或通信，继续提高核心电压与频率未必多出 token；只要 HBM、互联和必要算力跟得上，降低核心工作点就可能几乎无损吞吐，直到关键段开始等计算、曲线折下。Prefill、高并发 Decode、长上下文或不同 MoE 路由都可能移动拐点。这里讲的是原理，厂商未披露该 Kimi 测试的具体瓶颈和档位贡献。[WPPS 文档](https://docs.nvidia.com/datacenter/dps/versions/latest/guides/concepts/workload-power-profiles.html) · [GB200 调优指南](https://docs.nvidia.com/multi-node-nvlink-systems/multi-node-tuning-guide/power-thermals.html)
3. **调度管负载放置，平滑管短时波动。** 调度可按功率空间和请求阶段放置负载；柜级平滑能缓冲短时功率变化，持续算力仍要靠供电容量，总能耗也未必降。公开案例缺少逐项关闭 DPS、WPPS、Dynamo 或平滑的消融实验，各策略各占多少收益、训练和其他并发的效果、是否同 P99 延时，都要再测。[DSX MaxLPS 架构与控制](https://docs.nvidia.com/dsx/maxlps/overview) · [Rubin 调优指南](https://docs.nvidia.com/dccpu/vera-mn-perf-tuning-guide/power-thermals.html)

验证原因时，固定固件、负载、输入/输出长度及 SLA，先扫固定配置的功率上限，再只换 WPPS，最后让两个及以上机柜在同一预算组开启动态分配。分配额度、强制上限、AC 实测分开记，同步对齐核心/HBM 时钟、HBM 吞吐、通信等待、每 GPU 负载、输出 goodput、TTFT 和 TPOT 尾延时。额度降而实测功耗不动，说明回收预留；实测功耗降而性能平坦，工作点有改善的证据；总吞吐不变但 P99 变差，就达不到同 SLO。公开案例尚缺上述隔离实验、原始 AC 波形和完整业务配置。

![从芯片到机房：计量边界、控制面和验收数据流]({{ '/assets/nvidia-power-disclosure-flow.svg' | relative_url }})

## 二、从 NVIDIA 的规格到读数，各有计量边界

| 哪里看 | 典型公开数字 | 不能拿来做什么 |
| --- | --- | --- |
| GPU 产品规格：最大 TDP | [H100](https://www.nvidia.com/en-us/data-center/h100/)：SXM 最高 **700 W**，NVL **350–400 W**，可配置 | 不能当 GPU 裸 die 的独立实测，更不能乘卡数就当墙上 AC。 |
| 服务器手册：系统最大输入 | [8 卡 DGX H100/H200](https://docs.nvidia.com/dgx/dgxh100-user-guide/introduction-to-dgxh100.html) **10.2 kW max**；[8 卡 DGX B200](https://docs.nvidia.com/dgx/dgxb200-user-guide/introduction-to-dgxb200.html) **14.3 kW max**；均为 **200–240 V AC** 表项 | 服务器包含主机、GPU、交换、存储、风扇和供电损耗；不能从两代整机差值推单卡耗电。6×3.3 kW 电源也不是 19.8 kW 工作功耗。 |
| 机柜手册/参考架构：柜级指标 | [DGX GB 通用手册](https://docs.nvidia.com/dgx/dgxgb200-user-guide/hardware.html#power-shelves) 写约 **120 kW**，介绍约 **50–51 V DC** 母排；[GB300 NVL72 企业参考架构](https://docs.nvidia.com/reference-architectures/nvl72-ai-factory/components) 写整柜**最高 142 kW**；[Vera Rubin NVL72 参考架构](https://docs.nvidia.com/reference-architectures/vera-rubin-nvl72-ai-factory/system-hardware) 写**最高 227 kW TDP** | 平台、配置、边界不同；通用手册不能覆盖 OEM BOM 差异，227 kW TDP 不是电表计量口径。查进线电压、持续负荷和丢一路时的剩余能力。 |
| 平台运行指南：策略与遥测 | [nvidia-smi](https://docs.nvidia.com/deploy/nvidia-smi/index.html) 列功率读数、配置/执行上限和支持型号的模块、内存字段 | Default/Max/Enforced limit 是限制项；不是观测值，也不是承诺不会出现任何瞬态。单 GPU 的板级值和包含 CPU 的模块值不能相加。 |
| 基准与论文：指定负载的功率和能耗 | [MLPerf Inference Power](https://mlcommons.org/benchmarks/inference-datacenter/) 在带 Power 的同一提交报告被测系统 AC；学术研究常发布节点或部件曲线 | 不把无功率提交的吞吐除以 TDP；不把节点直流读数或整站功率和墙上 AC 混做排名。 |

设施进线 = IT + 设施开销；IT 除 GPU 柜，还包括 scale-out 交换机、网络与存储柜及管理服务器等。GPU 柜进线依次经过 PSU、DC 母排、托盘和板上供电，HBM、CPU、NVSwitch、NIC 等也要耗电；液冷带走大部分热，PSU、交换模块等仍可能留有空冷余热。CDU、泵、风机按物理计量边界归账，PUE 也须按同边界能量计算：初算设施预算用约定设计 PUE，年度平均 PUE 无法充作短时峰值系数。

## 三、算力、访存与通信消耗不同部件的功率

晶体管到服务器的动态功耗近似 **α·C·V²·f**（切换活动、负载电容、电压、频率），加上漏电与各供电域固定负担。抬 Tensor Core 计算利用率、拉高 HBM 带宽、高频集合通信，消耗的是不同部件的功率；只看 GPU 忙百分比，分不清算术还是访存、通信在拖。

| 场景 | 重点观察 |
| --- | --- |
| 稳态预训练、GEMM 压测 | Tensor busy、核心/内存时钟、温度/降频与持续 PDU 功率；小心把训练迭代均值当持续热容。 |
| MoE、梯度同步、checkpoint 与全量恢复 | 算子、互联、CPU/NIC/SSD 活跃交错。尤其要观察同步起停、齐步从通信回算术时的跨柜相关性；功率快变和平均用电是两个量。 |
| Prefill、低/高并发 Decode | Prefill 往往有较集中算术段；Decode 的瓶颈可随 batch、KV 长度、权重/激活量化、专家路由和网络变化，不保证功率一定比 Prefill 低，或同一档位总是最合适。 |
| P/D 分离、Agent RL | 推理、沙盒/CPU、训练可能是不同池。需要按各池和网络分别对齐时钟并计量；一个池的节电不是整个作业的节电。 |

- 节点实测：[LBNL 团队 H100 HGX 论文](https://arxiv.org/html/2412.08602v1)用 8 GPU 节点跑 Llama2-13B，中位 7.92 kW、观测峰值 8.42 kW，CPU+GPU 同时压测峰值 8.48 kW；额定参考用的是 10.2 kW，报告峰值未证明该节点或所有 H100 节点可降额至 8.48 kW。同一 ResNet 任务两个 batch 的实验里，大 batch 的中位功率 4.68→6.26 kW，总能量却 123→30 kWh，电费跟着功率曲线积分走。
- 0.1 秒负载记录：[NLR 论文](https://arxiv.org/html/2604.07345v1)在 H100 集群上比较训练、微调和推理，Llama-3 70B 单节点离线推理约 325 个输入提示时趋于 2.8 kW，输出上限显著影响运行时间。数据供该场景复用，迁到 GB200/GB300 需另测；整站结果来自模拟，0.1 s 数据也未证实抓到亚毫秒尖峰。

## 四、封顶管上限，档位和平滑改变运行方式

| 控制手段 | 实际作用 | 向供应商确认 |
| --- | --- | --- |
| GPU / 模块 power cap | 通过性能状态控制一定口径的功率；低于工作负载拐点会牺牲吞吐或尾延时 | 作用对象、窗口、范围、实际 enforced 值、策略冲突时优先级。 |
| WPPS / CPU-GPU Power Steering | 按负载调整工作点，或在共享预算内向当前更需要的域给额度 | 是否适用该产品、固件与调度器；是否影响 CPU 数据面、内存时钟和网络。 |
| DPS / 组预算 | 在已验证配电拓扑内重分配额度；控制层不是保护继电器 | 控制器失联/陈旧遥测、单路失效、同时上负载时的回退与降载。 |
| 柜级平滑 | 减缓进线功率的爬升/回落。短时储能可把负载与上游需求解耦一小段时间 | 上/下行斜率限制、支持时长、储能状态/充电、冷却异常和储能耗尽后的行为。 |
| DCGM Targeted Power + 设施保护 | 前者是持续功率健康测试；后者由配电器件与设施控制保证 | 不能只用持续矩阵压测验收启停冲击；需要约定瞬态工况和独立计量。 |

做个非型号规格的量纲算例：负载比进线多抽 50 kW、持续 2 秒，理想储能需补 100 kJ≈27.8 Wh。电量看着小，瞬时要出力 50 kW；连续多次时回充若跟不上，就可能失去平滑余量。[DCGM Targeted Power](https://docs.nvidia.com/datacenter/dcgm/latest/reference/diagnostics/plugins/targeted-power.html) · [DPS 控制与设施责任](https://docs.nvidia.com/dsx/maxlps/overview)

支持设备的板级 Average Power Draw 取过去 1 秒均值，Instant 返回最新测量；1 ms 轮询并不保证拿到 1 ms 的独立样本。日常秒级趋势用 NVML/DCGM、BMC、PDU 对账，短瞬态靠柜进线的隔离、足带宽电能质量仪，板级 VR 轨更快分析则须用厂商支持的测点；记录仪器带宽、采样和聚合窗口及钟差，避免拿 1 秒读数判断毫秒峰值。详见本站[监控颗粒度解读]({{ '/2026/12/02/nvidia-gpu-nvlink-roce-telemetry/' | relative_url }})。

## NVIDIA 的实操：写上限、档位和斜率分开走
{: #nvidia-power-control-interfaces}

读数是遥测，设上限给固件加约束，选档位或斜率改变控制行为，通断电和保护则属另一运维链路。NVIDIA 为前三类提供公开入口，但没有跨 NVIDIA/OEM 的通用接口能任意改柜进线 kW、供电电压或断路保护值；下表来自公开文档，本次未上实机写入测试。

| 层级 / 入口 | 能实际改什么 | 权限、范围与复核 |
| --- | --- | --- |
| **单卡，带内 CLI 和 NVML** | `nvidia-smi -i <GPU-UUID> -pl <W> --scope=0` 写 GPU ceiling；程序可用 `nvmlDeviceSetPowerManagementLimit_v2`，也有旧版 API。CLI 单位 **W**，NVML limit 参数的功率单位 **mW**。 | 仅支持的设备、root/admin、设备返回的允许范围内。先查询 `nvidia-smi -q -d POWER` 或 `nvmlDeviceGetPowerManagementLimitConstraints`，再读 requested、enforced/current 和实测 draw；不要把三者混用。NVML 文档说明写入不跨重启或驱动卸载持久化，persistence mode 只是避免空闲时驱动卸载，不等于跨重启。 |
| **Grace Blackwell / Grace Hopper 模块** | 在支持的平台上，`-pl … --scope=1` 对模块（含参与 power steering 的 CPU、GPU 等）设 ceiling；`--scope=2` 是 GPU base 的预留值，**不是上限**，设备可以借到预算超过 base、但仍受 ceiling 等约束。 | NVIDIA 推荐 Grace Hopper/Blackwell 优先看模块口径；查询本机驱动以及模块范围，不能把 GPU-only cap 或逐卡累加当整盘上限。手工锁核心/内存频率是另一套有型号限制的控制，Hopper 的内存锁频需看 deferred 路径；不可当成锁功耗。 |
| **整机，DGX B200 BMC 带外** | Redfish 可查询 GPU 的 `EnvironmentMetrics.PowerLimitWatts`；写整机分配策略走 OEM `/redfish/v1/Managers/BMC/NodeManager/Domains` 的自定义 policy，文档给出 **POST** 路径和 `Limit`、`PercentageOfDomainBudget`。B200 手册还给出厂商特定 IPMI 系统功率上限读/写示例。 | `Reading` 是测值、`SetPoint` 是设定，**能 GET 不代表该字段能 PATCH**。BMC 管理权限独立于 OS root；要查询域当前启用/生效状态、Min/Max；各分配百分比相加超过 100% 会报错，`PSUPolicies` **只读**，随有效 PSU 数匹配策略。不要把 B200 OEM 资源、域 ID 或 IPMI 命令复制到其他厂商或代际。 |
| **GPU/模块的平滑与负载档位** | `nvidia-smi power-smoothing` 可选 preset、启停特性，写 TMP floor 百分比、上下行斜率（**mW/s**）和下降迟滞（**ms**）。`nvidia-smi power-profiles` 可列出支持的 WPPS、写 requested profiles、读 enforced profiles；APPM/作业调度可代管档位。 | 支持与管理员权限需实机确认；平滑还有 0/1/2 带内权限级别，DCGM 相关字段要求 1/2（可由受支持的 Redfish 策略配置）。DCGM 字段是遥测，不因此成为平滑写 API。WPPS 写入需 root/admin 或专用 capability；有冲突时 requested 不等于 enforced。TMP floor 是相对模块 ceiling 的下限配置，不能当省电开关，也不能当柜进线波形的 SLA。 |
| **跨节点/柜组，DSX MaxLPS / DPS** | 在已经导入、激活的配电拓扑中，用 `dpsctl resource-group` 建组/启用/切换 policy bundle，`dpsctl gpu-policy` 可下发活动组内节点的每 GPU 上限。支持组共享 GPU 预算，或切换为 per-node cap；也有面向 Slurm 的集成。 | 需要认证的 DPS 与有效拓扑/权限。切换可异步；用 `--sync` 或查 operation ID，逐节点核对 `node_statuses`。扩组默认可能借用其他组的分配；验证时可选 `--strict-policy` 和 `--allow-reprovision=false`。控的是逻辑分组预算，不是写 UPS 或物理柜 AC 断路器。 |
| **物理机柜和供电设备，NVL72 / OEM** | Rubin 调优指南给出了柜级平滑与机柜电源控制器协同的原则。NVIDIA Infra Controller 公开了 RMS 到电源架控制器的 Redfish/HTTPS 链路，以及上层电源状态操作。 | **电源状态、棚架监控、柜进线限载是三件事。**公开 RMS 接口不能被当作通用的“任意写 90 kW AC”接口；其文档甚至明确电源架后端拒绝 `AcPowercycle`。柜控制器可配项、储能斜率范围、BMS/EPMS 联动和硬件保护，必须向所购 SKU 的 OEM 取受支持的接口、权限和失效说明。 |

依据：[nvidia-smi 选项与字段](https://docs.nvidia.com/deploy/nvidia-smi/index.html) · [NVML 设限与持久化](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceQueries.html) · [DGX B200 功耗封顶](https://docs.nvidia.com/dgx/dgxb200-user-guide/power-capping.html) · [DGX B200 Redfish](https://docs.nvidia.com/dgx/dgxb200-user-guide/redfish-api-supp.html#power-capping) · [DCGM 字段手册](https://docs.nvidia.com/datacenter/dcgm/latest/dcgm-api/dcgm-api-field-ids.html) · [DPS 资源组](https://docs.nvidia.com/datacenter/dps/versions/latest/guides/tasks/managing-resource-groups.html) · [Rubin 电源调优](https://docs.nvidia.com/dccpu/vera-mn-perf-tuning-guide/power-thermals.html) · [RMS 支持边界](https://docs.nvidia.com/infra-controller/documentation/architecture/backends/rms)。

程序控制还可用 [NVML 平滑 API](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlPowerSmoothing.html) 中的 `nvmlDevicePowerSmoothingSetState`、`nvmlDevicePowerSmoothingActivatePresetProfile`、`nvmlDevicePowerSmoothingUpdatePresetProfileParam`；独立的 [NVML 负载档位 API](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlPowerProfiles.html) 则有读当前档位的 `nvmlDeviceWorkloadPowerProfileGetCurrentProfiles` 及较新的写入口 `nvmlDeviceWorkloadPowerProfileUpdateProfiles_v1`，具体硬件能否用、写权限是否开放仍需实查，头文件符号未必落实到 SKU。

### 宿主机写入成功，PMU 仍按最保守的限制生效

DGX B200 手册列出 VBIOS 最大 TGP、带内 `nvidia-smi` 和带外 SMBPBI，GPU PMU 从中取最保守的有效策略。作业请求 800 W，当前机箱仅分该卡 562 W，写入虽成功但拿不到 800 W；固件取小值，无须在 562 与 800 之间每秒平均。562 W 取自 B200 手册整机封顶的读回示例，未做 800 W 对照测试；软件窗口限制也代替不了 AC 进线硬保护。手册的 200–1,000 W 是相应 B200 Redfish 资源的示例范围，且提醒最低设定管不住墙上功率上界，GB200 NVL72 图的 1,200 W 不能用此解释。采购对照需统一 BOM 的 firmware、拓扑、对象和测量窗口。

### 从读回到试写，给控制面留唯一写入口

1. 建 GPU UUID/PCI ID、机箱资产与柜位映射，保存型号、VBIOS、驱动/BMC 版本、default、requested、enforced 和实测 draw。确认 BMC 可写 schema、RBAC 和 A/B 故障时的 PSU 策略变化，启用证书校验、分离读写账号。
2. 在非生产、已批准的小范围测试窗口从厂商档位跑可回退的单变量功率扫描，分开验模块 steering、主机档位、柜组动态分配。先核对配置和 [DPS Shadow Mode](https://docs.nvidia.com/datacenter/dps/versions/latest/guides/tasks/shadow-mode.html) 算出的上限再开启写控制；全局影子模式启动后只算、不写硬件，不能评估实际节电。别让 Slurm 作业、自动优化器和人工命令争写。
3. 写后回读 enforced，对齐 BMC/PDU 独立计量、SLO、告警和时钟，验证重启、驱动重载、控制器断连、失一路和冷却降额，同时记录 SOP 的旧策略与授权回退路径。作业仅开放获准档位；配电保护由设施团队按厂商范围负责，API 应答或 BMC 轮询承担不了亚毫秒保护。

## 五、客户定容要过三张验收表
{: #customer-checklist}

| 阶段 | 必须要到的数据与验收场景 | 判定结果 |
| --- | --- | --- |
| 方案设计 / 合同前 | 具体 OEM/BOM、机架进线 AC 持续功率、峰值/时长/上下行斜率、每相电流/PF、单路供电及 PSU 故障降额、配电温度条件；液侧进出水温/流量/压降、液热比例与空冷余热 | 由设计和设施团队签字的可研输入；没有故障下的持续额定，不用软件平均数砍配电。 |
| 部署前实验 / FAT | 同模型、精度、软件、并发、ISL/OSL、请求分布与质量；扫描功率上限。验持续压测、长训同步启动/暂停/恢复、MoE、P/D、缓存冷启动和网络压测 | 输出 SLO 合格的 tok/s/kW、训练 J/有效 token 或到目标质量的 kWh；记录 P50/P95/P99，别拿不同吞吐点的瓦数横比。 |
| 现场 / SAT | 确认正常/失一路/冷却降额/控制面失联/控制回退；保留上游与各分组同一时基 AC 曲线和每相 RMS/峰值；定期重放业务混部 | 锁定可执行的组预算与保守回退。负载变了要重验，不能只在单柜平均或均匀流量上通过。 |

量纲校验（仅示意）：取单柜输入实功率 142 kW、400 V 三相线电压、平衡、PF 0.95，I = P/(√3×V×PF) 算得线电流约 216 A，断路器须另行选型。再假设 142 kW 有 90% 热量由常温水带走、温升 10 K、比热容 4.18 kJ/(kg·K)，流量约 3.06 kg/s≈184 L/min，其余约 14.2 kW 走其他散热路径。冷媒、进水温度、压降、海拔、配电规范及厂商降额都会改变实际设计；90% 只是计算假设，非公开 SKU 指标。

规格画上限，业务实测找省电工作点，故障与同步峰值验证决定是否将它纳入容量计划。125→90 的价值在于分层验证方法，90 kW 本身不宜照抄。

以上公开资料核对截至 2026-12-05，LLM 辅助分析分别标注厂商案例、独立实测、假设推演；OEM 与有资质团队仍须负责电气和暖通设计。
