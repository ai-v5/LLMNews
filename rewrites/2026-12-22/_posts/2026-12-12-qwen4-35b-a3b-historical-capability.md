---
title: Qwen4-35B-A3B 相当于哪一代旗舰？对标 Claude、GPT 与 DeepSeek
date: '2026-12-12T18:03:56+08:00'
summary: 基于 MMLU-Pro、Epoch 与 AA 定位 Qwen4-35B-A3B 的历史对标，并推演 100B–200B 检查点到 2027 年底的能力落点。
last_modified_at: "2026-12-22"
section: explainer
label: 模型评测
tags:
- Qwen4
- MMLU-Pro
- Claude
- GPT
- DeepSeek
demo: false
sources:
- title: Qwen4 官方模型卡
  url: https://huggingface.co/Qwen/Qwen4-35B-A3B
- title: MMLU-Pro 原始数据与评测
  url: https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro
- title: Qwen4 BF16 High：预登记测试与分数
  url: https://github.com/CarlKho-Minerva/qwen4-short-thinking/blob/acf4c856957b178c7a0eee64e71729c993f4a59a/PREREG.md
- title: TernaryNet：原模型对照
  url: https://huggingface.co/TernaryNet/T-Qwen4-35B-A3B-GGUF
- title: AA：MMLU-Pro 历史成绩
  url: https://artificialanalysis.ai/evaluations/mmlu-pro
- title: AA：跨年 Progress Index v1
  url: https://artificialanalysis.ai/evaluations/artificial-analysis-progress-index
- title: AA：Progress Index 方法
  url: https://artificialanalysis.ai/methodology/progress-index/
- title: AA：Qwen4 模型页
  url: https://artificialanalysis.ai/models/qwen4-35b-a3b
- title: Epoch AI：Qwen4 独立评测
  url: https://epoch.ai/models/qwen4-35b-a3b
- title: Epoch 能力指数
  url: https://epoch.ai/eci
- title: DeepSeek R1 原始评测
  url: https://github.com/deepseek-ai/DeepSeek-R1#deepseek-r1-evaluation
- title: NIST/CAISI：DeepSeek 历史评估
  url: https://www.nist.gov/system/files/documents/2025/09/30/CAISI_Evaluation_of_DeepSeek_AI_Models.pdf
- title: "Flash-Next 官方参数口径"
  url: https://huggingface.co/Qwen/Qwen3.8-Flash-Next
- title: "AA：Flash-Next 同版评测"
  url: https://artificialanalysis.ai/models/qwen3-8-flash-next
- title: "AA：Qwen4 Max"
  url: https://artificialanalysis.ai/models/qwen4-max
- title: "AA：Kimi K3.1 Pro"
  url: https://artificialanalysis.ai/models/kimi-k3-1-pro
- title: "AA：Terra 与 Sonnet 对比"
  url: https://artificialanalysis.ai/models/comparisons/claude-sonnet-5-5-vs-gpt-6-1-terra
- title: "AA：2026 年 12 月旗舰对比"
  url: https://artificialanalysis.ai/models/comparisons/gpt-6-3-astra-vs-claude-fable-5-2
- title: "Snell 等：推理时算力扩展"
  url: https://arxiv.org/abs/2408.03314
---

手里只有一台工作站，想知道 2026 年底这款开放权重的 Qwen4-35B-A3B 大致能顶上哪一代旗舰，我会先拉三个对标来试跑：**Claude Opus 4.5、GPT-5.2 High、DeepSeek V4 Flash 0731 Max**。换到 Artificial Analysis（AA）的跨年综合尺，近邻会变成 Opus 4.7 Max、GPT-5.4 Xhigh 和 DeepSeek V4 Flash 0731 Max。两套榜单都指向同一个 DeepSeek 版本，实测时最值得先拿它对跑。

