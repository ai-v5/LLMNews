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
editorial_version: v2
last_modified_at: '2026-12-26'
---


## 今日重点

今天两条 DeepSeek 相关的改动都在搬数据，但搬的对象、介质和收益完全不同：SGLang 把 Engram 查表迁到昇腾主机内存，腾出显存空间；llama.cpp 把 MoE 专家从 SSD 读进缓存，并让读盘和上传重叠，缩短冷缓存读盘耗时。另看两处服务侧改动：扩散模型的逐请求 LoRA，以及 YOLO 改默认输出形状。

本期窗口：北京时间 12 月 6 日 05:30 至 12 月 7 日 05:30。开源项目按本次主线合入或版本发布时间记录；性能数字均为项目作者实测，不是本站复现。

## 1. DeepSeek-V4.1 的 Engram 查表可放进昇腾主机内存

**12 月 6 日 11:43，北京时间。** [SGLang #52723](https://github.com/sgl-project/sglang/pull/52723) 主线增加可选的 MemFabric 主机池：A3 从映射内存读取并随查表反量化，A5 用 `entry_gather`，两者都不让 CPU 为每次 Decode 单独搬一次查表结果。这不是把 attention KV 或专家权重放到 SSD。

在 8 张 950PR 的单混合引擎对照中，启动日志报每 rank **71.10→53.44 GB**，主机端每个 owner 分配 **23 GiB**。固定输出 128 token 的平均 TPOT 为 **38.183→38.030 ms/token**，基本不变。作者的分项剖析表明 HBM 原始读取依然更快；主机池方案同时改了通信和反量化路径，才把差距拉平。选型要看释放多少显存给 KV、主机内存要多付多少、匹配条件下的服务延迟；不能把结果解释为 DRAM 比 HBM 快。

## 2. llama.cpp 把 SSD 读盘和专家上传改成了流水线

**12 月 6 日 11:52，北京时间。** [llama.cpp b13024](https://github.com/ggml-org/llama.cpp/releases/tag/b13024) 携带 [#33698](https://github.com/ggml-org/llama.cpp/pull/33698)。旧实现是读完一大块、上传、同步，再读下一块；新实现给每张设备配 32 个 2 MiB 页锁定缓冲槽，读满一个槽立刻发起上传，用事件控制槽位复用。页锁定暂存从 **512 降到 64 MiB/设备**，仍经主机暂存，不是 SSD 直通 GPU。

在 DGX Spark 的 DeepSeek-V4-Flash 冷缓存实验中，相对已经有直接 I/O 的前一方案，418-token prompt 两轮由 **15.62/15.94 秒降到 9.53/9.26 秒**，Decode 从 **4.18/4.27 到 4.50/4.57 tok/s**。它更明显地改善了这组冷读 prompt；不代表热缓存或长上下文服务也有相同比例的收益。

## 3. 扩散服务支持按请求选 LoRA

**12 月 6 日 14:10，北京时间。** [SGLang #55146](https://github.com/sgl-project/sglang/pull/55146) 合入主线。请求可以自带适配器和权重，不传参数就继续用服务默认配置；默认情况下只能选中已注册或服务端已加载的适配器。一个服务实例可以提供多种样式，不必每次改全局默认值。是否省资源仍应看适配器缓存和并发时的等待；这不是多租户吞吐实测。

## 4. YOLO 改了默认输出形状，升级先查下游

**12 月 6 日 09:16，北京时间。** [Ultralytics v8.4.228](https://github.com/ultralytics/ultralytics/releases/tag/v8.4.228) 将预测、跟踪和多数导出的默认检测上限从 **300 改为 1,000**，验证仍默认为 300，Sony IMX500 导出上限为 500。分割任务默认改输出原图尺寸掩码，内存占用可能上涨。密集场景能保留更多框，但固定输出形状、后处理缓冲区和掩码大小的调用方要显式核对配置；不是模型架构升级。

## 另读：Qwen4 的验证行数门槛

[vLLM #71973](https://github.com/vllm-project/vllm/pull/71973) 于 12 月 6 日 11:59（北京时间）合入。一张 MI350X 上并发 1 的平均 TPOT 约 **2.11→1.40 ms**，并发 16 超过专用行数上限，基本没有加速。压测固定合成接受长度。详见[今日图解]({{ '/2026/12/07/qwen4-flydsl-decode-verifier-rows/' | relative_url }})，里面区分主干融合和草稿器修复。
