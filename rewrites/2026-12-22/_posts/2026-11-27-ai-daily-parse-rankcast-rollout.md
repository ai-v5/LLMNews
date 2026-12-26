---
layout: post
title: "AI 日报 11/27：Nemotron 文档解析提速，MoE 推理按阶段重排路由"
date: 2026-11-27T05:34:28+08:00
last_modified_at: "2026-12-22"
summary: "五条公开进展：NVIDIA 为 Nemotron Parse 放出数据与 DFlash2，昇腾测试 DeepSeek V4.1 紧凑 KV 布局，两篇论文重排 MoE 路由与流水线推理，Libtt 跑通四卡 GRPO 闭环。"
section: daily
label: "AI 动态"
tags: [Nemotron, DeepSeek, 昇腾, MoE, 强化学习, 推理系统]
demo: false
sources:
  - title: "NVIDIA：Nemotron 3.5 Parse 数据、训练配方和 DFlash2"
    url: "https://huggingface.co/blog/nvidia/building-on-nemotron-35-parse-open-data-fine-tunin"
  - title: "vLLM Ascend PR #23397：DeepSeek V4.1 Flash KV 布局"
    url: "https://github.com/vllm-project/vllm-ascend/pull/23397"
  - title: "RankCast v1"
    url: "https://arxiv.org/html/2611.33542v1"
  - title: "PipeAxes v1"
    url: "https://arxiv.org/html/2611.34615v1#S7"
  - title: "Libtt v1：Miles 强化学习实验"
    url: "https://arxiv.org/pdf/2611.34273v1#page=18"
---

本期汇总北京时间 11 月 27 日 05:34 前 24 小时内的公开进展。预印本按首次公告日期计，工程 PR 记录的是贡献者自测结果。

## 1. NVIDIA 为 Nemotron 3.5 Parse 放出合成数据、微调配方和 DFlash2

11 月 26 日，NVIDIA 为既有的 Nemotron 3.5 Parse 补充了配套资料，模型权重沿用现有一代。在作者的开发 checkpoint 对照里，加上 GRPO 后，触发重复检测的页面从 126 页降到 29 页，撞到 9,000 token 上限的页面从 185 页降到 35 页，总体分数从 66.24 升到 71.38。这组对照基于开发 checkpoint，衡量的是配方本身的增益，与最终发布模型是两码事。

