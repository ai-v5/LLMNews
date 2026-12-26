---
layout: post
title: "DSpark 的 KV 命中为什么还会卡住：目标前向、草稿恢复与缓存发布"
date: 2026-12-01T05:34:00+08:00
last_modified_at: '2026-12-26'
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
editorial_version: v2
---


外部缓存明明命中了 8,192 / 8,256 个 token，请求却在 120 秒后超时、零输出。同一条复现换上修复版本就正常跑完了，输出 token ID 与冷跑一致。这个案例的价值不是多了一个命中率数字，而是暴露了缓存指标的盲区：查到前缀、目标模型读到 KV、草稿模型也能读到它自己的状态，分别是不同的进度。

本文依据北京时间 **11 月 30 日 09:25 合入**的 [vLLM-Ascend #22855](https://github.com/vllm-project/vllm-ascend/pull/22855) 及其公开验证，资料截至 **12 月 1 日 05:34**。范围是 AscendStore 的 layerwise 路径（Memcache / Mooncake），不是所有投机解码或所有 P/D 传输。

![三条泳道展示 DSpark 写端在 propose 后保存、读端在目标 forward 后恢复，以及普通 hook 对草稿 SWA 别名的绕过]({{ '/assets/dspark-draft-kv-layerwise-flow.svg' | relative_url }})

## 1. 写端：组里有哪几块，和它们何时写好，是两码事

以一个逻辑前缀块 P 为例。若该组预期有目标切片 T 和草稿切片 D，目标 forward 结束时，T 可能已写好，但 D 要等 DSpark 的 `propose` 才填好。只靠目标 forward 中的普通层保存钩子，无法保证 D 落到外部池；共享组就可能缺少让整个前缀可复用的对象。独立组也要尊重写入顺序，不能因拆了组就提前保存。

[合入源码](https://github.com/vllm-project/vllm-ascend/commit/39661ac3cceb4eaee953255cdaee43fb1749bebe)的处理很直接：在构造连接器前先登记 DSpark 草稿层，复用已有的延迟草稿生命周期。代码里的执行顺序变成：普通目标层保存 → 草稿生成并写入 KV → `wait_for_save()` 处理草稿保存。源码中的 `dflash_draft_layer_names` 是复用的内部命名，不是把 DSpark 换成 DFlash。回归也分别覆盖了同组和分组情况。这里的「补齐」指按正确阶段处理必需切片，不代表外部池新增了跨对象原子提交协议。

## 2. 读端：同一块缓存挂着两个名字，触发了多余等待

外部查找先返回可复用范围。在目标前向结束时，连接器的 `finish_forward()` 恢复延迟的草稿 KV，供后面的 DSpark 使用。DeepSeek V4 Flash 案例的问题出在命名上：登记的缓存名以 `.swa_cache` 结尾，草稿注意力 hook 传进来的却是 `.attn`。原先按字符串直接比较，后者没被识别成同一个延迟草稿层，导致 hook 在 `finish_forward()` 之后再次进入普通等待，观察到的症状是所有 rank 反复等待 layerwise 第 43 层，而不是外部前缀查找失败。

修复方案把普通 load 和 save 的旁路收进同一个判断：先查登记名，再识别对应的 `.self_attn.attn` / `.self_attn.swa_cache` 别名。草稿层命中这条规则后绕过普通 hook，真正的恢复和保存留在各自的延迟阶段。用源代码解释故障，比把问题笼统归为「高命中但存储带宽差」更有用：这里关键的是**谁负责发起读写、谁在等哪个阶段**。

## 3. 两组实机数据

- **DeepSeek V4 Flash / 8 张 950DT。** [修复后的复现](https://github.com/vllm-project/vllm-ascend/pull/22855)用早期修正版本 `fce4c89`、TP8 + EP、DSpark、Memcache layerwise，关闭共享缓冲与本地前缀缓存。原超时样本恢复 **8,192 / 8,256**、重算 **64**，**1.37 秒**完成，**24 个**输出 ID 与冷跑相同，没有第 43 层等待日志；另有自然 EOS 对拍。120 秒是先前的超时上限，不能拿来除以 1.37 秒声称加速比。此处也没有整批吞吐或冷跑耗时对照。
- **Kimi K3.1 / A5 / 减专家配置。** [独立 Mooncake 记录 #23505](https://github.com/vllm-project/vllm-ascend/pull/23505)同时打开了 DSpark 和 RecoverSSM。1P1D 下暖跑命中 15,360 / 16,384 个 token，对应对象数从 48 变为 58；32 张 A5 的 2P2D 拓扑里，Memcache 和 Mooncake 在跨 P 两个方向都报告 15,360 命中，续写结果与冷跑对齐。该结果来自独立验证版本，不能当作最终合并 SHA 的 Mooncake 硬件复测，也不能写成全专家模型吞吐。

## 4. 建议的复测打点

我自己复测这类问题，会在同一次请求里记四个时间戳：lookup 返回 → 各必需缓存组可消费 → 第一个输出 token → 请求完成。同时附上按组统计的对象数、后端可见时的恢复字节、重算 token 数、输出对拍结果和实际草稿接受长度。固定版本、布局和 prompt，跑完冷请求、跨实例暖请求和自然 EOS 后，建议再补一个负对照：保留目标切片、去掉草稿切片，确认系统会明确降级或报错，而不是无限等待。跨后端对比时，先把两边确认过的执行路径和条件锁成一致再比。

上一篇 [R3 路由回放]({{ '/2026/11/29/moe-rl-r3-kv-route-replay/' | relative_url }}) 讨论的是 KV 之外还要存哪些路由记录，这次的问题更底层：草稿 KV 由谁写、什么时候可读。长草稿部署先过这道正确性门槛，再去比接受长度和 TPOT，免得把缓存回退、超时或多余等待误当成算法效果。
