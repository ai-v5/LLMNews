---
title: "AI 日报｜混元 Hy4.1 Flash 开放权重，Clover 用同一个模型起草和验证"
date: 2026-12-25T05:36:00+08:00
summary: "混元更新 220B-A12B 模型；美国芯片出口法案有新表态；Clover 原生推测解码、昇腾 SFT、AMD GRPO 及推理系统有新合入。"
section: daily
label: "AI 动态"
tags: [混元, 推测解码, 强化学习, 低精度, 推理系统]
demo: false
sources:
  - title: "混元 Hy4.1 Flash 官方模型卡"
    url: "https://huggingface.co/tencent/Hy4.1-flash"
  - title: "腾讯官方仓库（12 月 24 日版本）"
    url: "https://github.com/Tencent-Hunyuan/Hy4.1-flash/blob/189a3d0caeb93841d0886973ec85d5ef7faedb46/README.md"
  - title: "vLLM Ascend #28294：950DT 配方"
    url: "https://github.com/vllm-project/vllm-ascend/pull/28294"
  - title: "美国国会 S.6088 正式文本"
    url: "https://www.govinfo.gov/content/pkg/CREC-2026-12-21/html/CREC-2026-12-21-pt1-PgH8119.htm"
  - title: "路透社：特朗普称将签署"
    url: "https://www.reuters.com/world/trump-sign-chip-export-controls-into-law-soon-nbc-news-reports-2026-12-24/"
  - title: "中国外交部 12 月 24 日记者会"
    url: "https://www.mfa.gov.cn/wjdt_674879/fyrbt_674889/202612/t20261224_12085866.shtml"
  - title: "SGLang #46927：Clover"
    url: "https://github.com/sgl-project/sglang/pull/46927"
  - title: "verl #9450：VeOmni 训练"
    url: "https://github.com/verl-project/verl/pull/9450"
  - title: "verl #9461：AMD GRPO"
    url: "https://github.com/verl-project/verl/pull/9461"
  - title: "vLLM #69857：P/D 交接"
    url: "https://github.com/vllm-project/vllm/pull/69857"
  - title: "SGLang #60612：FP4 KV"
    url: "https://github.com/sgl-project/sglang/pull/60612"
layout: post
lang: zh-CN
version_of: /2026/12/25/ai-daily-hy41-clover-fp4/
permalink: /2026/12/25/ai-daily-hy41-clover-fp4/v1/
alternate: /en/2026/12/25/ai-daily-hy41-clover-fp4/v1/
---

**信息截止：北京时间 2026 年 12 月 25 日 05:36。** 本期重点为过去 24 小时公开的模型更新与开源合入。以下测试数字均来自所列原始资料，未由本站独立复测。合入时间均为北京时间。

## 1. 混元 Hy4.1 Flash：模型的参数没变大，后训练开始对准真实办公任务

腾讯于 12 月 24 日发布 Hy4.1 Flash 和 INT4 权重。模型卡给出约 220B 总参、12B 激活，细分为 155.5B 主干、63.5B Engram、0.43B 视觉编码器和 0.85B DFly2.1 草稿模块；文本每 token 激活约 11.3B，1,048,576 token 上下文。沿用 42 层主干与 LatentMoE：每个 token 选 512 个路由专家中的 16 个，再加一个共享专家。

这次最值得看的不是容量，而是后训练引入 WorkBuddy 的实际任务执行环境。腾讯自报 OSWorld 2.1 成功率 74.9%，比上一代增加 6.8 个百分点，模型价格也维持原档。不能直接同其他厂商不同环境的 OSWorld 成绩横比。

服务端的 DFly2.1 与主模型复用 KV 和稀疏索引（每层草稿注意力最多约 2K 个键）。vLLM Ascend 同日 23:29 合入 950DT 配方：单机 W4A8 DP8，或 W4A4 Prefill DP4 + W4A8 Decode DP8 分离；另一配方可用 32 GiB DRAM 缓存池。三个预设均标注 1M 上下文上限，但作者只做了配置生成和校验，没有 NPU 实际运行或性能测试。下载 INT4 权重也不等于所有张量均为 4 bit，容量需核对 Engram、量化元数据和运行态显存，并遵守腾讯 Hy 专用许可。

