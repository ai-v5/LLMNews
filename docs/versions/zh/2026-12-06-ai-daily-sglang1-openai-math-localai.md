---
title: "AI 日报：SGLang 1.0 发布，OpenAI 公布四维数学稿件，Dot 结果可复核"
date: 2026-12-06T05:30:00+08:00
summary: "SGLang 的 59% 来自避免缓存雪崩；两条 AI 数学消息，分别核对证据能证明什么。"
section: daily
label: "AI 动态"
tags: ["推理","AI 数学","智能体"]
demo: false
sources:
  - title: "SGLang v1.0.0 发布说明"
    url: "https://github.com/sgl-project/sglang/releases/tag/v1.0.0"
  - title: "SGLang P/D 调度改动与对照"
    url: "https://github.com/sgl-project/sglang/pull/46812"
  - title: "OpenAI 数学仓库发布 PR"
    url: "https://github.com/openai/math/pull/7"
  - title: "OpenAI 第 381 组形式化范围"
    url: "https://github.com/openai/math/blob/231fff3/lean/docs/381.md"
  - title: "Clay 数学研究所：三维庞加莱猜想"
    url: "https://www.claymath.org/millennium/poincare-conjecture/"
  - title: "Dot 用户的一手记述"
    url: "https://echo.ls/dots-cwc/"
  - title: "Brouwer 定重码公开表"
    url: "https://aeb.win.tue.nl/codes/Andw.html"
  - title: "Stapleton 的 630 码字种子"
    url: "https://aeb.win.tue.nl/codes/cwc/d12/a32.12.15.630H"
  - title: "表中 640 码字构造"
    url: "https://aeb.win.tue.nl/codes/cwc/d12/a32.12.15.640H"
  - title: "OpenAI、Anthropic 的联合声明"
    url: "https://openai.com/index/joint-statement-recent-advances-cryptography/"
  - title: "LocalAI v5.2.0 发布说明"
    url: "https://github.com/mudler/LocalAI/releases/tag/v5.2.0"
layout: post
lang: zh-CN
version_of: /2026/12/06/ai-daily-sglang1-openai-math-localai/
permalink: /2026/12/06/ai-daily-sglang1-openai-math-localai/v1/
alternate: /en/2026/12/06/ai-daily-sglang1-openai-math-localai/v1/
---

**今天最值得看：** SGLang 1.0 的一个提速数字，其实是挡住了高负载下的缓存雪崩；OpenAI 的四维数学稿件，则要区分「公开了证明材料」和「证明已经获得独立确认」。

**采集截止：** 北京时间 12 月 6 日 05:30，覆盖此前 24 小时；没有公开时分的来源按原页日期标注。

## 1. SGLang 1.0：59% 不是 GPU 普遍变快，而是避免缓存雪崩

