---
title: "AI 日报：Amazon Ergo 公开权重，两套异构系统把 Decode 交给专用芯片"
date: 2026-12-02T05:34:00+08:00
last_modified_at: "2026-12-02"
summary: "Ergo 公布 1.1T 总参数与 55B 激活参数，AWS 和 NVIDIA/Cerebras 给出两套异构推理方案；另看 Rubin 云实例可用范围、长上下文训练数值对齐与 RL 分池的步时反例。"
section: daily
label: "AI 系统日报"
tags: [Amazon Ergo, Trainium3SR, Cerebras, Rubin, Megatron, verl]
demo: false
sources:
  - title: "Amazon：Ergo 模型与评测"
    url: "https://www.aboutamazon.com/amazon-ergo"
  - title: "Amazon：Trainium3SR 与 Trainium4"
    url: "https://www.aboutamazon.com/news/aws/aws-trainium3sr-ai-inference-chip"
  - title: "NVIDIA 与 Cerebras：异构推理参考设计"
    url: "https://nvidianews.nvidia.com/news/cerebras-and-nvidia-collaborate-to-accelerate-agentic-inference"
  - title: "AWS：EC2 Rubin 正式可用公告"
    url: "https://aws.amazon.com/about-aws/whats-new/2026/12/amazon-ec2-p7-verarubin-rubin-available/"
  - title: "NVIDIA：Nemotron 4 与开源模型发布节奏"
    url: "https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Open-Models-Advance-Frontier-for-Enterprises-and-Industries/default.aspx"
  - title: "Megatron-LM #9653：All-Gather Context Parallelism"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/9653"
  - title: "verl #8686：单节点多 P/D"
    url: "https://github.com/verl-project/verl/pull/8686"
layout: post
lang: zh-CN
version_of: /2026/12/02/ai-daily-ergo-sram-decode-rubin/
permalink: /2026/12/02/ai-daily-ergo-sram-decode-rubin/v1/
alternate: /en/2026/12/02/ai-daily-ergo-sram-decode-rubin/v1/
---

**资料截止：北京时间 2026 年 12 月 2 日 05:34。** 芯片和模型公告使用发布方标注的 12 月 1 日当地日期，代码合入时间统一换算为北京时间。

## 1. Amazon Ergo：1.1T 总参数，55B 激活，Turbo 报到 2,200 输出 token/s

**发生了什么。** Amazon 发布面向代码与智能体任务的 MoE Ergo，公布 1.1T 总参数、每 token 激活 55B、1M 上下文和 128K 最大输出。权重适用自有的 Amazon Ergo Open-Weights License。标准 Bedrock 路径用 Trainium3，官方报超过 400 输出 token/s；Turbo 将 Trainium3 的 Prefill 与新的 SRAM 芯片的 Decode 串起来，官方报最高 2,200 输出 token/s，处于有限预览。Trainium4 则是独立的 2027 路线，厂商更新了相对 Trainium3 的预期规格：计算 10 倍、内存带宽 5 倍、容量 2 倍。

