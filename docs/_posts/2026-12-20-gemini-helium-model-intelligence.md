---
title: "Gemini Helium：追平 Opus 的一张成绩单，不等于横扫所有模型"
date: 2026-12-20T12:25:00+08:00
summary: "从同分不同价、长上下文、终端和演示文档拆解 Helium，分清 Hydrogen 换代、局部旗舰替代与综合领先。"
last_modified_at: "2026-12-20"
section: explainer
label: "深度洞察"
tags: [Gemini, 模型评测, 推理成本]
demo: false
sources:
  - title: "Google 发布说明"
    url: "https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-helium/"
  - title: "DeepMind 模型卡"
    url: "https://deepmind.google/models/model-cards/gemini-helium/"
  - title: "Google Cloud 接口"
    url: "https://docs.cloud.google.com/gemini/platform/models/gemini/helium"
  - title: "Artificial Analysis 实测"
    url: "https://artificialanalysis.ai/articles/gemini-helium"
  - title: "AA v5.1 口径"
    url: "https://artificialanalysis.ai/articles/artificial-analysis-intelligence-index-v5-1"
  - title: "LLMAgentBench 公开更新"
    url: "https://github.com/ai-v5/LLMAgentBench/pull/70"
---

**先给判断：Helium 最有价值的突破，是把一部分过去可能交给旗舰的工作，拉到了更便宜、更适合并发的位置。** 在 Artificial Analysis（AA）v5.1 上，Helium xhigh 拿到 55，和 Opus 5.5 Max 同分，基准平均每任务成本是对方的约三分之一。但 Astra、Fable、Neon 的综合分仍在前面，Sol 的近分档又明显更便宜。与其问它有没有“斩杀全行业”，不如问：哪些具体任务已经可以从旗舰下放，哪些不能？

## 一、它在卖什么？不是 Flash-Lite，也不是新的全能旗舰

