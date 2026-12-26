---
title: "图解 verl R3：过了一次工具调用，为什么旧 token 的专家路由不能被重写"
date: 2026-12-02T05:37:00+08:00
last_modified_at: "2026-12-02"
summary: "跟着两轮 generate 的 token、log-prob 和专家路由走一遍，拆开为什么重做 Prefill 会改写旧快照，verl 如何按保留前缀拼接，以及怎么验证训推偏差来自哪一层。"
section: explainer
label: "Agentic RL 原理图解"
tags: [verl, MoE, R3, Agentic RL, SGLang]
demo: false
sources:
  - title: "verl #8721：跨工具轮保留路由与实验"
    url: "https://github.com/verl-project/verl/pull/8721"
  - title: "verl #8721：主分支合入 diff"
    url: "https://github.com/verl-project/verl/commit/6d8eb08c5f09210aeaf4598229c99624d4084d10"
  - title: "verl #6054：原始问题"
    url: "https://github.com/verl-project/verl/issues/6054"
  - title: "Megatron #9653：独立的 CP 数值控制"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/9653"
layout: post
lang: zh-CN
version_of: /2026/12/02/verl-r3-tool-turn-route-history/
permalink: /2026/12/02/verl-r3-tool-turn-route-history/v1/
alternate: /en/2026/12/02/verl-r3-tool-turn-route-history/v1/
---

**资料截止：北京时间 2026 年 12 月 2 日 05:37。** 本文依据北京时间 12 月 1 日 14:35 合入 verl main 的 #8721，以及该 PR 作者公开的实验。它补的是此前 [R3 与 P/D 缓存回放]({{ '/2026/11/29/moe-rl-r3-kv-route-replay/' | relative_url }}) 之后的另一个环节：服务已经把结果交回 AgentLoop，多轮调用却又把旧路由改写了。

## 1. 一次新 Prefill 为什么能让上一轮的训练分数变掉？

R3 用 rollout 时记录的 MoE 专家路由约束训练前向，减少两边因为走了不同专家而产生的偏差。Agent 发起工具调用，会先暂停一次生成，执行工具，把结果拼进上下文，再发起另一次 `generate()`。如果后一轮重新 Prefill 旧上下文，服务端可能返回一套覆盖旧位置的新路由快照。作者在**固定权重、无请求撤回**的条件下复现了这一点；因此不能把看到路线变化直接归因于异步权重更新。

旧逻辑保留先前采样得到的 log-prob，却用 B 的整幅路由快照覆盖 A。训练端随后拿 B 重算得到的历史专家路线，去对照 A 当时采样产生的 log-prob，同一位置的两份数据就不再对应。修复点在 AgentLoop 如何保存结果，不要求推理引擎永远不重做 Prefill。[原始问题](https://github.com/verl-project/verl/issues/6054) · [代码](https://github.com/verl-project/verl/commit/6d8eb08c5f09210aeaf4598229c99624d4084d10)

![生成 A、工具与分词边界、生成 B 的数据流：旧路由前缀继续保留，新快照只追加新位置]({{ '/assets/verl-r3-tool-turn-route-flow.svg' | relative_url }})

## 2. 五行路由怎么拼：先对齐 token 边界，再追加

把一行想成一个 token 位置上各个 MoE 层选中的专家 ID 列表。A 已存 `[r0,r1,r2]`，B 重算返回 `[s0,s1,s2,s3,s4]`。序列前缀没变时，训练回放用 `[r0,r1,r2,s3,s4]`。实际代码以已存路由行数取新快照的后缀，不按回合数或工具输出分段。新覆盖的行可以含工具 token，也可以含 A 最后采样、但 A 当时还未把它作为模型输入处理的那个 token。**路由张量的行对齐模型处理的位置；策略损失掩码另行决定哪些位置的动作计分。** 不能简单拿采样次数推路由行数。

Continuous Token 会合并工具消息边界，可能移除旧序列结尾的 token。代码先用旧 `prompt_ids` 长度减掉被移除的 token 数求保留上界，再对已存路由切片。如果被移除的最后 token 从未有路线行，切片也不会额外丢掉一个有效行。若原先有三行而保留前缀只有两行，先得到 `[r0,r1]`，再从 B 的第 2 个零基位置取后缀。路由、token、动作掩码和 log-prob 要对同一个保留边界，但它们不是一条等长的原始数组。[合入差异](https://github.com/verl-project/verl/commit/6d8eb08c5f09210aeaf4598229c99624d4084d10)

## 3. 实测证明了评分更接近，没证明 RL 已更快或更稳

Qwen3.5-35B-A3B、SGLang 0.5.20、verl/Megatron TP1、BF16。实验在工具轮之间主动 flush cache 触发重新 Prefill，再用 R3 对生成的 token 打分。公开测试在指定基线应用同等生产改动，数字不是线上自然缓存命中率下的结果。

| 工作负载 | 轨迹 / 计分 token | K3：改前 → 改后 | log-prob MAE：改前 → 改后 |
| --- | ---: | ---: | ---: |
| 双语查询 | 96 / 29,382 | 0.001854 → 0.000564（−69.6%） | 0.022825 → 0.012581 |
| 较长的资料检查 | 12 / 49,630 | 0.001425 → 0.000557（−60.9%） | 0.022401 → 0.014232 |

作者定义每个计分 token 的 `d = train_logprob − rollout_logprob`，K3 为 `mean(expm1(d) − d)`，MAE 为 `mean(abs(d))`。差异很小时 K3 单项近似 `d²/2`，因此更容易被较大的偏差拉高。两项下降都指向训推评分更一致；没有实证说明 reward、长程收敛或吞吐跟着改善，也没有证明偏差归零。[实验说明](https://github.com/verl-project/verl/pull/8721)

## 4. 怎样定位：固定一条 trajectory，逐层添加变化

1. **先验拼接。** 固定 token 与权重，按位置记录旧 route、B 重算 route、最终回放 route、动作 mask 与 log-prob。分别跑无边界合并、有边界删除、最后 token 尚无路由行三例。先确认保留位置不被 B 的路线覆盖，再确认新位置来自 B。
2. **再验缓存与权重。** 固定已经通过的拼接逻辑，只改缓存保留/重算，定位性能或数值差异。再单独测一次生成请求内部跨权重同步的恢复；那与两次独立的工具轮 `generate()` 是不同场景，[#8701](https://github.com/verl-project/verl/pull/8701) 不能直接替代本补丁。
3. **最后验并行。** 固定 token、路由和权重，先在相同 TP 下改变 CP，再单独改变 TP。在 [Megatron #9653](https://github.com/NVIDIA/Megatron-LM/pull/9653) 的限定 TE/FA4 路径，跨 CP 前向可逐位对比；跨 CP 梯度是容差比较。生产环境仍要测联合布局下的每 token log-prob 和偏差分位，不能用两个独立单测宣称端到端等价。

对做 Agentic RL 系统的人，最实用的验收点是：**先确认训练看到的是采样当时的路线，再解释剩下的数值漂移。** 否则，换硬件、改并行和调缓存时，可能一直在比较一份已经被覆盖的历史。
