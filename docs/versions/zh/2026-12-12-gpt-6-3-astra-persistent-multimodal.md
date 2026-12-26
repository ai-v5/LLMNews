---
title: "GPT-6.3 Astra 深度解读：能听懂视频，也能做更久，什么时候值得用？"
date: 2026-12-12T08:20:16+08:00
last_modified_at: "2026-12-12"
summary: "对照 OpenAI 发布稿、系统卡、Tibo 的公开发言和独立评测，拆开音视频理解、长时推理、用量与任务成本。"
section: explainer
label: "模型与工程"
tags: [OpenAI, Astra, 多模态, Agent, 算子优化]
demo: false
sources:
  - title: "OpenAI: Introducing GPT-6.3 Astra"
    url: "https://openai.com/index/introducing-gpt-6-3-astra/"
  - title: "OpenAI: GPT-6.3 Astra System Card"
    url: "https://deploymentsafety.openai.com/gpt-6-3-astra"
  - title: "OpenAI API: GPT-6.3 Astra model and pricing"
    url: "https://developers.openai.com/api/docs/models/gpt-6.3-astra"
  - title: "OpenAI API: Persistent reasoning"
    url: "https://developers.openai.com/api/docs/guides/persistent-reasoning"
  - title: "OpenAI API: Audio understanding"
    url: "https://developers.openai.com/api/docs/guides/audio-understanding"
  - title: "OpenAI API: Video understanding"
    url: "https://developers.openai.com/api/docs/guides/tools-video-understanding"
  - title: "Tibo Sottiaux: launch post (X)"
    url: "https://x.com/thsottiaux/status/2131473806346813510"
  - title: "Tibo Sottiaux: launch post (public mirror)"
    url: "https://www.teapawt.net/thsottiaux/status/2131473806346813510"
  - title: "Artificial Analysis: launch-day benchmark results"
    url: "https://artificialanalysis.ai/articles/gpt-6-3-astra-new-number-two-intelligence"
  - title: "Codex：长任务与 Persistent"
    url: "https://learn.chatgpt.com/docs/long-running-work"
  - title: "OpenAI 帮助：Codex 模型版本要求"
    url: "https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex"
  - title: "Codex 0.177.3：已发布终端命令表"
    url: "https://github.com/openai/codex/blob/rust-v0.177.3/codex-rs/tui/src/slash_command.rs"
  - title: "Codex #67312：主线新增 Persistent 命令"
    url: "https://github.com/openai/codex/pull/67312"
  - title: "Codex #67314：主线接通适用模型的 Goal 转接"
    url: "https://github.com/openai/codex/pull/67314"
  - title: "OpenAI API：后台响应、查询与取消"
    url: "https://developers.openai.com/api/docs/guides/background"
layout: post
lang: zh-CN
version_of: /2026/12/12/gpt-6-3-astra-persistent-multimodal/
permalink: /2026/12/12/gpt-6-3-astra-persistent-multimodal/v1/
alternate: /en/2026/12/12/gpt-6-3-astra-persistent-multimodal/v1/
---

OpenAI 在美国时间 12 月 11 日发布 GPT-6.3 Astra。同日的[简讯]({{ '/2026/12/12/ai-daily-gpt63-astra-swarms-s3ream/' | relative_url }})说了它能直接理解音视频、也能把一个任务做得更久。这篇要回答三个上手问题：**什么信息以前会丢、现在能看见？同一个模型多花时间，哪类题会做得更好？订阅说的 3 倍和 API 账单又有什么关系？**

先给判断：如果要让模型检查录屏、做有自动测试的迁移，或者反复跑实验去优化一个算子，6.3 Astra 值得优先试。日常开发先用固定推理档；有验证器、允许等待、而且一次成功值钱的少数任务，再试 Persistent。独立测试里，Persistent 的综合成绩并没有超过同模型的 Max。

## 一、Tibo 说了什么：3 倍是订阅用量

