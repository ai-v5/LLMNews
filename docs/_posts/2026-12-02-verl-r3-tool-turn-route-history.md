---
title: "图解 verl R3：过了一次工具调用，为什么旧 token 的专家路由不能被重写"
date: 2026-12-02T05:37:00+08:00
last_modified_at: '2026-12-26'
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
editorial_version: v2
---


**资料截止：北京时间 2026 年 12 月 2 日 05:37。** 本文依据北京时间 12 月 1 日 14:35 合入 verl main 的 #8721，以及该 PR 作者公开的实验。它补上的是此前 [R3 与 P/D 缓存回放]({{ '/2026/11/29/moe-rl-r3-kv-route-replay/' | relative_url }}) 之后的另一环：推理服务已经把结果交回 AgentLoop，多轮调用本身又把历史改写了。

## 1. 一次新 Prefill 为什么能让上一轮的训练分数变掉？

R3 用 rollout 时记录的 MoE 专家路由约束训练前向，减少两边因为走了不同专家而产生的偏差。到了 Agent 调工具的场景，一次轨迹会断成两段：先暂停生成 A，执行工具，把结果拼回上下文，再发起第二次 `generate()`（B）。如果 B 重新 Prefill 了旧上下文，推理服务就可能返回一份覆盖旧位置的新路由快照。作者在**固定权重、无请求撤回**的条件下复现了这一点；因此不能把看到路线变化直接归因于异步权重更新。

旧逻辑的问题很直接：log-prob 还是 A 采样那份，路由却整幅换成了 B 的快照。训练端随后拿 B 重算得到的历史专家路线，去对照 A 当时采样产生的 log-prob，同一位置的两份数据就不再对应。修法放在 AgentLoop 如何保存结果，推理引擎需要时照常重做 Prefill。[原始问题](https://github.com/verl-project/verl/issues/6054) · [代码](https://github.com/verl-project/verl/commit/6d8eb08c5f09210aeaf4598229c99624d4084d10)

![生成 A、工具与分词边界、生成 B 的数据流：旧路由前缀继续保留，新快照只追加新位置]({{ '/assets/verl-r3-tool-turn-route-flow.svg' | relative_url }})

## 2. 五行路由怎么拼：对齐 token 边界，再接后缀

把一行想成一个 token 位置上各个 MoE 层选中的专家 ID 列表。A 已存 `[r0,r1,r2]`，B 重算返回 `[s0,s1,s2,s3,s4]`。序列前缀没变时，训练回放用 `[r0,r1,r2,s3,s4]`。实际代码以已存路由行数取新快照的后缀，不按回合数或工具输出分段。新覆盖的行可以含工具 token，也可以含 A 最后采样、但 A 当时还未把它作为模型输入处理的那个 token。**路由张量的行对齐模型处理的位置；策略损失掩码另行决定哪些位置的动作计分。** 不能简单拿采样次数推路由行数。

遇到 Continuous Token 合并工具消息边界时，旧序列末尾可能会被删掉几个 token。这时代码先用旧 `prompt_ids` 长度减去被移除的 token 数，算出保留上界，再切已存路由。如果被移除的最后 token 从未有路线行，切片也不会额外丢掉一个有效行。举例说，原来存了三行，保留前缀只剩两行，那就先留 `[r0,r1]`，再从 B 的零基下标 2 开始接后缀。路由、token、动作掩码和 log-prob 要对同一个保留边界，但它们不是一条等长的原始数组。[合入差异](https://github.com/verl-project/verl/commit/6d8eb08c5f09210aeaf4598229c99624d4084d10)

## 3. 实测证明了评分更接近，没证明 RL 已更快或更稳

实验环境是 Qwen3.5-35B-A3B、SGLang 0.5.20、verl/Megatron TP1、BF16。实验在工具轮之间主动 flush cache 触发重新 Prefill，再用 R3 对生成的 token 打分。公开测试在指定基线应用同等生产改动，数字不是线上自然缓存命中率下的结果。

| 工作负载 | 轨迹 / 计分 token | K3：改前 → 改后 | log-prob MAE：改前 → 改后 |
| --- | ---: | ---: | ---: |
| 双语查询 | 96 / 29,382 | 0.001854 → 0.000564（−69.6%） | 0.022825 → 0.012581 |
| 较长的资料检查 | 12 / 49,630 | 0.001425 → 0.000557（−60.9%） | 0.022401 → 0.014232 |

作者定义每个计分 token 的 `d = train_logprob − rollout_logprob`，K3 为 `mean(expm1(d) − d)`，MAE 为 `mean(abs(d))`。差异很小时 K3 单项近似 `d²/2`，因此更容易被较大的偏差拉高。两项下降都指向训推评分更一致；没有实证说明 reward、长程收敛或吞吐跟着改善，也没有证明偏差归零。[实验说明](https://github.com/verl-project/verl/pull/8721)

## 4. 排查顺序：固定一条 trajectory，一次只放开一个变量

1. **先验拼接。** 锁死 token 和权重，逐位置记录旧 route、B 重算 route、最终回放 route、动作 mask 和 log-prob。把三种情况都跑一遍：无边界合并、有边界删除、末尾 token 尚无路由行。确认保留位置没被 B 盖掉，新增位置确实来自 B。
2. **再验缓存与权重。** 拼接过关后固定它，只切缓存保留与重算，排查剩下的性能或数值差异。单次生成请求内部跨权重同步的恢复要另测——它和跨工具轮两次独立的 `generate()` 分属不同场景，[#8701](https://github.com/verl-project/verl/pull/8701) 解决不了本补丁的问题。
3. **最后验并行。** 锁死 token、路由和权重，先固定 TP 改 CP，再单独改 TP。在 [Megatron #9653](https://github.com/NVIDIA/Megatron-LM/pull/9653) 限定的 TE/FA4 路径里，跨 CP 前向可以逐位比对，跨 CP 梯度按容差比对。上线前建议直接在生产用的联合布局下测每 token log-prob 和偏差分位；拆开跑的两个单测覆盖不到端到端组合效果。

做 Agentic RL 系统，第一步先确认训练读到的确实是采样当时的路由，再去追剩下的数值漂移。顺序反了的话，换硬件、调并行、改缓存，对比的可能一直是一份被重写过的历史。
