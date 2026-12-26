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
last_modified_at: "2026-12-04"
layout: post
lang: zh-CN
version_of: /2026/12/04/minimax-m4-architecture-benchmarks/
permalink: /2026/12/04/minimax-m4-architecture-benchmarks/v1/
alternate: /en/2026/12/04/minimax-m4-architecture-benchmarks/v1/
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

## 技术附录：MiniMax M4 原报告的参数、公式与实验数字 {#technical-appendix}

以下按 [固定版 78 页技术报告](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf) 的章节编号核对。这里的“报告值”是 MiniMax 披露或报告所收录的供应商、评测机构数据，不是 LLMNews 复测。保留原报告表格精度，未给出的数值不补、示意轴不当实测。附录覆盖公开架构、算法、系统、评测与可核对的案例参数；不逐字重印、转载插图或展开攻击复现。

### A. 模型、架构和训练输入（§1–2、§4–5）

**整体规格与图 1**：总参 2.74T；每 token 激活 66B；1M 上下文；950DT 在 100 tok/s/user 的点为 1,589 decode tok/s/chip。图列 950DT/GB300：HBM 144/288 GB，4/8 TB/s，FP8 1/5、FP4 2/15 PFLOP/s。NVIDIA 曲线为 InferenceX 跨模型对照。

**MSA2 注意力；§2.1，式 1–6，图 3**：主 MQA：128 个 Q 头共享 1 个 256 维 KV，每位置缓存一份，K 用全 256 维（64 维旋转），V 用不旋转的 192 维。块选择由 16×128 改为 128×16，预算仍为 2,048。索引为 16 Q 头、1 个 128 维 K，文档内每 4 个 key 池化，每块 4 个池化 key。跨窗口和头取最大值再选 top-128，保留首块和局部块。索引 KL 每头对齐 8 个主头，梯度与主干隔离。前瞻 m=2，取 Attention 后、MoE 前残差；头两层无前瞻。 共享 KV 相对 MSA 的每 token 主 KV 体积约为 1/4；前瞻窗口覆盖两段 MoE 和一段 Attention。

**视觉输入与编码；§2.2，图 4，式 7–8**：动态分辨率的宽高为 28 的倍数；2×14×14 patch/stride，单图重复一帧，视频奇数尾帧重复。ViT-H 规格，32 层、约 631M；每段最多 4 个压缩帧（8 个采样原帧），段内时空双向注意力，段间不互看。每头 80 维：时间/高/宽各 26 维旋转、2 维不动，频率 10000^(−2j/26)，j=0…12。两级 GELU 投影再做 2×2 空间合并，每语言 token 对应 28×28 区域；图像 token 约减 4×，成对视频帧减 8×。无绝对位置嵌入、无 CLS；预训练不加视频时间戳文本。

**Muon 优化器；§2.3，图 5**：矩阵更新缩放 0.2√max(m,n)，目标 RMS 约 0.2；embedding、LM head、ViT 和非矩阵参数走 AdamW。把 QKV 按头切、FC1 按 gate/up 切再正交化；QK-Norm 控尺度。TF32 的 10 步 Polar Express 对小奇异值仍不足，M4 用表 3 的 10 步多项式调度，把归一化到约 10⁻⁵ 的小奇异值推近 1；图 5 右侧是精度曲线，不是下游 pass rate。

**路由分模态；§2.4.1，式 9–10**：文本用 s+b 选 top-k，gate 用无偏 s 在选中专家内归一化，再乘 γ。持续同向负载失衡加大 bias 步幅，饱和封顶；反向时纠正并重置计数。视觉在连续视觉块内由每专家选 cB=min(⌈k·长度/E⌉,长度) 个 token，按原始分数竞争，避免跨块泄漏；视觉不纳入更新文本路由偏置的统计，也不参加对应辅助负载损失。

**低精训练、草稿和位置编码；§2.4.2–2.4.4**：1M 中训开始做 QAT，并贯穿 SFT/RL。路由线性层做一维块缩放 FP4，不用随机 Hadamard；共享专家、注意力投影等支持的层用 FP8。线性反向用反量化操作数做 BF16 GEMM；主注意力 QKV 是无块缩放 E4M3；索引 Q/K 块缩放 FP4，分数用反量化 BF16。V 的梯度重放概率缩放与舍入。早期 1 个 MTP 模块换成 5 层 Dense DSpark，draft loss 不回传主干。不同模态在主干用统一 1D 位置，部分 RoPE，YaRN 不重标注意力温度。

