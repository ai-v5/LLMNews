---
title: "全球 Top 30 大模型有多大？用参数、报价和算力把旗舰模型拆开看"
date: 2026-12-02T15:00:00+08:00
last_modified_at: "2026-12-02"
summary: "核对 30 款前沿模型的总参和 Decode 激活参数，用 Kimi K3.1 Pro 统一比较 API 报价。结合 Anthropic 财报与 B200 市场报价，检验 Neon 约 3.4T、Fable/Astra 约 9–11T 分别需要什么证据、芯片和架构。"
section: explainer
label: "模型与推理"
tags: [模型规模, MoE, 推理算力, API 定价, Artificial Analysis]
demo: false
sources:
  - title: "Artificial Analysis 模型榜单"
    url: "https://artificialanalysis.ai/leaderboards/models"
  - title: "Anthropic 424B4 IPO 招股书"
    url: "https://www.sec.gov/Archives/edgar/data/2130357/000162828026074944/anthropicpbc-424b4.htm"
  - title: "Kimi K3.1 Pro 模型卡"
    url: "https://huggingface.co/moonshotai/Kimi-K3.1-Pro"
  - title: "Qwen4-Max 官方发布"
    url: "https://www.alibabacloud.com/en/press-room/alibaba-unveils-qwen4-max"
  - title: "Amazon Ergo 官方模型卡"
    url: "https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-ergo-1-0.html"
---

> **免责声明：**闭源模型的参数没有从权重或生产日志中得到验证。表中 H 是可供建模的条件假设，D 是可追溯但未由正式型号文档证实的说法，低、中、高不是统计置信区间。API 报价不是服务商推理成本、实测算力效率或同等质量的任务成本。本文不作采购、投资或型号选型建议。

Claude Fable 5.2 和 GPT‑6.2 Astra 的标准输出都卖 **40 美元／百万 token**，Kimi K3.1 Pro 卖 **10 美元**。要是三个模型的「总参/$」一样，Fable 和 Astra 就都得有 **11.2T**。它们真的有那么大，还是只是卖得更贵？

这道题可以算清楚，但不能只靠价格答出来。**Neon 约 3.4T** 位于现有工作情景上沿，值得优先查证；**Fable/Astra 约 9–11T** 则是另一种规模的部署压力测试。后者是否合理，不只看实验室能不能花这笔钱，还要看**一个副本能装多少权重，以及每个 token 必须经过多少权重**。下面先拆账，再把 30 款模型放回同一张表。

## 一、价格这条线：同样的钱买到了什么？

