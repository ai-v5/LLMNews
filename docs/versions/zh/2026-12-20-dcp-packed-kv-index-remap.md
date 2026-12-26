---
title: "接近百万 token 的 KV，为什么改索引比搬张量划算？"
date: 2026-12-20T05:29:00+08:00
summary: "拆开 SGLang 昇腾 DCP 的地址翻译、分块 all-gather 和预取；看懂 216 ms 省在哪，又为什么不能当成首字加速。"
section: explainer
label: "推理系统与长上下文"
tags: [系统, 开源]
demo: false
sources:
  - title: "SGLang 合入记录与作者测量"
    url: "https://github.com/sgl-project/sglang/pull/52616"
  - title: "合入版本的布局与索引实现"
    url: "https://github.com/sgl-project/sglang/blob/32d8486197eada4442025dd763742e60ef16fae9/python/sglang/srt/layers/dcp/layout.py"
  - title: "补丁、退路和测试"
    url: "https://github.com/sgl-project/sglang/pull/52616/files"
layout: post
lang: zh-CN
version_of: /2026/12/20/dcp-packed-kv-index-remap/
permalink: /2026/12/20/dcp-packed-kv-index-remap/v1/
alternate: /en/2026/12/20/dcp-packed-kv-index-remap/v1/
---

截至北京时间 12 月 20 日 05:29。分析对象是 [SGLang #52616](https://github.com/sgl-project/sglang/pull/52616)，12 月 19 日 23:58 合入主线。数据是作者报告，本文复核实现并做算例，未独立跑硬件。

**结论：集体通信已经把 KV 送到了，不一定要把行再抄一遍。** 在符合条件的昇腾单请求 Extend 中，稀疏注意力可以让 Top-k 的 token 位置改指向 all-gather 缓冲里的物理行。这样省掉整段历史的本地重排，却没有省掉跨卡 gather，也没有改变选中的 token。部署上最值得先试的是「很长、已有大前缀、一次只扩一个请求」的路径，不是默认把它计入混合在线吞吐。

## 1. 以前搬整箱货，现在只改取货单

Extend 是接着已有前缀再计算一段新 token。DCP（Decode Context Parallel）把历史 KV 按位置分给各 rank；算这段 Extend 时，各卡仍需收集所需前缀。稀疏索引器的 Top-k 输出是**请求里的逻辑位置**，集合操作交出的却是**按传输方式排列的物理行**。原路线先把前缀恢复成 token 顺序，再按逻辑位置找；新路线反过来，保留 gather 布局，只把查询时要读的整数改成物理行。索引器做出的选择仍相同；逻辑索引供需要原始位置的复用路径使用。

![同一份前缀在两条路径中都跨卡收集；旧路径重排张量，新路径翻译索引]({{ '/assets/dcp-packed-kv-index-remap.svg' | relative_url }})

来走一个例子：两个 rank，每两个 token 交错一次，前缀长 7。rank 0 持有 `0,1,4,5`，rank 1 持有 `2,3,6`，以一行填充对齐。若一次 gather，物理行依次是 `[0,1,4,5 | 2,3,6,填充]`。逻辑 Top-k `[1,3,6,7,-1]` 存取时变成 `[1,5,6,8,-1]`：新 token 7 追加在传输缓冲第 8 行，不是第 7 行；`-1` 仍是哨兵，绝不能变成真实行。

如果同一示例把每 rank 的四行分成两块，缓冲变成 `[0,1 | 2,3 | 4,5 | 6,填充]`，同一 Top-k 就是 `[1,3,6,8,-1]`。例子恰好大部分顺序恢复，不代表分块就是排序。任意位置 p，先求块号 floor(p/B)，归属 rank 是块号 mod C，rank 内行号是 floor(块号/C) × B + p mod B。单次 gather 再加 rank × 每 rank 传输行数。多块按「块、rank、块内行」寻址，末块吸收余数。公式和补丁里独立逐位置参考测试一致；例子是说明机制，不是 benchmark。[合入代码](https://github.com/sgl-project/sglang/blob/32d8486197eada4442025dd763742e60ef16fae9/python/sglang/srt/layers/dcp/layout.py)

## 2. 可以省三笔，但不能把它们混在一起

- **本地显存搬运。** 若要把 S 字节的有效 KV 另抄一份，重排这一步至少有 S 字节读、S 字节写；新路径地址转换规模则取决于 query 数与 k，而不是每行 KV 宽度乘整个前缀。长历史、较短 Extend 更容易受益。别把 1.04 GiB 工作区直接乘层数当成已测流量：缓冲可复用，实际读写还涉及填充、分片和 kernel 行为。
- **暴露在关键路径上的等待。** 补丁提前发起首层读取，并让下一层前缀 gather 与本层工作重叠；分块让单个长集合操作不持续占住设备上的执行机会。总字节未因此减少，collective 次数反而增加；每块都有启动成本。HCCL 使用阻塞等待时不能照搬这条预取收益。
- **显存容量。** 原重排工作区不再需要，但两个交替使用的预取槽、临时区和通信开销也要算进去，代码在配置 KV 池前预留运行区。看上线容量要读取分配后可用的 KV token 数，而不是拿删除的缓冲大小直接当增量。

## 3. 216 ms 是什么，又不是什么

| 作者报告，GLM-5.2／A3／DCP16／972k | 该数字可以说明什么 |
|---|---|
| 每次前向约 216 ms 的 KV 重排被移除 | 单个阶段消失；没有同口径首字或整次前向加速百分比 |
| 每 rank 约 1.04 GiB 的重排工作区不再需要 | 旧缓冲消失；不是净增 1.04 GiB 可用 KV |
| KV 池写入延迟 5.4→0.005 ms | 写入指标，不是跨卡 gather 或首字 |
| 峰值 49.90 GiB；约 51.7 GiB 上限 | 该配置的峰值和上限；差值约 1.8 GiB，不代表可再配这么多缓存 |

PR 包含布局、哨兵、回退、分块完成和显存预留测试。它们证明了测试覆盖，不等于线上质量已独立复验。短前缀、多请求 batch、需要额外裁剪的 Extend、FP8 KV 不应外推；CUDA 路径不变。尤其不要因为一条 972k 请求很长，就把省下的局部耗时当作其他用户排队时间的降幅。

## 4. 怎么决定值不值得默认打开

先固定模型、DCP、数据类型、前缀命中和请求到达时间，跑旧路径；再用独立对照依次加地址翻译、预取、分块，比本地重排时间、暴露通信等待、峰值内存和实际 KV 池。测数值时从同一逻辑 Top-k 出发，对照读取的 KV、首步 logits、裁剪和尾部填充。最后把短请求与有历史的长请求混跑，统计走新路径的比例以及同时满足首字和逐 token SLO 的正确完成请求数。**只有最后一组回答服务该不该改默认**。如果吞吐提升只见于并发 1，按长请求路径使用，不要预先减配互联。
