---
title: "AI 日报：黄仁勋复任 NVIDIA CEO，GLM-5.4 发布，训推系统重算显存与等待"
date: 2026-11-24T05:29:00+08:00
summary: "NVIDIA 董事会宣布黄仁勋复任，智谱发布循环式 GLM-5.4。HyperParallel 细化恢复供体校验，Megatron 重叠 Muon 通信，vLLM、SGLang 与 vLLM-Ascend 分别调整权重驻留和 KV 路径；两篇预印本探讨训推同卡与智能体历史裁剪。"
last_modified_at: "2026-12-22"
section: daily
layout: post
label: "AI 动态"
tags: [NVIDIA, GLM, HyperParallel, Megatron, vLLM, SGLang, 昇腾]
demo: false
sources:
  - title: "NVIDIA：董事会恢复黄仁勋职务"
    url: "https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Board-Reinstates-Jensen-Huang-as-President-CEO-and-Board-Director/default.aspx"
  - title: "NVIDIA 8-K：董事会决定与 EDGAR 受理时间"
    url: "https://www.sec.gov/Archives/edgar/data/1045810/000104581026000090/0001045810-26-000090-index.htm"
  - title: "Z.ai：GLM-5.4 发布"
    url: "https://z.ai/blog/glm-5.4"
  - title: "HyperParallel #1443：MindIO 进程级恢复"
    url: "https://github.com/mindspore-ai/hyper-parallel/pull/1443"
  - title: "vLLM #69446：DeepSeek V4.1 H100 TP1 驻留权重"
    url: "https://github.com/vllm-project/vllm/pull/69446"
  - title: "Megatron #9681：FSDP Muon 通信重叠"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/9681"
  - title: "SGLang #49467 / #49463：KV 会话引用与加载顺序"
    url: "https://github.com/sgl-project/sglang/pull/49467"
  - title: "vLLM-Ascend #20289：异步稀疏 KV D2H"
    url: "https://github.com/vllm-project/vllm-ascend/pull/20289"
  - title: "CTRL 和 Contexture：11 月 23 日 arXiv cs.DC 公告"
    url: "https://arxiv.org/list/cs.DC/2026-11?show=2000"
---

本期汇总北京时间 2026 年 11 月 24 日 05:29 前 24 小时内的公开公告、各项目主线合入和 arXiv 论文公告。文中性能数字取自上游原报告或论文配置。

## 1. 黄仁勋复任 NVIDIA CEO 与董事

11 月 23 日 21:57:54，[SEC EDGAR](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000090/0001045810-26-000090-index.htm) 受理了 NVIDIA 的 8-K。[申报正文](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000090/nvda-20261122.htm)显示，董事会于美国当地时间 11 月 22 日决定恢复黄仁勋的总裁、首席执行官和董事职务，即时生效；公司于当地时间 11 月 23 日[公开宣布](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Board-Reinstates-Jensen-Huang-as-President-CEO-and-Board-Director/default.aspx)。Colette Kress 继续担任 CFO，Harvey Jones 继续担任董事会主席。

这次公告只涉及治理与人事，GPU 路线图、供货安排、产品规格和出口政策均未提及变动。做采购规划时，交付节奏和政策判断还是紧盯产品、交付和监管的独立披露。

## 2. 智谱发布 GLM-5.4：循环中间层，而非重答一遍

