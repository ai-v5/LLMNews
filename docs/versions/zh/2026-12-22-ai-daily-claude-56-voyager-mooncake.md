---
title: "AI 日报｜Claude 5.6 上线，GPT-Ada 开始向合作方预览"
date: 2026-12-22T05:30:00+08:00
summary: "两款 Claude 维持原档价格；Voyager 展示芯片与推理优化。另看 Mooncake 元数据尾延迟、verl 多标签损失和路由回放。"
section: daily
label: "AI 动态"
tags: [模型, 推理, 训练, Claude, Mooncake]
demo: false
sources:
  - title: "Claude release notes"
    url: "https://claude.com/changelog?stage=ga"
  - title: "Claude model specifications"
    url: "https://platform.claude.com/docs/en/models/overview"
  - title: "OpenAI Voyager"
    url: "https://openai.com/index/voyager/"
  - title: "Mooncake #6678"
    url: "https://github.com/kvcache-ai/Mooncake/pull/6678"
  - title: "verl #9403"
    url: "https://github.com/verl-project/verl/pull/9403"
  - title: "verl #9102"
    url: "https://github.com/verl-project/verl/pull/9102"
layout: post
lang: zh-CN
version_of: /2026/12/22/ai-daily-claude-56-voyager-mooncake/
permalink: /2026/12/22/ai-daily-claude-56-voyager-mooncake/v1/
alternate: /en/2026/12/22/ai-daily-claude-56-voyager-mooncake/v1/
---

本期观察窗口：北京时间 12 月 21 日 05:30 至 12 月 22 日 05:30。厂商公告只给日期的按原日期记录；测试数字来自原始报告或 PR，未独立复跑。

## 1. Claude Opus 5.6 和 Sonnet 5.6 正式可用

**官方发布日期 12 月 21 日。** [Claude 更新日志](https://claude.com/changelog?stage=ga) 宣布两款模型正式推出。[API 规格](https://platform.claude.com/docs/en/models/overview) 列出两者均为 1M 上下文、128K 最大输出，默认 effort 为 medium，自适应思考常开。每百万输入/输出 token 的标价仍分别是 Opus **$4/$20**、Sonnet **$2/$10**，与各自 5.5 相同。单位价不变不等于一次任务账单不变；迁移时先固定 effort，观察输出长度、可验证成功率和工具调用开销。使用零数据保留的团队还应先核对 Opus 的资格和配置。

## 2. Voyager 先让合作方使用 GPT-Ada

**官方发布日期 12 月 21 日。** [OpenAI Voyager](https://openai.com/index/voyager/) 把 GPT-Ada 提供给参与计划的公司和研究机构，不是普遍可用的 API 发布。公开例子里，使用 AgentX 1.0 优化 Kimi K3.1-Pro，比较 GB300 NVL72 和 MI355X 等配置；OpenAI 报告经 SemiAnalysis 验证的基准，在同流量的硬件成本情景下，随目标生成速度不同，**1 亿美元最低可到 2,800 万美元**。这不是实际采购账单，也不是同型号换所有业务都省 72%。另一个 RV64GC 芯片设计实验里，通过验证的 GPT-Ada 设计平均估算吞吐为参考核的 **5.0×**，来自仿真 IPC 与估算频率，不是流片实测。

## 3. Mooncake：TCP 元数据不再挤同一条连接

**21 日 13:38，北京时间合入。** [Mooncake #6678](https://github.com/kvcache-ai/Mooncake/pull/6678) 在 TCP MasterClient 路径让在途 RPC 按需分配连接，连接池上限 512，避免过多请求在同一连接争用。作者固定 Master、用两种轨迹各三次对照，报告中位吞吐 **126.1k→165.2k**、**61.8k→91.9k ops/s**，对应 Get P99 **5.16→3.40**、**11.91→9.22 ms**。这是 Master 元数据面，不是 KV 数据搬运、RDMA、SSD 或线上首字收益。压测时同步看活跃连接、服务端队列和 Get 尾延迟，才能知道瓶颈是否真的转移。

## 4. verl：多标签交叉熵优化，收益随形状变化很大

**21 日 18:49，北京时间合入。** [verl #9403](https://github.com/verl-project/verl/pull/9403) 重构了 CUDA 和昇腾的多标签线性交叉熵路径。作者在 950PR、TileLang/BF16、词表 37,984、K=257 的算子对照里，前反向合计在 2,048×1,024 从 **25.23→2.38 ms**，在 8,192×5,120 从 **117.51→39.95 ms**；同表另一个 K=1 大形状只有约 1.01×。这些是局部损失算子，而非训练步时或 MFU。若用于多候选蒸馏，先按真实 K、token 数和词表分片估算覆盖比例，再测整步。

## 5. verl：FSDPTurbo actor 可以重放 rollout 的专家路由

**21 日 11:04，北京时间合入。** [verl #9102](https://github.com/verl-project/verl/pull/9102) 给 FSDPTurbo actor 接入 R3：用 rollout 记录的专家选择，避免训练端自行重选路线；拦截、回退和重算快照交给 FSDPTurbo 的计划处理。作者报告 **5 项 CPU 测试通过**，含原版 Hugging Face Qwen3 MoE 的前反向。它说明路由元数据接得上，不等于加速卡、长序列或集群 RL 已验证，也不是收敛、吞吐或策略一致性的证明。