来源：[腾讯模型卡](https://huggingface.co/tencent/Hy4.1-flash)、[官方仓库 12 月 24 日版本](https://github.com/Tencent-Hunyuan/Hy4.1-flash/blob/189a3d0caeb93841d0886973ec85d5ef7faedb46/README.md)、[vLLM Ascend #28294](https://github.com/vllm-project/vllm-ascend/pull/28294)。

## 2. 美国芯片出口法案：总统转向支持签署，仍须区分表态与生效

美国国会 12 月 21 日审议通过 S.6088《2026 年出口管制现代化法案》。12 月 24 日 17:56 UTC，路透社报道特朗普表示将签署该法案；截至本刊截止时间，尚未取得已经签署生效的官方确认。中国外交部同日公开回应，反对相关法案，并表示若落地将反制。

国会正式文本不止涉及实体芯片：拟对覆盖芯片的部分交易要求许可证和国会事先通报，对受限制芯片设置更严格的审批规则；另要求若生效，60 天内出台一定规模远程算力访问的许可规定，包括网络与云端访问。因此，对算力建设和服务商来说，后续需要关注的不是单张卡的采购价格，而是最终签署、正式实施细则、适用范围及云服务合规要求。现阶段不能把总统表态解读为所有现有订单立即取消，也不能推定具体型号或账户的处理结果。

来源：[美国国会正式文本（12 月 21 日）](https://www.govinfo.gov/content/pkg/CREC-2026-12-21/html/CREC-2026-12-21-pt1-PgH8119.htm)、[路透社 12 月 24 日报道](https://www.reuters.com/world/trump-sign-chip-export-controls-into-law-soon-nbc-news-reports-2026-12-24/)、[中国外交部 12 月 24 日记者会](https://www.mfa.gov.cn/wjdt_674879/fyrbt_674889/202612/t20261224_12085866.shtml)。

## 3. Clover：不再单独加载草稿模型，但仍要区分验证规则

12 月 24 日 21:00，SGLang 合入 Clover-35B-A3B-Preview 原生服务能力。一个模型的非因果预览路径并行起草一组词元，因果路径再验证，最后提交接受的前缀并推进 KV 与循环状态。不等于草稿计算免费，也不等于每次验证完完整块。

作者报告 H200、MATH500、单次评测、思考开启、温度 0、默认 threshold 模式、块宽 16：

| 配置 | 正确数 | 聚合输出速率 | 每请求输出速率 |
| --- | ---: | ---: | ---: |
| 1 张 H200，单并发 | 483/500 | 450.59 tok/s | 453.59 tok/s |
| 4 张 H200，DP4、每 rank 并发 8 | 476/500 | 4,268.73 tok/s | 192.13 tok/s |

threshold 可接受不是验证 argmax 的候选，exact 则按带惩罚的贪心 argmax 判断，首个不符就停止。上述实验没有 exact 与原始逐词元解码的同条件对照，不能用来证明无损或加速倍数。硬件数、并发都变了，也不能把总吞吐增长当成单卡提速。工程评估要固定验证语义、质量、请求数与输出长度，分别比较实际接受长度和逐词元时间。

来源：[SGLang #46927](https://github.com/sgl-project/sglang/pull/46927)。

## 4. verl + VeOmni：DeepSeek-V4.1 多模态 SFT 跑通完整 40 层

12 月 24 日 20:46，verl 合入 DeepSeek-V4.1 多模态处理、DSA 上下文并行、Engram 独立嵌入并行，以及按算子类别选择 QAT 的接口。作者公开了两组不同规模验证：

- 64 张 Ascend 950DT、40 层、EP16/CP2/EMB64，CPU offload 优化器，进行 BF16 多模态 SFT 共 50 步；训练损失按 epoch 均值 1.9254 降至 0.4116，最佳验证损失 1.7226，报告 HBM 分配约 76.75 GiB。
- 同样 64 张卡，缩减为 4 层开展 QAT：Dense/MLP 使用 FP8 量化设置，路由 MoE FP4，块宽 32；运行 5 步，峰值 HBM 15.93 GiB。

第一组说明完整模型训练路径已有端到端证据，第二组说明低精度感知训练接线可运行。二者不能拼在一起称全量 40 层 FP4 训练已验证，更没有百步后的泛化能力、全模型 MFU 或长期 RL 数据。下一步应测完整模型的梯度/精度一致性和固定负载训练吞吐。

来源：[verl #9450](https://github.com/verl-project/verl/pull/9450)。

## 5. AMD MI308X：DeepSeek-V4-Flash 的训练和生成概率一致性有新证据

12 月 24 日 11:40，verl 合入 RL-Kernel 的 ROCm 配方文档，覆盖原版 43 层 DeepSeek-V4-Flash。16 张 MI308X 上，三种 Actor TP/PP/EP 和 Rollout TP 配置分别执行三个 GRPO 更新，每种比较 535,891 个响应 token，训练与生成的 FP32 log-prob 差异计数为零。另一次 28 步运行中，作者报告 6,146,619 个响应 token 比较仍为零失配；8 步预热之后，平均 step 4,564.9 秒，报告 rollout 吞吐 86.8 response tok/s，权重更新平均 56.5 秒。

重点是把正确性与速度分开：此处量化的 FP8/FP4 基础张量冻结，同步的是 834 个 BF16/FP32 张量，不是新版 V4.1 全参低精度训练，也不是所有精度路径通用的零失配结论。此前已有一份针对 AMD 的报告，今天的事件是文档与配方正式合入主线。86.8 也不能直接与在线推理服务的 tok/s 对比，因为 RL 中还有反传、同步及不同的吞吐计时口径。

来源：[verl #9461](https://github.com/verl-project/verl/pull/9461)。

## 6. P/D 分离：KV 已算好，何必再等一个 Prefill 步

12 月 24 日 22:44，vLLM 合入 Forward-Anchored Ready，适用于 Mooncake 和 NIXL Push 的部分 P/D 请求。过去流水并行或者异步调度下，Prefill 的最后一个块已经生成 KV，发送条件却可能因跨步调度而延迟。新逻辑把可发送状态绑定到最后一次前向执行完成的 CUDA 事件，并等正式提交后再确认发送完成和释放资源。

作者采用同节点 A-B-B-A 对照，在 16 张 H200、FP8 GLM-5.3、400Gb/s RoCEv2、16K 提示、0.85 QPS 开环下，P50 交接间隙从 664.4 ms 降到 45.7 ms，端到端 P50 TTFT 从 3,149.1 ms 降至 2,609.6 ms（−17.1%）。但并发 8 的饱和场景，P50 TTFT 从 5,837.2 ms 变为 5,867.6 ms，并未变快。说明先消掉无效等待，不代表瓶颈吞吐随之提高。此次提前发送只覆盖符合条件的一次生成 token 的纯 Prefill 请求；没有证明任意请求都可获得收益。

来源：[vLLM #69857](https://github.com/vllm-project/vllm/pull/69857)。

## 7. FP4 KV：不要每次解码都把整块显存解成 BF16

12 月 24 日 23:45，SGLang 合入非 MLA 的 block-16 MX FP4 KV 优化。旧 Triton 路径在每次 decode/extend 前对整座 KV pool 做反量化，哪怕真正读取的只有几千 token。新 decode 路径随读取解码，只处理实际索引的行；extend 则先 gather 需要的行再反量化。矩阵计算仍可使用 BF16，而不是所谓原生 FP4 attention 矩阵乘。

作者在 H200、GQA 40Q/8KV/128、预分配 184.5 万 token 的 pool、4K 序列、batch 1 的局部测试中，FP4 路径从 21.60 ms 降至 0.078 ms，即 277 倍；但独立 BF16 attention 本身只有 0.066 ms。对照是极差的整池反量化路径，并非最优 BF16 路径。另一项同模型 Qwen3-0.6B、高缓存命中、page size 1、并发 1 的服务测试中，TPOT 从 458.4 ms 降至 3.48 ms。这个数量级主要是移除了不应发生的全池读写。MLA 与 DCP、其他 KV 格式或大模型吞吐不在该实测结论之内。

来源：[SGLang #60612](https://github.com/sgl-project/sglang/pull/60612)。

## 今天值得记住的一点

低精度和稀疏结构并不自动意味着高速。混元的 Engram 占用大量静态容量，Clover 多词元起草仍需验证，FP4 KV 的旧实现甚至把大量空闲缓存也搬进计算。把 **模型精度、真正处理的字节数、调度等待、训练/生成一致性和每个正确任务的时间** 一起列在账本里，才更接近系统真实收益。
