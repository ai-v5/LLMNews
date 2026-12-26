---
title: "教师只给 128 个词的概率，学生还能学到什么？"
date: 2026-12-19T05:32:00+08:00
summary: "从 vLLM 的词表并行与前缀缓存，拆开蒸馏信号、数据传输与训练收益，算清尾部信息和字节预算。"
section: explainer
label: "训练系统"
tags: [系统, 开源]
demo: false
sources:
  - title: "vLLM Top-K AuxOutput PR"
    url: "https://github.com/vllm-project/vllm/pull/75289"
  - title: "vLLM logits processor"
    url: "https://github.com/vllm-project/vllm/blob/main/vllm/model_executor/layers/logits_processor.py"
  - title: "vLLM teacher scoring"
    url: "https://docs.vllm.ai/en/latest/training/rollout_artifacts/prompt_token_id_logprobs/"
layout: post
lang: zh-CN
version_of: /2026/12/19/teacher-topk-auxoutput-distillation/
permalink: /2026/12/19/teacher-topk-auxoutput-distillation/v1/
alternate: /en/2026/12/19/teacher-topk-auxoutput-distillation/v1/
---

资料截止：北京时间 12 月 19 日 05:32。

**结论：只传 128 个词的概率，可以把教师输出做小；不能把缺掉的概率变回来，更不能直接当作采样策略的记录。** 12 月 18 日 09:29（北京时间）合入的 [vLLM #75289](https://github.com/vllm-project/vllm/pull/75289) 给这条链路补上可随前缀缓存交付的稀疏记录。做后训练，应先把「数据对不对」「传输划不划算」「训出来有没有用」当作三场不同的实验。

## 1. 这不是只给已经选中的 token 打分

设当前前缀是「首都是」。采样日志一般至少要记实际选中 token 的分数；教师蒸馏则可能想知道教师对多个候选的相对判断。新接口给每个被捕获的位置返回教师原始分布里最高的 K 个 token ID 和 logprob。它不同于现有[指定 ID 的教师打分](https://docs.vllm.ai/en/latest/training/rollout_artifacts/prompt_token_id_logprobs/)：后者可以由学生提名候选，教师按指定 ID 返回分数。比如学生很偏爱一个老师排第 500 的词，教师 Top-128 回包不告诉你它有多不赞成；按 ID 查询才可以。

![数据流：按词表分片计算，合并候选和归一化项，缓存数据由学习端消费]({{ '/assets/teacher-topk-dataflow.svg' | relative_url }})

## 2. 为什么不传整张词表，仍能给入选 token 算原始概率

模型的词表头按 TP 分片。每张卡算自己的 logits，按 [logits processor](https://github.com/vllm-project/vllm/blob/main/vllm/model_executor/layers/logits_processor.py) 处理缩放、软上限和 padding，选出本地 K 项，并对**全部有效本地词**算 log-sum-exp。把各 rank 的局部归一化值再做一次 log-sum-exp，得到全词表的分母；把各 rank 的 K 个候选合并，再选全局 K 项。若某 token 连本分片前 K 都进不去，全局至少已有 K 项不低于它；平分时要明确 tie 规则。输出保留的是「全词表归一化后」的 logprob，而不是只在留下的 128 项中重做 softmax。

代码把这个字段标记为需要 TP collective。最后一个 PP stage 的相关 TP rank 都参与，只有输出 rank 写对象；不做 collective 的字段不用在别的 rank 重复抓取。代价不是零：分片上的矩阵乘和归一化仍要做，还有候选通信、对象写读与生命周期管理。优化掉的是**整词表跨卡聚合和出包**，不是词表头计算本身。

## 3. 少传多少？少掉的又是什么？

K=128，int32 ID 和 float32 logprob，各 4 B，合计 **1,024 B／位置**。例子：16,384 个捕获位置刚好 16 MiB 裸数据；假设词表 151,936，完整 FP32 分布为 593.5 KiB／位置，16,384 位置约 **9.27 GiB**。约 594 倍是对「对外输出全量 float32 向量」这个假想基线的字节比，**不是** TP 通信、整条链路的时延比，没算对象头、读放大、队列或同时发送的 hidden states。按 10 万捕获位置/秒，稀疏裸载荷约 **102.4 MB/s**；容量规划应该用捕获位置而非用户看到的 decode TPS。

留下的概率总和若为 0.8，可以算出尾部总质量是 0.2，但不能知道这 0.2 分给了谁。一个可复算的反例：老师在选中项 A 上是 0.8，尾部 B/C 是 0.19/0.01；学生在 A 上是 0.8，B/C 是 0.01/0.19。只看 A 加尾桶两者完全一致；完整 teacher→student KL 仍有 **0.18×ln(19)≈0.53 nats**。若把 Top-K 内重归一化，还会丢掉头部总体置信度。可选做法是分别测带尾桶与重归一化损失，再把教师候选、学生候选和实际选中 token 取并集，用指定 ID 重打分作为对照。即使如此，没加入并集的尾部仍未知。

## 4. 这次证据到底到哪

作者报告用 Qwen3-8B、H200、实际 Mooncake 400G IB RDMA 做测试。TP1、TP2 各校验 452 个位置，每处 K=128；相对 BF16 词表头＋FP32 log-softmax，考虑并列项后 Top-K 匹配，最大分数差分别 **2×10⁻⁶ / 3×10⁻⁶**；第二轮复用 **384 个**共享前缀位置。这个实验证明了指定配置下的分数与缓存交付，不证明吞吐上升、长序列稳定性或学生收益。没看到这一 PR 提供同吞吐的全词表对照，或给出使用这些对象训练后的任务胜率。

尤其别拿原始教师 logprob 去冒充 rollout 的行为 logprob：温度、top-p、语法 mask 都可能改变采样分布。跨轮工具调用与权重刷新时，还要把模型版本、tokenizer、位置、前缀身份与分数口径关联起来。旧权重的记录不能悄悄混入新权重；不同 tokenizer 的 token ID 也不能直接对齐。[路由快照为何不能被重写](/LLMNews/2026/12/02/verl-r3-tool-turn-route-history/)讲的是专家 ID；这里同类陷阱发生在概率字段上，但两种记录不能互换。

## 5. 我会怎样验收

1. **数值与位置**：固定模型、输入、实际 token 记录和 cache 命中情况，对比全词表参考、直接 Top-K 和缓存 Top-K。覆盖 TP1/2、多轮工具插入、分片边界、并列、过期权重。检查行偏移、尾部质量分位数及学生候选遗漏率。
2. **系统成本**：扫 K=32/128/512，同时记录词表头与 TP 通信时间、对象可读 P95、命中后的物理写入量、失败重读、learner 等待以及增量显存。分开统计新增和复用位置。固定请求轨迹和训练消费速率，而不是把一条 cache-hit 时延当成有无功能的 A/B。
3. **学习收益**：相同起点与样本预算，比较 sampled-token 监督、教师 Top-K、Top-K 加尾桶、少量全分布或指定 ID 教师对照；报告相同算力/时间的独立任务得分。若 K=128 不能稳定优于简单基线，省下的只是数据，不是训练预算。

我的建议：**先把 Top-K 当数据接口试跑，不当算法承诺。** 如果学生常把质量放到老师 Top-K 以外，先补针对性打分；如果问题是 learner 等数据，再投资缓存和数据面。
