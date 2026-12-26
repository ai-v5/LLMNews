---
title: "AI 日报｜H200 加快长会话验证，Rubin 缩短 MTP 梯度拷贝"
date: 2026-12-21T05:30:00+08:00
summary: "另看 RTX 4090 跑 Muse、P/D 撤回恢复、Codex 延迟上下文，以及 vLLM 的 CPU 缓存收尾。"
section: daily
label: "AI 动态"
tags: [推理, 训练, SGLang, Megatron, vLLM]
demo: false
sources:
  - title: "SGLang #59930"
    url: "https://github.com/sgl-project/sglang/pull/59930"
  - title: "Megatron-LM #9525"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/9525"
  - title: "vLLM #75957"
    url: "https://github.com/vllm-project/vllm/pull/75957"
  - title: "SGLang #59821"
    url: "https://github.com/sgl-project/sglang/pull/59821"
  - title: "Codex #69530"
    url: "https://github.com/openai/codex/pull/69530"
  - title: "Codex #69573"
    url: "https://github.com/openai/codex/pull/69573"
  - title: "vLLM #75956"
    url: "https://github.com/vllm-project/vllm/pull/75956"
layout: post
lang: zh-CN
version_of: /2026/12/21/ai-daily-hopper-rubin-muse-kv/
permalink: /2026/12/21/ai-daily-hopper-rubin-muse-kv/v1/
alternate: /en/2026/12/21/ai-daily-hopper-rubin-muse-kv/v1/
---

本期窗口：北京时间 12 月 20 日 05:30 至 12 月 21 日 05:30。以下分别按公开合入或提案时间记录；跑分来自贡献者，未独立复跑。

## 1. H200：DeepSeek-V4.1-Flash 提速靠的是一组改动

**21 日 02:58，合入。** [SGLang #59930](https://github.com/sgl-project/sglang/pull/59930) 在 8 张 H200、200 路合成长会话里，将同拓扑的 SGLang 主线从 **8,534.27** 拉到 **11,415.27 输出 tok/s**，同时改了索引器、mHC、MoE 后端和 Engram 放置等配置。GPU Engram 的最高吞吐档比 CPU Engram 同调度档只高约 **0.59%**。这是固定输出的压测，不是 Agent 任务吞吐；也不代表原装镜像已经有新 DeepGEMM 接口。

## 2. Rubin：把 MTP 的两半梯度改成连续拷贝

**21 日 01:21，合入。** [Megatron-LM #9525](https://github.com/NVIDIA/Megatron-LM/pull/9525) 保留前向拼接，反向把两半梯度各复制成连续布局。作者在 Vera Rubin 复测 BF16、4,096 行、每半 7,168 列，**153.9→22.2 μs/微批**。两半读写约 235 MB，折合约 10.6 TB/s 的有效字节率，与硬件带宽有关，不能直接搬到 H100。这个数字仅覆盖拷贝，不是整步或 MFU。

## 3. 4090：Muse 的 4 bit 权重能跑，投机并发得分档

**20 日 21:48，公开合入配方。** [vLLM #75957](https://github.com/vllm-project/vllm/pull/75957) 给 RTX 4090 24GB 用 Marlin W4A16，不是启用原生 NVFP4 Tensor Core。在作者的 MT-Bench 吞吐对照中，DFlash2 把并发 1 从 **50.7→121.2 输出 tok/s**，但并发 16 从 **616.8→414.6**。这是已有模型的新配方，不是模型当天发布，也不是质量或在线尾延迟的证明。单人不卡首字与多人服务是两套配置问题。

## 4. P/D：重开一次传输，不能用上一次的房间号

**20 日 14:25，合入。** [SGLang #59821](https://github.com/sgl-project/sglang/pull/59821) 修的是 Decode 撤回后重算前缀：旧 room 的迟到消息过滤器可能误丢新请求的元数据。用新 room 保持请求和路由不变。在 2×B300、Qwen2.5-1.5B、Mooncake TCP 两个回归用例中，对照只出了 8、4 token，补丁后各出 512 token；另有双 GPU RDMA CI。不是吞吐改善。

## 5. Codex：先让模型看上下文目录，用到再取正文

**20 日 12:46 与 17:17，先后合入。** [Codex #69530](https://github.com/openai/codex/pull/69530) 增加可选的按键查询路径；[#69573](https://github.com/openai/codex/pull/69573) 允许按模型配置决定哪些键仍预注入。这样可以把低频上下文移出每轮的固定输入，但频繁回读也会多一次工具往返。尚无公开 token 节省、延迟或默认产品上线证据。

## 6. CPU KV 卸载：缓存已满，也要让收尾逻辑执行

**20 日 20:44，合入。** [vLLM #75956](https://github.com/vllm-project/vllm/pull/75956) 处理缓存被受保护前缀占满时的反复尝试：无在途传输且确实没可用槽位，才能退出排空，继续执行 invalidate 或 retain。作者在单 H200 的小模型对照中，invalidate 后重复命中从 **4,096→0 token**，无提示组仍是 4,096。验证的是 CPU 缓存状态，不是 SSD 或带宽测试。
