---
title: "AI 日报：黄仁勋复任 NVIDIA CEO，GLM-5.4 上线，训推系统重新核算显存与等待"
date: 2026-11-24T05:29:00+08:00
summary: "NVIDIA 董事会宣布黄仁勋复任，智谱推出循环式 GLM-5.4。HyperParallel 核对故障恢复供体；Megatron 重叠 Muon 通信；vLLM 与 SGLang 更新权重驻留和 KV 路径；两篇预印本分别研究训推同卡与智能体历史裁剪。"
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
editorial_version: v2
last_modified_at: '2026-12-26'
---


资料核验截至北京时间 2026 年 11 月 24 日 05:29，以下覆盖此前 24 小时内的公开公告、上游合入及 arXiv 公告。合入主线不等于已进入稳定版或公开容器；性能数字均沿用原报告的配置和口径，不是独立复测。

## 1. 黄仁勋复任 NVIDIA CEO 与董事

11 月 23 日 21:57:54，[SEC EDGAR](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000090/0001045810-26-000090-index.htm) 受理了 NVIDIA 的 8-K。[申报正文](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000090/nvda-20261122.htm)显示，董事会于美国当地时间 11 月 22 日决定恢复黄仁勋的总裁、首席执行官和董事职务，即时生效；公司于当地时间 11 月 23 日[公开宣布](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Board-Reinstates-Jensen-Huang-as-President-CEO-and-Board-Director/default.aspx)。Colette Kress 继续担任 CFO，Harvey Jones 继续担任董事会主席。

**为什么关注：** 管理层变更本身是供应商治理层面的新信息。公告没有公布 GPU 路线图、供货安排或产品规格变化，不能用复任推导交付时间或出口政策改变。采购规划仍应以产品、交付和监管的独立披露为准。

## 2. 智谱发布 GLM-5.4：循环中间层，而非重答一遍

