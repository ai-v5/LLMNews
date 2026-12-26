---
title: "DeepSeek Flash 1214 离 GPT、Claude、Gemini 还有多远？"
date: 2026-12-14T20:55:00+08:00
summary: "终端和桌面任务大幅进步，科学工作流仍明显落后。按同版本评测、独立基线和工具执行路径拆开看，1214 能接替谁、还接替不了谁。"
last_modified_at: "2026-12-22"
section: explainer
label: "模型能力"
tags: [DeepSeek, Agent, 评测]
demo: false
sources:
  - title: "DeepSeek 1214 与历史更新日志"
    url: "https://api-docs.deepseek.com/updates/"
  - title: "1214 官方模型卡（固定版本）"
    url: "https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/8108c1f477ea07125394e8be834696f6f9b13cfe/README.md"
  - title: "1017 官方模型卡（固定版本）"
    url: "https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/blob/08c8657f02291e11b6f6b63e0e16014f8e748518/README.md"
  - title: "V4.1 Flash 架构与技术报告"
    url: "https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash"
  - title: "DeepSeek API 规格及价格"
    url: "https://api-docs.deepseek.com/quick_start/pricing/"
  - title: "OpenAI GPT‑6.3 Astra 发布评测"
    url: "https://openai.com/index/introducing-gpt-6-3-astra/"
  - title: "Anthropic Fable 5.2 评测"
    url: "https://www.anthropic.com/claude-fable-and-mythos-5-2"
  - title: "Anthropic Opus 5.5 评测"
    url: "https://www.anthropic.com/claude-opus-5-5"
  - title: "Google DeepMind Gemini 4 对比"
    url: "https://deepmind.google/models/gemini/"
  - title: "Gemini 4 Neon 评测方法"
    url: "https://deepmind.google/models/evals-methodology/gemini-4-neon"
  - title: "Vals AI Terminal-Bench 4.1 独立复跑"
    url: "https://www.vals.ai/benchmarks/terminal-bench-4-1"
  - title: "Terminal-Bench 4.1 公开协议"
    url: "https://www.tbench.ai/news/terminal-bench-4-1"
  - title: "SWE-sweep 项目与计分"
    url: "https://swesweep.com/results/"
  - title: "OSWorld V2.1 固定任务清单"
    url: "https://github.com/xlang-ai/OSWorld-V2/blob/main/benchmark_releases/osworld-v2.1.json"
  - title: "Artificial Analysis 1017 独立测量"
    url: "https://artificialanalysis.ai/models/deepseek-v4-1-flash-1017"
  - title: "Artificial Analysis v5.0.2 评测方法"
    url: "https://artificialanalysis.ai/methodology/intelligence-benchmarking"
---

1214 已经够格和 GPT‑6.2 Sol、Claude Opus 5.5、Gemini 4 Neon 放进同一轮终端 Agent 试用，但它和这三家还算不上同一档的通用智能。新版终端任务 61.1%，桌面操作 83.3%，都很能打；一到科学工作流，46.5% 对 Opus 的 63.3%、Neon 的 70.5%、Astra 的 78.9%，差距一目了然。要挑一个日常用的低价执行模型，我会先试 1214；难题和返工代价高的任务，继续留旗舰兜底。

本文数据截至北京时间 2026 年 12 月 14 日 20:55，并把 DeepSeek 自测、其他厂商报告和独立机构实测分开标注。1017 的成绩只算 1017 的；不同工具框架带来的分差，归框架，不归模型。

## 一、换了什么：API 已切换，公开架构没变

DeepSeek 的网页、App 和 API 都已切到 1214。API 名称仍是 `deepseek-flash`，价格不变，官方模型卡同步放出 MIT 许可的权重。API 规格是 **1M 上下文、最高 384K 输出**。模型卡建议本地部署时把输出预算设到 ≥256K，这是上限，多数任务用不到这么多。

