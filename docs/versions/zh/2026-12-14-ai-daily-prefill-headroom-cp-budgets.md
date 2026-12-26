---
title: "AI 日报：SGLang 给 Prefill 找回显存余量，Megatron 统一 CP 布局边界"
date: 2026-12-14T05:31:00+08:00
summary: "两次显存回归暴露全局与局部统计的区别；Megatron 明确混合模型 CP 边界，MiniMax-H3 补跨插槽探测；另看 vLLM 休眠、RL 环境交付和算力建设规划。"
section: daily
label: "AI 系统日报"
tags: [推理, 训练, 显存, 上下文并行]
demo: false
sources:
  - title: "SGLang：恢复 attention DP 下的 eager Prefill 显存预留"
    url: "https://github.com/sgl-project/sglang/pull/57689"
  - title: "Megatron-LM：统一 CP 布局、元数据与转换"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/9599"
  - title: "SGLang：用实写探针选择 Ulysses 传输"
    url: "https://github.com/sgl-project/sglang/pull/57586"
  - title: "vLLM：深度休眠时分开运行状态与权重池"
    url: "https://github.com/vllm-project/vllm/pull/73765"
  - title: "verl：加入 Ascend A5 的 SGLang 镜像构建流程"
    url: "https://github.com/verl-project/verl/pull/9175"
  - title: "台湾国科会：12 月 13 日发布算力行动方案说明"
    url: "https://www.nstc.gov.tw/folksonomy/detail/ee59a1b4-1289-484a-9d85-b2dab393b4a4?l=ch"
layout: post
lang: zh-CN
version_of: /2026/12/14/ai-daily-prefill-headroom-cp-budgets/
permalink: /2026/12/14/ai-daily-prefill-headroom-cp-budgets/v1/
alternate: /en/2026/12/14/ai-daily-prefill-headroom-cp-budgets/v1/
---

资料核验窗口：北京时间 12 月 13 日 05:31 至 12 月 14 日 05:31。下文 GitHub 合入时间均为北京时间。维护者及贡献者披露的测量不等于独立复现。

## 1. SGLang 给 Prefill 找回 B200 上的 17.79 GiB 余量

**12 月 14 日 01:35，SGLang #57689 合入主线。** attention DP 会把 Prefill 的全局 chunk 拆给各 rank；之前一次调整让自动显存预算读到了较小的局部值，把本应留给 eager Prefill 中间结果的空间划给了 KV 池。B200 的 DeepSeek-V4 Flash FP4 公共 CI 用例中，全局 **16,384** token 分给四个 rank，局部仍为 **4,096** token。修正后，建完 KV 池剩余显存从 **18.27→36.06 GiB**；此前该测试无法分配一个 **2 GiB** 输出缓冲，修正后的测试修订通过了该用例。

**为什么值得看：** 增加的是 KV 池之外的临时余量，并不是显存或 KV 容量增加。把调度器的本地切块参数拿去给另一阶段做预算，可能直接改变 OOM 边界。验收时把全局 chunk、本地 chunk、建池后的剩余显存和第一个真实算子的峰值分开记。显式指定比例、仅 Decode 和捕图后计算走原有路径；该改动没有吞吐结论。

## 2. Megatron-LM 统一混合模型上下文并行的布局转换

**12 月 13 日 20:29，Megatron-LM #9599 合入主线。** 同一套实现统一 CP 的分区、元数据与转换。残差主干等没有专属策略的部分使用全局边界布局；注意力与线性混合层可以按各自的计算布局执行，计算后把结果转回边界布局再加残差。默认线性注意力 headwise 使用 zigzag，chunkwise 使用 contiguous；常规注意力默认 zigzag，特定 DeepSeek-V4 混合配置例外。

**为什么值得看：** 统一接口不会消除卡间搬运。做 CP 性能模型时，应把层内算法通信和进出模块的布局转换分开记账；同布局和运行时 CP=1 不必转换。PR 列出最终头提交 CI 的 **58 个 H100、19 个 GB200 单测作业及 11 个功能作业**通过。这些是作业数，并不是卡数或训练吞吐。跨布局 CUDA Graph 仍有限制，包括不支持 THD 打包布局转换捕图。

## 3. MiniMax-H3 的 Ulysses：报告可 P2P，不代表对端实际收到

**12 月 13 日 23:25，SGLang #57586 合入主线。** 在跨 CPU 插槽的 **两张 RTX PRO 6000** 上，CUDA 报告可以访问对端，但测试中的 peer write 未送达，MiniMax-H3 Ulysses 2 卡在首次去噪预热。新版做一次 **5 秒**有界实写探测并在组内达成一致；任一 rank 未收到预期写入就回退到已有 NCCL 路径。作者在该机器报告预热 **79.8 秒**、随后一个指定两步请求 **17.5 秒**；旧路径在 60 分钟启动超时内没完成预热。另在 NVLink 相连的两张 B200，快速路径仍可用，热探测初始化前后均为 **0.38 秒**。

**为什么值得看：** 拓扑发现只是筛选，端到端送达才是准入。这里解决的是请求从不能完成到能完成，不能写成加速倍数；四卡、八卡真实拓扑的覆盖仍缺。

## 4. vLLM 深度休眠：释放权重时保住采样运行状态

**12 月 13 日 23:31，vLLM #73765 合入主线。** 原先权重加载和后续初始化在同一个分配上下文，思考预算、采样器等对象的 GPU 状态可能被误放到权重池。二级休眠丢弃权重时，这些状态可能被一并清掉，而重新加载权重不一定重建它们。该改动把权重与运行状态分池；贡献者报告，用 GB200 和真实 CuMemAllocator 验证了思考预算张量跨「深度休眠→唤醒→重载」仍保留。

**为什么值得看：** 休眠测试只看模型重新加载不够，还要看唤醒后请求的采样行为是否保持一致。公开证据覆盖特定状态和回归测试，不能推及任意定制 logits processor、整套 RL 轮切或显存收益。

## 5. verl 合入 A5 上的 SGLang 镜像流程，发布与上卡验证要分开

**12 月 13 日 21:17，verl #9175 合入主线。** 目标是给 Ascend A5（950）提供 CANN 9.1.0 与 SGLang 1.0.0 的镜像；工作流设计为原生 ARM64、AMD64 两路构建都成功后，再合成一个 Quay 多架构标签。作者报告 ARM64 构建及无 NPU 的 import 检查通过，同时记录了 torch-npu 版本声明与 FLA 依赖问题。PR 所列干净 AMD64 构建、A5 真机测试和正式发布尚待验证；本次未取得三项成功证据。

**为什么值得看：** 镜像配方合入、镜像仓发布、真实 RL rollout 能跑是三个不同节点。验收时应核对两个架构的镜像 digest 和依赖，再用真机跑权重同步和采样的最小闭环。

## 6. 台湾国科会公开先进算力建设方案说明

**12 月 13 日，台湾国科会公布「臺灣智慧國家行動方案」说明及附件。** 方案最初于 **12 月 11 日**宣布。官方规划未来十年通过公私协作带动 **1,000 亿美元**投资并建设至少 **2 GW** 规模的先进算力基础设施，同时纳入能源供给和营运韧性。文本列的是规划目标，不是已落实的预算、已签合同或当年可用容量。

**为什么值得看：** GW 说的是功率规模，不是算力 FLOPS，更不能直接换算成可用 GPU 张数。要把规划变成集群估算，先等具体站点、交付时间和供电口径，再拆分设施用电、IT 负载、加速器采购与投产利用率。
