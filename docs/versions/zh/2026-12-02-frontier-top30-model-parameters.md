---
title: "全球 Top 30 大模型：有多大，有多强？"
date: 2026-12-02T15:00:00+08:00
last_modified_at: "2026-12-02"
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
layout: post
lang: zh-CN
version_of: /2026/12/02/frontier-top30-model-parameters/
permalink: /2026/12/02/frontier-top30-model-parameters/v1/
alternate: /en/2026/12/02/frontier-top30-model-parameters/v1/
---

两款模型都卖 **40 美元／百万输出 token**，就一定一样大吗？Claude Fable 5.2 和 GPT‑6.2 Astra 刚好同价。按本文的统一算法，两款都算出 **8.96T**。这个巧合正好说明了估算的边界：**同价会算出同一个数，但不代表两家的模型真有一样多的参数。**

> **这篇文章怎么看：**厂商公开的参数直接用；没公开的，按统一规则估算，或者单列其他线索。图和表都分清了这些来源。估算是条件假设，不是厂商披露、实测或置信区间。API 售价也不是厂商的推理成本。

<a id="一08-怎么用为什么不能把它当真值"></a>

## 一、参数没公开，怎么估？

先分清两个数。**总参**是模型一共有多少权重，关系到部署时要准备多少空间存这些权重。**激活参数**是模型处理一个 token（模型读写文字的基本单位）时用到多少权重，更接近每步的计算量。拿工具箱打比方，一个是箱里有多少工具，一个是做这件活儿拿出了多少工具。

