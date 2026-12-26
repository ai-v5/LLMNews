---
layout: post
title: "40 万张 GPU 怎么接进 RoCE：从 xAI Colossus II 到一套可复算的组网设计"
date: 2026-11-25T16:36:00+08:00
summary: "梳理 Colossus 的公开披露，给出 400,032 张 GB300 双平面三层 Clos 的端口账本，对照国内外实装案例，讲清多平面与多轨的区别、高基数两层、跨楼切面、PXN 和故障验收。"
last_modified_at: "2026-12-22"
section: explainer
label: "AI 集群组网"
tags: [RoCEv2, Spectrum-X, Colossus, PXN, Clos, GB300, AI集群]
demo: false
sources:
  - title: "NVIDIA：第一代 Colossus 的 100K Spectrum-X fabric"
    url: "https://nvidianews.nvidia.com/news/spectrum-x-ethernet-networking-xai-colossus/"
  - title: "SpaceX 公开申报：Colossus II 位置与上线批次"
    url: "https://www.sec.gov/Archives/edgar/data/1181412/000162828026042639/spaceexplorationtechnologi.htm"
  - title: "NVIDIA：GB300 NVL72 双平面网络参考架构"
    url: "https://docs.nvidia.com/enterprise-reference-architectures/nvl72-ai-factory/latest/network-logical-architecture.html"
  - title: "NVIDIA：Spectrum-X 多平面、HyperScale 负载与故障"
    url: "https://developer.nvidia.com/blog/giga-scale-ai-ethernet-evolution-spectrum-x-ethernet-rewrites-rules/"
  - title: "Meta：训练 RoCE 的网络与传输经验"
    url: "https://engineering.fb.com/wp-content/uploads/2024/08/sigcomm24-final246.pdf"
  - title: "OpenAI：MRC 的生产部署与多路径"
    url: "https://openai.com/index/mrc-supercomputer-networking/"
---

如果建的是 40 万卡算力池，我会按训练作业的通信边界给跨楼网络配带宽。如果合同写明 40 万卡要做全域高带宽通信，就按 1:1 切面设计，再单独验收实际路由、尾延迟和故障降级。两种目标都能叫“40 万卡集群”，但交换机、光纤和调度器是完全不同的两套规格。

本文拆成两件事。第一件，看马斯克的 Colossus II 公开到了哪一步。第二件，基于可核对的 GB300 网卡与交换机端口规格，搭一套 400,032 卡的后端网账本——同轨直连，跨轨交给通信栈处理，并一并算清 100K/200K 扩容路线以及两层拓扑什么时候真的成立。协议细节见前篇[RoCEv2、veRoCE 与 UBG 的协议对照]({{ '/2026/11/22/ai-scale-out-rocev2-veroce-ubg/' | relative_url }})，这里只解决怎么把端点、链路和作业拼成系统。

## 一、Colossus II：公开资料能确认到哪一步

