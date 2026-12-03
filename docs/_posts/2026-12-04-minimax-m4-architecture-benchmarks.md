---
title: "MiniMax M4：2.74T 怎么跑，哪些任务真的强？"
date: 2026-12-04T07:13:49+08:00
summary: "先看独立评测和发布状态，再拆开 66B 激活、MSA2 的 SSD 分页、950DT 吞吐和多教师后训练。"
section: explainer
label: "模型解读"
tags: ["MiniMax", "MoE", "稀疏注意力", "推理", "强化学习"]
demo: false
sources:
  - title: "MiniMax M4 官方仓库与发布状态"
    url: "https://github.com/MiniMax-AI/MiniMax-M4"
  - title: "MiniMax M4 技术报告（固定提交）"
    url: "https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf"
  - title: "MiniMax 官方模型文档"
    url: "https://platform.minimax.io/docs/guides/models-intro"
  - title: "Agent Arena：MiniMax M4"
    url: "https://arena.ai/leaderboard/agent/models/minimax-m4-mzi8"
  - title: "Vals Index v2.2"
    url: "https://www.vals.ai/benchmarks/vals_index"
  - title: "Vals Finance Index"
    url: "https://www.vals.ai/benchmarks/finance_index"
  - title: "MiniMax 全球 API 定价"
    url: "https://platform.minimax.io/docs/pricing/overview"
  - title: "WebDev Arena 原榜"
    url: "https://arena.ai/leaderboard/code/webdev"
  - title: "Artificial Analysis FrontierCode-AA 2.0"
    url: "https://artificialanalysis.ai/evaluations/frontiercode-2-0"
  - title: "Vals Terminal-Bench 4.0"
    url: "https://www.vals.ai/benchmarks/terminal-bench-4"
  - title: "SemiAnalysis InferenceX"
    url: "https://github.com/SemiAnalysisAI/InferenceX"
  - title: "MiniMax M4 官方发布说明"
    url: "https://www.minimax.io/blog/m4"
  - title: "Vals AI：M4 模型详情"
    url: "https://www.vals.ai/models/minimax_MiniMax-M4"
  - title: "Vals AI：Kimi K3.1 Pro 模型详情"
    url: "https://www.vals.ai/models/kimi_kimi-k3.1-pro"
---

