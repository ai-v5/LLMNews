---
title: "会话落在同一台引擎，为何仍然丢缓存？SGLang 的 DP 粘性路由提案"
date: 2026-11-13T05:33:00+08:00
summary: "从一个未合入的调度补丁看多轮推理的局部性边界：引擎不等于缓存域，命中率高也未必更快。"
last_modified_at: "2026-12-22"
section: explainer
label: "推理系统解读"
tags: [SGLang, 推理, PrefixCache, 调度, 数据并行]
demo: false
sources:
  - title: "SGLang PR #50180"
    url: "https://github.com/sgl-project/sglang/pull/50180"
  - title: "所分析版本的 DP controller"
    url: "https://github.com/sgl-project/sglang/blob/419c827ef355eee022f34b843ded0e498d096e1c/python/sglang/srt/managers/data_parallel_controller.py"
  - title: "对应版本单元测试"
    url: "https://github.com/sgl-project/sglang/blob/419c827ef355eee022f34b843ded0e498d096e1c/test/registered/unit/managers/test_data_parallel_controller.py"
---

## 路由边界必须对齐缓存边界

多轮对话反复重算上一轮历史，原因未必在 KV cache 容量不够。问题可能出在路由上：请求被分进了同一台引擎里的另一个缓存域。

11 月 12 日公开的 SGLang [PR #50180](https://github.com/sgl-project/sglang/pull/50180) 还是个 open 提案。它不动模型、Attention 算法或卡间通信，只在 DP controller 里加一条按会话 key 绑定 rank 的策略。改动很小，思路却切中要害：让调度器从“只看单条请求”往前迈一步，开始面向“会持续发请求的会话”做决策。

该 PR 创建于 UTC 2026-11-12 20:33:15，落在 UTC 2026-11-11 21:33 至 2026-11-12 21:33 的筛选窗口内；元数据最后更新于 21:07:30，复核时仍处于 open 状态。下文代码分析基于 commit `419c827ef355eee022f34b843ded0e498d096e1c`。

## 一、两层路由之间的局部性断点

看一个常见的部署拓扑：

```text
多轮会话
   ↓ 入口按会话固定到引擎 A
引擎 A 的 DP controller
   ├─ DP rank 0：独立缓存域
   ├─ DP rank 1：独立缓存域
   └─ 其他 ranks
```

入口只认“引擎 A”，可复用的历史却躺在某个具体的 rank 上。引擎内部如果继续逐请求轮转，入口辛苦维持的粘性在进引擎那一刻就断了。两层各自都在做合理的决定，拼起来却互相拆台。

这里的 rank 指 DP 调度和缓存的逻辑域，实际执行拓扑由 TP、DP attention 等配置共同决定，和物理 GPU 未必一一对应。做性能建模时，我会先画出缓存驻留和请求分派的关系，再去数卡数。

## 二、补丁改了什么

提案新增的开关是 `--load-balance-method follow_routing_key`。OpenAI 接口通过 `X-SMG-Routing-Key` header 传 key，`/generate` 接口用请求体里的 `routing_key` 字段。

按 commit 里 [controller 代码](https://github.com/sgl-project/sglang/blob/419c827ef355eee022f34b843ded0e498d096e1c/python/sglang/srt/managers/data_parallel_controller.py#L915-L930) 的实现，调度顺序是四步：

1. 外部显式指定了 DP rank，直接照办。
2. 带 routing key 且映射的 rank 仍活跃，继续发过去，并更新请求预算。
3. 新 key 或旧 rank 失效，按请求数负载重新选一个 rank。
4. 不带 key 的请求直接走请求数策略，不写映射。

背后的映射表容量为 65,536，存 key 的哈希值，命中时刷新最近使用次序。它只负责请求去哪儿，不管搬运 KV，也不维护跨 rank 的全局缓存索引。记录被淘汰或 rank 挂掉后，请求会被重新分派——可能丢掉局部性，但执行路径还在。

有一处设计很关键：只要已有会话的 rank 还活跃，当前负载再高也不会推翻既有映射。对应的[单元测试](https://github.com/sgl-project/sglang/blob/419c827ef355eee022f34b843ded0e498d096e1c/test/registered/unit/managers/test_data_parallel_controller.py)专门验了“原 rank 已经最忙，请求仍留在该 rank”的场景。作者选的是一条清晰、好解释的优先级规则，把缓存亲和放在当下负载前面。

## 三、作者跑出的实验数据

[PR 实验说明](https://github.com/sgl-project/sglang/pull/50180) 用的环境是四张 H200、Qwen3.6-35B-A3B-FP8、TP4/DP4 配 DP attention。负载为 64 个并发会话各跑 8 轮：共享 300 词的系统提示，每轮新增 220 词，贪心解码生成 64 tokens 后追加进历史。PR 中报告的结果如下：

| 策略 | 第 2–8 轮 prompt token 缓存命中占比 | 整段运行耗时 |
|---|---:|---:|
| 轮转 | 54.1% | 43.8 秒 |
| 按请求数 | 52.4% | 51.9 秒 |
| 会话 key 亲和 | 83.6% | 34.5 秒 |

对比轮转，整批耗时缩短了约 21.2%，等价运行速率提升到约 1.27 倍。这个数字反映的是同长度并发批次的总完工时间：少算第 2–8 轮的重复前缀让整批早点跑完，单请求延迟降幅未必都是 21.2%，GPU 本身算力也没涨 27%。如果要拿去预测线上收益，还得补上多次重复实验的分布、尾延迟和长短混合会话的数据。

## 四、命中更多，为何未必更快

用本文的简化分析模型来算，同一条请求摆在两条路上：

- 留在原 rank：排队时间 + 复用前缀后的剩余计算。
- 去较空 rank：较短排队时间 + 缓存未命中带来的重算。

合不合算，就看一个不等式：

```text
留在原 rank 值得 ⇔ 节省的重算时间 > 额外排队时间
```

如果系统支持跨域搬运 KV，右侧或替代路径里还要加上传输、格式转换和同步开销。PR #50180 全靠路由亲和减少重算，KV 原地不动，高速互联能提供的跨卡搬运能力不在它的收益范围内。

这个模型顺便解释了为什么“按请求数最少”在表里垫底（51.9 秒，比轮转还慢）。一条带长历史且未命中的请求，开销可能远超几条短请求。请求数只是个粗糙的代理指标；就算换成 token 数也照样失真，因为命中前缀和新增 token 的计算成本差得很远。

反过来，一直保住亲和也会翻车。少数长会话把单个 rank 打满、其他任务挤掉缓存、会话停顿很久才恢复，或者路由表还留着映射、底下的缓存早已被淘汰——路由记得会话和缓存还留着历史，完全是两件独立的状态。

## 五、落地验证和下一步方向

面对多轮 Agent 和长上下文服务，建议按下面的矩阵压测，别只跑等长聊天循环：

| 维度 | 应观察的信号 |
|---|---|
| 短长会话混合、热点会话 | rank 间队列差异、p95/p99 首 token 延迟 |
| 不同 KV 容量与淘汰压力 | 映射命中但 prefix cache 未命中的比例 |
| 会话暂停、rank 故障与重启 | 重分派后的恢复代价，是否出现突发重算 |
| 连续批处理与混合输出长度 | 总吞吐和单会话响应是否同时改善 |
| 与 DP-aware 网关组合 | 两层路由是否一致，显式 rank 覆盖是否符合预期 |

往架构深处走，我建议的下一步是把亲和从硬约束改成软偏好：只有原 rank 的额外等待超过预估重算代价时，才把请求迁出去。这是现有补丁之外的方向。真要做起来，得先备齐可信的缓存驻留信号、队列估计和稳定的成本模型，也要承担随之而来的维护和正确性开销。

## 六、怎么看那排 CI 红灯

别看到 PR 页面挂着红叉就断定代码有 bug。顺着当前 head 查了 [Base](https://github.com/sgl-project/sglang/actions/runs/43306943535)、[Extra](https://github.com/sgl-project/sglang/actions/runs/43306943135) 和 [AMD](https://github.com/sgl-project/sglang/actions/runs/43306943230) 三个工作流，失败点都在 gate 步骤 `Require run-ci label (optional)`。后面的主要测试直接跳过，汇总任务跟着标红。

现在的状态很明确：作者报告本地单元测试通过，公开 CI 上的 GPU 测试还没实际跑起来。另外，性能表也没有绑定到最后一次 force-push 后的精确 head。跟进这个 PR 时，把作者本地验证、实验报告和公开 CI 三件事分开记录会更清楚。

## 最后的判断

这个小补丁最值得带走的，其实是一个审查部署时必问的问题：**我的入口路由、内部调度与 KV 缓存，有没有对齐同一个局部性边界？**

GPU 和 NPU 推理系统都逃不开这个问题。这次公开实验跑在 H200 上，昇腾平台的适配和收益需要单独验证。但排查思路是一样的：先弄清状态驻留在哪儿，再决定怎么调度，往往比先纠结卡间带宽或再叠一层缓存更接近真正的瓶颈。
