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
layout: post
lang: zh-CN
version_of: /2026/12/14/mooncake-direct-ssd-kv-tail/
permalink: /2026/12/14/mooncake-direct-ssd-kv-tail/v1/
alternate: /en/2026/12/14/mooncake-direct-ssd-kv-tail/v1/
---

## 先看最反直觉的两列

Mooncake 新提案想让部分 KV 缓存跳过**长期驻留的 DRAM 池**，由写入端批量落到自己的 NVMe。在同一组 128K 前缀回放里，作者报告 SSD 读取量几乎减半，流式输出的 P99 token 间隔显著变短，但 **P99 首字从 19.3 秒拉长到了 35.4 秒**。这组数据值得看，因为它把两种等待分开了：请求启动前要等缓存恢复，生成期间则怕 I/O 干扰拖出长停顿。

[RFC #6420](https://github.com/kvcache-ai/Mooncake/issues/6420) 和 [第一个 PR #6421](https://github.com/kvcache-ai/Mooncake/pull/6421) 于北京时间 12 月 13 日 23:39 公开。核验截止 12 月 14 日 05:29，北京时间；PR 仍开放。下文是单节点作者报告，不是已发布功能说明。

## 写入、放置和数据搬运是三件事

![缓存写入策略、主机暂存、NVMe 与恢复数据流]({{ '/assets/mooncake-direct-ssd-kv-tail.svg' | relative_url }})

1. **放哪里：** 第一个 PR 的可选模式对具备本地磁盘的写入端，把单副本 KV 写请求选址到写入端的 LOCAL_DISK。不满足条件时仍有既有路径，默认行为不改。这里“零 DRAM”指不建长期 KV DRAM 池，并非主机不用内存。
2. **怎么写：** 实验设备上的 KV 可以先批量搬到锁页主机缓冲，再把多个键写进本地磁盘桶，最后统一登记完成或撤销。文件格式不变是提案的兼容设计。此前逐键成桶和额外 RPC 会拖慢初次填充；批写解决的是这部分工作，不等于已经缩短每个请求的恢复时延。
3. **怎么读：** 整套 RFC 还提出跨盘并行、同进程读快路、批量设备搬运、以及读优先的写节流。NVMe 读入后的缓冲仍要交付给设备，准备好后解码才能使用。这些路径不是 GPU/NPU 自己发起 SSD I/O 的实测，也不是 cuFile/GDS 验证。RFC 的整套测试数据不能当成第一条 PR 单独的收益。

[Flat Peer DRAM–SSD RFC #6197](https://github.com/kvcache-ai/Mooncake/issues/6197) 把 DRAM 和 SSD 当作写入时可选的同级落点；#6420 重点是取消长驻 DRAM 池的本地 SSD 路径。两者可能共用一套本地批量写入与提交接口，是否留热 KV 在 DRAM 则由上层策略决定。这个共用点是工程推断，不是项目决定。

## 数据：同为三盘，首字和流式尾部向相反方向走

作者在 **8× Ascend 950DT** 单节点上跑 MiniMax-M3-MXFP8，TP4/DP2/EP8，客户端并发 16，64 个会话；每条 131,072 token 前缀、128 token 后缀、1,024 token 输出。以下对比原有分层方案（512 GiB DRAM 池）和三盘 SSD-only 第二次运行（0 GiB 长驻池）。两个方案都用三块盘。数据来自 [RFC 原表](https://github.com/kvcache-ai/Mooncake/issues/6420)。

| 指标 | 原有分层 | SSD-only R2 |
|---|---:|---:|
| 物理 NVMe 读量 | 1,435.12 GiB | 732.80 GiB |
| 冷填充耗时 | 299.84 s | 362.49 s |
| 回放耗时 | 156.13 s | 150.60 s |
| 平均输出吞吐（作者口径） | 419.76 tok/s | 435.18 tok/s |
| P99 首 token，TTFT | 19.315 s | 35.449 s |
| P99 token 间隔，ITL | 91.16 ms | 35.15 ms |

按表换算，物理读量少约 49%，P99 ITL 低约 61%；P99 TTFT 却高约 84%，冷填充也更慢。吞吐只高约 3.7%。这不是一项改动的因果对照：两组同时改变预取、池大小及多个实现。另一个提示是，两盘候选臂的 P99 TTFT 是 **14.284 s**，但 P99 ITL 是 **68.15 ms**，填充是 **391.30 s**。不能用某一个平均值给磁盘数排名。

作者提到 DP2 路由不均可能解释三盘的长尾，但没有固定均衡路由重跑来证实。首字也可能包含队列等待、缓存物理读取、拷贝、恢复完成、尾部重算等多个阶段。只看读盘总量，无法确认慢在其中哪一段，P99 也只是这批有限请求的尾部统计。

## 怎么验收，才能知道该优化哪一段

- **隔离策略：** 固定 trace、DP 路由、磁盘、写入持久性、并发、填充与回放顺序和实际占用。先只改预取，再比较原分层、SSD-only、DRAM/SSD 写时分流；通用批写、读取优化尽量给每组同样跑。GDS 对 host staging 另设对照。
- **拆开时间线：** 每请求抓排队、首次 I/O 提交、磁盘完成、设备拷贝完成、第一层数据就绪和首 token；同时量实际读/写字节、各 DP rank 负载和层级恢复等待。稳态盘接近满载时再做混合读写，不拿空盘填充代替长期运行。
- **把正确性和体验放一起：** 断电或进程重启后的可发现与可恢复分别验证；固定后缀对比 token 和 logprob，并用同一请求同时达标的 TTFT、流式时延和输出正确性计算合格吞吐。不把缓存找到、SSD 读取结束或平均 TPS 当作服务合格。

**结论：** 若瓶颈是长驻 DRAM 容量，SSD-only 值得做对照；若最重视首字，就先验收恢复队列和 DP 路由，不能只盯更低的读放大。实际选型还需要在同一目标负载下测出两种尾时延。
