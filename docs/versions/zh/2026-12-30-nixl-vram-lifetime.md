---
title: "NIXL 读超时如何变成 128 MiB 显存静默损坏"
date: 2026-12-30T05:35:00+08:00
summary: "公开 issue 和修复 PR 暴露了 sharded weight transfer 的生命周期缺口：RDMA READ 未结束，接收 arena 已被复用。"
section: explainer
label: "推理系统解读"
tags: [vLLM, NIXL, RDMA, 显存, Weight Transfer]
demo: false
sources:
  - title: "vLLM issue #78793"
    url: "https://github.com/vllm-project/vllm/issues/78793"
  - title: "vLLM PR #78832"
    url: "https://github.com/vllm-project/vllm/pull/78832"

layout: post
lang: zh-CN
version_of: /2026/12/30/nixl-vram-lifetime/
permalink: /2026/12/30/nixl-vram-lifetime/v1/
alternate: /en/2026/12/30/nixl-vram-lifetime/v1/
translated_on: "2026-12-30"
layout: post
lang: zh-CN
version_of: /2026/12/30/nixl-vram-lifetime/
permalink: /2026/12/30/nixl-vram-lifetime/v1/
alternate: /en/2026/12/30/nixl-vram-lifetime/v1/
translated_on: "2026-12-30"

---
NIXL 的这个故障把超时变成了数据完整性事故：未完成的 RDMA READ 没被回收，接收 arena 却回到 PyTorch allocator；下一次分配复用同一地址后，旧传输覆盖新 tensor。公开复现里，**128 MiB** 的 **134,217,728 / 134,217,728 bytes（100%）** 被改写。

## arena 在读结束前被释放

NIXLConsumerAPI.get() 为 bucket 启动异步 READ，把 handle 放进局部列表。size mismatch、peer failure 或 stall timeout 触发异常时，剩余 handle 没有 drain 或 release。恢复路径调用 _drop_plan()，unpin 后释放 arena；deregister_memory() 约 **0.05 ms** 就返回，allocator 重新发出同一地址，旧 READ 继续写。

## 复现环境把风险钉死

issue #78793 使用 NVIDIA RTX PRO 5000 72GB Blackwell、driver 580.126.09、CUDA 13.0、Python 3.12.13、PyTorch 2.14.0+cu130 和真实 C++ NIXL UCX backend。读先 stall，再调用 _drop_plan()，随后申请同地址的 victim tensor。

| Run | reused_ptr | unpin_ms | corrupted_bytes | bytes_overwritten_with_0x5A |
|---|---|---:|---:|---:|
| Unmodified upstream | True | 0.05 | 134217728 | 134217728 |
| With --verify-fix | True | 0.11 | 0 | 0 |

作者记录 **134,217,728 / 134,217,728 bytes（100% of the 128 MiB）** 被覆盖；线上可能只表现为后续随机错误，也可能没有 CUDA warning，IB/RoCE 还可能出现 IBV_WC_LOC_PROT_ERR。

## PR #78832 把所有权交还传输状态

修复先验证 bucket size，再发 READ；失败或超时后保留未完成 handle，等待并释放，再清理 _pulls。unpin() 与 close() 等待读完成；传输一直不结束时，arena 和 agent 留到进程结束。

测试为 **26 passed in 15.92s**，新增 **7** 个用例，单个用例耗时 **0.31–0.61s**。修复复现中 reused_ptr 仍为 True，但 corrupted_bytes 和 bytes_overwritten_with_0x5A 都是 **0**，unpin 约 **0.11 ms**。

## finally 还不够

finally 能安排 handle 清理，却无法保证 PROC DMA 已停止。传输完成前，buffer 不能回到通用 allocator；没有 cancel 语义时，就等待、隔离或长期持有 arena。代价是永远不结束的 read 可能泄漏 arena，资源泄漏仍比静默覆盖 live tensor 容易监控。

## 生产验收要覆盖清理路径

测试 size mismatch、peer failure、stall timeout、close/re-init 和正常同步，检查活跃 DMA、memory registration 与 allocator reuse。还应写入 sentinel，统计 handle、arena 保留量和 allocator reuse，并覆盖 UCX、IB/RoCE 和跨 GPU。这个 issue 把异步清理竞态变成了可复现的 **128 MiB** 完整性测试。

来源：[vLLM issue #78793](https://github.com/vllm-project/vllm/issues/78793)；[vLLM PR #78832](https://github.com/vllm-project/vllm/pull/78832)。
layout: post
lang: zh-CN
version_of: /2026/12/30/nixl-vram-lifetime/
permalink: /2026/12/30/nixl-vram-lifetime/v1/
alternate: /en/2026/12/30/nixl-vram-lifetime/v1/
translated_on: "2026-12-30"
