---
title: "AI 日报：Gemini 工作智能体接入 Claude，三星押注数据中心散热"
date: 2026-12-10T05:29:00+08:00
summary: "Gemini 工作智能体全球扩展并开放 Claude 选项，FLUX 3.1 Video 合并多素材参考接口，三星签约收购 Modexus；vLLM Ascend 和 verl 的更新则点出了推理验收与投机验证的坑。"
last_modified_at: "2026-12-22"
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
---

## 1. Google 扩展 Gemini 工作智能体，管理员可以选 Claude

12 月 9 日，Google 宣布面向企业的 Gemini agent 铺开到全球网页端和移动端，并接入 Gmail 的 AI Inbox 等 Workspace 场景。管理员可以开启 Claude Opus 5.5 和 Sonnet 5.5；OpenAI 模型安排在下周开放预览。面向个人和团队重复任务的 Minis 也进入预览，其中团队 Mini 拥有独立的 Workspace 账号。

“选哪家模型”和“把智能体接进哪套办公系统”正在变成两件可以分开做的事。企业做验收时，我会把身份、数据授权和执行日志拆开逐项核对，确认权限真的落地，而不停留在支持模型清单上。

## 2. FLUX 3.1 Video：一条请求里同时给照片、动作和音频

12 月 9 日，黑森林实验室（BFL）发布 FLUX 3.1 Video，把图片、参考视频和音频合进了同一个生成接口，API 提供快速和质量两档。产品页引用了 12 月 9 日 Design Arena 的参考生成对比：质量档用两张参考图生成 5 秒 720p 视频，报告用时 28.1 秒。这个耗时对应的是 720p 双图短镜头；放到 4K、多素材负载，或者要卡 API 尾延迟时，还得按实际负载另测。

对广告和电商场景来说，靠参考素材稳住商品、人物外观和动作，往往比写更长的提示词更有用。BFL 自己也说长片和多素材引用仍较吃力，建议控制在短镜头、一到三个参考素材。

## 3. 三星签约收购 Modexus，把 AI 机房散热做成全球业务

韩国当地时间 12 月 9 日，三星签约收购 Modexus，股权价值约 145 亿美元，目前仍待股东、监管等审批。三星看中的是 Modexus 的空气和液体冷却产品线、冷水机组，以及北美客户和产能，计划与此前并购的欧洲 FläktGroup 形成互补。

高密度机柜的交付同样依赖机房热交换和现场服务能力。这笔交易反映出产业正在这一环持续加注；具体机房能把水温降到多少、改造后 PUE 能压到哪里，还是得回到单个机房的工程条件里看。

## 4. 昇腾 A3 的 QSA 优化：吞吐、尾延迟和草稿接受率要分开看

vLLM Ascend #25152 在 12 月 9 日更新了长输入测试，目前尚未合入。作者在八张物理 A3 卡上，固定 Qwen3.8 Flash Next W4A8 权重、P/D 配套补丁和 MTP3，只对比新增的 QSA / GBSA / rotary 改动：

- 16K 输入 / C110：端到端输出吞吐提升 3.30%，但 p99 TPOT 从 19.1 升至 19.6 ms，草稿接受率从 85.76% 降至 79.69%。
- 128K 输入 / C128：端到端输出吞吐提升 9.02%，p99 TPOT 从 15.1 降至 14.5 ms。

16K 档这点吞吐涨幅伴随了尾延迟轻微抬头和草稿接受率下滑；到了 128K 档，吞吐和尾延迟才同向改善。同一组改动在不同形状下的尾延迟方向都可能相反，验收时必须按形状拆开看这三个指标。每档只跑了一轮计时，预热后保留了 Prefill 缓存，反映的是作者公开的 Qwen3.8 Flash Next W4A8 热缓存对照；独立复现、冷启动场景和 Qwen4 的表现还需要另跑验证。

## 5. verl 修复 Ascend 上变长投机验证的图回放

12 月 9 日，#9084 合入 verl 主线，#9135 同步回移到 v0.10.0 发布分支。根因在旧兼容层：FULL 图捕获时碰到单 token 查询就去掉了因果掩码，回放成八 token 的自适应 DSpark 验证时仍沿用原设置，结果前面位置看到了后面的草稿 token。修复思路很直接——发现原生 FIA 参数提供器时，继续走原生路径。

在作者 16 张 A3、Qwen3-8B 的两步对照里，rollout 与 actor 对数概率的平均绝对差从 0.32826 / 0.31663 降到了 0.01163 / 0.01181，偏差缩了一个多数量级。

单 token 验证跑通，多 token 回放照样可能翻车。查这类 bug 我会固定模型和已提交 KV，只换后续候选 token：前面位置的概率应该保持不变。这组数字衡量的是概率一致性；吞吐、接受长度和训练收敛要另做对照。
