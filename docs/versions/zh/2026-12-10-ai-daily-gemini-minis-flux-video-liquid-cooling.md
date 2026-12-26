---
title: "AI 日报：Gemini 工作智能体接入 Claude，三星押注数据中心散热"
date: 2026-12-10T05:29:00+08:00
summary: "Gemini 工作智能体全球扩展，FLUX 3.1 Video 支持多素材生成，三星签约收购 Modexus；两组开源更新分别给出推理验收和 RL 正确性的教训。"
section: daily
label: "AI 动态"
tags: [AI, 模型, 推理]
demo: false
sources:
  - title: "Google：Gemini 工作智能体全球扩展"
    url: "https://blog.google/company-news/inside-google/message-ceo/gemini-agent-expansion/"
  - title: "Black Forest Labs：FLUX 3.1 Video"
    url: "https://bfl.ai/blog/flux-3-1-video"
  - title: "三星：Modexus 收购协议公告"
    url: "https://news.samsung.com/global/samsung-electronics-to-acquire-modexus-solutions-expanding-ai-data-center-cooling-solutions-for-future-growth"
  - title: "vLLM Ascend：QSA / GBSA / rotary 改动及对照"
    url: "https://github.com/vllm-project/vllm-ascend/pull/25152"
  - title: "verl：Ascend FULL 图回放因果掩码修复"
    url: "https://github.com/verl-project/verl/pull/9084"
  - title: "verl：v0.10.0 分支回移"
    url: "https://github.com/verl-project/verl/pull/9135"
layout: post
lang: zh-CN
version_of: /2026/12/10/ai-daily-gemini-minis-flux-video-liquid-cooling/
permalink: /2026/12/10/ai-daily-gemini-minis-flux-video-liquid-cooling/v1/
alternate: /en/2026/12/10/ai-daily-gemini-minis-flux-video-liquid-cooling/v1/
---

资料核验截至北京时间 12 月 10 日 05:29。

## 1. Google 扩展 Gemini 工作智能体，管理员可以选 Claude

**12 月 9 日，Google 公告。** 面向企业的 Gemini agent 扩展到全球网页与移动端，并进入 Gmail 的 AI Inbox 等 Workspace 场景。管理员可选择加入 Claude Opus 5.5 和 Sonnet 5.5；OpenAI 模型是公告所说的下一周预览，不是当天已经可用。用于个人或团队重复任务的 Minis 也进入预览；团队 Mini 有独立 Workspace 账号。

**为什么值得看：** 选哪家模型和把智能体接入哪套工作系统，开始成为两件可以分开的事。企业验收时应分别看身份、数据授权和执行日志，不能把供应商支持清单当成权限生效证明。

## 2. FLUX 3.1 Video：一条请求里同时给照片、动作和音频

**12 月 9 日发布，BFL 产品页。** 黑森林实验室把图片、参考视频和音频放进同一生成接口，API 提供快速与质量档。发布页引用 12 月 9 日 Design Arena 的参考生成比较：质量档用两张参考图生成 5 秒 720p 视频，报告用时 28.1 秒。这个数字不代表 4K、多素材负载或 API 尾延迟。

**为什么值得看：** 对广告和电商来说，从参考素材保住商品、人物外观和动作，往往比写更长的提示词重要。BFL 自己也说，长片和引用很多素材仍较难，建议用短镜头和一至三个参考素材。

## 3. 三星签约收购 Modexus，AI 机房散热做成全球业务

**韩国当地 12 月 9 日，三星公告。** 约 145 亿美元是股权价值；双方已签约，尚待股东、监管等审批。三星看中 Modexus 的空气及液体冷却组合、冷水机组和北美客户与产能，计划与此前并购的欧洲 FläktGroup 互补。

**为什么值得看：** 高密度机柜的交付还依赖机房热交换和现场服务能力。交易金额反映产业投入，不能据此推导出某个机房能降到多少水温，或改造后的 PUE。

## 4. 昇腾 A3 的 QSA 优化：吞吐、尾延迟和草稿接受率要分开看

**12 月 9 日更新，vLLM Ascend #25152 尚未合入。** 作者在八张物理 A3 卡上，固定 Qwen3.8 Flash Next W4A8 权重、P/D 配套补丁及 MTP3，比较增量 QSA / GBSA / rotary 改动。12 月 9 日更新的长输入测试里，16K 输入 / C110 的端到端输出吞吐提升 3.30%，但 p99 TPOT 从 19.1 升至 19.6 ms，草稿接受率从 85.76% 降至 79.69%；128K 输入 / C128 的吞吐提升 9.02%，p99 TPOT 从 15.1 降至 14.5 ms。

**为什么值得看：** 同一改动在不同形状上的尾延迟方向都可能不同。每档只报一次计时轮，且预热后保留 Prefill 缓存；这些是作者公开对照，不是独立复现、冷启动结果或 Qwen4 的实测。

## 5. verl 修复 Ascend 上变长投机验证的图回放

**12 月 9 日，#9084 合入主线，#9135 合入 v0.10.0 发布分支。** 旧兼容层在 FULL 图捕获时看到单 token 查询，就去掉因果掩码；回放成八 token 的自适应 DSpark 验证时仍沿用原设置，导致前面位置看到后面的草稿。修复在发现原生 FIA 参数提供器时保留原生路径。作者在 16 张 A3、Qwen3-8B 的两步对照里，rollout 与 actor 对数概率的平均绝对差由 0.32826 / 0.31663 降到 0.01163 / 0.01181。

**为什么值得看：** 一步只验一个 token 正常，不证明一轮验多个也正确。可以固定模型与已提交 KV，只换后续候选 token：前面位置的概率不应因此改变。这里报告的是概率一致性，不是吞吐、接受长度或训练收敛提升。
