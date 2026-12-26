---
title: "GPT‑6.2 深度解读：做成一件事，到底要多少钱？"
date: 2026-11-18T07:24:00+08:00
summary: "把 GPT‑6.2 的降价、输出 token 减少和任务通过率分开算，再用同一批任务比较全 Astra、全 Sol 和 Sol 升档三条路线。"
section: explainer
label: "智能体系统"
tags: [GPT-6.2, 智能体, 推理成本, 模型路由, 缓存]
demo: false
sources:
  - title: "OpenAI：GPT‑6.2 Astra 与 Sol 发布，2026‑11‑17"
    url: "https://openai.com/index/introducing-gpt-6-2-astra-sol/"
  - title: "OpenAI API：价格与不同服务层的计费"
    url: "https://developers.openai.com/api/docs/pricing"
  - title: "OpenAI API：GPT‑6.2 Astra 计费详情"
    url: "https://developers.openai.com/api/docs/models/gpt-6.2-astra"
  - title: "OpenAI API：GPT‑6.2 Sol 计费详情"
    url: "https://developers.openai.com/api/docs/models/gpt-6.2-sol"
  - title: "Agents’ Last Exam：原始榜单与方法"
    url: "https://agents-last-exam.org/leaderboard"
  - title: "OpenAI API：Prompt Cache Diagnostics"
    url: "https://developers.openai.com/api/docs/guides/prompt-caching/diagnostics"
editorial_version: v2
last_modified_at: '2026-12-26'
---


资料核验截至 **2026 年 11 月 18 日 07:24（北京时间）**。

GPT‑6.2 发布页同时给了三种不同信号：每百万 token 的价格、某些评测用掉的 token、以及产物通过验收的比例。三个数都重要，但不能混在一起。选 Sol 还是 Astra，我会先算清一笔账：每通过验收一个任务，到底烧掉多少模型费、端到端耗时和人工介入。

## 1. 降价和少生成是两笔账

下表是公开 API Standard 档的短上下文单价（美元／百万 token）。不同服务层、长上下文加价、缓存写入和工具另计，不代表订阅配额。

| 模型 | 未命中缓存的输入 | 命中缓存的输入 | 输出 |
|---|---:|---:|---:|
| GPT‑6 Astra | 10.00 | 1.00 | 50.00 |
| GPT‑6.2 Astra | 8.00 | 0.40 | 40.00 |
| GPT‑6.1 Sol | 2.00 | 0.10 | 10.00 |
| GPT‑6.2 Sol | 2.00 | 0.10 | 10.00 |

