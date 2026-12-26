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
layout: post
lang: zh-CN
version_of: /2026/12/26/ai-daily-ling33-minimax-grpo-bf16/
permalink: /2026/12/26/ai-daily-ling33-minimax-grpo-bf16/v1/
alternate: /en/2026/12/26/ai-daily-ling33-minimax-grpo-bf16/v1/
---

**信息截止：北京时间 2026 年 12 月 26 日 05:31。** 本期聚焦过去 24 小时的公开进展；仅有日期的官方公告不推定具体发布时间。下列硬件测试均为原作者报告，并非本站复测。合入时间为北京时间。

## 1. 蚂蚁 Ling-3.3-flash：564B 总参、25B 激活，公开推测解码数据

12 月 25 日 23:26，SGLang 合入新版推理配方：Ling-3.3-flash 约 564B 总参、25B 每 token 激活，接收图文、视频，输出文本，目标模型权重为 MIT 许可。Artificial Analysis 截止时榜单列出 Ling 3.3 Flash 为 41 分，前代 Ling 3.2 Flash 为 30 分；DeepSeek V4.1 Flash 1214 Max 为 40 分、Kimi K3.1 Pro Max 为 43 分。这是同一榜单快照上的综合分数，不等于每项能力都领先。Ling 新版的价格及速度栏尚无数据。

公开的 SGLang 四张 GB300、TP4 实测比较了普通解码与 DSpark，所有请求输入未命中缓存，强制生成 512 token，每个形状取热身后四轮配对结果：

| 输入 / 并发 | 普通解码总输出 tok/s | DSpark 总输出 tok/s | 倍数 |
| --- | ---: | ---: | ---: |
| 1K / 1 | 124.9 | 201.7 | 1.61× |
| 1K / 8 | 729.1 | 925.5 | 1.27× |
| 32K / 4 | 236.6 | 279.5 | 1.18× |

八组负载几何平均 1.36×（32K / 4 数值按 Deployment 卡片分母换算）。注意配方的 Deployment 卡片使用的是输入加输出 token/s/GPU，不是表格的四卡总输出速度。例如 32K 输入和 512 输出，两者按定义相差 (32768+512)/(4×512)=16.25 倍，不是性能异常。GSM8K 关闭思考、贪心解码分别 96.66% 和 96.51%（1,319 题），不能据此证明完全等价。两个解码模式仅验证到 64K 的无缓存精确值检索，普通模式另测 128K，不能写成 1M 实测。SGLang 此配方仅验证 GB300 TP4，TP8+EP2 因专家分片宽度 320 不能整除 128 量化块而被禁用。

