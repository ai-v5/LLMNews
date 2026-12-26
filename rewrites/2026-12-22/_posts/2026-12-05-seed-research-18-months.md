---
title: "字节 Seed 研究地图：从基模架构到训推工程，谁真正用上了？"
date: 2026-12-05T17:10:00+08:00
last_modified_at: "2026-12-22"
summary: "梳理 18 个月内的基模与算法工作，结合 KACoBench、VeOmni、FP8 训推对照及下游原文，区分论文指标、整步收益与实际采用。"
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
---

## 三条核心判断

到 2026 年 12 月 10 日（北京时间），公开材料里最新的 Seed 通用基模仍是 Seed2.1，还没有新一代通用基模的技术报告。但这不妨碍看清过去 18 个月里哪些工作值得跟。最有说服力的证据集中在这三条线上：

1. **基模结构看传承。** DeepSeek 和 Qwen 从同一个宽残差思路分出两条路线：前者做受约束的分支混合，后者改用更轻的读写门。两者的共同源头 Hyper-Connections 首发于 2024 年，落在 18 个月窗口之前。窗口内新发的 UltraMemV2 和 Virtual Width Networks 拿到了明确引用，是否实际部署需要单独找代码或报告确认。
2. **训推工程看整步。** KACoBench 把算法和算子放在同一质量门槛下拆开测。VeOmni 最近公开的一组对照反差更直接：DeepSeek-V4 的稀疏检索算子在 MI308X 上加速了 5.35×，另一组训练代理的整步时延只降了约 1%。做系统规划，关键是看算子占关键路径多久，以及加速后瓶颈移到了哪里。
3. **产业影响看下游原话和代码。** Cognition 明确说训练 SWE-grep 时用了 Seed 报告讨论的极端重要性比率屏蔽；上海人工智能实验室披露用 VeOmni 跑完了千卡训练。反过来，Seed 用 VeOmni 适配 DeepSeek 权重、拿 GPT 做评测，证据很扎实，只是方向相反。公开材料中目前还没有 GPT/o 系列或 gpt-oss 在训练、结构或部署里采用本窗口 Seed 成果的记录。

