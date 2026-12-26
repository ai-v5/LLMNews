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
editorial_version: v2
last_modified_at: '2026-12-26'
---

这一轮更新让办公 Agent 的训练更贴近实际任务，也暴露出推理服务中的重复计算和跨步等待。本期梳理过去 24 小时公开的模型更新与开源合入。所列原始资料提供了全部测试数字，本站未做独立测试；合入时间均为北京时间，信息截止：北京时间 2026 年 12 月 25 日 05:36。

## 1. Hy4.1 Flash 把办公实操纳入后训练

混元这次调整的重点落在 WorkBuddy 的实际任务执行环境。腾讯于 12 月 24 日发布 Hy4.1 Flash 和 INT4 权重，自报 OSWorld 2.1 成功率 74.9%，较上一代高 6.8 个百分点，价格仍维持原档；各厂商 OSWorld 的测试环境不同，须统一条件才适合比较。

模型卡列出约 220B 总参和 12B 激活：155.5B 主干、63.5B Engram、0.43B 视觉编码器及 0.85B DFly2.1 草稿模块。文本每 token 激活约 11.3B，上下文 1,048,576 token，沿用 42 层主干与 LatentMoE，每个 token 从 512 个路由专家中选 16 个，并使用一个共享专家。

DFly2.1 草稿每层注意力最多约 2K 个键，与主模型共享 KV 及稀疏索引。同日 23:29，vLLM Ascend 合入 950DT 配方：单机 W4A8 DP8，或 W4A4 Prefill DP4 + W4A8 Decode DP8 分离；还提供采用 32 GiB DRAM 缓存池的配方。三个预设都标注 1M 上下文上限，作者尚未在 NPU 上跑实际服务或测性能，只生成并校验了配置。部署 INT4 权重时仍要检查哪些张量实际为 4 bit，把 Engram、量化元数据和运行态显存计入容量，并遵守腾讯 Hy 专用许可。

