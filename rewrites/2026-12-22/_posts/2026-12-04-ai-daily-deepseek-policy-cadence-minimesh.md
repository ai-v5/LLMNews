---
title: "AI 日报：DeepSeek 明确暂缓开放权重条件，投机解码按请求记账"
date: 2026-12-04T05:34:00+08:00
summary: "DeepSeek 披露系统性风险政策，OpenAI 与 SpaceX 更新 Grok Build 协议；三篇系统论文拆解长上下文通信、投机解码排队与小集群互连。"
last_modified_at: "2026-12-22"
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
---

本期汇总北京时间 2026 年 12 月 4 日 05:30 前的动态：两条产业消息（DeepSeek 风险政策、Grok Build 协议），以及三篇 12 月 3 日在 arXiv 公开的推理与通信系统论文。

## 1. DeepSeek 明确了暂缓开放权重的触发条件

这是一套按部署渠道分开的放行规则，目前并未宣布哪款具体模型会闭源。

DeepSeek 的[政策摘要](https://fe-static.deepseek.com/chat/transparency/b1175a43248a48eecf814aea5f31a97ee12a229b3f11fc782d68e3d89424752e.pdf)封面只标“2026 年 12 月”，没有精确发布时间；[《华尔街日报》于 12 月 3 日 17:24 UTC 报道](https://www.wsj.com/tech/ai/deepseek-could-limit-its-most-powerful-models-citing-cyberattacks-7ba7c756)。按新规，模型只要在某个风险维度达到或超过前沿参照，开放权重前就必须完成红线分析，并在内部留存足够的安全余量。

同一个模型因此可能走向两种结果：托管访问继续开放，权重暂缓下载。托管服务上线后还能调整限制，权重一旦下载便难以收回，两边需要的证据自然不同。未来版本的评估结果以及哪款模型会触发这条规则，摘要里都没有公布。

## 2. Grok Build 保留 OpenAI 模型，现有集成暂时不用迁

正在用 Grok Build（原 Cursor）接 OpenAI 模型的团队，暂时不必按之前的切断计划紧急迁移。

[OpenAI 在 12 月 2 日更新了声明](https://openai.com/index/our-decision-on-cursor-following-its-acquisition-by-spacex/)，[路透社于 12 月 3 日 00:04 UTC 报道](https://www.reuters.com/business/media-telecom/openai-spacex-reach-deal-bring-openai-models-grok-build-2026-12-03/)。新协议保留了 Grok Build 内现有的 OpenAI 模型访问权限，并计划向更多开发者和企业开放 Astra。OpenAI 称协议加强了对模型和输出用途的保护，但完整合同、扩展名单和开始时间都没公布。

落地层面，具体能买到哪些模型、现有配额能否保住，还要等后续产品和合约条款。

## 3. Lightning CP：把长上下文通信塞进注意力算子

做长上下文并行，把跨卡流量按瓦片和依赖排进计算，比单独比较 collective 带宽更值得借鉴。

[12 月 3 日公开，v1](https://arxiv.org/list/cs.DC/recent)。[论文](https://arxiv.org/html/2612.04363v1)在 FlashAttention-4 实现里改了分工：搬运 warp 通过 NVLink，直接把分块写成接收端 GPU 计算所需的布局，其余 warp 边收边算。在 8 张 B200 上，跨四类形状的 kernel 几何平均达到各自最快基线的 1.39 倍；落到 LLM prefill 的 Transformer 前向延迟，降幅是 4%–17%——评估实际收益时看后者更准。

现有数据测的是单机前向 prefill。跨节点、反向传播和服务尾延迟论文里还没测。

## 4. Cadence：投机解码要按请求记账

报表里的平均接受长度，看不出是哪条请求在等。上线评估投机解码，建议盯达标吞吐和端到端尾延迟。

[12 月 3 日公开，v1](https://arxiv.org/list/cs.DC/recent)。[Cadence](https://arxiv.org/html/2612.04294v1) 给同批每条请求单独记账，追踪它发出的 token 和共同承担的步时，拿普通自回归解码作参照——快完成的请求不能替慢请求支付额外的验证时间。在单张 H200、Qwen3-32B 配 EAGLE-3 的解码实验中，高负载阶段平均每秒 33.8 个请求到达，Cadence 吞吐达到普通自回归的 1.30 倍、SGLang 默认投机策略的 1.26 倍；对照默认策略，退化请求占比（按论文定义）从 31.4% 降到 0.53%，被投机解码拖慢的请求大幅减少。

不过增益很吃负载结构。作者在带大量 prefill 且存在排队的迭代上另测了一组，Cadence 约为普通解码的 1.04 倍，远低于主解码实验，说明一旦 prefill 加重并出现排队，投机解码的加速空间会明显缩水。

## 5. MiniMesh：小集群先摸清转发、降频和路由，再选并行

搭小型设备集群做推理，先量瓶颈再定拓扑——换个通信拓扑，流水线阶段间的间歇等待反而可能让 GPU 降频。

[12 月 3 日公开，v1](https://arxiv.org/list/cs.DC/recent)。在这组[七台 M4 Mac mini 的实验](https://arxiv.org/html/2612.03838v1)里，雷雳 4 单跳带宽量到 11.01 Gbps，走 macOS 软件跨跳转发就跌到 186–424 Mbps，跨跳路径直接成了瓶颈。作者把就近链路、投机验证和 decode 阶段防降频打包起来，在短请求试验里把 27B 8-bit 模型的吞吐从默认 MLX 分布式配置的约 3.55 tok/s 提到 9.35 tok/s。这个提升是三项改动叠加的结果。

论文里的能耗数据只统计 GPU 自身读数，不含插座和独立 DRAM 功耗。
