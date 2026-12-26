---
title: "Prefill 命中了缓存，为什么 Decode 还要收一遍 KV？"
date: 2026-12-03T05:35:00+08:00
summary: "拆解 vLLM-Ascend 的 Mooncake V2 逐层 Push：两边的缓存各省什么、数据写到哪，以及 86.3% 到底省在了哪里。"
last_modified_at: "2026-12-22"
section: explainer
label: "推理系统"
tags: [vLLM, Mooncake, HiSparse, KV Cache]
demo: false
sources:
  - title: "Mooncake V2 逐层 Push：PR 与测试报告"
    url: "https://github.com/vllm-project/vllm-ascend/pull/23495"
  - title: "合入版本的代码"
    url: "https://github.com/vllm-project/vllm-ascend/commit/438c1fe1ea00cb6279a522340149aa265c12ce55"
  - title: "合入版本的 HiSparse 指南"
    url: "https://github.com/vllm-project/vllm-ascend/blob/438c1fe1ea00cb6279a522340149aa265c12ce55/docs/source/user_guide/feature_guide/hisparse.md"
  - title: "另一条路径：Host RDMA 批量 Pull PR"
    url: "https://github.com/vllm-project/vllm-ascend/pull/23446"
---

Prefill（P）命中缓存，省的是重新计算；Decode（D）命中缓存，省的才是 P→D 交接的流量。把两个指标混着看，规划互联容量时很容易算高收益。

