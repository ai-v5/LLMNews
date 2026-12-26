---
title: "AI 日报：Qwen4 开放权重，XPool 给长上下文腾空间，HyperInfraRSI 重算训练效率"
date: 2026-12-05T05:30:00+08:00
summary: "Qwen4 的 4-bit 文件大小不等于常驻内存；两篇系统论文分别拆开了 KV 容量与输出吞吐、训练配方与 MFU。"
section: daily
label: "AI 动态"
tags: ["开源模型","推理","训练系统"]
demo: false
sources:
  - title: "Qwen4 官方模型卡"
    url: "https://huggingface.co/Qwen/Qwen4-35B-A3B"
  - title: "Qwen4 发布记录"
    url: "https://github.com/QwenLM/Qwen4"
  - title: "ggml-org 量化文件"
    url: "https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF"
  - title: "llama.cpp v1.1.1 发布说明"
    url: "https://github.com/ggml-org/llama.cpp/releases/tag/v1.1.1"
  - title: "vLLM：Qwen4 首日支持"
    url: "https://vllm.ai/blog/2026-12-04-qwen4-35b-a3b"
  - title: "XPool 论文 v1"
    url: "https://arxiv.org/html/2612.05921v1"
  - title: "HyperInfraRSI 论文 v1"
    url: "https://arxiv.org/html/2612.05885v1"
  - title: "arXiv 12 月 4 日公开列表"
    url: "https://arxiv.org/list/cs.DC/recent"
  - title: "Google Cloud：GKE 与 Managed Lustre"
    url: "https://cloud.google.com/blog/products/containers-kubernetes/ai-training-and-kv-cache-inference-on-gke-with-managed-lustre"
  - title: "Google Cloud 7 月 KV 卸载基准"
    url: "https://cloud.google.com/blog/topics/developers-practitioners/scaling-llm-inference-multi-node-kv-cache-offloading-with-gke-managed-lustre"
  - title: "Multiverse Computing：Ash 发布与实测"
    url: "https://huggingface.co/blog/MultiverseComputingCAI/ash-a-compact-robot-model"
layout: post
lang: zh-CN
version_of: /2026/12/05/ai-daily-qwen4-xpool-hyperinfrarsi/
permalink: /2026/12/05/ai-daily-qwen4-xpool-hyperinfrarsi/v1/
alternate: /en/2026/12/05/ai-daily-qwen4-xpool-hyperinfrarsi/v1/
---

**今天最值得看：** Qwen4 开放了第一款可下载的权重，但名字里的 A3B 不是显存需求。两篇系统论文也各有一个值得带走的判断：KV 扩容要看多出来的并发能换多少吞吐；训练 MFU 对比要先确认两边做的是同一份工作。

**采集截止：** 北京时间 12 月 5 日 05:30，覆盖此前 24 小时。两篇 arXiv 论文在 12 月 3 日提交，收录按 12 月 4 日公开列表。

## 1. Qwen4 开放首款权重：A3B 不是下载大小

