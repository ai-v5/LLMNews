---
title: "AI 日报：Claude Duet 取消候补，Google 给智能体的小决策单独提速"
date: 2026-12-11T05:34:00+08:00
summary: "Claude Duet 向 150 多个国家开放，Google 给智能体接入低延迟分类器，AMD 的机器人开发平台开放订购；训推开源更新把缓存容量、通信耗时和 RL 起跑线分开量。"
section: daily
label: "AI 动态"
tags: [AI, 智能体, 机器人, 低精度, 训练]
demo: false
sources:
  - title: "Anthropic：Claude Duet 取消候补"
    url: "https://claude.com/resources/articles/claude-duet-waitlist-lifted"
  - title: "Google Cloud：ADK 中的决策模型与基准"
    url: "https://cloud.google.com/blog/topics/developers-practitioners/decision-models-in-adk"
  - title: "AMD：Kria AI Robotics 开发平台开放订购"
    url: "https://www.amd.com/en/blogs/2026/order-the-amd-kria-ai-robotics-developer-platform-now.html"
  - title: "SGLang：DCP1 的 MXFP4 索引键缓存"
    url: "https://github.com/sgl-project/sglang/pull/53424"
  - title: "VeOmni：昇腾节点内 BF16 ReduceScatter 传输"
    url: "https://github.com/ByteDance-Seed/VeOmni/pull/1419"
  - title: "verl：补齐 Score Centering 的 Step 0 对照"
    url: "https://github.com/verl-project/verl/pull/9166"
layout: post
lang: zh-CN
version_of: /2026/12/11/ai-daily-claude-duet-adk-kria-fp4/
permalink: /2026/12/11/ai-daily-claude-duet-adk-kria-fp4/v1/
alternate: /en/2026/12/11/ai-daily-claude-duet-adk-kria-fp4/v1/
---

资料核验窗口：北京时间 12 月 10 日 05:34 至 12 月 11 日 05:34。厂商公告仅标日期时，保留原站日期；开源合入时间已换算为北京时间。

## 1. Claude Duet 取消候补，主动型工作智能体扩大开放

**Anthropic 公告日期 12 月 10 日。** Duet 结束研究预览，不再需要候补；Pro、Max、Ultra、Team 订阅者可在 150 多个国家使用网页、iOS、Android 和 Mac 版本。欧洲经济区、英国和瑞士仍未开放，Enterprise 可申请私测。Duet 默认用 Claude Opus 5.5，能根据已连接的邮件和日历主动做准备，且与 Claude、Claude Code 共用套餐用量。

**为什么值得看：** 主动帮忙意味着用户未必先发一句指令。Anthropic 说新版减少了例行任务开始前的打断，并加入远程浏览器可视化与接管。落地试用应先核对哪些连接器授权读取、草稿和外发，哪些动作留给人批准，以及事后能否追溯。开放国家数量不能说明这些控制在每个业务流程里都够用。

## 2. Google ADK：把路由、打标签和评分交给决策模型

**Google Cloud 公告日期 12 月 10 日。** ADK Python 2.16.0 的实验接口提供 Choice、Binary 和 Score 三类结构化问题，同一调用可以对同一输入问多道题；后端可换成 Gemini Decision 1、OpenAI Decisions API、Jev，或用通用 LLM 的结构化输出做原型。Google 在 265 个手工标注样本上报告：Gemini Decision 1 的任务平均准确率为 **99.4%**，中位延迟 **205 ms**，每千次 **0.027 美元**；三条 LLM 对照分别落在 **99.6%–100%、2,813–7,239 ms、0.86–4.19 美元**的范围。

**为什么值得看：** 每一步都要选队列或工具时，省下一次自由文本生成可能比换更快的主模型划算。**约 14–35 倍**是这批样本上的中位判断延迟差，不是整个智能体的速度比。上线要看低置信度回退、各类误放/误拒率和长尾延迟，尤其不能把总体准确率当成高代价动作的权限保证。

## 3. AMD Kria 机器人开发平台开放订购

