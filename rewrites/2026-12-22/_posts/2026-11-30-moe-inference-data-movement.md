---
layout: post
title: "前沿 MoE 推理贵在哪？拆解 Kimi K3 的上下文、专家路由与整柜互联"
date: 2026-11-30T20:00:00+08:00
last_modified_at: "2026-12-22"
summary: "拆解 SemiAnalysis 的 MoE 推理长文，用 Kimi K3 算清 KV 容量、专家访存和跨域通信三笔账，再对照公开部署数据，判断何时值得做 P/D 分离或扩大高速互联域。"
section: explainer
label: "推理系统解读"
tags: [MoE, Kimi K3, KV Cache, 专家并行, Blackwell, P/D 分离]
demo: false
sources:
  - title: "SemiAnalysis 英文原文，2026 年 9 月 21 日"
    url: "https://newsletter.semianalysis.com/p/computation-and-data-movement-for"
  - title: "Moonshot AI，Kimi K3 技术报告 v2"
    url: "https://arxiv.org/html/2607.24653v2"
  - title: "LMSYS，Kimi K3 Day-0 支持与状态管理"
    url: "https://www.lmsys.org/blog/2026-07-27-kimi-k3-day0-support/"
  - title: "LMSYS，Unified Radix Cache，2026 年 8 月 11 日"
    url: "https://www.lmsys.org/blog/2026-08-11-unified-radix-cache/"
  - title: "NVIDIA Dynamo，Kimi-K3 可部署配方与公开性能数据"
    url: "https://docs.nvidia.com/dynamo/dev/recipes/kimi-k3#performance-results"
  - title: "NVIDIA，HGX B200、B300 节点规格"
    url: "https://docs.nvidia.com/enterprise-reference-architectures/hgx-ai-factory/latest/components.html"
  - title: "NVIDIA，GB200 NVL72 规格"
    url: "https://www.nvidia.com/en-us/data-center/gb200-nvl72/"
  - title: "USENIX OSDI 2024，DistServe"
    url: "https://www.usenix.org/conference/osdi24/presentation/zhong-yinmin"
  - title: "USENIX OSDI 2024，Sarathi-Serve"
    url: "https://www.usenix.org/conference/osdi24/presentation/agrawal"
  - title: "USENIX FAST 2025，Mooncake"
    url: "https://www.usenix.org/conference/fast25/presentation/qin"
  - title: "MegaScale-Infer，论文 v2"
    url: "https://arxiv.org/html/2504.02263v2"
  - title: "SemiAnalysis InferenceX，AgentX 的负载与指标定义"
    url: "https://inferencex.semianalysis.com/blog/agentx-inferencexv3-does-cuda-moat"
---

决定 MoE 推理硬件配比的，只有三件事：每个阶段从哪里读多少字节、这些字节能复用几次，以及搬运有没有卡住下一个 token。高缓存命中率、更大 HBM 和更宽的专家并行域，各自只在一类流量上值钱，换一类负载回报就掉下来。

举个典型场景。Agent 接着 127k token 历史往下写，服务端只需让新来的 1k token 跑一遍模型，却仍得找回旧状态，并让新位置去读相关历史。进入逐字生成后，长上下文会一步一步重新挤进注意力的关键路径。到了专家层，每个 token 只挑少数专家，决定吞吐的却是同一轮里有多少 token 共用权重，以及最慢那张接收卡接到了多少路由。

