---
title: "Agent 的每一步都很快，为什么整条任务仍不达标？"
date: 2026-12-26T05:32:00+08:00
summary: "用 TraceBench 的 1214 双引擎公开记录，复算首字长尾、逐请求与整条任务的延迟达标率，找出增加吞吐何时反而降低有效任务交付。"
section: explainer
label: "Agent 推理系统与性能评测"
tags: [TraceBench, DeepSeek, SGLang, vLLM, 推理评测]
demo: false
sources:
  - title: "TraceBench v1.0.0 数据说明"
    url: "https://github.com/ParticleAI/tracebench/blob/14cecc7c0c2f8a08d013eb9d9850755b3d011932/docs/DATASET.md"
  - title: "DeepSeek 1214 实验方法和运行配方"
    url: "https://github.com/ParticleAI/tracebench/blob/14cecc7c0c2f8a08d013eb9d9850755b3d011932/experiments/deepseek_1214/README.md"
  - title: "公开指标 CSV"
    url: "https://github.com/ParticleAI/tracebench/blob/14cecc7c0c2f8a08d013eb9d9850755b3d011932/experiments/deepseek_1214/published/metrics.csv"
  - title: "延迟门槛与 goodput 实现"
    url: "https://github.com/ParticleAI/tracebench/blob/14cecc7c0c2f8a08d013eb9d9850755b3d011932/tracebench/capacity.py"
  - title: "工作负载和对照实现"
    url: "https://github.com/ParticleAI/tracebench/blob/14cecc7c0c2f8a08d013eb9d9850755b3d011932/experiments/deepseek_1214/study.py"
  - title: "原始记录复核程序"
    url: "https://github.com/ParticleAI/tracebench/blob/14cecc7c0c2f8a08d013eb9d9850755b3d011932/experiments/deepseek_1214/reproduce.py"
layout: post
lang: zh-CN
version_of: /2026/12/26/tracebench-agent-episode-goodput/
permalink: /2026/12/26/tracebench-agent-episode-goodput/v1/
alternate: /en/2026/12/26/tracebench-agent-episode-goodput/v1/
---

证据截至 2026 年 12 月 26 日 05:32（北京时间）。本文分析 ParticleAI 在 12 月 23 日公开的 TraceBench v1.0.0 固定版本与随仓发布的实测记录；复算来自公开 CSV 和评分代码，未重新跑 GPU，也不涉及真实任务的智能评测。

## 先看结论：别只问一秒能生成多少 token

同一台八卡 B200 机器上，两组各四卡运行 DeepSeek-V4.1-Flash-1214，采用不同推理引擎的固定部署配方。在每秒启动两条 coding episode 的回放里，SGLang 配方的 P90 首字延迟是 1.38 秒，vLLM 配方是 8.73 秒。但 P99 反过来，是 25.74 秒对 11.03 秒。

更关键的是：前者约 91.2% 的请求同时满足首字和后续生成延迟门槛，整条 episode 的达标比例却只剩 53.1%；另一组则是 16.7% 对 4.2%。这不是模型正确率，而是**整条依赖链上每一次必要调用都符合延迟要求的比例**。

重新计算五档负载，SGLang 配方每卡合格 token/s 在每秒启动四条 episode 时达到约 442，但每卡每小时合格 episode 的最高值却出现在每秒启动一条时（约 701）。换句话说，继续增加负载，GPU 输出 token 更多，能按约定时延交付的整条链反而更少。

这组数据不支持给两个引擎做普遍排名。两套配方不同，尤其并发准入、Prefill 调度、显存比例与图配置不同。它真正回答的是：**对 Agent 服务，压测单位要从请求扩展到有依赖关系的 episode；资源选型要同时看尾部延迟和整链 goodput。**

## 一、为什么 Agent 请求不能从普通问答里随机抽出来

一次 Agent 工作往往是“模型 → 工具 → 新结果 → 模型”。前一次调用没有结束，下一次所需的工具结果就可能尚不存在。输入也不是每次从零开始：大量历史被保留，工具结果只追加少数 token。

![三步 episode 的请求依赖、缓存前缀和延迟闸门]({{ '/assets/tracebench-episode-flow.svg' | relative_url }})

