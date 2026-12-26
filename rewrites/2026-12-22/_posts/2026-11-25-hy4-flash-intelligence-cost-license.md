---
layout: post
title: "混元 Hy4 vs Hy4 Flash：旗舰溢价买到了什么？智能差距、推理架构与许可门槛"
date: 2026-11-25T18:02:00+08:00
summary: "基于两款正式版权重与配置、腾讯同场评测和 Vals AI 独立榜单，量化 Flash 在日常任务与长程智能上的差距，拆解 KV Cache、LatentMoE 与 Engram，并梳理 Tencent Hy License 1.0 的商用门槛。"
last_modified_at: "2026-12-22"
section: explainer
label: "模型架构与智能评测"
tags: [混元, 模型评测, MoE, 推理系统, 开放权重, 许可证]
demo: false
sources:
  - title: "腾讯混元：Hy4 正式版模型卡与规格"
    url: "https://huggingface.co/tencent/Hy4"
  - title: "腾讯混元：Hy4 Flash 模型卡、基座和任务评测"
    url: "https://huggingface.co/tencent/Hy4-flash"
  - title: "腾讯混元：Hy4 Flash 官方发布"
    url: "https://www.tencent.com/tencent-launches-hy4-flash-to-power-high-speed-cost-efficient-ai-deployment-for-everyday-workflows/"
  - title: "Vals AI：Vals Index 同一版榜单与方法"
    url: "https://www.vals.ai/benchmarks/vals_index"
  - title: "Vals AI：Hy4 测试记录"
    url: "https://www.vals.ai/models/tencent_hy4"
  - title: "Vals AI：Hy4 Flash 测试记录"
    url: "https://www.vals.ai/models/tencent_hy4-flash"
  - title: "vLLM：Hy4 Flash 部署配方"
    url: "https://recipes.vllm.ai/tencent/Hy4-flash"
  - title: "腾讯混元：Hy4 权重许可证"
    url: "https://github.com/Tencent-Hunyuan/Hy4/blob/main/LICENSE"
  - title: "腾讯混元：Hy4 Flash 权重许可证"
    url: "https://github.com/Tencent-Hunyuan/Hy4-flash/blob/main/LICENSE"
  - title: "腾讯云 TokenHub：中国站模型目录价"
    url: "https://cloud.tencent.com/product/tokenhub"
---

把 Flash 当默认模型很划算，但要按任务分流，别指望它无损替代旗舰。短代码题、文本理解和结构清晰的文档任务，两者差距很小；一旦任务需要连续调用工具、验证结果、在失败后换路径，差距会迅速拉开。一组反差最直白：腾讯基座评测里 MBPP-plus 仅差 0.3 分，Vals AI 的 Terminal-Bench 4.0 却差了 24.24 个百分点。在同一张 Vals Index 榜单上，旗舰拿了 57.87%，Flash 为 49.16%，单测成本则是 $1.72 对 $0.07。我会把流量拆开路由：日常任务交给 Flash，难样本再交给旗舰，省得每个 token 都付旗舰价。

本文对照的 Hy4 是 11 月 4 日发布、11 月 20 日开放权重的正式旗舰（区别于早先的 Hy4 Preview）；Flash 是 11 月 16 日发布、11 月 18 日开放权重的版本。两款都提供指令版、官方 FP8 和预训练基座。[前篇六款模型对比]({{ '/2026/11/18/hunyuan-hy4-deepseek-glm-kimi/' | relative_url }})记录的是 11 月 18 日当时的权重状态，这篇直接以正式权重与配置为准。

## 1. 智能差距：短题贴得很近，长程迅速拉开

### 基座：短代码接近，闭卷事实和多模态差得多

