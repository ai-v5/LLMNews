---
layout: post
title: "950DT 上的百万 token KV 命中，为什么还是超时？"
date: 2026-11-28T05:29:00+08:00
last_modified_at: "2026-12-22"
summary: "GLM-5.3 HiSparse 外部缓存恢复中，256 MiB 分批把最长单次 GET 从 40.30 秒压到 1.39 秒，整轮读取仍约 40 秒。通过 #23442 的三组测试，分清租约、传输和请求完成三件事。"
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
---

外部 KV 命中只是第一步，数据还要拉回来。vLLM Ascend 在 950DT 上的一组测试就栽在这一步：GLM-5.3 复用接近 100 万 token 的历史前缀时，Device 端一次批量读取撞上了 MemCache 10 秒的读租约，请求直接返回 HTTP 500。11 月 27 日合入的 [#23442](https://github.com/vllm-project/vllm-ascend/pull/23442) 把这批读取拆成多次调用，压低的是最长单次操作的耗时。把租约放宽到 60 秒做 SDK 对照后能看得很清楚：拆不拆批，整轮读取都要 40 秒上下。

## 1. 卡住的是读租约，不是命中判断

测试环境是单机 8 张 950DT、TP8、Prefill 和 Decode 同部署，走 HiSparse 路径（背景见 [#21924](https://github.com/vllm-project/vllm-ascend/pull/21924)）。GLM-5.3 从外部池恢复数据时有两条流：送往 Device 的 C8 Indexer 数据，和送往 Host 的 Source 数据。两者落点不同，测速得拆开看，单张表只代表其中一类读取。

MemCache 给这两类批量 GET 都设了读租约。此前 Host GET 已经按 256 MiB 的字节预算分批，Device GET 却漏了这条规则。前缀接近百万 token 时，单个 rank 把 8,183 个 Device key 塞进一次 GET 里，租约到期后直接失败，SDK 报错 `-3106`。如果线上只盯前缀命中率，这类请求在报表里看着像“缓存命中”，实际死在了恢复半路。

[合入的提交](https://github.com/vllm-project/vllm-ascend/commit/84894c1de06566d3571b0ada71f6760f0fa33cdd)把同样的 256 MiB 预算补到了这条已注册的 HiSparse 读取路径上，并保留各批次的 SDK 返回状态。组批按整 key 切分，遇到单个超预算的 key 会整块发出去。换句话说，256 MiB 管的是常规批量，管不住单个超大 key 的传输体积和耗时。线上监控除了看批量上限，还得把最大单 key 盯住。

## 2. 三组试验，各答一个问题

| 试验 | 条件 | 回答了什么 |
| --- | --- | --- |
| 10 秒租约 SDK 诊断 | 8 个 rank；对比单批与拆批 | 单批读在 8 个 rank 全部失败，拆批全部成功，坐实了读租约超时 |
| 60 秒租约 SDK 对照 | 8,183 个合成 key/rank；每方案 3 轮，交替执行 | 让原单批也能跑完，对比最长单次 GET 和整轮墙钟时间 |
| 模型级外部前缀重放 | W4A4C8 MXFP4、MTP3、Decode Graph；测试树叠加了独立的 Resident DMA 改动 | 验证这棵测试树上的外部前缀恢复与请求完成；客户端 TTFT 和并发容量曲线待补测 |

在作者的 [60 秒租约对照](https://github.com/vllm-project/vllm-ascend/pull/23442)里，Device 和 Host 分两组独立跑：Device 单个 rank 读取 10.04 GiB 逻辑数据，Host 是 50.55 GiB/rank。整轮墙钟时间从第一个 rank 发出首个 GET 算到最后一个 rank 收完末次 GET。

| 目标 | 分批策略 | 每 rank 调用数 | 整轮中位数 | 最大单次 GET |
| --- | ---: | ---: | ---: | ---: |
| Device | 单批 | 1 | 40.18 s | 40.30 s |
| Device | 256 MiB | 41 | 40.28 s | 1.39 s |
| Device | 512 MiB | 21 | 39.59 s | 2.51 s |
| Device | 1 GiB | 11 | 39.65 s | 4.74 s |
| Host | 单批 | 1 | 41.49 s | 41.84 s |
| Host | 256 MiB | 205 | 41.56 s | 0.52 s |

Device 切成 256 MiB 后，最长单次 GET 缩短了约 29 倍（40.30 秒降到 1.39 秒），整轮中位数反而多了 0.10 秒（40.28 秒对 40.18 秒）。相比 256 MiB，把预算放宽到 512 MiB，整轮只快了 0.69 秒，最长单次调用却多占了 1.12 秒。在这几轮没有竞争请求的受控测试里，选 256 MiB 买到的主要是租约余量。1.39 秒只是样本最大值，线上 P99 还要靠并发压测去量；Host 和 Device 这两组墙钟时间是分开测的，算整轮恢复耗时得看两者的依赖和重叠关系。

模型级重放跑了三个输入长度：16,384、131,072 和 1,047,552 token，均无本地前缀命中。最大那条从外部恢复 1,047,424 token，本地算 128 token 的尾段，输出 1,024 token。这里有个代码细节：作者的模型测试树额外合了 [#23336 的 Resident DMA 改动](https://github.com/vllm-project/vllm-ascend/pull/23336)（该 PR 已关闭且未合入），但 [#23442 所在提交的 HiSparse backend](https://github.com/vllm-project/vllm-ascend/blob/84894c1de06566d3571b0ada71f6760f0fa33cdd/vllm_ascend/hisparse/backend.py#L198) 里本就另有显式 H2D 恢复逻辑。主线的 H2D 能力要看 backend 代码本身；这组百万 token 重放验证的是叠加了 #23336 的那棵测试树，发布镜像要按实际发版的代码重新验。

## 3. 建模要分三块秒表

第一块看单次调用租约。记单批次的显露耗时为 `t_call`，线上要盯的是所有 rank、所有批次里最慢那次能不能赶在租约到期前回来。用 `调用总时长 / 调用次数` 均值一算，热 rank、拥塞和大 key 都会被抹平。面对 10 秒租约，受控样本最大值是 1.39 秒；到了真实流量里，建议按 size bucket 分别记录调用尾延迟、超时比例和重试流量。

第二块看整条前缀恢复的关键路径。把 Device Indexer、Host Source、后续搬运和等待各自记账，再按真实依赖求关键路径。单条串行读取流可以先按 `数据量 / 有效带宽 + 批次数 × 固定开销` 估个底，但带宽必须取同并发、同路径测出的值。SDK 对照里记的是逻辑读负载，和独占链路流量、网络端口带宽分属不同层次。请求要等所有 rank 到齐时，决定总耗时的也是最慢的那个 rank。

第三块看用户首 token（TTFT）。客户端感知的是排队、缓存查找与恢复、未缓存尾段 prefill，以及首 token 生成和传输串成的关键路径。就算每次 GET 都稳稳过了租约，整轮恢复仍可能慢过本地重算；如果恢复和计算能重叠，比的则是两边各自显露出来的时间。#23442 的测试已经把第一块收住了，也给第二块提供了 SDK 样本；第三块到底省不省时间，还得等端到端数据。

## 4. 下一轮怎么测

| 要验证的问题 | 最少要对比什么 |
| --- | --- |
| 同一分批预算能不能扛住并发？ | 固定镜像和模型，扫并发与长度；分开统计 Host/Device 的 P99、最大单 key、`-3106` 错误、重试和完成率 |
| 外部命中到底省不省时间？ | 按同一请求序列对比冷 prefill、强制外部恢复和本地热命中；用同一时钟记录客户端 TTFT、恢复墙钟、排队和本地重算 token |
| 失败后能不能正确完成？ | 清空本地缓存、保留外部池，记下各 rank 状态；核对失败、重试或回退后的 token/logprob 是否与参考运行一致 |
| 该优先升级哪条链路？ | 对齐 Host Source/H2D 和 Device Indexer 的时间线，量出各自被重叠藏掉的部分，再看谁卡住了客户端尾延迟 |

如果只能再加一个指标，我会在“命中率”旁边补上 **外部命中且在首 token SLO 内正确完成的请求率**。同时把完全重算成功、外部恢复成功、外部恢复失败后回退这三类拆开记账——这样才知道下一步该压单次调用尾延迟、扩总读取带宽，还是对部分请求干脆直接重算。

延伸阅读：[昇腾 KV 命中后的正确性检查](/LLMNews/2026/11/26/ascend-kv-hit-correctness-gates/) · [GPU 接 SSD：大模型场景与规格估算](/LLMNews/2026/11/24/gpu-ssd-llm-storage-sizing/)。
