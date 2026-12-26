---
layout: post
title: "MoE 做 RL，为什么命中 KV 还要重算 Prefill？"
date: 2026-11-29T05:35:00+08:00
last_modified_at: "2026-11-29"
summary: "verl 把 R3 加进两条昇腾 Qwen CI 路径。沿着 KV、专家 ID 和 token 位置走一遍，解释为什么 P/D 分离可能在 Decode 端重复做 Prefill，以及如何测到这笔账。"
section: explainer
label: "RL 系统解读"
tags: [MoE, RL, R3, vLLM, verl, KV Cache, P/D 分离]
demo: false
sources:
  - title: "verl #8779：Ascend Qwen E2E launchers 启用 R3"
    url: "https://github.com/verl-project/verl/pull/8779"
  - title: "vLLM Routed Experts Return：布局、兼容性和缓存生命周期"
    url: "https://docs.vllm.ai/en/latest/training/rollout_artifacts/routed_experts/"
  - title: "vLLM #55584：绑定 KV 与专家路由记录的 NIXL 传输提案"
    url: "https://github.com/vllm-project/vllm/issues/55584"
  - title: "vLLM #56402：省略已持有前缀路由的初步实验"
    url: "https://github.com/vllm-project/vllm/issues/56402"
lang: zh-CN
version_of: /2026/11/29/moe-rl-r3-kv-route-replay/
permalink: /2026/11/29/moe-rl-r3-kv-route-replay/v1/
alternate: /en/2026/11/29/moe-rl-r3-kv-route-replay/v1/
---

**P/D 分离下，KV 和专家路由记录是两份不同的数据。** 普通推理能复用 KV 就能少做前缀计算；MoE 强化学习如果开启 R3，还得向训练端交付这些位置实际走过的专家 ID。按 vLLM 当前上游文档，Decode 端拿到了远端 KV 却缺相应的路由行，且客户端也没保留这些行，就会在 Decode 端再算一遍这段 prompt。

