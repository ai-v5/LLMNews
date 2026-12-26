---
title: "AI 日报｜Claude 5.6 上线，GPT-Ada 开放合作方预览"
date: 2026-12-22T05:30:00+08:00
summary: "Opus 和 Sonnet 5.6 价格不变；Voyager 展示 GPT-Ada 做芯片设计和推理成本优化。另有 Mooncake 元数据尾延迟、verl 多标签交叉熵和 MoE 路由回放。"
last_modified_at: "2026-12-22"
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
---

本期覆盖北京时间 12 月 21 日 05:30 至 22 日 05:30。厂商公告只标日期的按原日期记录。

## 1. Claude Opus 5.6 与 Sonnet 5.6 正式发布

**12 月 21 日。** [Claude 更新日志](https://claude.com/changelog?stage=ga)宣布两款模型正式可用。按 [API 规格](https://platform.claude.com/docs/en/models/overview)，两者都是 1M 上下文、128K 最大输出，默认 effort 为 medium，自适应思考常开。价格沿用 5.5：每百万输入/输出 token，Opus **$4 / $20**，Sonnet **$2 / $10**。单价没变，单次任务的花费却可能变——迁移时建议先固定 effort，对比输出长度、可验证成功率和工具调用次数。开了零数据保留的团队，记得先确认 Opus 的资格和配置。

## 2. Voyager：GPT-Ada 先给合作方用

**12 月 21 日。** [OpenAI Voyager](https://openai.com/index/voyager/) 计划向参与的公司和研究机构开放 GPT-Ada，暂不提供公开 API。公布的案例之一是用 AgentX 1.0 优化 Kimi K3.1-Pro 的部署，比较 GB300 NVL72、MI355X 等配置：在同等流量的硬件成本情景下，按目标生成速度不同，原本 **1 亿美元的成本最低可压到 2,800 万美元**，基准经 SemiAnalysis 验证。另一个案例是 RV64GC 芯片设计，通过验证的 GPT-Ada 设计平均估算吞吐达到参考核的 **5.0 倍**，依据是仿真 IPC 和估算频率。

## 3. Mooncake：TCP 元数据请求不再挤一条连接

**21 日 13:38 合入。** [Mooncake #6678](https://github.com/kvcache-ai/Mooncake/pull/6678) 让 TCP MasterClient 的在途 RPC 按需分配连接（连接池上限 512），避免大量请求争用同一条连接。作者固定 Master，用两种轨迹各测三次：中位吞吐分别从 **126.1k 升到 165.2k**、**61.8k 升到 91.9k ops/s**，Get P99 分别从 **5.16 降到 3.40 ms**、**11.91 降到 9.22 ms**。改动只涉及 Master 元数据面，KV 数据搬运不受影响。压测时建议同时盯活跃连接数、服务端队列和 Get 尾延迟，确认瓶颈到底挪到了哪里。

## 4. verl：多标签交叉熵重构，收益看形状

**21 日 18:49 合入。** [verl #9403](https://github.com/verl-project/verl/pull/9403) 重写了 CUDA 和昇腾上的多标签线性交叉熵。作者在 950PR、TileLang/BF16、词表 37,984、K=257 的算子对照中，前反向合计在 2,048×1,024 形状从 **25.23 ms 降到 2.38 ms**，在 8,192×5,120 从 **117.51 ms 降到 39.95 ms**；但同表里 K=1 的大形状只快约 1.01 倍。也就是说，候选数越多收益越大。用于多候选蒸馏时，先按实际的 K、token 数和词表分片估一下这段占整步多少时间，再决定是否值得切换。

## 5. verl：FSDPTurbo actor 支持重放 rollout 的专家路由

**21 日 11:04 合入。** [verl #9102](https://github.com/verl-project/verl/pull/9102) 给 FSDPTurbo actor 接入 R3：训练端直接复用 rollout 时记录的专家选择，不再自己重新选路；拦截、回退和快照重算交给 FSDPTurbo 的执行计划处理。作者报告 **5 项 CPU 测试全部通过**，其中包括原版 Hugging Face Qwen3 MoE 的前向和反向。目前打通的是路由元数据链路，加速卡和集群规模的 RL 训练还有待后续验证。
