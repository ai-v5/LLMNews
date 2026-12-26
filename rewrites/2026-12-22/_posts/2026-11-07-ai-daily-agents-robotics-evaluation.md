---
title: "AI 日报｜11 月 7 日：长程智能体、机器人开源与评测维护"
date: 2026-11-07T05:38:15+08:00
summary: "Anthropic 公布 EVE 长程智能体实验，Ai2 开放 ToyBlocks；NVIDIA 详解 Reshard 权重同步，Terminal-Bench 论文拆解基准维护，Open ASR 补齐口音评测，OpenAI 联手 Hacktron 测试服务连接边界。"
last_modified_at: "2026-12-22"
section: daily
label: "AI 日报"
tags: [智能体, 机器人, 开源, 强化学习, 评测, 安全]
demo: false
sources:
  - title: "Anthropic：Project EVE"
    url: "https://www.anthropic.com/research/project-eve-claude-plays-mmorpgs"
  - title: "Ai2：ToyBlocks 发布文章"
    url: "https://huggingface.co/blog/allenai/toyblocks"
  - title: "Ai2：ToyBlocks 代码"
    url: "https://github.com/allenai/ToyBlocks"
  - title: "NVIDIA：Reshard 权重同步技术文章"
    url: "https://developer.nvidia.com/blog/accelerating-reinforcement-learning-weight-refit-with-the-reshard-collective/"
  - title: "NeMo RL：Reshard 集成记录"
    url: "https://github.com/NVIDIA-NeMo/RL/pull/2971"
  - title: "Benchmarks as Software：Terminal-Bench 论文 v1"
    url: "https://arxiv.org/abs/2611.08417v1"
  - title: "Terminal-Bench 2.1 修订讨论"
    url: "https://github.com/harbor-framework/terminal-bench-2/pull/53"
  - title: "Hugging Face：Open ASR Leaderboard 新增口音"
    url: "https://huggingface.co/blog/open-asr-leaderboard-liva"
  - title: "OpenAI：与 Hacktron 合作"
    url: "https://openai.com/index/partnering-with-hacktron/"
---

截至北京时间 11 月 7 日 05:38:15（UTC 11 月 6 日 21:38:15），检索窗口为此前 24 小时（UTC 11 月 5 日 21:38:15 至 11 月 6 日 21:38:15）。文中区分文章公开、论文公告与代码发布，仅标注日期的来源直接按日期列出。

本期六条动态围绕长程任务、机器人学习与评测工程展开：智能体能不能持续干活，失败能不能拆开定位，系统开销和安全边界又该怎么测。

## 1. Anthropic 公布 Project EVE：在复杂游戏里检验长程智能体

Anthropic 公开了一项 4 至 7 月开展的研究：让 Claude 在回放历史订单的 EVE Online 模拟市场里交易，并在开发中的在线游戏 EVE Frontier 中组成四人小队。结果很直接——较新模型在模拟盘里赚得更多，工具与运行框架也明显左右着任务完成度。

相比单轮问答，这类环境把资源管理、长程规划和队友协作绑在了一起，更接近持续工作的真实阻力。对做智能体评测的团队来说，它的价值在于提供了一套长程测试环境和行为观察方法。

读结果时要结合实验条件：EVE Online 交易跑在历史订单模拟器里，盘面按回放推进，不会对智能体下单产生反馈，收益只反映模拟环境内的表现。EVE Frontier 那边，四人小队距熟练人类玩家还有差距，当前运行框架也主要在开发阶段见过的情境下稳定。

