---
title: "AI 日报：Amazon 公开 Ergo 权重，两套异构系统把 Decode 交给专用芯片"
date: 2026-12-02T05:34:00+08:00
last_modified_at: "2026-12-22"
summary: "Ergo 公布 1.1T 总参数与 55B 激活参数，AWS 和 NVIDIA/Cerebras 各自给出异构推理方案；另看 Rubin 云实例可用范围、Megatron 跨 CP 前向逐位对齐与 verl 分池的步时反例。"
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
---

芯片与模型公告采用发布方标注的 12 月 1 日当地时间，代码合入时间统一换算为北京时间。

## 1. Amazon Ergo：1.1T/55B 稀疏 MoE，Turbo 路径报到 2,200 输出 token/s

Amazon 发布了面向代码与智能体任务的 MoE 模型 Ergo，适用自有的 Amazon Ergo Open-Weights License：1.1T 总参数、每 token 激活 55B（约 5%）、1M 上下文、128K 最大输出。标准 Bedrock 路径跑在 Trainium3 上，官方报超过 400 输出 token/s；有限预览中的 Turbo 路径把 Trainium3 的 Prefill 接到新 SRAM 芯片的 Decode 上，报到最高 2,200 输出 token/s。Trainium4 则是独立的 2027 年路线图，AWS 更新了相对 Trainium3 的预期规格：计算 10 倍、内存带宽 5 倍、容量 2 倍。

