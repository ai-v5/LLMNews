---
title: "AI 日报｜DeepSeek 查表移到主机内存，SSD 专家加载跑起流水线"
date: 2026-12-07T05:30:00+08:00
summary: "SGLang 支持昇腾 Engram 主机池，llama.cpp 重叠 SSD 读盘和专家上传；另看扩散 LoRA 与 YOLO 部署变化。"
section: daily
label: "AI 动态"
tags: [DeepSeek, SGLang, llama.cpp, YOLO]
demo: false
sources:
  - title: "SGLang #52723：Engram 主机池"
    url: "https://github.com/sgl-project/sglang/pull/52723"
  - title: "llama.cpp b13024 发布"
    url: "https://github.com/ggml-org/llama.cpp/releases/tag/b13024"
  - title: "llama.cpp #33698：专家直接 I/O 流水线"
    url: "https://github.com/ggml-org/llama.cpp/pull/33698"
  - title: "SGLang #55146：逐请求扩散 LoRA"
    url: "https://github.com/sgl-project/sglang/pull/55146"
  - title: "Ultralytics v8.4.228 发布"
    url: "https://github.com/ultralytics/ultralytics/releases/tag/v8.4.228"
  - title: "vLLM #71973：Qwen4 专用 Decode"
    url: "https://github.com/vllm-project/vllm/pull/71973"
layout: post
lang: zh-CN
version_of: /2026/12/07/ai-daily-engram-host-pool-expert-ssd/
permalink: /2026/12/07/ai-daily-engram-host-pool-expert-ssd/v1/
alternate: /en/2026/12/07/ai-daily-engram-host-pool-expert-ssd/v1/
---

## 今日重点

DeepSeek 的两种数据搬家值得对照：SGLang 把 Engram 查表数据从显存放到主机内存；llama.cpp 从 SSD 给 MoE 专家缓存补货，让读盘和上传重叠。两者搬的对象、介质和收益都不同。另看扩散服务的逐请求 LoRA，以及 YOLO 改默认输出尺寸带来的部署影响。

本期窗口：北京时间 12 月 6 日 05:30 至 12 月 7 日 05:30。开源项目按本次主线合入或版本发布时间记录；性能数字均为项目作者实测，不是本站复现。

## 1. DeepSeek-V4.1 的 Engram 表可移到昇腾主机内存

**12 月 6 日 11:43，北京时间。** [SGLang #52723](https://github.com/sgl-project/sglang/pull/52723) 主线增加可选的 MemFabric 主机池：A3 从映射内存读取并随查表反量化，A5 用 `entry_gather`，两者都不让 CPU 为每次 Decode 单独搬一次查表结果。这不是把 attention KV 或专家权重放到 SSD。

在 8 张 950PR 的单混合引擎对照中，启动日志报每 rank **71.10→53.44 GB**，主机端每个 owner 分配 **23 GiB**。固定输出 128 token 的平均 TPOT 为 **38.183→38.030 ms/token**，基本不变。作者的分项剖析里 HBM 原始取数更快，但主机池实现同时改变了通信和反量化路径。选型要看释放多少显存给 KV、主机内存要多付多少、匹配条件下的服务延迟；不能把结果解释为 DRAM 比 HBM 快。

## 2. llama.cpp 让 SSD 读盘和专家上传同时进行

**12 月 6 日 11:52，北京时间。** [llama.cpp b13024](https://github.com/ggml-org/llama.cpp/releases/tag/b13024) 携带 [#33698](https://github.com/ggml-org/llama.cpp/pull/33698)。把原来读完一大块、上传、同步再继续的方式，改成每设备 32 个 2 MiB 页锁定缓冲槽；读好一个槽就上传，用事件保证槽位可安全复用。页锁定暂存从 **512 降到 64 MiB/设备**，仍经主机暂存，不是 SSD 直通 GPU。

在 DGX Spark 的 DeepSeek-V4-Flash 冷缓存实验中，相对已经有直接 I/O 的前一方案，418-token prompt 两轮由 **15.62/15.94 秒降到 9.53/9.26 秒**，Decode 从 **4.18/4.27 到 4.50/4.57 tok/s**。它更明显地改善了这组冷读 prompt；不代表热缓存或长上下文服务也有相同比例的收益。

## 3. 扩散服务可以按请求选 LoRA

**12 月 6 日 14:10，北京时间。** [SGLang #55146](https://github.com/sgl-project/sglang/pull/55146) 合入主线。生成请求可以指定当前请求的适配器及权重，不带参数的请求沿用服务默认配置；默认只能选已注册或服务端已加载的适配器。一个服务实例可以提供多种样式，不必每次改全局默认值。是否省资源仍应看适配器缓存和并发时的等待；这不是多租户吞吐实测。

## 4. YOLO 输出默认值变了，升级要查部署形状

**12 月 6 日 09:16，北京时间。** [Ultralytics v8.4.228](https://github.com/ultralytics/ultralytics/releases/tag/v8.4.228) 将预测、跟踪和多数导出的默认检测上限从 **300 改为 1,000**，验证仍默认为 300，Sony IMX500 导出上限为 500。分割默认输出原图尺寸掩码，可能增加内存。密集场景能保留更多框，但固定输出形状、后处理缓冲区和掩码大小的调用方要显式核对配置；不是模型架构升级。

## 另读：Qwen4 的验证行数门槛

[vLLM #71973](https://github.com/vllm-project/vllm/pull/71973) 于 12 月 6 日 11:59 北京时间合入。一张 MI350X 上并发 1 的平均 TPOT 约 **2.11→1.40 ms**，并发 16 超过专用行数上限，基本没有加速。压测固定合成接受长度。详见[今日图解]({{ '/2026/12/07/qwen4-flydsl-decode-verifier-rows/' | relative_url }})，里面区分主干融合和草稿器修复。
