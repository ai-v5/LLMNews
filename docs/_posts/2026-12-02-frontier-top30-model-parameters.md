---
title: "全球 Top 30 模型有多大？总参、激活参数和每美元计算量拆开看"
date: 2026-12-02T15:00:00+08:00
last_modified_at: "2026-12-02"
summary: "逐款核对 AA 榜单前 30 的模型参数。已披露的回到模型卡，闭源给条件情景；用 Kimi K3.1 Pro=1× 对比总参/$ 和激活/$，并用公开案例解释为何不能据此反推真实模型大小。"
section: explainer
label: "模型与推理"
tags: [模型规模, MoE, 推理算力, API 定价, Artificial Analysis]
demo: false
sources:
  - title: "Artificial Analysis 模型榜单与模型版本"
    url: "https://artificialanalysis.ai/leaderboards/models"
  - title: "Kimi K3.1 Pro 官方模型卡"
    url: "https://huggingface.co/moonshotai/Kimi-K3.1-Pro"
  - title: "Qwen4 Max 官方发布"
    url: "https://www.alibabacloud.com/en/press-room/alibaba-unveils-qwen4-max"
  - title: "Amazon Ergo 官方模型卡"
    url: "https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-ergo-1-0.html"
---

> **免责声明**：本文不是模型厂商披露，也未接触闭源权重。标为 H 的数字是用于算力/容量建模的条件情景，不是实测、不是真实参数的统计区间，也不代表我们知道它在区间内；D 为负责人公开说法的转引，未获型号技术文档确认。API 报价不等于厂商推理成本、算力效率或任务成功性价比，不宜单独用于采购、估值或架构定型。

同一个「3T 级模型」，可能要存下近 3T 参数，却只让约 100B 权重参与一个文本 token 的主要线性计算。反过来，一个激活参数很小的模型，一次任务如果输出、思考和重试更多，也不会自动更便宜。这是为什么比较前沿模型，**至少需要分开看三张账：总参决定权重容量，激活参数近似每 token 主干工作量，API 单价是客户付的账单**。三者有关系，但不能倒着当等式。

## 1. 样本怎么选，参数怎么数

