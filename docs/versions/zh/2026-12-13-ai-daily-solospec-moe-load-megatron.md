---
title: "AI 日报：NVIDIA 放出 SoloSpec 权重，昇腾把专家偏载做成可控变量"
date: 2026-12-13T05:37:00+08:00
summary: "Nemotron Lightning 同一模型起草并验证，Megatron 与 TorchTitan 更新预训练起跑线；另看 EP 偏载、视频视觉塔和 Hermes Agent 的发布边界。"
section: daily
label: "AI 动态"
tags: [推理, 训练, MoE, 智能体]
demo: false
sources:
  - title: "NVIDIA：Nemotron Lightning SoloSpec 发布模型卡"
    url: "https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-SoloSpec/tree/39f3dce71e774b4536bff9977cb1c730a43c2847"
  - title: "Megatron-LM：MiniMax-M3 文本预训练配方"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/10421"
  - title: "Megatron-LM：Qwen3.8-Flash-Next 文本预训练配方"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/10431"
  - title: "Megatron-LM：Inkling 2 Small 文本预训练配方"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/10439"
  - title: "TorchTitan：Inkling 2 Small 原生文本解码器"
    url: "https://github.com/pytorch/torchtitan/pull/6494"
  - title: "vLLM Ascend：EP 偏载比例基准"
    url: "https://github.com/vllm-project/vllm-ascend/pull/25777"
  - title: "SGLang：按等长片段合并视觉 SDPA"
    url: "https://github.com/sgl-project/sglang/pull/57254"
  - title: "Nous Research：Hermes Agent v1.0.3"
    url: "https://github.com/NousResearch/hermes-agent/releases/tag/v1.0.3"
layout: post
lang: zh-CN
version_of: /2026/12/13/ai-daily-solospec-moe-load-megatron/
permalink: /2026/12/13/ai-daily-solospec-moe-load-megatron/v1/
alternate: /en/2026/12/13/ai-daily-solospec-moe-load-megatron/v1/
---

资料核验窗口：北京时间 12 月 12 日 05:37 至 12 月 13 日 05:37。文中 GitHub 时间为北京时间；贡献者或厂商实测不等同于独立复现。

## 1. NVIDIA 放出 Nemotron Lightning 的 SoloSpec 适配器和评分头

**NVIDIA 模型卡标注 12 月 12 日发布，发布配对文件的提交为北京时间 12 月 13 日 02:06。** `litetree-v2` 含 rank-512 LoRA 和匹配的 LiteTree 评分头，面向 Nemotron 3.5 Lightning 30B-A3B NVFP4。起草时启用 LoRA 并并行预测多个被遮盖位置，验证时关闭 LoRA，交回冻结的同一目标模型按因果顺序核验，模型卡另附目标与适配器版本及校验和。

**为什么值得看：** 发布的是 **5,000 步**适配器，论文主性能曲线对应 **70,000 步**，不能直接把后者的加速认给下载包。NVIDIA 披露的 GB200 冒烟测中，短 Fibonacci 用例四轮共接受 **24/28** 草稿 token，贪心和固定种子采样输出都与自回归对齐；另一个 48-token 用例重复同一采样请求时，第三个 token 偶尔变化，关闭前缀缓存、预热后仍出现。单例对齐、采样分布正确和同一种子逐 token 可复现是三项不同验收。

## 2. Megatron-LM 补原生预训练配方，先看配置与实测各自有多大

**12 月 12 日 08:06 至 18:58，Megatron-LM 主线合入 MiniMax-M3、Qwen3.8-Flash-Next 及 Inkling 2 Small 的文本预训练配方。** 这些配方来自 Megatron Bridge，可在 Megatron-LM 内启动。MiniMax-M3 的目标配方为 **256×H100，TP2/PP4/EP32**；测算 FP32 梯度归约开销的实际对照只有 **32×H100、8/60 层、EP8**。该缩小模型中，主线 FP32 路径平均 **740.8 ms/步**，应用 Core 修复后的 BF16 路径 **713.3 ms/步**，差约 **3.8%**，属于作者报告的两轮对照。

