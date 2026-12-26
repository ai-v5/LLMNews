---
title: "每日AI新闻｜Carbon 扩大开放，智能体进入验证与行业工作流"
date: 2026-11-11T05:34:00+08:00
summary: "Gemini 4 Carbon 扩大开放，月底价格翻倍；AlphaProof Code 发布形式化验证成果；Adobe 预告原生创作工具接入；医疗智能体进入预览；Gemini CLI 修复限流与模型状态处理；NVIDIA 向 CNCF 贡献 OpenShell。"
last_modified_at: "2026-12-22"
section: daily
label: "每日AI新闻"
tags: [模型, 智能体, 开源, 产业应用]
demo: false
sources:
  - title: "Google：Gemini 4 Carbon 扩大开放"
    url: "https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-4-carbon-now-available/"
  - title: "DeepMind：AlphaProof Code"
    url: "https://deepmind.google/blog/introducing-alphaproof-code/"
  - title: "Adobe：Creative Cloud 智能体工具"
    url: "https://news.adobe.com/news/2026/11/adobe-transforms-creative-cloud-tools"
  - title: "Google Cloud：Gemini for healthcare"
    url: "https://blog.google/innovation-and-ai/infrastructure-and-cloud/google-cloud/gemini-for-healthcare/"
  - title: "NVIDIA：OpenShell 与开源 AI 基础设施"
    url: "https://blogs.nvidia.com/blog/open-source-openshell-infrastructure/"
  - title: "Gemini CLI v0.68.0"
    url: "https://github.com/google-gemini/gemini-cli/releases/tag/v0.68.0"
---

本期统计窗口为北京时间 2026 年 11 月 10 日 05:34 至 11 月 11 日 05:34，覆盖模型、智能体、芯片系统、开源与产业应用，收录六条在窗口内有原始发布时间戳的动态。

## 1. Gemini 4 Carbon 扩大开放，月底价格翻倍

[Google 公告](https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-4-carbon-now-available/)宣布，将此前仅向部分网络安全防御机构提供的 Carbon 开放给 Google AI Studio 与 Gemini for business 的付费开发者及企业 API 用户，并逐步推送给 Google AI Ultra 订阅者；Antigravity 的多智能体 `/swarm` 同步处于预览阶段。入门价为每百万输入／输出 token 2／10 美元，2026 年 11 月 30 日入门期结束后调整为 4／20 美元，月底过后单价直接翻倍。

