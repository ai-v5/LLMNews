---
layout: post
title: "MoE 做 RL，命中 KV 后为什么还要重算 Prefill？"
date: 2026-11-29T05:35:00+08:00
last_modified_at: "2026-12-22"
summary: "verl 把 R3 接进了两条昇腾 Qwen CI 路径。顺着 KV、专家 ID 和 token 位置过一遍：P/D 分离为什么会在 Decode 端重算 Prefill，以及怎么把这笔账测清楚。"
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
---

P/D 分离下，KV 和专家路由记录是两份独立数据。普通推理拿到 KV 就能省掉前缀计算；MoE 强化学习开了 R3，还得把每个位置实际走过的专家 ID 交给训练端。按 vLLM 上游文档现在的实现，Decode 端手里有远端 KV、却缺对应的路由行，而客户端也没缓存这些行时，Decode 端就会把这段 prompt 再算一遍。

11 月 28 日合入的 [verl #8779](https://github.com/verl-project/verl/pull/8779) 默认在两条昇腾 Qwen 端到端 CI 启动脚本里打开了 R3，并把 Model Runner V2 的配置传进了 Ray worker。这个 PR 只动了两个启动脚本，负责把回放路径接进 CI，没碰 P/D 之间的路由传输。此前的对照版本跑通过完整预训练 35B 的 E2E；30B 对照跑的是随机初始化的两层 fixture，奖励和梯度都为零；另外那组独立的完整预训练 30B 实验，当时还没检查结果。所以这个节点做实的是 CI 回放通路本身；梯度有效性、路由逐值对齐和训练收益，要靠后续实验单独验证。

## 1. 训练端到底要什么

同一个 token 过一遍前向，会留下两样产物。Attention 把该位置的 K/V 写进缓存，给后面的 token 读；MoE router 记下该位置在每个 MoE 层实际选中的 Top-k 逻辑专家 ID，供 learner 重放专家选择。逻辑 ID 指的是模型里的专家编号，跟某次部署把专家摆在哪张卡无关。它锁住的是专家选择本身，权重版本、旧 logprob、off-policy 偏移和数值误差仍要单独管。

[vLLM 文档](https://docs.vllm.ai/en/latest/training/rollout_artifacts/routed_experts/)定义的返回形状是 `[prompt_len + output_len − 1 − offset, MoE 层数, Top-k]`。最后一个输出 token 刚被采样出来，还没作为输入经过模型，自然没有路由行。举个例子：prompt 是 A、B、C，输出是 X、Y，客户端已经存了 A、B 的记录，那这次返回的是 C、X 的路由行；Y 要等下一次前向消费它时才会有。对齐必须按 token 位置走——生成 Y 的那一行归属于采样 Y 的输入位置，别拿它当 Y 自己的路由。

## 2. 一条请求怎么从 P 走到 learner

![P 前向分叉生成 KV 和专家 ID，D 只复用已有路由覆盖的 48 Ki 前缀，重算其后的 16 Ki，并与客户端已持有的记录一起按位置交付训练。]({{ '/assets/r3-pd-kv-route-flow.svg' | relative_url }})

[查看原图]({{ '/assets/r3-pd-kv-route-flow.svg' | relative_url }})

拿一个 64 Ki token 的 prompt 来说：D 端没有任何路由行，客户端只持有前 48 Ki 的有效记录，并在发给 Decode 的请求里带上这个边界。此时 P 虽然算出了整段 KV，路由行却还留在 P 所在引擎的主机内存里。只要满足缓存和块边界要求，D 最多复用这 48 Ki；剩下的 16 Ki prompt 必须重跑前向，把 KV 和路由行一起补算出来。这 16 Ki 是实打实的 Prefill 计算，直接计进 TTFT。

按文档里 DeepSeek-V4.1-Flash 的参数（40 个 MoE 层 × Top-6 × 每个 ID 2 字节），每个位置是 480 B：

- 全部 prompt 路由：64 × 1024 × 480 = **30 MiB**。
- 只补缺的 16 Ki prompt 路由：16 × 1024 × 480 = **7.5 MiB**。

这两个数字是返回张量的原始逻辑大小，仅覆盖 prompt 段；实际线上传输还要叠上输出路由、序列化和网络封装。路由数据走的是返回给客户端再拼接的路径，目前并没有现成的 P→D 路由直传。冷启动时，只要客户端和 D 都没存这段前缀，光靠 P 传 KV 跳过不了训练必需的 prompt 路由采集。

另一个边界是权重版本。文档默认在换权重时清缓存；如果显式保留缓存，旧 KV 和旧路由可以一起留下，记录的都是各位置最初计算时的权重。缓存块的 token 哈希只管 token 序列，承载不了权重版本和路由来源。系统若放开跨版本复用，建议明确写出允许的版本和区间，别拿 session ID 当成整条轨迹同版的保证。

## 3. 投机解码更快，RL 未必跟着快

按上游文档，R3 可以搭配常规的固定宽度投机验证；自适应验证、`PP > 1`、`DCP/PCP > 1` 在这条路径下启动即被拒绝。固定投机验证下，真正交给训练端的是目标模型前向产出的、且与最终提交 token 对齐的路由行。被丢弃的草稿后缀进不了训练轨迹；刚采样出来的替换 token 也要等下次前向消费再计入。草稿长度与实际接受量的关系，见[投机解码原理图解]({{ '/2026/11/28/mtp-dspark-dfly2-long-acceptance/' | relative_url }})。

问题就在这里：单轮接受长度拉长，缩短的主要是 D 的生成段。重复 Prefill、路由张量的返回与拼装、奖励验证和 learner 等批全留在关键路径上。公开的 [NIXL 配套传输提案](https://github.com/vllm-project/vllm/issues/55584)还在提案阶段，部署规划里先别把它算进去。另一个[前缀省略实验](https://github.com/vllm-project/vllm/issues/56402)在 Step 3.5 FP8、8 张 H200 上测过平均请求时延：关路由输出是 5.695 秒，全量输出 6.642 秒，省略已有前缀 5.793 秒。返回路径本身确实有成本，省掉已有前缀后时延贴近关路由；这组 H200 数据专门刻画返回路径，与 P/D 重算和昇腾平台是两回事。

## 4. 我会怎么测

我会先在同一版本、同模型、同资源、同 prompt/输出分布下跑三臂对照：P/D 下关 R3 作为纯系统开销基线；开 R3、客户端没有路由前缀；开 R3、客户端确实持有可用前缀。后两臂再扫固定投机宽度，把不支持的自适应模式排除在对照之外。

- **先验证正确性**：拿实际产生对应 KV 的那次执行当 oracle，逐位置比对逻辑 ID。专挑五个边界样例：首个拒绝位置、最后一个输出 token、跨块边界、缓存驱逐、中途换权重，分别卡住截断、偏移和版本。
- **再对系统账**：每次 rollout 直接统计 P 和 D 真正前向过的 prompt token 数，单看 KV 命中率会漏掉重算。把 P→D 的 KV 字节、返回的路由字节、编码及传输耗时拆开记，报告 P95 TTFT 和 rollout 完成时延。
- **最后看 learner 吃进了什么**：固定奖励规则、策略滞后约束和硬件预算，对比每秒进入训练的有效轨迹或完整组数、learner 等待时间和总 step 时间。两种训练口径本身不同，关 R3 的那一臂只用来估算纯系统开销。

排查优先级很简单，先找最大头：是 D 重复算了太多 prompt，路由返回拖太久，还是 learner 在等最后一条有效轨迹。投机解码能动的，只是其中一段。
