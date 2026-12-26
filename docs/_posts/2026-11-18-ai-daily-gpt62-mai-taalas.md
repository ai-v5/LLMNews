---
title: "AI 日报｜GPT‑6.2 与 MAI Code 2 同日发布，AMD 完成 Taalas 收购"
date: 2026-11-18T07:19:00+08:00
summary: "OpenAI 与微软把智能体模型推向按任务算成本；AMD 完成专用推理芯片收购，NVIDIA 确认 Rubin 出货，Horizon 开放早期科研用户。"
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
editorial_version: v2
last_modified_at: '2026-12-26'
---


截至 **2026 年 11 月 18 日 07:19（北京时间）**。回看过去约 24 小时；来源未披露具体时分的，保留当地发布日期。今天值得连起来看的是两件事：软件在比较一次任务究竟花多少钱，硬件在比哪种系统能以更低成本长期承接这些任务。

## 1. GPT‑6.2 Astra / Sol 发布，选型开始按任务算账

OpenAI 在 11 月 17 日推出 GPT‑6.2 Astra 和 Sol，覆盖 ChatGPT Work、Codex 和 API。标准 API 按每百万 token 计价，Astra 的输入、缓存输入、输出分别是 8、0.40、40 美元，Sol 是 2、0.10、10 美元，三档单价都是 Astra 的四分之一。在 OpenAI 内部 GDPval v2 评测中，Astra 比上一代 Astra 高出 6.2 个百分点，同时输出 token 减少 22%。

**为什么重要：** token 单价和生成量可能同时下降，但这不能直接换算成端到端延迟或任务成本。实际选型应把失败重试、工具执行和最终验收放进同一账本。 [OpenAI：GPT‑6.2 Astra 与 Sol](https://openai.com/index/introducing-gpt-6-2-astra-sol/)

## 2. 微软在 Ignite 推出 MAI Code 2 与 Flash

微软 11 月 17 日推出自研的两档编码模型，并将其带到 GitHub Copilot 和 Foundry。微软披露，在四项编码测试中，Code 2 平均拿到 GPT‑6.1 Sol 98% 的得分，任务成本只有后者的 40%。该成本使用了 MAI 的五折促销价；测试采用最高推理档，其中三项内部测试用 Copilot CLI 且没有子代理。

对企业代码库来说，更实际的用法是做任务分流：把常规改动先丢给专用编码模型试水，跨文件、高风险变更单独划出来对比。上述四项测试不是长期价格承诺，也没有测试同样的多代理工作流。 [Microsoft：MAI Code 2 与 Code 2 Flash](https://microsoft.ai/news/introducing-mai-code-2-and-mai-code-2-flash/)

## 3. AMD 完成 Taalas 收购，专用推理芯片进入路线图

AMD 在 11 月 17 日确认完成收购 Taalas，把对方的专用推理芯片技术并入加速器路线图，与 Instinct、EPYC、ROCm 和 Helios 等平台互补。公告尚未给出整合后产品的性能指标或交付时间，并购收尾离产品落地还有一段路。

**为什么重要：** 衡量专用硅的价值，不能只看理想吞吐和功耗，还要看模型换代频率、适配成本和部署后的利用率。收购完成不是产品已经落地。 [AMD：完成收购 Taalas](https://newsroom.amd.com/news/amd-completes-acquisition-taalas-advance-ai-inference-innovation/)

## 4. NVIDIA 数据中心季收 1,076 亿美元，确认 Rubin NVL72 出货

NVIDIA 11 月 17 日披露截至 10 月 25 日的 2027 财年第三季度业绩：总收入 1,158 亿美元，同比增长 103%；数据中心收入 1,076 亿美元，同比增长 110%。公司同时确认 Vera Rubin NVL72 已开始出货，多家云合作伙伴已有运行中的机架。

**为什么重要：** 财报确认了从宣布到实际交付的进展，但没有按平台拆出 Rubin 的出货量或收入，也不能由数据中心收入反推可租集群容量。 [NVIDIA：2027 财年第三季度业绩](https://nvidianews.nvidia.com/news/nvidia-announces-financial-results-for-third-quarter-fiscal-2027)

## 5. Horizon 向早期用户开放 4,000 GPU 阶段

11 月 17 日，得州大学宣布 TACC 的 Horizon 已向早期用户开放首批 4,000 张 Grace Blackwell 平台 GPU。官方列出 Quantum‑X800 InfiniBand、400 PB 全闪存、超过 12 TB/s 读取带宽；Vera CPU 部分预计 2027 年初加入。

**为什么重要：** 仿真和 AI 共用系统，不能只看 GPU 峰值。该读取数是全系统指标，不能当作并发 checkpoint 写带宽；132 PFLOPS 的 HPL 成绩也是 FP64 HPC 指标，不是大模型训练吞吐。 [UT Austin：Horizon 向早期用户开放](https://news.utexas.edu/2026/11/17/horizon-opens-to-early-users-americas-most-powerful-academic-supercomputer-begins-serving-science/)

## 6. Gemini Tasks 免费扩展，支付等敏感操作单设门槛

北京时间 11 月 18 日 01:00，Google 宣布 Gemini Tasks 向美国、印度、加拿大、澳大利亚、日本和韩国的免费用户开放。支付、短信、邮件等新增动作另设地区、年龄和账户条件，走 Google Pay 结账时必须经过用户明确确认。

**为什么重要：** 这类产品的成本和可靠性不只是模型推理。长期执行还需要隔离环境、身份权限和可恢复状态；等待真人确认也必须纳入端到端体验。 [Google：Gemini Tasks 免费开放与新功能](https://blog.google/innovation-and-ai/products/gemini-app/tasks-in-gemini-free-new-features/)

## 7. Sakana AI 发布可更新的日语金融评测 JFinBench

11 月 17 日，Sakana AI 正式发布 JFinBench，基于 2026 年度六类日本金融相关资格考试构造了 321 道题，并评测了 12 个模型。官方展示了通用榜单上接近领先模型的开放权重模型，在此测评中仍可能明显落后。

**为什么重要：** 按年度换题让评测有机会跟上法规和考试变化，但不能自动排除训练数据重合。资格考试得分也不是实际金融工作流程的合格证明。 [Sakana AI：JFinBench](https://sakana.ai/jfinbench/)
