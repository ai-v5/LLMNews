---
title: "GPT-6.2 算账：做成一件事到底要多少钱？"
date: 2026-11-18T07:24:00+08:00
summary: "拆开看 GPT-6.2 的降价、输出缩短与通过率变化，并用同一批任务对比全 Astra、全 Sol 和 Sol 升档三条路由。"
last_modified_at: "2026-12-22"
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
---

选 Sol 还是 Astra，我会先算清一笔账：每通过验收一个任务，到底烧掉多少模型费、端到端耗时和人工介入。GPT-6.2 发布页同时甩出三组信号——百万 token 单价、特定评测的 token 消耗、以及验收通过率。三组数各有各的用途，混在一起算只会得出错的路由决策。

## 1. 降价和少生成是两笔账

下表是公开 API Standard 档的短上下文单价（美元／百万 token）。其他服务层、长上下文加价、缓存写入、工具调用和订阅配额都单独计费。

| 模型 | 未命中缓存的输入 | 命中缓存的输入 | 输出 |
|---|---:|---:|---:|
| GPT-6 Astra | 10.00 | 1.00 | 50.00 |
| GPT-6.2 Astra | 8.00 | 0.40 | 40.00 |
| GPT-6.1 Sol | 2.00 | 0.10 | 10.00 |
| GPT-6.2 Sol | 2.00 | 0.10 | 10.00 |

[API 价格表](https://developers.openai.com/api/docs/pricing) · [Astra](https://developers.openai.com/api/docs/models/gpt-6.2-astra) · [Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol)

OpenAI 内部 GDPval v2 评测里，6.2 Astra 比 GPT-6 Astra 高出 6.2 个百分点，输出 token 少了 22%；6.2 Sol 比 6.1 Sol 高出 5.3 个百分点。按 Standard 单价把 22% 的减量折进输出费，比例是 `0.8 × 0.78 = 0.624`，也就是输出项便宜约 38%。这个数字只落在输出计费这一项，基于官方评测用量和牌价折算；线上整单能省多少取决于输入占比和缓存命中，GPU 生成速度的提升幅度则要单独实测。[发布与评测说明](https://openai.com/index/introducing-gpt-6-2-astra-sol/)

拿一次假想调用来拆解：20,000 未缓存输入、80,000 缓存输入、10,000 计费输出（暂不算工具、缓存写入和重试）。

| 假想计费场景 | 输入费 | 输出费 | 合计 |
|---|---:|---:|---:|
| GPT-6 Astra，10,000 输出 | $0.280 | $0.500 | $0.780 |
| GPT-6.2 Astra，10,000 输出 | $0.192 | $0.400 | $0.592 |
| GPT-6.2 Astra，假设输出降至 7,800 | $0.192 | $0.312 | $0.504 |

前两行之间只变了单价，第二到第三行才变了输出用量。长任务里真正该盯紧的是缓存：同一例子中，6.2 Astra 那 80,000 个输入 token 一旦从命中变成未命中，单这一项就会多出 $0.608，远超缩短输出省下的 $0.088。所以跑长链路智能体，缓存明细一定要落日志；短输入、重生成的任务再把优化重心放回输出长度。

## 2. 别把不同框架的跑分塞进同一张榜

OpenAI 引用了 Cognition 的 FrontierCode 2.0 结果：两者都开 `max` 档时，Sol 和 Astra 只差 0.5 分，成本约为 Astra 的五分之一。这给了一个很值得压测的假设——不少真实仓库的改动，首轮用不着直接派最贵模型。由于这 0.5 分出自 FrontierCode 2.0 覆盖的仓库和任务范围，换到跨工具长任务、不同代码库，或者要求主动识别故障并汇报阻塞的场景，需要自己重跑确认。

[Agents’ Last Exam 原始榜单](https://agents-last-exam.org/leaderboard)走的是另一套评测方法：各模型运行在自己的框架里，计时的运行时间排除了环境准备和评估步骤；OpenAI 发布页还注明，某竞品使用后备模型的部分任务被排除了。这张榜反映的是整套交付系统在各自配置下的结果。想读出同框架下的模型差距或纯 decode 速度，就得先对齐任务集合、验收标准、失败是否计入分母，以及工具和后备规则。

## 3. 实测 Sol → Astra 路由，先别预设它省钱

最稳的做法是在同一批任务上配对跑三条路线：全 Sol、全 Astra，以及 Sol 首轮跑完按验收信号升档 Astra。仓库版本、沙箱、测试套件和工具权限全部锁死，超时、重试、升档条件和人工审核规则提前写清。升档触发器要绑在客观信号上——测试失败、实测结果偏离要求，或者模型明确汇报信息不足；别只拿模型的自评信心做开关。

- **核心指标：** `总成本 ÷ 按同一规则验收通过的任务数`，分子把失败尝试、后备模型、工具费和可计量的人工审核全算进去。通过率和端到端墙钟 P50/P95 并排报，超时占比单列一栏，防止只统计按时跑完的样本把尾延迟藏掉。
- **路由诊断：** 记升档率、升档前沉没成本、升档后成功数，并抽检“没升档但做错了”的任务。低价模型一旦把错误包装成完整交付，低升档率反而是隐患。
- **运行诊断：** 按回合记录未缓存与缓存输入、计费输出、工具等待耗时，以及没有用量回执的超时。缓存是否命中以 API 返回的 `cached_tokens` 为准，规划时按跨模型切换不复用缓存来算。对比推理档位时，在支持的配置里保留原始前缀、把设置改成追加式，有助于控制变量（这个做法 6.2 之前就有，实际命中依然看 `cached_tokens`）。[缓存诊断文档](https://developers.openai.com/api/docs/guides/prompt-caching/diagnostics)

初筛阶段可以用一条期望成本公式：`每个分配任务的路由成本 = Sol 首轮平均成本 + 升级率 × 被升级任务的 Astra 后续条件平均成本 + 额外审核/调度开销`，再除以这套策略的通过率，才是每个通过任务的成本。这里最容易算错的是第二项：Astra 后续费只能对真正升档的那批难题取平均，套用全量任务均价会把难题成本低估掉。

代入一组演算假设看直觉：每个分配任务先花 $0.20 跑 Sol，30% 升档，这批升档任务的 Astra 后续平均花 $0.80，调度和审核平均 $0.05，那么单任务分配成本是 $0.49；假设总通过率 85%，摊到每个验收通过任务大约是 $0.58。如果业务把门槛钉死在 90% 通过率，这套路由就算比全 Astra 便宜，也不能上生产。

我的取舍很简单：测试能直接判对错、改坏了好回退的任务，先让 Sol 上；不可逆变更、验收难判、或者长链路返工代价高的任务，直接用 Astra 做试验基线。最后拍板靠的是同一批任务上的三个数——通过率、端到端尾延迟、每个通过任务的成本。最高跑分和最低 token 单价，都说了不算。
