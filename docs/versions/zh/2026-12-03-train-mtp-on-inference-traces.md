---
layout: post
title: "主模型不动，怎么用推理轨迹把 MTP 训得更准？"
date: 2026-12-03T09:11:00+08:00
summary: "从 FastMTP 和 Aurora 的公开实测出发，讲清如何用已提交轨迹续训 MTP、DSpark 或 DFly，以及怎样验收命中长度和真实吞吐。"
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
lang: zh-CN
version_of: /2026/12/03/train-mtp-on-inference-traces/
permalink: /2026/12/03/train-mtp-on-inference-traces/v1/
alternate: /en/2026/12/03/train-mtp-on-inference-traces/v1/
---

**主模型可以一字不改。** 把它上线时已经生成的续写攒成训练集，事后用同版本主模型补算中间状态，只更新负责“抢答”的 MTP、DSpark 或 DFly 草稿。先用这条最短路径验证收益；如果问题出在草稿够不着远处的上下文，再换结构。如果命中已经够长，问题也可能在验证器或排队，而不在训练。

*资料截至 2026 年 12 月 3 日。本文只用公开论文、开源文档和模型卡。流程图是架构示意，预算和验收阈值是算例；不含实际用户请求、线上记录或非公开数据，文中未进行新的硬件实测。*

延伸阅读：[MTP、DSpark、DFly2 的架构与 32 token 门槛]({{ '/2026/11/28/mtp-dspark-dfly2-long-acceptance/' | relative_url }})。那篇关心理论和硬件上限；本文关心已有流量怎么变成草稿训练数据。

## 1. 命中长度到底怎么算？