[API 价格表](https://developers.openai.com/api/docs/pricing) · [Astra](https://developers.openai.com/api/docs/models/gpt-6.2-astra) · [Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol)

在 OpenAI 的内部 GDPval v2 评测里，6.2 Astra 比 GPT‑6 Astra 高 **6.2 个百分点**，输出 token 少 **22%**；6.2 Sol 比 6.1 Sol 高 **5.3 个百分点**。按 Standard 单价把 22% 的减量折进输出费，比例是 `0.8 × 0.78 = 0.624`，也就是输出项便宜约 38%。它既不是整单降幅，也不是实测线上账单，更不能由此推出 GPU 生成速度提高 38%。[发布与评测说明](https://openai.com/index/introducing-gpt-6-2-astra-sol/)

拿一次假想调用来拆解：20,000 未缓存输入、80,000 缓存输入、10,000 计费输出（暂不算工具、缓存写入和重试）。

| 假想计费场景 | 输入费 | 输出费 | 合计 |
|---|---:|---:|---:|
| GPT‑6 Astra，10,000 输出 | $0.280 | $0.500 | $0.780 |
| GPT‑6.2 Astra，10,000 输出 | $0.192 | $0.400 | $0.592 |
| GPT‑6.2 Astra，假设输出降至 7,800 | $0.192 | $0.312 | $0.504 |

从第一行到第二行只改价格，从第二行到第三行才改用量。长任务里真正该盯紧的是缓存：同一例子中，6.2 Astra 那 80,000 个输入 token 一旦从命中变成未命中，单这一项就会多出 $0.608，远超缩短输出省下的 $0.088。它说明长任务值得采集实际缓存明细，但不代表缓存一定是每种任务的最大开销。

## 2. 别把不同框架的跑分塞进同一张榜

OpenAI 发布页引用 Cognition 的 FrontierCode 2.0：两者都用 max 档时，Sol 与 Astra 相差 0.5 分，成本约为后者五分之一。这给了一个很值得压测的假设——不少真实仓库的改动，首轮用不着直接派最贵模型。它不证明 0.5 分以内适用于更久的跨工具工作、不同仓库，或要求识别故障并主动报告阻碍的任务。

[Agents’ Last Exam 的原始榜单](https://agents-last-exam.org/leaderboard)是另一种口径，允许模型在自己的运行框架中执行，运行时间不包含环境准备和评估；OpenAI 发布页还提示某竞品在使用后备模型的部分任务被排除。它适合描述交付系统在某个设定中的表现，不适合从两列分数倒推出同框架下的模型差距或纯 decode 速度。比较时，先检查任务集合、通过标准、失败是否进入分母以及工具和后备规则。

## 3. 实测 Sol → Astra 路由，先别预设它省钱

最稳的做法是在同一批任务上配对跑三条路线：全 Sol、全 Astra，以及 Sol 首轮跑完按验收信号升档 Astra。仓库版本、沙箱、测试套件和工具权限全部锁死，超时、重试、升档条件和人工审核规则提前写清。升档触发器要绑在客观信号上——测试失败、实测结果偏离要求，或者模型明确汇报信息不足；别只拿模型的自评信心做开关。

- **核心指标：** `总成本 ÷ 按同一规则验收通过的任务数`，分子把失败尝试、后备模型、工具费和可计量的人工审核全算进去。通过率和端到端墙钟 P50/P95 并排报，超时占比单列一栏，防止只统计按时跑完的样本把尾延迟藏掉。
- **路由诊断：** 记升级率、升级前沉没成本和升级后成功数，再抽查“没升级但实际做错”的样本。低价模型若经常把错误包装成完整交付，低升级率反而可能是风险信号。
- **运行诊断：** 按回合记录未缓存与缓存输入、计费输出、工具等待耗时，以及没有用量回执的超时。API 返回的 `cached_tokens` 才能证实缓存用量；不要假定换模型可复用先前缓存。若对比调整推理档，可在支持配置下保持原始前缀，用追加式设置控制变量；这不是 6.2 首创，也不保证命中。[缓存诊断文档](https://developers.openai.com/api/docs/guides/prompt-caching/diagnostics)

一个便于做初筛的期望成本式：`每个分配任务的路由成本 = Sol 首轮平均成本 + 升级率 × 被升级任务的 Astra 后续条件平均成本 + 额外审核/调度开销`。再除以这套策略的通过率，才得到每个通过任务的成本。这里 Astra 后续费只对被升级的难题取平均，不能拿全量任务的均价替代。举例说，若每个已分配任务先花 $0.20，30% 升级，每次升级条件均值 $0.80，调度和审核平均 $0.05，分配成本是 $0.49；若 85% 通过，每个通过任务约 $0.58。**所有输入数值都是演算假设**。如果业务要求通过率至少 90%，它即使比全 Astra 便宜，也不应该上线。

我的取舍很简单：测试能直接判对错、改坏了好回退的任务，先让 Sol 上；不可逆变更、验收难判、或者长链路返工代价高的任务，直接用 Astra 做试验基线。最后拍板靠的是同一批任务上的三个数——通过率、端到端尾延迟、每个通过任务的成本。最高跑分和最低 token 单价，都说了不算。
