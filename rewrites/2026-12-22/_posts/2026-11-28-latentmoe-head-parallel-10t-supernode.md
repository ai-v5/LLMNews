---
layout: post
title: "MAGI-2 的 Head Parallel，能把 10T 模型需要的超节点做小吗？"
date: 2026-11-28T09:21:30+08:00
summary: "拆解 Multi-Head LatentMoE、MAGI-2 和 Kimi K3，算清 HP×EP 通信账与 10T–40T 状态分片。动态专家域可以缩小，但权重、梯度和长上下文仍离不开最快互联。"
last_modified_at: "2026-12-22"
section: explainer
label: "训练系统解读"
tags: [LatentMoE, Head Parallel, 专家并行, FSDP, MAGI-2, 超节点]
demo: false
sources:
  - title: "Cui 等：Multi-Head LatentMoE and Head Parallel"
    url: "https://arxiv.org/pdf/2602.04870"
  - title: "HP 原论文公开实现"
    url: "https://github.com/kerner-lab/Sparse-GPT-Pretraining"
  - title: "Sand.ai：MAGI-2 480B 官方发布"
    url: "https://sand.ai/blog/magi-2/"
  - title: "Sand.ai：MAGI-2 Preview 架构与训练系统"
    url: "https://sand.ai/blog/magi-2-preview/"
  - title: "Moonshot AI：Kimi K3 技术报告"
    url: "https://arxiv.org/abs/2607.24653"
  - title: "NVIDIA：Generalized Tensor Parallelism"
    url: "https://arxiv.org/abs/2611.32057"
---

小 HP 配中等 EP，确实能把必须全速互通的动态专家域缩小，却不会自动缩掉整个 10T+ 训练对高速互联的需求。真正被推翻的旧前提只有一个：所有存专家的卡都得互相做动态 All-to-All。专家状态分片、长序列 CP，以及多组通信并发时的总带宽，这几笔账一张都少不了。对下一代超节点，更有价值的做法是按流量类型分层定规格、保留多种映射空间，别再把一块固定大域当成所有负载的唯一模板。

先把证据坐标摆清楚。多头路由已有纯文本预训练证据，低维 LatentMoE 也进了数万亿参数语言模型；但「分头独立专家库 + HP」在 10T 文本模型上是不是最优解，公开结果还没有给出答案。Kimi K3 和 MAGI-2 正好各证了一端。

## 1. 先分清三件事：低维专家、独立 MoE 头、Head Parallel

![HP2 前向示意：源 A/B 各自降维切头，头 0 收 A₀、B₀，头 1 收 A₁、B₁；头内选专家合并后，逆向交换把头片送回源卡拼接。]({{ '/assets/latentmoe-hp-module-flow.svg' | relative_url }})

*按每个张量的去向读图。设 latent 总宽为 2d，图中只画了 routed 分支，且假定该头专家已完整驻留或收拢；混合 HP×EP 时，头内 Top-k 与 combine 之间还要插入动态 dispatch 和回传。* [查看原图]({{ '/assets/latentmoe-hp-module-flow.svg' | relative_url }})。

| 方法 | 数据流 | Top-k 动态通信在哪里 |
|---|---|---|
| 标准 MoE + EP | 全宽 token 选专家，送往各目的 rank 后按权重合并 | EP 域；发往同一目的地的副本可合并 |
| 单头 LatentMoE + EP | 先把 routed 分支压到低维，再对单一全局专家库选 Top-k；共享专家可保留全宽 | 仍在 EP 域，每份副本宽度变窄 |
| Multi-Head LatentMoE + 纯 HP | 投影后切成子向量，按静态 head ownership 交换，再在头内选专家 | 头专家完整驻留或算前收拢时，路由只影响本地执行 |
| Multi-Head LatentMoE + HP×EP | 先按头交换，再在同头的多个 rank 间分专家并执行 | 头片内照样有动态 EP，只有外层 HP 与 Top-k 脱钩 |

