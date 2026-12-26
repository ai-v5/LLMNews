---
layout: post
title: "KV 命中后为什么还会答错：vLLM-Ascend 的三道正确性闸门"
date: 2026-11-26T05:30:00+08:00
last_modified_at: "2026-12-22"
summary: "拆解 AscendStore 分组前缀恢复、Mooncake PP 分段重排和 PCP 滑窗回放三项独立修复，给出一份把正确结果计入 goodput 的上线验收表。"
section: explainer
label: "推理系统与缓存正确性"
tags: [vLLM-Ascend, AscendStore, Mooncake, KV缓存, PCP, PD分离]
demo: false
sources:
  - title: "vLLM-Ascend #21167：AscendStore 细粒度前缀恢复"
    url: "https://github.com/vllm-project/vllm-ascend/pull/21167"
  - title: "vLLM-Ascend #18476：Mooncake 缓存组选择与 PP 重排"
    url: "https://github.com/vllm-project/vllm-ascend/pull/18476"
  - title: "vLLM-Ascend #22453：PCP 下的前缀命中回放"
    url: "https://github.com/vllm-project/vllm-ascend/pull/22453"
  - title: "PCP 的独立 A2 复验与 padding 说明"
    url: "https://github.com/vllm-project/vllm-ascend/pull/22453#issuecomment-7011095432"
---

缓存报了命中，连接器收到了字节，HTTP 也返回了 200，模型却可能答错，甚至一个有效 token 都没吐出来。**命中只找到了候选前缀；要想正确复用，后面还必须同时满足三个条件：恢复同一段逻辑前缀，落到接收端可读的布局，再按一致的并行计划执行回放。**

北京时间 11 月 26 日 05:30 前的 24 小时内，vLLM-Ascend 主干先后合入三项独立变更，各自跑在不同模型、拓扑和实验上，正好堵住了这三道口子。发版或跟进分支时，建议直接核对下表里的合入提交号。

