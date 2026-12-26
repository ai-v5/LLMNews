---
title: "AI 日报｜GPT‑6.2 与 MAI Code 2 同日发布，AMD 完成 Taalas 收购"
date: 2026-11-18T07:19:00+08:00
summary: "OpenAI 和微软把智能体模型竞争推进到按任务算账；AMD 完成专用推理芯片收购，NVIDIA 确认 Rubin 出货，Horizon 开放早期科研用户。"
last_modified_at: "2026-12-22"
section: daily
label: "AI 动态"
tags: [模型, 智能体, 推理芯片, 超算, 评测]
demo: false
sources:
  - title: "OpenAI：GPT‑6.2 Astra 与 Sol"
    url: "https://openai.com/index/introducing-gpt-6-2-astra-sol/"
  - title: "Microsoft：MAI Code 2 与 Code 2 Flash"
    url: "https://microsoft.ai/news/introducing-mai-code-2-and-mai-code-2-flash/"
  - title: "AMD：完成收购 Taalas"
    url: "https://newsroom.amd.com/news/amd-completes-acquisition-taalas-advance-ai-inference-innovation/"
  - title: "NVIDIA：2027 财年第三季度业绩"
    url: "https://nvidianews.nvidia.com/news/nvidia-announces-financial-results-for-third-quarter-fiscal-2027"
  - title: "UT Austin：Horizon 向早期用户开放"
    url: "https://news.utexas.edu/2026/11/17/horizon-opens-to-early-users-americas-most-powerful-academic-supercomputer-begins-serving-science/"
  - title: "Google：Gemini Tasks 免费开放与新功能"
    url: "https://blog.google/innovation-and-ai/products/gemini-app/tasks-in-gemini-free-new-features/"
  - title: "Sakana AI：JFinBench"
    url: "https://sakana.ai/jfinbench/"
---

今天这两条线值得放在一起看：模型端已经开始按“完成一次任务要花多少钱”算账，硬件端则在抢谁能长期以更低成本扛住这些负载。本期覆盖截至北京时间 2026 年 11 月 18 日 07:19 的过去约 24 小时；来源只标日期的，保留当地发布日期。

## 1. GPT‑6.2 Astra / Sol 发布，选型开始按任务算账

OpenAI 在 11 月 17 日推出 GPT‑6.2 Astra 和 Sol，覆盖 ChatGPT Work、Codex 和 API。标准 API 按每百万 token 计价，Astra 的输入、缓存输入、输出分别是 8、0.40、40 美元，Sol 是 2、0.10、10 美元，三档单价都是 Astra 的四分之一。在 OpenAI 内部 GDPval v2 评测中，Astra 比上一代 Astra 高出 6.2 个百分点，同时输出 token 减少 22%。