**先算总参。** 拿有公开规格的 [Kimi K3.1 Pro](https://huggingface.co/moonshotai/Kimi-K3.1-Pro) 做标尺：总参 **2.8T**、激活 **104B**，[标准输出价](https://platform.kimi.ai/)每百万 token **10 美元**。这里 1T = 1,000B。对于没有参数、但有可比报价的闭源模型，先按报价的倍数放大或缩小，再打八折：

**总参估算 = 2.8T ×（该模型输出单价 ÷ 10 美元）× 0.8。**

比如 Gemini 4 Neon 收 **15 美元**，是 Kimi 的 1.5 倍，打完折就是 **3.36T**。Fable 和 Astra 都收 **40 美元**，是四倍，打完折都是 **8.96T**。八折的作用是让各家的估算用同一把尺子：假设它们每美元对应的总参只有 Kimi 的八成。**这 20% 不是从厂商财报或真实参数倒算出来的。**

**再估激活。** 对没有激活数据的假设行，参考表中 12 个有官方数字或公开配置的模型。它们每个 token 用到的参数占总参 **2.86%–6.36%**，中位数约 **4.63%**。估算时先用 4.63% 得到主值，再用样本的最小、最大比例算出表里的括号范围。这个范围只反映**激活比例**怎么变，总参仍固定在那一行的数字；它不是对闭源模型的实测区间。

最后用有答案的模型试试这把尺子。[Qwen4‑Max](https://www.alibabacloud.com/en/press-room/alibaba-unveils-qwen4-max) 按价只会算出 **1.01T**，官方是 **2.4T**；[Amazon Ergo](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-ergo-1-0.html) 会算成 **0.67T**，官方是 **1.1T**。更直观的是，[DeepSeek 1017](https://api-docs.deepseek.com/quick_start/pricing/) 同一个 552B 模型，输出价从高峰 **$1.20** 降到低峰 **$0.60**，总参/$ 就从 **1.64×** 变成 **3.29×**。所以有公开参数就优先用公开参数；比值低也不能单独证明参数估小了。

<a id="三top-30-总表每一行都写清钱和参数怎么来的"></a>

## 二、Top 30 总表：每一行都写清钱和参数怎么来的

名单取自 **2026 年 12 月 2 日（北京时间）的 [Artificial Analysis v5.0.2](https://artificialanalysis.ai/leaderboards/models)**。每个模型版本只算一次，Max、Xhigh 和 High 这些不同推理档不重复计数。Claude 有些设置可能回退到别的模型，那些行的 AA 分数对应整个被评测的服务，参数栏仍只指表里写的主模型。

读表时先看「数字怎么来」：**A** 是官方数字，**A/B** 是按公开配置推算，**B** 是间接规格或从旧版本沿用，**H** 是本文的假设，**D/H** 是总参有公开引述、激活仍靠估算。报价选短上下文（输入不超过 32k token）下的标准同步文本输出，每百万计费输出 token 报多少美元；有峰谷价的取高峰。另外两款没有可比报价，留空，不把订阅费或零价塞进公式。

最后两列都是和 Kimi 比：**总参/$** 比的是「总参 ÷ 输出单价」，**激活/$** 把分子换成激活参数。它们是两种参数与售价的比值，不是 GPU 利用率，也不是做完一件事的账单。用同一套公式的行会整齐地出现 **0.80×** 和约 **1.00×**；这是算法本身带来的，不是查到了相同的实际效率。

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

[下载 CSV：参数、来源与估算口径]({{ '/assets/frontier-top30-model-parameters.csv' | relative_url }})。表里短上下文条件不同于 AA 的实际任务，也不含缓存、批量折扣、快速档或工具费。和 Luna 同为 AA 显示 28 分的第 31 行 [GLM‑5.3‑Flash Max](https://huggingface.co/zai-org/GLM-5.3-Flash) 是官方 **320B/18B**，按[参考输出价 $0.50](https://artificialanalysis.ai/models/glm-5-3-flash)为 **2.29×/3.46×**，单独列出，不计入前 30 的分母。

<a id="参数与-aa-得分"></a>

### 两张图：大模型就一定得分高吗？

上表方便查单个模型，两张图方便横着比。每张图各有 30 个点，**点旁数字就是表里的序号**。纵轴都是 AA 智能得分；横轴用对数刻度，往右移动同样的距离，代表参数乘上同样的倍数。圆点是官方数字或公开配置推算，方点是间接规格或引述，菱形是假设估算。图里用的是表中的主值，不把假设画成实测。

![Top 30 总参数对 AA 智能得分散点图，横轴为总参数，纵轴为 AA 得分]({{ '/assets/frontier-top30-total-vs-aa.svg' | relative_url }})

拿总参图看，**Kimi K3.1 Pro（12 号）**是 2.8T、47 分。**Gemini 4 Argon（10 号）**和 **Muse Wonder（13 号）**都按价格算出 4.48T，但 AA 分别是 51 和 44。同一个横坐标是算式给的，不能据此说这两款真实大小一样。

![Top 30 激活参数对 AA 智能得分散点图，横轴为每 token 激活参数，纵轴为 AA 得分]({{ '/assets/frontier-top30-active-vs-aa.svg' | relative_url }})

总参图对比的是模型里一共有多少权重；换成激活图，就看每一步通常要动用多少。**Hy4（20 号）**和 **Grok 4.7（19 号）**都是 35 分，但前者的 49B 是官方值，后者的 97.3B 是按比例估的。这个例子值得追查，但不能凭图说 Grok 每步真的要做两倍的计算。AA 得分也会受测试时的推理档位等因素影响，不能把散点图当成「加参数就涨分」的证据。

### 有几行，为什么不能直接画等号？

- **Google 的同家族不等于同参数。** [Argon](https://deepmind.google/models/model-cards/gemini-4-argon/) 官方确认稀疏 MoE；Carbon 基于 Argon，Neon 和 Hydrogen 的架构资料指向 Carbon。它们可能沿用结构，也可能有权重差异，模型卡没有定量回答。表中 Carbon 和 Argon 同价算成同参，Neon 更便宜算成更小，**这些都只是规则的输出**。
- **两种不走通用规则的闭源例外。** Grok 4.7 先用更贴近型号的 **2.1T 引述**：Musk [2026-07-28 X 原帖](https://x.com/elonmusk/status/2082123925283041545)这次无法直读，[同期转引](https://www.webull.ca/news-detail/15305609313608704)给出数值，[官方发布](https://spacexsi.com/news/grok-4-7)只确认底座比 4.6 大。它的激活仍是类比。Muse Wonder Full 没公开同口径的按 token 价，以同厂 [Muse Spark Open](https://research.meta.ai/blog/muse-spark-open) 的 816B 乘 3 作一个 **2.45T** 的展示工作点；1.5–5 倍只是容量场景，用于说明不确定性，不是证据。JoyAI 的 284B/13B 来自 AA 页面，Step 5 的 600B/27B 则从 [Step 5 Preview](https://www.stepfun.com/step-5-preview/) 继承，两者都不是按价推的官方确参。
- **总参里的“装箱口径”不统一。** DeepSeek 表里用 552B 主干；加上 196B Engram 靠近 **748B** 的存储口径，主干路径仍是 Prefill 8B、Decode 16B。[Qwen3.8 Flash Next](https://huggingface.co/Qwen/Qwen3.8-Flash-Next) 的 **125B** 外还有 51B n‑gram 和 4B MTP。它们占存储，但不能按普通线性层去算每个 token。Hy4 的 770B 主干不含视觉塔和 3.3B DFly2。
- **GLM‑5.3 的 753B 和 40B 不是直接相减。** [公开配置](https://huggingface.co/zai-org/GLM-5.3/blob/main/config.json)给出 75 个目标模型 MoE 层，每层 256 选 8，专家三块矩阵合计约 37.75M 参数。未被选到的合计约 **702.13B**；[权重索引](https://huggingface.co/zai-org/GLM-5.3/blob/main/model.safetensors.index.json)还显示额外 MTP 层，单算其中专家矩阵约 **9.7B**。从约 753B 的封装中扣这些部分，目标激活回到 **约 40B**。能复核数量级，不意味着每一份量化封装都恰好一样。

<a id="21-财报与-b200-价格把-08--1-当成上探情景"></a>
<a id="21-财报与-b200-价格把-08x--1x-当成上探情景"></a>

<a id="二财报和-b200钱够不够和模型到底多大不是一回事"></a>

## 三、财报和 B200：钱够不够，和模型到底多大，不是一回事

前面算出了几个可供讨论的规模，但厂商有没有能力做这么大的投入，是另一道题。财报告诉我们公司有多大的资金和业务盘子，B200 报价给的是租硬件的参考。两者都不能替我们看到模型权重。

[Anthropic 的 IPO 招股书](https://www.sec.gov/Archives/edgar/data/2130357/000162828026074944/anthropicpbc-424b4.htm)披露，2026 年上半年确认收入约 **163 亿美元**，前三季度约 **332 亿美元**，其中 Q3 约 **170 亿美元**。10 月底的 **810 亿美元**是把当时的收入速度折成年，**不是该年度已经确认的收入**。同期上半年，[MiniMax](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0930/2026093002173.pdf) 为 **1.166 亿美元**，[智谱](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0924/2026092401583.pdf) 为 **9.54 亿元人民币**。用 [12 月 2 日人民币中间价 6.7079](https://www.chinamoney.com.cn/english/bmkcpr/?tab=2) 粗折，Anthropic 约为这两家各自的 **140 倍、115 倍**。这是几家公司同期间的合并收入对照，不是国内外市场总规模，也不是各自旗舰单款收入。

成本也不能直接抄一行。Anthropic 前三季度 **48.1 亿美元**的收入成本主要是服务客户，约占营收 14.5%；另一行 **188.1 亿美元**是公司全口径的算力和基础设施开支，连模型研发和内部使用也算进来。两项有交叉，不能相加，更不能当 Fable 的推理成本。财务规模说明它能承担很大的投入，**不说明具体投在哪张卡或哪个模型上**。

| B200 报价 | 每卡小时 | 能拿来对比什么？ |
|---|---:|---|
| [Lambda](https://lambda.com/pricing)，8 卡 HGX 按需 | **$7.69，约 ¥51.6** | 海外公开零租，不是大集群合约价 |
| [Nebius](https://nebius.com/prices)，HGX 按需 | **$8.50，约 ¥57.0** | 海外公开零租，地域和配置仍要核对 |
| [KAI 中文市场](https://www.kaicloudpay.com/) 单卡挂牌索引 | **¥50** | 未核实机房地域、库存和成交，不能当大陆成交价 |
| [联想 8 卡 B200 整机配置案例](https://lenovopress.lenovo.com/lp2368-on-premise-vs-cloud-generative-ai-total-cost-of-ownership-2026-edition) | 约 **$55 万／台** | 买整机是一次性投入，这一行不是卡时 |

没有找到大陆同条件的可靠成交价。人民币标价也不代表机器在大陆，[NVIDIA 申报文件](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000075/nvda-20260726.htm)还列出相关出口许可要求。更关键的是，[Anthropic 公开使用](https://www.anthropic.com/news/higher-limits-spacex) Trainium、TPU 和 NVIDIA GPU。就算知道 B200 的合同价，要算服务成本，还得知道一张卡在同样的时延要求下每小时能产出多少有效 token。**读完抓住这点就够了：公开参数可以当规格，八折估算可以当作讨论的起点，财报和租卡报价只能帮助判断投入是否有可能。三种数字，不要互相拿来当证明。**
