---
title: "字节 Seed 研究地图：从基模架构到训推工程，谁真正用上了？"
date: 2026-12-05T17:10:00+08:00
last_modified_at: "2026-12-10"
summary: "追踪 18 个月的基模与算法，并用 KACoBench、VeOmni、FP8 训推对照及下游原始证据，拆开论文主张、整步收益和产业采用。"
section: explainer
label: "研究地图"
tags: [字节 Seed, 基模, 强化学习, 训练系统]
demo: false
sources:
  - title: "Seed 官方出版物目录"
    url: "https://seed.bytedance.com/en/public_papers/"
  - title: "Seed 模型谱系和模型卡"
    url: "https://seed.bytedance.com/en/seed_model_portfolio"
  - title: "Seed 机构论文索引"
    url: "https://huggingface.co/ByteDance-Seed/papers"
  - title: "DeepSeek V4 技术报告"
    url: "https://arxiv.org/html/2606.19348v1"
  - title: "DeepSeek Engram 技术报告"
    url: "https://arxiv.org/html/2601.07372v1"
  - title: "Cognition SWE-grep 训练说明"
    url: "https://cognition.com/blog/swe-grep"
  - title: "OpenAI gpt-oss 模型卡"
    url: "https://arxiv.org/html/2508.10925v1"
  - title: "DeepSeek V4.1 技术报告"
    url: "https://arxiv.org/html/2609.19969"
  - title: "ByteRobust 生产训练"
    url: "https://arxiv.org/abs/2509.16293"
  - title: "Seed 的 DeepSeek KV 相位实验"
    url: "https://arxiv.org/abs/2609.36322"
  - title: "Qwen3.8-Next 架构报告 §2.2"
    url: "https://arxiv.org/html/2608.30320v1#S2.SS2"
  - title: "Qwen4 发布记录"
    url: "https://github.com/QwenLM/Qwen4"
  - title: "Qwen4-35B-A3B 模型配置"
    url: "https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/main/config.json"
  - title: "Seed Virtual Width Networks v2"
    url: "https://arxiv.org/html/2511.11238v2"
  - title: "SeeDNorm ICLR 论文"
    url: "https://arxiv.org/pdf/2510.22777v3"
  - title: "KACoBench v1：算法与算子对照"
    url: "https://arxiv.org/pdf/2612.05286v1"
  - title: "VeOmni v0.1.15 发布记录"
    url: "https://github.com/ByteDance-Seed/VeOmni/releases/tag/v0.1.15"
  - title: "VeOmni ROCm 检索训练对照"
    url: "https://github.com/ByteDance-Seed/VeOmni/pull/1442"
  - title: "VeOmni FP8 训练与 rollout 对照"
    url: "https://github.com/ByteDance-Seed/VeOmni/pull/1543"
  - title: "Pacta v1：字节数据 Agent"
    url: "https://arxiv.org/html/2612.10222v1"
  - title: "SAE Interprets MoE v2"
    url: "https://arxiv.org/abs/2611.08089v2"
layout: post
lang: zh-CN
version_of: /2026/12/05/seed-research-18-months/
permalink: /2026/12/05/seed-research-18-months/v1/
alternate: /en/2026/12/05/seed-research-18-months/v1/
---

## 先看三条主线

截至 **2026 年 12 月 10 日（北京时间）**，公开材料里还没有核实到 Seed2.1 之后的新一代通用基模技术报告。这并不妨碍判断这 18 个月哪些工作值得跟。最有说服力的证据在三个地方：

1. **基模结构看传承。** DeepSeek 和 Qwen 从同一个宽残差思路走出两条路线，分别采用受约束的分支混合和更轻的读写门。共同祖先 Hyper-Connections 首发于 2024 年，不能算进本窗口；窗口内的 UltraMemV2、Virtual Width Networks 有明确引用，采用证据另算。
2. **训推工程看整步。** KACoBench 把算法与算子放在同一质量门槛下比较。VeOmni 近期公开一个反差更大的案例：DeepSeek-V4 的稀疏检索算子在 MI308X 上做到 **5.35×**，而另一项训练代理对照的整步却只快约 **1%**。对系统规划更有价值的是知道算子在关键路径占多久，以及快了之后瓶颈去了哪。
3. **产业影响看下游的原话和代码。** Cognition 披露训练 SWE-grep 时采用 Seed 报告讨论的极端重要性比率屏蔽，上海人工智能实验室披露用 VeOmni 做千卡训练。反过来，Seed 用 VeOmni 适配 DeepSeek 权重、拿 GPT 做评测，都是公开成果，但箭头方向相反。现有公开证据仍不足以确认 GPT/o 系列或 gpt-oss 在训练、结构或部署上采用窗口内的 Seed 成果。

