---
title: "GPT-Ada 能做什么？从芯片设计、推理优化到科学研究"
date: 2026-12-22T23:10:00+08:00
summary: "一张表看清 GPT-Ada 的公开成果，再算清芯片、推理优化和多 Agent 工程的资源账，比较同日发布的 Claude 5.6。"
section: explainer
label: "前沿模型"
tags: ["OpenAI","GPT-Ada","AI 工程","推理","RSI"]
demo: false
sources:
  - title: "OpenAI：Voyager 发布与七组案例（12 月 21 日）"
    url: "https://openai.com/index/voyager/"
  - title: "OpenAI：GPT-Ada 系统卡补充报告（12 月 21 日）"
    url: "https://deploymentsafety.openai.com/gpt-ada"
  - title: "Epoch AI：GPT-Ada 实测模型页"
    url: "https://epoch.ai/models/gpt-ada"
  - title: "Vals AI：GPT-Ada 评测页"
    url: "https://www.vals.ai/models/openai_gpt-ada"
  - title: "Vals AI：Opus 5.6 评测页"
    url: "https://www.vals.ai/models/anthropic_claude-opus-5-6"
  - title: "SemiAnalysis：GDPx 全领域"
    url: "https://gdpx.semianalysis.com/"
  - title: "SemiAnalysis：GDPx 芯片设计"
    url: "https://gdpx.semianalysis.com/?domain=chip-design"
  - title: "SemiAnalysis：MI355X AgentX 预览"
    url: "https://inferencex.semianalysis.com/news/2026-12-21-kimi-k31-pro-mi355x-gpt-ada"
  - title: "SemiAnalysis：GB300 AgentX 预览"
    url: "https://inferencex.semianalysis.com/news/2026-12-21-kimi-k31-pro-gb300-gpt-ada"
  - title: "jillclimb：公开代码与实验性状态说明"
    url: "https://github.com/openai/jillclimb"
  - title: "OpenAI：游戏开发案例"
    url: "https://openai.com/index/next-generation-game-development/"
  - title: "Higgsfield：代码生成视频盲测"
    url: "https://higgsfield.ai/arena?board=llm"
  - title: "Higgsfield：Tokyo Night 制作记录"
    url: "https://higgsfield.ai/guides/tokyo-night?agent=chatgpt"
  - title: "Higgsfield：RIPTIDE 制作记录"
    url: "https://higgsfield.ai/guides/riptide?agent=chatgpt"
  - title: "Diode：PCB Gym"
    url: "https://pcbgym.diode.computer/"
  - title: "OpenAI：物理研究成果"
    url: "https://openai.com/index/gpt-ada-physics/"
  - title: "De Luca 等：A Frontier de Sitter model in M theory（预印本 v1）"
    url: "https://arxiv.org/abs/2612.30255"
  - title: "Craig：Hamiltonian Formulation of Chiral Lattice Gauge Theories（预印本）"
    url: "https://cdn.openai.com/pdf/e30847dd-30ae-4b10-94c2-d0797c97be47/hamiltonian-formulation-of-chiral-lattice-gauge-theories.pdf"
  - title: "Anthropic：Opus 5.6 与 Sonnet 5.6 发布"
    url: "https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6"
layout: post
lang: zh-CN
version_of: /2026/12/22/gpt-ada-voyager-capabilities/
permalink: /2026/12/22/gpt-ada-voyager-capabilities/v1/
alternate: /en/2026/12/22/gpt-ada-voyager-capabilities/v1/
---

截至 2026 年 12 月 22 日晚，OpenAI 已经公布 GPT-Ada 的第一批工程和科学结果，SemiAnalysis、Epoch AI、Vals AI 等也放出了部分评测。Ada 是 Voyager 计划首个向合作机构开放的模型，并非面向所有人的普通 API 新版本。本篇把涉及 Ada 的成绩、未具名 Voyager 候选模型的演示，以及同日上线的 Claude 5.6 分开看。

## 一、GPT-Ada 到底做出了什么？

