---
title: "AI 日报：NVIDIA 放出 SoloSpec 权重，昇腾把专家偏载变成可调参数"
date: 2026-12-13T05:37:00+08:00
summary: "Nemotron Lightning 用同一个模型起草和验证；Megatron 与 TorchTitan 更新预训练起点；另有 EP 偏载基准、视频视觉塔提速，以及 Hermes Agent 这次发布覆盖到哪里。"
last_modified_at: "2026-12-22"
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
---

本期覆盖北京时间 12 月 12 日 05:37 至 12 月 13 日 05:37，GitHub 时间均按北京时间换算。文中数字来自贡献者或厂商自己的测试。

## 1. NVIDIA 放出 Nemotron Lightning 的 SoloSpec 适配器和评分头

**模型卡写的发布日期是 12 月 12 日，配对文件的提交时间是北京时间 12 月 13 日 02:06。** 发布包 `litetree-v2` 包含一个 rank-512 LoRA 和与之配套的 LiteTree 评分头，目标模型是 Nemotron 3.5 Lightning 30B-A3B NVFP4。

机制很简洁：起草时打开 LoRA，一次并行预测多个被遮盖的位置；验证时关掉 LoRA，交回同一个冻结的目标模型，按因果顺序逐个核验。模型卡还列出了配套的目标模型与适配器版本，以及文件校验和。

**为什么值得看：** 能下载的是 **5,000 步**的适配器，论文里的主性能曲线用的是 **70,000 步**的检查点，所以论文里的加速比属于后者，下载包的实际收益要自己测。

NVIDIA 公布了一次 GB200 冒烟测试。短 Fibonacci 用例跑了四轮，共接受 **24/28** 个草稿 token，贪心和固定种子采样的输出都与自回归解码一致。另一个 48-token 用例在重复同一采样请求时，第三个 token 偶尔会变，关掉前缀缓存、预热之后依然如此。

验收时我会把三件事分开测：单个用例输出对齐、采样分布正确、同一种子逐 token 可复现。这次冒烟测试过了第一项，第三项暴露了问题。

## 2. Megatron-LM 补上原生预训练配方，实测规模比目标配置小得多

**12 月 12 日 08:06 至 18:58，Megatron-LM 主线先后合入 MiniMax-M3、Qwen3.8-Flash-Next 和 Inkling 2 Small 的文本预训练配方。** 配方从 Megatron Bridge 移植过来，现在可以直接在 Megatron-LM 里启动。

MiniMax-M3 的目标配置是 **256×H100，TP2/PP4/EP32**。而用来测 FP32 梯度归约开销的对照，只跑了 **32×H100、60 层里的 8 层、EP8**。在这个缩小模型上，主线 FP32 路径平均 **740.8 ms/步**，打上 Core 修复后的 BF16 路径 **713.3 ms/步**，相差约 **3.8%**。这是作者自己跑的两轮对照。

**为什么值得看：** 配方告诉你并行怎么切、优化器怎么配、权重怎么恢复；全规模的吞吐、显存和收敛要另外拿数据。Qwen3.8-Flash-Next 也是同样的情况：配置目标是 **32×GB200、BF16/Muon**，数值对齐却是在 **8×H100、48 层里的 4 层**上做的。排训练计划时，建议把配方参数、缩小模型实测和目标规模验证分三栏登记。

## 3. TorchTitan 加入 Inkling 2 Small 文本解码器，FlexAttention 把激活开销压下来

**12 月 12 日 16:25，TorchTitan #6494 合入主线。** 新路径用 FlexAttention 表达可学习的位置偏置，反向时重算偏置表。并行方面目前支持 FSDP 和 all-to-all EP，TP、CP、PP 还不支持。

作者给出的分项数据：GB200 上单层 BF16 Attention、8K token 的前向加反向，eager 为 **174–176 ms / 51 GiB**，Flex 为 **14.5–28 ms / 3.9–4.3 GiB**。这是单层 Attention 的分项数字，整模型吞吐要另测。

正确性方面有一个独立的 BF16 权重切片测试，只包含一层加上真实的嵌入层和输出头。和 HF 实现对照，logit 的相对 L2 差为 **0.42%**，测试的 **16/16** 个位置 top-1 一致。

**为什么值得看：** 快路径改变了中间结果的舍入顺序，top-1 一致只覆盖到前向输出，梯度和长程训练一致性还要单独验证。上线之前，我会在同一批数据上同时对照激活峰值、梯度偏差和整步耗时，单层收益和整步收益分开记。

## 4. 昇腾 EP 可控偏载：总吞吐几乎不动，P95 首字时延涨 19.2%

**12 月 12 日 23:14，vLLM Ascend #25777 合入主线。** 新参数可以指定一个比值：每层每步里，最忙的 EP rank 收到的 token→expert 分配数，除以各 rank 的平均分配数。合成路由会把流量往一个 rank 上倾斜；默认值 **1.0** 仍是均衡基线。

作者的测试环境是 **2×910C、Qwen3-30B-A3B BF16、EP2、eager**，256 输入 / 64 输出，并发 16。比值从 **1.0→2.0** 后，所有专家分配都落到同一个 rank 上。输出速率从 **135.29→134.66 tok/s**，基本持平；两轮 P95 TTFT 的均值却从 **462.43→551.00 ms（+19.2%）**。偏载计数用的是另一组短请求探针，和计时测试分开跑。

**为什么值得看：** 合成偏载的价值在于固定拓扑和模型，只扫路由分配的峰均比这一个变量。这组小规模结果说明，MoE 推理验收只看输出速率会漏掉问题，峰均比、局部专家时延和尾部 TTFT 要一起记。真实路由分布和更宽的 EP 下惩罚有多大，需要在自己的流量上重新扫。

## 5. SGLang 视觉塔：合并等长视频片段，去掉逐块回读

**12 月 12 日 15:04，SGLang #57254 合入主线。** 改动有两处。第一，Qwen3-VL 系列视觉塔的 SDPA 路径直接复用 CPU 端已有的分段索引，每个视觉 block 不再从 GPU 把索引拷回来。第二，等长片段会合成一次调用，前提是单段和合批两条路径都走到满足条件的 Flash SDPA。

贡献者在一张 **RTX 5090** 上测了 Qwen3.5-35B-A3B，输入是由 **251,680 个 patch** 组成的视频。视觉塔耗时从 **1,796→1,580 ms（−12%）**，输出逐位相同，显存峰值不变。

**为什么值得看：** 媒体编码同样会被主机同步和大量小算子拖慢，这个 PR 是个很好的例子。数字测的是固定 patch 布局下的视觉塔耗时，视频端到端 TTFT 要另算。长短片段混合、非 Flash 后端和其他 GPU 路径要另外测。

## 6. Hermes Agent v1.0.3：Windows 更新前先让后台网关退出

**12 月 13 日 04:35，Nous Research 发布稳定版 v1.0.3。** 官方说这一版把 v1.0.2 以来约 **372 个已合入的 PR** 集成进了桌面端、CLI、Docker 和 Hermes Cloud，完整整理的更新说明要等到 v1.1.0。从 v1.0.3 开始，Windows 应用内更新会先收尾后台网关，解决了旧版升级时被仍在运行的网关卡住的问题。发布说明也写明，有一个 Linux 桌面 E2E 测试失败，发布时做了豁免。

**为什么值得看：** 代理常驻后台时，安装包能更新成功，和跑到一半的任务能接着跑，是两回事。如果要让它长期值守，建议先拿非关键任务验证更新前后的队列、连接和恢复行为。稳定标签下也有例外：Linux 桌面就有一项测试是豁免后放行的。
