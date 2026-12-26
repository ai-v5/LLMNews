---
title: "AI 日报：Qwen4 开放首款权重，XPool 重排 KV 分层，HyperInfraRSI 固定工作量比 MFU"
date: 2026-12-05T05:30:00+08:00
summary: "Qwen4 的 4-bit 下载体积远大于常驻权重；两篇新论文分别把 KV 容量换算成输出吞吐，并在固定配方下对比训练 MFU。"
last_modified_at: "2026-12-22"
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
---

Qwen4 开放了第一款可下载权重，不过名字里的 A3B 只代表激活参数量，配显存得看另外几笔账。同日两篇系统论文各给了一条实在的评估准则：KV 扩容要换算成多出来的输出吞吐，训练 MFU 对比前得先确认两边干的是同一份活。

本期覆盖北京时间 12 月 5 日 05:30 之前的 24 小时；两篇 arXiv 论文提交于 12 月 3 日，按 12 月 4 日公开列表收录。

## 1. Qwen4 开放首款权重：A3B 和常驻内存是两码事

12 月 4 日，Qwen 以 Apache 2.0 协议发布了 Qwen4-35B-A3B，支持图像和视频输入，官方上下文长度 1,048,576 tokens。模型卡把参数拆成三块：约 35B 主体（约 3B 激活）、20B n-gram 嵌入和 2B MTP。[llama.cpp v1.1.1](https://github.com/ggml-org/llama.cpp/releases/tag/v1.1.1) 已同步加上该模型支持，并引入 Amazon Ergo 的 MXFP4 转换；完整规格见 [Qwen 模型卡](https://huggingface.co/Qwen/Qwen4-35B-A3B)。

配机器前，先把文件大小和常驻内存拆开看。[ggml-org 的文本 Q4_K_M](https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF) 文件有 36.0 GB，标注常驻权重 21.9 GB，差额主要来自按需读取的嵌入表。这 21.9 GB 算的只是常驻权重，还得给上下文缓存、运行缓冲、可选 MTP（另有 1.29 GB 量化文件）和视觉模块另留空间。官方虽给了百万上下文，小机器上能跑出多少速度，还是得看实际显存余量和带宽。如果部署走的是 [vLLM 首日支持](https://vllm.ai/blog/2026-12-04-qwen4-35b-a3b) 列出的 NVIDIA、AMD 或阿里真武 PPU 路径，建议直接看对应引擎的实测内存，别把 GGUF 的数字照搬过去。

## 2. XPool：让 GPU 显存和主机内存各管一份主 KV

按 12 月 4 日公开列表，腾讯与港科大在 [XPool v1](https://arxiv.org/html/2612.05921v1#S7) 里改写了 KV 分层策略：稳态下每份主 KV 只保留在一个层级，省掉了“主机留全量、GPU 再留一份热点副本”的双份占用。腾槽位的代价是，部分旧 KV 必须先写回主机，GPU 才能读入新的 KV。为了藏住搬运开销，HY4 把下一层的交换重叠进前一层的 MoE 计算；每层重算索引的 DeepSeek-V3.2，则把本地槽位查找与注意力融合在一起。

这套方案针对的是 GPU HBM 与主机 DRAM 之间的数据调度。八卡固定配置下，对比同引擎纯 GPU 基线，四组长输入负载的最大活跃批量扩大到 2.40–3.44 倍，饱和输出吞吐高出 42.0%–62.6%。批量拉升两三倍，实际多吐出来的饱和吞吐在四到六成左右，仍是实在的整节点收益。具体到 HY4 的 Code.Debug，整节点吞吐从 15,853 tok/s 升至 25,776 tok/s。另一组 3P1D 消融里，短暂暂停大块预填充 KV 导入、给 Decode 写回让路，吞吐比关闭该机制高 14%。这里报的是系统跑满时的饱和吞吐；线上如果卡尾延迟，评估时要在同等尾延迟下单独看用户吞吐。

## 3. HyperInfraRSI：先固定训练工作量，再谈 MFU

同样出自 12 月 4 日公开列表，[HyperInfraRSI v1](https://arxiv.org/html/2612.05885v1) 用 HyperParallel 的训练轨迹定位瓶颈，先做数值与执行路径检查，再关闭 profiler 计时完整的优化器更新。在 8 个 die 的 Qwen3.5-9B 实验中，固定 12K 序列长度和全局批量 16，单步耗时从 54.620 s 压到 9.603 s，MFU 从 6.41% 升到 36.44%。这个首尾跨度来自多项改动叠加，按整套优化来看更准确。

更有参考价值的是 256 die 的 763B DeepSeek V4.1 Flash 实验。起点全量辅助预测锚点的 MFU 是 3.50%，中途训练配方改为每序列采样 1,024 个锚点，终点 26.36% 和起点做的已经是不同工作量。固定新配方、同取第 9–30 步配对比较，MFU 才是 22.62%→26.36%，每 die 有效监督吞吐提升 16.55%。做性能决策时，我会直接盯住这组配对数字；至于整套优化拆开各自贡献多少、模型长程收敛是否稳妥，需要另开消融和长跑验证。

## 4. Google Cloud 晒出共享存储训练案例，推理节省沿用 7 月旧基准

12 月 4 日，[Google Cloud](https://cloud.google.com/blog/products/containers-kubernetes/ai-training-and-kv-cache-inference-on-gke-with-managed-lustre) 披露了两个 GKE 加 Managed Lustre 的客户案例：Atlassian 让抢占后重启的训练任务重新挂回同一文件系统，客户称约 5 分钟即可恢复；Harmonic 则让后续训练或离线推理直接读取共享的热 checkpoint。

评估这类方案，训练和推理得分开算账。训练买的是并行保存、快速恢复以及免去重复搬运；推理要看跨节点复用前缀是否比重新跑 Prefill 更划算。文里引用的“TCO 省超 50%、GPU 小时减少近 60%”，出处是 [7 月的旧基准](https://cloud.google.com/blog/topics/developers-practitioners/scaling-llm-inference-multi-node-kv-cache-offloading-with-gke-managed-lustre)，条件为 48 张 H100、Llama-3.3-70B、50K 输入和 95% 前缀命中率。这些收益吃的是长输入和高命中率；遇到冷流量或单 token Decode 占大头的线上负载，得按自己的流量结构重新算账。

## 5. Ash 把机器人模型压到 1.5B 左右，塞进 8 GB Jetson

12 月 4 日，[Multiverse Computing](https://huggingface.co/blog/MultiverseComputingCAI/ash-a-compact-robot-model) 发布两款可下载的视觉语言动作模型：Ash-Droid（1.51B 参数）和 Ash-Libero（1.46B 参数），均由 3.62B 的 π0.5 变体压缩并微调而来。在 8 GB Jetson Orin Nano Super 上用 TensorRT 跑，两款分别约 230 ms 和 221 ms/决策，原模型在其对照配置下装不下。商用前要对照各自模型的许可证条款。

对端侧机器人来说，本机能跑起来比云端总吞吐更要紧。看效果数字时要把功劳分清楚：作者用公开代码在 MolmoSpaces 上测得 Ash-Droid 为 30.8%，原 π0.5 DROID 为 20.5%，但加上模拟数据后、未压缩的教师模型就已经拿到 29.9%。从 20.5% 到 30.8% 这 10.3 个百分点，大部分得记在新增模拟数据账上。上面报的也是仿真成功率，真正上机前还得另过一轮实机安全性验证。
