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
editorial_version: v2
last_modified_at: '2026-12-26'
---

Kimi 首款 Flash 的单价相当低，但长任务首先要看累计输出量。这是本期最值得跟踪的变量。资料核验截至北京时间 2026 年 12 月 23 日 05:33，覆盖此前约 24 小时，昨天独立发布的 [GPT-Ada 专项研究]({{ '/2026/12/22/gpt-ada-voyager-capabilities/' | relative_url }}) 不再重述。

## 1. Kimi Flash 便宜，长任务账单还要算总量

月之暗面 12 月 22 日宣布 K3.2 Flash 开始分批进入 Kimi Work、Kimi Code、网页及应用，支持 1M token 上下文以及原生图像和视频输入。API 与开放权重计划在未来几周推出。预告单价每百万输入 $0.30、输出 $1.20、缓存命中输入 $0.006。官方称已经适配优化昇腾 950DT 和真武 M890，吞吐、精度的匹配对照细节有待披露。

[Artificial Analysis v5.1](https://artificialanalysis.ai/es/articles/kimi-k3-2-flash) 给 Flash 和 K3.1 Pro 均打 43 分，Flash 每道指数任务平均输出 277K token，Pro 为 81K，约 3.42 倍。难题能力仍须逐项核验。平价模型适合尝试并行子任务，但账单取决于完成率、尝试次数、返工、尾延迟及累计 token，单价只是其中一项。架构与全参等权重放出再判断。

## 2. Mistral 把科学家和模型工程师编入 Discovery

Mistral 12 月 22 日公布新增研究团队与计划，集合领域科学家、模型研究人员和工程师，涉及约十余名科学家，与 CNRS、INRIA 及数学界的开放数学数据计划，以及此前与 CERN 的物理研究，尚无新权重公告。研究工具要经得起不同机构复核；合作名单还没提供已发表的科研突破，下一步应跟踪真正开放的数据、模型和实验流程。

## 3. AMD 携 HCLTech 在金奈验证企业负载

HCLTech 12 月 22 日公布 AMD AI Factory Hub，供企业在规模部署前评估 Instinct、EPYC、Ryzen AI 和 ROCm 方案，覆盖云端、企业与端侧；GPU 型号、卡数暂缺，也未宣布生产集群租用容量。企业选型的难处常在负载复现、软件兼容及上线运维。这些时间究竟能压缩多少，同负载公开对照比硬件品牌更有说服力。

## 4. A3 稀疏注意力直接处理 SGLang 块 ID

北京时间 12 月 22 日 09:07，#52107 合入：Qwen3.8-Flash-Next 省去索引器提前展开 token 位置的步骤，直接传块 ID，回放前由 NPU 更新页表和可见长度。作者报告较早修订 db185b9d55 在 4 张物理 A3 卡（TP8/EP8）、C32、4K 输入/128 输出、禁用前缀缓存、每组两轮统计的组合测试中，输出 113.81→435.84 tok/s，平均首字 16.987→4.015 秒，MTP 接受长度 2.880→3.304。归一化、调度、MTP、注意力一并变更，块 ID 的单项贡献尚未拆出。950DT 的两轮 GPQA 单独检验兼容性。

## 5. Megatron 的 NVLink 跨节点交接要先合并描述符

北京时间 12 月 23 日 02:13，#10325 合入，为两个同 GB300 NVL72 域节点增加 NIXL 支持 FABRIC 的内存句柄，经跨节点 NVLink 合并连续 KV/DSA 描述符。约 48K token、606 MB 的 idle Decode 同步导入，四档分别为 15.3 ms（旧）、11.4 ms（仅合并）、31.1 ms（仅 FABRIC）、9.25 ms（两者）。同 PR 后续按 peer 合并 SSM 状态，另组整笔导入 9.4→2.6 ms，8.65 MB 卷积状态从 224 个请求、5.7 ms 减为单请求/32 描述符、0.25 ms。

链路再宽，小请求的固定开销依然要付，两组不同的收益不宜相加。作者在这些 prompt 和模型条件下仍报告 TTFT 基本不变。2.6 ms 对应状态导入，验收时应把它同 CPU 提交开销、端到端延迟分开计量。