**先看结论。** MiniMax M4 最值得关注的是把 **2.74T 参数、66B 每 token 激活、1M 上下文**放进同一套系统，并把长历史的 KV 存储从 HBM 扩展到 SSD。独立评测已经给出有分量的正面信号：**Agent Arena 1,194 分、77 个配置中第 17；Vals Index 61.65%，高于 Kimi K3.1 Pro 的 60.88%，同榜每测试成本 $2.35 对 $6.44。** 这不等于全面领先：MiniMax 自己的汇总表里，Terminal Bench 4.1 仍落后 Kimi **11.6 分**。**发布状态也要分清：12 月 3 日上线的是服务端模型和技术报告，截至核查，下载权重及其条款尚未发布。** [官方发布](https://www.minimax.io/blog/m4) · [报告与权重状态](https://github.com/MiniMax-AI/MiniMax-M4) · [Agent Arena](https://arena.ai/leaderboard/agent/models/minimax-m4-mzi8) · [Vals Index](https://www.vals.ai/benchmarks/vals_index)

*基于公开资料的 DeepResearch 解读。核查日期：北京时间 2026 年 12 月 4 日。榜单是 12 月 3 日快照，没跑本站 API 或芯片实测。本文把机构原榜、官方报告汇总、厂商系统数据和本文推算分别标注。*

## 一张表看懂 M4 发了什么

| 项目 | 已确认的公开信息 |
| --- | --- |
| 模型 | 原生多模态 MoE；训练包含文本、图像和视频；68 层，头 4 层是 Dense，后 64 层是 MoE；隐藏宽度 7,168 |
| 专家 | 每个 MoE 层 384 个路由专家，文本 token 选 4 个，另有 1 个共享专家。视觉 token 用另一套按块专家选择，不能照搬文本的 top-4 |
| 上下文 | 预训练 24K，中训先扩到 192K，再到 1M；窗口长度不等于可回复 1M，也不说明长任务的准确率 |
| API | 官方模型 ID `MiniMax-M4`。全球按量价每百万 token：未缓存输入 **$0.80**、输出 **$3.10**、缓存读取 **$0.05** |
| 发布范围 | 官方文档已列服务端模型；仓库仍标注权重待发，官方称希望在内部及外部评估后于未来几周开放，但没有承诺具体日期；未核实权重格式、许可证正文及商用权利。开放的是一个拟开放权重的旗舰系列，不是已经可下载的裸预训练 Base |

来源：[固定版本技术报告，§2、4、5](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf)、[模型文档](https://platform.minimax.io/docs/guides/models-intro)、[官方价目表](https://platform.minimax.io/docs/pricing/overview)。价格是账单单价，不是 MiniMax 内部成本。

## 亮点 1：2.74T 和 66B 同时成立，但分别解决两道题

**2.74T** 是整个模型参数库，部署时需要放得下；**66B** 是每个 token 参与计算的参数，约是总参的 **2.41%**。文本路由的 4/384≈**1.04%** 只描述路由专家的选用比例，分母不含共享专家、Attention 和 Dense 层，不能拿来替代 2.41%。对显存做一个下限尺子：如果全部参数都按 4 bit 紧密打包，裸权重仍是 **1.37 TB（十进制）**。实际混合精度、缩放元数据、重复权重、KV 和运行态工作区另计。实际上不同 token 会选到不同专家，批量大了需要同时服务的专家更多，不能把 66B 直接当成每步权重读量或 GPU 数量依据。

官方在 1M 中训起引入 QAT 并延续至 SFT/RL：路由专家线性层用块缩放 FP4；部分其他线性层、注意力 Q/K/V 用 FP8；线性层反向矩阵乘使用反量化后的 BF16 操作数。它不是整网 FP4 训练。混合精度帮助权重和激活搬运，下面的设计则解决另一件事：**一百万 token 的历史放在哪里，又怎样按时取到。** [技术报告 §2.4](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf)

## 亮点 2：MSA2 先选页，MFlashKV 再搬页

![MSA2 与 MFlashKV 数据流：提前两层选择页、HBM 查找、SSD 异步回填，再进入目标层]({{ '/assets/minimax-m4-kv-path.svg' | relative_url }})

1. **把历史切成可以直接读的页。** 128 个查询头共用 1 个 KV 头，每层每 token 保存一个 256 维向量，K 用完整向量，V 只用其中未旋转的 192 维。在报告的 8-bit KV 布局下，**16 token × 256 B = 4 KiB**，一个逻辑块正好对应 SSD 页负载。这个等式没有算协议、设备内部或系统层的额外流量。
2. **索引负责找，不负责答。** 索引分支把每 4 个索引 key 池化为 1 个；主注意力的内容没有按四合一压缩。每个 query 选 128 个 16-token 块，主分支最多在 **2,048 个位置**上算 softmax。与 M3 的 MSA 用 16 个 128-token 块相比，预算不变，选择粒度细 8 倍。压缩省了索引扫描和缓存空间，但历史越长候选越多，主注意力稀疏不等于整条链路没有长上下文成本。
3. **把读盘的决定提前。** 从第 3 层开始，目标层自己的索引器可以用提前两层的残差，算出目标层实际要用的块。HBM 保留压缩索引、常驻块和热历史；缺失块去重后，异步从本地或远端 SSD 拉到预留 HBM 槽，另一个完成 kernel 确认可见后再让注意力读。提前算的是**实际选页**，不是后台猜测后在目标层重挑。来不及的 I/O 会等待，不会静默放弃块。

这改变的是系统的 **工作集**：被保留的历史可以比 HBM 大，本步就绪的页仍在 HBM。核对 IO 预算时可以先用“每秒去重冷缺页 × 4 KiB”算净负载，再加请求分布、远端链路、扇出和队列尾延迟。比如某层缺 26 个不重复块，需要约 **104 KiB** 页负载；这个例子不是 M4 实测 miss 数，也不能乘成整机带宽结论。验证 SSD 是否藏进流水，最有用的量是“预取提前量”与“从提交到可消费”的分布，以及**多少轮因为最慢一页而等**。还要做同模型 HBM-only 对 SSD-backed 的冷／热、不同上下文和并发 A/B；报告机制本身不是所有负载零延迟的证明。[报告 §2.1、§3.1、§3.3.2](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf)

## 亮点 3：芯片峰值低，不妨碍某个部署点跑得快

| 数字 | 出处与边界 |
| --- | --- |
| **1,589 decode tok/s/chip @ 100 tok/s/user** | MiniMax 在 950DT 上报告的一个服务点。报告图中的 GB200/GB300 对手来自 SemiAnalysis InferenceX，模型、引擎与配置不同。证明的是这套 M4 系统在该点有竞争力，不是同一模型跨硬件 A/B |
| 4.48× FP8 prefill / 8.00× FP8 decode | MSA2 相对上一代 MSA 的有用注意力 TFLOP/s，原生 head 形状不同，**计时不含索引和 TopK**；不能叫端到端 8 倍 |
| 多层 prefill 延迟约少 6% | 官方 §3.3.4 报告：在持续运行受功耗约束时，优化输出投影的数据搬运后，后续算子也因频率改善变快。超过一半收益来自下游；不等于每个负载的功耗或 MFU 都得到同等改善 |

该图列 950DT/GB300 的 HBM 容量 144/288 GB、带宽 4/8 TB/s、FP4 峰值 2/15 PFLOP/s。**不能用两边峰值的比，倒推 MFU、单卡能效或自建租赁成本。** 需要知道各阶段卡数和总时钟、混合精度处理的有效 FLOPs、SLO 达标输出、真实瓦数，以及 SSD/主机/网络的开销。图上的 per-user 输出速度也不是 API 的 P99 TPOT 或 TTFT。报告 §3.3.4 更值得复用的实验方法，是热稳态下把频率、功耗、吞吐一起记录，对完整层序列做 ABBA，而非测一次孤立算子就下结论。[报告图 1、图 6、§3.3.4](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf) · [InferenceX](https://github.com/SemiAnalysisAI/InferenceX)

## 亮点 4：后训练可以拆到不同池，但交付一个统一模型

![多教师在策略蒸馏：各域先并行训练教师；学生生成轨迹，由对应教师对同一轨迹打分，再更新统一学生]({{ '/assets/minimax-m4-mopd-path.svg' | relative_url }})

MiniMax 的做法是先让不同集群训练领域教师，再做多教师在策略蒸馏（MOPD）。**学生先走自己的工具调用轨迹**，对应领域教师用同样的历史和工具结果，对学生实际输出的 token 打分；训练主要利用教师与学生的 log-prob 差。这里的“教师专家”是独立模型，不是每个 MoE 层里的专家；服务端无需运行所有教师。

论文里先短后长的轨迹训练，在三项示例上用约 **10%–15%** 全长训练卡时补回相对教师约八成或更多差距，后续延长轨迹用不到或约 **40%** 全长预算接近教师。这个结果属于 MOPD 消融，**不是整次预训练/RL 成本省六成**。同一报告还给了有用的投机解码对照：早期 1 个 MTP 模块，长上下文阶段换为 5 层 DSpark，草稿 loss 不回传主干。编码 RL 中，冻结 draft 的 EAL（含主模型 bonus token）从 **4.42 降至 4.23**；联合训练并回放滚动过程中真实起草锚点，维持 **4.4–4.6**。这不代表公开 API 的命中长度，也不能证明固定主模型的离线训练有同等收益。[报告 §2.4.3、§6.3.4、§6.4.2](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf)

## 模型到底强在哪？把独立榜和发布表拆开

| 证据 | M4 | 对照与读法 |
| --- | ---: | --- |
| **独立：Agent Arena 综合** | **1,194 ± 41**，第 17/77 | 3,894 sessions，站方估计名次跨度 10–26。完成任务信号 1,228、第 11；Bash 可靠性第 52。不能从总分推导终端执行稳定 |
| **独立：Vals Index v2.2** | **61.65%，$2.35/测试** | Kimi 60.88%/$6.44，DeepSeek 1017 59.66%/$0.66，Fable 5.2 70.06%/$17.94。M4 比 Kimi 高 0.77 个百分点、便宜约 63.5%；两模型页面显示的误差分别为 ±1.28、±1.33，不能把小分差说成确定胜出 |
| **独立：Vals Finance Index** | **63.74%，$1.07/测试** | Kimi 56.01%/$2.51，Gemini 4 Neon 68.31%/$4.88。金融子集的领先比综合更明显，但不是投研正确性的保证 |
| **独立：Vals Terminal-Bench 4.0** | **44.95%** | Kimi 63.64%，M4 落后 18.69 个百分点；与下方 4.1 版本不是同一测试，不合并成绩 |
| **发布表：FrontierCode-AA 2.0** | **33.0** | Kimi 25.5、DeepSeek 1017 28.2、Opus 5.5 46.9。报告附录注明由 AA 用 Stirrup 测；这是单项，不是 AA 通用 Intelligence Index |
| **发布表：Terminal Bench 4.1 / SWE-Marathon v1.2** | **56.6 / 44.0** | Kimi 68.2 / 39.2，Opus 5.5 59.1 / 72.5。两项方向不同；Terminal 表混用 harness，不能当成统一脚手架的胜率 |
| **发布表：FrontierCS 2 (FCI) / OSWorld v2.1** | **46.6 / 80.0** | Kimi 32.0 / 79.6；FCI 按官方协议，OSWorld 为 MiniMax 自测 Full Set，Fable 5.2 的 Offline Set 不直接可比 |

[Agent Arena 模型页](https://arena.ai/leaderboard/agent/models/minimax-m4-mzi8)、[Vals 原榜](https://www.vals.ai/benchmarks/vals_index)、[Vals 金融原榜](https://www.vals.ai/benchmarks/finance_index)、[终端 4.0](https://www.vals.ai/benchmarks/terminal-bench-4)、[M4 模型页](https://www.vals.ai/models/minimax_MiniMax-M4)和 [Kimi 模型页](https://www.vals.ai/models/kimi_kimi-k3.1-pro)、[AA FrontierCode 方法与榜单](https://artificialanalysis.ai/evaluations/frontiercode-2-0)、[报告表 2 和附录 B](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf)。报告所说“30 项中 27 项领先”只针对它选的可比栏、按表中开放权重组口径，M4 统一用 Max；**不是独立评测普遍领先的次数**。一个典型陷阱：WebDev 的 M4 **1,725 是 AutoEval**，同行通常是真人投票，不应横比小分差。独立 Vals 的综合更接近产业任务的加权组合，不等于通用智能，也不等于模型报告的代码单项。[WebDev 原榜](https://arena.ai/leaderboard/code/webdev) 没有为这里的其他指标背书。核查时未确认 M4 的 AA 通用 Intelligence Index。

## 价格如何落到团队的实际任务？

按官方全球价，M4 每百万输出 token 比 M3.1 Flash 贵 **5.17 倍**。两者每次任务的实际差距由请求量和成功率决定。给一个可复算账单：某任务累积 100K 未缓存输入、400K 缓存读、50K 计费输出，则 M4 的模型费约 **$0.255**（$0.080 + $0.020 + $0.155），不含工具、重试和其他服务。用相同任务跑五档 effort 中合适的档位；报告图 28 的 low→max，OSWorld 分数 **69.4→80.0** 同时输出量约 **1.9 倍**，Frontier Finance **56.7→64.1** 同时输出量约 **5.7 倍**。所以建议把 **一次通过率、美元/通过任务、P95 总耗时**绑在一起看，不要只比较每百万 token 价格，或只看答案开始输出后有多快。[价格](https://platform.minimax.io/docs/pricing/overview) · [报告图 28](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf)

**实际建议：** 现在值得直接纳入长代码仓、可验证系统工程和金融文档的 API 对测，先固定 harness、工具权限、测试集、努力档位与成本统计，再和 Kimi、DeepSeek 1017 及闭源基线对照。如果决定自托管，等公开权重与许可证，再把复现优先级给 **SSD 的缺页尾延迟、每请求冷读量、同 SLO 输出吞吐以及整机焦耳/输出 token**。目前最有把握的结论，是 M4 已有独立的 agent 效果与成本证据，而架构怎样把大模型跑在不同硬件上，仍需要完整可重复的同模型对照。
