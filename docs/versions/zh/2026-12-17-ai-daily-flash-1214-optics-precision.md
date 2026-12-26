---
date: 2026-12-17T05:33:33+08:00
title: "AI 日报：Flash-1214 部署配方、AWS 光互联采购与 MI355X 精度"
summary: "五条动态：1214 怎么部署、AWS 采购什么光源、以及低精推理在哪些条件下通过正确性验证。"
section: "daily"
label: "AI 动态"
tags: ["推理","互联","量化"]
demo: false
sources:
  - title: "SGLang Flash-1214 A3/A5 配方"
    url: "https://github.com/sgl-project/sglang/pull/58774"
  - title: "Artificial Analysis 更新记录"
    url: "https://artificialanalysis.ai/changelog"
  - title: "Artificial Analysis 1017 结果"
    url: "https://artificialanalysis.ai/models/deepseek-v4-1-flash-1017"
  - title: "Artificial Analysis 1214 结果"
    url: "https://artificialanalysis.ai/models/deepseek-v4-1-flash"
  - title: "意法半导体 AWS 公告（原始发行稿）"
    url: "https://www.globenewswire.com/fr/news-release/2026/12/16/3422337/0/en/stmicroelectronics-further-expands-strategic-engagement-with-amazon-web-services-to-supply-lasers-at-scale-for-cloud-optical-interconnect-deployment-in-ai-data-centers.html"
  - title: "意法半导体 Lumiere 平台公告"
    url: "https://newsroom.st.com/media-center/press-item.html/stmicroelectronics-acquires-laser-capabilities-from-almae-and-unveils-st-lumiere-2026-c3430.html"
  - title: "SGLang MI355X 准确度对照"
    url: "https://github.com/sgl-project/sglang/pull/58733"
  - title: "SGLang Ergo 融合实测"
    url: "https://github.com/sgl-project/sglang/pull/58696"
  - title: "Megatron-Bridge MLA 导出"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/10580"
layout: post
lang: zh-CN
version_of: /2026/12/17/ai-daily-flash-1214-optics-precision/
permalink: /2026/12/17/ai-daily-flash-1214-optics-precision/v1/
alternate: /en/2026/12/17/ai-daily-flash-1214-optics-precision/v1/
---

资料截止：北京时间 2026 年 12 月 17 日 05:33。收录此前 24 小时的动态，早于此范围的对照资料只作背景。

## 1. SGLang 补上 Flash-1214 的 A3/A5 配方，独立评测也有了参照

12 月 16 日 21:12，北京时间，SGLang 合入两套单机 Balanced 启动配方：A3 用预处理的 ModelSlim W4A8 权重（TP16），A5 用官方 1214 检查点（TP8）。贡献者报告，在较早的 SGLang `933ebc8e5a1a` 和 CANN 9.2.0 B067 上，两套配置的 GPQA Diamond 分别答对 182/198（A3）和 181/198（950DT）。这次合并只改文档和测试，没有在新版 PR 基线上重跑 NPU，也没有独立验证 950PR。A3 的性能样本有 70.3% 提示缓存命中，不能拿来预测冷请求。

**为什么值得看：** [此前的 1214 专题]({{ '/2026/12/14/deepseek-v4-1-flash-1214-capability/' | relative_url }}) 还没有独立分数。作为背景，Artificial Analysis 的更新页标注 12 月 15 日、无具体时刻；其 v5.0.2 Max 口径，1017 → 1214 的指数为 **32 → 41**，Terminal-Bench 4.1 为 **32.3% → 53.0%**，Terminal-Bench Science 0.1 为 **12.9% → 30.5%**，HLE-Diamond 为 **25.3% → 33.1%**，而 FrontierCode-AA 2.0 仅为 **28.2% → 28.4%**。这是独立测评，不是上述 A3/A5 部署的成绩，也不是等时间、等费用的对比。优先拿自己的终端任务试新版，和 1017 固定工具、时限与账单预算，比较验收率和尾部完成时间。

## 2. ST 与 AWS 扩大数据中心激光器合作

12 月 16 日 14:15，北京时间，意法半导体（ST）在其公开发行的公告中称，与 AWS 达成第二项多年期、数十亿美元规模的商业合作，为云数据中心光互联供应磷化铟（InP）连续波激光器。同日 ST 发布 Lumiere 光互联技术平台并宣布取得 Almae 的激光技术能力。

**为什么值得看：** 这是光源设计和规模制造进入采购安排的证据。公告没有披露端口速率、单位成本、交付数量或在哪种训练网络拓扑部署，不能据此重算每柜功耗、集群带宽或光学覆盖范围。

## 3. MI355X 的 DeepSeek-V4 Pro：缩小 Prefill 分块，两路精度门禁恢复

12 月 16 日 18:10，北京时间，SGLang 为两个 DeepSeek-V4 Pro FP8 2P1D、EP16 配方，将 Prefill 分块从 131,072 缩到 32,768，并同步调整 MoRI 派发容量。贡献者用相同基线提交和容器镜像对照：GSM8K 8-shot 共 1,319 题，不开 MTP 为 **40.7% → 95.8%**，开 MTP 为 **16.6% → 95.5%**，均恢复到 91% 门槛以上。独立算子测试固定 16,384 个有效行，补齐到 131,072 行时却输出了 1,820 个全零有效行。

**为什么值得看：** 某些长 Prefill 下，软件分块和中间张量大小已经影响答案，而不仅是吞吐。当前合并的是配方规避；底层根因未证实。旧基线在精度关卡停止，不能从不同镜像的历史跑分中扣出这一修改的性能代价。

## 4. Ergo 的专家后处理融合：算子 8.40 倍，整机吞吐最多约 7%

12 月 16 日 17:31，北京时间，SGLang 合入 gfx950（MI355X）上一条 Amazon Ergo 路径：融合每个专家输出的 RMSNorm 与加权求和，避免中间值写回再读。单卡重放合成专家张量时，8,192 token 的算子中位耗时从 **562.16 降至 66.95 µs**。贡献者在 8 张 MI355X 上做 8,192 输入、1,024 输出的随机任务对照，并发 32 时，输出吞吐不开 DSpark **+4.05%**，开启 **+7.04%**；中位首 token 延迟分别 **−7.82% / −8.07%**。

**为什么值得看：** 这组对照能分清局部访存收益和端到端收益。重复提示使 DSpark 平均接受量约为 9 token，不能把这个比例或吞吐增幅直接套到真实 Agent 负载。

## 5. Megatron-Bridge 补齐 MLA 量化 KV 的导出元数据

12 月 16 日 18:42，北京时间，Megatron-LM 合入 ModelOpt 导出改动：把 MLA 的 K/V 缓存缩放归属到相应投影，并按下游加载器需要选择两种命名。贡献者在两张 SM89 GPU 上报告 20 项导出一致性用例通过，包括 GLM-5、GLM-5.3-Flash 和 DeepSeek-V4 的小型模型配置；另有 Kimi K3 小模型 TP1/TP2 缩放导出测试。

**为什么值得看：** 成功写出检查点不代表推理端实际读到对应的缩放。应检查加载日志与有效 scale，再固定输入验证输出。vLLM fake-quant 的 MLA latent-cache 对应关系仍不支持；这批测试也没有给出完整大模型部署的精度或速度。
