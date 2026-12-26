---
title: "verl R3 图解：工具调用后，为什么不能让新 Prefill 覆盖旧 token 的专家路由"
date: 2026-12-02T05:37:00+08:00
last_modified_at: "2026-12-22"
summary: "沿着两轮 generate 的 token、log-prob 和专家路由走一遍，讲清重新 Prefill 如何覆盖历史快照、verl 如何在保留前缀处拼接，以及排查训推偏差时该按什么顺序拆变量。"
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
---

跨工具轮的第二次 `generate()` 一旦重做 Prefill，verl 原先会拿新路由快照覆盖旧 token 的历史路由，却保留旧 log-prob——就算权重锁定、没有请求撤回，训推两边也会错配。2026 年 12 月 1 日 14:35（北京时间）合入 verl main 的 #8721 把修复放在 AgentLoop 的结果保存阶段：按保留前缀拼接路由。在工具轮间主动清缓存强制重算的公开测试里，K3 降了 60.9%–69.6%。它补上的是此前 [R3 与 P/D 缓存回放]({{ '/2026/11/29/moe-rl-r3-kv-route-replay/' | relative_url }}) 之后的另一环：推理服务已经把结果交回 AgentLoop，多轮调用本身又把历史改写了。

## 1. 新一次 Prefill 怎么改写上一轮的训练分数？

R3 把 rollout 时记录的 MoE 专家路由带进训练前向，避免两边选了不同专家导致对数概率分叉。到了 Agent 调工具的场景，一次轨迹会断成两段：先暂停生成 A，执行工具，把结果拼回上下文，再发起第二次 `generate()`（B）。如果 B 重新 Prefill 了旧上下文，推理服务就可能返回一份覆盖旧位置的新路由快照。PR 作者在固定权重、无请求撤回的条件下复现了这个现象——所以排查路由突变时，别先入为主地怪罪异步权重更新。

旧逻辑的问题很直接：log-prob 还是 A 采样那份，路由却整幅换成了 B 的快照。训练端拿 B 重算的专家路径去配 A 的采样分数，同一个 token 位置对应上了两批不同计算的数据。修法放在 AgentLoop 如何保存结果，推理引擎需要时照常重做 Prefill。[原始问题](https://github.com/verl-project/verl/issues/6054) · [代码](https://github.com/verl-project/verl/commit/6d8eb08c5f09210aeaf4598229c99624d4084d10)

![生成 A、工具与分词边界、生成 B 的数据流：旧路由前缀继续保留，新快照只追加新位置]({{ '/assets/verl-r3-tool-turn-route-flow.svg' | relative_url }})

## 2. 五行路由怎么拼：对齐 token 边界，再接后缀

把路由张量的一行看成单个 token 位置在各个 MoE 层选中的专家 ID 列表。假设 A 已经存了 `[r0,r1,r2]`，B 重算返回 `[s0,s1,s2,s3,s4]`。只要前缀没变，训练回放用的就是 `[r0,r1,r2,s3,s4]`。

代码逻辑很简单：直接拿已存路由的行数去切新快照的后缀，不按回合数或工具输出分段。新追加的行里，除了工具返回的 token，还可能包含 A 最后采样出来、当时还没作为模型输入处理过的那个 token。这里要分清两件事：路由张量的行对齐模型实际处理过的位置，动作计分则由另一条策略损失掩码决定。采样次数和路由行数本来就不相等。

遇到 Continuous Token 合并工具消息边界时，旧序列末尾可能会被删掉几个 token。这时代码先用旧 `prompt_ids` 长度减去被移除的 token 数，算出保留上界，再切已存路由。如果被删的末尾 token 本来就没对应路由行，切片也不会误伤有效行。举例说，原来存了三行，保留前缀只剩两行，那就先留 `[r0,r1]`，再从 B 的零基下标 2 开始接后缀。路由、token、动作掩码和 log-prob 各自的原始数组可以不等长，但都得对齐到同一个保留边界。[合入差异](https://github.com/verl-project/verl/commit/6d8eb08c5f09210aeaf4598229c99624d4084d10)

## 3. 实测结果：K3 降了六到七成，测试范围停在 R3 打分

实验环境是 Qwen3.5-35B-A3B、SGLang 0.5.20、verl/Megatron TP1、BF16。作者在指定基线上应用了同等生产改动，然后在工具轮之间主动 flush cache 强制重新 Prefill，再用 R3 给生成的 token 打分。这组数据测的是工具轮间主动清缓存、强制重算 Prefill 的工况；线上表现还要看自然缓存命中率。

| 工作负载 | 轨迹 / 计分 token | K3：改前 → 改后 | log-prob MAE：改前 → 改后 |
| --- | ---: | ---: | ---: |
| 双语查询 | 96 / 29,382 | 0.001854 → 0.000564（−69.6%） | 0.022825 → 0.012581 |
| 较长的资料检查 | 12 / 49,630 | 0.001425 → 0.000557（−60.9%） | 0.022401 → 0.014232 |

指标定义是：对每个计分 token 取 `d = train_logprob − rollout_logprob`，K3 为 `mean(expm1(d) − d)`，MAE 为 `mean(abs(d))`。`d` 很小时，K3 单项近似 `d²/2`，因此对少数大偏差更敏感——一旦某几个 token 的对数概率跑偏，K3 会比 MAE 更先抬头。改后两项同时下降：双语查询的 K3 降了 69.6%（MAE 从 0.022825 降到 0.012581），较长资料检查降了 60.9%（MAE 从 0.022401 降到 0.014232），训推打分贴近了不少。偏差还没归零，而且这批实验只测了 R3 打分一致性，reward、长程收敛和吞吐尚未覆盖测试。[实验说明](https://github.com/verl-project/verl/pull/8721)

## 4. 排查顺序：固定一条 trajectory，一次只放开一个变量

自查 Agentic RL 管线时，建议按下面三步隔离：

1. **先验拼接。** 锁死 token 和权重，逐位置记录旧 route、B 重算 route、最终回放 route、动作 mask 和 log-prob。把三种情况都跑一遍：无边界合并、有边界删除、末尾 token 尚无路由行。确认保留位置没被 B 盖掉，新增位置确实来自 B。
2. **再验缓存与权重。** 拼接过关后固定它，只切缓存保留与重算，排查剩下的性能或数值差异。单次生成请求内部跨权重同步的恢复要另测——它和跨工具轮两次独立的 `generate()` 分属不同场景，[#8701](https://github.com/verl-project/verl/pull/8701) 解决不了本补丁的问题。
3. **最后验并行。** 锁死 token、路由和权重，先固定 TP 改 CP，再单独改 TP。在 [Megatron #9653](https://github.com/NVIDIA/Megatron-LM/pull/9653) 限定的 TE/FA4 路径里，跨 CP 前向可以逐位比对，跨 CP 梯度按容差比对。上线前建议直接在生产用的联合布局下测每 token log-prob 和偏差分位；拆开跑的两个单测覆盖不到端到端组合效果。

做 Agentic RL 系统，第一步先确认训练读到的确实是采样当时的路由，再去追剩下的数值漂移。顺序反了的话，换硬件、调并行、改缓存，对比的可能一直是一份被重写过的历史。