11 月 23 日，[Z.ai 发布 GLM-5.4](https://z.ai/blog/glm-5.4)，称其为公司首个采用 Loop Transformer 的旗舰模型。它在 GLM-5 基础上让其中 28 层执行两遍，主打包含视觉输入的广义编码任务。[官方开发文档](https://docs.z.ai/guides/llm/glm-5.4)确认 Coding Plan 已开放，提供 1M 上下文和 128K 最大输出；通用 Model API 仍在评估，博客里只公布了后续开放权重的计划。

参数共享用算力换参数量，在不同比放大权重的前提下增加每 token 计算深度；实际吞吐以及两轮计算间的 KV 复用程度，都要单独验证。官方将能力描述为接近更大模型，同预算的独立评测还有待补齐。建议评估时拆开看四项：实际层执行次数、显存驻留、每 token 延迟和任务成功率。

## 3. HyperParallel MindIO：权重一致的 rank，还要看优化器供体

11 月 23 日 19:51，[HyperParallel #1443](https://github.com/mindspore-ai/hyper-parallel/pull/1443) 合入（[合入代码](https://github.com/mindspore-ai/hyper-parallel/commit/6ac182ef1e9401b88f08c9c0450bd63bf6ee0a86)）。这条进程级快恢复路径在检查模型权重副本坐标之外，还按实际优化器状态所有权做了细分。恢复必须找到仍在线、且持有对应版本完整状态的 donor；两个 rank 就算权重相同，优化器分片也可能不同。

试验跑在单台 8 卡昇腾主机上，配置为缩减版 Qwen3 MoE、2×4 HSDP、混合 Muon/AdamW。前向或反向期间退出、两次连续故障以及四个 rank 同时退出，都恢复到了精确对齐的状态和 loss。而在更新阶段和元数据镜像阶段注入故障时，流程在 PRELOCK 超时后退出，没有启动替换进程。

核对容灾覆盖面时，我会按故障域内每个完整 donor 组是否还剩存活成员来算，单按“有两份权重”估算会高估可靠性。当前试验覆盖的是单机进程退出，节点级、机柜级故障和静默损坏还要另行验证；验收也建议拆成两关：替换进程拉起是一关，跑到首个正确训练步是另一关。

## 4. vLLM 优化 H100 TP1 权重驻留：不动 checkpoint，省掉重复副本

11 月 24 日 04:02，[vLLM #69446](https://github.com/vllm-project/vllm/pull/69446) 合入。针对 H100 上的 DeepSeek V4.1，原有自动线性层路径会生成 BF16 GEMM 权重，并在适用层额外打包一份 FP8 decode 权重。TP1 下每个 rank 独占完整稠密层，专家就算分散部署，稠密副本的开销也照样落在每张卡上。新 guard 在 H100 TP1 这一组合下改走平台原有的 MXFP8 路径；TP2 及以上配置和显式指定后端的场景保持原状。

围绕这项优化有三个不同来源的数字，各自对应的配置要分清：

- **47.67→60.21 GiB**：[原八卡报告](https://github.com/vllm-project/vllm/issues/68647)在不同夜版之间观察到的每卡权重驻留变化。
- **28.37→17.52 GiB**：作者在 TP1 上的对照测试，保留了真实稠密层形状，用的是 dummy 权重、缩减专家，且关闭了 Engram 和 MTP。
- **12.44 GiB**：按完整特征配置的张量头估算的数值。

速度方面，缩减测试以短提示生成 256 token，按总 wall time 除以生成步数，一请求和八请求分别慢约 1.0% 和 0.6%，测的是整段生成的吞吐开销；线上逐 token 延迟要另测。

算显存账时，我会盯着加载完成后每个 rank 上实际驻留的所有张量——光拿 checkpoint 位宽乘参数量会漏掉这种运行期副本。权重少占显存给 KV 池腾出了空间，但实际可用 KV、并发上限和达标吞吐，还要等完整模型跑一遍才能定。

## 5. Megatron 重叠 Muon 通信：把分片搬运放到当前计算前后

11 月 23 日 13:20，[Megatron #9681](https://github.com/NVIDIA/Megatron-LM/pull/9681) 合入。新路径提前为后续矩阵发起分片 gather；当前 owner 收齐数据后跑 Newton–Schulz，再异步 scatter 回更新分片。Muon 的数学计算和总通信字节数保持不变，换重叠的代价是在途任务更多、缓冲区生命周期拉长。

在 64×GB200、EP64 的七层 DeepSeek V4 配方上，作者在同一新实现里测了 lookahead 0 / 2 / 8，优化器区间分别为 **1,217 / 986 / 848 ms**。把 lookahead 从 0 拉到 8，优化器区间缩短约三成；放到整步里算，如果该阶段原本只占全步一成、其余阶段不变，整步吞吐提升大约只有 3%。这组数据各配置只跑了一轮，采样的 rank 和 step 有限；另有一组 8×H100 小模型测试验证了数值一致性，大模型长训收敛还要另看。

做同类优化前，建议先画清每个矩阵实际重构的通信域，再核对拓扑上 gather、计算和 scatter 的重叠率，以及最慢 owner 和在途峰值显存。

## 6. SGLang 拆开两件事：预取页怎么留住，目标槽何时能写

11 月 23 日 22:33–22:35，SGLang 合入[会话引用 #49467](https://github.com/sgl-project/sglang/pull/49467) 和[加载顺序 #49463](https://github.com/sgl-project/sglang/pull/49463)。前者在外部 KV 预取写入 radix tree 后立刻登记会话引用，给尚未入场的请求保留优先级，免得因为缺引用被提前驱逐——它做的是优先保留，显存紧张时仍可按策略置换。后者在索引就绪后提前解析槽位，但 get session 和实际的 range get 依然卡在前序 forward 栅栏之后，避免写到仍在使用的槽。

两组对照各有各的实验条件：

- 在 24×B300、1P2D、640 会话重放的前 13 分钟里，prefetch 对照将排队淘汰比例从匹配 token 的 **1.5% 降到 0.0%**，平均 TTFT 从 **2.27 s 降到 2.08 s**。两组都带有 #49467 之外的未合入 prefetch 改动。
- 另一个 layer-wise 测试（批次至少 2 GB）合并了位置准备和 read-done 改动，栅栏释放到首组数据到达的 p50/p90 从 **19/63 ms 降到 15/49 ms**。两组也都比主线更早打开了 get session。

这两组数字分别测自不同路径和基线，直接相加或当成各自对纯主线的单独收益都会算错。看预取效果时，除了存储读取成功率和字节率，建议一并追踪请求入场真正吃到的连续前缀、排队期间被淘汰的匹配 token，以及栅栏释放后首层可用的时间。

## 7. 昇腾稀疏 KV：D2H 进前向窗口，退役栅栏照留

11 月 23 日 16:12，[vLLM-Ascend #20289](https://github.com/vllm-project/vllm-ascend/pull/20289) 合入。改动在发起设备到主机拷贝前冻结 block、slot 和 generation 信息；复制流先等上一轮真实 KV 写入完成，再和下一轮前向重叠。下一轮开始执行前，必须先收尾必要的退役工作，之后才允许改动请求或复用槽位。晋升时只认拷贝成功且 generation 匹配的前缀；generation 校验与物理槽生命周期保护各司其职，缺一不可。底层沿用原有稀疏拷贝，没有引入 SDMA 后端。

作者在跨主机对照里分三步推进：同步 D2H → 异步 D2H → 叠加融合 prolog，输出吞吐依次为 **1,310 → 1,388 → 1,506 tok/s**，TPOT 为 **22.6 → 21.2 → 19.6 ms**。第一步（1,310→1,388 tok/s，22.6→21.2 ms）测的才是纯拷贝重叠；最终约 15% 的总吞吐提升里已经算进了算子融合。公开结果覆盖的配置较窄，尾延迟和更多昇腾负载还要补测。

## 8. 两篇预印本：训推同卡与 Agent 历史裁剪

11 月 23 日，两篇论文随 [arXiv cs.DC 当日公告](https://arxiv.org/list/cs.DC/2026-11?show=2000)出现，均为 v1，提交于 11 月 20 日。

- [CTRL](https://arxiv.org/html/2611.27119v1) 让每张 GPU 同时驻留 learner 和 rollout，靠 CUDA MPS 共享算力；优化器状态放主机，训练权重走有界窗口，新策略发布受最旧行为版本约束。在 8×H100、512 trajectories、滞后上限 2 的配置下，三种子平均吞吐为 **13,814 learner tokens/s**，是 stock verl 异步分时的 **1.23×**、同 learner 下 4+4 整卡拆分的 **1.10×**。这里的单位是学习器每墙钟秒吃进的 prompt 加 response token（有别于 decode 输出吞吐和 MFU），显存交换、重复 prefill 与权重发布的开销依然存在。
- [Contexture](https://arxiv.org/html/2611.26980v1) 保留 Agent 的完整记录，按工具结果是否被后续操作替代来筛执行上下文；真正裁剪前还会权衡共享 KV 压力以及删掉中段后的重算代价。在八组配置的重放对照里、论文设定的会话 P90 slowdown 上限 10× 下，它比四类基线（不裁剪、harness compaction、AgentDiet、Continuum）中最强的一个多完成 **20%–73% 会话/分钟**。这里的“完成”指在任务时限内结束，和任务验证通过率是两回事；完全 live 的吞吐对照覆盖面更窄，评估线上收益时应比这个重放区间更留余量。

## 今日判断

这几组更新指向同一条老规矩：**先把为快路径多驻留的显存和保正确性的硬栅栏分清楚，再去看端到端数字。** 对比部署方案时，建议优先记录三项指标：最紧那个 rank 的实际驻留、请求入场时真正可消费的前缀、以及固定 SLO 和质量预算下的有效吞吐。单个内核、单个阶段或权重包大小的账面数字，都替代不了这三项验收。