vLLM-Ascend 在 12 月 2 日合入了 [Mooncake V2 逐层 Push](https://github.com/vllm-project/vllm-ascend/pull/23495)，PR 里的对照很直观：一批请求中，P 从缓存找回了 2,048 个 token 的 KV，D 还是收到了 2,372 个 token 位置的 KV，和冷启动一样。等 D 自己也命中这批前缀，接收量才降到 324。

## 这趟 KV 从哪儿来，写到哪儿去

P/D 分离后，P 读提示词、算 KV，D 接手继续生成。P 端存下的缓存，D 端手里并没有一份现成副本。Mooncake V2 这条 Push 路径的做法很直接：D 先把接收地址准备好，P 每算完一层就主动往里写。

![逐层 Push：D 先通告 Host Source 和设备 Indexer 地址，P 合并前缀和后缀的有效行，等待 WRITE 完成后发 DONE]({{ '/assets/mooncake-hisparse-push-flow.svg' | relative_url }})

1. **D 先报地址。** HiSparse Decode 把 Main KV 的目标放在主机侧 Host Source 池，把 Indexer 的目标放在设备侧。Indexer 用于给稀疏注意力找候选历史位置，和供注意力直接读取的 Main KV 是两路数据。多个 TP rank 共享 Host 池时，只由 rank 0 通告共享的 Main KV 目标；Indexer 数据不会全部经由 rank 0 代收。
2. **P 逐层备料。** AscendStore 恢复命中的前缀行，计算补齐新后缀，逐层 Push 再把 D 仍缺少的有效行编成 WRITE 描述符。前缀就算是从 P 的缓存读出来的，只要 D 没有，照样得传一遍。
3. **等 WRITE 完成再复用缓冲区。** 源槽提前回收，下一层就可能把还在传的数据覆盖掉。因此 P 按完成信号控制源槽复用，整次交接结束后发 Mooncake DONE，释放 D 的等待。逐层提交给通信和后续工作留出了重叠空间；实际能重叠多少，取决于依赖和排队，要上机测。

[合入代码](https://github.com/vllm-project/vllm-ascend/commit/438c1fe1ea00cb6279a522340149aa265c12ce55)还把能安全合并的地址段拼成了长 WRITE：同一请求内源端、目的端都连续才合并，匹配的倒序页段也支持。首尾半页只写有效行，页间空洞和对齐填充处必须断开。Indexer 的 key 和 scale 可以分开注册，也可以打包。这里要分清两笔账：合并 WRITE 砍的是描述符数量，D 命中前缀砍的才是传输数据量，两项收益分开量。

## 为什么 2,048 个命中没省下一次交接

这组测试里的账算得很清楚：**P 要交接的 KV = D 需要的全部位置 − D 本地可复用的位置**。P 命中多少，决定这些位置是从缓存读还是重新算，管不到 D 还缺多少。

| 每阶段 8 个请求 | P 外部前缀命中（token） | D 本地前缀命中（token） | D 收到的 KV（token 位置） |
| --- | ---: | ---: | ---: |
| 两端都冷 | 0 | 0 | 2,372 |
| P 热、D 冷 | 2,048 | 0 | 2,372 |
| P 热、D 热 | 2,048 | 2,048 | 324 |

第三阶段比第一阶段少收了 86.3% 的 KV token 位置（`(2,372 − 324) / 2,372 = 86.3%`）。这个比例算的是这批测试请求的 token 位置数。落到真实的链路成本上，要按各层和组件的有效字节，加上协议开销与排队耗时来算；布局、精度等条件不变时，位置比例才近似 payload 比例。

调度策略也得跟着改。在兼顾负载的前提下，我会优先把共享长前缀的请求分给已经持有该前缀的 D 副本，省下交接；同时要盯紧热点副本的排队，排长了会把省下的传输时间吃光。生产对照实验建议同时盯住 P 重算 token、D 本地命中、P→D payload 和线速字节、WRITE 描述符、等待时间、TTFT 和 TPOT，p50 和 p99 分开看。

## 已经验到了哪一步，上线还缺什么

- **硬件正确性：** PR 报告的是合入前的功能补丁，跑在单台 950PR 的两张 NPU 上，TP1 P/D，走 MemFabric `device_urma`，配置为八层 DeepSeek-V3.2、BF16 KV 和占位测试权重。160 个请求、提示词 129–449 tokens、每请求生成 8 tokens，产出的 1,280 个 token ID 与独立贪心 HiSparse Decode 参考一致。这份数据验的是小配置和占位权重下的输出对齐，完整 DeepSeek-V3.2 的质量与性能还没测。
- **地址规划：** 后续版本的 CPU 验证覆盖了部分页、连续与碎片页、目的端 padding 等情况，并用哨兵值确认不该写的位置没有被改动。它验的是地址拼接逻辑本身，硬件吞吐得上卡另测。
- **启用条件：** 按[合入版本指南](https://github.com/vllm-project/vllm-ascend/blob/438c1fe1ea00cb6279a522340149aa265c12ce55/docs/source/user_guide/feature_guide/hisparse.md)，P 配 AscendStore + Mooncake V2，D 配 HiSparse + Mooncake V2，双方开逐层 MemFabric 路径，D 开 eager Host mirroring；P 和 D 的 TP 必须一致，且两端都要 `PP=PCP=DCP=1`。真实权重、跨节点、A3 和端到端吞吐这几项，公开结果里目前还是空白。

有一组数字很容易读串：[仍开放的 #23446](https://github.com/vllm-project/vllm-ascend/pull/23446) 记录了历史双节点、560K 输入 / 8K 输出、C32 的 Host RDMA 批量 Pull 容量对照。两组走同一套传输，D 本地命中都是零；开启 HiSparse 后，峰值活跃 D 请求从 16 升到 32，输出吞吐从 589 升到 900.94 tok/s，平均 TTFT 从 115.69 s 降到 28.98 s，代价是平均 TPOT 从 26.2 ms 升到 31.5 ms。这组数字反映的是 Decode 扩容、排队缩短的效果，和逐层 Push 或削减 P→D 交接量是两回事。

落地前先把瓶颈定位准，三个旋钮各管各的：D 在排队，先看容量和并发；P 重算压力大，先看 P 的前缀复用；P/D 互联紧张，先测 D 本地能复用多少，再看 WRITE 合并和逐层重叠有没有让实际链路更快。
