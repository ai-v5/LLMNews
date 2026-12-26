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
editorial_version: v2
last_modified_at: '2026-12-26'
---


资料核验窗口：北京时间 12 月 12 日 05:37 至 12 月 13 日 05:37。文中 GitHub 时间为北京时间；贡献者或厂商实测不等同于独立复现。

## 1. NVIDIA 放出 Nemotron Lightning 的 SoloSpec 适配器和评分头

**NVIDIA 模型卡标注 12 月 12 日发布，发布配对文件的提交为北京时间 12 月 13 日 02:06。** `litetree-v2` 含 rank-512 LoRA 和匹配的 LiteTree 评分头，面向 Nemotron 3.5 Lightning 30B-A3B NVFP4。机制很简洁：起草时打开 LoRA，一次并行预测多个被遮盖的位置；验证时关掉 LoRA，交回同一个冻结的目标模型，按因果顺序逐个核验。

**为什么值得看：** 发布的是 **5,000 步**适配器，论文主性能曲线对应 **70,000 步**，不能直接把后者的加速认给下载包。NVIDIA 披露的 GB200 冒烟测中，短 Fibonacci 用例四轮共接受 **24/28** 草稿 token，贪心和固定种子采样输出都与自回归对齐；另一个 48-token 用例重复同一采样请求时，第三个 token 偶尔变化，关闭前缀缓存、预热后仍出现。单例对齐、采样分布正确和同一种子逐 token 可复现是三项不同验收。

## 2. Megatron-LM 补上原生预训练配方，实测规模比目标配置小得多

**12 月 12 日 08:06 至 18:58，Megatron-LM 主线合入 MiniMax-M3、Qwen3.8-Flash-Next 及 Inkling 2 Small 的文本预训练配方。** 这些配方来自 Megatron Bridge，可在 Megatron-LM 内启动。MiniMax-M3 的目标配方为 **256×H100，TP2/PP4/EP32**；测算 FP32 梯度归约开销的实际对照只有 **32×H100、8/60 层、EP8**。该缩小模型中，主线 FP32 路径平均 **740.8 ms/步**，应用 Core 修复后的 BF16 路径 **713.3 ms/步**，差约 **3.8%**，属于作者报告的两轮对照。

**为什么值得看：** 配方说明如何摆并行、设置优化器和恢复权重，不能替代全规模的吞吐、显存或收敛证据。Qwen3.8-Flash-Next 的配置目标是 **32×GB200、BF16/Muon**，但数值对齐测的是 **8×H100、4/48 层**。排训练计划时，建议把配方参数、缩小模型实测和目标规模验证分三栏登记。

## 3. TorchTitan 加入 Inkling 2 Small 文本解码器，FlexAttention 把激活开销压下来

**12 月 12 日 16:25，TorchTitan #6494 合入主线。** 新路径以 FlexAttention 表达可学习的位置偏置，并在反向时重算偏置表；当前支持 FSDP 和 all-to-all EP，不支持 TP、CP、PP。作者报告：GB200 单层 BF16 Attention、8K token 的前后向，eager 为 **174–176 ms / 51 GiB**，Flex 为 **14.5–28 ms / 3.9–4.3 GiB**。这是单层分项，不是整模型吞吐。独立的 BF16 权重切片测试只含一层与真实嵌入/输出，和 HF 对照的 logit 相对 L2 差为 **0.42%**，测试的 **16/16** 个位置 top-1 相同。

**为什么值得看：** 快路径改了中间结果的舍入顺序，top-1 相同不能替代梯度和长程一致性。上线之前，我会在同一批数据上同时对照激活峰值、梯度偏差和整步耗时，单层收益和整步收益分开记。

## 4. 昇腾 EP 可控偏载：总吞吐几乎不动，P95 首字时延涨 19.2%

**12 月 12 日 23:14，vLLM Ascend #25777 合入主线。** 新参数可以指定一个比值：每层每步里，最忙的 EP rank 收到的 token→expert 分配数，除以各 rank 的平均分配数。合成路由会把流量往一个 rank 上倾斜；默认值 **1.0** 仍是均衡基线。

作者的测试环境是 **2×910C、Qwen3-30B-A3B BF16、EP2、eager**，256 输入 / 64 输出，并发 16。比值从 **1.0→2.0** 后，所有专家分配都落到同一个 rank 上。输出速率从 **135.29→134.66 tok/s**，基本持平；两轮 P95 TTFT 的均值却从 **462.43→551.00 ms（+19.2%）**。偏载计数用的是另一组短请求探针，和计时测试分开跑。

**为什么值得看：** 合成偏载的价值在于固定拓扑和模型，只扫路由分配的峰均比这一个变量。这个小规模结果说明验收不能只看输出率，应同时记录峰均比、局部专家时延和尾部 TTFT；它不能预测真实路由或更宽 EP 下的惩罚。

## 5. SGLang 视觉塔：合并等长视频片段，去掉逐块回读

**12 月 12 日 15:04，SGLang #57254 合入主线。** Qwen3-VL 系列视觉塔的 SDPA 路径复用 CPU 端已有的分段索引，避免每个视觉 block 重新拷回 GPU 端索引；等长片段只有在单段与合批都走满足条件的 Flash SDPA 时，才合成一次调用。贡献者报告一张 **RTX 5090** 上，Qwen3.5-35B-A3B 输入由 **251,680 个 patch** 构成的视频，视觉塔由 **1,796→1,580 ms（−12%）**，输出逐位相同，显存峰值不变。

**为什么值得看：** 媒体编码也可能被主机同步和过多小算子拖慢。这是固定 patch 布局的视觉塔耗时，不是视频端到端 TTFT；混合长短片段、非 Flash 后端或其他 GPU 路径需要另测。

## 6. Hermes Agent v1.0.3：Windows 更新前先让后台网关退出

**12 月 13 日 04:35，Nous Research 发布稳定版 v1.0.3。** 官方说这一版把 v1.0.2 以来约 **372 个已合入的 PR** 集成进了桌面端、CLI、Docker 和 Hermes Cloud，完整整理的更新说明要等到 v1.1.0。从 v1.0.3 开始，Windows 应用内更新会先收尾后台网关，解决了旧版升级时被仍在运行的网关卡住的问题。发布说明也写明，有一个 Linux 桌面 E2E 测试失败，发布时做了豁免。

**为什么值得看：** 代理常驻后台时，安装包能更新成功，和跑到一半的任务能接着跑，是两回事。如果要让它长期值守，建议先拿非关键任务验证更新前后的队列、连接和恢复行为。稳定标签下也有例外：Linux 桌面就有一项测试是豁免后放行的。
