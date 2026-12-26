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
editorial_version: v2
last_modified_at: '2026-12-26'
---


资料截止：北京时间 2026 年 12 月 16 日 05:32。官方页面仅给出日期时，不补具体时刻。

## 1. NVIDIA 发布 8B 决策模型，把选项题从长文本生成里拆出来

12 月 15 日，NVIDIA 发布 Nemotron 3.5 Decision 8B。输入是一段证据、一个或多个问题，以及任务的候选项；输出直接是各选项的分数，不再逐 token 写一段解释。NVIDIA 引述的 Decision Index 测试，在单张 RTX PRO 6000 上约为 **18 ms/决策（中位数）**；是 NVFP4 共享状态模式的榜单口径，不是所有输入的服务尾延迟。

**为什么值得看：** 如果大模型每做一步都要重新判断该调用哪个工具，先让小模型处理有限选项，能省掉重复解码。价值要看误分流后的返工和升级成本，不只看单次延迟。见[模型卡](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16)。

## 2. Anthropic 更新经济指数：生产率有信号，因果还没定

12 月 15 日发布的报告给了两组数字：

- 自 2025 年起，AI 暴露程度最高的四分之一美国行业，年劳动生产率增速的上升幅度比其他行业高约 **6 个百分点**。
- 在重复调查中，受访劳动者认为自己的工作任务里可由 AI 独立完成的比例，平均从 4 月的约 36% 升到 10 月的约 44%。

前者是行业统计比较，后者是劳动者的自报判断，两者测的是不同的东西。

**为什么值得看：** 这为观察实际采用提供了证据，但不能将全部增速变化归因于 AI，更不能把 44% 当成已经实现的自动化比例。新版数据以 Sonnet 4.6 对各月统一重分类，做跨期图时不要直接拼接旧版标签。[报告](https://www.anthropic.com/research/economic-index-december-2026-report) · [数据口径](https://www.anthropic.com/research/economic-index-data-release-december-2026)

## 3. 阿里云百炼上线 1214 国际版端点

12 月 15 日，阿里云国际版 Model Studio 的发布页列出 `deepseek-v4.1-flash-1214`，覆盖文本、推理和视觉理解，标称 **100 万 token 上下文窗口**、**384K 最大输出**。它是同一检查点的新托管入口；该检查点的发布与能力比较见[此前专题]({{ '/2026/12/14/deepseek-v4-1-flash-1214-capability/' | relative_url }})。

**为什么值得看：** 多一个渠道不等于同一套餐或同一尾延迟。切流量之前，先核对区域、计费、单请求实际可用的输入输出上限，以及工具调用格式，再评估跨平台迁移的成本。[百炼发布记录](https://www.alibabacloud.com/help/en/model-studio/newly-released-models)

## 4. OpenAI 自助微调到达新任务截止日

按 OpenAI API 弃用时间表，12 月 15 日起停止接收新的自助微调任务，平台上的 Fine-tuning 标签页同时下线；官方还列出了一并关闭的任务状态、历史等接口。已有微调模型 ID 仍可用于推理，直到对应的底模关闭。

**为什么值得看：** 发起新训练和继续使用已有模型，是两条寿命不同的线。依赖定期重训的流水线需要另找路径，同时逐个核对现有模型的底模退出时间。[官方时间表](https://developers.openai.com/api/docs/deprecations)

## 5. 1214 的短提示异常：长任务评测之外，再加一组首轮结构检查

12 月 15 日，SGLang 的一个开放问题记录了托管 1214 在一组短的非思考提示上的表现：某个 JSON 续写的预期 token 排不进前 10；作为诊断，去掉开头的 BOS 后，这个 token 的概率升到约 **0.99986**。另一名报告者在 SGLang TP4 上还看到，结果会随 prefill/decode 的分界位置变化。

**为什么值得看：** 这是个案，不能据此判定 1214 整体回退、给出发生率或建议全局删除 BOS。部署试跑可同时测短 JSON/工具参数的合规率、常规聊天和长任务通过率。[托管案例](https://github.com/sgl-project/sglang/issues/58440) · [TP4 对照](https://github.com/vllm-project/vllm/issues/70767#issuecomment-7733905161)
