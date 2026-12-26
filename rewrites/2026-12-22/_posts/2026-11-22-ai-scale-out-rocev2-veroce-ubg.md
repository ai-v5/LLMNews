---
title: "AI 集群 Scale-out 深度拆解：RoCEv2、veRoCE 与 UBG 的传包、控流与恢复"
date: 2026-11-22T14:18:32+08:00
summary: "从一条 9001 字节 RDMA Write 算清线上开销，拆解 RoCEv2、字节 veRoCE 和华为 UBG 的包头、流控、多路径与故障恢复，并给出同预算集群验收方法。"
last_modified_at: "2026-12-22"
section: explainer
label: "AI 集群互联"
tags: [Scale-out, RoCEv2, veRoCE, UBG, RDMA, AI集群]
demo: false
sources:
  - title: "IBTA InfiniBand Architecture Specification"
    url: "https://infinibandta.org/ibta-specification/"
  - title: "火山引擎 veRoCE 协议原文"
    url: "https://volc-developer.tos-cn-beijing.volces.com/course/1765958096125_beb86bae351fa165dba84add1c01d92a.pdf"
  - title: "华为 UBG / SF9300 发布"
    url: "https://www.huawei.com/cn/news/2026/9/hc-ai-infra-aiwan-campus"
  - title: "IANA 端口登记"
    url: "https://www.iana.org/assignments/service-names-port-numbers?search=479"
---

同样是 800G，单流 RDMA 能贴着线速跑，一上 MoE All-to-All 就在交换机里排队，甚至闪断一条链路就能拖住整个训练步。端口速率只决定发得有多快；真正决定集群效率的是另外三个问题：**包在多条路上怎么分，丢一包要补多少，哪一层负责让在途 collective 接着跑。**

RoCEv2 是标准化线协议，也是多厂商采购的基线。字节跳动 veRoCE 在端侧打开乱序接收、选择重传和按路径控速，能复用部分以太网底座，但需要端侧网卡与协议栈配合改动。华为 UBG 面向跨超节点的原生 UB 端点和高扇出专用交换机，公开资料覆盖了软件接入、产品定位与若干厂商指标，SF9300 的线上位图与重传状态机尚未公开。三者落在不同层级，靠一张“最大卡数”表分不出高下。

## 1. 分清三个层次：卡间总线、后端网络与上层接口

