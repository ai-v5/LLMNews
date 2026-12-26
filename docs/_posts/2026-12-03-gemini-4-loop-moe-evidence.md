---
layout: post
title: "Gemini 4 跑得快，是因为少循环了几轮吗？"
date: 2026-12-03T15:43:04+08:00
summary: "从 Louis Mullie 的原帖和 11 条续帖讲起，复算 2.1T 循环 MoE 假说，拆开参数、HBM 与 API 速度，看看最有力的反驳是什么。"
section: explainer
label: "模型架构解读"
tags: [Gemini 4, Loop Transformer, MoE, TPU, 推理性能]
demo: false
sources:
  - title: "Louis Mullie 的 X 原帖"
    url: "https://x.com/LouisMullie/status/2126480165035298945"
  - title: "Google DeepMind：Gemini 4 Argon 模型卡"
    url: "https://deepmind.google/models/model-cards/gemini-4-argon/"
  - title: "Google DeepMind：Gemini 4 Carbon 模型卡"
    url: "https://deepmind.google/models/model-cards/gemini-4-carbon/"
  - title: "Google DeepMind：Gemini 4 Hydrogen 模型卡"
    url: "https://deepmind.google/models/model-cards/gemini-4-hydrogen/"
  - title: "Google DeepMind：Gemini 4 Neon 模型卡"
    url: "https://deepmind.google/models/model-cards/gemini-4-neon/"
  - title: "Artificial Analysis：API 速度测量口径"
    url: "https://artificialanalysis.ai/methodology"
  - title: "Google Cloud：Ironwood 芯片与 64 芯片拓扑"
    url: "https://docs.cloud.google.com/tpu/docs/tpu7x"
  - title: "Loop Behind：公开实验与缓存、延迟数据"
    url: "https://xijiegong.com/loopbehind.pdf"
  - title: "Speculative Loop：草稿深度与吞吐对照"
    url: "https://arxiv.org/html/2612.00989v1"
  - title: "循环 MoE 的跨轮专家路由实测"
    url: "https://arxiv.org/html/2605.09165v3"
  - title: "Google Gemini API：2026 年 12 月 1 日变更日志"
    url: "https://ai.google.dev/gemini-api/docs/changelog#12-01-2026"
editorial_version: v2
last_modified_at: '2026-12-26'
---


> 本文依据公开资料进行技术分析。文中推演不是 Google 披露的架构，没有使用内部材料，也没有自行测试 Gemini 服务。资料核对截至 2026 年 12 月 3 日。

同一组权重，简单题跑一轮，复杂题多跑几轮——不用为每个价位重训模型，推理时就能调计算量。11 月下旬，一条 X 帖把这个研究思路套到了 Gemini 4 上，顺手算出了几个型号的输出速度。

**这个解释在工程上说得通，却没有足够证据指向 Gemini 4。** Google 确认了模型谱系；原帖最具体的部分，也就是约 2.1T 独立权重、6 轮母模型、各产品的 FP4／FP8 分档，仍然是猜测。最值得看的是，为什么一条拟合得不错的速度曲线不能反推出这些量。

## 起因：三个型号八天发布，一张周期表引出的猜想