**预训练与中训配置；§4–5**：68 层，4 Dense / 64 MoE；宽度 7,168；384 路由专家，文本 top-4，1 共享专家，FFN 中间宽度 5,120。序列从预训练 24K→中训 192K→1M，然后收尾；YaRN 倍率始终基于 24K，阶段间重置优化器状态。预训练峰值 LR 2×10⁻⁵，weight decay 0.1；zero-centered RMSNorm，QK-Norm 参数也做衰减。ViT 承继 CoCa 风格训练的编码器，投影重初始化；编码器 LR 为 LLM 的 0.1×。

**训练数据；§4.1、§5.1–5.2**：预训练混合网页/书/论文/PDF/代码/视频/视觉数据，图像质量与图文相关性筛选、去重，另构造 OCR、指代定位、GUI、视觉编码等任务。中训加入长文理解、跨轮任务轨迹与可验证环境，做质检、重写或损失掩码，保留短上下文回放；第三阶段为轨迹为主的 ChatML SFT，沿用 1M 阶段的 YaRN。报告没给全程训练 token 总数和逐阶段计算量绝对值。

### B. Kernel、通信、内存和系统（§3）

**Attention IO；§3.1，式 11–17**：令 T=kBk、G=Hq/Hkv=128。矩阵 FLOP=2HqNT(dk+dv)，指数计算个数=HqNT，因此每次指数对应 2(dk+dv)=896 矩阵 FLOPs。IO=HqN(sQ+sO)+HkvNT·sKV；KV 主导时算术强度近似 2G(dk+dv)/sKV。反向 Q-outer 复用 Q/dO、原子累计 dKV；KV-outer 复用 K/V、原子累计 dQ。两者内层读量比 G/Bk=8；共享 K/V 先片内合并 dK/dV，原子流量相对分离 K/V 为 256/(256+192)≈57.1%（代数推算，不是实测 MBU）。

**页与 TopK；§3.1、§3.3.2，图 11**：16 token×256 维×8 bit=4 KiB。以报告 1M=1,048,576 的索引容量口径，65,536 块、16-bit 块号；FP16 排序分数编码再拼 16-bit ID，用 32-bit 比较。冷历史可在本地或远端 SSD；HBM 留索引和热/固定块；跨 query 去重并预留槽，prefill 给 decode 预热。I/O 提交和完成分成两个 kernel，中途无常驻轮询；到最后一个块就绪才计算。4 KiB 讲逻辑页，不保证整个存储栈零放大。

**训练流水；§3.2，图 7**：图示 PP=4、VPP=2、8 个 microbatch（示例，不是 M4 全量训练拓扑）。ViT 各 rank 复制，LLM 之前做 ViT forward、之后重算并 backward，和权重 all-gather/梯度规约重叠。LLM 用交错 combined-1F1B+EP+CP；选择性重算而不是激活 offload，避免与 RDMA 争链路，最后一次使用后立即释放 MoE/FC1/EP 缓冲，限制 cooldown 期间 host 提交前瞻。

**多层负载平衡与训练恢复；§3.2.1–3.2.4，图 8–10**：热专家冗余副本在 GEMM 前才同步权重，DMA 跨 rank 搬运叠本地规约，主副梯度归并；保留 DeepEP 兼容。视觉三级：DP 按样本估成本、LPT 把整图重排、尖峰时让 ViT-CP 按 token 切 Transformer，图 8 用 max/mean>1.5 演示。MagiSparse 按真实 scan/attention 工作量分区且不 padding，跨节点历史 KV 先按节点聚合；双分支前反向错开 Index K / Main KV 交换和梯度规约。KL backward 前移到 MoE 派发反传旁，主 KV 交换前移到 MLP forward。MGraph 对齐全 rank 时钟，依赖图追关键路径并以健康算子估可恢复步时；恢复后用流水预热等减开销。