本文从「6点关机」2026 年 10 月 2 日的中文转述网页存档，追溯到 Tanj Bennett、Bryan Shan、Dylan Patel 和 Lynn Shen 于 9 月 21 日发表的英文原文，并以 Kimi K3 技术报告 v2 及公开实现作核对。下文的 Blackwell 曲线出自原作者模拟，容量与通信数字是可复算估算，部署数字取自 NVIDIA 公开配方。[英文原文](https://newsletter.semianalysis.com/p/computation-and-data-movement-for) · [Kimi K3 技术报告 v2](https://arxiv.org/html/2607.24653v2)

## 一、同是 128k 输入，服务端面对的是三种工作

冷请求一次灌入 128k token；续轮请求复用 127k 缓存前缀，再追加 1k 新 token；Decode 某一步对着同样长的历史，每条请求只推进一步。上下文长度差不多，能并行处理的新位置数却差了几个数量级。SemiAnalysis 还把 Decode 拆成注意力和专家两笔账来看。[原文关于工作阶段的讨论](https://newsletter.semianalysis.com/p/computation-and-data-movement-for)

| 工作阶段 | 主要的数据或计算 | 决定性能的变量 |
| --- | --- | --- |
| 冷 Prefill | 为新输入生成状态，靠大量位置摊薄模型权重读取 | 新 token 数、分块大小、注意力形式、实际算力利用率 |
| Midfill（续轮填充） | 恢复可复用前缀，让新位置读取历史并追加状态 | 前缀与新增长度、命中层级、回载与计算能否重叠 |
| Decode 注意力 | 每条序列推进一个或少数位置，读取请求相关状态 | 有效扫描长度、KV 精度、分片与共享前缀实现 |
| Decode 专家 | 逐层派发激活、读专家权重、回收并合并输出 | 每专家实际 token 数、最忙 rank、通信完成前的暴露时间 |

对全局因果注意力，已有前缀长 `L`、新增块长 `m` 时，新块要算约 `m × L + m × (m + 1) / 2` 对 query–key。代入 127,000 和 1,000，单层仍有约 1.275 亿对；冷 128,000 输入是约 81.921 亿对。省掉前 127k 个 query 压低了总计算量，可新 query 依然要读历史 key，历史访问开销没消失。上面数的是位置对；真实的 HBM 读流量和 TTFT（首 token 延迟）还会被内核分块、状态压缩和并行切分改写。

原文模拟一节用局部注意力概括了部分层的状态节省。K3 技术报告则给出 24 层全局 MLA 和 69 层 KDA。全局 MLA 得回头读历史，KDA 从递推状态往后推。按全层长上下文全扫描来算，会高估 KDA 的历史访问成本；拿 KDA 的固定状态代表整模型，又会低估 MLA 随上下文增长的开销。建议把 Midfill 在负载和计时里单列出来，至于要不要另拆一池 worker，再看流量占比和交接成本。[Kimi K3 技术报告 §2.1、表 1](https://arxiv.org/html/2607.24653v2)

## 二、缓存命中后，先查命中的是哪类状态

LMSYS 在 K3 的 Day-0 支持里拆出了两种分配粒度。MLA 随 token 往后追加；KDA 的工作状态每步原地更新，真正能安全复用的只是特定前缀位置的快照。请求如果在两个快照之间分叉，实现得回到上一个快照，再重放中间那一段。换成带滑窗的其他模型，还得确认窗口内状态是否完好。我会把三件事分开打点：前缀 token 匹配、两类状态各自可恢复、目标 worker 已经持有数据。[K3 的状态移动与检查点](https://www.lmsys.org/blog/2026-07-27-kimi-k3-day0-support/) · [Unified Radix Cache 的复用规则](https://www.lmsys.org/blog/2026-08-11-unified-radix-cache/)

先算容量。K3 的 MLA latent rank 是 512，采用 NoPE。按每层每位置一份 BF16 压缩向量算，24 层合计 `24 × 512 × 2 = 24,576 B/token`，即 24 KiB/token。127,000 个位置就是 3.12 GB 逻辑 MLA 数据。这个数是单份向量的下限；线上后端还要加上量化元数据、对齐、复制和并行分片。LMSYS 披露的量级是约 27 KB/token 的 MLA 块，以及 TP=8 下覆盖 69 层的约 54 MB/请求 KDA 状态块。这两组数字的分配作用域各异，核算单卡显存前，先对照实现核对是否分片或按请求常驻。[公开 checkpoint 配置](https://huggingface.co/moonshotai/Kimi-K3/blob/main/config.json) · [LMSYS 的分配粒度](https://www.lmsys.org/blog/2026-07-27-kimi-k3-day0-support/)

再算回载。目标端缺掉整份 3.12 GB，关键路径聚合有效带宽是 40 GB/s 时，搬完这批逻辑字节至少要约 78 ms——这已经足够拖长首字延迟。如果布局兼容、只缺 1,000 个 token 的 MLA 后缀，就只剩 24.6 MB，传输压到约 0.61 ms，几乎移出关键路径。这两个下限算的是纯逻辑 MLA 字节搬运，实际还得加上 KDA 快照、页表、排队和注册开销，再扣掉能和计算重叠的时间。真正能撬动延迟的杠杆是「目标端缺多少字节」：带宽翻倍最多省约 39 ms，把已有前缀留在本地原地复用，直接消掉绝大部分搬运。

多级缓存会同时保留几份副本。HBM 留给正在读或马上要复用的热数据，主机内存和远端存储接住较冷状态。路由调度时，我会直接比三种完成时间：等本地热副本、回载后再跑、从更短的可用前缀重算再跑。数据躺在 SSD 或远端 DRAM 上时，计时终点是状态载入到可计算的那一刻。Mooncake 的生产经验也表明，分层缓存加缓存感知调度能抬高承载量，具体幅度取决于负载形态与复用率。[Mooncake，FAST 2025](https://www.usenix.org/conference/fast25/presentation/qin)

## 三、专家稀疏到什么程度，批处理就会失灵？

K3 总参数 2.78 万亿，激活参数 1042 亿。每个 MoE 层从 896 个路由专家里为单个 token 挑 16 个，外加共享专家。激活参数少，压低了单个 token 的理论算力；可整批要读多少份专家权重，得看这些选择重合多少。[Kimi K3 技术报告 §2.3、表 1](https://arxiv.org/html/2607.24653v2)

搭个可复算基线：每个 token 独立均匀地从 `E = 896` 个专家里选 `k = 16` 个不重复专家，`B` 个 token 预期踩中 `E × [1 − (1 − k/E)^B]` 个不同专家。用总指派数 `B × k` 除以这个期望值，就是一次权重读取平均能摊给几个 token。

| 单层参与路由的 token 数 B | 预计命中的不同专家数 | 总指派数 ÷ 预计命中的专家数 |
| ---: | ---: | ---: |
| 1 | 16 | 1.00 |
| 5 | 77.2 | 1.04 |
| 32 | 392.6 | 1.30 |
| 128 | 806.7 | 2.54 |
| 1,024 | 约 896 | 18.29 |

数字很刺眼：5 条短步请求合批，专家权重也只摊薄到 1.04 倍，近乎白合批；拉到 1k token 续轮输入，复用比跳到 18.29，Grouped GEMM 才换了种执行形态。按 K3 路由专家维度 `d = 3584`、`m = 3072` 算一层，三次线性投影（一次乘加记 2 FLOPs）约 66.1 MFLOPs/指派。4-bit 权重主体按每批理想读一次算，约 16.5 MB/专家，算术强度约 `4 × n FLOPs/B`（`n` 是该专家分到的 token 数）。实际运行中，量化尺度、激活、输出和重复读取会拉低这个算术强度；片上缓存命中则会改变真正的 HBM 读流量。[K3 路由专家维度与结构](https://arxiv.org/html/2607.24653v2)

真实路由带相关性且分布不均。热点既能抬高少数专家的复用，也会把请求堆爆在同一张 rank 上。线上排查建议盯四个数：逐层专家直方图、每卡不同专家数、rank 最大接收量，以及 Dispatch/Combine 的尾延迟。合批上限要卡 TPOT（平均每输出 token 的时间）和逐 token 间隔尾部。开了投机解码，还要把「参与验算的 token 数」和「最终被接受的有效输出」分开记账。

小批量吃亏的结论也有反例，关键看部署形态。MegaScale-Infer 把多个注意力实例的专家批次聚到一起，再用微批重叠通信。它在 Ampere 集群上跑 BF16 317B Scaled-MoE，TPOT 卡在 150 ms、输入和输出中位数分别是 571 和 159 token，每卡解码吞吐做到了 TensorRT-LLM 的 1.90 倍。这验证了跨实例聚合能救回专家复用；这套收益落在中短上下文 317B BF16 上，换到 K3 的长上下文交互流量，还要用对应负载再测一轮。[MegaScale-Infer v2，§7](https://arxiv.org/html/2504.02263v2)

## 四、并行边界怎么选？先数跨边界发生了几次

| 并行方式 | 切分对象 | 需要核算的通信 |
| --- | --- | --- |
| PP（流水线并行） | 不同层组 | stage 边界激活、跨层依赖、末段到下一步解码的依赖、流水线气泡 |
| TP（张量并行） | 同一层张量 | 高频集合通信及它对小批量步延迟的拖累 |
| EP（专家并行） | 路由专家权重 | 每个 MoE 层的 dispatch/combine、热点 rank 和跨域占比 |
| DCP（解码上下文并行） | 解码时的上下文读取与状态 | KV 实际分片或复制、部分注意力结果归并、负载均衡 |

算笔字节账。在 K3 里，假设每份路由副本单独发送，dispatch 的 3584 维 latent 激活占 1 字节/元素，combine 返回同维 2 字节/元素。每个 token 过一层 MoE 的路由载荷是 `16 × 3584 × (1 + 2) = 172,032 B`。而一条只传 7168 维 BF16 隐状态的 PP 边界只要 14,336 B/token。同样假设下，前者是后者的 12 倍，而且每过一层 MoE 都要重来一次。要是能把 90% 路由锁在高速域内、只让 10% 跨出去，跨域载荷立刻压到约 17.2 kB/token/层。实际系统还会合并同目的地发送，或在目的地聚合返回。这里算的是逻辑有效载荷；抓线上数据时，把物理字节和收发合并计数拆开看。[Kimi K3 的 Stable LatentMoE](https://arxiv.org/html/2607.24653v2)

此外，K3 的 PP 边界未必只有一条 hidden 向量。Block AttnRes 允许后续模块回头访问前面块的表示。切分阶段前，要确认实现怎么留存或转发这些状态，把多出来的跨段流量量出来。显存容量按最挤的 rank 和 stage 算：93 层切成四段，MLA、KDA、专家和词嵌入很难分得绝对均匀。[Kimi K3 技术报告 §2.2](https://arxiv.org/html/2607.24653v2)

整柜互联的价值就在这里。HGX B200 和 B300 都是 8 卡节点，NVIDIA 参考规格分别列出 180 GB 和 288 GB HBM/卡，HBM 带宽峰值均标最高 8 TB/s/卡。GB200 NVL72 把 72 张 GPU 塞进同一 NVLink 域，切分器能在更大池子里摊开专家，同时把跨域路由压低。规格书上的整柜总带宽和单卡峰值属于物理上限；实际跑出来的 all-to-all 有效带宽和延迟，还得看拓扑、路由分布和通信库实现。[HGX 参考架构](https://docs.nvidia.com/enterprise-reference-architectures/hgx-ai-factory/latest/components.html) · [GB200 NVL72 规格](https://www.nvidia.com/en-us/data-center/gb200-nvl72/)

## 五、重算一次 PP 的 KV 容量交叉点

把权重和状态拉进同一个 stage 来算。设整模型权重为 `W`，流水线共 `P` 段。假设各段均分权重和每 token 状态，每个逻辑前缀在单段只留一份物理副本；`c` 是整模型每 token 线性缓存字节数，`U(P)` 是这段保留的去重活跃位置数：

```text
stage HBM ≈ W/P + c × U(P)/P
          + 递推状态与检查点 + 运行缓冲 + 传输暂存 + 裕量
```

如果全机在途负载固定，`U(P)` 基本不变，加 PP 段数能同时切分权重和线性缓存。反过来，如果为了填满更深的流水线，每多一段就要多常驻一批微批，`U(P)` 会跟着 `P` 一起涨，线性缓存项就拉平了——加卡只摊薄权重，不救 KV 显存。真实流水线里，队列设计、状态存活时间、部分前缀共享、目标页预取、KDA 快照保留、KV 头复制和传输分块都会挪动这个交叉点。

看一组假设算例：取 `W = 1,400 GB`、`c = 70 kB/token`（十进制），只计权重和线性缓存。中间列固定每 stage 管理 200 万个按整模型折算的位置；右列假设每多一段就多驻留一个 200 万位置的微批。

| PP | 固定 U 为 200 万，单 stage | U 随 PP 增长，单 stage |
| ---: | ---: | ---: |
| 4 | 350 + 35 = 385 GB | 350 + 140 = 490 GB |
| 8 | 175 + 17.5 = 192.5 GB | 175 + 140 = 315 GB |
| 16 | 87.5 + 8.75 = 96.25 GB | 87.5 + 140 = 227.5 GB |

SemiAnalysis 文中的 140 GB 正好等于 `70 kB × 200 万`。落到单 stage 上，要么 70 kB 已经是单 stage 数值，要么队列规模里已经乘掉了层切分因子。文中 280 GB 还假设了两套同样大的状态同时驻留；如果改用小块流式换入，只需算同时在途的那几块。由此得出的 400–500 GB 是原文的容量情景，落地选型前先把在途负载、分片方式、传输窗口和运行缓冲钉死。至于原文里「约 80 GB/卡」，它来自另一组 K3 模拟前沿，分母也不同。[原文 §14 与 Figure 28](https://newsletter.semianalysis.com/p/computation-and-data-movement-for)

## 六、Blackwell 模拟曲线和公开 K3 测试，答的是同一个问题吗？

原文在 16–64 卡候选空间里模拟 B200、B300 和 GB200。8k/32k 冷 Prefill 前沿集中在 PP4；127k 命中加 1k Midfill 的低延迟侧，GB200 出现了 PP1 搭 TP2/4 的候选；8k/32k Decode 的高吞吐端倒向更宽的 EP 和更简单的注意力实例。后续图表沿着这条前沿看能耗、HBM 驻留和峰值网络流量。按每 1,000 个输出 token 算的解码能耗，以及多数前沿点约 80 GB/卡的驻留估计，都建在这套模拟的负载、容量和硬件模型之上。[原文 Blackwell 模拟，Figures 26–29](https://newsletter.semianalysis.com/p/computation-and-data-movement-for)

对照一组公开的 NVIDIA Dynamo + SGLang Kimi-K3 配方。它回放 Agentic trace 的 15% 子集，搭配合成投机接受长度。下表沿用厂商报告数据；这里的 GB300 是该配方中的 Grace Blackwell 平台，原文另外模拟的是 HGX B300。

| 平台与构型 | 并发 | 系统输出 tok/s/GPU | 用户输出 tok/s，P50 | TTFT，P50 |
| --- | ---: | ---: | ---: | ---: |
| GB200，2 个聚合 worker | 28 | 32.9 | 56.1 | 0.828 s |
| GB200，2P1D | 24 | 29.3 | 77.9 | 3.090 s |
| GB300，2 个聚合 worker | 36 | 91.3 | 55.6 | 0.486 s |
| GB300，1P1D | 18 | 62.0 | 77.6 | 4.793 s |

四行测的是同一代 K3，对应不同的并行构型和并发点。拿 GB200 这组来说，从聚合切到 2P1D，用户中位出字速度涨了约 39%，中位首字延迟拉长到 3.73 倍，每卡系统输出反而少了约 11%。这四行里并发和并行构型同时在变，配方表也只给了中位数，没给尾部和重复区间。它清楚展示了三个核心指标会各走各的；想剥离 KV 传输的单独开销或校验整条模拟前沿，得固定并发另做对照。[NVIDIA Dynamo 配方与测试口径](https://docs.nvidia.com/dynamo/dev/recipes/kimi-k3#performance-results)

测能效同理：在同一采样边界内积分墙上功耗，除以达标请求数或输出 token 数，Prefill 卡、Decode 卡和缓存设施全都要入账。拿 GPU 标称功率乘耗时，只够当粗略代理。Agent 负载还得把输入、新算输入、已缓存输入、有效输出四笔账分开记，否则两套方案看着「总 token/s」接近，用户侧出字速度和账单却差了一大截。[AgentX 的请求级与缓存层级指标](https://inferencex.semianalysis.com/blog/agentx-inferencexv3-does-cuda-moat)

## 七、用什么实验决定集群怎么建？

我会把聚合式分块 Prefill、同机架内 P/D 分离、跨域 P/D 分离拉进同一组基准里横评。DistServe 用 TTFT 和 TPOT 双约束定义了 goodput，Sarathi-Serve 则证明聚合式分块并批也能压住相互干扰。Decode Attention/FFN 分离要单拎成一个变量：它在每层都可能多加一次往返，换来的是跨多个注意力实例汇聚专家批次的机会。[DistServe](https://www.usenix.org/conference/osdi24/presentation/zhong-yinmin) · [Sarathi-Serve](https://www.usenix.org/conference/osdi24/presentation/agrawal) · [MegaScale-Infer](https://arxiv.org/html/2504.02263v2)

| 决策 | 最小有效对照 | 支持改变配置的观测 |
| --- | --- | --- |
| 要不要单列 Midfill 池 | 固定输入版本与到达轨迹，分别扫 8k/32k 冷请求和 127k+1k 续轮，复测 HBM 命中、主机命中与远端回载 | 续轮量足够，隔离后尾部改善，回载与排队没吃光节省 |
| EP 要不要跨高速域 | 相同模型、精度、负载与卡数，对比 stage 内 EP 与跨域 EP，记录真实路由 | 专家 HBM 读和最慢 rank 计算的下降，盖得过新增 dispatch/combine 暴露时间 |
| 该加 HBM 容量还是带宽 | 扫上下文长度与可用 KV 配额，按实际布局记录分片、热点卡和回载 | 加容量能减少换入或抬高可接纳并发；活跃集已经放下而 Decode 带宽打满时，优先加带宽或优化后端 |
| P/D 是否值得扩池 | 固定总资源与 SLO，扫请求到达率并重放峰值或成组工具回包 | 联合满足 TTFT/TPOT 的每卡每秒请求数上升，拒绝率、P95/P99 和预算内成本也过线 |

调度压测必须覆盖成组请求一齐返回、长输出占死 Decode 槽，以及外部缓存回载变慢。如果就绪队列只按请求数限流，一批长上下文在下游接手前就能把暂存吃满。更稳的做法是同时按请求数、已就绪状态字节和下游可用容量控水位。每步调度只管就近放置和准入，跨池扩缩容看一段窗口里的积压与服务率并留迟滞。压测时重点盯一个恶性循环：输入填充停发 → Decode 断粮 → 随后诱发新一轮回载拥堵。[SemiAnalysis 关于调度反馈的分析](https://newsletter.semianalysis.com/p/computation-and-data-movement-for) · [Mooncake 的过载处理](https://www.usenix.org/conference/fast25/presentation/qin)

采购前先把三条曲线量出来：活跃状态随并发的增长、跨域通信每步的暴露时间，以及达标延迟下每卡每秒完成的请求数。K3 的混合状态和稀疏路由会把这些拐点挪到新位置。先找准卡死服务的那一个拐点，再决定把钱砸向更大显存、更宽互联域，还是干脆重新切分现有 GPU 给不同阶段。
