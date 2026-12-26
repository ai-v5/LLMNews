---
layout: post
title: "DSpark 的 KV 命中为什么还会卡住：目标前向、草稿恢复与缓存发布"
date: 2026-12-01T05:34:00+08:00
last_modified_at: "2026-12-01"
summary: "用目标模型、草稿模型和缓存池三条泳道解释 DSpark 两类层级 KV 故障：写得太迟没有保存，以及命中之后在错误的 hook 上等待。"
section: explainer
label: "推理系统解读"
tags: [DSpark, KV Cache, 投机解码, 昇腾, vLLM]
demo: false
sources:
  - title: "vLLM-Ascend #22855：层级 DSpark 草稿 KV"
    url: "https://github.com/vllm-project/vllm-ascend/pull/22855"
  - title: "合入源码：39661ac"
    url: "https://github.com/vllm-project/vllm-ascend/commit/39661ac3cceb4eaee953255cdaee43fb1749bebe"
  - title: "vLLM-Ascend #23505：独立 Mooncake A5 验证"
    url: "https://github.com/vllm-project/vllm-ascend/pull/23505"
lang: zh-CN
version_of: /2026/12/01/dspark-draft-kv-layerwise-ready/
permalink: /2026/12/01/dspark-draft-kv-layerwise-ready/v1/
alternate: /en/2026/12/01/dspark-draft-kv-layerwise-ready/v1/
---

一次外部缓存回放报告 **8,192 / 8,256 token 命中**，最后却 **120 秒超时、零输出**。同一复现用修正后的版本完成了，输出 token ID 与冷跑一致。这个案例的价值不是多了一个命中率数字，而是暴露了缓存指标的盲区：查到前缀、目标模型读到 KV、草稿模型也能读到它自己的状态，分别是不同的进度。

本文依据北京时间 **11 月 30 日 09:25 合入**的 [vLLM-Ascend #22855](https://github.com/vllm-project/vllm-ascend/pull/22855) 及其公开验证，资料截至 **12 月 1 日 05:34**。范围是 AscendStore 的 layerwise 路径（Memcache / Mooncake），不是所有投机解码或所有 P/D 传输。

![三条泳道展示 DSpark 写端在 propose 后保存、读端在目标 forward 后恢复，以及普通 hook 对草稿 SWA 别名的绕过]({{ '/assets/dspark-draft-kv-layerwise-flow.svg' | relative_url }})

## 1. 写端：缓存组里有哪些切片，和这些切片什么时候写好，是两件事

以一个逻辑前缀块 P 为例。若该组预期有目标切片 T 和草稿切片 D，目标 forward 结束时，T 可能已写好，但 D 要等 DSpark 的 `propose` 才填好。只靠目标 forward 中的普通层保存钩子，无法保证 D 落到外部池；共享组就可能缺少让整个前缀可复用的对象。独立组也要尊重写入顺序，不能因拆了组就提前保存。

在[合入源码](https://github.com/vllm-project/vllm-ascend/commit/39661ac3cceb4eaee953255cdaee43fb1749bebe)中，构造连接器之前登记 DSpark 草稿层，让它们复用已有的延迟草稿生命周期。从代码读顺序：普通目标层保存 → 草稿生成并写入 KV → `wait_for_save()` 处理草稿的保存。源码中的 `dflash_draft_layer_names` 是复用的内部命名，不是把 DSpark 换成 DFlash。回归也分别覆盖了同组和分组情况。这里的「补齐」指按正确阶段处理必需切片，不代表外部池新增了跨对象原子提交协议。

## 2. 读端：同一物理缓存，两种名称，误走了一次普通等待

外部查找先返回可复用范围。在目标前向结束时，连接器的 `finish_forward()` 恢复延迟的草稿 KV，供后面的 DSpark 使用。DeepSeek V4 Flash 案例里，登记的缓存名以 `.swa_cache` 结尾，草稿注意力 hook 却传来 `.attn`。原先按字符串直接比较，后者没被识别成同一个延迟草稿层，导致 hook 在 `finish_forward()` 之后再次进入普通等待，观察到的症状是所有 rank 反复等待 layerwise 第 43 层，而不是外部前缀查找失败。

修正用同一个判断处理普通 load 和 save 的旁路：先查登记名，再识别对应的 `.self_attn.attn` / `.self_attn.swa_cache` 别名。草稿层命中这条规则后不走普通 hooks，真正的恢复和保存仍在各自的延迟阶段。用源代码解释故障，比把问题笼统归为「高命中但存储带宽差」更有用：这里关键的是**谁负责发起读写、谁在等哪个阶段**。

## 3. 两组实机证据，各自证明什么

- **DeepSeek V4 Flash / 8 张 950DT。** [修复后的复现](https://github.com/vllm-project/vllm-ascend/pull/22855)用早期修正版本 `fce4c89`、TP8 + EP、DSpark、Memcache layerwise，关闭共享缓冲与本地前缀缓存。原超时样本恢复 **8,192 / 8,256**、重算 **64**，**1.37 秒**完成，**24 个**输出 ID 与冷跑相同，没有第 43 层等待日志；另有自然 EOS 对拍。120 秒是先前的超时上限，不能拿来除以 1.37 秒声称加速比。此处也没有整批吞吐或冷跑耗时对照。
- **Kimi K3.1 / A5 / 减专家配置。** [独立 Mooncake 记录 #23505](https://github.com/vllm-project/vllm-ascend/pull/23505)同时启用 DSpark 和 RecoverSSM。在 1P1D 中，暖跑命中 **15,360 / 16,384 token**，相应对象 **48→58**；在 32 张 A5 的 2P2D 里，Memcache 和 Mooncake 在跨 P 的两个方向都报告 15,360 命中并对拍冷跑续写。该结果来自独立验证版本，不能当作最终合并 SHA 的 Mooncake 硬件复测，也不能写成全专家模型吞吐。

## 4. 复测建议：给同一次请求记四个时间点

记录 **lookup 返回 → 各必需缓存组可消费 → 第一个输出 token → 请求完成**，再附上按组的对象数、恢复字节（后端可见时）、重算 token、输出对拍和实际草稿接受长度。对同一版本、布局与提示，分别跑冷请求、跨实例暖请求和自然 EOS；再做一个负对照，保留目标切片但缺草稿切片，验证系统能明确降级或报错，而不是无限等。跨后端只比较执行路径都确认过的同一组条件。

上一篇 [R3 路由回放]({{ '/2026/11/29/moe-rl-r3-kv-route-replay/' | relative_url }}) 关心 KV 之外要保留哪些路由记录；这次关注的是草稿 KV 本身由谁写、何时可读。对于长草稿部署，只有先过这道正确性门槛，再比较接受长度和 TPOT，才不会把缓存回退、超时或不必要的等待误当成算法效果。