11 月 28 日，[verl #8779](https://github.com/verl-project/verl/pull/8779) 合入，默认在两条昇腾 Qwen 端到端 CI 启动脚本里启用 R3，并把 Model Runner V2 的配置传进 Ray worker。改动是两个启动脚本，不是新增 P/D 路由传输能力。此前比较版本跑通了完整预训练 35B 的 E2E；30B 对照用了随机初始化的两层 fixture，奖励和梯度为零，独立的完整预训练 30B 实验没有检查结果。这个节点证明回放路径进了 CI，不证明有用的梯度、路由逐值一致或训练收益。资料截至北京时间 2026 年 11 月 29 日 05:35；上游文档与昇腾 CI 分开看。

## 1. 训练端究竟要拿到什么

同一个 token 前向会留下两样东西。Attention 把该位置的 K/V 写入缓存，后面的 token 可以接着读；MoE router 写下该位置每个 MoE 层实际选中的 Top-k **逻辑专家 ID**，供 learner 重放专家选择。逻辑 ID 是模型里专家的编号，不是某次部署把专家放在哪张卡。重放 ID 并不意味着训练权重与 rollout 权重相等，也不自动解决 off-policy 或数值误差；它固定的是专家选择，权重版本、旧 logprob 等仍需单独管理。

[vLLM 文档](https://docs.vllm.ai/en/latest/training/rollout_artifacts/routed_experts/)的返回形状是 `[prompt_len + output_len − 1 − offset, MoE 层数, Top-k]`。输出最后一个 token 已经被采样，但还没作为输入经过模型，所以没有该位置的路由行。例如 prompt 为 A、B、C，输出 X、Y，而客户端已有 A、B 的记录，那么这次返回 C、X 的路由行；Y 要到被下一次前向消费时才会有。按位置对齐，不能拿生成 Y 的那一行当作 Y 的路由。

## 2. 一次请求如何从 P 走到 learner

![P 前向分叉生成 KV 和专家 ID，D 只复用已有路由覆盖的 48 Ki 前缀，重算其后的 16 Ki，并与客户端已持有的记录一起按位置交付训练。]({{ '/assets/r3-pd-kv-route-flow.svg' | relative_url }})

[查看原图]({{ '/assets/r3-pd-kv-route-flow.svg' | relative_url }})

假设 prompt 有 64 Ki 个 token，D 没有这段 prompt 的路由行，但客户端持有前 48 Ki 的有效记录，并把这个边界传给 Decode 请求。P 已经算出整段 KV，路由行却存于 P 所在引擎的主机内存。D 只能在满足缓存和块边界要求时，复用最多 48 Ki；随后仍须对剩下的 16 Ki prompt 做前向计算，重新生成对应的 KV 和路由行。这 16 Ki 的计算不是 decode token，也不应从 TTFT 的账上消失。

按文档对 DeepSeek-V4.1-Flash 的口径，40 个 MoE 层 × Top-6 × 每个 ID 2 字节，每个位置是 480 B。于是：

- 全部 prompt 路由：64 × 1024 × 480 = **30 MiB**。
- 只返回缺的 16 Ki prompt 路由：16 × 1024 × 480 = **7.5 MiB**。

这是返回张量的原始逻辑大小，不含输出路由、序列化或网络封装，也不是一笔已发生的 P→D 路由传输。客户端仍要把自己的前缀行与返回的后缀行拼起来。对没有客户端前缀的冷启动，如果 D 又没有对应行，单凭 P 传 KV 就不能跳过训练所需的 prompt 路由捕获。

另一个边界是版本。文档默认在换权重时清缓存；显式保留时，旧 KV 和旧路由可一起留下，对应的是各位置最初计算时的权重。缓存块的 token 哈希不能替代权重版本或路由来源。系统若允许跨版本复用，应明确允许哪些版本和区间，而不是根据 session ID 默认整条轨迹同版。

## 3. 投机解码更快，为什么 RL 未必更快

按当前上游文档，R3 可以配常规固定宽度的投机验证，但自适应验证、PP > 1、DCP/PCP > 1 在这一路径下启动会被拒绝。对固定投机验证，真正要交给训练端的是 **目标模型前向所产生、与最终提交 token 对齐的路由行**。丢掉的草稿后缀不会变成训练轨迹；替换 token 若刚被采样，也不能提前计入。关于草稿长度与实际接受量的关系，见[投机解码原理图解]({{ '/2026/11/28/mtp-dspark-dfly2-long-acceptance/' | relative_url }})。

因此，同样提升一轮接受长度，可能只缩短了 D 的生成段，而重复的 Prefill、路由张量的返回与组装、奖励验证和训练端等批仍在。公开的 [NIXL 配套传输提案](https://github.com/vllm-project/vllm/issues/55584)尚未成为可用能力，不能按已部署计算。另一个[前缀省略实验](https://github.com/vllm-project/vllm/issues/56402)报告 Step 3.5 FP8、8 张 H200 条件下，关路由输出／全量输出／省略已有前缀的平均请求时延分别为 5.695／6.642／5.793 秒。它说明返回路径本身可能有成本；该实验并不度量这里的 P/D 重算，也不是昇腾实测。

## 4. 我会怎么测

先做同版本、同模型、同资源、同 prompt/输出分布的三臂试验：P/D 下关闭 R3（纯系统开销对照）；开启 R3 但客户端没有路由前缀；开启 R3 且确有可用的客户端前缀。后两臂再扫固定投机宽度，不把不受支持的自适应模式混进同一对照。

- **先验正确性**：逐位置比对 logical ID，用实际产生对应 KV 的执行作为 oracle。利用首个拒绝位置、最后一个输出 token、跨块边界、缓存驱逐和中途换权重的样例，分别检查截断、偏移和版本。
- **再对系统账**：记每次 rollout 在 P、D 真正前向过的 prompt token，而不是只看 KV 命中率。分开记 P→D KV 字节、返回的路由字节、编码及传输时间，并报告 P95 TTFT 与 rollout 完成时延。
- **最后看 learner 吃到了什么**：在相同奖励规则、策略滞后约束和硬件预算下，比较每秒可进入训练的有效轨迹或完整组、learner 等待时间及整体 step 时间。关闭 R3 的那一臂用于估算系统开销，不用于证明两种训练口径等价。

判断先优化哪里，先看最大的一项：D 重复过了多少 prompt，路由返回占了多少时间，还是 learner 在等最后一条有效轨迹。投机解码只改变其中一段。
