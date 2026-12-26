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
editorial_version: v2
last_modified_at: '2026-12-26'
---


资料截止：北京时间 12 月 19 日 05:32。

**结论：只传 128 个词的概率，可以把教师输出做小；不能把缺掉的概率变回来，更不能直接当作采样策略的记录。** 12 月 18 日 09:29（北京时间）合入的 [vLLM #75289](https://github.com/vllm-project/vllm/pull/75289) 给这条链路补上可随前缀缓存交付的稀疏记录。做后训练，应先把「数据对不对」「传输划不划算」「训出来有没有用」当作三场不同的实验。

## 1. 这不是只给已经选中的 token 打分

设当前前缀是「首都是」。采样日志一般至少要记实际选中 token 的分数；教师蒸馏则可能想知道教师对多个候选的相对判断。新接口在每个被捕获的位置，返回教师原始分布里最高的 K 个 token ID 及其 logprob。它不同于现有[指定 ID 的教师打分](https://docs.vllm.ai/en/latest/training/rollout_artifacts/prompt_token_id_logprobs/)：后者可以由学生提名候选，教师按指定 ID 返回分数。举个例子，学生很偏爱一个教师排第 500 的词，Top-128 回包里看不到教师有多反对它；按 ID 查一下就知道。

![数据流：按词表分片计算，合并候选和归一化项，缓存数据由学习端消费]({{ '/assets/teacher-topk-dataflow.svg' | relative_url }})

## 2. 不传整张词表，怎么算出入选 token 的原始概率

模型的词表头按 TP 分片。每张卡算自己的 logits，按 [logits processor](https://github.com/vllm-project/vllm/blob/main/vllm/model_executor/layers/logits_processor.py) 处理缩放、软上限和 padding，选出本地 K 项，并对**全部有效本地词**算 log-sum-exp。把各 rank 的局部归一化值再做一次 log-sum-exp，得到全词表的分母；把各 rank 的 K 个候选合并，再选全局 K 项。若某 token 连本分片前 K 都进不去，全局至少已有 K 项不低于它；平分时要明确 tie 规则。输出保留的是「全词表归一化后」的 logprob，而不是只在留下的 128 项中重做 softmax。

代码把这个字段标记为需要 TP collective。最后一个 PP stage 上相关的 TP rank 都参与计算，只由输出 rank 写对象；不需要 collective 的字段，别的 rank 也就不必重复抓取。代价不是零：分片上的矩阵乘和归一化仍要做，还有候选通信、对象写读与生命周期管理。优化掉的是**整词表跨卡聚合和出包**，不是词表头计算本身。

## 3. 少传了多少，丢掉了什么

K=128，int32 ID 和 float32 logprob，各 4 B，合计 **1,024 B／位置**。例子：16,384 个捕获位置刚好 16 MiB 裸数据；假设词表 151,936，完整 FP32 分布为 593.5 KiB／位置，16,384 位置约 **9.27 GiB**。约 594 倍是对「对外输出全量 float32 向量」这个假想基线的字节比，**不是** TP 通信、整条链路的时延比，没算对象头、读放大、队列或同时发送的 hidden states。按 10 万捕获位置/秒，稀疏裸载荷约 **102.4 MB/s**；容量规划应该用捕获位置而非用户看到的 decode TPS。

留下的概率总和若为 0.8，可以算出尾部总质量是 0.2，但不能知道这 0.2 分给了谁。一个可复算的反例：老师在选中项 A 上是 0.8，尾部 B/C 是 0.19/0.01；学生在 A 上是 0.8，B/C 是 0.01/0.19。只看 A 加尾桶两者完全一致；完整 teacher→student KL 仍有 **0.18×ln(19)≈0.53 nats**。若把 Top-K 内重归一化，还会丢掉头部总体置信度。可行的做法是：带尾桶的损失和重归一化损失分别测一遍；再把教师候选、学生候选和实际选中 token 取并集，用指定 ID 重打分做对照。即使如此，没加入并集的尾部仍未知。

## 4. 现有证据覆盖到哪里

作者用 Qwen3-8B、H200 和真实的 Mooncake 400G IB RDMA 做了测试：

- TP1、TP2 各校验 452 个位置，每处 K=128；
- 以 BF16 词表头＋FP32 log-softmax 为参照，考虑并列项后 Top-K 一致，最大分数差分别为 2×10⁻⁶ 和 3×10⁻⁶；
- 第二轮复用了 384 个共享前缀位置。

这组实验验证的是指定配置下的分数正确性和缓存交付。吞吐有没有提升、长序列是否稳定、学生能不能学得更好，都还没测：PR 里没有同吞吐下的全词表对照，也没有用这些对象训练后的任务胜率。

最容易踩的坑，是拿原始教师 logprob 充当 rollout 的行为 logprob。温度、top-p、语法 mask 都会改变采样分布。

跨轮工具调用和权重刷新时，模型版本、tokenizer、位置、前缀身份和分数定义要一起绑定。旧权重的记录不能悄悄混进新权重；不同 tokenizer 的 token ID 也不能直接对齐。[路由快照为何不能被重写](/LLMNews/2026/12/02/verl-r3-tool-turn-route-history/)讲的是专家 ID，这里是同一类陷阱出现在概率字段上，不过两种记录不能互换。

## 5. 我会怎样验收

1. **数值与位置**：固定模型、输入、实际 token 记录和 cache 命中情况，对比全词表参考、直接 Top-K 和缓存 Top-K。覆盖 TP1/2、多轮工具插入、分片边界、并列和过期权重。检查行偏移、尾部质量分位数，以及学生候选的遗漏率。
2. **系统成本**：扫 K=32/128/512，记录词表头和 TP 通信时间、对象可读 P95、命中后的物理写入量、失败重读、learner 等待时间和增量显存。新增位置和复用位置分开统计。固定请求轨迹和训练消费速率来比，别拿一条 cache-hit 时延去当功能开关的 A/B。
3. **学习收益**：相同起点、相同样本预算，比较 sampled-token 监督、教师 Top-K、Top-K 加尾桶，以及少量全分布或指定 ID 教师对照；报告相同算力或时间下的独立任务得分。如果 K=128 不能稳定胜过简单基线，省下的只是数据，训练预算没省。

我的建议：先把 Top-K 当成数据接口试跑，别把它当算法承诺。如果学生经常把概率质量放到教师 Top-K 之外，先补针对性的按 ID 打分；如果瓶颈是 learner 在等数据，再去投资缓存和数据面。