Google 12 月 18 日正式发布 API 型号 `gemini-helium`，并在[模型卡](https://deepmind.google/models/model-cards/gemini-helium/)确认它从 Gemini 4 Hydrogen 改造而来。[发布说明](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-helium/)把高频复杂工作、并行子代理与编码放在前面。它接收文本、图像、音频、视频，输出文本；[Cloud API 文档](https://docs.cloud.google.com/gemini/platform/models/gemini/helium)给出 1,048,576 token **总**预算，输入、思考、输出共享；该接口单段上限 65,536，更长走 long decode。模型卡另列默认同步输出可达 128K，不应把这两个跨接口规格混写成通用输出上限。

价格按 AA 发布口径为每百万非缓存输入/输出 $1.50/$7.50，与 Hydrogen 相同；缓存输入 $0.075。它不是靠降单价取胜：同分比较，Helium 默认 high 的 50 分对应 $2.28，Hydrogen xhigh 的 50 分对应 $3.61，降约 37%。而把 Helium 开到 xhigh，$3.80 相比自己的 high 多约 67%，换来 5 个指数点。别把默认档位的工作量和满思考档位的智能混成一个产品数字。

## 二、Helium 多大？三个估算，三种完全不同的证据

**公开资料没有给出 Helium 的总参或激活参数。做容量规划，我会先用 300B 总参 / 15B 活参当低置信度的试算点，再跑 187.5B 总参 / 18.75–62.5B 活参的替代情景。1.68T / 77.8B 则是本站定价公式算出的压力情景，不用它当 Helium 的实际体量。**

先看硬证据：[Google DeepMind 的 Helium 模型卡](https://deepmind.google/models/model-cards/gemini-helium/)明确说它由 Hydrogen 改造而来；沿官方卡可追到 **Helium ← Hydrogen ← Carbon ← Argon**。这条链上，明确公开稀疏 MoE 架构表述的是 [Argon](https://deepmind.google/models/model-cards/gemini-4-argon/)。能确认的是模型血缘，不能确认四代保持相同专家数、路由 top-k、宽度或层数。下面两条外部数字都来自 Hydrogen，移到 Helium 还多了一层假设：这次改造没有显著改动参数结构。

| 估算方法 | 总参 | 活参 | 这个数字可以怎么用 |
|---|---:|---:|---|
| [AI BENCHY 型号目录](https://aibenchy.com/model/google-gemini-helium-xhigh/) | 300B | 15B | Hydrogen 的 Flash 家族类比；作者明确标低置信度，可选作一个工程试算点 |
| [EcoLogits 0.12.0](https://github.com/mlco2/ecologits/blob/0.12.0/ecologits/data/models.json) 发布包 `models.json` | 187.5B | 18.75–62.5B | Hydrogen 的能耗建模输入，源条目标记架构未公开；活参区间是参数设定，不是实测置信区间 |
| [本站 0.8× 定价代理](/LLMNews/2026/12/02/frontier-top30-model-parameters/) | 约 1.68T | 约 77.8B | 以同口径的 $7.50/百万输出 token 套公式所得；Helium 和 Hydrogen 同价，必然得到同值，不能证实体量相同 |

**不要把三个结果拼成“188B 到 1.68T 的可信区间”。** 前两行是同一个前代模型的不同假设，并非两方独立拆出了 Helium 权重；第三行混有硬件成本、利用率、云服务定价和商业定位，既不是上界也不是概率更小的真值。总参和活参的排序也可以反过来：用较多而窄的专家，可能让权重驻留更贵，却让单 token 计算更便宜。

这点对系统规划挺实际。仅算裸权重、每个参数 1 字节，三种情景每副本分别约 **300 GB、187.5 GB、1,680 GB**，不含量化比例因子、KV cache、激活和运行时余量。按 [AA 的实测](https://artificialanalysis.ai/models/gemini-helium)约 247 输出 tok/s，粗略只看线性层 `2 × 活参 × 输出速率`，三种情景分别是 **7.4、9.3–30.9、38.4 TFLOP/s**。这是按可见输出速率归一化的算术项，不是 Google 芯片的实耗；没有单副本并发、内部思考和投机工作量、注意力与路由信息，不能用 API 跑分倒推参数。若后续拿到可信的分片索引、专家数和 top-k 配置，才有机会分别收紧总参和活参；已知副本硬件、精度及批量的多负载基准，只能提供间接约束。

## 三、同一张榜看整体，再把总分拆开

| 型号与设置 | AA v5.1 | AA 每任务成本 |
|---|---:|---:|
| Claude Fable 5.2 Max | 62 | $32.63 |
| GPT-6.3 Astra Max | 61 | $8.06 |
| Gemini 4 Neon xhigh | 59 | $7.52 |
| Gemini Helium xhigh | 55 | $3.80 |
| Claude Opus 5.5 Max | 55 | $11.99 |
| GPT-6.2 Sol Max | 54 | $1.14 |
| Gemini Helium high | 50 | $2.28 |
| Gemini 4 Hydrogen xhigh | 50 | $3.61 |
| Kimi K3.1 Pro | 43 | $4.59 |
| MiniMax-M4 Max | 43 | $1.91 |
| Qwen4 Max | 39 | $3.72 |
| DeepSeek V4.1 Flash 1214 Max | 38 | $0.97 |
| GLM-5.3-Flash Max | 26 | $0.81 |

来源：[AA 首发实测](https://artificialanalysis.ai/articles/gemini-helium)、[v5.1 方法和同期对比](https://artificialanalysis.ai/articles/artificial-analysis-intelligence-index-v5-1)。不同档位是不同运行点；成本是该测试组合估算，不是你的账单；短横线为本文未列，不代表免费。榜单版本更换会调整测验组合，不应拿旧版 47 或 41 去横比今天的分数，也不能把同一模型的榜单下调说成权重能力退化。

真正亮眼的是工作产物：AA-Briefcase 的 Helium xhigh 总 Elo 1753，Astra Max 1751，几乎相当；**仅呈现维度** 1884 对 1802。它适合进入报告、PPT 工作流候选名单，不代表资料真实性、引用完整性、每页结论也一并超过 Astra。AA 的终端两项测试里，Helium 对 Hydrogen 从 55% 到 62%、从 50% 到 59%；但 Google 的另一套 Terminal-Bench 4.1 结果是 59.7% 到 60.0%，Sonnet 5.5 的外部原生工具跑到 63.9%。样本、工具链和取分法不同，不平均成一个数字。

Google 的[评测说明](https://storage.googleapis.com/deepmind-media/gemini/gemini_helium_model_evaluation.pdf)上，GraphWalks 256K–1M 的 BFS F1 为 86.8%，Hydrogen 为 58.5%；AutomationBench v1.5 的五次全过比例为 52% 对 44%；mini-SWE 的 9.1% 对 5.3%，用 Antigravity CLI 则是 18.9% 对 13.5%。前两项支持长上下文结构检索和多次执行的进步；最后一项提示工程脚手架会大幅改变结果。视频组分对比里 Gemini 可用音频、对手只看帧，不可宣称同输入的视觉碾压。

反例同样重要：AA-Omniscience xhigh 的准确率 50%→56%，幻觉率却从 8%→18%；Helium low/minimal 的幻觉率又升到 30%/59%。这是特定评测的答题行为，不是现实事实问答的固定失误概率。对无答案、证据不足、权限缺失的任务，应该把正确拒答与自信猜测分开计分。

同一任务集若每次尝试花费为 C、一次通过率为 p，且忽略返工差异，合格件期望成本约 C/p。比如假设某生产任务真的复现 $3.80 对 $1.14 的尝试成本，Helium 的一次通过率需要超过 Sol 的 3.33 倍，才能仅靠减少失败回本；若 Sol 已通过 40%，即使 Helium 全过也不够。实际应把人工复核、重试工具费和时限违约加入分子；指数分不是通过率。

## 四、和国内模型比：Helium 更强，但 1214 的价格和编程表现不能忽略

综合榜的数字已经把两档价格分开了：**Helium xhigh 比 1214 Max 高 17 分，AA 估算每任务 $3.80 对 $0.97，约 3.92 倍；Helium 默认 high 高 12 分，约 2.35 倍。** 在同一批国内对照中，Helium xhigh 比 Kimi K3.1 Pro 高 12 分且基准成本低约 17%，比 MiniMax-M4 Max 同样高 12 分但近两倍价；Qwen4 Max 和 Helium xhigh 的基准成本接近，却低 16 分。以上是 [AA v5.1 同批口径](https://artificialanalysis.ai/leaderboards/models/)，并非实际生产账单，也不能用总分替代应用通过率。1214 的 $0.97 是 AA 的当前计价结果，不应再把 v5.0.2 的 $0.86 与新榜混算。

| AA 子项 | Helium xhigh | DeepSeek 1214 Max |
|---|---:|---:|
| AA-Briefcase v1.1（Elo） | 1,753 | 1,634 |
| Terminal-Bench 4.1 | 61.6% | 53.0% |
| Terminal-Bench-Science 0.1 | 59.0% | 30.5% |
| FrontierCode-AA 2.0 | 40.2% | 28.4% |
| HLE-Diamond | 64.7% | 33.1% |
| GDP.pdf v1.1 | 37.4% | 38.8% |

[Helium 模型页](https://artificialanalysis.ai/models/gemini-helium)与 [1214 模型页](https://artificialanalysis.ai/models/deepseek-v4-1-flash)显示，综合差距并不平均：科学终端和 HLE 拉得远，GDP.pdf 在这次测量反而是 1214 高 1.4 个百分点，未据此判定显著领先。**如果买的是编码助手，不妨直接看模型加工具的组合。** 在 [AA Coding Agent Index v2.1](https://artificialanalysis.ai/agents/coding-agents/comparisons/antigravity-cli-vs-deepseek-harness) 中，Helium xhigh + Antigravity CLI 是 50 分／$1.73／15.0 分钟，1214 Max + DSH 是 49 分／$0.43／19.4 分钟；Helium high + Antigravity 和 1214 High + DSH 同为 47 分，分别 $1.27 和 $0.36。这里换了工具框架，且不是通用九项榜，不能把一分差异归给模型权重。这解释了为什么综合榜高 17 分，不等于买编程助手也有 17 分优势。

**再算自己的 token 账。** 单位是美元／百万 token；Helium 用 [AA 发布计价](https://artificialanalysis.ai/articles/gemini-helium)，1214 用 [DeepSeek 官方价目表](https://api-docs.deepseek.com/quick_start/pricing/)；非高峰价格不适用于所有时间或第三方服务商。

| 端点 / 时段 | 输入未命中 | 输入命中 | 输出 |
|---|---:|---:|---:|
| Google Helium | $1.50 | $0.075 | $7.50 |
| DeepSeek 1214 高峰 | $0.30 | $0.006 | $1.20 |
| DeepSeek 1214 非高峰 | $0.15 | $0.003 | $0.60 |

例如两边都计费输入 100K、输出（含计费思考）20K，无缓存时是 **$0.300 / $0.054 / $0.027**；若同样有 90% 输入命中，则是 **$0.17175 / $0.02754 / $0.01377**，顺序同表。这是等 token 算术，不保证相同请求会消耗同样的 token、达到相同命中率，或交付同样质量。AA 的模型页给 xhigh 与 Max 分别约 166K、235K 输出 token，及 11.2、16.8 分钟加权时间；后者由输出量和速率估算，不是实际部署的 P95。

**我的选择：**代码、批处理和有机器验收的任务先测 1214，把失败、超时或需要更深科学推理的条目交给 Helium 复核；演示文稿优先试 Helium，严肃文档则额外盲评引用和结论。举例，若实际成本碰巧等于 $0.97 和 $3.80、升级要把 Helium 完整跑一遍，1214 先跑再升级的平均 API 成本是 $0.97 + 升级率 × $3.80。升级率低于约 74.5% 才比全部直跑 Helium xhigh 便宜；还必须同时达到同等验收率和 P95 时限。这个门槛是算账起点，不是直接可用的路由承诺。

## 五、LLMAgentBench 为什么也要看协议？

[PR #70](https://github.com/ai-v5/LLMAgentBench/pull/70)中，算子性能建模 Helium (high) 91.25、Neon (high) 91.21，0.04 分没有独立不确定性估计，不能当显著胜出。**测试 A 是另外一项**：Helium 88.89/100% 交付是在取消旧长度限制后得到，而且所有输出都超过旧上限。Neon 是放宽长度后重放旧答；GLM5.3(2) Max 不限长但全部仍在旧限内。不能从这个总表反推同旧上限的成绩，也不能反推 Helium 无法学会简短交付。评估替代，应固定工件长度、工具、时间和验收规则，独立检查两种能力。

## 六、该怎么用？

![任务分流决策 ]({{ '/assets/gemini-helium-model-intelligence.svg' | relative_url }})

默认 high 跑可自动验收的批量工作；困难或高价值样本升 xhigh；事实敏感、长程重试或不可逆任务保留独立核验和旗舰兜底。先记录 P95 端到端、首次可用结果、重试与人工返工；核心指标用 **总实际花费 ÷ 通过独立验收的成品数**。[AA 模型页](https://artificialanalysis.ai/models/gemini-helium)的约 247 输出 tok/s 与约 11 分钟加权任务时间并不矛盾，前者是生成速率，后者还受要生成多少 token 影响。并发子代理一旦被慢尾、外部工具或共享配额卡住，单流速度更不等同于团队提速。

**结论：对 Hydrogen 的效率替代证据充分；对 Opus 的部分工作可纳入替代试验；对全行业，没有斩杀。** Helium 把更多工作推入值得默认尝试的价格带，而不是取消了模型分层。数据截点：2026 年 12 月 20 日；闭源权重和未披露的工程实现不作事实陈述。
