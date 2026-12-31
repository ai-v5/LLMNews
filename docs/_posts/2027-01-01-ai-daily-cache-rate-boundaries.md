---
title: "推理栈跨年换挡：缓存分层上线，模型服务重新计价"
date: 2027-01-01T07:30:00+08:00
summary: "截至 2027 年 1 月 1 日 05:30（北京时间），推理基础设施的关键变化集中在缓存分层、故障恢复和跨年计费。"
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
editorial_version: v2
---

按 **2027 年 1 月 1 日 05:30（北京时间）** 截止，本轮没有硬凑新闻数量。真正有工程含义的变化集中在两条线上：推理缓存开始负责分层、迁移和恢复；Google 与 OpenAI 的计费规则在跨年时刻切换。

## llama.cpp v1.3.0 把缓存推到调度层

llama.cpp 于 12 月 31 日 14:33 UTC 发布 v1.3.0。它加入 GLM-5.4、MiniCPM-o 5.5 等模型支持，也把磁盘 MoE cache、自动适配、稀疏 KV offload、持久化 prompt cache、统一 KV 抢占和 `llama serve` 放进同一版本。重点是系统边界变了：显存、长上下文复用和多请求调度开始由同一套缓存控制逻辑协同处理。

## Xorbits inference 让副本升级保留热状态

Xorbits inference 于 12 月 31 日 02:02 UTC 发布 v5.2.0。支持的 vLLM、SGLang 和 TensorRT-LLM 副本在升级或扩缩容时可以保留前缀 KV；打开权重保留后，模型进程崩溃也能复用健康 GPU 权重，少走一遍加载路径。这版 v5.2.0 还加入混合 prompt 长度的 prefill admission、可选 NUMA/GPU 拓扑感知调度以及 Prometheus/Grafana 监控模板。发布页没有给统一端到端收益，当前应把它视作机制更新，收益要按工作负载实测。

## Qwen3.7 embedding 进入 Model Studio

阿里云 Model Studio 在 12 月 31 日登记 `qwen3.7-text-embedding`，面向多语言检索、聚类和分类，支持 256–2560 的可调向量维度。页面声称它相对 `text-embedding-v4` 在 MTEB 多语言、中文英文和代码检索任务上提升 20%。这是服务方公开数据，足以进入选型清单，尚不能替代目标语料上的召回、延迟和成本复测。

该页还记录了 12 月 30 日的 Qwen-Audio-4 ASR、TTS 与 Live 服务：ASR 带说话人标注和流式转写，Live 采用前台语音模型与后台推理模型协作。它们已超出严格 24 小时窗口，留作方向背景。

## Gemini 3.7 Flash 元旦调价

Google 官方页面规定，Gemini 3.7 Flash 的介绍价在 12 月 31 日结束。自 2027 年 1 月 1 日起，输入从每百万 token **$0.75** 变为 **$1.50**，输出从 **$3.75** 变为 **$7.50**。模型没有随日期换代，变的是账单条件；Agent 系统今天就该重算 token 预算、缓存收益和路由阈值。

## OpenAI 共享额度回到常规 Fast 费率

OpenAI 的 GPT-6 Astra 使用说明写明，Business Standard 与 Premium 在 12 月 31 日前可按 Standard 费率使用支持模型的 Fast 模式，跨年后恢复通常的 Fast 费率。共享额度还会随模型、推理级别、输入输出规模和多步任务变化。做自动化成本模型时，2027 年 1 月 1 日应作为新的费率边界。

## 今天该看什么

缓存分层已经从单点优化走向推理系统的控制面：llama.cpp 处理 MoE 权重、稀疏 KV 和 prompt 复用，Xorbits inference 处理副本升级、热恢复和 admission。计费变化则把验收标准拉回有效输出 token 的成本与尾延迟，单看峰值吞吐已经不够。
