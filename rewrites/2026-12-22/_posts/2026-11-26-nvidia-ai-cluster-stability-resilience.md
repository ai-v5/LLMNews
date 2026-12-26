---
layout: post
title: "万卡集群验收、慢卡定位与训练恢复：拆解 NVIDIA 31 分钟韧性演讲"
date: 2026-11-26T11:42:47+08:00
last_modified_at: "2026-12-22"
summary: "按时间轴复盘 NVIDIA China AI Infra Day 的训推集群韧性演讲：从 23:29 的验收单、kernel 到 NCCL 的排障链路，讲到三层重启，再把故障恢复拆成可落地的验收指标。"
section: explainer
label: "集群韧性"
tags: [NVIDIA, 集群验收, 分布式训练, RoCE, NCCL, 推理]
demo: false
sources:
  - title: "NVIDIA 英伟达：提高大规模训练和推理集群的稳定性和弹性（原视频）"
    url: "https://www.bilibili.com/video/BV1dT1xBkEKe/"
  - title: "Meta：The Llama 3 Herd of Models"
    url: "https://arxiv.org/html/2407.21783"
  - title: "DeepSeek-V3 技术报告：推理与部署"
    url: "https://arxiv.org/html/2412.19437#S3.SS4"
  - title: "NVIDIA Resiliency Extension"
    url: "https://github.com/NVIDIA/nvidia-resiliency-ext"
  - title: "NVIDIA NCCL Profiler 插件接口"
    url: "https://github.com/NVIDIA/nccl/blob/master/plugins/profiler/README.md"
  - title: "NVIDIA Dynamo Shadow Engine Recovery（后续案例，不在视频内）"
    url: "https://developer.nvidia.com/blog/restore-llm-inference-capacity-in-seconds-with-shadow-engine-recovery-in-nvidia-dynamo/"
---

