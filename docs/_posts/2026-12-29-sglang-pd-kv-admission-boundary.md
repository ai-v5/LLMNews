---
title: "PD 解码的 8,192-token 池为何会被 7,800-token prompt 卡死"
date: 2026-12-29T05:35:00+08:00
summary: "SGLang 的公开复现显示，一次 KV admission 预算重复计算，就能让后面的请求一起等 298 秒。"
section: explainer
label: "推理系统解读"
tags: [SGLang, PD分离, KV缓存, 调度]
demo: false
editorial_version: v2
sources:
  - title: "SGLang issue #62240"
    url: "https://github.com/sgl-project/sglang/issues/62240"
---

SGLang 的这个故障把一个调度细节放大成整队列事故：Decode KV pool 设为 8,192 tokens 时，7,800-token prompt 会让后面的短请求等 298 秒。问题落在 admission 账本，不在 GPU 算力或网络。

来源是 2026 年 12 月 27 日公开的 issue #62240。作者使用 NVIDIA L4、一个 GPU、Mooncake TCP 和 v1.0.1；本站没有复跑。

## 7,600 能跑，7,800 把队列堵住

Prefill/Decode 分离服务使用 Qwen/Qwen3-0.6B，Decode pool 8,192 tokens。长请求之后跟 10 个短请求，每个短请求是 100 prompt tokens、20 output tokens。

| 版本与输入 | 长请求 | 短请求 |
| --- | --- | --- |
| v1.0.1，7,600 tokens | 1.4 s | 0.3 s 内全部完成 |
| v1.0.1，7,800 tokens | HTTP 504，300 s | 298 s 无响应 |
| with the fix，7,800 tokens | 1.1 s | 0.3 s 内全部完成 |
| v1.0.1，20,000 tokens，allow-auto-truncate | HTTP 504，300 s | 298 s 无响应 |
| with the fix，20,000 tokens，裁到 8,186 tokens | 2.4 s | 0.6 s 内全部完成 |

卡住后单独发短请求，仍能在 0.5 s 内恢复，GPU 并没有坏掉。

## 重复预留把请求推过池边界

公开 issue 把根因指向 DecodePreallocator 的 admission_tokens 计算。当前逻辑把 prompt 和完整的 512-token reserve 相加；intake 却已经按 max_new_tokens 调整过输出空间。

7,600 + 512 = 8,112，可以进入 8,192-token pool；7,800 + 512 = 8,312，越过池容量。move_preallocated 停在这个请求上，队列里的短请求也被挡住。

issue 给出的修复式是：min(reserve, max_new_tokens - len(output_ids))。它只为请求仍可能写出的 token 留空间，避免同一份输出预算被两处重复计算。

这类故障尤其容易被平均值掩盖：正常请求的吞吐看起来没有异常，但队首请求的预算判断会决定后续请求是否有机会进入执行阶段。因此，压测不能只测单个长请求，还要观察它对邻近请求的影响。

修复建议的核心不是把池子简单做大，而是让每个阶段只为自己负责的未来工作预留空间。这样既减少无谓占用，也让准入状态与真正的生成进度保持一致。

这类故障尤其容易被平均值掩盖：正常请求的吞吐看起来没有异常，但队首请求的预算判断会决定后续请求是否有机会进入执行阶段。因此，压测不能只测单个长请求，还要观察它对邻近请求的影响。

修复建议的核心不是把池子简单做大，而是让每个阶段只为自己负责的未来工作预留空间。这样既减少无谓占用，也让准入状态与真正的生成进度保持一致。

本篇同时保留 v1 与 v2 两个版本，方便读者逐项核对复现条件与结论。

## 这不是“池满”，而是队首阻塞

即使 pool 实际为空，边界请求仍会卡住，因为阻塞点是 admission 公式。线上真正应该记录的是 admission reject、队首阻塞、P99 TTFT、队列等待和 pool 剩余量。

验收至少要覆盖 7,600、7,800、8,192 附近，以及 20,000-token auto-truncate；长请求后固定跟 10 个短请求，还要改变 max_new_tokens 与已生成 output_ids。

## 附录保留所有公开数字与环境

Issue 于 2026 年 12 月 27 日打开；Decode pool 是 8,192 tokens，触发窗口是距离池大小 512 tokens 以内。短请求为 100 prompt tokens、20 output tokens，共 10 个。v1.0.1 的 7,600-token 长请求是 1.4 s，7,800-token 长请求是 HTTP 504 后 300 s；短请求分别是 0.3 s 内完成和 298 s 无响应。修复后 7,800-token 长请求是 1.1 s，短请求 0.3 s 内完成。20,000-token auto-truncate 会裁到 8,186 tokens，未修复时长请求 300 s、短请求 298 s 无响应，修复后长请求 2.4 s、短请求 0.6 s 内完成。卡住后单独短请求可在 0.5 s 内恢复。

复现使用 lmsysorg/sglang:v1.0.1、NVIDIA L4（23,034 MiB）、driver 580.178.04、一个 GPU、Mooncake TCP、Qwen3-0.6B；Prefill/Decode 端口为 30000/30001，router 端口为 8000，静态显存比例为 0.35/0.65。公开修复式是 min(reserve, max_new_tokens - len(output_ids))。
