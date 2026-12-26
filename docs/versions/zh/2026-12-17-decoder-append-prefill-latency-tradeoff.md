---
title: "把下一轮 Prefill 交给 Decode：首字快了，流式输出为什么慢了？"
date: 2026-12-17T05:32:00+08:00
summary: "vLLM Ascend 把命中本地 KV 的后续轮次搬到 Decode 侧；三卡实测揭开了首字和流式延迟的取舍。"
section: explainer
label: "推理系统"
tags: [推理, KV 缓存, vLLM]
demo: false
sources:
  - title: "Decoder Append-Prefill 合入记录与实验"
    url: "https://github.com/vllm-project/vllm-ascend/pull/19884"
  - title: "DeepSeek 分块 Prefill 跳层"
    url: "https://github.com/vllm-project/vllm-ascend/pull/26129"
  - title: "Prefill 侧投机解码组件裁剪"
    url: "https://github.com/vllm-project/vllm-ascend/pull/22892"
layout: post
lang: zh-CN
version_of: /2026/12/17/decoder-append-prefill-latency-tradeoff/
permalink: /2026/12/17/decoder-append-prefill-latency-tradeoff/v1/
alternate: /en/2026/12/17/decoder-append-prefill-latency-tradeoff/v1/
---

*信息截至北京时间 2026 年 12 月 17 日 05:32。*

**首字 P95 从 68.0 秒降到 30.2 秒，但每输出 token 耗时的 P95 从 216.0 毫秒升到 345.5 毫秒。** 这两个数字来自同一组三卡测试。新功能省掉了一部分 Prefill 排队与 KV 转运，却把追加输入的计算挪到了正在生成 token 的 Decode 卡上。系统整体在这次测试中更早做完，但未必能服务更多要求流式稳定的会话。

## 数据怎么走

![会话路由、调度时验证本地 KV、命中追加和无输出回退]({{ '/assets/decoder-append-prefill-flow.svg' | relative_url }})

[PR #19884](https://github.com/vllm-project/vllm-ascend/pull/19884) 于北京时间 12 月 16 日 22:47 合入。功能默认关闭，实验用的是独立代理和启用该功能的 Decoder；这不是已在稳定轮子默认启用的声明。

- **首轮常规 P/D。** Prefill 处理输入，KV 交给 Decode；记录负责该会话的 Decode 实例和 DP rank。
- **后续轮带完整历史和同一个会话 ID。** 代理先尝试上轮的 Decode owner。ID 只是路由线索，不能证明缓存还在。真正准入时，调度器检查本地可用的 KV 前缀；命中则只计算尚未缓存的后缀，然后在本地继续生成。
- **未命中在输出前回退。** 调度器拒绝本地尝试，代理走正常 P/D。已开始输出的工作不能当作一次普通 miss 从头重放。扩容或重启后也要保证后端配置一致，代理不会自动探测能力。

所以优化的不是“同一条前缀又算得更快”，而是**避免把工作绕回拥堵的 P 节点**。D 还要计算新输入；当它和其他请求的生成混在同一调度步，生成也可能等得更久。

## 同一组测试里的收益与代价

三颗 NPU，Qwen3-30B-A3B-Instruct-2507、BF16、eager MRV2，1P2D，90 个三轮会话，首轮约 12.3K 输入、每次最多 64 输出 token、轮间固定停顿 10 秒。作者先跑基线再跑实验，两个缓存命名空间独立，并未交替重复。

| 指标 | 每轮走正常 P/D | Decode 本地追加 |
| --- | ---: | ---: |
| Prefill 峰值排队（新会话到达窗口） | 60 | 27 |
| TTFT P95（从本轮具备发出条件起） | 68.007 s | 30.243 s |
| TPOT P95 | 216.0 ms | 345.5 ms |
| 输出吞吐（整段测试） | 8.156 tok/s | 13.179 tok/s |
| 从开始到最后完成 | 295.233 s | 182.717 s |
| 评分正确 | 269/270 | 269/270 |

实验组 180 个后续轮里，**113 个本地追加，67 个零输出回退**。输出吞吐 +61.6% 的分母含轮间停顿和结束尾部，不是模型的纯 Decode 速率；两列 P95 也不是同一请求，不能相加来重建“典型慢请求”。相同的正确计数不证明逐条输出相同。另一个人为制造内存压力的 72 请求试验报告 72/72 通过，并跟踪到一条本地追加后抢占、卸载、恢复再生成的链路；它证明的是路径能共存，不是生产恢复时延。

## 怎么把它变成可用的调度策略

当 P 排队长、D 有余量、新后缀短时，优先尝试本地追加。相反，若 D 正在服务长输出，或缺失后缀突然很长，即使缓存命中，也可能值得走 P。一个可测的比较是：**省下的 P 排队和 KV 交接时间，是否大于本地追加等待，以及它给已经在流式输出的请求增加的延迟。** 这是评估建议，不是当前已合入的自适应策略。

建议同硬件交替测试三条路径：全部走 P/D、按 KV 命中尝试本地追加、按命中加上 D 余量和后缀成本设门槛。按请求联结到达、预填充、KV ready、首 token、流式间隔和任务结束，把回退及失败也计入。最后用**同时达到首字和流式目标、且任务正确的完整会话/节点小时**定容量，并扫短后缀、很长后缀和 D 满载三类流量。

同一天合入的 [#26129](https://github.com/vllm-project/vllm-ascend/pull/26129) 是部分非末尾文本块**少算**，而 [#22892](https://github.com/vllm-project/vllm-ascend/pull/22892) 是在兼容配置下让 P 只做所需投机 KV 工作，**腾显存**；它们与本篇的**挪算**不是同一项优化，也没有三者叠加的同口径结果。
