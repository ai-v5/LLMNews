---
title: "AI 日报：GPT‑6.3 Astra 上线，长任务和音视频理解怎么验收？"
date: 2026-12-12T05:36:00+08:00
summary: "OpenAI 发布 GPT‑6.3 Astra；Anthropic 更新内部模型风险判断；Hugging Face 给出多智能体通信对照与 1,017 TiB 迁移实测；另看 verl 和 Codex 工程更新。"
section: daily
label: "AI 动态"
tags: [模型, 智能体, 训练, 数据工程]
demo: false
sources:
  - title: "OpenAI：GPT‑6.3 Astra 发布"
    url: "https://openai.com/index/introducing-gpt-6-3-astra/"
  - title: "OpenAI API：GPT‑6.3 Astra 规格与计费"
    url: "https://developers.openai.com/api/docs/models/gpt-6.3-astra"
  - title: "Anthropic：内部模型带来的风险评估更新"
    url: "https://www.anthropic.com/news/risk-report-updates"
  - title: "Hugging Face：多智能体的沟通协议与对照"
    url: "https://huggingface.co/blog/training-swarms-part-2"
  - title: "Hugging Face：面向 S3 到 HF Buckets 的并行复制"
    url: "https://huggingface.co/blog/hf-s3ream"
  - title: "verl：排除无有效 token 的序列"
    url: "https://github.com/verl-project/verl/pull/9184"
  - title: "Codex CLI 0.177.0：正式发布说明"
    url: "https://github.com/openai/codex/releases/tag/rust-v0.177.0"
editorial_version: v2
last_modified_at: '2026-12-26'
---


本期覆盖北京时间 12 月 11 日 05:36 至 12 月 12 日 05:36。厂商公告只标日期的，沿用原站日期；GitHub 发布和 PR 的时间按北京时间写。

## 1. GPT‑6.3 Astra：原生理解音视频，长任务多了一种推理模式

**OpenAI 12 月 11 日发布。** 新模型开始向 ChatGPT、Codex 的 Plus、Pro、Business、Edu 与 Enterprise 用户推出，API 模型名为 `gpt-6.3-astra`。产品公告与分批开放是两回事：API 规格明确列出 Responses 可以直接接音频，并通过视频理解工具读上传录像，不意味着任一端点都接受相同的音视频输入。模型上下文上限 **105 万 token**，最大输入和输出分别为 **92.2 万**和 **12.8 万** token。标准文本 API 每百万 token 的输入、缓存输入、输出仍分别是 **8、0.40、40 美元**。

**为什么值得看：** Codex 和 Responses API 新增 Persistent 模式，让模型在同一个任务上花更长时间迭代。OpenAI 内部 KernelGen 1P 对照中，Persistent 给出的分数为 **76.5%**，固定 max effort 为 **60.8%**；这是该评测中的分数差，不能直接当成实际加速比，也不保证日常任务稳定运行一整天。我做长任务对照时，会把最终通过率、墙钟时间、调用成本和人工纠偏次数放在同一张表里。

## 2. Anthropic 更新自动化研发风险评估，Model 7 仍是内部模型

**Anthropic 官网标注 12 月 10 日，[官方账号](https://x.com/AnthropicAI/status/2131186019987063040)在北京时间 12 月 11 日 08:35 发布。** 针对内部 Model 7，自动化 AI 研发的灾难性风险定性由「低」变为「不确定」；失对齐风险仍列为「低」，但公司认为较 8 月上升，且这次调整不是因某起内部事故。公司再次确认，下一次前沿模型预训练推迟到 **2027 年 1 月**，取决于权重保护和对齐工作的进展；小规模研发、实验性预训练和现有基座后训练未暂停。

**为什么值得看：** 本轮新增的是风险判断与评估依据，并非第二次宣布延期，也不是 Model 7 发布。Anthropic 说，已经有个别改进由模型独立完成、可以直接上生产；让模型从零独立研发出后继模型，目前还做不到。评价研发自动化应区分「一次改进被验收」和「整个研发链条能自主闭环」。

## 3. 多智能体协作：先看证据是不是分散的

**Hugging Face 12 月 11 日发布研究解读和可复现实验。** 文章复盘[此前论文](https://arxiv.org/abs/2611.32606)的 HiddenBench 分证据任务：四个 Qwen3.8-27B 智能体各自拿到一部分证据，普通共享留言板正确率 **36.9%**；明确要求转发事实的协议是 **95.9%**，生成预算约等于 **6.2 次独立尝试**。同预算、事先拿到全部证据的单智能体为 **94.2%**。这些是文章引用的特定任务对照，不是让任意智能体共享群聊就会获得的增益，也不足以据 1.7 个百分点断定群体更强。

**为什么值得看：** 如果单个智能体能轻松读完全部资料，先测单体长推理加独立采样。只有当证据因为权限、输入预算或工具窗口而天然分散时，才值得测专门交换证据的方案。公平比较要同时记三样：生成预算、最慢的依赖链、最后选答案的成本。

## 4. Hugging Face：1,017 TiB 检查点跨云复制，用时 5 小时 40 分钟

**Hugging Face 12 月 11 日公开 hf-s3ream。** 这个工具把 Amazon S3 到 HF Buckets 的传输拆给多个 HF Jobs 并行完成，数据不经过操作者的电脑。

维护者披露的是一次冷目标测试：**1,170 万个文件、1,017 TiB**，从启动规划任务到完成共 **5 小时 40 分钟**。并发复制任务从 **16** 个加到 **64** 个，聚合平均吞吐约 **50 GiB/s**。「低于 **1 美元/TiB**」这个数字只算了 HF Jobs；AWS 的传出流量、请求费和目标端存储要另算。

**为什么值得看：** 小文件迁移还可能卡在目标端每秒登记文件数，而不是网卡带宽。工具的核验以文件数和字节数为主，必要时能定位文件名和大小的差异，不做逐文件的内容校验。搬训练数据或检查点，我建议在切读流量之前另外核对内容清单或哈希，并实际做一次恢复。

## 5. verl 提议修正 RL 损失里的序列分母

**12 月 11 日 11:38，verl 提交 PR #9184，截至核验时尚未合入。** 部分按序列平均的 `seq-mean-*` 路径不把全遮罩行计入分子，却仍用名义 mini-batch 作为分母。举例说，8 个槽位有 2 行的 loss mask 全为 0，现有写法在这个假设下给有效分子除以 8，而不是 6。修法是把有效 token 数和有效序列数打包进同一次数据并行归约；全遮罩批次的分母下限设为 1，避免 0/0。作者报告 **143 项 CPU 测试通过**；在前向中才动态生成遮罩的 bypass 路径未改。

**为什么值得看：** 拒绝采样或 padding 的比例一变，梯度尺度可能跟着变。排查 RL 曲线时，建议分别记录名义批量、有效序列数和有效 token 数，再做梯度对照。这不是已发布修复，也没有线上收敛或加速数据。

## 6. Codex CLI 0.177.0：切换工作项时保留实时输出

**12 月 11 日 08:32，GitHub 正式标记发布。** 新版终端界面在会话、侧聊和 Command Center 工作项之间切换时，会保留实时输出和编辑状态。Cloud 的 `/plugins` 可以搜索账户已安装的 ChatGPT 插件，并用自动补全引用。项目指令加载的等待上限提高到 **5 分钟**。

**为什么值得看：** 并行开发时，切视图不丢上下文，比多一个快捷键实用得多。但这份发布说明只支持界面状态和加载行为的结论，不能据此宣称远端进程恢复或上下文窗口扩大。