**11 月 23 日，[Z.ai 发布](https://z.ai/blog/glm-5.4)。** 官方称这是公司首个采用 Loop Transformer 的旗舰：在 GLM-5 基础上让其中 28 层执行两遍，并面向包含视觉输入的广义编码任务。[官方开发文档](https://docs.z.ai/guides/llm/glm-5.4)确认 Coding Plan 已开放，提供 1M 上下文和 128K 最大输出；通用 Model API 仍在评估，博客里只公布了后续开放权重的计划。

**为什么关注：** 共享参数可以在不等量增加权重的情况下增加每 token 的计算深度，但不保证同等吞吐，也不意味着各轮 KV 可以全部共享。官方把能力描述为接近更大模型，不宜当作独立的同预算评测结论。建议评估时拆开看四项：实际层执行次数、显存驻留、每 token 延迟和任务成功率。

## 3. HyperParallel MindIO：权重一致的 rank，还要看优化器供体

**11 月 23 日 19:51，[HyperParallel #1443](https://github.com/mindspore-ai/hyper-parallel/pull/1443)合入。** 这条进程级快恢复路径不只检查模型权重的副本坐标，还按实际优化器状态所有权进一步分组。恢复必须找到仍在线、且持有对应版本完整状态的 donor；两个 rank 就算权重相同，优化器分片也可能不同。[合入代码](https://github.com/mindspore-ai/hyper-parallel/commit/6ac182ef1e9401b88f08c9c0450bd63bf6ee0a86)。

作者在单台 8 卡昇腾主机、缩减版 Qwen3 MoE、2×4 HSDP、混合 Muon/AdamW 的试验中报告了前向或反向期间退出、两次连续故障及四个 rank 同时退出后的精确状态与 loss 对齐。而在更新阶段和元数据镜像阶段注入故障时，流程在 PRELOCK 超时后退出，没有启动替换进程。

**为什么关注：** 故障覆盖要按每个完整 donor 组在预期故障域内是否还有存活成员核算，不按「有两份权重」估算。这也不是节点级、机柜级故障或静默损坏的验证；成功启动进程与恢复到首个正确训练步是两项验收。

## 4. vLLM 优化 H100 TP1 权重驻留：不动 checkpoint，省掉重复副本

11 月 24 日 04:02，[vLLM #69446](https://github.com/vllm-project/vllm/pull/69446) 合入。针对 H100 上的 DeepSeek V4.1，原有自动线性层路径会生成 BF16 GEMM 权重，并在适用层额外打包一份 FP8 decode 权重。TP1 的 rank 持有完整的稠密层；即使专家分布部署，也不能稀释这些稠密副本的开销。新 guard 在这一特定组合选择平台原有 MXFP8 路径，未同样修改 TP2 及以上或显式后端选择。

- **47.67→60.21 GiB**：[原八卡报告](https://github.com/vllm-project/vllm/issues/68647)在不同夜版之间观察到的每卡权重驻留变化。
- **28.37→17.52 GiB**：作者在 TP1 上的对照测试，保留了真实稠密层形状，用的是 dummy 权重、缩减专家，且关闭了 Engram 和 MTP。
- **12.44 GiB**：按完整特征配置的张量头估算的数值。

速度方面，缩减测试以短提示生成 256 token，按总 wall time 除以生成步数，一请求和八请求分别慢约 1.0% 和 0.6%，测的是整段生成的吞吐开销；线上逐 token 延迟要另测。

**为什么关注：** 看显存应看加载后各 rank 实际驻留的所有张量，不能只用 checkpoint 位数乘参数量。降低权重驻留可能让 KV 池变大，但这次未测可用 KV、并发上限或者达标吞吐。

## 5. Megatron 将 Muon 矩阵的通信放到当前计算前后

11 月 23 日 13:20，[Megatron #9681](https://github.com/NVIDIA/Megatron-LM/pull/9681) 合入。新路径提前为后续矩阵发起分片 gather；当前 owner 收齐数据后跑 Newton–Schulz，再异步 scatter 回更新分片。这不会改变 Muon 的数学算法，也不是减少通信字节；代价是更多在途工作及缓冲区生命周期。

在 64×GB200、EP64 的七层 DeepSeek V4 配方上，作者在同一新实现里测了 lookahead 0 / 2 / 8，优化器区间分别为 **1,217 / 986 / 848 ms**。0→8 区间约降三成，但不是训练 step 整体降三成；各配置只跑了一轮，采样 rank 与 step 有限。8×H100 小模型一致性测试是另一组验证，不代表大模型长训收敛。

**为什么关注：** 优化前先画清每个矩阵实际重构的域，再看 gather、计算和 scatter 在拓扑上的重叠率，以及最慢 owner 和在途峰值显存。若该阶段原本只占全步一成，即便其时间降三成且其他阶段不变，整步吞吐也只约升 3%。

## 6. SGLang 将「预取页能否留住」与「何时可写目标槽」分开处理

**11 月 23 日 22:33–22:35，[会话引用 #49467](https://github.com/sgl-project/sglang/pull/49467)与[加载顺序 #49463](https://github.com/sgl-project/sglang/pull/49463)合入。** 前者在外部 KV 预取写入 radix tree 后即登记会话引用，防止尚未入场的请求因引用缺失而过早被驱逐；这是优先保留，不是无条件固定在显存。后者只在索引就绪后提前解析槽位置，get session 和实际 range get 仍等前序 forward 栅栏，避免写到还在使用的槽。

在 24×B300、1P2D、640 会话重放前 13 分钟中，作者报告 prefetch 对照里排队淘汰从匹配 token 的 **1.5%→0.0%**，平均 TTFT **2.27→2.08 s**；两组都带有其他未合入该 PR 的 prefetch 改动。另一个 layer-wise 测试中栅栏释放后首组数据到达时间 p50/p90 **19/63→15/49 ms** 是位置准备与 read-done 联合结果（批次至少 2 GB），且两组都比主线提早打开 get session。两种路径不能叠加数字，也没有测出各自在纯主线条件下的收益。

**为什么关注：** 有效指标不止是存储读取成功或字节率，还包括请求入场实际消费的连续前缀、排队中被淘汰的匹配 token、栅栏后首层可用时间。

## 7. 昇腾稀疏 KV：D2H 进前向窗口，退役栅栏照留

11 月 23 日 16:12，[vLLM-Ascend #20289](https://github.com/vllm-project/vllm-ascend/pull/20289) 合入。改动在发起设备到主机拷贝前冻结 block、slot 和 generation 信息；复制流先等上一轮真实 KV 写入完成，再和下一轮前向重叠。下一轮开始执行前，必须先收尾必要的退役工作，之后才允许改动请求或复用槽位。晋升时只认拷贝成功且 generation 匹配的前缀；generation 校验与物理槽生命周期保护各司其职，缺一不可。底层沿用原有稀疏拷贝，没有引入 SDMA 后端。

作者在跨主机对照里分三步推进：同步 D2H → 异步 D2H → 叠加融合 prolog，输出吞吐依次为 **1,310 → 1,388 → 1,506 tok/s**，TPOT 为 **22.6 → 21.2 → 19.6 ms**。第一步才是拷贝重叠的对照；最终约 15% 的吞吐提升含算子融合。公开结果没有覆盖广泛负载和尾延迟，不能外推到所有昇腾配置。

## 8. 两篇预印本：训推同卡与 Agent 历史裁剪

11 月 23 日，两篇论文随 [arXiv cs.DC 当日公告](https://arxiv.org/list/cs.DC/2026-11?show=2000)出现，均为 v1，提交于 11 月 20 日。

- [CTRL](https://arxiv.org/html/2611.27119v1) 让每张 GPU 同时驻留 learner 和 rollout，靠 CUDA MPS 共享算力；优化器状态放主机，训练权重走有界窗口，新策略发布受最旧行为版本约束。8×H100、512 trajectories、配置滞后上限 2 时，作者报告三种子平均 **13,814 learner tokens/s**，为 stock verl 异步分时 **1.23×**、相同 learner 的 4+4 整卡拆分 **1.10×**。这里是学习器每墙钟秒消费的 prompt 加 response token，不是 decode 输出吞吐或 MFU；显存交换、重复 prefill 和权重发布仍有成本。
- [Contexture](https://arxiv.org/html/2611.26980v1) 保留 Agent 的完整记录，按工具结果是否被后续操作替代来筛执行上下文；真正裁剪前还会权衡共享 KV 压力以及删掉中段后的重算代价。八组配置的重放对照报告，在论文定义的会话 P90 slowdown 上限 10× 下，比不裁剪、harness compaction、AgentDiet 和 Continuum 四类比较组中最优者多完成 **20%–73% 会话/分钟**；完成指在任务时限内结束，不等于通过任务验证。完全 live 的吞吐对照覆盖更窄，不能把重放区间当作普适线上收益。

## 今日判断

今天几组数据指向同一条工程原则：**先区分为了快路径额外驻留的内存、为正确性不能跨越的栅栏，再测端到端结果。** 对比部署方案时，建议优先记录三项指标：最紧那个 rank 的实际驻留、请求入场时真正可消费的前缀、以及固定 SLO 和质量预算下的有效吞吐。单个内核、单个阶段或权重包的数字不应替代这些验收。
