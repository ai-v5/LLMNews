---
title: "全球 Top 30 大模型：有多大，有多强？"
date: 2026-12-02T15:00:00+08:00
last_modified_at: '2026-12-26'
summary: "有公开参数就用公开参数；没有参数的闭源模型，先按 Kimi K3.1 Pro 的总参/$ 的 0.8 倍统一估算。30 款模型逐行说明数字从哪里来，再用两张图对照总参、激活与 AA 得分，最后补充财报和 B200 报价。"
section: explainer
label: "模型与推理"
tags: [模型规模, MoE, 推理算力, API 定价, Artificial Analysis]
demo: false
sources:
  - title: "Artificial Analysis 模型榜单"
    url: "https://artificialanalysis.ai/leaderboards/models"
  - title: "Kimi K3.1 Pro 模型卡"
    url: "https://huggingface.co/moonshotai/Kimi-K3.1-Pro"
  - title: "Kimi API 费率"
    url: "https://platform.kimi.ai/"
  - title: "Anthropic 424B4 IPO 招股书"
    url: "https://www.sec.gov/Archives/edgar/data/2130357/000162828026074944/anthropicpbc-424b4.htm"
editorial_version: v2
---

**40 美元／百万输出 token** 这项报价，让 Claude Fable 5.2 和 GPT‑6.2 Astra 按本文算法都得出 **8.96T**。这只是统一价格估算的结果：即使报价一样，两家的真实模型参数仍可能相差很大。

> 厂商公开的参数优先采用；没有公开数字的模型，按一致的假设估算，另有线索则单列，图表都区分证据来源。估算是条件假设，有别于披露值、实测和置信区间；API 售价也有别于厂商推理成本。

<a id="一08-怎么用为什么不能把它当真值"></a>

## 一、以公开模型标尺推算总参和激活

**总参**关系到部署所需储存空间，统计模型有多少权重。**激活参数**更接近每步计算量，统计处理一个 token（模型读写文字的基本单位）时动用多少权重。好比工具箱有多少工具、做具体的活儿拿出多少工具，两者要分别计算。

