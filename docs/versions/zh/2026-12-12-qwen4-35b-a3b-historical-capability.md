---
title: Qwen4-35B-A3B 相当于哪一代旗舰？对标 Claude、GPT 与 DeepSeek
date: '2026-12-12T18:03:56+08:00'
summary: 用 MMLU-Pro、Epoch 与 AA 对标 Qwen4-35B-A3B，并推演 100B–200B 模型到 2027 年底最可能赶上哪一款 2026 模型。
last_modified_at: "2026-12-12"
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
layout: post
lang: zh-CN
version_of: /2026/12/12/qwen4-35b-a3b-historical-capability/
permalink: /2026/12/12/qwen4-35b-a3b-historical-capability/v1/
alternate: /en/2026/12/12/qwen4-35b-a3b-historical-capability/v1/
---

如果你手里只有一台工作站，想知道 2026 年底这款开放权重的 Qwen4-35B-A3B，大致能顶上哪一代旗舰，我会先给三个试用对标：**Claude Opus 4.5、GPT-5.2 High、DeepSeek V4 Flash 0731 Max**。这三个名字各有依据，但不是同一把尺子量出来的。按 Artificial Analysis（AA）的跨年综合尺，Qwen 更接近 **Opus 4.7 Max、GPT-5.4 Xhigh、DeepSeek V4 Flash 0731 Max**。两个榜单都指向同一个 DeepSeek 版本，因此这一组最适合先拿来对跑。
如果把问题往后推一年，[第 5 节给出 100B–200B 的规划对标](#one-year-outlook)：基准是今天的 **Qwen4 Max**，不是 Fable 5.2 或 Astra 6.3 Max。

| 想比较什么 | Claude Opus | OpenAI GPT / o | DeepSeek |
|---|---|---|---|
| MMLU-Pro：只看分数落点 | Opus 4（推理）87.3%，略高于 Qwen 的几组抽样；4.1 为 88.0% | o3 85.3%，GPT-5.1 Codex High 86.0%，都落在 Qwen 抽样范围附近 | V3.1 / Terminus（推理）均约 85.1%，V3.2（推理）86.2%，R1-0528 84.9% |
| 科学和数学：用 Epoch AI 同名考试 | Opus 4.5（32K）科学题接近、数学落后；4.6 Max 科学题更接近 | GPT-5.2 High 的两项分数最贴近所列对标 | V4 Flash 0731 Max 科学领先约 3 点、数学落后约 2 点 |
| 跨年综合：AA Progress，搜索已列出的每个版本最高分档 | Opus 4.7 Max 311，4.6 Max 295，夹住 Qwen 的 305 | GPT-5.4 Xhigh 309，GPT-5.3 Codex Xhigh 301，夹住 305 | V4 Flash Vision Max 306 最接近，纯文本任务可优先对跑 0731 Max（308） |

MMLU-Pro 第一行是**跨来源近似定位**，不是同卷名次。以下资料截至 **2026 年 12 月 12 日**；没有用新模型的分数反推老模型的未知分数。

![三家历史版本在 AA Progress Index 上与 Qwen4 的位置]({{ '/assets/qwen4-historical-capability.svg' | relative_url }})

*图 1：同一套 AA Progress Index v1 的公开快照，节点按分数定位，并非等距年份轴。显示代表性版本，分数四舍五入；不表示等成本或所有任务表现相同。*

## 1. MMLU-Pro：大约 85–87%，对应 2025 年的哪一档？

[MMLU-Pro 原作者](https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro)把 MMLU 的四选一改成最多十个选项，覆盖 14 个学科，测试集 12,032 题。它比普通 MMLU 更能拉开知识和短推理的差距，但不考长时间操作代码仓、搜索取证或交付验收。也别把名字只差一个 M 的多模态 **MMMU-Pro** 混进来。

[Qwen 官方模型卡](https://huggingface.co/Qwen/Qwen4-35B-A3B)的发布评测图没有列 MMLU-Pro。我找到两份第三方对**原始 Qwen4**的基线。它们原本是为了检查改版模型有没有掉点，下表只取未改版一栏：

| 原始 Qwen4 的 MMLU-Pro 运行 | 样本 / 档位 | 准确率 |
|---|---|---:|
| [lowattnspan，首次切片](https://huggingface.co/lowattnspan/Qwen4-35B-A3B-TLDR) | 1,000 题，BF16，High | 85.9% |
| 同一项目，预登记的第二切片 | 另 1,000 题，BF16，High | 85.1% |
| [TernaryNet，原模型基线](https://huggingface.co/TernaryNet/T-Qwen4-35B-A3B-GGUF) | 同一 1,203 题子集，两套评测设置 | 87.3% / 87.0% |

High 的两个等量切片简单合计是 **85.5%（1,710 / 2,000）**。表中的 85.1–87.3% 是几次公开测量的范围，不是统计置信区间，也不是 Xhigh 全量分。以 1,000 题、85.5% 作简单独立抽样示例，二项标准误约 1.1 个百分点；实际还有学科分布、提示词、最大输出和答案抽取的系统差异。因此 Qwen 85.5%、o3 85.3%、V3.1 85.1% 可以称为同一区间，不能据 0.2 点下结论说谁赢。

[AA 的历史 MMLU-Pro](https://artificialanalysis.ai/evaluations/mmlu-pro)还给 GPT-5 High 87.1%、GPT-5.2 Xhigh 87.4%、Opus 4.5 Thinking 89.5%、V3.2 Speciale 86.3%。两件事值得注意：

- **相同模型也能有不同数字。** 原作者早期同套 CoT 结果里，Claude 3 Opus 68.45%、早期 GPT-4o 70.91%；[DeepSeek R1 技术表](https://github.com/deepseek-ai/DeepSeek-R1#deepseek-r1-evaluation)列 GPT-4o 0513 72.6%、V3 初版 75.9%、R1 初版 84.0%。这些历史锚点方向清楚，但不能接成一张精确排名表。
- **同名榜单也可能只选部分学科。** [NIST/CAISI 评估 §4.3.1](https://www.nist.gov/system/files/documents/2025/09/30/CAISI_Evaluation_of_DeepSeek_AI_Models.pdf)挑了六个 STEM 学科的 1,000 道题，GPT-5 89.8%、Opus 4 90.2%、V3.1 89.0%。同一评估内部可以横比；不能拿这组数字直接减 Qwen 的抽样分。本文只用它说明协议差异。

## 2. 同一个评测方来看，Qwen 已经不止 o3 的考题水平

下表的两门考试都取自 Epoch AI 的公开运行。GPQA Diamond 是 198 道研究生层次理科选择题；OTIS 是 **2024–2025 的模拟 AIME**，不是官方 AIME 2025，也不是 Qwen 官方图上的数学题。具体推理档位按评测日志，Xhigh、High、Max、32K 不代表等 token、等时延或等美元。表中为百分比，保留一位小数。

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

换个角度看：MMLU-Pro 像 o3 的分数，**不等于整体像 o3**。这里 Qwen 比 o3 High 高 6.2 和 12.8 个百分点；反而和 GPT-5.2 High 只差 −0.2 和 +0.6 个百分点。小于 1 点只称“接近”，不宣布等效或显著胜出。GPT-5.2 换到 Xhigh，科学题又领先 Qwen 约 3.4 点。同一个版本的档位，就足以改变“像谁”的答案。

## 3. 综合分：最像旧旗舰的哪一代？两个指数各答一半

[AA Progress v1](https://artificialanalysis.ai/evaluations/artificial-analysis-progress-index)专门用于跨年比较。它用同一评测机构积累的不同年份试题，同时估计题目难度和模型能力；模型至少有四项评测才入拟合，并不要求每一对模型做过完全相同的题。这里取官方跨年图每个已展示发行版本最高分档，按与 Qwen 305 的距离找邻居，不把档位混算，也不承诺图表收全每个历史快照。

| 家族 | 2024–2025 锚点，AA Progress v1 | 2026 年附近的版本，AA Progress v1 | Epoch ECI 校验，Qwen = 151.26 |
|---|---|---|---|
| Claude Opus | Claude 3 Opus 153；Opus 4.5 Reasoning 284 | 4.6 Max 295；**4.7 Max 311**；4.8 Max 317 | Opus 4.5（59K）151.74；4.6 Max 156.16；4.7 Max 157.31 |
| OpenAI GPT / o | GPT-4o（2024 年 5 月）165；o1 228；o3 258；GPT-5 High 271；GPT-5.2 Xhigh 295 | GPT-5.3 Codex Xhigh 301；**GPT-5.4 Xhigh 309**；GPT-5.5 Xhigh 320 | GPT-5 High 150（页面未列区间）；GPT-5.2 Xhigh 154.49；GPT-5.4 Xhigh 157.75 |
| DeepSeek | V3 初版 178；R1 初版 209；R1-0528 231；V3.2 Reasoning 264 | V4 Pro 0424 Max 292；**V4 Flash Vision Max 306**；**V4 Flash 0731 Max 308**；V4.1 Flash 1017 Max 321 | V3.2 146.24；V4 Flash 0731 Max 154.33 |

按 AA，上述代表性版本中，Opus 4.7 Max 高 **6** 分，GPT-5.3 Codex Xhigh 低 **4** 分、GPT-5.4 Xhigh 高 **4** 分（用未舍入值 GPT-5.4 略近，但不足以单独押一边），DeepSeek Vision 高 **1** 分、0731 高 **3** 分。分差不是准确率百分点。[Epoch ECI](https://epoch.ai/benchmarks/eci)是另一套题目和拟合，读到的是 **Opus 4.5 / GPT-5–5.2 / V4 Flash 0731** 这一组邻居。Qwen 的 ECI 公布区间为 149.34–153.30，Opus 4.5 为 150.26–153.33，两者重叠；Opus 4.7 Max 为 155.58–159.32。区间重叠本身不是等效检验。我的解读是：**知识和科学推理的 2025 年底旗舰参照比较稳妥，更广的历史综合分能摸到部分 2026 年型号；别把特定榜单的近邻推广成所有任务替代关系。**

最直观的反例来自 AA 的两道现代考题。Qwen4 Xhigh 对比 **V4 Flash Vision Max**：Terminal-Bench 4.1 **21.2% 对 11.1%**，HLE-Diamond **11.1% 对 21.1%**。一个领先约 10 点，另一个落后 10 点，Progress 却只差 1 分。再往前沿走一步，**V4.1 Flash 1017 Max** 的这两项是 **32.3% 和 25.3%**，都比 Qwen 高。可核对 [Qwen4](https://artificialanalysis.ai/models/qwen4-35b-a3b)、[Vision](https://artificialanalysis.ai/models/deepseek-v4-flash-vision)和 [1017](https://artificialanalysis.ai/models/deepseek-v4-1-flash-1017)的 AA 模型页。AA 当前 Intelligence Index v5.0.2 下，Qwen 的 Xhigh / High / Low / 非推理为 **25 / 23 / 23 / 14**；这组不是 Progress 分，也不能去跟旧版 AA Intelligence Index 拼接。

## 4. 真要替换模型，怎么选对照组？

- **知识、理科题、短数学推理：** 先拿 **Opus 4.5、GPT-5.2 High、DeepSeek V4 Flash 0731 Max** 对跑。多选题用相同题、相同提示词和答案抽取器，按学科看分数，另记截断率和每题输出 token。
- **仓库修复、长工具链和复杂交付：** 别把上面三个历史标签当作承诺。给每个模型相同工具、时限和总花费上限；用测试通过或人工验收算成功，比较每个合格结果的成本与尾时延。单列不执行工具、超时和需要人工接管的比例。
- **本地部署：** 名字里的 35B / 3B 是主语言模型总参/激活口径；官方另列 **20B n-gram embedding 和 2B MTP**。少激活不代表只需存 3B 权重，也不保证长任务更便宜。拿自己准备部署的量化、推理档和服务框架重测，不直接承诺 BF16 或云端成绩。

本文是对公开资料的分析，没有重新运行这些闭源或开权重模型。没有同卷、同档位和逐题输出的直接对跑，不应把任何一个历史对标写成“智能相同”。

## 5. 往后推一年：100B–200B 会到今天哪一档？ {#one-year-outlook}

**如果只能押一个型号，我押 2027 年底最强的一批 100B–200B 通用模型，综合更像 2026 年 12 月的 Qwen4 Max，约 43 分。** 用于规划的话，我会留 **40–47 分**：Qwen4 Max 是主对标，Kimi K3.1 Pro 是基准情景的上沿。做得特别好的团队可以冲 **GPT-6.1 Terra Max（51）**，甚至接近 **Claude Sonnet 5.5 Max（55）**，但我不会把那档写进交付承诺。

把规则先定死：比较到 **2027 年 12 月**，参照物固定为 **2026 年 12 月 12 日**的模型和档位；分数都用同一套 **AA Intelligence Index v5.0.2** 作标尺。这里的 100B–200B 指**整个部署检查点的总参预算**，把嵌入、视觉组件和 MTP 等随部署携带的权重算进去，不是 100B–200B 激活。预测针对少数训练扎实的通用模型，不是市场平均值；也不假定 2027 年恰好有人发布符合尺寸与许可要求的权重。

| 2027 年底情景 | 用 2026 年的谁作参照 | 为什么会落在这一档 |
|---|---|---|
| 保守：**32–38** | [DeepSeek V4.1 Flash 1017 Max（32）](https://artificialanalysis.ai/models/deepseek-v4-1-flash-1017) 到 [Claude Haiku 5.5 Max（37）](https://artificialanalysis.ai/models/claude-haiku-5-5) | 训练数据和短任务推理持续进步，但工具故障、长任务返工和生疏领域仍掉分。 |
| **基准：40–47，中心约 43** | [GLM-5.4 Max（42）](https://artificialanalysis.ai/models/glm-5-4)、[Qwen4 Max（43）](https://artificialanalysis.ai/models/qwen4-max)；上沿是 [Kimi K3.1 Pro（47）](https://artificialanalysis.ai/models/kimi-k3-1-pro) | 不光数学和代码题做得更好；能在不同仓库和环境里稳定用工具、恢复错误，并保持广泛知识覆盖。 |
| 乐观：**48–55** | [GPT-6.1 Terra Max（51）至 Claude Sonnet 5.5 Max（55）](https://artificialanalysis.ai/models/comparisons/claude-sonnet-5-5-vs-gpt-6-1-terra) | 优质教师轨迹、长任务强化学习和推理时验证同时奏效，生题和陌生环境下的失败率也降下来。 |
| 全面追平当前旗舰：**64–65** | [GPT-6.3 Astra Max（64）、Claude Fable 5.2 Max（65）](https://artificialanalysis.ai/models/comparisons/gpt-6-3-astra-vs-claude-fable-5-2) | 不作为一年规划的基准。单项过线并不等于弱项也补齐，更不等于同预算下可以替换。 |

![AA 固定 2026 标尺上，2027 年三种预测区间与当前旗舰]({{ '/assets/qwen4-one-year-outlook.svg' | relative_url }})

*图 2：短条是分析情景，不是已有模型成绩、拟合区间或统计置信区间；圆点是 2026 年实测对标。这里只用 AA Intelligence Index，不跟图 1 的 Progress Index 混算。*

### 为什么中心放在 43，而不是直接放在 55 或 65？

**先拿今天同尺寸的模型作起点。** [Qwen3.8-Flash-Next](https://huggingface.co/Qwen/Qwen3.8-Flash-Next) 主模型 125B、激活 6B，另有 51B n-gram 嵌入及 4B MTP；这三项已合计约 180B，不应拿 125B 和其他模型完整检查点直接对比。[AA 实测是 28](https://artificialanalysis.ai/models/qwen3-8-flash-next)。以 28 为公开锚点，到保守档需要 +4–10 分，到基准档 +12–19 分，中心 43 是 +15 分；要到 64–65 则要 +36–37 分。这是**把假设算给读者看**，不是按参数或月份线性外推。尤其是 Qwen4-35B-A3B 在跨年指数上摸到了 GPT-5.4，并不构成「同尺寸每年追一代」的规律。

**拆开两个能观察的能力缺口。** AA 同版评测里，Flash-Next 的 **Terminal-Bench 4.1 / HLE-Diamond** 是 **24.2% / 16.3%**；Qwen4 Max 是 **47.5% / 44.9%**，分别高 **23.3 / 28.6 个百分点**。但同在 AA 上，FrontierCode 2.0 却是 **27.1% 对 26.5%**。也就是说，打到 43 档不要求每项都比今天的同尺寸模型强一截，重点是把终端执行与陌生知识题等明显弱项补起来。再往上，Kimi K3.1 Pro 的终端任务到 **68.2%**（高于 Astra Max 的 **66.2%**），但 HLE-Diamond 只有 **37.3%**（Astra Max **73.9%**、Fable 5.2 Max **80.2%**）。这就是为什么「个别任务到旗舰水平」可以先发生，而全面追平要更久。

**最可能的主路线是先压缩可验证能力，再练可靠性。** DeepSeek 的 32B 蒸馏学生在 AIME 2024 达到 72.6%，高于 o1-mini 的 63.6%，但 Codeforces 评级 1691 对 1820，且 AIME 没追上 R1 教师的 79.8%。这说明可迁移的是一部分解题能力。推理时加搜索、做多次尝试和回归测试能继续补分，前提是模型已有可观的解题概率，而且验收能区分对错；更长的运行预算本身解决不了这个问题。[DeepSeek R1 评测](https://github.com/deepseek-ai/DeepSeek-R1#distilled-model-evaluation) · [推理时算力研究](https://arxiv.org/abs/2408.03314)

**工程上怎么用这个预测？** 要做算子优化或短代码修改，可以把 Qwen4 Max 当 2027 年的质量目标，把 Astra 放在困难样本的升级通道。对陌生仓库和数小时的开放任务，目标应是同工具、同预算下的无接管验收率，不是运行了多少小时。保留 15/60/240 分钟的人类任务难度分档；短任务看正确与快，长任务看中断恢复、返工、P95 交付时间与每件合格结果成本。如果后续一个 ≤200B 检查点在同一评测框架拿到 51 分，还能在多个盲测任务桶接近 Terra 的成本与交付率，再把规划往上调。**我的默认规划：按 Qwen4 Max 档做本地模型，按 Terra 档预留上探，保留 Fable/Astra 兜底。**

本节是前瞻情景推演，不是模型训练公告、2027 实测结果或对未披露参数量的反推。相同综合分不承诺相同多模态能力、推理成本，或 Persistent 式长任务可靠性。
