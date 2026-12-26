---
title: "每日AI新闻｜决策模型、Qwen 预览与细胞级基因预测"
date: 2026-11-12T05:39:00+08:00
summary: "Gemini 推出封闭选项决策 API，Qwen4-Max 开启限时预览，AlphaGenome 2 开放研究 API；另看 DeepL 新语音模型和 vLLM Ascend 融合 PR 进展。"
last_modified_at: "2026-12-22"
section: daily
label: "每日AI新闻"
tags: [模型, 智能体, 科研, 语音, 推理系统, 开源]
demo: false
sources:
  - title: "Google：Gemini Decisions API"
    url: "https://blog.google/innovation-and-ai/technology/developers-tools/gemini-decisions-api/"
  - title: "阿里云：Qwen4-Max-Preview"
    url: "https://help.aliyun.com/zh/model-studio/qwen4-max-preview"
  - title: "DeepMind：AlphaGenome 2"
    url: "https://deepmind.google/blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/"
  - title: "DeepL：Aure"
    url: "https://www.prnewswire.com/news-releases/deepl-unveils-aure-its-most-lifelike-voice-ai-translation-model-yet-302935694.html"
  - title: "vLLM Ascend PR #20291"
    url: "https://github.com/vllm-project/vllm-ascend/pull/20291"
---

本期覆盖北京时间 2026 年 11 月 11 日 05:39 至 11 月 12 日 05:39。我们扫过模型、智能体、芯片系统、开源和产业应用，只收五条在窗口内有明确发布、开放或实质更新记录的动态。

## 1. Gemini Decisions API：直接对预设选项打分

[Google 推出 Gemini Decisions API](https://blog.google/innovation-and-ai/technology/developers-tools/gemini-decisions-api/)，底层模型是 `gemini-decision-1`；[Google 官方 RSS](https://blog.google/rss/) 中对应公告的 `pubDate` 为 11 月 11 日 18:00 UTC（北京时间 11 月 12 日 02:00）。它专门处理工具选择、模型路由、规则检查这类有边界的决策：对共享的文本、图像、音频、视频或 PDF 输入，一次最多提交 1,000 个独立问题，返回候选项概率与置信度，题型支持是非、选择和有序评分。

价格是每百万输入 token 0.10 美元，输出 token 免费。由于每道题的指令和选项都会计入输入，多题批处理时的成本大头取决于提示和选项写得多长。

把“从已知选项里选一个”从长文本生成里拆出来，智能体路由能清爽不少。落地时我会拿本地任务先校准置信度阈值，再给低置信度场景留好人工复核。官方延迟数据对应的是特定上下文长度和测试条件，实际业务如果输入偏长或题量较大，建议按真实负载先测一轮。

## 2. Qwen4-Max 开启限时预览，11 月 25 日下线

[阿里云官方文档](https://help.aliyun.com/zh/model-studio/qwen4-max-preview)公布了 `qwen4-max-preview` 的预览安排：北京时间 11 月 11 日 10:00 开放，11 月 25 日 24:00 结束。这里记的是窗口内开放访问的时间，不同于页面更新时间或型号首次被提及的时间。模型支持文本、图像和视频输入，具备工具调用与联网搜索能力。预览期间不做变更，到期下线；计费仅走 Token Plan，没有按量付费。

目前开放的是托管服务预览，模型权重未开源，适合做受控评估。如果打算接入生产，得提前备好 11 月 25 日下线后的替换路径。迁移接口时还要盯紧一个细节：OpenAI Chat Completions 兼容接口里的 `max_tokens` 与 `max_completion_tokens` 等价，约束的是思考与最终回答的 token 总量。照搬旧参数的话，最终可见回答很容易被思考过程挤短，建议按两者之和重设预算。

## 3. AlphaGenome 2：按细胞类型和状态预测 DNA 变异

[DeepMind 公告](https://deepmind.google/blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/)发布了 AlphaGenome 2，原网页的 `article:published_time` 与 `datePublished` 均为 11 月 11 日 15:00 UTC（北京时间 23:00），页面随后有修改。模型把 DNA 序列与目标细胞类型或状态一起作为条件，预测变异对相应生物学活动的影响。

目前开放的是研究 API：非商业研究已经可用，商业研究处于私有预览，模型权重尚未开放。产品也还未经过临床与诊断的验证或审批。把细胞状态纳入条件有助于研究者提出更具体的实验假设，但致病因果关系还得靠后续实验确认，现阶段也用不到个人基因检测诊断里。

## 4. DeepL 发布 Aure，实时语音翻译强调保留说话表达

DeepL 在[公司新闻稿](https://www.prnewswire.com/news-releases/deepl-unveils-aure-its-most-lifelike-voice-ai-translation-model-yet-302935694.html)里推出 Aure 语音 AI 模型，发布稿标注时间为 11 月 11 日 03:00 ET（08:00 UTC，北京时间 16:00）。它的重点是在实时翻译里保留说话者随对话变化的表达特征，而不止于声音身份。[DeepL 原始公告](https://www.deepl.com/en/press-release/aure-voice-ai-model)称该模型自动应用于 DeepL Voice 会议、面对面对话及 Voice API，首批支持英、德、西、法、意、日、葡、韩八种语言，暂不含中文。

语气和表达确实影响跨语言沟通体验，但听起来自然和语义准确是两回事，重要场合还是建议核对译文和核心数字。新闻稿里的质量评价属于厂商陈述；另外原页面直抓未成功，这一条核对的是官方公告与公司发行稿的公开搜索正文。

## 5. vLLM Ascend PR #20291 补充测试反馈，CI 门禁仍卡在标签

[vLLM Ascend PR #20291](https://github.com/vllm-project/vllm-ascend/pull/20291) 做的是 DSA V4.1 元数据处理融合，内核重写本身早于本期窗口，窗口内的进展集中在测试反馈和审阅。作者在 11 月 11 日 01:49:23 UTC（北京时间 09:49:23）发出[新评论](https://github.com/vllm-project/vllm-ascend/pull/20291#issuecomment-6784605293)，补充了 A2/A3 正确性与算子性能结果。PR 目前仍开放、未合并，最新提交为 `9e75feb195a5c2e8691cb3674c9b09e31c6006ed`，已获得明确绑定该提交的[审阅批准](https://github.com/vllm-project/vllm-ascend/pull/20291#pullrequestreview-5852993099)。

按公开[事件时间线](https://api.github.com/repos/vllm-project/vllm-ascend/issues/20291/timeline?per_page=100)，这条测试评论发完之后，02:20:45 和 02:50:55 UTC 又发生了两次强制推送。评论里的结果没有绑定候选提交，覆盖的是推送前的旧代码；同样，[此前关于 A3 回退与整数精度问题的报告](https://github.com/vllm-project/vllm-ascend/pull/20291#issuecomment-6674437488)明确针对的是旧提交 `5474d7a`。

就最新提交来看，目前跑通的只有 CPU 检查，必需的精度/NPU CI 尚未启动——[CI 门禁因缺少测试启用标签而失败](https://github.com/vllm-project/vllm-ascend/actions/runs/42948787492/job/130294950097)。性能数据也要拆开看：作者新贴的是 eager 模式算子计时，此前数据走的是图回放路径，两者测试边界不同，也还停留在算子层面。想判断这次融合能带来多少实际收益，我会等测试启用标签补上，再看最新提交的 NPU 精度结果和完整模型服务吞吐。