| 北京时间 11 月 25 日 | 主干变更 | 确认的合入提交 |
| --- | --- | --- |
| 20:31:16 | AscendStore 细粒度前缀恢复 | [`a5df188`](https://github.com/vllm-project/vllm-ascend/commit/a5df1888be2e244e2178cef76c67859cdd9d4c8a) |
| 21:26:22 | Mooncake 缓存组选取与 PP 重排 | [`c19e26d`](https://github.com/vllm-project/vllm-ascend/commit/c19e26d320566fb0a2f204da8c2fc8ba38dd0e8c) |
| 21:40:02 | PCP 滑窗前缀回放 | [`0f63cfa`](https://github.com/vllm-project/vllm-ascend/commit/0f63cfa1a52225f301ffd4a335b8daa3028c283f) |

此前那篇[连续前缀 offload 解读]({{ '/2026/11/23/vllm-kv-contiguous-prefix-offload/' | relative_url }})讲的是怎么留下更多可复用的连续前缀；这篇往下走一步，看找到前缀之后，怎么确认它能被后续计算正确吃下去。

## 第一关：逻辑命中位置、物理页和可恢复状态是三回事

同时包含 Attention 和 Mamba 类递归状态的模型，恢复前缀时容易在粒度上踩坑。Attention 可以直接从物理页里读一段逻辑前缀的 K/V，递归状态却必须有对应的检查点。哪怕 Attention 命中了更长的前缀，只要另一组状态只能在更早的位置恢复，整条请求就得退回到那个共同位置继续算。

[AscendStore #21167](https://github.com/vllm-project/vllm-ascend/pull/21167) 在 bulk 路径上用精确存储哈希键配合 Core 缓存管理器，算出所有组都能恢复的共同前缀，同时把本地 HBM 已命中前缀和推测回放考虑进来。加载时带上各组尾 key：Attention 恢复物理页，Mamba 恢复精确检查点；检查点块在 bulk save 完成前保持固定，防止状态被提前释放。涉及 EAGLE 回放的角色，所有 Mamba 组统一对齐到调度器共有的检查点边界。

因此，`--prefix-match-unit 64` 里的 64 是逻辑匹配粒度。物理页还是原来的大小，单次传输量也不必卡在 64 token；命中页内位置，同样要求那个点上真的存有递归状态检查点。

| Qwen3.5-35B-A3B；MRv2、MTP、APC；PMU=64 | HBM-only / external-only 恢复位置 | 双路径 64-token 续写 | 与 cold 精确一致的位置 |
| --- | --- | --- | --- |
| Memcache bulk、Mooncake bulk；混合部署 TP2/DP1 | 均为 2,112 / 2,176 / 2,240 | 三档均相同 | 2,176 / 2,240 |
| Memcache bulk、Mooncake bulk；P/D 每角色 TP2/DP1 | 均为 2,112 / 2,176 / 2,240 | 三档均相同 | 2,112 |

这组结果来自作者报告的定向请求检查。仔细看最后一列：混合部署在 2,112 上偏离了 cold，P/D 部署则是在 2,176 和 2,240 上偏离了 cold——尽管两种缓存恢复路径在这三档上的 64-token 续写彼此完全一致。工程上验恢复逻辑时，我会把 cold 当成必选基线，只比对两条缓存路径会漏掉共同偏差。另外，Mooncake 公开的 GPQA 跑测全程零缓存命中；没设 PMU 时，Mooncake P/D 样本停在 HIXL 初始化阶段，目前还缺固定粒度下的 P/D 对照数据。

## 第二关：字节收到了，Decode 还得按自己的布局读到

P（prefill）和 D（decode）采用不同的 KV-head 分片时，Decode 收到的字节还停留在传输布局，必须先重排再进计算。[Mooncake #18476](https://github.com/vllm-project/vllm-ascend/pull/18476) 修掉了接收端两个各自独立的 bug：

- **选对组。** 用已注册传输组的名字和索引跟当前层集合求交。只解析层号容易把单张量的 index cache 混进双张量 K/V 组，也可能漏掉重编号的 draft cache。
- **收齐段。** 同一请求、同一 CP 分片下，不同 P 的 PP stage 会各自贡献一部分层。旧代码直接覆盖待重排描述符，最后可能只剩收尾那一段。新代码改成在锁内累积描述符，等所有拉取结束后统一消费一次，并保留失败清理逻辑。HTTP 返回 200 时字节确实到了，但只要有一部分层没重排，输出照样错。

公开复现拓扑是 P TP4/PP4 → D TP2/PP1，D 侧开 DP16。这里真正触发 KV-head 重排的是两端不同的 TP/head 分片，PP4→PP1 本身未必会触发它。11 月 18 日作者在 A3 上做的功能验证里，只修组选择时 12/20 条请求正确，补上分段累积后升到 20/20；冷缓存 P/D 与本地 prefill 的配对检查 4/4 全部正确。这 40 个百分点的跳升出自 20 条功能样本，足够证实两处根因都被堵住了，线上正确率能抬多少还得放到真实流量里量。11 月 25 日 rebase 后跑过了 34 项定向 CPU 回归（覆盖 PP4 全部 24 种登记顺序），接下来补一轮 NPU 性能测验就能把账算齐。

## 第三关：各 PCP rank 得执行同一份合法回放计划

DeepSeek-V4.1-Flash 的滑窗有界回放只重算一部分历史。启用 prefix cache 和 `--swa-bounded-replay` 后，作者发现 PCP（prefill 上下文并行）大于 1 时，部分 warm hit 只会吐出 EOS；冷请求和 PCP1 都正常。[PCP #22453](https://github.com/vllm-project/vllm-ascend/pull/22453) 定位到的根因很直接：判断逻辑拿**全局留存的 128 行**去比 **rank 本地的 padded 宽度（约 30 行）**。

两边的统计范围根本不同，结果 PCP8 的命中请求被错踢出紧凑回放，中段层改用了普通路径上的回放边界。最终修复改成按全局条件决定：对于已命中缓存、确实需要裁剪的请求走紧凑回放；冷请求仍只在能省行数时走这条路径。关键是所有 rank 拿的是同一份全局决策。

| 硬件验证 | 结果 | 覆盖范围 |
| --- | --- | --- |
| 作者：16×910B2C，TP1/DP2/PCP8/EP16 | 8K warm hit 不再只出 EOS，找回预期内容但标点异于 cold；32K warm 的 token ID 与 cold 一致 | 服务上限设为 1M，实测覆盖 8K 和 32K，未测吞吐 |
| 独立 reviewer：8×910B3，单引擎 PCP8/EP8，W4A8，15,092-token 定向请求 | 两次 warm hit 的 EOS-only 从 2/2 降到 0/2；修复前后 cold ID 相同 | 单引擎排除了 DP 改道混杂；部分 warm 输出与 cold 存在逐 token 差异 |

修正确性是有计算代价的。现有 PCP 紧凑回放会把每个 rank 都补到全局保留宽度；按 reviewer 给出的例子，中段 21–39 层从旧错路径的约 30 行/rank 涨到约 128 行/rank，nominal 形状扩大了约 4.27×。4.27× 反映的是这个示例里的张量形状变化，建议上线时实测有效 FLOPs、单步耗时和端到端时延，把账算清楚。reviewer 也在[范围说明](https://github.com/vllm-project/vllm-ascend/pull/22453#issuecomment-7011095432)里提了一个后续优化方向：让各 rank 对齐到本地保留行数的全局最大值，而不是全局行数之和。这项改动还没进本次合入，落地前需要把新增 collective、图形状适配和位置映射的开销一并测进来。

## 上线验收：先把正确性卡死，再算 goodput

把三条修复放到一起看，验收思路很清楚：沿数据生命周期拆成四层，每次只改一个变量，所有模式共用同一批请求分母。

| 验收对象 | 建议对照 | 必须留存的证据 |
| --- | --- | --- |
| 逻辑恢复 | cold / HBM-only / external-only；绕 PMU 的 63/64/65 与物理页边界探测；MTP 开关分开 | 实际命中源、每组尾 key、共同恢复的 token 区间、递归检查点 |
| 布局交付 | 同 TP 与异 TP；多种合法 PP 到达次序；并发请求叠加 CP 分片 | 本次重排的组、层段与 shard、完成信号；可行时对照规范布局做逐 rank checksum |
| 回放消费 | PCP1 对比 PCP8；同一 warm 请求固定到缓存所在的引擎；逐个开启有界回放与 MTP | 每 rank 的窗口位置、owner、有效/填充行数、原始 token ID、finish reason 与任务结果 |
| 端到端验收 | 固定模型权重、dtype、采样、输入/到达节奏和种子；支持时做确定性对照，否则按任务判据判定 | 每种模式的总尝试、验证命中、有效、无效和超时数；EOS-only 计为失败 |

主指标建议直接定为：**合格请求 goodput = 内容正确且满足预设 TTFT/端到端时延 SLO 的请求数 ÷ 同一墙钟窗口**。汇报延迟时，把有效请求的 p95/p99 跟全量请求的无效、错误和超时数摆在一起看；过滤失败后再报 p99 会把服务能力算高。命中率、搬运字节和 HTTP 成功率继续留作分层计数，它们各自回答候选有没有找到、字节有没有搬完、协议有没有通。

排查起来，直接把这串状态写进日志：**命中候选 → 同一逻辑前缀 → 可消费的目的布局 → 各 rank 一致回放 → 正确结果**。每过一关单独打点，出现慢请求或错答案时一眼就能定位卡在哪一步，也能看清一次缓存命中到底省下了多少活。
