---
title: "全球 Top 30 大模型：有多大，有多强？"
date: 2026-12-02T15:00:00+08:00
last_modified_at: "2026-12-22"
summary: "公开参数直取官方值；未公开的闭源模型统一按 Kimi K3.1 Pro 每美元总参的 0.8 倍估算。逐行标明 30 款模型的数据来源，用两张散点图对照规模与 AA 得分，最后补上财报和 B200 报价。"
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
---

Claude Fable 5.2 和 GPT‑6.2 Astra 的输出价刚好都是 **40 美元／百万 token**。套用本文规则，两款都算出 **8.96T**——数字撞车，纯粹因为价签一样。

> **读法：**有公开参数就用官方值，没公开的走统一估算或单列外部线索，图表逐行标明来源。估算值是一套统一假设下的讨论起点；API 报价反映的是对外定价。

<a id="一08-怎么用为什么不能把它当真值"></a>

## 一、参数没公开，怎么估？

评估模型体量得先拆开两个数。总参是全部权重之和，决定部署时要预留多少存储空间；激活参数是处理单个 token（模型读写文字的基本单位）时实际动用的权重，更贴近每步计算量。打个比方：总参是工具箱里总共装了多少工具，激活参数是干这一件活实际掏出几把。

标尺选规格公开的 [Kimi K3.1 Pro](https://huggingface.co/moonshotai/Kimi-K3.1-Pro)：总参 2.8T、激活 104B，[标准输出价](https://platform.kimi.ai/)每百万 token 10 美元（1T = 1,000B）。对未公开参数、但有可比报价的闭源模型，按输出单价等比例缩放，再统一打八折：

**总参估算 = 2.8T ×（该模型输出单价 ÷ 10 美元）× 0.8。**

举两个例子：Gemini 4 Neon 卖 15 美元（Kimi 的 1.5 倍），折算得 3.36T；Fable 和 Astra 卖 40 美元（4 倍），各得 8.96T。0.8 是人为选定的统一折算系数——假定闭源模型每美元对应的总参只有 Kimi 的八成，方便横向对齐。

再看激活参数。表里 12 款有官方值或公开配置的模型，单 token 激活占比落在 2.86%–6.36%，中位数约 4.63%。缺数据的假设行统一用 4.63% 算主值，括号内代入样本最小值和最大值：总参固定在该行数值，范围只体现激活比例的跨度。

拿答案已知的模型反测，这把尺子偏差不小。[Qwen4‑Max](https://www.alibabacloud.com/en/press-room/alibaba-unveils-qwen4-max) 按价算只有 1.01T，官方值 2.4T 是它的两倍多；[Amazon Ergo](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-ergo-1-0.html) 算成 0.67T，官方是 1.1T。更直观的是 [DeepSeek 1017](https://api-docs.deepseek.com/quick_start/pricing/)：同一个 552B 模型，输出价从高峰 $1.20 降到低峰 $0.60，总参/$ 立刻从 1.64× 翻到 3.29×。定价策略一变，比值就跟着跳，所以我坚持一条原则：只要有公开参数，就直接丢掉价格推算。

<a id="三top-30-总表每一行都写清钱和参数怎么来的"></a>

## 二、Top 30 总表：参数、报价与来源

榜单取自 **2026 年 12 月 2 日（北京时间）的 [Artificial Analysis v5.0.2](https://artificialanalysis.ai/leaderboards/models)**。每个模型版本只收一行，Max、Xhigh、High 等不同推理档不重复计数。部分 Claude 配置可能回退到其他模型，对应行的 AA 得分反映整条被测服务，参数栏记录的是表里列出的主模型。

先看「来源」列：**A** 是官方值，**A/B** 按公开配置推算，**B** 是间接规格或从旧版本沿用，**H** 是本文假设，**D/H** 表示总参有公开引述、激活靠估算。报价统一取短上下文（输入不超过 32k token）下的标准同步文本输出单价（美元／百万计费输出 token），分峰谷的取高峰价。两款缺可比报价的模型直接留空，订阅费和零价均未纳入公式。

最后两列都以 Kimi（1.00×）为基准：总参/$ 比的是「总参 ÷ 输出单价」，激活/$ 把分子换成激活参数，衡量的都是单位售价对应的参数体量。凡是套用 0.8× 公式的行，这两列都会整齐地得出 0.80× 和约 1.00×——这是公式自带的常数，真正有比较价值的，是带真实规格的那些行。

| # | 模型 | AA | 总参 B | 激活 B | 来源 | 输出 $/百万 | 总参/$ | 激活/$ |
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

[下载 CSV：参数、来源与估算说明]({{ '/assets/frontier-top30-model-parameters.csv' | relative_url }})。报价仅覆盖短上下文标准档（缓存、批量折扣、快速档和工具费另计），与 AA 的实际评测任务条件不同。排在第 31 位、与 Luna 并列 AA 28 分的 [GLM‑5.3‑Flash Max](https://huggingface.co/zai-org/GLM-5.3-Flash) 官方规格为 320B/18B，按[参考输出价 $0.50](https://artificialanalysis.ai/models/glm-5-3-flash) 算出 2.29×/3.46×，单列备查，不计入前 30 的分母。

<a id="参数与-aa-得分"></a>

### 两张图：模型越大，得分越高吗？

表格适合查单款，散点图适合横着比。两张图各有 30 个点，点旁数字对应表格序号。纵轴均为 AA 智能得分，横轴用对数刻度（向右等距即参数乘以相同倍数），点位取表中主值。圆点表示官方值或公开配置推算，方点表示间接规格或引述，菱形表示假设估算。

![Top 30 总参数对 AA 智能得分散点图，横轴为总参数，纵轴为 AA 得分]({{ '/assets/frontier-top30-total-vs-aa.svg' | relative_url }})

看总参图：标尺 Kimi K3.1 Pro（12 号）在 2.8T、47 分。Gemini 4 Argon（10 号）和 Muse Wonder（13 号）同价同算式，横坐标重合在 4.48T，AA 得分却差了 7 分（51 vs 44）——它们落在一个坐标上，纯粹源于报价相同。

![Top 30 激活参数对 AA 智能得分散点图，横轴为每 token 激活参数，纵轴为 AA 得分]({{ '/assets/frontier-top30-active-vs-aa.svg' | relative_url }})

换成激活图，横轴变为每 token 的激活规模。Hy4（20 号）和 Grok 4.7（19 号）都是 35 分，前者的 49B 是官方值，后者的 97.3B 按 4.63% 比例推算，账面差了近一倍。由于 Grok 缺官方激活数，这组对比值得留心后续披露。另外，AA 得分还受评测时的推理档位等因素影响，参数规模只是变量之一。

### 几行特殊数据，拆开看

- **Google 同家族模型：**[Argon](https://deepmind.google/models/model-cards/gemini-4-argon/) 官方确认是稀疏 MoE；Carbon 基于 Argon，Neon 和 Hydrogen 的架构资料指向 Carbon。模型卡未给出各款权重的定量差异，表中 Carbon 与 Argon 同价算出同参、Neon 更便宜算出更小，纯粹是定价规则的输出。
- **两种闭源例外与两款间接规格：**Grok 4.7 优先采用了更贴近型号的 2.1T 引述——Musk 的 [2026-07-28 X 原帖](https://x.com/elonmusk/status/2082123925283041545)这次无法直读，数值取自[同期转引](https://www.webull.ca/news-detail/15305609313608704)，[官方发布](https://spacexsi.com/news/grok-4-7)只确认底座大于 4.6，激活参数仍靠比例类比。Muse Wonder Full 没有可比的按 token 报价，按同厂 [Muse Spark Open](https://research.meta.ai/blog/muse-spark-open) 的 816B 乘 3 取 2.45T 作为展示工作点；1.5–5 倍只是用来感受不确定性的容量情景。JoyAI 的 284B/13B 来自 AA 页面，Step 5 的 600B/27B 沿用自 [Step 5 Preview](https://www.stepfun.com/step-5-preview/)，均为间接或沿用值。
- **总参包含的组件各异：**DeepSeek 表内取 552B 主干；若加上 196B Engram，存储总量接近 748B，主干路径仍为 Prefill 8B、Decode 16B。[Qwen3.8 Flash Next](https://huggingface.co/Qwen/Qwen3.8-Flash-Next) 在 125B 之外另有 51B n‑gram 和 4B MTP——它们占存储，但不走普通线性层的逐 token 计算。Hy4 的 770B 主干则排除了视觉塔和 3.3B DFly2。
- **GLM‑5.3 的 753B 和 40B 需要多扣一层：**[公开配置](https://huggingface.co/zai-org/GLM-5.3/blob/main/config.json)给出 75 个目标模型 MoE 层，每层 256 选 8，单个专家三块矩阵合计约 37.75M 参数，未被选中的约 702.13B；[权重索引](https://huggingface.co/zai-org/GLM-5.3/blob/main/model.safetensors.index.json)还包含额外 MTP 层，单算其中的专家矩阵就约 9.7B。从约 753B 封装中扣除这两块，主模型激活参数回到约 40B，足以复核数量级（不同量化封装会有细微差异）。

<a id="21-财报与-b200-价格把-08--1-当成上探情景"></a>
<a id="21-财报与-b200-价格把-08x--1x-当成上探情景"></a>

<a id="二财报和-b200钱够不够和模型到底多大不是一回事"></a>

## 三、财报与 B200：资金盘子和模型体量要分开算

前面算出了几个参数规模的起点，但厂商口袋有多深、租一张卡要多少钱，属于另一道题。财报衡量的是公司资金盘子，B200 报价给的是租卡参考，两类数字各自回答自己的问题。

[Anthropic 的 IPO 招股书](https://www.sec.gov/Archives/edgar/data/2130357/000162828026074944/anthropicpbc-424b4.htm)披露，2026 年上半年确认收入约 163 亿美元，前三季度约 332 亿美元（其中 Q3 约 170 亿美元）。10 月底常被引用的 810 亿美元，是按当时增速折算的年化运行率。同期上半年，[MiniMax](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0930/2026093002173.pdf) 为 1.166 亿美元，[智谱](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0924/2026092401583.pdf) 为 9.54 亿元人民币。按 [12 月 2 日人民币中间价 6.7079](https://www.chinamoney.com.cn/english/bmkcpr/?tab=2) 粗折，Anthropic 的合并收入大约分别是两家的 140 倍和 115 倍。这组数比的是三家公司同期的合并体量；要看各自旗舰单款或整体市场规模，还得拆开另算。

成本项同样得拆开看，别硬加。Anthropic 前三季度营收成本 48.1 亿美元，主要用于服务客户，约占营收 14.5%；另一行 188.1 亿美元是全公司算力和基础设施开支，连模型研发和内部消耗都算在内。两项存在交叉，具体投向哪张卡或哪款模型并未披露。财务规模确实撑得起大投入，至于钱烧在哪款模型上，招股书没有拆明。

| B200 报价 | 每卡小时 | 适用范围 |
|---|---:|---|
| [Lambda](https://lambda.com/pricing)，8 卡 HGX 按需 | **$7.69，约 ¥51.6** | 海外公开零租参考（大集群长约另议） |
| [Nebius](https://nebius.com/prices)，HGX 按需 | **$8.50，约 ¥57.0** | 海外公开零租参考，需核对地域与配置 |
| [KAI 中文市场](https://www.kaicloudpay.com/) 单卡挂牌索引 | **¥50** | 仅作挂牌参考，机房地域、库存与成交均待核实 |
| [联想 8 卡 B200 整机配置案例](https://lenovopress.lenovo.com/lp2368-on-premise-vs-cloud-generative-ai-total-cost-of-ownership-2026-edition) | 约 **$55 万／台** | 整机一次性购置报价，按台计价 |

公开渠道目前缺少大陆同条件的可靠成交价；人民币挂牌只说明计价币种，机房位置需要单独核实，[NVIDIA 申报文件](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000075/nvda-20260726.htm)中也列明了相关出口许可要求。更关键的是，[Anthropic 公开混用](https://www.anthropic.com/news/higher-limits-spacex) Trainium、TPU 和 NVIDIA GPU——就算拿到 B200 合同价，要倒推服务成本，还得知道同等时延要求下，一张卡每小时能产出多少有效 token。

做判断时，建议把三类数字各归其位：公开参数当硬规格，八折估算当讨论起点，财报和租卡报价用来判断投入规模是否合理。