**训练故障账；§3.2.4，式 18**：失时=检测+定位+重启+重载（最后一项含回到 checkpoint 损失的进度）。预构建扩展、共享 Triton/autotune 缓存、数据索引每节点读取一次、prologue 预热。状态只需同步拷到 pinned host 缓冲，异步刷持久层，缓存元数据、迭代遍历 state dict/跳过重复验证；没给统一重启 SLA。

**超节点推理；§3.3.1**：按索引分数排序后优先尝试固定 softmax 参考值，必要时回退完整 online 更新：MSA2 kernel 约 +10%。两层前瞻索引从主模型单独放到一组设备：端到端延迟约 −10%，吞吐损失 <2%。QK GEMM 融合 RMSNorm/RoPE/FP8/KV 写入，O GEMM 融合 reduce-scatter 以避免 HBM 往返：端到端约 −8%。三者不同口径，不能相加。

**Attention–FFN 分离；§3.3.3，图 12，式 19–20**：单专家 h=7,168、f=5,120：n 个 token 为 6hfn FLOPs，权重 3β₄hf bytes；每 token 激活 c=β₄h+2β₄f+2h。强度=6hfn/(3β₄hf+cn)，半饱和 n=3β₄hf/c。共置 n=sKDB/E；分离以 g 个 EP16 组接 RA 个注意力 rank，RF=16g，n=sKbRA/(Eg)≈bRA/(12g)（报告近似，s 是当轮每请求的处理 token 数）。理想流水节拍 max(TA,TF,TC)，共享专家跨 microbatch 融合；INT8 combine 的 payload 相对 16-bit 减半。图 12 是归一化分析模型：EP8 权重读时间约 EP16 的 2×；EP32 不增可用单专家批量，约减半 FFN/combine 交叉点耗时。

**功耗墙与小批 decode；§3.3.4–3.3.5，图 13**：高功率投影影响后继算子频率；等时长低功耗替身让下游约快 10%，限资源/强制串行使受限算子约慢 60%–150%。改输出投影复用后多层 prefill 延迟约少 6%，过半来自后继；用 ABBA 控温度和频率历史。Fast MegaEngine 把 attention-side 与 MoE-side 融合为持久链，68 层 136 个 kernel（索引 rank 137 个），逐步不等 host；独立 rank 放全 68 层索引投影和缓存，其余 rank 分 128 主头；将 n+1 层 Top-128 安排在 n 层无路由计算的 workgroups 上。

**图 6：注意力有用 TFLOP/s / 同工况 MSA。** 以下都是倍率，比较各自原生头布局，BF16 反传含 Attention 概率重算，**不计 Indexer 或 TopK**。

| 方法 | BF16 前向 | BF16 反向 | FP8 prefill | FP8 decode |
| --- | --- | --- | --- | --- |
| QSA | 0.23 | 0.09 | 0.96 | 0.70 |
| GLM DSA | 2.32 | 0.83 | 2.41 | 3.88 |
| V4-Pro CSA | 3.57 | 0.96 | 3.26 | 6.30 |
| MSA | 1.00 | 1.00 | 1.00 | 1.00 |
| MSA2 | 3.98 | 1.54 | 4.48 | 8.00 |

### C. 后训练、RL 系统和评测方法（§6.1–6.5、附录 B）

**MSynth；§6.1，图 14–15**：1 条标准流水从真实工作场景来，3 条定向支线补学生能力缺口（补低分能力类、从脱敏轨迹提取反复失败模式、用自愿提供的内部快照复原失败场景）；共同进 Mill。任务、环境、隐藏 verifier 分开，作者/求解者/审查者循环检查可判定性、难度、测试覆盖及泄漏。代码示例同时挖真实 repo 问题并构造有单项约束的回归检查。

**Scale-out / CISPO；§6.2，表 1，式 21–22**：报告称 RL 用预训练算力的 21%（相对量，不是全训练绝对耗用）。从同一个 SFT 冷启动并行做 28 条，覆盖 7+ 领域：代码 9、终端/Agent 6、电脑操作 4、设计 2、科学 2、安全 1、金融 2、其他 2。CISPO 对逐 token 当前/rollout 策略比率做上界裁剪并停梯度，按总 token 数归一；FP4 RL。Muon 更新矩阵；AdamW 的 ε 抑制 on-policy 正负样本抵消后的小噪声，维持 LM head 等未必需要修改的参数。 FP32 master 权重若从高精度 SFT 起步，或同步到 FP4 时用随机舍入，可保留小更新；两者按域分别验证和启用。

