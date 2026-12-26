---
title: "Amazon Ergo 到底快在哪？和 DeepSeek、Kimi 摆到同一张桌上"
date: 2026-12-02T20:10:00+08:00
last_modified_at: "2026-12-02"
summary: "拆开 Amazon Ergo 的 1.1T MoE、DSpark 和 SRAM 解码，再用同一版 Artificial Analysis 对照 DeepSeek V4.1 Flash‑1017、Kimi K3.1 Pro 的速度、智能和账单。"
section: explainer
label: "模型与推理"
tags: [Amazon Ergo, DeepSeek, Kimi, Trainium, 推理性能]
demo: false
sources:
  - title: "Amazon Ergo 发布与训练评估"
    url: "https://www.aboutamazon.com/amazon-ergo"
  - title: "Ergo 公开权重与模型卡"
    url: "https://huggingface.co/Amazon-FMR/Ergo"
  - title: "Trainium3SR 推理系统"
    url: "https://www.aboutamazon.com/news/aws/aws-trainium3sr-ai-inference-chip"
  - title: "vLLM 的 Ergo 实现和 DSpark 实测"
    url: "https://vllm.ai/blog/2026-12-01-amazon-ergo"
  - title: "SGLang 的 Ergo 实现和 AgentX 实测"
    url: "https://www.lmsys.org/blog/2026-12-01-amazon-ergo/"
  - title: "Artificial Analysis 性能榜"
    url: "https://artificialanalysis.ai/embed/llm-performance-leaderboard"
layout: post
lang: zh-CN
version_of: /2026/12/02/amazon-ergo-inference-intelligence/
permalink: /2026/12/02/amazon-ergo-inference-intelligence/v1/
alternate: /en/2026/12/02/amazon-ergo-inference-intelligence/v1/
---

**如果只看三家常规 API，Ergo 最快，Kimi 综合得分最高，DeepSeek 最便宜。** 但这个排序只成立在指定的端点上。把 Kimi 换成 Bedrock High Speed，AA 估算的平均任务时间是 **5.7 分钟**，反而短于 Ergo 的 **8.5 分钟**。Amazon 宣传的 **2,200 tok/s** 又是另一回事：那是限量预览的 Turbo 峰值，不是表里这条标准 API 的实测。

这篇把三件事拆开：一个模型每步要算多少，一家服务能多快把字吐出来，以及一个 Agent 多快把事情办完。三者都有用，但不能互相代替。

## 一、先把三个模型放到同一张桌上

| 公开规格 | Amazon Ergo 1.0 | DeepSeek V4.1 Flash‑1017 | Kimi K3.1 Pro |
|---|---:|---:|---:|
| 总参数 | **1.1T** | **552B 主干**，另有 Engram 等权重 | **2.8T** |
| 每 token 激活 | **55B** | **Prefill 8B / Decode 16B** | **104B** |
| 长上下文路线 | 48 层滑窗 + 16 层全局 GQA | CED 分阶段算量，压缩全局 KV | 69 层 KDA + 24 层 Gated DSA |
| 模型能力边界 | 文本输入输出，1M 上下文、最高 128K 输出 | 图文输入、文本输出，约 1M 上下文 | 图文输入、文本输出，约 1M 上下文 |
| 权重许可 | Amazon 自定义开放权重许可 | MIT | Kimi 自定义许可 |

