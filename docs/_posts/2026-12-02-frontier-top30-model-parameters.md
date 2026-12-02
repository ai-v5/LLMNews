---
title: "全球 Top 30 大模型有多大？闭源模型先按 Kimi 的总参/$ 打八折估"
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
---

> **先说清楚：**有官方参数就用官方参数。没有公开参数但查得到报价的闭源型号，一般按同一条 0.8× 规则算；另有独立来源的型号分开标注。算出来的是**假设下的结果**，不是厂商披露、实测、最可能真值或统计置信区间。API 售价也不是厂商推理成本。

Claude Fable 5.2 和 GPT‑6.2 Astra 一样，标准输出是 **40 美元／百万 token**；Kimi K3.1 Pro 是 **10 美元**，公开总参 **2.8T**。假设这两个闭源模型每美元对应的总参规模是 Kimi 的 **八成**，怎么算？先乘价格的四倍，再打八折：**2.8T × 4 × 0.8 = 8.96T**。Gemini 4 Neon 输出价 $15，用同一条规则得到 **3.36T**。

Fable 和 Astra 算出来一样大，不是查到了它们的秘密，而是**它们定价恰好相同**。这套规则的好处不是神准，而是所有人的尺子一样，读者可以算一遍，再判断哪里需要更好的证据。

## 一、0.8× 怎么用？为什么不能把它当真值？

「总参」像一本工具目录的大小：所有工具都要存起来，但处理一个 token，也就是模型眼中的一小段文字，不一定每件工具都要拿出来。**激活参数**数的是这次实际用到的那部分权重。总参主要决定权重放在哪儿，激活参数更接近每步的计算量，两者不要混算。

