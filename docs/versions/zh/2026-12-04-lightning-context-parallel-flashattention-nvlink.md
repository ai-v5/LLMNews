---
title: "长上下文怎么边搬边算？Lightning CP 把 NVLink 搬运塞进 FlashAttention"
date: 2026-12-04T05:34:00+08:00
summary: "从 Ulysses、KV All-Gather 到 Pass-Q，拆开一层注意力的通信路径，读懂 8 张 B200 的 1.39 倍来自哪里。"
section: explainer
label: "系统解读"
tags: ["上下文并行", "FlashAttention", "NVLink"]
demo: false
sources:
  - title: "Lightning Context Parallel v1"
    url: "https://arxiv.org/html/2612.04363v1"
  - title: "arXiv 12 月 3 日公开列表"
    url: "https://arxiv.org/list/cs.DC/recent"
  - title: "Lightning CP 项目页"
    url: "https://a-r-r-o-w.github.io/lightning-context-parallel/"
layout: post
lang: zh-CN
version_of: /2026/12/04/lightning-context-parallel-flashattention-nvlink/
permalink: /2026/12/04/lightning-context-parallel-flashattention-nvlink/v1/
alternate: /en/2026/12/04/lightning-context-parallel-flashattention-nvlink/v1/
---

**资料截止：北京时间 2026 年 12 月 4 日 05:30。** [论文 v1](https://arxiv.org/html/2612.04363v1) 于 12 月 2 日 18:59:56 UTC 投稿，列在 [arXiv 12 月 3 日公开列表](https://arxiv.org/list/cs.DC/recent)。下文数字是作者在 B200 上的报告，不是本站复测。

长上下文切到多张卡上，每张卡可以只存一段序列。但一条查询 Q 经常要看其他卡存的键 K 和值 V。问题从“单卡装不装得下”变成“下一块什么时候送到、到了能不能马上算”。Lightning CP 调整的是这个交接：让计算线程不必等整轮通信做完才开工。

## 先定搬什么，再定什么时候搬

| 方法 | 哪些东西跨卡 | 每张卡算什么 |
| --- | --- | --- |
| Ulysses | 先交换 Q/K/V，把各卡的 token 按注意力头重排；完成的 O 再发回 | 自己负责的头，覆盖这些头所需的序列 |
| KV All-Gather | Q 和输出留在本地，按块把 K/V 发给所有需要的卡 | 本地 Q 看完整的 K/V |
| Pass-Q | 已有 K/V 不动，小块新 Q 发出去；各卡回传局部 O 和 LSE | 所有收到的 Q 看本卡的 K/V，再把结果交回 Q 的所有者 |
| Ulysses × Pass-Q | 组内把 KV 按头切，组间传相应的 Q；新 K/V 要送到组内对应位置 | 对一部分头、一个组的 KV 做局部注意力，再合并各组贡献 |

这里的 O 是注意力输出，LSE 是归一化所用指数和的对数。论文还实现 Ulysses × KV All-Gather：组内重排 Q，从其他组接收对应头的 KV，每个输出块已看过全部所需 KV，无需再次合并 softmax。

**同一套融合机制不代表同一种通信量。** 论文表 1 的 8 卡 BF16 视频流式形状，每步 3,600 个新 Q、43,200 个 KV：每卡接收量 KV All-Gather 774 MB、Pass-Q 65 MB，差约 11.9 倍。换成双向 32,760 token 形状，Pass-Q 反而接收 592 MB，Ulysses 只需 147 MB。选择要看新查询与历史 KV 的比例、注意力头布局以及回传输出的代价。

## Pass-Q 一次怎么走：跨卡传 Q，最后合并概率质量

![Pass-Q 数据流：Q 发往 KV 持有卡，局部 O 和 LSE 发回原卡，原卡做加权合并]({{ '/assets/lightning-cp-pass-q.svg' | relative_url }})

1. **发块。** 通信 warp 从共享任务计数器领取待发送的瓦片，通过 NVLink 写到对端的对称显存。数据到位后发布标志；接收端看到标志才取该块。
2. **边收边算。** attention warp 用已经就绪的块与本卡 KV 计算。长 KV 留在原处，不用为了每批少量 Q 复制一遍。
3. **回写。** 各卡没有看到同一个完整的 softmax 分母，只能回写本地归一化的部分 O 和它的 LSE。回写进入 Q 所有者的预留槽。
4. **合并。** 如果 GPU 0 和 1 的局部 LSE 分别是 L₀ 和 L₁，令 m = max(L₀, L₁)，wⱼ = exp(Lⱼ − m)。输出为 (w₀O₀ + w₁O₁) / (w₀ + w₁)。例如两片的指数权重和分别是 3 和 1，最终是 ¾O₀ + ¼O₁，而非算术平均。这里是数学等价；浮点运算的顺序改变，不等于逐 bit 相同。

实现上有两个容易忽略的条件。第一，不能让正在占用 SM 的线程块等一个还未被调度的固定发送者。论文让已运行的通信 warp 动态抢取块。第二，各卡可以不同步结束，相邻调用使用两套缓冲交替，重用前通过下一轮来自对端的数据确认上一轮已完成。KV All-Gather 的有界缓冲另有槽位释放和按头次序要求。**把通信写进 kernel 只是第一步，证明数据会到、槽位能安全回收才是另一半。** 见 [论文 §4.5–4.6](https://arxiv.org/html/2612.04363v1#S4)。

## 这 1.39 倍该放在哪张表？

| 口径 | 论文报告 |
| --- | --- |
| Kernel：所有测试形状，对每个形状选最快对照，再取几何平均 | 2 / 4 / 8 张 B200：1.12× / 1.23× / 1.39× |
| 8 卡 kernel：双向 / 流式 / 因果 prefill / 分块 prefill | 1.25× / 1.58× / 1.20× / 1.50× |
| LLM prefill：Transformer 前向延迟 | 下降 4%–17% |

对照集合是论文选取的 13 个开源 CP 库，不是一个固定 NCCL 实现；计时前作者对单卡注意力做数值检查。Table 1 的 570 GB/s 是测得的 SM 向对端写入峰值。用接收字节量除以它得到链路时间参考，并非融合后端到端延迟。一个简单算例：如果注意力 kernel 占模型前向的 35%，局部加速 1.39×，其他部分不变，整体约快 1 / (0.65 + 0.35/1.39) = 1.109×，延迟少约 9.8%。这个数字是示意，不是论文的新数据。

## 对系统选型有什么用？

我会把这篇论文用在 **单 NVLink 域内、带长缓存的分块 prefill** 验证上。先记录新 Q 数、历史 KV 长度和逐卡链路流量，按相同形状分别跑 Ulysses、KV All-Gather、Pass-Q。然后关掉融合、保留同一数据布局，分开测减少复制与瓦片级重叠的贡献。除平均耗时之外，记录最慢卡、队列、P99 TTFT，以及和 TP/EP同时运行时的链路占用。

不要把论文的单域结果直接乘到多机 RoCE 上。跨机对称显存访问、传输粒度、同步语义、路由拥塞和重叠空间都变了；反向的梯度通信也不同。现在能下的结论是：**当注意力分块已经足够细，把通信、布局和计算放到同一个瓦片流水里，有机会收回整轮同步和搬运的时间。** 还不能据此给跨节点、训练 MFU 或真实服务吞吐定值。
