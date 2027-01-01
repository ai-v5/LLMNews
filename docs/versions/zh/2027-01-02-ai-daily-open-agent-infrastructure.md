---
title: "1 月 2 日 AI 日报：超稀疏 MoE、Agent 发现层与持久沙箱"
date: 2027-01-02T07:30:00+08:00
summary: "截至 2027 年 1 月 2 日 05:30（北京时间），River-1-Base、ARD 1.0、Cube Sandbox 1.0 预览和 MAI Cyber 2 Flash 把模型稀疏化、Agent 工具发现、执行环境持久化与专用模型成本放到同一张工程图上。"
section: daily
label: "AI 动态"
tags: [大模型, MoE, Agent, 推理系统, 开源]
demo: false
sources:
  - title: "River-1-Base 官方发布"
    url: "https://river.ai/river-1-base"
  - title: "Hugging Face ARD 1.0 与 Banyan"
    url: "https://huggingface.co/blog/agentic-resource-discovery"
  - title: "Tencent Cloud Cube Sandbox 1.0 预览"
    url: "https://www.prnewswire.com/news-releases/tencent-cloud-previews-cube-sandbox-1-0--an-open-source-sandbox-platform-for-ai-agents-at-scale-302975794.html"
  - title: "Microsoft MAI Cyber 2 Flash"
    url: "https://www.microsoft.com/en-us/security/blog/2026/12/31/changing-the-economics-of-agentic-cybersecurity-with-mai-cyber-2-flash/"
layout: post
lang: zh-CN
version_of: /2027/01/02/ai-daily-open-agent-infrastructure/
permalink: /2027/01/02/ai-daily-open-agent-infrastructure/v1/
alternate: /en/2027/01/02/ai-daily-open-agent-infrastructure/v1/
translated_on: "2027-01-02"
---

本期按 **2027 年 1 月 2 日 05:30（北京时间）** 截止，只保留四个有一手页面支撑、且会影响模型或 Agent 系统设计的更新。它们共同指向一个变化：规模继续上升，但系统边界正在向稀疏路由、工具发现、执行状态和单位任务成本移动。

## River-1-Base 把稀疏 MoE 推到 2.66T

River AI 在 12 月 31 日发布 River-1-Base，公开权重的基础模型总参数 **2.66T**，每个 token 激活 **52.8B**，原生上下文 1M。官方架构表写明每层有 1,536 个路由专家，每个 token 选 top-16，并配有 Engram 条件记忆。River 还报告这次训练使用 2,304 张 NVIDIA GB300，MFU 57.3%，训练 15.42T tokens。这些训练和评测数字均来自发布方，先按公开声明记录。

## Hugging Face 把 Agent 发现协议推进到 1.0

Hugging Face 在 12 月 31 日发布 Agentic Resource Discovery 1.0，并把 Banyan 接入 Hugging Face Discover。ARD 用统一的 ai-catalog.json、JSON-LD 词汇和可联邦的 POST /search，让 Agent 运行时发现 MCP 服务、Skills 和数据目录，不必把工具清单硬编码进上下文。Banyan 当前覆盖 125,000+ 个公开变量。官方在 18 个多步公共数据问题、720 次尝试上报告：平均墙钟时间从 130.8 秒降到 45.9 秒，Agent 上下文与输出 token 从 41.2k 降到 18.3k，平均推理成本从 4.30 美分降到 2.15 美分；这些是项目方实验结果。

## Cube Sandbox 1.0 预览把 Agent 工作区变成长生命周期状态

腾讯云 12 月 31 日预览 Cube Sandbox 1.0，目标是把持久执行环境和生产级沙箱集群运维合到一起。它基于 RustVMM 与 KVM，使用带独立内核的 microVM；公告引用的单沙箱冷启动平均低于 60 ms，快照、暂停、本地恢复也给出了百毫秒级测试数据。对长任务 Agent，关键不只是启动速度，而是空闲时释放计算资源、保留文件和运行状态，并在兼容节点完成恢复。公告仍是 GA 预览，最终版本和完整生产边界要看后续发布。

## MAI Cyber 2 Flash 用专用模型换安全扫描成本

微软 12 月 31 日宣布，MAI Cyber 2 Flash 已在 MDASH 的部分区域预览可用，并计划在 2027 年第一季度进入 Microsoft Perception。微软内部 MDASH 评测中，它的漏洞发现成功率为 85.14%，GPT-6 Cyber 为 90.70%，模型推理成本约为后者的 11%；这是微软内部结果，不是独立基准。微软还报告，在网页渗透测试场景，多个模型协同把白盒可验证利用覆盖率从 42.9% 提到 53.6%，同时给出 25–70 倍的模型成本差异估算。

## 工程判断

四条更新放在一起看，Agent 系统的优化对象已经从“选一个更大的模型”扩展到四个状态：稀疏专家如何驻留和路由，工具与数据如何被发现，执行环境如何暂停和恢复，以及专用模型怎样把每次任务成本压下来。对训练和推理平台，下一步应把专家活跃度、发现开销、工作区恢复时间和每个成功任务成本放进同一套验收指标。
