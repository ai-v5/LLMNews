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
editorial_version: v2
last_modified_at: '2026-12-26'
---

Ada 已经跨进芯片、推理系统和科学研究这些难度很高的工程领域，公开成果不少，适用范围却各有边界。截至 2026 年 12 月 22 日晚，OpenAI 披露了 GPT-Ada 的首批结果，SemiAnalysis、Epoch AI、Vals AI 等也公布部分评测。这个 Voyager 计划首个向合作机构开放的模型尚无面向所有人的普通 API。本篇逐项区分 Ada 的成绩、不具名 Voyager 候选的演示及同日上线的 Claude 5.6。

## 一、从 CPU 设计到科学研究，Ada 的公开成果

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

数字和案例取自下方列出的发布原文、系统卡、评测方及合作机构，榜单以 12 月 22 日可见快照为准。后续还会变动。性能均沿用公开报告，未经本站独立复测，同型号卡能获得多少收益仍须验证。

## 二、芯片设计和推理已经进入工程验证

### 1. CPU 的 5 倍估算吞吐来自规格驱动 RTL

过去的 AI 芯片工具多帮工程师写局部代码、搜参数和查报错。这次，模型接到涵盖性能、面积、功能的设计约束，自行决定微架构，与共同参考核比较。目标是实现支持 RV64GC 的 64 位乱序处理器。测试由 EDA 工具估算面积和频率，Spike 提供指令行为参考、保留 workload 检查性能。发布材料还展示 Linux 启动和内存测试。

设计通过率要与通过之后的性能分开算。100 个方案只通过 1 个，单个样品再快也难以指导量产。Ada 最高档 90% 通过比一项最优成绩更可贵。全部尝试数量、真实物理签核、工艺、功耗和量产验证尚未披露。5 倍目前仍是估算而非硅片成绩。吞吐估算如下：

`指令/s = 仿真 IPC × 估算频率`

Ada 在通过方案上平均达到参考核的 5.0 倍，Astra 6.3 是 2.1 倍，Astra 6.2 是 1.6 倍。对各自通过的设计相除，Ada / 6.3 约 2.38，失败项不参与计算，同一运行预算下的人均产出也未给出。

