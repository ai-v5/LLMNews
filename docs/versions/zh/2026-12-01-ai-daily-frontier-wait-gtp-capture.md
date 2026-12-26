---
layout: post
title: "AI 日报：Anthropic 给递归自改设等待期，Megatron 缩短首次建图"
date: 2026-12-01T05:31:00+08:00
last_modified_at: "2026-12-01"
summary: "Anthropic 公布 14 天实验性等待期；8 张 GB300 的 GTP 代理实验大幅缩短首次建图。同时更新昇腾稀疏 KV 寻址、RL 草稿权重刷新和训练样本清理。"
section: daily
label: "AI 系统日报"
tags: [训练, Megatron, 推理, 昇腾, Agentic RL]
demo: false
sources:
  - title: "Dario Amodei：We Must Pace the Frontier, Part 2"
    url: "https://darioamodei.com/post/we-must-pace-the-frontier-part-2"
  - title: "Megatron-LM #9746：GTP 全迭代捕获"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/9746"
  - title: "vLLM-Ascend #22467：A5 稀疏 KV 地址预计算"
    url: "https://github.com/vllm-project/vllm-ascend/pull/22467"
  - title: "SGLang #52774：RoPE 维度为零的紧凑 KV"
    url: "https://github.com/sgl-project/sglang/pull/52774"
  - title: "vLLM-Ascend #20205：HCCL 草稿权重刷新"
    url: "https://github.com/vllm-project/vllm-ascend/pull/20205"
  - title: "vLLM-Ascend #23831：DeepSeek 草稿测试暂时跳过"
    url: "https://github.com/vllm-project/vllm-ascend/pull/23831"
  - title: "TransferQueue #243：未就绪字段清理"
    url: "https://github.com/Ascend/TransferQueue/pull/243"
lang: zh-CN
version_of: /2026/12/01/ai-daily-frontier-wait-gtp-capture/
permalink: /2026/12/01/ai-daily-frontier-wait-gtp-capture/v1/
alternate: /en/2026/12/01/ai-daily-frontier-wait-gtp-capture/v1/
---

**今天值得分开的两类时间：模型训好后要等多久才能投入下一代能力研发；训练作业建好一次图后，又能复用多少步。** 前者是 Anthropic 公布的政策实验，后者是 Megatron 的系统实测。筛选窗口为北京时间 11 月 30 日 05:31 至 12 月 1 日 05:31；开源项目时间按合入计，实验数据来自相应提交者。

## 1. Anthropic 给新模型参与下一代能力研发设 14 天等待期

**11 月 30 日公开。** [Dario Amodei 的原文](https://darioamodei.com/post/we-must-pace-the-frontier-part-2)说，每个推进能力前沿的模型训练完成后，Anthropic 将试行 14 天内不把该模型用于提升未来模型能力的研究；模型确认适合内部使用后，安全、对齐等工作可以先用。原文另称，出于提升权重安全和对齐标准的考虑，下一代模型的预训练从原计划 11 月推迟至 1 月，至少六周。这是两项不同决定；14 天不是对外发布日期，也不是拟议法规已生效。[路透社 11 月 30 日报道](https://www.reuters.com/business/anthropic-adopt-waiting-period-before-using-frontier-ai-improve-future-ai-models-2026-11-30/)确认文章已公开。值得关注的是，能力准入开始成为训练路线图的显式约束，而不只是发布前的评测。

## 2. Megatron：89,775 个节点不变，首次建图 86.86→8.99 秒

**11 月 30 日 10:59。** [Megatron-LM #9746](https://github.com/NVIDIA/Megatron-LM/pull/9746) 在全迭代 CUDA Graph 捕获期间，把 GTP 的权重 all-gather 和普通梯度 reduce-scatter 直接提交到 GTP 流，仍用事件保证完成依赖，并记录临时梯度输入的流使用以保护其生命周期。Eager、部分捕获及特殊的延迟 FP32 求和分支不走同一改动。8 张 GB300、GA64 的单对代理实验用的是含 #9237 的早期实验源码：rank 4 图节点不变，依赖边 **2,688 万→11.35 万**，实例化 **66.20→0.214 秒**。另一轮单次稳态试跑 **1,280.32→1,280.12 TFLOP/s/GPU**；生产尺寸 GBS15360 的建图耗时仍待测。算训练周期时，应把建图及其重用步数单列，不把 9.66 倍写成训练提速。

## 3. 昇腾稀疏注意力：同一组 Top-k，先把 KV 地址算完

**11 月 30 日 13:34。** [vLLM-Ascend #22467](https://github.com/vllm-project/vllm-ascend/pull/22467) 在 A5 的适用 528 字节 FP8 NoPE KV 路径，将 **逻辑 token 索引 → 页表与页内偏移 → 64 位地址表 → 稀疏读取** 拆开，避免在 gather 中重复解析地址，不更改 Top-k。32 行×2,048 项的地址表单独占 **512 KiB 临时空间**。早期构建的 A5 单算子在 32 行下延迟降约 **22%**，单行只有 **0.01%–1.05%**；8 卡合设 GLM-5.3-Flash W4A4、FP8 KV、MTP5 的合成服务测试，批次输出吞吐 **296.84→314.43 tok/s**，四次前缀命中率相同，TTFT 表现不一致。面向上游的最终算子另做了正确性回归。**14:53** 合入的 [SGLang #52774](https://github.com/sgl-project/sglang/pull/52774) 是同类紧凑 KV 的读取支持，不证明采用相同寻址优化，也没有可直接对比的服务吞吐。

## 4. RL 草稿模型能单独更新，验证要在目标模型纠错之前做

**11 月 30 日 09:18。** [vLLM-Ascend #20205](https://github.com/vllm-project/vllm-ascend/pull/20205) 开通独立 HCCL 草稿权重更新会话，与目标模型的更新会话不能重叠。早期测试版本按 **草稿 D1 → 目标 T1 → 草稿 D2** 交替更新，对照对应冷加载，并检查目标验收之前的草稿候选。只检查最终输出，可能看不见草稿仍在用旧权重。**14:47** 合入的 [#23831](https://github.com/vllm-project/vllm-ascend/pull/23831) 因合入后 CI 失败，暂时跳过 DeepSeek MTP/DSpark 那组测试，没有撤回生产代码。当前覆盖与历史实机验证要分开；两项合入均未提供 rollout 吞吐或接受长度收益。

## 5. TransferQueue：能读到哪些字段，不能决定该删哪些字段

**11 月 30 日 10:34。** [TransferQueue #243](https://github.com/Ascend/TransferQueue/pull/243) 让 Python/Rust 控制器在进入清理状态时返回每个分区的完整删除元数据，包括已经落存储但未对读者标记就绪的字段。客户端先删真实载荷，再释放索引；控制器确认是纯标签行时才跳过存储删除。作者报告 24 个真实 Mooncake TCP 清理案例通过。对异步 rollout，读路径只看可用字段很合理，但若照抄读视图做清理，部分写入的轨迹可能留下孤儿载荷。此处没有写入带宽或训练吞吐实测。
