---
title: "每日AI新闻｜TPU 8tx 与 8i Max 亮相，Claude Agent ACP 修复后台任务显示"
date: 2026-11-10T05:42:00+08:00
summary: "Google 为第八代 TPU 补充保密计算与长上下文配置；开源适配器 Claude Agent ACP 0.101.1 修复后台任务、限流事件和进度展示。"
last_modified_at: "2026-12-22"
section: daily
label: "每日AI新闻"
tags: [芯片, 推理系统, 智能体, 开源]
demo: false
sources:
  - title: "Google：TPU 8tx 与 TPU 8i Max"
    url: "https://blog.google/innovation-and-ai/infrastructure-and-cloud/global-network/tpu-8i-max-and-8tx/"
  - title: "Google 官方 RSS"
    url: "https://blog.google/rss/"
  - title: "AMD 公司发布：EPYC 为 TPU 8tx 提供主机基础设施"
    url: "https://www.globenewswire.com/news-release/2026/11/09/3398340/0/en/amd-epyc-expands-its-leadership-at-the-foundation-of-ai.html"
  - title: "Claude Agent ACP v0.101.1"
    url: "https://github.com/agentclientprotocol/claude-agent-acp/releases/tag/v0.101.1"
---

本期检索窗口为北京时间 2026 年 11 月 9 日 05:42 至 11 月 10 日 05:42，覆盖模型、智能体、芯片系统、开源和产业应用。窗口内能核实到原始发布时间的动态只有两条，我们没有为了凑数放宽门槛。

## 1. Google 扩展第八代 TPU：补齐保密计算与长上下文配置

这次更新瞄准的是数据保护和内存供给，而不是单纯堆峰值算力。[Google 官方公告](https://blog.google/innovation-and-ai/infrastructure-and-cloud/global-network/tpu-8i-max-and-8tx/)新增了两款系统配置：

- **TPU 8tx** 面向硬件级保密计算。[AMD 新闻稿](https://www.globenewswire.com/news-release/2026/11/09/3398340/0/en/amd-epyc-expands-its-leadership-at-the-foundation-of-ai.html)确认第五代 EPYC 为其提供主机基础设施，结合主机与加速器的安全能力，支持推理、微调和强化学习负载。公告附注提到，相关安全功能须由设备厂商或云服务方启用，具体支持情况要向提供方确认。
- **TPU 8i Max** 在单个封装里放入两颗 TPU 8i。Google 称其计算能力、SRAM 与 HBM 带宽都比单颗 8i 翻倍，定位长上下文场景。

封装规格翻倍拉高了纸面算力和带宽上限，应用层实际吞吐取决于负载表现；硬件级保密计算把防护往底层推了一步，应用层授权和数据治理依然要做。目前这还是一则产品公告，各区域何时上线、实际性能表现如何，还要等后续披露和独立测试。

**发布时间与核验。** 直接读取的 [Google 官方 RSS](https://blog.google/rss/) 中，对应条目的 `pubDate` 为 2026 年 11 月 9 日 13:00 UTC（北京时间 21:00），标题和链接与公告一致。AMD 新闻稿标注同日 08:00 ET，换算下来也是 13:00 UTC，两条消息都在窗口内。由于 Google 公告正文未能直接拉取，规格取自该官方页面的公开搜索索引，发布时间由官方 RSS 核对；AMD 新闻稿与时间戳同样取自公开索引。

## 2. Claude Agent ACP 0.101.1：补齐后台任务与限流事件展示

开源适配器 Claude Agent ACP 发布了 [v0.101.1 正式版](https://github.com/agentclientprotocol/claude-agent-acp/releases/tag/v0.101.1)（非预发布版）。这是一次适配器更新，与 Claude 模型发布无关，改动集中在四处：

- 显示子智能体的后台 Bash 命令。
- 将 Monitor 调用纳入后台工作列表。
- 正确转发首个助手消息到达之前收到的限流事件。
- 修复 ACP v2 工作流的工具卡片与进度展示。

跑长任务时，用户需要看清智能体是在执行、被限流，还是已经结束。这批修复补齐了客户端的状态呈现，尤其能让首条回复前到达的限流信号及时露出来；改动作用面在客户端呈现层。

**发布时间。** [GitHub Release API](https://api.github.com/repos/agentclientprotocol/claude-agent-acp/releases/tags/v0.101.1) 的 `published_at` 为 2026 年 11 月 9 日 14:03:39 UTC（北京时间 22:03:39）。

## 来源与编辑说明

这期严格执行 24 小时窗口，只认原始发布时间。官方页面只标日期（元数据可能把时间默认补成午夜），或只能找到后续媒体报道时间的候选，都未纳入。条目偏少，反映的就是本期能核实到确切原始发布时间的范围；文中厂商性能说法均按原公告引述。