这场 [NVIDIA 演讲《提高大规模训练和推理集群的稳定性和弹性》](https://www.bilibili.com/video/BV1dT1xBkEKe/)全长 31:25，最值得先看的一页在 [23:29](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=1409)。它给出的验收顺序非常干脆：**单机先过算力、PCIe、NCCL 和烧机；多机从小到大，先验通信，再跑 GPT 训练压应用层。** 今天做多平面 RoCE 集群也该这么干——机内和端口没到基线，跨万卡的平均带宽只会掩盖根因。

前半篇按时间轴复盘原片，后半篇把这套方法拆成工程验收闸门和量化指标。

## 一、原片时间轴复盘（31:25）

时间码按换页大致切分。演讲录制于 2025 年 10 月 24 日 China AI Infra Day，11 月 5 日发布于 B 站，讲者为 NVIDIA 解决方案架构师杨广楼。内容依据画面与清晰课件，关键数值已与一手论文和文档核对，软件版本与路线图反映 2025 年 10 月的状态。

### [00:00–05:04｜开场与 AI Factory 基础设施](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=0)

开场直奔主题：规模上去以后，集群还能不能稳、还能不能快。约 00:47 出现的 AI 工厂架构图自下而上铺开：供配电、液冷散热、机柜布局与走线，主机 CPU/内存/PCIe 与 GPU/NVSwitch/NVLink，再到东西向计算网、南北向服务网、存储和带外管理。三张网分工很明确：

- 东西向承载跨节点训练与推理通信，走面向 rail 优化的胖树，典型选择是 InfiniBand 或 RDMA；
- 南北向交给独立的 BlueField 智能网卡，负责存储、多租、卸载与隔离；
- 带外管理脱离业务进程独立运行，专门做监控和处置。

课件把数十万 GPU 描述为多组可扩展单元和网络结构拼出来的建设规模，重在说明设施分层，没有展开单个超大作业的拓扑或实测。

### [05:04–08:08｜大规模训练的两类痛点：停机和慢机](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=304)

模型从十亿参数长到万亿参数，机器数上去了，电源、CPU、GPU、内存、软件、网络、线缆处处都能打断训练。更隐蔽的是第二类故障——组件降级不直接报错，却把所有在线 rank 拖在同步屏障后面。再加上人工排查、拉起和回滚耗时，真正决定产出的指标是有效训练时间，光看跑起来时的 FLOPs 没用。

这里有处配图容易读错：课件把 GPT-175B 的并行示意（8 卡节点内 TP、6 节点 PP、64 组 DP）和 3,072 卡、502 PFLOPS 摆在了一起。查 [Megatron-LM 原论文](https://arxiv.org/abs/2104.04473)摘要就知道，502 PFLOP/s 对应的是万亿参数模型的训练迭代，阅读时要把两组信息拆开。

### [08:08–10:04｜PD 分离与大 EP 把推理也推成跨节点系统](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=488)

Prefill 和 Decode 分离部署后，可以落在同构或异构资源池里：Prefill 算好 KV，Decode 要可靠接收并接着用。但瓶颈不只在中间那次 KV 传输，两侧各自的并行域内部同样吃高性能网络。

演讲拿 DeepSeek-V3 的生产部署举例：Prefill 单元最少 4 节点/32 GPU，Decode 单元最少 40 节点/320 GPU，可在 [DeepSeek-V3 技术报告 §3.4](https://arxiv.org/html/2412.19437#S3.SS4) 核对。而在 [后来的 V3/R1 推理系统说明](https://github.com/deepseek-ai/open-infra-index/blob/main/202502OpenSourceWeek/day_6_one_more_thing_deepseekV3R1_inference_system_overview.md)里，Decode 单元换成了 18 节点的 EP144 配置。这两组数字各自对应具体 LargeEP 实例的部署单元，实际落地时 P:D 配比和最小卡数都要按自己的流量与架构重算。

### [10:04–11:43｜相关工作：工具各自盯哪一层](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=604)

讲者拉了一张跨厂商工具地图：Meta 的 OPT 与 Llama 3 报告及训练日志、字节的 MegaScale 和 veScale、蚂蚁的 DLRover 与 xpu_timer、阿里的 AICB 与 C4D、腾讯的 CUDA hook 慢卡/挂起定位与 TCCL、上海 AI Lab 的大模型研发工作负载研究、微软的 NPKit，以及 NVIDIA 自家的 NVRx 和 NCCL profiler。它们分管故障画像、调度与恢复、通信仿真基准、算子与通信事件定位。这段的作用是按排查层给团队指路，没有做同场景横评。

### [11:43–16:01｜Meta 经验：留好备机，把排障固化成流程](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=703)

- **OPT-175B：**在约千张 A100 上出现 40 多次重启，原因涵盖 ECC、IB、NCCL、掉卡、作业挂起和配置不一致。Meta 靠备用节点、脚本换机、GPU 烧机、IB 自动检测和日志扫描（抓 loss 尖峰与挂起）扛下来，背景详见 [OPT 论文与日志](https://arxiv.org/abs/2205.01068)。
- **Llama 3：**到了约 16K H100，重点从“少出事”转向“出事后多久能拉起来”。讲者强调压缩启动、checkpoint 和定位耗时，并拿 Meta 的 NCCLX 与 PyTorch Flight Recorder 演示怎么抓失败或卡住的 collective、比对各 rank 进度。后文会按 Meta 原报告拆开计划内和计划外中断；视频口语里的“重启”混合了多类事件，统计硬件失效率时要另行分类。

### [16:01–18:23｜训练作业流：软硬件故障分轨处理](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=961)

新平台走完导入、压测、设计和验收才能入池；作业跑起来后全程跟进带内/带外监控和 checkpoint。一旦失败，先定位验证再分流：软件问题修完做回归，随后安排重启；硬件、固件或驱动问题走排障与下线维修，修完必须重新验收才能归池。与此同时，健康资源直接另起作业，不用干等坏节点修好。这张流程图的关键在于把“拉起业务”和“修好坏机”拆成两条并行线。

### [18:23–22:41｜韧性 profiling：给整段墙钟时间记账](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=1103)

墙钟时间被拆成准入检查、调度、容器启动、框架与通信初始化、加载 checkpoint、稳定训练、保存、故障回滚损失、关停与健康检查。课件划出五类发力点：集群交付（架构、拓扑、存储、软硬件一致性、烧机及 GEMM/通信/应用基准）；运行时监测挂起、loss 和 GPU/网络信号；故障专项诊断；Kubernetes/框架/进程各级启停；分布式并行或异步保存，以及内存到全局存储的分层 checkpoint。示意图上的分钟和秒代表各层的设计目标，用来指明优化方向。

### [22:41–23:39｜稳定性：部署顺序与 23:29 验收单](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=1361)

前一页给出组件落地的参考顺序：先通网络、再布环境、装 Kubernetes、在上面跑训推、最后做性能验证。栈里点到 BF3/DOCA、RoCE 与 GPUDirect RDMA、GPU 驱动、Fabric Manager、容器和 DCGM，往上接 NeMo、Triton、TensorRT-LLM 及对应基准。

[23:29](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=1409) 是全片最实在的交付检查页。左侧做全节点分布式检查并汇总结果，覆盖版本、枚举、内存与互联配置，专挑离群节点；右侧把压测分两档：

| 原页的验收层级 | 右侧可核实的项目 |
|---|---|
| 单节点 | Peakperf 测 BF16、FP32、TF32 算力；查 PCIe 带宽、单机 NCCL 性能和 GPU Burn 持续压测 |
| 多节点，从小到大 | 先跑 NCCL 验网络，再跑 GPT 训练验应用表现 |

页底附有集群汇总示例。受画质限制，左侧具体命令、机台行号和阈值难以可靠辨认，这里只保留确定的验收层级与项目。

### [23:39–24:53｜监控套件与两页排障经验](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=1419)

- **监控套件：**SMBPBI 带外盯链路、功率、温度、时钟和 ECC；DCGM Exporter 接 Prometheus 补 GPU 运行指标；驱动模块、Fabric Manager、D 状态僵死进程以及漏网的 Xid 另查系统日志。IB 场景配 UFM/Grafana 看端口流量和错误计数，Ethernet/RoCE 场景换用以太网设备对应的遥测计数器。
- **经验一：**NVLink/NVSwitch 故障、驱动异常、性能掉速、GPU 静默数据损坏四类分开查，典型表现依次是 SXid 或总线错误、驱动挂起或掉卡、拓扑识别错误/降频/PCIe 配置与 GDR 路径异常、以及训练冒出 NaN。排查按日志、单机与跨机 AllReduce、专项诊断、loss/gradient 一致性逐级收口。NaN 只是症状，要走完排除链才能定性是不是硬件损坏。
- **经验二：**掉卡、ECC/UCE、作业挂起、网络 link flap 以及观测工具本身引入的抖动都要纳入考量。动作覆盖启动前配置核查、运行中进度与系统日志巡检、超时退出和剔除坏机重启。具体的 Xid 含义、固件与驱动版本强绑定硬件平台和发布周期，换到新 GPU、固件或 NIC 时查对应官方支持文档。

### [24:53–28:08｜从 GPU kernel 一路追到 NCCL 与网络事件](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=1493)

- **24:53，GPU kernel 级。** MegaScale 用 CUDA event 抓关键操作，靠 TP/PP/DP 热图揪慢 rank 和跨 rank 依赖（详见 [MegaScale 论文](https://arxiv.org/abs/2402.15627)）。xpu_timer 从 CUDA Runtime、cuBLAS、NCCL 等接口埋点，用来看健康、降速、挂起的时间线和调用栈。
- **26:01，NVRx 慢 rank 检测。** 面向 PyTorch 分布式作业，先看指定区段的 CPU 墙钟，按需开 CUPTI 汇聚 GPU kernel 时间。课件区分了两把尺子：对照当期最快 rank 看“是否落后同伴”，对照自身历史看“是否比过去退化”。
- **26:44，网络 kernel 级。** NPKit 把 NCCL 的 GPU 传输和 CPU 侧收发事件塞进同一条时间线，支持按 channel 和消息尺寸对照。C4D 按通信域、rank、设备、collective 类型与算法多维切片，输出故障、挂起和慢路径诊断矩阵。
- **27:36，NCCL Profiler 插件。** 插件按 communicator 建上下文，记起止与进展事件，用事件掩码控采集范围。图里拆出了 group/collective、P2P、proxy 和 network 插件等层级，正好把笼统的“等通信”拆成可定位阶段。环境变量与事件覆盖随 NCCL 版本更新，接入前核对 [插件接口文档](https://github.com/NVIDIA/nccl/blob/master/plugins/profiler/README.md)。

### [28:08–30:19｜NVRx 与三层重启](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=1688)

NVRx 在课件里是一个开源 Python 扩展，并列提供四块能力：自动重启、分层 checkpoint、故障检测、GPU/NVLink/NIC 健康检查。自动重启给出了三个目标恢复量级：

| 层级 | 课件目标 | 适用故障边界 |
|---|---|---|
| 进程内 In-process | 约 10–20 秒 | 进程本身仍可信时重启训练循环，例如 Python CPU 异常、瞬时网络抖动 |
| 作业内 In-job | 约 1–2 分钟 | 保留作业分配、重建训练进程，可配热备；例如进程退出或需要重建 CUDA 上下文 |
| 作业级 Job restart | 数分钟 | 由调度器重拉作业，处理难以原地恢复的永久故障 |

整体流程先做健康检查和健康 worker 会合，再决定切热备、在框架支持时降 batch size，或升级到外层重启。进程内做法是用 Python 包装通知各 rank、销毁旧进程组、停目标函数、做健康检查、重分 ranks 再重新进入，全程依赖分布式 store 和超时控制。作业内做法按原进程已死来设计：基于改过的 Torch Elastic 启动器和 rank 监视客户端/服务端，靠心跳失联和挂起触发诊断，必要时重建 CUDA 上下文并从最后一份有效 checkpoint 拉起；超时可按观测到的迭代耗时自动校准或手动设定，配合 GPU/NIC 体检。切热备或缩卡续跑时，并行切分能否保留取决于框架的重映射能力。

### [30:19–31:25｜OAIC 与当时的路线图](https://www.bilibili.com/video/BV1dT1xBkEKe/?t=1819)

结尾介绍了 OAIC（Open AI Cloud）：把裸金属/虚拟化、OpenStack/Kubernetes、调度作业管理、监控以及性能与有效训练时间目标做成一个可部署软件栈。末页按 IaaS、PaaS、稳定性和框架分列规划，点到 GB200 适配、监控/健康检查、训练和 PD 分离/LargeEP。这里展示的是 **OAIC 路线图 v0.4**，与前文的 **NVRx 开源项目**分属两条线，均反映 2025 年 10 月的规划状态。片尾给了 GPU 系统知识库和配套资料入口。

## 二、工程解读：把稳定性和韧性拆成可验收的指标

### 1. 先算故障后剩多少有效工作，别只盯着节点拉起来没有

稳定性管“少出事、别扩散”，韧性管“停机短、少回滚、恢复后算得对”。单纯把卡数堆大，对这两件事都没有加成。训练里最容易漏算的损耗，是监控面板已经报“网络恢复”，但任务还在等另一个 rank、重建 communicator、重装 optimizer 状态，或者重算上一个未提交的 step。推理恰恰相反：健康副本已经开始接新流量，老的流式请求却断了，或者 PD 交接里的 KV 已经失效。

我会用四个时间戳和两个损失量来做验收。时间戳记**告警发现、流量恢复、首个正确 collective/训练 step、回到目标吞吐或 SLO**；损失量记**白算丢弃的训练 token/step**，以及**在途推理请求无需客户端重试就完成的比例**。同时把有效训练时间和 MFU 拆开看：前者把调度、停机、恢复和重算都放进分母；MFU 只看稳定 step 的有用 FLOPs，天然看不到这些损耗。稳态 MFU 45%、有效训练时间 90% 时，长期有效算力利用率其实只有约 40.5%。

[Meta Llama 3 技术报告 §3.3.4](https://arxiv.org/html/2407.21783#S3.SS3.SSS4) 给了一组可复核的基准：16K GPU 跑了 54 天，共 466 次作业中断，其中计划内 47 次、非计划内 419 次，非计划中断平均间隔约 **3.09 小时**。也就是说，超过 90% 的有效训练时间靠的不是零故障，而是自动化处置、快定位和短恢复窗口把损失压住了。这 419 次非计划中断里 GPU 问题占约 58.7%，这是那套 16K 集群自身的结构。做 40 万卡估算时不能只把 3.09 小时做线性除算，还要把故障相关性、作业分片、热备和机房级共因加进模型。

可以先用一阶公式算笔粗账：设相关故障平均间隔为 M，成功且持久的 checkpoint 间隔为 T，前台同步停顿为 C，故障后恢复到首个正确 step 耗时 R。故障近似独立、单次损失不大且均匀落在存档区间内时，长期损失率约 **C/T + (R + T/2)/M**，最优间隔约 **√(2CM)**。异步写只把真正卡在关键路径上的停顿算作 C，还没落盘的副本不算有效 checkpoint。代入一组典型示意数：**M=3 小时、C=20 秒、R=120 秒**，算出来的 T 约 11 分钟，总预期损失约 7.2%——前台停顿和回滚各吞 3.0%，恢复占 1.1%。到了机柜/供电共因显著、快照写入排队、连环故障导致多次重启的集群里，就直接上实测故障分布和故障域仿真。

### 2. 交付验收按拓扑分层放量，先打最差路径

23:29 那页最值钱的设计，是把交付验收顶在故障恢复前面。建议每一层都留存原始产物作为过闸依据，打包附上软件版本、rank→GPU→NIC→交换机端口映射、线缆/光模块型号和压测矩阵。下面整理了一套五道闸门模板（独立于讲者原表）：

| 闸门 | 要跑什么 | 最容易被平均值掩盖的失败 |
|---|---|---|
| 节点与机柜 | GPU/HBM、PCIe、NVLink/NVSwitch、功耗热稳态；重复冷启动与持续负载 | 单卡降频、链路降宽、可纠正错误率爬升 |
| NIC 与链路 | 核对实际 lane、FEC/可纠错或不可纠错错误、光功率、端口速率；双向与不同消息尺寸 | 单方向错包、同一物理 cage 下两条 breakout 同失效 |
| 轨/平面/Pod | 按每条轨或平面分别测，覆盖短/长路径、跨楼边界、热点与反压；检查 QoS、ECN/PFC 及队列行为 | 流量偏置、PFC 向上游传播、路径哈希碰撞、慢 rank |
| 作业和服务 | AllReduce、AllGather、ReduceScatter、AllToAll，最后跑真实 EP/CP/PP/DP 或 PD；故障前后对比 | AllReduce 平稳，EP incast 与 P99 却已失控；形成能用的通信域但运行时无法重建状态 |
| 故障复测 | 用受控验收环境演练单链路/单平面丢失、进程失败、GPU/节点故障，并验证状态一致性 | 路由已切换但 communicator 卡住；重启成功但 step 不一致或在途请求全部丢失 |

[NVIDIA 后续发布的集群验收工具说明](https://developer.nvidia.com/blog/validate-gpu-cluster-readiness-before-ai-workloads-land)（视频录制后的补充资料）同样把 DCGM 诊断、NCCL 多类通信和真实 NeMo 训练分开检。光把数据面打满还不够：报表要把算法带宽、busbw、端口线率和有效 payload 分栏列，注明十进制单位和单向/双向测法，双向吞吐不能拿来当单向上限。40 万卡规模要先按 Pod、楼、平面、轨分层抽测，再压跨域并发和故障演练，256 或 512 卡的漂亮数字撑不起全域判断。另外，两平面覆盖同一可达集合，而隔离多轨只在轨内原生直达，PXN 等中转路径的 NIC 与本地互联开销必须单测。拓扑容量和端口账见 [40 万卡 RoCE 的设计推演](https://ai-v5.github.io/LLMNews/2026/11/25/roce-400k-xai-clos-design/)。

### 3. 查慢卡先跨层拼 trace，别一见 NCCL 等待就换光模块

一条能定位根因的 trace，至少要串起 `job → step → rank → kernel/collective → communicator/channel → physical port`。排查口诀很简单：**先看谁晚进，再看进齐以后谁拖着不出。** 晚进多半是数据加载、CPU 调度、模型分支或 MoE 专家偏斜；大家齐刷刷进场却有少数路径尾巴拖得很长，再去查网络、队列、重传、FEC、PCIe 或 NVLink。卡在通信 kernel 里的那张 GPU 往往是受害者——kernel 时长只告诉你“卡在哪等”，跨 rank 时间线加网络事件才告诉你“是谁拖住了它”。

平时常开低开销的 rank/step 分位数和拓扑计数器，异常触发后再拉采样 trace 或 profiler，防止全量长采改变负载或打爆存储。[NCCL RAS](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/troubleshooting/ras.html) 管 communicator 状态与挂起诊断，[NCCL Profiler 插件](https://github.com/NVIDIA/nccl/blob/master/plugins/profiler/README.md) 管事件时间线，两者都是观测定位工具，自动恢复要靠上层编排或 NVRx。训练 straggler 判定要同时盯“比同类 rank 慢”和“比自己历史慢”，按 PP stage、专家负载和 GPU 频段分开定阈值，再和进程进度、故障计数、拓扑邻近性交叉印证——省得用无意义的重启盖住正常的负载波动。

### 4. 恢复阶梯：把进程、作业、网络和请求拆开验

| 恢复边界 | 保留什么 | 必须验证什么 |
|---|---|---|
| 进程内重启 | 作业分配与仍可用的外层进程 | 旧通信/设备上下文是否可清理，所有 rank 是否回到共同状态 |
| 作业内重启 | 保留调度 allocation，重新创建工作进程；能否替换节点取决于编排与余量 | rank 重映射、回滚时间、checkpoint 可读性、重启不会反复落在同一坏节点 |
| 作业级重启 | 只依赖持久 checkpoint 和外部调度状态 | 重排队、节点隔离、新拓扑带宽以及首个正确 step |
| 推理容量恢复 | 可用副本或热备重新接纳流量 | 剩余容量是否承压，冷 prefix 是否导致 TTFT 尾升高 |
| 在途请求恢复 | 能否迁移/重建请求状态，另含工具或流式输出状态 | token 是否重复/漏发，是否需要客户端重试，端到端达标率 |

网络平面切换、NCCL communicator 重组和作业状态回滚分属三层。[NCCL communicator API](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/api/comms.html#ncclcommshrink) 解决的是存活 rank 重建通信域；少卡以后 TP/EP/PP 的模型与 optimizer 分片怎么重映射、状态怎么接着算，责任仍在运行时。[NVRx](https://github.com/NVIDIA/nvidia-resiliency-ext) 也要按实际部署的版本和后端核对功能矩阵，2025 年演讲里的路线图只当历史背景看。

**PD 分离推理还要多验三条边。** P 端挂了，能否重路由重做 prefill，看输入有没有留住、P 池有没有余量、TTFT 预算扛不扛得住；P→D 传输断了，核对 KV 交接完成标记、目的布局和重试去重；D 端挂了，就算 P 还活着，已生成的 token、采样状态、会话和流式边界也可能已经没了。监控上一定要把 KV 传输 P99 和 D 内部 EP A2A P99 分开看——表现都是长输出卡住，但要修的可能是两个完全不同的资源池。

补一个演讲之后发布的推理案例：[NVIDIA Dynamo 的 GLM-5.2 双 worker B200 实验](https://developer.nvidia.com/blog/restore-llm-inference-capacity-in-seconds-with-shadow-engine-recovery-in-nvidia-dynamo/)在杀掉一个 worker 后，利用同一批健康 GPU 上预初始化的影子进程和共享权重，把第二个 worker 恢复服务的时间从冷启动的 **283 秒**压到 **7.3 秒**。[版本文档](https://docs.nvidia.com/dynamo/v1.6.1/kubernetes/fault-tolerance/shadow-engine-failover)写得很清楚：它针对的是进程故障，GPU 或节点故障走别的路径，在途请求及其 KV 也不做无损保活。所以验收表里应该写成“容量恢复 7.3 秒”，在途请求完好率单独考核。

说到底，**恢复验收的终点是首个正确 step 或足量达标请求，并且能稳住往下跑。** 交付报告里如果只填一列“故障恢复耗时”，根本分不清到底是路由切完了、worker 开始接单了，还是业务真恢复了。
