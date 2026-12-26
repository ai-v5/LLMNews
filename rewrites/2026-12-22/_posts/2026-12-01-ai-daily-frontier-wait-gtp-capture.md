---
layout: post
title: "AI 日报：Anthropic 给递归自改设 14 天等待期，Megatron 首次建图缩至 8.99 秒"
date: 2026-12-01T05:31:00+08:00
last_modified_at: "2026-12-22"
summary: "Anthropic 试行 14 天等待期，限制新模型立即参与下一代能力研发；Megatron 在 8 张 GB300 上把 GTP 首次建图从 86.86 秒压到 8.99 秒。其余三条涉及昇腾稀疏 KV 地址预计算、RL 草稿权重独立刷新和 TransferQueue 清理路径。"
section: daily
label: "AI 系统日报"
tags: [训练, Megatron, 推理, 昇腾, Agentic RL]
demo: false
sources:
  - title: "Dario Amodei：We Must Pace the Frontier, Part 2"
    url: "https://darioamodei.com/post/we-must-pace-the-frontier-part-2"
  - title: "Megatron-LM #9746：GTP 全迭代捕获"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/9746"
  - title: "vLLM-Ascend #22467：A5 稀疏 KV 地址预计算"
    url: "https://github.com/vllm-project/vllm-ascend/pull/22467"
  - title: "SGLang #52774：RoPE 维度为零的紧凑 KV"
    url: "https://github.com/sgl-project/sglang/pull/52774"
  - title: "vLLM-Ascend #20205：HCCL 草稿权重刷新"
    url: "https://github.com/vllm-project/vllm-ascend/pull/20205"
  - title: "vLLM-Ascend #23831：DeepSeek 草稿测试暂时跳过"
    url: "https://github.com/vllm-project/vllm-ascend/pull/23831"
  - title: "TransferQueue #243：未就绪字段清理"
    url: "https://github.com/Ascend/TransferQueue/pull/243"
---

今天的五条更新里有两笔时间账要分开算：一是模型训完后要等待多久才投入下一代能力研发，二是 CUDA Graph 建图花掉的几十秒能摊到多少训练步上。前者是 Anthropic 的政策试点，后者是 Megatron-LM 的图捕获改动。其余三条分别落在昇腾稀疏 KV 寻址、RL 草稿权重更新和异步样本清理。

收录窗口为北京时间 11 月 30 日 05:31 至 12 月 1 日 05:31；开源节点均按 PR 合入时间计，性能数字取自各 PR 提交者的实验记录。

## 1. Anthropic 给新模型设 14 天内部等待期