选 [Kimi K3.1 Pro](https://huggingface.co/moonshotai/Kimi-K3.1-Pro) 做标尺：**总参 2,800B，激活 104B，[输出价 $10/MTok](https://platform.kimi.ai/)**。这里 MTok 为百万计费输出 token。记总参为 P、单个文本 Decode token 的目标模型激活参数为 A、标准输出单价为 p：

- **总参/$** = (P / 2800B) × (10 / p)。它描述「这份 API 价格对应多大一套权重」，不是「客户买到了这些权重」。
- **激活/$** = (A / 104B) × (10 / p)。如果只用约 2A FLOP/token 近似主干线性运算，Kimi 是约 **20.8 PFLOP/$**，其余倍率和激活/$ 相同。这里是累计计算量，不是 PFLOP/s，也未计注意力、路由、草稿、多次前向和重试。

**先用公开反例校验这把尺。** [Qwen4-Max](https://www.alibabacloud.com/en/press-room/alibaba-unveils-qwen4-max) 是 **2.4T/71B**，[Amazon Ergo](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-ergo-1-0.html) 是 **1.1T/55B**。分别按 $4.50 和 $3 的公开输出报价算，前者总参/$ 更高（1.90× 对 1.31×），后者激活/$ 反而更高（1.76× 对 1.52×）。两家的参数都披露了，偏离 1× 不是谁估错了。若强行让它们等于 1×，会把确知的 2.4T 和 1.1T 错反推出 1.26T 和 0.84T。

[DeepSeek V4.1 Flash‑1017](https://api-docs.deepseek.com/quick_start/pricing/) 是更干净的检验：同一个 552B 主干，高峰 $1.20、低峰 $0.60，总参/$ 从 **1.64×** 跳到 **3.29×**，权重没有变。只有在报价不变、且存在独立证据表明两款模型的真实比值该相等时，比值偏低才会提示参数或许估低了。Kimi 的 1× 本身不是这个证据。**这两列最适合用来找异常，不适合拿来调参。**

## 二、财报和 B200 报价能排除哪些解释？

最容易混在一起的是三件事：**公司有多少钱投入、硬件每卡时挂牌多少钱、某个模型每百万 token 赚多少**。现有公开资料只照亮前两件的一部分。

[Anthropic 的 SEC 招股书](https://www.sec.gov/Archives/edgar/data/2130357/000162828026074944/anthropicpbc-424b4.htm) 披露，2026 上半年确认收入约 **163 亿美元**，前三季度约 **332 亿美元**，Q3 单季约 **170 亿美元**。10 月底的 **810 亿美元**是年化运行率，不能写成已确认的全年收入。同期上半年，[MiniMax](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0930/2026093002173.pdf) 确认 **1.166 亿美元**，[智谱](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0924/2026092401583.pdf) 确认 **9.54 亿元人民币**。按 [12 月 2 日 CFETS 中间价](https://www.chinamoney.com.cn/english/bmkcpr/?tab=2) 6.7079 粗折算，Anthropic 约为这两家公开可比公司收入的 **140 倍、115 倍**。这是合并口径和量级比较，不是美国和中国市场整体之比，也不是各自旗舰 API 的收入。

更关键的是成本分账：Anthropic 前三季度按功能重列的 **收入成本约 48.1 亿美元、占收入约 14.5%**，主要是客户服务工作负载；按费用性质披露的 **算力与基础设施约 188.1 亿美元**，还覆盖研发和内部使用。两项重叠，不能相加。收入与投入规模让更大的训练或部署方案具备资金条件，但这些数字既不是 Fable 的单 token 成本，也不能推出它消耗了多少 B200 卡时。

| 算力对照 | 公布价 | 可比边界 |
|---|---:|---|
| [Lambda](https://lambda.com/pricing)，8 卡 HGX B200 按需 | $7.69/卡时，约 ¥51.6 | 公开按需，不是 Anthropic 的合同价 |
| [Nebius](https://nebius.com/prices)，HGX B200 按需 | $8.50/卡时，约 ¥57.0 | 地域、合同、网络和可用库存都会影响实际成本 |
| [KAI 中文市场](https://www.kaicloudpay.com/)，单卡挂牌索引 | ¥50/卡时 | 机房、库存、成交未核实，不能当成中国大陆同条件成交价 |
| [联想公开 TCO 案例](https://lenovopress.lenovo.com/lp2368-on-premise-vs-cloud-generative-ai-total-cost-of-ownership-2026-edition)，8 卡 B200 整机 | 约 $55 万／台 | 是参考配置采购价，不是租金或大客户成交价 |

没找到可核实的大陆 B200 同条件成交价，不能填一个「国内价」来替代。[NVIDIA 申报文件](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000075/nvda-20260726.htm) 说明相关出口许可限制，[Anthropic 自己也披露](https://www.anthropic.com/news/higher-limits-spacex) Claude 横跨 Trainium、TPU 和 NVIDIA GPU。即便知道真实卡时价，也还要知道**同延迟目标下每卡时能服务多少有效 token**，才能比较单位成本。两个海外挂牌价不能解释 Fable/Kimi 的 4 倍输出报价；也不能反过来排除 Fable 的权重更大。

## 三、Top 30 快照：把公开规格、推断和 API 价放到各自的列

样本固定于 **2026-12-02 北京时间的 [AA Intelligence Index v5.0.2](https://artificialanalysis.ai/leaderboards/models)**，保留当前模型表按发布版本分组的前 30 行，以 [Releases](https://artificialanalysis.ai/models/releases) 对照。Max/Xhigh/High 不当作不同权重；Astra、Sol、Terra、Luna 各是不同发布项。Fable、Opus、Sonnet 的 Default Fallback 得分属于**产品端点**，下表权重情景针对主模型，不代表命中 fallback 时仍使用同一套权重。

P 优先为文本主干的唯一权重，A 是典型文本 Decode token 使用的目标权重；视觉塔、外置记忆、MTP 等在能核实的地方另列。Loop 反复执行同一权重不增加 P，但增加实际计算。价格口径是 **≤32k 输入、标准同步文本输出 $/MTok**；能核实一方价时优先一方，其余链接标明来源，峰谷价取高峰。无可核实的可比输出价时留空，不拿订阅价代填。

**A** 官方型号公开数字；**A/B** 公开权重或配置可辅以推导；**B** 前代继承或间接规格；**H** 低置信工程假设；**D/H** 总参为转引、激活为假设。28 款有可比价格；价格倍率的小数位不是对参数精度的承诺。

| # | 模型 | AA | 总参 B | 激活 B | 参数证据 | 输出 $/MTok | 总参/$ | 激活/$ |
|---:|---|---:|---:|---:|---|---:|---:|---:|
| 1 | Claude Fable 5.2 | 65 | 2000 | 120 | H | [40](https://platform.claude.com/docs/en/about-claude/pricing) | 0.18× | 0.29× |
| 2 | GPT‑6.2 Astra | 62 | 3500 | 160 | H | [40](https://developers.openai.com/api/docs/pricing) | 0.31× | 0.38× |
| 3 | Gemini 4 Neon | 62 | 2200 | 110 | H | [15](https://artificialanalysis.ai/models/gemini-4-neon) | 0.52× | 0.71× |
| 4 | Gemini 4 Carbon | 60 | 2200 | 110 | H | [20](https://artificialanalysis.ai/models/gemini-4-carbon) | 0.39× | 0.53× |
| 5 | Claude Opus 5.5 | 59 | 1400 | 90 | H | [20](https://platform.claude.com/docs/en/about-claude/pricing) | 0.25× | 0.43× |
| 6 | GPT‑6.2 Sol | 57 | 1400 | 70 | H | [10](https://developers.openai.com/api/docs/pricing) | 0.50× | 0.67× |
| 7 | Claude Sonnet 5.5 | 55 | 900 | 55 | H | [10](https://platform.claude.com/docs/en/about-claude/pricing) | 0.32× | 0.53× |
| 8 | Gemini 4 Hydrogen | 54 | 650 | 35 | H | [7.5](https://artificialanalysis.ai/models/gemini-4-hydrogen) | 0.31× | 0.45× |
| 9 | GPT‑6.1 Terra | 51 | 600 | 35 | H | [5](https://developers.openai.com/api/docs/pricing) | 0.43× | 0.67× |
| 10 | Gemini 4 Argon | 51 | 2200 | 110 | H | [20](https://artificialanalysis.ai/models/gemini-4-argon) | 0.39× | 0.53× |
| 11 | Muse Wonder Full | 50 | 2500 | 130 | H | — | — | — |
| 12 | Kimi K3.1 Pro | 47 | 2800 | 104 | A | [10](https://platform.kimi.ai/) | 1.00× | 1.00× |
| 13 | Muse Wonder | 44 | 1500 | 75 | H | [20](https://artificialanalysis.ai/models/muse-wonder) | 0.27× | 0.36× |
| 14 | Qwen4‑Max | 43 | 2400 | 71 | A | [4.5](https://artificialanalysis.ai/models/qwen4-max) | 1.90× | 1.52× |
| 15 | Step 5 | 40 | 600 | 27 | B | [2.7](https://artificialanalysis.ai/models/step-5) | 0.79× | 0.96× |
| 16 | Amazon Ergo | 38 | 1100 | 55 | A | [3](https://aws.amazon.com/products/ergo/pricing/) | 1.31× | 1.76× |
| 17 | Claude Haiku 5.5 | 37 | 300 | 25 | H | [0.5](https://platform.claude.com/docs/en/about-claude/pricing) | 2.14× | 4.81× |
| 18 | Muse Ember | 36 | 300 | 20 | H | [0.5](https://research.meta.ai/blog/muse-ember) | 2.14× | 3.85× |
| 19 | Grok 4.7 | 35 | 2100 | 120 | D/H | [6](https://docs.grok.com/developers/models/grok-4.7) | 1.25× | 1.92× |
| 20 | Tencent Hy4 | 35 | 770 | 49 | A | [2.5](https://artificialanalysis.ai/models/tencent-hy4) | 1.10× | 1.88× |
| 21 | DeepSeek V4.1 Flash‑1017 | 32 | 552 | 16 | A | [1.2](https://api-docs.deepseek.com/quick_start/pricing/) | 1.64× | 1.28× |
| 22 | GLM‑5.3 | 32 | 753 | 40 | A/B | [4.4](https://artificialanalysis.ai/models/glm-5-3) | 0.61× | 0.87× |
| 23 | ERNIE 5.5 Flash Preview | 31 | 280 | 14 | A | [1.13](https://artificialanalysis.ai/models/ernie-5-5-flash) | 0.88× | 1.19× |
| 24 | Inkling 2 Small | 31 | 594 | 17 | A | [1](https://artificialanalysis.ai/models/inkling-2-small) | 2.12× | 1.63× |
| 25 | MiMo‑V2.6‑Pro | 30 | 1020 | 42 | A | [0.87](https://artificialanalysis.ai/models/mimo-v2-6-pro) | 4.19× | 4.64× |
| 26 | Ling 3.1 Flash‑1019 | 30 | 560 | 25 | A | [0.9](https://artificialanalysis.ai/models/ling-3-1-flash) | 2.22× | 2.67× |
| 27 | MiniMax‑M3.1‑Flash | 29 | 428 | 23 | A | [0.6](https://artificialanalysis.ai/models/minimax-m3-1-flash) | 2.55× | 3.69× |
| 28 | Qwen3.8‑Flash‑Next | 28 | 125 | 6 | A | [0.47](https://artificialanalysis.ai/models/qwen3-8-flash-next) | 0.95× | 1.23× |
| 29 | JoyAI‑VL‑Preview | 28 | 284 | 13 | B | — | — | — |
| 30 | GPT‑6 Luna | 28 | 180 | 12 | H | [0.5](https://developers.openai.com/api/docs/pricing) | 1.29× | 2.31× |

第 31 行 **GLM‑5.3‑Flash Max** 同为 AA 显示 **28 分**，[官方为 320B/18B](https://huggingface.co/zai-org/GLM-5.3-Flash)，[输出 $0.50](https://artificialanalysis.ai/models/glm-5-3-flash)，两列为 **2.29× / 3.46×**。它不计入前 30 的分母；相同显示分数下的边界名次不应被解读为能力断层。

### 那些看似相近、其实口径不同的数字

- **正式型号优先。** [Hy4](https://huggingface.co/tencent/Hy4) 的 770B/49B 不含 3.3B DFly2 或视觉塔；[ERNIE 5.5 Flash](https://huggingface.co/baidu/ERNIE-5.5-Flash-Preview)、[Ling 3.1 Flash‑1019](https://huggingface.co/inclusionAI/Ling-3.1-flash-1019)、[MiniMax M3.1 Flash](https://huggingface.co/MiniMaxAI/MiniMax-M3.1-Flash) 分别回到精确模型卡。[MiMo V2.6 Pro](https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Pro-RL) 与 [Inkling 2 Small](https://thinkingmachines.ai/model-card/inkling-2-small/) 的发布数字也不等于任一 API 提供方用了相同 serving 配方。
- **外置存储和草稿别算两次。** [DeepSeek V4.1 Flash 系列](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash) 的 552B 是主干，另有 196B Engram。纳入 Engram 的容量口径为 748B，高峰总参/$ 约 2.23×；目标路径 Prefill 8B、Decode 16B，不能拿 16B 算所有 token。[Qwen3.8 Flash Next](https://huggingface.co/Qwen/Qwen3.8-Flash-Next) 的 125B 是主体；加 51B n-gram 为 176B，再加 4B MTP 为 180B，三项不是同类计算负载。
- **间接证据不能因为多处转引变成官方。** [Step 5 正式版](https://www.stepfun.com/step-5) 的 600B/27B 是从 [Preview](https://www.stepfun.com/step-5-preview/) 继承的情景；正式版表现与输出长度不同，不能当权重已证实。[JoyAI‑VL‑Preview](https://artificialanalysis.ai/models/joyai-vl) 的 284B/13B 来自 AA 型号页，未核实公开权重。Muse Wonder Full 的 Muse Code 订阅不能换成输出单价。
- **GLM‑5.3 是一个可以复算的例子。** [配置](https://huggingface.co/zai-org/GLM-5.3/blob/main/config.json) 显示 75 个 target MoE 层、宽度 6144、专家中间层 2048、256 选 8。未激活的 routed 权重约 `75×248×3×6144×2048 = 702.13B`。从约 753B 封装直接减会得到约 50.9B；[索引](https://huggingface.co/zai-org/GLM-5.3/blob/main/model.safetensors.index.json) 另有一层 MTP，仅 257 个专家的三块矩阵就约 9.70B。再扣这层及其余参数，目标激活回到 **约 40B**。这是核量级，不把分片字节数等同参数；如果总参/$ 也改为约 743B target 权重口径，0.61× 变约 0.60×。

[下载 30 行数据和逐行来源 CSV]({{ '/assets/frontier-top30-model-parameters.csv' | relative_url }})。12 款证据为 A 或 A/B 的模型里，按表内口径的激活率中位数 **4.63%**，跨度 **2.86%–6.36%**。它只描述有较好证据的一小组稀疏模型，不是闭源旗舰的真实分布。

## 四、闭源模型怎么估：先区分结构上可行和证据支持

![单个 token 通过 MoE 的共享通路和路由专家，解释哪些权重参与执行、哪些只是要存下来]({{ '/assets/top30-moe-token-weight-flow.svg' | relative_url }})

在一个等尺寸专家的简化 MoE 中，P 是总参，S 是共享专家、常开 FFN、注意力等公用路径的参数，K/E 是每层选中的专家比例。用 **A ≈ S + (P−S)×K/E** 检查结构自洽。下表各组低、中、高成对使用；示例取 K/E=1/32，回算所需 S。它只能说「这样的参数组合能写成某种 MoE」，不能证明该厂商用了这些专家数，也不表示中值是最可能的真值。

| # | 模型 | 低 / 中 / 高：总参 B | 低 / 中 / 高：激活 B | 示例 K/E | 隐含 S（低 / 中 / 高，B） |
|---:|---|---:|---:|---:|---:|
| 1 | Claude Fable 5.2 | 1200 / 2000 / 3200 | 70 / 120 / 200 | 16/512 | 33.5 / 59.4 / 103.2 |
| 2 | GPT‑6.2 Astra | 2000 / 3500 / 5000 | 100 / 160 / 260 | 16/512 | 38.7 / 52.3 / 107.1 |
| 3 | Gemini 4 Neon | 1200 / 2200 / 3500 | 70 / 110 / 180 | 16/512 | 33.5 / 42.6 / 72.9 |
| 4 | Gemini 4 Carbon | 1200 / 2200 / 3500 | 70 / 110 / 180 | 16/512 | 33.5 / 42.6 / 72.9 |
| 5 | Claude Opus 5.5 | 800 / 1400 / 2400 | 55 / 90 / 150 | 16/512 | 31.0 / 47.7 / 77.4 |
| 6 | GPT‑6.2 Sol | 800 / 1400 / 2200 | 45 / 70 / 120 | 16/512 | 20.6 / 27.1 / 52.9 |
| 7 | Claude Sonnet 5.5 | 500 / 900 / 1500 | 35 / 55 / 90 | 16/512 | 20.0 / 27.7 / 44.5 |
| 8 | Gemini 4 Hydrogen | 300 / 650 / 1000 | 20 / 35 / 55 | 8/256 | 11.0 / 15.2 / 24.5 |
| 9 | GPT‑6.1 Terra | 300 / 600 / 1000 | 20 / 35 / 60 | 8/256 | 11.0 / 16.8 / 29.7 |
| 10 | Gemini 4 Argon | 1200 / 2200 / 3500 | 70 / 110 / 180 | 16/512 | 33.5 / 42.6 / 72.9 |
| 11 | Muse Wonder Full | 1500 / 2500 / 4000 | 80 / 130 / 220 | 16/512 | 34.2 / 53.5 / 98.1 |
| 13 | Muse Wonder | 900 / 1500 / 2500 | 50 / 75 / 130 | 16/512 | 22.6 / 29.0 / 53.5 |
| 17 | Claude Haiku 5.5 | 150 / 300 / 600 | 15 / 25 / 45 | 4/128 | 10.6 / 16.1 / 27.1 |
| 18 | Muse Ember | 180 / 300 / 500 | 12 / 20 / 35 | 4/128 | 6.6 / 11.0 / 20.0 |
| 19 | Grok 4.7 | 1800 / 2100 / 2600 | 80 / 120 / 180 | 16/512 | 24.5 / 56.1 / 101.9 |
| 30 | GPT‑6 Luna | 90 / 180 / 350 | 8 / 12 / 20 | 4/128 | 5.4 / 6.6 / 9.4 |

**证据最强的是结构关系，不一定是数字。** [Gemini 4 Argon](https://deepmind.google/models/model-cards/gemini-4-argon/) 官方说明为大型稀疏 MoE；[Carbon](https://deepmind.google/models/model-cards/gemini-4-carbon/) 基于 Argon，[Neon](https://deepmind.google/models/model-cards/gemini-4-neon/) 和 [Hydrogen](https://deepmind.google/models/model-cards/gemini-4-hydrogen/) 的架构说明指向 Carbon。这样可以构造「同总参、不同推理预算」的对照，但不证明三者参数相等；Hydrogen 的小参数工作点也不代表官方证实蒸馏。[OpenAI 系统卡](https://deploymentsafety.openai.com/gpt-6-2-astra-sol) 与 [Anthropic 的 Fable/Claude 说明](https://www.anthropic.com/claude-fable-and-mythos-5-2) 能核实产品和评估关系，不能独立确定大小。[Meta](https://research.meta.ai/blog/muse-wonder) 证实 Wonder 和 Full 使用更强的基座，但没公布专家设置；[Muse Spark Open](https://research.meta.ai/blog/muse-spark-open) 的 816B/42B 只作为同厂参照。对没有公开确认结构的型号，较小的 dense 或不同稀疏率仍是备选。

**Grok 4.7 的总参和激活要用两条证据来读。** [2026-07-28 Musk 的 X 原帖](https://x.com/elonmusk/status/2082123925283041545) 这次公开查读未能直接打开；[当时转引](https://www.webull.ca/news-detail/15305609313608704) 和[带日期的原帖索引](https://cellcog.ai/blog/grok-4-7-release-date/) 指向 2.1T。[发布页](https://spacexsi.com/news/grok-4-7) 仅确认 4.7 使用比 4.6 更大的底座。不能把 4.8 的说法搬过来补证。即使接受 2.1T，以 16/512 为例，S=24B 时只得到约 89B 激活；要达到表里的 120B 则需 S 约 56.1B。后者是单独的假设，不是从 Musk 的总参数字推导出的事实。

<a id="21-财报与-b200-价格把-08--1-当成上探情景"></a>
<a id="21-财报与-b200-价格把-08x--1x-当成上探情景"></a>

## 五、把旗舰放到 0.8× 和 1×，部署会怎样？

把第一节的公式往回解：**P = 2.8T ×（输出价/$10）×目标倍率**。这不是估参方法，而是回答「为了满足这个比较值，架构和硬件要付出什么」的压力测试。主表中值不变。

| 模型 | 主表工作点（总参 / 激活） | 达到 0.8× 的总参 | 达到 1× 的总参 | 判断 |
|---|---:|---:|---:|---|
| Gemini 4 Neon，$15 | 2.2T / 110B | **3.36T** | **4.20T** | 3.36T 落在 3.5T 的原高情景内，优先追；4.20T 已超出 |
| Claude Opus 5.5，$20 | 1.4T / 90B | **4.48T** | **5.60T** | 远高于原 2.4T 高情景，不作基准 |
| Claude Fable 5.2，$40 | 2.0T / 120B | **8.96T** | **11.20T** | 独立的高容量情景 |
| GPT‑6.2 Astra，$40 | 3.5T / 160B | **8.96T** | **11.20T** | 同样只作高容量情景；不能用 Anthropic 财务替 OpenAI 背书 |

以 Fable 举例，**同样的约 9–11T 有两种完全不同的服务画像**：

1. **容量涨，计算不等比例涨。** 仍按 120B 激活，则激活率约 **1.07%–1.34%**。如果沿用 1/32 的路由比例，哪怕不加任何常开参数，激活已至少 **280–350B**。所以「9–11T、120B、原路由不变」三项不能同时成立。若把等宽专家示例改为 16/2048，S 约 33–50B 可在数学上匹配 120B；这只是结构可行性示意，不是型号证据。它首先是**权重驻留、专家路由和通信**的问题。
2. **容量和每 token 算量一起涨。** 如果连激活/$ 也要达到 0.8–1×，$40 对应的就是 **333–416B 激活**。按 2A 近似，目标线性层约 **666–832 GFLOP/token**，约为 120B 情景的 2.8–3.5 倍，尚不含 attention 和系统开销。这和「仅增加冷专家」不是同一类设计。

### 先算能否装下，再谈吞吐和任务成本

[H200 141 GB、B200 180 GB](https://docs.nvidia.com/reference-architectures/hgx-ai-factory/components)，假设只有 85% HBM 可给模型权重。按每参数 1 B / 0.5 B 的裸权重算容量预算，向上取整。下表是**容量底线**，不含 KV、scale、专家复制、工作区、并行整除或跨机网络；H200 4-bit 列只表达存储，并不说明它可原生走与 Blackwell 相同的 FP4 算子。

| 模型 / 情景 | 权重口径 | FP8 / FP4 裸权重 GB | H200 FP8 / FP4 | B200 FP8 / FP4 | 2A 近似 GFLOP/token |
|---|---|---:|---:|---:|---:|
| GPT‑6.2 Astra（情景） | 3500B | 3500 / 1750 | 30 / 15 | 23 / 12 | 320 |
| Kimi K3.1 Pro | 2800B | 2800 / 1400 | 24 / 12 | 19 / 10 | 208 |
| Qwen4‑Max | 2400B | 2400 / 1200 | 21 / 11 | 16 / 8 | 142 |
| Amazon Ergo | 1100B | 1100 / 550 | 10 / 5 | 8 / 4 | 110 |
| Grok 4.7（情景） | 2100B | 2100 / 1050 | 18 / 9 | 14 / 7 | 240 |
| Tencent Hy4 | 770B | 770 / 385 | 7 / 4 | 6 / 3 | 98 |
| DeepSeek V4.1 Flash‑1017 | 552B | 552 / 276 | 5 / 3 | 4 / 2 | 32 |
| Inkling 2 Small | 594B | 594 / 297 | 5 / 3 | 4 / 2 | 34 |
| MiMo‑V2.6‑Pro | 1020B | 1020 / 510 | 9 / 5 | 7 / 4 | 84 |
| Qwen3.8‑Flash‑Next | 125B | 125 / 62.5 | 2 / 1 | 1 / 1 | 12 |
| Fable/Astra（9–11T 压力情景） | 8960–11200B | 8960–11200 / 4480–5600 | 75–94 / 38–47 | **59–74 / 30–37** | 取决于是否保持低激活 |

这一步是要问生产副本如何分片，不能把一个机柜的峰值算力直接除以 A。当输入很长，**Prefill** 的 attention/index 和 KV 很可能改变瓶颈；**Decode** 则要看权重复用、最慢专家和互联。测量时用同一模型、同上下文、同真实并发和 SLO，对比实际 HBM bytes、端到端 goodput 与 P99。仅以 KV 为例，80 层、8 个 KV heads、128 维的 BF16 GQA，在 128,000 token 约 **41.9 GB/序列**；40 层、每层 576 个 BF16 单元的 latent KV 则约 **5.90 GB/序列**。这两个假设的 KV 差距，不能从总参比例看出来。

**最后一关是任务质量。** AA 上 Kimi 47 分约 $3.68/评测任务、Ergo 38 分约 $1.67、Astra 62 分约 $4，三个数不在同一成功率上。真实业务应该在相同成功率和延迟门槛下，对比 `(输入 + 输出 + 缓存 + 工具 + 重试账单) / 完成目标的任务数`。便宜的 MTok、低激活和低任务成本，可能各自指向不同的模型。

## 结论：下一条该找的证据

先验证 **Neon 约 3.4T 是否能找到结构或副本部署旁证**；把 **Fable/Astra 约 9–11T** 保留给规模规划，暂不写入参数中值。真正能促成上修的是**具体副本的卡数、已知量化、设备权重占用、专家复制和 offload**；要区分 120B 与 400B 级激活，还需要足以控制并发、上下文和时延目标的吞吐证据。财报回答「有没有资源做」，API 报价回答「卖多少钱」，只有这些部署与模型证据才能逐步回答「它实际上有多大」。
