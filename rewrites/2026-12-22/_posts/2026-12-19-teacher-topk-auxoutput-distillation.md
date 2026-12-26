---
title: "教师只给 128 个词的概率，学生还能学到什么？"
date: 2026-12-19T05:32:00+08:00
summary: "从 vLLM 的词表并行和前缀缓存讲起，把蒸馏信号、数据传输和训练收益拆开看，算清尾部丢了什么、字节省了多少。"
last_modified_at: "2026-12-22"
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
---

只传 128 个词的概率，能把教师输出压得很小；但缺掉的那部分概率找不回来，这份记录也代表不了采样策略。

[vLLM #75289](https://github.com/vllm-project/vllm/pull/75289) 于 12 月 18 日 09:29（北京时间）合入，给教师蒸馏链路补上了一种稀疏记录，可以随前缀缓存一起交付。做后训练的团队，我建议把三件事当成三场独立实验：数据对不对，传输划不划算，训出来有没有用。

## 1. 它给的是候选分布，不只是选中 token 的分数

设当前前缀是「首都是」。采样日志通常至少记下实际选中 token 的分数；教师蒸馏想要的更多，是教师对多个候选的相对判断。

新接口在每个被捕获的位置，返回教师原始分布里最高的 K 个 token ID 及其 logprob。它和现有的[指定 ID 教师打分](https://docs.vllm.ai/en/latest/training/rollout_artifacts/prompt_token_id_logprobs/)是两回事：后者由学生提名候选，教师按 ID 返回分数。举个例子，学生很偏爱一个教师排第 500 的词，Top-128 回包里看不到教师有多反对它；按 ID 查一下就知道。

![数据流：按词表分片计算，合并候选和归一化项，缓存数据由学习端消费]({{ '/assets/teacher-topk-dataflow.svg' | relative_url }})

## 2. 不传整张词表，怎么算出入选 token 的原始概率

词表头按 TP 分片。每张卡算自己那份 logits，经 [logits processor](https://github.com/vllm-project/vllm/blob/main/vllm/model_executor/layers/logits_processor.py) 处理缩放、软上限和 padding，选出本地 K 项，同时对全部有效本地词算 log-sum-exp。

接下来分两路合并：

- 各 rank 的局部归一化值再做一次 log-sum-exp，得到全词表的分母；
- 各 rank 的 K 个候选合并后，再选全局 K 项。

这样选是安全的：某个 token 如果连本分片前 K 都进不去，全局至少已有 K 项不低于它。分数并列时要定好 tie 规则。输出的是全词表归一化后的 logprob，而不是在留下的 128 项里重做一次 softmax。

代码把这个字段标记为需要 TP collective。最后一个 PP stage 上相关的 TP rank 都参与计算，只由输出 rank 写对象；不需要 collective 的字段，别的 rank 也就不必重复抓取。

成本依然存在。分片上的矩阵乘和归一化照做，另外还有候选通信、对象读写和生命周期管理。省掉的是整词表的跨卡聚合和出包，词表头本身的计算一点没少。

## 3. 少传了多少，丢掉了什么

先算字节。K=128，int32 ID 和 float32 logprob 各 4 B，每个位置 1,024 B。16,384 个捕获位置正好是 16 MiB 裸数据。按词表 151,936 估算，完整 FP32 分布每个位置 593.5 KiB，16,384 个位置约 9.27 GiB。

约 594 倍这个数，比的是「对外输出全量 float32 向量」这一假想基线的字节量，跟 TP 通信量或端到端时延是两码事；对象头、读放大、队列和同时发送的 hidden states 都没算进去。按每秒 10 万个捕获位置算，稀疏裸载荷约 102.4 MB/s。做容量规划要按捕获位置算，用户看到的 decode TPS 在这里没用。

再看丢了什么。留下的概率加起来如果是 0.8，可以推出尾部总质量是 0.2，但这 0.2 怎么分布，记录里没有。

一个可以手算的反例：

- 教师：选中项 A 为 0.8，尾部 B/C 为 0.19/0.01；
- 学生：A 为 0.8，B/C 为 0.01/0.19。

只看 A 加一个尾桶，两者完全相同；完整的 teacher→student KL 却有 0.18×ln(19)≈0.53 nats。如果在 Top-K 内部重归一化，连头部的整体置信度也丢了。

可行的做法是：带尾桶的损失和重归一化损失分别测一遍；再把教师候选、学生候选和实际选中 token 取并集，用指定 ID 重打分做对照。并集之外的尾部仍然是未知的。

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