来源：[模型权重](https://huggingface.co/inclusionAI/Ling-3.3-flash)、[SGLang #61557](https://github.com/sgl-project/sglang/pull/61557)、[AA 榜单](https://artificialanalysis.ai/leaderboards/models)。

## 2. MiniMax M3.1-Flash：32 张 144 GiB NPU 跑完 79 步全参 GRPO

12 月 25 日 18:16，verl 合入 VeOmni 训练和 vLLM Ascend 生成端的多模态 GRPO 支持。作者报告 4 节点各 8 张 950DT（本次明确使用 144 GiB HBM 的设备），MiniMax M3.1-Flash BF16、128 专家、权重 795.5 GiB，Geo3K 图像几何题集 2,101 个训练 prompt，连续 79 步无错误或 OOM。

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

按分阶段时间估计，生成约占 32%，旧概率计算约 22%，Actor 更新约 28%，权重更新约 18%。以其他阶段保持不变估算，生成速度翻倍仅将整步从 243.8 s 降到约 204.8 s，即约 1.19×，而非 2×。概率差**不是零**；这是单一训练数据集的训练奖励，非独立泛化结果，且 Transformers 5.24.1 超出声明依赖范围。采用全量权重同步而非 delta/sharded export，不能据此证明更低内存机型、视频训练或 1M 上下文可行。

来源：[verl #9324](https://github.com/verl-project/verl/pull/9324)。

## 3. DeepSeek Search API：图搜图和文字搜图独立开放

DeepSeek 官方 12 月 25 日更新日志宣布 Search API 支持文字找图、输入图像找相似图片，也可结合文本描述和图像区域查询，返回图像与文字结果；图像搜索与文本搜索按相同费率收费。

这是独立搜索工具接入能力，不是模型参数升级或新增图像生成能力。对于需要搜索外部图片、图文匹配与商品资料的 Agent，系统需要区分模型推理耗时和搜索工具的延迟，也要测图片来源正确性；这次没有公布检索质量或吞吐基准。

来源：[DeepSeek API 更新记录](https://api-docs.deepseek.com/updates/)。

## 4. DeepSeek V4 Flash 的 Ascend 950 rollout：原生 BF16 不能只靠一个命令行参数

12 月 25 日 10:22，SGLang 为原始 DeepSeek-V4-Flash（并非 V4.1/1214）接入原生 BF16 后训练生成路径。旧路径的逻辑缓存 dtype 可能显示 BF16，但物理缓存行仍是压缩格式。现在通过 checkpoint 中注意力投影及路由专家的实际张量 dtype 选择实现，确保 SWA、C4、C128 缓存及 C4 索引键使用 BF16，并在权重加载和更新时验证 dtype。路由、softmax 等相关状态仍使用 FP32。

作者报告早期分支在 950 上 eager 和图执行 smoke 通过；最终实现还需重跑硬件测试，完整模型准确率、权重更新一致性和性能尚未验证。合成 C4 测试中，超过 512 个可见键的 72 个查询有 24 个与 FP32 评分基准相差 1–2 个 TopK 元素；按 BF16 舍入 QK 乘积后才与 96 个查询的基准集合一致。这说明低精度需要对齐数学路径，不能仅检查 dtype 标签，也不能把 smoke 当成训练/生成概率完全一致。

来源：[SGLang #60692](https://github.com/sgl-project/sglang/pull/60692)。

## 5. GLM 的增量权重同步：进程没有报错，生成端也可能拿着旧参数

12 月 25 日 10:04，verl 合入 Megatron delta export 修复。GLM 的 K/V 或拆分 Q 上投影，训练端两个张量可能映射成 HF 格式同一个融合权重。旧版逐参数探测和增量过滤会遗漏第一个依赖成员，或者一个成员变化时跳过未变化的另一个成员，导致融合转换没有完整输入。作者报告原始 GLM-5.2 复现中 78 层的 kv_b_proj 权重受影响。

新版依赖 [MindSpeed-Bridge !327](https://gitcode.com/Ascend/MindSpeed-Bridge/pull/327) 的融合元数据，先将转换依赖分组，只要组内有变化就按顺序提供全部成员；未变化坐标用 NaN 占位参与映射，发送时仍只传变化坐标与值。转换成功才提交快照，失败重试不会丢掉待同步增量。41 项 CPU 测试通过；另有 CPU/Gloo TP2 真实映射四轮差分重建，与全转换结果逐 bit 一致，但使用旧版 Bridge/Core 组合，未在当前固定依赖和 NPU 上复现。实际 RL 还需多轮同步后的 logits/probability 验证及真实传输量数据；本修复不是吞吐基准。

来源：[verl #9256](https://github.com/verl-project/verl/pull/9256)。

## 6. BF16 稀疏选择：第 256 个候选之后可能藏着更高分

12 月 25 日 22:18，SGLang 修复 LiteTopK 的 BF16 路径。粗粒度直方图定位第 k 名所在桶时，如果该桶超过 256 个候选，旧实现仅保留前 256 个到达者，不仅可能选到不同的同分项，还可能漏掉后面严格更高分的项，产生 -1 索引。新实现遇到溢出则扫描候选行，按 radix 两遍找到真实第 k 名分值，输出所有高于阈值的索引，并从同分项填满余下位置。正确性范围限于已有候选表（上游上限 12,288），并非任意全局长度。

B300 作者测试由 9/11 通过变为 11/11；普通合成负载差别较小，但最坏全同分 4,096 行、k=2,048 条件下耗时由 57.9 增至 185.4 μs；每 64 行一行宽同分则 40.8→52.6 μs。旧结果不完整，不能当做同质量基线。生产环境中此类溢出的比例和端到端损失尚未知。

来源：[SGLang #58288](https://github.com/sgl-project/sglang/pull/58288)。

## 7. Mistral 5：分层缓存恢复要兼顾逻辑顺序，纯文本也能走 CUDA Graph

12 月 25 日 13:40 及 12 月 26 日 00:12，SGLang 分别合入 Mistral 5 混合 KV 缓存和文本 Prefill、draft-extend 图执行的改动。分层缓存除了稀疏 MQA KV，还要保存索引键、循环/卷积状态以及草稿索引与尾部。FP8 目标和 BF16 草稿各有物理布局；恢复到不同物理槽后按逻辑位置排序，避免浮点归约次序变化。作者在 B300 上用 Nano TP1、4,096 token 前缀和 16 token 后缀、温度 0 比较冷请求、L1 命中和强制 L2 主机恢复，8 次输出 token 数组完全一致；尚未证明远端 L3、P/D 或 Flash 的实测结果。

另一个 PR 为纯文本启用可中断 Prefill 图，包含图像、音频或视频的混合 batch 则回退 eager。作者报告 B300 Nano TP1、FP8 KV 下 B1 TTFT 132.1→44.6 ms，B16 throughput 793→3,182 tok/s；另有 MTP3 草稿图重放 10/15→15/15。不能将两个 PR 的收益相乘，也不能将纯文本的数字外推到视觉或 Flash 模型。

来源：[SGLang #60503](https://github.com/sgl-project/sglang/pull/60503)、[SGLang #60502](https://github.com/sgl-project/sglang/pull/60502)。

## 今天值得记住的一点

模型能正常跑起来不代表数学语义已经对齐。训练和生成端的实际权重版本、稀疏候选集合、概率归一化及缓存逻辑顺序，都需要单独验证。性能数字也必须核对并发、缓存、分母及质量条件；分阶段耗时才是优化端到端 RL 的起点。
