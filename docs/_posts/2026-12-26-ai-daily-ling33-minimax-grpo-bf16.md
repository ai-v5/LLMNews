---
title: "AI 日报｜Ling 3.3 Flash 推理数据公开，MiniMax 在 32 张 NPU 上跑通多模态 GRPO"
date: 2026-12-26T05:31:00+08:00
summary: "Ling 推理条件与吞吐，DeepSeek 图像搜索，MiniMax 全参 GRPO，原生 BF16 rollout、融合权重增量同步及稀疏注意力和缓存更新。"
section: daily
label: "AI 动态"
tags: [模型, 强化学习, 昇腾, 推测解码, 推理系统]
demo: false
sources:
  - title: "Ling-3.3-flash 官方权重"
    url: "https://huggingface.co/inclusionAI/Ling-3.3-flash"
  - title: "SGLang #61557：Ling 推理配方和数据"
    url: "https://github.com/sgl-project/sglang/pull/61557"
  - title: "Artificial Analysis 模型排行榜"
    url: "https://artificialanalysis.ai/leaderboards/models"
  - title: "DeepSeek API 更新记录（12 月 25 日）"
    url: "https://api-docs.deepseek.com/updates/"
  - title: "verl #9324：MiniMax 多模态 GRPO"
    url: "https://github.com/verl-project/verl/pull/9324"
  - title: "SGLang #60692：原生 BF16 rollout"
    url: "https://github.com/sgl-project/sglang/pull/60692"
  - title: "verl #9256：融合权重增量传输"
    url: "https://github.com/verl-project/verl/pull/9256"
  - title: "SGLang #58288：BF16 LiteTopK"
    url: "https://github.com/sgl-project/sglang/pull/58288"
  - title: "SGLang #60503：Mistral 混合缓存"
    url: "https://github.com/sgl-project/sglang/pull/60503"
  - title: "SGLang #60502：Mistral 文本图执行"
    url: "https://github.com/sgl-project/sglang/pull/60502"
editorial_version: v2
last_modified_at: '2026-12-26'
---

Ling 的推测解码提速有了数据，MiniMax 的全参 GRPO 则让训练各阶段的耗时有账可算。本期关注过去 24 小时的公开进展，截至北京时间 2026 年 12 月 26 日 05:31。硬件测试由作者报告，本站未复测；合入时间按北京时间记，官方公告若只给日期就保留该精度。

## 1. 564B 总参、25B 激活：蚂蚁 Ling-3.3-flash 的推测解码账

新版 Ling-3.3-flash 约 564B 参数，每 token 激活 25B，支持图文和视频输入、文本输出；目标模型权重采用 MIT 许可，SGLang 在 12 月 25 日 23:26 合入新版推理配方。Artificial Analysis 截止时的榜单上，Ling 3.3 Flash 得 41 分，前代 Ling 3.2 Flash 得 30 分，DeepSeek V4.1 Flash 1214 Max 和 Kimi K3.1 Pro Max 则分别得 40、43 分。这是同一榜单快照的综合成绩，各项能力需另比，Ling 新版价格和速度栏暂空。

SGLang 用四张 GB300、TP4 比较普通解码与 DSpark：输入均不命中缓存，强制生成 512 token，每种输入形状热身后测四轮配对结果。

| 输入 / 并发 | 普通解码总输出 tok/s | DSpark 总输出 tok/s | 倍数 |
| --- | ---: | ---: | ---: |
| 1K / 1 | 124.9 | 201.7 | 1.61× |
| 1K / 8 | 729.1 | 925.5 | 1.27× |
| 32K / 4 | 236.6 | 279.5 | 1.18× |

八组负载的几何平均提速为 1.36×（32K / 4 按 Deployment 卡片的分母换算）。卡片算输入加输出 token/s/GPU，表中算四卡总输出速度，譬如 32K 输入、512 输出，定义上就相差 (32768+512)/(4×512)=16.25 倍，源于统计方法。关闭思考、采用贪心解码时，两种模式在 GSM8K（1,319 题）上分别得 96.66% 和 96.51%，完整等价性还有待验证。无缓存精确值检索都验到 64K，普通模式另测 128K，尚未覆盖 1M。当前配方只验证 GB300 TP4，专家分片宽 320 无法整除 128 量化块，故停用 TP8+EP2。

