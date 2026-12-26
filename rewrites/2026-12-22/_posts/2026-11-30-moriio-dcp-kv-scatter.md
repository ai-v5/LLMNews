---
layout: post
title: "把一页 KV 拆写到多张卡：MoRIIO 的 P/D 异构 DCP 数据流"
date: 2026-11-30T05:36:00+08:00
last_modified_at: "2026-12-22"
summary: "从 8-token 页算起，拆开 rank 归属、本地槽位、物理写入与 KDA 状态两条路径，并解读 MI355X 测试里容量、完成率和单用户 TPOT 为何走势相反。"
section: explainer
label: "推理系统解读"
tags: [vLLM, MoRIIO, KV Cache, DCP, P/D 分离, MI355X]
demo: false
sources:
  - title: "vLLM #64722：MoRIIO 非 DCP Prefill 写入 DCP Decode"
    url: "https://github.com/vllm-project/vllm/pull/64722"
  - title: "vLLM 主线合入提交：实现、文档及测试"
    url: "https://github.com/vllm-project/vllm/commit/6d779a4ff1f8d1e5dd4c7990bb8c314f40b9cba5"
---

Prefill 就算不开 DCP，现在也能把同一页 KV 直接写到多张 Decode 卡上。前提是传输层放弃「源页 0 对目的页 0」的整页拷贝假设：Decode 按上下文分片后，一个源页会拆落到多张卡，一个目的页也会拼收多个源页的片段。