**推理档位与 RL 扩展；§6.2.3–6.2.5，图 16–17**：按组对轨迹长度、交互轮数一起惩罚，成本上限小于正负奖励间隔；避免动作拆太细把 token 节省换成更多 tool turns。同等条件更好的 pass rate，约用仅长度惩罚 80% 的输出 token，非所有任务承诺。跨 harness 做 rollout，用领域可验证结果奖励并惩罚失控行为；图 17 分别展示 DeepSWE v1.1、ProgramBench、AutomationBench、OSWorld v2.1，横轴为各训练轨跑进度/相对算力，没公开可换算的绝对预算。

**目标函数和超参；式 23–36**：LM-head 行的梯度由优势乘（真实 token 指示−预测概率）再乘隐藏态；AdamW 更新分母 √v̂+ε。同 prompt、同 effort b 内构成子组；惩罚系数 k(b)=k₀exp[−(b−bmin)/τ]，τ=λΔb。token 与轮次分别减同组低分位、负 excess 置零，再按参考尺度及 γ 加权、封顶 Cmax。二元奖励 Cmax<1 保证成功仍排在失败前。MOPD 以 clip(logπteacher−logπroll,−cA⁻,cA⁺) 替换 CISPO 的任务优势；router 漂移分析将梯度分为偏置与噪声，Nesterov 当前权重 1−β²。报告未给所有量化布局与训练阈值的实参。

**Scale-in / MOPD；§6.3，图 18–19**：学生 on-policy 生成，教师只前向打分同一历史下的 sampled token；教师−学生 log-prob 差做非对称裁剪，不再均值化/标准化。按任务选教师，混合配比考虑轨迹长短和有效训练 token。Muon β=0.95 的 log-prob gap 平台约 −0.060；0.80 约 −0.048，0.50 无进一步平台收益。100 步纯噪声位移比预测 0.466×、64 个 router 矩阵实测 0.464×；β=0.80 当步梯度占 36% 线性权重/74% 方差能量，0.50 的方差份额为 96.4%。三项 horizon 消融：短轨迹阶段用约 10%–15% 全长 GPU-hours 收回至少约 80% 教师差距；分段扩长在 40% 预算内达到或略超教师，另外两个全长例即使用到 >2.5× 分段算力仍没追上。

**Forge 执行与热切；§6.4.1，图 20–24**：Rollout/Trainer 共用加速池，OPD 教师另池可并行打分。Windowed FIFO 约束策略陈旧，预测器用 AFlow 事件预测 tool 时间/输出、剩余轮次和 token，据负载阈值调整 PD 和 Fast Lane。P/D 原地热切 5–10 s（含不可避免的权重/重分片）；相对固定划分 / 滞后反应切换，完成轨迹/时间 +51% / +13%。长尾迁 KV、记录行为 log-prob/策略版本，P90/P99 陈旧 −37%/−68%。一次 MOPD 可同时服务 >40 教师版本，不等于表 1 的 28 条；3T 级切权重从文件系统 >100 s 降到 RDMA 池 <10 s，压缩增量占全权重 1%–10%。平时按队列深度触发，阻塞窗口头则抢占。

**训练与 rollout 反哺；§6.4.2，图 25–27**：Tree-MSA 沿 KV 块界合并同轨迹前缀，branch 只见祖先，输出映射回独立 loss。主路径优先 packing，在图示 M=7 例只复制根 A，不复制深层 A/C/E。按可见祖先长度做 CP 与索引，避免 sibling 泄漏。路由从真实 rollout 回放：训练复制赶热点，下一轮 rollout 用 n−1 统计静态布位；对照无 EPLB，训练约 +15%，decode +18%，小 EP prefill +6%。DSpark 用真实拒绝后起草锚点回放：冻结 draft 前后 10 步 EAL 4.42→4.23，只有联合+RAR 维持 4.4–4.6（含 bonus）。冻住 ViT/投影且预处理 bitwise 对齐时，共享视觉编码让多模态 RL 平均端到端吞吐 +4.6%。