## 一、范围与证据分级
{: #method}

- **时间范围：2025-06-05 至 2026-12-10。** 论文以 arXiv v1 或首个可识别的官方技术材料为准，官网收录日期只作发现索引。正式会议、技术报告和模型卡各有价值，同一工作后续转投或改版只计一次，产品日、论文日、会议日与归档日分别记录。
- **团队归属：** 依据 Seed 官方索引、官网/模型卡、署名中的 Seed、官方组织仓和项目页确认。泛 ByteDance、AML、豆包产品名和其他部门的工作单列旁证；联合工作明确标注为联合。
- **选题边界：** 正文覆盖语言、推理、代码、通用多模态基模，注意力/路由/记忆/优化/扩散/数据，RL/Agent，以及训推系统、可靠性与推理内核；影响方法的生成、语音、世界模型放在单独小节。常规视觉任务、机器人硬件、生化和普通应用评测留在检索底表，与通用基模分开算。
- **底表与精选分开：** 附录两张 CSV 分别存放官网原始发现记录（含排除项、早期重刊和同步误差）与专题索引（含站外核验补充）。遍历官网 15 页合并去重后，共得到 271 条可访问记录，官网接口显示总数为 299；其中 12 月 5 日快照有 157 条的索引日期落在窗口内。复查时官网总数仍是 299，首页最新一条是 11 月 14 日的 OpGuard。修订后的专题索引共 168 条资料，包括前史、版本修订和软件工件。交叉检索覆盖了官网分页、Hugging Face 机构页、官方模型卡/仓库和论文库；受官网语言过滤、外部作者上传和出版滞后影响，联名或未索引的预印本可能仍有遗漏。

![Seed 结构谱系与外部证据图]({{ '/assets/seed-research-evidence.svg' | relative_url }})

图里用三种箭头区分关系：派生/部署、实际对照/明确引用、仅被研究。自家生产和第三方采用是两条独立的轴，看的是实际用法，不是会议档次、星标或讨论热度。

| 等级 | 判定条件 | 实际含义与边界 |
| --- | --- | --- |
| **A：外部实际使用** | 下游团队明确声明某方法用于其模型训练、推理或产品，或开源工程确实实现了该方法 | 指向具体组件或框架的落地；完整复用、设为默认或沿用 Seed 权重需另行确认 |
| **B：独立实现、对照或部署框架** | 存在外部代码、消融、复现，或框架/评测适配器实现了公开接口 | 验证了工程可复现或可接入，原模型团队自身是否采用另算 |
| **C：引用或技术传承** | 论文正文或参考文献可追踪；若已派生上线，同时记为 A | 表明学术谱系和参考关系，实际代码执行要看工程证据 |
| **D：Seed 分析或比较别人** | Seed 把 DeepSeek、Qwen、GPT、Claude、Gemini 等作为研究对象、权重起点或基准 | 反映 Seed 在研究或适配外部模型，影响方向朝 Seed 一侧 |
| **I：内部生产或作者实验** | Seed 生产统计、作者实验或产品系统卡 | 工程参考价值很高，反映的是字节内部状态 |

## 二、基模谱系：公开了哪些架构，哪些只报了能力
{: #models}

| 首次公开 | 基模或报告 | 公开内容 | 工程读法 |
| --- | --- | --- | --- |
| 2025-06-25 | [Seed1.6 技术说明](https://seed.bytedance.com/en/blog/introduction-to-techniques-used-in-seed1-6) | 披露 230B 总参 / 23B 激活的预训练底座，经多模态续训与 AdaCoT RL 按难度决定是否显式思考 | 思考触发率在 MMLU 约 37%、MMLU-Pro 约 70%、AIME/BeyondAIME 约 90–100%，描述的是样本上的策略行为；各线上 API 变体的具体参数规模未逐一披露 |
| 2025-06-28 | [Seed1.6-Embedding](https://seed.bytedance.com/en/blog/built-on-seed1-6-flash-seed-1-6-embedding-launched) | 基于 Flash 底座的嵌入模型，文本/视觉支线独立于生成 API | [MTEB 已接入接口](https://github.com/embeddings-benchmark/mteb/blob/main/mteb/models/model_implementations/seed_1_6_embedding_models.py)，属于第三方评测适配器 |
| 2025-07 至 12 | [Seed-Prover](https://arxiv.org/abs/2507.23726)、[BFS-Prover-V2](https://arxiv.org/abs/2509.06493)、[Seed-Prover1.5](https://arxiv.org/abs/2512.17260) | Lean 证明器、验证反馈与多轮搜索；1.5 在 Putnam 上报告 9 小时解出 11/12 | 成绩打包了搜索预算、形式化题面和 Lean/几何求解器整套系统，读的时候要把工具和模型算在一起；与 OpenAI 题目重合属于评测交集 |
| 2025-07/08 | [Seed Diffusion](https://arxiv.org/abs/2508.02193) | 代码扩散模型预览；特定 H20 方案下报告 2,146 tok/s | 扩散并行写多个位置，这组速度来自特定 H20 并行配置，对比自回归单流 decode 或 API 总壁钟需要统一吞吐和延迟定义；Mercury 和 Gemini Diffusion 是文中对照 |
| 2025-08-20 | [Seed-OSS](https://github.com/ByteDance-Seed/seed-oss) | Apache-2.0，36B 级 Base（含两种数据配置）和 Instruct，[官方报告](https://seed.bytedance.com/en/blog/seed-oss-open-source-models-release)称训练 12T token，原生 512K | [Transformers 已合入实现](https://huggingface.co/docs/transformers/model_doc/seed_oss)，是可检查、可再训练的开放权重。闭源 Seed1.6/1.8 权重仍未公开；512K 是最大配置长度，高并发 SLO 需另测 |
| 2025-12 | [Seed1.8 模型卡](https://github.com/ByteDance-Seed/Seed-1.8/blob/main/Seed-1.8-Modelcard.pdf) | 公开搜索、代码、GUI 等 Agent 能力与评测，官方目录记为 12 月 17 日 | 重点说明能力组织方式，完整底座、训练算力和配方仍属未公开信息 |
| 2026-02 / 2026-06 | [Seed2.0 发布](https://seed.bytedance.com/en/blog/seed-2-0-official-launch)、[正式模型卡](https://arxiv.org/abs/2607.00248) | 覆盖 Pro、Lite、Mini、Code；多模态、工具、记忆和长链 Agent 评测 | 发布博客与正式模型卡对应同一代产品。可用来对比行业能力分布，骨干是否用了 HiRes、ConceptMoE 及总参规模仍未披露 |
| 2026-06-23 | [Seed2.1 官方说明](https://seed.bytedance.com/en/blog/seed2-1-officially-released-advancing-ai-productivity)、[模型卡目录](https://seed.bytedance.com/en/seed_model_portfolio) | Pro/Turbo，面向科研、系统编程与通用 Agent | 定位是产品对标和能力说明，预训练配方仍未公开，横向榜单分数体现的是外部对标结果 |

模型发布线建议与论文索引分开看。[Seed 官方模型目录](https://seed.bytedance.com/en/seed_model_portfolio)里 Seed2.1 是通用基模主线；12 月的字节 Pacta 报告调用的是既有 Seed 2.1 Pro。近期音频、视觉发布也各自成线。想知道某个线上检查点用了哪种注意力、专家或残差，还是要等该版本的专门技术报告或开源代码。

## 三、基础算法：改动落在哪一段计算
{: #algorithms}

### 1. 解耦参数、残差容量与每 token 计算

| 工作 | 改动与关键结果 | 工程评估要点 |
| --- | --- | --- |
| [UltraMemV2](https://arxiv.org/abs/2508.18756) | 用稀疏键值记忆替代单纯堆专家，每块加记忆并重调值投影与记忆/FFN 配比。最大实验 120B 总参 / 2.5B 激活；同算力同参数下追平 8 专家 MoE，三项记忆/ICL 指标分别 +1.6、+6.2、+7.9 点 | 少访权重只是第一步；线上延迟还要看键检索、访存局部性和合批后的候选规模。DeepSeek 在记忆相关工作中引用了它 |
| [Cortex](https://arxiv.org/abs/2610.20399) | 把上下文知识或技能写入参数记忆；作者在 14B 上做 50 次编辑，恢复 88.9% 编辑收益并保留 99.8% 原有性能 | 定位是参数记忆编辑。落地前要验编辑顺序依赖、错误覆盖和跨域回退；它和压缩生产 KV cache 是两码事 |
| [ConceptMoE](https://proceedings.mlr.press/v306/huang26cl.html) → [Multi-Ratio](https://arxiv.org/abs/2610.14074) | 先把 token 合并成概念再送入重计算块，后续支持同模型多压缩率。在特定 CodeChat/CoSQL 设置下，相对作者 Large MoE 基线分别省下 41.1% 和 12.3% FLOPs，得分高 5.87 和 2.68 个百分点 | 省下来的是该配置下的算术量。概念边界会改变负载形状，算卡数前要测路由倾斜、dispatch 开销以及长短请求混跑 |
| [Post-LayerNorm / SEED](https://arxiv.org/abs/2601.19895)、[HiRes](https://arxiv.org/abs/2610.41711) | 前者重审深层归一化与深度稳定性；后者将跨层残差存储宽度 D 和层内计算宽度 d 解耦，仅在层边界读写宽状态。HiRes 在 OLMoE-1B-7B / 500B token 上报 loss −0.0208、下游 +1.14 点 | 文中把 mHC 和 AttnRes 作为对照方案。除了 FLOPs，还要把激活显存、残差重排、并行通信和 checkpoint 成本算进总账 |
| [Spectral Condition for μP](https://arxiv.org/abs/2603.00541)、[SPARKLING](https://arxiv.org/abs/2602.02472)、[Nexus](https://arxiv.org/abs/2604.09258) | 分别研究宽深变化时的尺度迁移、逐步加宽时保信号兼破对称，以及同预训练 loss 解为何泛化不同 | 做对照实验时应锁定 data order、学习率、FLOPs 和下游评测，单看 loss 容易漏掉泛化差距 |
| [Token-adaptive FFN](https://arxiv.org/abs/2605.26647) / [LLMs as Noisy Channels](https://arxiv.org/abs/2605.23901) | 前者让不同 token 自选激活组合；后者从信息论分析容量和缩放 | 适合作为机制和分析参考，与闭源豆包参数或前沿规模无直接换算关系 |

### 2. 减少 KV 搬运与复用深度

| 工作 | 数据流变化 | 解读与工程要点 |
| --- | --- | --- |
| [MoDA](https://arxiv.org/abs/2603.15619) | 当前层既做序列注意力，也跨深度读取前层 KV。作者报 64K 对 FA2 的内核效率 97.3%；1.5B 实验下游均分从 62.28 升至 64.39（+2.11 点），增加 3.7% FLOPs | 97.3% 是 64K 内核效率，扩到 128K 以上或换算成端到端速度需要另测；跨深度读 KV 也有额外内存和访存账单 |
| [PISA / Block Sparse Attention](https://arxiv.org/abs/2609.31093) | 用金字塔候选搜索定位重要块，避免枚举全部块对，目标是对数线性选择复杂度 | 评估时要把候选选择开销和算子利用率加进去。它与 DeepSeek 的 DSA/CSA/HCA 属于平行探索，无公开继承证据 |
| [Mixed-Dimension KV](https://arxiv.org/abs/2603.20616)、[Periodic Weak Spots](https://arxiv.org/abs/2609.36322) | 前者在多粒度间分配缓存预算，后者检验分块压缩对位置相位的敏感性 | 均值容易遮住特定相位的掉点，长上下文测试要扫位置、任务、窗口和缓存布局 |
| [Virtual Width Networks](https://arxiv.org/html/2511.11238v2#S5.SS2.SSS2)（2025-11-14 v1） | 残差和嵌入比骨干更宽，每层读成窄输入做 Attention/FFN，算完再写回宽状态 | 在 3.3B 激活 MoE、8× 虚拟宽度的实验中，达到相同 next-token 和 next-two-token 训练损失分别只需基线 1/2.5 和 1/3.5 的 token；这是 token 效率，墙钟时间和推理速度另算 |
| [SeeDNorm](https://arxiv.org/abs/2510.22777)（2025-10-26 v1，ICLR 2026） | Seed 与北航让归一化缩放系数依赖当前输入，保留部分输入范数信息 | [作者表 1](https://arxiv.org/pdf/2510.22777v3#page=7) 的 1T token 改造 OLMoE-7B（1B 激活）中，C4 英文验证 loss 从 2.644 降至 2.631，ARC-Challenge 从 40.8 升至 44.5；属作者改造实验 |
| [SMELT](https://arxiv.org/abs/2609.01343)、[MoLT](https://arxiv.org/abs/2611.34923) | 前者对齐每 token FLOPs、非嵌入参数与 KV 后评估 loop；后者学习跨循环 KV 选择，在 700M 对照中报 1.7× 验证 CE token 效率 | 物理参数只计一次，计算量按实际循环轮数累加。1.7× 指达到同 loss 所需 token 更少，在线 decode 延迟另测；MoLT 在 Qwen3.5-0.8B 上续训是 Seed 联合团队适配 Qwen |
| [Ouro / Scaling Latent Reasoning](https://arxiv.org/abs/2510.25741) | 开源 1.4B/2.6B 物理参数的循环语言模型，复用共享块并可动态增加推理深度 | 增加循环轮数只增算力和延迟，不增独立权重。该架构已被外部团队复训，也被拿去做投机验证（见第五节） |
| [FlashMorph2](https://arxiv.org/abs/2611.24809) | 将全注意力/线性注意力选层从软混合改为执行采样出的离散结构，并联合恢复权重 | 属针对 0.6B–8B Qwen 的结构转换研究，由 Seed 团队完成 |
| [Recycler](https://seed.bytedance.com/en/public_papers/1792932657675) | 在采样 token 旁经轻适配器传入上一步连续隐藏态，用 MTP 头实验分析离散 token 路径丢失的信息；原稿两遍训练成本约为普通训练的 2× | 它改的是主模型计算路径，而非提高原主模型对 MTP/DSpark 草稿的接受率。落地前要单独验证并行性、数值一致性和服务调度 |

[In-Place TTT](https://arxiv.org/abs/2604.06169) 和 [Modular TTT](https://arxiv.org/abs/2608.07110) 走了另一条路：不传递连续隐藏态，而是把可适配能力放进指定层。In-Place TTT 在单次请求内更新 FFN 的部分权重，作用范围限于当前请求，工程上需要单独验请求隔离、状态恢复和长序列成本。

### 3. 扩散语言模型与统一多模态

- **Seed Diffusion、[Stable-DiffCoder](https://arxiv.org/abs/2601.15892)、[Improved Large Language Diffusion Models](https://arxiv.org/abs/2606.25331)、[Multi-Mask DLM](https://arxiv.org/abs/2607.19686)** 聚焦三个工程问题：一次并行预测多少位置、几步填满、怎么做等预算基线。Stable-DiffCoder 以 Seed-Coder 的架构、数据和训练为受控起点，属于内部/联合复用。
- **[Cola-DLM](https://arxiv.org/abs/2605.06548) → [Cola2](https://arxiv.org/abs/2610.31305)：** 先在连续语义空间做扩散，再解码回词。Cola2 联合调整 span 编码、流式潜变量先验和 block-causal 扩散解码。文中 346.03B 是源 token 数；模型基于已有组件初始化，且报告的检查点尚未收敛，对照时要区别于从零预训练的等预算口径。
- **[Context Unrolling](https://arxiv.org/abs/2604.21921)、[Representation Forcing](https://arxiv.org/abs/2605.31604)、[UniDDT](https://arxiv.org/abs/2606.16255)、[长上下文 VLM](https://arxiv.org/abs/2605.13831)** 分别改动上下文组织、跨模态表示瓶颈、统一理解/生成架构与长上下文训练策略。这几项是可独立消融的设计点，目前还没有公开证据表明它们已经全部整合进 Seed2.1。

### 4. 在特征空间看专家分工

[SAE Interprets MoE v2](https://arxiv.org/abs/2611.08089v2)（12 月 2 日修订）分析了 Qwen3-30B-A3B 的第 4、30、46 层。作者先用稀疏自编码器（SAE）识别 MoE 输出里的特征，再利用编码器的线性部分，把特征的激活前数值按各专家加权输出拆开。这样做把“被路由选中多少次”和“对特征贡献多少”分开了：多数特征主要由一两个专家驱动；第 30 层相似度较高的 20 对专家（Jaccard > 0.05）里，19 对落在同一粗领域。这个结论来自特定语料、阈值和模型，适合用来辅助大 MoE 设计——评估 1K/2K 专家配置时，我会把特征贡献分工、负载均衡和跨卡通信放进同一张测量表。

## 四、RL 与系统工程：把实验跑成稳定流水线
{: #systems}

| 层次 | 工作与原始证据 | 解决的问题与测量边界 |
| --- | --- | --- |
| 训练/推理数值一致 | [When Speed Kills Stability](https://yingru.notion.site/When-Speed-Kills-Stability-Demystifying-RL-Collapse-from-the-Training-Inference-Mismatch-271211a558b7808d8b12d403fd15edda)、[全流程 FP8 RL](https://arxiv.org/abs/2609.22870) | 同名权重下，rollout 和更新端因算子精度与内核差异会给出不同 token 概率。前者分析错配与极端比率；后者用 Calibrated Clipping 抵消低精度系统偏差，验证范围是作者的 8–32B GRPO/DAPO 实验 |
| 更新目标与可控性 | [UP](https://arxiv.org/abs/2607.06987)、[RLEC](https://arxiv.org/abs/2610.35059)、[Reference Guided RL](https://arxiv.org/abs/2603.01223)、[PAG](https://arxiv.org/abs/2506.10406) | 依次研究按正负优势施加非对称约束、显式置信目标与拒答、难题参考引导、多轮自纠验证。核心都在拆分学习信号的构造方式 |
| Agent 吞吐与轨迹 | [Laminar](https://github.com/verl-project/laminar)、[DistRS](https://www.usenix.org/conference/nsdi26/presentation/zhu-ruidong)、[TensorHub](https://arxiv.org/abs/2604.09107)、[ObsSpec](https://arxiv.org/abs/2610.15246)、[多轮摘要上下文管理](https://arxiv.org/abs/2510.06727)、[AgentGym-RL](https://arxiv.org/abs/2509.08755) | Laminar 解耦生成、训练、版本与缓冲；DistRS 将可验证奖励拆到独立弹性资源池；TensorHub 用不可变对象式权重分发，在各单项场景中最高把空等降 6.7×、权重传输快 4.8×、跨机房 rollout 等待降 19×（分属不同测试）；ObsSpec 在工具执行期间投机推进预测观测，8B/32B 上 Agent 延迟降 9.3% 和 14.2%（测的是 Agent 环节，整轮 RL 迭代需另算） |
| 训练有效时间 | [ByteRobust](https://arxiv.org/abs/2509.16293)、[Reflex](https://doi.org/10.1145/3803437.3805245)、[OpGuard](https://www.usenix.org/conference/osdi26/presentation/zhou-ziming)、[SDCHunter](https://www.usenix.org/conference/osdi26/presentation/zheng) | ByteRobust 在约 20 万 GPU 的平台案例里，单个 9,600 GPU、运行三个月的作业报出 97% ETTR；ETTR 反映有效训练时间占比，计算利用率另看 MFU。Reflex 做事件驱动定位；OpGuard 用可逐位比对的算子边界和指纹查出超过 20 个生产 bug；SDCHunter 区分静默错误复现与设备故障定位 |
| 数据、并行和规划 | [OSDI 数据管线](https://www.usenix.org/conference/osdi26/presentation/chen-luofan)、[MegaScale-Omni](https://arxiv.org/abs/2605.08962)、[Charon](https://arxiv.org/abs/2605.17164)、[NSP](https://arxiv.org/abs/2609.22755)、[veScale-FSDP](https://arxiv.org/abs/2602.22437)、[FlexTrain](https://openreview.net/forum?id=h2yhNcbwSL)、[FastCI](https://arxiv.org/abs/2610.01967) | 数据管线优化热点、副本和预处理，每次评估浪费从 16,800 降至 4,000 GPU·h；Omni 为视觉编码和语言模型配独立并行策略；Charon 是仿真器，在其 NVIDIA 验证集误差 <5.35%、近万卡训练案例 <3.74%（换硬件平台需重新校准）；NSP 面向变长序列；FSDP 和 FlexTrain 解决切分与弹性；FastCI 加速的是研发 CI |
| 推理快路与通信 | [SwiftSpec](https://arxiv.org/abs/2506.11309)、[Split-KV](https://arxiv.org/abs/2611.05926)、[CoCoQuant](https://openreview.net/forum?id=Bxyc3JZtAB) | SwiftSpec 跨设备异步草拟与验证，公开 artifact 在 8×H800、Llama3.3-70B int4-AWQ 上跑出 369 tok/s 均值；Split-KV 训练扩散 drafter 时把 K/V 留本地，CP64 弱扩展 85–91%，相对最快 CP 基线最高 3.67×（测的是训练阶段）；CoCoQuant 联合优化通信量化和计算量化 |

更早的 [POLARIS](https://seed.bytedance.com/en/blog/seed-s-open-source-rl-recipe-makes-4b-model-rival-235b-on-math-reasoning) 是 Seed 与高校的联合配方：按目标模型筛数据并调 rollout 多样性，在指定 AIME 数学评测上让 4B 小模型得分逼近 235B 大模型。这个结果局限在数学推理基准上。

![Agentic RL 各模块与数据流]({{ '/assets/seed-research-rl-flow.svg' | relative_url }})

把整张表串起来，就是一条完整的作业链：**环境与 rollout → 样本/版本传输 → logprob 对齐 → 参数更新 → 状态恢复 → 下一批 rollout**。字节在每个环节都有对应工具。如果要挑最值得移植的组件，我会盯着单位时间内的有效训练 token 和达标任务数，同时盯住对齐误差、P95 等权重时间、环境长尾、丢样/丢步以及重启后质量。单拉某个内核的峰值 tok/s，通常只是把瓶颈推给了相邻环节。

[VeOmni](https://arxiv.org/abs/2508.02317) 把不同模态的训练配方、并行和切分收敛进同一框架。论文首版在 2025 年 8 月，与代码开源和后续会议发表分属不同时间点。和独立成文的 Omni 多模态训练论文相比，VeOmni 已经拿到下游模型报告的明示采用证据。

### 推理优化：把算法和算子拆开对照
{: #kacobench}

[字节 Seed 联合研究 KACoBench](https://arxiv.org/pdf/2612.05286v1)（12 月 3 日 v1，表 2–4、9–10）包含 67 个局部算子、92 个模块和 44 个模型级用例。前两层约束数值误差，模型级多数检查下游任务质量。优化 Agent 可以动算法，也可以改算子。未过门槛的方案按保留基线计 1，总分逐层取几何平均，反映的是基准套件内的综合加速比；部署吞吐得在真实负载下另测。

| Stable Diffusion 对照 | 算法 | UNet 执行路径 | 相对原基线 |
| --- | --- | --- | ---: |
| 基线 | PNDM 50 步 | 原编译及回退路径 | 1.00× |
| 只改算法 | DPM-Solver++ / Karras 20 步 | 原路径 | 1.64× |
| 只改实现 | PNDM 50 步 | 编译、channels-last、cuDNN autotune | 0.89× |
| 两者一起改 | DPM-Solver++ / Karras 20 步 | 同一候选 UNet 路径 | 2.26× |

四组并排放才看得见交互效应：两项单项收益相乘只有 1.64×0.89≈1.46×，实测组合却达到了 2.26×（论文尚未拆出是哪项底层配置促成了这次协同）。更关键的信号在质量门槛上：Seed-Evolving 的 159 个默认合格提交中，78 个确实更快，但没通过更严格的质量检查。换到第二种未具名 GPU 重新优化后，总分从 2.53 升至 3.47，通过率维持在 78.3%。做推理验收，我会先锁死质量门槛、硬件型号和真实请求形状，再把冷启动、稳态和端到端达标吞吐一起拉出来比。

五个参测系统的单次运行得分依次为：Claude Opus 5 5.43、Kimi K3 4.78、GPT-6.1 Sol 4.74、Seed-Evolving 2.53、DeepSeek-V4.1-Flash 2.42。每个模型/用例/配置只跑一次，上限 2 小时、100 轮；GPT 走 Codex CLI，其余走 Claude Code。分数对应的是各自工具链和预算下的优化表现。

### 训练优化：先看改动落在哪一步
{: #veomni-systems}

[VeOmni v0.1.15](https://github.com/ByteDance-Seed/VeOmni/releases/tag/v0.1.15) 发布于 12 月 9 日。下面把随版本发出的改动和发版后合入 main 的代码分开列：

| 机制 | 公开验证 | 验收时先查什么 |
| --- | --- | --- |
| **DSpark 草稿训练**，随版本发布。[#1502](https://github.com/ByteDance-Seed/VeOmni/pull/1502) / [#1554](https://github.com/ByteDance-Seed/VeOmni/pull/1554) | 覆盖 DeepSeek-V4.1-Flash 训练、权重转换与导出；默认切断 MTP 损失回传到主干、词嵌入和共享输出头的梯度 | 主干仍会受自身主损失更新。如果需求是冻结主模型只训 draft，要核对 optimizer 参数组以及训练前后的主干权重；接受长度和服务速度另测 |
| **昇腾 CANN DSA 上下文并行**，随版本发布。[#1477](https://github.com/ByteDance-Seed/VeOmni/pull/1477) | 内核按 KV 长度减 Q 长度推断位置，适配层把 KV 截到分片查询结尾，packed 分片按相交样本处理。公开对照是两层、4K、99 步，CP1→2 时 EP 也从 4 改到了 8 | 要验全模型长序列扩展性，先固定卡数和 EP 再切 CP，同时测数值正确性、复制 KV 体积和真实通信耗时 |
| **AMD ROCm Triton 稀疏检索**，发版后入 main。[#1442](https://github.com/ByteDance-Seed/VeOmni/pull/1442) | MI308X 检索算子前后向从 25.18 ms 降到 4.71 ms；8 卡三层 BF16 SFT 代理整步从 1036.88 ms 降到 1026.34 ms。长序列靠分块保精确 Top-k；带 indexer loss 时要求 CP 和 Ulysses SP 均为 1 | 算子快了 5.35×，整步只降约 1.02%。两组测试环境不同，要在同一次 profile 里量出计算、重叠和阻塞时间，才能看清该算子的真实占比 |
| **EP 归并与 Muon 显存**，随版本发布。[#1548](https://github.com/ByteDance-Seed/VeOmni/pull/1548) / [#1532](https://github.com/ByteDance-Seed/VeOmni/pull/1532) / [#1567](https://github.com/ByteDance-Seed/VeOmni/pull/1567) | 专家返回的重复 token 改为稳定排序后 FP32 累加；A100 局部 permute/unpermute 合计加速 1.29–4.11×，小形状下 unpermute 单项变慢。Muon 分批传输 CPU 动量，另一改动提前释放 all-to-all 临时张量（两组 H20 局部测试 −14.3%） | 分别核对算子数值、全局梯度裁剪/更新、端到端工作集和重启续训一致性；H20 测到的 −14.3% 针对临时缓冲区，整卡显存收益需端到端测量 |

### 强化学习：两套 FP8 路径会算出不同概率
{: #rollout-parity}

[VeOmni #1543](https://github.com/ByteDance-Seed/VeOmni/pull/1543) 在发版后合入。训练导出浮点权重，rollout 侧在线重做量化。VeOmni rowwise 训练路径的权重 scale 取 2 的幂，对照的 vLLM 却用 amax/448；哪怕切到接近的 tensorwise/per-tensor，两端算子和舍入路径也不一致。作者在 Qwen3-0.6B/1.7B、64 个 prompt、7,615 个响应 token 上测得，成对全词表平均 KL 达到 0.0233 和 0.0248 nats/token。这组数字测的是固定权重版本下的单步前向差异。

![FP8 训练与 rollout 的权重和概率对齐路径]({{ '/assets/seed-research-fp8-parity.svg' | relative_url }})

建议按这个顺序做验收：先固定权重和 token 前缀并留好 BF16 参考；第一步核对两端量化编码，第二步比同 token logprob 和全词表 KL，最后才放开异步权重版本切换。这样能把固有数值偏差和策略过旧拆开定位。Cognition 采用了稳定性屏蔽组件，具体阈值仍要按自家模型和量化路径重新标定。

### Agent：答对任务要花多少成本
{: #agent-contracts}

[Ouroboros](https://arxiv.org/html/2612.08291v1) 是 Rutgers 与字节的联合工作，维护可写入、可修订、可退休的经验资产（和循环语言模型 Ouro 无关），报告将 SkillsBench 从 70.3% 提到 77.4%。[Pacta](https://arxiv.org/html/2612.10222v1)（12 月 7 日提交，字节署名）让既有的 Seed 2.1 Pro 依次生成可检查的证据、计划与结果，并用带校验的 DSL 编排数据任务。Spider 从同模型直接写 SQL 的 75.36% 升至 88.03%，代价是 token 用量从 4.28M 涨到 14.47M（约 3.38×）。生产环境 93.9% 的数字对应 462/492 条有可追踪结果的任务，总样本 500 条。这两项都属于具体场景落地；要做公平的性价比对比，需锁定相同 token 或调用预算复跑，并把人工复核、未执行和未解决三种状态分开记账。

## 五、影响核查：下游到底用了谁
{: #impact}

这部分从下游报告和代码往回查四类关系：结构派生、训练采用、框架适配、评测或产品接入。上一节 VeOmni 适配 DeepSeek 和下表 Intern Lumina U2 使用 VeOmni，指向的是完全相反的两个方向。

| 下游或被研究者 | 原始证据中的具体动作 | 判定与边界 |
| --- | --- | --- |
| **DeepSeek mHC → V4** | [mHC 论文](https://arxiv.org/html/2512.24880v2)明确基于 HC 构建；[V4 §2.2](https://arxiv.org/html/2606.19348v1#S2.SS2) 披露自身的约束残差实现 | **A/C，改造采用。** 源头 [Seed Hyper-Connections](https://arxiv.org/abs/2409.19606) v1 发于 2024 年 9 月（窗口前）；V4 落地的是 DeepSeek 自己的约束变体，区别于窗口内的 HiRes |
| **Qwen3.8-Flash-Next → Qwen4-35B-A3B** | [Qwen §2.2](https://arxiv.org/html/2608.30320v1#S2.SS2) 明引 Seed HC；[发布仓](https://github.com/QwenLM/Qwen4)把 Flash-Next 定为架构预览；[正式权重配置](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/main/config.json)确认为 4 分支 | **A/C，架构派生；窗口内 VWN 记 C（相关工作引用）。** Qwen 保留宽残差，改为逐通道读门加逐分支标量写门，去掉独立跨分支混合矩阵，形成自己的一支实现 |
| **DeepSeek Engram** | [§3.2 的 OverEncoding 对照与 §7 相关工作](https://arxiv.org/html/2601.07372v1#S3.SS2)对比 [Over-Tokenized Transformer](https://arxiv.org/abs/2501.16975) 的输入侧 hash n-gram，正文同时列出 UltraMemV2 | **B/C，对照与引用。** 两者在词表、内存位置和读写方式上各有设计。OTT arXiv 发于 2025 年 1 月（ICML 2025 录用在窗口内，只计首发），UltraMemV2 落在窗口内 |
| **DeepSeek-V3.2 的 off-policy mask** | [§3.1 Eq. 9](https://arxiv.org/html/2512.02556v1#S3.SS1) 对负优势样本按序列平均 log-ratio 做筛选；Seed 报告讨论了相近的几何比率与屏蔽 | **机制相似，无直接引用。** 两套规则的阈值与掩码作用不同，DeepSeek 正文此处未给出 Seed 来源 |
| **Cognition / Windsurf SWE-grep** | [Cognition 训练说明](https://cognition.com/blog/swe-grep)在 RL 不稳定小节链接了 Seed 错配报告，并披露训练时屏蔽极端重要性比率轨迹；SWE-grep 服务 Fast Context | **A，训练组件采用。** 采用的是这项稳定性处理组件，基模权重和其余 RL 栈自建 |
| **上海人工智能实验室 / Intern Lumina U2** | [报告 §5.2–5.3](https://arxiv.org/html/2610.20818v1#S5) 列明 VeOmni、CANN 和 HCCL；16.9B 总参 / 约 1.4B 激活，五阶段全程跑 1,024 张昇腾 910B，表 3 合计约 1.05T token（含 SFT）；[公开代码](https://github.com/InternLM/InternLumina-U2/tree/ascend-npu-support)保留 VeOmni 衍生版本 | **A，训练框架采用。** 对比的 192 GPU 参考作业共 650B token，硬件、并行和预算不同，这里体现的是外部工程落地，性能增益需同环境另测 |
| **蚂蚁 / Robbyant LingBot-VLA** | [报告 §4.2](https://arxiv.org/html/2601.18692v1) 将 VeOmni 的 HSDP 思路改造为动作专家专用分片组 | **A/C，方法改造入训。** 借鉴的是分片设计，整套框架并未照搬 |
| **DAIMLD / Closing the Loop** | [报告](https://arxiv.org/html/2610.00673v2)保留 Ouro 循环结构，从零训练 1.4B、310B token；多数评测低于同尺寸 Ouro | **B，结构独立复训。** 权重从零训起，预算和配方与原版有差异 |
| **上交与同济 / LoopAhead** | [报告](https://arxiv.org/html/2610.21594v2)冻结三个 Ouro 检查点、每 token 固定四轮，在 A40 上验证配套草稿网络 | **B，基于公开权重的推理研究。** 属单卡单请求实验，生产吞吐与 DSpark/MTP 横向对比需另测 |
| **vLLM / NVIDIA 的 AFD** | [vLLM RFC #22799](https://github.com/vllm-project/vllm/issues/22799) 与 [NCCL #2111](https://github.com/NVIDIA/nccl/issues/2111) 讨论注意力/专家拆分时引用 ByteDance 等方案 | **C，设计参考。** [MegaScale-Infer](https://arxiv.org/abs/2504.02263) v1 在窗口前（SIGCOMM 发表在内）；公开记录中暂无原样部署 M2N 的证据 |
| **RobustRL / ByteRobust** | [OSDI 2026 RobustRL](https://www.usenix.org/conference/osdi26/presentation/chen-zhenqian) 将其实现为故障恢复基线，在 256 GPU、Qwen3-8B-Math 的注入故障场景中对照 | **B，独立基线实现。** 两组负载、故障模型和恢复边界不同，各说明自己场景下的表现；ByteRobust 原生产作业的 97% ETTR 独立成立 |
| **Hugging Face TRL / verl 框架生态** | [TRL 的 DAPO 文档](https://huggingface.co/docs/trl/main/en/paper_index#dapo-an-open-source-llm-reinforcement-learning-system-at-scale)与 [verl](https://github.com/verl-project/verl) 的公开配方和支持矩阵 | **A/B，工具链落地。** [DAPO](https://arxiv.org/abs/2503.14476) v1 在窗口前，生态延伸持续至今；矩阵支持 DeepSeek/Qwen 权重体现的是框架兼容性 |
| **OpenAI / Google / Anthropic 被 Seed 分析** | [HarnessDev](https://arxiv.org/html/2609.01437v1) 评 GPT、Claude、Gemini、DeepSeek、Qwen 的 Agent harness；[Chain-of-Experience](https://arxiv.org/html/2608.18027v1) 用 GPT-5、o3 等 API 测免改权重的经验复用；[OpenAI gpt-oss 报告](https://arxiv.org/html/2508.10925v1)未见 Seed 采用记录 | **D，Seed 研究外部模型。** 自带执行器和统一执行器会改变排序；gpt-oss 发布早于 Seed-OSS，影响方向明确 |
| **Qwen 深度剖析** | [SAE Interprets MoE](https://arxiv.org/abs/2611.08089v2) 拆解 Qwen3-30B-A3B 专家激活；[Cross-Layer TopK](https://arxiv.org/abs/2611.09233) 研究跨层稀疏解释；MoLT 和 FlashMorph2 以 Qwen 权重为起点 | **D，以 Qwen 作研究对象或起点。** 属于 Seed 团队基于开源 Qwen 权重开展的分析与改造 |
| **MTEB / Seed1.6-Embedding** | 外部评测仓接入了 Seed 嵌入接口 | **B，评测工具集成。** 方便第三方横向跑分 |
| **MiniMax M1 / 美团 LongCat-Flash-Thinking** | [MiniMax M1 §2](https://arxiv.org/html/2506.13585v1) 明确采用 DAPO dynamic sampling 和 length penalty；[LongCat §3.2.2](https://arxiv.org/html/2509.18883v2#S3.SS2.SSS2) 注明三阈值裁剪借鉴自 DAPO 等，并将动态抽样改为有放回 | **A，组件改写采用。** 两份报告都在窗口内，源头 DAPO 在窗口前；CISPO 与 LongCat 都做了各自改动 |
| **Kimi K2.5 / MiniMax M2** | [Kimi 2.5 报告](https://arxiv.org/html/2602.02276v1)采用 Seed 领衔的 FinSearchComp T2/T3；[MiniMax M2 模型卡](https://huggingface.co/MiniMaxAI/MiniMax-M2)报 global 切片 65.5，并区分自测和官方值 | **B，外部评测采用。** T2/T3 和 global 对应不同切片，各自单独读 |
| **Adobe / Vercel / Runway** | [Adobe Firefly](https://www.adobe.com/uk/products/firefly/partner-models/seedance.html)、[Vercel AI Gateway](https://vercel.com/changelog/seedance-2.0-video-now-available-on-ai-gateway)、[Runway API](https://dev.runwayml.com/learn/seedance-2-0-api) 提供 Seedance 2.0 | **A，产品与 API 分发。** 证明模型已进入商业调用渠道，训练方法本身属于闭源部分 |

### Qwen 怎么改写 Seed 的四条残差流
{: #qwen-gated-residual}

把四条残差流看成每个 token 并行的四条通道。Qwen 的读门给每条分支的每个通道加权，再合并成一份输入交给 Attention 或 FFN；输出则靠每分支一个标量写门叠回原残差。它去掉的是那张专门混合旧残差的独立矩阵，但四条流依然通过共享的读写连在一起。DeepSeek mHC 走了另一条路：保留这张跨分支混合矩阵并加以约束。[Qwen §2.2](https://arxiv.org/html/2608.30320v1#S2.SS2) · [DeepSeek mHC](https://arxiv.org/html/2512.24880v2)

| Qwen 对照（25B-A3B / 560B tokens） | 训练 loss | 9 项下游均分 |
| --- | ---: | ---: |
| Pre-norm | 1.617 | 50.91 |
| 静态 mHC | 1.596 | 52.49 |
| 动态 mHC | 1.594 | 54.47 |
| Gated Residual | 1.590 | 54.66 |

后三种都是 4 分支设计。有意思的地方在指标弹性：静态 mHC 切到动态 mHC，loss 只降 0.002，9 项下游均分却涨了 1.98 点；普通 Pre-norm 切到静态 mHC，loss 大降 0.021，均分只多 1.58 点。工程选型时得把 loss 和下游均分一起盯。这组表来自 Qwen 在 25B-A3B 上的受控消融，正式 Qwen4 权重里各组件的贡献拆分仍未公布。同节中 Qwen 将 VWN 列为相关工作引用，其 GatedNorm 则明确归源给 [Qiu 等人](https://arxiv.org/abs/2601.22966)。

另外两项反向分析同样值得细读：

- **DeepSeek V4 长上下文存在位置相位波动。** [Periodic Weak Spots Fig. 2](https://arxiv.org/pdf/2609.36322) 在 128K 检索里对齐内容位置后扫描相位，测出最好与最差相位的差值：V4-Flash 从基模约 40.2 点收窄到后训约 19.1 点，V4-Pro 从 34.8 点降到 14.8 点，V4.1-Flash-0910 缩至约 6.1 点。这暴露的是分块压缩步幅带来的结构性波谷（而非均值掉 40 点），用来体检新 KV 算法比泛用榜单敏锐得多。
- **Agent 分数深度耦合执行环境。** [EdgeBench](https://arxiv.org/html/2607.05155) 用 134 项真实任务做长时交互，拟合 Agent 从经验中进步的曲线；不同系统的 Codex、Claude Code 执行器与上下文配额各异，测出来的是整套环境中的学习曲线。同方向的 [WideSeek](https://wideseek-ai.github.io/) 和 [FinSearchComp](https://arxiv.org/abs/2509.13160) 分别评估 GPT/DeepSeek 的广度搜索和金融检索表现。

[DeepSeek V4.1 §2.4](https://arxiv.org/html/2609.19969) 还确认了下游自研的 Single-Pass mHC 与 Engram。顺着因果链往下看，最贴合事实的表述是“共享可追的结构祖先，各自演化出改造子代”。同样，原始 DAPO、[MegaScale-MoE](https://arxiv.org/abs/2505.11432)、[MegaScale-Data](https://arxiv.org/abs/2504.09844)、[Triton-distributed](https://arxiv.org/abs/2504.19442) 和 ShadowKV 都是扎实的前期积累，按首发时间归在窗口外的前史里。

## 六、生成与相邻模态：外部接入更直接

[Seedance 1.0](https://arxiv.org/abs/2506.09113)、[1.5 pro](https://arxiv.org/abs/2512.13507)、[2.0](https://arxiv.org/abs/2604.14148) 走了一条从视频生成、原生音视频到复杂多模态控制的报告线；[2.5 官方发布](https://seed.bytedance.com/en/research/)目前还是产品发布节点，完整技术报告尚未披露。[SeedVR2](https://arxiv.org/abs/2506.05301) 已经有了 [ComfyUI 现成工作流](https://github.com/Comfy-Org/docs/blob/main/tutorials/utility/seedvr2.mdx)。[Seedream 4.0](https://arxiv.org/abs/2509.20427) 将生图、编辑和多图组合收进同一系统；之后的 [Seedream 5.5 页面](https://seed.bytedance.com/en/seedream5_5)同样按产品节点记录。

相比闭源语言底座，这批生成模型的外部证据更直观：能直接查到商业接入和社区工作流，只是训练方法仍留在闭源侧。

相邻模态方面，[Seed LiveInterpret 2.0](https://arxiv.org/abs/2507.17527)、[SeedRealtime](https://seed.bytedance.com/en/seedrealtime)、[全双工语音/表情/姿态研究](https://arxiv.org/abs/2610.21452)、[Seed3D 1.0](https://arxiv.org/abs/2510.19944)/[2.0](https://arxiv.org/abs/2605.13862) 和 [GR-3](https://arxiv.org/abs/2507.15493) 覆盖了低延迟时序交互、统一条件建模、世界模型和动作控制，各自按原生模态评估。2026 年 11 月的 [VaRL](https://arxiv.org/abs/2611.40610) 属扩散后训练机制研究，是否合入 Seedream/Seedance 线上产品尚无公开确认。

统一理解与生成要分清论文日期和工件发布日期。[GenFirst](https://arxiv.org/abs/2608.29335) 论文发于 8 月（先让生成目标塑造潜变量，再逐步加重重建权重）；12 月 2 日新增的是 [EAR 训练与采样代码](https://github.com/ByteDance-Seed/GenFirst/commit/138509545c)和[模型工件](https://huggingface.co/ByteDance-Seed/GenFirst)，仓库代码与非商用权重分别授权。[UniFlux](https://arxiv.org/html/2612.06439v1) 是含字节作者的联合研究，用共享跨模态奖励协调理解与生成（基于 FLUX 开展实验）；[NativeFOA](https://arxiv.org/abs/2612.03408) 是空间音频的字节联合工作，单列在相邻模态。

## 七、给架构和系统团队的验收顺序
{: #takeaways}

1. **基模结构：先比同质量成本，再算卡数。** 用真实 token 分布同时测 HiRes、ConceptMoE、MoLT 的 FLOPs、token 数、激活显存、HBM 流量和通信开销；验证 loss 上的 token 节省比例需要实测后再换算在线延迟。
2. **推理优化：至少跑四组交叉对照。** 把原/新算法和原/新内核做 2×2 配对，锁死硬件、质量门槛和负载。在同一张表里报出算子耗时、整步时间和达标吞吐，瓶颈在哪一目了然。
3. **RL 系统：先锁策略版本对数值，一次只跨一条边界。** 依次核验权重编码、logprob、草稿梯度和主干更新，通过后再动并行度与异步刷新。Agent 任务把工具等待、奖励和验证预算一并计账，最终盯住固定质量下的有效样本和任务完成率。
4. **产业影响：从下游原文往回查。** 把结构继承、训练实现、推理适配、评测接入和商业分发拆成五栏记录。现有强证据集中在 Seed 单点技术的局部采用与开源工程扩散；未披露基模的内部结构仍以官方后续技术报告为准。

## 附录：可下载的数据表
{: #catalog}

- [官网发现目录 CSV]({{ '/assets/seed-publications-window.csv' | relative_url }})：12 月 5 日快照里官网索引日期落入窗口的记录（含 AI for Science、机器人等排除项，便于复核筛选；站外核验补录见下表）。
- [专题资料索引 CSV]({{ '/assets/seed-research-core-index.csv' | relative_url }})：正文及扩展阅读底表，按技术桶、日期基准、出版物类型和原始链接整理，分开标注窗口内首发、窗口外前史和产品/模型卡。
- [Hugging Face Seed 机构论文](https://huggingface.co/ByteDance-Seed/papers)、[GitHub Seed 组织](https://github.com/ByteDance-Seed)、[Seed 官方研究目录](https://seed.bytedance.com/en/public_papers/)：三处覆盖范围各有侧重，排查时建议交叉查阅。

复现办法：在官网 Publications 页从新到旧翻 15 页，用 ArticleID 合并中英文结果；日期统一转为中国标准时间，区分 UTC 投稿日、北京日历日和产品发布日，逐条核对核心论文 v1 或原始报告。本文未做跨机构引用次数排名——arXiv 转会议会重复计数，口头提及、代码移植与真实训练采用也无法折算成同一个引用数字。