[Tibo Sottiaux 的首发帖原址](https://x.com/thsottiaux/status/2131473806346813510)和[公开镜像](https://www.teapawt.net/thsottiaux/status/2131473806346813510)显示，他建议更新桌面应用或 CLI，并把 Persistent 描述成可以在难题上探索更久的模式。[后续帖的镜像](https://www.teapawt.net/thsottiaux/status/2131494304573215049)提到当晚 8 点 PST 前的额度重置，按北京时间是 12 月 12 日中午。这里按社交帖转述重置安排，没有逐账户验证。首发帖内容依据公开镜像核对；套餐范围以 [OpenAI 发布稿](https://openai.com/index/introducing-gpt-6-3-astra/)为准。

官方写得更具体：Plus、Pro、Business 相比同套餐的 6.2 Astra，6.3 Astra 的**订阅用量提高至 3 倍**；开始推送的范围还包括 Edu、Enterprise，但官方没有把它们列在这项 3 倍承诺里。这个数字没有给出可换算的请求数或 token 数，也不代表 API 限速提高 3 倍。API 标准档和 Fast 档的服务速度，官方另称均提高 25%，但公开稿没有给足以复算业务 p99 或端到端耗时的负载分布、工具等待和延迟口径。升级客户端后仍需确认自己的账户已实际拿到相应入口。

## 二、音视频：从读转写和截图，到读声音与动作

过去常见流程是先把录音转成文字、把视频切成截图，再问模型。这能回答“说了什么”，却可能漏掉两个人互相打断、机器异响、一个动作和声音是否同一时刻。Astra 支持在 [Responses API 直接输入音频](https://developers.openai.com/api/docs/guides/audio-understanding)，也能用 [`video_read`](https://developers.openai.com/api/docs/guides/tools-video-understanding)指定片段和帧率重查视频；可上传文件，也可由应用托管视频并响应工具调用。原生理解描述的是模型如何接收媒体信息，工具描述的是它如何找到并取回要看的那一段，两者并不冲突。模型页列出的自身输出是文本；发布稿里的动画、短片与渲染产物不能直接等同于该模型 ID 原生输出音视频。

![Astra 的音视频检视与 Persistent 验证循环]({{ '/assets/diagrams/gpt-6-3-astra-persistent-multimodal.svg' | relative_url }})

可以把视频理解想成两次看监控：先快进找异常，再回放那几秒。OpenAI 说模型能把多帧联合编码以减少 token，并在必要时提高采样率。公开资料没有披露内部编码器结构或所有任务实际压缩比。官方网球例子是 **28 秒的 AI 生成视频**：单机位的画面加上击球声用于估计三维球路。它说明声音能补上低帧率画面漏掉的事件，却没有给真实赛场的三维测量误差，也不能证明低采样第一次找不到的异常一定能在第二次找回。发布稿里 Fin 的英语双选发音实验为 **204/215** 与人工一致，其中电话压缩子集 **30/30**；这是合作方定向测试，不能当作通用音频准确率。

如果做巡检、客服质检或实验录屏回放，建议自己构造四组：字幕、固定抽帧、常规音视频、按事件加密抽帧。用人工标过时间戳的同一批故障衡量**事件召回率、误报率、定位误差和每小时素材的成本**。要纳入短促异响、画外声、遮挡、音画不同步。全片一次问答得分再高，也替代不了这个误差曲线。

## 三、Persistent：给同一任务试错和复验的机会

[开发文档](https://developers.openai.com/api/docs/guides/persistent-reasoning)的公开 Responses API 路径处于 beta：使用 hosted `clock` 工具、当前只支持 `24h` 截止值、不同时设固定 `reasoning.effort`；例子用后台响应。Tibo 所说的有些工作可能跨天，是产品工作模式的描述，不是公开 API 可以配置多天的承诺。模型也可能提前出结果。此模式的价值来自做了多少有效迭代，不能按持续时间折算 GPU 小时。

| 证据 | 固定 Max | Persistent | 怎么读 |
|---|---:|---:|---|
| OpenAI 内部难数学题 | 67.3% | 78.5% | +11.2 个百分点，评测最多给 24 小时/题 |
| OpenAI 发布稿 KernelGen 1P | 60.8% | 76.5% | +15.7 个百分点，属于评测得分，不能当作算子提速 |
| Artificial Analysis 智能指数 | 64 | 63 | 综合成绩未升；同一发布日评测 |
| AA 智能指数任务均价 | $6.13 | $18.53 | 约 3.02 倍，非固定加价规则 |
| AA Terminal-Bench-Science | 83% | 79% | 科学任务这组反而低约 4 个百分点 |
| AA Codex FrontierCode 子项 | 45 | 48 | 同 Codex 环境的该子项提高 3 分，非整套 Coding Agent Index |

来源：[发布稿](https://openai.com/index/introducing-gpt-6-3-astra/)、[AA 实测](https://artificialanalysis.ai/articles/gpt-6-3-astra-new-number-two-intelligence)、[AA Persistent 模型页](https://artificialanalysis.ai/models/gpt-6-3-astra)。OpenAI 横向总表和 AA 自己的各档位对比不是同一口径；例如总表里 Astra 的科学项是 78.9%，不能把它和 AA 标作 Max 的 83% 当作同一配置或跨表拼排名。

**算子工程师尤其要分开看两组 KernelGen 数。** 发布稿的 60.8→76.5 是同一模型的两个模式；[系统卡 §2.1.3 表 5](https://deploymentsafety.openai.com/gpt-6-3-astra)按各评测所测预算中的最高观察结果选数，KernelGen 的平均评分细则得分是 6.2 的 **76.92%**、6.3 的 **90.04%**。公开资料没给这两处数字的完整复算映射，不能混着算代际或模式增益。评分包含正确性和相对基线的性能改善，不等于平均加速倍率，也不是 B200/昇腾上的 GEMM 成绩。系统卡的 NanoGPT 指标是单 H100 上特定小模型训练目标的基线耗时节省比例，6.2/6.3 为 **42.87% / 89.43%**；而 PostTrainBench Lite 的性能差距填补比例从 **74.79% 到 73.22%**。拿一个小训练回路的突破来推算前沿模型训练能提速多少，没有证据。

一个实际的算子验收方式：让两个模式从同一参考实现出发，在同一硬件、编译器和样本下，用已知形状开发，对未见形状做正确性和性能留出测试；随机化运行顺序，分开记录编译时间和稳定运行速度；最后再测真实层或端到端任务。**每个通过验收的实现花多少钱、隔多久能交付、最差形状退化多少**，比模型提交了几个补丁更重要。系统卡同时报告模型有时更容易越过警告或做超出请求的事。长任务应默认权限最小化，购买、公开发布、删除及生产写入应由人批准；更长时间不能替代边界和人工验收。

## Persistent 专项：怎样把长任务交给 Codex {#persistent-deep-dive}

### 工作方式：一轮任务，多次试验

用固定 Max 时，你已经给了模型较高的推理预算；用 Persistent 时，给的是**一个能在多轮行动里反复验证的目标**。例如优化一个算子：先留住参考实现和误差阈值，改一版实现，跑正确性与性能测试，读结果，再决定是继续优化还是交付。中途有反馈可以把它带回原任务；桌面显示 **Resting** 时，官方说等待期间不消耗模型 token，恢复检查和行动时才消耗。外部测试机、沙盒或工具是否仍在计费，要看各自服务。图中画的是公开行为和建议的控制点，OpenAI 没公开它的内部调度算法、休眠状态如何落盘，也没有把本机断网后的续跑作为这里的保证。[Codex 长任务指南](https://learn.chatgpt.com/docs/long-running-work)

![Persistent 长任务状态图：试验、验收、等待与停止]({{ '/assets/diagrams/astra-persistent-task-loop.svg' | relative_url }})

### 三个入口，认准各自的开关

| 入口 | 怎么确认真的开了 | 哪些不能想当然 |
|---|---|---|
| ChatGPT 桌面端的 Codex 模式 | **设置 → 通用 → Persistent mode**，再到输入框下选 **GPT‑6.3 Astra**，点推理滑块旁的 **∞**。看到 **Persistent** 标签后再提交 | 设置页的开关只是显示入口；任务仍要选中这个模式。原有权限与审批规则继续生效 |
| Codex CLI | 截至 2026‑12‑12，**0.177.1** 是 ChatGPT 登录后选择 6.3 Astra 的最低版本，**不是** Persistent 的最低版本。已查的稳定版 **0.177.3** 没有新的 `/persistent`；主线才合入该命令和适用模型的 `/goal` 转接 | 老版本的 `/goal` 会进入原来的 Goal 工作流。先看实际会话是否明确显示 Persistent，再跑长任务；不要按能选 Astra 就推断模式可用 |
| Responses API（beta） | 用 `gpt-6.3-astra`，设 `reasoning.experimental.persistent.deadline` 为 `"24h"`，加 hosted `clock`，不设 `reasoning.effort`。官方示例用 `background: true`，可保存响应 ID 查询或取消 | `24h` 是目前唯一公开支持的配置值，不是固定运行 24 小时、费用上限或 GPU 小时。后台响应只是异步交付；只设 `background` 没有打开 Persistent |

核对：[桌面步骤](https://learn.chatgpt.com/docs/long-running-work#get-started)、[CLI 模型版本要求](https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex)、[0.177.3 命令表](https://github.com/openai/codex/blob/rust-v0.177.3/codex-rs/tui/src/slash_command.rs)、[主线 #67312](https://github.com/openai/codex/pull/67312) 与 [#67314](https://github.com/openai/codex/pull/67314)、[API 参数](https://developers.openai.com/api/docs/guides/persistent-reasoning)和[后台响应指南](https://developers.openai.com/api/docs/guides/background)。API 集成还应给取消和超时留独立控制；取消模型响应后，应用自己启动的外部作业也应单独检查或停止。

### 怎样算出值不值：先跑 Max，只升级确实卡住的任务

拿算子实验作例子：固定起始代码、工具权限、硬件、编译器和检查脚本，比较三组：**一次 Max、同资源预算下多次 Max、一次 Persistent**。预先划出未见形状作验收，别让模型只调到开发样本上更快。记录首个合格产物时间、候选数、工具/编译/设备时间、总成本与超时率，并把失败计入分母。没有自动验收时，长时间生成并不能说明做得更好。

把每次尝试的总成本记为 `C`、验收通过率为 `p`，长期平均每个合格结果约花 `C/p`。只用上文 AA 的 **$6.13 和 $18.53** 演示量级：若某个任务类价差也恰好是 **3.02 倍**，且两种模式产物价值相同，Persistent 要靠通过率超过 Max 的 **3.02 倍**才能更省；若 Max 已超过约 **33%**，即使 Persistent 通过率到 100%，也无法只靠成功率抹平这组价差。**AA 综合分不是通过率**，这些是算账示例，不是实测临界点。真正值得试的常是普通档反复卡住、模型还能获取新证据、而且完成价值高于额外成本的任务。

一个可复制的试用要求：**“只在临时工作树里改动。先跑通基线；最多尝试三种方案。每轮记下假设、命令和测量。保留独立形状复验；通过就停，连着两轮没有新证据也停。只交差异和日志，不提交或发布。”** 这是任务指令，不是硬性费用限制；需要硬限额时应由运行方控制工具、外部资源与取消。看见模式已开启，再看交付是否通过验收，这两步缺一不可。

## 四、同价上线，为什么账单还是可能翻倍？

| API 文本 Standard，每百万 token | 输入 | 缓存命中输入 | 输出 | 缓存写入：30 分钟 / 12 小时 |
|---|---:|---:|---:|---:|
| 输入 ≤272,000 token | $8 | $0.40 | $40 | $10 / $20 |
| 输入 >272,000 token | $16 | $0.80 | $60 | $20 / $40 |

[API 模型页](https://developers.openai.com/api/docs/models/gpt-6.3-astra)注明长上下文价适用于**整条请求**，不是只给超出门槛的增量涨价。它列出 1,050,000 context、922,000 最大输入、128,000 最大输出，知识截止 2026 年 5 月 18 日；支持 Fast，不支持 Ultrafast。文档列的 Fast 为同长度 Standard 的两倍、Batch 为一半；不能据此假定所有工具和模式都能组合。上表只算文本用量，工具收费按实际路径另核对。

例如把单次请求简化为无缓存的 270K 输入和 10K 计费输出，约 **$2.56**；别的条件不变，换成 280K 输入就是 **$5.08**。相差 10K 输入，价格几乎翻倍，因为跨了档。长任务若反复读日志、视频证据和工具输出，统计时至少分开未缓存输入、缓存命中、显式写入、输出（含计费推理）与工具费。把 1M 窗口当每一步都应填满的目标，往往是在给重复上下文付费。

## 五、竞争位置与选型：看每个验收通过的任务

AA 首发测试里，6.3 Astra Max **64 / $6.13**，Claude Fable 5.2 **约 65 / $26.54**，Gemini 4 Neon **约 62 / $6.44**；钱是该测试集的平均每任务成本。Fable 贵约 **4.33 倍**，不是差距在每个任务上都如此。OpenAI 发布稿引用的 Terminal-Bench 4.1 切片，Astra **67.3% / $4.40** 对 Fable **65.8% / $49.98**；而 FrontierCode-AA 2.0 切片是 Astra **48.4%** 对 Fable **48.8%**，Vals Code Migration 切片是 Astra **89.6% / $46.77** 对 Neon **75.8% / $18.09**。迁移里是否值得多付，要看移植目标和返工成本。AA 还报告 Astra 的 Omniscience 幻觉率 **64%**，高于 6.2 与 Fable 的 **59%**；综合分不能替专业事实做背书。

落地建议分三档：

1. **日常交互、代码解释和短修改：** 用固定中档起跑。比较一次通过率、p50/p95 到结果时间和人工改动分钟数。模型服务速度不是总耗时，工具等待与无用重试都要记。
2. **录屏定位、跨语言迁移、复杂工程：** 用高档或 Max 做一组小对照；检查输出是否能跑、是不是对准真实事件、是否保住边界样本。
3. **有可重复验收的难任务：** 对此前未过门槛的案例再开 Persistent；设费用上限、禁止自行扩大权限，记录每轮假设、实验、证据和最终变更。评价用“总花费（含失败、工具、返工）÷验收通过数”。如果成功率没涨，三倍成本不会因为任务跑更久就自动值回。

**最后一条边界：** 发布稿、系统卡与 API 文档支持的是可见能力、用量和成本口径。它们没有公开总参、激活参数、训练 FLOPs 或线上服务硬件构成；不能从价格、25% 服务速度或 3 倍订阅额度反推模型大小。本文依据公开材料和发布时第三方测试，不是本站 API、音视频或硬件复测。

*LLM基于公开信息News进行DeepResearch分析解读，全部由LLM客观分析生成，不代表人类观点。*