**容灾与 Agent 接入；§6.4.3–6.4.4**：异步逐迭代持久化模型与 optimizer，报告边界丢至多 1 轮；进程崩溃保留 HBM 句柄，本机回收约 7 s，不是远端整机故障 SLA。按瞬时/节点故障选择重启或备用节点，低优先级备用仍贡献 KV/DRAM/SSD。AFlow 三层是任务表示、Agent/Service 抽象、分布式运行时；兼容网关绑定 token、行为概率和轨迹元信息，选择只在主线计算 loss，压缩和辅助调用可 mask。

**评测设置；§6.5、附录 B**：默认 temperature=1.0、top-p=0.95，表 2 的 M4 是 Max。FrontierCode 由 AA/Stirrup 测；Terminal 4.1 竞品来自 AA，但 Neon 引 Antigravity CLI，其他来自 mini-swe-agent；SWE-SWEEP 的 M4/Kimi 用 mini-swe-agent 2.4.5，每任务 4 次；ProgramBench 的 M4 用 OpenCode 2.2.7。Code++ 50 题每题 8 次，Neon/6.2 Sol/其他分别走 Antigravity CLI/Codex/Claude Code；WebDev M4 是 AutoEval。OSWorld M4 用 Claude Code+自家 MCP Full Set，Fable 5.2 Offline Set 不可直比。Analog Design M4/Fable 内测分别 3/1 次；Frontier Finance 判分 3 次 M3.1 Flash 多数决；Banker Tool 用 OpenCode 1.17.18 和 M3.1-Flash 判分；YC-Bench seeds 1/2/3 取均值，保留近 20 轮。

**图 2 / 17 / 19 的轴。** 图 2 用相对 RL compute（标出 1×、20×、40×、60×、80×、100×），虚线与阴影是外推，不是已测算力。图 17/19 对照不同域的表现，未给出可换算的绝对横轴卡时，不把曲线上的位置当绝对测量。

**图 28：五档 effort 的分数与低→最高代价。** “倍率”是轨迹输出 token 比，非总成本。

| 档位 | Code++ | OSWorld v2.1 | Frontier Finance |
| --- | --- | --- | --- |
| low | 32.0 | 69.4 | 56.7 |
| medium | 40.0 | 74.6 | 59.9 |
| high | 47.0 | 75.0 | 61.5 |
| xhigh | 49.0 | 78.4 | 62.6 |
| max | 50.3 | 80.0 | 64.1 |
| Δ / output × | +18.3 / 1.5× | +10.6 / 1.9× | +7.4 / 5.7× |

### D. 报告表 2：30 个指标 × 8 个模型

以下按报告保存原值，不与正文的独立榜快照混用。— 是缺数据，1,194 等属榜单分，YC-Bench 是美元净值（M=百万），其余沿用各原评级。报告称 27/30、代码 10/11、科研工程 5/6，均只在所选开放权重组内比较，且将拟开放的 M4 算入。图 1 的 DeepSeek Agent Arena 标签为 1,108，表 2 为 1,104；本表使用表 2，不把不同快照合成。