**AMD 公告日期 12 月 10 日。** 这是此前公布的开发平台进入可订购阶段。配置包括 Ryzen AI Embedded X199、16 核 CPU、最多 40 个计算单元的集显、标称最高 50 TOPS 的 NPU，以及 **128 GB LPDDR5X 统一内存**。载板另配 Spartan UltraScale+ FPGA，并提供 EtherCAT/TSN、CAN-FD 与 GMSL 相机等接口；软件栈基于 ROCm 和 ROS 2。

**为什么值得看：** 机器人既要处理模型推理，也要接传感器、按时跑控制环。这个方案把几类算力放进同一开发平台。真正的验收指标是相机到动作的尾延迟，以及视觉、推理和控制一起运行时的抖动、内存竞争和功耗；50 TOPS 不能给出这些答案。

## 4. SGLang 给 MI355X 的 Kimi 索引缓存省显存，解码未普遍变快

**12 月 10 日 13:42，PR #53424 合入。** 先前必须分片才能走的 MXFP4 路径扩到 DCP=1。压缩对象是 DSA 用来选历史位置的 **index K**，不是主注意力 KV。作者在 **8×MI355X、Kimi-K3.1-Pro、TP8** 上测得 rank 0 的目标模型 KV 池从 **1,491,904** 增至 **1,605,056** 个 token 槽位（**+7.6%**）。关闭 monolithic 路径时，随机输入 4K、输出 1K、并发 4 的中位 ITL 仍是 **2.93 ms**；16K/1K 同并发下输出吞吐 **593.5→593.1 tok/s**，近乎不变。这个 DCP1 路径明确不支持 HiCache 或 P/D 分离。

**为什么值得看：** 省下的显存主要换来更多槽位。要证明它能接更多真实请求，还得在固定尾延迟目标下量最大可接纳并发，同时复核长上下文质量和首 token 延迟。

## 5. VeOmni：昇腾 FSDP2 大桶用 BF16 传，小桶保留原生 FP32

**12 月 10 日 12:12，PR #1419 合入。** 功能默认关闭，限定符合条件的单节点 HCCL 分片组。开启后默认按每 rank 填充后的 FP32 输入 **64 MiB** 分界：小桶走原生 FP32 ReduceScatter，大桶交换 BF16 分片，再进 FP32 输出累加。作者的八卡 A3 微基准，64 MiB 桶 **0.489→0.378 ms**（约 **−23%**）；改进版比初版 BF16 少用 **64 MiB/rank** 临时分配，但相对原生仍新增 **64 MiB/rank**。

**为什么值得看：** 不能把某档桶的约 23% 带进整步估算。作者的随机初始化四层 Qwen3-MoE、EP2×专家 FSDP4 小试，两轮整步中位数分别比原生低 **0.2% 和 4.6%**；新版比原生多占约 **56 MiB/rank** 增量峰值。正式验收应按 dense/专家桶单独记录大小分布、暴露在关键路径上的时间、每卡峰值和更新一致性，不能把节点内结果外推到跨节点或长期收敛。

## 6. verl 给低精度 RL 补起跑线：同样 Pass@32，单次答对率并不同

**12 月 10 日 17:47，PR #9166 合入。** 这是 Score Centering 的 32K AIME 曲线补测与图表更新，不是新训练算法。贡献者用 **8×H100** 对同一 Qwen3-30B-A3B-Base 做离线 Step 0 测试，AIME 2024–2026 全部 **90 题×32 次＝每栈 2,880 条**。FP8_BLOCK W8A8＋BF16 KV（TP4/EP4）与 MXFP4A16 W4A16＋校准 FP8 KV（TP4）均有 **37.78% Pass@32**（至少一条答对），但 Mean@32 为 **9.27% 对 7.81%**（**267 对 225** 条答对），Maj@32 为 **18.33% 对 12.59%**。

**为什么值得看：** 只看“32 次里有一次答对”，会漏掉训练开始前可用正确样本的差距。比较低精 RL 路线时，应先测各栈自己的 Step 0，并一同报告输出长度和截断。这里权重、激活、KV 精度及并行配置一起变化，数据无法单独归因于 FP4 或 FP8 KV。
