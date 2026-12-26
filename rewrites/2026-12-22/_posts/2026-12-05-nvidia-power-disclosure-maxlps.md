---
title: "英伟达的功耗数字怎么读：从 GPU 到整座机房"
date: 2026-12-05T12:16:00+08:00
last_modified_at: "2026-12-22"
summary: "拆清 GB200 从 1,200 W 降到 800 W 还能保吞吐的原因，以及 GPU、服务器、整柜和机房功率该怎么读、怎么验收。"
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
---

## 一个机柜可以同时有三个正确的功率数

机房按设计上限和故障工况建，IT 运营按可执行预算管，电费按电表实际走数算。NVIDIA 的产品规格、参考架构和跑分，回答的正是这三个各自独立的问题。一台标称 120 kW 的柜子，业务侧分到 90 kW 预算完全常见；全天每小时真正烧掉多少度电，得回到电表积分去看。

下文把公开资料分成四类：产品标称、部署设计、厂商负载案例、独立测量。量纲算例会单独标出；具体项目的电气、冷却和保护设计以采购 SKU 的手册和 OEM 参数为准。

## 一、125→90 kW 为什么还能保住吞吐
{: #why-maxlps-keeps-throughput}

[NVIDIA MaxLPS 技术博客图 4](https://developer.nvidia.com/blog/?p=121508) 给了一组 GB200 NVL72 推理案例：模型为 Kimi-K2.5 FP4（Dynamo + TensorRT-LLM，图中标注 8K/1K）。单 GPU 的 TGP 设定从 1,200 W 降到 800 W，图中报告吞吐保持不变。每柜规划分配功率则从 125 kW 降到 90 kW（图中星号标注为估算），少 35 kW，降幅 28%。

按配电预算换算，同一笔配电额度理论上能多排 125/90−1≈38.9% 个柜位——这是未扣网络、配电分区、散热和整数柜位约束前的上限，算的是柜位密度；实际节电比例要另看电表。正文另报了约 1.5× 每瓦性能，它和 125/90 各自独立，真实 AC 电表功率也得单独测。图中还有一组 136→101 kW 案例，正文写 Vera Rubin，图注写 GB300；平台归属前后矛盾，这里暂挂起，不绑定硬件，也不作设计输入。

再算细一点：72 张 GPU 的 TGP 设定值加总，从 86.4 kW 降到 57.6 kW，相差 28.8 kW。这是设定值算术。差出的 35−28.8=6.2 kW 缺少录表拆分，目前还归不到 CPU、交换机或某条策略头上。这组图最有说服力的地方，是 Kimi-K2.5 FP4 在 800 W 档位下依然保住了吞吐。只是图里没给吞吐绝对值、完整并发与 SLA、逐阶段功耗和时钟，暂时看不出 800 W 到底在多少时间里真正压住了 GPU。

保住吞吐背后有三层机制，拆开看更清楚：

1. **先回收闲置的预留额度。** 静态 MaxP 按柜或组预留余量；动态电源软件 DPS 根据已配置的配电拓扑、GPU/机柜遥测和策略，管住组预算并动态调整 GPU 上限。负载本身没用满原来分到的额度，收回来自然跑得一样快。这提高的是分配效率，电费降幅仍取决于实际负荷。同步训练各柜齐步冲进重计算阶段时，邻柜也同样吃紧，很难靠邻柜空闲来补差额。
2. **再砍掉关键路径外的芯片功耗。** WPPS 是预调工作负载档位，APPM 把档位下发到参与的 GPU。常见访存受限 Decode 阶段，每轮都在等权重、KV 或通信，继续拉高核心电压频率多半多挤不出几个 token。只要 HBM、互联和必要计算还喂得上，降一点核心工作点基本无损吞吐；再往下压到关键段开始等计算，性能曲线就会突然折下去。Prefill、高并发 Decode、长上下文或不同 MoE 路由都会让这个拐点挪位。这里讲的是通用物理机制，Kimi 测试的具体瓶颈和各档位贡献以厂商后续披露为准。[WPPS 文档](https://docs.nvidia.com/datacenter/dps/versions/latest/guides/concepts/workload-power-profiles.html) · [GB200 调优指南](https://docs.nvidia.com/multi-node-nvlink-systems/multi-node-tuning-guide/power-thermals.html)
3. **调度和功率平滑各管一摊。** 调度按功率空间和请求阶段放负载；柜级平滑缓冲短时波动，持续算力得靠供电硬容量，总能耗也要靠工作点去压。公开案例没有逐项关掉 DPS、WPPS、Dynamo 或平滑做消融，各项收益占比以及训练、其他并发和 P99 表现都留待隔离验证。[DSX MaxLPS 架构与控制](https://docs.nvidia.com/dsx/maxlps/overview) · [Rubin 调优指南](https://docs.nvidia.com/dccpu/vera-mn-perf-tuning-guide/power-thermals.html)

**建议的验证方法**：固定固件、负载、输入/输出长度与 SLA，依次跑三步——固定配置扫功率上限、只换 WPPS、两个及以上机柜在同一预算组开启动态分配。**分配额度、强制上限、AC 实测**分开记，同步对齐核心/HBM 时钟、HBM 吞吐、通信等待、每 GPU 负载、输出 goodput、TTFT 和 TPOT 尾延时。判据很直接：额度降而实测功耗不动，收益来自回收预留；实测功耗降而吞吐平坦，说明工作点优化起效；总吞吐不变但 P99 变差，就还没做到同 SLO 保吞吐。公开案例目前缺的正是这组隔离实验、原始 AC 波形和完整业务配置。

![从芯片到机房：计量边界、控制面和验收数据流]({{ '/assets/nvidia-power-disclosure-flow.svg' | relative_url }})

## 二、NVIDIA 把哪类数字写在哪份文档里

| 资料位置 | 典型公开数字 | 阅读边界 |
| --- | --- | --- |
| GPU 产品规格：最大 TDP | [H100](https://www.nvidia.com/en-us/data-center/h100/)：SXM 最高 700 W，NVL 350–400 W，可配置 | 单卡标称上限；墙上 AC 得看整机或整柜实测。 |
| 服务器手册：系统最大输入 | 8 卡 [DGX H100/H200](https://docs.nvidia.com/dgx/dgxh100-user-guide/introduction-to-dgxh100.html) 10.2 kW max；8 卡 [DGX B200](https://docs.nvidia.com/dgx/dgxb200-user-guide/introduction-to-dgxb200.html) 14.3 kW max；均为 200–240 V AC 表项 | 含主机、GPU、交换、存储、风扇和供电损耗；两代整机差值掺杂非 GPU 变动。6×3.3 kW 电源配出的是 19.8 kW 冗余容量，与实际工作功耗两回事。 |
| 机柜手册 / 参考架构：柜级指标 | [DGX GB 通用手册](https://docs.nvidia.com/dgx/dgxgb200-user-guide/hardware.html#power-shelves)约 120 kW，带约 50–51 V DC 母排；[GB300 NVL72 企业参考架构](https://docs.nvidia.com/reference-architectures/nvl72-ai-factory/components)整柜最高 142 kW；[Vera Rubin NVL72 参考架构](https://docs.nvidia.com/reference-architectures/vera-rubin-nvl72-ai-factory/system-hardware)最高 227 kW TDP | 平台、配置、边界各自不同；落地要以 OEM BOM 为准，227 kW 属 TDP 口径。重点核对进线电压、持续负荷和丢一路后的剩余能力。 |
| 平台运行指南：策略与遥测 | [nvidia-smi](https://docs.nvidia.com/deploy/nvidia-smi/index.html) 列功率读数、配置/执行上限，支持型号含模块与内存字段 | Default/Max/Enforced limit 属控制阈值，观测功耗和短瞬态要另看仪表。模块值已包进 CPU，直接读它即可，避免与单卡板级值重复相加。 |
| 基准与论文：指定负载的功率和能耗 | [MLPerf Inference Power](https://mlcommons.org/benchmarks/inference-datacenter/) 在带 Power 的同一次提交中报被测系统 AC；学术研究多给节点或部件曲线 | 算能效要同口径配对：带 Power 的吞吐配同次 AC，节点直流、墙上 AC 和整站功率各自分开比较。 |

把计量边界理顺：**设施进线 = IT + 设施开销**。IT 除了 GPU 柜，还包括 scale-out 交换机、网络与存储柜、管理服务器。GPU 柜内部依次经过 PSU、DC 母排、托盘和板上供电，芯片之外还有 HBM、CPU、NVSwitch、NIC 等耗电单元。液冷带走了大部分热，PSU 和交换模块仍留空冷余热；CDU、泵和风机归哪个分母，按物理计量边界写清。PUE 是同边界能量比，初算设施预算用约定设计 PUE，短时峰值系数要按瞬态负荷单独测。

## 三、不同负载的功率画像差在哪

晶体管到服务器的动态功耗，粗略写作 **α·C·V²·f**（切换活动、负载电容、电压、频率），外加漏电和各供电域固定开销。推高 Tensor Core 计算、拉满 HBM 带宽、高频跑集合通信，烧的是不同部件的电。只看一个 GPU 忙百分比，根本分不清是算力在干活，还是访存和通信在拖。

| 场景 | 重点观察 |
| --- | --- |
| 稳态预训练、GEMM 压测 | Tensor busy、核心/内存时钟、温度/降频与持续 PDU 功率；持续热容看稳态满载，迭代均值会掩盖高峰。 |
| MoE、梯度同步、checkpoint 与全量恢复 | 算子、互联、CPU/NIC/SSD 活跃交错。紧盯同步起停、齐步从通信切回算术时的跨柜相关性，把功率快变和平均用电分开看。 |
| Prefill、低/高并发 Decode | Prefill 算术段集中；Decode 瓶颈随 batch、KV 长度、权重/激活量化、专家路由和网络摆动，功率完全可能追平甚至超过 Prefill，最优档位也跟着变。 |
| P/D 分离、Agent RL | 推理、沙盒/CPU、训练可能分池部署。按各池和网络对齐时钟分别计量，看整个作业的账。 |

- **独立单节点实测**：[LBNL 团队 H100 HGX 论文](https://arxiv.org/html/2412.08602v1)测了 8 GPU 节点跑 Llama2-13B，中位 7.92 kW、观测峰值 8.42 kW；CPU+GPU 同时压测峰值 8.48 kW。论文用 10.2 kW 作额定参考，节点供电设计仍留足额定裕量。同一 ResNet 任务比对两个 batch：大 batch 中位功率从 4.68 kW 升到 6.26 kW，总能量却从 123 kWh 降到 30 kWh。电费算的是功率曲线积分，跑得快、功率高，反而可能更省电。
- **0.1 秒工作负载曲线**：[NLR 论文](https://arxiv.org/html/2604.07345v1)在 H100 集群上对比训练、微调和推理。Llama-3 70B 单节点离线推理在约 325 个输入提示附近趋于 2.8 kW；输出上限也明显拉动了运行时间。这是 H100 的场景参考，迁到 GB200/GB300 需另测。论文整站结果来自模拟，0.1 s 采样精度覆盖百毫秒级波动，亚毫秒尖峰要上更高带宽仪器。

## 四、封顶、档位、平滑和供电保护各管什么

| 控制手段 | 作用机制 | 向供应商核对 |
| --- | --- | --- |
| GPU / 模块 power cap | 靠性能状态约束特定口径的功率；卡到负载拐点以下会掉吞吐或抬高尾延时 | 作用对象、窗口、范围、实际 enforced 值、策略冲突优先级。 |
| WPPS / CPU-GPU Power Steering | 按负载选工作点，或在共享预算内向更急需的域腾额度 | 是否覆盖目标产品、固件和调度器；对 CPU 数据面、内存时钟与网络的影响。 |
| DPS / 组预算 | 在已验证配电拓扑内重分配额度；控制层管预算，继电器等物理器件管保护 | 控制器失联/陈旧遥测、单路失效、同步上载时的回退与降载逻辑。 |
| 柜级平滑 | 放缓进线功率爬升/回落斜率；短时储能帮上游扛住几秒钟的峰值差 | 上/下行斜率限制、支持时长、储能电量与回充、冷却异常和储能耗尽后的行为。 |
| DCGM Targeted Power + 设施保护 | 前者做持续功率健康测试，后者由配电器件与设施控制兜底 | 验收启停冲击要单设瞬态工况和独立计量，持续矩阵压测管的是稳态健康。 |

做个量纲心算（示意算例）：负载短时比进线多抽 50 kW，持续 2 s，理想储能要补 100 kJ≈27.8 Wh。电量看着小，瞬时出力却得硬顶 50 kW；如果连续来几次、储能没来得及回充，平滑空间就没了。[DCGM Targeted Power](https://docs.nvidia.com/datacenter/dcgm/latest/reference/diagnostics/plugins/targeted-power.html) · [DPS 控制与设施责任](https://docs.nvidia.com/dsx/maxlps/overview)

**遥测接入**：在支持设备上，板级 Average Power Draw 是过去 1 s 的均值；Instant 是最新一次读数，开到 1 ms 轮询也会采到重复值。日常秒级趋势靠 NVML/DCGM、BMC 和 PDU 对账；排查短瞬态时，在柜进线加装隔离、带宽够高的电能质量仪，板级 VR 轨的更快分析走厂商支持的测点。采集时一并记下仪器带宽、采样和聚合窗口、时钟偏差，让仪表频响匹配你要抓的信号。相关细节见本站[监控颗粒度解读]({{ '/2026/12/02/nvidia-gpu-nvlink-roce-telemetry/' | relative_url }})。

## 实操：NVIDIA 开放了哪些可写接口
{: #nvidia-power-control-interfaces}

先分清四个动作：读功率是遥测，设上限是给固件加约束，选档位或斜率是调控制行为，通断电和保护走另一条运维链路。前三类 NVIDIA 都有公开入口；整柜进线 kW、供电电压和断路保护按 OEM 各自管理，目前没有跨厂统一写接口。下表按公开文档梳理：

| 层级 / 入口 | 能改什么 | 权限、范围与复核 |
| --- | --- | --- |
| **单卡，带内 CLI 和 NVML** | `nvidia-smi -i <GPU-UUID> -pl <W> --scope=0` 写 GPU ceiling；程序侧调 `nvmlDeviceSetPowerManagementLimit_v2` 或旧版 API。CLI 用 **W**，NVML limit 参数用 **mW**。 | 仅限支持设备、root/admin 及设备允许范围。先查 `nvidia-smi -q -d POWER` 或 `nvmlDeviceGetPowerManagementLimitConstraints`，再分开读 requested、enforced/current 和实测 draw。写入仅在当前驱动生命周期生效，重启或卸载即丢失；persistence mode 只是阻止空闲时卸载驱动。 |
| **Grace Blackwell / Grace Hopper 模块** | 支持平台上，`-pl … --scope=1` 设模块 ceiling（含参与 power steering 的 CPU、GPU 等）；`--scope=2` 设 GPU base 预留值，设备仍可借预算超过 base，上限还是看 ceiling。 | NVIDIA 推荐 Grace Hopper/Blackwell 优先看模块口径。按本机驱动核查模块范围，整盘上限直接看模块值，单卡加总口径会偏。手工锁核心/内存频率是另一套型号受限控制，Hopper 内存锁频走 deferred 路径，锁的只是频率。 |
| **整机，DGX B200 BMC 带外** | Redfish 查 GPU 的 `EnvironmentMetrics.PowerLimitWatts`；写整机分配策略走 OEM `/redfish/v1/Managers/BMC/NodeManager/Domains`，文档给了 **POST** 路径及 `Limit`、`PercentageOfDomainBudget`。B200 手册另有厂商特定 IPMI 系统功率上限读/写示例。 | `Reading` 是测值，`SetPoint` 是设定，字段是否可 PATCH 以文档为准（可 GET 只说明可读）。BMC 权限独立于 OS root；核查域启用/生效状态与 Min/Max。分配百分比加超 100% 会报错；`PSUPolicies` 只读，随有效 PSU 数匹配策略。OEM 资源、域 ID 和 IPMI 命令仅适用于对应 B200 机型。 |
| **GPU/模块的平滑与负载档位** | `nvidia-smi power-smoothing` 选 preset、启停特性，改 TMP floor 百分比、上下行斜率（**mW/s**）和下降迟滞（**ms**）。`nvidia-smi power-profiles` 列 WPPS、写 requested profiles、读 enforced profiles；APPM 或调度器可代管。 | 上机确认支持和管理员权限。平滑有 0/1/2 带内权限级，DCGM 相关遥测字段要求 1/2（可由受支持的 Redfish 策略配）。WPPS 写入要 root/admin 或专用 capability；冲突时 requested 和 enforced 会对不上。TMP floor 相对模块 ceiling 计算，属下限配置。 |
| **跨节点/柜组，DSX MaxLPS / DPS** | 在已导入并激活的配电拓扑下，`dpsctl resource-group` 建组/启用/切换 policy bundle，`dpsctl gpu-policy` 下发活动组节点的每 GPU 上限。支持组共享 GPU 预算或切回 per-node cap，并提供 Slurm 集成。 | 需认证 DPS 及有效拓扑/权限。操作可异步，加 `--sync` 或查 operation ID，逐节点核对 `node_statuses`。扩组默认可能借走其他组的分配，验证期建议用 `--strict-policy` 和 `--allow-reprovision=false`。控制对象是逻辑分组预算，物理断路器和 UPS 归另一套系统管。 |
| **物理机柜和供电设备，NVL72 / OEM** | Rubin 调优指南描述了柜级平滑与机柜电源控制器协同原则。NVIDIA Infra Controller 公开了 RMS 到电源架控制器的 Redfish/HTTPS 链路，以及上层电源状态操作。 | 电源状态、棚架监控、柜进线限载是三件事。RMS 电源架后端明确拒绝 `AcPowercycle`。机柜控制器可配项、储能斜率范围、BMS/EPMS 联动和硬件保护，直接找所购 SKU 的 OEM 要受支持接口、权限和失效说明。 |

依据：[nvidia-smi 选项与字段](https://docs.nvidia.com/deploy/nvidia-smi/index.html) · [NVML 设限与持久化](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceQueries.html) · [DGX B200 功耗封顶](https://docs.nvidia.com/dgx/dgxb200-user-guide/power-capping.html) · [DGX B200 Redfish](https://docs.nvidia.com/dgx/dgxb200-user-guide/redfish-api-supp.html#power-capping) · [DCGM 字段手册](https://docs.nvidia.com/datacenter/dcgm/latest/dcgm-api/dcgm-api-field-ids.html) · [DPS 资源组](https://docs.nvidia.com/datacenter/dps/versions/latest/guides/tasks/managing-resource-groups.html) · [Rubin 电源调优](https://docs.nvidia.com/dccpu/vera-mn-perf-tuning-guide/power-thermals.html) · [RMS 支持边界](https://docs.nvidia.com/infra-controller/documentation/architecture/backends/rms)。

程序侧入口还包括 [NVML 平滑 API](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlPowerSmoothing.html)（`nvmlDevicePowerSmoothingSetState`、`nvmlDevicePowerSmoothingActivatePresetProfile`、`nvmlDevicePowerSmoothingUpdatePresetProfileParam`），以及独立的 [NVML 负载档位 API](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlPowerProfiles.html)（读当前档位的 `nvmlDeviceWorkloadPowerProfileGetCurrentProfiles`，以及较新的写入口 `nvmlDeviceWorkloadPowerProfileUpdateProfiles_v1`）。具体 SKU 是否支持写入，以部署环境实查为准。

### 为什么宿主机写成功了，生效上限还是更低

以 DGX B200 为例，手册列出三个限幅来源：VBIOS 最大 TGP、带内 `nvidia-smi` 和带外 SMBPBI，GPU PMU 会取其中最保守的一个。假设作业请求 800 W，机箱当前供电条件只分给该卡 562 W，生效上限就是 562 W——固件直接取小值，不存在每秒折中平均。这里的 562 W 取自 B200 手册整机封顶的读回示例。

另外两层边界也常混淆：GPU 软件窗口限制负责板卡功耗管理，AC 进线硬保护靠上游配电器件。手册里的 200–1,000 W 是该 B200 Redfish 资源的示例范围，手册也提醒最低设定管不住墙上功率上界；它只适用于该 B200 示例，GB200 NVL72 图里的 1,200 W 属于另一套硬件。采购横向对比，务必对齐同 BOM 的 firmware、拓扑、对象和测量窗口。

### 落地顺序：先读，再试，只留一个写入口

1. **设备发现与基线**：按 GPU UUID/PCI ID、机箱资产和柜位建映射；存下型号、VBIOS、驱动/BMC 版本，以及 default、requested、enforced 和实测 draw。确认 BMC 可写 schema、RBAC 和 A/B 故障时的 PSU 策略变化；打开证书校验，读写账号分离。
2. **实验柜小范围改**：在非生产、获批窗口里，先基于厂商档位跑可回退的单变量功率扫描，再分开验模块 steering、主机档位和柜组动态分配。集群侧先核对配置和 [DPS Shadow Mode](https://docs.nvidia.com/datacenter/dps/versions/latest/guides/tasks/shadow-mode.html) 算出的上限——全局影子模式在启动时启用、只算上限不写硬件，真实节电得等开写后再测——确认无误再放开写控制。每台设备只留一个写入口，别让 Slurm 作业、自动优化器和人工命令同时去写。
3. **同时验上限、保护与恢复**：每次写完回读 enforced 值，对齐 BMC/PDU 独立计量、SLO、告警和时钟；演练重启、驱动重载、控制器断连、失一路和冷却降额。旧策略与授权回退路径写进 SOP。作业侧只开放获准档位；配电和保护交由设施团队按厂商范围兜底，亚毫秒级保护仍靠硬件回路承担。

## 五、从公告数字到机房定容：三阶段验收清单
{: #customer-checklist}

| 阶段 | 必拿数据与验收场景 | 判定结果 |
| --- | --- | --- |
| 方案设计 / 合同前 | 具体 OEM/BOM、机架进线 AC 持续功率、峰值/时长/上下行斜率、每相电流/PF、单路供电及 PSU 故障降额、配电温度条件；液侧进出水温/流量/压降、液热比例与空冷余热 | 由设计和设施团队签字的可研输入；配电设计按故障工况下的持续额定走。 |
| 部署前实验 / FAT | 同模型、精度、软件、并发、ISL/OSL、请求分布与质量；扫功率上限。验持续压测、长训同步启动/暂停/恢复、MoE、P/D、缓存冷启动和网络压测 | 输出 SLO 合格的 tok/s/kW、训练 J/有效 token 或到目标质量的 kWh，附 P50/P95/P99；同吞吐点下再横比瓦数。 |
| 现场 / SAT | 验正常、失一路、冷却降额、控制面失联、控制回退；保留上游与各分组同一时基的 AC 曲线和每相 RMS/峰值；定期重放业务混部 | 锁定可执行组预算和保守回退。业务结构变了就重验，覆盖多柜并发和混部。 |

**量纲推演（示意计算）**：假设单柜输入实功率 142 kW、400 V 三相线电压、平衡、功率因数 0.95，线电流 `I = P/(√3×V×PF)` 约 **216 A**（断路器选型另加裕量与规范要求）。再假设 90% 的热量由常温水带走、温升 10 K，比热容取 4.18 kJ/(kg·K)，流量约 **3.06 kg/s ≈ 184 L/min**，其余 **14.2 kW** 走其他散热路径。真实项目按冷媒、进水温度、压降、海拔、配电规范和厂商降额修正。

规格用来画上限，业务实测用来找最省电的工作点，故障和同步峰值测试决定这个工作点能不能写进容量计划。125→90 最值得带走的是这套分层方法，不是 90 kW 这个数字本身。