## 一、先把范围和证据分清
{: #method}

- **时间：2025-06-05 至 2026-12-10。** arXiv 看 v1；正式会议、官方技术报告、模型卡可以独立作原始证据，但已有同一文稿更早公开时，只算一次。产品日、论文日、会议日与归档日分别对待。官网出现时间不能拿来覆盖 v1。
- **归属：**用 Seed 官方索引、官网/模型卡、署名中的 Seed、Seed 官方组织仓或项目页确认；泛 ByteDance、AML、豆包产品名与其他字节部门不自动归入。联合工作明确标注，不占为单方成果；能验证字节贡献但 Seed 归属不够的项目只作旁证。
- **范围：**语言、推理、代码、通用多模态基模；注意力/路由/记忆/优化/扩散/数据；RL/Agent；训推系统、可靠性、推理内核；用独立小节收录影响方法的生成、语音、世界模型。常规视觉任务、机器人硬件、生化与普通应用评测留在检索底表，不与通用基模混算。
- **全集与精选不同。** 附录提供两张下载表：官网原始发现目录（含非本题、早期工作重刊和同步误差）与专题索引（补入目录外的已核验项目）。实际从 15 页合并得到 271 条可访问的全期官网记录，官网接口展示总数 299；其中 157 条索引日期进入窗口。157 条是 12 月 5 日的官网快照口径；复查官网显示总数仍为 299，首页最新列到 11 月 14 日的 OpGuard。修订后的专题索引有 168 条资料记录，含前史、版本修订和软件工件，不等于 168 篇新论文。官网公开分页、Hugging Face 机构页、官方模型卡/仓与论文库交叉查；不把官网展示总数当作范围内论文数。由于官网分语言过滤、外部作者上传及出版滞后，不能保证每一篇联名或未被索引的预印本都找到。

![Seed 结构谱系与外部证据图]({{ '/assets/seed-research-evidence.svg' | relative_url }})

图中箭头分三种：**派生/部署、实际对照/明确引用、仅被研究**。自家生产和第三方采用是两条轴；出版 venue、代码星标、热搜不代替任何一条。

| 等级 | 什么才算 | 不能据此推出 |
| --- | --- | --- |
| **A：外部实际使用** | 下游团队明确说，某方法参与其模型训练、推理或产品；或其开源工程确实实现该方法 | 不自动等于完整复用、量产默认或基模权重来自 Seed |
| **B：独立实现、对照或部署框架** | 有外部代码/消融/复现，或者框架、评测适配器实现了公开接口 | 不等于外部模型的原厂采用 |
| **C：引用或技术传承** | 论文正文或参考文献明确可追踪；若派生且已上线，另外记为 A | 有引用不等于执行；没引用也无法推断未用 |
| **D：Seed 分析或比较别人** | Seed 用 DeepSeek、Qwen、GPT、Claude、Gemini 等作研究对象、模型起点或外部基准 | 不能把影响方向倒过来 |
| **I：内部生产/作者实验** | Seed 生产统计、作者实验、或产品系统卡 | 实际工程价值可很高，但不是第三方使用证据 |

## 二、基模谱系：哪些是架构披露，哪些只是能力报告？
{: #models}

| 首次公开 | 基模或报告 | 公开到哪一步 | 应该怎么读 |
| --- | --- | --- | --- |
| 2025-06-25 | [Seed1.6 技术说明](https://seed.bytedance.com/en/blog/introduction-to-techniques-used-in-seed1-6) | 披露 **230B 总参/23B 激活**的预训练底座，经多模态续训和 AdaCoT RL，可以按题难度切换是否显式思考 | 论文里思考触发率在 MMLU 约 37%、MMLU-Pro 约 70%、AIME/BeyondAIME 约 90–100%，是样本上的策略行为，不是各 API 变体的参数证明 |
| 2025-06-28 | [Seed1.6-Embedding](https://seed.bytedance.com/en/blog/built-on-seed1-6-flash-seed-1-6-embedding-launched) | 用 Flash 底座构建嵌入模型；文本/视觉这一支独立于生成 API | [MTEB 已实现接口](https://github.com/embeddings-benchmark/mteb/blob/main/mteb/models/model_implementations/seed_1_6_embedding_models.py)，是第三方评测接入，不是第三方基模拿它做训练 |
| 2025-07 至 12 | [Seed-Prover](https://arxiv.org/abs/2507.23726)、[BFS-Prover-V2](https://arxiv.org/abs/2509.06493)、[Seed-Prover1.5](https://arxiv.org/abs/2512.17260) | Lean 证明器、验证反馈、多轮搜索；1.5 报告 Putnam **9 小时内 11/12** | 搜索预算、形式化题面、Lean/几何求解器都算系统的一部分；和 OpenAI 题目或榜单相交，并不证明模型血缘 |
| 2025-07/08 | [Seed Diffusion](https://arxiv.org/abs/2508.02193) | 代码扩散模型预览；原文报告特定 H20 方案 **2,146 tok/s** | 多位置并行写，不能拿这个数跟任意自回归 API 总壁钟或单流 decode 直接相除；Mercury/Gemini Diffusion 在这里是比较对象 |
| 2025-08-20 | [Seed-OSS](https://github.com/ByteDance-Seed/seed-oss) | Apache-2.0，36B 级 Base（含两种训练数据配置）和 Instruct，[官方报告](https://seed.bytedance.com/en/blog/seed-oss-open-source-models-release)称训练 12T token，原生 512K | [Transformers 已提供实现](https://huggingface.co/docs/transformers/model_doc/seed_oss)。这是可检查、可再训练的开放权重；不是闭源 Seed1.6/1.8 权重公开，也不能把最大配置长度当高并发 SLO |
| 2025-12 | [Seed1.8 模型卡](https://github.com/ByteDance-Seed/Seed-1.8/blob/main/Seed-1.8-Modelcard.pdf) | 公开搜索、代码、GUI 等 Agent 能力与评测，官方产品目录记 12-17 | 报告主要说明能力怎么组织，不足以重建其完整底座、训练算力和配方 |
| 2026-02 ／ 2026-06 | [Seed2.0 发布](https://seed.bytedance.com/en/blog/seed-2-0-official-launch)、[正式模型卡](https://arxiv.org/abs/2607.00248) | 从 Pro、Lite、Mini 到 Code；多模态、工具、记忆和 Agent 长链能力评测。发布与后来模型卡不是两篇新底座论文 | 行业对标能看能力分布，不能从卡推断骨干用了 HiRes、ConceptMoE 或没公布的总参 |
| 2026-06-23 | [Seed2.1 官方说明](https://seed.bytedance.com/en/blog/seed2-1-officially-released-advancing-ai-productivity)、[模型卡目录](https://seed.bytedance.com/en/seed_model_portfolio) | Pro/Turbo，聚焦科研、系统编程和通用 Agent；可用于对标 | 在已查材料里仍不是可复现预训练说明。模型卡上的横向分数也不证明采用对手技术 |

这条时间线和论文目录要分开看。[Seed 官方模型目录](https://seed.bytedance.com/en/seed_model_portfolio)的 Seed2.1 是通用基模主线；12 月的字节 Pacta 报告调用已有 Seed 2.1 Pro，不能当作下一代模型发布。近期音频或视觉产品发布也独立核算。想确认某个基模用了哪种注意力、专家或残差，仍需等相应版本的技术报告或代码。

## 三、基础算法：Seed 在改哪一段计算？
{: #algorithms}

### 1. 让参数和残差占的钱，跟每 token 算的钱分开

| 工作 | 改动与关键结果 | 能不能放进生产推演 |
| --- | --- | --- |
| [UltraMemV2](https://arxiv.org/abs/2508.18756) | 用稀疏键值记忆而非只堆专家；每块都加记忆、调整值投影与记忆/FFN 配比。最大实验 **120B 总参/2.5B 激活**，文中同算力同参数比较达到 8 专家 MoE 水平；三项记忆/ICL 指标分别 +1.6/+6.2/+7.9 点 | 权重访问少不等于线上延迟一定低：要测键检索、访存局部性、batch 后候选数。DeepSeek 引它作为记忆相关工作 |
| [Cortex](https://arxiv.org/abs/2610.20399) | 把上下文中的知识/技能写到参数记忆；14B 上 50 次编辑恢复 88.9% 的编辑收益并保留 99.8% 原有性能（作者口径） | 是记忆编辑，不是把生产 KV cache 无损压掉；要测顺序依赖、错误覆盖和跨域回退 |
| [ConceptMoE](https://proceedings.mlr.press/v306/huang26cl.html) → [Multi-Ratio](https://arxiv.org/abs/2610.14074) | 先合并 token 成概念再送给重计算块；后续在同一模型允许不同压缩率。特定 CodeChat/CoSQL 设置，相对作者 Large MoE 对照分别节省 41.1%/12.3% FLOPs，并高 5.87/2.68 个百分点 | 省的是该设置下的算术。概念边界会改变负载形状，要验路由倾斜、dispatch 成本、长短请求同时调度，不按压缩率直接折算卡数 |
| [Post-LayerNorm / SEED](https://arxiv.org/abs/2601.19895)、[HiRes](https://arxiv.org/abs/2610.41711) | 前者重审深层网络归一化与深度稳定性；后者把跨层残差存储宽度 D 和层内计算宽度 d 解耦，分层边界才读写较宽状态。HiRes 的 OLMoE-1B-7B/500B token 对照报告 loss −0.0208、下游 +1.14 点 | HiRes 把 mHC/AttnRes 当作对照，不等于 DeepSeek 用了 HiRes；算术预算之外要算激活、残差重排、并行和 checkpoint |
| [Spectral Condition for μP](https://arxiv.org/abs/2603.00541)、[SPARKLING](https://arxiv.org/abs/2602.02472)、[Nexus](https://arxiv.org/abs/2604.09258) | 三个不同的训练问题：宽深变化时如何迁移尺度，逐步加宽时如何保存旧信号又打破对称，为什么相同预训练 loss 的解仍可能泛化不同 | 有效比较必须把 data order、学习率、FLOPs 和下游评测固定。相同损失不是模型设计同样好的充分条件 |
| [Token-adaptive FFN](https://arxiv.org/abs/2605.26647)／[LLMs as Noisy Channels](https://arxiv.org/abs/2605.23901) | 前者让不同 token 选择激活组合；后者用信息论视角讨论容量和缩放 | 提供机制或分析视角，不是豆包闭源参数或前沿规模的外推依据 |

### 2. 少搬 KV、重复用深度，但要把分母算对

| 工作 | 数据流怎么变 | 需要扣掉什么误读 |
| --- | --- | --- |
| [MoDA](https://arxiv.org/abs/2603.15619) | 当前层沿序列注意力，加上跨深度读取前层 KV；128K 之外不能从一个内核点外推。作者给 64K 对 FA2 **97.3%** 的内核效率，1.5B 实验下游平均分从 62.28 到 64.39（+2.11 点）、加 3.7% FLOPs | 跨深度不等于零内存；内核占比不是端到端速度 |
| [PISA / Block Sparse Attention](https://arxiv.org/abs/2609.31093) | 用金字塔候选搜索找重要块，使选择不再不得不枚举所有块对；论文给对数线性目标 | 稀疏注意力还要算选择开销与算子利用率；不能归因给 DeepSeek 的 DSA/CSA/HCA，也不能凭都做 block sparse 就写成继承 |
| [Mixed-Dimension KV](https://arxiv.org/abs/2603.20616)、[Periodic Weak Spots](https://arxiv.org/abs/2609.36322) | 前者在不同粒度之间分配缓存预算，后者检验分块压缩对位置相位的敏感性 | 平均准确率可能掩盖某些位置相位的弱点；长上下文要扫位置、任务、窗口和缓存布局 |
| [Virtual Width Networks](https://arxiv.org/html/2511.11238v2#S5.SS2.SSS2)（2025-11-14 v1） | 残差和嵌入比骨干更宽；每层把宽状态读成较窄输入，Attention／FFN 算完再写回宽状态 | 作者在 3.3B 激活 MoE、8× 虚拟宽度的实验中，达到相同 next-token／next-two-token 训练损失所需 token 分别是基线的 1/2.5、1/3.5；不是训练墙钟或推理提速 |
| [SeeDNorm](https://arxiv.org/abs/2510.22777)（2025-10-26 v1，ICLR 2026） | Seed 与北航让归一化缩放系数依赖当前输入，保留部分输入范数信息 | [作者表 1](https://arxiv.org/pdf/2510.22777v3#page=7)的 1T token、改造 OLMoE-7B（1B 激活）：C4 英文验证 loss 2.644→2.631，ARC-Challenge 40.8→44.5；不是 Ai2 已采用 |
| [SMELT](https://arxiv.org/abs/2609.01343)、[MoLT](https://arxiv.org/abs/2611.34923) | 前者把每 token FLOPs、非嵌入参数、KV 尽量做等口径再看 loop；后者用学习到的跨循环 KV 选择。MoLT 在 700M 对照报告 1.7× 验证 CE token 效率 | 物理参数只数一次，重复经过几轮要按几轮算计算；效率是达到相同 loss 用多少 token，不是 decode 提速。MoLT 在 Qwen3.5-0.8B 续训是 Seed 联合团队适配 Qwen |
| [Ouro / Scaling Latent Reasoning](https://arxiv.org/abs/2510.25741) | 公开 1.4B/2.6B 物理参数的循环语言模型，重复使用共享块并可增加推理深度 | 循环次数会改变算术和延迟，不增加独立权重；这个家族已被外部拿去复训和做投机验证，见影响力表 |
| [FlashMorph2](https://arxiv.org/abs/2611.24809) | 把全注意力/线性注意力选层从训练时的软混合，改为真的执行采样出的离散结构，再一起恢复权重 | 0.6B–8B Qwen 转换研究；不是 Qwen 团队采用这套转换 |
| [Recycler](https://seed.bytedance.com/en/public_papers/1792932657675) | 在正常采样 token 的旁边，把上一步连续隐藏态经轻适配器送到下一步；报告用 MTP 头的实验解释离散 token 路径遗漏的信息；原稿的两遍训练近似约为普通训练成本的 2× | 这是改变主模型计算路径的连续反馈，不等于 MTP/DSpark 的草稿更容易被原主模型接受；要分别测可并行性、数值一致性和服务调度 |

[In-Place TTT](https://arxiv.org/abs/2604.06169)和[Modular TTT](https://arxiv.org/abs/2608.07110)是另一条路：不是传连续态，而是把可适配功能放到特定层。前者在请求内更新 FFN 的部分权重，不是全站权重被某个用户改了。需要单独测请求隔离、恢复和长序列账单。

### 3. 扩散语言与统一多模态：有一条可追的工程路线

- **Seed Diffusion、[Stable-DiffCoder](https://arxiv.org/abs/2601.15892)、[Improved Large Language Diffusion Models](https://arxiv.org/abs/2606.25331)、[Multi-Mask DLM](https://arxiv.org/abs/2607.19686)** 回答的是「一次预测多少位置、用几步填好、怎样做等预算基线」。Stable-DiffCoder 用 Seed-Coder 的架构/数据/训练作受控起点，属于内部或联合复用，不是外部采用。
- **[Cola-DLM](https://arxiv.org/abs/2605.06548) → [Cola2](https://arxiv.org/abs/2610.31305)**：在连续语义表示里扩散，再解码回词；Cola2 联合调整 span 编码、流式潜变量先验、block-causal 扩散解码。346.03B 是报告的源 token，模型从已有组件初始化且报告的 checkpoint 未收敛，不能跟另一模型从零预训的 token 数直接比。
- **[Context Unrolling](https://arxiv.org/abs/2604.21921)、[Representation Forcing](https://arxiv.org/abs/2605.31604)、[UniDDT](https://arxiv.org/abs/2606.16255)、[长上下文 VLM](https://arxiv.org/abs/2605.13831)**分别动上下文组织、跨模态表示瓶颈、统一理解/生成架构和长上下文训练策略。它们给工程团队的是可消融的设计点，不是一个已经全量拼合进 Seed2.1 的公开配方。

### 4. 用特征看专家分工，不只数路由次数

[SAE Interprets MoE v2](https://arxiv.org/abs/2611.08089v2)（12 月 2 日修订）在 Qwen3-30B-A3B 的第 4、30、46 层做了一个细分：先训练稀疏自编码器（SAE）识别 MoE 输出里的特征，再利用编码器的线性部分，把特征的激活前数值按各专家的加权输出拆回去。**被路由选中多少次**与**对某个特征贡献多少**是两类统计。作者发现，多数特征主要由一两个专家驱动；第 30 层相似度较高（Jaccard > 0.05）的 20 对专家中，19 对属于同一粗领域。分工仍是依赖语料、阈值和模型的观察，不能据此推断 1K/2K 专家的最优规模。用于大 MoE 设计时，应把贡献分工、负载均衡和跨设备通信一起测。

## 四、RL 与工程：把模型实验变成能持续跑的系统
{: #systems}

| 层次 | 工作与原始证据 | 实际解决的问题 |
| --- | --- | --- |
| 训练/推理数值一致 | [When Speed Kills Stability](https://yingru.notion.site/When-Speed-Kills-Stability-Demystifying-RL-Collapse-from-the-Training-Inference-Mismatch-271211a558b7808d8b12d403fd15edda)、[全流程 FP8 RL](https://arxiv.org/abs/2609.22870) | rollout 生成端与更新端即使标的是同一权重，算子精度和内核也可能给出不一样的 token 概率。前者分析错配与极端比率；后者用 Calibrated Clipping 处理低精度带来的系统偏差，在作者 8–32B GRPO/DAPO 实验有效，不能当成生产端到端提速 |
| 更新目标与可控性 | [UP](https://arxiv.org/abs/2607.06987)、[RLEC](https://arxiv.org/abs/2610.35059)、[Reference Guided RL](https://arxiv.org/abs/2603.01223)、[PAG](https://arxiv.org/abs/2506.10406) | 分别研究按正负优势施加不同更新约束、显式置信目标和拒答、困难题参考引导、多轮自纠验证。共同点是把「怎么给学习信号」拆开，不是四种换名的 GRPO |
| Agent 吞吐与轨迹 | [Laminar](https://github.com/verl-project/laminar)、[DistRS](https://www.usenix.org/conference/nsdi26/presentation/zhu-ruidong)、[TensorHub](https://arxiv.org/abs/2604.09107)、[ObsSpec](https://arxiv.org/abs/2610.15246)、[多轮摘要上下文管理](https://arxiv.org/abs/2510.06727)、[AgentGym-RL](https://arxiv.org/abs/2509.08755) | Laminar 分离生成/训练、版本与缓冲；DistRS 把可验证奖励从训练者拆到独立弹性资源池；TensorHub 使用不可变对象式权重分发，作者不同场景最高约 6.7× 降低空等、4.8× 更快传权重、19× 少跨机房 rollout 等待，不是一个端到端乘数；ObsSpec 在工具运行时先预测观测并投机推进，作者在 8B/32B 报告 Agent 延迟少 9.3%/14.2%，不是整个 RL iteration |
| 训练的有效时间 | [ByteRobust](https://arxiv.org/abs/2509.16293)、[Reflex](https://doi.org/10.1145/3803437.3805245)、[OpGuard](https://www.usenix.org/conference/osdi26/presentation/zhou-ziming)、[SDCHunter](https://www.usenix.org/conference/osdi26/presentation/zheng) | ByteRobust 在约 20 万 GPU 的平台案例中，**单个 9,600 GPU、三个月作业**报告 97% ETTR；Reflex 做事件驱动定位；OpGuard 用可逐位比对的算子边界和指纹定位问题，作者报告生产查到超过 20 个 bug；SDCHunter 区分静默错误复现与设备故障定位。平台规模不是一个作业，ETTR 也不是 MFU |
| 数据、并行和规划 | [OSDI 数据管线](https://www.usenix.org/conference/osdi26/presentation/chen-luofan)、[MegaScale-Omni](https://arxiv.org/abs/2605.08962)、[Charon](https://arxiv.org/abs/2605.17164)、[NSP](https://arxiv.org/abs/2609.22755)、[veScale-FSDP](https://arxiv.org/abs/2602.22437)、[FlexTrain](https://openreview.net/forum?id=h2yhNcbwSL)、[FastCI](https://arxiv.org/abs/2610.01967) | 数据管线做热点、副本与预处理，报告每次评估浪费 16,800→4,000 GPU·h（作者口径）；Omni 把视觉编码和语言模型分配到各自合适的并行策略；Charon 是模拟，论文在其 NVIDIA 验证集报告误差 <5.35%，近万卡训练案例 <3.74%，不是把这两个误差界推广到其他平台；NSP 处理变长序列；FSDP 与 FlexTrain 关注训练切分与弹性；FastCI 测的是研发 CI，而非 GPU 训练吞吐 |
| 推理快路与通信 | [SwiftSpec](https://arxiv.org/abs/2506.11309)、[Split-KV](https://arxiv.org/abs/2611.05926)、[CoCoQuant](https://openreview.net/forum?id=Bxyc3JZtAB) | SwiftSpec 横跨设备异步草拟和验证，公开 artifact 的 Llama3.3-70B int4-AWQ 案例是 **8×H800、369 tok/s 平均**；Split-KV 把训练扩散 drafter 的 K/V 留本地，CP64 报告 85–91% 弱扩展、相对最快 CP 基线最高 3.67×，不是在线推理；CoCoQuant 把通信量化和计算量化一起选 |

还有一个早期对照：[POLARIS](https://seed.bytedance.com/en/blog/seed-s-open-source-rl-recipe-makes-4b-model-rival-235b-on-math-reasoning)由 Seed 与高校合作，按模型筛数据并调 rollout 多样性，在指定 AIME 数学评测上让小模型得分接近大模型；不意味着 4B 在通用任务上等于 235B。

![Agentic RL 各模块与数据流]({{ '/assets/seed-research-rl-flow.svg' | relative_url }})

把上表画成一个作业链：**环境与 rollout → 样本/版本传输 → logprob 对齐 → 参数更新 → 状态恢复 → 下一批 rollout**。字节在每一处都有对应成果。如果要验值得移植哪些，应该测单位时间的**有效训练 token 和达标任务数**，连同对齐误差、P95 等权重时间、环境长尾、丢样/丢步和重启后的质量。只看某个内核最高 tok/s，很可能把瓶颈移到隔壁。

[VeOmni](https://arxiv.org/abs/2508.02317)把训练配方、并行与切分整理成面向不同模态的框架。论文首版在 2025 年 8 月，和代码项目首次开放、后续正式发表是不同日期。与 Omni 多模态训练论文不同，VeOmni 有下游在自己的模型报告中明示使用。

### 推理优化：给算法和算子各留一个对照组
{: #kacobench}

[字节 Seed 联合研究 KACoBench](https://arxiv.org/pdf/2612.05286v1)（12 月 3 日 v1，表 2–4、9–10）把任务拆成 67 个局部算子、92 个模块、44 个模型级用例。前两类约束输出误差，模型级多数看下游任务质量。智能体可以改算法，也可以改算子。未过门槛的方案按保留基线计 1；最终逐层级取几何平均，不能把总分读成部署吞吐倍数。

| Stable Diffusion 对照 | 算法 | UNet 执行路径 | 相对原基线 |
| --- | --- | --- | ---: |
| 基线 | PNDM 50 步 | 原编译及回退路径 | 1.00× |
| 只改算法 | DPM-Solver++ / Karras 20 步 | 原路径 | 1.64× |
| 只改实现 | PNDM 50 步 | 编译、channels-last、cuDNN autotune | 0.89× |
| 两者一起改 | DPM-Solver++ / Karras 20 步 | 同一候选 UNet 路径 | 2.26× |

四组一起看才知道存在交互：按两项各自收益相乘，会预测 1.64×0.89≈1.46×，和观察到的 2.26× 不一致。论文没有单独隔离哪一项底层配置造成交互。更重要的是，Seed-Evolving 的 159 个默认合格提交中，有 **78 个虽然加速，却过不了更严格的质量检查**。同一套设置换第二种未具名 GPU 重新优化，总分 **2.53→3.47**，通过率仍为 **78.3%**。因此验收应固定质量门槛、硬件和真实请求形状，再同时比较冷启动、稳态和端到端达标吞吐。

五个评测系统的总分依次为 Claude Opus 5 **5.43**、Kimi K3 **4.78**、GPT-6.1 Sol **4.74**、Seed-Evolving **2.53**、DeepSeek-V4.1-Flash **2.42**。每一模型／用例／设置仅完成一次优化，最多 2 小时、100 轮；GPT 走 Codex CLI，其余走 Claude Code。这个分数代表配置下的结果，不是基模通用能力排名。

### 训练优化：先问改动落在作业的哪一步
{: #veomni-systems}

[VeOmni v0.1.15](https://github.com/ByteDance-Seed/VeOmni/releases/tag/v0.1.15) 在 12 月 9 日发布。把随版本发出的变更与其后进入 main 的代码分开：

| 机制 | 公开验证 | 验收时先问什么 |
| --- | --- | --- |
| **DSpark 草稿训练**，随版本发布。[#1502](https://github.com/ByteDance-Seed/VeOmni/pull/1502)／[#1554](https://github.com/ByteDance-Seed/VeOmni/pull/1554) | DeepSeek-V4.1-Flash 训练、权重转换与导出；默认切断 MTP 损失到主干、词嵌入和共享输出头的梯度 | 主干还能从自己的损失更新。若目标是冻结主模型只训 draft，应核对 optimizer 参数组和训练前后主干权重；接受长度与服务速度须另测 |
| **昇腾 CANN DSA 上下文并行**，随版本发布。[#1477](https://github.com/ByteDance-Seed/VeOmni/pull/1477) | 内核靠 KV 长度减 Q 长度推断位置；适配层把 KV 截到分片对应的查询结尾，packed 分片按相交样本处理。公开训练对照两层、4K、99 步，CP1→2 同时变了 EP4→8 | 固定卡数和 EP 再比 CP；分别测正确性、复制的 KV 和实际通信时间。不能据此声称全模型长序列 scaling |
| **AMD ROCm Triton 稀疏检索**，发版后入 main。[#1442](https://github.com/ByteDance-Seed/VeOmni/pull/1442) | MI308X 检索算子前后向 **25.18→4.71 ms**；8 卡、三层 BF16 SFT 代理整步 **1036.88→1026.34 ms**。长序列通过分块保留精确 Top-k；带 indexer loss 的路径要求 CP 和 Ulysses SP 都为 1 | **5.35× 算子，约 −1.02% 整步时延。** 两组测法不相同，不能倒推算子占比；先在同一次 profile 里量计算、重叠和阻塞 |
| **EP 归并与 Muon 显存**，随版本发布。[#1548](https://github.com/ByteDance-Seed/VeOmni/pull/1548)／[#1532](https://github.com/ByteDance-Seed/VeOmni/pull/1532)／[#1567](https://github.com/ByteDance-Seed/VeOmni/pull/1567) | 专家返回的重复 token 改为稳定排序后 FP32 累加；A100 局部 permute/unpermute 合计 1.29–4.11×，小形状下 unpermute 单项反而变慢。Muon 把 CPU 动量分批传输，另一个改动提前释放 all-to-all 临时张量（两组 H20 局部测试 −14.3%） | 分别测算子数值、全局梯度裁剪/更新、端到端工作集、重启后续训一致性；局部临时缓冲减幅不能套到整卡显存 |

### 强化学习：两端都叫 FP8，概率未必相同
{: #rollout-parity}

[VeOmni #1543](https://github.com/ByteDance-Seed/VeOmni/pull/1543) 在发版后合入。训练导出的是浮点权重，rollout 在线重新量化。VeOmni rowwise 训练路径的权重 scale 取 2 的幂，对照的 vLLM 使用 amax/448；即使走较接近的 tensorwise/per-tensor，两端也有不同的算子和舍入路径。作者在 **Qwen3-0.6B/1.7B、64 个 prompt、7,615 个响应 token** 上测得成对全词表平均 KL 为 **0.0233 / 0.0248 nats/token**。这是固定版本下的前向对照，不是低精 RL 的收敛结论。

![FP8 训练与 rollout 的权重和概率对齐路径]({{ '/assets/seed-research-fp8-parity.svg' | relative_url }})

更接近实际验收的测法：固定权重与 token 前缀，保留 BF16 参考；先看训练、推理两端的量化编码，再看同一 token 的 logprob 和全词表 KL，最后才改变异步权重版本。这样可以把固有数值差异和策略过旧分开。Cognition 的采用证据说明有人用掉了其中一个稳定性组件，不意味着任何模型都必须用同一个阈值。

### Agent 做对事，还要付多少成本？
{: #agent-contracts}

[Ouroboros](https://arxiv.org/html/2612.08291v1) 是 Rutgers 与字节联合工作，维护的是可写入、可修订、可退休的**经验资产**，和循环语言模型 Ouro 不同。论文报告 SkillsBench 从 **70.3% 到 77.4%**，收益不应外推到所有任务。[Pacta](https://arxiv.org/html/2612.10222v1)（12 月 7 日提交，字节署名）则让已有 Seed 2.1 Pro 生成依次可检查的证据、计划与结果，对数据任务用带校验的 DSL 生成执行计划。Spider 从同模型直接 SQL 的 **75.36%** 到 **88.03%**，模型用量从 **4.28M 到 14.47M token**（约 3.38 倍，未等预算）。生产的 **93.9%** 是有可追踪结果的 **462/492**，全组 500 条。这是行业落地证据；若比较效果和成本，仍需在相同 token 或调用预算下复跑，并保留人工复核、未执行和未解决三类状态。

## 五、影响力核对：谁用了谁？
{: #impact}

这里从下游报告与代码反查四种不同关系：结构派生、训练实际使用、框架适配、评测或产品接入。上节的 VeOmni 适配 DeepSeek 与本表 Intern Lumina U2 使用 VeOmni，是两种相反方向的证据。

| 下游或被研究者 | 原始证据中的具体动作 | 判定与边界 |
| --- | --- | --- |
| **DeepSeek mHC → V4** | [mHC 论文](https://arxiv.org/html/2512.24880v2)明说建立在 HC 上；[V4 §2.2](https://arxiv.org/html/2606.19348v1#S2.SS2)披露自己的约束残差实现 | **A/C，改造采用。** [Seed Hyper-Connections](https://arxiv.org/abs/2409.19606) v1 2024-09，根工作不计入本窗口；V4 采用的是 DeepSeek 的约束变体，不是窗口内 HiRes |
| **Qwen3.8-Flash-Next → Qwen4-35B-A3B** | [Qwen 官方 §2.2](https://arxiv.org/html/2608.30320v1#S2.SS2)明引 Seed HC；[发布仓](https://github.com/QwenLM/Qwen4)把 Flash-Next 定义为架构预览；[正式权重配置](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/main/config.json)明确为 4 分支 | **A/C，改造传承；窗口内 VWN 是 C，相关工作引用。** Qwen 保留宽残差，改成逐通道读门和逐分支标量写门，不保留独立跨分支混合矩阵。不等于直接用了 DeepSeek mHC 或 Seed VWN |
| **DeepSeek Engram** | [§3.2 的 OverEncoding 对照、§7 的相关工作](https://arxiv.org/html/2601.07372v1#S3.SS2)：对照 [Over-Tokenized Transformer](https://arxiv.org/abs/2501.16975) 的输入侧 hash n-gram；正文也列出 UltraMemV2 | **B/C，做了对照和引用。** 两者词表、内存位置、读写方式不同。OTT arXiv 2025-01，ICML 2025 正式发表在窗口内但不重算；UltraMemV2 在窗口内 |
| **DeepSeek-V3.2 的 off-policy mask** | [§3.1 Eq. 9](https://arxiv.org/html/2512.02556v1#S3.SS1)按序列平均 log-ratio 作筛选，规则针对负优势条件；Seed 报告也讨论类似几何比率和屏蔽 | **相关机制已确认，直接归因未确认。** DeepSeek 文本没有明确给这一 Seed 来源；阈值和掩码作用不同，作者更新的说法不能替代下游的一手确认 |
| **Cognition / Windsurf SWE-grep** | [Cognition 训练说明](https://cognition.com/blog/swe-grep)在 RL 不稳定段链接 Seed 的错配报告，说明其训练遮掉极端重要性比率的轨迹；SWE-grep 系列服务 Fast Context | **A，明确的模型训练组件采用。** 不是采用 Seed 的基础模型、权重或整个 RL 系统 |
| **上海人工智能实验室 / Intern Lumina U2** | [报告 §5.2–5.3](https://arxiv.org/html/2610.20818v1#S5)明确列 VeOmni、CANN 与 HCCL；16.9B 总参、约 1.4B 激活，五阶段全程 1,024 张昇腾 910B。按表 3 合计约 1.05T token（含 SFT）；[公开代码](https://github.com/InternLM/InternLumina-U2/tree/ascend-npu-support)也保留 VeOmni 衍生版本 | **A，外部模型训练框架采用。** 192 GPU 的参考作业计 650B token，硬件、并行和预算不同，不能算作 VeOmni 的性能提升；不是采用 Seed 基模 |
| **蚂蚁 / Robbyant LingBot-VLA** | [报告 §4.2](https://arxiv.org/html/2601.18692v1)把 VeOmni 的 HSDP 思路改成动作专家专用分片组 | **A/C，方法改造进入训练。** 不代表部署整套框架 |
| **DAIMLD / Closing the Loop** | [报告](https://arxiv.org/html/2610.00673v2)明确保留 Ouro 循环结构，从零训练 1.4B、310B token；大部分评测仍落后于同尺寸 Ouro | **B，独立复训验证结构。** 未复用原权重；也不是等预算质量对照 |
| **上交与同济 / LoopAhead** | [报告](https://arxiv.org/html/2610.21594v2)冻结三个 Ouro 检查点、每 token 固定四轮，在 A40 上验证配套草稿网络 | **B，公开权重成为独立推理研究的底座。** 单卡单请求实验，不代表生产吞吐，也不是 DSpark/MTP 的直接对比 |
| **vLLM / NVIDIA 的 AFD** | [vLLM RFC #22799](https://github.com/vllm-project/vllm/issues/22799)与 [NCCL #2111](https://github.com/NVIDIA/nccl/issues/2111)讨论专家/注意力拆分时引用 ByteDance 等公开方案 | **C/设计参考。** [MegaScale-Infer](https://arxiv.org/abs/2504.02263) v1 早于窗口，SIGCOMM 发表在内；不能跟踪到原样部署 ByteDance M2N |
| **RobustRL / ByteRobust** | [OSDI 2026 RobustRL](https://www.usenix.org/conference/osdi26/presentation/chen-zhenqian)实现其为故障恢复对照，在 256 GPU、Qwen3-8B-Math 的注入故障实验比较 | **B，独立实现可对照。** 角色级 RL 恢复的特定优势，不足以推翻 ByteRobust 原生产作业 97% ETTR；故障模型、负载、恢复边界不同 |
| **Hugging Face TRL / verl 框架生态** | [TRL 的 DAPO 说明](https://huggingface.co/docs/trl/main/en/paper_index#dapo-an-open-source-llm-reinforcement-learning-system-at-scale)与 [verl](https://github.com/verl-project/verl)的公开配方与支持矩阵 | **A/B，框架级落地，不是原模型采用。** [DAPO](https://arxiv.org/abs/2503.14476) v1 在窗口外，生态延伸可追；支持 DeepSeek/Qwen 权重，只证明框架能用这些模型 |
| **OpenAI / Google / Anthropic 被 Seed 分析** | [HarnessDev](https://arxiv.org/html/2609.01437v1)评估 GPT、Claude、Gemini、DeepSeek 与 Qwen 的 Agent harness；[Chain-of-Experience](https://arxiv.org/html/2608.18027v1)用 GPT-5、o3 等 API 测无需更新模型权重的经验复用；[OpenAI gpt-oss 报告](https://arxiv.org/html/2508.10925v1)未提供 Seed 采用证据 | **D，Seed 分析其他厂商。** 自带执行器/统一执行器会改变排序，横向对比不是同权重同环境；gpt-oss 在 Seed-OSS 之前发布，不可能由后者反向影响这次发布 |
| **Qwen 深度剖析** | [SAE Interprets MoE](https://arxiv.org/abs/2611.08089v2)在 Qwen3-30B-A3B 上分解专家激活；[Cross-Layer TopK](https://arxiv.org/abs/2611.09233)研究跨层的稀疏解释；MoLT/FlashMorph2 在 Qwen 权重上适配 | **D，使用 Qwen 作为研究对象或起点。** 不伪装成阿里采用 Seed 架构 |
| **MTEB / Seed1.6-Embedding** | 评测项目的代码明示接入 Seed 嵌入接口 | **B，第三方集成。** 能独立评测，不代表被别家训练吸收 |
| **MiniMax M1 / 美团 LongCat-Flash-Thinking** | [MiniMax M1 §2](https://arxiv.org/html/2506.13585v1)明说使用 DAPO dynamic sampling 和 length penalty；[LongCat §3.2.2](https://arxiv.org/html/2509.18883v2#S3.SS2.SSS2)注明 DAPO 等是三阈值裁剪的来源，并将动态抽样改成有放回形式 | **A，明确采用并修改组件。** 两份模型报告都在窗口内；DAPO 原文在窗口外。CISPO 不等于 DAPO，LongCat 也没有照搬 |
| **Kimi K2.5 / MiniMax M2** | [Kimi 2.5 报告](https://arxiv.org/html/2602.02276v1)明确用 Seed 领衔的 FinSearchComp T2/T3；[MiniMax M2 模型卡](https://huggingface.co/MiniMaxAI/MiniMax-M2)报告 global 切片得 65.5，并区分自行同场测与取官方值的对手 | **B，外部评测采用。** T2/T3 和 global 不是同一个切片，不推导分数差，更不是训练采用 |
| **Adobe / Vercel / Runway** | [Adobe Firefly](https://www.adobe.com/uk/products/firefly/partner-models/seedance.html)、[Vercel AI Gateway](https://vercel.com/changelog/seedance-2.0-video-now-available-on-ai-gateway)、[Runway API](https://dev.runwayml.com/learn/seedance-2-0-api)提供 Seedance 2.0 | **A，外部产品接入。** 用户能调用 Seed 模型，是可核验商业传播，不是外部团队使用 Seed 的训练算法 |

### Qwen 对 Seed 的借鉴：保留四条流，重写读写方式
{: #qwen-gated-residual}

把这四条残差流看成每个 token 的四条信息通道。Qwen 的读门给各分支的各通道分别加权，再合成一条输入给 Attention 或 FFN；模块输出用每分支一个标量写回，叠加到该分支原来的残差。它去掉的是一张**单独负责老残差跨分支混合的矩阵**，并不是说四条流彼此完全隔离：它们仍共同参与同一次读和写。DeepSeek mHC 则保留这项混合并约束混合矩阵。[Qwen §2.2](https://arxiv.org/html/2608.30320v1#S2.SS2) · [DeepSeek mHC](https://arxiv.org/html/2512.24880v2)

| Qwen 对照，25B-A3B／560B tokens | 训练 loss | 9 项下游平均分 |
|---|---:|---:|
| Pre-norm | 1.617 | 50.91 |
| 静态 mHC | 1.596 | 52.49 |
| 动态 mHC | 1.594 | 54.47 |
| Gated Residual | 1.590 | 54.66 |

后三种都用 4 个分支。静态到动态的 loss 只降 0.002，下游均分却多 1.98 点；普通残差到静态 mHC 的 loss 降了 0.021，均分只多 1.58 点。两种指标都值得看，但这是**Qwen 在 25B-A3B 上做的受控结构消融**，不是正式 Qwen4 权重能归因于某一组件的增益。Qwen 在同节独立引用 VWN 为相关架构；其 GatedNorm 则归给 [Qiu 等人](https://arxiv.org/abs/2601.22966)，不能写成采用 SeeDNorm。

两个特别值得读的反向分析：

- **DeepSeek V4 的长上下文并不只有一个分数。** [Periodic Weak Spots Fig. 2](https://arxiv.org/pdf/2609.36322)在 128K 检索中，对齐内容位置统计后扫描相位，作者报告 V4-Flash 最好–最差相位差基模约 40.2 点，后训约 19.1 点；V4-Pro 34.8→14.8 点；V4.1-Flash-0910 约 6.1 点。它说明分块压缩的步幅会造成结构性弱点，**不是模型平均掉 40 点**。这比泛用榜单更适合验证新 KV 算法。
- **OpenAI 等 Agent 的表现，取决于给它什么环境。** [EdgeBench](https://arxiv.org/html/2607.05155)在 134 项真实环境任务跑长时交互，拟合 Agent 从经验中改进的曲线；Codex、Claude Code 等执行器和上下文配额不同。它研究的是环境中学习，不是底座预训练的 scaling law；也不能凭分数把「模型」和「执行器」的效果拆开。另有 [WideSeek](https://wideseek-ai.github.io/) 与 [FinSearchComp](https://arxiv.org/abs/2509.13160) 对 GPT/DeepSeek 等作研究，分别看广度搜索与金融检索，不是训练采用。

[DeepSeek V4.1 §2.4](https://arxiv.org/html/2609.19969)另外确认了下游自己的 Single-Pass mHC 与 Engram。把因果链写清楚后，最可靠的结论是「有可追的结构祖先和经过改造的子代」，不是「DeepSeek 整体用了 Seed 架构」。类似地，原始 DAPO、[MegaScale-MoE](https://arxiv.org/abs/2505.11432)、[MegaScale-Data](https://arxiv.org/abs/2504.09844)、[Triton-distributed](https://arxiv.org/abs/2504.19442) 与 ShadowKV 都是重要前史，但不能为了让本窗口更热闹，把会议收录、修订和仓库更新当成全新论文。

## 六、模态边界：生成模型的影响往往比闭源语言架构更直观

[Seedance 1.0](https://arxiv.org/abs/2506.09113)、[1.5 pro](https://arxiv.org/abs/2512.13507)、[2.0](https://arxiv.org/abs/2604.14148)是重要报告线，从视频生成到原生音视频再到更复杂的多模态控制；[2.5 的官方发布](https://seed.bytedance.com/en/research/)与完整技术报告不是一回事。[SeedVR2](https://arxiv.org/abs/2506.05301)有 [ComfyUI 的可用流程](https://github.com/Comfy-Org/docs/blob/main/tutorials/utility/seedvr2.mdx)。[Seedream 4.0](https://arxiv.org/abs/2509.20427)把图像生成、编辑与多图组合放在同一套系统。其后 [Seedream 5.5 的官方页面](https://seed.bytedance.com/en/seedream5_5)是另一个产品节点，不当作架构论文。

这组证据比闭源语言栈的「猜结构」实在：可以明确看见外部产品部署或工作流接入，但不能由此推出第三方训练方法的传承。

[Seed LiveInterpret 2.0](https://arxiv.org/abs/2507.17527)、[SeedRealtime](https://seed.bytedance.com/en/seedrealtime)、[全双工语音/表情/姿态研究](https://arxiv.org/abs/2610.21452)、[Seed3D 1.0](https://arxiv.org/abs/2510.19944)／[2.0](https://arxiv.org/abs/2605.13862)、[GR-3](https://arxiv.org/abs/2507.15493)保留在边界专题。它们为低延迟时序交互、统一条件建模、世界模型与动作提供材料；不要把它们的原生模态评测混到语言基模榜。类似地，2026 年 11 月的 [VaRL](https://arxiv.org/abs/2611.40610)是扩散后训练机制研究，不能说已经进入 Seedream 或 Seedance 产品。

统一理解与生成也要区分论文和模型工件。[GenFirst](https://arxiv.org/abs/2608.29335)仍是 8 月论文：先让生成目标塑造潜变量，再逐步提高重建权重；12 月 2 日新增的是 [EAR 训练与采样代码](https://github.com/ByteDance-Seed/GenFirst/commit/138509545c)与[模型工件](https://huggingface.co/ByteDance-Seed/GenFirst)，仓库代码和非商用权重的授权不同。[UniFlux](https://arxiv.org/html/2612.06439v1)是包含字节作者的联合工作，用共享跨模态奖励协调图像理解和生成；使用 FLUX 不代表 FLUX 原团队采用这套方法。[NativeFOA](https://arxiv.org/abs/2612.03408)是空间音频的字节联合工作，单列为相邻模态。

## 七、给架构与系统团队的验收顺序
{: #takeaways}

1. **基模结构：先看同质量成本，再谈卡数。** 对照 FLOPs、token、激活显存、HBM 流量和通信，用真实 token 分布验 HiRes、ConceptMoE、MoLT；别拿论文里的验证 loss 节省比例换算在线延迟。
2. **推理优化：至少做四组。** 原算法与新算法、原内核与新内核交叉配对，固定硬件、质量门槛和负载。报算子耗时、整步时间与达标吞吐，同一张表让读者看到哪个环节真的变快。
3. **RL：固定策略版本再对数值，改动一次只跨一条边界。** 分开验证权重编码、logprob、草稿梯度与主干更新，再动并行度或异步刷新。Agent 还要计入工具等待、奖励和验证预算；目标是固定质量下的有效样本与任务完成率。
4. **产业影响：沿下游原文逆查。** 分开记结构继承、训练实现、推理适配、评测接入和商业分发。至本次核验，强证据仍集中在 Seed 技术的局部采用和开源工程扩散，不能据此反推未披露的基模架构。

## 附录：可下载的论文底表
{: #catalog}

- [官网发现目录 CSV]({{ '/assets/seed-publications-window.csv' | relative_url }})：12 月 5 日快照在官网索引日期窗口内的记录，不覆盖新增的站外核验。它用的是索引日期，不保证是首次公开，保留 AI for Science、机器人等排除项，以便复核筛选。
- [专题资料索引 CSV]({{ '/assets/seed-research-core-index.csv' | relative_url }})：正文及扩展阅读，按技术桶、时间口径、出版物类型和原始链接整理。明确区分窗口内首发、窗口外前史和产品/模型卡。
- [Hugging Face Seed 机构论文](https://huggingface.co/ByteDance-Seed/papers)、[GitHub Seed 组织](https://github.com/ByteDance-Seed)、[Seed 官方面向研究的目录](https://seed.bytedance.com/en/public_papers/)。这三处都不是互相等价的全集。

复核办法：官网 Publications 按新到旧遍历 15 页，用 ArticleID 合并两语言结果；日期统一按中国标准时间转换，区分 UTC 投稿日期、北京日历和发布日，逐条检查核心论文 v1 或原始报告。没有给出交叉机构引用总数排名：arXiv → 会议稿会重复，读者自报、代码移植和真正训练采用无法通过同一个引用数比较。本文只对明确核验到的证据负责。
