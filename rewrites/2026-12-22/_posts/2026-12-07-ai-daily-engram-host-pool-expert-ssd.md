---
title: "AI 日报｜Engram 查表迁入主机内存，SSD 专家加载跑起流水线"
date: 2026-12-07T05:30:00+08:00
summary: "SGLang 新增昇腾 Engram 主机池，llama.cpp 重叠 SSD 读盘与专家上传；另附扩散逐请求 LoRA 与 YOLO 输出默认值调整。"
last_modified_at: "2026-12-22"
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
---

## 今日重点

今天两条 DeepSeek 相关的改动都在搬数据，但搬的对象、介质和收益完全不同：SGLang 把 Engram 查表迁到昇腾主机内存，腾出显存空间；llama.cpp 把 MoE 专家从 SSD 读进缓存，并让读盘和上传重叠，缩短冷缓存读盘耗时。另看两处服务侧改动：扩散模型的逐请求 LoRA，以及 YOLO 改默认输出形状。

统计窗口为北京时间 12 月 6 日 05:30 至 12 月 7 日 05:30，时间取主线合入或版本发布时刻，性能数据取自各项目作者的测试记录。

## 1. DeepSeek-V4.1 的 Engram 查表可放进昇腾主机内存

12 月 6 日 11:43（北京时间），[SGLang #52723](https://github.com/sgl-project/sglang/pull/52723) 往主线加了可选的 MemFabric 主机池。A3 直接从映射内存读取，查表时顺带反量化；A5 走 `entry_gather`。两条路径都省掉了每次 Decode 让 CPU 单独搬一次查表结果的开销。这里只把 Engram 查表数据放到主机内存，跟把 attention KV 或专家权重卸到 SSD 是两码事。

在 8 张 950PR 的单混合引擎对照里，启动日志显示每 rank 显存从 71.10 GB 降到 53.44 GB，代价是主机端每个 owner 多占 23 GiB。固定输出 128 token 时，平均 TPOT 从 38.183 ms/token 微调到 38.030 ms/token，基本持平。作者的分项剖析表明 HBM 原始读取依然更快；主机池方案同时改了通信和反量化路径，才把差距拉平。做选型时我会直接算三笔账：每卡省出的显存能多留多少 KV、主机端要多付多少内存，以及相同条件下服务延迟有没有变化。

## 2. llama.cpp 把 SSD 读盘和专家上传改成了流水线

12 月 6 日 11:52（北京时间），[llama.cpp b13024](https://github.com/ggml-org/llama.cpp/releases/tag/b13024) 带上了 [#33698](https://github.com/ggml-org/llama.cpp/pull/33698)。旧实现是读完一大块、上传、同步，再读下一块；新实现给每张设备配 32 个 2 MiB 页锁定缓冲槽，读满一个槽立刻发起上传，用事件控制槽位复用。页锁定暂存从每设备 512 MiB 压到 64 MiB，每卡锁定的暂存内存大幅缩减。数据仍需经主机暂存槽转一手，再上传到 GPU。

DGX Spark 上跑 DeepSeek-V4-Flash 冷缓存实验（基线是上一版已有直接 I/O 的方案），两轮 418-token prompt 从 15.62 / 15.94 秒降到 9.53 / 9.26 秒，冷缓存吞入 prompt 的等待明显缩短。Decode 从 4.18 / 4.27 提到 4.50 / 4.57 tok/s，提升小得多。这组提速集中在冷缓存 prompt 读盘阶段，热缓存和长上下文场景建议单独压测。

## 3. 扩散服务支持按请求选 LoRA

12 月 6 日 14:10（北京时间），[SGLang #55146](https://github.com/sgl-project/sglang/pull/55146) 合入主线。请求可以自带适配器和权重，不传参数就继续用服务默认配置；默认情况下只能选中已注册或服务端已加载的适配器。最直接的好处是单个实例能挂多种风格，不用再动全局默认配置。真要算能省多少资源、评估多租户表现，上线前建议先测适配器缓存和并发等待时间。

## 4. YOLO 改了默认输出形状，升级先查下游

12 月 6 日 09:16（北京时间），[Ultralytics v8.4.228](https://github.com/ultralytics/ultralytics/releases/tag/v8.4.228) 把预测、跟踪和多数导出格式的默认检测上限从 300 提到了 1,000，验证仍默认 300，Sony IMX500 导出上限为 500。分割任务默认改输出原图尺寸掩码，内存占用可能上涨。这一版改的是输出默认配置。密集场景能多留框，但下游代码如果写死了输出形状、后处理缓冲区或掩码尺寸，升级前务必显式核对配置。

## 另读：Qwen4 的验证行数门槛

[vLLM #71973](https://github.com/vllm-project/vllm/pull/71973) 于 12 月 6 日 11:59（北京时间）合入。单张 MI350X 上并发 1 时，平均 TPOT 约从 2.11 ms 降到 1.40 ms；到了并发 16，超过专用验证路径的行数上限，加速基本消失。作者压测时固定了合成接受长度。具体的主干融合和草稿器修复拆解，见[今日图解]({{ '/2026/12/07/qwen4-flydsl-decode-verifier-rows/' | relative_url }})。