来源：[模型权重](https://huggingface.co/inclusionAI/Ling-3.3-flash)、[SGLang #61557](https://github.com/sgl-project/sglang/pull/61557)、[AA 榜单](https://artificialanalysis.ai/leaderboards/models)。

## 2. MiniMax M3.1-Flash：79 步全参 GRPO 跑在 32 张 144 GiB NPU 上

作者报告在 4 个节点（每节点 8 张 950DT，每张 144 GiB HBM）上连续执行 79 步，无报错和 OOM；模型为 BF16 MiniMax M3.1-Flash、128 专家、权重 795.5 GiB，Geo3K 图像几何题集提供 2,101 个训练 prompt。12 月 25 日 18:16，verl 合入了这套多模态 GRPO 支持，VeOmni 负责训练、vLLM Ascend 负责生成。

| 项目 | 作者报告 |
| --- | --- |
| Actor/Ref | FSDP32、EP32、SP1；CPU offload 优化器状态 |
| Rollout | TP8、DP4、EP32，一副本；R3 路由回放，每步 256 个响应 |
| 奖励均值 | 前 5 步 0.5372 → 后 5 步 0.7017 |
| 训练/生成概率平均差 | 0.00444；相关系数 0.99931 |
| 峰值设备内存 | 117.42 GiB 已分配 / 135.66 GiB 已保留（144 GiB） |
| 主机内存 | 每节点约 1.9 TiB / 2.2 TiB |
| 稳态步长 | 约 243.8 s；生成 78.1 s，旧概率 53.0 s，Actor 更新 69.0 s，权重更新 43.3 s |
| 稳态生成吞吐 | 2,564 输出 tok/s（80.1 tok/s/NPU）；3,828 输入加输出 tok/s |

拆开看，生成约占 32% 时间，旧概率计算占 22%，Actor 和权重更新各占 28%、18%。其他阶段不变时，即便生成提速 2×，整步也只能从 243.8 s 缩到约 204.8 s（1.19×）。训练奖励来自单一数据集，独立泛化能力未测，训练与生成的概率仍有非零差异，且使用的 Transformers 5.24.1 超出声明依赖范围。全量权重同步未用 delta/sharded export。能否用于内存更小的机型、视频训练或 1M 上下文仍需另做实验。

来源：[verl #9324](https://github.com/verl-project/verl/pull/9324)。

## 3. 文字和图片都能调用 DeepSeek Search API 独立搜图

搜图是 DeepSeek 新开放的独立搜索能力；据官方 12 月 25 日日志，Search API 可按文字找图、拿图找相似图片，还可指定文本描述和图像区域。图像与文字一并返回，收费和文本搜索同档。

本次升级的是搜索工具，模型参数和图像生成能力没有随之升级。需要外部图片、图文匹配、商品资料的 Agent，评估时要分开计算推理和搜索工具的延迟，并核查图片来源，更新日志未提供检索质量及吞吐基准。

来源：[DeepSeek API 更新记录](https://api-docs.deepseek.com/updates/)。

## 4. 原生 BF16 必须落实到物理缓存：DeepSeek V4 Flash 的 Ascend 950 rollout

旧路径会出现逻辑 dtype 显示 BF16 而物理缓存行仍压缩的情况；SGLang 在 12 月 25 日 10:22 为原始 DeepSeek-V4-Flash（V4.1/1214 不在本次范围）加入原生 BF16 后训练生成路径，改用 checkpoint 中注意力投影和路由专家张量的真实 dtype 选实现。SWA、C4、C128 缓存和 C4 索引键使用 BF16，权重加载和更新时也核对 dtype，路由与 softmax 等状态继续使用 FP32。

作者曾在 950 上用早期分支跑通 eager 和图执行 smoke，最终实现仍需重测硬件、完整模型准确率、权重更新一致性和性能。合成 C4 测试更直观：72 个可见键超过 512 的查询里，24 个的 TopK 集合与 FP32 评分基准相差 1–2 个元素；对 QK 乘积做 BF16 舍入后，96 个查询的集合均与基准一致，说明核验 dtype 和 smoke 都不足以确认训练、生成概率一致，还得对齐数学路径。

来源：[SGLang #60692](https://github.com/sgl-project/sglang/pull/60692)。

## 5. GLM 生成端可能无声漏更参数，增量同步要按组转换

GLM 的 K/V 或拆分 Q 上投影，两份训练张量可能对应 HF 格式的一份融合权重；verl 12 月 25 日 10:04 合入了 Megatron delta export 修复。旧实现逐参数探测和过滤增量，可能漏掉首个依赖成员，或组内只有一个成员变化时跳过另一成员，令融合转换缺输入；作者称原始 GLM-5.2 复现涉及 78 层 kv_b_proj 权重。

新的转换路径借助 [MindSpeed-Bridge !327](https://gitcode.com/Ascend/MindSpeed-Bridge/pull/327) 的融合元数据，把依赖编组。一旦组内有变化，全部成员依序进入转换，未变化坐标用 NaN 占位，实际发送仍只传变化坐标和值。成功转换才更新快照，失败重试保留未发送增量。41 项 CPU 测试通过，另一个 CPU/Gloo TP2 真映射测试四轮差分重建位级 bit 一致于全转换结果，但采用旧 Bridge/Core 组合，当前固定依赖和 NPU 尚未复现；真实 RL 还要核验多轮同步后的 logits/probability 和传输量，本次验收集中在正确性，未给吞吐基准。

来源：[verl #9256](https://github.com/verl-project/verl/pull/9256)。

## 6. BF16 稀疏选择：越过第 256 个候选才能找全高分项

粗直方图先找出第 k 名所在桶，若桶内候选超过 256 个，旧 LiteTopK 路径只保留前 256 个到达者，除同分项会变，还可能漏掉随后到达的严格高分项，甚至产出 -1 索引。SGLang 于 12 月 25 日 22:18 修复 BF16 路径：一旦溢出就扫描候选行，经 radix 两遍求出实际第 k 名分值，先输出阈值以上的索引，再取同分项补齐；精确性仍限于已有候选表（上游最多 12,288），未覆盖任意全局长度。

作者在 B300 上的测试从 9/11 变为 11/11，普通合成负载影响不大，全同分 4,096 行、k=2,048 的最坏情形却从 57.9 涨到 185.4 μs，每 64 行有一行宽同分时为 40.8→52.6 μs。旧结果残缺，无法作为同质量基线；生产溢出比例和端到端损失还没有数据。

来源：[SGLang #58288](https://github.com/sgl-project/sglang/pull/58288)。

## 7. Mistral 5 缓存恢复靠逻辑位置，纯文本图执行另提速

Mistral 5 的分层缓存既要保留稀疏 MQA KV，也要保存索引键、循环/卷积状态和草稿索引、尾部；SGLang 在 12 月 25 日 13:40 和 12 月 26 日 00:12 先后合入混合 KV 缓存和文本 Prefill、draft-extend 图执行改动。FP8 目标、BF16 草稿的物理布局各异，还原至不同物理槽时按逻辑位置排序，可避免浮点归约次序变化。B300 上作者以 Nano TP1、4,096 token 前缀、16 token 后缀和温度 0，测冷请求、L1 命中、强制 L2 主机恢复，8 次输出 token 数组全一致；远端 L3、P/D、Flash 实测留待验证。

另一 PR 打开纯文本的可中断 Prefill 图，含图像、音频或视频的混合 batch 仍走 eager。在 B300 Nano TP1、FP8 KV 上，作者报告 B1 TTFT 132.1→44.6 ms、B16 throughput 793→3,182 tok/s，MTP3 草稿图重放另有 10/15→15/15；两项 PR 的收益尚不足以直接相乘，数字也只覆盖文本测试，视觉或 Flash 仍需实测。

来源：[SGLang #60503](https://github.com/sgl-project/sglang/pull/60503)、[SGLang #60502](https://github.com/sgl-project/sglang/pull/60502)。

## 验证到具体阶段，才能谈 RL 提速

能跑通只是开始：实际训练和生成权重版本、稀疏候选集合、概率归一化、缓存逻辑顺序都得各自检查。核对并发、缓存、吞吐分母和质量条件，再按阶段拆分耗时，才找得到端到端 RL 的优化重点。
