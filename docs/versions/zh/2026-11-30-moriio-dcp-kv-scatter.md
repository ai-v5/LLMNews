---
layout: post
title: "一页 KV 怎么写到多张卡：MoRIIO 的 P/D 异构 DCP 数据流"
date: 2026-11-30T05:36:00+08:00
last_modified_at: "2026-11-30"
summary: "从八个 token 的页算起，拆开 rank、槽位、物理写入与 KDA 状态路径；再解读 MI355X 实测里容量、完成率和单用户 TPOT 为何方向不同。"
section: explainer
label: "推理系统解读"
tags: [vLLM, MoRIIO, KV Cache, DCP, P/D 分离, MI355X]
demo: false
sources:
  - title: "vLLM #64722：MoRIIO 非 DCP Prefill 写入 DCP Decode"
    url: "https://github.com/vllm-project/vllm/pull/64722"
  - title: "vLLM 主线合入提交：实现、文档及测试"
    url: "https://github.com/vllm-project/vllm/commit/6d779a4ff1f8d1e5dd4c7990bb8c314f40b9cba5"
lang: zh-CN
version_of: /2026/11/30/moriio-dcp-kv-scatter/
permalink: /2026/11/30/moriio-dcp-kv-scatter/v1/
alternate: /en/2026/11/30/moriio-dcp-kv-scatter/v1/
---

**不让 Prefill 开 DCP，也能将同一页 KV 直接写到 Decode 的不同卡。** 但传输端不能再看到「源页 0」就写「目的页 0」：当 Decode 按上下文分片时，一个源页可能落到多张卡，同一目的页也可能接收多个源页的片段。