用 [Kimi K3.1 Pro](https://huggingface.co/moonshotai/Kimi-K3.1-Pro) 的 **2.8T 总参、104B 激活、[标准输出 $10](https://platform.kimi.ai/)** 做基准。这里 1T = 1,000B。

- **统一算式：**总参情景 = 2.8T ×（模型输出单价 ÷ $10）× 0.8。按每百万输出 token 报价，**每 $1 对应 224B 参数**。
- **为什么选八成？** 这是选来建模的折扣系数：允许闭源旗舰每美元对应的参数比 Kimi 少一些，而不是假设海内外价格、软硬件效率和服务都一致。**20% 不是从财报或同一批真实参数拟合出来的。**
- **怎么读表？** 总参/$ 是“总参除以价格”相对 Kimi 的比值；激活/$ 则把总参换成激活。前者只问规模和价格，后者大致问一美元能买多少主干计算，不等于 GPU 实际效率。凡是用 0.8× 规则算出来的行，第一列倍率必然等于 0.8×，不是额外证据。

先做两道有答案的题。按 0.8× 去算 [Qwen4‑Max](https://www.alibabacloud.com/en/press-room/alibaba-unveils-qwen4-max)，$4.50 得到 **1.01T**，但公开值是 **2.4T**；[Amazon Ergo](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-ergo-1-0.html) 的 $3 算出 **0.67T**，公开值却是 **1.1T**。再看 [DeepSeek 1017](https://api-docs.deepseek.com/quick_start/pricing/)：同一套 552B，输出价从高峰 $1.20 变低峰 $0.60，总参/$ 从 **1.64×** 跳到 **3.29×**。所以**不能用八成替代公开参数，也不要看到比值低就说估小了**。高低只提醒你去查折扣、路线和规格。

<a id="三top-30-总表每一行都写清钱和参数怎么来的"></a>

## 二、Top 30 总表：每一行都写清钱和参数怎么来的

名单用 **2026-12-02（北京）[Artificial Analysis v5.0.2](https://artificialanalysis.ai/leaderboards/models)** 的同一快照。按发布版本分组，同一个模型的 Max、Xhigh 和 High 不重复数。那些默认可能回退到其他模型的 Claude 行，AA 分数是产品评测，参数情景还是指所标的主模型。

**A** 是官方数字，**A/B** 是公开配置加推算，**B** 是间接规格或版本继承，**H** 是本文假设，**D/H** 是总参引述、激活另算。输出价统一按 **短上下文（≤32k 输入）、标准同步文本、每百万计费输出 token** 比；峰谷选高峰，非第一方时用表中链接指定的参考价。30 款都有参数数字，28 款有可比报价。另外两款不拿订阅费或零价硬算。

**激活怎么给？** 公开型号用其规格；对 H 和 D/H，用表里 12 个有官方或公开配置依据的模型作参照。它们的激活比例中位数约 **4.63%**、样本最小到最大约 **2.86%–6.36%**。把这个比例乘到闭源总参情景，得到主值及括号里的敏感性范围。范围**只反映激活比例变化**，没把总参的不确定性也塞进去，不是对闭源模型的测量。对同用 0.8× 和同一比例的行，「激活/$」自然都约 1.00×，**是公式导致，不是这些模型实测一样省算力**。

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

两张图里的 30 个点都来自上表，**点旁数字就是表里的序号**。纵轴都是 AA 智能得分；横轴用对数刻度，往右移动同样的距离，代表参数乘上同样的倍数。圆点是官方数字或公开配置推算，方点是间接规格或引述，菱形是假设估算。图里用的是表中的主值，不把假设画成实测。

![Top 30 总参数对 AA 智能得分散点图，横轴为总参数，纵轴为 AA 得分]({{ '/assets/frontier-top30-total-vs-aa.svg' | relative_url }})

拿总参图看，**Kimi K3.1 Pro（12 号）**是 2.8T、47 分。**Gemini 4 Argon（10 号）**和 **Muse Wonder（13 号）**都按价格算出 4.48T，但 AA 分别是 51 和 44。同一个横坐标是算式给的，不能据此说这两款真实大小一样。

![Top 30 激活参数对 AA 智能得分散点图，横轴为每 token 激活参数，纵轴为 AA 得分]({{ '/assets/frontier-top30-active-vs-aa.svg' | relative_url }})

激活图回答的是另一件事：处理一个 token 要动用多少权重。**Hy4（20 号）**和 **Grok 4.7（19 号）**都是 35 分，但前者的 49B 是官方值，后者的 97.3B 是按比例估的。也就是说，图能帮你找到值得查的差别，不能凭它说 Grok 每步真的要算两倍，更不能说多加参数就一定涨分。

下面几行容易读错：

- **Google 的同家族不等于同参数。** [Argon](https://deepmind.google/models/model-cards/gemini-4-argon/) 官方确认稀疏 MoE；Carbon 基于 Argon，Neon 和 Hydrogen 的架构资料指向 Carbon。它们可能沿用结构，也可能有权重差异，模型卡没有定量回答。表中 Carbon 和 Argon 同价算成同参，Neon 更便宜算成更小，**这些都只是规则的输出**。
- **两种不走通用规则的闭源例外。** Grok 4.7 先用更贴近型号的 **2.1T 引述**：Musk [2026-07-28 X 原帖](https://x.com/elonmusk/status/2082123925283041545)这次无法直读，[同期转引](https://www.webull.ca/news-detail/15305609313608704)给出数值，[官方发布](https://spacexsi.com/news/grok-4-7)只确认底座比 4.6 大。它的激活仍是类比。Muse Wonder Full 没公开同口径的按 token 价，以同厂 [Muse Spark Open](https://research.meta.ai/blog/muse-spark-open) 的 816B 乘 3 作一个 **2.45T** 的展示工作点；1.5–5 倍只是容量场景，用于说明不确定性，不是证据。JoyAI 的 284B/13B 来自 AA 页面，Step 5 的 600B/27B 则从 [Step 5 Preview](https://www.stepfun.com/step-5-preview/) 继承，两者都不是按价推的官方确参。
- **总参里的“装箱口径”不统一。** DeepSeek 表里用 552B 主干；加上 196B Engram 靠近 **748B** 的存储口径，主干路径仍是 Prefill 8B、Decode 16B。[Qwen3.8 Flash Next](https://huggingface.co/Qwen/Qwen3.8-Flash-Next) 的 **125B** 外还有 51B n‑gram 和 4B MTP。它们占存储，但不能按普通线性层去算每个 token。Hy4 的 770B 主干不含视觉塔和 3.3B DFly2。
- **GLM‑5.3 的 753B 和 40B 不是直接相减。** [公开配置](https://huggingface.co/zai-org/GLM-5.3/blob/main/config.json)给出 75 个目标模型 MoE 层，每层 256 选 8，专家三块矩阵合计约 37.75M 参数。未被选到的合计约 **702.13B**；[权重索引](https://huggingface.co/zai-org/GLM-5.3/blob/main/model.safetensors.index.json)还显示额外 MTP 层，单算其中专家矩阵约 **9.7B**。从约 753B 的封装中扣这些部分，目标激活回到 **约 40B**。能复核数量级，不意味着每一份量化封装都恰好一样。

<a id="21-财报与-b200-价格把-08--1-当成上探情景"></a>
<a id="21-财报与-b200-价格把-08x--1x-当成上探情景"></a>

<a id="二财报和-b200钱够不够和模型到底多大不是一回事"></a>

## 三、财报和 B200：钱够不够，和模型到底多大，不是一回事

[Anthropic 的 IPO 招股书](https://www.sec.gov/Archives/edgar/data/2130357/000162828026074944/anthropicpbc-424b4.htm)披露，2026 年上半年确认收入约 **163 亿美元**，前三季度约 **332 亿美元**，其中 Q3 约 **170 亿美元**。10 月底的 **810 亿美元**是把当时的收入速度折成年，**不是该年度已经确认的收入**。同期上半年，[MiniMax](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0930/2026093002173.pdf) 为 **1.166 亿美元**，[智谱](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0924/2026092401583.pdf) 为 **9.54 亿元人民币**。用 [12 月 2 日人民币中间价 6.7079](https://www.chinamoney.com.cn/english/bmkcpr/?tab=2) 粗折，Anthropic 约为这两家各自的 **140 倍、115 倍**。这是几家公司同期间的合并收入对照，不是国内外市场总规模，也不是各自旗舰单款收入。

成本也不能直接抄一行。Anthropic 前三季度 **48.1 亿美元**的收入成本主要是服务客户，约占营收 14.5%；另一行 **188.1 亿美元**是公司全口径的算力和基础设施开支，连模型研发和内部使用也算进来。两项有交叉，不能相加，更不能当 Fable 的推理成本。财务规模说明它能承担很大的投入，**不说明具体投在哪张卡或哪个模型上**。

| B200 报价 | 每卡小时 | 能拿来对比什么？ |
|---|---:|---|
| [Lambda](https://lambda.com/pricing)，8 卡 HGX 按需 | **$7.69，约 ¥51.6** | 海外公开零租，不是大集群合约价 |
| [Nebius](https://nebius.com/prices)，HGX 按需 | **$8.50，约 ¥57.0** | 海外公开零租，地域和配置仍要核对 |
| [KAI 中文市场](https://www.kaicloudpay.com/) 单卡挂牌索引 | **¥50** | 未核实机房地域、库存和成交，不能当大陆成交价 |
| [联想 8 卡 B200 整机配置案例](https://lenovopress.lenovo.com/lp2368-on-premise-vs-cloud-generative-ai-total-cost-of-ownership-2026-edition) | 约 **$55 万／台** | 买整机是一次性投入，这一行不是卡时 |

没有找到大陆同条件的可靠成交价。人民币标价也不代表机器在大陆，[NVIDIA 申报文件](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000075/nvda-20260726.htm)还列出相关出口许可要求。更关键的是，[Anthropic 公开使用](https://www.anthropic.com/news/higher-limits-spacex) Trainium、TPU 和 NVIDIA GPU。就算知道 B200 的合同价，也得知道一张卡每小时能在同样的延迟要求下产出多少有效 token。**这些报价既不能解释 Fable 比 Kimi 贵四倍，也不能用来否定 Fable 可能更大。**