训练后端 Scale-out 承载跨超节点的 DP 梯度归约、EP token dispatch/combine 和 CP 的 KV/状态交换，也可能跑 PD 分离的 KV 搬运和 RL 权重刷新。Scale-up 域追求高带宽、低延迟和紧耦合；一旦跨出这个边界，多跳、跨故障域、拥塞和带宽割都会浮现。把 EP 留在域内、只让 DP 跨域跑通的做法，验证的也是这种切分下的表现。生产里通常把日志、数据、checkpoint 等前端流量与后端集合通信分面，Meta 就在公开的训练案例里拆分了前后端，并在 AI Zone 内与跨 Zone 采用不同容量假设。[Meta SIGCOMM 2024](https://engineering.fb.com/wp-content/uploads/2024/08/sigcomm24-final246.pdf)

| 比较对象 | 实际是什么 | 两端和交换机怎么配 | 公开与落地条件 |
|---|---|---|---|
| RoCEv2 | IB transport over UDP/IP，通常跑在 L3 Ethernet Clos | RoCE RNIC/SuperNIC + 以太网交换机；PFC、ECN、队列和路径选择需协同配置 | 线协议公开可核；包级喷洒、端侧重排和选择重传依芯片与设备实现 |
| 字节 veRoCE | verbs 兼容、线协议不同的 RDMA transport | 两端均须支持并协商对应 profile；源端散列走标准 ECMP，交换侧喷洒与裁剪另需硬件支持 | 有公开技术 PDF；具体卡 SKU、profile、量产部署及跨厂互通需逐项核对 |
| 华为 UBG | Unified Bus Gateway，跨超节点的原生 URMA 路径与配套交换 | NPU 原生端点（EID）、配套软件栈及 SF9300 同类设备，走专属接入而非普通 RoCE RNIC | 公开了 CANN 接口、开源补丁与产品公告；产品级 wire spec 与第三方复现实测尚未披露 |

veRoCE 与华为云 EFI 的 [vRoCE](https://support.huaweicloud.com/usermanual-ecs/ecs_03_4503.html) 无关，也不同于交换机里的 VOQ。VOQ 在输入端按目标出口等维度分队列，用于缓解队首阻塞，属于调度机制，而非端点线协议。[Cisco VOQ 说明](https://www.cisco.com/c/en/us/solutions/collateral/silicon-one/silicon-one-wp.html)

## 2. RoCEv2：拆解一条 9001 B 的 RDMA Write

应用向 SQ 投递 Work Request，NIC 按 QP 上下文发 SEND、WRITE、READ 或 atomic。WRITE 由发送端携带远端地址和 rkey；SEND 需要接收端先准备好 receive WQE；READ 先发请求再收响应数据。连接型 RC 的可靠性靠两端 RDMA transport 自己兜住，UDP 只管尽力转发。RoCEv1 走二层 Ethernet 封装（EtherType 0x8915）；RoCEv2 跑在 IP/UDP 上，目的端口 4791，通常靠变化源端口制造 ECMP 熵。[IBTA 规范](https://infinibandta.org/ibta-specification/) · [IANA 登记](https://www.iana.org/assignments/service-names-port-numbers?search=479)

```text
Ethernet [可选 VLAN] | IPv4/IPv6 | UDP | BTH | 依 opcode 的扩展头
                     | RDMA 数据 | Pad | ICRC | Ethernet FCS
```

BTH 占 12 B，包含 opcode、pad 计数以及各 24 bit 的目的 QPN 和 PSN。RETH 占 16 B，带 8 B 远端 VA、4 B rkey 和 4 B 消息总长，只在首包出现。ACK 里的 AETH 占 4 B，报告 syndrome 与 MSN。以下按 RC WRITE（无 immediate）、无选项 IPv4、无 VLAN、RDMA path MTU 4096 B 计算。加上包头后，IP MTU 至少要配到 4156 B——4096 B 只是 RDMA 负载上限。[Microchip RoCE IP 指南](https://ww1.microchip.com/downloads/aemDocuments/documents/FPGA/ProductDocuments/UserGuides/ip_cores/directcores/roce_ug.pdf) · [Linux RXE opcode 表](https://github.com/torvalds/linux/blob/master/drivers/infiniband/sw/rxe/rxe_opcode.c)

| 包 | opcode / PSN | 负载 + pad | IP 总长 | Ethernet 帧含 FCS | 线时等价字节 |
|---|---|---:|---:|---:|---:|
| First | 0x06 / s | 4096 + 0 | 4156 | 4174 | 4194 |
| Middle | 0x07 / s+1 | 4096 + 0 | 4140 | 4158 | 4178 |
| Last | 0x08 / s+2 | 809 + 3 | 856 | 874 | 894 |

基础开销是 Ethernet 14 + IPv4 20 + UDP 8 + BTH 12 + ICRC 4 + FCS 4 = 62 B，首包再加 16 B RETH；每帧线时另算 8 B 前导码/SFD 与 12 B IFG。正向序列化效率为 **9001 / 9266 = 97.14%**，乘以 400GbE 的十进制 50 GB/s，理想单向上界约 48.57 GB/s。实际可用吞吐还要扣除 PHY/FEC、拥塞、重传、PCIe/DMA、反向 ACK 和其他并发流。一个典型的累计 ACK（0x11 + AETH）约 66 B 帧长、86 B 线时，按接收端聚合策略回传。

**两个 CRC 各管一段。** Ethernet FCS 做逐跳链路校验；ICRC 覆盖归一化的 IP/UDP/BTH、扩展头、负载和 pad，跳过 Ethernet/VLAN/FCS 与 ICRC 本身。TTL 和 ECN 所在的 IP 字段按规范掩码处理，路由转发和 ECN 改标都能正常通过校验；源/目的 IP 和 UDP 端口不在掩码内。ICRC 只做完整性校验，安全认证由上层另行负责。[Linux RXE ICRC 实现](https://github.com/torvalds/linux/blob/master/drivers/infiniband/sw/rxe/rxe_icrc.c)

**收到 ACK 只管到对端网卡。** 普通 WRITE 不会在远端产生 receive CQE。需要通知远端消费时，要改用 `WRITE_WITH_IMM` 等带通知操作并提前挂好 receive WQE，再配合 GPUDirect 内存可见性与 CUDA 同步确认数据落位可算。[GPUDirect RDMA 指南：内存顺序](https://docs.nvidia.com/cuda/gpudirect-rdma/)

## 3. 四个控制环：流控、拥塞、可靠传输与路由

| 控制环 | 感知 / 反馈 | 动作与工程代价 |
|---|---|---|
| PFC | 相邻设备队列压力 → 802.1Qbb 按优先级 PAUSE | 暂停上游该优先级，粒度粗到整条优先级而非单流。headroom 按线速、传播、反馈延迟和最大帧留足；拥塞会波及同优先级流量，依赖成环会锁死 pause，必须配好并实测 watchdog 与降级策略 |
| ECN/CNP | 交换机给 ECN 包标 CE → 接收 NIC 发 CNP | 发送 NIC 降速，常见实现是 DCQCN（规范之外也有其他算法）。阈值偏慢或回路滞后会撞上 PFC 与丢包，调得过激又会把吞吐压低 |
| RC 可靠性 | PSN、ACK/NAK、重试与超时 | 基础实现如 RXE 遇序列缺口就丢弃后续乱序包并回 sequence NAK，触发从缺口重发一串；增强实现可以不同。ACK/NAK 丢失或拥堵会退化到更慢的超时定时器 |
| ECMP / 自适应路由 | 五元组、QP 熵、队列与链路状态 | 只管包走哪条路。静态 ECMP 稳定但大流容易撞哈希；flowlet 依赖包间空隙；包级分流均衡度高，却会抬高乱序和接收状态开销 |

[PFC 说明](https://networking-docs.nvidia.com/doca/sdk/flow-control) · [RoCEv2 ECN/CNP](https://enterprise-support.nvidia.com/s/article/understanding-rocev2-congestion-management) · [DCQCN 原论文](https://conferences.sigcomm.org/sigcomm/2015/pdf/papers/p523.pdf) · [RXE 相应实现](https://github.com/torvalds/linux/blob/master/drivers/infiniband/sw/rxe/rxe_resp.c)

预算缓冲先算端口 BDP：800 Gb/s 单向 100 GB/s，假设闭环反馈耗时 **20 µs**，发送端在收到信号前还能再灌入约 2 MB。算 PFC headroom 时要改用逐跳时延，并加上多入一出的聚合突发。64 个 rank 同时往热点 expert 打流时，平均带宽往往纹丝不动，决定尾延迟的是热点出口突发量、环路响应速度和排队时长。Meta 的公开实践证明加 QP、扩 ECMP 哈希和做流量工程确有收益，同时过激的 ECN 会拖累部分 collective。PFC 该开该关，还是得看实测的噪声、负载和缓冲余量。

## 4. veRoCE：容忍乱序，只重传缺口

本节依据 [火山引擎协议 PDF §3、§5、§7–8](https://volc-developer.tos-cn-beijing.volces.com/course/1765958096125_beb86bae351fa165dba84add1c01d92a.pdf)。2025 年 12 月的 v2.0.4 PDF 将 4794 写为候选；[IANA 2026-03-06 登记](https://www.iana.org/assignments/service-names-port-numbers?search=479)正式分配了 UDP **4794**。按 §9，建连的 REQ/REP/RTU 仍走 RoCEv2 的 4791 端口，通过原 CM Vendor ID 字段协商：成功则数据与确认切到 4794，失败则回退 RoCEv2。这属于 IANA 端口登记（独立于 IETF/IBTA 标准），端点网卡仍需硬件支持新包头。

- **包头改造。** 保留 Ethernet/IP/UDP 与 BTH 主框架，重定义或扩展部分标记、opcode 和扩展头。§3 里 MSNETH（消息序号）、POETH（消息内包序位，供接收端定位）和 RQETH（接收队列匹配时的接收侧消息序）各占 4 B。SACKETH 占 20 B，含 24 bit 起始 PSN、8 bit 有效位长和 128 bit 位图，专报待补包，与累计完成确认分开。每方向为请求类包与 READ response/AtomicAck 维护各自独立的 24 bit PSN 空间。具体头部随 opcode/profile 变化：§5.4.1.3 的直接放置 WRITE 在**每个包**里都带指向目标子区间的 RETH（标准 RoCE 只在 First/Only 携带）。多付的字节换来一个硬收益——First 包晚到或丢失时，后续分片依然可以直接落位。
- **边收边补。** 若 s 和 s+2 已到、s+1 缺席，接收端记下空洞并直接落位 s+2，省得把包堵在交换机里等排齐。SACK 通知发送端单补 s+1，避免顺带重发后续已到包。晚到包起初和真丢包难以区分，为防快速重传误判，仍需要 Lazy SACK、合理窗口、去重和超时兜底。硬件实际的乱序重排窗口不受 128 bit SACK 位图约束，超窗的包可能被静默丢弃。套用前面 800G、20 µs 的估算，2 MB 在途量约等于 488 个 4 KiB 包；真实窗口大小还得看各路径速率差、到达偏斜、QP 数量和 NIC 缓存。
- **两种多路径控速。** 源 NIC 主动轮换 UDP 源端口时，标准 ECMP 就能把包散开，而且端点知道每个包走了哪条路，能做连接级或按路径控速。若改为交换机逐包喷洒、端点丢失路径身份，协议在此模式下只提供连接级控制。FCC 支持速率或窗口设计，RTT 探针、ECN/CNP 与 ACK 合并负责反馈和确认。
- **报文裁剪。** 拥塞时支持 trimming 的交换机会裁掉负载、留住包头并更新完整性字段，把标记送达接收端，再由接收端发 Drop NAK 指明具体 PSN。遇到断纤、路径黑洞、裁剪标记也丢或窗口耗尽，仍要靠超时、改道和上层恢复兜底。
- **完成语义。** §10.1 明确规定，DDP 的远端 WRITE/SEND 和本端 READ 不保证内存数据按包顺序可见；看见最后一个字节到达不代表写完，错误 CQE 也可能伴随着后续消息已经写入。消费端必须盯紧 CQE 并做设备同步；跨消息重叠写且依赖顺序时，显式上 fence。
- **按 profile 验收硬件。** P0 是 RoCEv2 基线；P1 的 veRoCE 必选集中在 WRITE 及相关操作；P2 加强选择确认/重传、DDP、多路径、按路径控速和裁剪端点；P3 扩至 READ/SEND/atomic、共享接收队列和 UD。查硬件要落到固件、驱动/provider、GPU/NPU Direct DMA、各 opcode、PFC、交换机负载均衡/裁剪和失败回退，别把最高 profile 的能力默认套给所有 NIC。一个 [xsc 驱动上游邮件](https://lists.openwall.net/netdev/2026/11/04/494)给出了若干 QP 模式的实现线索，当前仍停在邮件讨论阶段。

[火山引擎官方资料入口](https://developer.volcengine.com/resource/7584346532149723178)与[发布解读](https://developer.volcengine.com/articles/7641550136838520868)披露其内部场景下训练 +11.2%、All-to-All +48.4%，2% 丢包下仍跑出 95.7% 网卡带宽。三组指标各用自家基准；若要跟 UBG 对标或判断故障时作业能否免重启，还得补齐拓扑、流量模型、随机/突发丢包分布、运行方差和尾延迟。

## 5. UBG：先看清数据面，再谈百万卡

华为 [HC 2026 计算架构发布](https://www.huawei.com/cn/news/2026/9/hc-lingqu-agent-ai)区分了柜内/跨柜 UB 与跨超节点 UBG。[CANN HIXL 补丁](https://gitcode.com/cann/hixl/pull/612)点明了 **Unified Bus Gateway**、A5 原生 URMA 端点和 EID；官方 [HIXL 手册](https://www.hiascend.com/doc_center/source/en/CANNCommunityEdition/910/commlib/hixlug/llmcrv2_42_25.html)给出 `protocol: ubg`、设备侧 placement 及 128 bit 十六进制 comm ID 样例，旁列 UBoE 与 RoCE 样例。后续 [HIXL 改名记录](https://gitcode.com/cann/hixl/pull/818)把外部选项改成 `ub_rtp`，hcomm 内部仍保留 UBG 命名，配置以实际安装版本为准。目前公开的是 API 形态和软件抽象——URMA 是访问模型，Jetty、TP 是端点抽象，线上字段宽度和报文格式另行定义。

- **区分 UBC、UBoE 与 UBG。** 超节点内用 UB/UBC 走 Scale-up；UBoE 把 UnifiedBus 跑在以太网上，华为 [2025 官方说明](https://www.huawei.com/en/news/2025/9/hc-xu-keynote-speech)提到可复用现有以太网交换机；UBG 是跨超节点方案，CANN 里也对应 `UB_RTP/UBG` 路径。[UB-Mesh](https://arxiv.org/abs/2503.20377)讲的是层次化拓扑设计，与交换机端口图或报文格式无关。一套 [vLLM Ascend PD 异构配线](https://github.com/vllm-project/vllm-ascend/blob/main/docs/source/tutorials/features/pd_disaggregation_mooncake_multi_node.md)显示，同超节点默认走内部通路，跨域参数面按硬件在 UBG/UBoE/RoCE 间选型，各自成网。交换机双模式支持和端点配置约束也是两件事。[IANA 4792 的 IP Routable Unified Bus](https://www.iana.org/assignments/service-names-port-numbers?search=479) 登记则是独立条目，UBG 实际端口并未由此披露。
- **端口与出货。** [SF9300 发布](https://www.huawei.com/cn/news/2026/9/hc-ai-infra-aiwan-campus)点名配套昇腾 A5/A6，采用两级多平面架构；[数据中心网络发布](https://e.huawei.com/cn/news/2026/solutions/enterprise-network/xinghe-intelligent-data-center-network)在厂商对照下给出约 30% 组网投资优化和约 40% 端到端时延优化。官方宣传的至多 1024 radix 面向高扇出百万卡架构，要折算成单 ASIC 800G 端口数、全二分带宽或量产规模，仍需补齐硬件规格书。发布同页的 176×1.6T、约 280T 和 2 µs 属于**另一台跨柜 Scale-up 交换设备**；[CloudMatrix384 论文](https://arxiv.org/html/2506.12708v2#S3.SS2)记载的现网实装则是 UB Scale-up 加 RoCE Scale-out。
- **公开边界。** 公告提到了 LLR，称其可对瞬态链路闪断做微秒级无丢包恢复；NIC、ToR 或整平面故障仍需单独验证。[hcomm 实现记录](https://gitcode.com/cann/hcomm/pull/3968)露出了 QoS/Jetty 参数，但 credit 单位、ECN/PFC 等价机制、拥塞控制算法、乱序位图、重传窗口和计时器均未公开。可用于独立实现的 SF9300 位级包头、跨厂互通报告以及 2026 具体 SKU 的 wire specification 目前都在公开视线之外；早期 [UB 技术论文](https://www-file.huawei.com/admin/asset/v1/pro/view/6ca306adab0a4852bacffce25f5573ec.pdf)探讨的是架构级 EID 与拥塞机制。

## 6. 横向对照：Spectrum-X、UEC、IB 与 MRC/MetaRoCE

| 技术 | 可核实的增量 | 区别与前提 |
|---|---|---|
| NVIDIA Spectrum-X | Spectrum 交换机与 SuperNIC/端侧重排联动，实现包级自适应路由、拥塞管理与遥测 | 依赖软硬件配套，需同厂组合落地。[原厂架构](https://developer.nvidia.com/blog/optimize-large-scale-ai-workloads-with-nvidia-spectrum-x/) |
| UEC / UET | 当前公开规范 **1.1**；端到端支持喷洒、可调顺序语义和裁剪，1.1 补充本地 Scale-up profile 与 CSIG 等 | 走 UDP 4793，是独立于 RoCE 的传输协议；跨厂商全面互通仍在推进。[版本史](https://ultraethernet.org/specification-history/) · [1.1 发布](https://ultraethernet.org/ultra-ethernet-consortium-releases-specification-1-1-advancing-ai-and-hpc-networking/) |
| InfiniBand | 独立 fabric 与 RDMA 生态，按虚通道做逐跳流控，配自适应路由及部分网内集合通信 | 机制不同于以太网 PFC；SHARP 支持范围随交换机、软件和 collective 类型变化。[Quantum-X800](https://www.nvidia.com/en-us/networking/products/infiniband/quantum-x800/) |
| OCP MRC / MetaRoCE | 前者是公开多路径规范；后者是 Meta 设计的独立传输协议 | 两者各自成体系，均独立于 veRoCE 与通用 RoCE 开关。[OCP MRC 1.0](https://www.opencompute.org/documents/ocp-mrc-1-0-pdf) · [MetaRoCE](https://engineering.fb.com/2026/08/24/networking-traffic/metaroce-rdma-transport-ai-ethernet/) |

RoCEv2 的基本盘在多供应商采购、Linux/verbs 与诊断工具沉淀以及大规模生产经验。veRoCE 拿出了火山业务测试、协议全文、IANA 端口和第三方驱动线索，生态范围仍偏聚焦。UBG 押注 NPU 原生路径和大扇出算网一体，优势目前集中在昇腾生态内集成。判断开放性看三关：**公开 API、公开线协议、跨厂实测**，三关各自独立。

## 7. 故障恢复：从第一个坏包跟到训练步

把恢复过程拆成故障检测、流量改道、端侧修复和上层恢复四段。各段可能重叠，报告时既要看端到端耗时，也要拆开单段数据。

| 故障 | 由谁兜底 | 验收指标 |
|---|---|---|
| 误码 / 单链路短闪断 | PHY/FEC、链路级重放或端到端选择重传 | 单次失链波及的包数与重放字节、首笔正确完成耗时、尾延迟停顿 |
| 单 spine/uplink 掉线或链路降速 | ECMP/AR 或 NIC 路径重映射，剩余切面变窄 | 重映射后的**方向容量**、PFC 是否扩散、有无路径黑洞与长尾 |
| 端口 / 整 NIC / ToR / 平面失效 | 物理独立 rail，外加 NIC/驱动、内存注册、QP 与 CCL 协同 | 在途通信能否续跑，还是必须重建 communicator |
| rank、进程、NPU/主机故障，站点失效 | Elastic runtime、业务幂等、checkpoint 与重调度 | 丢掉多少步、重入组耗时与数据校验，属于网络层之上 |

验收恢复不能只盯 ACK 或端口灯。要报五个数：**故障后首笔校验正确的操作耗时**、幸存链路稳定回到 90% 基准吞吐的耗时、训练步 wall time 的 p95/p99/p99.9、abort/restart 比例以及计算结果校验。按实际设备与通信库版本测；[NCCL 文档](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/env.html#nccl-ib-timeout)里的 ACK timeout 定义为 4.096 µs × 2^timeout，那是本地定时器步长，与路径 RTT 无关。

## 8. 组网预算与验收：先算切面，再做对照

**先找最紧的割。** 一批通信的理论耗时下界至少是 `max(最大发送节点字节 / 单向发送容量, 最大接收节点字节 / 单向接收容量, 最忙方向 fabric cut 字节 / 该方向总容量)`。收发可以并行，必须分方向核对，免得用双工标称值掩盖单侧热点。比如一台 64×800G leaf 跑 32 下联 / 32 上联，上下各 3.2 TB/s 单向，刚好 1:1；改成 48 下联 / 16 上联就是 3:1，跨 leaf 均匀热点只分得到 1.6 TB/s，远吃不满每下联 100 GB/s。若 16 条上联断一条，切面缩到 1.5 TB/s，拥塞还常呈非线性分布。高 radix 能压低级数，但光模块、布线、独立供电、故障爆炸半径和备用余量也要一并算账。

**别把双向线速当成有效负载。** 一条 800GbE 全双工理论上是单向 **100 GB/s**、TX+RX **200 GB/s**。对称负载如果要每卡跑 **190 GB/s 双向有效负载**，方向完全均衡也得压到 95% 线速利用率；按前文 97.14% 包效率折算，双向应用数据理论顶峰约 194.3 GB/s，尚未扣掉重传和系统损耗。**300 GB/s 双向**物理上超出单条 800G 能力。多 NPU 共用 NIC 时，还得先核清注入拓扑、PCIe/片上通路和 rail 归属。

建议按下面五步做两组正交对照：

1. **同线速、同拓扑、同语义：** 固定每卡/每方向注入、网卡与 GPU/NPU 绑定、交换芯片与跳数、MTU、节点数、超售比、CCL 算法、协议版本、数据类型、路由分布和负载。厂商调优配置可以测，另列一栏同成本量产对照；无法跑进同一拓扑的方案显式标明变量差异。
2. **同整机组网预算：** 把 NIC、交换端口、光模块、布线、功耗和备用域全算进总账，对比相同训练或推理 SLO 下能支撑的规模。
3. **从小到大、从干净到脏：** 先跑单流/多流、定速 incast、乱序和长短流混跑，再上 EP 64/128/256/512 不等长 A2Av、CP ring、DP SR/AR 和 H-FSDP 参数预取，最后叠加 KV 搬运、RL refit 和后台流量。务必回放真实专家偏斜，留存每个 rank 的完成时间与偏斜分布。
4. **逐项拔冗余的实验室验收：** 同一故障时点、同一负载下，分别测短闪断、掉一路 spine、掉一个 host rail、掉 ToR 和掉 rank。采集重传、SACK、NAK、CNP、ECN 标记率、PFC pause 时长、队列峰值、端口速率与丢包、RNIC/NPU 重排窗口及 checkpoint/abort 计数。报告峰值和 p99，控制面、数据面、应用层分别签字。
5. **统一指标账本：** 每卡有用 bytes/s、交换口各方向线上 bytes/s、collective 完成时间 CCT、关键路径暴露的通信时长、step MFU、符合 SLO 且校验通过的好步数/小时。NCCL bus bandwidth 是 collective 归一化估算值，端口 TX+RX 须单独打点。可采用 [UEC Collective Benchmark 1.0](https://ultraethernet.org/wp-content/uploads/sites/20/2026/10/UEC-Performance-Spec-v1.0.pdf) 的 CCT 与方向化利用率口径，再另行补上并行 collectives、后台流量和故障场景。

我的选型顺序很直接：**重视跨厂采购与运维，就先拿 RoCEv2 打底；现网跑以太网、且大流哈希碰撞或偶发丢包拖高了尾延迟，就在现有预算下 A/B 测 veRoCE；主力是昇腾并打算把更多 EP/CP 拉出超节点，再拿 UBG 跟现有 RoCE/UBoE 跑同负载对照。** 最后签收只认一句话：哪类故障之后，还剩多少 rank，多久能按时完成下一次结果正确的 collective。

## 9. 从几台机器到 40 万卡：园区、光纤与交换层级

### 9.1 “40 万卡”指哪一层规模

美国公开案例里最接近“40 万”的是 **OpenAI/Oracle/Crusoe 的 Stargate Abilene**。媒体曾报道八栋建筑容量约 40 万颗 Blackwell；[Oracle 园区资料](https://www.oracle.com/data-centers/abilene/)确认八栋楼、占地 1,100 英亩、建筑面积约 400 万平方英尺；[Crusoe 一期公告](https://www.crusoe.ai/resources/newsroom/crusoe-announces-flagship-abilene-data-center-is-live)披露一期已在 OCI 上线，八栋完工后规划数十万卡接入集成网络；[OpenAI 2026 年 4 月披露](https://openai.com/index/building-the-compute-infrastructure-for-the-intelligence-age/)确认 GPT-5.5 在该站点的 GB200 上训练。阅读这类数字要拆开四层口径：**园区容量、已交付楼栋、已上线 GPU、单个作业实跑 GPU**。[媒体容量报道](https://www.theinformation.com/articles/pressure-rises-oracle-finish-openai-data-center)

| 美国案例 | 已披露的一手证据 | 未公开部分 |
|---|---|---|
| **Stargate Abilene，得州** | 8 栋园区、OCI/GB200 在线；OpenAI 确认部署 MRC 多路径传输，并公开了可达 13 万端点的分平面两层设计推导 | 40 万级最终线缆图、实际跨楼路由长度、每栋卡数、楼间切面、是否全域共享同一 Clos |
| **Prometheus，Meta** | 披露数十万卡；每栋最多 **20,736 GPU**，楼内多层 Ethernet；楼间另建多层 BAG，跨距 **2 km 到 100+ km**，区域间多 Pb/s；低延迟流量留在副本内，跨楼承载容忍度更高的副本间通信 | 各楼是否等规模、全 Pod 交换级数、固定每卡跨楼带宽、有无 40 万单作业 |
| **Fairwater，Microsoft** | [威斯康星设施设计](https://blogs.microsoft.com/blog/2025/09/18/inside-the-worlds-most-powerful-ai-datacenter/)规划三栋楼、两层机房结构及 Pod 内 800G 全胖树；[AI WAN](https://news.microsoft.com/source/features/ai/from-wisconsin-to-atlanta-microsoft-connects-datacenters-to-build-its-first-ai-superfactory/) 互联威斯康星与亚特兰大等站点；OpenAI 确认使用 MRC | 12 万英里是专用光纤网累计里程，楼间距与无阻塞拓扑需另看（两层机房指建筑结构，交换层级另计） |
| **Colossus II，xAI** | [SpaceX SEC 文件](https://www.sec.gov/Archives/edgar/data/1181412/000162828026042639/spaceexplorationtechnologi.htm)披露 Memphis / Southaven 跨州设施分批上线，先后各约 11 万 GB200 / GB300 | 是否并入同一同步作业；[初代 Colossus 的 Spectrum-X 规格](https://nvidianews.nvidia.com/news/spectrum-x-ethernet-networking-xai-colossus)仅对应初代集群 |

[Meta Prometheus 一手工程说明](https://engineering.fb.com/2026/10/19/data-center-engineering/inside-prometheus-meta-gigawatt-scale-supercluster/)把物理距离和网络分层讲得很透：楼内先用 DSF（交换侧子包多路径、VOQ、credit 和重排），等 NIC 支持乱序放置后再引入浅缓存 NSF（交换机自适应选路、端侧重排）。楼间另起深缓存 BAG，用 Arista 7800 / Broadcom Jericho3；[Meta 的 BAG 专文](https://engineering.fb.com/2026/02/09/data-center-engineering/building-prometheus-how-backend-aggregation-enables-gigawatt-scale-ai-clusters/)披露楼内 L2 到 BAG 典型超售 **4.5:1**，BAG 之间单独配比。机房内追低延迟，楼间追切面带宽、长距传输、故障域收敛与流量隔离，分开选型很自然。

### 9.2 端口账：三层、四层，还是分平面两层

这里说的“层”是拓扑层数。两层 leaf–spine 跨 leaf 经 **leaf → spine → leaf**（3 台交换机）；三层跨 Pod 通常过 5 台，四层跨大域过 7 台。以上单算 Scale-out Clos，不含节点内 NVLink/UB、管理网和前端业务网。

套一个规则化 folded Clos 模型：**每卡 1 个等速端点，交换机有效 radix 为 r=2h，除最顶层外上下各半端口，等速链路，无预留、无超售。** 端点上限分别是两层 **2h²**、三层 **2h³**、四层 **2h⁴**。两层下 spine 有 r 口连 r 台 leaf，每台 leaf 下接 h 个端点；三层把 leaf 和 aggregation 编成 r 个 Pod（每 Pod 有 h 台 leaf，各接 h 个端点），顶层 core 按组互联各 Pod。模型刻画的是端口割规模，线上均衡度仍取决于 ECMP 哈希或自适应选路。[Clos 构造参考](https://doi.org/10.1145/1402958.1402967)

| 条件 | 可复算的端点上限 | 工程含义 |
|---|---:|---|
| 4–16 台服务器，每台 8 卡 | 32–128 卡；单交换机接满或上两层 | 考虑冗余和布线，实际设备数常高于数学下限 |
| 64×800G，2 / 3 / 4 层 | 2,048 / 65,536 / 2,097,152 | 坚持每卡 800G 等速且 64 radix，规则化做到 40 万需 4 层或划分层次域 |
| 128×有效同速端口，3 层 | 524,288 | 若端口全跑 800G，单台交换机要做到 102.4 Tb/s，芯片、端口、光模块须同步匹配 |
| 512×100G，每 GPU 拆 8 个 100G 平面，2 层 | **131,072 GPU**，每平面覆盖同一批端点 | 总卡数是 131,072（每张卡分 8 条平面各自注入），按每平面 100G 端口计数 |
| 1024×100G 有效 radix，多平面 2 层 | 524,288（纯数学模型） | 落地需验证逻辑扇出、光口/lane 映射、跨楼光预算与失效隔离（推演示例，与 Abilene 实装无关） |

实际扩容按“填满机柜 → 填满 leaf 下联 → 给同组 spine 添 leaf”的节奏走。按每台 8 卡、每卡 1 口算，64 radix 的两层块可装 2,048 卡（256 台服务器）；再往上就把两层块编成 Pod，或拆多平面拉高有效 radix。机柜是顺手的物理边界，但电力、冷却、配线区和 rank 映射可以独立划分。

把第三行套给 40 万等速端点：128 radix 下满 Pod 4,096 端点，需要 98 个规则 Pod（最后一个部分填充）。常规布线不压 core，算下来是 6,250 台 leaf（各接 64 端点）、6,272 台 aggregation、4,096 台 core，合计 **16,618 台逻辑交换机**（不含备用、前端和管理网）。若用机箱或 ASIC 模块合设多台逻辑交换机，物理台数会变化；多卡共用外网口则会同时压缩端点数和单卡注入带宽。

[OpenAI 与合作者的 MRC/SRv6 论文](https://arxiv.org/html/2605.04333v1#S2)和[部署文章](https://openai.com/index/mrc-supercomputer-networking/)展示了已在现网跑通的思路：把 800G **总注入**拆成 8×100G 平面，51.2T 交换资源按 512 个 100G 有效端口算，每平面取 256 下联 × 512 leaf，不用四层也能破 10 万端点。MRC 把多路径喷洒、端侧乱序放置、选择重传和 SRv6 选路绑在一起，只要还有活路就绕开故障。8 个真正独立的等带宽平面掉一个，理想注入剩 **87.5%**，满载传输耗时至少变成 8/7（未扣恢复、拥塞和调度代价）；若多条光路共了同一张 NIC、管道、供电或固件域，就会相关失效。[论文 §5](https://arxiv.org/html/2605.04333v1#S5) 披露了一个 5 万卡匿名预训练集群：4×200G 光模块闪断期间吞吐跌约 25%，恢复后未重启作业；另有 7.5 万卡作业成功绕过 T1 故障，而同一 NIC 光模块全子链路同掉时仍可能打挂 QP。

### 9.3 从园区面积估距离和光纤时延

Abilene 的 1,100 英亩约 **4.45 km²**，等面积正方形边长约 **2.11 km**；400 万平方英尺总建面折合每栋平均 **4.65 万 m²**，按单层正方形算边长约 **216 m**。实际施工还要过桥架、配线架、地埋管道以及物理隔离的 A/B 路由，这里只拿面积框定数量级。

| 位置 | 规划演算的单程纤长 | 仅光纤单程传播 |
|---|---:|---:|
| 同一机房或相邻机房 | 100 / 500 m | 0.49 / 2.45 µs |
| 园区跨楼短/长场景 | 0.5 / 2 / 3 km | 2.45 / 9.8 / 14.7 µs |
| 跨园区或 Metro 敏感性 | 10 / 100 km | 49 / 490 µs |

单模光纤有效群折射率约 1.468，光传播约 **4.9 ns/m**（**4.9 µs/km**）；RTT 底线翻倍，再叠加交换、Retimer/FEC、NIC、排队与收发时延。[Corning 光纤规格](https://www.corning.com/media/worldwide/coc/documents/Fiber/PI1450_3-2015.pdf) 假设一条跨 Pod 三层路径由四段 100 m 和两段 500 m 组成，**总长 1.4 km**，单程光传播约 6.9 µs；预算应按实测路由算。机柜内走短铜缆或有源电缆，单模 DR/FR 示例分别支持 **500 m / 2 km**；更长距离要结合模块兼容、MPO/LC 接头损耗、波长和线路设备选型。Meta 在约 10 km 以上段上了 800G-ZR 相干光模块，更短的跨楼段按预算配常规光模块。[NVIDIA LinkX 光学规格](https://docs.nvidia.com/networking/display/400g100gpam4ovdev/Transceivers-and-Fiber-Details-100G-PAM4)

**拉长距离直接改变流控账本。** 800G 链路上若 ACK/反馈至少跑一个 RTT，单算 2 km 光程就有约 **1.96 MB** 在途量，100 km 则是 **98 MB**，加上交换排队还会更高。这组数字是端到端 BDP，用来定端侧窗口、重排缓存、丢包反馈和深缓存规模；逐跳 PFC headroom 仍按单跳延迟配置。

### 9.4 40 万卡怎么搭：先做快域，再做分层通信

按 40 万卡做设计目标，我更倾向按 **服务器/机柜 → 机房单元 → 楼内或邻楼训练域 → 园区/Metro 聚合**逐级拼装，再按负载决定哪些域必须无超售。预算推演可按 **8 栋 × 平均 5 万卡**算。若全上 NVL72，40 万/72 约 **5,556 个计算柜等价量**（每栋约 694 个，另配网络柜）；参考 Meta 公布的 GB300 **135 kW/柜**做量级敏感性估算，算力机柜功耗约 **750 MW**（另计网络、存储与设施损耗）。

跨楼带宽最容易估低：5 万端点 × 800G 是 **40 Pb/s 单向接入**。假设跨楼有效切面只有接入的 1/4，也需要 **10 Pb/s 单向**，折合 **12,500 条满速 800G 链路**；就算 1/8 也要 6,250 条。把 40 万端点全部加总，理论单向注入达 **320 Pb/s**；对切互发时单向二分至少 **160 Pb/s**。实际工程会靠分层归约、流量局部性、非均匀注入和超售缓解压力，并显式规划备用光路和相关故障隔离。

- **单一大同步训练作业：** 把 TP 和最高频的 EP 留在 NVLink/UB 或低延迟域内，长序列 CP 视 KV/状态交换量落位，跨域优先放更易聚合的 DP 或低频同步。DP 跨域依然要测通信量、重叠、压缩、局部聚合后的跨域次数和断路后的步尾延迟；大范围铺开的 EP All-to-All 缺少天然楼内归约，热点 expert 一旦跨楼就会最先打爆切面。
- **可调度算力池：** 每栋或每个园区独立跑多组作业，跨站链路负责副本分发、checkpoint 迁移、异步采样和权重搬运。这是实在的 40 万卡算力集群，只是定位与细粒度全同步互联系统不同。
- **验收追问五个数：** 最大一次成功同步作业的实跑 rank/GPU、各域每卡出入口单向好吞吐、最窄跨楼切面的可用带宽、实际 A/B 纤长与 RTT、失去最大一个域后作业能否续跑。供应方若只抛“总卡数、总光纤、两层、峰值”，这五道题都没交卷。评估以已披露拓扑为锚，未披露方案再用端口模型核算量级。
