---
title: "MiniMax M4 解读：2.74T 架构怎么跑，哪些任务真强"
date: 2026-12-04T07:13:49+08:00
summary: "独立榜单表现与发布状态，以及 66B 激活、SSD 分页稀疏注意力、950DT 服务点与多教师后训练的工程拆解。"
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
last_modified_at: "2026-12-22"
---

MiniMax M4 最值得看的设计，是把 2.74T 总参、66B 每 token 激活和 1M 上下文塞进同一套服务系统，还把冷历史 KV 从 HBM 卸到了 SSD。12 月 3 日的独立榜单快照已经给出明确信号：**Agent Arena 1,194 分，77 个配置里排第 17；Vals Index 61.65%，微高于 Kimi K3.1 Pro 的 60.88%，同榜每测成本却只有 $2.35 对 $6.44。** 终端执行仍是短板：在 MiniMax 自己的汇总表里，Terminal Bench 4.1 落后 Kimi 11.6 分。发布范围也要看清：12 月 3 日上线的是服务端 API 和技术报告；12 月 4 日核查仓库时，可下载权重和许可证条款还没放出来。 [官方发布](https://www.minimax.io/blog/m4) · [报告与权重状态](https://github.com/MiniMax-AI/MiniMax-M4) · [Agent Arena](https://arena.ai/leaderboard/agent/models/minimax-m4-mzi8) · [Vals Index](https://www.vals.ai/benchmarks/vals_index)

## M4 发布了什么

| 项目 | 公开规格 |
| --- | --- |
| 模型 | 原生多模态 MoE，训练覆盖文本、图像和视频；68 层（前 4 层 Dense，后 64 层 MoE），隐藏宽度 7,168 |
| 专家 | 每个 MoE 层 384 个路由专家，文本 token 选 4 个，另有 1 个共享专家；视觉 token 走按块专家选择，路由机制与文本 top-4 不同 |
| 上下文 | 预训练 24K，中训依次扩到 192K 和 1M；1M 指输入上下文窗口上限（区别于最大回复长度和长任务得分） |
| API | 官方模型 ID `MiniMax-M4`。全球按量挂牌价每百万 token：未缓存输入 **$0.80**、输出 **$3.10**、缓存读取 **$0.05** |
| 发布范围 | 官方文档已上线服务端模型；仓库标注权重待发，官方称计划在内部及外部评估后于未来几周开放，暂未给出具体日期。权重格式、许可证正文和商用权利待发布后确认，当前公布的是拟开放权重的旗舰系列 |

数据来自[固定版本技术报告 §2、4、5](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf)、[模型文档](https://platform.minimax.io/docs/guides/models-intro)与[官方价目表](https://platform.minimax.io/docs/pricing/overview)（挂牌价为 API 账单单价）。

## 2.74T 总参和 66B 激活是两笔账

**2.74T** 是部署时必须装下的参数库，**66B** 是单个 token 实际参与计算的参数，占总参 **2.41%**。文本路由常引用的 4/384 ≈ **1.04%** 只算了路由专家的选用比例，分母排除了共享专家、Attention 和 4 层 Dense；评估单 token 激活比例要看 2.41%。

先拿显存下限卡一把尺子：即便整网参数都按 4 bit 紧密打包，光裸权重就有 **1.37 TB（十进制）**，实际部署还得加上混合精度层、缩放元数据、副本权重、KV 缓存和运行态工作区。一旦把 batch 拉起来，不同 token 会命中不同专家，每步要读取的权重远高于 66B，卡数预算必须按驻留显存和活跃专家并集来算。

量化方面，官方从 1M 中训起引入 QAT，一直延续到 SFT 和 RL：路由专家线性层用块缩放 FP4，部分其他线性层和注意力 Q/K/V 用 FP8，线性层反向矩阵乘用反量化后的 BF16 操作数。这是一套混合精度 QAT，FP4 重点压的是路由专家和下文索引器。把权重和激活压瘦之后，真正棘手的系统问题只剩下一个：**1M token 的历史放哪，又怎么按时取回来。** [技术报告 §2.4](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf)

## MSA2 先选页，MFlashKV 再搬页

![MSA2 与 MFlashKV 数据流：提前两层选择页、HBM 查找、SSD 异步回填，再进入目标层]({{ '/assets/minimax-m4-kv-path.svg' | relative_url }})

1. **把历史切成直接对齐 SSD 的页。** 128 个查询头共用 1 个 KV 头，每层每 token 只存一份 256 维向量：K 用全 256 维，V 用其中未旋转的 192 维。按报告的 8-bit KV 布局，**16 token × 256 B = 4 KiB**，一个逻辑块刚好对应一页 SSD 净负载（协议头、设备内部管理和系统层额外流量另计）。
2. **索引负责找页，主分支保留全粒度。** 索引分支把每 4 个索引 key 池化为 1 个，省掉的是索引扫描和索引缓存开销，主分支 KV 本身按原粒度保留。每个 query 挑 128 个 16-token 块，最多在 **2,048 个位置**上算 softmax。对比 M3 的 MSA（16 个 128-token 块），总预算没变，选块粒度细了 8 倍。上下文继续拉长时，候选块数量同步增长，索引扫描成本仍会随历史长度上升。
3. **把读盘决定提前两层。** 从第 3 层起，目标层自己的索引器就读取提前两层的残差，提前算出目标层真正要用的块号。HBM 里留着压缩索引、常驻块和热历史；缺失块去重后，异步从本地或远端 SSD 拉进预留 HBM 槽，等另一个完成 kernel 确认可见再交给注意力计算。这提前取回的是目标层的真实选页，I/O 没按时到达就阻塞等待，不会丢块。

这套设计扩开的是可保留历史与活跃**工作集**之间的边界：冷历史规模可以超出 HBM 容量，只要当前步要读的页准时落在 HBM 里就行。估算 I/O 预算时，我会先算“每秒去重冷缺页 × 4 KiB”的净负载，再叠上请求分布、远端链路、扇出和队列尾延迟。打个比方，某层缺 26 个不重复块，净页负载约 **104 KiB**；整机带宽则必须用真实 miss 分布去算。想验证 SSD 卸载有没有真正藏进流水，关键指标是两项分布——**预取提前量**对比**提交到可消费耗时**，以及多少轮被最慢那一页拖停；再配合同模型的冷／热、多长度、多并发 HBM-only 对 SSD-backed A/B。 [报告 §2.1、§3.1、§3.3.2](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf)

## 950DT 上跑出的服务点该怎么读

| 数字 | 测到了什么 |
| --- | --- |
| **1,589 decode tok/s/chip @ 100 tok/s/user** | MiniMax 在 950DT 上报告的单一服务点。同图中 GB200/GB300 对手数据来自 SemiAnalysis InferenceX，对应不同模型、引擎与配置，展现的是各套系统达到的水位 |
| 4.48× FP8 prefill / 8.00× FP8 decode | MSA2 相对上一代 MSA 的有用注意力 TFLOP/s（各自用原生头布局），计时范围仅限注意力核，不含索引和 TopK |
| 多层 prefill 延迟约少 6% | 报告 §3.3.4 在持续受功耗约束条件下，优化输出投影的数据搬运后，下游算子频率随之抬升，超过一半收益来自后续算子 |

图里列出的纸面规格对比是：950DT 对 GB300 的 HBM 容量 144 GB / 288 GB、带宽 4 TB/s / 8 TB/s、FP4 峰值 2 PFLOP/s / 15 PFLOP/s。想把这些数字落到真实 MFU、单卡能效或自建与租赁账单上，光看峰值比值远远不够，还得拿到各阶段卡数和总时钟、混合精度有效 FLOPs、SLO 达标吞吐、实测功耗，以及 SSD、主机和网络开销。图里的 per-user 输出速率反映的是该服务点的平均 decode 节奏，线上关心的 API P99 TPOT 和 TTFT 需要单测。不过报告 §3.3.4 的实验方法很值得抄作业：在热稳态下把频率、功耗、吞吐一起记下来，对完整层序列做 ABBA 交替测试，比测一次孤立算子可靠得多。 [报告图 1、图 6、§3.3.4](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf) · [InferenceX](https://github.com/SemiAnalysisAI/InferenceX)

## 多教师在策略蒸馏：分池训练，单模交付

![多教师在策略蒸馏：各域先并行训练教师；学生生成轨迹，由对应教师对同一轨迹打分，再更新统一学生]({{ '/assets/minimax-m4-mopd-path.svg' | relative_url }})

MiniMax 先用不同集群并行训练领域教师，再通过多教师在策略蒸馏（MOPD）合进一个模型。**学生自己先跑工具调用轨迹**，对应的领域教师在完全相同的历史和工具结果下，对学生实际吐出的 token 打分，训练信号主要来自教师与学生的 log-prob 差。这些教师是独立模型（区别于 MoE 层里的路由专家），只在离线蒸馏阶段介入，线上部署只需要跑统一后的单个学生。

论文的阶段消融给出了一组实用数字：在三项示例里，先短后长的轨迹训练只用了约 **10%–15%** 的全长训练卡时，就补回了相对教师约八成或更多的差距；后续拉长轨迹在 **40%** 以内的全长预算下逼近教师。这一节还有组很有价值的投机解码对照：早期用 1 个 MTP 模块，长上下文阶段换成 5 层 DSpark（draft loss 不回传主干）。编码 RL 期间，冻结 draft 的 EAL（含主模型 bonus token）从 **4.42 掉到 4.23**；改为联合训练并回放 rollout 时的真实起草锚点后，EAL 稳在 **4.4–4.6**。 [报告 §2.4.3、§6.3.4、§6.4.2](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf)

## 独立榜单与官方表里的强弱分布

| 证据 | M4 | 对照与读法 |
| --- | ---: | --- |
| **独立：Agent Arena 综合** | **1,194 ± 41**，第 17/77 | 3,894 sessions，站方估计名次区间 10–26。完成任务信号 1,228（第 11），而 Bash 可靠性只排第 52，终端执行稳定性明显拖后腿 |
| **独立：Vals Index v2.2** | **61.65%，$2.35/测试** | Kimi 60.88%/$6.44，DeepSeek 1017 59.66%/$0.66，Fable 5.2 70.06%/$17.94。比 Kimi 高 0.77 个百分点、便宜约 63.5%；两模型页面误差分别为 ±1.28、±1.33，拉开差距的其实是成本 |
| **独立：Vals Finance Index** | **63.74%，$1.07/测试** | Kimi 56.01%/$2.51，Gemini 4 Neon 68.31%/$4.88。金融子集相对 Kimi 的领先幅度比综合榜更明显，成本也低得多 |
| **独立：Vals Terminal-Bench 4.0** | **44.95%** | Kimi 63.64%，M4 落后 18.69 个百分点（与下方 4.1 分属两个版本，分开看） |
| **发布表：FrontierCode-AA 2.0** | **33.0** | Kimi 25.5、DeepSeek 1017 28.2、Opus 5.5 46.9。报告附录注明由 AA 用 Stirrup 测，属代码单项成绩 |
| **发布表：Terminal Bench 4.1 / SWE-Marathon v1.2** | **56.6 / 44.0** | Kimi 68.2 / 39.2，Opus 5.5 59.1 / 72.5。两项互有胜负；Terminal 表混用了不同 harness |
| **发布表：FrontierCS 2 (FCI) / OSWorld v2.1** | **46.6 / 80.0** | Kimi 32.0 / 79.6；FCI 按官方协议，OSWorld 为 MiniMax 自测 Full Set（同表中 Fable 5.2 跑的是 Offline Set） |

链接汇总：[Agent Arena 模型页](https://arena.ai/leaderboard/agent/models/minimax-m4-mzi8)、[Vals 原榜](https://www.vals.ai/benchmarks/vals_index)、[Vals 金融原榜](https://www.vals.ai/benchmarks/finance_index)、[终端 4.0](https://www.vals.ai/benchmarks/terminal-bench-4)、[M4 模型页](https://www.vals.ai/models/minimax_MiniMax-M4)、[Kimi 模型页](https://www.vals.ai/models/kimi_kimi-k3.1-pro)、[AA FrontierCode 方法与榜单](https://artificialanalysis.ai/evaluations/frontiercode-2-0)、[报告表 2 和附录 B](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf)。

读报告宣传时有两处容易看偏：其一，“30 项中 27 项领先”只算报告自己划出的开放权重对比栏，M4 统一开 Max 档；其二，[WebDev 原榜](https://arena.ai/leaderboard/code/webdev) 上 M4 的 **1,725 是 AutoEval 分**，其他同行大多靠真人投票。独立 Vals Index 衡量的是产业任务的加权组合，和模型报告里的代码单项各有侧重；12 月 4 日核查时尚未见到 M4 的 AA 通用 Intelligence Index 分数。

## 计费怎么算到单任务成本，以及怎么试

按官方全球挂牌价，M4 每百万输出 token 比 M3.1 Flash 贵 **5.17 倍**。账单最终花多少，取决于单任务请求量和一次通过率。给一个可直接复算的基线：假设某个任务累计 100K 未缓存输入、400K 缓存读、50K 计费输出，纯模型费约为 **$0.255**（$0.080 + $0.020 + $0.155），工具、重试和其他外围服务另计。

五档 effort 的性价比差得很远。报告图 28 里，从 low 切到 max，OSWorld 分数从 **69.4 升到 80.0**，输出量涨到 **1.9 倍**；Frontier Finance 从 **56.7 升到 64.1**，输出量直接拉到 **5.7 倍**。选型时我会把**一次通过率、美元/通过任务、P95 总耗时**绑成一组指标来看，单看百万 token 单价或首字后的吐字速度很容易误判。 [价格](https://platform.minimax.io/docs/pricing/overview) · [报告图 28](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf)

**建议做法：** 现在就值得把 M4 拉进长代码仓、可验证系统工程和金融文档的 API 对测。先固定 harness、工具权限、测试集、effort 档位和成本统计，直接和 Kimi、DeepSeek 1017 及闭源基线对照。打算自托管的团队先等权重和许可证落地，拿到后优先压测四项：**SSD 缺页尾延迟、每请求冷读量、同 SLO 输出吞吐、整机焦耳/输出 token**。眼下 M4 在独立评测里已经拿到了过硬的 agent 效果和成本证据；跨硬件的性能账本，还差一份同模型可复现的对照。

## 技术附录：原报告参数、公式与实验数字 {#technical-appendix}

以下按[固定版 78 页技术报告](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf)的章节编号整理，收录 MiniMax 披露值及报告引用的供应商、评测机构数据，表格精度按原报告保留，空缺项留白。

### A. 模型、架构和训练输入（§1–2、§4–5）

**整体规格与图 1**：总参 2.74T；每 token 激活 66B；1M 上下文；950DT 在 100 tok/s/user 的点为 1,589 decode tok/s/chip。图列 950DT/GB300：HBM 144/288 GB，4/8 TB/s，FP8 1/5、FP4 2/15 PFLOP/s。NVIDIA 曲线取自 InferenceX 跨模型对照。

**MSA2 注意力；§2.1，式 1–6，图 3**：主 MQA 为 128 个 Q 头共享 1 个 256 维 KV，每位置缓存一份；K 用全 256 维（64 维旋转），V 用不旋转的 192 维。块选择由 16×128 改为 128×16，预算保持 2,048。索引为 16 Q 头、1 个 128 维 K，文档内每 4 个 key 池化，每块 4 个池化 key；跨窗口和头取最大值后选 top-128，保留首块和局部块。索引 KL 每头对齐 8 个主头，梯度与主干隔离。前瞻 m=2，取 Attention 后、MoE 前残差，头两层无前瞻。共享 KV 相对 MSA 的每 token 主 KV 体积约为 1/4；前瞻窗口覆盖两段 MoE 和一段 Attention。

**视觉输入与编码；§2.2，图 4，式 7–8**：动态分辨率的宽高为 28 的倍数；2×14×14 patch/stride，单图重复一帧，视频奇数尾帧重复。ViT-H 规格，32 层、约 631M；每段最多 4 个压缩帧（8 个采样原帧），段内时空双向注意力，段间互不可见。每头 80 维：时间/高/宽各 26 维旋转、2 维不动，频率 10000^(−2j/26)，j=0…12。两级 GELU 投影再做 2×2 空间合并，每语言 token 对应 28×28 区域；图像 token 约减 4×，成对视频帧减 8×。无绝对位置嵌入、无 CLS；预训练不加视频时间戳文本。

**Muon 优化器；§2.3，图 5**：矩阵更新缩放 0.2√max(m,n)，目标 RMS 约 0.2；embedding、LM head、ViT 和非矩阵参数走 AdamW。QKV 按头切、FC1 按 gate/up 切再正交化；QK-Norm 控尺度。TF32 的 10 步 Polar Express 对小奇异值抬升不足，M4 改用表 3 的 10 步多项式调度，把归一化到约 10⁻⁵ 的小奇异值推近 1；图 5 右侧展示数值精度曲线。

**路由分模态；§2.4.1，式 9–10**：文本用 s+b 选 top-k，gate 用无偏 s 在选中专家内归一化，再乘 γ。持续同向负载失衡会加大 bias 步幅，饱和封顶；反向时纠正并重置计数。视觉在连续视觉块内由每专家选 cB=min(⌈k·长度/E⌉,长度) 个 token，按原始分数竞争，隔离跨块泄漏；视觉 token 不进文本路由偏置统计，也不参与对应辅助负载损失。

**低精训练、草稿和位置编码；§2.4.2–2.4.4**：1M 中训起做 QAT，贯穿 SFT/RL。路由线性层用一维块缩放 FP4（不用随机 Hadamard）；共享专家、注意力投影等支持的层用 FP8。线性反向用反量化操作数做 BF16 GEMM；主注意力 QKV 是无块缩放 E4M3；索引 Q/K 块缩放 FP4，分数用反量化 BF16。V 的梯度重放概率缩放与舍入。早期 1 个 MTP 模块换成 5 层 Dense DSpark，draft loss 不回传主干。各模态在主干共用 1D 位置，部分 RoPE，YaRN 不重标注意力温度。

**预训练与中训配置；§4–5**：68 层（4 Dense / 64 MoE），宽度 7,168；384 路由专家，文本 top-4，1 共享专家，FFN 中间宽度 5,120。序列长度按预训练 24K → 中训 192K → 1M 推进，随后收尾；YaRN 倍率始终基于 24K，阶段间重置优化器状态。预训练峰值 LR 2×10⁻⁵，weight decay 0.1；zero-centered RMSNorm，QK-Norm 参数同样做衰减。ViT 承继 CoCa 风格训练的编码器，投影重初始化，编码器 LR 为 LLM 的 0.1×。

**训练数据；§4.1、§5.1–5.2**：预训练混合网页/书/论文/PDF/代码/视频/视觉数据，做图像质量与图文相关性筛选、去重，并构造 OCR、指代定位、GUI、视觉编码等任务。中训加入长文理解、跨轮任务轨迹与可验证环境，做质检、重写或损失掩码，保留短上下文回放。第三阶段为轨迹为主的 ChatML SFT，沿用 1M 阶段的 YaRN。全程训练 token 总数和逐阶段绝对计算量未披露。

### B. Kernel、通信、内存和系统（§3）

**Attention IO；§3.1，式 11–17**：令 T=kBk、G=Hq/Hkv=128。矩阵 FLOP=2HqNT(dk+dv)，指数计算个数=HqNT，每次指数对应 2(dk+dv)=896 矩阵 FLOPs。IO=HqN(sQ+sO)+HkvNT·sKV；KV 主导时算术强度近似 2G(dk+dv)/sKV。反向 Q-outer 复用 Q/dO、原子累计 dKV；KV-outer 复用 K/V、原子累计 dQ，两者内层读量比 G/Bk=8。共享 K/V 先片内合并 dK/dV，原子流量相对分离 K/V 为 256/(256+192)≈57.1%（代数推算值）。

**页与 TopK；§3.1、§3.3.2，图 11**：16 token×256 维×8 bit=4 KiB。按报告 1M=1,048,576 的索引容量计，共 65,536 块、16-bit 块号；FP16 排序分数编码拼接 16-bit ID，用 32-bit 比较。冷历史放本地或远端 SSD；HBM 留索引和热/固定块；跨 query 去重并预留槽，prefill 给 decode 预热。I/O 提交和完成拆成两个 kernel，中间无常驻轮询，等最后一个块就绪再计算。4 KiB 指逻辑页大小。

**训练流水；§3.2，图 7**：图示为 PP=4、VPP=2、8 个 microbatch 的拓扑示例。ViT 各 rank 复制，LLM 之前做 ViT forward，之后重算并 backward，与权重 all-gather 和梯度规约重叠。LLM 用交错 combined-1F1B+EP+CP；采用选择性重算（避开激活 offload 与 RDMA 争链路），最后一次使用后立即释放 MoE/FC1/EP 缓冲，并限制 cooldown 期间 host 提交前瞻。

**多层负载平衡与训练恢复；§3.2.1–3.2.4，图 8–10**：热专家冗余副本到 GEMM 前才同步权重，DMA 跨 rank 搬运重叠本地规约，主副梯度归并，并保留 DeepEP 兼容。视觉三级平衡：DP 按样本估成本、LPT 重排整图、尖峰时由 ViT-CP 按 token 切 Transformer（图 8 用 max/mean>1.5 演示）。MagiSparse 按真实 scan/attention 工作量分区且不 padding，跨节点历史 KV 先按节点聚合；双分支前反向错开 Index K / Main KV 交换和梯度规约。KL backward 前移到 MoE 派发反传旁，主 KV 交换前移到 MLP forward。MGraph 对齐全 rank 时钟，用依赖图追关键路径并以健康算子估可恢复步时，恢复后用流水预热降开销。

**训练故障账；§3.2.4，式 18**：失时=检测+定位+重启+重载（最后一项含回到 checkpoint 损失的进度）。措施包括预构建扩展、共享 Triton/autotune 缓存、数据索引每节点读取一次、prologue 预热。状态同步拷到 pinned host 缓冲，异步刷持久层，缓存元数据、迭代遍历 state dict 并跳过重复验证。报告未给统一重启 SLA。

**超节点推理；§3.3.1**：三项独立实验分别为——按索引分数排序后优先尝试固定 softmax 参考值、必要时回退完整 online 更新，MSA2 kernel 约 +10%；两层前瞻索引独立放到一组设备，端到端延迟约 −10%、吞吐损失 <2%；QK GEMM 融合 RMSNorm/RoPE/FP8/KV 写入且 O GEMM 融合 reduce-scatter 避免 HBM 往返，端到端约 −8%。三组数字口径各自独立，不要直接相加。

**Attention–FFN 分离；§3.3.3，图 12，式 19–20**：单专家 h=7,168、f=5,120：n 个 token 为 6hfn FLOPs，权重 3β₄hf bytes；每 token 激活 c=β₄h+2β₄f+2h。强度=6hfn/(3β₄hf+cn)，半饱和 n=3β₄hf/c。共置 n=sKDB/E；分离以 g 个 EP16 组接 RA 个注意力 rank，RF=16g，n=sKbRA/(Eg)≈bRA/(12g)（报告近似，s 是当轮每请求的处理 token 数）。理想流水节拍 max(TA,TF,TC)，共享专家跨 microbatch 融合；INT8 combine 的 payload 相对 16-bit 减半。图 12 的归一化分析模型显示：EP8 权重读时间约 EP16 的 2×；EP32 保持可用单专家批量不变，约减半 FFN/combine 交叉点耗时。

**功耗墙与小批 decode；§3.3.4–3.3.5，图 13**：高功率投影会拉低后继算子频率；等时长低功耗替身让下游约快 10%，限资源或强制串行使受限算子约慢 60%–150%。改输出投影复用后多层 prefill 延迟约少 6%，过半收益来自后继算子；实验用 ABBA 控温度和频率历史。Fast MegaEngine 把 attention-side 与 MoE-side 融合为持久链，68 层 136 个 kernel（索引 rank 137 个），逐步不等 host；独立 rank 放全 68 层索引投影和缓存，其余 rank 分 128 主头；把 n+1 层 Top-128 塞进 n 层无路由计算的 workgroups 上。

**图 6：注意力有用 TFLOP/s / 同工况 MSA。** 数值为倍率，按各自原生头布局测得；BF16 反传含 Attention 概率重算，计时范围不含 Indexer 和 TopK。

| 方法 | BF16 前向 | BF16 反向 | FP8 prefill | FP8 decode |
| --- | --- | --- | --- | --- |
| QSA | 0.23 | 0.09 | 0.96 | 0.70 |
| GLM DSA | 2.32 | 0.83 | 2.41 | 3.88 |
| V4-Pro CSA | 3.57 | 0.96 | 3.26 | 6.30 |
| MSA | 1.00 | 1.00 | 1.00 | 1.00 |
| MSA2 | 3.98 | 1.54 | 4.48 | 8.00 |

### C. 后训练、RL 系统和评测方法（§6.1–6.5、附录 B）

**MSynth；§6.1，图 14–15**：1 条标准流水从真实工作场景出发，3 条定向支线补学生能力缺口（补低分能力类、从脱敏轨迹提取反复失败模式、用自愿提供的内部快照复原失败场景），共同进 Mill。任务、环境、隐藏 verifier 分离，通过作者/求解者/审查者循环检查可判定性、难度、测试覆盖及泄漏。代码示例同时挖真实 repo 问题，并构造带单项约束的回归检查。

**Scale-out / CISPO；§6.2，表 1，式 21–22**：报告称 RL 耗费预训练算力的 21%。从同一个 SFT 冷启动并行跑 28 条，覆盖 7+ 领域：代码 9、终端/Agent 6、电脑操作 4、设计 2、科学 2、安全 1、金融 2、其他 2。CISPO 对逐 token 当前/rollout 策略比率做上界裁剪并停梯度，按总 token 数归一，采用 FP4 RL。Muon 更新矩阵；AdamW 的 ε 抑制 on-policy 正负样本抵消后的小噪声，稳住 LM head 等参数。从高精度 SFT 起步时用 FP32 master 权重，或同步到 FP4 时用随机舍入，用以保留小更新，按域分别验证启用。

**推理档位与 RL 扩展；§6.2.3–6.2.5，图 16–17**：按组联合惩罚轨迹长度和交互轮数，成本上限低于正负奖励间隔，防止把动作拆碎、用更多 tool turns 换 token 减少。在图中对比工况下，它拿到更好的 pass rate，输出 token 约为纯长度惩罚的 80%。跨 harness 做 rollout，用领域可验证结果奖励并惩罚失控行为；图 17 展示 DeepSWE v1.1、ProgramBench、AutomationBench、OSWorld v2.1，横轴为各训练轨相对进度/相对算力。

**目标函数和超参；式 23–36**：LM-head 行的梯度由优势乘（真实 token 指示−预测概率）再乘隐藏态；AdamW 更新分母 √v̂+ε。同 prompt、同 effort b 内构成子组；惩罚系数 k(b)=k₀exp[−(b−bmin)/τ]，τ=λΔb。token 与轮次分别减同组低分位、负 excess 置零，再按参考尺度及 γ 加权、封顶 Cmax。二元奖励 Cmax<1 保证成功仍排在失败前。MOPD 以 clip(logπteacher−logπroll,−cA⁻,cA⁺) 替换 CISPO 的任务优势；router 漂移分析将梯度分为偏置与噪声，Nesterov 当前权重 1−β²。部分量化布局与训练阈值的实参未在报告披露。

**Scale-in / MOPD；§6.3，图 18–19**：学生 on-policy 生成，教师仅前向打分同一历史下的 sampled token；教师−学生 log-prob 差做非对称裁剪，不做均值化或标准化。按任务选教师，混合配比兼顾轨迹长短和有效训练 token。Muon β=0.95 的 log-prob gap 平台约 −0.060，0.80 约 −0.048，0.50 无进一步平台收益。100 步纯噪声位移比预测 0.466×、64 个 router 矩阵实测 0.464×；β=0.80 当步梯度占 36% 线性权重/74% 方差能量，0.50 的方差份额为 96.4%。三项 horizon 消融里，短轨迹阶段用约 10%–15% 全长 GPU-hours 收回至少约 80% 教师差距；分段扩长在 40% 预算内达到或略超教师，另外两个全长例用到 >2.5× 分段算力仍未追上。

**Forge 执行与热切；§6.4.1，图 20–24**：Rollout/Trainer 共用加速池，OPD 教师放另池并行打分。Windowed FIFO 约束策略陈旧，预测器用 AFlow 事件预测 tool 时间/输出、剩余轮次和 token，按负载阈值调 PD 和 Fast Lane。P/D 原地热切 5–10 s（含权重搬运与重分片）；相比固定划分 / 滞后反应切换，单位时间完成轨迹 +51% / +13%。长尾迁 KV 并记录行为 log-prob/策略版本，P90/P99 陈旧 −37%/−68%。一次 MOPD 可同时服务 >40 教师版本（与表 1 的 28 条训练轨不同口径）。3T 级切权重从文件系统 >100 s 降到 RDMA 池 <10 s，压缩增量占全权重 1%–10%。平时按队列深度触发，阻塞窗口头则抢占。

**训练与 rollout 反哺；§6.4.2，图 25–27**：Tree-MSA 沿 KV 块界合并同轨迹前缀，branch 只见祖先，输出映射回独立 loss。主路径优先 packing，图示 M=7 例只复制根 A，不复制深层 A/C/E。按可见祖先长度做 CP 与索引，隔离 sibling 泄漏。路由从真实 rollout 回放：训练复制追热点，下一轮 rollout 用 n−1 统计静态布位；对比无 EPLB，训练约 +15%，decode +18%，小 EP prefill +6%。DSpark 用真实拒绝后的起草锚点回放：冻结 draft 前后 10 步 EAL 从 4.42 降至 4.23，联合训练加 RAR 维持在 4.4–4.6（含 bonus）。冻住 ViT/投影且预处理 bitwise 对齐时，共享视觉编码让多模态 RL 平均端到端吞吐 +4.6%。

**容灾与 Agent 接入；§6.4.3–6.4.4**：异步逐迭代持久化模型与 optimizer，单次故障边界至多丢 1 轮；进程崩溃保留 HBM 句柄，本机回收约 7 s。按瞬时或节点故障选重启或备用节点，低优先级备用机平时仍贡献 KV/DRAM/SSD。AFlow 分为三层：任务表示、Agent/Service 抽象、分布式运行时；兼容网关绑定 token、行为概率和轨迹元信息，只在主线计算 loss，压缩和辅助调用可 mask。

**评测设置；§6.5、附录 B**：默认 temperature=1.0、top-p=0.95，表 2 中 M4 统一用 Max。FrontierCode 由 AA/Stirrup 测；Terminal 4.1 竞品来自 AA，Neon 用 Antigravity CLI，其余用 mini-swe-agent；SWE-SWEEP 的 M4/Kimi 用 mini-swe-agent 2.4.5，每任务 4 次；ProgramBench 的 M4 用 OpenCode 2.2.7。Code++ 50 题每题 8 次，Neon/6.2 Sol/其他分别走 Antigravity CLI/Codex/Claude Code；WebDev M4 为 AutoEval。OSWorld M4 用 Claude Code+自家 MCP Full Set（Fable 5.2 跑的是 Offline Set）。Analog Design M4/Fable 内测分别 3/1 次；Frontier Finance 判分用 3 次 M3.1 Flash 多数决；Banker Tool 用 OpenCode 1.17.18 和 M3.1-Flash 判分；YC-Bench 对 seeds 1/2/3 取均值，保留近 20 轮。

**图 2 / 17 / 19 的轴。** 图 2 横轴为相对 RL compute（标出 1×、20×、40×、60×、80×、100×），虚线与阴影段为外推值。图 17/19 展示不同域的相对曲线，未给出可换算的绝对横轴卡时。

**图 28：五档 effort 的分数与低→最高代价。** 倍率指轨迹输出 token 比值。

| 档位 | Code++ | OSWorld v2.1 | Frontier Finance |
| --- | --- | --- | --- |
| low | 32.0 | 69.4 | 56.7 |
| medium | 40.0 | 74.6 | 59.9 |
| high | 47.0 | 75.0 | 61.5 |
| xhigh | 49.0 | 78.4 | 62.6 |
| max | 50.3 | 80.0 | 64.1 |
| Δ / output × | +18.3 / 1.5× | +10.6 / 1.9× | +7.4 / 5.7× |

### D. 报告表 2：30 个指标 × 8 个模型

下表完整保留报告表 2 原值（— 为缺项；1,194 等属榜单分，YC-Bench 为美元净值、M=百万，其余沿用各基准原单位）。“27/30、代码 10/11、科研工程 5/6”均在报告所选的开放权重组内统计（含拟开放的 M4）。图 1 标 DeepSeek Agent Arena 为 1,108，表 2 为 1,104，这里取表 2 快照。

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

**设计、游戏和视频案例（作者展示）；§6.6.1，图 29–31**：石拱跨度 5 m、拱顶石厚 0.38 m；提花机 200 钩、80 卡；港口游戏 20/40 英尺箱体外长 6.058/12.192 m，脚本完成 3 个中继。滑雪路线 10 m 游戏网格对 4 m IGN 源网格，2,002 个路线点，绝对误差中位数 0.30 m、最大 14.1 m。Marina Bay 75 s、7 种风格，共用路径，切换帧 29.83 s、Cycles 图 66.00 s；三轴转向架以 1/8 速度看悬架，标注帧 13.79/21.54/30.75 s。

**安全评测范围；§6.6.2–6.6.3**：测的是内部安全 checkpoint（非上线版 M4），这里只收录防御性代码审计规模与指标：10 个开源仓、6 个语言生态，初始 198 个历史 CVE；每仓 24 次独立扫查（3 模型×8），复核后 556 个验证问题（含 358 个此前未记录）。查找/修复指标为单次 >48.2%、F₂=52.4%、三次 >70.9%。

**金融案例（报告案例）；§6.6.4**：LBO 数据室 116 文件/7,877 页；建模 158 model/164 tool calls，1,078 行/3,846 公式（957 跨表）和 10 个一致性校验，重算报告零公式错误；同室投委会文档 189/193 calls、6 可编辑图、8 表，两项 <2 小时。IPO：150 文件/11,464 页，<1 小时交付 45 页、12 节、51 表；私有化：587 文件/6,242 页、<半小时、121/127 calls。精算：621,255 行、CAD 485.5M、约 3 小时、177/179 calls、12 文件；主簿 25 sheet、557,450 行、20,815 公式（10,300 跨表），376,450 规范源行、69 月三角、2024 因果回测、131,645 里程记录；丢 244,805 干扰行，49,559 分期行去重，CAD 430.7M 已赚保费误差 0.05% 内（避免 3.9× 高估）；195,246 理赔行、排 1,785 孤立项，佣金 10.47% 对诱饵 10.0%。资管四轮：251 文件、217 CSV、22,130 行；产出 4 报告+4 工作簿、118 sheet、18,100 行。流动性：32 文件，13 页方案、22 sheet/1,400 行，65% 持股下限、10% ADV 上限。

**EDA / FPGA；§6.6.5**：PyAether/Aether/ALPS 迁移 200 个模拟拓扑。数字 MSA 加速器经过 7 工具 EDA 流、ASAP7 7 nm PDK、百万门量级；两款 FPGA（Alveo V80、VeriTiger-QV19P）验证通过，100 MHz，49.2M 向量逐位一致，32K 单层 136 µs。另有一组 FPGA+GPU 运行 BF16 H3-Base（DiT 33.1B）的实验，生成 960×544、5.17 s 带立体声视频。

**报告列出的缺口；§7**：预训练专域资料覆盖与规模仍有提升空间；中训量有限，分阶段数据质量评估还不完整；与前沿闭源模型的编码差距仍在；effort 分配、Agent 可靠性和细粒度控制继续待改。报告未公开同模型跨硬件全栈 A/B、训练总卡时、端到端 MFU 或可复现的 SSD 尾延迟分布。

### F. Newton–Schulz 完整系数（表 3，附录 C，式 37）

先将矩阵奇异值缩放到 1 以下，必要时转置使 Gram 按较小维度生成。令 G=X·Xᵀ，每步更新 X←a·X+b·G·X+c·G²·X，最后按需转置回去。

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
