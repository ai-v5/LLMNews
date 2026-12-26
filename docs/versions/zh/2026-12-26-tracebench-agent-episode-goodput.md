---
layout: post
lang: zh-CN
permalink: /2026/12/26/tracebench-agent-episode-goodput/v2/
version_of: /2026/12/26/tracebench-agent-episode-goodput/
alternate: /en/2026/12/26/tracebench-agent-episode-goodput/v2/
title: "Agent 推理：token 跑得更快，任务却更难按时交付"
date: 2026-12-26T05:32:00+08:00
summary: "复算 TraceBench 的 1214 双引擎数据，拆解请求与整链延迟达标率，寻找真正的任务交付容量。"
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
---

每秒生成更多 token，时延达标的 Agent 任务反倒更少。ParticleAI 在 12 月 23 日公开的 TraceBench v1.0.0 提供了一次可以核算的对照：以下采用固定版本的 CSV 与评分代码复算，证据截至 2026 年 12 月 26 日 05:32（北京时间），没有另外跑 GPU 或测量真实任务的智能。

## 整链交付的峰值来得更早

一台八卡 B200 主机，两组各四卡，以不同部署配方运行 DeepSeek-V4.1-Flash-1214；每秒启动两条 coding episode 时，SGLang 的 P90 首字延迟为 1.38 秒，vLLM 为 8.73 秒，到了 P99 顺序颠倒：25.74 秒对 11.03 秒。

前者约有 91.2% 的请求同时满足首字和后续生成的延迟要求，**整条 episode 每次必要调用都达标**的却只有 53.1%，另一组对应 16.7% 和 4.2%。合格的含义限于依赖链时延达标，模型正确率不在该项评分之内。

五档负载的复算结果更有意思：每秒启动四条 episode 时，SGLang 每卡合格 token/s 最高，约 442，而每卡每小时合格 episode 的峰值（约 701）出现在每秒只启动一条时。

两组配方的并发准入、Prefill 调度、显存比例与图配置不同，这份数据还不足以给引擎定出通用名次。Agent 压测应从单请求扩展到有依赖的 episode，做容量规划时把整链 goodput 和长尾摆在一起看。

## 一、Agent 的后一次请求带着前一次历史

模型先调用工具，拿到新结果再进入下一轮，这个顺序决定了后续请求何时出现。每次输入还要带回大量历史，工具通常只添少量 token。

![三步 episode 的请求依赖、缓存前缀和延迟闸门]({{ '/assets/tracebench-episode-flow.svg' | relative_url }})

TraceBench 从同一个免费推理入口收集了 25 个窗口、5,000 条顺序 coding episode，共 122,793 次请求；公开版以数字 token ID 保留请求长度、共享前缀、依赖与间隔，拿掉原始提示词、工具内容、真实任务语义和模型实际输出。

| 主数据集指标 | 中位数 | P90 | P99 |
| --- | ---: | ---: | ---: |
| 每条 episode 的请求数 | 16 | 53 | 129 |
| 每次输入 token | 65,344 | 159,713 | 298,724 |
| 每次输出 token | 318 | 1,703 | 7,391 |
| 上一次完成至下一次的间隔 | 2.59 s | 24.05 s | 235.06 s |

在 117,793 对相邻请求中，后一请求有 97.3718% 的输入 token 落在与前一输入相同的完整 64-token 前缀块中，以 256-token 对齐后为 97.2553%。两者仅差 0.1165 个百分点，但未匹配量相对原未匹配量下降 4.24%。至于 GPU 时间能否一并下降 4.24%，还得另外测。

**前缀相同只是复用机会**。最终能否命中要看缓存容量、路由、驱逐、块大小、工具间隔以及各层状态能否恢复。遭遇压缩、分支或上下文重建时，长任务的缓存行为也会不同。主集合不含分支（另有并行样本），而且筛选期第二周贡献了 71.9% 的样本，覆盖面与随机抽取的生产 Agent 有别。

合成 ID 本身可能改变 DSpark 命中、专家路由及停止行为，生成内容也未必吻合下一次输入中预录的历史，因此这套回放没有验收实际工具执行结果。

## 二、同机同模型，两套部署配方