规格来源：[Ergo 模型卡](https://huggingface.co/Amazon-FMR/Ergo)、[Ergo 公开结构](https://vllm.ai/blog/2026-12-01-amazon-ergo)、[DeepSeek 1017 模型卡](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017)、[DeepSeek 线上与权重口径拆解]({{ '/2026/12/02/deepinfer-950dt-production-economics/' | relative_url }})、[Kimi K3.1 Pro 模型卡](https://huggingface.co/moonshotai/Kimi-K3.1-Pro)。上下文窗口相近，不等于各 API 的输出上限、排队或延迟承诺相同。

Ergo 每步要用的权重约是 DeepSeek Decode 的 **3.44 倍**、Kimi 的 **53%**。如果只给线性层套上粗略的 **2 × 激活参数**，量级是每 token **110、32、208 GFLOPs**。这个算式不计长上下文注意力、路由、专家跨卡通信、draft 和 verification，也不表示每步都从 HBM 重读同样体积。**尤其值得追问的是：Ergo 明明比 DeepSeek 每步用更多权重，为什么在这一组公开 API 中还更快？** 解释要去部署端找，不能从模型参数表倒推出芯片胜负。

## 二、Ergo 的一条 token 路径：专家省计算，全局层仍要存历史

![Ergo 的数据流：注意力层分为局部和全局，MoE 只走共享和被选专家，DSpark 单独起草并由目标模型验证]({{ '/assets/amazon-ergo-token-flow.svg' | relative_url }})

Ergo 的 64 层里，第一层是 dense，后 63 层是 MoE。每个 MoE 层有 256 个路由专家和 1 个共享专家；每个 token 只选 8 个路由专家，再加共享专家。专家使用两级投影和平方 ReLU，不是常见的三矩阵 gated FFN；每个路由专家**先把自己的输出做 RMSNorm，再按权重合并**。部署时这一步影响算子能否把 dispatch、两个矩阵乘、归一化和 combine 融起来，不只是参数表里一行装饰。[vLLM 实现](https://vllm.ai/blog/2026-12-01-amazon-ergo) · [SGLang 实现](https://www.lmsys.org/blog/2026-12-01-amazon-ergo/)

注意力用 48 层 512-token 滑窗（RoPE）和 16 层全局层（NoPE）。滑窗层只需要保留最近的一段；全局层还得留完整历史。根据[公开配置](https://huggingface.co/Amazon-FMR/Ergo/blob/main/config.json)，用 8 个 KV heads、128 维、K 和 V 两份来算，**16 个全局层**每 token 需要 **32 KiB（FP8）或 64 KiB（BF16）**。1,048,576 token 的单序列，就是 **32 或 64 GiB**；48 个 512 滑窗层再加约 **48 或 96 MiB**。这是逻辑张量量，不含页表、量化元数据、草稿 KV、重复副本，也不是 Bedrock 的实际显存实测或网络字节。再看长上下文算量：只计 16 个全局层的 QK 和 AV，粗式是 **4 × 64 个 Q heads × 128 × 16 × 历史长度**。到 1M 时约 **550 GFLOPs/生成 token**，而 2×55B 的参数路径粗估只有 110 GFLOPs。同口径下约在 **21 万 token** 交叉。这不是实测，更不代表两部分实际耗时按 FLOPs 成比例；它说明不能把短请求的 Decode 速度直接外推到 1M。

这也解释了一个容易忽略的区别：Ergo 能接 1M，不代表它和以压缩 KV 见长的 DeepSeek 1017 有相同的长上下文成本。

开权重也不是单卡可跑。Amazon 公布的 MXFP4、MXFP8、BF16 下载包分别约 **626 GB、1.17 TB、2.22 TB**，足以说明 4 bit 并不等于整个模型严格每参 0.5 字节。[vLLM 的日零验证](https://vllm.ai/blog/2026-12-01-amazon-ergo)跑通了单节点 8×H200 的 MXFP4 路径；这不是在说 8 张卡能同时容纳任意批量的 1M 请求，也不是原生 FP4 算术说明。

## 三、400、2,200、277：三个数各自是在量什么？

**400+ tok/s** 是 Amazon 给标准 Bedrock Trainium3 服务的厂商数字；**最高 2,200 tok/s** 是同模型在限量 Turbo 预览上的厂商峰值，发布时未报 Turbo 单价。Amazon 的 [Trainium3SR 公告](https://www.aboutamazon.com/news/aws/aws-trainium3sr-ai-inference-chip)给出分工：Trainium3 做 Prefill，专用片上 SRAM 加速器做 Decode，两端由高速网络接起来。提示词越长，前端越不能忽略；做 Agent 时，外部工具和沙盒的耗时也不会随 Decode 一起缩短。公开资料不足以反推 Turbo 的芯片数量、SRAM 容量、同请求的缓存命中或高并发时的性能。Ergo 是 MoE，每个 token 的路由只走选中的专家，不能照搬「每步读取全部 1.1T 权重」的稠密模型解释。

还有一条容易串线的新闻：[NVIDIA 和 Cerebras](https://nvidianews.nvidia.com/news/cerebras-and-nvidia-collaborate-to-accelerate-agentic-inference)另有 **GB300 NVL72 做 Prefill、CS‑3 做 Decode** 的组合。更早 AWS 也[宣布过与 Cerebras 的合作](https://press.aboutamazon.com/aws/2026/3/aws-and-cerebras-collaboration-aims-to-set-a-new-standard-for-ai-inference-speed-and-performance-in-the-cloud)。它们都说明分离两阶段是一条产业路线，但都不能拿来认定 **Ergo Turbo = GB300 + CS‑3**，也不是 2,200 的测试证据。

**277 tok/s** 来自第三方 Artificial Analysis（AA）对标准端点的另一套请求。它是端到端 API 输出速率，计入推理 token 和请求等待，**不是**模型解码环的纯 token/s，更不是 1 张卡或 1 个机柜的吞吐。[AA 性能方法](https://artificialanalysis.ai/methodology/performance-benchmarking)覆盖 1K/10K/100K 输入与多轮 Agent 场景，按各可用场景汇总近五天数据，新上线 Ergo 的实际观测窗口可能更短。AA 的「首个答案」是首个**答案** token，可能已经等完一段内部思考；不能拿它与只等首个推理 token 的 TTFT 混比。

## 四、同榜对比：Ergo 比常规端点快，换端点会改写排序

以下是 **2026-12-02、AA Intelligence Index v5.0.2** 同日端点快照。用各自常规端点作为主对照，不把 Turbo 上限放进来。[Ergo](https://artificialanalysis.ai/models/amazon-ergo) · [DeepSeek 1017](https://artificialanalysis.ai/models/deepseek-v4-1-flash-1017) · [Kimi](https://artificialanalysis.ai/models/kimi-k3-1-pro) · [端点对照榜](https://artificialanalysis.ai/embed/llm-performance-leaderboard)

| 服务端点 | AA 综合分 | 首个答案 | AA 端到端输出率 | 加权任务时间估算 | 加权账单/题 |
|---|---:|---:|---:|---:|---:|
| Ergo · Bedrock Standard | **38** | **17.81 s** | **277 tok/s** | **8.5 分钟** | **$1.67** |
| DeepSeek 1017 Max · DeepSeek | 32 | 42.34 s | 165 tok/s | 14.1 分钟 | **$0.60** |
| Kimi K3.1 Pro · Moonshot Standard | **47** | 149.98 s | 34 tok/s | 35.3 分钟 | $3.68 |
| Kimi K3.1 Pro High Speed · Moonshot | 47 | 49.52 s | — | 11.4 分钟 | $4.42 |
| Kimi K3.1 Pro High Speed · Bedrock | 47 | 22.48 s | — | **5.7 分钟** | $4.37 |

![同一版 AA 看三款模型：常规 Ergo 任务时间较短，而 Bedrock 高速 Kimi 更短；Kimi 综合得分最高]({{ '/assets/amazon-ergo-aa-speed.svg' | relative_url }})

这里的加权时间是 AA 用测试生成量和另测速率估出来的，**不是给真实 Agent 从点开始到沙盒退出掐表**；得分是模型评测标识，也不意味着每个托管商都重新测了同一套质量题。快照里 Ergo 对比 DS 标准端点的加权时间短约 **40%**，但账单约 **2.78 倍**；对比同在 Bedrock 的高速 Kimi，Ergo 更早开始答，但任务估时更长，而价格约是后者的 **38%**。第三方快档也能改变 DeepSeek 的排序，所以不应宣传「Ergo 永远比 DeepSeek 快」。

| AA 子项（快照） | Ergo | DS 1017 Max | Kimi K3.1 Pro |
|---|---:|---:|---:|
| Terminal-Bench 4.1，终端任务 | 49.0% | 32.3% | **68.2%** |
| FrontierCode-AA 2.0 | **28.8%** | 28.2% | 25.5% |
| AutomationBench-AA | 69.0% | 66.6% | **73.3%** |
| AA-Briefcase 1.1，Elo | 1633 | 1570 | **1672** |
| CritPt v2 Hard，物理推理 | 38.0% | 25.0% | **49.5%** |
| HLE-Diamond | 20.5% | 25.3% | **37.3%** |
| Terminal-Bench-Science 0.1 | 19.5% | 12.9% | **34.3%** |

**Ergo 的长处是有方向的。** 它比 DS 在终端题高 16.7 个百分点，在这项难物理题上高 13 点，但 HLE 反而落后。Kimi 在多数子项领先。不过 FrontierCode 三个数字都挤在 25–29%，小差距不宜夸大。Amazon 自己的 [首发评测](https://www.aboutamazon.com/amazon-ergo)也不是 Ergo 通吃：同一张表，Ergo 对 Kimi 的 DeepSWE 是 **74.2% 对 77.9%**，Terminal-Bench **4.0** 是 **46.2% 对 63.3%**，FrontierSWE v2 则是 **31.5 对 29.3**。更贴近 Amazon 自家工程的 FMR-Bench AI SWE 是 **65.4% 对 58.6%**，同一内部用例中，厂家还报告 **14.3 对 21.7 分钟、$1.41 对 $1.58**；但这组私有题不能独立复跑，且不能替代上面的 AA 通用分。

真正掐表的独立例子来自 [Plotly 的 Ergo 测试](https://plotly.com/blog/ergo-plotly-data-analytics-bench/)和 [Kimi 测试](https://plotly.com/blog/kimi-k3-1-pro-plotly-data-analytics-bench/)：43 道数据分析题，Ergo **40/43，任务中位 31 秒，整套 $4.21**；Kimi **42/43，153 秒，$13.47**。分数只差两题，是该测试所提示的重复运行波动量级；速度和账单是对应部署、单轮测试的结果。Plotly 那篇 [DeepSeek Flash 测试](https://plotly.com/blog/deepseek-v4-1-flash-data-analysis-benchmark/)实际运行在 9 月，早于 1017，**不能把旧 Flash 成绩填进 1017 那一列**。

## 五、自己部署能复现多少？先看同模型开关实验

最干净的对照不是拿厂商的 2,200 除以别家 API，而是**同一组卡、同一模型，关掉再打开草稿模型**。[vLLM SPEED-Bench](https://vllm.ai/blog/2026-12-01-amazon-ergo#dspark)用 8×B300、MXFP4、TP8/EP8 测得：

| 测试点 | 无草稿 | 固定 DSpark K=8 | K=8 + 自适应验证 |
|---|---:|---:|---:|
| 并发 1，单用户 Decode | 101.4 tok/s | 300.9 tok/s | 301.9 tok/s |
| 并发 256，全实例输出吞吐 | 7,600 tok/s | 12,590 tok/s | 14,368 tok/s |

[Ergo 的 DSpark 草稿](https://huggingface.co/Amazon-FMR/Ergo-dspark)只有 5 层，使用独立滑窗 KV。它借目标模型的中间表示一次提议最多 8 个位置，正式模型再验证，不是每轮必得 8 个。单用户时固定 8 与自适应差不多；高并发时少验证低信心尾巴，才明显提高吞吐。这个 A/B 给了工程团队一个可以复测的增益来源；不应把它再乘上 Turbo 的宣传倍率。

另一个维度是吞吐和单用户交互的取舍。[SGLang/NVIDIA 的 AgentX](https://www.lmsys.org/blog/2026-12-01-amazon-ergo/#performance)在 MXFP4、FP8 KV 和 DSpark 下，GB300 NVL72 单请求的交互率为 **378 tok/s/user**，Rubin NVL72 为 **655.3**；该交互率是 **1/P90 ITL**。抬高并发后，GB300 在 C64 的 **80.6 tok/s/user** 对应 **43,874 tok/s/GPU**；Rubin 在 C112 的 **73.9 tok/s/user** 对应 **76,115 tok/s/GPU**。后一个指标**含输入和命中缓存的输入**，不是输出/GPU。两组高并发点的并发数也不同，只能用来看服务取舍，不能直接比较芯片峰值。

## 六、模型质量、成本和许可，落到选型上

**预训练结果值得看，但别把 loss 当 Agent 得分。** Amazon 说在自选留出代码集上，Ergo base 的 **0.1559 nats/byte** 略低于后训练版 Kimi K3/K3.1 Pro 的 **0.1564**，又用自己的标尺估出相对 Kimi K2 Base 的 **19.6× 代码、5.9× 文档**算力效率。两个测试集都不公开，比较的是达到某个 loss 所需的算力估计，不是实测训练总成本，更不能读成「Ergo 写代码强 19.6 倍」。看得见的积极信号是小模型拟合的代码 loss **0.1562** 与大模型实测 **0.1559** 接近；下游任务还得看后训练和工具链。[Amazon 训练说明](https://www.aboutamazon.com/amazon-ergo)

**账单算成功任务，不算标价故事。** [Ergo 标准全球跨区域报价](https://aws.amazon.com/products/ergo/pricing/)是输入 $1、输出 $3、缓存读 $0.03、30 分钟缓存写 $1.25，单位均为百万 token；[DS 第一方](https://api-docs.deepseek.com/quick_start/pricing/)本表用高峰 $0.30/$1.20，低峰 $0.15/$0.60；Kimi 标准是 $2/$10。多轮 Agent 需要同时记冷输入、缓存读写、推理输出、工具等待和重试。若失败都要重做，粗算每个成功任务的成本可以用「总代价 ÷ 成功数」，而不是用输出单价代替；交互侧记首个答案、ITL P90 和整任务完成时间分位。

**有权重也不等于无限制开源。** [Ergo 许可证](https://huggingface.co/Amazon-FMR/Ergo/blob/main/LICENSE.md)允许商用、微调和再分发，但附可接受使用政策。经营模型即服务且持证方及关联方在任意连续 12 个月合计总收入**超过 2,000 万美元**时，在对应业务中提供 Ergo 或定制版本前需要与 Amazon 签书面协议；内部用、研究及并非 MaaS 的自有产品功能有例外。不应仅看“可商用”三个字做上线决定。

**我的建议：** 高难、长链路、容错小的活优先试 Kimi，再决定是否加钱上高速档；大量低成本请求先拿 DS 1017 当基线；文本软件工程、工具反复调用、希望默认服务更快的场景，把 Ergo 当成需要实测的中间选项。真要定部署，拿自己的一批任务做同工具、同推理预算、同缓存初态和同并发的 A/B，同时记成功率、到首个答案、整任务 P50/P95 和每个成功任务成本。这样才能知道 Turbo 或自建 DSpark 是省时间，还是只把跑分里的出字速度推高了。
