---
title: "AI 日报｜Duo 开源双工交互模型，ggml 1.0 发布，权重取证交出可复查代码"
date: 2026-11-14T05:36:00+08:00
summary: "本期 3 条动态：Duo 开源权重与流式部署分支；ggml 1.0 合并多后端优化并调整兼容接口；权重取证公开两份复查代码，所查线索覆盖初始化阶段，后续训练硬件仍待另行查证。"
last_modified_at: "2026-12-22"
section: daily
label: "AI 动态"
tags: [多模态, 开源, 推理系统, 模型取证]
demo: false
sources:
  - title: "inclusionAI/Duo"
    url: "https://github.com/inclusionAI/Duo"
  - title: "ggml v1.0.0"
    url: "https://github.com/ggml-org/ggml/releases/tag/v1.0.0"
  - title: "checkpoint-forensics"
    url: "https://github.com/macrogrants/checkpoint-forensics"
  - title: "checkpoint-forensics-repro"
    url: "https://github.com/peterjliu/checkpoint-forensics-repro"
---

本期覆盖北京时间 2026 年 11 月 14 日 05:36（UTC 11 月 13 日 21:36）之前的 24 小时，收进 3 条能核实原始发布时间、也有实质工程变化的消息。

## 1. Duo 开源双工交互模型与流式部署分支

inclusionAI 公开了 [Duo](https://github.com/inclusionAI/Duo)，仓库首提交在 UTC 11 月 13 日 09:13:02（北京时间 17:13:02），README 发布记录同样标注 11 月 13 日。它想改变“你说完、我再答”的回合制交互，让模型一边持续接收音视频，一边决定什么时候开口，并支持对话中途打断。

这次放出的材料不止一个演示。仓库列出了 Duo 1.0 的基础、蒸馏、量化权重，以及 1.2 基础权重；主分支提供离线研究流程，另外单开了 vLLM-Omni 和 SGLang-Omni 两条流式部署分支。对工程团队来说，直接有现成权重和流式接入入口，落地排查的门槛会低很多。

语音和视频双工最难的其实在时机判断：什么时候接话，什么时候接着听，自己开口时进来的新输入怎么改写后面的输出。Duo 把它拆成两块——负责交互意图的 Intent 和负责媒体生成的 Realization，再靠统一时间线约束信息流。这比在聊天模型后面硬接一个语音合成，更接近一套持续运转的交互系统。

官方把当前版本定位为研究预览。离线参考流程里还留着 ASR 文本环节，README 也把更直接的视觉交互放在后续版本里。真要上线部署，我会建议直接拿那两条流式分支，在目标硬件和预期并发下测一轮端到端延迟和打断成功率。

## 2. ggml 1.0 发布：多后端优化打包，接口也有破坏性变更

ggml 发布了 [v1.0.0](https://github.com/ggml-org/ggml/releases/tag/v1.0.0)，GitHub Release 时间是 UTC 11 月 13 日 08:34:21（北京时间 16:34:21）。

这版集中了多条后端路径的改进：CUDA 上优化了少行量化矩阵乘和融合计算，Metal 做了 MoE 路由融合，Vulkan 补上了预填充 FlashAttention，SYCL、OpenCL、WebGPU 和 Hexagon 也有相应更新。核心调度层同时加了过滤，不再上传实际没被读取的输入。本地推理的提速往往来自这些碎活——少搬几趟数据，少发几次小计算，让不同硬件各走对的路径。ggml 把这些细节收在可复用的底层库里，省得上层项目各自返工。

升级前先看兼容性。这版移除了过时的公共 API 和旧的 `DIAG_MASK` 操作，RPC 协议也做了调整，会直接拒绝不兼容对端。如果你依赖老接口、自己维护后端，或者跑着远端推理节点，升级时要把接口调用和两端版本一起对齐。这版汇总的是此前陆续合入的改动，实际提速幅度取决于具体模型和运行后端，升级后按自己的主力模型测一遍最稳妥。

## 3. 权重取证公开两份代码：从看结论转向查实现

围绕 Will DePue 相关报告的权重取证争议，现在有两份公开代码可以直接核查：[作者代码](https://github.com/macrogrants/checkpoint-forensics)的首提交在 UTC 11 月 13 日 05:52:03（北京时间 13:52:03），Peter J. Liu 的[独立复现](https://github.com/peterjliu/checkpoint-forensics-repro)首提交更早，在 UTC 11 月 12 日 23:20:02（北京时间 11 月 13 日 07:20:02）。

方法核心很简单：部分模型权重可能还留着初始化时的随机数，数值本身加上它们在张量里的排列位置，可以用来检验权重是否符合某种初始化实现。

两个仓库各有侧重。作者仓库放出了若干模型的权重行样本、固定版本与哈希校验，外加 CPU 回放和 GPU 检查脚本；独立复现则在 CPU 上模拟随机数在张量中的排列，报告了多组布局匹配和部分种子搜索结果。把这些摆到台面上，讨论就能落到具体问题：样本从哪来，版本锁没锁死，换个种子还匹不匹配，换一种布局能不能解释同样的数据。这比单甩一个高相关系数靠谱得多。

两份代码的覆盖范围也很明确，各自只触及完整报告的一部分。作者仓库查的是起始权重的线索，后续训练在哪些硬件上完成需要另行取证；独立复现聚焦 CPU 侧的排列模拟，范围落在布局匹配和部分种子搜索，硬件型号映射、NVIDIA 与 AMD 的数值差异、训练卡数和成本不在它的验证范围内。眼下能检验的是“初始化模式是否吻合”，要还原完整训练链路还得补后续阶段的证据。完整方法和限制见[本站解读]({{ '/2026/11/13/checkpoint-forensics-hardware-attribution/' | relative_url }})。

## 今天的共同线索

三条动态指向同一个方向：把“结果”做成同行拿起来就能查验的工程材料。Duo 交出权重和流式部署分支，ggml 把零散优化收成带明确破坏点的正式版本，权重取证则给出可回放的代码和样本。看这类发布，我会先查三件事：材料齐不齐、运行条件写没写清、换个环境还成不成立。

### 日期核查说明

本期只按原始发布时间筛选，忽略聚合站的收录日期。两项常见条目早于本期 24 小时窗口，已跳过：[Gemini 4 Hydrogen 官方页面](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-4-hydrogen/)发布于 UTC 11 月 12 日 18:00，[Inkling 2 Small 权重上传提交](https://huggingface.co/thinkingmachines/Inkling-2-Small/commit/78cb6c0ef68e1f089b77e78cfd94783d05b5c41b)在同日 19:53。
