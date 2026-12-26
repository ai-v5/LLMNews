---
title: "SGLang 1.0：推理卡在排队、分词，还是内存？"
date: 2026-12-06T05:34:00+08:00
summary: "拆开三个独立改动：高并发下保护前缀，快速分词缩短首 token 延迟，SSD 加载专家让原来装不下的模型能跑。"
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
layout: post
lang: zh-CN
version_of: /2026/12/06/sglang-1-0-inference-bottlenecks/
permalink: /2026/12/06/sglang-1-0-inference-bottlenecks/v1/
alternate: /en/2026/12/06/sglang-1-0-inference-bottlenecks/v1/
---

SGLang 1.0 最值得看的是三处原本不在 GPU 算子计时里的瓶颈：请求排队时丢了显存里的前缀，送进 GPU 前花太久做分词，或者模型专家根本装不进内存。**这三处改动分别改善拥塞恢复、首 token 延迟和可部署容量。不能把 59%、49% 和 14 tok/s 拼成一套性能结果。**

资料截止：北京时间 12 月 6 日 05:34。[1.0.0 正式版发布](https://github.com/sgl-project/sglang/releases/tag/v1.0.0)于北京时间 12 月 5 日 06:25，下文几个底层改动先于发布合入。数据来自发布说明和对应 PR，我们没有重跑。

![SGLang：排队前缀的 LRU 刷新、CPU 分段分词和 SSD 专家权重的三条数据路径]({{ '/assets/sglang-1-0-inference-bottlenecks.svg' | relative_url }})

## 1. P/D 分离：为什么 Decode 忙，Prefill 却越跑越慢？

在这个实现里，Prefill worker 上的请求先等 Decode 侧预留接收 KV 所需的资源，等到了才进入后续 Prefill 调度。普通等待队列会刷新已有前缀的 LRU 时间，但预备队列漏了这一步。于是高并发时形成反馈：**Decode 满 → 请求在预备队列驻留变长 → 同会话前缀被逐出 GPU → 从外部缓存恢复更多 KV → Prefill 供给变慢。** 即便路由命中原 worker，也不能保证缓存还在。改动是在既有调度刷新中额外触碰队列里的设备缓存条目，改变谁先被逐出，不在这一步额外分配缓存或读取外部层。[PR #46812](https://github.com/sgl-project/sglang/pull/46812)

| 对照指标 | 原路径 | 加入刷新 |
|---|---:|---:|
| 预备队列项 / Prefill rank，P50 / P90 | 320 / 402 | 178 / 254 |
| 输入 token 由设备 radix 缓存服务的比例 | 20.5% | 73% |
| 输入 token 由 Mooncake L3 服务的比例 | 74% | 22% |
| 首 token 延迟，P50 / P90 | 60 / 147 s | 31.5 / 59.8 s |
| 吞吐，相对同次基线 | 1.00× | 1.59× |

边界：GB300、FP4 DeepSeek-V4.1-Flash、9 个 DEP2 Prefill worker + 1 个 DEP16 Decode worker、7,480 会话、20 分钟回放、Mooncake L3、模拟投机接受长度 3.51，且前端放宽了准入限制。健康对照改用 10 个 DEP2 Prefill worker、6,400 会话及默认准入，队列 P90 只有 4，吞吐差 −2.5%、P90 交互速率 +1.8%，作者判断基本持平。两组配置不同，不能由此反推出发生雪崩的精确会话阈值；关键是**存活前缀工作集逼近容量时，排队时间能否跨过缓存留存时间**。即使恢复后，这个拥塞试验的 P90 首 token 仍是近一分钟，不是满足生产 SLO 的证明。

## 2. 分段分词：首 token 快了，模型生成没变快

DeepSeek 的专用 prompt 编码路径原来绕过快速 tokenizer 设置。分段方案在特殊 token 的边界上拆开，文本片段走快速编码，再拼回同一串 token ID。工程风险是拼接后一旦改变 token 序列，模型输入和前缀缓存键都可能变；作者报告同输入的 token ID 对照通过。[PR #48928](https://github.com/sgl-project/sglang/pull/48928)

| 并发 | 原平均 TTFT | 分段编码平均 TTFT |
|---:|---:|---:|
| 4 | 250.88 ms | 132.11 ms |
| 8 | 226.85 ms | 116.47 ms |
| 16 | 267.77 ms | 146.39 ms |
| 32 | 301.83 ms | 156.75 ms |
| 64 | 369.51 ms | 236.06 ms |

4×B300、TP4、AgentX，每档预热后跑一次 15 分钟，模拟接受长度同为 3.51。平均 TTFT 减少 36.11%–48.66%，而输出吞吐在基线 ±1% 内。并发 8 节省 110.38 ms 是**整个首 token 路径**的差，不是直接测得的 CPU 分词时间。缓存前缀越热，GPU 少做的 Prefill 越多，分词、排队和数据搬运就越容易浮出水面。上线排查应把请求入口、分词结束、调度入队、GPU Prefill 和首 token 回包分开打点。

## 3. Paged Experts：SSD 加的是权重容量，不是 KV 容量

此前专家放在锁页主机内存，再按需拷到 GPU 的有限专家槽位。新路径给每层专家做磁盘文件，常驻主机的仅是其中一部分。MoE 路由决定本层需要哪些专家；若主机装着就拷到 GPU 槽，若只有磁盘有，就先读到锁页主机行再拷。在捕获的 Decode 中，CPU 读盘线程和主机命中拷贝可以同时工作，但本层计算要等缺失专家就绪。文件已存着不可变权重，被淘汰的权重无需写回。这不是 GDS 直读 HBM，也不是 SSD KV 前缀卸载。[磁盘专家层 #49195](https://github.com/sgl-project/sglang/pull/49195) · [缓存文件 #48642](https://github.com/sgl-project/sglang/pull/48642)

| DeepSeek-V4-Flash-0731，作者配置 | 结果 |
|---|---|
| 检查点 / 专家文件 | 167 GB / 137.1 GiB，口径与单位不同 |
| 设备 / 主机 | RTX 5070 Ti 16 GB / 62 GB RAM |
| 每层留在主机的专家 | 71 / 256，不等于请求的实际命中率 |
| Decode / 自然约 1.5K token prompt 的 TTFT | 13.8–14.1 tok/s / 8.5 s |
| 首次建文件的 load_model / 之后加载 | 288.9 s / 81–82 s |

这组主机内存原来装不下该路径所需专家，因而没有可用的「以前多少 tok/s」基线。设备侧缓存命中时也不需要走 SSD。做容量规划可先算每层每步**去重后的 SSD 专家数 × 每个专家权重字节数**，再实测 SSD 读队列、页缓存命中、主机到 GPU 带宽和该层实际等待；不能拿 SSD 顺序读宣传值直接算 Decode。批量变大不保证更合算：不同请求的专家集合可能更分散，需要搬的独立专家也会更多。

## 4. 升级怎么验：别把 1.0、Rust 和性能优化同时换

[官方升级说明](https://github.com/sgl-project/sglang/releases/tag/v1.0.0#upgrading-from-05)说明旧网关由 sgl-router 替代，Rust HTTP 前端仍是默认关闭的实验项；部分旧启动参数被移除，管理接口使用独立权限。我的建议是先保持模型、KV 数据类型、路由策略和请求回放一致，在现有前端上验证升级，再单独测试新路由或实验前端。基准至少要有三类：

1. **高复用突发流量**：扫 P/D 配比与请求准入，记录两边排队、device/L3 命中、恢复字节和 P90/P99 TTFT，看解决的是拥塞还是正常工况。
2. **长热前缀和长冷前缀**：既看 token ID 一致，也分开看 CPU 入口与 GPU 时间；同时约束输出速率，防止为了首 token 把后半段拖慢。
3. **内存不够的单卡模型**：分别测冷启动、热启动和连续 Decode，持续记录每步磁盘缺失、读延迟和超时。只有在相同 SLO 下比较合格输出吞吐，才知道容量换来了多少可用服务。

**结论：** 1.0 的价值不是所有负载都变快，而是暴露出三个可独立量化的工程旋钮。先找到时间花在哪一段，再决定改调度、CPU 前处理还是存储层。
