---
title: "Ironwood 扩到 8,192 芯片，DeepSeek-V3 的时间花在哪？"
date: 2026-12-04T12:40:00+08:00
summary: "从九份 MLPerf 日志复算 1.70 分钟成绩，拆解 FSDP×EP、FP8 通信和小批量的扩展瓶颈。附 Google 原文五图四表导读。"
section: explainer
last_modified_at: "2026-12-22"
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

芯片买到 4 倍，训练能快多少？Google 的 Ironwood 数据给了两个答案：从 2,048 扩到 8,192 芯片，第一套 FSDP+EP 配方拿到 **2.65×**，正式 MLPerf 成绩做到约 **2.95×**。前者先把模型跑通并优化算子与通信，后者进一步改了计算和通信的排程。读这份数据时，这 0.3× 的差距比「8,192 芯片」这个数字本身更有信息量。

- 1.70 分钟是从规定 checkpoint 续训到达标。九份提交日志每次只跑 45–47 个优化器步。
- 8K 算的是物理芯片。每颗 Ironwood 有两个 chiplet、两个 TensorCore，8,192 颗对应 16,384 个 JAX device。全局一共 16,384 条序列，正好摊到每 device 一条，梯度累积已经砍光。
- FP8 省下的时间大头在网络路径。512 芯片消融共省 1.360 秒，Google 将约 68% 归给量化集体通信相关改动，约 19% 归给计算。

