---
title: "DeepSeek Flash 1214，离 GPT、Claude 和 Gemini 还有多远？"
date: 2026-12-14T20:55:00+08:00
summary: "终端和桌面任务进步明显，但科学工作流仍落后。用同版本评测、独立基线和工具执行路径拆开看，1214 到底能替代谁。"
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
layout: post
lang: zh-CN
version_of: /2026/12/14/deepseek-v4-1-flash-1214-capability/
permalink: /2026/12/14/deepseek-v4-1-flash-1214-capability/v1/
alternate: /en/2026/12/14/deepseek-v4-1-flash-1214-capability/v1/
---

**先给结论：1214 已经值得和 GPT‑6.2 Sol、Claude Opus 5.5、Gemini 4 Neon 放进同一轮终端 Agent 试用，但还不能把它们写成“同等智能”。** 新版在终端任务上取得 61.1%，在桌面操作上报出 83.3%；切换到科学工作流，46.5% 对比 Opus 的 63.3%、Neon 的 70.5% 和 Astra 的 78.9%，差距又很清楚。如果要选一个日常的低价执行模型，我会先试 1214；难题和高返工成本任务仍保留旗舰兜底。

**证据截点：2026 年 12 月 14 日 20:55，北京时间。** 以下区分 DeepSeek 自测、其他厂商报告和独立机构实测。没有把 1017 的成绩写到 1214 名下，也没有把不同工具框架下的分差当作模型本身的分差。

## 一、换了什么：API 已刷新，公开配置没有显示换骨架

