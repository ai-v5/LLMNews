---
layout: post
title: "Agentic RL 怎么配卡和 CPU：DeepSeek-V4.1 与 Kimi K3.1 的 GB300 三池推演"
date: 2026-11-24T16:21:00+08:00
summary: "基于公开推理、训练和沙盒数据，在同一任务合同下推演两种模型的 GB300 NVL72 三池配比，算出启动规模、每小时有效组数、策略滞后预算和瓶颈灵敏度，附复算脚本与数据。"
last_modified_at: "2026-12-22"
section: explainer
label: "强化学习系统与集群容量"
tags: [Agentic RL, DeepSeek, Kimi, GB300, 算力建模, 沙盒]
demo: false
sources:
  - title: "DeepSeek-V4.1-Flash 模型卡与 1017 更新"
    url: "https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash"
  - title: "Moonshot：Kimi K3.1 Pro 模型卡"
    url: "https://huggingface.co/moonshotai/Kimi-K3.1-Pro"
  - title: "NVIDIA：公开推理 benchmark 原始数据"
    url: "https://developer.nvidia.com/search-data/nv_inference_benchmark.json"
  - title: "Megatron-LM：Kimi K3/K3.1 训练配方与进度"
    url: "https://github.com/NVIDIA/Megatron-LM/issues/6872"
  - title: "Amazon：Sandman 生产环境 trace"
    url: "https://arxiv.org/html/2610.39711"
  - title: "腾讯微信：WeEnv CPU 沙盒测量"
    url: "https://arxiv.org/html/2609.30766"
---

面对同一组代码智能体任务假设，DeepSeek-V4.1-Flash 的独立作业基线预算为 **360 卡 rollout + 72 卡 learner + 3,072 个沙盒物理核**（6 柜 NVL72）；Kimi K3.1 Pro 为 **864 卡 rollout + 288 卡 learner + 2,304 个沙盒物理核**（16 柜 NVL72）。在这一合同下，前者每小时产出约 **6,376 个完整有效组**，后者约 **4,666 组**；rollout、CPU、learner 的建模工作负载分别在 **80% / 62% / 78%** 和 **80% / 60% / 79%** 左右。

这里算的是两个各自独立的作业预算。如果要在同一条产线上交错训练两个模型，得各自保留模型身份、版本和数据合同；只有确认到达负载和尾部错峰、且内存/镜像/租户隔离达标后，CPU 池才适合合并。

三件事最容易推翻上面的配比：单次尝试生成 token 翻倍、沙盒核秒成倍上涨、工具返回把训练序列撑长。第三件事尤其隐蔽，它完全不会体现在输出 tokens/s 上。所以我会先核对公开数据的分母，再把变化折算成卡数、核数和队列，而不是照着某一次跑分拍一个固定的 3:1。

[下载复算脚本]({{ '/assets/data/agentic-rl-gb300/model.py' | relative_url }}) · [下载场景 CSV]({{ '/assets/data/agentic-rl-gb300/scenarios.csv' | relative_url }})

## 1. 一条轨迹消耗哪三类资源

| 资源池 | 实际干的活 | 最先打满的资源 | 优先采集的指标 |
|---|---|---|---|
| Rollout GPU | 首轮 prefill；循环生成工具调用和推理 token；追加工具返回后再 prefill；长会话恢复 KV；记录行为 logprob 与策略版本 | prefill 算力与通信；decode 权重、KV 读带宽及 EP；挂起期的 KV 容量 | 真实采样并发下的 assistant 输出 tok/s、未缓存 prefill tok/s、缓存复用/回读、TTFT/TPOT、每轮队列与显存占用 |
| 沙盒 CPU | 启动环境并恢复项目与依赖；跑 shell、构建、测试；执行终验 verifier 回归；写回结果并回收 | 过程峰值核数、主存、镜像拉取/盘、网络与准入；外部工具可能受 QPS 限流 | 整轨迹核秒、活跃进程与峰值、镜像命中、环境开到关的墙钟、起容器及 verifier P95/P99 |
| Learner GPU | 把可用组 pack 成批次；按需重算 old/ref logprob；策略前反向；梯度通信、优化器更新、存盘和发权重 | 全参数状态容量、长序列激活与 CP、专家通信、权重转换与发布 | 实际计算的序列 tok/s、有效 loss tok/s、MFU 定义、有效组/s、停顿、权重发布到样本消费的版本差 |