官方称 V4.1 Flash 由 NVIDIA 和昇腾 950DT 联合训练，但各平台分工、卡数、训练阶段、算力占比和 MFU 都没公布。所以“联合训练”目前只能读成两种硬件都参与了，读不出同一个训练作业跨芯片端到端同步跑。[更新日志](https://api-docs.deepseek.com/updates/) · [模型卡](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/8108c1f477ea07125394e8be834696f6f9b13cfe/README.md) · [API 规格](https://api-docs.deepseek.com/quick_start/pricing/)

我们对照了 [1214 config](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/8108c1f477ea07125394e8be834696f6f9b13cfe/config.json) 和 [1017 config](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/blob/08c8657f02291e11b6f6b63e0e16014f8e748518/config.json)，两个文件逐字节相同：40 层文本主干，384 个路由专家里每 token 选 6 个，外加共享专家；Engram、视觉编码器和 DSpark 的配置项都还在。两份 safetensors 索引都是 **96,085 个张量键**，键集合一致，记录的总张量字节数同为 **510,286,023,000**（约 510.29 GB，475.24 GiB）。这个数是权重本身的体量，运行时显存另算。两边分片映射不同，所以这组比对说明的是结构一致，权重是否相同要另行比较。

按 [V4.1 系列技术报告](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash)，主干 **552B**，Engram 另有约 **196B**，单 token 激活约 **8B（prefill）/ 16B（decode）**。这些是系列架构规格，和公开配置对得上，但不涉及新版本的训练数据或算力账。合起来看，1214 是同一公开架构下的新 checkpoint；至于“只做了 RL”还是“底座参数全部冻结”，现有材料给不出答案。

## 二、先和 1017 比：重点看能力形状

下表两列都出自 [1214 模型卡](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/8108c1f477ea07125394e8be834696f6f9b13cfe/README.md) 的同一张发布表。差值是各基准自己的分数点，跨行相加或求平均都没有意义。

| 项目 | 1017 | 1214 | 差值 | 测什么 |
| --- | ---: | ---: | ---: | --- |
| Terminal-Bench 4.1 | 39.2 | 61.1 | +21.9 | 在终端多步操作，交付能通过验证的任务结果 |
| Terminal-Bench Science 0.1 | 11.3 | 46.5 | +35.2 | 用终端与工具完成科学工作流 |
| SWE-sweep | 4.9 | 13.1 | +8.2 | 没有逐条 bug 工单，主动发现并修复多个问题；看子任务加权得分 |
| OSWorld V2.1 | 74.9 | 83.3 | +8.4 | 在桌面和应用中操作，完成目标状态 |
| THU-ResearchMath | 42.7 | 65.7 | +23.0 | 65 道私有研究级数学题，外部难以复现 |

Terminal-Bench 4.1 的旧版对照以这张表里的 39.2 为准。10 月更新日志里的 42.3 测的是 Terminal-Bench **4.0**；Vals 独立测出的 30.30 是 **4.1 + Mini-SWE-agent**。三个数各有各的条件，可以同时成立。按 [4.1 发布说明](https://www.tbench.ai/news/terminal-bench-4-1)，4.1 沿用了任务但改了验证器，所以算这次的提升只能用 4.1 对 4.1。

## 三、到底像哪家：一张表看差距，再用独立数据校验排序

DeepSeek 一列以 **1214 模型卡**为准；其他厂商的数字如果不在这张卡里，单独标来源。百分比是各评测自己的成功率或归一化得分；SWE-sweep 的分数是子任务加权，和“整个仓库修好的比例”是两回事。不同列往往跑在不同框架上，这张表用来看大致位置，分胜负要靠同框架复跑。

| 指标 | DeepSeek 1214 自测 | GPT 参照 | Claude 参照 | Gemini 参照 |
| --- | ---: | --- | --- | --- |
| Terminal-Bench 4.1 | **61.1%** | 6.2 Sol 61.5%；6.3 Astra 67.3% | Opus 5.5 65.8%（OpenAI 发布表）／66.4%（DeepSeek 表）；Fable 5.2 65.8% | Neon 61.2%（OpenAI 表）／65.2%（Google 表） |
| Terminal-Bench Science 0.1 | **46.5%** | 6.2 Sol 67.1%（DeepSeek 表）；6.3 Astra 78.9% | Opus 5.5 63.3%；Fable 5.2 74.6% | Hydrogen 51.4%；Argon 52.9%；Neon 70.5% |
| SWE-sweep | **13.1%** | 6.2 Sol 11.6%（DeepSeek 表；Google 的 Codex 配置为 8.3%） | Opus 5.5 10.1%（Claude Code 参照） | Neon 39.0%（Antigravity）／12.8%（Mini-SWE） |
| OSWorld V2.1 | **83.3%**（任务子集未写清） | 6.2 Sol 75.5%（DeepSeek 表） | Opus 5.5 87.2%（DeepSeek 表）；Fable 5.2 89.3%（Anthropic 离线部分集） | Google 的离线子集数值不参与排名 |
| THU-ResearchMath | **65.7%** | 6.2 Sol 86.2%（DeepSeek 表） | Opus 5.5 81.3%（DeepSeek 表） | 未找到同一私有集可核验结果 |
| AA 综合指数 v5.0.2 | **1214 尚无可核验测量** | 6.3 Astra Max 64.0 | Opus 5.5 59.1；Fable 5.2 64.8 | Neon 61.5（同一发布表） |

数字来源：[DeepSeek](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/8108c1f477ea07125394e8be834696f6f9b13cfe/README.md)、[OpenAI](https://openai.com/index/introducing-gpt-6-3-astra/)、[Anthropic Fable](https://www.anthropic.com/claude-fable-and-mythos-5-2)、[Google DeepMind](https://deepmind.google/models/gemini/)。

OSWorld 这一行要多看一眼。Claude 自己的[发布资料](https://www.anthropic.com/claude-opus-5-5)把 Opus 5.5 的 OSWorld 2.1 报成 **81.8%（partial）**，别的表里又是 **87.2%（offline/partial）**。[正式任务清单](https://github.com/xlang-ai/OSWorld-V2/blob/main/benchmark_releases/osworld-v2.1.json)共 108 项，各家结果是否跑满、是否用同一任务交集，都要逐个确认。83.3% 足以让 1214 进入桌面长任务的候选名单；但 OSWorld 总榜第一归谁，它还说了不算，Astra 的原生音视频输入、Neon 的其他视觉能力也是另一回事。

**独立数据怎么用。** 截至发稿可查的 [Vals AI 4.1 榜](https://www.vals.ai/benchmarks/terminal-bench-4-1)，在同一 Mini-SWE-agent 框架下测得 6.3 Astra、Fable 5.2、Carbon、Neon、Sonnet 5.5、Opus 5.5、6.2 Sol、旧 1017 分别为 **71.72 / 66.16 / 64.14 / 63.64 / 63.64 / 62.12 / 58.08 / 30.30%**，榜上还没有 1214。这是一条可信的同框架基线，但 61.1% 是 DeepSeek 自己框架下的数，塞进这张榜排名次就混了口径。同一个 Neon 在不同资料里有 61.2、63.64、65.2 三个分数，几分之差本身就在噪声里。

SWE-sweep 的框架效应更大。[Google 评测方法](https://deepmind.google/models/evals-methodology/gemini-4-neon)写明，Antigravity 允许多个子 Agent 分头搜代码。Neon 的 **39.0 对 12.8**，差别全在框架，模型没换。同理，1214 的 13.1 对 Neon 的 12.8，也分不出高下。

**实际该和谁比：**

- **GPT：** 终端编程先拉 **GPT‑6.2 Sol** 对打。在 DeepSeek 发布表里两者只差 0.4 分；科学任务差约 21 分，私有研究数学差 20.5 分。**1214 不是 GPT‑6.3 Astra 的平替。**
- **Claude：** 终端任务上，**Opus 5.5** 是值得冲击的上沿，发布表里领先 5.3 分。量产试用时把 **Sonnet 5.5** 也放进同框架 A/B，看实际差多少。SWE-sweep 单项很亮眼，但跨任务的一致性和难题兜底，目前还看不到能比肩 **Fable 5.2** 的证据。
- **Gemini：** 终端工作流上，**Gemini 4 Neon** 是合适的强对照。科学工作流里 1214 更接近 **Gemini 4 Hydrogen / Argon**，仍低约 5–6 分，离 Neon 则差 24 分。桌面点击做得好，推不出通用多模态理解也好。

**为什么不给 1214 估一个 AA 分？** [AA 给 1017 Max 的分数是 32](https://artificialanalysis.ai/models/deepseek-v4-1-flash-1017)，而 [v5.0.2](https://artificialanalysis.ai/methodology/intelligence-benchmarking) 由九项组成，覆盖通识、科学、真实工作和代码。这次发布的增益集中在几个专项，其余项目还没有独立的同口径测量；新版也没有可核验的 MMLU-Pro、HLE-Diamond 或全套 Vals Index 数据。几个单项接近旗舰，撑不起综合上的“同代同级”。

## 四、输出长度差不多，Agent 为什么能快很多？

![示意图：独立工具并发，依赖步骤仍串行]({{ '/assets/ds-1214-tool-path.svg' | relative_url }})

设想一个任务要读代码、读配置、看测试日志，三者互不依赖。旧流程是请求工具 A、等结果，再请求 B、再等；新流程可以一次发出一批读取，等必要的结果回来再接着推理。理想情况下，这批工具的关键路径从 **各次等待时间之和** 缩短为 **最慢的一次等待加调度开销**。后一步要用前一步的结果，或者多个工具要写同一资源，就仍然得串行。即便工具都是只读的，服务端排队、限流和上下文增量也要算进成本。上图画的是这套机制本身，并非 DeepSeek 的内部执行轨迹。

从 [DeepSeek 原图](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/8108c1f477ea07125394e8be834696f6f9b13cfe/assets/dsv41_pareto.png) 上估读坐标：Terminal-Bench 4.1 Max 从约 **1.46 h / 39.2%** 到 **0.97 h / 61.1%**，挂钟时间少了约三分之一。DeepSWE v1.1 上，新版 Low 约 **0.24 h / 80.5%**，分数追平旧版 Max 的 **0.79 h / 80.5%**，耗时相差约 **3.3 倍**。这些是从图上读出的点，没有逐任务日志、P95 或 decode tok/s 可对照。图里 DeepSWE 的旧 Max 点和 10 月发布表的 77.0 是两个数，后者仍以发布表为准。新版 DeepSWE 的 High 点略高于 Max，但没给置信区间，谈不上“想得越多越差”。

## 五、值不值得换：按“验收通过的任务”算账，别看聊天观感

API 峰时价格是每百万 token **$0.006 缓存命中输入 / $0.30 未命中输入 / $1.20 输出**，谷时减半。算一笔账面例子：峰时 100K 未命中输入加 20K 输出，模型 token 费 **$0.054**；沙盒、外部工具、复审和重跑都另算，这也是按价目表算出来的数，不是实际平均单价。单价不变的前提下，等待变短能省下沙盒占用时间；如果并行发出了一堆无用调用，这部分收益也可能被吃掉。[价格表](https://api-docs.deepseek.com/quick_start/pricing/)

我会把它放在**能自动验收、能回退的执行层**：代码小改、测试排障、终端资料整理，以及只读或可回退的桌面流程。科研推导、大型跨仓改造、涉及真实权限或返工代价高的工作，保留人工检查，并留好升级到 Astra/Fable/Neon 的路径。快速验收建议分两轮：

1. **同框架比模型。** 固定模型版本、任务与验证器、工具权限、容器镜像，以及时间／token／并发预算；同一任务多次配对，报告通过率和不确定性。1017 要用能锁版本的权重或独立端点做对照，同名 API 已经切到新版，拿它当旧样本会测错对象。
2. **按各自生产框架比交付。** 通过率之外，记录 P50/P95 完成时间、发出与实际执行的工具次数、最长依赖链、沙盒占用、人工接管和重跑次数。决策看 **总费用 ÷ 验收通过任务数** 和单位时间内的合格任务量，失败样本也要留着。再对 1214 自己做工具并发开／关 A/B，弄清楚变化来自推理、等待还是重试。

**我的判断：1214 最有分量的新证据，是开放权重模型在终端和桌面执行上明显上了一个台阶；通用智能追平三家旗舰，目前还谈不上。** 最能改变这个结论的下一份数据，是 1214 在同一公开流程下的复跑，尤其是科学任务、通识和真实工作的补测。再多一张混合框架的排名表，帮助不大。
