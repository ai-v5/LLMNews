---
title: "AI 日报｜H200 长会话验证提速三成，Rubin 把 MTP 梯度拷贝压到 22 μs"
date: 2026-12-21T05:30:00+08:00
summary: "另有 RTX 4090 跑 Muse 4 bit、P/D 撤回重算的元数据丢失修复、Codex 按需取上下文，以及 vLLM CPU 缓存满载时的收尾逻辑。"
last_modified_at: "2026-12-22"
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
---

本期覆盖北京时间 12 月 20 日 05:30 至 21 日 05:30，时间按 PR 合入或公开时间记。

## 1. H200 跑 DeepSeek-V4.1-Flash：三成提速来自一整套改动

**21 日 02:58 合入。** [SGLang #59930](https://github.com/sgl-project/sglang/pull/59930) 在 8 卡 H200、200 路合成长会话上，把输出吞吐从 SGLang 主线的 **8,534.27** 提到 **11,415.27 tok/s**。改动横跨索引器、mHC、MoE 后端和 Engram 放置。其中最后一步把 Engram 搬进 GPU，只比同调度下的 CPU Engram 多出约 **0.59%**，大头在前面几项。测试用的是固定输出长度的压测负载，另外需要 PR 指定的新版 DeepGEMM。

## 2. Rubin：MTP 反向的两半梯度改成连续拷贝

**21 日 01:21 合入。** [Megatron-LM #9525](https://github.com/NVIDIA/Megatron-LM/pull/9525) 前向照旧拼接，反向则把两半梯度各自复制成连续布局。作者在 Vera Rubin 上测 BF16、4,096 行、每半 7,168 列的形状，每个微批从 **153.9 μs 降到 22.2 μs**。两半读写合计约 235 MB，折算有效字节率约 10.6 TB/s——这个速度吃的是 Rubin 的显存带宽，换到 H100 上收益会小很多。数字只覆盖这段拷贝本身。

## 3. RTX 4090 跑 Muse：4 bit 权重够用，投机解码要按并发分档

**20 日 21:48 合入配方。** [vLLM #75957](https://github.com/vllm-project/vllm/pull/75957) 给 24 GB 的 RTX 4090 配了 Marlin W4A16 路径（走的是 W4A16 内核，而非原生 NVFP4 Tensor Core）。作者的 MT-Bench 吞吐对照里，开 DFlash2 后并发 1 从 **50.7 升到 121.2 输出 tok/s**，并发 16 却从 **616.8 掉到 414.6**。结论很直接：单人使用开投机，多人服务关掉，两种场景各配一套。

## 4. P/D 分离：重开传输必须换新 room

**20 日 14:25 合入。** [SGLang #59821](https://github.com/sgl-project/sglang/pull/59821) 修的是 Decode 撤回、前缀重算后的问题：旧 room 的迟到消息过滤器会把新请求的元数据也一起丢掉。修复方式是重开时分配新 room，请求本身和路由保持不变。在 2×B300、Qwen2.5-1.5B、Mooncake TCP 的两个回归用例里，修复前只吐出 8 和 4 个 token 就断了，修复后都完整输出 512 个；双 GPU RDMA 的 CI 也补上了。这是正确性修复。

## 5. Codex：上下文先给目录，用到再取正文

**20 日 12:46、17:17 先后合入。** [Codex #69530](https://github.com/openai/codex/pull/69530) 加了按键查询上下文的可选路径，[#69573](https://github.com/openai/codex/pull/69573) 允许按模型配置哪些键继续预注入。好处是低频上下文不用每轮都塞进输入；代价是模型频繁回读时会多一次工具往返。PR 里还没有 token 节省或延迟数据。

## 6. vLLM CPU KV 卸载：缓存满了也要把收尾跑完

**20 日 20:44 合入。** [vLLM #75956](https://github.com/vllm-project/vllm/pull/75956) 处理的是缓存被受保护前缀占满后反复重试的问题：只有在没有在途传输、确实没有空槽时才退出排空，然后照常执行 invalidate 或 retain。作者用单卡 H200 和小模型对照，invalidate 之后的重复命中从 **4,096 降到 0 token**，不带提示的对照组仍是 4,096，说明失效逻辑确实生效了。
