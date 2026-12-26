---
title: "AI 日报：DeepSeek 换版、Gemini 后台助手与 Rubin 的 RL 时间账"
date: 2026-12-15T05:34:00+08:00
summary: "DeepSeek 更新 Flash 检查点，Google 推出新版 Gemini Agent，NVIDIA 公开拆解 Rubin 上的 RL 轨迹耗时。"
section: daily
label: "AI 动态"
tags: [DeepSeek, Gemini, Rubin, Mooncake, vLLM]
demo: false
sources:
  - title: "DeepSeek 官方 1214 更新"
    url: "https://api-docs.deepseek.com/updates/#deepseek-v41-flash-1214-update"
  - title: "DeepSeek 1214 权重与模型卡"
    url: "https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214"
  - title: "Google：新版 Gemini Agent"
    url: "https://blog.google/innovation-and-ai/products/gemini-app/new-gemini-agent/"
  - title: "Gemini 应用 12 月 14 日更新日志"
    url: "https://gemini.google/au/release-notes/?hl=en-AU"
  - title: "NVIDIA：Vera Rubin GRPO rollout 优化"
    url: "https://developer.nvidia.com/blog/nvidia-tensorrt-llm-delivers-fastest-mlperf-v6-1-rl-training-on-nvidia-vera-rubin/"
  - title: "MLCommons 训练结果"
    url: "https://results.mlcommons.org/training"
  - title: "Mooncake SSD 桶级租约 RFC"
    url: "https://github.com/kvcache-ai/Mooncake/issues/6437"
  - title: "Mooncake 桶级租约实现 PR"
    url: "https://github.com/kvcache-ai/Mooncake/pull/6438"
  - title: "vLLM NIXL 区间对齐 RFC"
    url: "https://github.com/vllm-project/vllm/issues/74238"
layout: post
lang: zh-CN
version_of: /2026/12/15/ai-daily-deepseek-1214-gemini-agent-rubin-rl/
permalink: /2026/12/15/ai-daily-deepseek-1214-gemini-agent-rubin-rl/v1/
alternate: /en/2026/12/15/ai-daily-deepseek-1214-gemini-agent-rubin-rl/v1/
---

覆盖北京时间 **12 月 14 日 05:34 至 12 月 15 日 05:34**。今天最值得看的两件事：DeepSeek 在同一 Flash API 名下换了模型检查点；NVIDIA 把一条强化学习轨迹的 140.5 秒拆开，让人看清优化预算应该花在哪儿。

## 1. DeepSeek Flash 更新至 1214：工具并行比单看输出速度更有解释力

