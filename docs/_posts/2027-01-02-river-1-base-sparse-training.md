---
title: "River-1-Base 的核心赌注：2.66T 容量由 52.8B 激活驱动"
date: 2027-01-02T07:30:00+08:00
summary: "River-1-Base 把容量、每 token 计算和长上下文状态拆成三条路径，真正的系统考验落在专家驻留、Engram 访问、路由通信和负载均衡。"
section: explainer
label: "模型系统 / MoE"
tags: [River-1-Base, MoE, Engram, MFU, 训练系统]
demo: false
sources:
  - title: "River-1-Base 官方技术发布"
    url: "https://river.ai/river-1-base"
  - title: "River-1-Base Hugging Face 模型"
    url: "https://huggingface.co/riverai-org/River-1-Base"
editorial_version: v2
---

River-1-Base 的价值在于它把三个尺度拆开：**2.66T** 总参数、**52.8B** 每 token 激活和 1M 上下文。再加上 1,536 个路由专家与 234.7B Engram 条件记忆，模型的主要难题已经从矩阵乘规模转向专家如何被找到、搬运、缓存并保持均衡。

## 2.66T 容量由 52.8B 计算驱动

River 的规格表显示，每层有 1,536 个路由专家，每个 token 取 top-16，并配 2 个 shared experts。总参数 2.66T 与激活参数的比例约为 50.4×。计算路径接近 52.8B active，存储和路由却仍要管理完整专家池。

训练端因此要把 Expert Parallel 的 all-to-all、token dispatch、负载均衡和专家热度一起算进 MFU；推理端则要盯住专家驻留、预取、跨卡访问和 P99。只按 active 参数估算 FLOPs，会漏掉决定实际吞吐的搬运成本。

## 62 层与 Engram、混合注意力和 KV 各管一段状态

River-1-Base 有 62 层 Latent MoE，这些层采用 4-stream DS-mHC 残差路径，注意力按 3:1 混合局部 sliding-window GQA 与全局 projected MLA。官方架构图把 234.7B Engram 条件记忆放在第 1 层和第 30 层，并给出 FP8 KV-cache **576 B/token**。

River 由此形成三种状态：专家负责条件计算，Engram 负责大规模查表式记忆，注意力维护上下文。长上下文可以少走一些昂贵的 dense attention，但 lookup、缓存层级、主存容量和一致性也成为新的系统变量。Engram 访问的随机性，和专家热度的带宽曲线并不相同。

## 57.3% MFU 需要继续拆账

River 公开记录称，4 人团队约 60 天完成训练，使用 2,304 张 NVIDIA GB300 和 15.42T tokens；训练记录仍指向 2,304 张 NVIDIA GB300，MFU 57.3%，滚动 24 小时 goodput 97.7%。发布页还估算约 1.38M GB300 GPU-hours，示例总成本约 750 万美元。

这组数字把模型、集群、数据量和效率放到了一起，参考价值很高；证据仍来自 River 自己的记录。没有公开 trace、通信分解、并行配置与重复运行，57.3% 还不能直接迁移到别的集群。下一步应追问 MFU 分母、有效 token、专家负载分布、重算、checkpoint/恢复和跨节点通信占比。

## 质量结果和能力边界同时看

River-1-Base 在自家 base-to-base 表格中报告：SWE-bench Verified Func **59.91%** 对 DeepSeek-V4-Pro-Base 的 **44.40%**，MATH 4-shot **82.18%** 对 **71.24%**，GPQA Diamond Base **57.07%** 对 **51.52%**，LongBench-v2 256K **50.50%** 对 **47.71%**。比较使用 River 公布的相同 harness，模型本身是纯 base model，还没有 instruction tuning 或 RL。

发布页也写出两个限制：SimpleQA、TriviaQA 等闭卷回忆落后于 33T-token 的 DeepSeek-V4-Pro-Base，前 20 层仍有 **25.5%** 的 SwiGLU 单元 dormant。公开结果更支持“代码、数学、科学推理和长文档是强项”，撑不起通用能力全面领先的结论。

## 对训练平台，专家池就是新的缓存系统

这类模型的 EP 目标已经从摊平专家矩阵乘，扩展到让专家池像缓存一样工作。训练与推理至少要把四组数据放在一张表里：

1. **路由通信**：token dispatch/combine 字节数、跨节点比例、尾部 rank、容量因子丢弃率。
2. **专家热度**：每层每专家 token 分布、top-1/top-k 波动、热点驻留时间和迁移频率。
3. **Engram 访问**：lookup 命中、HBM/主存读带宽、随机访问尾延迟，以及与 A2A、GEMM 的重叠。
4. **有效 MFU**：padding、重算、通信等待、checkpoint 和故障恢复单独记账。

映射到昇腾超节点时，HBM 可放热点专家和活跃 KV，DDR 或远端内存承接冷专家与条件记忆，EP A2A 要和 dispatch、GEMM、prefetch 做重叠。验收合同应同时写 active FLOPs、专家迁移字节、A2A P95、负载不均衡和每 token 的 HBM/DDR 流量。

## 最值得追的验证项

River-1-Base 的路线是用极端稀疏换容量，再用系统工程压住稀疏代价。2.66T 不是完整算力预算，52.8B active 也不是完整内存预算；专家池、Engram、KV 和通信共同决定真实并发下的效率。下一步关键证据是公开并行配置和 trace、端到端服务数据，以及独立团队能否复现 MFU 与质量曲线。