来源：[腾讯模型卡](https://huggingface.co/tencent/Hy4.1-flash)、[官方仓库 12 月 24 日版本](https://github.com/Tencent-Hunyuan/Hy4.1-flash/blob/189a3d0caeb93841d0886973ec85d5ef7faedb46/README.md)、[vLLM Ascend #28294](https://github.com/vllm-project/vllm-ascend/pull/28294)。

## 2. 芯片出口法案也把远程算力列入监管

美国国会 12 月 21 日审议通过 S.6088《2026 年出口管制现代化法案》，路透社于 12 月 24 日 17:56 UTC 报道特朗普表示将签署；截至本刊截止时间尚无官方确认其签署生效的消息。中国外交部同日表示反对，并称若法案落地将反制。

国会正式文本拟对覆盖芯片的部分交易要求许可和国会事先通报、收紧受限制芯片审批，并要求生效后 60 天内出台一定规模的远程算力访问许可规定，涵盖网络及云端访问。算力建设和服务商得盯住正式签署、实施细则、适用范围和云服务合规，现有订单是否取消、具体型号或账户如何处理仍取决于实施结果，单卡采购价格只是其中一环。

来源：[美国国会正式文本（12 月 21 日）](https://www.govinfo.gov/content/pkg/CREC-2026-12-21/html/CREC-2026-12-21-pt1-PgH8119.htm)、[路透社 12 月 24 日报道](https://www.reuters.com/world/trump-sign-chip-export-controls-into-law-soon-nbc-news-reports-2026-12-24/)、[中国外交部 12 月 24 日记者会](https://www.mfa.gov.cn/wjdt_674879/fyrbt_674889/202612/t20261224_12085866.shtml)。

## 3. Clover 让同一模型兼顾起草和验证

非因果预览路径并行起草一组词元，因果路径再逐段验证，Clover-35B-A3B-Preview 最后只提交接受的前缀，并推进 KV 和循环状态。SGLang 于 12 月 24 日 21:00 合入原生服务能力，草稿计算仍有成本，每次实际接受的长度也可能短于完整块。

作者报告 H200、MATH500、单次评测、思考开启、温度 0、默认 threshold 模式、块宽 16：

| 配置 | 正确数 | 聚合输出速率 | 每请求输出速率 |
| --- | ---: | ---: | ---: |
| 1 张 H200，单并发 | 483/500 | 450.59 tok/s | 453.59 tok/s |
| 4 张 H200，DP4、每 rank 并发 8 | 476/500 | 4,268.73 tok/s | 192.13 tok/s |

threshold 允许接受验证 argmax 以外的候选，exact 按带惩罚的贪心 argmax 判断，遇到首个不符即停。实验缺少 exact 与原始逐词元解码的同条件对照，硬件数、并发也都改变了；无损、加速倍数和单卡提速尚待同条件测量。固定验证语义、质量、请求数及输出长度后，再分别看接受长度和逐词元时间。

来源：[SGLang #46927](https://github.com/sgl-project/sglang/pull/46927)。

## 4. verl + VeOmni 将 40 层 DeepSeek-V4.1 多模态 SFT 接进训练流程

verl 在 12 月 24 日 20:46 合入 DeepSeek-V4.1 多模态处理、DSA 上下文并行、Engram 独立嵌入并行及按算子类别选择 QAT 的接口。两组作者自报的验证规模不同：

- 64 张 Ascend 950DT、40 层、EP16/CP2/EMB64，CPU offload 优化器，完成 BF16 多模态 SFT 50 步；训练损失按 epoch 均值 1.9254 降至 0.4116，最佳验证损失 1.7226，HBM 分配约 76.75 GiB。
- 同样 64 张卡，缩减为 4 层开展 QAT：Dense/MLP 采用 FP8 量化设置，路由 MoE FP4，块宽 32；运行 5 步，峰值 HBM 15.93 GiB。

前者跑通完整模型的端到端训练，后者验证量化感知训练接线；全量 40 层 FP4 训练、百步后的泛化能力、全模型 MFU 和长期 RL 仍缺数据。下一轮应测完整模型的梯度/精度一致性及固定负载训练吞吐。

来源：[verl #9450](https://github.com/verl-project/verl/pull/9450)。

## 5. AMD MI308X：DeepSeek-V4-Flash 冻结低精度权重后零失配

verl 于 12 月 24 日 11:40 合入 RL-Kernel 的 ROCm 配方文档，覆盖原版 43 层 DeepSeek-V4-Flash；AMD 此前已有报告，这次新增的是配方正式进主线。16 张 MI308X 上，三种 Actor TP/PP/EP 和 Rollout TP 配置分别执行三个 GRPO 更新，每种比较 535,891 个响应 token，训练与生成的 FP32 log-prob 差异计数为零。另一次 28 步运行亦如此，比较 6,146,619 个响应 token；8 步预热后平均 step 4,564.9 秒，自报 rollout 吞吐 86.8 response tok/s，权重更新平均 56.5 秒。

这里冻结了量化 FP8/FP4 基础张量，只同步 834 个 BF16/FP32 张量，因此结论限定在这一精度路径，尚未验证新版 V4.1 全参低精度训练。86.8 属于 RL 场景，反传、同步和吞吐计时边界与在线推理服务的 tok/s 不同，正确性和速度要分别比较。

来源：[verl #9461](https://github.com/verl-project/verl/pull/9461)。

## 6. P/D 分离把发送就绪绑到前向完成

流水并行或异步调度下，Prefill 最后一块写完 KV，发送资格仍可能因跨步调度而滞后。12 月 24 日 22:44，vLLM 合入了适用于部分 Mooncake 和 NIXL Push P/D 请求的 Forward-Anchored Ready，把可发送状态绑定到最后一次前向执行完成的 CUDA 事件，等正式提交后再确认发送完成和释放资源。

作者用同节点 A-B-B-A 对照，在 16 张 H200、FP8 GLM-5.3、400Gb/s RoCEv2、16K 提示、0.85 QPS 开环下，P50 交接间隙从 664.4 ms 降到 45.7 ms，端到端 P50 TTFT 从 3,149.1 ms 降至 2,609.6 ms（−17.1%）。提前发送仅覆盖符合条件的一次生成 token 的纯 Prefill 请求，任意请求的收益尚待验证；并发 8 饱和时 P50 TTFT 从 5,837.2 ms 变为 5,867.6 ms，可见消掉空等也未必提高瓶颈吞吐。

来源：[vLLM #69857](https://github.com/vllm-project/vllm/pull/69857)。

## 7. FP4 KV 优化只把实读行解成 BF16

旧 Triton 路径在每次 decode/extend 前反量化整座 KV pool，即使注意力只读几千 token。12 月 24 日 23:45，SGLang 合入非 MLA 的 block-16 MX FP4 KV 优化，decode 随读取解码、extend 先 gather 所需行再反量化；矩阵计算仍可保持 BF16，收益来自缓存处理路径，尚无需原生 FP4 attention 矩阵乘。

H200、GQA 40Q/8KV/128、预分配 184.5 万 token 的 pool、4K 序列、batch 1 的局部测试里，作者的 FP4 路径从 21.60 ms 降至 0.078 ms，即 277 倍。对照的整池反量化效率极差，独立 BF16 attention 本身只有 0.066 ms；最佳 BF16 路径显然不该按这份整池开销算。另一项同模型 Qwen3-0.6B、高缓存命中、page size 1、并发 1 的服务测试中，TPOT 从 458.4 ms 降至 3.48 ms。两项改进主要省去全池读写，实测范围未涵盖 MLA、DCP、其他 KV 格式及大模型吞吐。

来源：[SGLang #60612](https://github.com/sgl-project/sglang/pull/60612)。

## 系统收益要落实到正确任务

低精度和稀疏结构有没有提速，要拆开算。混元 Engram 占大量静态容量，Clover 起草仍需验证，旧 FP4 KV 路径甚至处理闲置缓存；把**模型精度、真正处理的字节数、调度等待、训练/生成一致性和每个正确任务的时间**放进同一张账本，才能看清系统收益。