TraceBench 的主数据集记录 5,000 条顺序 coding episode、122,793 次请求、25 个窗口，来自同一个免费推理入口。它没有公开原始提示词或工具内容，而是用数字 token ID 重建长度、相同前缀、请求依赖和间隔。真实的任务语义与实际模型产生的输出内容不在数据集中。

| 主数据集指标 | 中位数 | P90 | P99 |
| --- | ---: | ---: | ---: |
| 每条 episode 的请求数 | 16 | 53 | 129 |
| 每次输入 token | 65,344 | 159,713 | 298,724 |
| 每次输出 token | 318 | 1,703 | 7,391 |
| 上一次完成至下一次的间隔 | 2.59 s | 24.05 s | 235.06 s |

117,793 对相邻请求中，后一请求的输入 token 有 97.3718% 属于与前一输入相同的完整 64-token 前缀块。若改以 256-token 对齐，比例变成 97.2553%。相差只有 0.1165 个百分点，但未匹配 token 数下降 4.24%：分母是原来的未匹配量，不能当作 GPU 时间下降 4.24%。

这只是**可复用机会**。真正命中取决于缓存容量、路由、驱逐、块大小、工具等待时间以及各层状态是否可以恢复。长任务经过压缩、分支或上下文重建的情况也不能用这个数字替代。主集合排除了分支，另有独立并行样本；样本集中在筛选期中的第二周（71.9%）。不能把它当成所有生产 Agent 的随机样本。

合成 ID 还会改变 DSpark 命中、专家路由和停止行为；模型输出不一定等于下一次输入中预先记录的历史，因此回放也不判断工具能否真的解决任务。

## 二、实验做了什么，哪几件事没有对齐

公开实验固定同一份 1214 权重 revision、每组四张 B200、来源于各自 AgentX 24-client 点的部署配方。两组独立在一台八卡主机的不同 GPU/NUMA 组，通过 loopback 直连。vLLM 0.35.0 与 SGLang 1.0.0 都用五 token DSpark，没有人为固定接受率；使用合成输入和固定输出预算。

| 条件 | SGLang 配方 | vLLM 配方 |
| --- | --- | --- |
| 每组设备 | 4× B200 / TP4 | 4× B200 / TP4 |
| 同时运行序列上限 | 8 | 4（预分配 64） |
| 调度 | 短 Prefill 优先、8192-token chunk 等 | 自身固定 24-client 配方 |
| 公开测试对象 | 各自整套部署参数 | 各自整套部署参数 |