看 HP4 的具体形状。每个源 rank 有 N 个 token，投影宽 Dℓ，4 张卡各管一份头分片。源 rank 往每张目标卡发出 **N × Dℓ/4**；目标卡收到 **4N × Dℓ/4**，逻辑元素总数仍是 **N × Dℓ**——头变少了，但收齐了所有源的 token。专家算完后逆转置、拼回 token，再过输出投影。

[公开代码](https://github.com/kerner-lab/Sparse-GPT-Pretraining/blob/e9ea58cc83c8cca1f9f336c16b4085ceb0bdfab6/src/model/modules/ffwd/mh_moe_hp_nrt.py)里，投影后按目的 rank 排列，等长 split 显式传给 All-to-All，头数须是 HP rank 数的整数倍；[collective 封装](https://github.com/kerner-lab/Sparse-GPT-Pretraining/blob/e9ea58cc83c8cca1f9f336c16b4085ceb0bdfab6/src/model/ops/all_to_all.py)在反向把 input/output splits 对调。这份原型跑在默认 world group 上；论文里讨论的 HP×EP 组合尚未落成该仓库的生产实现。若各源有效 token 数不同，工程上还要补对齐、静态 padding 或变长 bucket。路由只固定逻辑 shape，物理网络排队和全模型逐比特复现仍需单独机制保障。

论文里的 O(1) 是相对于 Top-k 说的。总字节仍随 N 和 Dℓ 增长，参与者增加还会抬高启动成本、吃紧 bisection 带宽，并放大多租户干扰。固定 shape 也抹不平专家热点：纯 HP 下每个头收到同样多的 token、总 assignment 固定，可头内各专家的 M 照样波动；细粒度小 GEMM、临时 buffer 和路由排序会直接拉开各 rank 的完成时间。头内再切 EP，热点又会变回 rank 间的流量偏斜。

### 多头不是可无损切换的通信开关

每个头各带一套 router 和专家库，只能在本头子空间里选专家，一个头的闲置容量帮不到另一个头。输入／输出投影与共享分支能重新混合跨头信号，却恢复不出原来的全宽专家。切多头改的是模型本身——函数族、稀疏度、路由分布，连同专家量化和数学、代码、长上下文的表现都会跟着变，远超出系统配置调整的范围。

忽略偏置，设每头 E 个 SwiGLU 专家、头宽 d、专家中间维度 m，共 M 个头、每头选 k 个，则 routed 参数约 **3·M·E·d·m**，激活参数约 **3·M·k·d·m**，总投影宽 Dℓ=M·d。固定 Dℓ 和 m 时，增加头数不会把同一层的 routed 参数按 M 放大，但会增加独立专家单元数并加重 kernel 碎片。压低 Dℓ 后想补参数预算，得靠加大中间维度、专家数或层数，算账时要把这一侧一并计入。算子实现也各自走不同的路：原论文用片上 streaming top-k 加分块稀疏 FlexAttention 重写专家计算，MAGI-2 用 fused router、紧凑重排和 grouped SwiGLU，两边数据分别绑定各自的算子库。

## 2. MAGI-2 到底验证了什么？语言模型走到哪一步？

| 公开证据 | 已经验证 | 适用边界 |
|---|---|---|
| [Cui 等，HP 原论文](https://proceedings.mlr.press/v306/cui26c.html) | H100/NVLink；12 层纯文本 decoder、2K context、10B FineWebEdu token。4.2B 总/0.2B active：标准 EP 55.34h，MH-HP 34.41h；PPL 15.01/15.02；五项均值 45.30/45.17。细粒度变体 50.04h、14.82 PPL | 1.61× 反映整套架构加实现的综合提速；实验停在单机 H100、10B token，跨机 10T 和全量能力对齐仍待验证 |
| [MAGI-2 Preview](https://sand.ai/blog/magi-2-preview/) | 114B/6B active，模型宽 3072，12×256、每头 256 专家 Top-6，36 个稀疏层；跨机 IB 发静态头切片，机内 NVLink 做 ZeRO/FSDP 式状态分片 | 机内走的是状态 gather/reshard 而非动态 EP；这组头数和并行度只对应 Preview |
| [MAGI-2 旗舰](https://sand.ai/blog/magi-2/) | 480B/28B active、4T 预训练数据，HP+MagiFSDP、MagiMoE、MagiMuon。同总 FLOPs、各自最佳配置下，作者报告比单头 LatentMoE 训练速度约 +22% | 发布文省略了详尽配置、HP/EP/FSDP 组规模、网络计数器和复现包；损失图的 8-head 只是消融配置 |
| [Kimi K3](https://arxiv.org/abs/2607.24653) / [Nemotron 3 Ultra](https://research.nvidia.com/labs/nemotron/Nemotron-3-Ultra/) | K3 为 2.78T/104.2B active，7168→3584、896 routed/Top-16，单一 routed latent 空间，靠 MoonEP 动态冗余专家做平每 rank 执行量。Ultra 550B/55B active，采用 LatentMoE | 两例验证的是单头 latent 瓶颈在大型语言主干的可行性；K3 的 Per-Head Muon 针对注意力投影，与 MoE Head Parallel 是两回事 |

Preview 的规模换算一下很直观：3072 个专家单元远比 3072 个全宽专家轻。按每单元 3×256×1280 算，36 个稀疏层的 routed 权重约 **108.7B**；每个 token 走 12×6=72 个小单元，对应约 **2.55B** routed 参数（未计 attention、全宽共享等模块）。扩展到 10T 时，先问每头、每层有多少权重、在什么位置 materialize，比看见大专家数就直接排 EP 槽位更切要害。

比起那个峰值数字，MAGI-2 的流量切分更值得关注：把静态激活交换放到 IB 上，把层内高频状态收拢留在 NVLink。它的思路很直接——给两类 collective 安排不同等级的网络。MagiMoE 试图把共享专家、重算和 wgrad 与通信重叠；MagiMuon 按 head×expert 的小矩阵分布正交化工作，避开拼出一张包含所有专家的大矩阵。落地效率仍取决于分片有没有切断 Muon 矩阵以及运行时怎么调度，FP32 master 权重和优化器通信依然在账上。

往语言模型里铺开时，最先扩散的很可能是单头 LatentMoE、稳定路由与轻量分组，然后才是部分层的多头。如果高 Top-k、跨岛通信、长序列和小激活比例继续往上走，中间层的 MH-HP 会很有吸引力；纯文本侧已有先例，比如[早期 MH-MoE](https://arxiv.org/abs/2404.15045)。但视频 DiT 常见大 token 批次，语言模型的高并发训练和低并发自回归 decode 是两种形状：后者每头分到的 expert GEMM 更碎，HP 还得联系所有头 owner，训练跑赢了推理未必跟着快。更容易先落地的是逐层混合：关键层保留全局专家或全宽共享路径，其余层用低维分头；同算力下语言能力能不能守住，需要实测给出答案。

## 3. 算清外层和内层的字节：HP8×EP128 依然有 EP

![HP8×EP128：跨岛静态交换头切片，动态专家通信留在各自 EP128 岛内；1024 个逻辑位置并非一个动态 EP 域。]({{ '/assets/latentmoe-hp-traffic.svg' | relative_url }})

*按本文的 H×E 逻辑网格绘制，用于说明并行拓扑与流量分层。* [查看原图]({{ '/assets/latentmoe-hp-traffic.svg' | relative_url }})。

令 N 为 HP 前每 rank 本地 token 数，D 为 model width，Dℓ 为所有 head 的 latent 总宽，b 为线上字节/元素，H 为 HP 度，E 为每个头片的 EP 度。排一个 H×E 的二维 rank 网格 (h,e)：

1. 沿 h 交换：固定 e、跨 H 个 rank 发出各自的 head slice。
2. 沿 e 路由：固定 h、在 E 个 rank 间把头内 token 发给专家。
3. combine 逆序执行。反向有对应的两次交换；激活重算若重跑 collectives 则另计。

这里只算每 rank 注入的单向远端逻辑净荷，模型取均匀路由且不做同目的 rank 去重（略去 self、消息元数据、链路转发、对齐和临时搬运）。单方向公式如下：

- 普通 EP P：N·k·D·b·(1−1/P)。单头 LatentMoE 把 D 换成 Dℓ。
- 外层 HP H：N·Dℓ·b·(1−1/H)。
- 内层 EP E：rank 持有 H 倍 token、每个宽 Dℓ/H，合起来约 N·k_head·Dℓ·b·(1−1/E)。若每个 rank 持多头，把各头宽度加总。

所以头内 EP 的每卡字节不会再除以 H。省下来的量来自较窄的 latent，以及把动态通信锁在小岛里。优化过的平坦 EP 也不会总为 k 个专家发 k 份网络 payload：若 k 次目标落点在 P 个 rank 上近似独立均匀，远端不同目的 rank 数的期望是 (P−1)·[1−(1−1/P)^k]。节点去重、限节点路由、分层 relay 和低精传输都会改写真实账本。链路拥挤时要看每 rank 峰值、交换入口和割带宽，光盯均值会漏掉拥塞。

代入一组数：N=4096、D=8192、Dℓ=4096、k=k_head=8、BF16 通信。表里每行对应各自通信组的一个方向，物理链路上的叠加流量需另算；F+B 按同精度、无重算简化成 4 个方向。

| 交换 | 组规模 | 每 rank 一次方向 | F+B 四个方向 |
|---|---:|---:|---:|
| 平坦标准 EP | 1024 | 511.5 MiB | 2046 MiB |
| 平坦单头 latent EP | 1024 | 255.75 MiB | 1023 MiB |
| HP8 的外层静态交换 | 8 | 28 MiB | 112 MiB |
| 混合方案的内层 EP128 | 128 | 254 MiB | 1016 MiB |

物理上可以把 8 个 EP128 岛分别放进高速域，跨岛沿相同的 e 位置做 HP8。此时 1024 张卡组成同一 stage 的 expert ownership 网格，不再是一个 1024 卡动态 EP 域。代价是两个方向的 collective 都有 launch、重排、同步和延迟；8 个岛的 EP 端口和跨岛 HP 会不会争同一个注入口、会不会抢 CP 带宽，取决于映射和交换结构。这里的 H 和 E 刻画的是逻辑并行组与互联层级，硬件上既可以共用网络平面，也可以各自走隔离轨道。

## 4. 10T 状态账：能切小专家域，也可能换来很大的权重交换

![10T 参数算例，四种映射均为 256 个分片 rank、每卡 58.59 GB 持久态。EP8/Z4 单次权重 AG 为 2.93 GB/卡，纯 HP8/Z32 升至 30.27 GB/卡。]({{ '/assets/latentmoe-hp-state.svg' | relative_url }})

*按 12 B/参数和 BF16 权重模型估算；AG 为 all-gather，数值是单次单方向等效字节。* [查看原图]({{ '/assets/latentmoe-hp-state.svg' | relative_url }})。

先把训练里的四个域分开：

- 路由域：参与动态 dispatch/combine 的 rank 数，混合方案取 E。
- 权重唯一归属域：一个 pipeline stage 内，MoE 头和专家的逻辑 owner 覆盖 H×E；Z>1 时再对 owner 权重做物理切分。
- 状态分片域：用 Z 组对这个 owner 的权重、梯度和优化器状态分片。每个 Z 切片所在的 rank 仍参与激活计算，参数靠 AG 临时恢复。下表的 H×E×Z 是单个 stage 的 routed 逻辑放置规模，三轴可以落在不同速率的互联上，完整模型还要再加上其余模块。
- 序列通信域：CP/TP/PP/DP 各自对应不同流量与同步时机，有时复用 rank 轴，有时需独立资源。下面状态表先聚焦 routed 参数。

下面用一个能手算复现的理想模型拆账。把 10T 权重全按 routed 路径均匀分片，80 个等重层、PP8，每阶段 10 层。假设持久态按 **12 B/参数**配置：BF16 工作权重 2 B + BF16 梯度 2 B + FP32 master 4 B + FP32 单动量 4 B。实际集群还要另加 dense/共享层、repeat buffer、激活和临时 full weight，这组算式只核 routed 持久态的底账。每卡分到的 routed 持久态约为：

`12 × P_total / (PP × H × E × Z)`

令 W 为一个 owner 在单层负责的参数数目，此例 W=(10T/80)/(H×E)。若 Z>1、前向后立即 reshard，BF16 权重前向与反向各 gather 一次、BF16 weight grad reduce-scatter 一次；单方向单 rank 的理想环形等效字节为 `2W·(1−1/Z)`，三次合计 `6W·(1−1/Z)`。如果把权重留在 HBM 里，就能省掉第二次 gather，代价是多占显存；FP32 梯度、重算、跨域分层和协议开销都会改写这组数。

| 映射（每个 PP stage） | 路由 EP | 分片 ranks | 每卡持久态 | 本 rank 单层 owner 权重全量（BF16） | 一次 AG 等效注入/卡 |
|---|---:|---:|---:|---:|---:|
| 普通 EP256，Z1 | 256 | 256 | 58.59 GB | 0.98 GB | 无 Z 轴 AG |
| HP8×EP32，Z1 | 32 | 256 | 58.59 GB | 0.98 GB | 无 Z 轴 AG |
| HP8×EP16，Z2 | 16 | 256 | 58.59 GB | 1.95 GB | 0.98 GB |
| HP8×EP8，Z4 | 8 | 256 | 58.59 GB | 3.91 GB | 2.93 GB |
| 纯 HP8，Z32 | 无 | 256 | 58.59 GB | 31.25 GB | 30.27 GB |

同样占着 58.59 GB 持久态，动态 EP 可以从 256 降到 32，再压到 8，甚至清零，但背后的系统代价完全不同。第一阶段降到 EP32 主要靠头权重独立归属，几乎不添新搬运；再靠 Z 轴继续压 EP，就会演变成每层大量搬运权重。看纯 HP8/Z32：假设每卡实效注入达到 200 GB/s，光一次 30.27 GB AG 的传输下限就约 **151 ms**，还没算暴露比例、并发拥塞和临时峰值；相比之下 HP8×EP8/Z4 约 **14.6 ms**，属于两类完全不同的设计。模块分片、分块 materialization、跨微批权重复用、层间提前预取或 ETP 都能改变结果，前提是重新验证峰值显存、最慢 rank 和临界路径。在这个 10T 算例里，直接照搬 MAGI-2 把动态 EP 清零并不划算。

把规模拉到 40T：若 PP8 不变，每卡留给上述 routed 持久态的预算固定为 64 GB，10T/20T/40T 的最低取整 H×E×Z 分别是 **235/469/938**；按二的幂对齐就是 **256/512/1024**，配 HP8、Z1 对应 **EP32/64/128**。如果换成 16 B/参数，下限跳到 **313/625/1250**，二的幂就是 **512/1024/2048**。这是单个 stage 的分片底线，真落地还要按最重 stage、分片对齐、额外缓冲和冗余恢复留余量。结果很明确：动态 EP 域缩 8 倍，物理高速域、stage 域和总卡数都不会跟着缩 8 倍；如果为了藏住 AG/RS 得把更多 Z rank 放回同一个快速池，这个池子仍可能逼近原先的大域规模。

长上下文 CP 更是独立需求。把 FFN 分头减不掉 Attention/KDA/MLA 的并行、状态交换和长序列激活。[NVIDIA GTP](https://arxiv.org/abs/2611.32057) 在一个 2T 模型上，就把专家权重 gather 暴露和跨 NVLink 域 CP 当成两个问题分开处理：8K 序列、固定 EP64，一路扩到 12,288 张 GB300，并未在每层建 12,288 卡的 EP 组。那篇报告的绝对指标绑在它自己的配置上，但它印证了同一件事：整项训练规模、最快互联覆盖和动态专家域本来就是三个数。另一边，[Meta GEM](https://engineering.fb.com/2026/08/03/ml-applications/training-gem-at-llm-scale-meta-ads-recommendation-foundation-model/) 在推荐模型上走了另一套分层——机内做激活并行、跨机走 FSDP，而且发现大模块的跨机参数交换盖不住。选层级要看各项字节量与预取窗口，别给某类 collective 写死唯一归宿。

## 5. 对超节点规格的建议：保留大规模能力，把“全域全速 EP”降级为选项

| 设计项 | 我建议保留的能力 | 决定该项规模的验收数据 |
|---|---|---|
| 一级高带宽岛 | 优先承接动态 EP 与最高频 AG/RS；支持多小组并发和同设备组合（留足争用余量） | 用 EP32/64/128 的真实 token skew 测最慢 rank、交织 AG/RS 后的带宽、HBM 压力和 p99 暴露时间 |
| 二级超节点 | 保留多岛可达、高割带宽与可重映射；静态 HP 可分层，CP 或高频权重通信按实测选一级还是二级 | 固定 shape HP 拓扑、跨岛 CP、各岛同时出流的 bisection；要测并发，单组微基准会藏住拥塞 |
| Scale-out 与故障域 | 支持有节奏的 DP/PP、跨系统 checkpoint 与通信降级；常规负载无须全局路由 | 算力/模型态恢复、慢岛隔离、跨机房链路饱和与多租户长尾；确实有质量或容量需求再扩动态 EP |
| 软件／芯片能力 | 固定 split All-to-All、collective overlap、可靠 AG/RS；小 M 低维 Grouped GEMM 和 fused router 作为一等能力 | 同一 FP16/BF16/低精数据和路由下测 kernel 时长、空专家处理、元数据、scale packing 及 tile fill；看实测时长，峰值带宽说明不了小 M 效率 |

如果今天必须定计划，我不会取消大超节点，也不会让它只为一个千卡动态 EP KPI 买单。我会并行验证三条映射：

1. 传统／单头 latent 对照：标准 EP 与 LatentMoE 同主干，测清限节点和去重后的 EP 规模与 FSDP 方案，保住前沿文本模型主线的兼容底盘。
2. HP4／HP8 × EP32/64：锁住相同的 stage 权重分片数和总卡数，在同一拓扑下拆测固定 HP 与动态 EP，盯住高负载下的临界路径。除了小组独跑，还要把 CP、共享专家和反向 AG/RS 叠上去一起压。
3. 减 EP、提高 Z 的反证：跑 EP8/16 配多档 Z，看权重 gather 能否落进可调预取窗口、额外临时空间有没有顶掉激活预算。如果压小动态 EP 反而让 AG 成为头号瓶颈，就调分片或改网络映射，免得误判互联问题已经解决。

算整机收益时，只认暴露在临界路径上的时间。例如原 step 有 20% 耗在动态 EP，优化后砍掉一半，但新增 HP、重排和参数 gather 占去旧 step 的 6%，则 step 只缩短 4%，同 token/step 吞吐约 **+4.2%**。一旦新增暴露超过 10%，哪怕跨岛动态字节大幅下降，step 反而变慢。反过来，若小岛能压低极端慢 rank、腾出 HBM 并抬高可承载批量，收益可能高于这组固定批量算例。规划超节点该看达标训练 token/卡时和失败恢复，而不是孤立的 collective 峰值。

为了不把模型改动和系统收益混在一起，实验分两步走。先做同一个 MH checkpoint 的映射等价实验：固定专家路由，在不同 H／E／Z 上比结果、loss 和 step。再做架构对照：单头、4/8 头、部分层多头，在相同的训练 FLOPs、样本、token 数以及可比的激活/总参数预算下，看交叉熵和实际应用，配不平的条件逐项列出。记录 profiling-off step time、暴露通信、每个 head/expert 的真实 token 分布与并行占用。最后用长上下文、低批量 decode 和不同拓扑做联测。只有文本能力持平，且压测确认大 Z 搬运没把瓶颈换个地方，才有依据下调为动态 EP 专门预留的高速互联配额。

下一个模型发了多少个 MoE 头没那么关键，更值得盯的是它会不会公布三张对齐的表：**质量/训练 FLOPs、HP/EP/Z 拓扑、各 collective 的暴露时间与显存峰值**。MAGI-2 已经让按流量分层从设想变成公开工程案例；10T+ 规划该把这种可重映射能力做进超节点，而不是现在就押注单一模型结构。
