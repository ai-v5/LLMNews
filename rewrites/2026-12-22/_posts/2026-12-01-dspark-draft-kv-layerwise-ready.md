---
layout: post
title: "DSpark 的 KV 命中了，为什么请求还是卡住"
date: 2026-12-01T05:34:00+08:00
last_modified_at: "2026-12-22"
summary: "拆解 vLLM-Ascend 中 DSpark 的两类层级 KV 故障：写端保存太早漏掉草稿切片，读端因别名不一致在普通 hook 上反复等待。"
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
---

外部缓存明明命中了 8,192 / 8,256 个 token，请求却在 120 秒后超时、零输出。同一条复现换上修复版本就正常跑完了，输出 token ID 与冷跑一致。这件事直接暴露了常规缓存指标的盲区：查到前缀、目标模型读到 KV、草稿模型拿到自己的状态，是三个独立进度，哪一环没接上，高命中照样卡住。

下面结合北京时间 11 月 30 日 09:25 合入的 [vLLM-Ascend #22855](https://github.com/vllm-project/vllm-ascend/pull/22855) 及公开验证记录拆解原因。本文讨论 AscendStore 的 layerwise 路径（Memcache 与 Mooncake）。

![三条泳道展示 DSpark 写端在 propose 后保存、读端在目标 forward 后恢复，以及普通 hook 对草稿 SWA 别名的绕过]({{ '/assets/dspark-draft-kv-layerwise-flow.svg' | relative_url }})

## 1. 写端：组里有哪几块，和它们何时写好，是两码事

假设一个逻辑前缀块 P 的缓存组预期包含目标切片 T 和草稿切片 D。目标 forward 结束时，T 可能已经写好，D 却要等 DSpark 的 `propose` 阶段才会填进去。只靠目标 forward 里的普通层保存 hook，没法保证 D 落到外部池；对共享组来说，少掉这一块，整个前缀就无法完整复用。把 T 和 D 拆成独立组后，也同样要尊重写入顺序，等 `propose` 写完再保存。

[合入源码](https://github.com/vllm-project/vllm-ascend/commit/39661ac3cceb4eaee953255cdaee43fb1749bebe)的处理很直接：在构造连接器前先登记 DSpark 草稿层，复用已有的延迟草稿生命周期。代码里的执行顺序变成：普通目标层保存 → 草稿生成并写入 KV → `wait_for_save()` 处理草稿保存。源码沿用了现成字段名 `dflash_draft_layer_names`，底层跑的仍是 DSpark；回归测试同时覆盖了同组和分组两种布局。这一步只确保必需切片在正确阶段送去保存，外部池本身未新增跨对象原子提交协议。

## 2. 读端：同一块缓存挂着两个名字，触发了多余等待

读路径上，外部 lookup 先返回可复用范围；目标 forward 结束时，连接器的 `finish_forward()` 恢复延迟的草稿 KV，供后面的 DSpark 使用。DeepSeek V4 Flash 案例的问题出在命名上：登记的缓存名以 `.swa_cache` 结尾，草稿注意力 hook 传进来的却是 `.attn`。原先按字符串直接比较，两个名字对不上，hook 在 `finish_forward()` 之后又再次进入普通等待。现场看到的症状是所有 rank 反复等待 layerwise 第 43 层，而上游前缀查找其实早就成功了。

修复方案把普通 load 和 save 的旁路收进同一个判断：先查登记名，再识别对应的 `.self_attn.attn` / `.self_attn.swa_cache` 别名。草稿层命中这条规则后绕过普通 hook，真正的恢复和保存留在各自的延迟阶段。排障时顺着源码看清谁发起读写、谁在等哪个阶段，比笼统怀疑存储带宽直接得多。

## 3. 两组实机数据

- **DeepSeek V4 Flash / 8 张 950DT。** [PR #22855 中的复现](https://github.com/vllm-project/vllm-ascend/pull/22855)基于早期修复提交 `fce4c89`，配置为 TP8 + EP、DSpark、Memcache layerwise，关闭共享缓冲和本地前缀缓存。此前超时的那条样本恢复了 8,192 / 8,256 个 token，重算 64 个，1.37 秒完成；24 个输出 ID 与冷跑一致，第 43 层等待日志消失，另有自然 EOS 对拍。这里的 1.37 秒是修复后的单请求耗时；之前的 120 秒只是超时上限，拿它除以 1.37 秒得不出加速比，记录里也没附批吞吐和冷跑耗时。
- **Kimi K3.1 / A5 / 减专家配置。** [独立 Mooncake 记录 #23505](https://github.com/vllm-project/vllm-ascend/pull/23505)同时打开了 DSpark 和 RecoverSSM。1P1D 下暖跑命中 15,360 / 16,384 个 token，对应对象数从 48 变为 58；32 张 A5 的 2P2D 拓扑里，Memcache 和 Mooncake 在跨 P 两个方向都报告 15,360 命中，续写结果与冷跑对齐。这组测试跑在减专家配置的独立验证版本上，验证的是跨 P 命中与续写一致性；最终合并 SHA 上的 Mooncake 硬件复测和全专家吞吐还得另外跑。

## 4. 建议的复测打点

我自己复测这类问题，会在同一次请求里记四个时间戳：lookup 返回 → 各必需缓存组可消费 → 第一个输出 token → 请求完成。同时附上按组统计的对象数、后端可见时的恢复字节、重算 token 数、输出对拍结果和实际草稿接受长度。固定版本、布局和 prompt，跑完冷请求、跨实例暖请求和自然 EOS 后，建议再补一个负对照：保留目标切片、去掉草稿切片，确认系统会明确降级或报错，而不是无限等待。跨后端对比时，先把两边确认过的执行路径和条件锁成一致再比。

上一篇 [R3 路由回放]({{ '/2026/11/29/moe-rl-r3-kv-route-replay/' | relative_url }}) 讨论的是 KV 之外还要存哪些路由记录，这次的问题更底层：草稿 KV 由谁写、什么时候可读。长草稿部署先过这道正确性门槛，再去比接受长度和 TPOT，免得把缓存回退、超时或多余等待误当成算法效果。
