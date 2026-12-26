---
layout: post
title: "前沿 MoE 推理贵在哪？从 Kimi K3 的上下文、专家路由到整柜互联"
date: 2026-11-30T20:00:00+08:00
last_modified_at: "2026-11-30"
summary: "深读 SemiAnalysis 的 MoE 推理长文，用 Kimi K3 拆出 KV 容量、专家访存和跨域通信三笔账，再对照公开部署数据，解释何时值得做 P/D 分离或扩大高速互联域。"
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
lang: zh-CN
version_of: /2026/11/30/moe-inference-data-movement/
permalink: /2026/11/30/moe-inference-data-movement/v1/
alternate: /en/2026/11/30/moe-inference-data-movement/v1/
---

同一个 Agent 接着一段 127k token 的历史写下一步，服务端也许只需把新来的 1k token 送过模型，却仍要找回旧状态，并让这 1k 个新位置读取相关的历史。在随后的逐字生成中，长上下文又会反复进入注意力的关键路径。在专家层，每个 token 只挑少数专家，吞吐却取决于同一轮有多少 token 能共用专家权重，以及最慢的接收卡要处理多少路由。

这就是 SemiAnalysis 长文对推理架构最有价值的切分。**决定硬件配置的是每个阶段要从哪里读多少字节、这些字节能复用几次，以及搬运是否挡住下一个 token。** 这也解释了为什么高缓存命中率、更多 HBM 和更宽的专家并行域，都可能在某一类流量上很值钱，在另一类流量上收益有限。

