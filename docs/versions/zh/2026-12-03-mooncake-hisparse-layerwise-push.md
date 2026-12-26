---
title: "Prefill 命中了缓存，为什么 Decode 还要收一遍 KV？"
date: 2026-12-03T05:35:00+08:00
summary: "拆开 vLLM-Ascend 的 Mooncake V2 逐层 Push：两边的缓存分别省什么、数据写到哪，以及 86.3% 的证据边界。"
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
layout: post
lang: zh-CN
version_of: /2026/12/03/mooncake-hisparse-layerwise-push/
permalink: /2026/12/03/mooncake-hisparse-layerwise-push/v1/
alternate: /en/2026/12/03/mooncake-hisparse-layerwise-push/v1/
---

一批请求，Prefill 已经从缓存里找回 **2,048 个 token 的 KV**，Decode 收到的却还是 **2,372 个 token 位置的 KV**，和冷启动一样。等 Decode 自己也命中这批前缀，收到的才降到 **324**。这是 vLLM-Ascend 在 12 月 2 日合入的 [Mooncake V2 逐层 Push](https://github.com/vllm-project/vllm-ascend/pull/23495) 里最值得看的结果。

前端命中省的是**重新计算**；接收端命中省的才是**这次 P→D 交接的数据**。把两个指标混在一起，很容易高估网络容量能省多少。

*资料核验截至北京时间 2026 年 12 月 3 日 05:35。下文区分合入代码、作者测试和工程推论。*

## 先看这趟 KV 从哪儿来，写到哪儿去

P/D 分离后，Prefill（P）读取提示词并准备 KV，Decode（D）接手继续生成。P 有缓存，不代表 D 有一份同样的、可以直接使用的缓存。Mooncake V2 的这条 Push 路径让 D 先准备接收地址，再让 P 随每层计算完成主动写过去。

![逐层 Push：D 先通告 Host Source 和设备 Indexer 地址，P 合并前缀和后缀的有效行，等待 WRITE 完成后发 DONE]({{ '/assets/mooncake-hisparse-push-flow.svg' | relative_url }})

1. **D 先报地址。** HiSparse Decode 把 Main KV 的目标放在主机侧 Host Source 池，Indexer 的目标放在设备侧。Indexer 是给稀疏注意力找候选历史位置用的，和真正供注意力读取的 Main KV 是两路数据。如果多个 TP rank 共享 Host 池，只有 rank 0 通告那个共享的 Main KV 目标；这不意味着所有 Indexer 数据也由 rank 0 代收。
2. **P 逐层备料。** AscendStore 恢复命中的前缀行，计算补齐新后缀。逐层 Push 把 D 仍缺少的有效行编成 WRITE 描述符。即使某段前缀读取发生在 P 的缓存里，而不是 P 的计算核上，只要 D 没有它，就仍须交接。
3. **WRITE 完成再复用缓冲区。** 源槽提前复用，下一层就可能覆盖还在传的数据。P 按完成信号约束源槽的复用，并在这次交接完成后用 Mooncake DONE 释放 D 的等待。逐层提交可以给通信和后续工作留出重叠机会；依赖、排队和真实重叠率需要测，不能从流程图推出。

[合入代码](https://github.com/vllm-project/vllm-ascend/commit/438c1fe1ea00cb6279a522340149aa265c12ce55)还把能安全合并的地址段拼成长 WRITE：同一请求内，源、目的都连续才合并，匹配的倒序页段也支持。首尾半页只写有效行；页间空洞和对齐填充要断开；Indexer 的 key 和 scale 可分开注册，也可以打包。**合并 WRITE 减少的是描述符数量，D 命中前缀减少的是要传的数据。** 两项收益应分别量。

## 为什么 2,048 的命中没有省下一次交接？

在这次测试里，**P 要交接的 KV = D 需要的全部位置 − D 本地可复用的位置**。P 在本地恢复了多少，决定这些位置是重新算还是从缓存读出来，不直接决定 D 还缺多少。

| 每阶段 8 个请求 | P 外部前缀命中（token） | D 本地前缀命中（token） | D 收到的 KV（token 位置） |
| --- | ---: | ---: | ---: |
| 两端都冷 | 0 | 0 | 2,372 |
| P 热、D 冷 | 2,048 | 0 | 2,372 |
| P 热、D 热 | 2,048 | 2,048 | 324 |

第三组比第一组少收了 **86.3% 的 KV token 位置**（`(2,372 − 324) / 2,372 = 86.3%`）。这是这批请求的计数，不是线上命中率，也不是实测链路字节、带宽或首 token 时延降幅。估链路成本时，应按实际层/组件的有效字节，加上传输协议开销和排队；只有当布局、精度和其他条件不变时，token 位置比例才可作为 payload 比例的近似。

这个差别也影响调度：在兼顾负载的前提下，把共享长前缀的请求优先分给已经持有该前缀的 D 副本，才有机会省交接。一个热点副本如果排队严重，省下的传输可能被排队吃掉。生产可用的对照要同时盯 **P 重算 token、D 本地命中、P→D payload/线速字节、WRITE 描述符、等待时间、TTFT 和 TPOT**，再分别看 p50 和 p99。

## 这次验证了什么，生产还差什么？

- **硬件正确性：** PR 报告的是合入前功能补丁，在单台 950PR 的两张 NPU 上做 TP1 P/D，走 MemFabric `device_urma`，使用八层 DeepSeek-V3.2 配置、BF16 KV 和占位测试权重；不是完整 DeepSeek-V3.2 的质量或性能测试。160 个请求共 1,280 个生成 token ID 与独立贪心 HiSparse Decode 参考一致。提示词是 129–449 tokens，每请求生成 8 tokens。
- **地址规划：** 后续版本的 CPU 验证检查了部分页、连续与碎片页、目的端 padding 等情况；测试会用哨兵值确认不该写的位置没有被改动。它能证明地址拼接的一部分正确性，不能替代硬件吞吐测试。
- **启用条件：** 依据[合入版本指南](https://github.com/vllm-project/vllm-ascend/blob/438c1fe1ea00cb6279a522340149aa265c12ce55/docs/source/user_guide/feature_guide/hisparse.md)，P 配 AscendStore + Mooncake V2，D 配 HiSparse + Mooncake V2，双方启用逐层 MemFabric 路径，D 启用 eager Host mirroring；P/D 的 TP 须一致，且两端 PP=PCP=DCP=1。公开结果还不能回答真实权重、跨节点、A3 或端到端吞吐的问题。

有一组容易误读的数字：[另一条仍开放的 #23446](https://github.com/vllm-project/vllm-ascend/pull/23446)记录了历史双节点、560K 输入/8K 输出、C32 的 **Host RDMA 批量 Pull** 容量对照。两组都走同一传输，且 D 本地命中都为零；开启 HiSparse 后峰值活跃 D 请求 16→32，输出吞吐 589→900.94 tok/s，平均 TTFT 115.69→28.98 s，但平均 TPOT 26.2→31.5 ms。那是增加 Decode 可容纳的请求数并减少排队的例子，不能当成逐层 Push、或者减少交接量的实测提速。

**落地时先弄清瓶颈在哪里。** 如果是 D 排队，先看容量和并发；如果是 P 重算，先看 P 的前缀复用；如果是 P/D 互联紧张，先测 D 能直接复用多少，再看 WRITE 合并和逐层重叠是否让实际链路更快。这三个旋钮，调的不是同一件事。
