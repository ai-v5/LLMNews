---
title: "SGLang 1.0：推理卡在排队、分词，还是内存？"
date: 2026-12-06T05:34:00+08:00
summary: "三个独立改动分别落在调度、CPU 前处理和存储层：排队时保住前缀，快速分词压低首 token 延迟，SSD 专家层让放不进内存的模型跑起来。"
last_modified_at: "2026-12-22"
section: explainer
label: "推理系统"
tags: ["SGLang","推理","KV 缓存","MoE"]
demo: false
sources:
  - title: "SGLang v1.0.0 发布说明"
    url: "https://github.com/sgl-project/sglang/releases/tag/v1.0.0"
  - title: "P/D 排队前缀刷新 PR #46812"
    url: "https://github.com/sgl-project/sglang/pull/46812"
  - title: "分段快速分词 PR #48928"
    url: "https://github.com/sgl-project/sglang/pull/48928"
  - title: "磁盘专家层 PR #49195"
    url: "https://github.com/sgl-project/sglang/pull/49195"
  - title: "专家缓存文件 PR #48642"
    url: "https://github.com/sgl-project/sglang/pull/48642"
---

SGLang 1.0 最值得看的是三处藏在 GPU 算子计时之外的瓶颈：请求排队时丢掉了显存里的前缀，进 GPU 前卡在 CPU 分词，以及 MoE 专家根本装不进内存。这三个改动各自解决一个问题——拥塞恢复、首 token 延迟和部署容量；下文里的 59% 吞吐回升、49% TTFT 下降和 14 tok/s 解码分别来自三套独立实验。

