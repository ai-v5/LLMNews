---
title: "AI 日报｜显存生命周期、KV 搬运与长上下文 MTP"
date: 2026-12-30T05:35:00+08:00
summary: "最新公开工程工作把推理竞争推向安全、明确且可恢复的状态搬运。"
section: daily
label: "AI 动态"
tags: [推理, KV缓存, NIXL, MTP, PD分离]
demo: false
sources:
  - title: "vLLM PR #78832"
    url: "https://github.com/vllm-project/vllm/pull/78832"
  - title: "vLLM issue #78793"
    url: "https://github.com/vllm-project/vllm/issues/78793"
  - title: "vLLM PR #78816"
    url: "https://github.com/vllm-project/vllm/pull/78816"
  - title: "SGLang PR #62652"
    url: "https://github.com/sgl-project/sglang/pull/62652"
  - title: "SGLang RFC #62681"
    url: "https://github.com/sgl-project/sglang/issues/62681"
  - title: "SGLang issue #62859"
    url: "https://github.com/sgl-project/sglang/issues/62859"
editorial_version: v2
---
过去 24 小时的主线落在状态搬运边界：显存何时能复用，长 prompt 能否少做 draft 计算，P/D 能否容纳不同 KV 格式。截点是北京时间 12 月 30 日 05:35，数字来自公开 PR 和 issue。

## NIXL 还在写，下一块显存已经复用

vLLM PR #78832 修复 sharded NIXL transfer 的接收 arena 生命周期。issue #78793 的 CUDA/NIXL 复现中，读超时后释放 arena，下一次分配复用了同一地址，**128 MiB** tensor 被旧 RDMA READ 覆盖，达到 **134,217,728 / 134,217,728 bytes（100%）**；unpin 从 **0.05 ms** 变为 **0.11 ms**，修复后损坏字节为 **0**。PR 测试为 **26 passed in 15.92s**，新增 **7** 个用例，单个故障用例耗时 **0.31–0.61s**。来源：[PR](https://github.com/vllm-project/vllm/pull/78832) · [issue](https://github.com/vllm-project/vllm/issues/78793)。

## direct FS 压低 KV FileOp 开销

PR #78816 一次性转换 pointers、sizes，并缓存 tensor 文件位置，FileOp 顺序和字节数保持不变。

| Transfer | Before (ms) | After (ms) | Change |
|---|---:|---:|---:|
| 256 tokens, 32 tensors, 1 block per file | 0.20 | 0.08 | -59% |
| 8K tokens, 32 tensors, 1 block per file | 6.98 | 3.03 | -57% |
| 32K tokens, 32 tensors, 1 block per file | 29.41 | 14.22 | -52% |
| 32K tokens, 32 tensors, 4 blocks per file | 22.79 | 11.64 | -49% |
| 3 groups of 16K tokens, 16 tensors each, 2 blocks per file | 20.13 | 10.30 | -49% |

这是一次 _submit_io CPU 时间，不是端到端吞吐；作者还核对 **6000** 次随机 transfer 的 ops、顺序、路径和字节数。来源：[vLLM PR #78816](https://github.com/vllm-project/vllm/pull/78816)。

## Last-token prefill 去掉重复 MTP 工作

SGLang PR #62652 自动为合格 batch 选择 Qwen MTP last-token prefill：prompt token 仍写入 draft KV，attention 和 FFN 只处理最后 token。FP8 prototype 使用 Qwen3.8-27B、H20、GPQA Diamond、EvalScope 1.16.0，**198** 道题、temperature **0**、top-p **1**、最大输出 **81,920** tokens、并发 **24**；两条路径均为 **178 / 198**、**89.90%**，达到上限为 **2** 和 **1**，64K/128K 配对为 **38/38**，短序列为 **101/108**。

| Input | Concurrency | TTFT regular → optimized | TTFT delta | TPOT regular → optimized | TPOT delta |
|---|---:|---:|---:|---:|---:|
| 64K | 1 | 21.22 → 20.67 s | −2.59% | 5.742 → 5.745 ms | +0.04% |
| 64K | 8 | 97.32 → 94.51 s | −2.88% | 1176.61 → 1141.54 ms | −2.98% |
| 128K | 1 | 54.82 → 53.03 s | −3.26% | 7.269 → 7.261 ms | −0.11% |
| 128K | 8 | 249.89 → 239.65 s | −4.10% | 3075.43 → 2948.39 ms | −4.13% |

这些是 prototype arithmetic mean；量化 draft 仍回退 regular prefill。来源：[SGLang PR #62652](https://github.com/sgl-project/sglang/pull/62652)。

## P/D wire format 变成显式 metadata

SGLang RFC #62681 把 staging buffer 定义成格式无关的 byte transport，由 prefill converter 处理 fp8 blockwise scale、bf16、packed MLA、plain rows、NHD/HND、Mamba/KDA state、sparse index cache 和 indexer tail。控制面、page/credit 模型和 transport engine 保留，wire representation、layout 和 state component 改由 metadata 描述。RFC 仍无性能数据。来源：[SGLang RFC #62681](https://github.com/sgl-project/sglang/issues/62681)。

## checkpoint 让请求具备迁移能力

SGLang issue #62859 讨论在安全点暂停请求，保存 KV cache、model/sampling state、token progress 和已生成但未发出的 token，再在同实例、进程、GPU或另一台机器恢复。路线覆盖同 GPU pause/resume、跨进程 checkpoint、GPU migration 和 llm-d 过载迁移，当前仍是 feature request。来源：[SGLang issue #62859](https://github.com/sgl-project/sglang/issues/62859)。

## 系统信号

推理系统的下一轮效率，取决于状态能否同时做到快、稳、可恢复。