Argon 在 10 月开放，Carbon、Hydrogen、Neon 紧接着在 11 月 10、12、18 日上线。11 月 18 日，Gemini 团队的 [Logan Kilpatrick 回应命名吐槽](https://x.com/OfficialLoganK/status/2123169563017949581)，次日又说[周期表已放进 AI Studio](https://x.com/OfficialLoganK/status/2123216422122016965)，把它称为一个有趣的梗。他没有解释元素与架构之间存在什么映射。

11 月 17 日，[AI Dance](https://x.com/AI_Whisper_X/status/2122677883969663151)先在中文社区声称 Argon、Carbon 同架构，均为 12T 总参、555B 激活，由不同团队做后训练；[跟帖](https://x.com/chaconnewu/status/2122809490668233154)公开质疑，双方未给出可独立验证的规格。11 月 26 日，[Quan Nguyen](https://x.com/stablequan/status/2126011563169714497) 换了个角度猜测：大厂可能用同一底座的不同循环深度做产品分档。前一条在传数字，后一条在猜机制，并不是两份相互印证的消息。

11 月 28 日，Louis Mullie 在 [X 原帖](https://x.com/LouisMullie/status/2126480165035298945) 里把两条线拧到了一起：

> hypothesis: they pretrained one ~2.1T looped MoE at 6× depth (~12T / 555B unrolled), then turned loop count and precision into multiple models

译意：假设他们预训练的是一个约 2.1T、循环深度为 6 的 MoE（展开约为 12T／555B），随后用不同循环次数和精度做成多个型号。原帖明确把它当作大胆猜测。[原始附图](https://pbs.twimg.com/media/HYK8K6hWwAAO36H.png?name=orig) 把预测速度和观测区间画在一起；[完整串的公开镜像](https://www.nitter.gq/LouisMullie/status/2126480165035298945) 能看到全部 11 条续帖。他后来在 [Quan 帖下引用自己的长串](https://x.com/LouisMullie/status/2126798153529630776)，信源还是同一位作者。

续帖补全了整套剧本：Barium 是 6 轮 FP8 母模型；Argon 减到 3 轮并改用 FP4；Carbon 跑 2 轮 FP8；Hydrogen 和 Neon 继续减轮次、做 FP4 量化感知训练（QAT），落到快档。作者也推测为什么这种方案对 TPU 集群训练有吸引力。这里的产品映射、训练顺序和 QAT 都不是官方披露。[参数续帖](https://x.com/LouisMullie/status/2126480169044987968) · [部署续帖](https://x.com/LouisMullie/status/2126480181653090328) · [预测续帖](https://x.com/LouisMullie/status/2126480185683849571)

## 第一笔账：权重只存一份，算了几遍另记

把模型拆成三段：前段、共享循环块、后段。token 的隐藏状态每轮更新，循环块读的是同一组权重。所以独立参数是「前段 + 循环块 + 后段」，展开参数位置才是「前段 + 循环次数 × 循环块 + 后段」。只有把全部 2.1T 都当作可复用循环块，六轮才是 **12.6T 次参数位置的展开口径**。如果 2.1T 还含不循环的部分，就不能全部乘六。这也不是每个 token 执行了 12.6T 个稠密权重：MoE 每轮只选部分专家。

![示意：一个共享专家池，两个循环，三种计数]({{ '/assets/gemini4-loop-weight-routing.svg' | relative_url }})

*图 1｜示意而非 Gemini 架构。每个专家同尺寸，暂不计共享层；同一个 token 两轮可选不同专家。*

若 555B 指六轮合计的激活参数**调用口径**，平均是 **92.5B／轮**；既不能把 555B 写成单轮激活，也不能把 92.5B 写成六轮去重后的激活。举例，两轮各选两个专家，A+B、B+C，总计四次专家调用，只碰过三个不同专家。真实路由并不一定重复：[一篇循环 MoE 研究](https://arxiv.org/html/2605.09165v3#S6.SS1)在一个两轮、8 选 2 的小模型上发现，七个物理层中有 25%–53% 的 token 两轮专家完全不重叠；另一个层只有 3%。这是计数差异的实证，不是 Gemini 的路由数据。

## 第二笔账：速度确实拟合，但反推无唯一解

作者把每 token 拆成 1.1 ms 固定开销，加每轮 FP4 4.5 ms 或 FP8 9.0 ms。算完毫秒再取倒数（1000 ÷ ms/token）：

| 型号 | 作者假设 | 复算 ms/token | 复算 tok/s | 作者帖内观测 |
|---|---|---:|---:|---|
| Hydrogen | 1 轮 FP4 | 5.60 | 178.57 | 175–183 |
| Neon | 2 轮 FP4 | 10.10 | 99.01 | 95–110 |
| Carbon | 2 轮 FP8 | 19.10 | 52.36 | 50–59 |
| Argon | 3 轮 FP4 | 14.60 | 68.49 | 66–78 |
| Krypton | 4 轮 FP4 | 19.10 | 52.36 | 无，预测 |
| Barium | 6 轮 FP8 | 55.10 | 18.15 | 无，假定母模型 |

前四个型号确实都落进了作者列出的区间。但 **2 轮 FP8 和 4 轮 FP4 必然同速，因为每轮代价正好设成二倍关系**。公式没有参数量这个变量，算不出 2.1T；也没有证明三项常数是预先用独立的设备侧测量得来的。这张图是对已知服务速度的回拟，不能当成对实际循环、精度或型号的独立测量。

对一个实际服务，更有用的拆法是：请求耗时包含排队和预填充，之后是多轮生成；生成每轮又有权重/KV 读写、计算、集合通信和调度。如果有推测解码，一个验证轮还可能提交多个 token。[Artificial Analysis 方法](https://artificialanalysis.ai/methodology)中，输出速度用完整请求时间作分母、包含首 token 等待；分子包含思考 token。这很好地回答了「API 到底多快」，和 TPU 上「一轮循环花多久」是两件事。原帖未给四个区间的逐请求日志、统一 effort、硬件布置与负载，不能把它们当作同一套芯片及调度条件下的四个对照组。

## 带宽与训练：数量级过关，算账别漏了前提

拿 [Google 的 Ironwood 规格](https://docs.cloud.google.com/tpu/docs/tpu7x) 核一下数量级：64 颗芯片、单颗约 7.37 TB/s HBM，理想聚合带宽约 **472 TB/s**。假如 2.1T 权重按裸 FP4 存储并均匀分片，每轮从 HBM 完整读一遍约 **1.05 TB**，理论下界 **2.23 ms**；FP8 对应 **2.10 TB** 和 **4.45 ms**。作者用 4.5/9.0 ms，等价于这个简化假设下两者均约 **233 TB/s**、峰值的 **49.5%**。这个效率并不荒唐，但它由假设反算出来，不是 Gemini 的带宽计数器。

- **按批读，不等于每个输出 token 各读一遍。** 当 batch 大到路由覆盖全部专家时，1.05 TB 是这一整批跑一轮的总权重读取，多个 token 共用同一块权重。低并发可能只碰部分专家；长上下文会把 KV 读取、跨芯片通信和同步推上关键路径。量化也涉及尺度、解包、硬件与内核，不保证只靠位宽就能获得二倍速度。
- **容量上限不等于可用 KV。** 64 × 192 GiB 是 12 TiB 物理容量；裸权重能放下，并不确定专家副本、缓存、激活、工作区和不均匀分片后还能承载多少并发长上下文。也没有公开证据证实这些 API 使用这个具体切片。
- **共享权重允许累加梯度，再同步一份。** 在分片、精度、同步频率一致，且各轮梯度能在归约前累加的前提下，共享权重的数据并行梯度字节只看独立参数量，省去了展开倍数的重复同步。这是有价值的设计动机，但不等于端到端训练通信降低六倍。每轮的专家派发、激活通信、跨流水段调度和气泡还在；拓扑存在回环边，也不能自动推出阶段间只有一跳或回传免费。

## 最有力的反驳：拆掉的是推理链，架构本身仍待查证

[Loop Behind](https://xijiegong.com/loopbehind.pdf) 给了一个很干净的反例。论文表 3 报了 12 项任务的平均准确率，并对比了同一个 Dory-4B 在单 H100、8K 上下文、batch 32 下的解码性能：

| 四轮方案 | 12 个基准的平均准确率 | 解码耗时／原生一轮 | KV／原生一轮 |
|---|---:|---:|---:|
| 原生、每轮单独缓存 | 49.3% | 2.300× | 2.67× |
| 原生、只保留最后一轮缓存 | 48.5% | 2.328× | 1.00× |
| Loop Behind | 48.3% | 1.037× | 1.00×（另有约 47 MiB 在途状态） |

![示意：原生循环与 Loop Behind 的当前 token 关键路径]({{ '/assets/gemini4-loop-critical-path.svg' | relative_url }})

*图 2｜读出当前 token 时，历史 token 的深层状态可以在同一计算批里推进。图只画部分循环，省略前后段与缓存连线。*

Loop Behind 让当前 token 提前读出，把剩下的深层更新延后几步，和更新更晚的 token 拼批并行。它改变预测，不是无损加速；预填充时间仍是原生一轮的约 2.63×。这组数据的用处很具体：**循环深度相同，关键路径、KV 占用和速度也可以完全不同**。另一篇 [Speculative Loop](https://arxiv.org/html/2612.00989v1) 固定最终验证深度，让同权重浅层先打草稿。在单 L20、BF16、贪心、batch 1 的 Huginn HumanEval 上，草稿窗口固定为 6，草稿深度从 4 拉到 8，平均每轮提交从 4.89 升到 6.03 token，实际加速比却从 2.302× 掉到 2.057×。这是另一条独立的实验证据：性能还取决于计算怎么排、每轮真正产出多少。

针对 Gemini 本身，[Jeffrey Emanuel](https://x.com/doodlestein/status/2126322281286897831)提出 Carbon 可能只是更大的模型；[Ruchir](https://x.com/heyruchir/status/2126036497539514446)指出规模和循环可以一起变。这些是合理的竞争解释，不是内部证词。类似地，不能用 API 促销价推翻 555B，也不能用事实问答较强或较弱反推出 2.1T：定价不是成本，知识测评也同时受数据、后训练、推理设置和答题策略影响。[Business Insider](https://www.businessinsider.com/google-employees-test-new-gemini-4-model-argon-barium-carbon-2026-10) 看到的文件将 **Barium-B** 指向公开 Argon，这支持「公开名与内部名可能不同」，不能证明另有一款 6 轮 Barium 母模型。

## 结论：谱系已坐实，循环规格仍是猜想

| 主张 | 截至 12 月 3 日能给的判断 |
|---|---|
| Argon 是稀疏 MoE；Carbon 基于 Argon；Neon、Hydrogen 从 Carbon 改造 | **官方确认** |
| 产品之间可能复用部分层、权重或训练成果 | **合理**；公开措辞未说明复用方式或程度 |
| 约 2.1T 独立参数、6 轮、约 12T／555B 展开，且按元素名映射精度 | **证据弱**；拟合与硬件数量级不构成独立证据 |
| 有证据排除 Gemini 使用循环 Transformer | **没有找到**；反驳针对的是推断方法，而非对实际架构的证伪 |

如果我来验证这个假说，与其继续对着老数据回拟，不如提前写死实验条件：等 Krypton 正式上线，在同一 API 上固定 effort、输入长度、并发和缓存状态，把首 token 延迟、流式解码和思考 token 分开记录，看速度能不能落进原帖预测的 **50–55 tok/s**。即便符合，依然只能多支持一个速度预测；公开权重、重复块计算轨迹，或者官方披露，才能直接识别循环与精度。比较旧 Argon 时还要留意：据 [Google 12 月 1 日公告](https://ai.google.dev/gemini-api/docs/changelog#12-01-2026)，**12 月 15 日起 Gemini Developer API 的旧 Argon ID 会转到 Carbon**，也不再能从 AI Studio 选择；不能把切换后的结果算成 Argon 的数据。

这场讨论留下来最值钱的习惯，是把三笔账彻底分开：**模型存了多少权重、每个 token 算了多少遍、用户到底等了多久**。三件事可能有关联，但仅凭其中一个，很难反推另外两个。