研究公开于 11 月 6 日，官方仅标注日期，未附时刻与时区。见 [Anthropic 原文](https://www.anthropic.com/research/project-eve-claude-plays-mmorpgs)。

## 2. Ai2 开放 ToyBlocks：把机器人失败拆开定位

Ai2 发布了 FoundationWorlds 框架的首个环境 ToyBlocks，场景围绕桌面机械臂与积木，一次性开放仿真资产、任务与示范生成器、训练和评估代码，以及模型与数据。首批附带 85,336 条长程示范，每条包含约 6–12 个技能片段，足够直接用于长序列的阶段级拆解和调试。

它最实用的地方在于可控性：任务、物体布局与训练分布都能自主设定，高层规划和低层动作执行也能分开体检。对机器人团队而言，这比只看一段成功演示更有用——能更快定位失败卡在哪一层，也更容易判断下一批该补什么数据。

当前 ToyBlocks 是受控的积木桌面环境；其中 Molmo 2–ManiFlow 的长程评估跑在最基础配置下，积木字母正立且可见。完整集成的强化学习训练仍在后续计划中。

发布时间为 11 月 6 日 14:00:48 UTC（北京时间 22:00:48），取自发布页结构化元数据。见 [Ai2 发布文章](https://huggingface.co/blog/allenai/toyblocks)、[代码](https://github.com/allenai/ToyBlocks)与[数据](https://huggingface.co/datasets/allenai/toyblocks-data)。

## 3. NVIDIA 详解 Reshard：砍掉 RL 权重同步里的冗余搬运

NVIDIA 发文解释 Reshard 如何把训练 GPU 上的权重分片直接转成推理 GPU 所需的布局，省掉“先汇集完整权重、再广播”那轮冗余传输。NeMo RL 走的是混合路径：主要前馈投影权重交给 Reshard，其余较小权重沿用原有方式。

RL 后训练每一轮都要把新权重送给生成端；模型越大、训推布局差异越大，通信就越容易成瓶颈。在所列 DGX H100、GB200 配置下，NVIDIA 报告了 2.7–5.7 倍权重同步加速；以 H100 上的 DeepSeek v3 671B 为例，同步耗时从 14.9 秒压到 2.6 秒，单次同步省下 12.3 秒，多轮迭代下来节省很直接。

这组数据测的是权重同步阶段本身。对应的 NeMo RL 集成 PR 已于 7 月 29 日合入，这次公开的是配套技术文章。

发布时间为 11 月 6 日 18:03:26 UTC（北京时间 11 月 7 日 02:03:26），取自页面元数据。见 [NVIDIA 原文与测试表](https://developer.nvidia.com/blog/accelerating-reinforcement-learning-weight-refit-with-the-reshard-collective/)与[集成历史](https://github.com/NVIDIA-NeMo/RL/pull/2971)。

## 4. Terminal-Bench 新论文：把基准当软件持续维护

《Benchmarks as Software》拆解了 Terminal-Bench 的维护难题：旧评分器会误拒合法解法，依赖和运行环境也在不断漂移。论文报告约三成任务存在需修订的问题；修完之后，部分配置得分涨超 10 个百分点，名次最多移动三位，但整体排序仍高度相关。

这个组合很符合工程现实：大盘名次稳，相邻配置之间换位照样会发生。论文还显示，拉长允许执行时间会显著改写部分框架之间的差距。模型、工具框架、任务环境和时间预算共同决定得分——做选型时，我会把基准版本号和时间预算直接绑在分数旁边看。

这篇是新公开的预印本，而 Terminal-Bench 2.1 的修订讨论早在 3 月就已公开。

论文列入 arXiv 11 月 6 日新公告，v1 提交记录为 11 月 5 日 18:18:39 UTC，这里以公告日期为准。见 [论文 v1](https://arxiv.org/abs/2611.08417v1)、[公告列表](https://arxiv.org/list/cs.AI/recent)与[既有修订讨论](https://github.com/harbor-framework/terminal-bench-2/pull/53)。

## 5. Open ASR Leaderboard 新增埃及、尼日利亚英语口音评测

Hugging Face 与 Liva AI 为 Open ASR Leaderboard 加入了两组非公开自然对话语音：约 1.34 小时埃及口音英语和 1.55 小时尼日利亚口音英语。榜单同步增加了美国与非美国等口音分组展示。

虽然体量在几小时自然对话级别，但它能把总平均识别率掩盖的口音短板露出来；私密保留集也能压低针对公开样本优化带来的水分。做多地区语音应用时，建议直接盯口音分组得分选型。

这次扩充聚焦英语口音覆盖，阿拉伯语和尼日利亚本地语种模型不在本次范围。

官方文章标注 11 月 6 日，结构化时间戳落在当日零点附近，按日期计。见 [Hugging Face 原文与数据说明](https://huggingface.co/blog/open-asr-leaderboard-liva)。

## 6. OpenAI 牵手 Hacktron：盯紧系统连接处的安全边界

OpenAI 宣布与 Hacktron 合作，双方划定高优先级测试领域，重点排查 OpenAI 系统与第三方服务交互时的漏洞，并通过 Daybreak Red 扩大 Hacktron 对前沿模型的访问。

智能体接上应用、云基础设施和身份系统后，安全问题会出现在系统接缝处，单看模型回答已经不够。把外部安全研究者拉进来测连接边界，是个务实的防御安排。

公告目前披露的是合作范围与模型访问权限，后续新发现漏洞、修复数量和效果指标尚待公布；提高漏洞奖金以及与 Cathedral 开展安全冲刺已于 11 月 2 日发布。

官方标注 11 月 6 日，未附时刻与时区。见 [OpenAI 公告](https://openai.com/index/partnering-with-hacktron/)。

## 今日观察

AI 从回答问题迈向持续行动后，评测对象自然扩到了整个系统。游戏实验要放回回放盘面里看，通信加速要折进同步阶段占总耗时的比例里算，基准分数要贴着任务版本和时间预算一起读。下一步真正值钱的工程动作，是把行为、环境、成本和失败条件打包记在同一份记录里。
