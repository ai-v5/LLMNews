---
title: "KV 直接写 SSD：读盘少一半，为什么首字反而更慢？"
date: 2026-12-14T05:29:00+08:00
summary: "用 Mooncake 的 128K 回放实验，拆开 KV 放置、批量写盘、设备恢复和两种尾时延。"
section: explainer
label: "推理系统"
tags: [Mooncake, KV Cache, SSD]
demo: false
sources:
  - title: "Mooncake RFC #6420"
    url: "https://github.com/kvcache-ai/Mooncake/issues/6420"
  - title: "Mooncake PR #6421"
    url: "https://github.com/kvcache-ai/Mooncake/pull/6421"
  - title: "Flat Peer DRAM–SSD RFC #6197"
    url: "https://github.com/kvcache-ai/Mooncake/issues/6197"
editorial_version: v2
last_modified_at: '2026-12-26'
---


## 两列方向相反的数字

Mooncake 的新提案让一部分 KV 缓存绕过长期驻留的 DRAM 池，由写入端批量落到自己的 NVMe 上。同一组 128K 前缀回放里，作者报告 SSD 物理读量几乎减半，流式输出的 P99 token 间隔明显缩短，可 **P99 首字从 19.3 秒涨到了 35.4 秒**。

这组数据有意思的地方在于，它把两种等待拆开了：请求开始前要等缓存恢复，生成过程中怕的是 I/O 干扰拖出长停顿。优化了后者，前者可能变差。

[RFC #6420](https://github.com/kvcache-ai/Mooncake/issues/6420) 和 [第一个 PR #6421](https://github.com/kvcache-ai/Mooncake/pull/6421) 于北京时间 12 月 13 日 23:39 公开。核验截止 12 月 14 日 05:29，北京时间；PR 仍开放。下文是单节点作者报告，不是已发布功能说明。

## 放置、写盘、搬运是三件事

![缓存写入策略、主机暂存、NVMe 与恢复数据流]({{ '/assets/mooncake-direct-ssd-kv-tail.svg' | relative_url }})

1. **放哪里：** 第一个 PR 的可选模式对具备本地磁盘的写入端，把单副本 KV 写请求选址到写入端的 LOCAL_DISK。条件不满足就走既有路径，默认行为不变。这里“零 DRAM”指不建长期 KV DRAM 池，并非主机不用内存。
2. **怎么写：** 实验设备上的 KV 可以先批量搬到锁页主机缓冲，再把多个键写进本地磁盘桶，最后统一登记完成或撤销。文件格式保持不变，这是提案的兼容设计。此前逐键成桶和额外 RPC 会拖慢初次填充；批写解决的是这部分工作，不等于已经缩短每个请求的恢复时延。
3. **怎么读：** 整套 RFC 还提出跨盘并行、同进程读快路、批量设备搬运、以及读优先的写节流。NVMe 读进缓冲之后，数据还得交付到设备、准备就绪，解码才能用。这些路径不是 GPU/NPU 自己发起 SSD I/O 的实测，也不是 cuFile/GDS 验证。RFC 的整套测试数据不能当成第一条 PR 单独的收益。

[Flat Peer DRAM–SSD RFC #6197](https://github.com/kvcache-ai/Mooncake/issues/6197) 把 DRAM 和 SSD 当作写入时可选的同级落点；#6420 的重点则是去掉长驻 DRAM 池的本地 SSD 路径。两者可能共用一套本地批量写入与提交接口，是否留热 KV 在 DRAM 则由上层策略决定。这个共用点是工程推断，不是项目决定。

## 数据：同样三块盘，首字和流式尾部反向变化

作者在单节点 **8× Ascend 950DT** 上跑 MiniMax-M3-MXFP8，TP4/DP2/EP8，客户端并发 16，64 个会话；每条请求 131,072 token 前缀、128 token 后缀、1,024 token 输出。下表对比原有分层方案（512 GiB DRAM 池）和三盘 SSD-only 的第二次运行（长驻池 0 GiB），两边都用三块盘。数据取自 [RFC 原表](https://github.com/kvcache-ai/Mooncake/issues/6420)。

| 指标 | 原有分层 | SSD-only R2 |
|---|---:|---:|
| 物理 NVMe 读量 | 1,435.12 GiB | 732.80 GiB |
| 冷填充耗时 | 299.84 s | 362.49 s |
| 回放耗时 | 156.13 s | 150.60 s |
| 平均输出吞吐（作者口径） | 419.76 tok/s | 435.18 tok/s |
| P99 首 token，TTFT | 19.315 s | 35.449 s |
| P99 token 间隔，ITL | 91.16 ms | 35.15 ms |

按表换算：物理读量少约 49%，P99 ITL 低约 61%；P99 TTFT 却高约 84%，冷填充也更慢。吞吐只高约 3.7%。这不是一项改动的因果对照：两组同时改变预取、池大小及多个实现。另一个提示是，两盘候选臂的 P99 TTFT 是 **14.284 s**，但 P99 ITL 是 **68.15 ms**，填充是 **391.30 s**。不能用某一个平均值给磁盘数排名。

作者认为 DP2 路由不均可能是三盘长尾的原因，但没有用固定的均衡路由重跑来证实。首字时间里可能叠着排队、缓存物理读取、拷贝、恢复完成、尾部重算好几个阶段，光看读盘总量定位不到慢在哪一段。另外，这里的 P99 来自一批数量有限的请求。

## 怎么验收，才知道该优化哪一段

- **隔离策略。** 固定 trace、DP 路由、磁盘、写入持久性、并发、填充与回放顺序以及实际占用。先单独扫预取，再比较原分层、SSD-only、DRAM/SSD 写时分流三种方案；通用的批写和读取优化尽量每组都上。GDS 和 host staging 另设一组对照。
- **拆开时间线。** 每个请求记录排队、首次 I/O 提交、磁盘完成、设备拷贝完成、第一层数据就绪和首 token；同时量实际读写字节、各 DP rank 的负载和逐层恢复等待。等盘接近稳态占用再测混合读写，空盘填充代表不了长期运行。
- **正确性和体验一起算。** 断电或进程重启后，分别验证能否发现、能否正确恢复；用固定后缀比对 token 和 logprob，再统计 TTFT、流式时延、输出正确性同时达标的请求，算合格吞吐。缓存命中、SSD 读完、平均 TPS 高，都只是中间指标，服务合格要看合格吞吐。

**结论：** 若瓶颈是长驻 DRAM 容量，SSD-only 值得做对照；若最重视首字，就先验收恢复队列和 DP 路由，不能只盯更低的读放大。最终选型，要在同一目标负载下把两种尾时延都测出来。
