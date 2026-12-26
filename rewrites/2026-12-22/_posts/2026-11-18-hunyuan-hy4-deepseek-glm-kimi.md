---
title: "混元 Hy4 Flash 省在哪？六款模型的架构、显存与任务成本拆解"
date: 2026-11-18T10:46:00+08:00
summary: "把混元 Hy4 Preview、正式版、Flash 与 DeepSeek V4.1 Flash、GLM-5.3-Flash、Kimi K3.1 Pro 放在一起，拆开激活算力、权重驻留、上下文状态和 API 账单，看清哪些省法写进了配置、哪些数字仍缺测量条件。"
last_modified_at: "2026-12-22"
section: explainer
label: "模型架构与推理系统"
tags: [混元, DeepSeek, GLM, Kimi, MoE, KV Cache]
demo: false
sources:
  - title: "腾讯：Hy4 Preview 官方模型规格"
    url: "https://github.com/Tencent-Hunyuan/Hy4-preview/blob/main/README_CN.md"
  - title: "腾讯：Hy4 正式版发布"
    url: "https://www.tencent.com/tencent-launches-hy4-joining-the-ranks-of-the-worlds-leading-open-source-ai-models/"
  - title: "腾讯：Hy4 Flash 正式发布"
    url: "https://www.tencent.com/zh-cn/tencent-launches-hy4-flash-to-power-high-speed-cost-efficient-ai-deployment-for-everyday-workflows/"
  - title: "DeepSeek V4.1 Flash 技术报告"
    url: "https://arxiv.org/html/2609.19969v1"
  - title: "DeepSeek V4.1 Flash 1017 模型卡"
    url: "https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017"
  - title: "智谱：GLM-5.3-Flash"
    url: "https://z.ai/blog/glm-5.3-flash"
  - title: "月之暗面：Kimi K3.1 Pro 模型卡"
    url: "https://huggingface.co/moonshotai/Kimi-K3.1-Pro/blob/main/README.md"
  - title: "腾讯云 TokenHub 中国站价格"
    url: "https://cloud.tencent.com/document/product/1823/130055/"
---

混元 Hy4 Flash 最值得盯的点在于它同时动了三刀：专家计算、长上下文状态和生成长度。腾讯公布的规格是 224B 总参数、12B 激活、其中 64B 为 Engram，KV cache 降到 Hy4 的 1/6。这个 1/6 压的是 KV 缓存容量；HBM 流量、首 token 延迟和实际任务成本各有独立的瓶颈。放到横向对比里看，另外三家的解法很清楚：DeepSeek 把 prefill 和 decode 激活参数拆成 8B 和 16B；GLM 把大多数层换成固定大小的线性注意力状态；Kimi 同样用混合注意力，把省出来的预算砸进了 2.8T / 104B 的旗舰规模。

在 2026 年 11 月 18 日的时间节点上，三款混元里只有 Hy4 Preview 放出了可下载的官方权重和逐层配置。正式版和 Flash 都已上 API，腾讯也预告了开源计划，但两者的官方权重、逐层配置以及 Flash 的完整技术报告都尚未放出下载。因此下文把可复算配置和厂商披露两条线分开写，Preview 的层结构只用来解释 Preview 自己。

## 六款模型放在同一张表里