[Google 官方 RSS](https://blog.google/rss/) 的 `pubDate` 为 11 月 10 日 16:00 UTC（北京时间 11 月 11 日 00:00），对应这次开放范围扩展的发布时间。

建议团队趁入门期先做评估，按单任务实际 token 消耗核算月底涨价后的成本。长推理会拉高总消耗，光看每百万 token 标价或厂商榜单算不准。

## 2. AlphaProof Code：智能体写证明，Lean 来校验

[DeepMind 发布 AlphaProof Code](https://deepmind.google/blog/introducing-alphaproof-code/)，把人工规格制定与自动证明智能体结合起来，由 AI 生成可交给 Lean 校验的证明，验证对象是现有的 `libsignal` 机器码。公开[代码仓库](https://github.com/google-deepmind/code-verification)给出了两套安全证明（分别基于符号模型和计算模型），覆盖 CLI 测试框架里的 `libsignal` AArch64 编译机器码，底层密码学原语采用建模版本；仓库同时提供 Lean 证明、规格和构建检查说明。

[DeepMind 官方 RSS](https://deepmind.google/blog/rss.xml) 的公告 `pubDate` 为 11 月 10 日 12:02:28 UTC（北京时间 20:02:28）。

关键变化是智能体产出的结果能直接交给 Lean 做形式化检查，比让另一个模型评审代码更扎实。工程上要看清边界：两套证明成立于给定规格、建模原语与信任边界之下，覆盖对象仅限上述 `libsignal` 机器码，范围小于整个 Signal 应用，也仅针对这一特定实现。

## 3. Adobe 扩展创作智能体，本地 MCP 明年初私测

[Adobe 公告](https://news.adobe.com/news/2026/11/adobe-transforms-creative-cloud-tools)把 Creative Agent 扩展到 Premiere、Illustrator、InDesign、After Effects 和 Frame.io 等创作流程，AI Assistant 仍处于 beta。同时，公司展示了本地 MCP 集成方向，供第三方智能体直接操作原生创作工程，计划于 2027 年初进入 private beta。

Adobe 在 [Business Wire 发布的公司新闻稿](https://www.businesswire.com/news/home/20261110226769/en/)中，`datePublished` 与 `releaseDateISO` 均为 11 月 10 日 14:00 UTC（北京时间 22:00）。

直连原生工程能省掉智能体与专业工具之间的手工搬运，落地卡点仍在文件可编辑性、工具调用权限和人工审阅这三件事。由于本地 MCP 要等到 2027 年初才进私测，目前更多是方向预览，实际可用性与端到端创作质量要等私测后检验。

## 4. Gemini for healthcare 进入预览，先切入受控流程

[Google Cloud](https://blog.google/innovation-and-ai/infrastructure-and-cloud/google-cloud/gemini-for-healthcare/) 推出 Gemini for healthcare 预览，聚焦病历信息汇总、医疗服务事前授权审核等工作流，强调明确约束与适当人工监督。首批合作伙伴包括 HCA Healthcare、Highmark Health 和 Northwell Health。

[Google 官方 RSS](https://blog.google/rss/) 的对应条目时间为 11 月 10 日 13:00 UTC（北京时间 21:00），与[公司 PRNewswire 新闻稿](https://www.prnewswire.com/news-releases/google-cloud-launches-gemini-for-healthcare-302934461.html)标注的 08:00 ET 一致。

这类产品目前落脚在信息整理和行政流程，诊断与临床决策权仍在医护人员手里。现阶段的合作名单和厂商效率表述对应的是早期试点；患者结局和跨场景合规仍待后续验证。

## 5. Gemini CLI 0.68.0：修好限流冷却和模型状态

[官方 Release](https://github.com/google-gemini/gemini-cli/releases/tag/v0.68.0) 新增了扩展验证命令及评估测试，修复加载指示器的 429 限流冷却与倒计时显示，并确保在短暂回退、取消和回溯后保留用户所选的模型。

[GitHub Release API](https://api.github.com/repos/google-gemini/gemini-cli/releases/tags/v0.68.0) 记录的 `published_at` 为 11 月 10 日 21:17:07 UTC（北京时间 11 月 11 日 05:17:07），`prerelease` 为 `false`，属于正式发布版本。

这是一次实用的可靠性维护。修完之后，排查任务卡顿时会清楚很多，一眼能分清是在等 429 限流恢复还是切走了模型路径。

## 6. NVIDIA 向 CNCF 贡献 OpenShell，扩展智能体运行基础设施

[NVIDIA 官方公告](https://blogs.nvidia.com/blog/open-source-openshell-infrastructure/)宣布向 CNCF 贡献 OpenShell，通过确定性策略约束智能体的工具调用、推理访问和工作负载执行。同时，NVIDIA 参与 Google 发起、已进入 CNCF Sandbox 的 Agent Substrate，并推进其与 Dynamo、KAI Scheduler 和 OpenShell 的集成。面向 GPU 基础设施 Kubernetes 部署与管理的 NVIDIA Kubernetes Engine 与 Kubernetes Recipes 也同步进入公开预览。

[NVIDIA 官方 RSS](https://blogs.nvidia.com/feed/) 的 `pubDate` 与原网页 `datePublished` 一致，均为 11 月 10 日 16:00:03 UTC（北京时间 11 月 11 日 00:00:03）。此处取首发时间；同页另有较晚的更新时间。

智能体基础设施绕不开三件事：执行约束、会话状态和算力调度。这次发布集中在开源治理与 GPU 集群预览工具上，OpenShell 本身此前已经面世，它与 Agent Substrate、Dynamo、KAI Scheduler 的集成仍在推进中。确定性策略负责锁住执行边界，模型自身仍可能出错。

## 来源与核对说明

六条动态的主要事实均核对自官方公告正文或官方仓库。发布时间取自官方 RSS、公司新闻稿时间字段及 GitHub Release API；医疗条目的时间另外通过 PRNewswire 公开索引交叉核对。本期只纳入具备精确原始发布时间戳的条目。