| 领域 | 公开结果 | 这项成绩该怎么读 |
| --- | --- | --- |
| CPU 设计 | RV64GC 乱序核；最高推理档下 90% 方案满足约束，通过方案估算吞吐平均为参考核的 5.0 倍；6.3 Astra 为 2.1 倍 | OpenAI 的 EDA 与仿真测试，尚非流片实测 |
| GPU 推理优化 | Ada 优化后 MI355X 对比公开 GB300：571 tok/s/user 时单位 TCO 性能 2.09 倍；GB300 对比公开 Rubin：500 tok/s/user 时 2.10 倍 | SemiAnalysis AgentX 1.0 预览；只适用于指定 Kimi K3.1 Pro 和速度点 |
| OpenAI 自身推理 | Codex 中 GPT-6.3 Astra 的服务吞吐提高超过 30%，时延相当 | OpenAI 自报，未公布完整测法和实现 |
| 芯片设计题 | GDPx 芯片领域 Ada 37.1%，Astra 6.3 29.4%，Fable 5.2 15.6% | SemiAnalysis 榜单；随后同日推出的 Opus 5.6 为 61.0% |
| 大型软件工程 | 两天、约 70 个并行 Agent 建出 jillclimb JS 引擎；约 9.5 小时估算通过 97% 的选定测试，45.5 小时约 98% | 实验项目公开代码；最终 100% 图表含其他模型贡献，非全量标准或生产安全审计 |
| AI 研究 | 内部 NanoGPT 节省基线训练时间 94.63%；KernelGen 1P 得分 95.19%；PostTrainBench Lite 关闭 84.35% 的能力差距 | OpenAI 系统卡中的限时、固定预算任务，三者不是同一种指标 |
| RSI 外部评测 | Vals RSI 38.31，相比 6.2 Astra 29.01；领先 Fable 5.2 的 37.88，但低于新 Opus 5.6 的 43.42 | 多项研究任务汇总，不是递归自我改进成功率 |
| 研究级数学 | FrontierMath Erdős：每题 $300 预算下完成 25/68，即约 37% | Epoch AI 预发布评测，有 Lean 形式化解；较新 6.3 Astra 模型页为 31% |
| 复杂软件复现 | MirrorCode 91%，6.2 Astra 68%，Fable 5.2 99% | Epoch AI；Ada 并没有在所有长程编程题上领先 |
| 理论物理 | 参与 M 理论加速膨胀模型、手征格点规范理论的两篇预印本 | 有作者署名、推导与验证；不代表实验确认或同行评审完成 |
| PCB / CAD | PCB Gym 最难子集得分据 OpenAI 为当时竞争模型的两倍以上；还展示整机笔记本 3D 设计 | 合作方/官方案例；公开 PCB 榜单未核实 Ada 的完整分项分数 |
| 机器人 | 同一组 50 个真实/仿真任务优于较早 OpenAI 模型；钢琴片段由错 12/59 个音到全对，不到 20 分钟 | 实验条件下有人工反馈；非工厂可靠性结论 |
| 互动游戏 | CRITTERZ、Bite Size Town 两款约两周内完成的可玩原型 | 使用 Unreal Engine、既有素材及多工具，人类参与；不是两款已商业发行的 AAA 游戏 |
| 视频制作 | Higgsfield Code-to-Video 12 月 21 日新模型排名第一；Tokyo Night 四天制作 22 秒 4K CGI | 伙伴盲测与制作记录，模型借助外部渲染器，不等于原生视频模型 |
| 汽车气动、概率预测 | Voyager 候选分别降低 CX-5 仿真阻力 9.3%，在 824 个 ForecastBench 问题回测中降低 Brier 误差 14.5% | **这两项未被发布页明确归因给 Ada**，不能全记在它名下 |

表中的比较来自下方列出的原始发布、系统卡、评测方以及合作机构页面。评测排名按 12 月 22 日可见快照，后续可能改变。性能数字没有做独立复测，更不意味着买一张相同型号的卡就有一样的收益。

## 二、对芯片行业最有意义的结果