| 原报告指标 | M4 | Kimi K3.1 Pro | DS 1017 | GLM-5.3 | Fable 5.2 | Opus 5.5 | 6.2 Sol | 4 Neon |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| FrontierCode-AA 2.0 | 33.0 | 25.5 | 28.2 | 21.6 | 48.8 | 46.9 | 44.4 | 44.4 |
| Terminal Bench 4.1 | 56.6 | 68.2 | 32.3 | 40.9 | 61.6 | 59.1 | 60.1 | 65.2 |
| SWE-Marathon v1.2 | 44.0 | 39.2 | 29.2 | 32.9 | 73.3 | 72.5 | 69.2 | 58.3 |
| SWE-SWEEP | 3.9 | 2.9 | 1.6 | 1.0 | 12.3 | 3.6 | 11.6 | 12.8 |
| Frontier SWE-v2 | 38.8 | 34.4 | 33.9 | 30.2 | 69.9 | 62.3 | — | 62.4 |
| ProgramBench | 40.0 | 31.5 | 29.1 | 19.0 | 63.5 | 65.0 | — | — |
| NL2Repo-Pro Bench | 44.3 | 40.3 | 37.7 | 30.6 | — | 61.7 | — | — |
| Vibe Code Bench v1.1.1 | 76.4 | 71.5 | 74.6 | 66.3 | 83.5 | 78.5 | 79.5 | 80.2 |
| Code++ (Internal) | 50.3 | 46.5 | 38.3 | 26.8 | — | 86.5 | 79.8 | 82.3 |
| Code Arena (WebDev Overall) | 1725.0 | 1682.0 | 1661.0 | 1623.0 | 1819.0 | 1818.0 | 1752.0 | 1759.0 |
| DesignArena (HTML) | 1440.0 | 1402.0 | 1361.0 | 1335.0 | 1460.0 | 1445.0 | 1466.0 | 1437.0 |
| PMPP-Hard | 85.5 | 86.9 | 85.5 | 81.1 | — | 86.9 | — | 85.5 |
| Terminal Bench Science | 42.9 | 38.1 | 12.9 | 8.1 | 74.6 | 58.7 | 68.0 | 70.5 |
| FrontierCS 2 (FCI) | 46.6 | 32.0 | 26.1 | 34.0 | — | 53.0 | 52.5 | 56.3 |
| FrontierRSI v1.1 | 15.8 | 13.7 | — | — | 28.1 | 31.1 | 19.5 | 32.5 |
| Posttrain Bench v1.2 | 38.2 | 36.5 | 30.5 | 34.5 | 44.6 | 43.8 | — | 40.6 |
| RSI-Infra Bench | 22.5 | 10.0 | 14.2 | 13.8 | — | 40.0 | 22.2 | 43.2 |
| Agent Arena | 1194.0 | 1146.0 | 1104.0 | 1098.0 | 1433.0 | 1350.0 | 1217.0 | 1313.0 |
| Vals Index v2.2 | 61.7 | 60.9 | 59.7 | 58.4 | 70.1 | 68.7 | 65.1 | 69.2 |
| GDPx v1.0 | 5.3 | 6.3 | 5.4 | 2.8 | 16.4 | 11.9 | 11.5 | 10.1 |
| OSWorld v2.1 | 80.0 | 79.6 | 69.3 | — | 89.3 | 81.8 | — | — |
| Analog Design Bench | 88.7 | 88.0 | 77.3 | 32.7 | 96.0 | 97.3 | 100.0 | 98.7 |
| Razavi-Bench | 94.3 | 84.8 | 77.3 | — | 95.8 | 97.7 | 92.7 | 97.5 |
| Finance Agent v2 | 66.7 | 61.5 | 62.9 | 65.0 | 69.5 | 67.9 | 58.9 | 68.6 |
| Vals Finance Index | 63.7 | 56.0 | 60.9 | 61.4 | 63.6 | 65.3 | 56.7 | 68.3 |
| Frontier Finance | 64.1 | 56.8 | 57.4 | — | — | 57.2 | 47.0 | 66.6 |
| Banker Tool Bench | 75.5 | 74.5 | 74.8 | — | — | 79.0 | 73.3 | 79.0 |
| EMB | 72.8 | 70.0 | 69.2 | 69.1 | 77.4 | 75.8 | 74.3 | 76.5 |
| Tax Agent Bench | 44.5 | 24.9 | 44.4 | 43.3 | 32.1 | 44.5 | 24.8 | 54.9 |
| YC-Bench (Net Worth, USD) | 2.9M | 2.4M | 1.7M | 1.6M | 3.5M | 2.9M | 1.4M | 3.4M |

### E. 真实任务案例与局限（§6.6、§7）

**设计、游戏和视频案例；§6.6.1，图 29–31**：石拱跨度 5 m、拱顶石厚 0.38 m；提花机 200 钩、80 卡；港口游戏 20/40 英尺箱体外长 6.058/12.192 m，脚本完成 3 个中继。滑雪路线 10 m 游戏网格对 4 m IGN 源网格，2,002 个路线点，绝对误差中位数 0.30 m、最大 14.1 m。Marina Bay 75 s、7 种风格，共用路径，切换帧 29.83 s、Cycles 图 66.00 s；三轴转向架以 1/8 速度看悬架，标注帧 13.79/21.54/30.75 s。均为作者展示，不是盲测。

