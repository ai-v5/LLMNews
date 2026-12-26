---
title: "AI 日报｜11月8日：LiteLLM 修补网关边界，llama.cpp 为本地 MoE 增加 CPU 分担"
date: 2026-11-08T05:29:03+08:00
summary: "两条可核实的开源更新：LiteLLM 1.108.2 修复凭证选择、语音错误回传和路由问题；llama.cpp b12191 为 MoE 缓存加入 CPU 分担与参数调优脚本。"
last_modified_at: "2026-12-22"
section: daily
label: "AI 日报"
tags: [开源, 推理, 智能体, 安全, MoE]
demo: false
sources:
  - title: "LiteLLM v1.108.2 官方发布记录"
    url: "https://github.com/BerriAI/litellm/releases/tag/v1.108.2"
  - title: "llama.cpp b12191 官方发布记录"
    url: "https://github.com/ggml-org/llama.cpp/releases/tag/b12191"
  - title: "llama.cpp b12191 MoE 缓存文档"
    url: "https://github.com/ggml-org/llama.cpp/blob/b12191/docs/moe-cache.md"
---

本期只收两条版本明确、发布时间可查的开源更新，不为凑数重复旧闻。24 小时检索窗口覆盖北京时间 11 月 7 日 05:29:03 至 11 月 8 日 05:29:03（UTC 11 月 6 日 21:29:03 至 11 月 7 日 21:29:03），横跨模型、智能体、芯片与系统、开源和产业应用。这个窗口里没找到能可靠归入的新模型或芯片发布；以下内容均来自官方发布记录与对应版本文档。

## 1. LiteLLM 1.108.2：堵住网关的凭证与错误回传隐患

已经在跑 LiteLLM 的团队，这一版值得排进回归清单。LiteLLM 1.108.2 LTS 合并了 12 项变更，重点是两处边界修复：一是 OpenAI 路由部署在 API key 为空时，此前会误把管理密钥当作 bearer token 发出去；二是语音转写报错时，会把提供方的完整回复（含转写内容）一并回传给客户端和日志。其余修复涉及 Bedrock 服务等级、JSON 格式兼容、缓存路由，以及数据库重启期间的用量记录。

统一模型网关不只是 API 格式转换层，它同时处在凭证、内容和计费信息的交汇点。对已经在跑 LiteLLM 的团队，这版更新的价值在于堵住意外的数据流向和异常配置行为，与模型分数无关。这些修复针对特定配置和报错路径，具体是否波及某个部署取决于现场配置，也没有证据指向在野利用。官方说明称升级无需额外操作，但我仍建议在自己的生产配置下跑一遍回归，重点核对凭证选择、日志处理、路由和用量记录。

发布时间取自 GitHub Release 的 `published_at`（非代码提交时间）：11 月 6 日 22:07:43 UTC，即北京时间 11 月 7 日 06:07:43。[官方版本说明](https://github.com/BerriAI/litellm/releases/tag/v1.108.2)

## 2. llama.cpp b12191：给 MoE 缓存加了 CPU 分担旋钮

显存紧张、专家权重无法全部常驻设备的用户，可以试测 llama.cpp 的 b12191 预发布构建（GitHub 标记为 pre-release）。它新增了 `--moe-cache-cpu-share`：当 MoE 专家权重留在主机内存、设备端缓存已满时，可以让 CPU 计算一部分未命中的专家，设备继续处理缓存命中和其余需要上传的专家。配套还加了 `scripts/moe-cache-tune.py`，会在不同缓存大小和 CPU 分担比例下实测，拟合机器的传输与计算速度后再推荐参数。

跑大型 MoE 模型时，瓶颈常常是主机与设备之间的专家权重搬运，而不只是算力不足。这个参数让你能按自己机器的特性调配 CPU 与设备分工，最佳比例随机器、模型和缓存大小而变。主机内存快、上传链路慢的机器更容易拿到收益；如果专家权重用了页锁定内存（pinned memory）、传输带宽已经跑满，分给 CPU 通常帮不上忙。另外，这套缓存主要面向解码与推测解码这类小批量，大批量仍会上传所需专家。缓存默认关闭，CPU 分担默认也为 0，需要显式开启并调参。

发布时间取自 GitHub Release 的 `published_at`（不同于 tag 或代码提交时间）：11 月 7 日 21:11:11 UTC，即北京时间 11 月 8 日 05:11:11。[官方构建记录](https://github.com/ggml-org/llama.cpp/releases/tag/b12191)；[b12191 版本的 MoE 缓存文档](https://github.com/ggml-org/llama.cpp/blob/b12191/docs/moe-cache.md)

## 今日观察

这两条更新改善的都是模型外围的运行条件：LiteLLM 收紧网关的数据与配置边界，llama.cpp 调整专家权重的搬运与计算分工。前者靠回归验证决定升不升，后者靠真实硬件和工作负载测量收益。它们提升的是运行边界与调度效率，不会让模型本身更聪明。
