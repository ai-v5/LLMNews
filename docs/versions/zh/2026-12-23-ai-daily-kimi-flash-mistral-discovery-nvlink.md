---
title: "AI 日报：Kimi 推出首款 Flash，Megatron 把跨节点状态搬到 NVLink"
date: 2026-12-23T05:33:00+08:00
summary: "Kimi K3.2 Flash、Mistral 科学团队、AMD 金奈验证中心、A3 稀疏注意力与 Megatron 状态转移。"
section: daily
label: "AI 动态"
tags: ["Kimi","Mistral","Megatron","SGLang","AI 动态"]
demo: false
sources:
  - title: "Moonshot：Kimi K3.2 Flash 发布"
    url: "https://www.kimi.com/en/blog/kimi-k3-2-flash"
  - title: "Artificial Analysis：Kimi K3.2 Flash 评测"
    url: "https://artificialanalysis.ai/es/articles/kimi-k3-2-flash"
  - title: "Mistral Discovery 公告"
    url: "https://mistral.ai/news/mistral-discovery/"
  - title: "HCLTech AMD AI Factory Hub 公告"
    url: "https://www.hcltech.com/press-releases/hcltech-launches-amd-ai-factory-hub"
  - title: "SGLang #52107"
    url: "https://github.com/sgl-project/sglang/pull/52107"
  - title: "Megatron #10325"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/10325"
layout: post
lang: zh-CN
version_of: /2026/12/23/ai-daily-kimi-flash-mistral-discovery-nvlink/
permalink: /2026/12/23/ai-daily-kimi-flash-mistral-discovery-nvlink/v1/
alternate: /en/2026/12/23/ai-daily-kimi-flash-mistral-discovery-nvlink/v1/
---

资料核验截至北京时间 2026 年 12 月 23 日 05:33，覆盖此前约 24 小时。昨天另有 [GPT-Ada 专项研究]({{ '/2026/12/22/gpt-ada-voyager-capabilities/' | relative_url }})，本期不重复发布。

## 1. Kimi 推出首款 Flash，长任务仍要看 token 总量

**12 月 22 日，月之暗面公告。** K3.2 Flash 开始在 Kimi Work、Kimi Code、网页及应用分批上线。支持 1M token 上下文、原生图像和视频输入；API 与开放权重计划在未来几周推出。预告单价每百万输入 $0.30、输出 $1.20、缓存命中输入 $0.006。官方还称适配优化了昇腾 950DT 和真武 M890，未公开对应吞吐与精度对照细节。

[Artificial Analysis v5.1](https://artificialanalysis.ai/es/articles/kimi-k3-2-flash) 给 Flash 和 K3.1 Pro 都打 43 分，但 Flash 每道指数任务平均输出 277K token，Pro 为 81K，约 3.42 倍；不是所有难题智能相同。**为什么值得看：** 平价模型做并行子任务很有吸引力，但单价低不保证单任务账单低；部署还应核对完成率、尝试次数、返工与尾延迟。权重未放出前不猜架构和全参。

## 2. Mistral 增设科学研究团队 Discovery

**12 月 22 日，Mistral 原文。** 将领域科学家、模型研究人员与工程师纳入一个团队。公告提到约十余名科学家、同 CNRS、INRIA 及数学界合作的开放数学数据计划，以及此前与 CERN 的物理研究。新事件是团队和研究计划，不是宣布新权重。

**为什么值得看：** 研究工具要能供不同机构复核。观察后续实际开放的数据、模型、实验流程，不能把合作清单当作已经发表的科研突破。

## 3. AMD 与 HCLTech 在金奈设企业验证中心

**12 月 22 日，HCLTech 官方新闻稿。** AMD AI Factory Hub 让企业在规模部署前评估 Instinct、EPYC、Ryzen AI 和 ROCm 方案，涉及云端、企业与端侧。未披露 GPU 型号和卡数，也不是可租用的生产集群容量公告。

**为什么值得看：** 选型往往卡在负载复现、软件兼容和上线运维。验证中心能不能节省这笔时间，要看后续公开的同负载对照，而不是仅有硬件品牌。

## 4. SGLang 在 A3 将稀疏注意力的块号交给后端

**北京时间 12 月 22 日 09:07，#52107 合入。** Qwen3.8-Flash-Next 的索引器不提前展开 token 位置，直接传块 ID；回放前在 NPU 更新页表与可见长度。作者在较早修订 db185b9d55、4 张物理 A3 卡（TP8/EP8）、C32、4K 输入/128 输出、禁用前缀缓存、每组两轮统计的组合测试中，输出 113.81→435.84 tok/s，平均首字 16.987→4.015 秒；MTP 接受长度也从 2.880→3.304。

**为什么值得看：** 多项归一化、调度、MTP 和注意力变更叠在一起，不能把增益都归于块 ID。950DT 的两轮 GPQA 测试是单独的兼容性结果，不是该吞吐对照。

## 5. Megatron：NVLink 域内的跨节点状态转移仍需合并小请求

**北京时间 12 月 23 日 02:13，#10325 合入。** 对两个同 GB300 NVL72 域的节点，NIXL 用支持 FABRIC 的内存句柄走跨节点 NVLink，并合并连续的 KV/DSA 描述符。约 48K token、606 MB 的 idle Decode 同步导入，四档分别为 15.3 ms（旧）、11.4 ms（仅合并）、31.1 ms（仅 FABRIC）、9.25 ms（两者）。同 PR 后续又把 SSM 状态按 peer 合并，另组对照整笔导入由 9.4→2.6 ms；8.65 MB 卷积状态从 224 个请求、5.7 ms 减为单请求/32 描述符、0.25 ms。

**为什么值得看：** 链路带宽高也不能掩盖每个小请求的固定开销。两组不是可直接相加的收益，作者在这些 prompt 和模型条件下仍报告 TTFT 基本不变；看状态导入、CPU 提交和端到端各自占了多少，而非把 2.6 ms 写成首字延迟。