两套部署来自各自的 AgentX 24-client 点，固定 1214 权重 revision，每组四张 B200，在同一台八卡机器不同 GPU/NUMA 组上运行、由 loopback 直连；vLLM 0.35.0 与 SGLang 1.0.0 在合成输入和固定输出预算下都用五 token DSpark，接受率自然产生。

| 条件 | SGLang 配方 | vLLM 配方 |
| --- | --- | --- |
| 每组设备 | 4× B200 / TP4 | 4× B200 / TP4 |
| 同时运行序列上限 | 8 | 4（预分配 64） |
| 调度 | 短 Prefill 优先、8192-token chunk 等 | 自身固定 24-client 配方 |
| 公开测试对象 | 各自整套部署参数 | 各自整套部署参数 |

两组的调度、显存和图参数并未逐项对齐。[实验配方](https://github.com/ParticleAI/tracebench/blob/14cecc7c0c2f8a08d013eb9d9850755b3d011932/experiments/deepseek_1214/README.md)列出具体旗标。这个对照只能告诉读者整套部署的表现，还需要消融才能区分各个参数的作用。

研究采用两种负载，需要拆开看：

- **闭环**：固定客户数，前一条链结束后再推进新工作。16 客户、120 秒、间隔压缩 50 倍时，CSV 中位输出 throughput 为 877.6 对 645.1 tok/s/GPU，合格 token throughput 为 792.6 对 43.5。完成的请求中位数为 692 对 501。快的一组跑进了更多轮次，完成的请求集合自然不同。
- **开环**：从 256K 版本筛出较短的 383 条 episode（记录间隔合计不超过 20 秒、输出合计不超过 3,200 token），每轮无放回抽 96 条。按计划启动根请求，后续保留依赖与原始工具间隔，计时直至排空。每个速率有三组有效配对。2/s 指每秒启动两条 episode，与每秒两次模型调用是两种负载。

22 种设置各安排三轮，固定长度对照的一对数据及替代轮因客户端派发超时剔除后，剩下 65 对。下文选取公开 CSV 的 `paired_valid=True`，每轮单独算指标，再取三个配对轮的中位数，百分位也不跨轮混算。

## 三、P90 大幅改善，P99 却反转

看同时均匀启动 2 episode/s 的回放：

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

有效 TTFT ≤ 1.5 秒、后续 TPOT ≤ 20 ms 才算合格。评分把应当发送至实际派发的客户端等待计入 TTFT，CSV 百分位采用服务请求报告的 TTFT。TPOT 取后续可测 token 的平均间隔，无法反映最长单次间隔。缺有效流式计时的多 token 输出按评分规则可以标为未知，本表两类未知数均为零。

P90 降低 84% 的同时还有 25 秒级的 P99，短请求优先可能让少数长请求在队列中久等。缺乏单独改变调度策略的消融，shortest-prefill-first 和各项 KV 设置的影响仍未分离。两组缓存回执约 83.9% 和 84.8%，单看命中率也解释不了结果。

![启动速率、达标 token 与达标 episode 的关系]({{ '/assets/tracebench-goodput-curve.svg' | relative_url }})

继续加负载，两个峰值随即分开。

## 四、完整链交付量有自己的峰值

以下五个点均按固定间隔启动 episode 根请求，计入后续请求及排空时间；合格 episode 数按公开字段计算：

`合格 episode / 卡时 = episode_slo × episodes × 3600 / (seconds × 4)`

每轮代入后取三个有效轮的中位数，避免错配各列中位数。全部必要调用满足联合时延要求即合格，本实验对整条链的绝对耗时未另设上限。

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

由 1 增至 4 episode/s，SGLang 的合格 token/s/GPU 上升约 27.6%，合格 episode/GPU·h 却少了约 38.3%。整链达标率掉了 51 个百分点。若要求至少 95% 的 episode 所有调用达标，五个离散负载点中只有 0.5/s 的两套配方**中位数**满足；放宽到 90%，SGLang 的 1/s 也可满足，不过三轮样本尚不足以为生产 SLA 提供所需置信度。

乘积效应可以说明问题：一条 16 步的链，如果每步独立且达标概率均为 99%，全部达标概率就是 0.99^16 ≈ 85.1%；若每步为 95%，只剩 44.0%，即便保持 99%，53 步也仅约 58.7%。这只是算例，TraceBench 没有用它拟合测量：真实请求长度、等待、拥塞可能相关，失败也可能聚集在某些 episode。主数据集的 16 步中位数与开环的短任务子集也需分开。

## 五、拿掉共享前缀，长尾进一步恶化

保持开环任务依赖、输入输出长度和工具间隔，TraceBench 为每条请求分配独立 token 命名空间，去掉前缀共享后仍用两套固定配方测试：

| 2 episode/s | 正常复用机会 | 私有前缀 | 降幅 |
| --- | ---: | ---: | ---: |
| SGLang，合格 tok/s/GPU | 423.4 | 128.7 | 69.6% |
| vLLM，合格 tok/s/GPU | 59.8 | 12.4 | 79.2% |

P99 TTFT 分别从 25.74 → 110.45 秒、11.03 → 29.46 秒，两组请求中位数仍为 629。这种控制比随机生成几千条长短 prompt 更贴近工程问题，因为请求长度不变，只有可用的共享历史被拿掉。改变 token 内容也可能改变自然投机接受等行为，缓存和调度各自造成的差距尚未隔离。接下来应固定 token 输入，在同一引擎上调整路由、前缀缓存开关与容量限制。

## 六、给自己的集群设计验收矩阵

下面这组最小测试可以用来定位瓶颈：

1. **对齐合同**：固定权重 fingerprint、精度、并行、设备和主机、输出预算、上下文窗口、采样与 DSpark 策略，记录最大活跃请求及实际接受长度。整套预设可直接对照，某个参数要单变量消融。固定 C1 或压缩工具等待的回放只适合观察解码下限，尚不足以描述整机容量。
2. **还原调用链**：开环扫描 episode/s、突发系数、上下文长度、前缀复用和工具等待，加入并行分支、失败重试、上下文压缩。每档固定任务集合、随机配对顺序、保留排空，记录到达与完成数量、缺失延迟证据及真实派发偏差。
3. **单独计量交付**：记录 TTFT P50/P90/P99、TPOT/ITL 尾部、队列、首字各阶段、接受长度、HBM/Host 占用与实际缓存命中字节、抢占请求和重算 token。并列给出原始 tok/s、联合门槛合格 token/s、延迟达标 episode/h、能耗及总成本。
4. **验证真实任务**：同一模型/工具/沙盒跑真实输入输出，评估正确性、任务通过、超时、重试和安全失败。运营最终可以采用“正确且在时限内完成的任务/节点小时”，TraceBench 匿名回放没有这项数据。
5. **逐项拆解长尾**：在同 engine/kernel 逐次改变 admission、shortest-prefill-first、公平队列及缓存预算，查看长任务是否反复遭短请求插队或工具返回后失去公平性。P99 反转本身仅提供排查线索。

[赤兔 950DT 低延迟解码分析](https://ai-v5.github.io/LLMNews/2026/12/16/chitu-950dt-deepseek-low-latency/)区分固定接受率 AgentX 与自然解码。[Skydive 分析](https://ai-v5.github.io/LLMNews/2026/12/20/skydive-realtime-desktop-inference/)区分局部响应与整项任务耗时。TraceBench 则补上多轮依赖的可复算开环数据，提供独立于模型智能和单步 token/s 的容量指标。这三组材料彼此补充，硬件、接受率与负载各异，没有直接横向比较的条件。

## 七、公开 CSV 允许逐轮复核

checkout 上游固定版本，`uv run --python 3.12 --script experiments/deepseek_1214/reproduce.py` 可以在无 GPU、无模型权重的机器上复核存档测量和图表（首次可能下载 Python 与绘图库）。本文采用独立读取 [CSV](https://github.com/ParticleAI/tracebench/blob/14cecc7c0c2f8a08d013eb9d9850755b3d011932/experiments/deepseek_1214/published/metrics.csv) 的办法，按引擎、负载类型、开始速率分组，仅保留 `paired_valid=True`，以 [capacity.py](https://github.com/ParticleAI/tracebench/blob/14cecc7c0c2f8a08d013eb9d9850755b3d011932/tracebench/capacity.py) 核对评分和分母，没有执行全量存档检查程序或再跑硬件。

GPU 可以越来越忙，用户手中的 Agent 却越来越慢、越来越难准时；这份公开数据的用处远不止再做一张引擎榜单。把**工作量、请求依赖、质量验收和时延合同**一起放进压测，算力容量才真正对应可交付的任务。
