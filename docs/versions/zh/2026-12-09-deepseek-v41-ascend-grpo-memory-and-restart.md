---
title: "64 张昇腾卡怎么跑 DeepSeek-V4.1-Flash：显存省在哪，为什么还不能续跑"
date: 2026-12-09T05:36:00+08:00
summary: "拆开 100 步共置 GRPO：文档打包、模型内 CP4、词表分块和 Adam 状态交换，各省了什么，又把成本搬到了哪里。"
section: explainer
label: "训练系统"
tags: [DeepSeek, 昇腾, GRPO, 强化学习]
demo: false
sources:
  - title: "verl PR #9104：公开验证"
    url: "https://github.com/verl-project/verl/pull/9104"
  - title: "固定版本：作业脚本"
    url: "https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/examples/ascend_extras/grpo_trainer/run_deepseek_v4_1_flash_fsdp_turbo.sh"
  - title: "固定版本：训练引擎"
    url: "https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/verl/workers/engine/fsdp/fsdp_turbo_dsv41_impl.py"
  - title: "固定版本：优化器"
    url: "https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/verl/workers/engine/fsdp/utils/dsv41_swap_optim.py"
layout: post
lang: zh-CN
version_of: /2026/12/09/deepseek-v41-ascend-grpo-memory-and-restart/
permalink: /2026/12/09/deepseek-v41-ascend-grpo-memory-and-restart/v1/
alternate: /en/2026/12/09/deepseek-v41-ascend-grpo-memory-and-restart/v1/
---

公开资料核对截至北京时间 2026 年 12 月 9 日 05:36。代码解读固定到 verl PR #9104 的 `b971505a` 版本；PR 尚未合并。作者报告的硬件运行并非对该版本的独立复测。

**这次最值得看的是一套 64 卡共置配方怎样省出显存，以及它在哪一步不能接着跑。** verl 的公开提案把 DeepSeek-V4.1-Flash 的训练和生成放在同一批昇腾芯片上。作者报告了 100 步 GRPO；公开代码则明确禁用了这条配方的训练检查点。把它理解为一个带具体配置的短跑，比把它理解为一套可长期运营的训练方案更准确。

## 一、64 卡为什么同时出现两组 64 rank？

| 看什么 | 公开 PR 或脚本显示什么 | 不能据此得出什么 |
| --- | --- | --- |
| 物理部署 | 4 台 × 16 颗昇腾芯片，共 64 颗；训练和 rollout 共置 | 两组 64 rank 不是两套物理集群，也不能当成 128 卡算卡时 |
| 训练进程 | 启动脚本默认 FSDP 64、TP 1、EP 64，另外配置 KV-AllGather CP4 | 这些数字不应相乘成设备总数；公开脚本不等于实际物理通信拓扑 |
| 生成进程 | vLLM 默认 TP 8 × DP 8、EP 64，参与生成的也是这批芯片 | 不能把这组数字套成训练侧的并行配置 |
| 作业负载 | 作者报告 DAPO-Math-17K、训练批量 64、回复上限 6,144 token、跑完 100 步。脚本默认提示上限 2,048、每个提示采样 8 次 | 6,144 是回复预算，不是实测最长回复或模型最大上下文。不能按上限相乘当作实际训练 token 数 |
| 验证范围 | 作者称步时和损失与自己的内部参考一致 | 无公开绝对步时、完整曲线、卡时和峰值显存，不能算 MFU，也不能和别的框架排速度名次 |

这里的“共置”是两种任务共用一池硬件；不是说训练和生成能一直分别占满这 64 颗芯片。衡量收益时，要看采样、参考模型算 log-prob、actor 更新和权重刷新各花了多少时间，哪些重叠，哪些卡在等待。即便只观察每步，也应同时报告生成的 token 和真正参与损失计算的 token。

