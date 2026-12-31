---
title: "llama.cpp v1.3：显存问题被改写成工作集调度"
date: 2027-01-01T07:30:00+08:00
summary: "v1.3.0 将 MoE 专家、稀疏 KV、prompt 前缀和请求抢占放进同一套资源管理，单机推理开始围绕分层工作集运行。"
section: explainer
label: "推理系统 / KV Cache"
tags: [llama.cpp, MoE, KV Cache, 推理系统, 调度]
demo: false
sources:
  - title: "llama.cpp v1.3.0 release"
    url: "https://github.com/ggml-org/llama.cpp/releases"
  - title: "llama.cpp MoE cache documentation"
    url: "https://github.com/ggml-org/llama.cpp/blob/master/docs/moe-cache.md"
  - title: "llama.cpp server documentation"
    url: "https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md"
  - title: "llama.cpp public API"
    url: "https://github.com/ggml-org/llama.cpp/blob/master/include/llama.h"
editorial_version: v2
---

llama.cpp v1.3.0 的关键变化，是把 **MoE 权重、稀疏 KV、prompt 状态和请求抢占**放进同一套服务端资源管理。单机推理的核心问题由“模型能否塞进显存”转成“哪些状态留在 GPU，哪些下沉到主存或磁盘，以及调度器何时搬回它们”。

该版本于 2026 年 12 月 31 日 14:33 UTC 发布，公开说明列出 GLM-5.4、MiniCPM-o 5.5 等模型支持，以及 disk-backed MoE cache、BF16 activation、sparse-KV offload、persistent prompt cache、shared-prefix/preemption scheduling 和 `llama serve`。本文只据发布说明与公开文档拆机制，性能仍需按工作负载实测。

## MoE 专家被拆成三级工作集

MoE 每个 token 只激活少数专家，服务却要管理完整专家集合。MoE cache 文档给出的路径是 GPU cache、主存 host tier 和模型文件：高频专家留在 GPU，更多专家放进主存，其余按需读取。`--moe-cache-mib` 控制设备层，`--moe-cache-host-mib` 控制主存层，`--moe-cache-fit` 则依据空闲内存和 CPU 资源补齐未指定的参数。

这解决的是工作集规模。小 batch decode 或 speculative decoding 更容易从热点专家缓存获益；大 batch 仍需上传本轮专家。文档还提示，部分 CPU buffer 无法读回，相关层无法缓存；主存紧张时，mmap page fault 与 page-cache 锁会把文件读取变成调度瓶颈。

## 稀疏 KV 把压力转给互联

v1.3 的 API 增加稀疏 KV offload，公开头文件描述了把稀疏注意力层的 K/V 放进 host-mapped file。稀疏注意力模型可能保留完整历史，却只在当前计算访问其中一部分位置；GPU 维护活跃工作集，主存或文件保存其余状态。

代价同样清楚：索引、预取和主机到设备传输会进入每一步。低并发请求若频繁缺页，PCIe、NUMA 或文件系统延迟会吞掉空间收益；高并发则需要让预取与前一请求的计算重叠。发布页没有统一的命中率、带宽或 P99 结果，部署时应记录 KV 命中、迁移字节、prefill/decode 分段延迟与尾部超时。

## KV 抢占进入 admission

服务端新增 unified-KV preemption 与 shared-prefix 能力。KV 满载时，请求可以暂停并重算；相同前缀的请求则可以复用已有 slot。磁盘 prompt cache 还提供最小 token 数、容量上限和 `0600` 文件权限。缓存由此参与 admission、抢占、恢复和安全控制，而不只是 allocator 的数组。

Agent 负载会放大这个变化。长工具调用可能长期占用对话 slot，短请求持续排队；前缀复用节省 prefill，抢占却引入重算。验收指标应一起覆盖 cache hit、重算 token、TTFT P95/P99、TPOT、并发利用率和每个有效输出 token 的成本，平均吞吐只能说明其中一部分。

## 映射到 Ascend 还缺一层系统工程

这套设计可以映射到 HBM、DDR、主机内存池和 NVMe，但 `--moe-cache-fit` 本身不是 NPU 方案。硬件侧还要解决工作集预测、跨 NUMA/跨 NPU 预取、A2A 与搬运重叠，以及 cache miss 时保护 P99 的 admission 策略。

专家热度和 KV 热度要分开统计：前者决定权重分层，后者决定上下文租约与抢占。长上下文稀疏注意力还要把索引器开销、KV 迁移字节和每层可复用窗口写进 GoalContract。llama.cpp 给出了接口和状态管理方向，真实链路数据才会把它变成可预测的系统。

## 结论落在状态生命周期

v1.3.0 释放的信号是，推理优化的对象正在从单个 kernel 转向 **分层状态的生命周期**。MoE 权重、KV、prompt 前缀和请求 slot 共用内存预算，局部优化会牵动其他层的命中率与尾延迟。当前公开内容主要是机制与接口，性能边界仍由模型结构、硬件拓扑、并发和 I/O 决定；下一步应把命中率与迁移成本纳入同一套性能模型。

来源：[llama.cpp v1.3.0 release](https://github.com/ggml-org/llama.cpp/releases)；[MoE cache 文档](https://github.com/ggml-org/llama.cpp/blob/master/docs/moe-cache.md)；[server 文档](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)；[公开 API](https://github.com/ggml-org/llama.cpp/blob/master/include/llama.h)。