[GDPx 芯片设计排行榜](https://gdpx.semianalysis.com/?domain=chip-design) 进一步贴近行业实际，题目还涉及已有设计质量、面积/功耗约束和物理布局。37.1% 是这批题目的领域得分，绝非芯片 PPA 提升 37.1%。OpenAI 发稿时举了 Fable 5.2 的例子，到本文核验时 Opus 5.6 得分已达 61.0%。“Ada 芯片设计全行业第一”的评价已经站不住。

### 2. 推理优化要沿用户 token 速度曲线验收

OpenAI 工程师给 Codex 配置实际硬件和优化目标。Ada 率多个 Agent 测试、编写 GPU kernel 并调整调度。[SemiAnalysis 的两组 AgentX 1.0 预览](https://inferencex.semianalysis.com/news/2026-12-21-kimi-k31-pro-mi355x-gpt-ada) 中真正被测的是同一个 Kimi K3.1 Pro 2.8T，Ada 担任优化者，未报告其自身 MFU。

| Ada 优化的系统 | 对照实现 | 固定用户生成速度 | 单位 TCO 性能之比 |
| --- | --- | --- | --- |
| MI355X | 公开 MI355X 最佳 | 150 tok/s/user | 1.99 倍 |
| MI355X | 公开 GB300 NVL72 最佳 | 571 tok/s/user | 2.09 倍 |
| GB300 NVL72 | 公开 Vera Rubin NVL72 最佳 | 400 tok/s/user | 1.98 倍 |
| GB300 NVL72 | 公开 Vera Rubin NVL72 最佳 | 500 tok/s/user | 2.10 倍 |

固定用户感知的生成速度并比较硬件成本，比孤立的「算子提升 10 倍」有意义得多。各行的速度点和对照实现不同，四个比值无法相乘。平台价格、采购时间、并发与软件版本变化都可能改变排序。[GB300 的原始结果](https://inferencex.semianalysis.com/news/2026-12-21-kimi-k31-pro-gb300-gpt-ada) 也还是 Preview。

OpenAI 估算了一种同业务量的容量规划。某目标速度下硬件预算从 1 亿美元减到 2,800 万美元，下降 72%，单位硬件投入改善约 3.57 倍。这个场景独立于 2.09 或 2.10 的上述比较，尚无客户的实际买卡账单。Ada 的研发 token 费用、优化实验 GPU 小时及迁移、运维成本也没披露。

真正做验收，要在相同权重、精度、负载分布、质量要求下扫并发和上下文长度。逐个速度点记录 TTFT、TPOT P95/P99、成功率、有效输出吞吐、能耗、GPU 小时、故障恢复成本。再换算每百万合格输出 token 或每个成功任务花费多少。现有曲线尚不足以确定准确 MFU、HBM 带宽或 RDMA 利用率，具体变动的算子、调度层、精度和并行配置也有待公开。

## 三、37.5 万行代码的两天工期背后是一组并行资源

jillclimb 罕见地提供了可查代码。OpenAI 原有 JS 执行环境中，等待实例大约是执行实例的 100:1。新项目围绕进程内安全执行、暂停处保存和恢复状态展开，让维护和调度不用逼模型重新生成工作。

[公开仓库](https://github.com/openai/jillclimb) 以安全 Rust 编写、限制外部依赖，宿主负责 I/O、时钟、随机数和执行资源。项目自标 experimental，整个解释器的安全验证仍须独立完成。官方给出的分母可以用于资源测算：

| 项目 | 两天开发案例公开量级 |
| --- | --- |
| 人工规格与反馈 | 到超过 98% 合规测试：88 条消息、2,130 词；全部展示产物：178 条、4,157 词 |
| 代码规模 | 超过 375,000 非空代码/测试行 |
| 并行与累积工作 | 约 70 个并行 Agent；超过 3,000 agent-hours |
| 沙盒 CPU | 平均约 270 CPU，超过 12,000 vCPU-hours |
| 沙盒内存 | 同时平均超过 1 TiB；近 50,000 RAM-GiB-hours |
| 选定的测试 | 99,162 项；9.5 小时约 97%，45.5 小时约 98%（早期为估算），最终图表为 100%（多模型） |

按 48 小时粗算，3,000 agent-hours 约为 62.5 个持续在岗 Agent，12,000 vCPU-hours 约为 250 个持续分配的 vCPU，50,000 RAM-GiB-hours 约是 1,042 GiB 平均内存。这三笔与发布页的近似均值相吻合。推理 GPU 另计，vCPU-hours 计分配时间而非 CPU 实际忙碌时间。

项目压缩了日历时间，远没有把总工作量变成两天。9.5 小时达到约 97%，此后 36 小时才增加约 1 个百分点。处理那些边界条件、兼容问题、真实回归往往最耗时。最终 100% 是多模型后续工作的合计。

![长任务从目标到可验收交付的工作流]({{ '/assets/gpt-ada-engineering-loop.svg' | relative_url }})

上图归纳的是公开案例的工程关系，OpenAI 内部调度架构未公开。推理、CPU 沙盒、编译器、GPU 基准与验收相互制约。Agent 数翻倍而独立测试环境、验收人员不扩容，墙钟时间未必减半。可按这个量纲考察资源上限：

`合格实验/小时 ≤ min(R_model, R_sandbox, R_validation)`

三个 R 统一换成「实验/小时」，计入失败重试。达到几十个并发 Agent 时，CPU、内存、磁盘和构建缓存已经成为全局设计约束。

## 四、研究能力增长有快有慢

系统卡列出几项可比的研究任务，按每行的指标与实验条件分别读这些得分：

| 内部任务 | GPT-6.3 Astra | Ada | 指标与条件 |
| --- | ---: | ---: | --- |
| Research Debugging | 82.58% | 85.90% | 识别实验失败原因的平均 rubric 分 |
| KernelGen 1P | 90.04% | 95.19% | 自研芯片的正确性与速度综合 rubric |
| NanoGPT | 89.43% | 94.63% | 小规模训练节省时间，两小时开发、一张 H100 |
| PostTrainBench Lite | 73.22% | 84.35% | 12 个任务，五小时、一张 H100，每任务四次；关闭 base→instruct 差距的比例 |
| MLE-Bench Revised | 97.54 | 97.33 | 72 个竞赛的平均参考百分位，Ada Persistent 对 Astra 最佳固定档 |

把 NanoGPT 基线训练时间记为 100。Astra 剩 10.57，Ada 剩 5.37。这两个报告均值相除得到约 1.97 倍训练效率，直接减去节省比例得不到速度。限时小模型试验的边界止于这项任务，万卡以上端到端 MFU、基础模型重新训练成本仍需测算。

Research Execution 同推理预算下 Ada 得 0.58，6.2 Astra 为 0.48。指定任务做得更好，部分必须先后执行两步的任务以及一些参考行为仍然无法正确实现。预训练研究外推测试虽已超越旧模型，OpenAI 判断它仍不足以独立完成前沿模型预训练。自动化覆盖更多工序，完整研发项目却仍需人类负责。

[Vals AI](https://www.vals.ai/models/openai_gpt-ada) 从训练、压缩、后训练和评测框架四项评估 RSI，Ada 得 38.31，6.2 Astra 29.01，Fable 5.2 37.88；50% 对应各任务的人类水平校准，AGI 并无这个门槛。Ada 的压缩为 54.10%、语言模型训练为 59.63%，不到四小时便分别超过 6.2 Astra 最佳 24 小时开发结果；同日新 Opus 5.6 已达 43.42，见其 [评测页](https://www.vals.ai/models/anthropic_claude-opus-5-6)。这套 RSI 得分衡量部分研发效率，自我无限升级的能力需要另作验证。

## 五、数学和物理有可检查的推导与产物

Epoch AI 当前公开模型页给 Ada ECI 177、6.3 Astra 175、Fable 5.2 172、Gemini 4 Neon 171，预发布估计曾达 178，随着评测增加继续更新。OpenAI OECI v1.3 包含内部评测，自成体系，Ada 176.9、Astra 174.6，差 2.3（90% 配对区间 1.3–3.1）。

Erdős 题集的 68 道题，每题 $300 预算下 Ada 给出 25 道 Lean 解，6.2 Astra 此前为 7 道。Epoch 模型页 Best score 分别四舍五入为 Ada 37%、6.3 Astra 31%、Fable 5.2 3%、Neon 7%。比起 MMLU 式题库，保留数学规格和验证器带来更硬的证据。这 25 道题是否仍是世界未解难题、是否均由 Ada 独力解决，现有证据不足以判定。题集以 2026 年 8 月的开放状态为界，随后已有题被人类或其他模型解出。

物理方面已有两件署名明确的研究产物：

- De Luca、Silverstein、Torroba 的 [M 理论预印本](https://arxiv.org/abs/2612.30255) 把已有理论要素组合成相对简洁的稳定加速膨胀模型。按第 1.2 节，AI 起初给出有条件的稳定性论证，作者亲自推导关键尺度、检查稳定性，配合 Mathematica 复算、Python 数值交叉检查及 AI 生成的部分 Lean 证明。贡献在组合和定量验证，弦论真伪与现实宇宙的暗能量观测不在该成果范围内。
- Craig 的 [手征格点规范理论预印本](https://cdn.openai.com/pdf/e30847dd-30ae-4b10-94c2-d0797c97be47/hamiltonian-formulation-of-chiral-lattice-gauge-theories.pdf) 处理空间离散、时间连续时消去多余费米子又保持规范对称性的难题，披露 GPT-Ada 深度参与，作者以解析和数值检验结果，给实时模拟标准模型提供理论证明，完整数值模拟仍待完成。

同行现在有了可复算的具体推导和论文，远胜于仅拿一页模型跑分当证据；预印本仍需同行质询和独立复核。

## 六、CAD、机器人和内容生产都借力外部工具

在评估元器件摆放、布线和设计质量的 PCB Gym 中，OpenAI 给出的 Ada 困难板卡得分超过当时对手两倍，Diode 公开模型矩阵尚未提供可核验的完整难度分项，因此无法列精确分数。笔记本 3D 案例未公开完整 BOM、热设计实测或量产可靠性。Mazda 的 9.3% 降阻明确来自 Voyager 候选的仿真，量产车风洞和油耗证据另需采集。

AMD 称以前模型处理不了的部分硅设计工作已可以开展，Shopify 工程师称部分难题两小时就走得比旧模型几天更远，Diode 观察到 PCB 迭代提速；这些伙伴反馈没有完整题集、重复次数及资源账单支撑，属于个别使用观察。

机器人既有 50 个任务的实机/仿真比较，也展示取 3D 打印件（四段会话约 73 分钟，含网络连接中断，浓缩成 58 秒）和人工反馈下练琴，尤其值得看的是主动发现观察不足、改变视角的动作，远比执行固定单任务轨迹复杂。产线应关心连续上千次的失败类别、任务时间 P95、干预频次、动作安全及设备停机条件；这些数据还缺，推不出工厂控制周期与算力规格，直接拿模型 token 流当已认证的实时控制也不妥。

试玩 CRITTERZ 就能看到既有电影素材如何在 Unreal Engine 中生成互动岛屿；Bite Size Town 则从原生游戏构思出发，几天测试了大量方案，两者据官方描述历经两周开发。生成 3D 模型及动画时，Persistent 的最长例子达 12 小时，几何、材质、灯光和物理参数仍可编辑，超出定长像素黑箱的表达。

另一个 Blender 拉力场景来自未具名 Voyager 候选：轮胎采样路面频率 480 Hz，12 条音轨用代码合成，这展示了音视频与物理仿真的联动；480 Hz 只对应仿真计算，真实机器人控制频率没有验证，候选也未指定是 Ada。

[Higgsfield 的 Tokyo Night](https://higgsfield.ai/guides/tokyo-night?agent=chatgpt) 还揭示了制作链的资源配比：导演反馈，Ada 在 Codex 中调用外部 DCC 工具、复用场景与汽车素材，Houdini 运算物理，UE 5.9 联合云 GPU 完成渲染，四天做出 12 镜头、22 秒的 4K/24fps 成片。[RIPTIDE](https://higgsfield.ai/guides/riptide?agent=chatgpt) 耗时 45 小时，Ada 编写测试代码，别的模型提供参考、动作与声音，16 GPU 负责渲染。两条链路都包含其它制作资源，Ada 原生视频和音频能力不能由此直接确立；Code-to-Video 盲测新模型排名第一比较的也是编程渲染短片。

概率预测案例中，Voyager 未具名候选在 9 轮 ForecastBench 的 824 个问题回测中比市场或社区共识降低 Brier 误差 14.5%。Brier score 计概率和实际结果之差的平方，比如已发生事件，预测 90% 比 50% 误差小。发布方只允许检索预测到期前存档，且确认题目晚于对照模型知识截止；回测和未来真实交易收益属于不同量纲，候选身份也未必是伙伴拿到的 Ada，实际效果还有待独立前瞻测试。

## 七、Claude 5.6 在一些高难题上超过 Ada

12 月 21 日的发布让全面领先的说法有了反例。各项数据来自评测方同一网页或公开对照，保持独立指标；GDPx 的 Ada 与 6.3 使用 Persistent，Fable 用 Max，新 Opus 和 Ada 的算力档位、成本还未对齐。

| 公开评测 | GPT-Ada | GPT-6.3 Astra | Claude Opus 5.6 | Claude Sonnet 5.6 | Fable 5.2 | Gemini 4 Neon |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GDPx 全领域 (%) | 33.6 | 29.3 | 33.7 | 22.1 | 16.4 | 10.1 |
| GDPx 芯片设计 (%) | 37.1 | 29.4 | 61.0 | 20.6 | 15.6 | 4.2 |
| Vals RSI 指数 | 38.31 | — | 43.42 | — | 37.88 | — |
| Epoch ECI（该对比组） | 177 | 175 | — | — | 172 | 171 |
| FrontierMath Erdős (%) | 37 | 31 | — | — | 3 | 7 |
| MirrorCode (%) | 91 | — | — | — | 99 | 61 |

“—”表示这篇文章尚未核验同口径结果，零分会明确列出。GDPx 另列国内模型：DS-V4.1-Flash-1214 全领域 6.5%、芯片 1.2%；Kimi K3.1 Pro 6.3%、0.7%；Qwen4 Max 7.4%、0.1%，高难任务上的差距只能说明这一批题目的表现，日常任务或总体智能另需评价。

[同日发布](https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6) 的 Anthropic 两个公开产品价格不变，每百万输入/输出 token 分别 $4/$20 和 $2/$10。Vals 综合榜 Opus 5.6 为 70.03%、6.3 Astra 为 71.74%、Fable 5.2 为 70.35%，Ada 尚无可信可比值。Anthropic 明确限制一些前沿预训练用途，用户实际可做的任务范围还受制于访问条件，RSI 高分只能反映评测。另一张 AA v5.1 图中，Opus 5.6 Max 得 65、High 得 61（同图 Astra 6.3 最佳分）。AA 与 ECI 是不同指标，Ada 同榜分数和公开 API 定价都缺失，目前无法比较综合性价比。部署上，通用、平价、公开的日常 Agent，和需附加验证、受限访问的高难工程模型各有合适的工作场景。

## 八、研发验收要记录资源与验证成本

Voyager 有伙伴直接调用，也有 OpenAI 代做的实验，准入比常规模型复杂；参数、激活规模、训练 FLOPs、GPU 数量、架构、部署实际时延、公开 API 价格都未披露，ECI 和输出速度尚不足以解出 size。Vals 第三方目录标明闭权重、1M 上下文及 128K 最大输出，不能替全部 API 用户做规格承诺，长任务也未必将所有中间 token 装入一个 1M 窗口。

系统卡将 Ada 的网络安全评为 Critical，生物与化学、AI 自我改进评为 High；模拟 Codex 部署失准行为率 3.84%（6.3 Astra 为 4.43%），而指定要求遵循率从 87.4% 降至 84.8%。这些测试互补，单项数字不足以度量所有真实业务的失误率。代理的权限、隔离、日志和人工批准须随能力强化，局部能力改善仍须经过上线验证，芯片、软件、物理设备签核尤其不能省。

实验室和芯片团队接下来需要跟踪三类数据：

1. 改造已有实现节省的资源：相同权重、请求轨迹、质量和时延门槛下的完整曲线、独立复验。
2. 复杂项目的实际研发成本：Agent-hours、总推理 token、沙盒 CPU/RAM、试错消耗、人工复核时间和验收结果，生成代码行数只是一项。
3. 科学候选成立的证据：原始假设、推导、程序、独立复算、同行评审一起打通，候选生成再快，验证成本仍是账的一部分。

比榜单上的几分或猜参数规模更值得持续跟踪的是，每单位计算资源能购买多少经验证的工程成果。芯片设计、推理系统和研究工具都适用这一把尺子：目标明确、独立验收条件充分，按总成本核算每项结果。
