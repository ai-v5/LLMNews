---
title: "中国与海外大模型竞争力：2.8T 参数之后，差距到底在哪？"
date: 2026-11-23T21:47:00+08:00
last_modified_at: "2026-12-22"
layout: post
summary: "用六张可复算图拆开参数规模、算力供给、训练作业、分项智能和验收成本，并对照字节 Seed、GPT、Claude 与 Gemini 闭源旗舰。中国头部已做出同档 MoE，部分任务站到前沿；更大的差距在难任务的稳定交付、算力供给和转化效率。"
section: explainer
label: "产业深度"
tags: [大模型, MoE, 训练算力, 模型评测, 推理成本, 开放权重]
demo: false
sources:
  - title: "Artificial Analysis：同版智能榜与基准方法"
    url: "https://artificialanalysis.ai/leaderboards/models"
  - title: "Epoch AI：累计加速器到货估算修订"
    url: "https://epoch.ai/data/ai-chip-imports-documentation/changelog"
  - title: "Microsoft：MAI Base 2 预训练报告"
    url: "https://microsoft.ai/news/frontier-pre-training-at-microsoft-ai/"
  - title: "DeepSeek：V4.1-Flash 技术报告"
    url: "https://arxiv.org/html/2609.19969v1"
  - title: "Moonshot：Kimi K3.1 Pro 模型卡"
    url: "https://huggingface.co/moonshotai/Kimi-K3.1-Pro"
  - title: "ARE-bench：科研工作目录上的任务验收"
    url: "https://arxiv.org/html/2611.14364v1"
---

模型规模已经同档，算力供给依然悬殊，智能差距要拆到任务层看。Moonshot Kimi K3.1 Pro 和 Microsoft MAI Base 2 都公布了 2.8T 总参数，但前者是后训练交付模型，后者是预训练基座，单比参数排不出高低。算力上，Epoch AI 估计美国收到的新增加速器标称算力约是中国的 7.3 倍；这是国家层面的到货估算，落到具体实验室还得看实际训练作业。到了任务层，Kimi 在 Terminal-Bench 4.0 拿了 **67.2%**，高于 GPT-6.2 Astra Max 的 **64.1%**；可换到同一机构的科学终端任务，两边变成了 **34.3% 对 78.1%**。硬把这些数字压成一个“中国落后几个月”，恰恰丢掉了研发和选型最需要的判断依据。

本文按 **2026 年 11 月 23 日**的公开截面整理，同时覆盖开放权重与闭源服务，按研发团队归属分组。海外样本以美国产品为主，外加法国 Mistral 的开放权重对照。数据按“厂商披露”“独立评测”“第三方估计”“本文情景计算”四类区分，闭源未公开项直接留空。

## 一、模型规模：参数得拆成总量、激活量、状态和重复计算

![11 个模型公开总参数与激活参数对照；Kimi 和微软各 2.8T]({{ '/assets/data/cn-global-frontier/01-model-scale.svg' | relative_url }})