同一权重和硬件并不代表调度等因素被控制。两组的显存、图捕获等具体旗标见[实验配方](https://github.com/ParticleAI/tracebench/blob/14cecc7c0c2f8a08d013eb9d9850755b3d011932/experiments/deepseek_1214/README.md)。结果是部署配方对照，不是某一算法的因果消融。

研究用了两类容易混淆的负载：

- **闭环**：固定客户数，一条链结束后推进新工作。16 客户、120 秒、间隔压缩 50 倍。公开 CSV 的中位输出 throughput 为 877.6 对 645.1 tok/s/GPU，合格 token throughput 为 792.6 对 43.5；已完成请求中位数为 692 对 501。快的一侧能推进更多轮次，因此不能说两边处理了完全相同的一批请求。
- **开环**：从 256K 版本筛出相对短的 383 条 episode（记录的间隔合计不超过 20 秒、输出合计不超过 3,200 token），每轮无放回抽 96 条。按计划启动根请求，后续调用遵守原依赖与真实长度的工具间隔。计时直到全部排空。每个开始速率都有三组有效配对。此处的 2/s 是 episode 启动率，而不是每秒两次模型调用。

研究共安排 22 种设置，每种三轮；一个固定长度对照及其替代轮因客户端派发超时被排除，最后 65 对有效数据。以下只用公开 CSV 中 `paired_valid=True` 的记录，每轮独立算指标后横向取中位数，是三个配对轮的统计量，并非合并所有请求得到的百分位。

## 三、P90 赢了，P99 为什么会输？

以均匀启动 2 episode/s 的同一负载为例：

| 指标（各轮中位数） | SGLang | vLLM |
| --- | ---: | ---: |
| 请求数 | 629 | 629 |
| P90 TTFT | 1.381 s | 8.732 s |
| P99 TTFT | 25.740 s | 11.029 s |
| P90 后续 TPOT | 5.78 ms | 3.71 ms |
| 原始输出 tok/s/GPU | 460.6 | 401.0 |
| 延迟合格输出 tok/s/GPU | 423.4 | 59.8 |
| 请求同时达标率 | 91.2% | 16.7% |
| 整条 episode 达标率 | 53.1% | 4.2% |
| 包括排空的耗时 | 84.99 s | 97.63 s |

门槛为有效 TTFT ≤ 1.5 秒、后续 TPOT ≤ 20 ms。评分代码的有效 TTFT 将客户端从应当发送到实际发送的延迟也算进去，而 CSV 的 TTFT 百分位是服务请求报告的 TTFT。分清这两个口径；TPOT 是后续可测 token 的平均间隔，不是任意一个 token 间隔的最大值。对多 token 输出却缺少有效流式计时的样本，评分可以标为未知，不能当成毫无延迟；本表各轮请求和 episode 的未知数为零。

P90 降了 84%，同时 P99 至少仍有 25 秒级等待，这一点与短请求优先、调度策略和等待队列可能把少数长请求拖后的现象相容。不过这份对照没有只改调度的消融，不能把尾部完全归到 shortest-prefill-first，或者归到某项 KV 配置。两组的公开缓存回执分别约 83.9% 和 84.8%，也不能用“缓存更多所以快”解释整个差异。

![启动速率、达标 token 与达标 episode 的关系]({{ '/assets/tracebench-goodput-curve.svg' | relative_url }})

把输入速率继续推高，可以看到两个不同拐点。

## 四、容量选型：GPU 更忙，不代表每小时交付更多整链

以下五个负载点都采用均匀的 episode 根请求到达，并且包括后续请求与排空。合格 episode 数用公开字段逐轮计算：

`合格 episode / 卡时 = episode_slo × episodes × 3600 / (seconds × 4)`

先逐轮应用公式，再取三个有效轮的中位数，避免把不同轮的中位数相乘。合格 episode 的定义是每次所需调用在本实验的联合时延门槛下达标；本实验没有另设整条链的绝对耗时门槛。

| episode/s | 引擎 | 合格 token/s/GPU | 请求达标 | episode 达标 | 合格 episode/GPU·h |
| ---: | --- | ---: | ---: | ---: | ---: |
| 0.5 | SGLang | 189.9 | 99.8% | 99.0% | 411 |
| 0.5 | vLLM | 189.3 | 99.8% | 99.0% | 409 |
| 1 | SGLang | 346.0 | 98.9% | 92.7% | 701 |
| 1 | vLLM | 332.8 | 97.8% | 85.4% | 640 |
| 2 | SGLang | 423.4 | 91.2% | 53.1% | 505 |
| 2 | vLLM | 59.8 | 16.7% | 4.2% | 35 |
| 4 | SGLang | 441.7 | 89.4% | 41.7% | 433 |
| 4 | vLLM | 46.8 | 11.6% | 0% | 0 |
| 8 | SGLang | 409.6 | 86.1% | 26.0% | 281 |
| 8 | vLLM | 31.8 | 7.5% | 0% | 0 |

从 1 提高到 4 episode/s，SGLang 配方的合格 token/s/GPU 增加约 27.6%，但合格 episode/GPU·h 减少约 38.3%。整链达标率出现 51 个百分点的跌落。若服务目标是至少 95% 的 episode 全部调用满足门槛，在这五个离散点中只有 0.5/s 的两种配方的**中位数**达到要求；若要求的是 90%，SGLang 的 1/s 点也达标。三轮不足以保证生产服务达到所需置信度，不能把这里的最大数值直接写进 SLA。

为什么一次小超时影响这么大？假设一条链有 16 步、每步独立且同样有 99% 的概率达标，那么全部达标概率是 0.99^16 ≈ 85.1%；每步只有 95%，则是 44.0%。若每步是 99%，但链变成 53 步，全部达标也只约 58.7%。这些只是解释乘积效应的算例，不是 TraceBench 的测量模型：真实请求的长度、等待和拥塞常有相关性，失败还可能集中到同一类 episode。主数据集中的 16 步中位数也不同于开环筛出的短任务子集。

## 五、前缀复用不是“锦上添花”：一个真正的控制实验

为区分缓存和链形状，TraceBench 把同一组开环任务的 token 命名空间改为每条请求独立，保持依赖、输入与输出长度以及工具间隔，故意消掉前缀共享。在两条固定配方上分别比较：

| 2 episode/s | 正常复用机会 | 私有前缀 | 降幅 |
| --- | ---: | ---: | ---: |
| SGLang，合格 tok/s/GPU | 423.4 | 128.7 | 69.6% |
| vLLM，合格 tok/s/GPU | 59.8 | 12.4 | 79.2% |

P99 TTFT 分别由 25.74 → 110.45 秒和 11.03 → 29.46 秒。两组的请求中位数仍为 629。这是比“随机生成几千条长短 prompt”更有价值的控制：长度分布一样，却删掉了工程上真实可用的共享历史。它还不等于关掉某个 KV 算子：数据内容改变后，自然投机接受等也可能变化；各引擎调度之间的差距不能全归给缓存。更干净的后续消融应该固定 token 输入，并在同一引擎比较前缀缓存开关与路由、容量限制。

## 六、如何拿去做自己集群的验收

建议一个最小但能定位瓶颈的压测矩阵。

1. **先对齐合同**：固定权重 fingerprint、精度、并行、设备与主机、输出预算、上下文窗口、采样与 DSpark 策略；记录最大活跃请求以及实际接受长度。不同预设可作为部署对照，某一参数的收益则要单变量消融。固定 C1 或同时压缩工具时间的回放适合做解码下限，不可当作全部容量结果。
2. **从真实链的形状出发**：开环分别扫 episode/s、突发系数、上下文长度、前缀复用与工具等待时间；同时测试并行分支、失败重试、上下文压缩。每档固定任务集合、随机配对顺序并保留排空，报告到达与完成数、延迟丢失证据和客户端实际派发偏差。
3. **测系统也测交付**：看 TTFT P50/P90/P99、TPOT/ITL 尾部、队列长度、首字等待阶段、模型接受长度、HBM/Host 实际占用与缓存命中字节、被抢占请求和重算 token。并列报告原始 tok/s、联合门槛达标 token/s、整链延迟达标 episode/h、能耗和总成本。
4. **另跑有真实验收器的任务**：同一模型/工具/沙盒、真实输入与返回结果，测正确性、最终任务通过、超时/重试/安全失败。最终可以把“正确且在时限内完成的任务/节点小时”作为运营目标。TraceBench 的匿名回放不能给这一列填数。
5. **把尾部归因落到对照上**：同 engine/kernel 逐次改变 admission、shortest-prefill-first、公平队列与缓存预算。特别检查长任务是否因为反复被短请求插队而超时，以及工具等待让会话再次入队时的公平性；仅从 P99 反转不能确定原因。

此前[赤兔 950DT 低延迟解码分析](https://ai-v5.github.io/LLMNews/2026/12/16/chitu-950dt-deepseek-low-latency/)已解释为什么固定接受率的 AgentX 回放与自然解码要分开；[Skydive 分析](https://ai-v5.github.io/LLMNews/2026/12/20/skydive-realtime-desktop-inference/)则讨论局部响应为何不等于完整任务耗时。TraceBench 新增了对多轮依赖的可复算开环证据，让容量决策有一条独立于模型智能和单步 token/s 的指标。三者是互补证据，不能把不同硬件、接受率及负载直接横比。

## 七、如何复核这次数据

从上游固定版本 checkout 后，可以通过 `uv run --python 3.12 --script experiments/deepseek_1214/reproduce.py` 在没有 GPU 和模型权重的机器上复核存档测量与图表（首次运行可能需要下载 Python 和绘图库）。本文独立读取 [CSV](https://github.com/ParticleAI/tracebench/blob/14cecc7c0c2f8a08d013eb9d9850755b3d011932/experiments/deepseek_1214/published/metrics.csv)，按引擎、负载类型、开始速率分组，并只保留 `paired_valid=True` 的行；根据 [capacity.py](https://github.com/ParticleAI/tracebench/blob/14cecc7c0c2f8a08d013eb9d9850755b3d011932/tracebench/capacity.py) 核对评分与分母。未执行上述全量检查程序或重新进行 GPU 测试。

这里真正应该带走的，不是一条新的引擎排行榜。一个报告里的 GPU 可以越来越忙，而用户手里的 Agent 完整任务却越来越慢、越来越难准时。只有把**工作量、请求依赖、质量验收和时延合同**摆到一起测，算力容量才有明确的交付含义。
