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
editorial_version: v2
last_modified_at: '2026-12-26'
---

权重加载、快照一致性、跨 PCIe 通信和专家缓存是今天的看点。资料截止北京时间 12 月 19 日 05:32，覆盖此前 24 小时；性能数字均来自作者报告。

## 1. Qwen4 MTP 启动只加载草稿所需的权重

12 月 18 日 12:13（北京）合入。Qwen4 MTP 草稿模型用不到主模型专家的权重，vLLM 因而按模型筛掉无关分片，生产索引从 11 个 shard 留 3 个。TP8＋EP、CephFS 且开启 EP filter 时，作者报告草稿加载约 **188→50.2 秒**；关闭 EP filter 的 1,613 秒属于另一种配置。主线仅通过 CPU 单测，计时来自 v0.34.0 等价补丁，整机启动和在线吞吐还需要另外测量。

[原始记录](https://github.com/vllm-project/vllm/pull/74647).

## 2. SGLang 先校验所有分片再发布快照

12 月 18 日 15:10 合入。多卡启动若有的卡映射缓存、有的卡重读磁盘，各卡可能进入不同的集合操作；新协调器在传输前核对配置与快照 ID，加载后做汇总校验，等所有分片导出成功才发布。作者用两张 H200 跑 Qwen3-0.6B、TP2，三条提示的 48 个贪心 token 在直接加载和两条 IPC 路径完全一致。该测试覆盖启动一致性，启动耗时尚待实测，在线推理也没有新增通信。

[原始记录](https://github.com/sgl-project/sglang/pull/57978).

## 3. Ergo 的融合归约在 PCIe 大批次遇到瓶颈

12 月 18 日 17:47 提交，截稿未合入。Ergo 按 xGMI 调优的 TP 融合归约，遇到仅走 PCIe 的 MI350P 时远端写入会随批次变大拖慢。作者固定另两个补丁，在 8×MI350P、TP8＋EP8、DSpark k=6（合成接受长度 3.96）、输入 8k/输出 1k 的消融中，超过 8 行改走常规归约，并发 8/16 的输出吞吐从 **163.8→376.7 / 161.8→467.1 tok/s**，并发 1 几乎无变化。数据是指定拓扑与负载的三次平均，原生 DSpark 接受率及生产 goodput 仍待验证。

[原始记录](https://github.com/vllm-project/vllm/pull/75554).

## 4. SGLang 用衰减访问次数筛选常用专家

12 月 18 日 18:06 提交，截稿未合入。专家分页默认按最近访问淘汰，备选方案则记录频次并随步数降低旧访问的权重。作者离线回放同一模型的 3,900 条 DeepSeek-V4-Flash 请求路由、覆盖 45 组配置，16 步半衰期让 LRU 对照的载入次数平均少约 **5%**。省下的是回放中的 page-in 事件；决定是否默认启用前，还要实测换入字节、拷贝与计算能否重叠，以及流量改变时的端到端时延和长尾。

[原始记录](https://github.com/sgl-project/sglang/pull/59364).

## 5. Mistral 5 Nano 草案打通部分 Intel XPU 路径

12 月 18 日 18:41 提交，截稿未合入。vLLM 的 Intel XPU 草案补充 Nano 的量化配置、MoE activation，并用 Triton 合并宽残差操作。作者报告 Nano 可以走默认图执行，但 MTP 尚不可用，Triton 配置也未经调优；此次移植验证先看启动和图执行，投机解码、推理质量以及 CUDA/ROCm 同口径速度仍需各自检验。

[原始记录](https://github.com/vllm-project/vllm/pull/75567).