把目光往后推一年，[第 5 节给出了 100B–200B 检查点的规划锚点](#one-year-outlook)：基准押今天的 Qwen4 Max，而非 Fable 5.2 或 Astra 6.3 Max。

| 比较维度 | Claude Opus | OpenAI GPT / o | DeepSeek |
|---|---|---|---|
| MMLU-Pro 分数落点 | Opus 4（推理）87.3%，略高于 Qwen 的几组抽样；4.1 为 88.0% | o3 85.3%，GPT-5.1 Codex High 86.0%，均在 Qwen 抽样范围附近 | V3.1 / Terminus（推理）均约 85.1%，V3.2（推理）86.2%，R1-0528 84.9% |
| 科学和数学（Epoch AI 同名考试） | Opus 4.5（32K）科学接近、数学落后；4.6 Max 科学更贴近 | GPT-5.2 High 两项分数最贴近 | V4 Flash 0731 Max 科学领先约 3 点、数学落后约 2 点 |
| 跨年综合（AA Progress，各版本最高分档） | Opus 4.7 Max 311，4.6 Max 295，夹住 Qwen 的 305 | GPT-5.4 Xhigh 309，GPT-5.3 Codex Xhigh 301，夹住 305 | V4 Flash Vision Max 306 最接近；纯文本任务优先对跑 0731 Max（308） |

第一行 MMLU-Pro 汇总自多份公开来源，定位的是分数区间。

![三家历史版本在 AA Progress Index 上与 Qwen4 的位置]({{ '/assets/qwen4-historical-capability.svg' | relative_url }})

*图 1：AA Progress Index v1 公开快照中的代表性版本。横轴按四舍五入后的综合分定位，反映的是分值间距。*

## 1. MMLU-Pro：85–87% 落在 2025 年哪个档位

[MMLU-Pro 原作者](https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro)把 MMLU 的四选一扩到了最多十个选项，覆盖 14 个学科，测试集共 12,032 题。相比老版 MMLU，它更能拉开知识储备和短推理的差距。考察范围集中在单轮问答，长时间操作代码仓、检索取证和交付验收得看别的测试；另外，名字只差一个 M 的 MMMU-Pro 是另一项多模态基准。

[Qwen 官方模型卡](https://huggingface.co/Qwen/Qwen4-35B-A3B)的发布评测图没有列 MMLU-Pro。我查到两个第三方项目拿原始 Qwen4 做对照基线，用来检验改版模型有没有掉点；下表只取未改版一栏：

| 原始 Qwen4 的 MMLU-Pro 运行 | 样本 / 档位 | 准确率 |
|---|---|---:|
| [lowattnspan，首次切片](https://huggingface.co/lowattnspan/Qwen4-35B-A3B-TLDR) | 1,000 题，BF16，High | 85.9% |
| 同一项目，预登记的第二切片 | 另 1,000 题，BF16，High | 85.1% |
| [TernaryNet，原模型基线](https://huggingface.co/TernaryNet/T-Qwen4-35B-A3B-GGUF) | 同一 1,203 题子集，两套评测设置 | 87.3% / 87.0% |

两份等量 High 切片合并后是 **85.5%（1,710 / 2,000）**。表中的 85.1–87.3% 是这几次 BF16 High 切片与 1,203 题子集公开测量的分布范围。按 1,000 题、85.5% 做简单独立抽样估算，二项标准误约 1.1 个百分点；叠加上学科分布、提示词、最大输出长度和答案抽取的系统差异，Qwen 的 85.5%、o3 的 85.3% 和 V3.1 的 85.1% 落在同一个噪声带里——0.2 个百分点在选型上分不出高下。

[AA 的历史 MMLU-Pro](https://artificialanalysis.ai/evaluations/mmlu-pro) 还给出 GPT-5 High 87.1%、GPT-5.2 Xhigh 87.4%、Opus 4.5 Thinking 89.5%、V3.2 Speciale 86.3%。读这类跨来源分数要留意两个协议差异：

- 同一模型在不同流程下分数会差一截：原作者早期同套 CoT 评测里，Claude 3 Opus 为 68.45%、早期 GPT-4o 为 70.91%；[DeepSeek R1 技术表](https://github.com/deepseek-ai/DeepSeek-R1#deepseek-r1-evaluation)则列 GPT-4o 0513 72.6%、V3 初版 75.9%、R1 初版 84.0%。这组历史锚点看清代际跨度够用，做精确排名得回同套评测。
- 同名榜单还会按学科裁剪：[NIST/CAISI 评估 §4.3.1](https://www.nist.gov/system/files/documents/2025/09/30/CAISI_Evaluation_of_DeepSeek_AI_Models.pdf) 仅取六个 STEM 学科的 1,000 题，算出 GPT-5 89.8%、Opus 4 90.2%、V3.1 89.0%。这组数据只适用于该报告内部横比，反映的是学科裁剪带来的分值偏移。

## 2. 同源评测：Epoch 考卷上已明显越过 o3

下表两门考试都取自 Epoch AI 的公开运行记录。GPQA Diamond 包含 198 道研究生级理科选择题；OTIS 是 2024–2025 模拟 AIME，独立于官方 AIME 2025 和 Qwen 官方发布图里的数学题。推理档位沿用各评测日志标注；Xhigh、High、Max、32K 各自对应不同的 token 消耗、时延和费用。表中数值为百分比，保留一位小数。

| 模型与档位 | GPQA Diamond | OTIS Mock AIME |
|---|---:|---:|
| [Qwen4-35B-A3B Xhigh](https://epoch.ai/models/qwen4-35b-a3b) | **88.0** | **96.7** |
| [Claude Opus 4.1，16K](https://epoch.ai/models/claude-opus-4-1) | 77.3 | 64.4 |
| [Claude Opus 4.5，32K](https://epoch.ai/models/claude-opus-4-5) | 86.0 | 86.1 |
| [Claude Opus 4.6 Max](https://epoch.ai/models/claude-opus-4-6) | 88.4 | 91.1 |
| [o1 High](https://epoch.ai/models/o1) | 76.8 | 73.3 |
| [o3 High](https://epoch.ai/models/o3) | 81.8 | 83.9 |
| [GPT-5 High](https://epoch.ai/models/gpt-5) | 86.2 | 91.4 |
| [GPT-5.2 High](https://epoch.ai/models/gpt-5-2) | 88.2 | 96.1 |
| GPT-5.2 Xhigh | 91.4 | 96.1 |
| [GPT-5.4 Xhigh](https://epoch.ai/models/gpt-5-4) | 93.3 | 95.3 |
| [DeepSeek R1-0528](https://epoch.ai/models/deepseek-r1-0528) | 76.3 | 66.4 |
| [DeepSeek V3.2 Reasoner](https://epoch.ai/models/deepseek-v3-2) | 83.4 | 87.8 |
| [DeepSeek V4 Flash 0731 Max](https://epoch.ai/models/deepseek-v4-flash-0731) | 91.0 | 94.4 |

MMLU-Pro 分数贴近 o3，但在同源理科和数学卷上，Qwen4 已经甩开 o3 High 一大截：GPQA Diamond 高 6.2 个百分点，OTIS Mock AIME 高 12.8 个百分点。它真正咬住的是 GPT-5.2 High，两项仅差 −0.2 和 +0.6 个百分点，工程上算同一梯队（1 点以内视为接近）。把 GPT-5.2 切到 Xhigh，科学题又反超 Qwen 约 3.4 点。可见选型对标必须连推理档位一起钉死——同一个版本换一档，近邻就变了。

## 3. 综合分：AA 和 Epoch 各自指向哪一代

[AA Progress v1](https://artificialanalysis.ai/evaluations/artificial-analysis-progress-index) 专为跨年对齐设计：用同一评测机构历年积累的试题联合估计题目难度与模型能力，模型至少完成四项评测即可入拟合，无需每一对模型做过完全相同的试卷。下表取官方跨年图中每个已展示发行版本的最高分档，按与 Qwen 305 分的距离找近邻，档位各自独立比较。

| 家族 | 2024–2025 锚点，AA Progress v1 | 2026 年附近的版本，AA Progress v1 | Epoch ECI 校验，Qwen = 151.26 |
|---|---|---|---|
| Claude Opus | Claude 3 Opus 153；Opus 4.5 Reasoning 284 | 4.6 Max 295；**4.7 Max 311**；4.8 Max 317 | Opus 4.5（59K）151.74；4.6 Max 156.16；4.7 Max 157.31 |
| OpenAI GPT / o | GPT-4o（2024 年 5 月）165；o1 228；o3 258；GPT-5 High 271；GPT-5.2 Xhigh 295 | GPT-5.3 Codex Xhigh 301；**GPT-5.4 Xhigh 309**；GPT-5.5 Xhigh 320 | GPT-5 High 150（原页未列区间）；GPT-5.2 Xhigh 154.49；GPT-5.4 Xhigh 157.75 |
| DeepSeek | V3 初版 178；R1 初版 209；R1-0528 231；V3.2 Reasoning 264 | V4 Pro 0424 Max 292；**V4 Flash Vision Max 306**；**V4 Flash 0731 Max 308**；V4.1 Flash 1017 Max 321 | V3.2 146.24；V4 Flash 0731 Max 154.33 |

在 AA 上，Opus 4.7 Max 高 6 分；GPT-5.3 Codex Xhigh 低 4 分，GPT-5.4 Xhigh 高 4 分（未舍入值里 GPT-5.4 略近一些，差距细微）；DeepSeek Vision 高 1 分，0731 高 3 分。这些是指数分差，量纲不同于准确率百分点。[Epoch ECI](https://epoch.ai/benchmarks/eci) 用的是另一套题目和拟合，读到的邻居是 **Opus 4.5 / GPT-5–5.2 / V4 Flash 0731**。Qwen 的公布区间为 149.34–153.30，与 Opus 4.5（150.26–153.33）高度重合，在该指数的估计精度下分不出高下；Opus 4.7 Max 则落在 155.58–159.32，明显拉开一截。我的判断很明确：拿知识和科学推理作标尺，2025 年底旗舰是最稳的参照；放宽到跨年综合分，Qwen4 已经摸到部分 2026 年型号。落地时按具体任务挑参照，别指望单一榜上的近邻通吃所有场景。

AA 的两道现代考题最能揭开综合分背后的取舍。Qwen4 Xhigh 对 V4 Flash Vision Max：Terminal-Bench 4.1 为 21.2% 对 11.1%，HLE-Diamond 却是 11.1% 对 21.1%。两项各自拉开约 10 个百分点且方向相反，合成 Progress 分却只差 1 分。再往前一步，V4.1 Flash 1017 Max 在这两项分别拿到 32.3% 和 25.3%，双项压过 Qwen4。数值见 [Qwen4](https://artificialanalysis.ai/models/qwen4-35b-a3b)、[Vision](https://artificialanalysis.ai/models/deepseek-v4-flash-vision) 和 [1017](https://artificialanalysis.ai/models/deepseek-v4-1-flash-1017) 的 AA 模型页。在 AA 当前独立的 Intelligence Index v5.0.2 上，Qwen4 的 Xhigh / High / Low / 非推理档位得分依次为 25 / 23 / 23 / 14；读数时单独看，与 Progress 分和旧版 Intelligence Index 分开引用。

## 4. 选型替换：按任务挑对照组

公开榜单帮你缩圈，最终拍板还得靠同卷、同档位、逐题输出的直接对跑。

- **知识、理科题、短数学推理：** 先用 Opus 4.5、GPT-5.2 High 和 DeepSeek V4 Flash 0731 Max 对跑。多选题锁死题集、提示词和答案抽取器，按学科看分，同时记截断率和每题输出 token。
- **仓库修复、长工具链和复杂交付：** 历史标签只当缩圈参考，直接上实务基线。给每个模型相同的工具、时限和总花费上限，按测试通过或人工验收计成功，比每个合格结果的成本与尾时延；单独统计跳过工具、超时和人工接管比例。
- **本地部署：** 型号里的 35B / 3B 仅指主语言模型的总参和激活参数，官方另列了 20B n-gram embedding 和 2B MTP。显存与存储要按完整权重算，长任务开销也取决于实际推理档位下的输出长度。上线前拿目标量化、推理档和服务框架重测一遍，别直接拿 BF16 或云端分兜底。

## 5. 一年后：100B–200B 能摸到今天哪一档 {#one-year-outlook}

如果只能押一个型号，我押 2027 年底最强的一批 100B–200B 通用模型，综合水平接近 2026 年 12 月的 **Qwen4 Max（约 43 分）**。规划时建议留 **40–47 分**的带宽：Qwen4 Max 是主锚点，Kimi K3.1 Pro 是基准情景上沿。做得极好的团队有机会冲到 GPT-6.1 Terra Max（51），甚至逼近 Claude Sonnet 5.5 Max（55），但我不会把这一档写进交付承诺。

先把比较条件钉死：预测时点是 2027 年 12 月，参照物冻结在 2026 年 12 月 12 日的模型和档位，统一用 AA Intelligence Index v5.0.2 计分。这里的 100B–200B 指整个部署检查点的总参预算，涵盖随部署携带的嵌入、视觉组件和 MTP 权重。判断对象是少数训练扎实的头部通用模型（届时能否拿到合适权重，取决于 2027 年的发布节奏与许可）。

| 2027 年底情景 | 2026 年 12 月参照 | 落到这一档的条件 |
|---|---|---|
| 保守：32–38 | [DeepSeek V4.1 Flash 1017 Max（32）](https://artificialanalysis.ai/models/deepseek-v4-1-flash-1017) 到 [Claude Haiku 5.5 Max（37）](https://artificialanalysis.ai/models/claude-haiku-5-5) | 数据和短任务推理继续进步，但工具故障、长任务返工和生疏领域依然拖分。 |
| **基准：40–47，中心约 43** | [GLM-5.4 Max（42）](https://artificialanalysis.ai/models/glm-5-4)、[Qwen4 Max（43）](https://artificialanalysis.ai/models/qwen4-max)；上沿 [Kimi K3.1 Pro（47）](https://artificialanalysis.ai/models/kimi-k3-1-pro) | 超越单纯刷数学和代码题，能在跨仓库与多环境里稳定用工具、恢复错误，并保持广泛知识覆盖。 |
| 乐观：48–55 | [GPT-6.1 Terra Max（51）至 Claude Sonnet 5.5 Max（55）](https://artificialanalysis.ai/models/comparisons/claude-sonnet-5-5-vs-gpt-6-1-terra) | 优质教师轨迹、长任务强化学习和推理时验证同时奏效，把生题和陌生环境下的失败率压下来。 |
| 全面追平当前旗舰：64–65 | [GPT-6.3 Astra Max（64）、Claude Fable 5.2 Max（65）](https://artificialanalysis.ai/models/comparisons/gpt-6-3-astra-vs-claude-fable-5-2) | 超出一年期常规规划基线；单项过线后，其余短板与同预算替换成本仍需逐项攻克。 |

![AA 固定 2026 标尺上，2027 年三种预测区间与当前旗舰]({{ '/assets/qwen4-one-year-outlook.svg' | relative_url }})

*图 2：AA Intelligence Index v5.0.2 标尺下的 2027 年情景区间（短条）与 2026 年实测对标（圆点）。*

### 为什么中心落在 43，而非 55 或 65？

先看同预算下的当下起点。[Qwen3.8-Flash-Next](https://huggingface.co/Qwen/Qwen3.8-Flash-Next) 主模型 125B、激活 6B，另有 51B n-gram 嵌入和 4B MTP，三项合计已约 180B；算部署预算必须把完整检查点合在一起看。[AA 实测是 28 分](https://artificialanalysis.ai/models/qwen3-8-flash-next)。以此为锚点，到保守档需涨 +4–10 分，到基准档需涨 +12–19 分（中心 43 对应 +15 分），追平 64–65 则要硬拉 +36–37 分。列出这组差值是为了把增幅假设摆上台面；Qwen4-35B-A3B 摸到 GPT-5.4 属于个案，远不足以推出“同尺寸每年追一代”的固定规律。

再拆开两项看得见的缺口。AA 同版评测里，Flash-Next 在 Terminal-Bench 4.1 / HLE-Diamond 上是 24.2% / 16.3%；Qwen4 Max 是 47.5% / 44.9%，分别高出 23.3 和 28.6 个百分点。然而 FrontierCode 2.0 却是 27.1% 对 26.5%，几乎打平。打到 43 分档的关键在补齐终端执行与冷门高难知识等短板，无需所有子项同比暴涨。再往上看，Kimi K3.1 Pro 的终端任务达到 68.2%（高于 Astra Max 的 66.2%），HLE-Diamond 却只有 37.3%，远低于 Astra Max（73.9%）和 Fable 5.2 Max（80.2%）。单科摸顶总比全面追平来得早。

最现实的主路线，是先压缩可验证的解题能力，再磨可靠性。DeepSeek 的 32B 蒸馏学生在 AIME 2024 拿到 72.6%，高于 o1-mini 的 63.6%，但 Codeforces 评级 1691 对 1820，AIME 上也低于 R1 教师的 79.8%——优先迁移下来的是部分解题套路。推理时叠加搜索、重试和回归测试能继续提分，前提是模型已有可观的解题概率，且验收能分清对错；单靠拉长运行预算解决不了这两个前提。[DeepSeek R1 评测](https://github.com/deepseek-ai/DeepSeek-R1#distilled-model-evaluation) · [推理时算力研究](https://arxiv.org/abs/2408.03314)

落到工程规划上，算子优化或短代码修改可以把 Qwen4 Max 定为 2027 年的本地质量目标，把 Astra 留在疑难样本的升级通道。陌生仓库和数小时的开放任务，目标应定为同工具、同预算下的无接管验收率。建议按人类工作量切成 15 / 60 / 240 分钟三档：短任务盯正确率与速度，长任务盯中断恢复、返工、P95 交付时间和每件合格结果成本。等后续出现 ≤200B 检查点在同一评测框架拿到 51 分，并在多个盲测任务桶逼近 Terra 的成本与交付率，再把规划往上调。**我的默认规划：按 Qwen4 Max 档配本地模型，按 Terra 档留上探空间，用 Fable/Astra 兜底。** 实际选型时，多模态能力、推理成本以及 Persistent 式长任务可靠性仍要按各自指标单独验收。