证据：[PR 验证说明](https://github.com/verl-project/verl/pull/9104) · [固定版本启动脚本](https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/examples/ascend_extras/grpo_trainer/run_deepseek_v4_1_flash_fsdp_turbo.sh)。

## 二、从一组 token 到 loss，中间省了什么？

![训练数据流：文档打包、CP4、分块 log-prob 和训练更新；Adam 状态在主机流转。]({{ '/assets/2026-12-09-dsv41-grpo-flow.svg' | relative_url }})

**第一处：按文档边界打包。** TND 在这里可以先理解成「把有效 token 排成一条长带，再记住每篇文档的边界」。模型有自己的压缩粒度，每篇先补齐到它要求的倍数，不是全部补到同一个最大长度。举例，长度 5 和 9，假设按 4 对齐，变成 8 和 12，合起来 20 个位置；如果每篇都补到对齐后的最长 12，则要 24 个位置。代码按原始边界去掉两个文档各自的补齐尾巴，再交给 loss。这个例子只演示数据布局，不代表真正使用的压缩倍数或节省比例。

**第二处：模型内做 CP4。** verl 交给模型的是带边界信息的 packed stream，FSDP-Turbo 的模型运行时决定每个 CP rank 切哪一段，注意力用 KV AllGather 获取所需信息。引擎为 CP 打开支持梯度的输出汇聚，让结果能和训练 token 对齐。不是在外面再套一层 Ulysses；代码也明确拒绝多卡 packed CP 路径上的图片输入，视觉路径需单独采用 CP1。CP 减少每 rank 需要处理的局部 token，代价是通信和对齐，不能由 CP=4 直接推出四倍显存节省或四倍速度。

**第三处：词表打分按块做。** 算选中 token 的 log-prob 时，仍要在完整词表上归一化；改动的核心是按 token 分块算，不必把整个微批的 FP32 词表分数同时留在 HBM。以 8,192 个 token、129,280 词表为例，若完整 FP32 张量同时物化，仅这一项就是 8,192 × 129,280 × 4 字节，约 **3.95 GiB**。这是示意的张量大小，不是每卡实测省下的显存；CP 分片、实际分块、激活和算子临时缓冲都会改峰值。另外，这条分块路径把一个温度用于整条微批，不支持同一微批里的不同温度。

证据：[固定版本训练引擎](https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/verl/workers/engine/fsdp/fsdp_turbo_dsv41_impl.py) · [启动脚本及依赖](https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/examples/ascend_extras/grpo_trainer/run_deepseek_v4_1_flash_fsdp_turbo.sh)。

## 三、能省显存，为什么不能从断点接着训练？

参数和梯度仍留在设备；被挪到主机的是 Adam 的历史状态，例如梯度的一阶、二阶矩。每次更新，优化器分批调入所需状态，算完再写回。**这是优化器状态换位置，不是把参数、梯度或训练计算变成 2 bit。** 成本也没有消失：训练要核对主机内存容量、拷贝有效带宽、更新时的瞬时 HBM、NUMA 位置和等待时间。

真正的恢复问题在于，这版实现用运行中的参数对象关联主机状态。进程重启会新建参数对象；如果没有稳定的参数名及分片映射，保存的状态不能可靠地还原到新对象。设备端的占位对象又不包含真正的历史值，所以优化器直接拒绝保存和加载状态，脚本将 `trainer.save_freq` 设为 `-1`。哪怕另存一份模型权重，也不是可准确延续的 GRPO 作业。

还有一件容易混淆的事：**把新权重送给 vLLM，不等于保存训练检查点。** 引擎提供了作者所述的共置专家分片导出路径。它依赖训练和生成对应 rank 拥有同一段连续的全局专家编号；不满足该分片形状时会回到分块汇聚。代码里的形状检查也不是物理部署的证明；做成验收时，要对着实际 rank 和两端的专家编号逐项核对。

证据：[优化器实现](https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/verl/workers/engine/fsdp/utils/dsv41_swap_optim.py) · [专家权重导出路径](https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/verl/workers/engine/fsdp/fsdp_turbo_dsv41_impl.py)。

## 四、准备长跑，先卡这三道验收

1. **先验证算对。** 用同一批固定文本，逐段比较 CP1 和 CP4 的 loss、log-prob、梯度和去 padding 边界，特别测不同长度混在同一批、文档刚好跨压缩对齐或 CP 分片边界的情况。把 eager 与图回放、训练与 rollout 的同版本对比独立出来。先锁模型、工具包和 FSDP-Turbo 版本，再谈复现。
2. **再验证资源够不够。** 分别画采样、参考模型、actor 前反向、优化器更新和刷权重的时间线与显存峰值。对主机状态交换，要另记每步 H2D/D2H 字节、无法与计算重叠的时间和主机内存占用。同一采样与更新口径下，比较有效 loss token/s 和达到同一验证目标的卡时。
3. **最后验证中断真能恢复。** 更换为可保存状态的优化实现，或补上稳定的分片恢复机制。先做保存→杀进程→从新进程恢复，验收权重、Adam 状态、步数、随机状态、数据游标和 rollout 使用的权重版本；用不中断的同种子对照，检查恢复后的若干更新。直到这一关过了，100 步才是长跑的起点。

本文是对公开 PR 和固定版本代码的解读，未进行设备复测。日常更新可见[同日 AI 日报](/LLMNews/2026/12/09/ai-daily-nano-banana-3-agent-isolation-specter3/)，本文回答的是那个短跑配置**如何工作和为什么还不能续跑**。
