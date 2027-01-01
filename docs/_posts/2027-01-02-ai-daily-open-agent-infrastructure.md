---
title: "四个工程信号：稀疏专家、Agent 发现与持久工作区"
date: 2027-01-02T07:30:00+08:00
summary: "截至 2027 年 1 月 2 日 05:30（北京时间），四个公开更新把模型规模、工具发现、Agent 执行状态和安全任务成本连成了一张系统图。"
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
editorial_version: v2
---

截至 2027 年 1 月 2 日 05:30（北京时间），今天的高价值更新只有四条，但它们拼出了一张很清楚的工程图：以 2.66T 级稀疏容量为代表，模型把容量和每 token 计算拆开，Agent 把工具和数据发现移出静态上下文，执行环境开始保存跨步骤状态，安全模型则用专用化换任务成本。

## River-1-Base 把稀疏容量推向极限

River AI 于 12 月 31 日公布 River-1-Base：总参数 **2.66T**，每 token 激活 **52.8B**，原生上下文 1M。每层配置 1,536 个路由专家，token 选择 top-16，并叠加 Engram 条件记忆。发布方还称训练用了 2,304 张 NVIDIA GB300、15.42T tokens，MFU 达 57.3%；这些数字先按 River 的公开记录理解。

## ARD 1.0 让 Agent 运行时寻找工具和数据

Hugging Face 12 月 31 日把 Agentic Resource Discovery 推到 1.0，并把 Banyan 接入 Discover。统一的 ai-catalog.json、JSON-LD 元数据和可联邦 POST /search，把 MCP 服务、Skills 与数据目录放进同一发现层。Banyan 已覆盖 125,000+ 个公开变量。Hugging Face 在 18 个多步公共数据问题、720 次尝试中报告，平均墙钟时间由 130.8 秒降到 45.9 秒，Agent 上下文与输出 token 由 41.2k 降到 18.3k，平均推理成本由 4.30 美分降到 2.15 美分；实验归属于项目方。

## Cube Sandbox 1.0 预览持久化 Agent 工作区

腾讯云 12 月 31 日预览 Cube Sandbox 1.0。平台基于 RustVMM 与 KVM，为每个沙箱提供独立内核的 microVM，方向是让长任务在释放空闲计算后保留文件和运行状态，并在兼容节点恢复。公告引用的冷启动平均低于 60 ms，快照、暂停和本地恢复也处于百毫秒量级。当前仍是 GA 预览，最终发布边界尚待后续版本确认。

## MAI Cyber 2 Flash 把安全扫描推向专用化

微软 12 月 31 日宣布 MAI Cyber 2 Flash 在 MDASH 部分区域预览，并计划于 2027 年第一季度进入 Microsoft Perception。微软内部结果给出 85.14% 的漏洞发现成功率，对照 GPT-6 Cyber 为 90.70%，模型推理成本约为其 11%；这组数据来自微软自己的评测。网页渗透测试中，微软还报告多模型组合把白盒可验证利用覆盖率从 42.9% 提到 53.6%，并估算模型成本低 25–70 倍。

## 系统侧的共同结论

四条消息都在削弱“只要换更大模型就够了”的思路。平台需要同时管理专家路由、发现请求、工作区恢复和每个成功任务的成本。训练与推理验收可以把专家活跃度、发现开销、恢复时间和有效任务单价放进同一张表。