**发生了什么（12 月 4 日）：** Qwen 发布 Apache 2.0 的 Qwen4-35B-A3B，支持图像、视频输入，官方上下文为 1,048,576 tokens。模型卡把参数拆成约 35B 主体（约 3B 激活）、20B n-gram 嵌入和 2B MTP。llama.cpp v1.1.1 已加上该模型支持，也加入了 Amazon Ergo 的 MXFP4 转换。见 [Qwen 模型卡](https://huggingface.co/Qwen/Qwen4-35B-A3B) 和 [llama.cpp 发布说明](https://github.com/ggml-org/llama.cpp/releases/tag/v1.1.1)。

**为什么值得看：** [ggml-org 的文本 Q4_K_M](https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF) 是 36.0 GB 文件，标注常驻权重 21.9 GB，差额主要来自按需读取的嵌入表。21.9 GB 不是整进程峰值或独显最低门槛：上下文缓存、运行缓冲、可选 MTP（另有 1.29 GB 量化文件）和视觉模块都要另算。支持百万上下文也不代表这个长度能在同一台小机器上跑到满意速度。[vLLM 的首日笔记](https://vllm.ai/blog/2026-12-04-qwen4-35b-a3b) 另列了 NVIDIA、AMD 和阿里真武 PPU 的支持情况，不能用 GGUF 路径的内存数字替代其他引擎的部署实测。

## 2. XPool：让 GPU 显存和主机内存各存一份不重叠的主 KV

**发生了什么（12 月 4 日公开列表）：** 腾讯与港科大在 [XPool v1](https://arxiv.org/html/2612.05921v1#S7) 中把主 KV 改为稳态只保留在一个层级，而不是主机留全量、GPU 再留一份热点副本。代价是 GPU 腾位置时，有些旧 KV 要先写回主机，才能读入新的 KV。HY4 可把后一层的交换藏进前一层的 MoE 计算；对每层重算索引的 DeepSeek-V3.2，则将本地槽位查找与注意力融合。

**为什么值得看：** 八卡固定配置下，对同引擎纯 GPU 基线，论文四组长输入负载的最大活跃批量为 2.40–3.44 倍，饱和输出吞吐高 42.0%–62.6%。HY4 的 Code.Debug 是整节点 15,853→25,776 tok/s。另一个 3P1D 消融里，短暂停下大块预填充 KV 导入，给 Decode 写回让路，吞吐比关闭该功能高 14%。这是 GPU HBM 与主机 DRAM 的设计，不是 SSD 结果；饱和吞吐也不是同等尾延迟下的用户吞吐。

## 3. HyperInfraRSI：先固定训练工作量，再问 MFU 涨了多少

**发生了什么（12 月 4 日公开列表）：** [HyperInfraRSI v1](https://arxiv.org/html/2612.05885v1) 用 HyperParallel 的训练轨迹找瓶颈，做数值与路径检查，再关闭 profiler 跑完整优化器更新。在 8 个 die 的 Qwen3.5-9B 实验中，固定 12K、全局批量 16，完整一步由 54.620 s 降到 9.603 s，MFU 由 6.41% 到 36.44%。起点到终点包含多项累积修改，并非单个算子收益。

**为什么值得看：** 256 die 的 763B DeepSeek V4.1 Flash 实验，不能把全量辅助预测锚点的 3.50% 和最后 26.36% 直接相除，因为中途改成每序列采样 1,024 个锚点。固定这个新配方、都取第 9–30 步时，前后才是 22.62%→26.36%，每 die 有效监督吞吐高 16.55%。这是可用于决策的同口径配对，不等于长程收敛验证，也不能将整套优化的收益归给某一项。

## 4. Google Cloud 公布共享存储的训练案例，推理节省数字是旧基准

**发生了什么（12 月 4 日文章）：** [Google Cloud](https://cloud.google.com/blog/products/containers-kubernetes/ai-training-and-kv-cache-inference-on-gke-with-managed-lustre) 报道 Atlassian 用 GKE 和 Managed Lustre 让抢占后重新启动的训练任务挂回同一文件系统，客户称可在约 5 分钟恢复。报道也介绍 Harmonic 让后续训练或离线推理任务直接读取共享的热 checkpoint。

**为什么值得看：** 这里至少有两笔不同的账：训练是并行保存、恢复与免重复搬运；推理是跨节点前缀复用能否比重新算 Prefill 更快。文章所引推理节省超 50% TCO、GPU 小时减少近 60%，来自 [7 月旧基准](https://cloud.google.com/blog/topics/developers-practitioners/scaling-llm-inference-multi-node-kv-cache-offloading-with-gke-managed-lustre)，条件是 48 张 H100、Llama-3.3-70B、50K 输入和 95% 前缀命中。它不是本次新测，不能外推到冷流量或单 token Decode。

## 5. Ash 把机器人模型缩到约 1.5B，能放进 8 GB Jetson

**发生了什么（12 月 4 日）：** [Multiverse Computing](https://huggingface.co/blog/MultiverseComputingCAI/ash-a-compact-robot-model) 发布两款可下载的视觉语言动作模型。Ash-Droid 和 Ash-Libero 分别为 1.51B 和 1.46B 参数，由 3.62B 的 π0.5 变体压缩并微调。团队报告在 8 GB Jetson Orin Nano Super 上，两款用 TensorRT 分别约 230 和 221 ms/决策，原模型在其对照配置下未能装入。商用受各自模型许可证约束。

**为什么值得看：** 对端侧机器人，“本机能跑”先于云端总吞吐。Ash-Droid 在作者用公开代码跑的 MolmoSpaces 上为 30.8%，原 π0.5 DROID 为 20.5%，但增加模拟数据后、未压缩的教师模型已经达到 29.9%。不能把这 10.3 个百分点都归功于压缩，也不能把仿真成功率当成实机安全性。
