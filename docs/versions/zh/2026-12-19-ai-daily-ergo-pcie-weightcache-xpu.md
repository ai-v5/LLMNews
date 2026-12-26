---
title: "AI 日报：Ergo 跨 PCIe 的性能断崖，Qwen4 草稿权重少读八片"
date: 2026-12-19T05:32:00+08:00
summary: "五条有公开代码和验证的新进展：Ergo 的 TP 归约、Qwen4 MTP 加载、分片缓存一致性、专家分页与 Intel XPU 适配。"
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
layout: post
lang: zh-CN
version_of: /2026/12/19/ai-daily-ergo-pcie-weightcache-xpu/
permalink: /2026/12/19/ai-daily-ergo-pcie-weightcache-xpu/v1/
alternate: /en/2026/12/19/ai-daily-ergo-pcie-weightcache-xpu/v1/
---

资料截止：北京时间 12 月 19 日 05:32。 覆盖此前 24 小时，文中性能数字均为作者报告。

## 1. Qwen4 MTP：草稿模型不再读无关分片

**12 月 18 日 12:13（北京）合入。** Qwen4 MTP 草稿模型启动时，不需要把主模型专家所在的权重分片也打开。vLLM 新增模型级筛选，生产索引从 11 个 shard 留 3 个。作者在 TP8＋EP、开启 EP filter 的 CephFS 对照中报告草稿阶段约 **188→50.2 秒**；没开 EP filter 的 1,613 秒不是可比基线。合入主线只跑了 CPU 单测，实测来自 v0.34.0 等价补丁；不要把这当成整机启动或在线吞吐的收益。

[原始记录](https://github.com/vllm-project/vllm/pull/74647).

## 2. SGLang：快照不一致，不让各卡自行继续

**12 月 18 日 15:10 合入。** 多卡启动时，如果一张卡从缓存映射权重、另一张卡从磁盘重读，可能进入不同集合操作。新协调器在传输前核对载入配置和快照 ID，加载后汇总校验，所有分片导出成功才发布。作者用两张 H200 跑 Qwen3-0.6B、TP2，三条提示共 48 个贪心 token 在直接加载和两条 IPC 路径一致。它验证的是启动一致性，**不是启动更快**，也没有新增在线推理通信。

[原始记录](https://github.com/sgl-project/sglang/pull/57978).

## 3. Ergo：快互联上的好算子，PCIe 上未必快

**12 月 18 日 17:47 提交，截稿未合入。** Ergo 的一条 TP 融合归约路径按 xGMI 调优，换到仅 PCIe 的 MI350P，批变大时远端写反而很慢。作者在 8×MI350P、TP8＋EP8、DSpark k=6（合成接受长度 3.96）、输入 8k/输出 1k 上做了消融：固定另外两个补丁，限制超过 8 行走常规归约，并发 8/16 的输出吞吐分别 **163.8→376.7 / 161.8→467.1 tok/s**，并发 1 几乎不变。是特定拓扑与工作负载的三次平均，不是原生 DSpark 接受率或生产 goodput。

[原始记录](https://github.com/vllm-project/vllm/pull/75554).

## 4. SGLang：专家缓存开始兼顾频率

**12 月 18 日 18:06 提交，截稿未合入。** 专家分页默认按最近访问淘汰；备选策略同时看访问频次，并让旧访问随步数衰减。作者用来自同一模型的 3,900 条 DeepSeek-V4-Flash 请求路由做离线回放，覆盖 45 组设置，16 步半衰期较 LRU 平均少约 **5%** 载入。省的是离线回放的 page-in 次数，不是端到端时延。要定默认值，得再测真实换入字节、拷贝与计算重叠，以及变流量时的长尾。

[原始记录](https://github.com/sgl-project/sglang/pull/59364).

## 5. Mistral 5 Nano：Intel XPU 适配草案

**12 月 18 日 18:41 提交，截稿未合入。** vLLM 的 Intel XPU 草案补上 Nano 的量化配置与 MoE activation，并用 Triton 合并宽残差操作。作者报告 Nano 已能走默认图执行，但 MTP 还不能用，Triton 配置未调优。这是移植覆盖进展，不是与 CUDA/ROCm 的同口径速度对标。验收应把能启动、图执行、投机解码和推理质量分开。

[原始记录](https://github.com/vllm-project/vllm/pull/75567).