本文从「6点关机」2026 年 10 月 2 日刊发的中文转述网页存档，追溯到 Tanj Bennett、Bryan Shan、Dylan Patel 和 Lynn Shen 的 9 月 21 日英文原文。下文以 **Kimi K3** 技术报告 v2 和相应公开实现为核对基线。原文 Blackwell 曲线是作者模拟，本文的容量与通信数字是可复算的估算，部署数字来自 NVIDIA 的公开配方。本文未独立运行 GPU 基准或复现原文模拟器。 [英文原文](https://newsletter.semianalysis.com/p/computation-and-data-movement-for) · [Kimi K3 技术报告 v2](https://arxiv.org/html/2607.24653v2)

## 一、同是 128k 输入，为什么服务端得到三种工作？

冷请求一次送入 128k token，续轮请求用 127k 已缓存前缀加 1k 新 token，Decode 某一步则可能面对同样长的历史、每条请求只推进一个新位置。它们的上下文长度相近，能并行处理的新位置数差了几个数量级。SemiAnalysis 把后两种解码开销也分开看。 [原文关于工作阶段的讨论](https://newsletter.semianalysis.com/p/computation-and-data-movement-for)

| 工作阶段 | 主要的数据或计算 | 决定这一阶段性能的变量 |
| --- | --- | --- |
| 冷 Prefill | 为新输入生成状态，许多位置共同摊销模型权重读取 | 新 token 数、分块大小、注意力形式和实际算力利用率 |
| Midfill（续轮填充） | 恢复可复用前缀，用新增位置读取历史并追加状态 | 前缀长度、新增长度、命中层级、回载与计算能否重叠 |
| Decode 注意力 | 每条序列推进一个或少数位置，读取请求相关的状态 | 有效扫描长度、KV 精度、分片与共享前缀实现 |
| Decode 专家 | 逐层派发激活、读专家权重、回收并合并输出 | 每专家实际 token 数、最忙 rank、通信完成前的暴露时间 |

对全局因果注意力，已有前缀长为 `L`、新增块长为 `m` 时，该块要处理约 `m × L + m × (m + 1) / 2` 对 query–key 位置。把 127,000 和 1,000 代入，该层仍有约 **1.275 亿对**，冷 128,000 输入约 **81.921 亿对**。前缀复用跳过了先前 127k 个 query 的计算，新增 query 仍依赖历史 key。这个算式只计位置对，无法直接换算为 HBM 读流量或 TTFT（首 token 延迟），内核分块、状态压缩和并行切分都会改变实际耗时。

原文模拟一节用局部注意力概括了部分层的状态节省。按模型报告，K3 同时使用 **24 层全局 MLA、69 层 KDA**。全局 MLA 仍要接触历史，KDA 可以由递推状态继续推进。把所有层都视作长上下文全扫描，会高估 KDA 的历史访问成本。用 KDA 的固定状态代表整模型，也会低估 MLA 的增长开销。Midfill 因而值得在负载和计时中单列，是否另配一池 worker 要由流量与交接成本决定。 [Kimi K3 技术报告 §2.1、表 1](https://arxiv.org/html/2607.24653v2)

## 二、缓存命中之后，先问命中了哪一种状态

LMSYS 在 K3 的 Day-0 实现中披露了两种截然不同的分配粒度。**MLA** 随 token 追加，**KDA** 的工作状态每步更新，能被安全复用的是特定前缀位置的快照。请求在两个快照之间分叉时，实现可以从上一个快照恢复再重放一段。对于带滑窗的其他模型，还要考虑窗口内状态是否仍然可用。因此，前缀 token 匹配、各类状态实际可恢复、目标 worker 已经持有数据，需要各自计数。 [K3 的状态移动与检查点](https://www.lmsys.org/blog/2026-07-27-kimi-k3-day0-support/) · [Unified Radix Cache 的复用规则](https://www.lmsys.org/blog/2026-08-11-unified-radix-cache/)

**容量估算。** K3 配置的 MLA latent rank 是 512，采用 NoPE。如果只计每层每位置的一份 BF16 压缩向量，24 层合计 `24 × 512 × 2 = 24,576 B/token`，即 **24 KiB/token**。127,000 个位置对应 **3.12 GB** 的逻辑 MLA 数据。这个数只涵盖该表示的单份向量，实际还要按后端核算量化元数据、对齐、复制和并行分片。LMSYS 在自己的实现说明中给出约 **27 KB/token** 的 MLA 块量级，以及 TP=8 配置下、覆盖 69 层的约 **54 MB/请求** KDA 状态块量级。两者的分配作用域需按实现核对，不能直接拿这两个数字相加当成单卡占用。 [公开 checkpoint 配置](https://huggingface.co/moonshotai/Kimi-K3/blob/main/config.json) · [LMSYS 的分配粒度](https://www.lmsys.org/blog/2026-07-27-kimi-k3-day0-support/)

**回载估算。** 若目标端缺少上述 3.12 GB，关键路径有效聚合吞吐为 40 GB/s，搬完这些逻辑字节至少需要约 **78 ms** 的传输时间。若复用布局一致、目标端只缺 1,000 个 token 的 MLA 后缀，同一模型下是 **24.6 MB、约 0.61 ms**。两例均未计 KDA 快照、页表、排队和注册开销，也未扣除与计算重叠的时间。这里真正可调的是目标端缺失的字节数。网络带宽翻倍能省约 39 ms，已有前缀就地复用则可能把大部分传输移出请求路径。

缓存可以同时保持几份。HBM 留给正在被读取或很快要复用的数据，主机内存和远端存储吸收较冷的状态。路由时应比较 **等候本地热副本**、**回载后运行**、**重算后运行** 三种完成时间。重算可从已经可用的较短前缀启动。数据已经在 SSD 或远端 DRAM 时，评估的是载入到可计算为止的时间。Mooncake 的生产经验支持用分层缓存和缓存感知调度提高承载能力，实际收益随负载与缓存复用条件变化。 [Mooncake，FAST 2025](https://www.usenix.org/conference/fast25/presentation/qin)

## 三、专家稀疏到什么程度，批处理才会失效？

K3 有 **2.78 万亿总参数、1042 亿激活参数**。一个 MoE 层为每个 token 从 896 个路由专家中选 16 个，另有共享专家。低激活参数量减少每个 token 的理想计算量。整批触及多少份专家权重，还要看这些选择重叠多少。 [Kimi K3 技术报告 §2.3、表 1](https://arxiv.org/html/2607.24653v2)

做一个可复算的基线。假设每个 token 独立、均匀地从 `E = 896` 个专家中选 `k = 16` 个不同专家，`B` 个 token 预计触及 `E × [1 − (1 − k/E)^B]` 个不同专家。用总指派数 `B × k` 除以这个期望，可近似看出权重读一次能摊给多少 token。

| 单层参与路由的 token 数 B | 预计命中的不同专家数 | 总指派数 ÷ 预计命中的专家数 |
| ---: | ---: | ---: |
| 1 | 16 | 1.00 |
| 5 | 77.2 | 1.04 |
| 32 | 392.6 | 1.30 |
| 128 | 806.7 | 2.54 |
| 1,024 | 约 896 | 18.29 |

这张表解释了为何 5 个短步请求即使合批，专家权重也很难摊薄，以及为何 1k token 的续轮输入已可能给 Grouped GEMM 提供另一种执行形态。用 K3 路由专家的维度 `d = 3584`、`m = 3072` 再看一层，三次线性投影按一次乘加记 2 FLOPs，约为 **66.1 MFLOPs/指派**。只计 4-bit 权重主体、每个专家权重在本批理想读取一次，权重约 **16.5 MB/专家**，对应权重流量口径下约 **4 × n FLOPs/B**，`n` 为该专家处理的 token 数。量化尺度、激活、输出和重复读会降低这个算术强度，芯片缓存已命中时 HBM 读流量又会变化。 [K3 路由专家维度与结构](https://arxiv.org/html/2607.24653v2)

现实中，路由是相关且非均匀的，热点会增加少数专家的复用，也可能堆积到同一 rank。决策时应记录逐层专家直方图、每卡不同专家数、rank 最大接收量和 Dispatch/Combine 的尾部。合批上限要看 TPOT（平均每输出 token 的时间）和逐 token 间隔尾部。投机解码还会改变每轮参与验算的 token 数，验算后最终被接受的才进入有效输出吞吐。

已有可观察的反例说明小批量的结论不能脱离部署形态。MegaScale-Infer 从多个注意力实例汇聚专家批次，并用微批重叠通信。其 317B Scaled-MoE 在 Ampere 集群、BF16、TPOT 约束 150 ms 的实验中，相对 TensorRT-LLM 报告 **1.90 倍每 GPU 解码吞吐**，负载输入和输出中位数分别为 571 与 159 token。这个结果验证了跨实例聚合可以提高专家复用，K3 的长上下文交互收益仍需在相应负载下验证。 [MegaScale-Infer v2，§7](https://arxiv.org/html/2504.02263v2)

## 四、并行边界怎么选？先数跨边界要发生几次

| 并行方式 | 切分的对象 | 需要实际核算的通信 |
| --- | --- | --- |
| PP（流水线并行） | 不同层组 | stage 边界激活、跨层依赖、最后一段到下一次解码的依赖，以及流水线气泡 |
| TP（张量并行） | 同一层张量 | 高频集合通信，及其对小批量步延迟的影响 |
| EP（专家并行） | 路由专家权重 | 每个 MoE 层的 dispatch 和 combine，热点 rank 和跨域占比 |
| DCP（解码上下文并行） | 解码时的上下文读与状态 | KV 的实际分片或复制、部分注意力结果归并、负载平衡 |

**字节估算。** 以 K3 为例，假设每个路由副本单独发送，dispatch 的 3584 维 latent 激活占 1 字节/元素，combine 返回同维向量，占 2 字节/元素。每 token 每 MoE 层的路由载荷为 `16 × 3584 × (1 + 2) = 172,032 B`。一条只传 7168 维 BF16 隐状态的 PP 边界则是 **14,336 B/token**。前者在这一假设下为后者 **12 倍**，而且可在每个 MoE 层反复发生。若只有 10% 的路由副本跨出高速域，前者的跨域载荷就降到约 **17.2 kB/token/层**。实际系统还可能合并同目的地的发送或在目的地聚合返回。这里计逻辑有效载荷，现场测量还要区分线上的物理字节和发送加接收计数。 [Kimi K3 的 Stable LatentMoE](https://arxiv.org/html/2607.24653v2)

K3 也提醒我们不能把 PP 边界永远当成一条 hidden 向量。Block AttnRes 允许后续模块访问先前块的表示。做层组切分时，需要查看实现怎样保留或转发这些状态，测出额外的跨段载荷。容量还应按最紧张的 rank 和 stage 入账；93 层的模型切成四段，实际的 MLA、KDA、专家、词嵌入等资源未必分得一样。 [Kimi K3 技术报告 §2.2](https://arxiv.org/html/2607.24653v2)

这就给整柜互联一个具体解释。HGX B200/B300 都是 8 卡节点，NVIDIA 参考规格分别列出 **180 GB、288 GB HBM/卡**，两者 HBM 带宽都标为最高 **8 TB/s/卡**。GB200 NVL72 将 **72 张 GPU** 放进同一 NVLink 域。更大的高速域允许切分器在更多卡之间放专家，同时压低跨域比例。规格表的整柜总带宽和单卡接口峰值是物理口径，all-to-all 的有效带宽和延迟还由拓扑、路由分布与实现决定。 [HGX 参考架构](https://docs.nvidia.com/enterprise-reference-architectures/hgx-ai-factory/latest/components.html) · [GB200 NVL72 规格](https://www.nvidia.com/en-us/data-center/gb200-nvl72/)

## 五、重算一次 PP 的 KV 容量交叉点

把权重和状态都放到同一个 stage 的作用域来算。设整模型权重为 `W`，PP 有 `P` 段。为说明机制，暂假设各段均分权重和每 token 状态，每个逻辑前缀只计其在该段的唯一物理副本。令 `c` 为跨全模型合计的每 token 线性缓存字节，`U(P)` 为这个 stage 要保留的去重后活跃状态位置数，得到下面的近似式。

```text
stage HBM ≈ W/P + c × U(P)/P
          + 递推状态与检查点 + 运行缓冲 + 传输暂存 + 裕量
```

当关注的在途负载固定，`U(P)` 可以近似不变，PP 继续切分线性缓存。当为了填满更深的流水线，常驻微批数随 `P` 一起增加，`U(P)` 就可能近似正比于 `P`，stage 的线性缓存项于是趋平。实际管线要看工作队列和状态存活时间。部分前缀共享、提前预取目标页、KDA 快照保留、KV 头复制，以及传输分块，都会改变交叉点。

以下为**假设算例**。取 `W = 1,400 GB`、`c = 70 kB/token`，按十进制容量。如果固定是每 stage 管理 200 万个全模型口径的位置，结果是中间列。如果每加一段，为填满管线就多驻留一个 200 万位置的微批，结果是右列。两列均只计权重和线性缓存。

| PP | 固定 U 为 200 万，单 stage | U 随 PP 增长，单 stage |
| ---: | ---: | ---: |
| 4 | 350 + 35 = 385 GB | 350 + 140 = 490 GB |
| 8 | 175 + 17.5 = 192.5 GB | 175 + 140 = 315 GB |
| 16 | 87.5 + 8.75 = 96.25 GB | 87.5 + 140 = 227.5 GB |

原文的 **140 GB** 可由 `70 kB × 200 万` 得到，应用于同一个 stage 时，70 kB 要么是该 stage 的每 token 口径，要么其活跃队列规模已经吸收了层切分因子。**280 GB** 还要求两套同样大的状态同时驻留。按小块流式换入的实现，应计额外同时在途的块。由此估出的 **400–500 GB** 是原文的容量情景，实际选型需要先确定在途负载、分片、转移窗口与运行缓冲。原文的「约 80 GB/卡」来自另一组 K3 模拟前沿，也对应不同的分母。 [原文 §14 与 Figure 28](https://newsletter.semianalysis.com/p/computation-and-data-movement-for)

## 六、Blackwell 的模拟曲线，和公开 K3 测试说的是同一件事吗？

原文用 16–64 卡的候选配置模拟 B200、B300 和 GB200。8k/32k 冷 Prefill 的前沿集中于 PP4，127k 命中加 1k 的 Midfill 低延迟侧，GB200 出现 PP1 的 TP2/4 候选。8k/32k Decode 的高吞吐端则倾向更宽 EP 和更简单的注意力实例。后续图从能耗、HBM 驻留和峰值网络流量观察这组延迟与吞吐前沿。按 1,000 个输出 token 计算的解码能耗，以及多数前沿点约 80 GB/卡的驻留估计，都依赖模拟的负载、容量和硬件模型。 [原文 Blackwell 模拟，Figures 26–29](https://newsletter.semianalysis.com/p/computation-and-data-movement-for)

用公开的 **NVIDIA Dynamo + SGLang Kimi-K3** 配方作独立参照。它回放 Agentic trace 的 15% 子集，使用合成投机接受长度。下表保留厂商报告口径，GB300 是配方中的 Grace Blackwell 平台，原文另有一组 HGX B300 模拟。

| 平台与构型 | 并发 | 系统输出 tok/s/GPU | 用户输出 tok/s，P50 | TTFT，P50 |
| --- | ---: | ---: | ---: | ---: |
| GB200，2 个聚合 worker | 28 | 32.9 | 56.1 | 0.828 s |
| GB200，2P1D | 24 | 29.3 | 77.9 | 3.090 s |
| GB300，2 个聚合 worker | 36 | 91.3 | 55.6 | 0.486 s |
| GB300，1P1D | 18 | 62.0 | 77.6 | 4.793 s |

这四个点都为同一代 K3，代表不同部署配方和并发点。以 GB200 为例，从表中的聚合点换到分离点，用户中位出字速度提高 **约 39%**，中位首字延迟变为 **3.73 倍**，每卡系统输出下降 **约 11%**。并发和并行配置一同变化，配方表没有给出这四行的尾部结果或重复性区间。因此这些数字说明三项指标可以朝不同方向移动，无法用来单独估计 KV 传输的因果效应，也无法验证模拟的全前沿。 [NVIDIA Dynamo 配方与测试口径](https://docs.nvidia.com/dynamo/dev/recipes/kimi-k3#performance-results)

同理，能效要用同一采样边界的墙上功耗积分，除以满足 SLO 的请求或输出 token，并把 Prefill 卡、Decode 卡及缓存基础设施计入资源账。用 GPU 标称功率乘耗时只能得到代理估计。在 Agent 负载下还需要保留输入、新算输入、已缓存输入、有效输出各自的计数，才能解释为什么两个方案的「总 token/s」接近，用户侧出字和成本却相差很大。 [AgentX 的请求级与缓存层级指标](https://inferencex.semianalysis.com/blog/agentx-inferencexv3-does-cuda-moat)

## 七、用怎样的实验决定集群该怎么建？

先把**聚合式分块 Prefill、同机架内 P/D 分离、跨域 P/D 分离**放进同一组比较。DistServe 给出了按 TTFT 和 TPOT 双约束衡量 goodput 的方法，Sarathi-Serve 展示了聚合式分块与并批也能控制干扰。把 Decode Attention/FFN 分离再作为独立变量，因为它在每层都可能加入一次往返，而且可以汇聚多个注意力实例的专家批次。 [DistServe](https://www.usenix.org/conference/osdi24/presentation/zhong-yinmin) · [Sarathi-Serve](https://www.usenix.org/conference/osdi24/presentation/agrawal) · [MegaScale-Infer](https://arxiv.org/html/2504.02263v2)

| 决策 | 最小有效对照 | 支持改变配置的观测 |
| --- | --- | --- |
| 要不要单列 Midfill 池 | 固定输入版本与到达轨迹，分别扫 8k/32k 冷请求和 127k+1k 续轮，复测 HBM 命中、主机命中与远端回载 | 续轮量足够，隔离后尾部改善，并且回载与排队没有吃掉节省 |
| EP 要不要跨高速域 | 相同模型、精度、工作负载与卡数，对比 stage 内 EP 与跨域 EP，记录真实路由 | 专家 HBM 读和最慢 rank 的计算下降，足以覆盖新增 dispatch/combine 暴露时间 |
| 该加 HBM 容量还是带宽 | 扫上下文长度与可用 KV 配额，按实际布局记录分片、热点卡和回载 | 容量增加能减少换入或改善可接纳并发。若活跃集已经放下而 Decode 带宽饱和，带宽或后端优化更可能有效 |
| P/D 是否值得扩池 | 固定总资源与 SLO，扫请求到达率并重放峰值或成组工具回包 | 联合满足 TTFT/TPOT 的请求每秒每卡增加，拒绝率、P95/P99 和预算内成本也达标 |

调度压测要覆盖请求一齐返回、长输出挤占 Decode 槽、外部缓存回载变慢等情形。就绪队列只按请求数限流时，一批长上下文可以在下游接手前就占满暂存。更实用的是同时按**请求数、已就绪状态字节和下游可用容量**控水位。每步调度处理就近放置与准入，跨池扩缩容根据一段时间的积压与服务率决定，并保留迟滞。用压测验证会不会出现输入填充停发、Decode 断粮、随后引发新一轮回载拥堵的循环。 [SemiAnalysis 关于调度反馈的分析](https://newsletter.semianalysis.com/p/computation-and-data-movement-for) · [Mooncake 的过载处理](https://www.usenix.org/conference/fast25/presentation/qin)

采购前可以先量出 **活跃状态随并发的增长、跨域通信每步的暴露时间，以及达到延迟目标时每卡每秒完成的请求数**。K3 的混合状态和路由稀疏性会移动这些指标的拐点。先确认哪个拐点限制了服务，再决定增加显存、拓宽互联域，还是把同一批卡重新分给不同阶段。