**为什么值得看：** 配方说明如何摆并行、设置优化器和恢复权重，不能替代全规模的吞吐、显存或收敛证据。Qwen3.8-Flash-Next 的配置目标是 **32×GB200、BF16/Muon**，但数值对齐测的是 **8×H100、4/48 层**。排计划时应把配方参数、缩小模型实测与目标规模验证分别登记。

## 3. TorchTitan 加入 Inkling 2 Small 文本解码器，FlexAttention 压下激活开销

**12 月 12 日 16:25，TorchTitan #6494 合入主线。** 新路径以 FlexAttention 表达可学习的位置偏置，并在反向时重算偏置表；当前支持 FSDP 和 all-to-all EP，不支持 TP、CP、PP。作者报告：GB200 单层 BF16 Attention、8K token 的前后向，eager 为 **174–176 ms / 51 GiB**，Flex 为 **14.5–28 ms / 3.9–4.3 GiB**。这是单层分项，不是整模型吞吐。独立的 BF16 权重切片测试只含一层与真实嵌入/输出，和 HF 对照的 logit 相对 L2 差为 **0.42%**，测试的 **16/16** 个位置 top-1 相同。

**为什么值得看：** 快路径改了中间结果的舍入顺序，top-1 相同不能替代梯度和长程一致性。部署它之前，应在同一批数据上同时对照激活峰值、梯度偏差和模型步时，避免把单层与整步的收益混用。

## 4. 昇腾 EP 可控偏载：总吞吐近乎不变，P95 首字升 19.2%

**12 月 12 日 23:14，vLLM Ascend #25777 合入主线。** 新参数能指定每层每步中，最忙 EP rank 接收的 token→expert 分配数与各 rank 平均数之比。合成路由把流量向一个 rank 倾斜，默认 **1.0** 的均衡基线保留。作者在 **2×910C、Qwen3-30B-A3B BF16、EP2、eager** 的 256 输入/64 输出、并发 16 测试里，从 **1.0→2.0** 后所有专家分配去同一 rank；输出率 **135.29→134.66 tok/s**，而两轮 P95 的平均 TTFT 从 **462.43→551.00 ms（+19.2%）**。偏载计数另用短请求探针，未和计时同时开启。

**为什么值得看：** 用合成偏载可以固定拓扑和模型，只扫路由分配的峰均比。这个小规模结果说明验收不能只看输出率，应同时记录峰均比、局部专家时延和尾部 TTFT；它不能预测真实路由或更宽 EP 下的惩罚。

## 5. SGLang 视觉塔：合并等长视频段，避开逐块回读

**12 月 12 日 15:04，SGLang #57254 合入主线。** Qwen3-VL 系列视觉塔的 SDPA 路径复用 CPU 端已有的分段索引，避免每个视觉 block 重新拷回 GPU 端索引；等长片段只有在单段与合批都走满足条件的 Flash SDPA 时，才合成一次调用。贡献者报告一张 **RTX 5090** 上，Qwen3.5-35B-A3B 输入由 **251,680 个 patch** 构成的视频，视觉塔由 **1,796→1,580 ms（−12%）**，输出逐位相同，显存峰值不变。

**为什么值得看：** 媒体编码也可能被主机同步和过多小算子拖慢。这是固定 patch 布局的视觉塔耗时，不是视频端到端 TTFT；混合长短片段、非 Flash 后端或其他 GPU 路径需要另测。

## 6. Hermes Agent v1.0.3：Windows 更新先让后台网关退出

**12 月 13 日 04:35，Nous Research 发布稳定版 v1.0.3。** 官方称该版把自 v1.0.2 以来约 **372 个已合入 PR** 集成到桌面端、CLI、Docker 和 Hermes Cloud；完整筛选后的更新说明留待 v1.1.0。从 v1.0.3 起，Windows 应用内更新会先收尾后台网关，避免旧版升级时仍被运行中的网关阻塞。正式发布说明标注一个 Linux 桌面 E2E 测试失败后获豁免。

**为什么值得看：** 代理驻留后台时，安装包可更新不代表跑到一半的任务可恢复。需要它长期值守时，先用非关键任务验证更新前后的队列、连接与恢复行为，也不要把稳定标签理解成每条平台测试全绿。
