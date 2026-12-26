---
layout: post
title: "GPU 为什么需要 SSD：六类存储路径、NVIDIA 栈与带宽容量测算"
date: 2026-11-24T16:25:00+08:00
summary: "沿着 HBM、DRAM、本地 NVMe 到共享 SSD 拆解训练数据、checkpoint、权重、KV 和优化器状态；对照 GDS、CMX、Storage-Next，用实测数据与算例算清带宽、容量、尾延迟和写寿命。"
last_modified_at: "2026-12-22"
section: explainer
label: "GPU 存储体系与容量规划"
tags: [GPU, SSD, NVMe, GPUDirect Storage, CMX, KV缓存, Checkpoint]
demo: false
sources:
  - title: "NVIDIA GPUDirect Storage：数据路径及兼容模式"
    url: "https://docs.nvidia.com/gpudirect-storage/overview-guide/software-architecture.html"
  - title: "NVIDIA：CMX 共享推理上下文存储"
    url: "https://www.nvidia.com/en-us/data-center/ai-storage/cmx/"
  - title: "NVIDIA：cuObject、SCADA Server SDK 与 Storage-Next"
    url: "https://developer.nvidia.com/blog/expanding-ai-storage-access-with-nvidia-cuobject-and-the-nvidia-scada-server-sdk"
  - title: "DeepSeek：生产部署与共享 KV 池"
    url: "https://github.com/deepseek-ai/DeepInfer/blob/main/doc/inference_deployment_qa.md"
  - title: "FlatCake v2：KV 大块直读"
    url: "https://arxiv.org/html/2610.38355v2"
  - title: "MLPerf Storage：公开评测场景"
    url: "https://mlcommons.org/benchmarks/storage/"
---