北京时间 11 月 29 日 22:02，[vLLM #64722](https://github.com/vllm-project/vllm/pull/64722) 合入主线，为 MoRIIO 的 WRITE 模式补上了这条路径，覆盖符合条件的 MLA 缓存布局以及对应的 MLA＋线性注意力混合模型。下文硬件数据取自 PR 作者的实测。

![一页八个 token 按 DCP2 和交错粒度 2 拆分至两个目标 rank；每 rank 内压紧槽位，KDA 状态走独立 TP 路径]({{ '/assets/moriio-dcp-page-scatter.svg' | relative_url }})

[打开原图]({{ '/assets/moriio-dcp-page-scatter.svg' | relative_url }})。图示是 MLA 支持子块写入时的最小算例，后文实测配置用的是 DCP4 和 64-token 块。

## 1. 先算归属 rank，再算本地槽位

DCP（Decode Context Parallel）把可分片的历史 KV 按 token 位置分摊到同一个 TP 组内的多张卡上，复用现有物理 GPU，无需额外加卡。设全局序列位置为 `t`，交错粒度为 `I` 个 token，Decode 的 DCP 度为 `N`：

- 目标 rank：`floor(t/I) mod N`。
- rank 本地 token 位置：`floor(t/(I×N))×I + (t mod I)`。
- 本地 token 位置除以 Decode 本地块长，得到逻辑块号和块内槽位；再经该请求的块表查出远端物理页号。物理页号只能靠块表解析出来，逻辑块号只用于索引块表。

拿 `I=2,N=2` 举例，Prefill 源页含 `t=0…7`：rank 0 拿到 `[0,1,4,5]`，rank 1 拿到 `[2,3,6,7]`，两边各自写本地槽 `0…3`。Prefill 端按真实内存地址构造可传输区间，把同一目标 rank 且地址连续的区间合并提交；只凭 token 序号相邻还不够，跨 rank 或物理不连续时仍得拆开。

这套映射还有几条硬约束：

- 块长必须能被 `I` 整除。
- 要求整块传输的布局（比如某些稀疏 indexer 缓存），在这条非对称路径上还要求 `I` 等于块长。
- 部分投机解码＋ROCm MLA attention 组合要求 `I=1`。两类约束撞车时，该配置直接不可用。

两端都开 DCP 或其他布局一致的旧路径，继续按原来的 rank 对 rank 方式传输。这套新增的非对称路径覆盖 WRITE 模式和符合条件的 MLA 及混合布局；其他 READ 组合和通用 MHA 要各自适配。

## 2. KDA 状态为什么单独走一条路

MLA 的历史 KV 按位置切片就行，KDA 的递归状态则不然——它汇总的是本 TP 头分片上已处理前缀的状态，没法按 token 位置轮转到不同页。混合模型因此走两条数据路：MLA 按 `(DCP rank, 本地槽)` 分发，KDA 给每个 Decode rank 发各自对应的 TP 状态切片。

新实现按层核对分片布局，草稿层和索引缓存一并纳入检查，避免仅凭模型名或「主干是 MLA」误放行。遇到不匹配的布局，握手阶段就该直接拒收并走请求失败处理，免得静默读错地址。

这也解释了 PR 作者给的另一组 MI355X 数据。在混合架构的 Kimi-Linear 上，把同样的两张卡从 TP2 切成 TP2+DCP2，KV 容量从 4.83M 涨到 7.44M，倍率约 1.54×，离理想 2× 差一截。原因就在切不开的那部分状态：固定显存预算下，假设每请求可沿 DCP 分片的是 `A` 字节、切不开的是 `B` 字节，忽略块对齐和其他变动，容量倍率大约是 `(A+B)/(A/N+B)`。`B` 占比越高，DCP 挤出来的容量就越少。反过来说，单凭 1.54× 这一个倍率，也解不出 KDA 状态的精确物理大小。

## 3. 写入少 75%，Decode 并没有快 75%

PR 里的 DeepSeek-R1 测试跑在一台 8×MI355X 单机上：4 卡 Prefill，4 卡 Decode，xGMI 互联，BF16 KV，块长 64。固定 Prefill 为 TP4，对比 Decode TP4 和 TP4+DCP4。切到 DCP4 后，每个新 1,000-token prompt 的 connector 写入量从 287,834,112 B 降到 71,958,528 B，刚好少了 75%。原本每个 rank 各写一份的重复流量，变成了每个 DCP 组每 token 只写一次。但这个数只覆盖 P→D connector 写入字节；Decode 阶段仍要跨 rank 合并部分注意力结果，attention 读取量和算子耗时取决于另一套开销。

| 同一负载下 Decode TP4 对比 TP4+DCP4（后者 I=64） | TP4 | TP4+DCP4 |
|---|---:|---:|
| 报告 KV 池 token 容量 | 1,447,424 | 5,664,512 |
| 完成请求（共 640） | 426 | 640 |
| 成功请求计入的输出 tok/s/GPU（总计八卡） | 247.9 | 295.6 |
| P99 TTFT | 78.27 s | 11.67 s |
| P50 TPOT | 63.3 ms | 92.9 ms |
| 抢占计数 | 128 | 0 |

流量模型是随机 8K 输入／4K 输出，2 请求/秒，并发上限 256。TP4 下有 214 个请求因为预留 Decode 块超时 60 秒而失败；换成 TP4+DCP4 后，抢占清零，640 个请求全部跑完，P99 TTFT 从 78.27 s 压到 11.67 s，八卡折算的输出吞吐从 247.9 升到 295.6 tok/s/GPU。代价落在单用户节奏上：P50 TPOT 从 63.3 ms 拉长到 92.9 ms，慢了 29.6 ms。

两组实验同时变了活跃请求数和每步批形状，因此 29.6 ms 的 TPOT 差值里混着并发变化和 DCP 归约两项因素。两边也都是同一台单机上的 8 张物理 GPU（xGMI），跨机 RDMA 场景需要另测。

## 4. 部署前建议按这三步验

1. **先验布局，再验性能。** 用能透出 token ID 的 KV 哨兵，逐层核对 rank 归属、逻辑块到物理块的映射和尾块边界。子块粒度、整块 indexer、前缀命中跳写和 KDA 状态都要覆盖。接收侧还要测一次非法布局拒绝：确保错误布局会被拦下来，且后面的合法请求不受牵连。
2. **拆开两轮测：先锁活跃量看单步，再扫到达率看容量。** 第一轮用同一组解码序列，保持相近的并发和上下文长度，拆解 attention shard、partial merge、P→D 写入和同步等待耗时。第二轮在等 HBM 预算下扫到达率，同时报出完成率、抢占、TPOT、goodput 和传输请求数。高峰能接住多少请求、低负载单步有多快，是两道不同的验收题。
3. **跨机重新扫一遍 `I`。** 交错粒度越小，写入被切得越碎、传输段数越多。地址连续性、区间合并和 NIC 路径决定了这些额外开销会不会吃掉省下的字节。单机上 `I=1` 和 `I=64` 表现接近，换到跨机环境时仍需实测来选最优 `I`。

如果你的主要瓶颈是长上下文请求排队等不到 Decode 块，我会优先验这条路径；如果线上 SLA 卡得最紧的是 token 间隔，先跑等活跃请求的对照实验，别拿过载场景的每卡吞吐去代表单用户速度。