把一轮想成「草稿报出 K 个 token，主模型依次核对，遇到第一个拒绝就停止接受后续草稿」。令 A 为这一轮实际连续接受的草稿数，Sᵢ = P(A ≥ i)。则 **平均接受草稿数 E[A] = S₁ + … + Sₖ**。许多资料给的是 MAL，通常按 **1 + E[A]** 计算，包括主模型纠错或追加的一个 token；在 EOS 或长度截断时，实际提交 token 以引擎计数为准。固定 K 下的 E[A]/K 也不要和动态调度后的分母混用。[投机解码原论文](https://arxiv.org/abs/2211.17192)

![逐位置累计命中：Kimi K3.1 Pro 的同一草稿在数学和软件工程任务上的接受前缀分布]({{ '/assets/mtp-trace-prefix-survival.svg' | relative_url }})

以公开的 Inferact/Red Hat 草稿为例，Kimi K3.1 Pro 同为 K=7，GSM8K 的 MAL 是 **5.566**，SWE-bench Pro 只有 **3.302**；第 7 个位置的累计命中分别是 **43% 和 9%**。假设前 7 位的分布和验证不变，第 8 位就算每次能用时都猜对，在 SWE 任务上也最多多 0.09 个 token/轮。训练方向应先看哪一格掉得最厉害：首位掉，通常从目标流量和草稿所见信息查起；中段掉，检查草稿在训练时有没有见过自己递归生成的状态。[Kimi 草稿逐位置结果](https://huggingface.co/Inferact/Kimi-K3.1-Pro-DSpark)

## 2. 先用现成的推理轨迹训一轮

![采集、离峰重放和草稿训练的数据流，主模型贯穿全程冻结]({{ '/assets/mtp-trace-training-flow.svg' | relative_url }})

| 建议采集 | 用在哪里 |
| --- | --- |
| 实际输入 token IDs、最终提交的 token IDs、模型生成位置的掩码 | 冻结主模型离峰做前向，补齐草稿所需的 hidden state。无需重采样整条回答；多轮里工具结果保留为输入上下文，不作为草稿要生成的标签 |
| 模型 revision、tokenizer、模板、量化和采样设置 | 把样本归到正确的教师版本和任务模式。按部署版本重放；若用不同数值精度，要先测对齐差异 |
| 可选：草稿版本、提议、首个拒绝位置和每轮接受数 | 先做失败诊断。若再训拒绝分支，让主模型对**同一条候选历史**重新打分，不能抄原回答上不同前缀的标签 |
| 可选：少量抽样 hidden 或 logits | 普通 MTP 多步 CE 不必保存全词表 logits；需要做分布蒸馏再取适当目标分布。选哪几层取决于草稿，不能把一个模型的最后一层接口当成通用方案 |

严格保持目标分布的投机验证，最终提交的续写仍是冻结主模型的样本，即使线上早已开启旧草稿。同一个训练窗口里，可以用在线目标状态做输入、把随后提交的 token 当硬标签；碰到精度、模板、结构化输出约束或近似验证器不同，先分桶或重放验证，不能默认等价。[精确采样原理](https://arxiv.org/abs/2211.17192) · [Speculators 端到端流程](https://docs.vllm.ai/projects/speculators/en/latest/user_guide/tutorials/train/)

**不要把特征全丢进生产日志。** 假设抽取 3 层、宽度 7,168、BF16，100 万 token 的 hidden 原始大小为 `1,000,000 × 3 × 7,168 × 2 ≈ 43 GB`，未计存储开销。先存获准使用的最小轨迹、离峰补算；规模上来后再考虑抽样特征或独立特征池。token IDs 可以还原文本，hidden 也不是匿名化证明。保留期限、使用权限和租户隔离都应在采集前落实；本文的流程不需要把数据公开。

## 3. 能赢多少？看几组可对照的公开证据

### 只续训原生 MTP：答案来自同一个主模型，有额外收益

FastMTP 冻结 MiMo-7B-RL 主干、embedding 和 LM head，只训原来 210.8M 参数的 MTP 模块。三组是同张 A10、batch 1、贪心、K=3，均未用另外的词表压缩优化：

| 草稿怎么训 | 平均每轮推进（含主模型 1 个 token） | 输出 tok/s |
| --- | ---: | ---: |
| 出厂 MTP | 1.83 | 38.04 |
| 用数据集原答案续训 | 2.54 | 52.68 |
| 用同一主模型生成的答案续训 | 2.73 | 57.01 |

后两行相比，同源答案多带来约 **0.19 个接受草稿 token/轮**、**8.2% 输出速度**。这说明教师分布本身值得对齐；从出厂到最后一行的全部增益不能归给数据，也不能外推到其他模型或并发。AngelSpec 另有 Hy3 报告：固定 K=3，用训练时递归展开加目标模型生成数据，七项贪心均值 MAL **2.58→2.99**；温度 0.9 时 **2.54→2.90**。这也是组合结果，不是单独一项的消融。[FastMTP 表 1](https://arxiv.org/html/2509.18362) · [AngelSpec 表 2](https://arxiv.org/html/2607.25852v1)

### 从请求流自动更新：先训练已提交序列，再决定要不要学拒绝分支

Aurora 用 SGLang/EAGLE-3 保持验证器不变，把带目标状态的验证结果送入缓冲区，由独立训练进程更新草稿副本。论文在约 4 万条提示的重放、流量分布切换实验中报告相对其静态草稿最高额外 **1.25×**。在其消融里，K=5 时贴近当前流量的更新贡献了大头，拒绝分支监督额外收益较小；K=10 的 Llama-3.1-8B 代码实验里，这一项更明显。它证明训练闭环可行，不能当作任意线上系统换权重的性能保证。[Aurora §§3–6](https://arxiv.org/html/2602.06932v4)

### 远端信息没看见：换草稿的输入，比喂更多同类数据更有针对性

DSpark 先并行给出基础 logits，再用轻量 Markov 模块把块内前一个提议的信息传给后一个位置。置信头主要帮助决定送审多深；单独校准它，并不改变固定 K 时草稿本身的猜测。DFly 用块内 hidden correction；DFly2 更进一步，在兼容的原生稀疏模型上复用主模型选出的历史位置及其 KV，而不是再建一套随上下文增长的草稿 KV。[DSpark 论文](https://arxiv.org/html/2607.05147v1) · [DFly 论文](https://arxiv.org/html/2607.25852v1) · [DFly2 论文](https://arxiv.org/html/2611.34776v1)

DFly2 论文在 **DS-V4.1-Flash、温度 1、非思考主表、同提议深度 5** 的长程 Agent 组，报告 MAL：**DSpark 3.08、DFlash 3.25、DFly2 3.75**。这里的 DSpark 是按作者同一配方重训的对照，不能当作 1017 自带草稿的成绩。公开 1017 配置是 **3 个草稿层、DSpark 块长 5**；层数和每轮提议数是两回事。Kimi 则可把合作方公开的 DSpark 当强基线，不能称为 Moonshot 自带的原生 MTP。[DFly2 实验](https://arxiv.org/html/2611.34776v1) · [1017 配置](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/blob/main/config.json) · [Kimi 草稿发布](https://vllm.ai/blog/2026-12-01-inferact-redhat-speculative-decoding)

## 4. 建议把第一轮实验做成 A/B/C

1. **A：锁住出厂草稿。** 固定同一个验证器 revision、共享参数、精度、模板、采样、K 和并行布局，关自适应，记录各桶累计命中曲线。按整条会话或代码仓切分，留出更晚的时间窗口；不要把同源窗口随机切进训练和测试两边。
2. **B：只用最终提交的轨迹续训。** 原生 MTP 从同一头起跑，在训练时用上一步草稿 hidden 展开到部署所需深度。训练时模拟推理的递归不等于忽略真实 token 标签；有的实现使用教师 token embedding 和草稿递归状态。DSpark/DFly 先固定架构、窗口和 K，只换数据/训练；主干、共享 embedding 和 LM head 做逐张量一致性检查。公开 Speculators 已文档化 Qwen3-Next／Qwen3.5 的原生 MTP 路径，别假定 1017 或 Kimi 草稿能用同一导出工具。[原生 MTP 接口](https://docs.vllm.ai/projects/speculators/en/stable/user_guide/algorithms/mtp/)
3. **C：只在必要时加匹配分支的监督。** 从首个拒绝附近抽样，在草稿实际走到的前缀上向目标重新取分布；混回普通样本。贪心侧重连贯的 top-1；随机采样可以比较 CE/KL 与 TV、接受长度导向目标。在标准逐 token 拒绝采样的一步里，受采样规则约束后的目标/草稿分布重叠是 `Σ min(p, q) = 1 − TV(p,q)`；训练多步前缀不能把独立统计的重叠率相乘，也不能把一步公式套给任意块验证器。先跑低成本监督对照，再决定需不需要复杂的在线训练或 RL。[DistillSpec](https://arxiv.org/abs/2310.08461) · [接受长度导向损失](https://arxiv.org/html/2609.24150v1)

两条针对性的实验路线：**DeepSeek 1017** 先确保第三方 DFly2 草稿与精确 checkpoint、量化和稀疏 KV 后端兼容，再在 K=5、64K/128K 任务对比内置 DSpark；可做「同样证据移近/移远」控制变量。**Kimi K3.1 Pro** 则先在公开 DSpark 上做 K=7 的工具与代码域续训，同时监测通用流量不退化。以上是建议做的实验，尚无这些具体组合的新增实测。

## 5. 上线门槛：更长的前缀要换来更多有效输出

先验收固定 K 的 **S₁…Sₖ、E[A]、P(A=0)**，用请求/会话级统计报告不确定性。再允许各版本用自己的最佳 K 和调度，在相同尾延迟目标下验收 **输出 tok/s/卡、满足延迟目标的有效吞吐、TTFT、TPOT、草稿及验证阶段耗时、草稿 KV 占用**。贪心检查输出一致；随机采样验证采样分布和任务质量，不以同 seed 逐字一致为必要条件。动态裁剪应沿用有正确性保证的验证器，不能看了当前还没被接受的候选 token，再用它决定此次要不要纳入验证。[DSpark 正确性讨论](https://arxiv.org/html/2607.05147v1)

同负载下的简化账：**速度比 ≈ 每轮推进量之比 ÷ 每轮耗时之比**。例如从 3.30 到 3.60 token/轮，但每轮慢 12%，最终速度反而约降 2.6%。反过来，vLLM 的 Kimi 验证快路径从 320 扩到 480 行，同一 GB300 C128 配置 P90 交互速率提高 **14.8%**，没有以改训草稿作为这个 A/B 的变量。这是验证处理能力变化，不能写成接受率提高。对重复片段，还能先放一个不训练的请求内 n-gram 查找对照。[vLLM #69998](https://github.com/vllm-project/vllm/pull/69998) · [n-gram 文档](https://docs.vllm.ai/en/stable/features/speculative_decoding/n_gram/)

最后还要算投入产出。若每百万实际提交输出能净省 2 卡时（已经扣除持续采集开销），一次重放与训练用 40 卡时，则静态回本量约为 20 百万输出 token。这是示意；流量若变化、草稿要频繁重训，还要计入每期更新和灰度成本。

**第一步只做一件事：** 用许可清楚的已提交轨迹训练 B，再拿后来流量按相同 K 对比 A。如果前缀没变长，先找是哪个位置、哪类任务掉的；如果变长了但服务吞吐没涨，先看验证、内存和排队，不要继续堆草稿深度。
