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
layout: post
lang: zh-CN
version_of: /2026/12/04/ironwood-moe-8192-strong-scaling/
permalink: /2026/12/04/ironwood-moe-8192-strong-scaling/v1/
alternate: /en/2026/12/04/ironwood-moe-8192-strong-scaling/v1/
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

## 附录：按 Google 原文顺序逐节读
{: #original-guide}

这份导读可以单独读：每节把 Google 做了什么、哪些数字能比较、结论卡在哪讲清楚。[打开 Google Part 1 原文](https://developers.googleblog.com/en/benchmarking-moe-training-on-ironwood-part-1-scaling-to-8k-chips/) · [原封面](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Ironwood_header_banner.original.jpg)。文中五张技术图和四张表都链接到原文件，便于回看坐标、图注与细节。

### 1. Overview：这次训练测的是什么？

测试对象是带 MLA、256 个路由专家和 MTP 的 DeepSeek-V3 671B。Google 固定模型、数据、全局 batch 和达标门槛，把同一工作量放到 2,048、4,096、8,192 颗 Ironwood 芯片上。单芯片 FP8 峰值 4,614 TFLOP/s，配 192 GiB HBM、7.38 TB/s；单 Pod 最多 9,216 颗。8,192 颗都在同一 ICI 域，不是跨 Pod 的测试。

先认清两条路线：原文开头的 **1.70 分钟、2K 约 56% EMFU、2K→4K／8K 达标效率约 96%／74%** 属于最终成绩。后面大部分篇幅解释先做的 **FSDP+EP 基础配方**。它已经能扩到 8K，但还有 EP ReduceScatter 暴露；最终成绩加了 Part 2 的双微批调度等优化。1.70 分钟也不是从零训练 671B，起点和计时日志见正文第 1 节。

### 2. Results：一周调优，单芯片吞吐怎么变？

9 月 28 日至 10 月 5 日，全局都是 16,384 条 × 4,096 token，首次评估到 log-perplexity ≤3.6 即停止。[原图 1](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image6_7.original.png) 上半部分画每个规模每个观测日的最佳单芯片吞吐，下半部分分别以各自 9 月 28 日的成绩为 1×。这组吞吐包含训练中的评估，不含 Part 2 调度。

| 芯片数 | 9 月 28 日 → 10 月 5 日（tok/s/芯片） | 吞吐提升 | 末期 EMFU |
|---:|---:|---:|---:|
| 2,048 | 2,057 → 3,736 | 1.82×（约 +82%） | 42.8% |
| 4,096 | 1,971 → 3,084 | 1.56×（约 +56%） | 34.9% |
| 8,192 | 1,568 → 2,501 | 1.60×（约 +60%） | 28.9% |

第一列到最后一列的对比是**同规模前后调优**，不是加卡收益。比如 8K 每颗芯片比初版快 60%，仍然比同日调优后的 2K 单芯片吞吐低。

### 3. Scaling / FSDP + EP recipe：模型和数据怎么摆？

每颗芯片内有两个 chiplet，各有 1 个 TensorCore、2 个 SparseCore 和 96 GiB HBM；JAX 把每个 TensorCore 当作 1 个 device。原文说芯片内 D2D 链路比一维 ICI 链路快 6 倍；芯片间 ICI 为 3D 环面，标称单芯片双向 1.2 TB/s，另有 100 Gb/s/芯片的 DCN。这里整个训练切片留在 ICI 内，不能用这两种链路的标称比值推算跨域性能。

因此预算必须用 **芯片数 × 2 × PBS × GA = 16,384**。PBS 是每 device 每微步的序列数，GA 是每次更新累积的微步数。作者在 512 到 8,192 芯片扫过 PBS 1、2、4 的可行组合，而 [原表 1](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Table_1_updated.original.png) 给的是各规模选中的配置：

| 芯片 | PBS / GA | 芯片拓扑 | EP / FSDP | Part 1 时间 | 相对 512 扩展效率 | 芯片秒 |
|---:|---:|---:|---:|---:|---:|---:|
| 512 | 4 / 4 | 4×8×16 | 8 / 128 | 1,625.5 s | 100% | 1.00× |
| 1,024 | 4 / 2 | 4×16×16 | 8 / 256 | 840.9 s | 97% | 1.03× |
| 2,048 | 4 / 1 | 4×16×32 | 8 / 512 | 406.9 s | 100% | 1.00× |
| 4,096 | 2 / 1 | 4×32×32 | 8 / 1,024 | 249.8 s | 81% | 1.23× |
| 8,192 | 1 / 1 | 8×32×32 | 16 / 1,024 | 153.7 s | 66% | 1.51× |

前四列来自表 1，计时与效率来自后文 [原表 2](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Table_2_updated.original.png)。2K、4K 的拓扑是 Part 1 内部扫点，正式提交用 8×16×16 和 8×16×32。

**为什么这套组合有效：** 如果全用 FSDP，8K 的 16,384 个 device 不但难以整除许多权重维度，每层还要 gather 全部 256 个专家；而每台收到的本地 token 又太少，小 GEMM 容易卡在 HBM。EP8／16 把专家分成每 rank 32／16 个，在 EP 组汇集 token，FSDP 只凑齐本组专家的权重。作者没选 TP，因为将宽度为 2,048 的专家再切窄会降低算术强度；在这组任务上也没采用 PP，因为气泡超过通信节省。这两项判断不等于 TP、PP 普遍无效。

**三种执行路径不要混：**

- **训练 Attention：** EP 轴分 batch。4K／8K 用到 FSDP1024 时，Attention 小权重再切容易变成许多延迟主导的小 gather，于是 Part 1 把低秩 Q、低秩 KV 和 embedding 等维度上较小的 Attention 权重沿较窄 EP 轴切，在 FSDP 轴上复制。
- **训练 MoE：** EP 组先 AllGather token，再在本地按命中专家复制，算完本地加权和后 ReduceScatter 回原分片。小 EP 环上，传输量不因路由倾斜而变化；专家计算量仍会倾斜。FSDP 的权重通信和这条 token 通信不是同一笔。
- **评估：** 验证集只有 1,024 条序列，少于 device 数。在 MoE 以外，作者把 EP 轴改作上下文并行，拆的是一条序列，而不是继续沿 batch 分不同序列。

### 4. Strong scaling：拐点为什么落在 2,048？

[原图 2](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image2_6.original.png) 横轴是芯片数、纵轴是端到端秒数，均为对数刻度。基准虚线从最快的 512 芯片、PBS4 点出发。不同 PBS 下，整次跑分耗时对 GA 的拟合为：

| PBS | 预测端到端耗时（秒） |
|---:|---:|
| 4 | 14.6 + 404.2 × GA |
| 2 | 29.8 + 213.4 × GA |
| 1 | 24.6 + 135.7 × GA |

三条拟合 R² 都大于 0.999。截距约 15–30 秒是**整次跑分**中不随 GA 成比例变化的部分，不能当作单步梯度归约或优化器耗时。512→2,048 主要省掉重复微步，同 PBS 翻倍实测快 1.93–2.07×；最快 PBS4 配置相对 512 点保持 97–100% 效率。再往上 GA 没法低于 1，只能将 PBS4 降到 2、1。同一卡数比较，PBS2 比 PBS4 慢 6–9%，PBS1 慢 33–35%。如果从一开始就锁 PBS1，512→8,192 仍有 89% 效率。这里的交叉对照把「卡更多」与「每卡本地工作变小」部分分开了，但不是解耦所有网络、拓扑和内核因素的消融。

### 5. Optimization：怎么决定下一步优化什么？

Google 先用矩阵算力、HBM 和 ICI 给各路径画出理想耗时下限，再做 profile。优化优先级不是看哪个算子理论峰值最低，而是看哪条路径离自己的下限最远、且真正占了端到端时间。下列五节分别处理算子重复工作、低精搬运、暂存内存、重算与 tile、首步供数与编译。

### 6. Kernel optimization：少搬没用的行，少算被遮掉的块

- **GMM v2：** 老 ragged-dot 用统一行网格切 tile，一个 tile 跨了两个专家的分界，可能对两边分别加载和计算，再把无效结果 mask 掉。新 GMM 从每个专家的有效首行切分，按有效行做 DMA 和 GEMM。作者报告端到端约 **+10%**；不是所有 GEMM 都快 10%。
- **Splash Attention：** 4,096 序列、前向 tile 为 2,048 时，因果对角块内原本有约 **1/3** 的已访问 QK 工作落在 mask 上。把对角 tile 再分成 **4×4** 子格，完全空的子格直接跳过，剩余访问工作中的浪费约 **11%**。C4 此处是 EOS 拼接的单 segment；跳过 segment ID 可省向量计算，但不能用于需要隔离文档的 packing。
- **Ragged sort / unsort：** [原图 3](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image7_5.original.png) 用两片、四专家、六 token、Top-2 演示。两片各看到六个 token，实际排序窗口为 **7 行／5 行**，都使用九行缓冲，分别剩 **2 行／4 行 padding**。用全长 permutation 会多搬约 EP 倍，即这里的实际大规模配方为 8× 或 16× 量级；新核按运行时 expert offsets 只搬有效行。回程按 token ID 做加权局部求和，跨片求和由 ReduceScatter 完成。Gather 与 Gather-Reduce 互为转置，因此反向重用、角色对换。

### 7. FP8 quantization：31% 改善主要省在通信哪里？

[原图 4](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image8_6.original.png) 是 **512 芯片、PBS1、GA1、EP16、FSDP64** 的逐项叠加试验，和主实验不是同一 GBS。算力峰值 FP8 4,614 对 BF16 2,307 TFLOP/s；同形状 FP8 payload 是 BF16 一半，但固定开销和量化本身并不会减半。

| 叠加顺序 | 额外节省 | 相对上一配置 |
|---|---:|---:|
| FP8 dot 与 GMM | 0.205 s | 4.7% |
| 量化权重 AllGather | 0.762 s | 18.3% |
| 扁平化 FSDP 权重布局 | 0.059 s | 1.7% |
| 量化 token AllGather | 0.114 s | 3.4% |
| 固定反向 scale | 0.123 s | 3.8% |
| 反向通信前先量化 | 0.047 s | 1.5% |
| FP8 Splash Attention | 0.050 s | 1.6% |

总耗时 **4.375→3.015 s**，约降 31%；Google 按节省量分为通信 68%、计算 19%、scale 与布局 13%。QWAG 不只是减小前向权重字节：Google 还把原专家权重梯度的 AllReduce 路径改为 ReduceScatter，不能把 0.762 秒全归因于 FP8 链路带宽。各行是对前一版本的边际值，百分比不能直接相加。

[原图 5](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image4_7.original.png) 追踪精度：前向权重、token 都先在本地转 E4M3，再分别沿 FSDP、EP 通信；ragged sort 保持 FP8，Up GMM 不重复量化。SwiGLU 中间量是 BF16，Down GMM 在核内重做量化。反向先把 combine 梯度转 E5M2，再做 AllGather 和重排，权重梯度 ReduceScatter 仍为 BF16。前向静态 per-tensor scale 将 ±224 映射到 ±448；反向固定 scale 按芯片规模校准。这样不必每步同步所有分片的 absmax，但要管住分布漂移和裁剪。路由及门控 logits 保持 FP32，LM head 保持 BF16。[原表 3](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Table_3_updated.original.png) 还覆盖 QK Splash、QKV／输出投影、Dense MLP、路由／共享专家和 MTP；这不是内部累加精度清单。

### 8. Chunking strategy：保住所有 token，不为极端情况常驻一大块显存

沿序列切成 N 块，每块走完 AllGather→Top-K→sort→GMM→unsort→ReduceScatter。临时空间只保留一块，也多了把一块通信塞进另一块计算的机会。如果组内一共 gather 了 T 个 token，均匀路由每 rank 约要 **T × Top-K ÷ EP** 行；极端情况一个 rank 可收近乎全部复制，需要 **EP 倍**，也就是原文两种 EP 下的 8 倍或 16 倍。

作者选择中间容量，再给溢出接兜底：[原表 4](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Table_4_updated.original.png) 的 **整步重跑** 会丢弃溢出的候选状态，用最坏容量把整步重算，需要时才编译，适合很少溢出；**逐层切换** 用路由 Top-K 先判断，走预编译的分块 dropless 路径，只换有问题的一层，适合较常见的溢出，但要留更大的最坏情形缓冲。两条都不能丢 token；「丢弃候选状态」不是扔掉训练数据。

### 9. Tuning：用省下的显存换掉一部分反向重算

2K、PBS4 已经用到约 **90% HBM**，落在全重算方案。4K／8K 的自定义策略保留 decoder 层输入、MLA 的低秩与完整 Q/K/V 投影、带 log-sum-exp 的 attention 输出和输出投影，以及 Top-K ID、排序索引和每 expert 行数。反向用这些中间量交换重新计算的时间，不是把所有激活统统保存。

大规模的 Up GMM 也换小 tile：前向 **512→256 行**，权重梯度 **1,024→512 行**。8K 评估时序列已经分片，Attention 块 **512→256 token**。这些是特定执行形状下的参数，不是一般情况下越小越好。

### 10. Warm-up：第一次为什么比稳态多等约 51 秒？

8K 初始首步约 **55 秒**、稳态约 **4 秒**。一部分是供数：TFDS 先给 host 分文件再做固定种子的 shuffle，原来有 host 读取自己不需要的内容。数据由 **2,048→16,384** 文件，和 8K 的逻辑 device 数对齐。另一部分是编译：训练和评估程序先预编译，并各跑一次合成输入作为热身，不预读实际训练或评估数据。文中的首步问题和正式榜单的计时边界是两个概念，做服务侧容量预算仍要单列冷启动。

### 11. Summary：五条经验与一个没解决的瓶颈

先把权重分片和专家分片配对；量化先找真瓶颈；显存装得下时保住大 PBS，再用 GA 补全局 batch；卡数加到 GA=1 以后要重新做通信遮盖设计；用低频兜底而不是处处最坏分配来支持 dropless。Part 1 已把三种规模的单芯片吞吐提高 1.56–1.82×，但 8K 最难藏的还是 **EP ReduceScatter**。Part 2 用双微批和跨层排程解决的正是这个尾巴，不能把其成绩算回 Part 1。

### 12. Reproduce it yourself / Acknowledgements：该从哪份代码开始？

要复现**这篇 Part 1**，从 [原文固定版本的 MaxText 配方](https://github.com/AI-Hypercomputer/maxtext/tree/32eb86f05e50557f844c18433c9bcf44a47cf8ce/benchmarks/deepseek3_671b_tpu7x) 选 2K／4K／8K 配置；要核对**榜单**，看 [MLPerf v6.1 的 Google 提交](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google)，两份不能替代。复现实验先对齐配方、拓扑、验证门槛与计时区间，再比较吞吐。原文最后向内核、模型、数据、系统及其他工程协作人员致谢，名单见原文。