每 token 只激活约 5% 参数，线上部署仍得让所有可路由专家常驻可用。评估这类异构分池，我会紧盯三个问题：专家权重放哪、跨池 KV 怎么搬、长上下文下的 TPOT 和尾延迟如何。官方披露的只是输出速率，每芯片吞吐、并发有效吞吐和单 token 成本得另外测算。公告自报的 96% 指预训练 goodput，与模型 FLOPs 利用率（MFU）分开计算；固定损失下的算力效率依赖未公开留出集与估算，跨实验室横向排行得等公开统一的基准。[模型公告](https://www.aboutamazon.com/amazon-ergo) · [芯片公告](https://www.aboutamazon.com/news/aws/aws-trainium3sr-ai-inference-chip)

## 2. NVIDIA × Cerebras：GB300 做 Prefill，CS-3 做 Decode，KV 走 RoCE

NVIDIA 和 Cerebras 宣布多年合作。初始参考设计由 GB300 NVL72 处理输入、Cerebras CS-3 生成 token、NVIDIA Dynamo 负责协调，GPU 侧的 Cerebras KVPortal 经 RoCE RDMA 传递 KV。这套设计目前正在 Cerebras Cloud 上实施。双方同时在探索 NVLink Fusion 和 MGX，这两条路径留在后续规划里，尚未进入当前部署的数据面。

这份方案把异构 Decode 的难点落到了可测量的交接环节：Prefill 完成后，先把 KV 转成对端可用格式，再跨网传过去，Decode 才能接棒。批量、上下文长度、KV 精度和跨轮复用都会直接改变这笔成本。公告目前停留在架构与合作层面，想拿它跟 Ergo Turbo 的宣传数字排座次，得先拿到同模型、同 SLO 的可复核实测。[合作与参考设计公告](https://nvidianews.nvidia.com/news/cerebras-and-nvidia-collaborate-to-accelerate-agentic-inference)

## 3. AWS Rubin 正式可用：72 卡和 8 卡各用一套基线

Rubin 多了一条公开采购和跑基准的渠道。EC2 P7-VeraRubin 在弗吉尼亚北部开放 72-GPU 单 NVLink 域 UltraServer，P7-Rubin 在俄勒冈开放 8-GPU 实例，两者均走 EC2 Capacity Blocks for ML。AWS 给了两组规格倍数：72 卡对标 P6e-GB300 UltraServer，GPU 算力 2.3 倍、内存带宽 2.4 倍；8 卡对标 P6-B300，分别为 2.6 倍和 2 倍。

两套倍数的参照系不同，读数字时得拆开看。选型建议把三项分开核实：单 NVLink 域能力、跨域互联、云上实际可买到的容量。标称倍数反映硬件代际纸面增量，大模型真实能拿到的 MFU、单卡有效带宽和端到端加速比，必须上机实测。[AWS EC2 正式可用公告](https://aws.amazon.com/about-aws/whats-new/2026/12/amazon-ec2-p7-verarubin-rubin-available/)

## 4. Nemotron 4 Super 公布路线图，权重仍待落地

NVIDIA 在 GTC 华盛顿公布了 Nemotron 4 系列路线：Super 预计 2027 年初首发，之后跟进 Ultra 和 Lightning。面向代理快速决策的 Nemotron 3.5 Decision 计划在 12 月中旬发布。新闻稿给 Super 标了最高 5 倍吞吐，但没附上可供复测的同条件配置。

长上下文场景里，保住任务质量同时拉高每 GPU 并发用户数，比单请求短输出跑分实在得多。这份公告目前记入路线图跟踪；等模型和配方放出，再在同等正确率、上下文长度与延迟约束下实测并发和吞吐。[NVIDIA GTC 公告](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Open-Models-Advance-Frontier-for-Enterprises-and-Industries/default.aspx)

## 5. Megatron #9653：受限路径下改 CP，前向与 CP1 逐位一致

北京时间 12 月 1 日 09:59，Megatron 合入 #9653，允许 batch-invariant 模式启用受限的 All-Gather CP。在 TE ≥2.20、FA4 和常规 softmax 路径中，Q 保持分片，K/V 在 CP 组内收齐，每个本地 Q 块通过一次不拆分的 FA4 调用处理因果前缀。作者在适用的混合模型切片上测出 CP2/4 前向与同 TP 的 CP1 逐位一致；跨 CP 反向梯度采用容差对比，固定 CP 下的反复执行逐位一致则是另一项独立测试。

这对训推对齐排障很实用：固定权重、输入、专家路由、TP 和内核，单独改 CP，就能判断 log-prob 偏差是不是出在注意力执行上。全量收集 K/V 会增加通信和缓冲开销；256K 测试跑在三层 Nano 形态切片上，未设同序列长度的 CP1 对照，扩大到完整模型或其他注意力类型前需补做相应验证。[Megatron #9653](https://github.com/NVIDIA/Megatron-LM/pull/9653)

## 6. verl #8686：表列吞吐最高的 1P3D，RL 整步反而最慢

北京时间 12 月 1 日 13:48，verl 合入 #8686，为 Ascend 补上单节点多 P/D、MooncakeConnectorV1 及训练 rank 到引擎的映射。作者在单台 16 NPU A3 节点上测了 Qwen3.5-35B-A3B 和 SWE-ReBench，出现了一个反例：

| 配置 | 表列吞吐（tokens/s/die） | 生成阶段均值（分钟） | 平均步时（分钟） |
| --- | ---: | ---: | ---: |
| 共置 | 58.5 | 34.7 | 39.8 |
| 1P3D | 68.9 | 48.6 | 52.5 |
| 2P2D | — | — | 43.7 |
| 1P2D | — | — | 38.0 |

1P3D 局部吞吐冲到最高（68.9 tokens/s/die），整步时间却从共置的 39.8 分钟拉长到 52.5 分钟，生成阶段均值也从 34.7 分钟涨到 48.6 分钟。局部吞吐漂亮，照样会拖慢 RL 交付速率。

评估 P/D 配比，建议同时盯住有效 rollout tokens/s、完成轨迹数、P/D 等待与交接时延、沙盒与训练等待、权重同步以及整步完成时间。公开表只列出了当前观测数据，各方案的活跃资源预算是否完全一致、具体瓶颈落在哪里有待进一步拆解；1P2D 在这组数据里步时最短，跨负载推广前需先核实预算并定位瓶颈。[verl #8686 的结果与配置](https://github.com/verl-project/verl/pull/8686)