[跳到附录：原文顺序、五图四表中文导读](#original-guide)

## 1. 先拆开两套实验

任务目标是 C4 验证集首次到达 log-perplexity ≤ 3.6。起点是 MLCommons 提供的 DeepSeek-V3 checkpoint：原权重先跑了 50 次迭代，用来适配换用 Llama 3.1 tokenizer 后的路由分布变化。每步名义 token 槽位是 16,384 × 4,096 = 67,108,864；正式日志的 45–47 步覆盖约 30.20–31.54 亿槽位。官方计时窗口包含训练和评估本身，权重恢复、数据准备和允许的计时前初始化在窗外完成。[参考工作负载](https://github.com/mlcommons/training/tree/master/llm_moe_pretraining/nemo) · [Google 提交构建与运行说明](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google/benchmarks/deepseekv3_671b/implementations/tpu7x-8x32x32)

| 物理芯片 | Part 1 表 2：达标时间 | Part 1 图 1：末期 tok/s/芯片 | Part 2：tok/s/芯片 | 正式提交：原始计时三次（秒） | 榜单复算（分钟） |
|---:|---:|---:|---:|---|---:|
| 2,048 | 406.9 s | 3,736 | 4,997 | 302.702 / 296.207 / 296.811 | 5.03 |
| 4,096 | 249.8 s | 3,084 | 4,790 | 154.820 / 150.905 / 154.868 | 2.62 |
| 8,192 | 153.7 s | 2,501 | 3,689 | 97.504 / 112.828 / 100.507 | 1.70 |

榜单复算规则很直接：每份日志取 `(run_stop − run_start)/1000` 得秒数，三次去掉最快和最慢取中位数，乘配置里提交的 `scaling_factor=1.016304347826087` 再除以 60。8K 这一行是 `100.507 × 1.016304… ÷ 60 ≈ 1.7024`（中位数 100.507 秒，去掉 97.504 和 112.828）。三个规模中位 run 分别在 46、46、47 步达标。图 1 和表 2 属于各自统计口径的内部实验，查榜单时间直接读原始日志里的 `run_start` / `run_stop`。[MLPerf 计分规则 §§12–13](https://github.com/mlcommons/training_policies/blob/master/training_rules.adoc#12-submission-results) · [2K 日志](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google/results/tpu7x-8x16x16/deepseekv3_671b) · [4K 日志](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google/results/tpu7x-8x16x32/deepseekv3_671b) · [8K 日志](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google/results/tpu7x-8x32x32/deepseekv3_671b)

看强扩展效率时我会先盯基准点。Part 1 表 2 以 512 芯片为基准，8K 是 `1,625.5 ÷ (16 × 153.7) ≈ 66.1%`；换成 2K 基准是 `406.9 ÷ (4 × 153.7) ≈ 66.2%`。正式榜单以 2K 未四舍五入的中位时间为基准，8K 是 `296.811 ÷ (4 × 100.507) ≈ 73.8%`，4K 是 95.9%。落到工程账本上：8K 墙钟缩短约 66%，代价是芯片秒涨到 2K 的 **1.35×**。另外，Part 2 单芯片吞吐从 4,997 掉到 3,689，保留率刚好也是 73.8%，总吞吐约从 10.23M 抬到 30.22M tok/s。两个百分比撞在同一数字上，算账时把达标墙钟比和吞吐比分开看就行。

## 2. 8,192 颗芯片，为什么 EP 只有 16？

![双泳道图解：上方 FSDP 预取权重，下方 EP 广播 token、计算本地专家再合并]({{ '/assets/ironwood-moe-8192-flow.svg' | relative_url }})

单颗 Ironwood 芯片含 2 个 TensorCore 逻辑 device，配 192 GiB HBM（7.38 TB/s）。芯片间走 3D 环面 ICI，标称双向 1.2 TB/s/芯片，单 Pod 上限 9,216 芯片；这批 8,192 颗全在同一个 ICI 域内。Google 另外给出的 100 Gb/s/芯片 DCN 规格服务跨 Pod 通信，方向和用途与 ICI 分开算。芯片内 D2D 则是片内互联，原文说它比一维 ICI 链路快 6 倍。[Ironwood 规格](https://docs.cloud.google.com/tpu/docs/tpu7x)

FSDP 和 EP 切的是两回事。8K 下，EP16 把 256 个路由专家摊给 16 个逻辑 EP rank，每 rank 管 16 个专家；正交的 FSDP1024 再把这组专家的参数切碎，用到时 gather。`16 × 1,024 = 16,384` 正好等于逻辑 device 总数。纯 FSDP 能压静态显存，但每层都得把所有专家权重拉回来，且每个 device 手里 token 太少，专家 GEMM 很容易退化成读 HBM。小 EP 把 token 池起来，只 gather 本组那几份专家权重。如果再继续扩宽 EP，显存是省了，token 跨域交换和等待也会跟着涨。

Part 1 描述 Attention 布局时埋了个容易漏掉的变化：原本 EP 轴承担 batch 并行，到了 4K/8K，较小的 Attention 权重改沿小轴切、跨 FSDP 复制，省掉细碎 gather 的启动时延。正式 8K Lineage 走的是另一套摆法：[提交说明](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google/benchmarks/deepseekv3_671b/implementations/tpu7x-8x32x32)写明 EP 在 `(x, core)`，路由/共享专家、Dense MLP 和部分 Attention 投影的 FSDP 在 `(y,z)`，低秩投影用更小的切法。规模同为 8,192、EP/FSDP 数字一样，逐张量布局依然有差异。

通信上这里选了 AllGather + ReduceScatter：每个 token 先在 EP 组广播一次（每个 rank 收到一份），目的 rank 只按本地命中的 expert 复制多份。GMM 算完后，本地各专家输出乘门控权重、按 token ID 求小计，再靠 ReduceScatter 跨 rank 求和并送回拥有者。这样做包量规整，路由倾斜不会直接变成某个 rank 的通信尾部，算力负载倾斜则仍在。代价是不命中的 rank 也会收到广播。按逻辑接收端算，每 token 命中 8 个专家、最多落 8 个 rank，EP16 广播最多让 16 个 rank 看到这份 token（实际环面链路字节取决于拓扑映射）。比起按目的地发包的 All-to-All，这套方法划不划算，得看 EP 宽度、命中 rank 数、环面映射、算子开销和热点；放到很大的交换式 EP 域要重新评估。

## 3. 扩展瓶颈：GA 已经见底，再加芯片只能拆小工作

固定全局 batch 下有个硬约束：**全局序列数 = 物理芯片 × 2 × PBS × GA**。PBS 是每 JAX device 每微步序列数，GA 是每个优化器步累积的微步数。从 512 扩到 1,024 再到 2,048，PBS 稳在 4，GA 从 4 降到 2 再降到 1——本地计算量足够盖住权重 gather，砍掉的是重复微步。到了 4K 和 8K，GA 已经触底为 1，只能把 PBS 压成 2 和 1。本地 token 少了一半甚至四分之三，下一层权重的 gather 却几乎没跟着变小。

Google 的同卡数对照把原因拆开了：PBS=2 比 PBS=4 慢 6–9%，PBS=1 慢 33–35%；反过来，从头锁住 PBS=1 从 512 拉到 8K，仍能保住 89% 线性扩展效率。掉速大头来自小批量摊薄了本地工作量，而不是网络变长。不过跨规模同时改了拓扑、映射和算子 tile，原文没有逐项拆出精确贡献。

Part 2 的解法往前多走了一步。先预取下一层权重，再把两个半批错位排开：MB0 的 dispatch 塞进 MB1 的 Attention，MB1 的 dispatch 塞进 MB0 的 expert GMM，再让下一层 MB0 的 Attention 盖住本层 MB1 combine 的尾巴。正式 8K 运行说明写了两个各 8,192 序列的全局 microbatch；Part 2 示意图画的是单 device 半条序列视角，Attention 仍保持各自的序列依赖和数据布局。分工上 SparseCore 跑 token 与权重通信，TensorCore 跑矩阵计算，两类引擎仍共享底层互联。正式提交的 `dsv3_sparse_layers.py` 在层栈入口拆开 microbatch，具体通信顺序要去对照提交代码。两套公开配方对比下，8K 吞吐从 2,501 涨到 3,689（+47.5%），这里同时叠了 HBM、布局、内核和双微批调度多项改动。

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

光 QWAG 一项就吃掉总节省的 **56.0%**。它除了砍掉前向权重字节数，还把专家权重梯度的聚合路径从 AllReduce 改成了 ReduceScatter。QTAG 加反向预量化再省 161 ms，三项合计 `923/1,360 ≈ 67.9%`。这组数据测在 512 芯片上，每行边际值随加入顺序变化，762 ms 里也混进了集合通信算法改写的收益。

格式流水线如下：前向权重分片和 token 先转成 E4M3 再通信，排序搬 FP8，Up GMM 直接吃 FP8；SwiGLU 输出保持 BF16，到 Down GMM 内再量化。反向 combine 梯度通信前转成 E5M2，权重梯度 ReduceScatter 保留 BF16，路由计算用 FP32，LM head 用 BF16。前向静态缩放把 ±224 映射到 E4M3 的 ±448（量化乘 2、反量化乘 0.5，超范围饱和）。省掉了动态 absmax 和跨分片同步，代价是要盯紧裁剪风险；Google 先参考动态范围，再按芯片规模调反向 scale。以上记录的是输入与传输格式，矩阵内部累加位宽需另看算子实现。

正式计时的 EMFU 分母也有明确出处。Google 在 [MLPerf v6.1 补充说明第 11 页](https://mlcommons.org/wp-content/uploads/2026/11/MLPerf-Training-v6.1-Supplemental.pdf#page=11)写明：2,048 / 4,096 / 8,192 芯片分别是 **56% / 54% / 42%**，分母统一取 **BF16 峰值**（尽管专家与 Attention 投影矩阵乘用 FP8，核心 Attention 用 BF16，主权重用 FP32）。Part 2 同规模报 57% / 55% / 45%，Part 1 基础配方报 42.8% / 34.9% / 28.9%。三组数分属不同报告口径，公开材料没交代正式计时和 Part 2 之间的差额来源。

做个粗略量级核对：DeepSeek-V3 公开激活参数约 37B，按 `6 × 37B ≈ 222 GFLOP/token` 估，结合 Part 2 的 3,689 tok/s/芯片，折到 4.614 PFLOP/s FP8 峰值是 17.7%，折到 2.307 PFLOP/s BF16 峰值是 35.5%。这是简化估算，没有细算 MLA、MTP、词头和混合精度；真要摸清 HBM MBU 或 ICI 利用率，需要每算子 FLOPs、物理字节和分轴链路 trace 来对账。[DeepSeek-V3 报告](https://arxiv.org/abs/2412.19437) · [Google Part 2](https://developers.googleblog.com/en/benchmarking-moe-training-on-ironwood-part-2-pursuing-peak-performance/)

## 5. 按它设计超节点，先测这三条曲线

1. **PBS 和权重预取的交叉点。** 固定 GBS、序列长、数值配方和 EP，做 PBS/GA 等量扫描。分开读 steady-step 和首步，测出每层下一层权重的 ready-to-use 时间、暴露出来的 ICI 时间，以及还能留给预取和重算的 HBM 余量。
2. **EP 宽度和专家 batch 的交叉点。** 逐个 EP 宽度记录每 expert 的 token 分布、排序搬运字节、每跳链路流量和聚合尾部，直接拿 AG/RS 和 A2A 对测，看清显存切细后 token 通信等待涨了多少。
3. **墙钟和资源的交叉点。** 对齐目标损失，同时看芯片小时和墙钟，单列断点恢复、跨域等待和供数抖动。Google 这套数据只覆盖单 ICI 域，往更大模型或跨 Pod 集群迁时，建议先验证权重轴和 token 轴在共享链路上的竞争。

## 附录：按 Google 原文顺序逐节读
{: #original-guide}

这部分可单独阅读，按原文顺序交代每节做了什么、数字如何对比、边界落在哪。[打开 Google Part 1 原文](https://developers.googleblog.com/en/benchmarking-moe-training-on-ironwood-part-1-scaling-to-8k-chips/) · [原封面](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Ironwood_header_banner.original.jpg)。五张技术图和四张表都链到原文件，方便回查坐标、图注与细节。

### 1. Overview：这次训练测的是什么？

对象是带 MLA、256 个路由专家和 MTP 的 DeepSeek-V3 671B。Google 固定模型、数据、全局 batch 和达标门槛，放到 2,048、4,096、8,192 颗 Ironwood 芯片上测。单芯片 FP8 峰值 4,614 TFLOP/s，配 192 GiB HBM（7.38 TB/s）；单 Pod 最多 9,216 颗，本次 8,192 颗全在同一个 ICI 域内。

原文把两套结果放在一起介绍，读的时候先切开：开头的 1.70 分钟、2K 约 56% EMFU、2K→4K/8K 达标效率约 96%/74% 是最终成绩；后面绝大部分篇幅讲的是先做的 FSDP+EP 基础配方，它扩到了 8K 但仍暴露着 EP ReduceScatter，最终成绩在这个基础上叠了 Part 2 的双微批调度等改动。1.70 分钟是从规定 checkpoint 续训到达标，起点和计时日志见正文第 1 节。

### 2. Results：一周调优，单芯片吞吐怎么变？

9 月 28 日到 10 月 5 日，全局固定 16,384 条 × 4,096 token，首次评估到 log-perplexity ≤ 3.6 停止。[原图 1](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image6_7.original.png) 上半画各规模各观测日的最佳单芯片吞吐，下半按各自 9 月 28 日归一为 1×。这组数包含训练中评估，早于 Part 2 调度。

| 芯片数 | 9 月 28 日 → 10 月 5 日（tok/s/芯片） | 吞吐提升 | 末期 EMFU |
|---:|---:|---:|---:|
| 2,048 | 2,057 → 3,736 | 1.82×（约 +82%） | 42.8% |
| 4,096 | 1,971 → 3,084 | 1.56×（约 +56%） | 34.9% |
| 8,192 | 1,568 → 2,501 | 1.60×（约 +60%） | 28.9% |

每一行比的是同规模前后调优的收益。8K 单芯片虽然比初版快了约 60%，仍低于同日调完的 2K 单芯片吞吐。

### 3. Scaling / FSDP + EP recipe：模型和数据怎么摆？

每颗芯片内有两个 chiplet，各带 1 个 TensorCore、2 个 SparseCore 和 96 GiB HBM；JAX 把每个 TensorCore 算作 1 个 device。片内 D2D 链路比一维 ICI 快 6 倍；芯片间 3D 环面 ICI 标称单芯片双向 1.2 TB/s，另有 100 Gb/s/芯片的 DCN。整个训练切片都在 ICI 域内。

批量预算遵守 **芯片数 × 2 × PBS × GA = 16,384**。作者在 512–8,192 芯片上扫过 PBS=1、2、4 的可行组合，[原表 1](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Table_1_updated.original.png) 列出了选中配置：

| 芯片 | PBS / GA | 芯片拓扑 | EP / FSDP | Part 1 时间 | 相对 512 扩展效率 | 芯片秒 |
|---:|---:|---:|---:|---:|---:|---:|
| 512 | 4 / 4 | 4×8×16 | 8 / 128 | 1,625.5 s | 100% | 1.00× |
| 1,024 | 4 / 2 | 4×16×16 | 8 / 256 | 840.9 s | 97% | 1.03× |
| 2,048 | 4 / 1 | 4×16×32 | 8 / 512 | 406.9 s | 100% | 1.00× |
| 4,096 | 2 / 1 | 4×32×32 | 8 / 1,024 | 249.8 s | 81% | 1.23× |
| 8,192 | 1 / 1 | 8×32×32 | 16 / 1,024 | 153.7 s | 66% | 1.51× |

前四列出自表 1，耗时与效率取自后文 [原表 2](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Table_2_updated.original.png)。2K 和 4K 拓扑是 Part 1 内部扫点，正式提交改用了 8×16×16 和 8×16×32。

为什么选这套切法：全用 FSDP 的话，8K 下 16,384 个 device 很难整除不少权重维度，每层仍得 gather 全部 256 个专家，且单卡 token 太少，小 GEMM 容易卡在 HBM。EP8 / EP16 让每 rank 管 32 / 16 个专家，组内汇集 token，FSDP 只凑本组专家的权重。针对这个形状作者没上 TP 和 PP：把 2,048 宽的专家再切窄会压低算术强度，PP 气泡在这组作业里大于通信节省。

三条执行路径分开看：

- **训练 Attention：** EP 轴做 batch 并行。4K / 8K 用到 FSDP1024 后，小 Attention 权重再切容易变成延迟主导的碎 gather，所以 Part 1 把低秩 Q、低秩 KV 和 embedding 等较小的 Attention 权重沿窄 EP 轴切，跨 FSDP 复制。
- **训练 MoE：** EP 组先 AllGather token，本地按命中专家复制，算完加权小计后 ReduceScatter 回原分片。小 EP 环上通信量不随路由倾斜变动，算力负载仍会倾斜。这条 token 通信和 FSDP 权重通信彼此独立。
- **评估：** 验证集只有 1,024 条序列，比逻辑 device 少。MoE 之外，作者把 EP 轴切换为上下文并行，切开单条序列。

### 4. Strong scaling：拐点为什么落在 2,048？

[原图 2](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image2_6.original.png) 是双对数坐标（芯片数对端到端秒数），基准虚线从最快的 512 芯片、PBS4 点引出。按 PBS 对 GA 做线性拟合，整次跑分耗时为：

| PBS | 预测端到端耗时（秒） |
|---:|---:|
| 4 | 14.6 + 404.2 × GA |
| 2 | 29.8 + 213.4 × GA |
| 1 | 24.6 + 135.7 × GA |

三条拟合 R² 都大于 0.999。约 15–30 秒的截距代表整次跑分里不随 GA 等比例缩减的部分。512→2,048 靠砍微步扩张，同 PBS 下芯片翻倍快了 1.93–2.07×，最快 PBS4 点相对 512 维持 97–100% 效率。过 2K 后 GA 见底为 1，只能把 PBS 从 4 压到 2 和 1。同卡数下，PBS2 比 PBS4 慢 6–9%，PBS1 慢 33–35%；如果从 512 就锁死 PBS1，拉到 8,192 还有 89% 效率。这组交叉对照分出了小批量惩罚的大致量级，拓扑、网络与内核的各自份额原文没有单独拆解。

### 5. Optimization：怎么决定下一步优化什么？

Google 先拿矩阵算力、HBM 和 ICI 给各条路径算理想耗时下限，再做 profile。挑优化目标时盯两个条件：离自家下限最远，且真正占了端到端时长。下面五节分别砍算子冗余、搬运精度、暂存内存、重算与 tile，以及首步供数和编译。

### 6. Kernel optimization：少搬没用的行，少算被遮掉的块

- **GMM v2：** 老 ragged-dot 用统一行网格切 tile，跨专家边界的 tile 会对两边加载并计算，最后 mask 掉无效部分。新版从每个专家的首个有效行起步，只按有效行发 DMA 和 GEMM，端到端约 **+10%**。
- **Splash Attention：** 4,096 序列、前向 tile 为 2,048 时，因果对角块内约 **1/3** 的已访问 QK 落在 mask 上。把对角 tile 再拆成 **4×4** 子格并跳过全空子格，剩余访问里的浪费降到约 **11%**。这里 C4 是 EOS 拼接的单 segment，省略 segment ID 刚好省了向量计算；需要隔离文档的 packing 仍要保留 segment mask。
- **Ragged sort / unsort：** [原图 3](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image7_5.original.png) 用两片、四专家、六 token、Top-2 演示。两片各见六个 token，有效排序窗口分别是 **7 行 / 5 行**，装在九行缓冲里各自剩 **2 行 / 4 行 padding**。若用全长 permutation 会多搬约 EP 倍（对应本文大规模配置的 8× 或 16× 量级）；新核按运行时 expert offsets 只搬有效行。回程按 token ID 做加权局部求和，跨片汇总交给 ReduceScatter。Gather 和 Gather-Reduce 互为转置，反向直接对换角色复用。

### 7. FP8 quantization：31% 改善主要省在通信哪里？

[原图 4](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image8_6.original.png) 是 **512 芯片、PBS1、GA1、EP16、FSDP64** 上的逐项叠加试验，和主实验用不同 GBS。FP8 峰值 4,614 TFLOP/s 对 BF16 2,307 TFLOP/s；同形状下 FP8 载荷减半，启动开销和量化本身照旧。

| 叠加顺序 | 额外节省 | 相对上一配置 |
|---|---:|---:|
| FP8 dot 与 GMM | 0.205 s | 4.7% |
| 量化权重 AllGather | 0.762 s | 18.3% |
| 扁平化 FSDP 权重布局 | 0.059 s | 1.7% |
| 量化 token AllGather | 0.114 s | 3.4% |
| 固定反向 scale | 0.123 s | 3.8% |
| 反向通信前先量化 | 0.047 s | 1.5% |
| FP8 Splash Attention | 0.050 s | 1.6% |

步耗时从 **4.375 降到 3.015 s**，省约 31%；Google 将总节省拆成通信 68%、计算 19%、scale 与布局 13%。QWAG 顺带把专家权重梯度路径从 AllReduce 改成了 ReduceScatter，0.762 秒里包含算法路径与字节数两层收益。表中每行百分比都相对于上一配置计算，直接看差值更准确。

[原图 5](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/image4_7.original.png) 追了全链路精度：前向权重和 token 先在本地转 E4M3，分别沿 FSDP、EP 传输；ragged sort 保留 FP8，Up GMM 直接消费。SwiGLU 输出回到 BF16，Down GMM 在核内重做量化。反向 combine 梯度先转 E5M2 再 AllGather 和重排，权重梯度 ReduceScatter 保持 BF16。前向静态 per-tensor scale 把 ±224 映射到 ±448；反向固定 scale 按芯片规模校准，省掉了每步跨分片同步 absmax，运行期要关注分布漂移和裁剪。路由与门控 logits 保持 FP32，LM head 保持 BF16。[原表 3](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Table_3_updated.original.png) 还覆盖了 QK Splash、QKV/输出投影、Dense MLP、路由/共享专家和 MTP 的输入与传输格式。

### 8. Chunking strategy：保住所有 token，不为极端情况常驻一大块显存

沿序列拆成 N 块，每块依次走完 AllGather→Top-K→sort→GMM→unsort→ReduceScatter。临时缓冲只要一块的大小，还能把一块的通信藏进另一块的计算。组内 gather 到 T 个 token 时，均匀路由下每 rank 约占 **T × Top-K ÷ EP** 行；极端偏斜时一个 rank 可能收进近乎全部副本，需要 **EP 倍**空间（本文两种 EP 下是 8× 或 16×）。

Google 把容量定在中间，溢出时走兜底，全程不丢 token：[原表 4](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Table_4_updated.original.png) 的 **整步重跑** 丢弃溢出时的尝试状态，按最坏容量重算整步（按需编译），适合罕见溢出；**逐层切换** 依据路由 Top-K 计数，只把溢出的那一层切到预编译的分块 dropless 路径，适合溢出偏多但需要更大最坏缓冲的场景。

### 9. Tuning：用省下的显存换掉一部分反向重算

2K、PBS4 在全重算方案下已经用到约 **90% HBM**。到了 4K / 8K，自定义策略把多出的显存用来保住部分激活：decoder 层输入、MLA 低秩与完整 Q/K/V 投影、带 log-sum-exp 的 attention 输出与输出投影，以及 Top-K ID、排序索引和每 expert 行数。反向直接复用它们，换回重算时间。

大规模下 Up GMM 同步缩小 tile：前向 **512→256 行**，权重梯度 **1,024→512 行**。8K 评估时因序列已分片，Attention 块从 **512→256 token**。这些都是贴合当前张量形状的调参。

### 10. Warm-up：第一次为什么比稳态多等约 51 秒？

8K 初始首步约 **55 秒**，稳态约 **4 秒**。供数侧，TFDS 先按 host 分文件再做固定种子 shuffle，导致部分 host 多读了不需要的数据；数据分片从 **2,048 扩到 16,384**，对齐 8K 的逻辑 device 数。编译侧，训练和评估程序先预编译，各跑一次合成输入完成热身，不预读真实训练或评估数据。冷启动落在 MLPerf 正式计时窗之外，生产侧做容量预算时单列即可。

### 11. Summary：五条经验与一个没解决的瓶颈

五条经验很实在：权重与专家分片互补配对；量化先打真瓶颈；显存够就保大 PBS、用 GA 凑全局 batch；扩到 GA=1 后重做通信遮盖；dropless 路由靠低频兜底而不是常驻最坏显存。Part 1 把三个规模的单芯片吞吐拉高了 1.56–1.82×，留下 **EP ReduceScatter** 仍暴露在 8K 时间线上。后面 Part 2 的双微批和跨层排程，打的正是这条尾巴。

### 12. Reproduce it yourself / Acknowledgements：该从哪份代码开始？

复现 Part 1 从 [原文固定版本的 MaxText 配方](https://github.com/AI-Hypercomputer/maxtext/tree/32eb86f05e50557f844c18433c9bcf44a47cf8ce/benchmarks/deepseek3_671b_tpu7x) 挑 2K/4K/8K 配置；核对榜单走 [MLPerf v6.1 的 Google 提交](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/Google)。对比吞吐前先把配方、拓扑、验证门槛和计时区间对齐。原文文末向内核、模型、数据、系统及其他协作工程师致谢，完整名单见原文。
