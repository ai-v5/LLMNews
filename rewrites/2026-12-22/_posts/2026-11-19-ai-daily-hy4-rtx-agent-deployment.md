---
title: "AI 日报｜Hy4 flash 开放权重，RTX Spark 桌面上市，智能体进入迁移与部署期"
date: 2026-11-19T05:31:00+08:00
summary: "Hy4 flash 与 SenseNova Loop 补齐部署形态；OpenAI Agents SDK 更新状态恢复与沙箱，Replit 推进微软企业集成，RTX Spark 桌面正式开售。"
last_modified_at: "2026-12-22"
section: daily
label: "AI 动态"
tags: [开放权重, 智能体, 本地推理, 企业部署]
demo: false
sources:
  - title: "Tencent Hy4 flash 官方仓库"
    url: "https://github.com/Tencent-Hunyuan/Hy4-flash"
  - title: "SenseNova Loop 9B 模型卡"
    url: "https://huggingface.co/sensenova/SenseNova-Loop-9B"
  - title: "OpenAI Agents Python v0.25.0"
    url: "https://github.com/openai/openai-agents-python/releases/tag/v0.25.0"
  - title: "NVIDIA RTX Spark 桌面上市"
    url: "https://blogs.nvidia.com/blog/rtx-spark-desktop-local-ai-available-now/"
  - title: "Replit 在 Microsoft Ignite 的企业集成更新"
    url: "https://replit.com/blog/build-where-your-business-works-replit-at-microsoft-ignite"
---

本期覆盖北京时间 2026 年 11 月 19 日 05:31 之前的约 24 小时，仅精确到日的来源沿用原日期。共收录五条新进展；此前报过的 GPT‑6.2、Gemini Tasks 和 NVIDIA 财报跳过。

这五条指向同一个阶段变化：模型和智能体都在过部署关——权重拿不拿得到、量化版跑不跑得动、升级后状态接不接得上、企业数据落在谁的租户里。

## 1. Hy4 flash 开放权重，架构与显存开销摊到台面

腾讯官方仓库在 11 月 18 日放出 Hy4 flash 指令版、FP8 指令版和 Base 版的下载入口。提交记录可追溯至当天，本次核对的修订号为 `7ab20f3`（04:24 UTC）。新公开的模型说明列出了约 220B 总参数，其中 Engram 占约 63.5B；表中文本激活参数为 11.3B，视觉编码器 0.43B，最长支持 1,048,576 token 上下文。

