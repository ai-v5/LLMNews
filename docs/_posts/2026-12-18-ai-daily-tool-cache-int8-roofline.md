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
editorial_version: v2
last_modified_at: '2026-12-26'
---

工具约束可以复用，量化正确性则需独立参照。本期截点为北京时间 2026 年 12 月 18 日 05:30，主要追踪过去 24 小时。数据来自项目作者或论文，本站未复测；代码合入后仍需查安装包发布状态。

## 1. SGLang 将 Agent 的工具约束处理转为缓存复用

重复约束已有机会省去编译：12 月 17 日，SGLang 分别合入结构化工具约束和 EBNF 文法两项缓存改动。作者用 177 个工具测得，严格工具调用的约束处理从 **16.26 ms 降到 0.98 ms**，包括消息处理等工作则从 **21.64 ms 降到 6.97 ms**；另一改动的 GLM 文法重建和命中耗时为 **4.579 ms 和 0.222 ms**。两个局部计时无法相加，TTFT 也要另测；Agent 服务尤其需要在工具集随会话变化时分开追踪冷编译、缓存命中与每 token 的约束处理。来源：[结构化约束](https://github.com/sgl-project/sglang/pull/47018)、[EBNF](https://github.com/sgl-project/sglang/pull/58976)。

## 2. 昇腾 A3 舍入检查需要独立参照

逐位一致的 Triton 和 torch_npu 仍有可能同时走偏；12 月 17 日，vLLM Ascend 把 Qwen4 稀疏注意力 QSA 的 INT8 舍入修复合入 v0.35.0rc 源码分支。报告的 FP32 商例子从 **63.5** 偏到 **63.499996**，舍入整数便从 **64** 变成 **63**。正确性测试可先取设备编码时实际使用的 FP32 scale，在 CPU 上比整数码，再单测 scale 生成和打包。作者在 4,096 行记录五个单算子的耗时增加 **3.0%–28.8%**，这个幅度限于单算子，任务准确率有无提升也欠缺配对数据。来源：[发行候选分支改动](https://github.com/vllm-project/vllm-ascend/pull/26830)、[问题记录](https://github.com/vllm-project/vllm-ascend/issues/26748)。

## 3. 昇腾 950 把专家计数提速 17 倍，AllGather 耗时需单测

vLLM Ascend 12 月 17 日合入直方图版 MoE 专家负载统计，替代逐项累加：单卡 20,480 行、Top-10、路由均有效时，计数从 **644.50 µs 到 37.61 µs**。另一组 **8 卡 950** 测 Qwen3.5-397B-A17B W4A8，并发 4，64K 输入、仅输出一个 token，平均首 token 延迟降 **3.40%**、输入吞吐涨 **3.52%**，没有发生专家迁移。要判断是否改网络，先分离统计、通信和迁移耗时。来源：[EPLB 改动与表格](https://github.com/vllm-project/vllm-ascend/pull/26254)。

## 4. Megatron 隔离重编译预算，精度比较才能对齐执行路径

Gated DeltaNet 的测试缺了隔离条件；12 月 17 日合入的修复记录了默认 **8 次**重编译预算被先跑的测试耗完，随后 SBHD 走已编译路径、THD 跑 eager，作者记录 GB200 上差了 **1 ULP BF16**。补丁按测试类清 Dynamo 缓存，并等两轮带集合通信的前向完成才做局部断言，防止某个 rank 提前退出卡住同伴。它为测试框架补齐两个控制条件，未报告训练提速。来源：[Megatron 测试修正](https://github.com/NVIDIA/Megatron-LM/pull/10759)。

## 5. ServeRoofline 的单点校准要经得住异负载检验

单点比例校准有望降低解码估算误差；ServeRoofline 的 arXiv v1 同时检查经验回归和简化模型，论文表 6 的 **45 个留出测试**均排除了各 GPU/模型组的校准测点。仅用 InferenceX 拟合的解码 TPOT 校正器，中位绝对相对误差 **63.0%**，未校正的简化模型为 **17.6%**，每组拿一个测点做比例校准后降为 **5.5%**；跨设备的效果仍有差异，MI350X 上两个实验配置尚有约两成误差。做容量预算最好用第二个负载点验证比例是否有效，P99、分离式服务及 Agent 请求的尾延迟须另测。来源：[论文 v1，表 6](https://arxiv.org/html/2612.25078v1)。
