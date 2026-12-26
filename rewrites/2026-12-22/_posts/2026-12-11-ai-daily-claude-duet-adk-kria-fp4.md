---
title: "AI 日报：Claude Duet 结束候补，Google 给智能体小决策单独提速"
date: 2026-12-11T05:34:00+08:00
summary: "Claude Duet 向 150 多个国家开放，Google 给智能体接入低延迟分类器，AMD 开放 Kria 机器人开发平台订购；三条开源更新分别量清缓存容量、通信耗时和 RL 起跑线。"
last_modified_at: "2026-12-22"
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
---

覆盖窗口：北京时间 12 月 10 日 05:34 至 12 月 11 日 05:34（厂商公告沿用原站日期，PR 合入时间为北京时间）。

## 1. Claude Duet 结束候补，主动型工作智能体开放到 150 多个国家

Anthropic 在 12 月 10 日宣布，Claude Duet 结束研究预览并取消候补。Pro、Max、Ultra 和 Team 订阅者现在可在 150 多个国家使用网页、iOS、Android 和 Mac 端；欧洲经济区、英国和瑞士暂未开放，Enterprise 客户需申请私测。Duet 默认跑 Claude Opus 5.5，会基于已连接的邮件和日历主动做准备，额度与 Claude、Claude Code 共享。

Anthropic 称新版减少了例行任务开始前的打断，并补上了远程浏览器的可视化与人工接管。由于主动型智能体会在没有新指令的情况下先行动作，接进真实工作流前建议先把三件事定死：每个连接器分别开放读取、起草还是外发权限，哪些动作必须人工确认，以及事后审计能否追到完整操作记录。

## 2. Google ADK 把路由、打标和评分拆给专用决策模型

Google Cloud 12 月 10 日在 ADK Python 2.16.0 中引入实验性决策接口，支持 Choice、Binary 和 Score 三类结构化问题，单次调用可针对同一输入连问多题。后端可选 Gemini Decision 1、OpenAI Decisions API、Jev，也可以用通用 LLM 的结构化输出搭原型。

在 265 个手工标注样本上，Google 测得 Gemini Decision 1 的任务平均准确率为 99.4%，中位延迟 205 ms，每千次调用 0.027 美元；三条 LLM 对照的准确率在 99.6%–100%，中位延迟 2,813–7,239 ms，每千次成本 0.86–4.19 美元。这批样本上，单次判断的中位延迟快了约 14–35 倍，费用差距同样超过一个量级。智能体每一步都要选队列或调工具，省掉一次自由文本生成往往比换更快的主模型更划算。上线前建议把低置信度回退、分类别的误放/误拒率和长尾延迟测透，高代价动作另挂权限校验。

## 3. AMD Kria 机器人开发平台开放订购

AMD 在 12 月 10 日宣布，此前公布的 Kria AI Robotics 开发平台开放订购。硬件把 Ryzen AI Embedded X199、16 核 CPU、最多 40 个计算单元的集显、标称最高 50 TOPS 的 NPU 和 128 GB LPDDR5X 统一内存做到一起；载板还配了 Spartan UltraScale+ FPGA，提供 EtherCAT/TSN、CAN-FD 与 GMSL 相机接口，软件栈基于 ROCm 和 ROS 2。

它的思路很实用：机器人要同时跑模型推理、接多路传感器、按周期跑控制环，把几类异构算力放在同一开发平台里，联调省心不少。真到选型验收时，别光看标称 50 TOPS，重点压测相机到动作的尾延迟，以及视觉、推理和控制并发运行时的抖动、内存竞争和功耗。

## 4. SGLang 将 Kimi 的 MXFP4 索引缓存扩到 DCP=1：槽位多 7.6%，解码持平

12 月 10 日 13:42，PR #53424 合入。之前必须分片才能启用的 MXFP4 路径，现在支持 DCP=1；这里压缩的是 DSA 用来筛选历史位置的 index K，主注意力 KV 不在压缩范围内。

作者在 8×MI355X 上跑 Kimi-K3.1-Pro（TP8），测得 rank 0 的目标模型 KV 池从 1,491,904 涨到 1,605,056 个 token 槽位（+7.6%），给上下文和并发留出了更多空间。关闭 monolithic 路径后，并发 4 下的解码速度基本不动：随机 4K 输入、1K 输出时中位 ITL 仍是 2.93 ms；16K/1K 同并发下输出吞吐为 593.5→593.1 tok/s。该 DCP1 路径目前不支持 HiCache 和 P/D 分离。省下的显存主要换来槽位，想把这 7.6% 的空间变成线上吞吐，下一步要在固定尾延迟目标下测最大可接纳并发，并复核长上下文质量和首 token 延迟。

## 5. VeOmni 在昇腾节点内按桶切换精度：大桶传 BF16，小桶留 FP32

12 月 10 日 12:12，PR #1419 合入。该功能默认关闭，仅覆盖符合条件的单节点 HCCL 分片组。开启后默认以每 rank 填充后的 FP32 输入 64 MiB 为阈值：小桶继续走原生 FP32 ReduceScatter，大桶改传 BF16 分片，再累加进 FP32 输出。

作者在八卡 A3 上的微基准显示，64 MiB 桶耗时从 0.489 ms 降到 0.378 ms（约 −23%）；临时分配比初版 BF16 少用 64 MiB/rank，相比原生仍多占 64 MiB/rank。单档桶降了 23%，摊到整步就小得多：在随机初始化的四层 Qwen3-MoE（EP2×专家 FSDP4）小试中，两轮整步耗时中位数分别比原生低 0.2% 和 4.6%，增量峰值显存多占约 56 MiB/rank。这组数据测的是节点内场景；正式评估时建议把 dense 和专家桶分开，记录大小分布、关键路径暴露时间、每卡峰值和更新一致性，跨节点表现与长期收敛需要另行验证。

## 6. verl 补齐低精度 RL 的 Step 0 基线：Pass@32 相同，单次命中率相差明显

12 月 10 日 17:47，PR #9166 合入，为 Score Centering 的 32K AIME 曲线补齐测试数据并更新图表。贡献者在 8×H100 上对同一个 Qwen3-30B-A3B-Base 做离线 Step 0 评测，跑完 AIME 2024–2026 全部 90 题 × 32 次采样，每套栈共 2,880 条轨迹：

| 推理栈 | Pass@32 | Mean@32（答对条数） | Maj@32 |
| --- | --- | --- | --- |
| FP8_BLOCK W8A8 + BF16 KV（TP4/EP4） | 37.78% | 9.27%（267） | 18.33% |
| MXFP4A16 W4A16 + 校准 FP8 KV（TP4） | 37.78% | 7.81%（225） | 12.59% |

两套栈的 Pass@32（至少一条答对）完全一致，但 Mean@32 差了 42 条正确样本，Maj@32 拉开 5.74 个百分点。只看“32 次里蒙对一次”，就会漏掉训练还没开始时可用正样本的差距。横向比较低精度 RL 路线时，建议先测各栈自己的 Step 0，并把输出长度和截断一并列出来。这两组配置同时变动了权重、激活、KV 精度和并行策略，读数反映的是两套完整栈的整体表现。