语言骨干共 42 层，由 12 层稀疏注意力和 30 层 512-token 滑窗注意力组成；41 个 MoE 层采用 LatentMoE。这份拆分比笼统写“220B/12B”实用得多，做成本估算时单独按它计，和早期 API 页面的统计口径分开看。[官方说明与模型链接](https://github.com/Tencent-Hunyuan/Hy4-flash/tree/7ab20f35602b1d3fc863f85aee20cb87eb8e53c5#model-introduction)

权重开放后，团队可以直接审配置、上自家集群压测。工程上要算清账：每 token 激活约 12B 只对应单步计算量，存储和带宽开销得把 Engram 查表、全量专家权重、KV cache 和通信全部算进来。官方给出的长上下文和速度指标，落地前要在目标硬件、batch 和质量要求下实测一遍。另外，它采用 Tencent Hy License（与默认的 Apache 2.0 不同），落地前先核对条款。

## 2. SenseNova Loop 9B 补齐 AWQ / GGUF，运行时决定实际收益

11 月 18 日，SenseNova 官方模型卡的 News 栏新增了 AWQ 与 GGUF 权重链接。9B 正式模型已在 11 月 17 日发布，这次增量落在量化部署格式上。

该模型循环执行部分层，用更少的独立权重拉长计算深度。模型卡将循环后的计算规模描述为约 14.6B 的“推理等效”参数；实际落盘按 9B 权重计，真实延迟要按实际执行单独测。[正式模型卡及更新记录](https://huggingface.co/sensenova/SenseNova-Loop-9B)

量化压的主要是权重体积，KV cache、激活和临时工作区各自占用空间，压缩幅度随部署配置而异；共享的是层权重，不同执行轮次的 KV cache 各自保留。做选型评测时，我会同时记下权重精度、KV 精度、上下文长度、并发和任务质量，光看“9B + 4bit”定不了显存和吞吐，顺手也要核对各主流引擎版本是否已适配这两份量化权重。

## 3. OpenAI Agents SDK v0.25.0：先演练状态迁移，再升生产

GitHub Release 实际发布于 11 月 18 日 00:22:25 UTC（北京时间 08:22:25），发布说明标题仍写着 11 月 17 日。v0.25.0 移除了 beta Runloop 沙箱 provider，并调整了 Pydantic run context 的 checkpoint 序列化方式。官方给出了明确的升级顺序：跨 worker 共享 checkpoint 的应用，先升读取方，再升写入方；Runloop 用户迁移前务必保留工作区数据。

同期改动还包括：修复嵌套 agent-tool 审批的恢复逻辑、支持 MCP v2 Streamable HTTP 并发请求，以及保留失败或不完整 Responses 调用已报告的 token 用量。[官方 Release](https://github.com/openai/openai-agents-python/releases/tag/v0.25.0)

长时运行的智能体拼的是暂停后怎么续跑。默认模型变化、审批状态、未完成调用和沙箱快照都会改写升级后的行为，应用层副作用的去重也得业务自己兜底。有待办任务的生产实例建议先做一轮隔离迁移演练，确认恢复链路干净再上线。

## 4. RTX Spark 桌面上市，本地智能体有了常开主机

NVIDIA 在 11 月 18 日宣布，ASUS、Dell、MSI 的 RTX Spark 紧凑桌面正式开售，其他厂商机型后续跟进。官方规格为 20 核 Grace CPU、6,144 CUDA 核 Blackwell RTX GPU、最高 128GB 统一内存与 10GbE，主打 Windows 下的本地模型、创作与智能体工作流。[NVIDIA 上市公告](https://blogs.nvidia.com/blog/rtx-spark-desktop-local-ai-available-now/)

它解决的是硬件形态问题：把需要常开的任务从随身笔记本挪到专用桌面机。这条消息对应的是供货进展，暂未附带新的 LLM 实测榜单。128GB 统一内存框定了单机能装下的模型上限，实际交互快慢由内存带宽、量化档位、上下文和并发决定。“最高 1 PFLOP”是算力指标，实际 token/s 得结合访存和运行时实测；本地运行同样背负硬件采购、电力和运维账单。

部署前还得划清数据边界。NVIDIA 同步介绍了 Switchyard 的云端分流能力，纯本地任务和本地/云混合路由要分开看，走云端分流的工作流会把请求发往云端。

## 5. Replit 扩展 Microsoft 集成，先分清 GA、early access 与规划

Replit 在 11 月 18 日的 Ignite 公告里宣布：Microsoft Fabric 集成、Windows Local Work 与 Teams 集成进入一般可用（GA）阶段；向企业 Azure 租户发布应用处于 early access。其中 Fabric 路径通过微软开源的 Rayfin SDK / CLI 连接受治理数据，直接部署到组织自己的 Fabric 租户。[Replit 官方公告](https://replit.com/blog/build-where-your-business-works-replit-at-microsoft-ignite)

企业买单的标准正从“能不能写代码”落到数据归属、权限和部署目的地。现有 Azure 发布方案里，开发过程仍留在 Replit；把计算、存储、文件系统和 Agent harness 全部搬入客户 Azure 的 Full BYOC 还在后续路线图上。

做合规评估时，我会把开发环境、模型调用、数据源、最终托管和权限边界逐项画清。本地模型推理只覆盖模型调用那一环，其余环节的离线范围要单独核实。

## 编辑判断

这五条合在一起，说的都是同一条原则：可用性得逐层验收。模型卡可读、权重可下、引擎能跑、业务能上线，是四个独立关卡；软件发布、GA、early access 和路线图也各算各的。下一轮真正值得盯的，是可复现的质量、延迟、显存占用，以及升级与失败恢复后的真实任务完成率——比宣传峰值实在得多。
