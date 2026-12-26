---
layout: post
title: "Gemini 4 跑得快，是因为少循环了几轮吗？"
date: 2026-12-03T15:43:04+08:00
summary: "复算 Louis Mullie 原帖和 11 条续帖里的 2.1T 循环 MoE 假说，拆开参数、HBM 带宽与 API 速度，看看最有力的反证在哪里。"
last_modified_at: "2026-12-22"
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
---

同一组权重，简单题跑一轮，复杂题多跑几轮——不用为每个价位重训模型，推理时就能调计算量。11 月下旬，一条 X 帖把这个研究思路套到了 Gemini 4 上，顺手算出了几个型号的输出速度。

**思路在工程上讲得通，落到 Gemini 4 上证据很薄。** Google 公开确认的只有模型谱系；2.1T 独立权重、6 轮母模型、各档位的 FP4／FP8 切分全停留在猜测阶段。更有意思的是背后的技术问题：一条拟合得挺顺的速度曲线，为什么反推不出这些架构参数。

## 起因：三个型号八天发布，一张周期表引出的猜想

公开时间线排得很密。Argon 在 10 月开放，Carbon、Hydrogen、Neon 紧接着在 11 月 10、12、18 日上线。11 月 18 日，Gemini 团队的 [Logan Kilpatrick 回应命名吐槽](https://x.com/OfficialLoganK/status/2123169563017949581)；第二天又说[周期表已放进 AI Studio](https://x.com/OfficialLoganK/status/2123216422122016965)，把它当成一个好玩的梗，没提元素和架构有什么对应关系。

在此之前，社群里先冒出两条线索。11 月 17 日，[AI Dance](https://x.com/AI_Whisper_X/status/2122677883969663151) 在中文社区称 Argon 和 Carbon 同架构，都是 12T 总参、555B 激活，只是由不同团队做后训练；[跟帖](https://x.com/chaconnewu/status/2122809490668233154) 当场质疑，双方都没给出能核验的规格。11 月 26 日，[Quan Nguyen](https://x.com/stablequan/status/2126011563169714497) 换了个角度猜测：大厂可能用同一底座的不同循环深度做产品分档。一条传数字，一条猜机制，来源各异，各说各的。

11 月 28 日，Louis Mullie 在 [X 原帖](https://x.com/LouisMullie/status/2126480165035298945) 里把两条线拧到了一起：

> hypothesis: they pretrained one ~2.1T looped MoE at 6× depth (~12T / 555B unrolled), then turned loop count and precision into multiple models

意思是：假设预训练的是一个约 2.1T、6 轮循环的 MoE（展开约 12T／555B），再靠调整循环次数和精度切成多个型号。Mullie 自己也把话定性为大胆猜测。[原始附图](https://pbs.twimg.com/media/HYK8K6hWwAAO36H.png?name=orig) 把预测速度和观测区间画在一起；[完整串的公开镜像](https://www.nitter.gq/LouisMullie/status/2126480165035298945) 能看到全部 11 条续帖。他后来在 [Quan 帖下引用自己的长串](https://x.com/LouisMullie/status/2126798153529630776)，信源还是同一位作者。

续帖补全了整套剧本：Barium 是 6 轮 FP8 母模型；Argon 减到 3 轮并改用 FP4；Carbon 跑 2 轮 FP8；Hydrogen 和 Neon 继续减轮次、做 FP4 量化感知训练（QAT），落到快档。作者还推测这种结构在 TPU 集群训练上划算。产品映射、训练顺序和 QAT 全是这套剧本里的推演。[参数续帖](https://x.com/LouisMullie/status/2126480169044987968) · [部署续帖](https://x.com/LouisMullie/status/2126480181653090328) · [预测续帖](https://x.com/LouisMullie/status/2126480185683849571)

## 第一笔账：权重只存一份，算了几遍另记

把模型拆成三段：前段、共享循环块、后段。token 的隐藏状态每轮更新，循环块读的是同一组权重。所以独立参数是「前段 + 循环块 + 后段」，展开参数位置才是「前段 + 循环次数 × 循环块 + 后段」。只有把 2.1T 全部放进可复用的循环块里，6 轮展开才正好等于 **12.6T** 个参数位置；里头只要混有不循环的层，那部分就只算一次。另外这是 MoE，每个 token 每轮只激活部分专家，实际算量远低于 12.6T 稠密权重。

![示意：一个共享专家池，两个循环，三种计数]({{ '/assets/gemini4-loop-weight-routing.svg' | relative_url }})

*图 1｜原理示意：每个专家同尺寸，省略共享层；同一个 token 两轮可以选不同专家。*

如果 555B 指六轮累计的激活参数调用总量，平摊下来是 **92.5B／轮**。这里其实是三个不同的数：单轮激活 92.5B、六轮调用累计 555B，以及六轮去重后碰过的独立激活权重。拿两轮各选两个专家举例：第一轮 A+B，第二轮 B+C，一共 4 次专家调用，去重后只碰了 3 个专家。真实路由的重合度往往还很低：[一篇循环 MoE 研究](https://arxiv.org/html/2605.09165v3#S6.SS1) 在两轮、8 选 2 的小模型上测到，7 个物理层里有 25%–53% 的 token 两轮专家完全不重叠，另一层是 3%。在那个小模型上，按调用数算和按去重数算差出去一大截。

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

前四个型号确实都落进了作者列出的区间。问题在于这套公式天生不可辨识：**单轮 FP8 代价被设成 FP4 的两倍，2 轮 FP8 和 4 轮 FP4 算出来必然同速**（都是 19.10 ms／52.36 tok/s）。式子里压根没有参数量这一项，也就推不出 2.1T；三个时间常数也缺少独立于拟合的设备侧标定，本质上是拿已知服务速度做了一次回拟。

放到真实线上服务里，变量还要多出一层。一次请求要经过排队和预填充，再进入多轮解码；每轮解码同时吃权重/KV 读写、计算、集合通信和调度，如果开了推测解码，一个验证轮还会提交多个 token。[Artificial Analysis 的测量方法](https://artificialanalysis.ai/methodology) 把完整请求时间（含首 token 等待）放进分母，分子算上思考 token。这个指标回答的是端到端 API 有多快，和 TPU 单轮循环耗时中间隔着好几层。原帖没附四个区间的逐请求日志、统一 effort、硬件部署和负载条件，四组数还凑不成同一平台下的对照实验。

## 带宽与训练：数量级过关，算账别漏了前提

拿 [Google 的 Ironwood 规格](https://docs.cloud.google.com/tpu/docs/tpu7x) 核一下数量级：64 颗芯片、单颗约 7.37 TB/s HBM，理想聚合带宽约 **472 TB/s**。假如 2.1T 权重按裸 FP4 存储并均匀分片，每轮从 HBM 完整读一遍约 **1.05 TB**，理论下界 **2.23 ms**；FP8 对应 **2.10 TB** 和 **4.45 ms**。Mullie 设的 4.5／9.0 ms，在这个简化模型下正好对应 **233 TB/s**，约峰值带宽的 **49.5%**。接近五成的有效带宽在大模型推理里算合理量级，数字本身来自假设倒算。

- **整批共享一次权重读取。** 当 batch 大到路由覆盖全部专家时，1.05 TB 是这一整批跑一轮的总权重读取，多个 token 共用同一块权重。低并发可能只碰部分专家；长上下文会把 KV 读取、跨芯片通信和同步推上关键路径。到了量化这里，尺度因子、解包和内核实现都会吃掉位宽优势，FP4 实际跑出来未必稳拿 FP8 的两倍速。
- **物理容量要扣出运行开销。** 64 × 192 GiB 共 12 TiB 物理 HBM。放下裸权重之后，还得留空间给专家副本、KV 缓存、激活、工作区和不均匀分片，剩下的余量才决定能扛多少并发长上下文。线上 API 是否跑在这个 64 芯片切片上，公开信息里还没看到确认。
- **梯度同步按独立参数计，通信大头仍在。** 在分片、精度、同步频率一致，且各轮梯度能在归约前累加的前提下，共享权重的数据并行梯度字节只看独立参数量，省去了展开倍数的重复同步。放到端到端训练里，总通信降不了六倍：每轮的专家派发、激活传输、流水段调度和气泡一分没少；环面拓扑虽然有回环边，流水级间依然可能跨跳，回传也有成本。

## 最有力的反驳：拆掉的是推理链，架构本身仍待查证

[Loop Behind](https://xijiegong.com/loopbehind.pdf) 给了一个很干净的反例。论文表 3 报了 12 项任务的平均准确率，并对比了同一个 Dory-4B 在单 H100、8K 上下文、batch 32 下的解码性能：

| 四轮方案 | 12 个基准的平均准确率 | 解码耗时／原生一轮 | KV／原生一轮 |
|---|---:|---:|---:|
| 原生、每轮单独缓存 | 49.3% | 2.300× | 2.67× |
| 原生、只保留最后一轮缓存 | 48.5% | 2.328× | 1.00× |
| Loop Behind | 48.3% | 1.037× | 1.00×（另有约 47 MiB 在途状态） |

![示意：原生循环与 Loop Behind 的当前 token 关键路径]({{ '/assets/gemini4-loop-critical-path.svg' | relative_url }})

*图 2｜读出当前 token 时，历史 token 的深层状态可以在同一计算批里推进。图中省略了前后段、部分循环和缓存连线。*

Loop Behind 让当前 token 提前读出，把剩下的深层更新延后几步，和更新更晚的 token 拼批并行。因为改动了前向路径，模型预测会跟着变，属于有损提速；预填充时间仍是原生一轮的约 2.63×。这组数据点出的问题很锋利：**就算循环深度完全相同，关键路径、KV 占用和解码速度也能差出一倍多**。另一篇 [Speculative Loop](https://arxiv.org/html/2612.00989v1) 固定最终验证深度，让同权重浅层先打草稿。在单 L20、BF16、贪心、batch 1 的 Huginn HumanEval 上，草稿窗口固定为 6，草稿深度从 4 拉到 8，平均每轮提交从 4.89 升到 6.03 token，实际加速比却从 2.302× 掉到 2.057×。算力怎么排、每轮真正吐出多少有效 token，同样能重写最终速度。

落回 Gemini 4 本身，也存在同样说得通的替代解释。[Jeffrey Emanuel](https://x.com/doodlestein/status/2126322281286897831) 猜测 Carbon 可能只是把模型做大了；[Ruchir](https://x.com/heyruchir/status/2126036497539514446) 认为规模和循环深度可以一起变。这些和 Mullie 的帖一样，都缺内部信源。反过来，拿 API 促销价否定 555B、或拿事实问答强弱反推 2.1T，一样站不住：定价跟着商业策略走，知识测评又同时受数据、后训练、推理配置和答题策略影响。[Business Insider](https://www.businessinsider.com/google-employees-test-new-gemini-4-model-argon-barium-carbon-2026-10) 看到的文件把 **Barium-B** 指向公开 Argon，这说明内部代号和公开名可以对不上号，离坐实“另有一款 6 轮 Barium 母模型”还差得远。

## 结论：谱系已坐实，循环规格仍是猜想

| 主张 | 12 月 3 日基于公开资料的判断 |
|---|---|
| Argon 是稀疏 MoE；Carbon 基于 Argon；Neon、Hydrogen 从 Carbon 改造 | **官方确认** |
| 产品之间可能复用部分层、权重或训练成果 | **合理**；公开措辞没说明复用方式和程度 |
| 约 2.1T 独立参数、6 轮、约 12T／555B 展开，且按元素名映射精度 | **证据弱**；速度回拟与硬件数量级都停在间接推测 |
| 有证据排除 Gemini 使用循环 Transformer | **没有找到**；现有反证打掉的是反推逻辑，架构本身仍待确认 |

如果我来验证这个假说，与其继续对着老数据回拟，不如提前写死实验条件：等 Krypton 正式上线，在同一 API 上固定 effort、输入长度、并发和缓存状态，把首 token 延迟、流式解码和思考 token 分开记录，看速度能不能落进原帖预测的 **50–55 tok/s**。就算真命中了，也只是多验证一个速度点；要想直接确认循环轮数和精度，还得靠公开权重、重复块计算轨迹或官方披露。做历史对比时还要避开一个切换点：按 [Google 12 月 1 日公告](https://ai.google.dev/gemini-api/docs/changelog#12-01-2026)，**12 月 15 日起 Gemini Developer API 的旧 Argon ID 会转到 Carbon**，AI Studio 也不再保留 Argon 选项，建议把切换前后的测量分开归档。

这场讨论留下来最值钱的习惯，是把三笔账彻底分开：**模型存了多少权重、每个 token 算了多少遍、用户到底等了多久**。三者确实相关，单靠其中一个数去反推另外两个，多半会算歪。