下表取自[腾讯两款 Base 的同表 few-shot 结果](https://huggingface.co/tencent/Hy4-flash#pretrained-model-capability)，测的是基座模型在固定提示与评分下的原始能力，差值为 Hy4 减 Flash。

| 代表测试 | Shots | Hy4 Base | Flash Base | 差值 |
|---|---:|---:|---:|---:|
| MBPP-plus 短程序 | 3 | 74.0 | 73.7 | +0.3 |
| U-MATH | 5 | 71.6 | 69.8 | +1.8 |
| MMLU-Pro | 5 | 73.9 | 71.1 | +2.8 |
| SuperGPQA | 5 | 62.7 | 57.8 | +4.9 |
| MMMU-Pro（Standard，10 选项） | 4 | 59.6 | 52.0 | +7.6 |
| 中文 SimpleQA | 5 | 83.9 | 74.6 | +9.3 |
| SimpleQA | 5 | 57.2 | 37.5 | +19.7 |

差额分布比均分更有参考价值。Flash 保住了局部模式和题意清晰的推理能力，短板集中在闭卷事实问答和部分图文联合推理。SimpleQA 落后 19.7 点，落到工程上就是事实型任务得给 Flash 配检索、逐条核对证据（开启检索后的差距需另测）。腾讯内部代码与 Agent 验证集上，bits-per-byte（越低越好）为 0.185 对 0.198，Flash 高约 7.0%；哪怕短代码得分接近，两者对这批未公开序列的概率拟合质量依然拉开了一截。BPB 刻画的是序列建模损失，衡量维度与 Agent 成功率不同。腾讯也提醒，基座偶尔会跑偏 few-shot 输出格式，个别分数会受此波及。

### 指令版：终端、税务和法律长文的差距远大于单次表格编辑

下表来自[同一版 Vals Index 榜单](https://www.vals.ai/benchmarks/vals_index)的 11 月 21 日数据，以及对应的[旗舰](https://www.vals.ai/models/tencent_hy4)、[Flash](https://www.vals.ai/models/tencent_hy4-flash)记录，排除了首发稿里的历史分数。这是第三方测到的产品级服务成绩：两个条目的默认 API 供应商不同，各子测试的硬件、权重精度、服务设定与推理预算也不尽相同。

| 测试 | Hy4 | Flash | 差值 |
|---|---:|---:|---:|
| Vals Index（行业加权） | 57.87% | 49.16% | **+8.71 pp** |
| Terminal-Bench 4.0（终端任务） | 39.39% | 15.15% | **+24.24 pp** |
| Tax Agent Bench | 34.40% | 23.25% | +11.15 pp |
| Vibe Code Bench v1.1.1 | 68.88% | 61.58% | +7.30 pp |
| HLAB-Vals-1.1（长程法律交付） | 12.50% | 5.42% | +7.08 pp |
| Finance Agent v2.1 | 64.70% | 60.81% | +3.89 pp |
| Excel Modeling v1.1 | 66.18% | 62.97% | +3.21 pp |
| Legal Research Bench | 41.35% | 38.46% | +2.89 pp |

榜单同页还给了聚合资源账：单测成本 $1.72 对 $0.07（约 24.6 倍），耗时 51:31 对 16:59（约 3.0 倍），tokens/test 为 17.49m 对 9.26m（约 1.9 倍）。这些是 Vals 整套评测流程的聚合消耗，适合评估任务级成本与时长量级；单次 API 的输出长度、单流 decode 速度与 GPU 算力要单独压测。榜单按金融、代码、法律、税务等行业权重汇总，几个百分点以内的细微差距还会受抽样误差影响。

长程任务为什么容易拉开？做个直观算术：如果 10 个串行依赖的步骤都必须通过，独立假设下单步 95% 对 90% 连乘下来就是 60% 对 35%。真实 Agent 的步骤彼此相关，还能靠反馈自纠错，但这个机制足以解释为什么“短题会写”很难延伸到“改完仓库并修好构建失败”。评估旗舰在高价值任务上的收益，建议盯紧约束遵守、错误恢复和验收通过率，别只看最后那段话写得顺不顺。

### 腾讯同场测试：长程终端差距再次出现

[Flash 模型卡附录原图](https://huggingface.co/tencent/Hy4-flash/blob/main/assets/benchmark.png)披露了两款指令版在同一批公开题上的同场结果，两边各自开了最高可用思考档（token 预算随档位不同）。挑几个区分度最高的项目如下：

| 腾讯同场测试 | Hy4 | Flash | 领先分值 |
|---|---:|---:|---:|
| Terminal-Bench 4.0（Claude Code harness） | 44.4 | 19.2 | +25.2 |
| ProgramBench（接近完成的评分口径） | 30.0 | 16.0 | +14.0 |
| DeepSWE v1.1（mini-SWE-agent） | 74.9 | 64.6 | +10.3 |
| OSWorld 2.1（Full，允许部分得分） | 78.9 | 68.1 | +10.8 |
| AutomationBench v1.0.6 | 56.2 | 52.2 | +4.0 |
| HLE-Full（可用工具） | 59.1 | 55.2 | +3.9 |
| MMMU-Pro（指令版） | 78.6 | 75.8 | +2.8 |

最硬的信号是 Terminal-Bench 4.0：腾讯测出差 25.2 分，Vals 测出差 24.24 个百分点。绝对分因执行框架而异，但方向和量级严丝合缝。这两组跑的是同一套题集，体现的是两个执行方之间的一致性。腾讯内部办公测试还给了一个好反例：规则相对可控的 Markdown 协作是 57.7 对 56.9，几乎持平；要求保留原文结构、零旁损的 Word 编辑则是 97.2 对 46.2，差距拉大到一倍以上。所以就连“办公”也得细分路由，判据就是出错后能否低成本发现并修复。MMMU-Pro 在基座差 7.6 分，到指令版缩到 2.8 分，可见后训练与评测设定会明显改变最终差距；缺少消融实验时，这段收窄应归结为整体后训练和评测设定，无法单拆给蒸馏。

### 腾讯 WorkIndex：Flash 赢了 Preview，仍落后正式旗舰

[腾讯 WorkIndex](https://huggingface.co/tencent/Hy4-flash#task-performance-and-cost)涵盖 PPT、文档、表格、音视频处理等 WorkBuddy 工作流：正式 Hy4 得 51.4，Flash 得 42.1，Hy4 Preview 得 39.7。传言里“Flash 比 Hy4 强”，其实是把旧 Preview 当成了正式版；真实排序是 Flash 超过了旧 Preview，仍比现旗舰低 9.3 分。腾讯正文称 Flash 平均每任务成本约为旗舰的 1/20，同卡成本图画的是约 ¥5.7 对 ¥0.2，标注 24.5×；文本与图的统计或舍入略有差异，合并来看就是这批样本上约二十倍量级的成本差，具体采购仍按刊例价算账。卡内另附一项 85 位内部用户、259 个任务的盲测：Flash 满意度 2.79/4，Haiku 5.5 为 2.81/4，对手和评分尺度都已更换，只能作为 Flash 与 Haiku 5.5 的体感对照。

## 2. 架构拆解：Flash 把预算省在了哪里？

| 项目 | Hy4 | Hy4 Flash |
|---|---|---|
| 参数 | 语言主干 770B，文本激活 49B；ViT 1.23B、DFly2 3.3B 另列 | 155.5B 主干（不含 Engram、ViT、DFly2），Engram 约 63.5B；文本激活 11.3B；ViT 0.43B、DFly2 0.85B |
| 层数 / 隐宽 | 78 / 6,144 | 42 / 3,072 |
| 专家 | 77 层 MoE，256 选 8 + 1 共享，专家中间维 2,048 | 41 层 MoE，512 选 16 + 1 共享；路由专家潜维 1,536，中间维 1,536 |
| 注意力 | Gated DSA + 跨层复用索引，MLA；稀疏评分选 Top-2,048 | 12 层 IndexPool 稀疏 + 30 层 512-token 滑窗；配置每 4 个 token 聚一组，最多选 512 组；主注意力仍最多读 2,048 token |
| 视觉 | 模型卡含文本、图像和视频理解；40 层 ViT | 首要接口描述为文本和图像输入；27 层 ViT。某部署是否启用视频输入，直接查该服务与 recipe（产品侧音视频工作流走的是整条管线，体现的是产品能力而非原生端点规格） |
| 共性 | 1,048,576 token 上下文、4 路 iHC、120,832 词表；两者都用 DFly2 复用目标模型 KV 与索引做推测解码 | 同左 |

来源：[Hy4 规格与配置](https://huggingface.co/tencent/Hy4/blob/main/config.json)、[Flash 规格与配置](https://huggingface.co/tencent/Hy4-flash/blob/main/config.json)。两个官方页面对 Flash 总参数的记法略有出入：首发新闻写 224B / 12B，开放权重模型卡写约 220B / 12B，分项合计约 219.8B（另有细小未单列组件和舍入），公开资料没给出那 4B 差额的完整对账。横向对比总参数时还要对齐范围：旗舰的 770B 只含语言主干（剔除了视觉、适配器与 drafter），Flash 的 220B 却含约 63.5B 的 Engram 表，直接相除得不到纯计算量的缩小倍数。

**LatentMoE：专家多了，矩阵反而小了。** 按三张门控 FFN 矩阵记每个 routed expert 为 `3 × 输入维 × 中间维`。仅算每 token 命中的路由专家，单层 Flash/旗舰计算量为 `(16 × 1,536 × 1,536)/(8 × 6,144 × 2,048) = 37.5%`；乘上 MoE 层数比 41/77，整条主干在这部分算子上的计算量约为旗舰的 20.0%。这个比值覆盖的是路由专家 FFN 本身，潜空间投影、shared expert、Attention、router、Engram 和视觉另算。两款模型的路由比例同为 1/32，通信载荷却有区别：按“每个 token-expert 独立发一份、目的地不去重、按所示维度交换”的示意模型，Flash 每 token 每层扇出载荷的维度单位是 `16×1,536`，旗舰是 `8×6,144`，大约减半。真正决定线上字节数和 P99 的，是块大小、目的地合并、路由偏斜、EP 拓扑和投影放置。

**Engram：用查表接住局部模式。** Flash 在四个层位查询 2-gram、3-gram 的哈希 embedding。表很大，但单 token 只取其中几项：约 63.5B 参数按 BF16 存储约占 127 GB；按四层、每层两组 768 维查表计算，原始逻辑向量约 12 KiB/token（未计映射与后续算子）。工程上的关键在表放哪——如果落进主存，瓶颈就会从矩阵算力移到 NUMA、随机 gather 和 GPU 传输（12 KiB 为逻辑向量尺寸，实际 PCIe 流量需上机测）。定位上，Engram 属于模型内部的哈希局部记忆，角色不同于外部事实检索。腾讯同时还做了来自 Hy4 的蒸馏以及旨在缩短输出的 RL，公开报道称平均输出减半；具体到单个任务，缩短比例会随题型波动，目前也缺乏把收益拆给单项架构改动的消融数据。

**混合注意力：1M 是可寻址长度，每层的直接视野各不相同。** 旗舰每一层都能稀疏直连远端 token；Flash 把这种直接访问集中在 12 层，其余 30 层只看当前和前 511 个 token。远端信息依然能跨层传递，但遇到证据分散、彼此强耦合、误导项又密的输入，建议单独压测——标称 1M 上下文，长文表现仍需单测。

## 3. 推理系统：从 KV 容量到权重落盘

### KV 的“约 1/6”是怎么来的？

只算 MLA 主 KV 的逻辑 payload：每 token、每层存 512 个 latent 与 64 个额外 RoPE 元素，BF16 下合计 1,152 B。设序列长度为 `L`（Top-2,048 是稀疏读取上限，历史主 KV 仍需按长度存全）：

- Hy4：约 `78 × L × 1,152 B`。
- Flash：约 `[12 × L + 30 × min(L,512)] × 1,152 B`（前提是后端真的回收 SWA 窗口外页，稀疏层按 token 保留候选主 KV）。
- 1,048,576 token、单序列：约 87.75 GiB 对 13.52 GiB，Flash 占 15.4%（约 1/6.49）；到 2,048 token 时比例升至 25.0%，可见“约 1/6”是长上下文的收益。

这个量级和腾讯说的“约 1/6”对得上。这里估算的是主 KV 的纯逻辑载荷，indexer cache、压缩组状态、页表、FP8/量化 scale、内存对齐以及不同 TP 后端的复制开销都要另加；IndexCache 复用的是索引，每层主 KV 依然各自保留。公式能否落地，取决于 SWA 是否真的按环形页回收。decode 阶段的 cache 读取量则由被选槽位和实际 kernel 决定，影响 HBM 带宽和 TTFT 的方式跟总容量比不同。

### 四套权重的落盘大小

汇总四个 Hugging Face 公开目录根目录的 `.safetensors` 文件大小，GB 为十进制（不含模型卡、配置、tokenizer 和运行时分配）：

| 指令版 | BF16 | FP8 |
|---|---:|---:|
| Hy4 | [1,548.93 GB，245 个分片](https://huggingface.co/tencent/Hy4/tree/main) | [786.31 GB，245 个分片](https://huggingface.co/tencent/Hy4-FP8/tree/main) |
| Flash | [440.52 GB，148 个分片](https://huggingface.co/tencent/Hy4-flash/tree/main) | [287.07 GB，148 个分片](https://huggingface.co/tencent/Hy4-flash-FP8/tree/main) |

算下来 Flash 约为旗舰 BF16 文件的 28.4%、FP8 文件的 36.5%。FP8 口径下优势收窄，符合 Engram 等模块维持非 FP8 精度的特征——整套 FP8 权重平均每参数高于 1 byte。两份 FP8 配置都用 128×128 权重块，格式却有差异：旗舰采用 compressed-tensors，Flash 使用 e4m3 动态激活方案并保留部分未转换模块，后端要按各自格式加载。单看文件体积，旗舰 FP8 已超过 8×80 GB 单机显存；Flash 的 [vLLM 配方](https://recipes.vllm.ai/tencent/Hy4-flash)默认把 Engram 放进 CPU RAM，实际 GPU 显存驻留下限低于磁盘大小。容量规划还得核对最大并发 KV、图执行工作区、视觉输入、EP 负载、主存带宽和各卡峰值，同时留意配方里的启动长度示例可能远短于 1M。

[腾讯称 Flash 超过 150 tokens/s](https://www.tencent.com/tencent-launches-hy4-flash-to-power-high-speed-cost-efficient-ai-deployment-for-everyday-workflows/)，对应 megakernel、4-bit 与 DFly 叠加的优化路径。公开材料未列出可复核的并发数、上下文长度和完整机器配置，部署官方 BF16/FP8 权重或估算卡均吞吐时要自己压测。上线压测建议拆成 TTFT、TPOT、请求完成 P95、每轮平均接受的 draft token、有效请求吞吐、单位合格任务的 GPU 秒与成本；场景至少覆盖短问答、长前缀、工具串行及读图，并区分冷缓存、热缓存与升档后的前缀重建。

## 4. 怎样部署才真省钱：按合格交付定价

[TokenHub 广州刊例价](https://cloud.tencent.com/product/tokenhub)，每百万 tokens（不含限时折扣）：

| 计费项 | Hy4 | Flash | 旗舰价 / Flash 价 |
|---|---:|---:|---:|
| 未命中输入 | ¥6 | ¥0.5 | 12× |
| 输出 | ¥18 | ¥2 | 9× |
| 命中缓存输入 | ¥0.30 | ¥0.02 | 15× |

任务总价还会随输出长度、迭代轮数、外部工具费、失败重试、人工审核和缓存重建起伏。拿一笔纯 token 账举例：100K 输入、10K 输出、未命中缓存，旗舰 ¥0.78，Flash ¥0.07。如果全部先跑 Flash、20% 没过验收再完整重跑旗舰（20% 这里是示意回退率，上线要实测），期望模型账单是 ¥0.226/任务，比直接全跑旗舰省约 71%；升档样本会额外多付一次 Flash 的延迟。这个算例固定了单价，未计入工具、并发、人工与前缀复用。真正决定省不省钱的，是质量验收够不够可靠——漏放一个错答案的代价往往远高于多调一次旗舰。

推荐路由：

- **Flash 直出**：有明确模板的摘要、文档整理、初版 PPT、短代码助手、可检索核证的问答。配格式规则、执行器或原文引用做廉价验收。
- **Flash → Hy4**：表格与财务推演、跨文档比对、长文 Agent。遇到报表公式冲突、引用无法对齐、工具反复出错或未通过自动验证时升档。交给旗舰的是必要原材料与验证记录，别把失败答案塞进去当既定事实。
- **Hy4 起跑**：跨模块代码修改、难以定义廉价验收的高价值长程任务、错一次就会带来高额人工或风险的场景。金融、税务和法律产出仍需人工复核，高分榜单代替不了专业把关。

做生产 A/B 时，用同一批任务、同一套工具、同一输入和同一策略档位，配对记录成功、升档、误放行和 P95，画两条曲线：同质量门槛下的合格任务成本，以及同成本预算下的合格交付率。选路由别拿榜单均分推算升档收益，直接实测“Flash 失败的那批，旗舰能救回多少”这个条件成功率。

## 5. Tencent Hy License 1.0：可商用，但有两个容易踩错的阈值

我逐字比对了 [Hy4 LICENSE](https://github.com/Tencent-Hunyuan/Hy4/blob/main/LICENSE) 和 [Hy4 Flash LICENSE](https://github.com/Tencent-Hunyuan/Hy4-flash/blob/main/LICENSE)，两份 GitHub 官方文件内容完全一致。它以 Apache 2.0 为底稿，新增了第 10 节，性质上是“开放权重 + 大型 MaaS 附加条款”。[Hy4 Preview 的 Apache 2.0](https://github.com/Tencent-Hunyuan/Hy4-preview/blob/main/LICENSE)只适用 Preview，正式版和 Flash 都得按 1.0 执行。以下按原文解读，具体合规问题交由法务确认。

| 场景 | 怎么读条款 |
|---|---|
| 自部署，内部研发、推理、微调 | 第 10.3 节豁免 10.2，前提是仅作内部用途，且原作品、衍生作品及其输出均未向第三方提供。一旦涉及对外发报告或生成物，就不能走内部例外，要转去核查是否落入 MaaS 等条款。 |
| 嵌入产品 | 只在具体功能或工作流里提供能力、终端用户拿不到通用模型访问，属于第 10.1 节列出的 MaaS 排除情形。单纯转发给独立运营的第三方模型服务同样被排除；但若自己托管并对外开放通用推理/微调，改叫“代理”也规避不了 MaaS 认定。 |
| 自营通用 API / 远程微调 | 向第三方提供远程推理或微调、允许其提交输入或设定参数/训练数据，落入第 10.1 节 MaaS 范围。运营这类业务且命中下列任一门槛时，按第 10.2 节，使用或继续使用前须取得腾讯单独书面许可（邮件亦可）。 |
| 镜像、交付量化权重、分发微调模型 | 第 4 节要求随附许可、显著标注改动、保留适用的著作权/专利/商标/归属信息，并在存在时附上 NOTICE。你可以给自己的修改加条款，但不能移除、限制或与第 10 节冲突，下游继续受其约束。第 6 节未授权用腾讯商标为产品背书。 |
| 蒸馏和合成数据 | 第 1 节明确把微调、量化、蒸馏、合并、剪枝改出的模型权重归入衍生作品。原文没有全面禁止所有模型输出商用或用于训练；但“从零训练另一模型，仅用 Hy4 API 输出当教师数据”是否算衍生权重，条款没画清界线。发布前让法务核对，必要时索取书面澄清，同时核查 API 平台自身的服务协议。 |

两个**或**门槛：

1. **任意连续 12 个月，全球累计总收入超过 5,000 万美元或等值币种。** 算的是总收入而非利润，也不要求这笔收入来自 Hy4。许可中的 Legal Entity 包含控制、受控制和共同控制的实体，范围要看整个集团，别只看签约的单个子公司，也别按单一自然年算。
2. **拟使用模型的产品或服务，在任意自然月超过 1 亿月活。** 按整个产品或服务口径统计，涵盖不止调用 Hy4 功能的全部活跃用户。两项原文均写“超过”而非“大于等于”，但采购评估里别卡着红线算账。

最常见的误判有两个。一是“API 还没挣钱，不用另签”：运营 MaaS 的法律实体只要集团总收入超线，这款 API 自身零营收一样要拿许可。二是“我们有一亿月活，所有自用都得签”：还得先看第 10 节的前置判断——是否落入 MaaS 范围、是否满足专用功能排除或纯内部使用条件。签约或二次分发前，把下载版本的 LICENSE 留档，由合规团队核清集团边界、用户定义和上线形态。

## 结论

这两款模型最实际的差别，是交付高难长程任务需要花多少预算。Flash 靠更薄的主干、潜空间专家、局部查表和滑窗，把日常任务压到可放量调用的价位；旗舰留给错误会累积、需要全局证据或必须自我纠错的工作。工程上靠任务级合格率定路由，采购上先看部署边界，再判是否落入 MaaS 定义。三件事分别对应评测、容量模型和许可证原文——单靠总榜、激活参数或一句“已开源”都拍不了板。

## 附录：加入 DeepSeek-V4.1-Flash-1017，三款模型的智能怎么排？

这里比的是后训练模型：正式 Hy4、正式 Hy4 Flash，以及 2026 年 10 月 17 日发布的 DeepSeek-V4.1-Flash-1017（区别于 9 月初版 V4.1-Flash 和 V4-Flash）。虽然名字都带 Flash，同场得分显示它们不在一个能力档位。下面把独立评测、腾讯同场和 DeepSeek 自报分三部分列开。

### 独立评测：1017 总分微超 Hy4，复杂终端任务则是 Hy4 占优

沿用正文的 [Vals Index 11 月 21 日快照](https://www.vals.ai/benchmarks/vals_index)，核对三份记录：[Hy4](https://www.vals.ai/models/tencent_hy4)、[Hy4 Flash](https://www.vals.ai/models/tencent_hy4-flash)、[1017](https://www.vals.ai/models/deepseek_deepseek-v4.1-flash-1017)。1017 跑的是 Max 推理档；各子测试的端点与输出预算各自独立，下表反映的是各模型线上配置下的任务表现。

| 独立评测（同名同版） | Hy4 | Hy4 Flash | DeepSeek 1017（Max） | 1017 相对 Hy4 |
|---|---:|---:|---:|---:|
| Vals Index（行业加权） | 57.87% | 49.16% | **59.66%** | +1.79 pp |
| Terminal-Bench 4.0（终端任务） | **39.39%** | 15.15% | 31.82% | −7.57 pp |
| Vibe Code Bench v1.1.1 | 68.88% | 61.58% | **74.64%** | +5.76 pp |
| Finance Agent v2.1（多步金融分析） | **64.70%** | 60.81% | 62.93% | −1.77 pp |
| EMB v1.1（Excel 建模） | 66.18% | 62.97% | **69.17%** | +2.99 pp |
| Tax Agent Bench | 34.40% | 23.25% | **44.35%** | +9.95 pp |
| HLAB-Vals-1.1（长程法律交付） | 12.50% | 5.42% | **14.17%** | +1.67 pp |
| Vals Index 单测成本 | $1.72 | **$0.07** | $0.66 | 约 0.38× |

1017 总榜只领先 Hy4 1.79 pp，两项各自报告的标准误约 1.1 pp，这点差距落在噪声区间里，公开记录也不够做配对显著性检定。更有选型价值的是任务拆分：终端任务 Hy4 领先 7.57 pp，税务 Agent 1017 领先 9.95 pp。对比 Hy4 Flash，1017 总榜和终端分别领先 10.50、16.67 pp，单测成本约是 Flash 的 9.4 倍。另一把独立尺子 [Artificial Analysis v5.0.2 直接对比](https://artificialanalysis.ai/models/comparisons/tencent-hy4-vs-deepseek-v4-1-flash-1017)给出 Hy4 35 分、1017 Max 32 分（High 29、非推理 19，网页显示为整数）。该套件的任务权重不同，也未列入 Hy4 Flash，适合用来看 Hy4 与 1017 的相对强弱。

### 腾讯同场：1017 代码 Agent 贴近旗舰，办公与视觉按任务拆开

下表摘自[腾讯 Hy4 Flash 官方完整表](https://huggingface.co/tencent/Hy4-flash/blob/main/assets/benchmark.png)。三款模型均取最高可用推理档，代码题统一所列框架，WorkIndex 用 WorkBuddy CLI；粗体仅标记该行最高观测值。由于腾讯既是参赛方也是执行方，内部任务结果建议配合独立复测。

| 腾讯评测（分） | Hy4 | Hy4 Flash | DeepSeek 1017（Max） |
|---|---:|---:|---:|
| DeepSWE v1.1（代码仓修复） | **74.9** | 64.6 | 73.8 |
| ProgramBench（Almost Solved） | **30.0** | 16.0 | 29.0 |
| Terminal-Bench 4.0（Claude Code） | **44.4** | 19.2 | 40.0 |
| APEX-Agents v1.1（Pass@1） | **75.2** | 63.1 | 72.9 |
| HLE-Full（有工具） | **59.1** | 55.2 | 57.1 |
| MMMU-Pro | **78.6** | 75.8 | 76.7 |
| ZeroBench-main（有工具，Pass@5） | **55.4** | 45.8 | 16.5 |
| WorkIndex（八项办公任务） | **51.4** | 42.1 | 约 44.4¹ |
| WordEditBench（保留原文结构的编辑） | **97.2** | 46.2 | 53.5 |
| MdCoEditBench（局部 Markdown 编辑） | **57.7** | 56.9 | 29.2 |

¹ 1017 的 44.4 是按公开表格八项分数等权平均后四舍五入的结果；Hy4 与 Hy4 Flash 取腾讯明列的总分。腾讯的另一项 [WorkBuddy 用户盲测](https://huggingface.co/tencent/Hy4-flash/blob/main/assets/blind-evaluation-en.png)中，1017 满意度 3.09/4，Hy4 Flash 为 2.79/4，耗时中位数分别为 10.3 与 6.7 分钟。体感上看，出结果最快未必最让人满意；该盲测未纳入正式 Hy4。

跨来源核对下来，同样测 Terminal-Bench 4.0，腾讯（Claude Code）和 [Vals（Mini-SWE-agent）](https://www.vals.ai/benchmarks/terminal-bench-4)排出的序一致，都是 Hy4 > 1017 > Hy4 Flash（框架不同，只看排序不横减）。再看 1017 的自报：[DeepSeek 10 月 17 日更新记录](https://api-docs.deepseek.com/updates/#deepseek-v41-flash-1017-update)报 Terminal-Bench 4.0 为 42.3，DeepSWE v1.1（Mini-SWE-V2）为 77.0，ZeroBench-main 为 51.0。ZeroBench 这一项比腾讯测出的 16.5 高出 34.5 分——哪怕都标了有工具的 Pass@5，公开信息仍不足以把差值归到模型本身还是某项设定上。涉及视觉工具链部署时，固定工具接口、图像输入、预算和评分器再复测一遍。

**怎么选：** 复杂终端操作和严保结构的文档精修，先试 Hy4；税务、跨文件代码仓任务，或想在旗舰能力与 API 成本之间取平衡，把 1017 Max 放进同一轮选型；日常 Markdown 与可自动验收的轻办公，仍可从 Hy4 Flash 起跑。路由评测建议跑两轮：一次固定同题、同工具、同时间或费用上限，一次各自开最佳配置，记录首轮合格率、重试后合格率和每份合格交付成本——这样才能把“谁的能力上限更高”和“定额预算下谁交付得更多”拆开看清。