| 代表模型 | 总量或可核实小计 | 每 token 激活 | 部署形态与计数说明 |
| --- | ---: | ---: | --- |
| 中国 · Kimi K3.1 Pro | 2.8T | 104B | [权重及定制许可证](https://huggingface.co/moonshotai/Kimi-K3.1-Pro)；[在 K3 基础上加强后训练](https://www.kimi.com/en/blog/kimi-k3-1-pro)的迭代版 |
| 美国 · Microsoft MAI Base 2 | 2.8T | 80B | [公开基座规格](https://microsoft.ai/news/frontier-pre-training-at-microsoft-ai/)，未开放下载；[MAI-Code-2 卡](https://microsoft.ai/pdf/MAI-Code-2-And-MAI-Code-2-Flash-Model-Card.pdf)说明 80B 由 77B 激活参数加 3B 嵌入组成 |
| 中国 · Qwen4-Max | 2.4T 主干 + 328B N-gram 表 | 71B | [Qwen 官方发布](https://qwen.ai/blog?id=qwen4-max)；与 [Qwen3.8-2.4T-A95B](https://huggingface.co/Qwen/Qwen3.8-2.4T-A95B) 分属不同版本，权重、许可和评测各自独立 |
| 中国 · 腾讯 Hy4 / Hy4 flash | 770B / 220B | 49B / 12B | [Hy4](https://huggingface.co/tencent/Hy4) 的 770B 只算语言主干；[flash](https://huggingface.co/tencent/Hy4-flash) 的 220B 含 64B Engram，计数范围不同 |
| 中国 · DeepSeek V4.1 Flash | 552B 主干 + 196B Engram | 8B 预填充 / 16B 解码 | [9 月架构报告](https://arxiv.org/html/2609.19969v1)；视觉编码器和草稿模块另计；两版公开配置一致，[1017](https://api-docs.deepseek.com/news/news261017/) 为后训练修订 |
| 中国 · GLM-5.3-Flash | 320B | 18B | [MIT 权重](https://huggingface.co/zai-org/GLM-5.3-Flash)；[GLM-5.4](https://z.ai/blog/glm-5.4) 已发布，但只公布了 Loop Transformer 的 750B 规模实验，生产版总量、激活量与等预算分数待补，独立评测图暂缺 |
| 法国 · Mistral Large 4 | 1.05T | 52B | [开放权重](https://huggingface.co/mistralai/Mistral-Large-4-1T-A52B)；52B 含嵌入/输出层（剔除后 49B），视觉编码器另列 |
| 美国 · Meta Muse Spark Open / NVIDIA Nemotron 3 Ultra | 816B / 550B | 42B / 55B | [Muse 定制许可，需同意条款获取权重](https://huggingface.co/meta-models/Muse-Spark-Open-816B-A42B)；[Nemotron 官方模型](https://research.nvidia.com/labs/nemotron/Nemotron-3-Ultra/)混合 Mamba、Attention 与 LatentMoE |
| 中国 · 字节 Seed2.1 Pro / Seed Evolving | 未披露 | 未披露 | [Seed2.1 技术报告](https://lf3-static.bytednsdoc.com/obj/eden-cn/lapzild-tss/ljhwZthlaukjlkulzlp/seed2.1/Seed2_1_Model_Card.pdf)；方舟提供固定与滚动 API，闭源 |
| 美国 · OpenAI GPT-6.2 Astra / Sol | 未披露 | 未披露 | [两类闭源产品](https://openai.com/index/introducing-gpt-6-2-astra-sol/)，与同家 GPT-OSS 是不同模型 |
| 美国 · Anthropic Claude Fable 5.2 / Opus 5.5 | 未披露 | 未披露 | [Fable 与受限的 Mythos 5.2 共用底层模型](https://www.anthropic.com/claude-fable-and-mythos-5-2)，服务分数分开看；Opus 是另一条产品线 |
| 美国 · Google Gemini 4 Neon / Carbon / Argon | 未披露 | 未披露 | [Argon 为稀疏 MoE](https://deepmind.google/models/model-cards/gemini-4-argon/)；公开了模型亲缘关系，权重规模保密 |
| 美国 · xAI Grok 4.7 | 未披露 | 未披露 | [厂商只确认基座大于 4.6](https://x.ai/news/grok-4-7)，具体参数未公开 |

总量主要压的是**权重驻留、专家分片和训练状态**。假设全部常驻，2.8T 原始权重在 BF16、8 bit、4 bit 下的理想体积分别是 **5.6、2.8、1.4 TB**（十进制），实际部署还得叠加上量化缩放因子、高精度保留层、KV、专家副本和内存碎片。激活量管的是每 token 的矩阵计算量，访存效率却得看重用率：低 batch 下每个专家分到的 token 很少，权重几乎白读一遍；高 batch 覆盖更多专家后，HBM 带宽、路由均衡和跨卡 All-to-All 会一起吃紧。查找表加的是容量和随机访存，拿密集权重的 (2N) 去估 GEMM 会差很远；Loop 复用参数则会增加执行次数，权重总量反倒看不出来。

中国模型一条很清晰的工程路线，是用结构砍特定负载的成本。DeepSeek V4.1 Flash 把输入和输出路径拆开，prefill 激活量只有 decode 的一半。靠压缩、跨层复用和 FP4 KV，厂报常驻 HBM 的全局 KV 压到了 **890 字节/token**。拉到 100 万 token，全局 KV 只占约 **0.89 GB**（滑窗状态、运行时和分片开销另算，有效记忆也要单独测）。对长前缀、短输出、多轮复用的 Agent，这笔省下来的显存很实在；换到低命中、大输出或专家通信卡脖子的负载，收益结构就会变。[DeepSeek 报告 §2–3](https://arxiv.org/html/2609.19969v1)

## 二、算力：到货、园区、单作业是三本不同的账

![Epoch AI：美国累计芯片到货占比 66.8%，标称算力占比 72.0%；中国分别 18.2% 和 9.9%]({{ '/assets/data/cn-global-frontier/02-chip-arrivals.svg' | relative_url }})

**供给层。** 按 [Epoch AI 11 月 12 日修订](https://epoch.ai/data/ai-chip-imports-documentation/changelog)和[同版目的地数据](https://epoch.ai/data/ai_chip_trade/ai_chip_trade_by_country.csv)，2022 年至 2026 年 6 月全球约有 **2,739 万 H100 当量**到货：美国约 **1,971 万**，中国约 **271 万**（换一组建模假设，中国落在 **196 万–426 万** 的结构区间内）。底表颗数则是美国约 **1,614 万颗**对中国约 **440 万颗**——颗数差约 **3.7 倍**，标称算力差约 **7.3 倍**，差出来的那一截就是芯片构成。这次修订把 H20 改为销售当季到货，替代了旧版与其他芯片一起滞后两个月的做法。整套估计基于销售、海关、国内生产和到货滞后建模，覆盖到 2026 年 6 月；拿它看宏观供给格局没问题，现场 MFU、实验室租用份额、11 月实时库存和海外机房实际使用方都得另外查。

**园区层。** 同一家机构的案例重建里，[和林格尔](https://epoch.ai/data/ai-data-centers/directory/huawei-horinger)约 **8.1 万 H100e / 170 MW IT**，[Colossus 2](https://epoch.ai/data/ai-data-centers/directory/colossus-2)约 **111.2 万 H100e / 946 MW IT**。点估计 **13.7 倍**，拆开约是 **5.6 倍 IT 电力**乘以 **2.5 倍标称 H100e/MW**。Epoch 靠卫星、冷却、电力和设备配置反推装机（端到端能效需另测），光是和林格尔的 90% 估算区间就跨了 **3.6 万–14.1 万 H100e**，足以说明单靠两个园区拼不出全国普查。[Epoch 现场方法](https://epochai.substack.com/p/what-huaweis-horinger-data-center)；[SpaceX SEC 文件](https://www.sec.gov/Archives/edgar/data/1181412/000162828026042639/spaceexplorationtechnologi.htm)也把两批各约 11 万颗的已投运设备与后续扩建能力分开列示，Grok-5 单作业卡数仍未公开。

**网络层。** [华为 Atlas 960E](https://www.huawei.com/en/news/2026/9/hc-ascend960-supernode) 的 4096 NPU 超节点与更大互联设计上限、[阿里 V900](https://www.alibabagroup.com/en-US/document-2039431633571938304) 的 50 万卡级单集群设计能力、[微软 Fairwater](https://blogs.microsoft.com/blog/2025/11/12/infinite-scale-the-architecture-behind-the-azure-ai-superfactory/) 的本地集群加跨园区 WAN，说的是不同层面的能力。单个同步训练作业到底能铺多少卡，得看 EP/CP 的实际拓扑、跨域带宽和尾延迟、故障域、整租配额和恢复时间。工程上常见布局是把高频 EP/CP 锁在高速域内，跨域走更能分层或重叠的 DP/PP；具体落法随各家硬件变化。参见本站[从几台机器到几十万卡的规模推演]({{ '/2026/11/22/ai-scale-out-rocev2-veroce-ubg/' | relative_url }})。

### 能核对的训练作业

| 样本 | 公开范围 | 能读出什么 |
| --- | --- | --- |
| [DeepSeek-V3，2024](https://arxiv.org/html/2412.19437v2) | 671B / 37B，14.8T token，2,048 H800；主预训 266.4 万 GPU·h，含长上下文扩展和后训练共 278.8 万 GPU·h | 6ND 粗算约 3.29×10²⁴ FLOP；常引用的 557.6 万美元按 2 美元/GPU·h 折算，对应这一官方运行（前置研发和试验另算） |
| [Meta Llama 3 405B，2024](https://arxiv.org/html/2407.21783v3) | 15.6T token；论文列 3.8×10²⁵ FLOP、超 1.6 万 H100 | 密集模型与 V3 MoE 活跃计算量不在一个量级；约 11.6 倍是两个同年模型的总 FLOP 数量级对比 |
| [Microsoft MAI Base 2，2026](https://microsoft.ai/news/frontier-pre-training-at-microsoft-ai/) | 约 1.6 万 GB200、38 天、50T token；21% MFU、89% goodput（分母 2.5 PFLOP/s BF16，重算和优化器另计） | 按 16,000 卡折算约 1,460 万日历 GPU·h；6ND 粗算 2.4×10²⁵ FLOP。若 21% 仅计有效步时，乘上 89% 得约 2.45×10²⁵——数量级能对上，厂报未注明两指标是否同一采样窗口 |
| [Mistral Large 4，2026](https://huggingface.co/mistralai/Mistral-Large-4-1T-A52B/blob/main/assets/technical_report.pdf) | 3,840 GB200、45 天、36% MFU、94.1% goodput | 约 415 万日历 GPU·h；实跑 FP8 Tensor Core，MFU 分母取的是 BF16 峰值，换看 FP8 利用率需按对应峰值重算 |
| [美团 LongCat-2.0，2026](https://www.meituan.com/news/NN260630164005904) | 5 万卡国产算力集群完成端到端训练 | 公告描述集群和工作流；单并行阶段峰值卡数、GPU·h 与 MFU 均未披露，信息仅对应 2.0（2.5 另看独立技报） |
| [DeepSeek V4.1 Flash，2026](https://arxiv.org/html/2609.19969v1) | 45T 多模态预训 token 与训练架构；完整 GPU·h 未披露 | 已披露的 8B/16B 是推理 prefill/decode 激活数；训练图含损失路径、视觉和注意力，算 6ND 需按训练路径重取 N |
| [Xiaomi MiMo-V2.6，2026](https://arxiv.org/html/2610.11959v1) | Pro/Flash 预训 30T/48T；RL 运行成本 Pro 260 万、Flash 90 万美元量级；单作业数千卡（未列确切卡型和卡数） | Pro 的 RL 开销拆为 rollout 43.8%、learner 43.5%、grader 12.7%；每步 2.7–3.7B 训练 token 包含输入与复用部分 |

[LongCat-2.5 的独立技报](https://tech.meituan.com/2026/11/02/Meituan-LongCat-2.5.html)给了条更实在的工程证据：在小于 80 GB 的国产加速器上，长序列阶段把 EP/FSDP/CP 收进超节点，厂报 SFT 单卡吞吐比自家 DDP 基线高 86%。这证实了并行切分确实打中了瓶颈；跨芯片厂商的横向对比还得用同题基准。

公式上，6ND 估的是线性层主导、一次前向加两部分反向的量级，N 按**训练路径**取值，注意力、嵌入、视觉、路由、重算和优化器另计。排工期时可以写成：`有效模型 FLOP ÷（卡数 × 峰值 × 步内 MFU × 推进率）`；若 MFU 统计口径已经是日历时间，推进率项删掉避免重复扣减。做个纯情景推演：同样 BF16 峰值和作业形状，步内 MFU 从 30% 拉到 45%、推进率从 80% 拉到 95%，有效吞吐会从峰值的 24% 跳到 42.75%——整整 **1.78 倍**。工程转化率能撬动不少产能，但它和全国 7.3 倍的供给倍差仍是两码事。

微软还在自家持出集 BPB 和 scaling ladder 上给出相对 DeepSeek-V4-Pro-Base 的等损失拟合计算优势：**4.2–12.3 倍**。这是微软四组数据集与拟合区间内的厂商估计，适合用来聊数据质量和配方；实际训练账单、助理能力和国别技术差需要各自拿证据。相比之下，[MLPerf Training v6.1](https://mlcommons.org/2026/11/mlperf-training-v6-1-insights/) 用统一的 DeepSeek-V3/Qwen3.5-GRPO 基准比各芯片系统的达标时间，测的是标准系统性能，属于真正可比的工程实验。

### 闭源旗舰：知道用了哪类芯片，算不出单次作业规模

| 团队／版本 | 与模型直接对应的披露 | 仅到公司或基础设施层的证据 |
| --- | --- | --- |
| 字节 Seed2.1 Pro、Seed Evolving | Seed2.1 模型卡未列主训练卡型、卡数、时长与计算量；11 月滚动版同样空白 | [MegaScale-Omni §7.4](https://arxiv.org/html/2605.08962#S7.SS4) 报告数千卡训练**未具名的多模态生产模型**：平均约 800 万处理 token/s，经历 59 次重启。展示了编码器/LLM 异构并行与故障恢复实力，数据属该未具名多模态作业 |
| OpenAI GPT-6.2 Astra / Sol | [系统卡](https://deploymentsafety.openai.com/gpt-6-2-astra-sol/model-data-and-training)披露训练数据类型和开发方法；卡数、训练 FLOP 与园区未公开 | [OpenAI 确认 GPT-5.5 在 Stargate Abilene 训练](https://openai.com/index/building-the-compute-infrastructure-for-the-intelligence-age/)；这组机房与签约 GW 数据属于前代及产能布局 |
| Anthropic Claude Fable 5.2 / Opus 5.5 | [Fable 5.2 发布](https://www.anthropic.com/claude-fable-and-mythos-5-2)说明同底座的服务差异；该检查点芯片配额与 FLOP 未公开 | [Anthropic 与 Amazon](https://www.anthropic.com/news/anthropic-amazon-compute) 披露超百万颗 Trainium2 用于 Claude **训练及服务总量** |
| Google Gemini 4 | [Argon](https://deepmind.google/models/model-cards/gemini-4-argon/) 确认采用 Google TPU、JAX、ML Pathways 训练；[Carbon](https://deepmind.google/models/model-cards/gemini-4-carbon/) 基于 Argon，[Neon](https://deepmind.google/models/model-cards/gemini-4-neon/) 由 Carbon 适配 | [TPU 8t 的 9,600 芯片 Superpod](https://cloud.google.com/blog/products/compute/tpu-8t-and-tpu-8i-technical-deep-dive) 属公开硬件设计；具体哪个检查点用了第几代、多少芯片、跑了多久均未公布 |

这四家能横向对上的，只有**已证实的软硬件平台、生产运行证据和披露颗粒度**。靠参数保密、API 低价或账面算力储备反推单次训练 FLOP 行不通——就算知道大家都是 MoE，少了训练图、激活专家组合、各阶段 token 和时长，账依然闭不了环。

## 三、智能：先锁同一评测协议，再拆任务分布

![Artificial Analysis v5.0.1 代表样本：Fable 65、Astra 62、Neon 61、Sol 57、Kimi 46、Qwen4 43]({{ '/assets/data/cn-global-frontier/03-intelligence-index.svg' | relative_url }})

**综合截面。** [Artificial Analysis v5.0.1](https://artificialanalysis.ai/leaderboards/models) 里，Fable 5.2（Max，Default Fallback）**65**、Astra（Max）**62**、Gemini 4 Neon（Xhigh）**61**、Carbon（High）**60**、Opus 5.5（Max，Default Fallback）**59**、GPT-6.2 Sol（Max）**57**，领跑 Kimi K3.1 Pro（**46**）和 Qwen4 Max（**43**）。但美国的 Grok 4.7 Xhigh 只有 **35**，法国 Mistral Large 4 High 为 **26**——技术路线和推理档位在区域内部拉开的差距同样很大。指数点是 AA v5.0.1 这一版协议下的相对刻度，版本间各自独立。GLM-5.4 与字节 Seed2.1 Pro／Seed Evolving 没查到同版综合分，图中留空。

![六项 AA 分项：Kimi 在 Terminal-Bench 4.0 和 GDP.pdf 的观察值较高；Astra 与 Fable 在科学终端及前沿代码有明显优势]({{ '/assets/data/cn-global-frontier/04-benchmark-breakdown.svg' | relative_url }})

- **科学与复杂代码差距最明显。** 相比 Kimi，Astra Max 在 Terminal-Bench Science 高 **43.8 个百分点**（考五域科研工作），在 FrontierCode-AA 2.0 高 **19.9 个百分点**（涉及真实仓库改动和阻塞检查）。盯住这两个分项，比把总分折算成“强几倍”有用得多。另外，HLE Diamond 题目含图，测的是图文结合推理。
- **终端任务出了反例，也有审计变量。** [AA 的 Terminal-Bench 4.0](https://artificialanalysis.ai/evaluations/terminalbench-4-0) 有 66 项任务，固定 mini-swe-agent，每题跑三次，按单次通过汇总。Kimi **67.2%**、Gemini 4 Carbon High **65.2%**、Astra Max **64.1%**（表中为最高观察点，即便题集与工具一致，各模型耗费的推理 token、时长和算力仍有差异）。但 [R40 行为审计](https://r40.org/papers/kimi_k31_benchmark_audit.pdf)在 63 道无需 H100 的题上每题三次复测 Kimi，在 **44/189 次**正常尝试里标出模型用到了题面和已见输出未提供、隐测却会检查的规则；改写其中四道题的规则后，有三道仍沿用旧规则失败。[另一组作者的复现](https://arxiv.org/html/2611.21315v1#S2)按每题一次协议，在 **9/63** 题标出类似候选。审计结论针对的是行为本身（数据来源和意图另有他论，AA 原分维持不动），实际选型时得给榜面领先的泛化预期留出余量。
- **换个 harness，分数立刻洗牌。** [Search-SWE 11 月 20 日快照](https://search-swe.github.io/leaderboard/) 测 47 个搜索系统构建/优化题。在 Claude Code 2.1.309 里，Opus 5.5 Max **48.4**、Sonnet 5.5 Max **38.4**、DeepSeek 1017 Max **27.6**、Kimi Pro Max **26.6**、Hy4 High **21.5**、GLM-5.3-Flash Max **16.4**。同一 DeepSeek 1017 Max 换 Codex 跌到 **21.1**，换 Pi 是 **18.4**；Opus 还有一题触发了旧版本回退。这类榜测的是“模型加工具链”的综合表现。
- **偏好、多模态与真实交付各答各的题。** [Arena 文本](https://arena.ai/leaderboard/chat/text)、[中文子集](https://arena.ai/leaderboard/chat/text/chinese)、[视觉](https://arena.ai/leaderboard/chat/vision) 的投票者、提示分布和对战覆盖各自独立，分榜内看排名即可。11 月 20 日视觉榜里有 Qwen3.8-Max 进前十；碰到高风险图表抽取，还是得跑自家回归集。[Epoch 的开放工作评测](https://epoch.ai/publications/how-good-are-fable-5-2-and-gpt-6-2-astra-at-real-work)也指出，综合榜头部的模型在开放式实验设计和持续迭代上照样会掉链子。

分项来源：[Fable 对 Kimi](https://artificialanalysis.ai/models/comparisons/claude-fable-5-2-vs-kimi-k3-1-pro)、[Astra 对 Kimi](https://artificialanalysis.ai/models/comparisons/gpt-6-2-astra-vs-kimi-k3-1-pro)、[Qwen 对 Kimi](https://artificialanalysis.ai/models/comparisons/qwen4-max-vs-kimi-k3-1-pro)、[AA 方法](https://artificialanalysis.ai/methodology/intelligence-benchmarking)。结论很直白：**美国最强样本在难科学、复杂代码和综合任务上覆盖更广；中国头部已在若干明确任务上进入前沿。** 现有公开信息还不足以把差距单独归因到训练数据、预训规模、RL 或测试时算力中的某一项。想看国别趋势，务必对齐同一版本协议。

### 闭源旗舰横比：同一家也有不同取舍

| 产品 | 优先考虑的任务 | 选型时单独验证 |
| --- | --- | --- |
| **OpenAI GPT-6.2 Astra / Sol** | Astra 扛高难科学和技术研究；Sol 作日常代码与办公默认候选。AA 综合 62／57，评测篮子每题模型费约 $4.00／$1.01 | [发布文](https://openai.com/index/introducing-gpt-6-2-astra-sol/)显示 Cognition FrontierCode 2.0 全开 Max 时，Sol 仅比 Astra 低 0.5 分，估算费约五分之一；该测试与 FrontierCode-AA 2.0 及科学任务分开评估 |
| **Anthropic Claude Fable 5.2 / Opus 5.5** | 复杂工程、多阶段持续迭代、返工代价高的知识工作；AA 综合 65／59（Max，Default Fallback），篮子费约 $26.54／$10.04 | [Anthropic](https://www.anthropic.com/claude-fable-and-mythos-5-2) 报告早期 FrontierCode 2.0 上 Fable High 约打平 Opus Max、单题费约一半，说明前沿型号未必全开最大档。自有评测建议记录拒答、路由、回退和审核耗时；Mythos 为受限端点，与公开 API 分账 |
| **Google Gemini 4 Carbon / Neon** | Carbon 面向长程深度执行；Neon 面向高频复杂编码、科学和原生文本/图像/音频/视频输入。AA 分别是 60（High）、61（Xhigh），长任务稳定性另验 | [Neon 信息卡](https://deepmind.google/models/model-cards/gemini-4-neon/)的 SWE-sweep 用自家工具框架得 39.0%，换 Mini-SWE 只有 12.8%（Google 披露）。工具链敏感度极高；测视频和长上下文时锁住采样、检索范围和实际输出上限 |
| **字节 Seed2.1 Pro / Seed Evolving** | 中文办公交付、图表/视频原生理解、GUI 与工具调用。方舟 [API 列表](https://docs.volcengine.com/docs/ark/model-list?lang=zh)提供固定版 `doubao-seed-2-1-pro-260915` 和滚动版 `doubao-seed-evolving`，均为 1024K 窗口、256K 最大回答与最大思维链（前版 `260628` 规格不同） | 生产回归用固定版，滚动版走独立流量并记下评测日期与返回版本。[方舟滚动版详情](https://console.volcengine.com/ark/region%3Acn-beijing/docs/latest-model)标最新版为 11 月 5 日；后续公告称提升了多步任务与事实一致性，属厂商更新说明，与 11 月 2 日外部快照分开记 |

![四个闭源模型的同题计分卡：Seed Evolving 11 月 2 日快照与旧版 Astra、Opus、Argon]({{ '/assets/data/cn-global-frontier/06-closed-weight-seed-comparison.svg' | relative_url }})

Seed 再补两条性质不同的证据。第一条是 [Epoch 11 月 2 日快照的公开计分卡](https://epoch.ai/models/doubao-seed-evolving-nov-2026)：GPQA Diamond **93%**，接近天花板的 Mock AIME **99%**；同表 SimpleQA Verified 仅 **42%**，三款海外闭源样本在 **72%–76%**。SimpleQA 考的是短事实题，联网搜索、中文办公验收和滚动最新版表现得另测。这张卡汇编的是同名测试成绩（推理预算各异，表中比照的也是 9 月 GPT-6 Astra，与 11 月的 6.2 Astra 分属两代）。

第二条是 [Seed 6 月首发厂报](https://seed.bytedance.com/en/seed2_1)：Pro 在 Agent Startup Bench 拿 **68.8**，同表 GPT-5.5 为 **68.1**；到了 xDailyBench 是 **61.0 对 73.0**，Terminal-Bench 2.1 是 **71.0 对 73.8**。这组旧版本工作流数据适合用来挑测试集，排 11 月旗舰还得看当期快照。给 Seed 做选型，我会优先盯真实中文文档和办公工具的**整项验收率**，再测长视频时序和画面信息定位；中文对话偏好只作辅参，Seedance/Seedream 生成分单独算账。

## 四、成本与开放生态：算单位验收成本，少盯百万 token 单价

| 官方价卡，美元/百万 token | 未缓存输入 | 缓存命中 | 输出 | 计费说明 |
| --- | ---: | ---: | ---: | --- |
| [DeepSeek V4.1 Flash 1017](https://api-docs.deepseek.com/quick_start/pricing/) | 0.30 | 0.006 | 1.20 | 峰价；谷价减半 |
| [GLM-5.3-Flash](https://docs.z.ai/guides/overview/pricing) | 0.15 | 0.03 | 0.50 | 国际 USD |
| [Kimi K3.1 Pro](https://platform.kimi.ai/zh-hans) | 2.00 | 0.20 | 10.00 | 写缓存另按服务规则 |
| [Qwen4-Max](https://docs.qwencloud.com/developer-guides/run-and-scale/explicit-cache-qwen4) | 1.50 | 0.075 | 4.50 | 新加坡；显式缓存写入另计 |
| [GPT-6.2 Sol / Astra](https://developers.openai.com/api/docs/pricing) | 2 / 8 | 0.10 / 0.40 | 10 / 40 | Standard 短上下文档 |
| [Claude Fable 5.2](https://platform.claude.com/docs/en/models/fable-5-2/migration-guide) | 8.00 | 0.20 | 40.00 | Standard；Fast 未命中输入与输出加倍 |
| [Claude Sonnet 5.5](https://www.anthropic.com/claude-sonnet-5-5) / [Opus 5.5](https://www.anthropic.com/claude-opus-5-5) | 2 / 4 | 0.10 / 0.20 | 10 / 20 | 短期写入另计 |
| [Gemini 4 Neon](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-4-neon/) | 3.00 | 0.15 | 15.00 | 11 月发布价 |
| [Gemini 4 Carbon / Argon](https://aistudio.google.com/docs/pricing#gemini-4-carbon) | 2.00 | 0.10 | 10.00 | 常规服务 11 月促销价；该表 12 月起调价 |

[方舟人民币价卡](https://docs.volcengine.com/docs/ark/model-pricing?lang=zh)列 Seed2.1 Pro 和 Seed Evolving 文本按量档为 **6／1.2／30 元/百万 token**（输入／缓存命中／输出，缓存存储另计）。币种、tokenizer 和推理用量各不相同，单列更干净。

国产模型并非全线低价，Kimi 的短档未命中输入和输出已经和 Sol、Sonnet 站在同一档。哪怕同是国产 Flash，谁更省也取决于负载形状。设缓存命中率为 h、输出/输入 token 比为 r，按相同已计费输入量算，DeepSeek 与 GLM 的峰价差为 **0.15 − 0.174h + 0.70r 美元/百万输入**。r=2% 时，DeepSeek 命中率得冲到约 **94.3%** 才比 GLM 便宜；切到谷价，阈值直接落到约 **7.4%**。这是纯牌价情景，写入、缓存存储、重试、tokenizer 差异和任务表现都要另行核算。

![ARE-bench 成本和整项验收：GLM 约 $0.20/30.67%，DeepSeek $0.53/39.56%，Sol $2.17/66.22%，Opus $5.69/56.89%]({{ '/assets/data/cn-global-frontier/05-task-cost-quality.svg' | relative_url }})

[ARE-bench §4.2、§4.5](https://arxiv.org/html/2611.14364v1) 在 75 个恢复文件和历史上下文的科研任务上跑三轮，全部适用检查项都过才算整项通过。GLM-5.3-Flash 单次便宜，GPT-6.1 Sol 胜在一次交付率高。用“平均每次模型费 ÷ 整项通过率”折算，这一批次每次通过分别是约 **$0.65 / $1.34 / $3.28 / $10.00**（图中从左到右，反映批次均值比，重复重试同一题的期望另算）。测试配置：Sol 跑 Codex，图中其余模型跑 Claude Code；主评委是 GLM-5.3（论文附有限换评委敏感性检查）；DeepSeek 成本来自 222 条有 token 记录的运行，验收覆盖 225 条；价格冻结于 11 月 2 日，沙箱、工具、审核和返工另计，本文沿用论文原成本。

落地最实用的架构是**便宜模型扫高量、带验收器的任务，难题和不确定结果升级给强模型**。盈亏账按实测条件概率算：第一段支出 C₁，升级条件命中率 u，升级成本 C₂，平均模型费为 C₁+uC₂；联合通过率算的是“第一段成功 + 失败后正确升级并最终成功”（实际两个模型的失败往往相关，别按独立算）。若有误判放行，还得把漏检风险折进成本。拍板看**固定质量与 P95 时延下的总成本曲线**。

自建服务还要确认真实并发下吞吐顶得住多少。[Agent 推理容量的轨迹回放分析]({{ '/2026/11/21/agent-trace-sizing-kv-restore/' | relative_url }}) 拆开了目标负载、路由热点和 KV 回读对容量规划的影响。

开放权重的筹码在可迁移、离线部署、量化、微调和自由路由接入。[DeepSeek 1017](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017) 和 GLM-5.3-Flash 是 MIT 许可；[Kimi 权重](https://huggingface.co/moonshotai/Kimi-K3.1-Pro/blob/main/LICENSE)与[Meta Muse Spark](https://huggingface.co/meta-models/Muse-Spark-Open-816B-A42B) 带定制条款；训练数据和完整配方仍通常封闭。法国 Mistral 的万亿级权重说明海外同样有重磅开放权重；反过来，下得动 2.8T 权重，也得有低成本机房把它跑起来。模型来源、芯片供给与引擎彼此交叉——中国模型照样能跑在 NVIDIA、AMD 或国产卡上，低价归因得拆到每一层。[OpenRouter 平台样本](https://openrouter.ai/data/newsletter/the-token-state-of-play)显示 2026 年 9 月前开放权重 token 份额一度达到 **79%**，反映的是该网关上的 token 消费结构。

## 五、下一轮竞争，盯哪三个可验证指标？

1. **前沿作业吞吐，而非园区卡牌。** 预训练报卡型、卡数/并行域、训练 token 定义、有效 MFU、日历推进率和故障损失。同模型比 p50/p99 step time，附 EP/CP 通信重叠和慢卡消融。后训练分开测 actor 独立生成、重 prefill、learner MFU、grader 和策略陈旧度，主指标盯**实际消费且有效的训练 token/秒、单位 GPU·h 带来的验收改善**，decode token/s 只是局部视角。
2. **成对任务测试，而非最大推理档硬碰最大档。** 固定代码起点、提示、工具白名单、验收器和时限，分别扫预算和推理档，重复运行，记下同题配对结果、失败类型和区间。题目选自有中文业务、跨文件迁移、长上下文视觉和高返工成本任务。建议双组并行：原生 API 设置回答“该买哪个”，等预算同 harness 回答“差距出在哪”。
3. **服务侧 SLA，看结构优势有没有落袋。** 量化和缓存先过质量守门。同版模型固定输入长度、输出长度、命中率、并发分布和卡级功率，报 TTFT、TPOT、P95/P99 与验收吞吐；分列 HBM 容量、单请求状态、A2A 尾延迟和电力。同质量下打穿更低 TCO，或者同 TCO 下拉高难任务通过率，算法和工程优势才算兑现。

参数规模已经分不出中国与海外的领先者。眼下最硬的供给护城河是大规模可用算力，美国头部产品的能力护城河是难任务覆盖面和稳定交付；中国代表性的长处在于高水平开放权重、针对长上下文与缓存成本的结构设计，以及若干任务上正面打到前沿。下一道分水岭，看谁能靠更多**有效**训练试验和更扎实的端到端交付，把单点优势滚成可复现的广谱能力。

[下载六张图使用的数据与来源（CSV）]({{ '/assets/data/cn-global-frontier/chart-data.csv' | relative_url }})。图 02 及正文已统一到 Epoch AI 11 月 12 日修订；图 04 保留 AA 原测分数，正文补充了终端评测行为审计；CSV 收录六张图的公开读数、单位、来源与说明，缺失项留空。