**安全评测的适用范围；§6.6.2–6.6.3**：这些节用内部安全 checkpoint，不是上线 M4；不转述攻击、密钥恢复或漏洞复现方法。防御性代码审计的报告口径：10 个开源仓、6 个语言生态，初始 198 个历史 CVE；每仓 24 次独立扫查（3 模型×8），复核后 556 个验证问题（含 358 个此前未记录）。报告给出的查找/修复指标为单次 >48.2%、F₂=52.4%、三次 >70.9%，不能当公开版本能力或零日发现率。

**金融案例；§6.6.4**：LBO 数据室 116 文件/7,877 页；建模 158 model/164 tool calls，1,078 行/3,846 公式（957 跨表）和 10 个一致性校验，重算报告零公式错误；同室投委会文档 189/193 calls、6 可编辑图、8 表，两项 <2 小时。IPO：150 文件/11,464 页，<1 小时交付 45 页、12 节、51 表；私有化：587 文件/6,242 页、<半小时、121/127 calls。精算：621,255 行、CAD 485.5M、约 3 小时、177/179 calls、12 文件；主簿 25 sheet、557,450 行、20,815 公式（10,300 跨表），376,450 规范源行、69 月三角、2024 因果回测、131,645 里程记录；丢 244,805 干扰行，49,559 分期行去重，CAD 430.7M 已赚保费误差 0.05% 内（避免 3.9× 高估）；195,246 理赔行、排 1,785 孤立项，佣金 10.47% 对诱饵 10.0%。资管四轮：251 文件、217 CSV、22,130 行；产出 4 报告+4 工作簿、118 sheet、18,100 行。流动性：32 文件，13 页方案、22 sheet/1,400 行，65% 持股下限、10% ADV 上限。都是报告案例，不是投资建议或总体正确率。

**EDA / FPGA；§6.6.5**：PyAether/Aether/ALPS 迁移 200 个模拟拓扑。数字 MSA 加速器经过 7 工具 EDA 流、ASAP7 7 nm PDK、百万门量级；两款 FPGA（Alveo V80、VeriTiger-QV19P）上验证，100 MHz，49.2M 向量逐位一致，32K 单层 136 µs。FPGA+GPU 运行 BF16 H3-Base（DiT 33.1B），生成 960×544、5.17 s 带立体声视频；不是 M4 全模型 FPGA 推理。

**报告自己列出的缺口；§7**：预训练专域资料覆盖、规模仍有空间；中训量有限且分阶段数据质量评估不全；与前沿闭源模型的编码差距尚在；effort 分配、Agent 可靠性和细粒度控制仍要改。没有披露等模型跨硬件的全栈 A/B、训练总卡时、端到端 MFU 或可验证 SSD 尾延迟分布。

### F. Newton–Schulz 完整系数（表 3，附录 C，式 37）

先令矩阵奇异值在 1 以下，必要时转置使 Gram 按较小维度生成。令 G=X·Xᵀ，每步更新 X←a·X+b·G·X+c·G²·X，最后按需转置回去。步骤编号与数值保留报告精度。

| 步 | a | b | c |
| --- | --- | --- | --- |
| 1 | 4.732508849 | -12.335020239 | 8.796253262 |
| 2 | 4.471004450 | -7.504230597 | 3.612792015 |
| 3 | 3.545602705 | -4.209203492 | 1.447531864 |
| 4 | 3.640357367 | -4.583299393 | 1.733817117 |
| 5 | 3.640357367 | -4.583299393 | 1.733817117 |
| 6 | 3.640357367 | -4.583299393 | 1.733817117 |
| 7 | 3.640357367 | -4.583299393 | 1.733817117 |
| 8 | 3.087466682 | -3.887196433 | 1.470488208 |
| 9 | 2.379997469 | -2.344821481 | 0.926746169 |
| 10 | 2.000000000 | -1.500000000 | 0.500000000 |