11 月 30 日，[Dario Amodei 发文](https://darioamodei.com/post/we-must-pace-the-frontier-part-2)宣布了两项独立决定，[路透社当日报道](https://www.reuters.com/business/anthropic-adopt-waiting-period-before-using-frontier-ai-improve-future-ai-models-2026-11-30/)确认文章已公开。第一项是试行机制：每个推进能力前沿的模型训练完成后，14 天内不得用于提升未来模型能力的研究；确认适合内部使用后，安全与对齐工作可以先用。第二项是排期调整：为了提高权重安全和对齐标准，下一代模型的预训练启动时间从原计划的 11 月推迟到 1 月，延期至少六周。

这两项决定相互独立。14 天是 Anthropic 的内部实验性等待期，管的是模型何时能参与下一代能力研发，与对外发布日期、拟议法规是否生效无关。以前安全门槛主要放在发布前评测；现在能力准入已经写进训练路线图，成为显式约束。

## 2. Megatron：节点数 89,775 不变，首次建图 86.86→8.99 秒

11 月 30 日 10:59，[Megatron-LM #9746](https://github.com/NVIDIA/Megatron-LM/pull/9746) 合入。改动只落在全迭代 CUDA Graph 捕获路径：它把 GTP 的权重 all-gather 和普通梯度 reduce-scatter 直接提交到 GTP 流，继续用事件保证完成依赖，同时记录临时梯度输入的流使用以保护其生命周期。Eager 执行、部分捕获和特殊的延迟 FP32 求和分支仍走原路径。

PR 提供了一对代理实验数据，跑在 8 张 GB300、GA64 配置和含 #9237 的早期实验源码上。rank 4 的图节点数维持 89,775 个不变，依赖边却从 2,688 万条降到 11.35 万条——图本身没变小，大幅简化的是依赖关系。结果图实例化从 66.20 秒掉到 0.214 秒，首次建图总耗时从 86.86 秒缩到 8.99 秒（9.66 倍）。另一轮单次稳态试跑为 1,280.32→1,280.12 TFLOP/s/GPU，基本持平。

9.66 倍对应的是冷启动建图耗时，不是整次训练提速。核算训练周期时，我会把建图时间和图复用步数单独列账。生产尺寸 GBS15360 的建图耗时仍待实测。

## 3. 昇腾稀疏注意力：Top-k 不变，先把 KV 地址算完

11 月 30 日 13:34，[vLLM-Ascend #22467](https://github.com/vllm-project/vllm-ascend/pull/22467) 合入。在 A5 适用的 528 字节 FP8 NoPE KV 路径上，它把寻址和读取拆成了独立阶段：逻辑 token 索引 → 页表与页内偏移 → 64 位地址表 → 稀疏读取。Top-k 结果不变，省掉的是 gather 里反复解析地址的开销。代价很明确：32 行 × 2,048 项的地址表要单独占掉 512 KiB 临时空间。

收益明显偏向多行批处理。在早期构建的 A5 单算子测试里，32 行延迟降约 22%，单行只有 0.01%–1.05%。到了 8 卡合设的 GLM-5.3-Flash W4A4、FP8 KV、MTP5 合成服务测试，批次输出吞吐从 296.84 升到 314.43 tok/s；四次测试的前缀命中率相同，TTFT 则波动不一，落地前建议把首 token 延迟一并测清楚。面向上游的最终算子另做了正确性回归。

同日 14:53，[SGLang #52774](https://github.com/sgl-project/sglang/pull/52774) 合入，补的是同类紧凑 KV（RoPE 维度为零）的读取支持。这条 PR 聚焦在读取能力上；它有没有采用同样的预计算寻址优化，目前缺少信息，也缺乏可直接对比的服务吞吐数据。

## 4. RL 草稿模型支持独立刷新，验收点要放在目标纠错前

11 月 30 日 09:18，[vLLM-Ascend #20205](https://github.com/vllm-project/vllm-ascend/pull/20205) 开通了独立的 HCCL 草稿权重更新会话，约束是必须和目标模型的更新会话串行，不能重叠。早期测试版本按草稿 D1 → 目标 T1 → 草稿 D2 交替刷新，对照各自冷加载的结果，直接核查目标模型验收之前的草稿候选。这个验收位置选得对：如果只盯最终输出，目标模型纠错后就很难发现草稿还在跑旧权重。

几个小时后的 14:47，[#23831](https://github.com/vllm-project/vllm-ascend/pull/23831) 因合入后 CI 失败，暂时跳过了 DeepSeek MTP/DSpark 这组测试，生产代码保留。跟进这条线时，建议把当前 CI 覆盖状态和历史实机验证分开记录；这两笔 PR 都没附带 rollout 吞吐或接受长度数据。

## 5. TransferQueue：读视图和删除清单要拆开

11 月 30 日 10:34，[TransferQueue #243](https://github.com/Ascend/TransferQueue/pull/243) 合入。Python 和 Rust 两侧控制器在进入清理状态时，现在会返回每个分区的完整删除元数据——已经写入存储、尚未对读者标记就绪的字段也一并带上。客户端按“先删真实载荷，再释放索引”的顺序执行；控制器确认是纯标签行时，才跳过存储删除。作者报告 24 个真实 Mooncake TCP 清理案例全部通过。

这是异步 rollout 里很容易踩的边界 bug。读路径只放行可用字段完全合理，但如果清理路径沿用同一套读视图，部分写入的轨迹就会留下孤儿载荷。这笔修复针对的是清理正确性，PR 里没有附上写入带宽或训练吞吐数据。