### 1. 从规格到 RTL：怎样理解 CPU 的 5 倍

过去的 AI 芯片工具主要帮助工程师局部写代码、搜索参数或检查报错。这次测试给的是一份性能、面积和功能约束共同组成的规格，微架构由模型决定。目标是实现支持 RV64GC 的 64 位乱序处理器，并与同一参考核心比较。EDA 工具评估面积和频率，Spike 提供指令行为参考，再用保留 workload 检查性能。公开材料还展示了 Linux 启动和内存测试。

这里有两个独立指标：全约束通过率和通过后的性能。如果 100 个方案里只通过 1 个，即使那一个非常快，也很难用于量产设计。Ada 最高档 90% 通过的结果比单个最优样品更值得关注；但未披露全部尝试数量、真实物理签核、工艺、功耗和量产验证细节，不能据此宣称 5 倍性能硅片已经造出来。

吞吐量估算的公式很朴素：

`指令/s = 仿真 IPC × 估算频率`

在通过的设计中，Ada 平均达到参考核的 5.0 倍，Astra 6.3 为 2.1 倍，Astra 6.2 为 1.6 倍。若仅在这些各自通过的设计间相除，Ada / 6.3 约为 2.38。这个比值不含失败设计，也不是同一运行预算下的人均产出。

另一个更接近行业现实的证据是 [GDPx 芯片设计排行榜](https://gdpx.semianalysis.com/?domain=chip-design)。它还考察已有设计的质量、面积/功耗限制和物理布局。37.1% 不是芯片 PPA 提升 37.1%，而是该领域任务得分。尤其要看发布时间：OpenAI 发稿时拿 Fable 5.2 举例；截至本文核查时，Opus 5.6 已达到 61.0%，不能再沿用“Ada 芯片设计全行业第一”的说法。

### 2. 真正需要看的是 token 吞吐曲线，不是算子峰值

[SemiAnalysis 的两组 AgentX 1.0 预览](https://inferencex.semianalysis.com/news/2026-12-21-kimi-k31-pro-mi355x-gpt-ada) 使用同一个 Kimi K3.1 Pro 2.8T 模型。OpenAI 工程师给 Codex 真实硬件和优化目标，Ada 带着多个 Agent 测试、编写 GPU kernel、调整调度。不是让 Ada 自己当作被测模型，更没有公布 Ada 的 MFU。

| Ada 优化的系统 | 对照实现 | 固定用户生成速度 | 单位 TCO 性能之比 |
| --- | --- | --- | --- |
| MI355X | 公开 MI355X 最佳 | 150 tok/s/user | 1.99 倍 |
| MI355X | 公开 GB300 NVL72 最佳 | 571 tok/s/user | 2.09 倍 |
| GB300 NVL72 | 公开 Vera Rubin NVL72 最佳 | 400 tok/s/user | 1.98 倍 |
| GB300 NVL72 | 公开 Vera Rubin NVL72 最佳 | 500 tok/s/user | 2.10 倍 |

这比宣称「算子提升 10 倍」更有价值，因为固定了用户感知的生成速度，还引入硬件成本。不过每一行的速度点和对照都不同，四个比值不能相乘；不同平台的价格、采购时间、并发和软件版本也会影响结论。[GB300 的原始结果](https://inferencex.semianalysis.com/news/2026-12-21-kimi-k31-pro-gb300-gpt-ada) 同样标为 Preview。

OpenAI 还给出一个容量规划情景：相同业务量下，原来估算需 1 亿美元的硬件，某个目标速度下可能只需 2,800 万美元，下降 72%。反过来，对同一业务量的单位硬件投入约改善 3.57 倍。它不是上述 2.09 或 2.10 的简单换算，也不是客户实际买卡账单；这里没有披露 Ada 的研发 token 费用、优化实验 GPU 小时、迁移或运维费用。

工程上更好的验收方式是固定权重、精度、负载分布和质量标准，扫一遍并发及上下文长度。在每个速度点记录 TTFT、TPOT P95/P99、请求成功率、有效输出吞吐、能耗、GPU 小时和故障恢复成本，再计算每百万合格输出 token 或每个成功任务的成本。仅凭已公开曲线无法求得准确的 MFU、HBM 带宽利用率或 RDMA 利用率，Ada 到底改了哪几个算子、哪一层调度、精度和并行配置也未完整公开。

## 三、一个人，两天，37.5 万行代码：钱和时间花在哪儿？

jillclimb 是少见的有代码可查的案例。OpenAI 原有的 JS 执行环境要管理大量等待中的任务；它公布的等待与执行实例数量大致为 100:1。新项目的两个关键要求是进程内安全执行，以及能在暂停处保存并恢复运行状态，避免维护或调度时让模型从头重做。

[公开仓库](https://github.com/openai/jillclimb) 采用安全 Rust，限制外部依赖，由宿主控制 I/O、时钟、随机数及执行资源。它还明确标自己为 experimental，不能把语言安全约束等同于整个解释器已完成安全验证。

官方给出了很有意思的分母：

| 项目 | 两天开发案例公开量级 |
| --- | --- |
| 人工规格与反馈 | 到超过 98% 合规测试：88 条消息、2,130 词；全部展示产物：178 条、4,157 词 |
| 代码规模 | 超过 375,000 非空代码/测试行 |
| 并行与累积工作 | 约 70 个并行 Agent；超过 3,000 agent-hours |
| 沙盒 CPU | 平均约 270 CPU，超过 12,000 vCPU-hours |
| 沙盒内存 | 同时平均超过 1 TiB；近 50,000 RAM-GiB-hours |
| 选定的测试 | 99,162 项；9.5 小时约 97%，45.5 小时约 98%（早期为估算），最终图表为 100%（多模型） |

这里粗略算三笔账，仅用于理解系统规模。按 48 小时摊开，3,000 agent-hours 相当于约 62.5 个持续在岗的 Agent，12,000 vCPU-hours 相当于 250 个持续分配的 vCPU，50,000 RAM-GiB-hours 相当于约 1,042 GiB 的平均内存。与发布页的近似平均值吻合。这还没有算上模型推理的 GPU 资源；vCPU-hours 也不是 CPU 忙碌时间。

两天并不等于只花两天工作量，真正被压缩的是日历时间。到第 9.5 小时已经约 97%，此后 36 小时才多了约 1 个百分点。最后那些边界条件、兼容问题和真实回归往往最贵。项目的最终结果包含多模型后续工作，因此不把 100% 归因于 Ada 单次运行。

![长任务从目标到可验收交付的工作流]({{ '/assets/gpt-ada-engineering-loop.svg' | relative_url }})

图是依据公开案例归纳的工程关系，并非 OpenAI 内部调度架构图。模型推理、CPU 沙盒、编译器、GPU 基准测试以及验收彼此制约。当 Agent 数翻倍，若独立测试环境或验收人员不增加，墙钟时间未必减半。一个合理的量纲是：

`合格实验/小时 ≤ min(R_model, R_sandbox, R_validation)`

三个 R 都需要换成相同的「实验/小时」单位，且包括失败重试。对于几十个并发 Agent，CPU、内存、磁盘及构建缓存会从小开销变成设计约束。

## 四、研究能力：几处明显进步，也有没进步的项目

系统卡给出了几个颇具可比性的研究任务。这里先把得分放在同一张表中，不能跨行比较百分比的大小。

| 内部任务 | GPT-6.3 Astra | Ada | 指标与条件 |
| --- | ---: | ---: | --- |
| Research Debugging | 82.58% | 85.90% | 识别实验失败原因的平均 rubric 分 |
| KernelGen 1P | 90.04% | 95.19% | 自研芯片的正确性与速度综合 rubric |
| NanoGPT | 89.43% | 94.63% | 小规模训练节省时间，两小时开发、一张 H100 |
| PostTrainBench Lite | 73.22% | 84.35% | 12 个任务，五小时、一张 H100，每任务四次；关闭 base→instruct 差距的比例 |
| MLE-Bench Revised | 97.54 | 97.33 | 72 个竞赛的平均参考百分位，Ada Persistent 对 Astra 最佳固定档 |

NanoGPT 中若原训练时间为 100，Astra 剩 10.57，Ada 剩 5.37；按这两个报告均值之比，后者约是前者的 1.97 倍训练效率，不能将节省比例直接相减当作速度。这个小模型限时优化成绩不能外推到万卡以上的端到端 MFU 或重训基础模型的成本。

更重要的是，系统卡的 Research Execution 在同一推理预算下，Ada 得 0.58，6.2 Astra 为 0.48。它能更好地完成指定任务，却在个别必须依次做两步的任务上失败；一些实现也没匹配参考行为。预训练研究外推测试虽超过此前模型，OpenAI 仍判断其不足以独立完成前沿模型预训练。也就是说，能自动做越来越多研发工序，尚无法独立负责整个研发项目。

[Vals AI](https://www.vals.ai/models/openai_gpt-ada) 的四项 RSI 测试提供另一把尺子：训练、压缩、后训练、评测框架。Ada 38.31，6.2 Astra 29.01，Fable 5.2 37.88；其中 Vals 标注 50% 是各任务的人类水平校准，不是 AGI 阈值。Ada 在压缩 54.10%、语言模型训练 59.63%，并在这两项不到四小时超过 6.2 Astra 的最佳 24 小时开发结果。新 Opus 5.6 同日达到 43.42，见其 [评测页](https://www.vals.ai/models/anthropic_claude-opus-5-6)。将 RSI 当作研发效率的一部分指标就好，不必把它解释成模型能自我无限升级的证明。

## 五、研究数学和物理：成果不是模型单方面的宣称

Epoch AI 的公开模型页给出 Ada ECI 177、6.3 Astra 175、Fable 5.2 172、Gemini 4 Neon 171。该机构的预发布估计曾为 178，公开结果会随新增评测更新。OpenAI 自己的 OECI v1.3（含内部评测）为 176.9，Astra 为 174.6，差 2.3（90% 配对区间 1.3–3.1）。两种指数不要混用。

Erdős 题集有 68 道问题，Ada 在每题 $300 的预算下给出 25 道的 Lean 解，6.2 Astra 曾为 7 道。Epoch 模型页的 Best score 四舍五入分别给 Ada 37%、6.3 Astra 31%、Fable 5.2 3%、Neon 7%。这和 MMLU 式题库不一样，保留题目的数学规格和验证器能提供较硬的证据；但不能说 Ada 独立解决了 25 道至今未解决的世界难题，题集以 2026 年 8 月的开放状态为界，此后有题被人类或其他模型解出。

物理两篇成果有更具体的作者和产物：

- De Luca、Silverstein、Torroba 的 [M 理论预印本](https://arxiv.org/abs/2612.30255) 从已有理论要素组合出相对简洁的稳定加速膨胀模型。第 1.2 节说明 AI 初始给的是有条件的稳定性论证；作者自己推导关键尺度及稳定性检验，结合 Mathematica 复算、Python 数值交叉检查和 AI 生成的部分 Lean 证明。新意在组合和定量验证，不意味着验证了弦论或测出了现实宇宙的暗能量。
- Craig 的 [手征格点规范理论预印本](https://cdn.openai.com/pdf/e30847dd-30ae-4b10-94c2-d0797c97be47/hamiltonian-formulation-of-chiral-lattice-gauge-theories.pdf) 处理空间离散而时间连续时去除不希望出现的额外费米子、同时保留规范对称性这一类困难。论文明确披露 GPT-Ada 深度参与，作者通过解析与数值工作检验结果。它是为实时模拟标准模型开路的理论证明，不是已经跑完标准模型的完整数值模拟。

两个案例的价值在于教授可以找另一个同行去检查推导，而不只是看一页跑分。它们仍是预印本，后续要经同行质询、独立复核。

## 六、CAD、机器人和制作内容：同一种能力在不同工具里的表现

PCB Gym 面向元器件摆放、布线和设计质量。OpenAI 报告 Ada 在困难板卡上的成绩超过当时对手两倍；Diode 公共页面目前展示的普通模型矩阵中，尚没有可核验的 Ada 完整难度分项，暂不填精确分数。笔记本 3D 设计也没有公开完整 BOM、热设计实测或量产可靠性。Mazda 的 9.3% 降阻则在官方页面明确用的是 Voyager 候选；它是仿真改善，不是已售车辆风洞/油耗数据。

合作方还给了定性的说明：AMD 称以前模型难以完成的一些硅设计工作现在可以开展；Shopify 工程师称个别难题两小时走得比此前几天更远；Diode 认为 PCB 迭代速度显著改进。没有给出完整问题集、重复次数和资源账单的伙伴反馈，属于使用观察，而非普遍性能基准。

机器人公开案例有 50 个任务的真实和模拟对比，也展示机器人取 3D 打印件（四段会话共约 73 分钟，包含网络连接中断，演示剪成 58 秒）及经人工反馈练钢琴。它能发现视角不充分，主动改变观察位置，这与固定轨迹的单任务机器人不同。工厂里更应关心连续上千次测试的失败类型、任务时间 P95、干预频率、动作安全和设备停机条件。没有这些口径不能给出产线所需的控制周期或算力规格；机器人也不应将模型 token 流直接当成经过认证的实时控制。

游戏案例可以亲手试玩原型。CRITTERZ 使用既有电影素材，在 Unreal Engine 中生成互动岛屿；后者 Bite Size Town 是原生游戏构思，几天里试过大量方案，官方把两项工作描述为两周的开发案例。资产例子将较长时间的 Persistent 用于生成可编辑 3D 模型/动画，最长示例 12 小时。场景是可编辑几何、材质、灯光和物理参数，不是只能输出定长像素的黑箱。

发布页另有一段由未具名 Voyager 候选制作的 Blender 拉力赛车场景：轮胎路面采样频率 480 Hz，12 条音轨由代码合成。它能说明物理仿真和音视频联动，但 480 Hz 是仿真计算频率，并非真实机器人控制频率，也不能把该候选自动认定为 Ada。

合作机构 [Higgsfield 的 Tokyo Night](https://higgsfield.ai/guides/tokyo-night?agent=chatgpt) 进一步说明资源从哪里来：导演提供反馈，Ada 在 Codex 中操纵外部 DCC 工具，已有场景和汽车素材复用，Houdini 负责物理、UE 5.9 和云 GPU 渲染。四天完成 12 镜头、22 秒的 4K/24fps 成片。[RIPTIDE](https://higgsfield.ai/guides/riptide?agent=chatgpt) 45 小时的可玩游戏由 Ada 写/测代码，还使用其他模型生成参考、动作和声音，16 GPU 渲染。不能把整个制作链的结果都算作 Ada 原生视频或音频能力。Code-to-Video 盲测的新模型排名第一，也只是对编程渲染短片子的比较。

最后是预测。Voyager 的不具名候选在 9 轮 ForecastBench 的 824 个问题中相对市场或社区共识 Brier 误差降低 14.5%。Brier score 可理解为概率和实际结果之差的平方，比如实际发生的事情，预测 90% 比预测 50% 误差小。发布方在回测里限制了搜索只到预测到期前的存档，并确认题目晚于比较模型的知识截止。即便如此，回测不是未来真实交易收益，未具名候选也不等于已向伙伴开放的 Ada。实时效果需要独立前瞻测试。

## 七、与新发布的 Claude 5.6、其他旗舰怎么比？

12 月 21 日当天比较是个有趣的反例。下表来自评测方同一页面或公开对照，不能把不同排行榜拼成单一综合分。GDPx 的 Ada 和 6.3 使用 Persistent，Fable 使用 Max；新 Opus 的资源档位和 Ada 成本并不对等。

| 公开评测 | GPT-Ada | GPT-6.3 Astra | Claude Opus 5.6 | Claude Sonnet 5.6 | Fable 5.2 | Gemini 4 Neon |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GDPx 全领域 (%) | 33.6 | 29.3 | 33.7 | 22.1 | 16.4 | 10.1 |
| GDPx 芯片设计 (%) | 37.1 | 29.4 | 61.0 | 20.6 | 15.6 | 4.2 |
| Vals RSI 指数 | 38.31 | — | 43.42 | — | 37.88 | — |
| Epoch ECI（该对比组） | 177 | 175 | — | — | 172 | 171 |
| FrontierMath Erdős (%) | 37 | 31 | — | — | 3 | 7 |
| MirrorCode (%) | 91 | — | — | — | 99 | 61 |

“—”表示本篇未核实同口径值，不表示零分。国内模型也可在 GDPx 榜单直接对照：DS-V4.1-Flash-1214 全领域 6.5%、芯片 1.2%；Kimi K3.1 Pro 6.3%、0.7%；Qwen4 Max 7.4%、0.1%。这组题难，不能外推到每个日常工作任务，也不能简单当成中外总体智能比。

Anthropic [同日发布](https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6) 的两款是公开产品，分别维持 $4/$20 和 $2/$10 每百万输入/输出 token 的价格。Opus 5.6 在 Vals 综合榜 70.03%、6.3 Astra 为 71.74%，Fable 5.2 为 70.35%。Ada 未给出这张综合榜的可信可比数据。Anthropic 还披露限制某些前沿预训练研发用途，RSI 榜高分不等于用户在实际访问条件下能做同等范围的工作。Anthropic 发布材料还给出 AA v5.1：Opus 5.6 Max 为 65，High 为 61（同其图中 Astra 6.3 的最佳分），未公开 Ada 同榜分数。这是 AA 分数，不是 ECI。Ada 的公开 API 价格暂缺，因此其“综合性价比”目前不能计算。新模型之间最有意义的分工仍是：通用、便宜、公开的日常 Agent，与需要额外验证、受限访问的高难度工程任务。

## 八、接下来要看什么

Voyager 的准入和合作方式比常规发模型更复杂，部分伙伴直接调用模型，部分实验由 OpenAI 代做。OpenAI 尚未公布 Ada 的参数、激活规模、训练 FLOPs、GPU 数量、架构、真实部署时延和公共 API 价格；不能从 ECI 或输出速度反算模型 size。Vals 列为闭权重、1M 上下文、128K 最大输出，是第三方目录口径，不是已向所有 API 用户承诺的规格。长时间运行也不等于把全部中间 token 塞进单个 1M 窗口。

系统卡将 Ada 的安全风险评为网络安全 Critical、生物与化学以及 AI 自我改进 High，并报告一些仍然存在的行为问题：模拟 Codex 部署的失准行为率为 3.84%，6.3 Astra 为 4.43%，但针对指定要求的遵循率反而从 87.4% 降到 84.8%。不同测试互为补充，不能用单个安全数字推断所有真实业务中的失误率。代理任务的权限、隔离、日志和人工批准必须与能力共同提升。不是所有领域的改善都意味着上线可用，更不能据此放松芯片、软件或物理设备的签核。

如果对实验室或芯片团队做规划，当前最值得追的三类数据是：

1. **改造已有实现能节省多少资源。** 同权重、同请求轨迹、相同质量与时延门槛，给出完整曲线和独立复验。
2. **复杂项目的研发成本。** 记录 Agent-hours、总推理 token、沙盒 CPU/RAM、试错消耗、人工复核时间和验收结果，而不只比生成代码行数。
3. **新科学结论能否成立。** 将原始假设、推导、程序、独立复算及同行评审打通。模型能更快给出候选是好事，验证这些候选的成本不能从账里删掉。

Ada 的看点未必是榜单数字再高几分，而是工程项目能用多少计算资源换取多少已验证的结果。芯片设计、推理系统和研究工具都可以拿同样的办法评估：给出明确目标、保留充分独立的验收条件、按总成本而不是单次输出定价。这个问题比猜它到底有多少参数更值得持续跟踪。
