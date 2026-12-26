---
title: "Gemini Helium：追平 Opus 的成绩单，离横扫还远着"
date: 2026-12-20T12:25:00+08:00
summary: "拆解 Gemini Helium 的价格、参数估算、长上下文和终端表现：它确实把一部分旗舰活拉进了便宜档位，但还没到通吃的时候。"
last_modified_at: '2026-12-26'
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
editorial_version: v2
---


Helium 最实在的进步，是把一部分原本要交给旗舰的工作，挪到了更便宜、更适合并发的档位。在 Artificial Analysis（AA）v5.1 上，Helium xhigh 拿到 55 分，和 Claude Opus 5.5 Max 打平，每任务基准成本只有对方的三分之一左右。往上看，Astra、Fable、Neon 仍然领先；往旁边看，GPT-6.2 Sol 只少 1 分，价格却低得多。与其讨论它有没有“横扫全行业”，更实际的问题是：哪些活现在就可以从旗舰挪下来，哪些还得留着。

## 定位与价格：从 Hydrogen 改出来的并发主力

Google 在 12 月 18 日上线了 API 型号 `gemini-helium`。[模型卡](https://deepmind.google/models/model-cards/gemini-helium/)写明它由 Gemini 4 Hydrogen 改造而来；[发布说明](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-helium/)把卖点放在高频复杂任务、并行子代理和编码上。输入支持文本、图像、音频、视频，输出为文本。

上下文规格因接口而异。[Cloud API 文档](https://docs.cloud.google.com/gemini/platform/models/gemini/helium)给的是 1,048,576 token 的总预算，输入、思考和输出共用；单段输出上限 65,536，再长要走 long decode。模型卡另列了默认同步输出最高 128K。两组数字对应不同接口，部署前按你实际调用的端点核对。

单价和 Hydrogen 完全一样：AA 记录的非缓存输入/输出为每百万 token $1.50 / $7.50，缓存输入 $0.075。它省钱靠的不是降单价，而是效率：同样 50 分，Helium 默认 high 的基准任务成本是 $2.28，Hydrogen xhigh 要 $3.61，降了约 37%。把 Helium 推到 xhigh，成本升到 $3.80，比 high 贵约 67%，换来 5 个指数点。两个档位适合不同负载，没必要混着看。

## 参数规模：三种估算，证据强弱差得很远

Google 没有公开 Helium 的总参和激活参数。做容量摸底时，我会把 300B 总参 / 15B 活参当作低置信度的起步假设，再拿 187.5B 总参 / 18.75–62.5B 活参作对照。本站定价公式算出的 1.68T / 77.8B 适合当压力情景用，别当成真实体量。

[Helium 模型卡](https://deepmind.google/models/model-cards/gemini-helium/)写明它从 Hydrogen 改造而来，官方资料一路可追到 Helium ← Hydrogen ← Carbon ← Argon，其中明确披露稀疏 MoE 架构的是 [Argon](https://deepmind.google/models/model-cards/gemini-4-argon/)。四代之间专家数、top-k、宽度、层数有没有变，公开资料没写。下面前两条估算其实都针对前代 Hydrogen，直接套到 Helium，还多了一层“改造没动核心参数结构”的前提。

| 估算来源 | 总参 | 活参 | 参考价值 |
|---|---:|---:|---|
| [AI BENCHY 型号目录](https://aibenchy.com/model/google-gemini-helium-xhigh/) | 300B | 15B | 按 Flash 家族类比 Hydrogen，作者自己也标了低置信度，适合当试算点 |
| [EcoLogits 0.12.0](https://github.com/mlco2/ecologits/blob/0.12.0/ecologits/data/models.json) `models.json` | 187.5B | 18.75–62.5B | Hydrogen 的能耗建模输入，原条目标明架构未公开；活参区间是参数设定 |
| [本站 0.8× 定价代理](/LLMNews/2026/12/02/frontier-top30-model-parameters/) | 约 1.68T | 约 77.8B | 按 $7.50/百万输出 token 套公式得出；和 Hydrogen 同价，必然算出同一个数 |

这三个数字不能拼成“188B 到 1.68T 的置信区间”。前两条是对同一个前代模型的不同猜测，第三条则掺进了硬件成本、利用率和商业定价。总参和活参也未必同向变化：专家切得更细、数量更多时，常驻显存上涨，单 token 计算量反而可能下降。

落实到系统算术上，按 1 字节/参数只算裸权重，三种情景每副本大约分别需要 **300 GB、187.5 GB、1,680 GB**（未计缩放因子、KV cache、激活和运行时余量）。按 [AA 实测](https://artificialanalysis.ai/models/gemini-helium)的约 247 输出 tok/s，用 `2 × 活参 × 输出速率` 粗估线性层算量，分别约 7.4、9.3–30.9、38.4 TFLOP/s。这只是按可见输出速率折算的参考值，毕竟 API 不会暴露并发度、内部思考长度、投机采样和路由开销。要收紧估算，得等分片索引、专家数和 top-k 配置公开。

## 榜单拆开看：哪些强，哪些一般

| 型号与档位 | AA v5.1 | AA 每任务成本 |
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

数据来自 [AA 首发实测](https://artificialanalysis.ai/articles/gemini-helium)和 [v5.1 方法页](https://artificialanalysis.ai/articles/artificial-analysis-intelligence-index-v5-1)。成本是 AA 该测试集上的估算值，与旧版榜单（比如 47、41 分时期）口径不同，不宜跨版本硬比。

细项里最突出的是汇报和演示类输出。AA-Briefcase 上，Helium xhigh 总 Elo 1753，和 Astra Max 的 1751 基本贴平；单看呈现质量，是 1884 对 1802。做报告和 PPT，它值得进候选名单，事实核查和引用完整度另外单独验。终端任务上，AA 两项评测里 Helium 相对 Hydrogen 分别从 55% 升到 62%、从 50% 升到 59%；Google 自己的 Terminal-Bench 4.1 只是 59.7% 到 60.0%，而 Sonnet 5.5 用原生工具跑到 63.9%。不同框架、不同样本拉出的差距很大，这几组数各看各的。

Google 的[评测报告](https://storage.googleapis.com/deepmind-media/gemini/gemini_helium_model_evaluation.pdf)里有两项扎实的提升：GraphWalks（256K–1M）的 BFS F1 从 58.5% 跳到 86.8%，AutomationBench v1.5 五次全过率从 44% 升到 52%。编码修复明显吃脚手架：mini-SWE 上是 9.1% 对 5.3%，换成 Antigravity CLI 变成 18.9% 对 13.5%。视频组对比里 Gemini 能听音频，对手只看帧，条件不对称，这组结果参考价值有限。

AA-Omniscience 上，Helium xhigh 相比 Hydrogen xhigh 准确率从 50% 提到 56%，幻觉率却从 8% 涨到 18%；切到 low 和 minimal，幻觉率升到 30% 和 59%。碰到证据不足或无答案的场景，最好把“老实拒答”和“盲目硬答”拆开评估。

算性价比时别只看单次标价。假设同一批任务单次花费为 C、一次通过率为 p（先不算返工差价），每件合格品的期望尝试成本是 C/p。如果真按 $3.80 对 $1.14 复现出成本差，Helium 的一次通过率要达到 Sol 的 3.33 倍以上才能靠少失败回本——也就是说，只要 Sol 的通过率已经超过 40%，Helium 就算 100% 通过也打不平 API 账。实际选型还要把人工复核、工具重试费和超时损失算进去。

## 对比国内模型：总分领先，但 1214 的账很能打

放到同一张 [AA v5.1 榜单](https://artificialanalysis.ai/leaderboards/models/)里，Helium xhigh 比 DeepSeek V4.1 Flash 1214 Max 高 17 分，基准成本 $3.80 对 $0.97，约 3.92 倍；默认的 Helium high 高 12 分，成本约 2.35 倍。对其他国产模型：Helium xhigh 比 Kimi K3.1 Pro 高 12 分，还便宜约 17%；比 MiniMax-M4 Max 同样高 12 分，价格接近两倍；和 Qwen4 Max 成本相近，高 16 分。1214 的成本用的是 v5.1 下的现行估算 $0.97，旧版 v5.0.2 的 $0.86 不混用。

| AA 子项 | Helium xhigh | DeepSeek 1214 Max |
|---|---:|---:|
| AA-Briefcase v1.1（Elo） | 1,753 | 1,634 |
| Terminal-Bench 4.1 | 61.6% | 53.0% |
| Terminal-Bench-Science 0.1 | 59.0% | 30.5% |
| FrontierCode-AA 2.0 | 40.2% | 28.4% |
| HLE-Diamond | 64.7% | 33.1% |
| GDP.pdf v1.1 | 37.4% | 38.8% |

从 [Helium](https://artificialanalysis.ai/models/gemini-helium) 和 [1214](https://artificialanalysis.ai/models/deepseek-v4-1-flash) 的模型页来看，差距并不均匀。科学终端和 HLE-Diamond 拉得很开，GDP.pdf 上反而是 1214 高 1.4 个百分点。如果你真正要买的是编程助手，更该看“模型 + 工具”打包后的表现：在 [AA Coding Agent Index v2.1](https://artificialanalysis.ai/agents/coding-agents/comparisons/antigravity-cli-vs-deepseek-harness) 里，Helium xhigh + Antigravity CLI 是 50 分 / $1.73 / 15.0 分钟，1214 Max + DSH 是 49 分 / $0.43 / 19.4 分钟；两家的 High 组合都是 47 分，成本分别是 $1.27 和 $0.36。虽然双方用了不同框架，不能把 1 分差距全归到权重身上，但这足以说明：通用总分高 17 分，落到具体编程工具上未必能拉开同等距离。

按百万 token 的单价如下。Helium 取 [AA 发布计价](https://artificialanalysis.ai/articles/gemini-helium)，1214 取 [DeepSeek 官方价目表](https://api-docs.deepseek.com/quick_start/pricing/)，非高峰价只在对应时段生效：

| 端点 / 时段 | 输入未命中 | 输入命中 | 输出 |
|---|---:|---:|---:|
| Google Helium | $1.50 | $0.075 | $7.50 |
| DeepSeek 1214 高峰 | $0.30 | $0.006 | $1.20 |
| DeepSeek 1214 非高峰 | $0.15 | $0.003 | $0.60 |

同样跑 100K 输入 + 20K 输出（含计费思考），无缓存时三者分别是 $0.300 / $0.054 / $0.027；输入缓存命中 90% 时，分别是 $0.17175 / $0.02754 / $0.01377。再看 AA 记录的负载规模：Helium xhigh 和 1214 Max 平均输出约 166K 和 235K token，加权耗时 11.2 分钟和 16.8 分钟（由输出量和速率推算）。

实际选型我会这么排：代码、批处理和能自动验收的任务先交给 1214，失败、超时或需要更深科学推理的单子升级给 Helium；PPT 和汇报材料优先试 Helium，严肃报告再单独盲评引用和结论。粗算一下，按 $0.97 和 $3.80 计费、升级时完整重跑一遍 Helium，两级路由的平均 API 成本是 `$0.97 + 升级率 × $3.80`。升级率压在 74.5% 以下，就比全量直跑 Helium xhigh 省钱，前提是整体通过率和 P95 时限不掉队。

## LLMAgentBench 结果要先看测法

在 [PR #70](https://github.com/ai-v5/LLMAgentBench/pull/70) 里，算子性能建模项 Helium（high）得 91.25、Neon（high）得 91.21，0.04 分的差距没有显著性意义。单独看测试 A，Helium 的 88.89 分和 100% 交付率是在放宽旧长度限制后跑出来的，而且它所有输出都超出了旧上限；Neon 是放宽上限后重放旧答案，GLM5.3(2) Max 虽然不限长但全都在旧限以内。要判断谁能替代谁，得把输出长度、工具、时间和验收规则对齐后重跑。

## 怎么落地

![任务分流决策]({{ '/assets/gemini-helium-model-intelligence.svg' | relative_url }})

稳妥的用法是：能自动验收的批量活先用默认 high，难度高、价值高的再升 xhigh；事实敏感、长链路或不可逆的任务，留好独立核验和旗舰兜底。监控别只盯生成速率。AA 页面上约 247 输出 tok/s 和约 11 分钟加权任务时间同时成立，因为生成量大，单流再快也要跑很久。并发子代理还容易被工具调用、共享配额和慢尾卡住。最后算总账看一个数：总实际花费 ÷ 通过独立验收的成品数。

总体看，Helium 接班 Hydrogen 没有悬念，部分场景里也可以试着替代 Opus，但离横扫行业还远。它做的事很务实：让更多复杂工作进入值得默认先试的价格带。数据截至 2026 年 12 月 20 日。
