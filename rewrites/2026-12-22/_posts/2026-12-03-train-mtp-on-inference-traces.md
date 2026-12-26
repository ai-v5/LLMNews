---
layout: post
title: "不动主模型，用推理轨迹把 MTP 训得更准"
date: 2026-12-03T09:11:00+08:00
summary: "基于 FastMTP 和 Aurora 的公开数据，讲清如何用已提交轨迹续训 MTP、DSpark 或 DFly，以及怎样验收命中长度和真实吞吐。"
last_modified_at: "2026-12-22"
section: explainer
label: "推理系统解读"
tags: [投机解码, MTP, DSpark, DFly2, 推理轨迹]
demo: false
sources:
  - title: "标准投机解码与拒绝采样"
    url: "https://arxiv.org/abs/2211.17192"
  - title: "FastMTP：冻结 MiMo 主模型的对照"
    url: "https://arxiv.org/html/2509.18362"
  - title: "Aurora：从请求流更新草稿及拒绝分支消融"
    url: "https://arxiv.org/html/2602.06932v4"
  - title: "AngelSpec：原生 MTP 训练与 DFly"
    url: "https://arxiv.org/html/2607.25852v1"
  - title: "DeepSeek DSpark：半自回归草稿与调度"
    url: "https://arxiv.org/html/2607.05147v1"
  - title: "腾讯 DFly2：复用主模型稀疏索引与 KV"
    url: "https://arxiv.org/html/2611.34776v1"
  - title: "DeepSeek-V4.1-Flash-1017 原始配置"
    url: "https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/blob/main/config.json"
  - title: "Inferact/Red Hat：Kimi K3.1 Pro 草稿发布"
    url: "https://vllm.ai/blog/2026-12-01-inferact-redhat-speculative-decoding"
  - title: "Kimi K3.1 Pro DSpark 逐位置接受曲线"
    url: "https://huggingface.co/Inferact/Kimi-K3.1-Pro-DSpark"
  - title: "vLLM Speculators：原生 MTP 训练指南"
    url: "https://docs.vllm.ai/projects/speculators/en/stable/user_guide/algorithms/mtp/"
  - title: "Speculators：从 token 轨迹训练的操作流程"
    url: "https://docs.vllm.ai/projects/speculators/en/latest/user_guide/tutorials/train/"
  - title: "DistillSpec：草稿自身分布上的蒸馏"
    url: "https://arxiv.org/abs/2310.08461"
  - title: "接受长度导向的训练损失"
    url: "https://arxiv.org/html/2609.24150v1"
  - title: "vLLM：Kimi 验证快路径扩展"
    url: "https://github.com/vllm-project/vllm/pull/69998"
  - title: "vLLM：请求内 n-gram 查找"
    url: "https://docs.vllm.ai/en/stable/features/speculative_decoding/n_gram/"
---

主模型可以一字不改。把线上已经生成的续写攒成训练集，离峰用同版本主模型补算中间状态，只更新负责抢答的 MTP、DSpark 或 DFly 草稿。

我会先走这条最短路径拿收益。如果草稿根本够不着远处上下文，再换结构；如果命中长度已经够长，瓶颈多半在验证器或排队，调训练解决不了问题。

延伸阅读：[MTP、DSpark、DFly2 的架构与 32 token 门槛]({{ '/2026/11/28/mtp-dspark-dfly2-long-acceptance/' | relative_url }})。那篇拆理论和硬件上限，这篇聊怎么把现有流量变成草稿训练数据。

## 1. 先把命中长度算清楚

