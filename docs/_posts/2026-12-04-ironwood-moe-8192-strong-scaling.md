---
title: "Ironwood 扩到 8,192 芯片，DeepSeek-V3 的时间花在哪？"
date: 2026-12-04T12:40:00+08:00
summary: "从九份 MLPerf 日志复算 1.70 分钟，拆解 FSDP×EP、FP8 通信和小批量的扩展瓶颈。附 Google 原文逐图中文导读。"
section: explainer
last_modified_at: "2026-12-04"
label: "训练系统"
tags: [Ironwood, TPU, DeepSeek, MoE, 分布式训练, MLPerf]
demo: false
sources:
  - title: "Google：Ironwood 第 1 篇，2026-11-30"
    url: "https://developers.googleblog.com/en/benchmarking-moe-training-on-ironwood-part-1-scaling-to-8k-chips/"
  - title: "Google：Ironwood 第 2 篇，2026-12-02"
    url: "https://developers.googleblog.com/en/benchmarking-moe-training-on-ironwood-part-2-pursuing-peak-performance/"
  - title: "MLPerf v6.1：Google 提交、配置和原始日志"
    url: "https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google"
  - title: "MLPerf：DeepSeek-V3 参考工作负载及起始权重"
    url: "https://github.com/mlcommons/training/tree/master/llm_moe_pretraining/nemo"
  - title: "MaxText：第 1 篇公开配方"
    url: "https://github.com/AI-Hypercomputer/maxtext/tree/32eb86f05e50557f844c18433c9bcf44a47cf8ce/benchmarks/deepseek3_671b_tpu7x"
  - title: "MaxText：正式提交锁定的 Lineage 实现"
    url: "https://github.com/AI-Hypercomputer/maxtext/tree/24e75daf8e16a644d3a2db5a36212cdfd9bc4331/src/maxtext/experimental/lineage"
---

买 4 倍芯片，同一份训练作业能快多少？Google 的 Ironwood 数据给了两个答案：第一套 FSDP+EP 配方，从 2,048 扩到 8,192 芯片，**2.65×**；正式 MLPerf 成绩是大约 **2.95×**。前者先把模型跑通并优化算子和通信，后者又改变了计算与通信的排程。这个差距比「8,192 芯片」本身更值得读。

- **1.70 分钟是从规定 checkpoint 续训到达标。** 九份提交日志每次只走 45–47 个优化器步，不能说从零训练完了 671B。
- **8K 是物理芯片，不是 JAX device 数。** 一个 Ironwood 芯片有两个 chiplet、两个 TensorCore；8,192 颗对应 16,384 个 JAX device。全局只有 16,384 条序列，已经摊到每 device 一条、没有梯度累积可省。
- **FP8 最大收益来自网络路径。** 512 芯片消融共省 1.360 秒，Google 将约 68% 归给量化集体通信相关改动，只有约 19% 归给计算。这个比例不能外推到 8K，也不能当作链路利用率。

