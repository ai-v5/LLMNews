---
title: "同样是 FP8，为什么 Blackwell 解码一换矩阵算子就快了？"
date: 2026-12-10T05:29:00+08:00
summary: "vLLM 只给符合形状和布局条件的块级 FP8 矩阵乘换后端。用一张数据流图看清分流规则，以及 B200/B300 低并发延迟收益的边界。"
section: explainer
label: "推理系统"
tags: [AI, 模型, 推理]
demo: false
sources:
  - title: "vLLM #69949：合入与作者测试"
    url: "https://github.com/vllm-project/vllm/pull/69949"
  - title: "vLLM：合入版 FP8 分流实现"
    url: "https://github.com/vllm-project/vllm/blob/d1a4c11024fe8b8e31ded5d406810cf6436745e8/vllm/model_executor/kernels/linear/fp8/flashinfer.py"
  - title: "vLLM：块级 FP8 算子测试"
    url: "https://github.com/vllm-project/vllm/blob/d1a4c11024fe8b8e31ded5d406810cf6436745e8/tests/kernels/quantization/test_block_fp8.py"
layout: post
lang: zh-CN
version_of: /2026/12/10/blackwell-small-batch-block-fp8-decode/
permalink: /2026/12/10/blackwell-small-batch-block-fp8-decode/v1/
alternate: /en/2026/12/10/blackwell-small-batch-block-fp8-decode/v1/
---

资料核验截至北京时间 12 月 10 日 05:29。

同一个模型、同一套 FP8 权重，为什么换一个矩阵乘实现，解码就能变快？关键是解码送进矩阵乘的 token 行数可以很少：一块权重读进来，只给几行输入使用。此时不一定是芯片缺算力，而可能是搬运、切块或调度没有跟上。

vLLM [#69949](https://github.com/vllm-project/vllm/pull/69949) 在 12 月 9 日 06:11 UTC 合入主线。它在特定 Blackwell GPU 上针对小矩阵分流，量化权重、输入尺度和 BF16 输出都不改。本文没有独立上卡复跑，也不把主线合入当成某个正式版本已经包含。

## 一、矩阵很宽，但一轮只有几行

把一个线性层写成 Y=AB^T，A 是 M × K 激活，B 是 N × K 权重，输出 Y 是 M × N。M 是**这次调用看到的行数**，并非服务标出来的用户并发；批处理、草稿验证、专家路由都可能让两者不一样。

矩阵乘大约需要 2MNK 次浮点运算。假设一次从 HBM 读完权重、每个 FP8 元素 1 字节，只以权重字节为分母，算术强度是 2M FLOP/字节：M=1 时约 2，M=32 时约 64。这只是说明复用如何随形状变化的模型，没算激活、尺度、写回、缓存命中和读取放大，不能直接当带宽利用率。小 M 时，擅长大块复用的实现未必最省时间。

## 二、权重不变，运行时给每次调用选路

![从 FP8 操作数到按形状分流，再到 BF16 输出]({{ '/assets/blackwell-small-batch-block-fp8-decode-flow.svg' | relative_url }})

上层仍沿用 CUTLASS 路线的激活量化接口；新增实现消费 FP8 激活、权重和已准备好的尺度。**先做平台与层级判断**：CUDA 上的 SM100 / SM103、可用 FlashInfer、BF16 输出、权重尺度块 128×128，以及父类约束。**再看单次实参**：M>0、MN≤2¹⁸、K 是 256 的倍数；K≥7168 且 6144≤N≤8192 的组合排除，因为作者在这片区域测到略慢。若 M>1，激活尺度首维步长须为 1，传入权重尺度也须连续。全满足时走 FlashInfer 的 TRT-LLM 内核，否则留在 CUTLASS。

用源码的判断算两例：N=4096 时，形状门限允许 M≤64；N=12288 时只允许 M≤21。再把 K 改为 384，即使只有 1 行也会回退。这些是分流例子，不是承诺某个请求一定走此路径。作者在 SM100 的 450 个形状格里有 242 格命中新分支，命中格算子加速 1.03–1.54×；整个模型还在跑注意力、调度和其他层。

## 三、最可信的是同模型、同并发的对照

提交者以 Qwen3.6-35B-A3B-FP8、TP1、随机 512 输入 / 512 输出、关闭前缀缓存为主要对照。基于重定基线后的结果，交换 GPU 做配对，报告的是**中位单输出 token 时间（TPOT）**，不是首 token、吞吐或能效：

| GPU | 并发 1：中位 TPOT | 并发 8：中位 TPOT |
|---|---:|---:|
| B200 / SM100 | −12.4% | −7.7% |
| B300 / SM103 | −12.7% | −6.8% |

表中负数表示变快。算术上，若只有 token 间隔是瓶颈，TPOT 降 12.4% 对应约 1/0.876=1.142× 的倒数比值；不能把它写成服务吞吐实测 +14.2%。作者还报告了匹配的算子位级结果；端到端贪心对比有少量固定样本及预热条件，不能推广到每个批处理顺序、采样和模型。另一组 397B 使用 dummy 权重，不能当成真实模型的质量证据。当前报道没有同口径 HBM 实际读字节、p99 服务延迟或单位有效输出能耗。

## 四、怎么决定自己的服务要不要用

先以 `cutlass` 作对照，固定权重、实际图尺寸、路由和并发，记录每层的 M,N,K 与命中／回退次数；然后才比较 TPOT、TTFT、尾延迟和满足延迟目标的吞吐。做两组分开看：短输入、低并发 decode 验证改动收益；长输入和高并发验证回退路径没有拖慢。若小矩阵加速而服务没变快，先查实际有多少调用走了新分支、这些调用占了多少关键路径，而不是先归咎 FP8 精度。