DeepSeek 的网页、App 和 API 已切到 1214；API 仍叫 `deepseek-flash`，价格不变。官方模型卡已提供 MIT 权重。API 规格为 **1M 上下文、最高 384K 输出**；模型卡建议的本地输出预算 ≥256K，不是每个任务都要生成这么多。官方称 V4.1 Flash 使用 NVIDIA 和昇腾 950DT 联合训练，但没有披露各平台分工、卡数、训练阶段、算力占比或 MFU，不能据此推断同一训练作业跨芯片端到端运行。[更新日志](https://api-docs.deepseek.com/updates/) · [模型卡](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/8108c1f477ea07125394e8be834696f6f9b13cfe/README.md) · [API 规格](https://api-docs.deepseek.com/quick_start/pricing/)

我们对照两个发布版本的 [1214 config](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/8108c1f477ea07125394e8be834696f6f9b13cfe/config.json) 和 [1017 config](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/blob/08c8657f02291e11b6f6b63e0e16014f8e748518/config.json)，文件逐字节相同：40 层文本主干、384 个路由专家每 token 选 6 个，另有共享专家；仍有 Engram、视觉编码器和 DSpark 配置项。两份 safetensors 索引均有 **96,085 个张量键**，键集合一致，索引记录的总张量字节数同为 **510,286,023,000**（约 510.29 GB，475.24 GiB）。这是权重数据体量，不是运行显存；分片映射不同，不能由此推断权重相同。按 [V4.1 系列技术报告](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash)，主干为 **552B**，Engram 另约 **196B**，单 token 约激活 **8B prefill / 16B decode**。这是家族规格与公开配置支持的架构口径，不是新版本训练数据或算力核算。证据支持“同一公开架构的新版 checkpoint”；不能进一步断言“只做了 RL”或“底座参数全部冻结”。

## 二、先跟 1017 比：最值得看的是能力形状

下表是 [1214 模型卡](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/8108c1f477ea07125394e8be834696f6f9b13cfe/README.md) 同一张发布表中的两代结果。差值用分数点，不能跨行相加或取平均。

| 项目 | 1017 | 1214 | 差值 | 测什么 |
| --- | ---: | ---: | ---: | --- |
| Terminal-Bench 4.1 | 39.2 | 61.1 | +21.9 | 在终端多步操作，交付能通过验证的任务结果 |
| Terminal-Bench Science 0.1 | 11.3 | 46.5 | +35.2 | 用终端与工具完成科学工作流 |
| SWE-sweep | 4.9 | 13.1 | +8.2 | 没有逐条 bug 工单，主动发现并修复多个问题；看子任务加权得分 |
| OSWorld V2.1 | 74.9 | 83.3 | +8.4 | 在桌面和应用中操作，完成目标状态 |
| THU-ResearchMath | 42.7 | 65.7 | +23.0 | 65 道私有研究级数学题，外部难以复现 |

**39.2 才是这次发布表给出的 4.1 旧版对照。** 10 月更新日志的 42.3 属于 Terminal-Bench **4.0**；独立 Vals 的 30.30 属于 **4.1 + Mini-SWE-agent**。三个数可以同时为真。[4.1 的发布说明](https://www.tbench.ai/news/terminal-bench-4-1)显示，它保留任务但修改验证器，因此不能拿旧版测试的数字直接计算这次的提升。

## 三、到底像哪家：一张表看差距，另一组证据检查排序

以下以 **1214 模型卡**为 DeepSeek 锚点；其他厂商在原表中未覆盖的数字另标来源。百分号表示该评测自己的成功率或归一化得分，SWE-sweep 不是“整个仓库完全修好”的比例。**不同列跨框架时只能作参照，不能宣称胜负。**

| 指标 | DeepSeek 1214 自测 | GPT 参照 | Claude 参照 | Gemini 参照 |
| --- | ---: | --- | --- | --- |
| Terminal-Bench 4.1 | **61.1%** | 6.2 Sol 61.5%；6.3 Astra 67.3% | Opus 5.5 65.8%（OpenAI 发布表）／66.4%（DeepSeek 表）；Fable 5.2 65.8% | Neon 61.2%（OpenAI 表）／65.2%（Google 表） |
| Terminal-Bench Science 0.1 | **46.5%** | 6.2 Sol 67.1%（DeepSeek 表）；6.3 Astra 78.9% | Opus 5.5 63.3%；Fable 5.2 74.6% | Hydrogen 51.4%；Argon 52.9%；Neon 70.5% |
| SWE-sweep | **13.1%** | 6.2 Sol 11.6%（DeepSeek 表；Google 的 Codex 配置为 8.3%） | Opus 5.5 10.1%（Claude Code 参照） | Neon 39.0%（Antigravity）／12.8%（Mini-SWE） |
| OSWorld V2.1 | **83.3%**（任务子集未写清） | 6.2 Sol 75.5%（DeepSeek 表） | Opus 5.5 87.2%（DeepSeek 表）；Fable 5.2 89.3%（Anthropic 离线部分集） | 不拿 Google 离线子集数值直接排名 |
| THU-ResearchMath | **65.7%** | 6.2 Sol 86.2%（DeepSeek 表） | Opus 5.5 81.3%（DeepSeek 表） | 未找到同一私有集可核验结果 |
| AA 综合指数 v5.0.2 | **1214 尚无可核验测量** | 6.3 Astra Max 64.0 | Opus 5.5 59.1；Fable 5.2 64.8 | Neon 61.5（同一发布表） |

数字来源：[DeepSeek](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/8108c1f477ea07125394e8be834696f6f9b13cfe/README.md)、[OpenAI](https://openai.com/index/introducing-gpt-6-3-astra/)、[Anthropic Fable](https://www.anthropic.com/claude-fable-and-mythos-5-2)、[Google DeepMind](https://deepmind.google/models/gemini/)。Claude 自己的发布资料曾把 Opus 5.5 的 OSWorld 2.1 报成 **81.8%（partial）**，其他表中又有 **87.2%（offline/partial 口径）**。基准的 [正式版本清单](https://github.com/xlang-ai/OSWorld-V2/blob/main/benchmark_releases/osworld-v2.1.json)有 108 项任务，不能默认所有结果都跑满或用同一任务交集。83.3% 说明 1214 值得试桌面长任务；不证明它拿下 OSWorld 总榜，也不证明它有 Astra 的原生音视频输入或 Neon 的其他视觉能力。[Opus 发布评测](https://www.anthropic.com/claude-opus-5-5)

**独立对照怎么用。** 截点可查的 [Vals AI 4.1 榜](https://www.vals.ai/benchmarks/terminal-bench-4-1) 把同一 Mini-SWE-agent 下的 6.3 Astra、Fable 5.2、Carbon、Neon、Sonnet 5.5、Opus 5.5、6.2 Sol、旧 1017 分别测为 **71.72 / 66.16 / 64.14 / 63.64 / 63.64 / 62.12 / 58.08 / 30.30%**，但没有 1214。它证明同榜同框架可以得出一条可信基线；**不能把 61.1% 插进去宣布 1214 排第几**。同一 Neon 在不同资料中出现 61.2、63.64、65.2，也说明小分差不宜下定论。[Google 评测方法](https://deepmind.google/models/evals-methodology/gemini-4-neon)还明确写了 SWE-sweep 的 Antigravity 能让多个子 Agent 分头搜代码。Neon 的 **39.0 对 12.8** 是跨框架差异，不是换模型；也不能以 1214 的 13.1 对 12.8 宣称它打赢 Neon。

**实际使用类比：**

- **GPT：** 终端编程先与 **GPT‑6.2 Sol** 对打。两者在 DeepSeek 发布表只差 0.4 分；科学任务差约 21 分、私有研究数学也差 20.5 分。**不把 1214 当成 GPT‑6.3 Astra 的平替**。
- **Claude：** **Opus 5.5** 是终端任务上值得挑战的上沿，发布表差 5.3 分；量产试用把 **Sonnet 5.5** 也放进同框架 A/B，而不是声称已经追平。SWE-sweep 的单项很亮眼，跨任务一致性和难题兜底仍没有证据达到 **Fable 5.2**。
- **Gemini：** 在终端工作流上 **Gemini 4 Neon** 是合理的强对照；科学工作流的分数更接近 **Gemini 4 Hydrogen / Argon**，还低约 5–6 分，离 Neon 差 24 分。不要把桌面点击任务外推到通用多模态理解。

**为什么不给 1214 填一个 AA 估分？** [AA 的 1017 Max 得分是 32](https://artificialanalysis.ai/models/deepseek-v4-1-flash-1017)，而 [v5.0.2](https://artificialanalysis.ai/methodology/intelligence-benchmarking)共九项，涉及通识、科学、真实工作和代码；这次发布有明显的专项增益，但没有独立同口径覆盖其余项目。也没有新版可核验的 MMLU-Pro、HLE-Diamond 或全套 Vals Index 数据，不能把单项接近外推成综合“同代同级”。

## 四、为什么同样的输出长度，Agent 仍可能快很多？

![示意图：独立工具并发，依赖步骤仍串行]({{ '/assets/ds-1214-tool-path.svg' | relative_url }})

当任务需要读代码、读配置、看测试日志，且三者互不依赖，旧流程可能请求工具 A、等结果，再请求 B、等结果；新流程可以一次发出一批读取，等必要结果就绪后再继续推理。理想情况下，这一批工具的关键路径从 **各个等待时间之和** 变为 **最慢等待时间加调度开销**。后一步必须用前一步的结果、或者多个工具要写同一资源时，仍该串行。即使工具只读，也要把服务器排队、限流和上下文增量算进去。以上是机制示意，不是 DeepSeek 的内部执行轨迹。

按 [DeepSeek 原图](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/8108c1f477ea07125394e8be834696f6f9b13cfe/assets/dsv41_pareto.png) 的坐标估读，Terminal-Bench 4.1 Max 从约 **1.46 h / 39.2%** 到 **0.97 h / 61.1%**，挂钟时间约少三分之一；DeepSWE v1.1 上新版 Low 约 **0.24 h / 80.5%**，接近旧版 Max 的 **0.79 h / 80.5%**，这两个点的耗时相差约 **3.3 倍**。它们是图上点，不是公开逐任务日志、P95 或 decode tok/s。DeepSWE 图中的旧 Max 也不应拿去替代 10 月发布表的 77.0。新版 DeepSWE 的 High 点略高于 Max，但无置信区间，不能据此说多思考伤害性能。

## 五、值不值得换：测“每个验收通过的任务”，别测聊天观感

API 峰时每百万 token 为 **$0.006 缓存命中输入 / $0.30 未命中输入 / $1.20 输出**，谷时减半。做一个账面例子：峰时 100K 未命中输入 + 20K 输出，模型 token 费是 **$0.054**，不含沙盒、外部工具、复审和重跑。这不是实测平均单价。价格一样，等待变短可能省沙盒占用；如果并行发出了更多无用调用，也可能抵消收益。[价格表](https://api-docs.deepseek.com/quick_start/pricing/)

我会把它放在**能自动验收、能回退的执行层**：代码小改、测试排障、终端资料整理，以及只读或可回退的桌面流程。科研推导、大型跨仓改造、涉及真实权限或昂贵返工的工作，保留人为检查与 Astra/Fable/Neon 升级路径。快速验收可以分两轮：

1. **同框架比模型。** 固定模型版本、任务与验证器、工具权限、容器镜像、时间／token／并发预算；同任务多次配对，报通过率与不确定性。旧 1017 需使用能锁版本的权重或独立端点，不能用已经切换的同名 API 当旧样本。
2. **按各自生产框架比交付。** 除通过率外记录 P50/P95 完成时间、发出与实际执行的工具次数、最长依赖链、沙盒占用、人工接管和重跑。用 **总费用 ÷ 验收通过任务数**、单位时间内合格任务量作决策；保留失败样本。对 1214 本身做工具并发开／关 A/B，明确是推理、等待还是重试在变。

**最后的判断：1214 最强的新证据是“开权重的终端与桌面执行能力显著上移”，并不是“通用智能已经追平三家旗舰”。** 下一条最能改变结论的数据，是同一公开流程下的 1214 复跑，尤其是科学任务、通识和真实工作的补测，而不是再多一张混合框架的排名表。
