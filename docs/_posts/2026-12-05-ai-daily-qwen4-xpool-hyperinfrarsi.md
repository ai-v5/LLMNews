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
editorial_version: v2
last_modified_at: '2026-12-26'
---


**今天最值得看：** Qwen4 开放了第一款可下载的权重，但名字里的 A3B 不是显存需求。同日两篇系统论文各给了一条实在的评估准则：KV 扩容要换算成多出来的输出吞吐，训练 MFU 对比前得先确认两边干的是同一份活。

**采集截止：** 北京时间 12 月 5 日 05:30，覆盖此前 24 小时。两篇 arXiv 论文在 12 月 3 日提交，收录按 12 月 4 日公开列表。

## 1. Qwen4 开放首款权重：A3B 不是下载大小

12 月 4 日，Qwen 以 Apache 2.0 协议发布了 Qwen4-35B-A3B，支持图像和视频输入，官方上下文长度 1,048,576 tokens。模型卡把参数拆成三块：约 35B 主体（约 3B 激活）、20B n-gram 嵌入和 2B MTP。llama.cpp v1.1.1 已加上该模型支持，也加入了 Amazon Ergo 的 MXFP4 转换。见 [Qwen 模型卡](https://huggingface.co/Qwen/Qwen4-35B-A3B) 和 [llama.cpp 发布说明](https://github.com/ggml-org/llama.cpp/releases/tag/v1.1.1)。

[ggml-org 的文本 Q4_K_M](https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF) 文件有 36.0 GB，标注常驻权重 21.9 GB，差额主要来自按需读取的嵌入表。21.9 GB 不是整进程峰值或独显最低门槛：上下文缓存、运行缓冲、可选 MTP（另有 1.29 GB 量化文件）和视觉模块都要另算。支持百万上下文也不代表这个长度能在同一台小机器上跑到满意速度。[vLLM 的首日笔记](https://vllm.ai/blog/2026-12-04-qwen4-35b-a3b) 另列了 NVIDIA、AMD 和阿里真武 PPU 的支持情况，不能用 GGUF 路径的内存数字替代其他引擎的部署实测。

## 2. XPool：让 GPU 显存和主机内存各管一份主 KV

**发生了什么（12 月 4 日公开列表）：** 腾讯与港科大在 [XPool v1](https://arxiv.org/html/2612.05921v1#S7) 中把主 KV 改为稳态只保留在一个层级，而不是主机留全量、GPU 再留一份热点副本。腾槽位的代价是，部分旧 KV 必须先写回主机，GPU 才能读入新的 KV。为了藏住搬运开销，HY4 把下一层的交换重叠进前一层的 MoE 计算；每层重算索引的 DeepSeek-V3.2，则把本地槽位查找与注意力融合在一起。

**为什么值得看：** 八卡固定配置下，对同引擎纯 GPU 基线，论文四组长输入负载的最大活跃批量为 2.40–3.44 倍，饱和输出吞吐高 42.0%–62.6%。HY4 的 Code.Debug 是整节点 15,853→25,776 tok/s。另一组 3P1D 消融里，短暂暂停大块预填充 KV 导入、给 Decode 写回让路，吞吐比关闭该机制高 14%。这是 GPU HBM 与主机 DRAM 的设计，不是 SSD 结果；饱和吞吐也不是同等尾延迟下的用户吞吐。

## 3. HyperInfraRSI：先固定训练工作量，再谈 MFU

同样出自 12 月 4 日公开列表，[HyperInfraRSI v1](https://arxiv.org/html/2612.05885v1) 用 HyperParallel 的训练轨迹定位瓶颈，先做数值与执行路径检查，再关闭 profiler 计时完整的优化器更新。在 8 个 die 的 Qwen3.5-9B 实验中，固定 12K 序列长度和全局批量 16，单步耗时从 54.620 s 压到 9.603 s，MFU 从 6.41% 升到 36.44%。起点到终点包含多项累积修改，并非单个算子收益。

**为什么值得看：** 256 die 的 763B DeepSeek V4.1 Flash 实验，不能把全量辅助预测锚点的 3.50% 和最后 26.36% 直接相除，因为中途改成每序列采样 1,024 个锚点。固定新配方、同取第 9–30 步配对比较，MFU 才是 22.62%→26.36%，每 die 有效监督吞吐提升 16.55%。这是可用于决策的同口径配对，不等于长程收敛验证，也不能将整套优化的收益归给某一项。

## 4. Google Cloud 公布共享存储的训练案例，推理节省数字是旧基准

12 月 4 日，[Google Cloud](https://cloud.google.com/blog/products/containers-kubernetes/ai-training-and-kv-cache-inference-on-gke-with-managed-lustre) 披露了两个 GKE 加 Managed Lustre 的客户案例：Atlassian 让抢占后重启的训练任务重新挂回同一文件系统，客户称约 5 分钟即可恢复；Harmonic 则让后续训练或离线推理直接读取共享的热 checkpoint。

**为什么值得看：** 这里至少有两笔不同的账：训练是并行保存、恢复与免重复搬运；推理是跨节点前缀复用能否比重新算 Prefill 更快。文章所引推理节省超 50% TCO、GPU 小时减少近 60%，来自 [7 月旧基准](https://cloud.google.com/blog/topics/developers-practitioners/scaling-llm-inference-multi-node-kv-cache-offloading-with-gke-managed-lustre)，条件是 48 张 H100、Llama-3.3-70B、50K 输入和 95% 前缀命中。它不是本次新测，不能外推到冷流量或单 token Decode。

## 5. Ash 把机器人模型压到 1.5B 左右，塞进 8 GB Jetson

**发生了什么（12 月 4 日）：** [Multiverse Computing](https://huggingface.co/blog/MultiverseComputingCAI/ash-a-compact-robot-model) 发布两款可下载的视觉语言动作模型。Ash-Droid 和 Ash-Libero 分别为 1.51B 和 1.46B 参数，由 3.62B 的 π0.5 变体压缩并微调。团队报告在 8 GB Jetson Orin Nano Super 上，两款用 TensorRT 分别约 230 和 221 ms/决策，原模型在其对照配置下未能装入。商用受各自模型许可证约束。

**为什么值得看：** 对端侧机器人，“本机能跑”先于云端总吞吐。看效果数字时要把功劳分清楚：作者用公开代码在 MolmoSpaces 上测得 Ash-Droid 为 30.8%，原 π0.5 DROID 为 20.5%，但加上模拟数据后、未压缩的教师模型就已经拿到 29.9%。不能把这 10.3 个百分点都归功于压缩，也不能把仿真成功率当成实机安全性。