[跳到附录：原文顺序、五图四表中文导读](#original-guide)

## 1. 先拆清楚两套实验

目标是 C4 上首次验证 log-perplexity ≤ 3.6。起点是 MLCommons 提供的 DeepSeek-V3 checkpoint，不是随机初始化：参考说明记载，它在原 DeepSeek 权重基础上先做了 50 次迭代，以适应换用的 Llama 3.1 tokenizer 带来的路由分布变化。每步名义 token 槽位是 16,384 × 4,096 = 67,108,864；正式日志的 45–47 步约为 30.20–31.54 亿槽位，不是原模型预训练数据量。计时包括窗口内训练和评估，不等于把恢复、数据准备、允许的计时前初始化全部算作交付时间。[参考工作负载](https://github.com/mlcommons/training/tree/master/llm_moe_pretraining/nemo) · [Google 提交构建与运行说明](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google/benchmarks/deepseekv3_671b/implementations/tpu7x-8x32x32)

| 物理芯片 | Part 1 表 2：达标时间 | Part 1 图 1：末期 tok/s/芯片 | Part 2：tok/s/芯片 | 正式提交：原始计时三次（秒） | 榜单复算（分钟） |
|---:|---:|---:|---:|---|---:|
| 2,048 | 406.9 s | 3,736 | 4,997 | 302.702 / 296.207 / 296.811 | 5.03 |
| 4,096 | 249.8 s | 3,084 | 4,790 | 154.820 / 150.905 / 154.868 | 2.62 |
| 8,192 | 153.7 s | 2,501 | 3,689 | 97.504 / 112.828 / 100.507 | 1.70 |

榜单复算：用每份日志的 `(run_stop − run_start)/1000` 得秒数；三次去掉最快和最慢，就是中位数；乘随该配置提交的 `scaling_factor=1.016304347826087` 再除以 60。8K 是 100.507 × 1.016304… ÷ 60 ≈ 1.7024，既不是最快的 97.504 秒，也不是三次的直接均值。三个尺寸中位 run 的达标步数分别为 46、46、47；图 1 和表 2 的内部实验各有统计口径，**不能拿图 1 吞吐倒推榜单时钟**。[MLPerf 计分规则 §§12–13](https://github.com/mlcommons/training_policies/blob/master/training_rules.adoc#12-submission-results) · [2K 日志](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google/results/tpu7x-8x16x16/deepseekv3_671b) · [4K 日志](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google/results/tpu7x-8x16x32/deepseekv3_671b) · [8K 日志](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google/results/tpu7x-8x32x32/deepseekv3_671b)

**强扩展效率要写基准。** Part 1 表 2 以 512 芯片为基准：8K 为 1,625.5 ÷ (16 × 153.7) ≈ 66.1%；改以 2K 为基准是 406.9 ÷ (4 × 153.7) ≈ 66.2%。正式榜单以 2K 为基准，用未四舍五入的中位时间是 296.811 ÷ (4 × 100.507) ≈ 73.8%，4K 为 95.9%。相应地，8K 达标墙钟缩短约 66%，但正式榜单的芯片秒约是 2K 的 **1.35×**。这不是能耗或租金实测。Part 2 的吞吐口径也可单独算：4,997→3,689，保留 73.8%，总吞吐约从 10.23M 到 30.22M tok/s。两个百分比接近，不代表两个指标可互换。

## 2. 8,192 颗芯片，为什么 EP 只有 16？

![双泳道图解：上方 FSDP 预取权重，下方 EP 广播 token、计算本地专家再合并]({{ '/assets/ironwood-moe-8192-flow.svg' | relative_url }})

Ironwood 一颗物理芯片包括 2 个 TensorCore 对应的逻辑 device、共 192 GiB HBM（7.38 TB/s），芯片间 ICI 是 3D 环面，标称 1.2 TB/s/芯片双向，单 Pod 上限 9,216 芯片；实验的 8,192 都在一个 ICI 域。Google 还列出 100 Gb/s/芯片的 DCN 规格。两种带宽的方向和服务范围不同，不能用相除结果预测跨 Pod 训练。芯片内 D2D 也不是跨机网络，原文称其比一维 ICI 链路快 6 倍。[Ironwood 规格](https://docs.cloud.google.com/tpu/docs/tpu7x)

**两个轴切的是不同东西。** 在 8K，EP16 分 256 个路由专家，每个逻辑 EP rank 对应 16 个专家；与之正交的 FSDP1024 负责把这一份专家参数切小，需要时再 gather。16 × 1,024 = 16,384 是逻辑 device 数。纯 FSDP 虽能切静态状态，但按层还得把所有专家权重揽回来，而且每个 device 的 token 太少，专家 GEMM 很容易变成读 HBM 的工作。小 EP 把 token 池起来，只 gather 自己那组专家的权重。再扩大 EP 又会增加 token 跨域交换和等待，不能只看显存。

Part 1 的高层描述另有一个容易略过的变化：Attention 上原本的 EP 轴承担 batch 并行；4K/8K 时，文章描述小 Attention 权重沿小轴分，跨 FSDP 复制，由此避免细碎 gather 的启动时延。**正式 8K Lineage 并不沿用同一份 Attention 布局**：[提交说明](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google/benchmarks/deepseekv3_671b/implementations/tpu7x-8x32x32) 明确写 EP 在 `(x, core)`，路由/共享专家、Dense MLP 和部分 Attention 投影的 FSDP 在 `(y,z)`，低秩投影又是较小的切法。8,192 芯片同一个规模、EP/FSDP 同一对数字，不等于逐张量布局相同。

**为什么这里走 AllGather + ReduceScatter？** 每个 token 先在 EP 组广播一次（到达每个 rank 一份），在目的 rank 才按本地命中的 expert 拷贝多份。GMM 后把本地各专家输出乘门控权重，按 token ID 做小计，再由 ReduceScatter 跨 rank 求和并把 token 送回拥有者。包量规则、避免将路由倾斜直接变成某个 rank 的传输尾部；但**算力负载仍会倾斜**。相比按目的地 dispatch 的 All-to-All，固定形状广播还会让不命中的 rank 收到 token。粗略看，若每 token 命中 8 个专家、分布在至多 8 个 rank，EP16 的广播最多会让 16 个 rank 看到这份 token；这只是逻辑接收端数，不是环面物理链路字节。是否赢，取决于 EP 大小、命中 rank 数、环面映射、算子开销和热点。没有理由把这套方法直接套到很大的交换式 EP 域。

## 3. 扩展瓶颈：GA 已经见底，再加芯片只能拆小工作

固定规模关系：**全局序列数 = 物理芯片 × 2 × PBS × GA**。PBS 是每 JAX device 每微步的序列数；GA 是每个优化器步累积的微步数。512→1,024→2,048，PBS 保持 4，GA 为 4→2→1，权重 gather 可以靠足够多的本地计算掩盖，砍掉的是微步。到 4K 和 8K，GA 已经是 1，PBS 只能降为 2、1，本地工作变少，下一层权重的 gather 却不会跟着 token 量等比例变小。

Google 同设备对比，PBS=2 比 PBS=4 慢 6–9%，PBS=1 慢 33–35%；反过来，锁住 PBS=1 单独从 512 拉到 8K，仍有 89% 的线性扩展效率。这组对照说明，不能把全部掉速归咎于网络变长，也不能把不同 PBS 的扫点当成“同一步耗时 A/B”。跨规模还改了拓扑、映射和算子 tile，原文没有独立分解精确贡献。

Part 2 的解法不是简单再把序列切个块。先预取下一层权重，再把两个半批错位执行：MB0 的 dispatch 搭在 MB1 的 Attention 下，MB1 的 dispatch 搭在 MB0 的 expert GMM 下，最后让 **下一层 MB0 的 Attention** 填上本层 MB1 combine 的尾巴。正式 8K 运行说明写了两份各 8,192 序列的全局 microbatch；Part 2 的示意画的是单 device 半条序列的视角，Attention 仍要遵守各自的序列依赖和数据布局，不能把两段当作独立短文本。Google 划分 SparseCore 跑 token 与权重通信，与 TensorCore 做矩阵计算；这不是两条独立物理网络。正式提交源码中 `dsv3_sparse_layers.py` 在层栈入口拆开 microbatch，具体通信顺序需对照该提交路径。8K 的 2,501→3,689（+47.5%）是两套公开配方对比，另有 HBM、布局与内核改动，**不能全记成 batch-split 的单项收益**。

## 4. FP8 先帮忙搬东西，再帮忙算

| 512 芯片消融，按加入顺序 | 省下的 step 时间 |
|---|---:|
| FP8 dot / GMM | 205 ms |
| 量化权重 AllGather（QWAG） | 762 ms |
| 扁平化 FSDP 权重布局 | 59 ms |
| 量化 token AllGather（QTAG） | 114 ms |
| 反向固定 scale | 123 ms |
| 反向通信前先量化 | 47 ms |
| FP8 Splash Attention | 50 ms |
| 合计，4.375→3.015 秒 | 1,360 ms |

QWAG 这一项独自占总节省的 **56.0%**；它不仅改前向字节数，还改变权重梯度聚合路径，Google 描述为把原有专家权重梯度 AllReduce 改成 ReduceScatter。QTAG + 反向预量化再省 161 ms，三项合计 923/1,360 ≈ 67.9%。加入顺序会影响边际值；没有单项隔离或同样的 8K 消融，别把 762 ms 理解成纯链路缩短量。

前向权重分片和 token 各自转 E4M3 后通信，排序搬 FP8，Up GMM 直接消费；SwiGLU 输出仍是 BF16，Down GMM 内再量化。反向 combine 梯度传输前改用 E5M2，权重梯度 ReduceScatter 仍为 BF16，路由计算用 FP32、LM head 仍 BF16。前向将 ±224 映射到 E4M3 的 ±448，即量化时乘 2、反量化时乘 0.5，超范围饱和。固定量纲省掉动态 absmax 和分片间的同步，但有裁剪风险；Google 先参考动态范围，再按规模调反向 scale。这里讨论输入与传输类型，不能据此判断矩阵内部累加位宽。

**正式计时的 EMFU 以什么为分母？** Google 在 [MLPerf v6.1 补充说明第 11 页](https://mlcommons.org/wp-content/uploads/2026/11/MLPerf-Training-v6.1-Supplemental.pdf#page=11) 明确给出：2,048、4,096、8,192 颗 Ironwood 芯片分别是 **56%／54%／42%**，分母统一是 **BF16 峰值**，尽管专家与 Attention 投影用 FP8 矩阵乘、核心 Attention 用 BF16、主权重为 FP32。Part 2 同三种规模报 57%／55%／45%，Part 1 基础配方报 42.8%／34.9%／28.9%。三组数字对应不同报告口径，公开来源未解释正式计时与 Part 2 的差额。

工程上可做独立量级检查：公开 DeepSeek-V3 约 37B 激活参数，粗估每训练 token 为 6 × 37B ≈ 222 GFLOP；用 Part 2 的 3,689 tok/s/芯片与 4.614 PFLOP/s FP8 峰值，得到约 **17.7% 的 FP8 峰值归一值**；若分母换 2.307 PFLOP/s BF16 峰值，则是 **35.5%**。这两个数都不是 Google EMFU 的复现，因为没有精细计入 MLA、MTP、词头、混合精度与效率定义。不能把一项 FP8 峰值塞给所有算子，也不能从吞吐反推 HBM MBU 或 ICI 利用率：需要可对账的每算子 FLOPs、物理字节和每轴链路 trace。[DeepSeek-V3 报告](https://arxiv.org/abs/2412.19437) · [Google Part 2](https://developers.googleblog.com/en/benchmarking-moe-training-on-ironwood-part-2-pursuing-peak-performance/)

## 5. 真要按它设计超节点，先测这三条曲线

1. **PBS 和权重预取的交叉点。** 钉住 GBS、序列长、数值配方和 EP，做 PBS/GA 等量扫描。分别读 steady-step 与首步，记录每层下一层权重的 ready-to-use 时间、未隐藏 ICI 时间，以及留给预取和重算的 HBM。
2. **EP 和专家 batch 的交叉点。** 对每个 EP 宽度记录每 expert 的 token 分布、排序搬运字节、链路每跳流量及聚合尾部，同时比较 AG/RS 与 A2A。显存能切更细，并不说明扩大 token 网络域会更快。
3. **时间和资源的交叉点。** 用相同目标损失比较芯片小时和墙钟，另外度量断点恢复、跨域等待和供数抖动。这个实验不跨 ICI 域。迁移到更大模型或集群，先验证权重轴和 token 轴的共享链路竞争，不要按这条 8K 单域曲线线性外推。

## 附录：原文顺序与逐图中文导读
{: #original-guide}

面向对照阅读，下表覆盖原文各节、五幅技术图、四张表及封面。图均链接 Google 原文件；此处为独立中文导读和数据整理，不是全文逐字译文或原图转载。原文与代码的适用范围各自注明。

| 原文位置 | 媒体与观察 |
|---|---|
| 封面 / 概览 | [原封面](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Ironwood_header_banner.original.jpg) 是题图，不提供芯片测量。概览简报最终榜单与两条工程路线；正文聚焦第一条，未隐藏的主要是 8K EP ReduceScatter。 |
| Results：图 1 | [原图](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image6_7.original.png)：上栏每个规模每日最佳 tok/s/芯片，下栏用各自 9 月 28 日为 1×。2K 为 2,057→3,736；4K 为 1,971→3,084；8K 为 1,568→2,501。结束点各约 1.82×、1.56×、1.60×；包含训练中评估，不含 Part 2 调度。 |
| Scaling：表 1 | [原表](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Table_1_updated.original.png)：五种物理拓扑及 PBS/GA/EP/FSDP 见下表。评估实际是 1,024 条序列，少于逻辑 device 数；除 MoE 外用 EP 轴做序列分割，不能从训练布局直接推断评估布局。 |
| Strong scaling：图 2 | [原图](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image2_6.original.png)：两轴对数；虚线从最快的 512 芯片 PBS4 按理想线性扩展。按 PBS 4/2/1 的拟合分别为 14.6+404.2×GA、29.8+213.4×GA、24.6+135.7×GA 秒，R²>0.999。截距是整场 run 的固定项近似，不能当作每步优化器耗时。 |
| Strong scaling：表 2 | [原表](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Table_2_updated.original.png)：时间、效率、芯片秒的归一值见下表。效率基准固定为 512 芯片。 |
| Optimization / Kernel：图 3 | [原图](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image7_5.original.png)：2 个 shard 都看见同一份 6 token，每 token Top-2。四专家在两个 shard 的有效排序窗口分别 7/5 行，各放进 9 行缓冲。Ragged Gather 不搬 padding；返回 Ragged Gather-Reduce 先在本地乘权重加总，再跨 rank ReduceScatter。反向两核角色交换。 |
| Kernel 其余两项 | GMM v2 从每个专家起始行开始切 tile，避免跨边界的重复加载和计算，报告约 +10% 端到端。4,096 长、2,048 tile 的 causal 示例用 4×4 对角子块跳过空白，被访问区域内浪费从约三分之一降至约 11%；不是端到端提升。C4 拼接用 EOS 而无有效 segment mask，此配方跳过 segment ID，不可直接对需要文档隔离的 packing 使用。 |
| FP8：图 4 | [原图](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image8_6.original.png)：上文七行消融按相同顺序列出。512 芯片、PBS1、GA1、EP16、FSDP64，属于特定拆解，不是主规模相同全局 batch。 |
| FP8：图 5、表 3 | [原图](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image4_7.original.png) · [原表](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Table_3_updated.original.png)：图分前向与反向；表给出 FP8 覆盖 QK Splash、QKV/输出投影、Dense MLP、路由/共享专家与 MTP。**覆盖不等于整个模块所有张量均为 FP8**。 |
| Chunking：表 4 | [原表](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Table_4_updated.original.png)：按序列切块，临时缓冲只留一个块，并留下跨块重叠机会。按均匀负载分配约 `all_gather_tokens/EP × top_k` 行，极端可能要乘 EP。整步 fallback 在罕见溢出时丢弃候选状态，用足量缓冲重跑整步、需要时编译；逐层 fallback 根据 Top-K 判断，走预编译的 chunked 路径，重跑更少但要为最坏缓冲付显存。两者都不丢 token。 |
| Tuning | 2K PBS4 的 HBM 约 90%，做全重算；4K/8K 选留层输入、部分 MLA 中间值、路由索引。Up 前向 tile 512→256 行，权重梯度 tile 1,024→512，8K 评估 Attention 块 512→256 token。 |
| Warm-up / Summary | 8K 初始首步约 55 秒，稳态约 4 秒。文件从 2,048 切到 16,384，减少 TFDS host 读到不需要的文件；训练和评估都先用合成数据预编译和热身。结尾强调并行布局、小批量、先量化瓶颈、HBM 与供数诊断，并把进一步跨层排程留给 Part 2。 |

| 物理芯片 | PBS / GA | 物理拓扑 | EP / FSDP | Part 1 达标时间 | 相对 512 效率 | 芯片秒 |
|---:|---:|---|---:|---:|---:|---:|
| 512 | 4 / 4 | 4×8×16 | 8 / 128 | 1,625.5 s | 100% | 1.00× |
| 1,024 | 4 / 2 | 4×16×16 | 8 / 256 | 840.9 s | 97% | 1.03× |
| 2,048 | 4 / 1 | 4×16×32 | 8 / 512 | 406.9 s | 100% | 1.00× |
| 4,096 | 2 / 1 | 4×32×32 | 8 / 1,024 | 249.8 s | 81% | 1.23× |
| 8,192 | 1 / 1 | 8×32×32 | 16 / 1,024 | 153.7 s | 66% | 1.51× |

上表是 **Google Part 1 内部扫点**，2K、4K 拓扑并非正式提交的 8×16×16、8×16×32。本文根据公开材料独立分析，无私有测试；公开原始记录可复核，不代表将结论推广到其他硬件的实测。
