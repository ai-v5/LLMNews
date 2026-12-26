---
title: "Amazon Ergo 到底快在哪？与 DeepSeek、Kimi 同台对比"
date: 2026-12-02T20:10:00+08:00
last_modified_at: "2026-12-22"
summary: "拆解 Amazon Ergo 的 1.1T MoE、DSpark 与 SRAM 解码，基于同一版 Artificial Analysis 横评它与 DeepSeek V4.1 Flash‑1017、Kimi K3.1 Pro 的速度、能力与成本。"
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
---

**看三家常规 API，Ergo 最快，Kimi 综合得分最高，DeepSeek 最便宜。** 换个端点，排序就会改写：把 Kimi 切到 Bedrock High Speed，AA 估算的平均任务时间降到 5.7 分钟，反而比 Ergo 的 8.5 分钟更短。至于 Amazon 宣传的 2,200 tok/s，那是限量预览 Turbo 的峰值，跟下面的标准 API 是两套服务。

选型前得把三件事分开算：模型每步要算多少、服务多快吐出字、Agent 多久把任务办完。三个数字各答各的问题。

## 一、先摆出三款模型的账面规格

| 公开规格 | Amazon Ergo 1.0 | DeepSeek V4.1 Flash‑1017 | Kimi K3.1 Pro |
|---|---:|---:|---:|
| 总参数 | **1.1T** | **552B 主干**，另有 Engram 等权重 | **2.8T** |
| 每 token 激活 | **55B** | **Prefill 8B / Decode 16B** | **104B** |
| 长上下文路线 | 48 层滑窗 + 16 层全局 GQA | CED 分阶段算量，压缩全局 KV | 69 层 KDA + 24 层 Gated DSA |
| 模型能力边界 | 文本输入输出，1M 上下文、最高 128K 输出 | 图文输入、文本输出，约 1M 上下文 | 图文输入、文本输出，约 1M 上下文 |
| 权重许可 | Amazon 自定义开放权重许可 | MIT | Kimi 自定义许可 |