公开规格的 [Kimi K3.1 Pro](https://huggingface.co/moonshotai/Kimi-K3.1-Pro) 可作为标尺：总参 **2.8T**、激活 **104B**，[标准输出价](https://platform.kimi.ai/)每百万 token **10 美元**（1T = 1,000B）。闭源模型的参数未披露、报价可比时，按报价之比缩放，再打八折：

**总参估算 = 2.8T ×（该模型输出单价 ÷ 10 美元）× 0.8。**

Gemini 4 Neon 收 **15 美元**，即 Kimi 的 1.5 倍，打折后估成 **3.36T**；Fable 和 Astra 的单价都是 **40 美元**，为四倍，打折后也都是 **8.96T**。八折意味着每美元对应的总参假设为 Kimi 的八成，让所有待估模型用统一标尺。**这 20% 是人为设定**，财报或真实参数均未提供这一校准系数。

估算激活则参考表中 12 个有官方数字或公开配置的模型，每 token 激活比例介于总参的 **2.86%–6.36%**，中位数约 **4.63%**。以 4.63% 得主值，样本最小与最大比例给出括号里的范围。这里变的是**激活比例**，行内总参固定，绝非闭源模型的实测波动区间。

用已知模型检验规则，[Qwen4‑Max](https://www.alibabacloud.com/en/press-room/alibaba-unveils-qwen4-max) 从价格只能估出 **1.01T**，官方披露 **2.4T**；[Amazon Ergo](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-ergo-1-0.html) 算出 **0.67T**，官方 **1.1T**。而 [DeepSeek 1017](https://api-docs.deepseek.com/quick_start/pricing/) 的 552B 模型没有变。输出价高峰 **$1.20**、低峰 **$0.60** 就使总参/$ 从 **1.64×** 变到 **3.29×**。显然，真实参数有披露就直接用；仅凭这个比值低，无法判断参数是否低估。

<a id="三top-30-总表每一行都写清钱和参数怎么来的"></a>

## 二、Top 30 总表标明每个数字的证据来源

我们取 **2026 年 12 月 2 日（北京时间）的 [Artificial Analysis v5.0.2](https://artificialanalysis.ai/leaderboards/models)**，每个模型版本只列一行。Max、Xhigh、High 推理档并不单独计数。Claude 某些设置可能回退至别的模型。该行的 AA 分数指整项受测服务，参数却只对应表内主模型。

看「数字怎么来」一列：**A** 为官方数字，**A/B** 按公开配置推算，**B** 为间接规格或沿用旧版数据，**H** 是本文假设，**D/H** 指总参有公开引述而激活仍需估算。报价统一取短上下文（输入不超过 32k token）的标准同步文本输出。按百万个计费输出 token 的美元售价取值。峰谷价取高峰。两款模型无可比报价，直接留空，订阅费和零价都不纳入公式。

以 Kimi 为基准，最后两列分别对应**总参/$**（总参除以输出单价）和**激活/$**（用激活参数做分子），只比较参数数目与售价，GPU 利用率及整件任务的账单须另计。通用公式的各行整齐地显示 **0.80×** 与约 **1.00×**，原因在设定的算法本身，尚需实测来比较各家实际效率。

| # | 模型 | AA | 总参 B | 激活 B | 数字怎么来 | 输出 $/百万 | 总参/$ | 激活/$ |
|---:|---|---:|---:|---:|---|---:|---:|---:|
| 1 | [Claude Fable 5.2](https://www.anthropic.com/claude-fable-and-mythos-5-2) | 65 | 8960 | 415（256.4–570.2） | H · 0.8× 假设 | [40](https://platform.claude.com/docs/en/about-claude/pricing) | 0.80× | 1.00× |
| 2 | [GPT‑6.2 Astra](https://deploymentsafety.openai.com/gpt-6-2-astra-sol) | 62 | 8960 | 415（256.4–570.2） | H · 0.8× 假设 | [40](https://developers.openai.com/api/docs/pricing) | 0.80× | 1.00× |
| 3 | [Gemini 4 Neon](https://deepmind.google/models/model-cards/gemini-4-neon/) | 62 | 3360 | 155.6（96.2–213.8） | H · 0.8× 假设 | [15](https://artificialanalysis.ai/models/gemini-4-neon) | 0.80× | 1.00× |
| 4 | [Gemini 4 Carbon](https://deepmind.google/models/model-cards/gemini-4-carbon/) | 60 | 4480 | 207.5（128.2–285.1） | H · 0.8× 假设 | [20](https://artificialanalysis.ai/models/gemini-4-carbon) | 0.80× | 1.00× |
| 5 | [Claude Opus 5.5](https://platform.claude.com/docs/en/models/opus-5-5/overview) | 59 | 4480 | 207.5（128.2–285.1） | H · 0.8× 假设 | [20](https://platform.claude.com/docs/en/about-claude/pricing) | 0.80× | 1.00× |
| 6 | [GPT‑6.2 Sol](https://deploymentsafety.openai.com/gpt-6-2-astra-sol) | 57 | 2240 | 103.8（64.1–142.5） | H · 0.8× 假设 | [10](https://developers.openai.com/api/docs/pricing) | 0.80× | 1.00× |
| 7 | [Claude Sonnet 5.5](https://platform.claude.com/docs/en/models/sonnet-5-5/overview) | 55 | 2240 | 103.8（64.1–142.5） | H · 0.8× 假设 | [10](https://platform.claude.com/docs/en/about-claude/pricing) | 0.80× | 1.00× |
| 8 | [Gemini 4 Hydrogen](https://deepmind.google/models/model-cards/gemini-4-hydrogen/) | 54 | 1680 | 77.8（48.1–106.9） | H · 0.8× 假设 | [7.5](https://artificialanalysis.ai/models/gemini-4-hydrogen) | 0.80× | 1.00× |
| 9 | [GPT‑6.1 Terra](https://developers.openai.com/api/docs/models/gpt-6.1-terra) | 51 | 1120 | 51.9（32.1–71.3） | H · 0.8× 假设 | [5](https://developers.openai.com/api/docs/pricing) | 0.80× | 1.00× |
| 10 | [Gemini 4 Argon](https://deepmind.google/models/model-cards/gemini-4-argon/) | 51 | 4480 | 207.5（128.2–285.1） | H · 0.8× 假设 | [20](https://artificialanalysis.ai/models/gemini-4-argon) | 0.80× | 1.00× |
| 11 | [Muse Wonder Full](https://research.meta.ai/blog/muse-wonder) | 50 | 2448 | 113.4（70.1–155.8） | H · 同厂类比 | — | — | — |
| 12 | [Kimi K3.1 Pro](https://huggingface.co/moonshotai/Kimi-K3.1-Pro) | 47 | 2800 | 104 | A · 官方 | [10](https://platform.kimi.ai/) | 1.00× | 1.00× |
| 13 | [Muse Wonder](https://research.meta.ai/blog/muse-wonder) | 44 | 4480 | 207.5（128.2–285.1） | H · 0.8× 假设 | [20](https://artificialanalysis.ai/models/muse-wonder) | 0.80× | 1.00× |
| 14 | [Qwen4‑Max](https://www.alibabacloud.com/en/press-room/alibaba-unveils-qwen4-max) | 43 | 2400 | 71 | A · 官方 | [4.5](https://artificialanalysis.ai/models/qwen4-max) | 1.90× | 1.52× |
| 15 | [Step 5](https://www.stepfun.com/step-5) | 40 | 600 | 27 | B · 间接 | [2.7](https://artificialanalysis.ai/models/step-5) | 0.79× | 0.96× |
| 16 | [Amazon Ergo](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-ergo-1-0.html) | 38 | 1100 | 55 | A · 官方 | [3](https://aws.amazon.com/products/ergo/pricing/) | 1.31× | 1.76× |
| 17 | [Claude Haiku 5.5](https://platform.claude.com/docs/en/models/haiku-5-5/overview) | 37 | 112 | 5.2（3.2–7.1） | H · 0.8× 假设 | [0.5](https://platform.claude.com/docs/en/about-claude/pricing) | 0.80× | 1.00× |
| 18 | [Muse Ember](https://research.meta.ai/blog/muse-ember) | 36 | 112 | 5.2（3.2–7.1） | H · 0.8× 假设 | [0.5](https://research.meta.ai/blog/muse-ember) | 0.80× | 1.00× |
| 19 | [Grok 4.7](https://spacexsi.com/news/grok-4-7) | 35 | 2100 | 97.3（60.1–133.6） | D/H · 引述/估算 | [6](https://docs.grok.com/developers/models/grok-4.7) | 1.25× | 1.56× |
| 20 | [Tencent Hy4](https://huggingface.co/tencent/Hy4) | 35 | 770 | 49 | A · 官方 | [2.5](https://artificialanalysis.ai/models/tencent-hy4) | 1.10× | 1.88× |
| 21 | [DeepSeek V4.1 Flash‑1017](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017) | 32 | 552 | 16 | A · 官方 | [1.2](https://api-docs.deepseek.com/quick_start/pricing/) | 1.64× | 1.28× |
| 22 | [GLM‑5.3](https://huggingface.co/zai-org/GLM-5.3/blob/main/config.json) | 32 | 753 | 40 | A/B · 公开配置 | [4.4](https://artificialanalysis.ai/models/glm-5-3) | 0.61× | 0.87× |
| 23 | [ERNIE 5.5 Flash Preview](https://huggingface.co/baidu/ERNIE-5.5-Flash-Preview) | 31 | 280 | 14 | A · 官方 | [1.13](https://artificialanalysis.ai/models/ernie-5-5-flash) | 0.88× | 1.19× |
| 24 | [Inkling 2 Small](https://thinkingmachines.ai/model-card/inkling-2-small/) | 31 | 594 | 17 | A · 官方 | [1](https://artificialanalysis.ai/models/inkling-2-small) | 2.12× | 1.63× |
| 25 | [MiMo‑V2.6‑Pro](https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Pro-RL) | 30 | 1020 | 42 | A · 官方 | [0.87](https://artificialanalysis.ai/models/mimo-v2-6-pro) | 4.19× | 4.64× |
| 26 | [Ling 3.1 Flash‑1019](https://huggingface.co/inclusionAI/Ling-3.1-flash-1019) | 30 | 560 | 25 | A · 官方 | [0.9](https://artificialanalysis.ai/models/ling-3-1-flash) | 2.22× | 2.67× |
| 27 | [MiniMax‑M3.1‑Flash](https://huggingface.co/MiniMaxAI/MiniMax-M3.1-Flash) | 29 | 428 | 23 | A · 官方 | [0.6](https://artificialanalysis.ai/models/minimax-m3-1-flash) | 2.55× | 3.69× |
| 28 | [Qwen3.8‑Flash‑Next](https://huggingface.co/Qwen/Qwen3.8-Flash-Next) | 28 | 125 | 6 | A · 官方 | [0.47](https://artificialanalysis.ai/models/qwen3-8-flash-next) | 0.95× | 1.23× |
| 29 | [JoyAI‑VL‑Preview](https://artificialanalysis.ai/models/joyai-vl) | 28 | 284 | 13 | B · 间接 | — | — | — |
| 30 | [GPT‑6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna) | 28 | 112 | 5.2（3.2–7.1） | H · 0.8× 假设 | [0.5](https://developers.openai.com/api/docs/pricing) | 0.80× | 1.00× |

[下载 CSV：参数、来源与估算口径]({{ '/assets/frontier-top30-model-parameters.csv' | relative_url }})。实际 AA 任务与表内短上下文条件有差异。表价还排除了缓存、批量折扣、快速档和工具费。和 Luna 同显示 AA 28 分的第 31 行 [GLM‑5.3‑Flash Max](https://huggingface.co/zai-org/GLM-5.3-Flash)，官方参数为 **320B/18B**，按[参考输出价 $0.50](https://artificialanalysis.ai/models/glm-5-3-flash)计算得 **2.29×/3.46×**，单独列出，前 30 的分母不含它。

<a id="参数与-aa-得分"></a>

### 散点图将模型规模和得分摆在同一张尺上

表格便于查找某一型号，跨模型比较看下面两图：各有 30 个点，**点旁数字为表中序号**。纵轴统一为 AA 智能得分。横轴采用对数刻度。同样的水平距离指参数翻同样的倍数。圆点来自官方或公开配置推算，方点来自间接规格或引述，菱形系假设。都按表的主值落点，假设点独立标识，有别于实测。

![Top 30 总参数对 AA 智能得分散点图，横轴为总参数，纵轴为 AA 得分]({{ '/assets/frontier-top30-total-vs-aa.svg' | relative_url }})

总参图中 **Kimi K3.1 Pro（12 号）**为 2.8T、47 分。**Gemini 4 Argon（10 号）**和 **Muse Wonder（13 号）**均按售价估成 4.48T，AA 却为 51 和 44。横坐标相同只反映计算规则，真实大小尚待证实。

![Top 30 激活参数对 AA 智能得分散点图，横轴为每 token 激活参数，纵轴为 AA 得分]({{ '/assets/frontier-top30-active-vs-aa.svg' | relative_url }})

总参画出全部权重，激活图关注每步通常使用的权重。以 **Hy4（20 号）**和 **Grok 4.7（19 号）**为例，同为 35 分，前者的 49B 有官方披露，Grok 的 97.3B 靠比例估计。这个差距值得追查，尚不足以确定 Grok 每步确实需要两倍计算量。AA 还受测试推理档位等影响，散点相关性无法证实加参数本身能提高分数。

### 同家族、不同存储口径与间接规格都需单独核对

- [Argon](https://deepmind.google/models/model-cards/gemini-4-argon/) 的官方架构是稀疏 MoE，Carbon 基于 Argon，而 Neon、Hydrogen 的架构材料指向 Carbon；它们可能采用相同结构，也可能有权重差别，模型卡缺少定量回答。按售价 Carbon 和 Argon 估出相同参数、Neon 更便宜估出更小，这是**规则的输出**，仍须规格证据。
- Grok 4.7 采用更接近型号的 **2.1T 引述**：Musk 的 [2026-07-28 X 原帖](https://x.com/elonmusk/status/2082123925283041545)这次无法直读，[同期转引](https://www.webull.ca/news-detail/15305609313608704)载有数值，[官方发布](https://spacexsi.com/news/grok-4-7)仅确认底座大于 4.6，激活仍来自类比。Muse Wonder Full 同样不走通用公式，缺少可比的每 token 价格，取同厂 [Muse Spark Open](https://research.meta.ai/blog/muse-spark-open) 的 816B 乘 3，作 **2.45T** 展示工作点。1.5–5 倍为解释不确定性的容量场景，并无独立证据支持。JoyAI 284B/13B 来自 AA。Step 5 的 600B/27B 沿用 [Step 5 Preview](https://www.stepfun.com/step-5-preview/)；这两种间接取值都不能作为按价推算的官方确参。
- 存储口径各家不同。DeepSeek 表中 552B 指主干，加上 196B Engram 的存储接近 **748B**，主干每 token 激活仍按 Prefill 8B、Decode 16B。[Qwen3.8 Flash Next](https://huggingface.co/Qwen/Qwen3.8-Flash-Next) 的 **125B** 之外还有 51B n‑gram、4B MTP。它们占用存储，无法按普通线性层计入每 token 计算。Hy4 的 770B 主干不含视觉塔和 3.3B DFly2。
- GLM‑5.3 从 753B 封装回到 40B 激活，需要结合 [公开配置](https://huggingface.co/zai-org/GLM-5.3/blob/main/config.json) 看：75 个目标模型 MoE 层，每层 256 选 8，单个专家的三块矩阵合计约 37.75M 参数，所以未选专家约 **702.13B**。[权重索引](https://huggingface.co/zai-org/GLM-5.3/blob/main/model.safetensors.index.json) 还列出额外 MTP 层，其中专家矩阵约 **9.7B**，合起来从约 753B 封装扣除，目标激活就是 **约 40B**。可复算到这个数量级，具体量化封装仍会有差异。

<a id="21-财报与-b200-价格把-08--1-当成上探情景"></a>
<a id="21-财报与-b200-价格把-08x--1x-当成上探情景"></a>

<a id="二财报和-b200钱够不够和模型到底多大不是一回事"></a>

## 三、从财报和 B200 报价看投资可行性

规模估算得到的是可讨论的工作点；厂商有没有能力投那么多钱，须另算资源账。财报反映资金与业务盘子，B200 租价是硬件参考，两类数字都看不到真实权重。

[Anthropic 的 IPO 招股书](https://www.sec.gov/Archives/edgar/data/2130357/000162828026074944/anthropicpbc-424b4.htm)列明 2026 年上半年确认收入约 **163 亿美元**，前三季度约 **332 亿美元**，其中 Q3 约 **170 亿美元**。10 月底的 **810 亿美元**来自当时收入速度的年化，不能作为当年已确认收入。同期上半年，[MiniMax](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0930/2026093002173.pdf) 为 **1.166 亿美元**，[智谱](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0924/2026092401583.pdf) 为 **9.54 亿元人民币**。按 [12 月 2 日人民币中间价 6.7079](https://www.chinamoney.com.cn/english/bmkcpr/?tab=2) 粗略折算，Anthropic 分别为它们的 **140 倍、115 倍**。这项比较限同期间的各公司合并收入，不能据此确定国内外整体市场或单款旗舰的收入。

再看成本：Anthropic 前三季度 **48.1 亿美元**收入成本主要用于服务客户，约占营收 14.5%；**188.1 亿美元**为全公司的算力及基础设施开支，包括研发和内部使用。两项交叉，简单相加就会重算，Fable 推理成本也无法从任意一行直接得出。公司的财务规模撑得住大额计算投入，具体卡型或模型投入仍未披露。

| B200 报价 | 每卡小时 | 能拿来对比什么？ |
|---|---:|---|
| [Lambda](https://lambda.com/pricing)，8 卡 HGX 按需 | **$7.69，约 ¥51.6** | 海外公开零租，不是大集群合约价 |
| [Nebius](https://nebius.com/prices)，HGX 按需 | **$8.50，约 ¥57.0** | 海外公开零租，地域和配置仍要核对 |
| [KAI 中文市场](https://www.kaicloudpay.com/) 单卡挂牌索引 | **¥50** | 未核实机房地域、库存和成交，不能当大陆成交价 |
| [联想 8 卡 B200 整机配置案例](https://lenovopress.lenovo.com/lp2368-on-premise-vs-cloud-generative-ai-total-cost-of-ownership-2026-edition) | 约 **$55 万／台** | 买整机是一次性投入，这一行不是卡时 |

大陆同条件成交价暂缺可靠来源。按人民币挂牌未必是大陆机房；[NVIDIA 申报文件](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000075/nvda-20260726.htm) 另列相关出口许可要求。[Anthropic 公开使用](https://www.anthropic.com/news/higher-limits-spacex) 的硬件包括 Trainium、TPU、NVIDIA GPU。知道 B200 合同价格以后，还得核对相同时延下每张卡每小时有效 token 产出，才算得出服务成本。**公开参数可作规格，八折估算是研究假设，财报和租卡报价用于判断投入是否可行。** 各类数字解决不同的问题。
