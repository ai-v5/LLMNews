---
title: DFlash2 不用猜得更准，也能更快：A3 与 A5 怎样少等一次 CPU
date: '2026-12-13T05:34:54+08:00'
summary: 拆解验证后的序列长度、A3/A5 两种 tiling 路径，以及吞吐和正确性的实测边界。
section: explainer
label: 推理系统
tags:
- vLLM Ascend
- DFlash2
- Speculative Decoding
- Qwen
demo: false
sources:
- title: 'vLLM Ascend #25839：补丁与作者测试'
  url: https://github.com/vllm-project/vllm-ascend/pull/25839
- title: 设备端长度判定：固定提交
  url: https://github.com/sunny-rain-63/vllm-ascend/blob/44e05e4820681c4d9f4acc77ec21047094b5acf7/vllm_ascend/models/qwen4_exp/cpu_length_sync.py
- title: 'vLLM Ascend #19523：Host Tiling 路线'
  url: https://github.com/vllm-project/vllm-ascend/issues/19523
layout: post
lang: zh-CN
version_of: /2026/12/13/a5-dflash2-device-lengths/
permalink: /2026/12/13/a5-dflash2-device-lengths/v1/
alternate: /en/2026/12/13/a5-dflash2-device-lengths/v1/
---

同样是 DFlash2，每轮验证后平均推进 **3.280 个输出 token**，为什么单请求吞吐却能从 **132.42 提到 170.11 tok/s**？[vLLM Ascend #25839](https://github.com/vllm-project/vllm-ascend/pull/25839) 给出一个很具体的答案：在能够直接读取设备端长度的 Atlas A5 路径上，可以不再每轮等主机拿到一份长度快照。**变化是每轮更快，不是草稿猜得更准。** 后续提交把同一思路扩到 A3，但两代卡交接长度的时点不同。本文按公开 PR 的提交版本区分证据；数字来自作者，未独立复跑，尚不是已发布功能。

![DFlash2 验证后的长度如何从设备传给下一步 Attention]({{ '/assets/a5-dflash2-device-lengths.svg' | relative_url }})

资料核对截止：2026 年 12 月 13 日 05:34（北京时间）。PR 仍开放；本文检查的最新代码为 `44e05e4`，A5 和 A3 数据来自不同硬件及补丁阶段。

## 1. 被拒绝的草稿会改变哪一个长度？

投机解码每轮先提出几个候选，再由目标模型验证。假设这一轮提出 A、B、C，A 通过，B 被拒绝，C 也不能沿着这条草稿继续提交。**下一轮 Attention 要看的长度由校验后的实际进度决定**，不能把候选张量的宽度直接当作已提交长度。这里谈的是长度元数据，不是把全部 KV Cache 拷回 CPU。

原来受支持的 MTP 已有跳过同步的路径；在这条 DFlash2 路径上，A5 CANN FlashAttention 已能在设备上读取按拒绝结果修正的长度，但 runner 仍等待同步的主机副本。PR 扩展初始化时的判定，允许合格的 DFlash2 组合沿用现有 tiling 和图回放：**A5 用 CANN FlashAttention 在图内更新计划；A3 用 FA3 在图回放前重建 tiling**。两条路都从设备端读取修正后的精确长度。它不把长度改成近似值，也不改目标模型的采样规则。少的是**热路径上的一次主机等待依赖**，不是宣布整个 decode 循环脱离 CPU。

### 为什么要同时检查目标与草稿？

一个 rank 上如果有一组 Attention builder 仍需要准确的 CPU 长度，另一个组已经能用设备数据，也不能因此省掉整轮主机快照。PR 检查 runner 清单和草稿组：目标包含 QSA；目标及草稿相关 builder 满足条件；草稿使用与各自更新方式匹配的 FlashAttention 后端及 builder。CP、稀疏卸载、KV transfer、实时媒体或不支持的 builder 继续走回退。**这是能力判定，不是给所有 A5 配置打开的加速开关。** 前置工作见 [Host Tiling RFC #19523](https://github.com/vllm-project/vllm-ascend/issues/19523)。

## 2. 四张 A5 的实测：吞吐变了，推进量没变

测试是 **4× Atlas A5、TP4、Prefill 与 Decode 共置**，目标 Qwen3.8 Flash Next W8A8、BF16 DFlash2 草稿，每轮提议 3 token，`FULL_DECODE_ONLY`，关闭前缀缓存。前后 DFlash2 使用同一采样设置与提示顺序，未固定请求随机种子。下表是**总输出 token / 整轮墙钟时间**，包含尾部请求，不是固定输出的纯 decode 算子时间。

| 并发 | 请求数 | 输出 token，前→后 | 输出 tok/s，前→后 | 增幅 |
|---:|---:|---:|---:|---:|
| 1 | 128 | 58,335→58,371 | 132.42→170.11 | +28.46% |
| 8 | 1,024 | 466,799→469,151 | 534.01→702.14 | +31.48% |
| 32 | 1,024 | 458,091→456,238 | 1,555.94→1,769.47 | +13.72% |

C1 用输出量反推整轮约 **440.5→343.1 秒（−22.1%）**；这不是同步调用本身的耗时，计时还包括每请求取指标。C1 报告的请求平均推进量仍是 **3.280 输出 token/验证步**。作者另给了默认贪心草稿的 MTP 对照，它与 DFlash2 的草稿采样不一致，不能拿来拆出“算法净收益”。C32 的相对增幅较小，可能是串行等待占比下降，也可能与批形成和运行窗口有关；现有数据无法拆因果。

## 3. A3 不是 A5 翻版：图回放前更新，仍可不等主机

作者比较 **8× A3 TP8** 的 `6c6619a` 与 `44e05e4`：两边 FA3 都在回放前重建 tiling；新策略让八个 worker 不再拷贝并等待 CPU 长度副本。同为 Qwen3.8 Flash Next + DFlash2，但每个并发只做一次，样本重叠且只覆盖 96 道不同题。A3 推进指标是 **1 + 接受草稿数 / 草稿轮数**（含验证 token），不能直接和 A5 表中按请求平均的数字横比。

| 并发 / 请求 | 输出 tok/s，前→后 | 增幅 | 推进量，前→后 | 正确数，前→后 |
|---|---:|---:|---:|---:|
| 1 / 12 | 86.54→103.75 | +19.88% | 3.301→3.168 | 11→11 |
| 8 / 48 | 241.20→247.59 | +2.65% | 2.983→2.995 | 46→45 |
| 32 / 96 | 595.74→667.29 | +12.01% | 2.969→3.011 | 92→93 |

最有说服力的是分层验证：单独 FA3 算子用同一组设备长度，在六种拒绝、填充及边界用例中核对 eager 与 12 次图回放，活动行输出逐位相同；到整机，28 个固定 token 输入做 sync/skip/skip/sync，两个 skip 一致，两个 sync 在两条请求上也会不同。**算子对齐不等于服务逐位一致。** A3 数据不能证明稳态加速、精度等价，也不能借 A5 的样本量放大置信度。

## 4. 不把快当作正确：上线验收怎么做

A5 另一轮完整的 1,319 题 GSM8K 是 **1,288→1,279 正确**（约 **−0.68 个百分点**），达到输出上限且答错的由 **8→15**。这是不同的单次随机实验，不足以证明精度回退的原因，也不够宣告精度等价。三个并发档里有重复题，不应把它们当作独立的质量样本相加。没有 A2、拆分 P/D 或多模态性能证据。

建议先固定 token ID 和接受/拒绝模式（全收、首拒、不同请求混合），对齐每步提交长度、状态和下一步 logits；再用固定随机种子做交错 A/B/A。性能侧把**等待、设备 Attention、KV/状态更新、排队和尾请求**分开计时，报告等预算下正确输出的吞吐与 P95/P99 时延。若验收是投机解码的实际收益，先分清是每一步走得更远，还是相同步数更快跑完，再谈省多少卡。
