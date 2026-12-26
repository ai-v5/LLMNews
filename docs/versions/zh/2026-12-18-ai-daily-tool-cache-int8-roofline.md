---
title: "AI 日报｜工具约束不必重做，INT8 两份实现也可能一起算错"
summary: "追踪 SGLang 缓存、Ascend 量化与专家计数、Megatron 测试隔离，以及单点校准的推理估算。"
label: "AI 动态"
tags: [推理系统, 算子, 训练系统]
date: 2026-12-18T05:30:00+08:00
section: daily
demo: false
sources:
  - title: "SGLang schema"
    url: "https://github.com/sgl-project/sglang/pull/47018"
  - title: "SGLang EBNF"
    url: "https://github.com/sgl-project/sglang/pull/58976"
  - title: "QSA INT8"
    url: "https://github.com/vllm-project/vllm-ascend/pull/26830"
  - title: "A3 rounding evidence"
    url: "https://github.com/vllm-project/vllm-ascend/issues/26748"
  - title: "Ascend EPLB"
    url: "https://github.com/vllm-project/vllm-ascend/pull/26254"
  - title: "Megatron GDN"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/10759"
  - title: "ServeRoofline v1"
    url: "https://arxiv.org/html/2612.25078v1"
layout: post
lang: zh-CN
version_of: /2026/12/18/ai-daily-tool-cache-int8-roofline/
permalink: /2026/12/18/ai-daily-tool-cache-int8-roofline/v1/
alternate: /en/2026/12/18/ai-daily-tool-cache-int8-roofline/v1/
---

以北京时间 2026 年 12 月 18 日 05:30 为本期截点，主要覆盖过去 24 小时。性能数字来自各项目作者或论文，未独立复测；源码合入不等于安装包已经发布。

## 1. SGLang：Agent 每轮带一长串工具，不必每次重做约束

12 月 17 日，SGLang 分别合入了缓存结构化工具约束及 EBNF 文法的改动。前者在作者的 177 工具用例里，严格工具调用的约束处理从 **16.26 ms 降到 0.98 ms**；把消息处理等工作也算进去，同一组测量从 **21.64 ms 降到 6.97 ms**。后者记录的 GLM 文法重建和命中分别是 **4.579 ms 和 0.222 ms**。这是两处不同的局部计时，不能相加，也不能直接写成 TTFT 改善。Agent 服务值得分别追踪冷编译、缓存命中和每 token 的约束处理，特别是工具集随会话变化时。来源：[结构化约束](https://github.com/sgl-project/sglang/pull/47018)、[EBNF](https://github.com/sgl-project/sglang/pull/58976)。

## 2. 昇腾 A3：两份实现一模一样，也可能一起舍入错

12 月 17 日，vLLM Ascend 将 Qwen4 稀疏注意力 QSA 的一项 INT8 舍入修复合入 v0.35.0rc 源码分支。报告的例子里，FP32 商从 **63.5** 偏到 **63.499996** 时，最终整数会从 **64** 变成 **63**。Triton 和 torch_npu 可以同时走偏，所以两者逐位一致不是充分的正确性检查。可以先用设备实际编码采用的 FP32 scale，在 CPU 上比较整数码，再单独测 scale 生成与打包。在 4,096 行上，作者报告五个单算子多花 **3.0%–28.8%**；不是整个服务变慢的幅度，也没有配对数据证明任务准确率提高。来源：[发行候选分支改动](https://github.com/vllm-project/vllm-ascend/pull/26830)、[问题记录](https://github.com/vllm-project/vllm-ascend/issues/26748)。

## 3. 昇腾 950：17 倍加速的是专家计数，不是 AllGather

12 月 17 日合入的 vLLM Ascend 改动，把 MoE 专家负载统计从逐项累加改成直方图。单卡 20,480 行、Top-10、全有效路由时，计数从 **644.50 µs 到 37.61 µs**。在另一组 **8 卡 950**、Qwen3.5-397B-A17B W4A8、并发 4、64K 输入且只输出一个 token 的测试里，平均首 token 延迟下降 **3.40%**，输入吞吐提高 **3.52%**，该组没有发生专家迁移。这个对照说明该先拆开统计、通信和迁移的耗时，再判断是否需要动网络。来源：[EPLB 改动与表格](https://github.com/vllm-project/vllm-ascend/pull/26254)。

## 4. Megatron：测试顺序改变执行路径，精度比较会失真

12 月 17 日合入的 Gated DeltaNet 测试修正记录了这样一个案例：默认 **8 次**重编译预算被先跑的测试耗尽，一边用已编译的 SBHD 布局路径，一边以 eager 跑 THD 路径。作者报告 GB200 上两边相差 **1 ULP BF16**。补丁按测试类重置 Dynamo 缓存，并把局部断言移到两轮含集合通信的前向都执行之后，避免某一 rank 先退出把同伴卡住。这个改动给测试框架补了两个控制条件，不是训练提速。来源：[Megatron 测试修正](https://github.com/NVIDIA/Megatron-LM/pull/10759)。

## 5. ServeRoofline：先拿一个测点校准，再看误差会不会变形

ServeRoofline 的 arXiv v1 把经验回归与简化的解码性能模型放在同一套检查里。论文表 6 的 **45 个留出测试**排除了每组 GPU/模型那次用于校准的测点：仅用 InferenceX 拟合的解码 TPOT 校正器，中位绝对相对误差为 **63.0%**；不加校正的简化模型为 **17.6%**；加入每组一个测点做比例校准后为 **5.5%**。这不是跨设备一律更准：在 MI350X 上，实验中的两个配置仍约有两成误差。做容量预算时，建议拿第二个负载点试一下比例是否还能用；这组实验本身不回答 P99、分离式服务或 Agent 请求的尾延迟。来源：[论文 v1，表 6](https://arxiv.org/html/2612.25078v1)。