| 模型 | 参数规模 | 注意力、专家与特殊结构 | 上下文与输入 | 权重与复现 |
| --- | --- | --- | --- | --- |
| **Hy4 Preview** | 主干 770B / 49B；另有 MTP 10B / 0.7B | 78 层（1 dense + 77 MoE），256 路由专家选 8、另加 1 共享；Gated DSA + IndexCache；4 路 iHC | 1M；文本 | Apache-2.0；[BF16](https://huggingface.co/tencent/Hy4-preview)、[FP8](https://huggingface.co/tencent/Hy4-preview-FP8) 与配置 |
| **Hy4 正式版** | 腾讯云公布 770B / 49B；视觉与 MTP 暂未分列 | MoE；扩大预训练和后训练规模，新增视觉理解与电脑操作，逐层细节暂缺 | 1M；图文 | API；权重和系统卡已预告，暂未见公开下载 |
| **Hy4 Flash** | 224B 含 64B Engram；12B 激活 | 混合注意力、LatentMoE、Engram；层表、专家路由与量化细节未公开 | 1M；图文 | API；权重计划公开，暂未见下载 |
| **DeepSeek V4.1 Flash 1017** | 552B 主干、另有 196B Engram；prefill 8B / decode 16B 激活 | 20 层因果 encoder + 20 层 decoder；384 路由专家选 6、另加 1 共享；CSA2 跨层复用、FP4 主 KV、局部 SWA、有界重放 | 1M；图文 | [MIT 权重与配置](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017)；1017 是后训练小版本 |
| **GLM-5.3-Flash** | 320B / 18B 激活 | 45 层 = 34 KDA + 11 DSA；前 3 层 dense，288 路由专家选 8；4 路 mHC | 1M；智谱 API 支持图像与视频等输入 | MIT；[FP8](https://huggingface.co/zai-org/GLM-5.3-Flash)、[BF16](https://huggingface.co/zai-org/GLM-5.3-Flash-BF16) |
| **Kimi K3.1 Pro** | 2.8T / 104B 激活 | 93 层 = 69 KDA + 24 Gated DSA；LatentMoE，896 路由专家选 16、另加 2 共享；401M 视觉编码器 | 1,048,576；原生多模态 | [MXFP4 权重 / MXFP8 激活](https://huggingface.co/moonshotai/Kimi-K3.1-Pro)；Kimi K3.1 Pro 自有许可证 |

各家首发时间分布在不同月份：混元 Preview 在 8 月 28 日，正式版在 11 月 4 日，Flash 在 11 月 16 日。DeepSeek V4.1 架构于 [9 月 10 日](https://api-docs.deepseek.com/news/news260910/)公布，10 月 17 日[更新权重与后训练](https://api-docs.deepseek.com/news/news261017/)。GLM 这里取 8 月 26 日发布的 5.3-Flash（与旗舰 5.3 和更快的 FlashX 区分）。Kimi K3.1 Pro 于 10 月 24 日首发，权重随后开源；下文定价取 K3.1 Pro 标准档，排除 K3 和 HighSpeed API。

## 混元三版：可复算架构与产品取舍

Preview 的账可以算到每一层。[公开配置](https://huggingface.co/tencent/Hy4-preview/blob/main/config.json)显示 hidden 6144、专家中间维度 2048、Q/KV latent 秩 2048/512，共 64 个注意力头。Gated DSA 的 indexer 用 32 个 128 维 query head 筛选历史位置，注意力每个 query 最多读取 2048 个位置；IndexCache 把选出的索引跨层复用，省下部分层重复打分的算力。这里省掉的是索引重算，每层 MLA 仍要留存全量历史 K/V，并非只存 2048 个位置。真要把长上下文跑快，至少得同时压住三项：留存位置数、indexer 扫描历史的长度、选中位置从 HBM 读回来的带宽。另外 4 路 iHC 增加了残差状态和层间混合开销，权重压缩和投机解码碰不到这部分。

拿 Preview 的 MLA 主缓存算个基础容量：每层每 token 存一个 512 维 KV latent 和一个 64 维 RoPE key，全用 BF16 且单副本，理论逻辑容量是 `78 × (512 + 64) × 2 = 89,856 B/token`。跑满 1,048,576 token 约 **87.75 GiB/序列**。这个数算的是单副本全 78 层的逻辑容量，要换算到单卡和后端实际 HBM 占用，还得另算 indexer、page 元数据、对齐和工作区。只要部署侧仍按完整历史保留 MLA 缓存、没改表示或留存策略，DSA 稀疏选择和索引复用都压不动这 87.75 GiB。

正式版的主战场在训练和任务范围。虽然对外同标 770B / 49B，两个 checkpoint 的内部结构仍可能存在差异。视觉输入带来了视觉编码、投影和额外 token；电脑操作则高度依赖多轮工具调用、截图和长任务状态。建议压测正式版时把视觉预处理、模型 prefill、工具执行和最终验收拆开计时，直接拿 Preview 的权重或吞吐去估正式版很容易算偏。

Flash 拆出了三条相互独立的数据路径：

- 混合注意力改变的是长上下文下的 KV 或状态增长斜率。
- LatentMoE 把专家计算搬到更窄的表示里，有机会削减专家 GEMM 和 token dispatch 字节数；真正跨卡能省多少通信，取决于投影放在发送前还是接收后、共享分支怎么摆放，以及底层算子有没有真拿窄格式发包。
- 64B Engram 占总参约 28.6%，把一部分知识容量换成了条件查表。这张表实打实要吃内存：按纯参数数算，8-bit 和 4-bit 分别是 **64 GB** 和 **32 GB**，scale、索引和副本还得另加。测它得单列查表字节、热点命中率、批内复用和 host↔device 流量；至于腾讯线上实际用了什么精度、有没有卸载到主机，目前都还没公开。

腾讯同时披露了两个提速信号：自蒸馏与 RL 让典型任务输出长度缩短 50%；结合 4-bit、megakernel 和 DFly 优化，速度做到 **150+ tok/s**。这三件事分别压的是生成 token 数、单步计算代价和服务开销。打个简单比方：假如 decode 原本占端到端耗时的一半，输出减半、其他耗时和单 token 速率不变，整条任务也只快了 1.33 倍。目前官方公开信息里缺少卡型、卡数、上下文长度和 batch 条件，所以 150+ tok/s 先按厂商特定优化环境下的成绩看，换算不到每卡速度或高并发吞吐；WorkIndex 的单任务成本对比也绑定在腾讯自己的任务集和定价假设里。

## DeepSeek、GLM 和 Kimi：三条不同的长上下文路径

DeepSeek V4.1 Flash 把输入和输出的计算预算直接劈开。CED 在长历史 prefill 阶段走更轻的 encoder 激活路径，decoder 的全局注意力复用 encoder 末端缓存，把更大的激活预算留给生成端。CSA2 跨层共享 KV、索引键和选中索引，FP4 继续压缩主缓存。技术报告里的 **890 B/token** 是常驻 HBM 的全局 KV，1,048,576 token 折合约 **0.87 GiB/序列**（局部状态、权重和运行时开销另算）。它说的“约 1/4 HBM 全局 KV”和“约 1/8 持久 KV”对比的是自家 V4 Flash，其中 1/8 叠加了 SWA 有界重放——用一点激活重算换掉局部 KV 的长期驻留。0.87 GiB 算的是常驻 HBM 的全局 KV，而前文 Preview 的 87.75 GiB 是全层 BF16 逻辑容量，两者算法不同，直接相除拿不到真实的显存倍率。同架构的 1017 后训练小版本给了[同表对照](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017)：Claude Code harness 下，Terminal-Bench 4.0 从 31.2 提到了 42.3。做横评时务必锁死同一个 harness。

GLM-5.3-Flash 把随长度增长的 KV 关进了少数层。[官方配置](https://huggingface.co/zai-org/GLM-5.3-Flash/blob/main/config.json)是 34 层 KDA 加 11 层 DSA，hidden 4096；DSA 的 KV latent 为 512，索引 Top-2048，并开了 index pooling。KDA 靠随序列滚动更新的递归状态工作，decode 时每条序列的这部分显存基本定死。到了短序列、高并发场景，状态读写、并行复制和 chunk/prefill 内核照样可能成为瓶颈。建模时至少要建两个账本：每序列固定状态，和每 token 增长状态。[智谱 API 文档](https://docs.z.ai/guides/vlm/glm-5.3-flash)另设了思考强度档位，测之前先把档位对齐。

Kimi K3.1 Pro 走的是同一套混合思路，只是直接拉到了旗舰体量。相比 K3，它留住了 69 层 KDA，把原有的 24 层 Gated MLA 换成 Gated DSA；Top-2048 卡住了选中值的读取量，但索引打分本身依然要跑。MoE 部分是 896 选 16 加 2 个共享专家，专家 latent 3584，FFN 中间维 3072。大批量推理时，批内触及的不同专家数会飙升，整个副本实际读进来的权重远高于单 token 激活的 104B。开源权重经量化感知训练产出；就算按理想 MXFP4 裸值算，2.8T × 0.5 B ≈ **1.4 TB**，实际文件体积和运行时显存还要往上加。[月之暗面技术文章](https://www.kimi.com/en/blog/kimi-k3-1-pro)写明 K3.1 Pro 基于 K3 做了大规模联合 RL。选型时我会把它当旗舰质量标杆，它和 Flash 档本就不在一个价格带。

## 在同一个 API 平台算账

为了统一计价基准，下表直接采用[腾讯云 TokenHub 中国站](https://cloud.tencent.com/document/product/1823/130055/)广州地域的人民币目录价（排除原厂美元价、国际站、订阅包和临时促销）。DeepSeek 取原厂直供路由的空闲 / 高峰两档，Kimi 取标准档。最后一列按固定用量算账：**20k 未命中输入 + 80k 命中输入 + 10k 输出**，缓存写入、工具和重试另算。遇到把思考 token 计入输出的端点，直接从账单对应计费字段取数。

| 模型 | 未命中输入 ¥/M | 命中输入 ¥/M | 输出 ¥/M | 例：每次成本 ¥ |
| --- | ---: | ---: | ---: | ---: |
| Hy4 Preview | 6 | 0.3 | 18 | 0.3240 |
| Hy4 正式版 | 6 | 0.3 | 18 | 0.3240 |
| Hy4 Flash | 0.5 | 0.02 | 2 | 0.0316 |
| DeepSeek V4.1 Flash 1017（空闲 / 高峰） | 1 / 2 | 0.02 / 0.04 | 4 / 8 | 0.0616 / 0.1232 |
| GLM-5.3-Flash | 0.8 | 0.23 | 2.8 | 0.0624 |
| Kimi K3.1 Pro | 13 | 1.3 | 68 | 1.0440 |

固定用量下，Hy4 Flash 只有 Hy4 的约 **1/10.3**；腾讯宣传的 1/20 来自内部任务集，叠加了真实生成长度缩减和自有评测假设。TokenHub 另外挂着五折限时价（北京时间 Flash 截止 11 月 30 日 12:00，Hy4 正式版截止 12 月 31 日 23:59:59），做长期成本预算还是回归目录价。给个好用的路由分界线：假设每次尝试 token 账单固定、Flash 失败后最多往 Hy4 升级一次，且升级账单与质量不变，那么只要 `Flash 首次验收通过率 > 0.0316/0.324 ≈ 9.8%`，先派 Flash 上阵的期望 token 花费就低于直接全跑 Hy4。真落生产时，还得把双跑延迟和工具副作用算进来——涉及复杂状态修改的任务，失败后换模型重跑会有额外副作用。

能力得分看同一评测版本才有意义。在 [Artificial Analysis v5.0.1](https://artificialanalysis.ai/models/releases) 快照里，[Kimi K3.1 Pro 拿到 46，Hy4 正式版 35](https://artificialanalysis.ai/models/comparisons/tencent-hy4-vs-kimi-k3-1-pro)；[DeepSeek 1017 Max 是 33，High 是 29，GLM-5.3-Flash 是 28](https://artificialanalysis.ai/models/comparisons/deepseek-v4-1-flash-1017-vs-glm-5-3-flash)。Hy4 Flash 和 Preview 目前没看到 v5.0.1 同版本分数；旧版指数和腾讯内部 WorkIndex 的标尺各异，分开看更靠谱。另外这些端点对应不同的推理强度配置，比的是各自默认档下的得分，成本和延迟并不在同一起跑线。

应用层已经有了第一手样本。在 [Plotly 的数据分析测试](https://plotly.com/blog/hy4-flash-plotly-data-analytics-bench/)里，Flash 答对 39/43，Hy4 正式版答对 42/43；整套开销分别为 $0.13 和 $2.11，单题中位耗时 29 秒和 117 秒。在这组分析任务里，Flash 跑快了约 4 倍、账单省到约 1/16，代价是少答对 3 题，而且吃了约 88% 的输入缓存命中率。它反映的是高缓存命中下的端到端体感，要算等质量加速比或单卡算力还得另外搭控变量的基准。

## 性能建模该量什么

1. 把驻留容量和读写流量拆成两本账。容量侧单列权重、Engram、全局 KV、局部 KV、递归状态、工作区和复制因子；Decode MBU 按实测 HBM 读写字节 ÷ 活跃解码时间 ÷ 标称带宽计算，再另报包含排队和空转的墙钟时间。Flash 公布的 1/6 落在 KV 容量这一项，解码带宽利用率还得实测 MBU。
2. 按推理阶段拆解算力和通信。Prefill 记实际输入 token、TTFT 和 context cache hit；decode 在固定 batch、输入长度和输出配额下测 TPOT、每卡吞吐、专家 HBM 字节和 EP all-to-all。遇到长上下文，再把 indexer 打分、稀疏 gather 和 KV / 状态迁移拉出来单测。混合注意力要按层类型分账，传统全注意力的单一 CP 带宽公式套不上；LatentMoE 的线上 dispatch 字节也得实测，拿 hidden 宽度推容易失真。
3. 用同一条验收线结算任务总账。固定工具集合、思考档位、最长输出和缓存预热，按 8K、64K、256K 和 near-1M 分档，记录首轮通过率、重试/升级率、P50/P95 完成时间，以及每条验收通过任务的总花费。如果今天就要做自部署对标，我会选配置完整、可复算的 Preview、DeepSeek 1017、GLM 或 Kimi；做 API 选型，建议先拿 Hy4 Flash 对打 GLM 和 DeepSeek，复杂长程任务再拉上 Hy4 正式版和 Kimi 交叉验证。

接下来最该等的不是下一张榜单，而是三项硬细节：**Hy4 Flash 的层表、Engram 的存储分层、以及 150+ tok/s 的实测条件**。拿到这三项，才算得清它到底把多少开销从算力和 HBM 挪到了查表、互联链路和服务调度上，也才知道哪些优化值得抄到自己的推理栈里。