[1.0.0 正式版](https://github.com/sgl-project/sglang/releases/tag/v1.0.0)于北京时间 12 月 5 日 06:25 发布，以下改动都在发版前合入，数据取自发布说明与对应 PR。

![SGLang：排队前缀的 LRU 刷新、CPU 分段分词和 SSD 专家权重的三条数据路径]({{ '/assets/sglang-1-0-inference-bottlenecks.svg' | relative_url }})

## 1. P/D 分离：为什么 Decode 忙，Prefill 却越跑越慢？

这套实现里，Prefill worker 收到请求后，要先等 Decode 侧预留好接收 KV 的资源，再进入后续 Prefill 调度。普通等待队列会刷新已有前缀的 LRU 时间戳，预备队列却漏了这一步。高并发一上来，负反馈就闭环了：Decode 满 → 预备队列停留变长 → 同会话前缀被逐出 GPU → 从外部缓存重新拉回更多 KV → Prefill 供给进一步变慢。哪怕路由把请求送回原来的 worker，前缀也可能已经被挤掉了。

[PR #46812](https://github.com/sgl-project/sglang/pull/46812) 的改法很克制：在既有的调度刷新里顺带触碰预备队列涉及的设备缓存条目，只调整淘汰顺序，不增加额外缓存分配，也不在这一步读外部存储。

| 对照指标 | 原路径 | 加入刷新 |
|---|---:|---:|
| 预备队列项 / Prefill rank，P50 / P90 | 320 / 402 | 178 / 254 |
| 输入 token 由设备 radix 缓存服务的比例 | 20.5% | 73% |
| 输入 token 由 Mooncake L3 服务的比例 | 74% | 22% |
| 首 token 延迟，P50 / P90 | 60 / 147 s | 31.5 / 59.8 s |
| 吞吐，相对同次基线 | 1.00× | 1.59× |

结果相当直观：设备 radix 缓存命中从 20.5% 弹回 73%，由 Mooncake L3 服务的输入 token 从 74% 压到 22%，预备队列 P90 从 402 降到 254，首 token 延迟 P90 从 147 s 落到 59.8 s，吞吐回到原路径的 1.59×。

这组拥塞实验跑在 GB300 上，模型为 FP4 DeepSeek-V4.1-Flash，配置是 9 个 DEP2 Prefill worker 加 1 个 DEP16 Decode worker，7,480 个会话回放 20 分钟，挂接 Mooncake L3，模拟投机接受长度 3.51，同时放宽了前端准入限制。健康对照则换成 10 个 DEP2 Prefill worker、6,400 个会话和默认准入：预备队列 P90 只有 4，吞吐变化 −2.5%，P90 交互速率 +1.8%，作者判断基本持平。

真正决定它有没有用，看的是存活前缀工作集逼近缓存容量时，排队停留时间会不会长过前缀留存时间。平时队列只有个位数，收益几乎看不出来；一旦进入过载雪崩，这个小补丁能救回大半吞吐。至于触发雪崩的会话数拐点，两组实验的 worker 数和准入策略都不同，得结合自己的拓扑去扫。另外，即便救回来之后，拥塞试验的 P90 首 token 仍接近一分钟——它能挡住过载坍塌，想稳住生产 SLO 还得靠容量规划和准入控制。

## 2. 分段分词：首 token 快了，模型生成没变快

DeepSeek 专用的 prompt 编码路径原来绕过了快速 tokenizer 设置。[PR #48928](https://github.com/sgl-project/sglang/pull/48928) 的做法是按特殊 token 边界拆开，文本片段走快速编码，再拼回同一串 token ID。这条路径最怕拼接改变 token 序列——只要差一个 ID，模型输入和前缀缓存键都会跟着错；作者报告同输入的 token ID 对照检查已通过。

| 并发 | 原平均 TTFT | 分段编码平均 TTFT |
|---:|---:|---:|
| 4 | 250.88 ms | 132.11 ms |
| 8 | 226.85 ms | 116.47 ms |
| 16 | 267.77 ms | 146.39 ms |
| 32 | 301.83 ms | 156.75 ms |
| 64 | 369.51 ms | 236.06 ms |

测试环境是 4×B300、TP4、AgentX，每档预热后单跑 15 分钟，模拟投机接受长度同样设为 3.51。平均 TTFT 降了 36.11%–48.66%，输出吞吐留在基线 ±1% 以内——它省的是进 GPU 之前的延迟，生成阶段速度原地不动。

并发 8 少掉的 110.38 ms 量的是整条首 token 路径的端到端差值，而非单独的 CPU 分词耗时。前缀缓存越热，GPU 实际要算的 Prefill 越少，分词、排队和数据搬运在 TTFT 里的占比就越大。上线排查时，建议把请求入口、分词结束、调度入队、GPU Prefill 和首 token 回包五个阶段分开打点，这样一眼就能定位时间卡在 CPU 还是 GPU。

## 3. Paged Experts：SSD 加的是权重容量，不是 KV 容量

此前专家常驻锁页主机内存，运行时按需拷进有限的 GPU 槽位。新方案给每层专家建磁盘文件，主机只留其中一部分。MoE 路由选出本层需要的专家后，主机命中的直接拷到 GPU 槽；只在磁盘上的，先读进锁页主机行再拷。在捕获的 Decode 中，CPU 读盘线程可以和主机命中拷贝并行，不过本层计算仍要等缺失专家全部就绪。由于文件存的是不可变权重，淘汰时直接丢弃，省去了写回。这条路径走的是「SSD → 锁页主机内存 → GPU 槽位」的权重换入，和 GDS 直读 HBM、SSD KV 前缀卸载是两回事。[磁盘专家层 #49195](https://github.com/sgl-project/sglang/pull/49195) · [缓存文件 #48642](https://github.com/sgl-project/sglang/pull/48642)

| DeepSeek-V4-Flash-0731，作者配置 | 结果 |
|---|---|
| 检查点 / 专家文件 | 167 GB / 137.1 GiB（对象与单位不同） |
| 设备 / 主机 | RTX 5070 Ti 16 GB / 62 GB RAM |
| 每层常驻主机的专家 | 71 / 256（常驻比例，区别于请求实际命中率） |
| Decode / 约 1.5K token 自然 prompt 的 TTFT | 13.8–14.1 tok/s / 8.5 s |
| 首次建文件的 load_model / 之后加载 | 288.9 s / 81–82 s |

这组 62 GB 内存原本装不下旧路径所需的专家，没有可用的旧速度基线，它解决的是从无到有。设备侧缓存命中时，请求全程绕过 SSD。

做容量规划，可以先算每层每步**去重后的 SSD 专家数 × 单个专家权重字节数**，再去实测 SSD 读队列、页缓存命中、主机到 GPU 带宽和本层实际暴露的等待时间。SSD 标称顺序读带宽用来估算 Decode 意义不大。另外别以为拉大批量就更划算：不同请求触发的专家集合往往更分散，每步要搬的独立专家反而可能增加。

## 4. 升级怎么验：别把 1.0、Rust 和性能优化同时换

据[官方升级说明](https://github.com/sgl-project/sglang/releases/tag/v1.0.0#upgrading-from-05)，旧网关已由 sgl-router 接替，Rust HTTP 前端仍是默认关闭的实验项，部分旧启动参数被移除，管理接口改为独立权限。我会把升级拆开做：先锁死模型、KV 数据类型、路由策略和请求回放，在现有前端上验证 1.0 本身，过关后再单独测新路由或实验前端。验证基准至少覆盖三类场景：

1. **高复用突发流量**：扫一遍 P/D 配比和准入阈值，把两边排队长度、device/L3 命中率、恢复字节数和 P90/P99 TTFT 都记下来，分清改进来自过载恢复还是常态提速。
2. **长热前缀与长冷前缀**：先核对 token ID 一致性，再分开看 CPU 入口耗时和 GPU 时间，同时盯住输出速率，别为了压低首 token 把后半段生成拖慢。
3. **内存装不下的单卡模型**：分别测冷启动、热启动和持续 Decode，按步记录磁盘缺失数、读延迟和超时。在相同 SLO 下对比合格输出吞吐，才能算出 SSD 换来的到底是多少可用服务。

SGLang 1.0 真正的价值在于把这三个藏在 GPU 之外的可量化旋钮摆上了台面。动手前先量出时间花在哪一段、容量差在哪里，再决定改调度、CPU 前处理，还是存储层。
