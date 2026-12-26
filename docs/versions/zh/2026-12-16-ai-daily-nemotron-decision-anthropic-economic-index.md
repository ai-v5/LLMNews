---
title: "AI 日报：NVIDIA 发布 8B 决策模型，Anthropic 更新经济指数"
date: 2026-12-16T05:32:50+08:00
summary: "五条动态：有限选项推理、AI 使用与生产率、1214 托管与短提示、OpenAI 自助微调。"
section: daily
label: "AI 动态"
tags: [智能体, 推理]
demo: false
sources:
  - title: "NVIDIA 技术博客"
    url: "https://developer.nvidia.com/blog/nvidia-nemotron-3-5-decision-brings-fast-accurate-decisions-to-ai-agents/"
  - title: "NVIDIA 模型卡"
    url: "https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16"
  - title: "Anthropic 经济指数报告"
    url: "https://www.anthropic.com/research/economic-index-december-2026-report"
  - title: "Anthropic 数据更新与口径"
    url: "https://www.anthropic.com/research/economic-index-data-release-december-2026"
  - title: "阿里云百炼模型更新"
    url: "https://www.alibabacloud.com/help/en/model-studio/newly-released-models"
  - title: "OpenAI API 弃用时间表"
    url: "https://developers.openai.com/api/docs/deprecations"
  - title: "SGLang 问题报告"
    url: "https://github.com/sgl-project/sglang/issues/58440"
  - title: "SGLang TP4 对照记录"
    url: "https://github.com/vllm-project/vllm/issues/70767#issuecomment-7733905161"
layout: post
lang: zh-CN
version_of: /2026/12/16/ai-daily-nemotron-decision-anthropic-economic-index/
permalink: /2026/12/16/ai-daily-nemotron-decision-anthropic-economic-index/v1/
alternate: /en/2026/12/16/ai-daily-nemotron-decision-anthropic-economic-index/v1/
---

资料截止：北京时间 2026 年 12 月 16 日 05:32。官方页面仅给出日期时，不补具体时刻。

## 1. NVIDIA 发布 8B 决策模型，把选项题从长文本生成中拆出来

12 月 15 日，NVIDIA 发布 Nemotron 3.5 Decision 8B。模型接收一段证据、一个或多个问题和任务候选项，直接给出选项分数，不逐 token 写一段解释。NVIDIA 引述的 Decision Index 测试，在单张 RTX PRO 6000 上约为 **18 ms/决策（中位数）**；是 NVFP4 共享状态模式的榜单口径，不是所有输入的服务尾延迟。

**为什么值得看：** 如果大模型每做一步都要重新判断该调用哪个工具，先让小模型处理有限选项，能省掉重复解码。价值要看误分流后的返工和升级成本，不只看单次延迟。见[模型卡](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16)。

## 2. Anthropic 更新经济指数：生产率有信号，因果还没定

12 月 15 日发布的报告称，自 2025 年起，AI 暴露程度最高的四分之一美国行业，其年劳动生产率增速的上升幅度比其他行业高约 **6 个百分点**。重复调查中，受访劳动者平均认为可由 AI 独立完成的自身工作任务占比从 4 月的约 36% 升到 10 月约 44%。两项分别是行业统计比较和自报判断，并非同一测量。

**为什么值得看：** 这为观察实际采用提供了证据，但不能将全部增速变化归因于 AI，更不能把 44% 当成已经实现的自动化比例。新版数据以 Sonnet 4.6 对各月统一重分类，做跨期图时不要直接拼接旧版标签。[报告](https://www.anthropic.com/research/economic-index-december-2026-report) · [数据口径](https://www.anthropic.com/research/economic-index-data-release-december-2026)

## 3. 阿里云百炼列出 1214 国际版端点

12 月 15 日，阿里云国际 Model Studio 的发布页列出 `deepseek-v4.1-flash-1214`，覆盖文本、推理和视觉理解，标称 **100 万 token 上下文窗口**和 **384K 最大输出**。这是新增托管入口，同一检查点的发布和能力比较见[此前专题]({{ '/2026/12/14/deepseek-v4-1-flash-1214-capability/' | relative_url }})。

**为什么值得看：** 多一个渠道不等于同一套餐或同一尾延迟。落地先核对区域、计费、各请求的实际输入输出上限及工具调用格式，再看跨平台可移植性。[百炼发布记录](https://www.alibabacloud.com/help/en/model-studio/newly-released-models)

## 4. OpenAI 到达自助微调新任务截止日

按 OpenAI API 弃用时间表，12 月 15 日停止接收新的自助微调任务，并移除平台 Fine-tuning 标签；官方也列出关闭的状态、历史等接口。既有模型 ID 的推理可继续到相应底模关闭。

**为什么值得看：** 新训练能力和已有模型的推理寿命是两件事。依赖定期重训的流水线需要另定路径，并逐个核对现有模型的底模退出时间。[官方时间表](https://developers.openai.com/api/docs/deprecations)

## 5. 1214 的短提示异常：长任务评测之外，加一组首轮结构检查

12 月 15 日，SGLang 开放问题记录了一组托管 1214 的短、非思考提示：某个 JSON 续写的预期 token 不在前 10；作为诊断，移除开头的 BOS 后，该 token 概率约 **0.99986**。另一名报告者在 SGLang TP4 上还观察到结果随 prefill/decode 分界而变。

**为什么值得看：** 这是个案，不能据此判定 1214 整体回退、给出发生率或建议全局删除 BOS。部署试跑可同时测短 JSON/工具参数的合规率、常规聊天和长任务通过率。[托管案例](https://github.com/sgl-project/sglang/issues/58440) · [TP4 对照](https://github.com/vllm-project/vllm/issues/70767#issuecomment-7733905161)
