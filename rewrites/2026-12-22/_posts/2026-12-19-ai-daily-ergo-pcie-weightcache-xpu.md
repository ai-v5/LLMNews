---
title: "AI 日报：Ergo 在 PCIe 上掉速，Qwen4 草稿模型少读八个分片"
date: 2026-12-19T05:32:00+08:00
summary: "五条带公开代码和验证的工程进展：Ergo 的 TP 归约、Qwen4 MTP 加载、分片缓存一致性、专家分页和 Intel XPU 适配。"
last_modified_at: "2026-12-22"
section: daily
label: "每日 AI 新闻"
tags: [系统, 开源]
demo: false
sources:
  - title: "Qwen4 drafter loader"
    url: "https://github.com/vllm-project/vllm/pull/74647"
  - title: "SGLang WeightCache"
    url: "https://github.com/sgl-project/sglang/pull/57978"
  - title: "Ergo MI350P"
    url: "https://github.com/vllm-project/vllm/pull/75554"
  - title: "SGLang decayed LFU"
    url: "https://github.com/sgl-project/sglang/pull/59364"
  - title: "Mistral 5 Nano XPU"
    url: "https://github.com/vllm-project/vllm/pull/75567"
---

本期收录北京时间 12 月 19 日 05:32 之前 24 小时内的五条更新，性能数字都来自 PR 作者。

## 1. Qwen4 MTP：草稿模型只读自己要的分片

**12 月 18 日 12:13（北京）合入。** Qwen4 MTP 的草稿模型启动时，用不到只装着主模型专家的权重分片。vLLM 加了一个模型级筛选，在一份生产索引上，11 个 shard 只留 3 个。

作者在 CephFS 上做了对照，配置是 TP8＋EP、开启 EP filter，草稿阶段加载从约 **188 秒降到 50.2 秒**。可比基线是这 188 秒；另有一组 1,613 秒的数字是关掉 EP filter 跑的，配置不同。主线合入时跑的是 CPU 单测，计时数据来自 v0.34.0 上的等价补丁。省下的是草稿模型这一段加载，整机启动和在线吞吐是另一回事。

[原始记录](https://github.com/vllm-project/vllm/pull/74647).

## 2. SGLang：快照对不上，各卡就不往下走

**12 月 18 日 15:10 合入。** 多卡启动时，如果一张卡从缓存映射权重、另一张卡从磁盘重读，两边可能走进不同的集合操作。新的协调器在传输前先核对载入配置和快照 ID，加载后汇总校验，等所有分片都导出成功才发布。

作者用两张 H200 跑 Qwen3-0.6B、TP2，三条提示共 48 个贪心 token，直接加载和两条 IPC 路径的输出完全一致。这个改动解决的是启动一致性，**启动速度不变**；新增的通信只发生在启动阶段，在线推理路径上没有。

[原始记录](https://github.com/sgl-project/sglang/pull/57978).

## 3. Ergo：为快互联调的算子，换到 PCIe 会掉速

**12 月 18 日 17:47 提交，截稿时尚未合入。** Ergo 里有一条 TP 融合归约路径是按 xGMI 调优的。换到只有 PCIe 的 MI350P 上，批一变大，远端写就慢得厉害。

作者的消融环境是 8×MI350P、TP8＋EP8、DSpark k=6（合成接受长度 3.96）、输入 8k／输出 1k。另外两个补丁固定不动，只把超过 8 行的情况改走常规归约：并发 8 的输出吞吐从 **163.8 升到 376.7 tok/s**，并发 16 从 **161.8 升到 467.1 tok/s**，并发 1 基本不变。

这些是同一拓扑、同一工作负载下三次运行的平均值。接受长度是合成的，DSpark 原生接受率和生产 goodput 要另测。

[原始记录](https://github.com/vllm-project/vllm/pull/75554).

## 4. SGLang：专家缓存开始看访问频次

**12 月 18 日 18:06 提交，截稿时尚未合入。** 专家分页默认按最近访问（LRU）淘汰。新的备选策略同时统计访问频次，并让旧的访问记录随步数衰减。

作者用同一模型的 3,900 条 DeepSeek-V4-Flash 请求路由做离线回放，覆盖 45 组设置。半衰期取 16 步时，载入次数比 LRU 平均少约 **5%**。这 5% 是离线回放里的 page-in 次数，端到端时延还没测。要把它定成默认值，还得补三项数据：真实换入字节、拷贝和计算的重叠，以及流量变化时的长尾。

[原始记录](https://github.com/sgl-project/sglang/pull/59364).

## 5. Mistral 5 Nano：Intel XPU 适配草案

**12 月 18 日 18:41 提交，截稿时尚未合入。** 这份 vLLM 的 Intel XPU 草案补上了 Nano 的量化配置和 MoE activation，并用 Triton 合并了宽残差操作。

作者报告 Nano 已经能走默认的图执行，但 MTP 还用不了，Triton 配置也没调优。这一步扩大的是移植覆盖面，和 CUDA／ROCm 的速度对比要等同口径测试。验收时我会把能否启动、图执行、投机解码和推理质量拆成四项分别看。

[原始记录](https://github.com/vllm-project/vllm/pull/75567).