规格来源：[Ergo 模型卡](https://huggingface.co/Amazon-FMR/Ergo)、[Ergo 公开结构](https://vllm.ai/blog/2026-12-01-amazon-ergo)、[DeepSeek 1017 模型卡](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017)、[DeepSeek 线上与权重口径拆解]({{ '/2026/12/02/deepinfer-950dt-production-economics/' | relative_url }})、[Kimi K3.1 Pro 模型卡](https://huggingface.co/moonshotai/Kimi-K3.1-Pro)。三家窗口相近，各家 API 的输出上限、排队与延迟承诺要单独核对。

按每步激活权重算，Ergo 大约是 DeepSeek Decode 的 3.44 倍、Kimi 的 53%。只给线性层套上粗略的 `2 × 激活参数`，单 token 计算量分别是 110、32、208 GFLOPs。这个量级只覆盖线性层；长上下文注意力、路由、跨卡专家通信、draft 与 verification，以及缓存命中后的实际 HBM 读取量另计。

**反直觉的地方就在这：Ergo 每步调用的权重比 DeepSeek 多得多，公开常规 API 反而更快。** 答案在部署端，单看参数表推不出芯片胜负。

## 二、单 token 路径：专家省算力，全局层照样吃显存

![Ergo 的数据流：注意力层分为局部和全局，MoE 只走共享和被选专家，DSpark 单独起草并由目标模型验证]({{ '/assets/amazon-ergo-token-flow.svg' | relative_url }})

Ergo 共 64 层，第 1 层是 dense，后 63 层是 MoE。每个 MoE 层有 256 个路由专家和 1 个共享专家，每 token 选 8 个路由专家再加共享专家。专家内部采用两级投影加平方 ReLU，与常见的三矩阵 gated FFN 不同；每个路由专家**先对自身输出做 RMSNorm，再按权重合并**。落到部署时，这一步直接决定算子能否把 dispatch、两次矩阵乘、归一化和 combine 融在一起，影响的是实打实的 kernel 开销。[vLLM 实现](https://vllm.ai/blog/2026-12-01-amazon-ergo) · [SGLang 实现](https://www.lmsys.org/blog/2026-12-01-amazon-ergo/)

注意力拆成 48 层 512-token 滑窗（RoPE）和 16 层全局层（NoPE）。滑窗只留最近一段，全局层得存满历史。按[公开配置](https://huggingface.co/Amazon-FMR/Ergo/blob/main/config.json)的 8 个 KV heads、128 维、K/V 两份计算，16 个全局层每 token 占 **32 KiB（FP8）或 64 KiB（BF16）**。一条 1,048,576 token 的序列，光逻辑 KV 张量就要 **32 或 64 GiB**；48 个 512 滑窗层再加约 48 或 96 MiB。真正部署在 Bedrock 上，还要叠加页表、量化元数据、草稿 KV、副本和网络传输开销。

算量同样如此。只看 16 个全局层的 QK 和 AV，粗算公式是 `4 × 64 个 Q heads × 128 × 16 × 历史长度`。上下文拉到 1M 时，这部分高达约 550 GFLOPs/生成 token，是 2×55B 线性层粗估（110 GFLOPs）的五倍。按同一 FLOPs 量级算，两条曲线在约 **21 万 token** 处交叉。真实耗时还取决于硬件的算力与带宽比，但足以说明短请求的 Decode 速度代表的是短上下文区间。同样标称 1M，Ergo 的全局 KV 成本和主打压缩 KV 的 DeepSeek 1017 走的是两条路。

权重落地也离不开多卡。Amazon 给出的 MXFP4、MXFP8、BF16 下载包分别是 626 GB、1.17 TB 和 2.22 TB——4 bit 量化后的整模体积依然高于每参 0.5 字节。[vLLM 的日零验证](https://vllm.ai/blog/2026-12-01-amazon-ergo)在单节点 8×H200 上跑通了 MXFP4 路径；至于 8 张卡能扛多大批量和 1M 并发、以及算子是否走原生 FP4 算术，要看后续内核配置与实测。

## 三、400、2,200、277 各自在量什么

这三个数字来自三套场景：

- **400+ tok/s**：Amazon 公布的标准 Bedrock Trainium3 服务速度。
- **最高 2,200 tok/s**：同一模型在限量 Turbo 预览上的厂商峰值，发布时未报单价。按 [Trainium3SR 公告](https://www.aboutamazon.com/news/aws/aws-trainium3sr-ai-inference-chip)，系统用 Trainium3 做 Prefill、专用片上 SRAM 加速器做 Decode，两端靠高速网络互联。提示词变长后 Prefill 占比上升；Agent 场景的外部工具和沙盒等待照常耗时。Turbo 的卡数、SRAM 容量、缓存命中和高并发表现目前都未公开。而且 Ergo 是 MoE，每 token 只读取选中的专家，跟每步读完 1.1T 权重的稠密模型是两回事。
- **277 tok/s**：第三方 Artificial Analysis（AA）打向标准端点的端到端 API 输出速率，把推理 token 和请求等待都算在里面，与纯解码循环、单卡或机柜吞吐是两套指标。[AA 性能方法](https://artificialanalysis.ai/methodology/performance-benchmarking)覆盖 1K/10K/100K 输入与多轮 Agent 场景，汇总近五天各可用数据，新上线的 Ergo 观测窗口更短。另外 AA 的“首个答案”卡在首个**答案** token，里面已经包含了内部思考等待，会比只卡首个推理 token 的 TTFT 更长。

还有两条容易混在一起的新闻：[NVIDIA 和 Cerebras](https://nvidianews.nvidia.com/news/cerebras-and-nvidia-collaborate-to-accelerate-agentic-inference)推出了 **GB300 NVL72 做 Prefill、CS‑3 做 Decode** 的方案；更早 AWS 也[宣布过与 Cerebras 的合作](https://press.aboutamazon.com/aws/2026/3/aws-and-cerebras-collaboration-aims-to-set-a-new-standard-for-ai-inference-speed-and-performance-in-the-cloud)。这两条消息证实 Prefill/Decode 分离已成为产业路线；Ergo Turbo 具体用了哪套硬件组合、2,200 tok/s 在什么测试条件下跑出，公开资料还没有交代。

## 四、同榜横评：换个端点就改写排名

下表是 2026-12-02、AA Intelligence Index v5.0.2 的同日快照，主对照取各家常规端点，Turbo 峰值另算。[Ergo](https://artificialanalysis.ai/models/amazon-ergo) · [DeepSeek 1017](https://artificialanalysis.ai/models/deepseek-v4-1-flash-1017) · [Kimi](https://artificialanalysis.ai/models/kimi-k3-1-pro) · [端点对照榜](https://artificialanalysis.ai/embed/llm-performance-leaderboard)

| 服务端点 | AA 综合分 | 首个答案 | AA 端到端输出率 | 加权任务时间估算 | 加权账单/题 |
|---|---:|---:|---:|---:|---:|
| Ergo · Bedrock Standard | **38** | **17.81 s** | **277 tok/s** | **8.5 分钟** | **$1.67** |
| DeepSeek 1017 Max · DeepSeek | 32 | 42.34 s | 165 tok/s | 14.1 分钟 | **$0.60** |
| Kimi K3.1 Pro · Moonshot Standard | **47** | 149.98 s | 34 tok/s | 35.3 分钟 | $3.68 |
| Kimi K3.1 Pro High Speed · Moonshot | 47 | 49.52 s | — | 11.4 分钟 | $4.42 |
| Kimi K3.1 Pro High Speed · Bedrock | 47 | 22.48 s | — | **5.7 分钟** | $4.37 |

![同一版 AA 看三款模型：常规 Ergo 任务时间较短，而 Bedrock 高速 Kimi 更短；Kimi 综合得分最高]({{ '/assets/amazon-ergo-aa-speed.svg' | relative_url }})

表中加权时间由 AA 根据测试生成量和另测速率估算，真实 Agent 运行还得叠加上工具和沙盒耗时；综合分按模型汇总，沿用同一份模型评测结果。对照常规端点：Ergo 比 DS 标准端点省时约 40%，账单约 2.78 倍。对上同在 Bedrock 的高速 Kimi，Ergo 起答更早（17.81 s 对 22.48 s），总估时更长（8.5 分钟对 5.7 分钟），价格只有后者的约 38%。换上第三方快档，DeepSeek 的速度位次也会跟着移动，榜单排序只对应所列端点。

| AA 子项（快照） | Ergo | DS 1017 Max | Kimi K3.1 Pro |
|---|---:|---:|---:|
| Terminal-Bench 4.1，终端任务 | 49.0% | 32.3% | **68.2%** |
| FrontierCode-AA 2.0 | **28.8%** | 28.2% | 25.5% |
| AutomationBench-AA | 69.0% | 66.6% | **73.3%** |
| AA-Briefcase 1.1，Elo | 1633 | 1570 | **1672** |
| CritPt v2 Hard，物理推理 | 38.0% | 25.0% | **49.5%** |
| HLE-Diamond | 20.5% | 25.3% | **37.3%** |
| Terminal-Bench-Science 0.1 | 19.5% | 12.9% | **34.3%** |

Ergo 的优势偏科明显：终端题比 DS 高 16.7 个百分点，难物理题高 13 点，HLE 反而落后。Kimi 拿下了多数子项；FrontierCode 上三家都在 25–29%，差距贴近误差线。

Amazon 自家的[首发评测](https://www.aboutamazon.com/amazon-ergo)也呈现出取舍：Ergo 对 Kimi 在 DeepSWE 上是 74.2% 对 77.9%，Terminal-Bench 4.0 是 46.2% 对 63.3%，FrontierSWE v2 是 31.5 对 29.3。更贴近内部工程的 FMR-Bench AI SWE 上，Ergo 以 65.4% 胜过 58.6%，厂商同时报告耗时 14.3 对 21.7 分钟、费用 $1.41 对 $1.58；这组私有题集反映 Amazon 的内部用例，对外横评仍以公开的 AA 榜为准。

真掐表的独立测试可以看 Plotly 在 43 道数据分析题上的结果：[Ergo](https://plotly.com/blog/ergo-plotly-data-analytics-bench/) 拿到 40/43，中位 31 秒，整套 $4.21；[Kimi](https://plotly.com/blog/kimi-k3-1-pro-plotly-data-analytics-bench/) 拿到 42/43，中位 153 秒，整套 $13.47。两题差距落在该基准提示的重复运行波动范围内，速度和账单对应的是各自部署的单轮实测。Plotly 的 [DeepSeek Flash 测试](https://plotly.com/blog/deepseek-v4-1-flash-data-analysis-benchmark/)跑在 9 月，早于 1017 版本，这里留空 1017 那一栏。

## 五、自部署能复现多少：看 DSpark 开关实验

想测自建能拿多少加速，最干净的对照是同卡同模型开关草稿。[vLLM SPEED-Bench](https://vllm.ai/blog/2026-12-01-amazon-ergo#dspark) 在 8×B300、MXFP4、TP8/EP8 下跑出：

| 测试点 | 无草稿 | 固定 DSpark K=8 | K=8 + 自适应验证 |
|---|---:|---:|---:|
| 并发 1，单用户 Decode | 101.4 tok/s | 300.9 tok/s | 301.9 tok/s |
| 并发 256，全实例输出吞吐 | 7,600 tok/s | 12,590 tok/s | 14,368 tok/s |

[Ergo 的 DSpark 草稿](https://huggingface.co/Amazon-FMR/Ergo-dspark)只有 5 层，带独立滑窗 KV。它借目标模型的中间表示一次最多提议 8 个位置，再交给目标模型验证，实际接受数随信心变化。单用户下固定 K=8 和自适应几乎持平（300.9 对 301.9 tok/s）；打到 256 并发后，跳过低信心尾巴的验证，把全实例吞吐从 12,590 拉升到 14,368 tok/s。这组 A/B 给工程团队提供了一个可直接复测的加速项；Turbo 的峰值基于另一套硬件条件，需要分开算。

再看吞吐与单用户交互的取舍。[SGLang/NVIDIA 的 AgentX](https://www.lmsys.org/blog/2026-12-01-amazon-ergo/#performance) 在 MXFP4、FP8 KV 和 DSpark 下，把交互率定义为 `1/P90 ITL`。单请求时，GB300 NVL72 为 378 tok/s/user，Rubin NVL72 为 655.3。拉高并发后，GB300 在 C64 下 80.6 tok/s/user 对应 43,874 tok/s/GPU；Rubin 在 C112 下 73.9 tok/s/user 对应 76,115 tok/s/GPU。这里的每卡吞吐包含了输入和缓存命中输入，且两套测试的并发档位不同（C64 对 C112），看的是各自服务点上的交互与吞吐折中。

## 六、质量、成本、许可与选型建议

**预训练效率亮眼，下游得分还得看后训练。** 在 Amazon 自选的留出代码集上，Ergo base 为 0.1559 nats/byte，略低于后训练版 Kimi K3/K3.1 Pro 的 0.1564；按自家标尺，相对 Kimi K2 Base 估出 19.6× 代码、5.9× 文档算力效率（衡量的是达到同一 loss 所需的估算算力，两个测试集均未公开）。更有参考价值的信号是小模型拟合预测的代码 loss（0.1562）紧贴大模型实测（0.1559），说明 scaling 曲线收得稳；Agent 最终好不好用，仍由后训练和工具链决定。[Amazon 训练说明](https://www.aboutamazon.com/amazon-ergo)

**算账要落到每个成功任务。** [Ergo 标准全球跨区域定价](https://aws.amazon.com/products/ergo/pricing/)为每百万 token 输入 $1、输出 $3、缓存读 $0.03、30 分钟缓存写 $1.25；[DeepSeek 第一方](https://api-docs.deepseek.com/quick_start/pricing/)高峰 $0.30/$1.20、低峰 $0.15/$0.60；Kimi 标准 $2/$10。跑多轮 Agent 时，把冷输入、缓存读写、推理输出、工具等待和重试一起记账。只要失败需要重跑，真实单价就按 `总花费 ÷ 成功数` 算；交互体验侧盯紧首个答案、ITL P90 和整任务完成时间分位。

**开放权重带有收入门槛。** [Ergo 许可证](https://huggingface.co/Amazon-FMR/Ergo/blob/main/LICENSE.md)允许商用、微调和再分发，附带可接受使用政策。但若经营模型即服务（MaaS），持证方及关联方在任意连续 12 个月内合计总收入超过 2,000 万美元时，对外提供 Ergo 或定制版本前须与 Amazon 签书面协议。内部使用、研究及非 MaaS 的自有产品功能享有例外。上线前核清楚收入门槛和业务边界。

**选型建议：** 高难、长链路、容错低的任务，我会先试 Kimi，再评估要不要加钱上高速档；大流量、预算敏感的场景，先拿 DS 1017 打底；文本软件工程、工具调用密集且看重默认速度时，把 Ergo 拉进实测名单。真要定部署，拿自有任务跑一遍 A/B，对齐工具、推理预算、缓存初态和并发，同时记成功率、首个答案耗时、整任务 P50/P95 和单成功任务成本——这样就能看清 Turbo 或自建 DSpark 到底是省了交付时间，还是只拉高了出字速度。