**发生了什么（12 月 5 日 06:25，北京时间）：** [SGLang 1.0](https://github.com/sgl-project/sglang/releases/tag/v1.0.0) 移除了部分 0.5 中已弃用的参数，一些以前只出告警的配置现在会在启动时或请求入口报错。Rust 路由器 sgl-router 0.1.0 替代旧网关；实验性 Rust HTTP 前端默认仍关闭。发布说明还列出 Kimi K3.1 Pro 等新增模型支持。

**为什么值得看：** [调度改动的对照](https://github.com/sgl-project/sglang/pull/46812) 用 GB300、FP4 DeepSeek-V4.1-Flash 和 7,480 个并发会话重放多轮智能体流量。Decode 槽位满时，请求还在 Prefill 的预备队列，原先不续期的前缀会被挤出显存；下一轮再从外部缓存读回，又拖慢 Prefill。把这些排队前缀计入缓存刷新后，设备前缀命中所服务的 prompt token 比例从 20.5% 到 73%，L3 占比从 74% 降到 22%，P90 首 token 延迟从 147 秒降到 59.8 秒。发布说明所说的最高 +59% 吞吐来自这组拥塞工况，健康对照的吞吐变化是 −2.5%，作者认为在噪声内。升级前应单独检查旧启动参数，并用自己的并发、前缀复用和 P90 延迟重测。

## 2. OpenAI 公布光滑四维庞加莱猜想的反例稿件

**发生了什么（12 月 5 日 09:03，北京时间，仓库合入）：** [OpenAI 数学仓库](https://github.com/openai/math/pull/7) 公布六篇稿件及 Lean 材料，主张存在与标准四维球面拓扑同胚、却不微分同胚的光滑流形。可以把它理解为：从只看连续变形的角度，两者是同一种空间；把光滑结构也算进去，就不一样。它不是在推翻佩雷尔曼解决的[三维庞加莱猜想](https://www.claymath.org/millennium/poincare-conjecture/)。

**为什么值得看：** [仓库的范围说明](https://github.com/openai/math/blob/231fff3/lean/docs/381.md) 把机器核验目标限定在四维光滑猜想的否定，不包括精确 Yamabe 不变量、无穷多个反例等其他稿件主张。发布 PR 也明确说，准备这次合入时没有运行 Lean 或 Comparator。应把可供检查的形式化材料、实际运行结果和同行对各篇稿件的核验分开看。

## 3. 常驻智能体给出 633 个定重码字，公开表后来到了 640

**发生了什么（用户原文标注 12 月 4 日，后续表更新 12 月 5 日）：** 一位用户[公开记述](https://echo.ls/dots-cwc/)说，自己只请 Dot 跟踪相关问题的新进展，随后收到一个由 630 码字种子改出的 633 码字构造。我们用 [630 码字种子](https://aeb.win.tue.nl/codes/cwc/d12/a32.12.15.630H)和原文列出的补丁重建了候选：633 个码字均不同，每个 32 位字恰有 15 个 1；200,028 对的最小汉明距离为 12。[Brouwer 公开表](https://aeb.win.tue.nl/codes/Andw.html)现列出另一位构造者给出的 [640 码字](https://aeb.win.tue.nl/codes/cwc/d12/a32.12.15.640H)，同样通过了这三项检查。

**为什么值得看：** 633 已经不是表里的最强下界，640 也并不证明最优。可复核的是构造；智能体在后台如何决定搜索，证据仍来自用户的记述。这适合用来观察常驻智能体能否交付可验证的小成果，不宜当成通用自主科研能力的证明。

## 4. OpenAI 与 Anthropic 把自家后量子迁移目标提到 2027 年上半年

**发生了什么（12 月 5 日，官方声明日期）：** 两家在[联合声明](https://openai.com/index/joint-statement-recent-advances-cryptography/)中称，对尚未发布模型的内部测试发现了部分现有密码体系的弱点，已向美国政府报告。声明说发现不影响 NIST 的后量子标准，不构成对公众的即时威胁。两家计划在 2027 年上半年完成自身系统迁移，关键系统更早。

**为什么值得看：** 这是两家公司的迁移计划，不是行业统一期限，也不意味着公开系统已普遍受影响。对基础设施团队，值得先盘点由谁负责证书、密钥管理和第三方依赖，再把迁移演练和回退路径纳入升级计划。

## 5. LocalAI 5.2.0：既管本地推理，也管工作流在哪一步等人

**发生了什么（12 月 5 日 17:08，北京时间）：** [LocalAI v5.2.0](https://github.com/mudler/LocalAI/releases/tag/v5.2.0) 更新 llama.cpp 路径，可随排队负载调整草稿生成，也可在显存紧张时流式加载模型专家。工作流可以由文件到达、事件或定时任务触发，并在发送结果前设置人工审批。

**为什么值得看：** 专家流式加载是用搬运换显存，不能只看能不能启动；应同时看持续负载下的吞吐与尾延迟。工作流则要分清触发、读取和对外发送的权限，不应把能自动运行等同于可以自动对外行动。