GPU 需要 SSD，是因为大模型作业要存的数据量远超 HBM 容量，而且很多字节在断电后必须留存。缩短到 SSD 的数据路径，本质上是在砍掉中转拷贝、等待和重算的成本。但热权重依然要留在 HBM 里：单张 GB300 的 HBM 带宽约 8 TB/s（[NVIDIA 规格](https://www.nvidia.com/en-us/data-center/gb300-nvl72/)），一块量产 PCIe 6.0 企业级 SSD 的顺序读标称约 28 GB/s，两者相差近 300 倍。这个 28 GB/s 只描述大块顺序读；落到 4 KiB 随机读、同步单请求和生产尾延迟时，可用带宽会低得多。

我会优先建两条能提前把数据搬完的路径：训练 checkpoint 先落本地快照，再刷入共享持久层；推理在新一轮请求到达前，把可复用的 KV 预取回 HBM。SSD 真正影响 GPU 采购账的地方有三处：大模型能不能顺利启动、同等 HBM 能托住多少长生命周期会话，以及大规模故障后多久恢复训练。选型时必须同时卡死四道闸门：容量、吞吐、尾延迟、写寿命。下文所有自建算例都会直接列出假设。

[下载容量与带宽脚本]({{ '/assets/data/gpu-ssd-llm/sizing.py' | relative_url }}) · [下载算例 CSV]({{ '/assets/data/gpu-ssd-llm/cases.csv' | relative_url }})

## 1. SSD 接在哪一层：三种“直连”各走各的路

NVMe 盘挂在 PCIe 域上。常规路径是 CPU 或应用提交请求，SSD 控制器通过 DMA 把数据写进主机 DRAM，再由 GPU 拷贝引擎搬到 HBM。工程上常见的三条路径职责完全不同，验收方式也得拆开：

| 路径 | 谁发请求、谁搬数据 | 适用场景与核对项 |
|---|---|---|
| CPU 缓冲 / 页缓存 | 主机线程发起，NVMe/NIC → DRAM，CUDA 拷贝 → HBM | CPU 需要解包、解析或解压时最合适；热页缓存甚至快过直读盘。第二遍读取命中的是 DRAM，冷盘读取必须清缓存单测 |
| GPUDirect Storage（GDS） | cuFile 由 CPU 发起；本地走 NVMe DMA，远端走 RNIC DMA，在支持的配置下直达 GPU buffer | 适合大块、对齐的并行 I/O。它省掉主机内存拷贝，元数据、驱动和应用控制仍在 CPU 侧。核对文件系统、mount、拓扑和真实 direct 字节占比 |
| GPU 发起 I/O | GPU 并行线程或队列直接驱动细粒度请求，主机仍负责配置、权限和异常处理 | 切中不可预测的小块随机 lookup；实际可用性取决于 SDK 与设备成熟度。NAND 介质本身的延迟依然远高于 HBM |

[NVIDIA cuFile API](https://docs.nvidia.com/gpudirect-storage/api-reference-guide/usage.html) 明确写明请求从 CPU 发出；[GDS 软件架构](https://docs.nvidia.com/gpudirect-storage/overview-guide/software-architecture.html) 则描述了本地 NVMe 或远端 NIC 的直接搬运机制。CUDA 12.2 起，满足对齐等条件的非 `O_DIRECT` 文件描述符也能走 `O_DIRECT` 对应路径。CUDA 12.8 新增了上游 PCI P2PDMA NVMe 路径，文档目前列出的支持条件集中在 x86_64 以及特定驱动和内核组合，Grace/SNAP 等 SKU 需要单独对照文档确认。

GDS 遇到不满足条件的请求会回退 CPU bounce，内部 GPU bounce 也有独立计数。`gdscheck` 看到设备只表示驱动栈就绪。线上到底有多少字节走了 direct，验收时要同时核对应用端 actual bytes、进程 CPU、`/proc/driver/nvidia-fs/stats`（或新版对应计数）、链路速率以及盘侧 telemetry（参考 [O_DIRECT 要求](https://docs.nvidia.com/gpudirect-storage/o-direct-guide/gpudirect-storage-requirements.html)）。

拓扑上要把本地 NVMe PCIe、远端并行文件/对象存储、NVMe-oF、以及 GPU 内 HBM 与机内 NVLink 分开画。远端路径常常是 SSD → 存储节点内存 → 网络 → GPU 节点，存储端和客户端还可能各自带缓存。最后一跳走了 RDMA，前面依然可能经过 DRAM，请求也依然来自主机侧。至于 NVLink 130 TB/s 这类机柜聚合带宽，它属于 GPU 互联域，别混进 NVMe 或共享存储的预算里。

![从数据及快照、共享上下文到本地 NVMe 和 GPU HBM：按工作负载走不同路径]({{ '/assets/gpu-ssd-storage-paths.svg' | relative_url }})

## 2. 六类大模型 SSD 需求：读写模式和优先级差很远

| 工作负载 | 盘上放什么、何时有价值 | 必测指标 |
|---|---|---|
| 预训练数据 / 多模态输入 | shard、token、图像/视频、索引和 shuffle；本地 NVMe 减少共享文件系统重读，加快迭代 | 冷/热两态、每节点真实读放大、文件/对象打开 OPS、输入等待；图像解码、抽帧和 batch 拼装同样会饿 GPU |
| Checkpoint / 恢复 | 权重、主权重/optimizer 状态、RNG、数据游标；本地低停顿 staging 配共享层扛节点或机架故障 | GPU 前台暂停时间、远端提交完成时间、真实 RTO/RPO、尾 rank、恢复时与训练网络的竞争、每日写入量 |
| 权重启动 / 弹性切换 | 分片模型和 adapter 预置本地，一次装进 HBM；支撑保热、灰度和缩扩容 | 冷启动与并发加载 P95、权重校验、版本原子切换、TP/EP 是否重复拉取同一份 |
| 推理 KV 复用 | 低复用概率的历史前缀、工具调用间隙、跨会话上下文；在下一轮 prefill 或 decode 前回读 | 按时交付到 GPU 的命中占比、错过 deadline 的比例、读写放大、P95 TTFT/TPOT、与重算的盈亏平衡 |
| 小容量模型 / 专家 / 条件表卸载 | 容量受限时的离线权重 streaming、热点专家或稀疏 lookup、冷门 Engram 表 | 每步未命中字节、层 deadline、随机块大小与队列深度、热集在 HBM/DRAM 的占比；在线服务必须单测 TPOT |
| 训练参数 / optimizer / 激活卸载 | 显存卡死训练时把冷状态分片到 CPU/NVMe，更新计算仍留在 CPU/GPU | 每步读写工单、双向混合服务率、可重叠窗口、最大分片、NAND 写寿命；只在容量实在过不去时用 |

Agentic RL 还有一条旁路：沙盒镜像、源码仓、构建缓存和工具产物落在环境节点。压小镜像体积、保住热集能减少 GPU 空等，但这块盘承担的是环境 I/O，和 GPU 读权重是两码事。长工具间隙里的模型 KV 又住在推理存储池里。采集两池的在途请求和尾延迟时，建议分开打点、分开出图，可以参考之前的 [三池容量模型示例]({{ '/2026/11/24/agentic-rl-gb300-capacity-model/' | relative_url }})。

## 3. NVIDIA 产品栈各自解决哪一段

1. **节点本地基线（DGX）。** [DGX GB300 参考架构（PDF）](https://docs.nvidia.com/pdf/dgx-spod-gb300-ra.pdf) 给每个 compute tray 配了 4×3.84 TB E1.S NVMe 数据盘，做软件 RAID0。18 个 tray 合计 276.48 TB raw data cache，折合每张装机 GPU 约 3.84 TB。它本质上是 18 组相互独立的本地无冗余缓存（不含 boot 盘），与统一的共享池无关。[DGX Vera Rubin 指南](https://docs.nvidia.com/dgx/dgxvr-user-guide/storage.html) 延续了本地 E1.S RAID0、可选 cachefilesd、先写临时 checkpoint 再刷共享并行文件系统的思路。Vera Rubin NVL72 [已披露出货与爬坡信息](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Expands-Commitments-With-Supply-Chain-Partners-to-Support-AI-Infrastructure-Buildout/default.aspx)，具体集群是否配备 CMX 或 GPU 发起 SSD，仍要逐项看交付配置。
2. **主数据通道（GDS/cuFile、NIXL、Dynamo）。** GDS 负责数据搬运路径，NIXL 抽象内存、网络与存储后端之间的传输，Dynamo 负责 KV 感知路由、分层和生命周期。一套“Dynamo + NIXL”部署可以跑在纯 DRAM 后端，也可以接盘；是否走 GDS、NVMe 是否介入 decode，都由实际配置决定（[NVIDIA 全栈说明](https://developer.nvidia.com/blog/five-ways-nvidia-co-design-maximizes-the-value-of-every-byte-in-the-ai-factory/)）。
3. **跨节点上下文层（ICMS/CMX、BlueField-4 STX、DOCA Memos）。** NVIDIA 把 HBM、主机 DRAM、本地 SSD 之外的 Pod 级共享临时 KV 层命名为 G3.5，再往上是存放大容量持久数据的共享文件/对象层 G4。CMX 依赖 BlueField-4/STX 和 Spectrum-X 池化空闲上下文，在复用前预置回 DRAM/HBM，缓解跨节点复用和恢复压力。计算侧 BF4 标称最高 800 Gb/s、存储端 BF4-STX 最高 1.6 Tb/s，分别是不同硬件单元的原始单向线速，折合 100 GB/s 和 200 GB/s；端到端 SSD 的 p99 延迟取决于整条存储栈。厂商宣传里的“up to 5×”对比的是自家传统存储基线，公开渠道里暂时看不到同配置、可复现的通用应用 SLO 数据。[CMX](https://www.nvidia.com/en-us/data-center/ai-storage/cmx/) · [分层与预取](https://developer.nvidia.com/blog/introducing-nvidia-bluefield-4-powered-inference-context-memory-storage-platform-for-the-next-frontier-of-ai/) · [STX 与 BF4 线速](https://developer.nvidia.com/blog/scaling-agentic-ai-factories-through-extreme-co-design-with-nvidia-bluefield/) · [STX 公告](https://nvidianews.nvidia.com/news/nvidia-vera-bluefield-4-stx-brings-agentic-ai-storage-processing-with-in-silicon-security)
4. **细粒度新路线（Storage-Next、SCADA、cuObject）。** NVIDIA 在 [SCADA/cuObject 技术说明](https://developer.nvidia.com/blog/expanding-ai-storage-access-with-nvidia-cuobject-and-the-nvidia-scada-server-sdk) 中把服务器 SDK 原型、GPU 发起细粒度 I/O 和 cuObject RDMA 对象路径拆成了三条线。学术工作 [BaM](https://arxiv.org/abs/2203.04910) 与 [Tutti](https://arxiv.org/html/2605.03375v1) 展示的是 GPU 发起、队列和并行控制的研究原型。器件端，Kioxia GP1 功能样品公告为 PCIe 6 / NVMe 2.2，最高 10M 随机读 IOPS@512 B（约 5.12 GB/s）；此前超过 107M 的数字来自仿真器，100M@512 B 折合 51.2 GB/s 聚合有效负载，是下一代产品目标。选型评审时建议把标准路径、功能样品、量产货和应用实测分四层写清楚。[GP1 公告](https://www.kioxia.com/en-jp/business/news/2026/20260804-1.html) · [路线图与仿真](https://americas.kioxia.com/en-us/insights/super-high-iops-ssd-202604.html)

## 4. 带宽、容量、IOPS 和尾延迟怎么算

```text
每秒读负载 = Σ(事件率 × 平均有用字节 × 端点读放大)
每秒写负载 = Σ(事件率 × 去重唯一字节 × 副本/EC × 宿主写放大)
盘原始容量 ≥ [唯一数据率 × 保留时长 + 其他活数据 + staging/重建空间] × 保护放大 / 可用水位
IOPS ≈ 物理字节率 / 平均实际请求字节；队列深度 Q ≈ IOPS × 平均完成时间
B_eff ≤ min(Σ盘持续带宽, PCIe 端点/上行, 网络有效切面, CPU/GPU 接收端, Q×请求大小/延迟)
恢复/加载纯搬运下界 ≥ 体量 / B_eff；RTO 还含最慢分片、校验、重分片、进程及 warmup
host DWPD = 每日实际写入驱动器的 host 字节 / 安装盘的额定用户容量
```

计算带宽一律取单向有效值。1 Gb/s 等于 0.125 GB/s；PCIe Gen5 x16 在编码后、协议开销前的单向理论上限约 63.0 GB/s（双向叠加的 126 GB/s 用不上），Gen5 x4 约 15.75 GB/s。四块各 14 GB/s 的盘堆在一起，很少能让每张 GPU 真吃到 56 GB/s：交换机上行、root complex、NUMA、跨 socket、内存拷贝、共享 NIC 和并发 writer 任一处收窄都会把有效带宽压下来。引用 [Micron 9650](https://www.micron.com/products/storage/ssd/data-center-ssd/9650-ssd) 的 28 GB/s 顺读规格或 Kioxia CM7 顺读规格时，顺手把块大小、稳态条件、QD 和读写比例写上。同样跑 10M IOPS，按平均单 I/O 50 μs 估算（这里的 50 μs 是演示用的假设值），需要约 500 个在途请求；QD1 只能打到约 20k IOPS。

容量要按故障域分开算，运行水位得同时覆盖 compaction、GC、EC 重建和流量尖峰。平均带宽达标只能保证队列长期不无限堆积；P95/P99 必须在混合读写、cache GC、节点故障和充分预热后再测。写寿命这边，只要厂商 DWPD 按 host 写定额，直接拿实际 host 写对比额定值即可，额外再乘 SSD 内部 NAND WAF 会把磨损算重。应用合并、对象重写和宿主侧冗余都会推高 host 写放大，这部分需要实测记账。

## 5. 算例 A：纯文本训练不怎么压盘，checkpoint 却会磨穿写寿命

**数据读取。** 假设全作业 1,220 万 token/s，盘上存 int32 token，唯一读带宽只有 48.8 MB/s；但 200T token 的总容量达到约 800 TB（未计原始文本、索引和多版本）。真正会把读带宽拉高的是 CPU 预处理、shuffle 小读、TP/DP 误重复读取、压缩解码或多模态输入。排查时先看 `samples/s × 单样本实盘 bytes` 和共享文件系统热点，纯文本训练别套图像基准。[MegaScale](https://arxiv.org/html/2402.15627) 就展示了按 TP 消除重复读、先存 pinned host 内存再后台落盘的做法。

**Checkpoint。** 假设 10T 参数模型，单次快照只存 BF16（2 B）和 FP32 Muon 单动量（4 B），唯一数据量 60 TB；实际格式若包含 master 权重、梯度等状态需额外累加。平均摊给 128 台唯一写入主机，每台写 468.75 GB。若每台配两块 15.36 TB、持续顺写标称各 7 GB/s 的盘，按 70% 端点效率算得 9.8 GB/s，理想本地落盘时间 47.8 s。串行写盘时，训练卡就会停在这个量级；异步写盘先把 GPU 状态一致性快照进内存再后台刷盘，前提是 flush 队列赶得上下一次触发。[CM7-R 规格](https://americas.kioxia.com/en-us/business/ssd/enterprise-ssd/cm7-r.html)

- 每 5 分钟落一次 60 TB，向共享层持续写至少要 200 GB/s；如果要求 60 秒内完成全局持久，更新数据的有效吞吐得达到 1 TB/s（以上均未计冗余）。
- 本地保留“两份”每台只占 0.938 TB，空间看起来很富裕；但每天写入高达 135 TB，除以两盘合计 30.72 TB 容量，约 4.39 host DWPD。两块 1 DWPD 盘容量够、速率够，名义耐久度直接被击穿。拉长到每小时一次会降到约 0.37 DWPD。工程上要么拉长间隔、换写密集型盘，要么做分层 RPO 或经过恢复验证的增量快照，别只盯着容量表忽略写入强度。
- 把本地快速恢复点和跨机架耐久点彻底分开。NVMe RAID0 适合放可重建镜像和本地 staging，唯一一份 checkpoint 必须有冗余。文件写进目录只是第一步，整组分片的 manifest 提交校验通过才算可恢复，还得隔离演练节点和机架故障。汇报指标时分两项报：恢复到可继续训练的 RTO，以及重跑追平中断前进度的总耗时；RPO 则按最近一次已持久提交的 checkpoint 年龄算。

参考下公开量级：[MLPerf Storage v3 在 Azure Managed Lustre](https://learn.microsoft.com/en-us/azure/azure-managed-lustre/mlperf-storage-v3-results#checkpointing-results) 的 1250B 配置实测写 642.2 GiB/s（24.63 s）、读 489.6 GiB/s（32.27 s）；405B 配置写 457.0 GiB/s（11.76 s）、读 438.1 GiB/s（12.39 s）。这组数据实测的是集群存储、fsync 和读吞吐，发 I/O 的训练进程由基准模拟，反映纯存储层能力；引用速率直接取报告原始定义，避免拿名义 1250B 乘固定参数字节反推。如果慢分片逼近截止时间，我会先查共享网络和请求同步波峰。[Megatron Bridge](https://docs.nvidia.com/nemo/megatron-bridge/latest/training/checkpointing.html) 演示了本地/全局检查点及复制机制，具体是否实现跨机架容灾看配置。

## 6. 算例 B：多轮推理为什么值得把 KV 放上 SSD

KV 缓存是可以重算的状态，存储介质只占交付链路的一段。核心权衡式很直接：`复用收益 = 重算时间 −（排队 + metadata + 不可隐藏的数据取回 + unpack/scatter + 版本检查）`。做逐层 prefetch 时，直接 I/O 只压缩数据搬运那一段；第一层等待、最慢读 rank 或恢复失败，照样会把 TTFT 顶出 SLO。因此线上要考核 **delivered hits**——只把按时送进 GPU 的命中算作有效命中；找到了但迟到的请求归为失效，未命中请求也单独分桶，免得把 SSD 命中的尾延迟摊平。至于活跃 decode 阶段逐 token 从 SSD 反复读每层历史 KV，属于高频路径，通常划不来。

### 一笔可复算的盘和网络预算

- DeepSeek-V4.1-Flash [报告](https://arxiv.org/html/2609.19969v1) 的压缩全局 KV 约 890 B/token（不含单独的 SWA），128 Ki token 只要 116.654 MB。对照一个 70B 级 GQA 模型：80 层 × 8 KV 头 × 128 维 × K/V 两份 × BF16 2 B = 320 KiB/token，128 Ki token 高达 40 GiB。差出几个数量级全靠架构与压缩，跟总参数量关系不大。
- 假设每秒 100 次完整命中 128 Ki token 的 SSD 前缀。DeepSeek 逻辑读 11.67 GB/s，乘以 1.3× 存储/应用读放大后到 15.17 GB/s。如果平均单次 I/O 是 128 KiB，对应约 11.6 万 IOPS；切碎成 4 KiB 就飙到约 370 万 IOPS。同样的字节率，布局不同，盘和 CPU 的账完全是两回事。假如单请求能独占 20 GB/s，纯读下界分别是 DeepSeek 5.83 ms、对照模型 2.15 s（未计排队、最慢 rank、网络、多层回灌和并发竞争）。
- 还是按 100 请求/s、每请求新增 8 Ki 唯一 token 持久化来算：写带宽约 0.729 GB/s，折合每天 63.0 TB 逻辑写入。保留 72 小时是 189.0 TB；按 10+2 EC、80% 水位算，raw 容量至少 283.5 TB（未计快照重建、元数据与写缓存）。缩短 TTL 能省容量，但同等生成量下新增写率不变，还会损失一部分命中。

把 15.17 GB/s 平均读需求放到单条链路上，100 GbE 标称只有 12.5 GB/s，均值都扛不住；200 GbE 的 25 GB/s 线速也还得用压测验证尾延迟。更要命的是突发：如果 16 个恢复请求同时抵达，给整批数据传输的窗口只有 25 ms，算上 1.3× 读放大，切面带宽瞬间拉到约 97 GB/s。平均流量还是 15.17 GB/s，变的是要赶上的 deadline。盘位同样卡硬约束：283.5 TB 字节容量只需 10×30.73 TB，但一条 10+2 stripe 至少要 12 个合格盘位及对应故障域。建议先测清线上真实的并发恢复数，再决定做错峰、预取、单请求回读还是干脆重算。

### 三类公开证据怎么看

| 工作 | 结果 | 工程解读 |
|---|---|---|
| DeepSeek 生产 [DeepInfer Q&A](https://github.com/deepseek-ai/DeepInfer/blob/main/doc/inference_deployment_qa.md) | 推荐 KV 存储节点 20×30.73 TB，≥40 GB/s 读、≥5 GB/s 写；约 14.4 TB 逻辑 SSD/GPU，10+2 EC；agent TTL 3 天、chat 7 天 | 14.4 TB 是共享池摊到单卡的份额，72 卡对应约 1.04 PB 逻辑池。全局 main/indexer 落盘，SWA 留主机 DRAM。生产读走 3FS → 主机共享内存，再用 NIC GDR 逐层重叠进 GPU；decode 期间不做主动 offload，请求结束写回供复用 |
| FlatCake v2 [论文](https://arxiv.org/html/2610.38355v2) | 4×B200 跑 DS-V4-Flash-0731；本地 DRAM→GPU 46–48 GiB/s，SSD GDS→GPU 19.3，远端 SSD owner+RDMA 6.3；Claude Code trace 扫 0.2–0.6 QPS 时 delivered hit 守住 91.6%，对照 SSD 方案降到 71.1% | 靠布局、最小化取回、直连和重叠把命中变成可交付。19.3 GiB/s 测自本地 8 块 PM9A3 RAID0 这套拓扑。v2 约 1× 对其他机制 1.24–2.07× 是“取回字节 / 真正消费字节”，衡量的是读放大 |
| MoRI UMBP [vLLM 文章](https://vllm-project.github.io/2026/11/23/skip-the-dram-tier.html) | 16×MI355X、Kimi K3、等 1.8 TB 池、48/70/96 会话，含 input/cache/output 总吞吐差 ≤1%；另一 K2.6 128K 单请求 DRAM 0.45 s / NVMe 0.84 s / 重算 7.7 s | 跳过的是 DRAM 容量层，系统仍留了 64 GB 写缓存和 16 GiB 读 staging，大多数命中由 HBM 兜住。另一组机器 96 会话对照中，无写缓冲 NVMe 比全 DRAM 池吞吐低 6.7%，P90 TTFT 94.56 s 对 67.20 s。文中更大盘池拿到的 5.1× 收益来自池容量放大 |

还有一个值得记住的反例：[Google GKE + LMCache](https://cloud.google.com/blog/topics/developers-practitioners/boosting-llm-performance-with-tiered-kv-cache-on-google-kubernetes-engine) 在 8×H100 / 70B、50K 共享 prompt 场景下，工作集合适时 SSD/DRAM 让平均 TTFT 降了 68%；工作集撑大后，同一 50K 场景平均 TTFT 反而升高 48%，尽管 input throughput 仍在涨。高总吞吐很容易盖住服务变慢的事实。上线顺序我会选 HBM 热前缀 → DRAM 常复用 → NVMe 冷复用；只有读放大、取回 deadline 和写寿命三关全过，再把 SSD 层做大。

## 7. 算例 C：权重和 optimizer 流式卸载通常只做备选

**在线热权重。** 70B BF16 权重约 140 GB。如果单卡只腾得出 64 GB 放权重，单请求稠密 decode 每吐一个 token 至少得从盘上拉 76 GB。单盘理想 14 GB/s 下每 token 要等 5.43 s；就算盘阵列够快、吃满单向 PCIe Gen5 x16 的 63 GB/s，速度上限也只有 0.83 tok/s。想跑到 20 tok/s，光这一段权重就要 1.52 TB/s。批大小开到 64 可以把同一份读均摊给 64 个客户端、抬高聚合吞吐，但单个请求的等待一点没短。相比之下，冷启动一次性加载 1.5 TB 权重——按端点实测 50 GB/s 算只要 30 s——才是 SSD 真正擅长的活。[FlexGen](https://proceedings.mlr.press/v202/sheng23a/sheng23a.pdf) 早年用 T4 + DRAM/SSD 跑 OPT-175B，非压缩批 256 拿到 0.69 聚合 tok/s，正好量化了拿吞吐换容量的代价。

**稀疏且可预取的例外。** [SlackTier](https://arxiv.org/html/2611.13413v1) 在 4×H200 上跑 DS-V4.1-1017，把约 203 GB 的只读 Engram 表放到 NVMe。它做的是单行随机小读，吃的是 IOPS 和层间余裕，远远轻过扫描 200 GB 权重。论文测试里，两张表放单盘无缓存时，批 128 的平均步时增加 6.4%（agent）；换成四盘加小 HBM 行缓存后，相对原路径每输出 token 额外开销最高约 1.4%，腾出的 DRAM 拨给 host KV 还能赚回二阶收益。这套做法针对的是只读 Engram 表的稀疏查找，离热 MoE GEMM 或全面替换 Engram DRAM 还差很远。

**Optimizer 每步落盘代价很高。** 假设 70B Adam 切给 64 ranks、每节点 8 ranks，完整读写 FP32 的 master + m + v，每个方向每节点每步都要搬 105 GB。按 50/25 GB/s 有效读写算，理想完全重叠的 I/O 下界是 4.2 s，串行是 6.3 s。按 10 s 一步算，单节点每天写约 907 TB，放到 8×3.84 TB 盘上就是 29.5 host DWPD，而且还没算参数和梯度本身的 I/O。[ZeRO-Infinity](https://arxiv.org/abs/2104.07857) / [DeepSpeed](https://deepspeed.readthedocs.io/en/latest/zero3.html) 能跑通，靠的是分片、tile 预取与回写、host cache、CPU optimizer 以及足够大的计算窗口；SSD 只管存字节，不管算更新。我的建议是：先上 HBM 分片、DRAM 卸载或更精简的更新状态，实在卡死容量闸门再动用 NVMe。

![三类算例：checkpoint、KV 复用和热权重的不同容量及带宽瓶颈]({{ '/assets/gpu-ssd-sizing-cases.svg' | relative_url }})

## 8. 一张可执行的验收单

1. **按负载分账定义工作量。** 列清冷启动每版本 bytes、训练真实样本 bytes/s、checkpoint 可恢复唯一 bytes、推理 KV 每 token bytes 与有效 hit/s、optimizer 每步 host read/write。顺手标明十进制还是二进制、均值还是尾分位、分母是 GPU、节点还是整个集群。
2. **交叉压测两条链路。** 对同一批请求做 local/remote、buffered/direct、cold/warm 对照；按生产块大小、并发和读写比例测盘、PCIe、NIC、主机和 GPU。输出实际 direct 占比、有效负载、读放大和 GC/故障降级表现，别拿一张 FIO 顺序读截图交差。
3. **用用户能感知的 SLO 结算。** 推理按 cold/hot/SSD-hit 分桶统计 TTFT 和 TPOT，外加缓存未按时交付和重算率；训练报 GPU 可用率和追平同一步的总耗时。每个请求带上版本与权限标识，跨权重、租户、适配器或 KV 格式严格隔离。
4. **最后再定采购单。** 用“每 TB 中间层能保住多少复用”、“突发窗口内要多少 GB/s 和 IOPS”、“单盘一年写多少 TB”反推盘数与持久层，再留出坏盘、坏存储节点和坏机架的降级余量。能重建的放本地缓存，丢不起的做真冗余。SSD 只该出现在它赶得及在计算需要之前把字节送到的地方。