截至 **2026-12-02（北京时间）**，取 [AA Intelligence Index v5.0.2 模型榜](https://artificialanalysis.ai/leaderboards/models) 当前模型表中，以发布版本分组的代表行；与 [Releases 页面](https://artificialanalysis.ai/models/releases) 对照。同一个 model ID 的 Max / Xhigh / High 不重复计算参数；Astra、Sol、Terra 和 Luna 分开。保留 AA 原表顺序，末尾显示同为 28 分的 GLM-5.3-Flash 在原表第 31 行，本文放在表下补列，不把第 30/31 行解释成精度稳定的能力差距。Fable、Opus 和 Sonnet 在榜单的 Default Fallback 是**产品路由的评估结果**，不等于主模型的纯 checkpoint 得分；这三行的参数情景针对所标的主模型而非整个混合端点。AA 也不是训练损失曲线。

- **总参**：独立权重元素的数量，优先用文本主干官方口径；只要有合理证据才单列视觉塔、外置记忆、draft/MTP 或打包差异。共享参数和 recurrent/loop Transformer 重复调用只算一份权重。
- **激活**：一个标准文本 decode token 的目标模型参与路径，MoE 不把未选专家计入；等权重多次调用不重复计为新参数，但会增加实际 FLOP。采用厂商口径时仍可能因 embedding/lm head、注意力或共享模块处理略有差异。
- **证据标签**：A 官方型号公开值；A/B 官方权重或配置加推导；B 前代继承或间接规格；H 纯情景、低置信；D/H 为总参与 active 分别使用不同证据。对 H 行不报虚构的置信概率。显示小数的价格比是算术精度，不是模型估计精度。

## 2. 完整表：总参、Decode 激活与价格

以 [Kimi K3.1 Pro](https://platform.kimi.ai/) 的 **2,800B / 104B / $10 每百万输出 token** 为 1×。同一参考场景为不超过 32k 输入的标准同步文本，优先一方公开价，否则用表内可追溯的 AA 对应价；不混用输入、cache、Batch、Fast、订阅或任务成本。峰谷价采用高峰作主表基准，长上下文价格另议。未公开可比 API 价的两个模型不做零价除法；它们的参数行仍完整。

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

同分观察项：**GLM-5.3-Flash Max**，AA 28 分，[官方 320B/18B](https://huggingface.co/zai-org/GLM-5.3-Flash)，[输出价 $0.50](https://artificialanalysis.ai/models/glm-5-3-flash)，**2.29× / 3.46×**。不纳入 Top 30 样本分母。

**参数范围说明**：GLM-5.3 的 753B 为公开权重封装量级，含额外 MTP 级，不能与完全剔除草稿的主干严格等同；若按约 743B target 权重作敏感性，0.61× 变约 0.60×。DeepSeek 用 552B 主干，若纳入 196B Engram，则为 748B，按高峰价总参/$ 变约 2.23×；其 Prefill 只有 8B 激活，不能用 16B 算所有 token。Qwen3.8 Next 用 125B 文本主体；加 51B n-gram 得 176B（总参/$ 1.34×），再加 4B MTP 得 180B（1.37×）；这不把 n-gram 存储等同于每 token 稠密计算。

### 如何读「总参/$」：找异常，不用它倒推参数

总参/$ 是估算总参除以标准 API 输出单价，再以 Kimi K3.1 Pro 归一化。**只有在价格固定，而且有独立理由认为两种模型的真实总参/$ 应相同的前提下**，比值偏高才提示总参可能估高了，偏低才提示可能估低了。1× 本身没有这种约束力。

以两个官方披露参数的模型为反例：[Amazon Ergo](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-ergo-1-0.html) 为 1.1T，在 $3/百万输出 token 的口径下是 **1.31×**；[Qwen4-Max](https://artificialanalysis.ai/models/qwen4-max) 为 2.4T，在 $4.50 的对应口径下是 **1.90×**。若强行让它们回到 1×，会反推出 0.84T 和 1.26T，反而把已披露的正确数字压低。再看 [DeepSeek V4.1 Flash‑1017](https://api-docs.deepseek.com/quick_start/pricing/)：同一套 552B 主干，只因输出价从高峰 $1.20 变低峰 $0.60，总参/$ 就从 1.64× 变为 3.29×，权重一项也没变。

因此，高低值只用来**挑出值得复核的模型**。先查价格档位、参数口径、MoE 的激活比例和硬件部署线索，再决定是否调整假设。激活/$ 更接近按 API 报价折算的每 token 计算量，但同样不是厂商真实推理成本；如果估参时已经参考过价格，就不能再用这列反过来证明估参正确。

计算式：总参/$ = (该模型总参 / 2800B) × (10 / 输出价)；激活/$ 把分子换成 A / 104B。若线性层近似 2A FLOP/token，Kimi 每美元可买 10 万 billed output tokens，对应约 **20.8 PFLOP/$ 的主干线性层代理**，相对倍率就是激活/$。这是计算量而非算力频率，不是端到端实测。更高也可能只是低价。Grok [短档 $6、长档 $12](https://docs.grok.com/developers/models/grok-4.7) 使两列约减半；Haiku [>100k 输入时 $0.50→$2.50](https://platform.claude.com/docs/en/about-claude/pricing)，约 **2.14/4.81×→0.43/0.96×**；同样不要求参数变化。

### 2.1 财报与 B200 价格：把 0.8× / 1× 当成上探情景

**本表不改原有参数中值，也不把 0.8× / 1× 当成海外模型的合理价格线。** 它回答一个条件问题：如果某个型号的「总参/$」真做到 Kimi 的 0.8 倍或 1 倍，在当前报价下需要多大？计算式是 `总参 = 2.8T ×（输出价 / $10）×目标倍率`。

| 模型 | 标准输出 $/MTok | 原低 / 中 / 高（T） | 0.8× 对应总参 | 1× 对应总参 | 这组数怎么用 |
|---|---:|---:|---:|---:|---|
| Gemini 4 Neon | 15 | 1.2 / 2.2 / 3.5 | **3.36T** | **4.20T** | **约 3.4T** 已落在原情景上沿内，值得优先查证；4.2T 仍是扩展情景 |
| Claude Opus 5.5 | 20 | 0.8 / 1.4 / 2.4 | **4.48T** | **5.60T** | 高于原区间，不作为中值修正 |
| Claude Fable 5.2 | 40 | 1.2 / 2.0 / 3.2 | **8.96T** | **11.20T** | **约 9–11T** 的高容量压力情景，不是新估计 |
| GPT‑6.2 Astra | 40 | 2.0 / 3.5 / 5.0 | **8.96T** | **11.20T** | 同样只保留为高容量压力情景，不把 Anthropic 的财务数据套给 OpenAI |

**收入规模支持资源投入，不等于证明模型更大。** [Anthropic 2026 年 11 月 19 日 SEC 招股书](https://www.sec.gov/Archives/edgar/data/2130357/000162828026074944/anthropicpbc-424b4.htm) 披露：2026 年上半年确认收入约 **163 亿美元**，前三季度约 **332 亿美元**，Q3 单季约 **170 亿美元**。10 月底的 **810 亿美元**是年化收入运行率，不是已确认的全年收入。对照同一上半年，[MiniMax 合并收入](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0930/2026093002173.pdf) 为 **1.166 亿美元**，[智谱合并收入](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0924/2026092401583.pdf) 为 **9.54 亿元人民币**；按 [12 月 2 日 CFETS 中间价 6.7079](https://www.chinamoney.com.cn/english/bmkcpr/?tab=2) 仅作量级折算，Anthropic 分别约为 **140 倍、115 倍**。这是选定公司的合并收入对照，不是国内外整体收入，更不是旗舰 API 的收入比。

Anthropic 前三季度的客户服务收入成本，按功能重列为约 **48.1 亿美元**，占收入 **14.5%**；按费用性质分类的全公司「算力与基础设施」约 **188.1 亿美元**，包含客户服务、研发和内部使用，两项有交叉，不能相加。招股书未披露 Fable 单独的毛利或每 token 成本。高报价既可能覆盖更重的模型，也可以来自企业服务、定价策略等因素；公司级数据只能证明有较强的资源投入能力。

**B200：海外公开报价能核对，大陆同条件成交价不能。** [Lambda](https://lambda.com/pricing) 的 8 卡 HGX B200 按需约 **$7.69/卡时（约 ¥51.6）**，[Nebius](https://nebius.com/prices) 的 HGX B200 按需约 **$8.50（约 ¥57.0）**。[KAI 中文市场](https://www.kaicloudpay.com/) 有单卡 **¥50/时**的公开索引，但未核实机房位置、库存或成交，不能当作大陆同配置采购或租赁价。[联想公开 TCO 案例](https://lenovopress.lenovo.com/lp2368-on-premise-vs-cloud-generative-ai-total-cost-of-ownership-2026-edition) 的 8 卡 B200 参考整机约 **55 万美元**，与云卡时、大客户合约不是一回事。[NVIDIA 申报文件](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000075/nvda-20260726.htm) 披露相关出口许可要求；[Anthropic](https://www.anthropic.com/news/higher-limits-spacex) 也明确在 Trainium、TPU 和 NVIDIA GPU 等平台上训练或服务 Claude。**没有依据用单一 B200 挂牌价解释 Fable 对 Kimi 的 4 倍输出报价。**

**真正要变的是架构约束，不只是数字。** 以 Fable 为例，如果总参从原情景扩到 8.96–11.20T、Decode 激活维持原中值 120B，激活比例约 **1.07%–1.34%**。原表的示例路由 K/E=1/32 在此不成立：只算路由部分的数学下限已经是 **280–350B**，再加常开部分只会更高。要保住 120B，需要更稀疏的路由、更多非逐 token 执行的容量，或其他架构变化。反过来，如果还要求「激活/$」也做到 0.8–1×，则需要 **333–416B** 激活，才是显著提高每 token 主干算量的情景。

只看 4-bit 裸权重，8.96–11.20T 就是 **4.48–5.60 TB**；沿用下文 180 GB B200、85% HBM 给权重的假设，约 **30–37 张**的容量底线，实际还要算量化元数据、KV、拓扑与并行切分。能规划出这样的副本，不等于这些厂商已经这样部署。下一步应优先核对 **副本卡数、量化格式、device 侧权重占用和 offload**，再决定是否上调参数中值。

## 3. 逐款参数证据和不能外推的地方

1. **Claude Fable 5.2**：[Anthropic 发布页](https://www.anthropic.com/claude-fable-and-mythos-5-2)。Fable 与 Mythos 同底模，榜单 Default Fallback 是产品端点结果。取旗舰档稀疏情景；150–300B dense 是另一假设。
2. **GPT‑6.2 Astra**：[OpenAI 系统卡](https://deploymentsafety.openai.com/gpt-6-2-astra-sol)。官方证实版本定位与测试条件，不给宽度/权重/路由；3.5T 是偏激进的容量压力情景，200–400B dense 也不能用公开 API 排除。
3. **Gemini 4 Neon**：[Neon 模型卡](https://deepmind.google/models/model-cards/gemini-4-neon/)。架构说明指向 Carbon。先测试同规模假设，但引用另一张架构卡不等于 checkpoint、规模或路由相同。
4. **Gemini 4 Carbon**：[Carbon 模型卡](https://deepmind.google/models/model-cards/gemini-4-carbon/)。官方说基于 Argon、使用更多 thinking tokens。让它与 Argon 采用等规模情景，不用更高分数抬高参数。
5. **Claude Opus 5.5**：[Opus 5.5 官方文档](https://platform.claude.com/docs/en/models/opus-5-5/overview)。API 版本和定位已知，容量按 Fable 以下的旗舰档建模。110–230B dense 是独立备选，未见权重证据。
6. **GPT‑6.2 Sol**：[OpenAI 系统卡](https://deploymentsafety.openai.com/gpt-6-2-astra-sol)。Astra / Sol 是独立发布项；没有同比例减参证据，不能按 $40/$10 除以四。90–160B dense 也可列为备选。
7. **Claude Sonnet 5.5**：[Sonnet 5.5 官方文档](https://platform.claude.com/docs/en/models/sonnet-5-5/overview)。标准档；质量、推理时间和价格都不足以反推权重。70–120B dense 解释仍开放。
8. **Gemini 4 Hydrogen**：[Hydrogen 模型卡](https://deepmind.google/models/model-cards/gemini-4-hydrogen/)。快档，模型卡也指向 Carbon。缩规模是为了构造部署情景，不表示官方确认剪枝/蒸馏；也可能是同一规模、不同推理配额。
9. **GPT‑6.1 Terra**：[Terra 官方 API 型号](https://developers.openai.com/api/docs/models/gpt-6.1-terra)。小于旗舰作为压力测试设定。45–90B dense 与稀疏低激活情景，都可能解释同一商业定位。
10. **Gemini 4 Argon**：[Argon 模型卡](https://deepmind.google/models/model-cards/gemini-4-argon/)。官方明确大规模稀疏 MoE，未披露数字。同 4、3 构成一组相关情景，不能当三条独立证据。
11. **Muse Wonder Full**：[Meta 发布页](https://research.meta.ai/blog/muse-wonder)。Meta 说明 Wonder 和 Full 建在更大的基座上。Full 不和 Wonder 合并；付费订阅不能换算标准输出价。未公开可确认的专家数。
12. **Kimi K3.1 Pro**：[Kimi 精确版本模型卡](https://huggingface.co/moonshotai/Kimi-K3.1-Pro)。官方 2.8T/104B；以型号自己的模型卡为准，而不是从 K3 推算。混合量化与实际推理资源另算。
13. **Muse Wonder**：[Meta 发布页](https://research.meta.ai/blog/muse-wonder)。用同厂公开 Muse Spark Open 816B/42B 当工程参照，不将其看作 Wonder 的实测结构。105–240B dense 作为备选。
14. **Qwen4‑Max**：[阿里云发布说明](https://www.alibabacloud.com/en/press-room/alibaba-unveils-qwen4-max)。厂商直接披露 2.4T/71B。上一代同为 2.4T、激活却更多，直接反驳「总参不变则每 token 成本不变」。
15. **Step 5**：[正式版与公开预览](https://www.stepfun.com/step-5)。正式版展示了相对 Preview 的质量/输出长度变化；600B/27B 取自公开 Preview，是正式版的继承情景而非正式版权重实测。
16. **Amazon Ergo**：[Bedrock 模型卡](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-ergo-1-0.html)。官方 1.1T/55B。公开价格和重量均可核实，可作跨厂基准。
17. **Claude Haiku 5.5**：[Haiku 5.5 官方文档](https://platform.claude.com/docs/en/models/haiku-5-5/overview)。小型快档；25–65B dense 也未排除。超过 100k 的档位变化不是换权重的证据。
18. **Muse Ember**：[Meta 发布页](https://research.meta.ai/blog/muse-ember)。官方证实定位以及使用 Wonder Full 参与训练，不等于继承教师的参数。30–70B dense 备选。
19. **Grok 4.7**：[SpaceXSI 发布页](https://spacexsi.com/news/grok-4-7)。官方只确认比 4.6 基座大。2.1T 是 Musk 先前公开说法的转引，120B 是独立工程假设；不要沿用 4.8 的数字。
20. **Tencent Hy4**：[Tencent Hy4 正式权重](https://huggingface.co/tencent/Hy4)。正式语言主干 770B/49B；78 层、77 层 MoE，256 路由专家取 8、另 1 共享，不混入 3.3B DFly2 与视觉塔。
21. **DeepSeek V4.1 Flash‑1017**：[1017 权重与 V4.1 技术资料](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017)。V4.1 系列规格 552B 主干，另 196B Engram；官方架构口径 Prefill 8B / Decode 16B。用 1017 的服务价，不把运行中 draft 算到 target 每 token 权重。
22. **GLM‑5.3**：[GLM 正式配置](https://huggingface.co/zai-org/GLM-5.3/blob/main/config.json)。公开权重近 753B 封装口径含 MTP；以 FFN 形状审计，target 激活约 40B 量级，细节见下。
23. **ERNIE 5.5 Flash Preview**：[百度精确型号模型卡](https://huggingface.co/baidu/ERNIE-5.5-Flash-Preview)。280B/14B 来自正式发布的 Preview 本身，不把它写成非 Preview SKU。
24. **Inkling 2 Small**：[Thinking Machines 模型卡](https://thinkingmachines.ai/model-card/inkling-2-small/)。594B/17B 是官方公开值；低激活不是低总 HBM。
25. **MiMo‑V2.6‑Pro**：[小米技术报告和权重](https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Pro-RL)。1.02T/42B 为厂商公开口径。部署时须核对 RL / MOPD / API 分支和服务量化。
26. **Ling 3.1 Flash‑1019**：[InclusionAI 精确型号](https://huggingface.co/inclusionAI/Ling-3.1-flash-1019)。560B/25B，观察混合注意力设计，不能把 active 比例直接套到 KV 扩展。
27. **MiniMax‑M3.1‑Flash**：[MiniMax 公开精确型号](https://huggingface.co/MiniMaxAI/MiniMax-M3.1-Flash)。官方约 428B/23B；与 M3 或其他 Flash 命名版本分开。
28. **Qwen3.8‑Flash‑Next**：[Qwen 精确型号公开配置](https://huggingface.co/Qwen/Qwen3.8-Flash-Next)。官方 125B 主体 / 6B 激活，另有 51B n-gram 和 4B MTP；180B 是三部分合计，不是同一种参数。
29. **JoyAI‑VL‑Preview**：[AA 型号规格](https://artificialanalysis.ai/models/joyai-vl)。284B/13B 可追溯到评测页，未核实厂商权重或公开计费 API；将其标为间接公开数据，不因其他索引转载提升级别。
30. **GPT‑6 Luna**：[Luna 官方 API 型号](https://developers.openai.com/api/docs/models/gpt-6-luna)。小型快档情景，20–50B dense 亦可能，价格与长上下文规格不能排除。

**可复核例子：GLM-5.3 的 753B 为什么不能直接减到 40B？** [公开 config](https://huggingface.co/zai-org/GLM-5.3/blob/main/config.json) 有 78 个 target 层，3 dense、75 sparse，宽度 6144，expert intermediate 2048，256 路由专家、每 token 取 8。每个三矩阵 expert 有约 37.75M 参数，所以 75 层未激活的 routed 权重是 `75×(256−8)×3×6144×2048 ≈ 702.13B`。直接从 753B 减得到约 50.9B，但 [权重索引](https://huggingface.co/zai-org/GLM-5.3/blob/main/model.safetensors.index.json) 还存在 layer 78 的 MTP 权重，里面仅 257 个 expert 的三矩阵就约 9.70B，外加其他投影。移除该 MTP 后回到 **约 40B** 的 target active 量级。它仍是近似：封装总参的舍入、embedding 口径、量化 scale 元素、具体 target/草稿复用另有差异。HF 索引的 total_size 是 **bytes**，不能直接写成参数数。

## 4. 闭源低/中/高是怎么构造的

![一个文本 token 经 MoE 共享通路和路由专家，分出权重容量与计算成本两张账]({{ '/assets/top30-moe-token-weight-flow.svg' | relative_url }})

对等大小专家的简化模型，令 S 为所有非路由的、在典型 token 路径上的参数；P 为总参，A 为激活，E 为每层路由专家数，K 为每 token 路由数。假设主干不含大块外置存储，近似 **A = S + (P−S)×K/E**。将 S 视为共享专家、attention、常开 FFN、输出等的合并近似，忽略输入 embedding 稀疏读取、逐层异构。表中选择 K/E=1/32 的一组候选结构来展示可行构型，并计算 `S=(A−P×K/E)/(1−K/E)`。示例 K/E 在开放 MoE 中有结构类比，**不是这些闭源型号的专家数证据**，也不通过这个公式验证人为给定的 P/A。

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

这些数不是从 API 价格拟合出来的唯一解。具体边界如下：

- **缩放情景的来源**：开放掩码比例可以用 [Kimi](https://huggingface.co/moonshotai/Kimi-K3.1-Pro)、[Qwen4-Max](https://www.alibabacloud.com/en/press-room/alibaba-unveils-qwen4-max)、[Ergo](https://docs.aws.amazon.com/ai/responsible-ai/amazon-ergo/overview.html) 作尺度锚。已披露激活率约 3.71%、2.96%、5.00%。表中旗舰从公开的 1–3T 级附近出发，上探 5T 只是容量压力用例；轻档给更小 P、较高的常开部分比例。没有权重证据证明任何具体厂商落在这些范围内。市场层级只是情景命名，不是「分数越高模型越大」定律。
- **Google 的去重风险**：Argon 可确认 sparse MoE；Carbon 基于 Argon，Neon 和 Hydrogen 的模型卡引导读者看 Carbon。在无证据证明结构变大时先保留同尺寸压力测试。Hydrogen 小尺寸是速度定位下的对照情景而非事实，同样结构降低推理预算仍是可能解。把同结构样本当三四份独立数据，会夸大相关性。
- **Grok 的两条证据不可相加成一个实测**：[2026-07-28 的 X 原帖地址](https://x.com/elonmusk/status/2082123925283041545) 在本次公开查读返回 403，只有 [当时的可追溯转引](https://www.webull.ca/news-detail/15305609313608704) 和 [有日期及原帖定位的记录](https://cellcog.ai/blog/grok-4-7-release-date/) 支持 2.1T 说法；[9 月 21 日发布页](https://spacexsi.com/news/grok-4-7) 只确认变大；[SpaceX Q2 财报](https://s21.q4cdn.com/184289198/files/doc_financials/2026/q2/SpaceX-Reports-Second-Quarter-2026-Results.pdf#page=6) 的 1.5T 指 4.5 的 V9。不能拿 4.8 的报道当成 4.7。120B 工作点若取 K/E=16/512，要求约 56.1B 常开；若假定 S=24B，则只有约 89B active。若固定 2.1T 但取 80–180B 的情景，$6 时激活/$ 为约 1.28–2.88×。较大同架构的量也可能由不同 serve 并行度弥补。
- **哪些证据才可以缩区间？** checkpoint 张量形状、官方数量与 routing 说明、已知量化和无 offload 的副本容量、同硬件同 batch 与同 SLO 的 aggregate throughput。单请求 tok/s 缺少卡数、批量、KV、投机接受率和利用率；API 账单还混入市场策略，单独使用不能排除较小 dense 或更大稀疏模型。表内无百分比置信度。

## 5. 从参数到硬件：别把能装下当能跑快

用 `权重字节≈P×每权重字节数` 对比。以下 FP8=1 B、FP4=0.5 B，仅是名义裸权重容量，不含 scale、KV、工作区、专家复制及通信缓冲。以官方 [H200 141 GB / B200 180 GB](https://docs.nvidia.com/reference-architectures/hgx-ai-factory/components) 和 **85% HBM 分给权重**的假设向上取整；H200 列 FP4 表示 4-bit **存储**方案的容量预算，不意味着它可原生执行同样的 FP4 Tensor Core 路径。B200 SXM 的示例也不是所有 Blackwell SKU 的规格。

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

- **Prefill**：GEMM 可以复用权重，但长输入的 attention/index 量、padding、分块以及图像 token 经常主导。如果 Kimi 的输入、输出都近似 104B 路径，主干线性层约 208 GFLOP/token；对 DeepSeek 不应该复用这个「输入等于输出」假设。超长上下文需单列 attention 和缓存重用率。
- **Decode**：小 batch 常被权重读和通信拖住，大 batch 可能进计算受限，也可能因 top-K 分发、远端专家或 KV 带宽受限。一个粗筛是 `聚合 tok/s ≤ min(有效计算吞吐/FLOP per token, 有效 HBM 带宽/每 token 实际 HBM bytes)`，再核对最慢 EP rank 与 p99。HBM bytes 是读过的数据，不等于「全量权重」或「活跃参数 × 精度」的恒等式。
- **KV 不能按总参比例缩放**：举例，80 层、8 KV heads、head dim 128、BF16 的 GQA，不计对齐时 `2×80×8×128×2=327,680 B/token`，128k 约 **41.9 GB/序列**。若是 40 层恰好只缓存每层 576 个 BF16 单元的 latent KV，128k 则约 **5.90 GB/序列**。这是两组假设，不是某两个具体型号的实测，尚未计页分配、索引和多路并发。
- **实际部署要验证**：预算还应通过 shard/EP/TP 可整除、通信充分、冷热 KV、量化误差和真实 SLA 门槛。开放配方说明这套组合可以跑，不说明厂商真实生产 BOM；闭源推断更不能。

## 6. 能得出什么结论，不能得出什么结论
这 30 行里有 12 行具备官方型号数字或公开权重加可复核推导（A / A⁄B），按表内口径，激活比例中位数 **4.63%**、跨度 **2.86%–6.36%**。这只是该榜单这一小组稀疏模型的描述；不含闭源假设、Step 5 正式版继承情景和 JoyAI 的间接规格，也不是所有前沿模型的激活率分布。

1. **总参和 active 的排序可以反过来。** Qwen4-Max 总参约是 Ergo 的 2.18 倍，活跃参数只约 1.29 倍；Inkling 2 Small 总参 594B、激活 17B，接近 DeepSeek 16B decode，但二者的 attention、上下文和推理策略不是一个架构。没有一种「参数数」能替代实测延迟。
2. **海外低价也有公开反例。** 在这张表里，Ergo 的总参/$ 为 1.31×，激活/$ 为 1.76×；Inkling 2 Small 是 2.12×、1.63×。反过来闭源旗舰的低值只能陈述为情景结果，不能把它下结论为效率差。比如 Claude Fable 的 0.18× 本身不证明它更小或更贵到不合理。
3. **从 token 单价走向完成任务的成本，要另做对照。** 样本 AA 中 Kimi 47 分、约 $3.68/task；Ergo 38 分、约 $1.67/task；Astra 62 分、约 $4/task。这是特定评测的均值，不能拿较低模型得分对应的成本替代相同质量预算。生产要在同一套请求集、成功率门槛与 SLO 下比较 `(输入+输出+缓存+工具+重试账单)/成功数`。推理预算、loop 执行和工具重试都可能改变答案；一个更省算的主干未必每个任务更便宜。
4. **对规划先按已披露分布与上下界做敏感性。** 10T 或多 T 模型的 weight placement、active compute、KV 和 EP 通信最好分别建模。对 H 样本无匹配部署观测时不拟合参数与分数的因果曲线，尤其不能借一次价格排序同时校准参数、再用参数「解释」同一份价格。

[下载 30 行表格与来源 CSV]({{ '/assets/frontier-top30-model-parameters.csv' | relative_url }})。正文价格为本次快照；复用时请固定 API 地区、窗口、是否缓存、路由版本及报价日期。