每轮投机解码里，草稿先报出 K 个 token，主模型依次核对，遇到第一个拒绝就丢弃后续草稿。记本轮连续接受的草稿数为 A，逐位置累计命中率为 Sᵢ = P(A ≥ i)，则平均接受草稿数 E[A] = S₁ + … + Sₖ。常见指标 MAL 通常按 1 + E[A] 算，多出的 1 是主模型纠错或追加的 token。遇到 EOS 或长度截断时，实际提交 token 以引擎计数为准；固定 K 下的 E[A]/K 与动态调度后的分母不同，对比时要分开算。[投机解码原论文](https://arxiv.org/abs/2211.17192)

![逐位置累计命中：Kimi K3.1 Pro 的同一草稿在数学和软件工程任务上的接受前缀分布]({{ '/assets/mtp-trace-prefix-survival.svg' | relative_url }})

看 Inferact/Red Hat 公开的 Kimi K3.1 Pro 草稿（K=7）：GSM8K 上 MAL 是 5.566，第 7 位累计命中还有 43%；切到 SWE-bench Pro，MAL 掉到 3.302，第 7 位只剩 9%。前 7 位分布和验证不变的情况下，第 8 位就算每次能用时都猜对，在 SWE 上最多也只多 0.09 个 token/轮——盲目把 K 往后拉基本没有收益。动手训练前先看哪一格掉得最狠：首位就掉，查目标流量分布和草稿可见信息；中段掉，查训练时有没有喂进草稿自己递归生成的状态。[Kimi 草稿逐位置结果](https://huggingface.co/Inferact/Kimi-K3.1-Pro-DSpark)

## 2. 先用现成的推理轨迹训一轮

![采集、离峰重放和草稿训练的数据流，主模型贯穿全程冻结]({{ '/assets/mtp-trace-training-flow.svg' | relative_url }})

| 建议采集 | 用在哪里 |
| --- | --- |
| 实际输入 token IDs、最终提交的 token IDs、模型生成位置的掩码 | 离峰用冻结主模型跑一次前向，补齐草稿要吃的 hidden state，省去整条回答重采样。多轮里的工具结果留在输入上下文，排除在草稿生成标签之外 |
| 模型 revision、tokenizer、模板、量化和采样设置 | 将每条样本归到对应的教师版本和任务模式。重放时对齐部署版本；换了数值精度，先测对齐差异 |
| 可选：草稿版本、提议、首个拒绝位置和每轮接受数 | 先用于定位失败点。若继续训拒绝分支，必须让主模型对**同一条候选历史**重新打分，原回答在另一条前缀上的标签对不上 |
| 可选：少量抽样 hidden 或 logits | 普通 MTP 多步 CE 不需要全词表 logits，做分布蒸馏时再拉对应的目标分布。抽哪几层取决于草稿架构，不同模型的接口层位各不相同 |

只要验证器严格保持目标分布，哪怕线上早已挂着旧草稿，最终提交的续写依然服从冻结主模型的分布。同一训练窗口内，在线目标状态可以直接当输入，随后提交的 token 当硬标签。一旦精度、模板、结构化输出约束或近似验证器变了，就先分桶或重放校验，确认等价再混训。[精确采样原理](https://arxiv.org/abs/2211.17192) · [Speculators 端到端流程](https://docs.vllm.ai/projects/speculators/en/latest/user_guide/tutorials/train/)

也别把特征全灌进生产日志。按抽 3 层、宽度 7,168、BF16 估算，每 100 万个 token 的原始 hidden 张量就要占 `1,000,000 × 3 × 7,168 × 2 ≈ 43 GB`，还没算存储开销。建议先落盘获准使用的最小轨迹、离峰补算；流量起来后，再上抽样特征或独立特征池。token IDs 能还原原文，hidden 也存在还原风险，保留期限、使用权限和租户隔离要在采集前落到位。整套流程在内部闭环即可，无需公开数据。

## 3. 公开数据里的收益预期

### 原生 MTP 续训：同源答案还有额外收益

FastMTP 冻结了 MiMo-7B-RL 主干、embedding 和 LM head，只训原有的 210.8M 参数 MTP 模块。三组测试都在单张 A10、batch 1、贪心、K=3 下完成，均未启用额外的词表压缩优化：

| 草稿怎么训 | 平均每轮推进（含主模型 1 个 token） | 输出 tok/s |
| --- | ---: | ---: |
| 出厂 MTP | 1.83 | 38.04 |
| 用数据集原答案续训 | 2.54 | 52.68 |
| 用同一主模型生成的答案续训 | 2.73 | 57.01 |

只看后两行，把数据集原答案换成同一主模型自己生成的答案，每轮多拿约 0.19 个接受草稿 token，输出速度高出 8.2%——对齐教师分布本身就能换来实打实的吞吐。这组对照隔离的是数据来源差异；从出厂 MTP 到最后一行（1.83 到 2.73）的整体涨幅，则同时叠加了续训本身与数据来源两个因素，换到其他模型或并发档位要重测。AngelSpec 在 Hy3 上也做了固定 K=3 的测试：将训练时递归展开与目标模型生成数据结合后，七项贪心均值 MAL 从 2.58 升到 2.99，温度 0.9 下从 2.54 升到 2.90，呈现的是两项改动的组合收益。[FastMTP 表 1](https://arxiv.org/html/2509.18362) · [AngelSpec 表 2](https://arxiv.org/html/2607.25852v1)

### 从请求流自动更新：先学已提交序列，再看拒绝分支

Aurora 在 SGLang/EAGLE-3 里保持验证器不动，把带目标状态的验证结果送进缓冲区，由独立训练进程持续更新草稿副本。在约 4 万条提示的重放加流量分布切换实验中，它相对自家静态草稿最高多跑出 **1.25×**。看消融结果：K=5 时，贴合当前流量的更新贡献了大头收益，拒绝分支监督的增量较小；到了 Llama-3.1-8B 的 K=10 代码实验里，拒绝分支才变得明显。这证明请求流更新闭环在工程上跑得通，具体收益取决于线上流量漂移程度和换权重方式。[Aurora §§3–6](https://arxiv.org/html/2602.06932v4)

### 远端信息没看见：改草稿输入比堆同类数据更有针对性

DSpark 先并行算出基础 logits，再用轻量 Markov 模块把块内前一个提议的信息传给后一个位置。置信头主要负责决定送审多深，单调它改不动固定 K 下的草稿猜测。DFly 加了块内 hidden correction；DFly2 更进一步，在兼容的原生稀疏模型上直接复用主模型挑出的历史位置和 KV，省掉一套随上下文膨胀的草稿 KV。[DSpark 论文](https://arxiv.org/html/2607.05147v1) · [DFly 论文](https://arxiv.org/html/2607.25852v1) · [DFly2 论文](https://arxiv.org/html/2611.34776v1)

在 DFly2 论文的长程 Agent 组里（DS-V4.1-Flash、温度 1、非思考主表、同提议深度 5），三家方案的 MAL 拉开了差距：**DSpark 3.08、DFlash 3.25、DFly2 3.75**。这里的 DSpark 是作者按同一配方重训的对照版本。公开的 1017 配置则是 3 个草稿层、DSpark 块长 5——层数和每轮提议数是两个独立参数。Kimi 这边，合作方 Inferact/Red Hat 公开的 DSpark 可以拿来当强基线，它走的是外部 DSpark 路线，与 Moonshot 原生 MTP 不同。[DFly2 实验](https://arxiv.org/html/2611.34776v1) · [1017 配置](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/blob/main/config.json) · [Kimi 草稿发布](https://vllm.ai/blog/2026-12-01-inferact-redhat-speculative-decoding)

## 4. 建议把第一轮实验做成 A/B/C

1. **A：锁住出厂草稿。** 固定验证器 revision、共享参数、精度、模板、采样、K 和并行布局，关掉自适应调度，逐桶记录累计命中曲线。按整条会话或代码仓切分数据，并留出更晚的时间窗口作测试集，避免同源窗口泄露到两边。
2. **B：只用最终提交轨迹续训。** 原生 MTP 从同一头起步，训练时用上一步草稿 hidden 展开到部署深度，同时保留教师 token 标签（部分实现会配合使用教师 token embedding 和草稿递归状态）。DSpark/DFly 先锁住架构、窗口和 K，只换数据或训练，并对主干、共享 embedding 和 LM head 做逐张量一致性校验。工具链方面，Speculators 公开文档覆盖了 Qwen3-Next 和 Qwen3.5 的原生 MTP 路径；1017 和 Kimi 草稿的导出流程需单独确认。[原生 MTP 接口](https://docs.vllm.ai/projects/speculators/en/stable/user_guide/algorithms/mtp/)
3. **C：有必要再加匹配分支监督。** 从首个拒绝附近抽样，在草稿实际走到的前缀上向目标重新取分布，再混回普通样本。贪心追求连贯的 top-1；随机采样则对比 CE/KL 与 TV、接受长度导向目标。在标准逐 token 拒绝采样的一步里，受采样规则约束后的目标与草稿分布重叠为 `Σ min(p, q) = 1 − TV(p,q)`。该公式对应固定前缀下的单步；多步前缀存在前后依赖，分开统计的重叠率乘不出前缀命中，块验证器也有自己的接受规则。先把低成本的监督对照跑完，再决定要不要上复杂的在线训练或 RL。[DistillSpec](https://arxiv.org/abs/2310.08461) · [接受长度导向损失](https://arxiv.org/html/2609.24150v1)

落到具体模型，我会先排两条实验路线：**DeepSeek 1017** 先确认第三方 DFly2 草稿兼容精确 checkpoint、量化和稀疏 KV 后端，再在 K=5、64K/128K 任务上对阵内置 DSpark，顺手加一组「相同证据移近/移远」的对照。**Kimi K3.1 Pro** 则先在公开 DSpark 上做 K=7 的工具与代码域续训，同时盯住通用流量防止退化。

## 5. 上线门槛：前缀变长，吞吐得真涨

先验收固定 K 下的 S₁…Sₖ、E[A] 和 P(A=0)，按请求或会话粒度给出不确定性。过关后放开各版本选各自的最佳 K 与调度，在相同尾延迟目标下比拼输出 tok/s/卡、满足延迟目标的有效吞吐、TTFT、TPOT、草稿及验证阶段耗时，以及草稿 KV 占用。正确性方面，贪心核对输出完全一致；随机采样校验输出分布和任务质量，同一 seed 下无需逐字一致。启用动态裁剪时，必须沿用带正确性保证的验证器——决定是否验证当前候选 token 的依据，必须独立于它本身。[DSpark 正确性讨论](https://arxiv.org/html/2607.05147v1)

同负载下有个实用的速算式：**速度比 ≈ 每轮推进量之比 ÷ 每轮耗时之比**。比如每轮推进从 3.30 涨到 3.60 token，只要每轮耗时增加 12%，净速度反而掉约 2.6%。反过来，vLLM 把 Kimi 验证快路径从 320 扩到 480 行，草稿训练没动，同一 GB300 C128 配置的 P90 交互速率照样拉高了 **14.8%**——这吃的是验证吞吐的红利，跟接受率无关。遇到重复片段多的负载，建议再挂一个免训练的请求内 n-gram 查找作基线对照。[vLLM #69998](https://github.com/vllm-project/vllm/pull/69998) · [n-gram 文档](https://docs.vllm.ai/en/stable/features/speculative_decoding/n_gram/)

上线前顺手算笔回本账。举个算例：若扣除持续采集开销后，每百万实际提交输出能净省 2 卡时，而一次重放加训练耗掉 40 卡时，静态回本量就是 20 百万输出 token。线上流量会漂移，草稿需要定期重训的话，要把每期更新和灰度成本也算进去。

**第一步只做一件事：** 用权限清楚的已提交轨迹训出 B，再拿更晚的流量在同 K 下对阵 A。前缀没变长，回曲线找掉得最狠的位置和任务类型；前缀变长了但服务吞吐没涨，去查验证、显存和排队，别接着堆草稿深度。
