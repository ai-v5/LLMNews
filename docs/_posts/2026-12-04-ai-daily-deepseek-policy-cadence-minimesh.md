---
title: "AI 日报：DeepSeek 公开权重发布门槛，投机解码开始算每条请求的账"
date: 2026-12-04T05:34:00+08:00
summary: "DeepSeek 披露系统性风险政策，OpenAI 与 SpaceX 更新 Grok Build 协议。三项系统研究拆解长上下文通信、投机解码排队和小型设备互连。"
section: daily
label: "AI 动态"
tags: ["AI 新闻", "推理", "开放权重"]
demo: false
sources:
  - title: "DeepSeek 系统性风险管理政策摘要"
    url: "https://fe-static.deepseek.com/chat/transparency/b1175a43248a48eecf814aea5f31a97ee12a229b3f11fc782d68e3d89424752e.pdf"
  - title: "《华尔街日报》12 月 3 日报道"
    url: "https://www.wsj.com/tech/ai/deepseek-could-limit-its-most-powerful-models-citing-cyberattacks-7ba7c756"
  - title: "OpenAI 关于 Cursor 的更新"
    url: "https://openai.com/index/our-decision-on-cursor-following-its-acquisition-by-spacex/"
  - title: "路透社 12 月 3 日报道"
    url: "https://www.reuters.com/business/media-telecom/openai-spacex-reach-deal-bring-openai-models-grok-build-2026-12-03/"
  - title: "arXiv 12 月 3 日公开列表"
    url: "https://arxiv.org/list/cs.DC/recent"
  - title: "Lightning Context Parallel v1"
    url: "https://arxiv.org/html/2612.04363v1"
  - title: "Cadence v1"
    url: "https://arxiv.org/html/2612.04294v1"
  - title: "MiniMesh v1"
    url: "https://arxiv.org/html/2612.03838v1"
editorial_version: v2
last_modified_at: '2026-12-26'
---


**资料截止：北京时间 2026 年 12 月 4 日 05:30。** 论文按 arXiv 公开列表日期归入本期，单独区分投稿与公开。两条产业消息分别注明原文日期和窗口内的报道时间。

## 1. DeepSeek 明确了暂缓开放权重的触发条件

[政策摘要](https://fe-static.deepseek.com/chat/transparency/b1175a43248a48eecf814aea5f31a97ee12a229b3f11fc782d68e3d89424752e.pdf)封面只写“2026 年 12 月”，没有精确发布时间；[《华尔街日报》在 12 月 3 日 17:24 UTC 报道](https://www.wsj.com/tech/ai/deepseek-could-limit-its-most-powerful-models-citing-cyberattacks-7ba7c756)。DeepSeek 按部署渠道分别作放行判断。按新规，模型只要在某个风险维度达到或超过前沿参照，开放权重前就必须完成红线分析，并在内部留存足够的安全余量。**这是一项发布条件，并未宣布某个具体模型闭源。**

同一个模型因此可能走向两种结果：托管访问继续开放，权重暂缓下载。托管服务上线后还能调整限制，权重一旦下载便难以收回，两边需要的证据自然不同。未来版本的评估结果以及哪款模型会触发这条规则，摘要里都没有公布。

## 2. Grok Build 保留 OpenAI 模型

[OpenAI 在 12 月 2 日更新声明](https://openai.com/index/our-decision-on-cursor-following-its-acquisition-by-spacex/)，[路透社于 12 月 3 日 00:04 UTC 报道](https://www.reuters.com/business/media-telecom/openai-spacex-reach-deal-bring-openai-models-grok-build-2026-12-03/)。新协议保留了 Grok Build 内现有的 OpenAI 模型访问权限，并计划向更多开发者和企业开放 Astra。OpenAI 说协议加强了对模型和输出用途的保护，但没有公布完整合同、扩展名单或开始时间。

对团队来说，能确认的是现有集成不用因为之前的切断计划立即迁移。具体可买什么、能否保持现有配额，仍要等产品和合约条款。

## 3. Lightning CP：把长上下文通信塞进注意力算子

[12 月 3 日公开，v1](https://arxiv.org/list/cs.DC/recent)。[论文](https://arxiv.org/html/2612.04363v1)在 FlashAttention-4 实现里改了分工：搬运 warp 通过 NVLink，直接把分块写成接收端 GPU 计算所需的布局，其余 warp 边收边算。八张 B200 上，跨四类形状的 kernel 几何平均是每个形状最快基线的 1.39 倍；LLM prefill 的 Transformer 前向延迟降 4%–17%。

值得复用的是把设备间流量按瓦片和依赖排进计算，而不是只比较单独 collective 的带宽。结果不覆盖跨节点、反向或服务尾延迟。

## 4. Cadence：投机解码要按请求记账

[12 月 3 日公开，v1](https://arxiv.org/list/cs.DC/recent)。[Cadence](https://arxiv.org/html/2612.04294v1) 给同批每条请求单独记账，追踪它发出的 token 和共同承担的步时，拿普通自回归解码作参照——快完成的请求不能替慢请求支付额外的验证时间。在单张 H200、Qwen3-32B 配 EAGLE-3 的解码实验中，高负载阶段平均每秒 33.8 个请求到达，Cadence 吞吐达到普通自回归的 1.30 倍、SGLang 默认投机策略的 1.26 倍；对照默认策略，退化请求占比（按论文定义）从 31.4% 降到 0.53%，被投机解码拖慢的请求大幅减少。

值得关注：数据表里的平均接受长度不会告诉你谁在等待。作者另测带大量 prefill 且存在排队的迭代，Cadence 约为普通解码的 1.04 倍，远小于主解码试验。上线要看达标吞吐与端到端尾延迟。

## 5. MiniMesh：小集群先摸清转发、降频和路由，再选并行

[12 月 3 日公开，v1](https://arxiv.org/list/cs.DC/recent)。[七台 M4 Mac mini 实验](https://arxiv.org/html/2612.03838v1)里，雷雳 4 单跳量到 11.01 Gbps，macOS 软件跨跳转发情景只有 186–424 Mbps。作者把就近链路、投机验证和 decode 阶段防降频组合，在短请求试验让 27B 8-bit 模型从默认 MLX 分布式配置的约 3.55 提升至 9.35 tok/s。这个增益不是单独升级互连的收益。

值得关注的是先找到瓶颈所在：换一个通信拓扑，GPU 可能反而因为间歇等待而降频。论文的 GPU 能耗没有包含插座和单独 DRAM 功耗，不能拿来估整机能效。
