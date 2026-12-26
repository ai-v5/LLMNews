---
layout: post
title: "950DT 上的百万 token KV 命中，为什么还是超时？"
date: 2026-11-28T05:29:00+08:00
last_modified_at: '2026-12-26'
summary: "拆解 GLM-5.3 HiSparse 的外部缓存恢复：256 MiB 分批把最大单次 GET 从 40.30 秒压到 1.39 秒，而整轮读取仍约 40 秒。三组试验分别回答了租约、传输和请求完成的问题。"
section: explainer
label: "推理系统解读"
tags: [昇腾, GLM, KV Cache, 长上下文, vLLM, 存储]
demo: false
sources:
  - title: "vLLM Ascend #23442：修复、硬件回归和 SDK 对照"
    url: "https://github.com/vllm-project/vllm-ascend/pull/23442"
  - title: "固定版本 84894c1：GET 拆批实现"
    url: "https://github.com/vllm-project/vllm-ascend/commit/84894c1de06566d3571b0ada71f6760f0fa33cdd"
  - title: "HiSparse 外部池接入 #21924"
    url: "https://github.com/vllm-project/vllm-ascend/pull/21924"
editorial_version: v2
---


外部 KV 命中只是第一步，数据还要拉回来。vLLM Ascend 在 950DT 上的一组测试就栽在这一步：GLM-5.3 复用接近 100 万 token 的历史前缀时，Device 端一次批量读取撞上了 MemCache 10 秒的读租约，请求直接返回 HTTP 500。11 月 27 日合入的 [#23442](https://github.com/vllm-project/vllm-ascend/pull/23442) 把这批读取拆成多次调用，压低的是最长单次操作的耗时。把租约放宽到 60 秒做 SDK 对照后能看得很清楚：拆不拆批，整轮读取都要 40 秒上下。

本文依据截至北京时间 **2026-11-28 05:29** 的公开 PR、固定提交与作者测试，不是独立上机复现。

## 1. 卡住的是读租约，不是命中判断

测试环境是单机 8 张 950DT、TP8、Prefill 和 Decode 同部署，走 HiSparse 路径（背景见 [#21924](https://github.com/vllm-project/vllm-ascend/pull/21924)）。GLM-5.3 从外部池恢复数据时有两条流：送往 Device 的 C8 Indexer 数据，和送往 Host 的 Source 数据。两者落点不同，测速得拆开看，单张表只代表其中一类读取。

MemCache 给这两类批量 GET 都设了读租约。此前 Host GET 已经按 256 MiB 的字节预算分批，Device GET 却漏了这条规则。前缀接近百万 token 时，单个 rank 把 8,183 个 Device key 塞进一次 GET 里，租约到期后直接失败，SDK 报错 `-3106`。只盯前缀命中率，容易把这样一个请求归到“缓存可用”，却看不到它在恢复中途失败。

[合入代码](https://github.com/vllm-project/vllm-ascend/commit/84894c1de06566d3571b0ada71f6760f0fa33cdd)把相同的字节预算用于这条已注册的 HiSparse 读取路径，并保留各批次 SDK 状态。组批按整 key 切分，遇到单个超预算的 key 会整块发出去。所以 **256 MiB 是通常的组批预算，不是对任何单次传输大小或延迟的绝对保证**。线上监控除了看批量上限，还得把最大单 key 盯住。

## 2. 三组试验，各答一个问题

| 证据 | 条件 | 能说明什么 |
| --- | --- | --- |
| 10 秒租约的 SDK 诊断 | 八个 rank；单批与拆批比较 | 单批读在八个 rank 均失败，拆批成功；直接验证这次租约问题 |
| 60 秒租约的 SDK 对照 | 8,183 个合成 key/rank；每个方案三轮，交替顺序 | 让原单批也能跑完，比较最长单次 GET 和整轮墙钟时间 |
| 模型级外部前缀重放 | W4A4C8 MXFP4、MTP3、Decode Graph；测试树还带独立的 Resident DMA 改动 | 验证特定 checkout 的请求完成和外部前缀恢复；没有提供客户端 TTFT 或并发容量曲线 |

作者的 [60 秒租约对照](https://github.com/vllm-project/vllm-ascend/pull/23442)中，一个 Device rank 完成 10.04 GiB 逻辑读取，Host 则是 50.55 GiB/rank，两组独立测试。整轮墙钟时间从第一个 rank 发出首个 GET 算到最后一个 rank 收完末次 GET。

| 目标 | 单批/分批预算 | 每 rank 调用数 | 整轮中位数 | 最大单次 GET |
| --- | ---: | ---: | ---: | ---: |
| Device | 单批 | 1 | 40.18 s | 40.30 s |
| Device | 256 MiB | 41 | 40.28 s | 1.39 s |
| Device | 512 MiB | 21 | 39.59 s | 2.51 s |
| Device | 1 GiB | 11 | 39.65 s | 4.74 s |
| Host | 单批 | 1 | 41.49 s | 41.84 s |
| Host | 256 MiB | 205 | 41.56 s | 0.52 s |

Device 用 256 MiB 分批后，最大单次调用约缩短 **29 倍**，整轮中位数反而多了 **0.10 秒**。更大的 512 MiB 批次在这组数据里只节约 0.69 秒整轮时间，却多用了 1.12 秒的最长单次调用预算。在这几轮没有竞争请求的受控测试里，选 256 MiB 买到的主要是租约余量。不能拿这几轮最大值保证生产 P99，也不能把 Host 和 Device 两张独立测得的墙钟时间直接相加。

模型级重放跑了三个输入长度：16,384、131,072 和 1,047,552 token，均无本地前缀命中。最大那条从外部恢复 1,047,424 token，本地算 128 token 的尾段，输出 1,024 token。三个长度点的重放均无本地前缀命中。这里有个代码细节：作者的模型测试树额外合了 [#23336 的 Resident DMA 改动](https://github.com/vllm-project/vllm-ascend/pull/23336)（该 PR 已关闭且未合入），但 [#23442 所在提交的 HiSparse backend](https://github.com/vllm-project/vllm-ascend/blob/84894c1de06566d3571b0ada71f6760f0fa33cdd/vllm_ascend/hisparse/backend.py#L198) 里本就另有显式 H2D 恢复逻辑。因此，不能从 #23336 未合入推断主线缺少 H2D，也不能把组合测试直接记为某个发布镜像已通过百万 token 验收。

## 3. 建模要分三块秒表

**第一块：单次操作的租约。** 设每个批次的显露时长为 `t_call`，服务关心的是各 rank、各批次的最慢调用能否在租约内完成。用 `调用总时长 / 调用次数` 代替最慢调用，会掩盖热 rank、拥塞和大 key。以 10 秒租约为例，1.39 秒是该受控测试中的样本最大值；在实际负载下，要按 size bucket 记录调用尾部、超时比例与重试流量。

第二块看整条前缀恢复的关键路径。把 Device Indexer、Host Source、后续搬运和等待各自记账，再按真实依赖求关键路径。对单个串行读取流，可以先估算 `数据量 / 有效带宽 + 批次数 × 固定开销`，但带宽项必须用同并发、同路径测得的口径。SDK 对照里记的是逻辑读负载，和独占链路流量、网络端口带宽分属不同层次。一个请求需要多个 rank 都到齐时，还得观察最慢 rank，而非所有 rank 的均值。

第三块看用户首 token（TTFT）。客户端感知的是排队、缓存查找与恢复、未缓存尾段 prefill，以及首 token 生成和传输串成的关键路径。就算每次 GET 都稳稳过了租约，整轮恢复仍可能慢过本地重算；如果恢复和计算能重叠，比的则是两边各自显露出来的时间。本文证据解决的是第一块，并为第二块提供了 SDK 样本，**尚未回答第三块的性能盈亏**。

## 4. 下一轮怎么测

| 要回答的问题 | 最少要对比什么 |
| --- | --- |
| 同一批次预算能否扛住并发？ | 固定镜像与模型，扫并发和长度；分别看 Host/Device 的 P99、最大 key、-3106 错误、重试与完成率 |
| 外部命中到底省不省时间？ | 同请求顺序比较冷 prefill、强制外部恢复和本地热命中；同一时钟记录客户端 TTFT、恢复墙钟、排队及本地重算 token |
| 失败后能否正确完成？ | 清掉本地缓存、保留外部池，记录各 rank 状态；检查失败、重试或回退后 token/logprob 与参考运行的一致性 |
| 哪条链路值得升级？ | 对齐 Host Source/H2D 与 Device Indexer 的时间线，测它们各自因重叠而隐藏的部分，再看哪段决定客户端尾延迟 |

如果只能再加一个指标，我会在“命中率”旁边补上 **外部命中且在首 token SLO 内正确完成的请求率**。同时把完全重算成功、外部恢复成功、外部恢复失败后回退这三类拆开记账——这样才知道下一步该压单次调用尾延迟、扩总读取带宽，还是对部分请求干脆直接重算。

延伸阅读：[昇腾 KV 命中后的正确性检查](/LLMNews/2026/11/26/ascend-kv-hit-correctness-gates/) · [GPU 接 SSD：大模型场景与规格估算](/LLMNews/2026/11/24/gpu-ssd-llm-storage-sizing/)。
