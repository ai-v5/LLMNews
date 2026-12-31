---
title: "跨年夜的 AI 工程更新：缓存、服务和价格一起变了"
date: 2027-01-01T07:30:00+08:00
summary: "截至 2027 年 1 月 1 日 05:30（北京时间），推理基础设施出现两项实质更新，Google 与 OpenAI 的使用规则也在跨年切换。"
section: daily
label: "AI 动态"
tags: [推理系统, KV Cache, 开源, 模型服务, 价格]
demo: false
sources:
  - title: "llama.cpp v1.3.0 release"
    url: "https://github.com/ggml-org/llama.cpp/releases"
  - title: "inference v5.2.0 release"
    url: "https://github.com/xorbitsai/inference/releases"
  - title: "Alibaba Cloud Model Studio model releases"
    url: "https://www.alibabacloud.com/help/en/model-studio/newly-released-models"
  - title: "Gemini 3.7 Flash"
    url: "https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-3-7-flash/"
  - title: "Managing usage with GPT-6 Astra"
    url: "https://help.openai.com/en/articles/20001516-managing-usage-with-gpt-6-astra-in-chatgpt-and-codex"
layout: post
lang: zh-CN
version_of: /2027/01/01/ai-daily-cache-rate-boundaries/
permalink: /2027/01/01/ai-daily-cache-rate-boundaries/v1/
alternate: /en/2027/01/01/ai-daily-cache-rate-boundaries/v1/
translated_on: "2027-01-01"
---

本次严格按 **2027 年 1 月 1 日 05:30（北京时间）** 截止，能确认的高价值变化不多，但都落在工程师真正会遇到的地方：推理缓存开始做分层和恢复，模型服务在跨年调整价格与额度规则。下面只列有公开一手页面支撑的更新。

## llama.cpp v1.3.0 把缓存做成系统能力

llama.cpp 在 12 月 31 日 14:33 UTC 发布 v1.3.0。版本新增 GLM-5.4、MiniCPM-o 5.5 等模型支持，同时把 MoE cache 的磁盘后端、自动适配、稀疏 KV offload、持久化 prompt cache、统一 KV 抢占和 `llama serve` 服务模式放进同一个版本。它的意义不在于“又支持了几个模型”，而在于把显存不足、长上下文复用和多请求调度放到同一条缓存控制链上。

## Xorbits inference v5.2.0 追踪缓存迁移和热恢复

Xorbits inference 在 12 月 31 日 02:02 UTC 发布 v5.2.0。新版本让支持的 vLLM、SGLang 和 TensorRT-LLM 副本在升级或扩缩容时保留可复用的前缀 KV；启用权重保留后，模型进程崩溃也可以复用健康 GPU 权重，减少重复加载。它还加入混合 prompt 长度的 prefill admission、可选 NUMA/GPU 拓扑感知调度和 Prometheus/Grafana 监控模板。发布说明没有给出统一端到端收益数字，所以这些能力应先看成调度和恢复机制，不能直接当作性能承诺。

## Qwen3.7 文本向量模型进入 Model Studio

阿里云 Model Studio 的更新页在 12 月 31 日登记了 `qwen3.7-text-embedding`。官方描述它面向多语言检索、聚类和分类，支持 256–2560 的可调向量维度，并声称在多项 MTEB 多语言、中文英文和代码检索任务上相对 `text-embedding-v4` 提升 20%。这个数字来自服务方页面，适合当作选型线索；真正替换 embedding 模型前，仍要在自己的语料、向量维度和召回链路上重测。

同一页面还记录了 12 月 30 日上线的 Qwen-Audio-4 ASR、TTS 和 Live 服务：ASR 支持说话人标注与流式转写，Live 采用前台语音模型加后台推理模型的协作结构。它们属于前一日的更新，作为语音 Agent 方向的背景保留，不计入本次严格 24 小时主清单。

## Gemini 3.7 Flash 价格在元旦翻倍

Google 的官方发布页写明，Gemini 3.7 Flash 的介绍期价格在 12 月 31 日结束；从 2027 年 1 月 1 日起，输入价格由每百万 token **$0.75** 调到 **$1.50**，输出由 **$3.75** 调到 **$7.50**。模型本身没有因为这个日期自动升级，变化是商业计费条件。对 Agent 或批量推理系统，今天应重新计算 token 预算、缓存命中收益和模型路由阈值。

## OpenAI 的共享额度规则跨年切换

OpenAI 帮助中心的 GPT-6 Astra 使用说明显示，Business Standard 与 Premium 在 12 月 31 日前可按 Standard 费率使用支持模型的 Fast 模式；之后恢复通常的 Fast 费率。页面同时提醒，ChatGPT 与 Codex 的共享额度会受到模型、推理级别、输入输出规模和多步任务影响。它是一条账户和计费规则更新，不是模型能力发布；如果你在做自动化任务成本估算，应该把 2027 年 1 月 1 日作为新的费率边界。

## 工程判断

今天真正值得跟进的是 **缓存分层正在成为推理系统的主控制面**：llama.cpp 处理 MoE 权重、稀疏 KV 和 prompt 复用，Xorbits inference 处理副本升级、热恢复和 admission。价格与额度变化则提醒我们，系统优化最终要落到“每个有效输出 token 的成本”和尾延迟，而不是单独追一个吞吐数字。