推理端跑在单张 H200（BF16）上，拿同样的 2,078 页做单次解析，基线是关闭投机解码的 Parse 3.5。DFlash2 在并发 1 和 512 下分别拿到 **7.62×** 和 **1.52×** 页吞吐；32 token 草稿设置下，平均接收约 14 个草稿 token。文档解析输出高度结构化、长度也够长，给投机解码留出了空间；并发拉到 512 后增益明显收敛，评估高负载容量得看饱和档数字。做选型时，建议把正确解析页/s、结构校验失败率和尾延迟摆在一起看。[NVIDIA 发布说明及方法](https://huggingface.co/blog/nvidia/building-on-nemotron-35-parse-open-data-fine-tunin)

## 2. 昇腾 KV 排布测试：DeepSeek V4.1 Flash 多接了请求，单路 decode 反而变慢

11 月 26 日，vLLM Ascend 公开了 PR #23397。贡献者在 8 张 910B3（TP4 × DP2、EP8）上测试 DeepSeek-V4.1-Flash-1017-W4A8，KV 用 BF16，每个 worker 人为卡到 256 MiB。压测打并发 8，轮换 16K 前缀，每个请求生成 32 token。在同一个 fork 修订上对照，新布局把历史 KV 每个 block ID 的预留从 540,928 B 降到 369,280 B，滑窗组每 ID 的层数也跟着变了，实际省出多少容量取决于两类状态的占比。

| 轮换前缀，两轮合计 | 原布局 | Block-outer |
| --- | ---: | ---: |
| 总输出吞吐 | 6.45 tok/s | 7.81 tok/s |
| P95 TTFT | 32.35 s | 26.10 s |
| 平均 TPOT | 373 ms | 411 ms |

峰值执行并发从 4 升到 6，平均排队缩短了约 7 秒。原因很直接：这波 21% 的吞吐上涨和 TTFT 下降，靠的是 KV 紧凑化多塞进了并发、少了排队等待，单路 decode 本身反而变慢了（平均 TPOT 从 373 ms 涨到 411 ms）。单固定前缀、近全命中的对照跑了两轮，结果不一致；文中另一处约 128K 的容量数字则是换了另一套 KV 预算估算出来的。目前 PR 测的还是这组 910B3 设定，端到端 P/D、A3 硬件和任务质量都待补测。接入前建议换成真实 KV 预算和前缀局部性，卡住 TTFT/TPOT 门槛再重算有效吞吐。[PR #23397 与实验版本](https://github.com/vllm-project/vllm-ascend/pull/23397)

## 3. RankCast：Prefill 平衡 token，Decode 平衡活跃专家

11 月 26 日，arXiv cs.DC 公告发布 RankCast v1。作者在 SGLang 和 DeepEP 上做了阶段感知路由：先保住路由器最确定的一部分专家，其余槽位再从候选里挑。Prefill 阶段优先压低最忙 EP rank 的 token 负载；中等批量 decode 阶段则优先减少该 rank 需要读取的不同专家数。这种做法直接改动了 token 选哪些专家，有别于保留原路由、只重排专家副本的方案。

在论文的 Qwen3-235B-A22B（EP8）和 Qwen3.5-397B-A17B（EP16）配置里，最忙 rank 的 prefill 超额负载降了超过 75%，输入吞吐最高提升 19%，decode TPOT 最多下降 10%，质量损失低于 1 个百分点。真要启用，我会先复测四项指标：路由改写比例、按任务分组的质量变化、通信 metadata 开销，以及 decode 从带宽受限切到计算受限的交叉点。[RankCast v1](https://arxiv.org/abs/2611.33542)

## 4. PipeAxes 把 PP 推理里的算子批宽、层切片和网络发包解耦

11 月 26 日，arXiv cs.DC 公告发布 PipeAxes v1。常规做法用一个 token chunk 同时绑死三件事：prefill 批宽、连续占用计算的时间，以及跨 stage 激活搬运的粒度。PipeAxes 把它们拆开了：计算仍用较宽批次，但每次只往前推几个层，腾出空档给 decode 插入；网络发包大小也独立选。跨节点路径上，论文还评估了 INT4 激活传输。

在双 RTX 4090、Qwen3-8B BF16、PP2、6.45 请求/s 的同一份请求回放里，PipeAxes 有 **135/188** 个请求同时卡进 TTFT、TPOT 和单请求 P95 ITL 门槛，固定 512+Express 是 112/188，原生 vLLM V2 只有 14/188。总输出分别是 472.3、464.3 和 495.6 tok/s——原生 vLLM V2 吞吐最高，达标请求却最少。这个反差很典型，做 PP 验收时，建议把门槛达标率和总 tok/s 摆在一起看。跨节点实验目前跑在受控 TCP 弱网环境下，上 RoCE 或 NVLink 集群之前还得按真实互联条件再测一遍。[PipeAxes v1 §7，表 1](https://arxiv.org/html/2611.34615v1#S7)

## 5. Libtt：四张 Tenstorrent Blackhole 芯片跑通小模型 GRPO 闭环

11 月 26 日，arXiv cs.DC 公告发布 Libtt v1。作者用 Miles 在四张 Blackhole 芯片上跑起 Qwen3-0.6B：两张跑 FSDP2 训练，两张跑 TP 生成。三个不同 seed 各跑满 90 步，每步都带权重刷新，GSM8K 测试集贪心准确率从 58% 升到平均 73.3%。这里的 1,024 token 是评测输出上限；实际训练轨迹长度论文还没披露，分布式 checkpoint 恢复也还没验证。

配套的公开布局文档算了一笔显存账：32×32 tile 可能把扁平参数/梯度缓冲和带单例维的 logits 占用放大 32 倍。编译器和运行时只对满足对齐和算子条件的形状采用紧凑表示。连 0.6B 都要逐项审计物理张量分配，往长序列或更大模型推算容量时，必须按物理布局算账，单看逻辑模型大小会差出一大截。[Libtt 论文 §9.5](https://arxiv.org/pdf/2611.34273v1#page=18) · [固定版本物理布局实现说明](https://github.com/pcmoritz/libtt/blob/2c68912a946f557de33ca6d14f2a4e5f0669a66c/docs/physical-layouts.md)

论文公告日期见 [arXiv cs.DC 列表](https://arxiv.org/list/cs.DC/recent)。另见今日独立解读：[MoLT 如何把参数量、训练 token 与 FLOPs 分开算]({{ '/2026/11/27/molt-token-vs-flop-efficiency/' | relative_url }})。