三个池并不是单向流水线。单个 episode 会在 GPU 和沙盒之间来回跳转，跑完才结算 reward；GRPO 还得等同题的其他 sibling 汇合。如果 reward 来自模型打分而非确定型 verifier，建议单列第四个 GPU 容量池。

沙盒核秒对所有尝试一视同仁，超时、同质奖励过滤、旧版本丢弃和环境重试全都在烧 CPU。进训练看的是奖励可区分、格式完整且未超时的组，和模型答对率是两回事。本文基线假设代码/工具类任务分布，上下文没有打满 1M。

## 2. 公开数据校准：先看清分母

### 模型与硬件参数

- DeepSeek-V4.1-Flash：官方报告为 552B backbone + 196B Engram（另计视觉、DSpark 等辅助模块），40 层 Causal Encoder–Decoder，prefill 激活约 8B、decode 激活约 16B，1M 上下文，区别于 1.6T 的 V4-Pro。1017 是后训练小更新；11/20 InferenceX 点引用的[原始配置](https://github.com/SemiAnalysisAI/InferenceX/blob/1b1eec0/inferencex-e2e/configs/nvidia-master.yaml#L6820-L6881)指向原始权重仓且未锁死 SHA，因此按原始权重仓记账。分阶段激活意味着 learner 要核对训练到底走哪条路径、生成位置是否复走 decode，直接拿 8B prefill 乘 6 会低估训练算力。[技术报告](https://arxiv.org/html/2609.19969v1) · [模型卡](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash) · [1017 更新](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017)
- Kimi K3.1 Pro：公开权重卡标注总量 2.8T、激活 104B，93 层含 69 层 KDA 与 24 层门控 DSA，896 个路由专家选 16 加 2 个共享专家，上下文 1,048,576。官方 QAT 的前向权重用 MXFP4、激活 MXFP8；梯度、主权重和优化器状态仍按更高精度记账。Moonshot 披露了比 K3 投入更多后训练算力，未公开自家分池比例和每步资源账。[模型卡](https://huggingface.co/moonshotai/Kimi-K3.1-Pro#2-model-summary) · [官方发布](https://www.kimi.ai/blog/kimi-k3-1-pro)
- GB300 NVL72：36 颗 Grace、72 张 GPU，单卡 HBM 带宽约 8 TB/s。公开规格有 288 GB 标称和 279 GB 数据表两个值；容量账保守取 279 GB，上线后以进程实测可用字节为准。整柜 360 PFLOP/s 是 BF16 稀疏峰值，折合单卡 **2.5 PFLOP/s BF16 dense**；BF16/混精 learner 的效率按这个 dense 基准算，用稀疏或 FP4 峰值只会把效率算虚高。[NVIDIA 规格](https://www.nvidia.com/en-us/data-center/gb300-nvl72/) · [Blackwell Ultra 数据表](https://resources.nvidia.com/en-us-blackwell-architecture/blackwell-ultra-datasheet?lx=AJq6FY) · [NVIDIA dense 口径实例](https://research.nvidia.com/labs/gear/gr00t-2/assets/gr00t2_whitepaper.pdf)

### Rollout 锚点：先只算输出 token

| 模型与实验 | 公开数据可复算的数值 | 适用边界 |
|---|---|---|
| DS-V4.1-Flash，GB300，MLPerf Endpoints，4 卡 | c128 输出 14,287 tok/s（3,572/卡），P90 TTFT 158 ms；c512 输出 35,185（8,796/卡），P90 TTFT 311 ms；c1024 输出 49,702，P90 TTFT 4.07 s | 同模型的短输出量化路径（平均输出约 0.9–1.1K）；整柜按 18×4 卡的扩展需要单独测。[MLPerf run](https://results.mlcommons.org/endpoints/report?run=2089aadd-d1d0-4083-8d74-b059c10f4d31&source=phase2&submission=c0b99dd8-3157-4985-a669-acb2a6659c2a) |
| DS-V4.1-Flash，GB300，InferenceX AgentX，11/20 | 10P+32D：151,371 输出 tok/s ÷ 42 = **3,604/分配卡**，P90 TTFT 2.41 s；24P+32D：424,594 ÷ 56 = **7,582/分配卡**，P90 TTFT 7.11 s | 按 output total ÷ wall time ÷ (P+D) 算。后一点报告字段约 13,252 **每 D 卡**（不能乘 56）；按整柜购买折算约 2,102 / 5,897。约 97% 的前缀命中率出自静态回放，没经历 RL 权重切换。[原始数据](https://developer.nvidia.com/search-data/nv_inference_benchmark.json) · [运行](https://github.com/SemiAnalysisAI/InferenceX/actions/runs/43089248484/attempts/2) |
| Kimi K3.1 Pro，GB300，AgentX | NVIDIA Dynamo 无投机：8 卡 TP8/c32 **39.89 系统输出 tok/s/卡**；24 卡 2P1D/c48 **23.08**。另一次 11/08 InferenceX/Dynamo vLLM 的 48/56/32 卡运行，公开 output 字段为 **148/228/286**，P90 TTFT 3.50/8.08/11.38 s | 两套后端各成口径；后者启用了 MTP，原始行缺少输出总数和 P/D 卡分项，保留字段值供参考。同名 case 的 19.2K/37.8K 是含输入与 cache 的总 token 指标。[Dynamo](https://docs.nvidia.com/dynamo/dev/recipes/kimi-k3-1-pro#performance-results) · [InferenceX](https://github.com/SemiAnalysisAI/InferenceX/actions/runs/42501370812) · [vLLM](https://vllm.ai/blog/2026-11-04-kimi-k31-pro) |
| Kimi K3.1 Pro，短数学 RL，16 GB300 | Inferact 一对旧诊断单步：BI 一致路径 2,640 生成 tok/s，约 **165/卡**；摊入 actor 等阶段后的完整 1,336 s 约 **49.5/卡**；截断约 45% | 32 prompt ×8、≤2K 提示、≤6K 响应、rank-32 LoRA 共置，适合作为弱校准点。[原始记录](https://github.com/Inferact/zero-mismatch-rl/blob/main/cases/kimi-k3.1/reports/bi0-bi1-claim-conditions.md) |

另一个可交叉复算的 DS 锚点来自 [vLLM 10/23 原图](https://vllm.ai/blog-assets/interactive_pages/dsv41-pd-agentx-curve.html)：64 张活跃卡点标题写的 954,146 是总 tok/s/卡；切到 Output-only 后是 6,866 输出/活跃卡，折合全系统约 439,418 输出/s，P90 TTFT 7.97 s。总 token 与输出相差两个数量级，说明这份回放里的输入体量远高于输出。

即便同属 AgentX 家族，请求、缓存、量化、P/D 切分和 SLO 也各不相同。部分真实 DS 4 卡回放只有 51–386 输出/卡，扩到大批量 wide EP 后才会跳上另一条曲线。AgentX 回放的是编码任务的长度、到达和前缀块结构，文本为合成数据，既没跑真实工具，也没有 RL 参数更新。

因此本文取 **DS 820、Kimi 250 assistant tok/s/分配 rollout 卡** 作为试点前必须验证的规划值。两条数出自不同的并发、归一方式和采样一致性假设，尤其 Kimi 的 250 偏乐观：若实测只能稳在 165 或 40，同合同下原有 GPU 池的产出分别跌到 **3,079 或 747 有效组/小时**，其余资源池只能空转。DS 若只能拿到 300，产出跌到约 **2,333 组/小时**。单卡上限跑不出来时，我会先调 SLO、并发、拓扑或缩减 learner，而不是先加 CPU。

### Learner 与端到端参考

- [Megatron-LM #6872](https://github.com/NVIDIA/Megatron-LM/issues/6872)：K3 全 93 层在 mock 数据与强制均衡路由下，64K/256K/1M 的序列吞吐分别约 964/655/266 tok/s/卡（对应 256/256/512 卡）。K3.1 目前有 9 层代理在 64 张 GB300 上的 cuDNN 实测，约 703 TFLOP/s/卡；完整 93 层 256K 配方已过配置校验，公开 tracker 尚无实跑数据。做容量规划要看全模型吞吐，这组 9 层代理只反映小层数的计算特征。注意 64K 和 1M 的 token 吞吐差了 3.6×，有效算力却都在 760–813 TFLOP/s 区间——说明 token 并不是固定工作量。
- [MLPerf Training 6.1 Qwen3.5 RL 原始日志汇总及复算]({{ '/2026/11/17/mlperf-61-deepseek-mfu-qwen-rl/' | relative_url }})：千卡 GB300 明确分了 **768 rollout / 256 actor**。中位达标时间约 827 s，前九步 actor 约 296 s、暴露生成约 110 s、权重同步约 32 s；actor 约 1,795 全输入 tok/s/卡，每步全输入约是有效 loss token 的 5.4×。这个 3:1 绑定它自己的配方（有过滤、关动态采样、跳过 reference logprob，无代码沙盒）。
- [AReaL](https://arxiv.org/html/2505.24298v5#S7.SS1) 在一组 1.5B 数学条件下跑固定 250 步，耗时从 41.0 h 压到 14.8 h；[AsyncFlow](https://arxiv.org/html/2507.01663v2#S7) 在 7/32B 数学、32–512 张昇腾卡上相对适配基线平均提速 1.59×。这些收益验证了队列、重叠和受控版本管理能回收空泡，具体到本文两种模型得另行实测。[StreamRL](https://arxiv.org/html/2504.15930#S7) 的固定生成长度 trace 和真实质量实验也应分开读。

为什么本文选择独立 GPU 池？[DeepSeek 报告 §5.2](https://arxiv.org/html/2609.19969v1) 用的是同物理卡分时、样本级维持在途并发、满组训练，并在多个 checkpoint 段间复用路由和 KV。[Moonshot K3 报告 §5.3](https://arxiv.org/html/2607.24653v2#S5.SS3) 也做过数百卡级共置实验，配合滚动续跑、host KV 和 NVMe 状态卸载（未披露 K3.1 配卡）。独立池的好处是方便把 CPU 单独量化、扩容和观测，跑稳定长夜间任务时也能掩盖工具长尾；样本少、发布与状态换入代价低的开发作业则更适合共置。理想共置下，同一张卡先后花掉 rollout 和训练 GPU 秒，整作业开销是两者**相加**（再另算真实 idle 和 state swap），而不是取较大的那个。比较两种方案时要对齐有效数据和质量约束。

### 沙盒锚点：分清峰值核数、核秒和墙钟

[Amazon Sandman](https://arxiv.org/html/2610.39711) 的两个训练场景里，模型等待占 rollout pod 生存时间的 74–91%；另 198 个 pod 的加权样本只用掉约 10.5% 的请求 CPU。10.5% 说的是那批样本的请求核均值，活跃墙钟和百万级 pod 的用量得另外测。启动突发更夸张：一个 workload 在 1 秒内拉起 64 个沙盒，另一个短爆发到 132/s（均值仅 1.8/s）。只按平均核数配机器、没给镜像和启动通道留突发额度，GPU 照样会在 CPU 看似很闲时挨饿。

[微信 WeEnv](https://arxiv.org/html/2609.30766) 测了 8K 个 SWE-Smith Python 任务，单任务峰值核数 P50 约 1 核、P90 17.7 核、P99 68.3 核，P99 内存约 7 GiB；容器按需加载把中位启动时间从 32.5 s 降到 10.6 s，P95 从 83.5 s 降到 35.1 s。这里记的是峰值和初始化墙钟，计费核秒必须靠累计 CPU 时间算。与其给每个等待中的 episode 预留几十核，不如上弹性 CPU 配额、冷镜像预取和独立 verifier 队列。

[Miles/Harbor MI355X 工程记录](https://www.lmsys.org/blog/2026-10-22-miles-mi355x-agentic-rl/) 中，384 在途 / 24 rollout GPU × 2 vCPU 配额折合每 rollout 卡 **32 个请求 vCPU**（配额值，非持续跑满的物理核）；正常完成的轨迹里，模型和沙盒墙钟占比约 77% / 22%，云端启动 P50 / P99 为 1.9 / 3.7 s。[Miles Vera 实验](https://www.lmsys.org/blog/2026-11-13-miles-vera-sandboxes/) 表明更快的沙盒还能降低闲挂 KV 占用，该结果基于特定 H200 作业，换到 Grace 需要复测。

## 3. 按“每次实际尝试”统一三池账本

设 `λ` 为每秒启动的轨迹尝试数（含失败与重试），`O` 为每次尝试的平均 assistant 生成 token，`D_CPU` 为每次尝试累计的物理核秒，`f` 为最终消费的有效 sibling 槽占全部尝试的比例，`S` 为收录轨迹的平均 learner 计算序列 token，`G` 为组大小。分子分母取同一稳态窗口，队列积压有变动时扣除窗前窗后差。

```text
A_roll = N_roll × d / O                 # d: 全分配 rollout 卡，实际混合请求下的输出率
A_cpu  = C_phys / D_CPU                  # 核秒来自进程/容器 CPU usage 的累计差
A_train= N_train × a / (f × S)           # a: 训练池日历秒的序列 token/卡
λ_plan = min(0.80×A_roll, 0.65×A_cpu, 0.80×A_train)
消耗有效组/h = λ_plan × f × 3600 / G
各池负载 = λ_plan / A_i ; 反映准入率对各池上限的比值
```

`d` 取自混合负载服务曲线，无法直接从模型架构推导。拆 P/D 部署时再加两条约束：`λ×Pmiss ≤ uP×NP×p` 和 `λ×O ≤ uD×ND×dD`。`Pmiss` 累加每轮新工具结果、前缀未命中以及权重换代重建的真实 prefill，命中缓存的历史不再计费。同时核验 KV transfer 与权重发布共用的链路切面。初始 P/D 切分由单轨迹资源秒决定；若 prefill 和 decode 在同卡争用，要改用二维服务曲线。举个例子：每次尝试若实测有 9K 未缓存 prefill token，DS 在 19.68/s 下还要吃掉约 177k 未缓存输入/s；策略刷新把重建量翻倍后就成了 354k/s，而输出还是 236k/s。先看 profiler 和跨 P/D 链路切面，再决定是加 P、修缓存/版本逻辑，还是改共置。

learner 侧用 `a ≈ 10^6 × F_eff(PF/s)/F_tok(GF) × U_calendar` 近似。本文以 `6×P_active` 估算一次线性层前反向，加上 attention/index/KDA、路由及 shape 效应的规划裕度；实测阶段改成逐序列、逐组件计账。`F_eff` 与 `F_tok` 沿用同一套 FLOP 定义，避免把重计算、padding、优化器通信既加进 FLOP 又重复扣时长。基线里没含参考/旧策略前向和 critic，用到时单独补算对应 pass；想直接复用 rollout logprob，先做同权重分布测试。长短轨迹混跑时采集 `ΣL²/ΣL` 等长度加权量；DSA 要另算长索引，KDA 要区分递归、边界状态和 CP。loss mask 为 0 的 prompt 和工具 token 经因果依赖照样参与前反向计算，别拿 12K output 算一次 `6N` 就完事。

## 4. 算例、显存底线与整柜约束

统一任务合同：8 sibling/组，每次尝试平均 12K assistant 输出，有效槽比例 72%（基线共用于对齐量级，上线按模型分别重测），收录轨迹平均 18K learner 序列 token。沙盒核秒设为 **96**（规划分解示例：9 次工具 × 4.5 s × 2 个平均忙核 + 15 核秒终验与启动）；含模型等待的沙盒墙钟基线取 DS 480 s / Kimi 660 s，平均每活会话主存 0.5 GiB。均值只喂容量公式，P95/P99 和分位共现必须靠 trace 单独验收。

| 项目 | DS-V4.1-Flash | Kimi K3.1 Pro |
|---|---:|---:|
| 活跃训练期间有效算力（按配置卡摊，假设） | 600 TF/s | 703 TF/s |
| 单训练序列 token 计算预算 | 125 GF（16B active 前反向基数 + 约 30%） | 810 GF（104B 前反向基数 + 约 30%） |
| 训练日历可用率（外露同步与调度，无 checkpoint 长停） | 95% | 95% |
| 日历 learner 速度 | 4,560 序列 tok/s/卡 | 825 序列 tok/s/卡 |
| GPU 分池 / CPU 资源 | **360 / 72 / 3,072 核** | **864 / 288 / 2,304 核** |
| 独立池原始轨迹/s 上限（rollout / CPU / learner） | 24.60 / 32.00 / 25.33 | 18.00 / 24.00 / 18.32 |
| 准入轨迹/s / 完整可用组/h | **19.68 / 6,376** | **14.40 / 4,666** |
| 负载（rollout / CPU / learner） | **80.0% / 61.5% / 77.7%** | **80.0% / 60.0% / 78.6%** |
| 平均在途会话（生命周期内全程保留沙盒） | 9,446 档；约 4.61 TiB RAM | 9,504 档；约 4.64 TiB RAM |

![三池配置估算及负载：DS 360+72 GPU、3072 核；Kimi 864+288 GPU、2304 核]({{ '/assets/agentic-rl-gb300-pools.svg' | relative_url }})

看清两个分母：DS 每秒吐出 19.68 × 12,000 = 236,160 个输出 token，learner 消化的是 19.68 × 0.72 × 18,000 = 255,053 个**输入序列** token。整套配置常驻时，这一合同下的资源消耗分别是 **0.068 / 0.247 GPU·小时每有效组**（含两池余量），以及 0.48 / 0.49 物理核·小时每组，未折算到等质量。

Kimi 虽然配了更多卡，但同一合同下目标启动率更低，所需的 CPU 核反而更少。如果把 Kimi 拉到 DS 的启动率，按 65% 负载需要约 **2,907** 个可用沙盒核心（按主机取整仍约 3,072），另需至少 **1,181 张 rollout 卡**和 **387 张 learner 配置卡**。提速能挤掉沙盒墙钟里的 GPU 等待，CPU 核秒本身不会按比例缩小。

**怎么挑整柜配比。** 先锁死预算和架构闸门，再枚举整柜组合，最大化公式里的最小准入率；余量充足后再压成本或尾延迟。固定表中 CPU，要求 DS learner 至少 1 柜、Kimi learner 至少 4 柜：6 柜 DS 选 4R+2L 只有 15.74 次尝试/s，5R+1L 达 19.68；16 柜 Kimi 选 11R+5L 为 13.20，12R+4L 为 14.40，13R+3L 过不了 learner 容量闸门。给 DS 或 Kimi 各单加一整 rollout 柜而不加 learner，吞吐只涨 **+3.0% / +1.8%**，瓶颈马上跳到 learner。以上固定了单卡服务曲线；遇上坏柜、组相关性、共享链路争用或改 TP 配置，直接用脚本的 `--racks` 重算。

**显存闸门要先过。** 全参训练按每参数 16 B 估静态状态（BF16 模型和梯度各 2 B，FP32 master 4 B，两个 FP32 Adam moment 共 8 B）：完美切分下，DS backbone 约 8.83 TB，若 196B Engram 全按 16 B 更新则升到 11.97 TB；Kimi 约 44.8 TB。静态占用限在 279 GB × 65% = 181.35 GB/卡时，下限分别是 **DS 49 卡（仅 backbone）/ 66 卡（含 Engram），Kimi 248 卡**——这还没算 PP/EP 不均、共享参数副本、激活、通信 buffer、重算、host 与 optimizer I/O。遇到 FP32 梯度、Muon、ZeRO/分片、offload 或冻结权重时，16 B 这个系数要跟着改。若 DS 只有 64 张活跃卡且 Engram 全按 16 B 进 HBM，即使完美切分也会超预算约 0.36 TB，得验证专用优化器/卸载或补卡。

机柜里的备用槽也别算成干活的卡。如果 learner 实际活跃卡是 **64 / 256**（另有 **8 / 32** 个机柜未用槽），要在保留 20% 余量前提下达成表中目标，活跃卡必须跑到约 **4,982 / 911** 日历 seq tok/s（对应 **655 / 777** TF/s 活跃算力）；实测若只有原选的 600 / 703，就该主动限流。Kimi 全参 ≥256K 和 1M 需重选物理 CP/PP/EP 拓扑，目前公开实测停在 512 卡，288 卡能否跑通还得单独验。

Rollout 同样不能按“总权重 × 0.5 B”糊过去。公开 serving 起点是 DS 4 卡、Kimi 8 卡。DS 官方全局缓存约 890 B/逻辑 token（128 Ki token 约 116.7 MB/轨迹），还要另加 SWA、复制和碎片；不同内核格式各自核算。上线前清点权重文件、TP/EP 分片后每 rank 份额、未量化模块、draft/MTP、激活 workspace 和 KV 预留，再测 P/D 或同构复制。Kimi 的 [vLLM KV 分析](https://vllm.ai/blog/2026-11-04-kimi-k31-pro#kv-cache-footprint) 给出 24 个 DSA 层 **FP8 16,992 B/token/卡**（TP 复制口径），FP4 缓存约 10,080 B，另加 69 层每会话 KDA 状态；DCP8 配 FP4 把该 8 卡测试的 1M 并发从约 3 提到约 36（这是推理并发指标，训练容量另算）。监控指标上建议盯 `λ×E[整生命周期 KV 字节·秒]`，而不是只看活跃 decode batch。等待工具期间分层保留 KV、默认按版本隔离，实测回读与重 prefill 哪个划算；训练配方若明确允许跨版本复用并记录旧段状态和行为概率，再验质量和收益。

**CPU 按独立物理集群算账。** 示例配法是 24 / 18 台 × 128 个可调度物理核，内存先按 512 GiB 档配，逐节点核验 P95 负载和系统保留。只盯核数容易踩坑：9,500 个活会话若各吃 2 GiB，光会话内存就逼近 18.6 TiB，还没算镜像缓存和 verifier 峰值，存储/writeback、超时回收、NUMA、SSD IOPS、镜像仓、网络和运行时 quota 也得一并算进机器台数。[DGX GB300](https://www.nvidia.com/en-us/data-center/dgx-gb300/) 的 2,592 个 Grace 核是整柜物理总数，得优先扣掉 host 的 NCCL/数据搬运、offload、网络和故障恢复开销，而且 x86 项目镜像迁移 Arm 往往需要重编。稳妥的做法是先实测独立 CPU 池，再挑少量兼容性验过、轻且不抢 host 的负载靠近 GPU。

## 5. 长尾、版本滞后与权重发布

**组长尾。** 严格集齐 8 条 sibling 才入队时，组完成时间取八条里的最大值。哪怕单条准点率有 95%，独立近似下整组准点率也只有 `0.95^8=66.3%`；真实负载还叠加共享冷镜像、同题难度和执行相关性，直接从组 trace 量更准。偷懒只收最快 K 条会歪曲 reward 方差和难题覆盖，拿同题全组当对照、按长度/任务类型/奖励分桶排查，别用选择偏差换漂亮曲线。全八条 reward 相同的组按算法规则处置；DAPO 的[动态采样](https://arxiv.org/html/2503.14476#S3.SS2)可以滤掉无区分度组，但消耗同样记进三池，且过滤率与 benchmark 平均正确率是两回事。

**版本预算。** 逐 token 记录行为策略版本和 logprob，按组拆开统计生成中、ready 队列等待、发布/安装各自引入了多少 lag。按表中吞吐和每步 256 条不同有效轨迹计算（多 epoch 或 minibatch 另按实际步频算），优化器步间隔约 18.1 / 24.7 s。假设压力测试里轨迹起始到消费的 P95 为 900 / 1,200 s，哪怕每步都发权重，滞后也已经达到约 **50 / 49 个更新步**（还没加安装偏差）。

一旦实验合同卡死 4 个优化器步上限，靠加 CPU、堆缓存或每 16 步发一次权重都解决不了。降频发布确实省通信、也缩小了服务发布版本号差，但 learner 内部策略照样在变。建议组合排查：限准入和 ready 深度、缩短并分桶长轨迹、阶段性冻结 learner 版本、配合校正与收敛对照适度放宽 lag，或者降更新频次、加大每步有效 token。别把初始版本当成后续所有 turn 的版本；同时留一个同步小基线，先把量化、内核、采样和训练端差异排清，再单调 staleness。[AReaL 算法监控](https://github.com/areal-project/AReaL/blob/main/docs/en/best_practices/algo_perf.md) · [同权重 mismatch 对照](https://vllm.ai/blog/2026-11-06-zero-mismatch-async-rl) · [RLinf 两种 KV/权重边界](https://rlinf.readthedocs.io/en/latest/rst_source/guides/async_agentic.html)

**发布与通信。** 按发布格式平均 1 B/param 计单份模型：DS backbone 552 GB（连 Engram 748 GB），Kimi 2.8 TB。在 100 GB/s 的有效聚合切面下，理想传输下界是 5.52 s（含 Engram 7.48 s）和 28 s，尚未算入量化/pack、重排、广播、install barrier 与回冷 KV；BF16 传输还要翻倍。照每 18–25 s 独立全量发一次，Kimi 光单份切面就超出了步间隔。

Rollout 副本没有免费的 multicast，链路容量必须按实际扇出、树复制以及并发 EP/CP/I/O 叠加核验，以 goodput 而非网卡峰值做预算。可选手段包括 shard-to-shard 或分层广播、版本双缓冲、错峰更新，或者在算法允许时用 lossless delta/LoRA，然后重测 KV 温度与版本差。单份传输 5.5 / 28 s 和基线里 5% 的外露预算能并存，前提是**重叠加掩盖后**确实能把暴露压到 5% 以内；如果发布时只能全程停跑，两套基线吞吐都要下调。低路由延迟的 EP/CP 域尽量关在单个 NVL72 里，跨柜按可验通信计数的 RDMA 规划，别把 72 卡 NVLink 带宽套给整作业。[SparseRL-Sync](https://arxiv.org/abs/2605.07330) 是一种减少同步字节的研究方向，本文未预填其压缩倍率。

## 6. 固定资源，看瓶颈怎么转移

| 单项变动（基线参数见 CSV） | DS 有效组/h（触顶池） | Kimi 有效组/h（触顶池） |
|---|---:|---:|
| 基线 | **6,376** / rollout | **4,666** / rollout |
| 实际 rollout 每卡输出 −40% | 3,826 / rollout | 2,799 / rollout |
| 沙盒核秒 96→288 | 2,246 / CPU | 1,685 / CPU |
| 收录轨迹的训练 token 18K→36K | 3,283 / learner | 2,375 / learner |
| 每尝试输出 12K→24K | 3,188 / rollout | 2,333 / rollout |
| 同等生成开销，可用槽 72%→50% | 4,428 / rollout | 3,240 / rollout |
| learner 有效 TF/s −25% | 4,925 / learner | 3,562 / learner |
| 可用槽 72%→85% | 6,566 / learner | 4,749 / learner |

![固定卡数和核数时不同压力下的有效组吞吐，基线为100]({{ '/assets/agentic-rl-gb300-sensitivity.svg' | relative_url }})

表中每行都是一次独立冲击；真实线上往往同时发生变长、缓存命中下跌、KV 飙升和陈旧组堆积。假设目标不变且每卡算力不变，训练 token 翻倍要求 learner 至少配到约 **140 / 566 张配置卡**（折合整柜 **2 / 8 柜**），长上下文通常还会继续拖慢单卡速度。CPU 核秒翻三倍时，要守住 65% 上限并维持原目标，得准备约 **8,720 / 6,381** 个可用核；受限于镜像、内存、I/O 和启动配额，光把沙盒内并行线程翻三倍未必能救回来。另外，65% / 80% 也不是铁律：若同一瓶颈池容量固定，负载从 80% 顶到 90% 能挤出 12.5% 的原始吞吐，但只要新负载下的有效率相对旧值跌超过 11.1%，**有效组数反而下降**。

上 6 / 16 柜之前，我会先按下面四步验收：

1. **同一批任务抓多轮 trace。** 按文本/代码、短长上下文、冷/热镜像、测试强度分桶，逐条 episode 与 sibling 记下 CPU 核秒、生成和未命中 prefill、峰值 KV 与挂起字节·秒、verifier、重试及 policy 版本。冷启动、稳态和极端组全留着，用实测填 `O,S,f,D_CPU`，避免把独立均值相乘掩盖尾部。
2. **小规模跑通三通道试点。** DS 用单个 4–8 卡 rollout 单元加一柜级训练验收起步；Kimi 先验证 8 卡 rollout 路径和约 256 活跃卡训练配方。全参资源没到位时，先用 LoRA 或截层把数据流跑通，采购全参集群前再补全参配方实测。试点同步测 warm/cold、Kimi 160 / 250 和 DS 300 / 820 档位，核实每步实耗以及跨柜事务式权重安装与恢复。
3. **按物理单元扫描，按 Pareto 选型。** 锁死任务合同与 token/版本约束，逐次增减一组真实 TP/EP 单元或一整柜，重放同样的到达批次。脱敏 trace replay 至少覆盖四类场景：主流稳态、沙盒突发加冷镜像、长序列升档、故障掉一柜。记录 queue depth 斜率和组 P95 入队到消费时间，按有效组/小时、每有效组 GPU/CPU 小时、持出集 time-to-quality 选点。待用队列持续抬头、重要性权重尾部/ESS 或覆盖恶化时，哪怕 tokens/s 在涨也别扩。
4. **按症状决定补哪一池。** GPU decode 等工具多而 CPU 核负载低：查排队、镜像和 verifier，别盲加闲核。rollout 输出饱和且训练饿着：加 rollout 或修前缀与路由。ready 队列持续上涨且 learner 满载：加 learner，或优化 packed 训练和 ref 旁路。两边 GPU 都闲但样本偏老或同步耗时高：先治版本、共享链路和 group barrier。训练推进后题目难度分布会漂，配比得按阶段重算。

收工盯四条硬口径：**集群端到端看有用组/小时和达标时间；rollout 看真实混合负载下的生成吞吐；沙盒看核秒和每环境尾延迟；learner 看全序列吞吐加训练质量。** 三条线里随便哪一条单交一张漂亮的利用率图，都解释不了整个系统为什么慢。