北京时间 11 月 29 日 22:02，[vLLM #64722](https://github.com/vllm-project/vllm/pull/64722) 合入，给 MoRIIO 的 WRITE 模式补上这条路径。它支持满足条件的 MLA 缓存布局，以及相应的 MLA＋线性注意力混合模型。截至北京时间 11 月 30 日 05:36。以下硬件数据均为 PR 作者实测，不是独立复测。

![一页八个 token 按 DCP2 和交错粒度 2 拆分至两个目标 rank；每 rank 内压紧槽位，KDA 状态走独立 TP 路径]({{ '/assets/moriio-dcp-page-scatter.svg' | relative_url }})

[打开原图]({{ '/assets/moriio-dcp-page-scatter.svg' | relative_url }})。这是 MLA 支持子块写入时的最小算例，不是实测的 DCP4、64-token 块。

## 1. 先算归属 rank，再算它的本地位置

DCP（Decode Context Parallel）在这个路径把可分片的历史 KV 按 token 位置放到同一 TP 组内的多个 rank，不额外增加一组物理 GPU。设全局序列位置为 `t`，交错粒度为 `I` 个 token、Decode DCP 度为 `N`：

- 目的 rank：`floor(t/I) mod N`。
- rank 本地 token 位置：`floor(t/(I×N))×I + (t mod I)`。
- 将本地 token 位置除以 Decode 本地块长得到逻辑块号和块内槽，再用此请求的块表解到实际物理页。不能把逻辑块号当远端内存页号。

例如 `I=2,N=2`，Prefill 源页含 t=0…7：rank 0 得到 `[0,1,4,5]`，rank 1 得到 `[2,3,6,7]`，各自写本地槽 0…3。Prefill 以实际地址构建可传输区间，相邻且可合并的范围可以批量提交；跨 rank 或不连续地址不能仅凭 token 序号合并。块长必须可被 I 整除。若布局要求整块传输，例如某些稀疏 indexer 缓存，此非对称路径还要求 I 等于块长；部分投机＋ROCm MLA attention 组合要求 I=1，两类约束不能同时满足时不得硬套。两端 DCP 和其他布局一致的旧路径仍可走原有 rank 对 rank，异构支持并不自动扩展到其他 READ 组合或一般 MHA。

## 2. 为什么 KDA 状态不跟 KV 一起按位置拆

MLA 历史 KV 可把位置归属做成分片表。KDA 的递归状态则是本 TP 头分片对**已处理前缀**的状态，不是一组可按 token 轮转的历史页。混合模型走两条数据路：MLA 按 `(DCP rank, 本地槽)` 分发，KDA 每个 Decode rank 接收它的 TP 状态切片。新实现按层检查分片布局，不能只看模型名或「主干用 MLA」就放行；草稿层和索引缓存也要匹配。拒绝的布局应在握手暴露，并走请求失败处理，而不是默默读错地址。

这也解释了作者的另一个 MI355X 混合 Kimi-Linear 例子：TP2→同两张卡 TP2+DCP2，KV 容量 **4.83M→7.44M**，约 **1.54×** 而非 2×。若同一显存预算里，每请求的可分片字节为 A、不可沿 DCP 分片的字节为 B，忽略块对齐和其他变化，容量倍率约 `(A+B)/(A/N+B)`。不能反过来用单个倍率精确反推 KDA 物理大小。

## 3. 75% 较少的写入，并不等于 Decode 快了 75%

PR 的 DeepSeek-R1 测试在一台 8×MI355X 上，前后各四张卡，xGMI、BF16 KV、块长 64。固定 Prefill TP4，比较 Decode TP4 与 TP4+DCP4。后者每个新 1,000-token prompt 的 connector 写入量 **287,834,112→71,958,528 B**：原本的每 rank 重复写变成每 DCP 组每 token 写一次。它不是整机通信总量；不能计作同样幅度的 decode attention 读取或耗时下降。DCP 仍要合并不同 rank 上的注意力部分结果。

| 同一负载，Decode TP4 对比 TP4+DCP4，后者 I=64 | TP4 | TP4+DCP4 |
|---|---:|---:|
| 报告 KV 池 token 容量 | 1,447,424 | 5,664,512 |
| 完成请求（共 640） | 426 | 640 |
| 成功请求计入的输出 tok/s/GPU（总计八卡） | 247.9 | 295.6 |
| P99 TTFT | 78.27 s | 11.67 s |
| P50 TPOT | 63.3 ms | 92.9 ms |
| 抢占计数 | 128 | 0 |

流量是随机 8K 输入／4K 输出，2 请求/秒、并发上限 256。旧布局的 214 个请求因预留 Decode 块超 60 秒而失败；合入方案使这个容量瓶颈消失，**多完成请求，吞吐上升，但已服务请求的单用户输出节奏更慢**。比较同时改变了活跃请求与每步形状，不能把 29.6 ms 的 TPOT 差值全部分给 DCP 归约。两者用相同物理 GPU 数，且不是跨机 RDMA 证据。

## 4. 实际部署怎么验

1. **验布局，再验性能。** 用 token ID 可见的 KV 哨兵，逐层核对 rank、逻辑块到物理块和尾块边界；覆盖子块粒度、整块 indexer、已命中前缀跳写和 KDA 状态。从接收侧验证错误布局被拒绝、后续合法请求不受影响。
2. **固定实际活跃量看每步，再扫到达率看容量。** 第一轮让同一组解码序列以近似并发和上下文跑，计 attention shard、partial merge、P→D 写、同步等待。第二轮按等 HBM 预算扫到达率，分别报告完成率、抢占、TPOT、goodput 和传输请求数。高峰能接更多与低负载更快，是两道验收题。
3. **跨机重测。** 小交错会造成更多写段；连续地址、传输合并与 NIC 路径决定其是否抵消节省的 payload。单机 I=1 和 I=64 表现接近，不足以选定跨机最佳 I。

如果主要痛点是**长上下文等不到 Decode 块**，这条路径值得优先验证。如果用户侧 SLA 主要卡在 token 间隔，先做等活跃请求对照，别用过载场景的每卡吞吐代替单用户速度。