**为什么重要。** 每 token 激活参数只有总量的约 5%，但部署仍要让全部可路由专家可用。评估异构分池时，要分别问专家权重怎么放、跨池 KV 怎么搬、长上下文下 TPOT 和尾延迟如何。厂商披露的输出速率不直接给出每芯片吞吐、并发下有效吞吐或每 token 成本。Amazon 自报的 96% 预训练 goodput 也不是模型 FLOPs 利用率；其固定损失下的算力效率基于未公开的留出集和估算，不能充当跨实验室统一排行。[模型公告](https://www.aboutamazon.com/amazon-ergo) · [芯片公告](https://www.aboutamazon.com/news/aws/aws-trainium3sr-ai-inference-chip)

## 2. NVIDIA × Cerebras：GB300 做 Prefill，CS-3 做 Decode，KV 走 RoCE

**发生了什么。** 双方宣布多年合作。初始参考设计用 GB300 NVL72 处理输入，Cerebras CS-3 生成 token，NVIDIA Dynamo 负责协调；GPU 侧的 Cerebras KVPortal 以 RoCE RDMA 传递 KV。公告称正在 Cerebras Cloud 实施参考设计，另外探索 NVLink Fusion 和 MGX。后两项不是当前已部署的数据路径。

**为什么重要。** 这让异构 Decode 的问题从芯片规格表转成可测的交接：Prefill 完成后要先把 KV 转为对端可用形式，再把数据传过去，Decode 才能继续。批量、上下文长度、KV 精度和跨轮复用都会改变这笔成本。当前公告没有给出可复核的同模型同 SLO 数据，不能拿它与 Ergo Turbo 的宣传数字直接排名。[合作与参考设计公告](https://nvidianews.nvidia.com/news/cerebras-and-nvidia-collaborate-to-accelerate-agentic-inference)

## 3. AWS Rubin 正式可用：72 卡和 8 卡的开放区域、基线都不同

**发生了什么。** EC2 P7-VeraRubin 在弗吉尼亚北部提供 72-GPU 单 NVLink 域 UltraServer，P7-Rubin 在俄勒冈提供 8-GPU 实例，均走 EC2 Capacity Blocks for ML。AWS 对 72 卡用 P6e-GB300 UltraServer 做基线，给出 2.3 倍 GPU 算力、2.4 倍 GPU 内存带宽；8 卡用 P6-B300，分别为 2.6 倍和 2 倍。

**为什么重要。** Rubin 多了一条公开采购与跑基准的路径。选型应把单 NVLink 域、跨域互联和云上可买容量分开。两套倍数的参照不同，也不能直接代入大模型实测 MFU、每卡有效带宽或端到端加速比。[AWS EC2 正式可用公告](https://aws.amazon.com/about-aws/whats-new/2026/12/amazon-ec2-p7-verarubin-rubin-available/)

## 4. Nemotron 4 Super 公布路线，权重仍待发布

**发生了什么。** NVIDIA 在 GTC 华盛顿宣布 Nemotron 4 系列，Super 预计 2027 年初率先推出，随后还有 Ultra、Lightning。面向代理快速决策的 Nemotron 3.5 Decision 计划 12 月中旬发布。新闻稿对 Super 给出最高 5 倍吞吐的说法，但没有在该公告中给出足够细的同条件复测设置。

**为什么重要。** 长上下文下同时提高每 GPU 用户数与保持任务质量，是比单请求短输出更有用的目标。等模型和配方可用后，再按同等正确率、上下文与延迟约束测并发和吞吐；本次先记路线，不把预告算作开放权重交付。[NVIDIA GTC 公告](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Open-Models-Advance-Frontier-for-Enterprises-and-Industries/default.aspx)

## 5. Megatron：改 CP 后，受支持路径的前向可以与 CP1 逐位相同

**发生了什么。** 北京时间 12 月 1 日 09:59，Megatron 合入 #9653，允许 batch-invariant 模式启用受限的 All-Gather CP。TE ≥2.20、FA4、常规 softmax 路径中，Q 保持分片，K/V 按 CP 组收齐，每个本地 Q 块用一次不拆分的 FA4 调用处理因果前缀。作者在适用的混合模型切片验证 CP2/4 前向与同 TP 的 CP1 逐位一致；跨 CP 反向梯度验证是容差比较，固定 CP 下的反复执行逐位一致是另一项测试。

**为什么重要。** 训推对齐可以先固定模型权重、输入、专家路由、TP 与内核，再单独改 CP，确定 log-prob 偏差是否从注意力执行出现。全量收集 K/V 带来通信和缓冲代价；256K 测试是三层 Nano 形态切片，没有同序列长度 CP1 对照，不是完整模型或任意注意力类型的性能与一致性证明。[Megatron #9653](https://github.com/NVIDIA/Megatron-LM/pull/9653)

## 6. verl：报表吞吐最高的分池，RL 整步反而最慢

**发生了什么。** 北京时间 12 月 1 日 13:48，verl 合入 #8686，为 Ascend 增加单节点多 P/D、MooncakeConnectorV1 与训练 rank 到引擎的映射。作者在 16 NPU A3 节点测试 Qwen3.5-35B-A3B 与 SWE-ReBench。1P3D 的表列吞吐最高，从共置的 58.5 到 68.9 tokens/s/die，但平均步时从 39.8 分钟上升到 52.5 分钟；生成阶段均值也从 34.7 增至 48.6 分钟。2P2D 为 43.7 分钟，1P2D 为 38.0 分钟。

**为什么重要。** 这个案例说明局部吞吐不能替代 RL 交付速率。部署配比评估建议同时记有效 rollout tokens/s、完成轨迹数、P/D 等待与交接时延、沙盒和训练等待、权重同步及整步完成时间。公开表未交代所有方案完全同等的活跃资源预算，也没有隔离瓶颈，不能据此认定 1P2D 普遍最佳。[verl #8686 的结果与配置](https://github.com/verl-project/verl/pull/8686)