生成量少了，按 token 计费的账单会跟着变轻，但真正决定选型的是跑完一次任务的总开销。我会把失败重试、工具执行和最终验收放进同一本账，和端到端延迟一起权衡。来源：[OpenAI：GPT‑6.2 Astra 与 Sol](https://openai.com/index/introducing-gpt-6-2-astra-sol/)。

## 2. 微软在 Ignite 推出 MAI Code 2 与 Flash

11 月 17 日，微软发布自研的两档编码模型 MAI Code 2 和 Flash，接入 GitHub Copilot 与 Foundry。微软披露，在四项编码测试中，Code 2 平均拿到 GPT‑6.1 Sol 98% 的得分，任务成本只有后者的 40%。这组 40% 的成本用的是 MAI 五折促销价，推理强度全程开到最高档，其中三项内部测试跑在无子代理的 Copilot CLI 上。

对企业代码库来说，更实际的用法是做任务分流：把常规改动先丢给专用编码模型试水，跨文件、高风险变更单独划出来对比。做长期预算时，记得用常规价格重新算一遍，也补上多代理工作流的测试。来源：[Microsoft：MAI Code 2 与 Code 2 Flash](https://microsoft.ai/news/introducing-mai-code-2-and-mai-code-2-flash/)。

## 3. AMD 完成 Taalas 收购，专用推理芯片进入路线图

AMD 在 11 月 17 日确认完成收购 Taalas，把对方的专用推理芯片技术并入加速器路线图，与 Instinct、EPYC、ROCm 和 Helios 等平台互补。公告尚未给出整合后产品的性能指标或交付时间，并购收尾离产品落地还有一段路。

评估专用推理芯片时，理想吞吐和功耗只是账面起点。真正决定它值不值钱的，是模型换代有多快、适配成本有多高，以及上线后的实际利用率。来源：[AMD：完成收购 Taalas](https://newsroom.amd.com/news/amd-completes-acquisition-taalas-advance-ai-inference-innovation/)。

## 4. NVIDIA 数据中心季收 1,076 亿美元，确认 Rubin NVL72 出货

11 月 17 日，NVIDIA 公布截至 10 月 25 日的 2027 财年第三季度财报：总收入 1,158 亿美元，同比增长 103%；数据中心收入 1,076 亿美元，同比增长 110%，占总收入约 93%。公司同时确认 Vera Rubin NVL72 已开始出货，多家云合作伙伴已有运行中的机架。

这说明 Rubin 已经从发布走到了实际交付。规划算力采购时，还需要等平台级出货量和云端实际可租规模——这份财报把各平台合在一起披露，没拆出 Rubin 的单列数字，也看不出市场上能租到多少集群容量。来源：[NVIDIA：2027 财年第三季度业绩](https://nvidianews.nvidia.com/news/nvidia-announces-financial-results-for-third-quarter-fiscal-2027)。

## 5. Horizon 向早期用户开放 4,000 GPU 阶段

11 月 17 日，得州大学宣布 TACC 的 Horizon 已向早期用户开放首批 4,000 张 Grace Blackwell 平台 GPU。系统配套 Quantum‑X800 InfiniBand 网络、400 PB 全闪存存储，以及超过 12 TB/s 的全系统读取带宽；Vera CPU 部分预计在 2027 年初并入。

Horizon 同时承载科学仿真和 AI 负载，看参数得对准具体工作流。12 TB/s 测的是整套存储的读取能力，评估训练容错还要单看并发 checkpoint 写入带宽；官方给出的 132 PFLOPS HPL 成绩反映的是 FP64 HPC 算力，大模型训练吞吐需要另看对应基准。来源：[UT Austin：Horizon 向早期用户开放](https://news.utexas.edu/2026/11/17/horizon-opens-to-early-users-americas-most-powerful-academic-supercomputer-begins-serving-science/)。

## 6. Gemini Tasks 免费扩展，支付等敏感操作单设门槛

北京时间 11 月 18 日 01:00，Google 宣布 Gemini Tasks 向美国、印度、加拿大、澳大利亚、日本和韩国的免费用户开放。支付、短信、邮件等新增动作另设地区、年龄和账户条件，走 Google Pay 结账时必须经过用户明确确认。

做到这一步，决定产品成本和可靠性的已经远不止模型推理。任务跑得越长，越依赖隔离环境、身份权限和可恢复的状态管理；真人确认带来的等待时间，也要直接计入端到端体验。来源：[Google：Gemini Tasks 免费开放与新功能](https://blog.google/innovation-and-ai/products/gemini-app/tasks-in-gemini-free-new-features/)。

## 7. Sakana AI 发布可更新的日语金融评测 JFinBench

11 月 17 日，Sakana AI 正式发布 JFinBench，基于 2026 年度六类日本金融相关资格考试构造了 321 道题，并评测了 12 个模型。从官方结果看，即便在通用榜单上紧咬领先者的开放权重模型，到这类垂直题集里也可能明显掉队。

按年换题让评测能跟上法规和考试变化，排查训练数据重合仍需要额外机制。把这类成绩当作行业知识摸底更合适，实际金融工作流能不能扛住，还得回到业务场景里单独验收。来源：[Sakana AI：JFinBench](https://sakana.ai/jfinbench/)。