**12 月 14 日｜模型更新。** DeepSeek 将 Web、App 和 API 切换到 V4.1-Flash-1214；API 调用方式、`deepseek-flash` 名称和价格不变，权重已开放。官方报告 Terminal Bench 4.1 为 **61.1**、Science 0.1 为 **46.5**、OSWorld V2.1 为 **83.3**；更新日志明确注明带星号的 OSWorld 数字来自 **82 道离线任务**，不是全量成绩。官方还称，输出长度与前版接近时，并行调用工具减少了等待。 [更新日志](https://api-docs.deepseek.com/updates/#deepseek-v41-flash-1214-update) · [模型卡](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214)

**怎么看：** 终端任务、科研任务和电脑操作的分数不能合成一个“相当于谁”。部署先拿固定任务比完整耗时、成功率和每个合格结果的成本，再拆工具等待和生成时间。跨 GPT、Claude、Gemini 的比较见[专项分析](/LLMNews/2026/12/14/deepseek-v4-1-flash-1214-capability/)。

## 2. Google 把后台任务和日常对话放进同一个 Gemini Agent

**12 月 14 日｜消费端分批上线。** 新 Agent 标签页先向美国、加拿大、澳大利亚、韩国的符合条件用户免费推出。Google 把邮件与日历提示、晨间简报、聊天和后台跑腿放到一条长对话里，用户能看 Activity、接管，并确认发信或购物等重要操作。官方称后台网页工作运行在硬件隔离的虚拟机里。Gemini Live 的手机端任务交接能力是另一项推出，覆盖 Live 已可用地区的 70 多种语言和方言，不等于新版 Agent 标签全球同步上线。 [Google 公告](https://blog.google/innovation-and-ai/products/gemini-app/new-gemini-agent/) · [应用更新日志](https://gemini.google/au/release-notes/?hl=en-AU)

**怎么看：** 新意不在“有后台任务”，而在任务、提醒和接管都跟随同一条对话。比较这类产品时，更值得实测的是能否在需要时打断、权限撤回后是否停止，以及任务失败会不会把用户留在不确定状态。

## 3. NVIDIA 拆 Rubin 的 GRPO 轨迹：解码只占一条轨迹的 54%

**12 月 14 日｜厂商技术复盘，不是新一轮榜单。** NVIDIA 引用 MLPerf Training v6.1 的 Qwen3.5 397B GRPO 结果：56 卡 Vera Rubin 的一项成绩 **28.47 分钟**，Nebius 64 卡一项成绩 **24.82 分钟**。博客另外给出一个 64 卡配置约 7,000 条轨迹的分解：平均 **140.5 秒**，其中 decode **76.2 秒**、首 token 前 **20.1 秒**、沙盒启停 **14.7 秒**、工具 **7.2 秒**、评估 **8.7 秒**、循环及返回 **13.5 秒**。不要把这组轨迹分解自动归给 Nebius 提交。NVIDIA 的 56/64 卡方案用了 P/D 分离，1,024 卡方案反而用合设。 [NVIDIA 复盘](https://developer.nvidia.com/blog/nvidia-tensorrt-llm-delivers-fastest-mlperf-v6-1-rl-training-on-nvidia-vera-rubin/) · [MLCommons 榜单](https://results.mlcommons.org/training)

**怎么算：** 假设这一平均分解的其他阶段完全不变，decode 即便快一倍，轨迹也只是从 140.5 s 降到约 **102.4 s**（约 **1.37×**）。这不是训练提速预测；该配方每步要集齐 **512 条**轨迹，真正要看长尾、训练池等数据的时间和权重更新造成的停顿。更快的单流解码未必比更稳定的合格轨迹供给有用。

## 4. Mooncake 想保护正在读的 SSD 副本，代价是顺带留住冷对象

**12 月 14 日｜RFC 与待合入补丁。** 提案要按物理桶决定淘汰，避免一条仍在读取的最后可读副本随桶被删。作者在文件回环测试中放入 **47 桶、3,383 个 key**；5 个租约命中分布在 5 个桶，基线淘汰 47 桶、五次注册表查询全失败，补丁淘汰 42 桶并保住 5/5 次查询，也暂时留住 **355 个冷邻居**。测试不是生产负载；并发淘汰、HA 与真实吞吐仍待验证，有可读替代副本时也不能保证某个固定 SSD 描述符继续有效。 [设计与原始数据](https://github.com/kvcache-ai/Mooncake/issues/6437) · [实现及评审](https://github.com/kvcache-ai/Mooncake/pull/6438)

**怎么看：** 不宜只报“保护了几个热 key”。同时量实际被扣住的字节、还能回收的容量和读尾时延，才能选出桶大小与租约时间。

## 5. vLLM 想让 P/D 两端对齐 KV 分段，字节不变、搬运区间变少

**12 月 14 日｜RFC 与 CPU 模拟。** 即使源端和目标端各自有连续页，只要断点落在不同逻辑 token 位置，就得多切几段。提案保持分配器选中的空闲块不变，只在新目标块绑定到请求前调整顺序。在各 **1,000 条、每条 2,048 块**的合成轨迹中，两种碎片分布的配对区间数下降 **37.3%** 和 **24.1%**。这是逻辑区间数，尚未测量实际 NIXL 传输描述符、带宽或 TTFT；首轮范围也只拟覆盖 TP1、等块大小、单一全注意力组。 [vLLM RFC](https://github.com/vllm-project/vllm/issues/74238)

**怎么看：** 先从线上并发混长流量抽成对页号，在字节量不变的前提下同时测描述符、调度 CPU 和传输尾时延。完全连续的一端在对照中没有获益，别把模拟百分比外推成端到端提速。

**今日图解：** [GDN 检查点压小一半，为什么命中反而暴跌？](/LLMNews/2026/12/15/gdn-checkpoint-compression-publication/) 讨论另一个容易漏掉的时间点：压缩数据何时真正对下一条请求可见。