| 公开资料 | 披露了什么 | 仍未披露 |
|---|---|---|
| [NVIDIA，2024-10-28](https://nvidianews.nvidia.com/news/spectrum-x-ethernet-networking-xai-colossus/) | 第一代 Colossus 早期 100K Hopper 的 RDMA 后端采用 Spectrum-X、SN5600 和 BlueField-3，三层架构；公告称特定运行中跑出 95% 数据吞吐 | 厂商披露的特定运行数据（测的是数据吞吐而非 MFU），对象是第一代；二代的代际、层数和网卡型号均未公布 |
| [xAI Colossus 页面](https://x.ai/colossus)与[2026 年 5 月公告](https://x.ai/news/anthropic-compute-partnership) | 前者写扩展至 200K 互联规模；后者写 Colossus I 超过 220K，包含 H100、H200 和 GB200 | 两条信息时间点和 GPU 构成各异，均未交代最大同步作业的卡数 |
| [SpaceX 公开申报](https://www.sec.gov/Archives/edgar/data/1181412/000162828026042639/spaceexplorationtechnologi.htm)，正文第 132 页附近 | II 覆盖 Memphis 与 Southaven；先后上线约 110K GB200、110K GB300，另有至少 220K GB300 列为下一期。申报中 Anthropic 跨 I/II 的约 325K 指服务容量 | 数字反映分期交付和服务容量总量；无阻塞网规模及每期是否落在同一张物理 fabric 均未交代 |
| [马斯克 2026-09-25 原帖](https://x.com/elonmusk/status/2103329761690865846)（核对公开嵌入数据） | 当时给出 II 的数字是 110K GB200 + 440K GB300，后续批次属于发帖时的计划 | 负责人发帖表述，缺独立盘点，未提及单作业规模、光纤路线、分轨、故障域或东西向带宽 |
| [xAI 融资公告](https://x.ai/news/series-e) | I + II 披露超过 100 万 H100 等效算力 | 这是等效算力指标，对应不到物理卡数、交换机数或网口数 |

按现有证据看，II 最合理的架构推断是：NVL72 柜内走 NVLink/NVSwitch；柜外是分批交付、按区铺设的高速后端网，配独立存储和管理网。高频通信留在 NVL 域或近邻，跨批次和跨站点的链路承担流量预算更清楚的阶段。RoCE/Spectrum-X 有第一代实装背书，也有 GB300 的公开产品支持，是最直接的候选。

二代的具体交换机型号、两层还是三层、单批次内的 rail 映射、跨站是否跑端到端 RoCE、是否开启 PXN，公开竣工资料里都还没有。哪怕新闻里提到“中央交换”，也更可能指一组 spine 或核心域，实际部署不会靠单颗 ASIC 扛全场。下面给出的是可施工验证的参考设计，留空项全部按公开规格显式建模。

## 二、先定互通边界：4 条独立 rail，每轨 2 个 plane

先固定为单一代同构 GB300，避免把现场混装的 GB200 和 GB300 硬塞进同一个 800G 模板。根据 [NVIDIA DGX 规格](https://docs.nvidia.com/dgx/dgxgb200-user-guide/hardware.html)，GB200 每 tray 配 4×400G NIC，GB300 配 4×800G NIC；GB300 每柜 18 tray、每 tray 4 GPU。其[企业参考架构](https://docs.nvidia.com/enterprise-reference-architectures/nvl72-ai-factory/latest/network-logical-architecture.html)把 800G 拆成 2×400G、每张 GPU 接两条 plane，并按 tray 内 GPU 位置编 rail。下文沿用这套接入模式（官方参考架构面向的是较小规模集群，本文把它放大到 40 万卡重新算账）。

先把两个常混用的词按端点可达性定死。多平面（multi-plane）是在同一个互联域里，为同一批端点并行铺多张网：域内任意两端互通，报文或流分摊到各 plane，卡本身没有被拆分。本文说的多轨默认指独立多轨（isolated multi-rail），按 GPU/NIC 位置把端点划进彼此隔离的直达域：同轨走直接 RDMA，跨轨要先经 NVLink/PXN 转到同轨 NIC，或走显式网关与共享骨干。厂商常写的 *rail-optimized* 只表示优先走同位置路径；如果同一 plane 的 spine 允许轨间 IP 转发，跨轨依然可以直接到达。

- **Rail 按 GPU/NIC 位置划分**：每台 4 GPU tray 有 rail 0–3，每条 rail 串联所有 tray 的同位置 NIC。整柜网口远不止四个，单个进程默认也只能吃到自己那一张 NIC 的带宽。
- **Plane 切出同一 rail 的并行路径**：每张 800G NIC 拆成 A/B 各 400G。基线把 A/B 的交换机、配线架和跨区光路物理分开，NIC 本身、光模块、tray 和计算柜仍是共因点。这样全场共有 8 张 rail-plane：每张覆盖全部 tray，每 tray 只接一个 GPU 位置。同轨内的两条 plane 服务同一批卡，全场没有一张让 400,032 张卡两两直接 RDMA 的统一平面。
- **端到端语义先二选一**：软件多平面（独立 PF/GID）要把 NCCL/插件发现、平面绑定和重建行为全部明确；硬件多平面要求 ConnectX-8、固件、DOCA xPlane 和交换机 NOS 成套通过验证，逻辑设备与 IP 布局按指定栈生成，两种模式必须分清边界。[NVIDIA 多平面支持矩阵](https://docs.nvidia.com/networking/display/kubernetes2670/spectrum-x/spectrum-x.html)列出了 GB300 的这两种模式。端口算术和负载均衡器解耦，但上线验收强依赖它。
- **任意 GPU 互通的边界**：同 rail 两端经交换机直达；跨位置先经 tray 内 NVLink 转到同轨 NIC/代理，或由通信库按位置分片后在 NVL 域汇集。架构里刻意不留隐式的跨 rail 裸 RoCE IP 兜底。确实需要跨 rail 裸 QP 的应用，得走显式代理、经测试的共同网络，或者直接改用共享 fabric。
- **管理、存储与训练面物理分开**：BMC/OOB、镜像与数据集读取、checkpoint、路由控制各自占独立优先级或路径。隔离是为了让存储写风暴永远触发不了训练队列的 PFC；前端和存储按吞吐、持久化与故障域单拉 BOM。

## 三、一套 400,032 卡的三层 Clos，逐根算清链路

目标很明确：同园区 50 个 cell 内，同 rail 端点全部可达；正常态下每张 rail-plane 按 400G 端点做 1:1 切面，且用不到巨型中央交换机。单 cell 设计容量 2,048 tray。交换机选 [Spectrum-4 SN5610 级 64×800GbE](https://networking-docs.nvidia.com/sn5000hw/specifications)，[硬件手册支持 800→2×400 与 4×200 breakout](https://networking-docs.nvidia.com/sn5000hw/cable-installation)。采购以当前合格 SKU 和固件矩阵为准，早期 SN5600 的料号是否可买需要另行核实。

- **整柜规模**：共 5,556 柜，其中 44 个 cell 各 111 柜，6 个 cell 各 112 柜。单 cell 为 1,998 或 2,016 tray（7,992 或 8,064 GPU），总计 100,008 tray、400,032 张卡。每张 rail-plane 接 100,008 个 400G 端点。
- **单 rail-plane 编号**：第 `p` 个 cell 配叶交换机 `L[p,l]`、汇聚 `A[p,i]` 各 32 台（`l,i=0..31`）。核心分 32 组，每组 32 台 `C[i,j]`，不同索引 `i` 的核心组彼此不直连。端点按 tray 序号每 64 个落一台 leaf，尾部直接留空，半柜不硬凑成整柜。
- **物理连法**：每台 `L[p,l]` 到本 cell 每台 `A[p,i]` 拉一根 800G；每台 `A[p,i]` 到同组全部 `C[i,j]` 各拉一根 800G。单台核心连 50 个 cell 的同索引汇聚，每 cell 占 1 个 800G 端口；余下 14 个口留给后续扩展的 cell，对现有 cell 没有本地冗余作用。
- **跳数与路径**：同 leaf 过 1 台交换机；同 cell 跨 leaf 为 L→A→L（3 台）；跨 cell 为 L→A→C→A→L（5 台）。跨 cell 每对 leaf 共有 32×32=1,024 条拓扑候选路径，但实际逐跳 ECMP 组最多 32 路，远小于把 1,024 条塞进单个组。

![40 万卡三层 Clos 的一张 rail-plane 模板]({{ '/assets/roce-400k-clos.svg' | relative_url }})

| 角色 | 每台真实接口分配 | 每 rail-plane | 4 rail × 2 plane |
|---|---|---:|---:|
| Leaf | 32 个 800G 笼位拆成 64×400G 给 tray，另 32×800G 上联汇聚；64 个物理端口、96 个逻辑接口 | 1,600 | 12,800 |
| Aggregation | 32×800G 下接 leaf，32×800G 上接 core | 1,600 | 12,800 |
| Core | 50×800G（每 cell 一个），剩 14×800G | 1,024 | 8,192 |
| **合计** | 不含备件、存储网、OOB、跨城 DCI | **4,224** | **33,792** |
| 400G NIC→Leaf | 实际接通的端点数，含 breakout 子链路 | 100,008 | 800,064 |
| 800G Leaf→Aggregation | 每根逻辑线两端各占一个端口 | 51,200 | 409,600 |
| 800G Aggregation→Core | 同上 | 51,200 | 409,600 |

### 3.1 为什么端口不超售，“无阻塞”实际保什么

以下速率全按单向线速算，TX 和 RX 分开计。一台满接 leaf：64×400G 下联 = 32×800G 上联 = 25.6 Tb/s。单 cell 单 rail-plane 的北向切面是 819.2 Tb/s，而部署最满的 cell（2,016×400G）总注入也就 806.4 Tb/s。8 张 fabric 合计，每 cell 北向 6.5536 Pb/s。全场 GPU 端口总和 320.0256 Pb/s（约 40.0032 PB/s）单向注入——这是全部网卡端口的算术累加，单个楼间通道不会有这么大带宽。若把 25 个 cell 对切另外 25 个，拓扑跨半场单向可排布上限为 163.84 Pb/s；最轻的一半（1,998×25 tray）满发为 159.84 Pb/s，真实作业的流量矩阵会再收紧一截。

比“端口相加持平”更硬的检验是可重排性。取任意一张 rail-plane，假设每个端点最多发出和接收一个 400G 单元，形成任意单播置换。把跨 leaf 需求建成源/目的 leaf 的二分多重图，最大度数 ≤64；拆成 64 个匹配，每两色共用一个 `i`，每条 leaf→agg 链路每方向最多走两个 400G 单元。固定 `i` 后以 cell 为顶点，跨 cell 最大度数仍 ≤64；再拆 64 个匹配，每两色走同一个 `j`，每条 agg→core 链路每方向同样最多两个单元。同 cell 需求留在汇聚，同 leaf 留在本机。

这证明了正常态下只要允许重排路径，任意置换都存在 1:1 的布线解。至于默认逐流哈希、随机同步 incast、队列峰值、传输重传和运行时自适应调度，需要靠实测多作业并发的流量矩阵、端口散布和尾延迟把线速真正变成吞吐。

### 3.2 L3 精确路由与 100K/200K 扩容路径

“三层”只描述交换拓扑，每层转发都走 IP/L3，RoCEv2 用不着跨 40 万卡的大二层广播域。路由采用 [RFC 7938 风格 eBGP](https://datatracker.ietf.org/doc/html/rfc7938)：按 rail-plane 隔离 RIB/VRF，邻接用链路地址，主机路由源地址/GID 强绑定接入点，控制平面链路地址与端点地址分开分配。软件平面模式可以这样切地址：预留 `10.64.0.0/11` 拆 8 个 `/14`，每张 fabric 64 个 `/20` cell 块，每 cell 32 个 `/25` leaf 块（容纳 64 端点加网关）；生产前缀统一交给 IPAM 生成和避冲突。硬件 PLB 若对外抽象成单逻辑 NIC，就按厂商 profile 配 GID 与 plane。

控制面必须锁死传递方向，防止故障后出现“先下降再上升”的迂回：leaf 精确前缀向上宣告，core 只从本组 cell 方向学习可达 leaf 路由；同 cell 优先本地 A 路径，远端走组内 core，跨组与跨 plane 禁止转发。尤其要管住汇聚——本地某条 leaf 链路断掉后，汇聚必须立刻撤销对应精确前缀（每 rail-plane 50×32=1,600 个），否则它还无条件宣告整个 cell，就会把本该留在本地的流量经 core 绕回同一个 cell。上线前实测同价多路径、可见性、FIB/resilient hash、BFD/BGP 收敛、灰故障隔离和重启状态；eBGP multipath/AS 策略按所选 NOS 显式写清楚，每层填同一个 AS 并不会自动生效，单条默认路由也覆盖不了下层可达性判断。

| 目标卡数 | 整柜实际卡数 | cell | 核心每 cell/每台并行链数 | Leaf + Agg | Core | 后端交换机合计 |
|---:|---:|---:|---:|---:|---:|---:|
| 100,000 | 100,008 | 13 | 4 | 6,656 | 2,048 | **8,704** |
| 200,000 | 200,016 | 25 | 2 | 12,800 | 4,096 | **16,896** |
| 400,000 | 400,032 | 50 | 1 | 25,600 | 8,192 | **33,792** |
| 400,000，北向约 2:1 | 400,032 | 50 | 1（每汇聚上联 16 台） | 25,600 | 4,096 | **29,696** |
| 400,000，北向约 4:1 | 400,032 | 50 | 1（每汇聚只上联 8 台） | 25,600 | 2,048 | **27,648** |

前两行（100K/200K）是独立建成时省核心的摆法。同一对节点间的并行物理链路要配独立路由邻接或经过验证的散列方案，免得同邻居流量全挤在一个口上。真想一路扩到 40 万不重布线，从第一天起就按终态核心索引预留全部位置和当前 cell 所需的 32 根北向链，接受早期闲端口；否则就得把扩 core、挪链路和重新验收做成可回退的分波变更项目。这三行本身并不是一条免重跳线的平滑演进路线。

## 四、两层什么时候真能成立？三套方案怎么选

设同一速率下的有效逻辑基数（radix）为 `S`，leaf 一半端口下联、一半上联，并与 spine 组全连，则单张 rail-plane 的两层端点上限是 `S²/2`。四条位置 rail 是四批同形端点，双平面只是复用同一批端点。按 64×800G 全拆成 128×400G 计算，`S=128`，每 rail 最多 8,192 tray，四条 rail 合计 32,768 张 GPU；再加同规模的 plane 主要抬升带宽和容错，单 plane 能挂的 tray 数不变。

高基数交换机会改写这笔账。公开的 [Spectrum-6 SN6600 系列](https://networking-docs.nvidia.com/sn6000hw/nvidia-interconnect-for-spectrum-6-based-ethernet-switches)支持 512×200GbE 扇出；[NVIDIA 多平面材料](https://developer.nvidia.com/blog/giga-scale-ai-ethernet-evolution-spectrum-x-ethernet-rewrites-rules/)也把 800G 拆成四张 200G plane，并给出了更高端口速率下的 Rubin 512K 示意。借用它的结构原理、按 GB300 实际口数重算：每卡 4×200G，4 rail × 4 plane 共 16 张 fabric。每张配 391 台 leaf（256×200G 下联、256×200G 上联）和 256 台 spine（每台用 391 个 200G 口），leaf 到每台 spine 拉一个 200G 接口。每张接 100,008 tray（理论上限 131,072），plane 之间服务同一批卡。本质上是把 100,008 卡的两层直达域按四个 GPU 位置复制了四份。如果需求要求全场 400,032 卡两两原生 RoCE 直达，这套 512 口四独立 rail 方案就过不了关——得改成全域共享可达，并重新论证有效基数、切面和布线。

| 40 万卡候选 | 交换台数 | 端点物理子链 | 交换间逻辑链 | 适用条件 |
|---|---:|---:|---:|---|
| 三层 2×400，近 1:1 | 33,792 | 800,064×400G | 819,200×800G | 对标现有 64×800G 部件，且要求园区范围 1:1 切面 |
| 三层 2×400，L3 约 4:1 | 27,648 | 800,064×400G | 512,000×800G | 高频 EP 很少大范围跨 cell，按作业布局与实测定价 |
| 两层 4×200，近 1:1 | 10,352 | 1,600,128×200G | 1,601,536×200G | 512 扇出、四平面 NIC/光配线、256 路 ECMP 及驱动固件组合全部通过验证 |

两层里的 200G 只是逻辑链，未必对应独立外皮或独立光模块。把并行纤芯扇出到 256 台 spine，离不开 1:4/1:8 分光线束和无源配线规划（按 lane 一一映射），而且同一个多通道光模块挂掉会连带掉多条子链。交换机盒子少了，链路总数反而翻倍。单 rail-plane 391 台 leaf 覆盖 50 个 cell，spine 端口的地理集中问题会更尖锐；光预算、模块供货和 ECMP 宽度必须在下单前闭环，指望买完再用固件填坑行不通。新建且能集中布纤的园区适合两层方案；想分区分期稳妥上线，三层是更保守的基线；如果训练流量本身明显分层，4:1 更划算。

复算模型与账本见 [Python 端口断言脚本]({{ '/assets/data/roce-400k-clos-model.py' | relative_url }})、[三层 CSV]({{ '/assets/data/roce-400k-clos-main.csv' | relative_url }}) 和 [两层 CSV]({{ '/assets/data/roce-400k-clos-shallow.csv' | relative_url }})。脚本校验端点与端口数量，包级行为需另行仿真或实测。

### 4.1 业界已怎么组：两层多平面与十万卡案例对照

行业里报出来的“规模”至少混着四种口径：投入运行的算力池、同一张后端网可达的端点数、最大同步作业实跑卡数，以及设计或可交付上限。同一家大厂往往同时在跑两层以太网、多层跨楼网和 InfiniBand，很难贴一个单一标签。

| 案例 | 已确认的规模与组网 | 适用边界 |
|---|---|---|
| 微软 Fairwater / OpenAI / Oracle Abilene | 微软公开 Fairwater 站内为两层以太网，800 Gb/s/GPU；跨站点走专用 AI WAN。OpenAI 确认 MRC 已部署在 Fairwater 和 Abilene。论文表 1 列出匿名生产网 GB200 + ConnectX-8 的 4×200G、8×100G 两层配置，并报告了 50K、75K 卡同步预训练故障案例 | 131,072 是论文中的两层拓扑容量算例；匿名作业未指明具体楼栋，这套方案覆盖 Fairwater/Abilene，与 Azure 其他 GPU 集群各有配置。[微软 Fairwater](https://blogs.microsoft.com/blog/2025/11/12/infinite-scale-the-architecture-behind-the-azure-ai-superfactory/) · [OpenAI 生产部署](https://openai.com/index/mrc-supercomputer-networking/) · [MRC 论文](https://arxiv.org/html/2605.04333v1#S5) |
| Meta 129K H100 / Prometheus | Meta 曾用 5 栋楼建成 129K H100 单集群。更新的 Prometheus 含数十万 GPU，单楼多层以太网 fabric 最高 20,736 卡（DSF 或 NSF）；楼间用深缓存 BAG，跨度 2 到 100+ km | 公开披露 Prometheus 可并行跑多个数万卡作业，按模型副本分层——高频通信锁在副本内，跨楼同步单配带宽。[129K 历史披露](https://engineering.fb.com/2025/09/29/data-infrastructure/metas-infrastructure-evolution-and-the-advent-of-ai/) · [Prometheus](https://engineering.fb.com/2026/10/19/data-center-engineering/inside-prometheus-meta-gigawatt-scale-supercluster/) |
| NVIDIA DGX B300 / Rubin | DGX B300 SuperPOD 正式参考架构为 512 节点 / 4,096 GPU，两层 leaf–spine、rail 对齐、每卡双平面 2×400G；文档写明同一平面可经 spine 跨轨。另有 512K Rubin 架构示意 | 属参考设计与架构图，尚未见到 512K 卡单作业验收数据。[DGX B300](https://docs.nvidia.com/dgx-superpod/reference-architecture/scalable-infrastructure-b300/latest/network-fabrics.html) · [512K Rubin 设计图](https://developer.nvidia.com/blog/giga-scale-ai-ethernet-evolution-spectrum-x-ethernet-rewrites-rules/) |
| 阿里云 HPN / 电信韶关真武 | HPN 论文披露已部署 15K GPU/Pod：两层、双 ToR、rail 对齐、双平面；Pod 间加 Core，15:1 超售，跨 Pod 典型流量是 PP。韶关真武公告万卡上线，采用卡间 RoCE 与双平面多轨 | HPN 的 15:1 匹配的是该版负载假设，照搬到广域 EP 会顶爆。真武属另一套加速卡项目，十万卡是扩容规划，公告确认的是万卡上线。[HPN 论文](https://rmiao.github.io/assets/pdf/sigcomm24-hpn.pdf) · [阿里云上线公告](https://ue.aliyun.com/news/20260407) · [双平面多轨报道](https://www.cnr.cn/gd/xgyxgd/20260405/t20260405_527574164.shtml) |
| 腾讯星脉 | 产品文档写支持单集群 10 万+ GPU 组网，星脉披露了多轨 RDMA 与 TCCL 协同 | 属产品支持上限；该规模的竣工配线、每轨端点数、交换层数和同规模同步作业日志未公开。[IHN 产品文档](https://cloud.tencent.com/document/product/1779/110321) · [星脉 2.0](https://developer.cloud.tencent.com/article/2433459) |
| 字节跳动 | MegaScale 给出 12,288 GPU、175B、55.2% MFU 的训练基准。火山引擎另行公开 veRoCE 的多路径、选择重传与拥塞控制设计 | 两条为独立披露：既未说明 12,288 卡实验是否采用 veRoCE，也未公布十万卡 veRoCE 单作业。[MegaScale](https://www.usenix.org/conference/nsdi24/presentation/jiang-ziheng) · [火山引擎 veRoCE 原文](https://volc-developer.tos-cn-beijing.volces.com/course/1765958096125_beb86bae351fa165dba84add1c01d92a.pdf) |
| 百度昆仑芯 / 中科曙光 | 百度披露 P800 3.2 万卡点亮并规模化使用，十万卡是交付能力。曙光披露郑州上线十万卡级资源池，网络为 scaleFabric 类 IB 原生 RDMA | 分别属国产加速卡和资源池方案，与十万 GPU 两层 RoCE 及单作业规模不在同一统计维度。[百度 3.2 万卡](https://cloud.baidu.com/news/news_312c7a72-b32c-4b45-a3fb-da21e99562fc) · [百度交付口径](https://cloud.baidu.com/news/news_49a6cfa4-2785-4d74-b564-bfba65c16647) · [曙光半年报](https://static.cninfo.com.cn/finalpage/2026-08-26/1225507613.PDF) |

协议同样要按项目看。微软另一座 Azure GB300 集群在柜外用的是 [800G Quantum-X800 InfiniBand 全胖树](https://azure.microsoft.com/en-us/blog/microsoft-azure-delivers-the-first-large-scale-cluster-with-nvidia-gb300-nvl72-for-openai-workloads/)。AWS [Rainier 的 50 万+](https://ir.aboutamazon.com/news-release/news-release-details/2026/Amazon-com-Announces-Fourth-Quarter-Results/default.aspx)跑在 Trainium2 上，Google [Ironwood](https://cloud.google.com/blog/products/compute/inside-the-Ironwood-tpu-codesigned-ai-stack) 用 TPU ICI 加光路交换互联多个 cube——它们提供很好的系统思路对照，归类时放在 GPU RoCE 样本之外。

这批案例对两层设计最值钱的启发是故障粒度。MRC 在 50K 卡作业里遇到 leaf 侧光模块闪断，作业吞吐短时跌约 25%，没有触发重启；但论文指出，一旦故障发生在 NIC 端共用的光模块上、四条子链同时掉落，QP 依然可能挂掉。四条 plane 底下未必是四个独立光模块。传统 RoCE 逐流 ECMP、Spectrum-X NIC 的 PLB、MRC 逐包多路径和 NCCL PXN 也是四码事：PXN 借本地 GPU 转发到同轨 NIC，并在合适条件下做消息聚合，跨平面调度和重传由各自机制负责。我的取舍很明确：同园区大范围 EP 用 Fairwater 式浅网去验证；跨楼、跨站点就按 Meta/HPN 先切好模型副本和高频域，再用实测边界流量给北向定速，别按资产比例给每栋楼配同一个超售比。

## 五、光纤距离、拥塞控制与反压必须联动设计

按典型的同园区场景假设距离（与 xAI 现场实测尺寸无关）：5 个机房区各放 10 个 cell，leaf/汇聚就近摆，连续 64 个 tray 端点跨相邻数柜，计算柜内无需塞进交换机。A/B 两套走独立的铜缆/光配线与配电。每张 plane 的核心按 `j` 拆成 4 个物理配线/电力域（每域 8 个 `j`），另一张 plane 避开这些故障域。

核算必须用实际布放长度，而非平面图上的直线。几米内上配对验证过的短距 DAC/AEC；leaf 到邻近汇聚优先 ≤500 m 的 DR 类；跨楼到 core 选 2 km FR 类或明确的长距方案。外观几乎一样的 800G 单口模块和 2×400G 双链模块，对端 lane、调制、FEC、介质与 DOM 必须逐项对齐。[NVIDIA 光连接选型](https://www.nvidia.com/en-us/networking/interconnect/)和[ConnectX-8 认证链路](https://networking-docs.nvidia.com/connectx8fwrn/40.51.1002/validated-and-supported-cables-and-switches)提供了部件起点，落地还要逐链测插损、回损、连接器/熔接、FEC 门限和余量。供电是另一道硬门槛：按 [Supermicro GB300 单柜 132–140 kW](https://www.supermicro.com/datasheet/datasheet_SuperCluster_GB300_NVL72.pdf) 估算，5,556 台计算柜本身就要 733–778 MW，还没算网络、备用、CDU、PUE 和负载波动。

光在光纤里的单程传播延迟约 5 μs/km。单段 2 km 的传播 RTT 约 20 μs；800 Gb/s 下，光传播往返期间的在途数据约 2 MB/链路/方向，这就是基础反压裕量估算。PFC 门限得按单跳最坏有效响应时间算（含检测、发 pause、对侧反应、序列化、MTU 和内部管线），而不是把整条端到端 RTT 塞进单个口。32 条这样的长链光传播项就占掉约 64 MB，交换机共享 buffer 没法对每个口重复许诺，最终门限要以厂商核定为准。跨多公里又拿不到认可的 headroom 和 QoS 时，我会在 cell 或园区边界终结短域 PFC，跨区改走定额带宽的 DCI、经验证的可恢复拥塞控制和作业分层。哪怕 50 个 cell 都在同一区域，长距段也得单独立项；现场要是排不出 1:1 跨区光纤槽位和预算，33,792 台三层方案照图也落不了地。

### 跨站点版 BOM：按 Colossus II 的场景另算

跨站点设计不能靠在 50-cell 园区图上画一条跨城光纤糊弄过去。能落地的两站版本是这样：每站 25 个 cell、2,778 柜、200,016 卡，各自按前表 16,896 台建一套完整本地 RoCE（两站合计 33,792 台）。站点之间既不穿透同一优先级的 PFC，也不互相宣告 RoCE 端点前缀。常规作业完全跑在站内；确实要跨站协同的阶段，先在站内完成归约或分片，再把显式批量数据交给独立的长距端点（比如带背压、分片、校验和重试的 TCP 通道）。跨站 AllReduce 需要两端合并数据并确认 epoch，普通 NCCL RoCE QP 直接跨站接通跑不了。如果真要求 RDMA 级跨站传输，光层、封装、丢包重传和通信库都得单独验收。

DCI 规模给一个具体参考：两组不共管道、不共边界机房的路径组，每组 512 个 400G 客户侧通道。每站每组放 16 个边界单元，每个配 32×400G WAN 口和至少 12.8 Tb/s 本地汇聚接口（两站共 64 个边界单元）。对端路由和光传输按每组 204.8 Tb/s 客户侧线速验收：双组正常 409.6 Tb/s，任一组断掉剩 204.8 Tb/s。波分、光层线路速率和设备数依实际长度、放大段、光纤对与转发器核算，512 个客户口未必对应 512 对裸纤。如果要求单组断掉后仍维持 102.4 Tb/s 有效负载（占剩余线速 50%），按计量单位折算就是 128 个作业各每 4 秒单向发出 400 GB 压缩/分片数据（实际并发上限还得实测）。遇上同步冲击要错峰保序，入口、边界网关和接收端吞吐都要高出这个均值。一旦单个作业需要跨区大范围 EP 或更短同步窗，流量级就完全变了。这个两站版交付的是“站内完整 + 跨站定额带宽”，xAI 真实的跨站端口数和速率至今未公开。

### 5.1 五层控制机制，各管哪一段

| 机制 | 反馈对象与时间尺度 | 工程职责 | 边界 |
|---|---|---|---|
| 逐流 ECMP / Flowlet | 按 L3/L4 哈希，一条流（或 flowlet）锁在一条路径 | 保序、提供基础路径冗余，部署比逐包简洁 | 少数 elephant QP 容易哈希不均；flowlet 依赖可分隔空隙，长突发未必提供 |
| 交换机逐包自适应 / 端侧 plane 选择 | 出口队列、各 plane 可用性与拥塞状态 | 打散 ECMP 组内热点，主动绕开降速或故障 plane | 扩不大单个接收者的 NIC 带宽；要求乱序放置/重排，普通 RoCE RC 上盲喷包会适得其反 |
| ECN / CNP / 端侧速率 | IP CE 标记→接收 NIC 发 CNP→发送 NIC 对连接/QP 控速，至少吃一趟反馈延迟 | 压制持续拥塞，减少 PFC 触发并改善公平性；按实际算法与反馈带宽验收 | 流量全挤同一个目的出口时，选路变不出额外带宽；重传归传输层管 |
| PFC 逐跳反压 | 无损优先级 ingress headroom；802.1Q PFC 暂停对端对应优先级 | 短域吸收突发；XOFF 留够反应余量，XON 留滞回 | 停的是整端口+优先级，会波及同队列的无辜流、向上游传染甚至死锁，扛不住持续过载 |
| RC 可靠性、任务恢复 | PSN 顺序、重传/超时、QP 状态，再到 NCCL/作业层 | 区分瞬时丢包、链路切换、QP 重建、换卡和 checkpoint 恢复 | ECMP/BFD 收敛只说明路由恢复，旧 QP 和 collective 能否接着跑、是否回滚是另一层验收 |

RoCEv2 抓包路径是 Ethernet → IP DSCP/ECN → UDP 4791 → RDMA BTH（含 QPN、PSN）。PFC 帧本身不跨路由传播，但单个拥塞点会在每一跳借上游 ingress 逐级重新拉起 pause。[IANA](https://www.iana.org/assignments/service-names-port-numbers/service-names-port-numbers.xhtml?search=4791)、[DCQCN 论文](https://www.microsoft.com/en-us/research/publication/congestion-control-large-scale-rdma-deployments/)和 [Cumulus QoS/Headroom 文档](https://docs.nvidia.com/networking-ethernet-software/cumulus-linux/Layer-1-and-Switch-Ports/Quality-of-Service/)分别对应线协议、端侧控速和逐跳防溢出。实施时把 DSCP→内部 TC→PFC 优先级映射定死，跨 L3 与隧道保持 ECN 位一致；给 CNP 和控制流单独划一小块有保障的队列，别让控速反馈和被停住的大流堵死在一起。PFC watchdog 的触发、恢复与丢弃行为随 NOS/SKU 变化，靠连锁停顿与恢复注入去测，别盲抄一个通用毫秒数。向上再向下的路由规则能收窄环路风险，但真实的队列依赖图还是由共享缓冲、重路由和优先级映射共同决定。

三套生态各自成体系，分开验证、别混着开：（1）传统 RoCEv2 靠 ECMP、按 QP 多流、ECN/DCQCN 和验证过的短域 PFC；（2）Spectrum-X 的逐包自适应、端侧直接放置与拥塞控制属于配套栈，锁定软件版本对照测；（3）[UET](https://ultraethernet.org/wp-content/uploads/sites/20/2026/01/UE-Specification-1.0.2-1.pdf)、[OpenAI MRC](https://arxiv.org/html/2605.04333v1) 和 Meta DSF/NSF 各有包格式、排序和端/交换侧机制，只作架构对照。Meta 在 [SIGCOMM 生产研究](https://engineering.fb.com/wp-content/uploads/2024/08/sigcomm24-final246.pdf)里撤掉了 DCQCN，前提是它自己采用了接收端发起的集合通信加交换机深缓存——放到通用 40 万卡 all-to-all 网络上照关拥控肯定要出事。

### 5.2 三类真实流量，决定北向要不要买满

1. **向量化 AllReduce / ReduceScatter / AllGather**：把 TP/CP 中高频、大 payload、强同步路径尽量收进 NVL72 或近域。做法是在 NVL 内先 reduce-scatter，再用对齐 rail 走跨域 DP，最后域内 all-gather。哪些字节真出了 cell，看 rank 日志最准。Ring 里每 rank 约发 `2(P−1)S/P` 字节（S 为每 rank 单向输入大小），只有其中一部分穿过 cell。跨楼桶要做 stagger/pacing，避免多个作业同一时刻把大桶对齐发射。
2. **MoE Dispatch/Combine**：按层 × step × 源/目的采集真实物理字节数，把量化元信息、padding 和路由不均全部算上。取一个对称算例：隐藏维 4096、BF16、Top-8、每卡 50,000 输入 token/s，10% 专家命中跨 cell，dispatch+combine 平均外发 `2×8192×8×0.1×50000 = 6.55 GB/s/卡`；一旦跨 cell 比例拉到 50%，就跳到 32.77 GB/s，直接撞破 4:1 共享下约 25 GB/s/卡的名义预算（这还只是 activation 复制，没算并发 CP/DP 和热点）。小 batch/LL 盯 p99 与实际完成 token；大 batch/HT 盯每卡端口与跨 cell 切面。如果分层去重做到每目的域只发一份，就按 distinct destination 和真实二次转发计账，别拿 Top-K 直接硬乘。
3. **单目的 rank 的 incast**：8 个 400G 发送端同时往一个 400G 接口灌 10 μs，哪怕整个 Clos 全空，完全撞齐时出口照样堆起 `(8−1)×50 GB/s×10 μs = 3.5 MB` 的超额队列。这只能靠调度/credit、收端协调、队列深度和 ECN 处理；加 spine、把 ECMP 打更散或把 PFC 调更猛，都改不了 8:1 的出口容量不等式。

量化超售判据很简单：从 trace 抓每 cell、分上下行、分 rail-plane 的 P99 峰窗 offered load，窗口至少覆盖一个完整通信阶段和会重叠的后台流量。如果把 4:1 北向压在 70% 的运营保护线（示例阈值，实际值按系统调），8 张 fabric 合计每 cell 约有 1.147 Pb/s 可调度，按最满的 8,064 卡折算单向均摊 17.8 GB/s/卡，且每张 rail-plane 得各自达标。一旦越线，先调 EP/CP/副本映射；还不够再升 2:1（每汇聚 16 个北向口，共 614,400 根 800G 交换间链路）或直接上 1:1。Meta [Prometheus 工程说明](https://engineering.fb.com/2026/02/09/data-center-engineering/building-prometheus-how-backend-aggregation-enables-gigawatt-scale-ai-clusters/)里典型的 4.5:1 建立在它自己的分层和流量配比上，值得借鉴的是测算方法，具体比值不能直接抄到 Colossus。

## 六、PXN 用在哪里，什么时候别开

PXN（PCI × NVLink）是 NCCL 的发送路径优化，独立于 RoCE 协议和 plane 负载均衡之外。拓扑理想时直接走 G0→本地 NIC0→同 rail 对端；走 PXN 则是 G0→本地 NVLink 上的 G3→靠近 G3 的 NIC3→匹配 rail→远端，绕开了主机 DRAM 中转。满足规则时 NCCL 还能把多张本地 GPU 的消息聚到代理侧再发，少走外部跨轨链路或合并小消息。[NVIDIA NCCL 原理](https://developer.nvidia.com/blog/doubling-all2all-performance-with-nvidia-collective-communication-library-2-12/)介绍了这套路径。

- **先建直连基线**：rail 对齐的 DP ring/tree 先测直连，没必要因为集群有 40 万卡就每轮强开 PXN。只有确实能砍掉外部跨轨、绕开慢 PCIe 根复杂路径或换来聚合收益时才切换。代理搬运会吃掉额外 NVLink/HBM 带宽和 GPU copy/SM 资源，尤其在 NVLink 同时跑 TP 和专家转发时要把账算全。
- **任意位次 all-to-all 得靠显式代理或分层**：PXN 是候选路径之一，但任意跨 rail 原生 QP 以及整柜 NVL72 跨 tray 调用任意 NIC 的能力都得先查证。逐项核对进程/节点视野、GPU/NIC 距离、NVLink 可达性、库/插件路径和路由前缀。DeepEP、NCCL-EP/GIN 这类设备发起或分层方案要按各自后端单测，传统 NCCL 的结果推不过去。
- **三个参数分开控，别混用**：在固定版本、通信组、注册方式、缓冲和 rank 映射下，对比默认与 `NCCL_PXN_DISABLE=1`；`NCCL_CROSS_NIC` 管 ring/tree 的跨 NIC 策略，`NCCL_IB_QPS_PER_CONNECTION` 测 ECMP 熵。多 QP 按 1/2/4/8 分档扫一遍。举个直觉数字：单台交换机 32 条候选路径、理想独立均匀哈希下，8 个和 32 个并发 QP 平均只撞中约 7.18 和 20.41 条路径，撞中的各路径负载还不一定均匀。同时盯 NIC 的 QP/CQ 容量、消息分割和 p99，千万别给 100K tray 预建全互联 QP。公开的 [NCCL 参数](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/env.html)与[用户缓冲注册约束](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/usage/bufferreg.html)写明普通网络用户缓冲注册和 PXN 路径不兼容（PXN 中转路径本身仍可走 GDR）。跑之前先确认加载的 transport、peer GID 和 GPU/NIC/plane 活跃计数。
- **分清容灾边界**：plane A 单个口坏了，同 NIC 的 plane B 还能接着扛；整张 NIC 或共用光模块坏了，两条子链会一起掉。旧 QP 透明迁移、改走邻卡 NIC 建新连接、重建通信组、整作业 checkpoint 恢复是四个不同等级的能力，别用一句“PXN 能容灾”打包过去。

## 七、故障要算到具体设备和作业，才算可行

| 单次故障 | 三层 40 万主方案剩余理想容量 | 必须验证的后果 |
|---|---|---|
| leaf→agg 断一根 800G | 该 leaf/rail-plane 上联 32→31（−3.125%） | 活跃流有无长尾，BGP 撤销与硬件重分布是否同向收敛 |
| 断一台 agg | 该 cell/rail-plane 所有 leaf 上联 32→31，北向掉 32 根，cell 切面 −3.125% | 本 cell 部分源流是否扎堆到单剩余路径；严禁借其他 cell 回绕 |
| 断一台 core | 每 cell 该 rail-plane 少 1/1,024 北向线（−0.098%），但对应 agg 上联少 1/32 | 全域流迁移可能放大远超 0.098% 的尾延迟；紧盯最差 agg 和端点 |
| 断一个 core 机房/配电域 | 指定 plane 内按布局每组掉 8/32 core（北向 −25%），另一 plane 物理独立 | 仅在两 plane 能按残余速率均衡时才接近合并 −12.5%；同域 ACC/冷却关联另算 |
| 断一台 leaf 或一条 400G 子链 | 最多影响 64 个端点，单 GPU 同 NIC 另一平面还剩 400G | 旧 QP 能否存活取决于栈；全场均值不到 1% 会掩盖单端点直接折半 |
| NIC 双子口共因坏 / 柜级断电 / 整 cell 不可用 | 单 GPU 该 HCA 可能归零 / 整柜 72 卡下线 / 最多 8,064 卡下线 | 属端点失联，靠作业网格换 spare、重建或恢复，路由本身救不回来 |

1:1 主方案在满端点接入下，掉第一根上联就不再是 1:1。如果关键业务要求单损仍不降速，就把受影响 leaf 的下联压到最多 62 个 400G 端点（并实测重流量分布），或者直接堆物理容量/真冗余。2×400G 双平面丢掉一边后速率低于 800G；常态下单卡就要吃超 400G 的作业，单平面保护兑现不了故障后满速。把供电、线道和核心组打散，记清 SRLG（共因失效组），才能把“设备层还有路”升级成作业层的降级 SLA。

## 八、交给集成团队前的验收清单

| 关卡 | 执行办法 | 合格证据 |
|---|---|---|
| 物理与端口验收 | 导出 rack/tray/NIC/plane→leaf 笼位/子口→agg→core 拓扑；逐项验 fiber lane、距离、插损、极性、FEC 和光模块温度 | 端到端 LLDP/DOM 与设计一致，误码与丢包在约定门限内；降速和高纠错能自动派修 |
| 阶梯实测 | 4–16 台→一组 leaf→单 cell（近 8K）→两 cell→首个多机房块→全站；每阶段先跑隔离双向线速，再跑匹配负载 | 400/800G 各方向有效 payload、延迟分位数、最差端点与完整 TCP/BGP/PFC 计数，保留站内单平面与跨域差异 |
| 流量与真实训练 | 小包 RDMA RR、大包单流/多 QP、等负载 bisection、拥塞接收者、AllReduce/AllGather/EP routing replay，再接训推长跑混载 | 逐流公平性、队列深度/PFC 活动时长、ECN/CNP/retransmit、乱序与重发、各 rank 关键路径和整步 P95/P99；明确 algBW、busBW 及端口方向的分母 |
| 容灾与控制面 | 在 collective 进行时注入断单链、慢链、FEC 灰化、整交换机、同光缆组、核心区、plane、NIC 和整柜故障 | 分层记录检测→路径切换→QP/communicator→首个有用训练步→追平断点；把不中断降速与恢复类故障分开判定 |
| 编排和寿命 | 调度器感知 NVLink 域、rail、cell、楼和电力；优先选同构卡与最少跨域 rank 映射；分 plane/cell 滚动升级 | 可追溯的分阶段回退方案、长跑吞吐、有效训练步比率、停机恢复时间和持久化故障域；按角色配好可复建备件 |

验收标准应该写成“指定 workload 和调度策略、指定坏件集合、最差 rank 表现和好步率”，而不是一句“交换机全部跑满线速”。这套参考拓扑在纸面和端口账本上已经闭环；真要签字交付，还得在目标 NIC/NOS、光学器件和供配电环境下跑完硬件与作业验收。以后碰到招标书只写“装机 40 万张”，直接追问四个问题就够了：**最大单作业多少卡、跨几个 cell、跨区切面多少、丢掉一条 plane 后还承诺什么？** 这四个答案，比争论两层还是三层有用得多。
