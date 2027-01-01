---
title: "River-1-Base 深读：2.66T 稀疏容量如何落到 52.8B 激活"
date: 2027-01-02T07:30:00+08:00
summary: "River-1-Base 把总参数、每 token 计算和 KV 体积拆开：2.66T 参数、52.8B 激活、1,536 专家和 234.7B Engram 共同构成一条极端稀疏的系统路线。"
section: explainer
label: "模型系统 / MoE"
tags: [River-1-Base, MoE, Engram, MFU, 训练系统]
demo: false
sources:
  - title: "River-1-Base 官方技术发布"
    url: "https://river.ai/river-1-base"
  - title: "River-1-Base Hugging Face 模型"
    url: "https://huggingface.co/riverai-org/River-1-Base"
layout: post
lang: zh-CN
version_of: /2027/01/02/river-1-base-sparse-training/
permalink: /2027/01/02/river-1-base-sparse-training/v1/
alternate: /en/2027/01/02/river-1-base-sparse-training/v1/
translated_on: "2027-01-02"
---

River-1-Base 最值得看的地方，不是 2.66T 这个标题数字，而是它把模型容量、每 token 计算和长上下文状态拆成了三条不同的工程路径。公开规格是 2.66T 总参数、52.8B 激活、原生 1M 上下文、1,536 个路由专家和 234.7B Engram 条件记忆；River 还声称在 2,304 张 NVIDIA GB300 上把训练 MFU 做到 57.3%。如果这些数字能在独立复核中站住，稀疏模型的瓶颈就会从“算不动”转向“专家能否被及时找到、搬到、复用和保持负载平衡”。

## 先拆开三种规模

River 的公开表格把总参数和激活参数分开：每 token 只激活 52.8B，却保留 2.66T 的参数容量。每层有 1,536 个路由专家，top-16 路由，再配 2 个 shared experts。容量和计算的比例约为 50.4×，这不是简单把 Dense 模型缩小，而是把大部分能力放进低频专家。

这种设计会改变并行策略。计算侧更接近 52.8B active 的矩阵乘，存储和路由侧却要面对完整专家池。训练时，Expert Parallel 的 all-to-all、token dispatch、负载均衡和专家热度决定实际 MFU；推理时，专家权重驻留、prefetch 和跨卡访问决定 P99。仅拿 active 参数估算算力，无法覆盖这些数据移动。

## 62 层和 Engram 把容量再分一次

River-1-Base 的 62 层都使用 Latent MoE，残差路径采用 4-stream DS-mHC；注意力是 3:1 的局部 sliding-window GQA 与全局 projected MLA 混合。官方图还标出 234.7B 参数的 Engram 条件记忆，放在第 1 层和第 30 层。发布页给出的 FP8 KV-cache 体积是每 token 576 B。

这条路线把“记忆”拆成两类：专家承担参数化的条件计算，Engram 负责大规模查表式记忆，注意力则管理上下文状态。好处是长上下文不必把所有历史都变成同等昂贵的 dense attention；代价是系统多了 lookup、缓存、主存容量和一致性问题。Engram 不是免费参数，专家热度和记忆访问还会形成不同的带宽曲线。

## 训练数字很激进，先看证据边界

River 的发布记录称，4 人团队在约 60 天内完成训练，使用 2,304 张 NVIDIA GB300、15.42T tokens，公布的 MFU 为 57.3%，滚动 24 小时 goodput 为 97.7%。官方还估计整次运行消耗约 1.38M GB300 GPU-hours，按示例价格约为 750 万美元。

这些数字很有价值，因为它们把模型、集群规模、MFU 和数据量放在同一张表上；但当前证据仍是 River 自己的公开记录。没有独立的 trace、通信分解、并行配置和重复运行，不能把 57.3% 直接当成其他集群的可复制结果。真正需要追问的是 MFU 的分母、有效 token 定义、专家负载分布、重算比例、checkpoint/恢复开销以及跨节点通信占比。

## 公开评测显示出明确取舍

River 把 River-1-Base 与 DeepSeek-V4-Pro-Base 做了 base-to-base 对比。在其公开表格中，River 的 SWE-bench Verified Func 为 59.91%，对照 44.40%；MATH 4-shot 为 82.18%，对照 71.24%；GPQA Diamond Base 为 57.07%，对照 51.52%；LongBench-v2 256K 为 50.50%，对照 47.71%。这些结果来自 River 的测试设置，且模型是纯 base model，不是 instruction tuning 或 RL 后的聊天模型。

发布页也承认取舍：River 在 SimpleQA 和 TriviaQA 等闭卷事实回忆上落后于 33T-token 的 DeepSeek-V4-Pro-Base；前 20 层仍有 25.5% 的 SwiGLU 单元处于 dormant 状态。对模型选型来说，这说明高稀疏容量更适合代码、数学、科学推理和长文档，不能只看一个综合分数就推导出通用能力全面领先。

## 对训练系统的真正影响

River 这类配置会把 EP 的目标从“把专家矩阵乘摊开”推进到“让专家池像缓存一样工作”。训练端至少要同时观测四件事：

1. **路由通信**：token dispatch 和 combine 的字节数、跨节点比例、尾部 rank、容量因子丢弃率。
2. **专家热度**：每层每专家 token 分布、top-1/top-k 变化、热点专家驻留时间和迁移频率。
3. **Engram 访问**：lookup 命中、主存/HBM 读带宽、随机访问尾延迟，以及它和 A2A、GEMM 的重叠程度。
4. **有效 MFU**：把 padding、重算、通信等待、checkpoint 和故障恢复从“有效训练 token”旁边单独记账。

对昇腾超节点，映射关系很直接但不能照搬 NVIDIA 结论：HBM 放热点专家和活跃 KV，DDR 或远端内存承接冷专家与条件记忆，EP A2A 需要和 token dispatch、GEMM、prefetch 重叠。真正的 GoalContract 应同时写入 active FLOPs、专家迁移字节、A2A P95、负载不均衡和每 token 的 HBM/DDR 流量。

## 结论

River-1-Base 给出的路线是“用极端稀疏把容量做大，再用系统工程把稀疏的代价压住”。2.66T 不是单纯的参数竞赛，52.8B active 也不是完整算力预算；专家池、Engram、KV 和通信共同决定它能否在真实并发下兑现训练效率。当前最值得跟踪的不是下一次总参数刷新，而是 River 是否公开并行配置、trace、端到端服务数据，以及独立团队能否复现它的 MFU 与质量曲线。
