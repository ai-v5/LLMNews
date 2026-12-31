---
title: "llama.cpp v1.3：把 MoE 和 KV 缓存变成分层调度"
date: 2027-01-01T07:30:00+08:00
summary: "llama.cpp v1.3.0 同时推进 MoE 权重缓存、稀疏 KV 外置、prompt 持久化和 KV 抢占，显示单机推理正在从显存容量问题转向分层工作集管理。"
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
layout: post
lang: zh-CN
version_of: /2027/01/01/llama-cpp-v13-tiered-cache/
permalink: /2027/01/01/llama-cpp-v13-tiered-cache/v1/
alternate: /en/2027/01/01/llama-cpp-v13-tiered-cache/v1/
translated_on: "2027-01-01"
---

llama.cpp v1.3.0 最值得看的地方，不是一次增加了多少模型，而是把 **MoE 权重、稀疏 KV、prompt 状态和请求抢占**放进了同一套服务端资源管理里。单机推理的瓶颈因此从“模型能不能塞进显存”转成“哪些状态必须留在 GPU，哪些可以落到主存或磁盘，以及调度器何时把它们搬回来”。

版本于 2026 年 12 月 31 日 14:33 UTC 发布。公开说明列出 GLM-5.4、MiniCPM-o 5.5 等模型支持，以及 disk-backed MoE cache、BF16 activation、sparse-KV offload、persistent prompt cache、shared-prefix/preemption scheduling 和 `llama serve`。下面只分析发布说明与公开文档已经能确认的机制，不把它们写成端到端 benchmark。

## MoE 权重变成三级工作集

MoE 推理每个 token 只激活少数专家，但服务仍要面对远大于显存的完整专家集合。公开的 MoE cache 文档把路径拆成 GPU cache、主存 host tier 和模型文件：GPU 留住高频专家，主存承接更多专家，剩余权重按需从文件读取。`--moe-cache-mib` 控制设备缓存，`--moe-cache-host-mib` 控制主存层；`--moe-cache-fit` 可以依据空闲内存和 CPU 资源选择未显式指定的参数。

这个设计真正解决的是工作集，而不是参数总量。小 batch decode 或 speculative decoding 更适合从热点专家缓存获益；大 batch 仍会上传本轮需要的专家。文档还说明，某些 CPU buffer 无法读回，因此相应层不能进入缓存；主存不足时 mmap page fault 和 page-cache 锁也会把“磁盘带宽够不够”变成“随机专家访问是否拖住调度”。

## 稀疏 KV 外置把显存压力推向链路

v1.3 的 API 增加了稀疏 KV offload 参数，公开头文件描述了将稀疏注意力层的 K/V 放入 host-mapped file 的路径。它适合稀疏注意力模型：完整历史仍可能存在，但每次计算只需要其中一部分位置。GPU 可以保留活跃工作集，其余状态由主存或文件承接。

代价也很明确：每一步都可能多一次索引、预取和主机到设备传输。低并发单请求若频繁缺页，收益会被 PCIe、NUMA 或文件系统延迟吃掉；高并发则需要把预取和前一请求的计算重叠起来。当前发布说明没有给出统一命中率、带宽或 P99 数据，实际部署要自己记录 KV 命中、迁移字节、prefill/decode 分段延迟和尾部超时。

## KV 抢占把缓存变成调度资源

服务端新增 unified-KV preemption 和 shared-prefix 相关能力。一个请求占满 KV 时，系统可以暂停并重算，或把相同前缀的请求交给已有 slot 共享；磁盘 prompt cache 还提供最小 token 数、大小上限和 `0600` 文件权限控制。换句话说，缓存不再只是 allocator 的内部数组，它开始参与 admission、抢占、恢复和安全边界。

这对 Agent 负载尤其重要。长工具调用会让对话 slot 长时间占着 KV，短请求却可能被排队；前缀复用能减少重复 prefill，但抢占会把等待时间换成重算成本。系统验收应同时看 cache hit、重算 token、TTFT P95/P99、TPOT、并发利用率和每个有效输出 token 的成本，不能只看平均吞吐。

## 对 Ascend 和大集群的启发

这套分层思路可以映射到 HBM、DDR、主机内存池和 NVMe，但不能把 `--moe-cache-fit` 直接当成 NPU 方案。真正需要补的是：以 HBM/DDR/NVMe 带宽和访问粒度为约束的工作集预测、跨 NUMA/跨 NPU 的预取路径、A2A 或通信计算重叠，以及在 cache miss 时保护 P99 的 admission 策略。

对 MoE，首先应把专家热度和 KV 热度分开统计；前者决定权重分层，后者决定上下文租约和抢占。对长上下文稀疏注意力，还要把索引器开销、KV 迁移字节和每层可重用窗口纳入 GoalContract。llama.cpp 已经把接口和状态管理的方向摆出来，硬件侧仍需要用真实链路数据把它落成可预测的系统。

## 我的判断

llama.cpp v1.3.0 的信号很清楚：推理优化的核心对象正在从单个 kernel 转向 **分层状态的生命周期**。MoE 权重、KV、prompt 前缀和请求 slot 共享同一份内存预算，任何局部优化都会改变其他层的命中率与尾延迟。它目前公开的是机制和接口，性能边界仍取决于模型结构、硬件拓扑、并发和 I/O；正因如此，下一步最值得做的是把缓存命中和迁移成本纳入统一的性能模型。

来源：[llama.cpp v1.3.0 release](https://github.com/ggml-org/llama.cpp/releases)；[MoE cache 文档](https://github.com/ggml-org/llama.cpp/blob/master/docs/moe-cache.md)；[server 文档](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)；[公开 API](https://github.com/ggml-org/llama.cpp/blob/master/include/llama.h)。
