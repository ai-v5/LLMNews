---
title: "AI 日报：DeepSeek 换版、Gemini 后台助手与 Rubin 的 RL 时间账"
date: 2026-12-15T05:34:00+08:00
summary: "DeepSeek 更新 Flash 检查点，Google 推出新版 Gemini Agent，NVIDIA 拆开 Rubin 上一条 RL 轨迹的耗时。"
last_modified_at: "2026-12-22"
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
---

本期覆盖北京时间 12 月 14 日 05:34 至 12 月 15 日 05:34。最值得看的两件事：DeepSeek 在同一个 Flash API 名下换了模型检查点；NVIDIA 把一条强化学习轨迹的 140.5 秒逐段拆开，优化预算该花在哪儿一目了然。

## 1. DeepSeek Flash 更新至 1214：工具并行比输出速度更能解释变化

**12 月 14 日｜模型更新。** DeepSeek 把 Web、App 和 API 切到了 V4.1-Flash-1214。API 调用方式、`deepseek-flash` 名称和价格都没变，权重已开放。

官方成绩：Terminal Bench 4.1 为 **61.1**，Science 0.1 为 **46.5**，OSWorld V2.1 为 **83.3**。更新日志写明，带星号的 OSWorld 数字来自 **82 道离线任务**，是子集成绩。官方还称，输出长度和前版接近，等待时间的减少来自并行调用工具。 [更新日志](https://api-docs.deepseek.com/updates/#deepseek-v41-flash-1214-update) · [模型卡](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214)

**怎么看：** 终端任务、科研任务和电脑操作是三类能力，分数没法合成一句“相当于某某模型”。部署前，我会先在固定任务集上比完整耗时、成功率和每个合格结果的成本，再拆出工具等待和生成时间各占多少。跨 GPT、Claude、Gemini 的比较见[专项分析](/LLMNews/2026/12/14/deepseek-v4-1-flash-1214-capability/)。

## 2. Google 把后台任务和日常对话放进同一个 Gemini Agent

**12 月 14 日｜消费端分批上线。** 新的 Agent 标签页先向美国、加拿大、澳大利亚、韩国的符合条件用户免费开放。邮件与日历提示、晨间简报、聊天和后台跑腿都放在一条长对话里。用户可以查看 Activity、随时接管，发信、购物这类重要操作要用户确认。官方称后台网页任务跑在硬件隔离的虚拟机里。

Gemini Live 的手机端任务交接是另一项单独推出的功能，覆盖 Live 已上线地区的 70 多种语言和方言；新版 Agent 标签页目前只在上述四国分批开放。 [Google 公告](https://blog.google/innovation-and-ai/products/gemini-app/new-gemini-agent/) · [应用更新日志](https://gemini.google/au/release-notes/?hl=en-AU)

**怎么看：** 后台任务本身不新，新的是任务、提醒和接管都跟着同一条对话走。比较这类产品，我更想实测三件事：需要时能不能打断；撤回权限后任务会不会停；任务失败时用户是否清楚到底发生了什么。

## 3. NVIDIA 拆 Rubin 的 GRPO 轨迹：解码只占 54%

**12 月 14 日｜厂商技术复盘，榜单本身没有新一轮。** NVIDIA 引用了 MLPerf Training v6.1 中 Qwen3.5 397B GRPO 的结果：56 卡 Vera Rubin 的一项成绩为 **28.47 分钟**，Nebius 64 卡的一项成绩为 **24.82 分钟**。

博客另外给出一个 64 卡配置下约 7,000 条轨迹的耗时分解，平均每条 **140.5 秒**：

- decode：**76.2 秒**
- 首 token 前：**20.1 秒**
- 沙盒启停：**14.7 秒**
- 工具：**7.2 秒**
- 评估：**8.7 秒**
- 循环及返回：**13.5 秒**

这组分解是博客单独给出的，跟 Nebius 那项提交对应不上。配置上，NVIDIA 的 56/64 卡方案用了 P/D 分离，1,024 卡方案反而用合设。 [NVIDIA 复盘](https://developer.nvidia.com/blog/nvidia-tensorrt-llm-delivers-fastest-mlperf-v6-1-rl-training-on-nvidia-vera-rubin/) · [MLCommons 榜单](https://results.mlcommons.org/training)

**怎么算：** 其他阶段不动，decode 快一倍，单条轨迹也只是从 140.5 s 降到约 **102.4 s**，约 **1.37×**。训练整体还要再打折扣：该配方每步要集齐 **512 条**轨迹，决定步长的是长尾轨迹、训练池等数据的时间和权重更新带来的停顿。比起把单流解码再提快，稳定地供应合格轨迹往往更有用。

## 4. Mooncake 想保护正在读的 SSD 副本，代价是顺带留住冷对象

**12 月 14 日｜RFC 与待合入补丁。** 提案改成按物理桶做淘汰决策，避免一份仍在被读取的最后可读副本随桶一起被删。

作者的文件回环测试放了 **47 桶、3,383 个 key**，5 个租约命中分布在 5 个桶里：

- 基线：淘汰全部 47 桶，五次注册表查询全部失败；
- 补丁：淘汰 42 桶，5/5 次查询保住，同时暂时留下了 **355 个冷邻居**。

这是回环环境下的数据，并发淘汰、HA 和真实吞吐还没测。租约保护的是“最后一份可读副本”：别处还有可读副本时，某个具体的 SSD 描述符仍可能失效。 [设计与原始数据](https://github.com/kvcache-ai/Mooncake/issues/6437) · [实现及评审](https://github.com/kvcache-ai/Mooncake/pull/6438)

**怎么看：** 光报“保护了几个热 key”不够。要同时量被扣住的字节数、还能回收的容量和读尾时延，桶大小和租约时长才有依据可选。

## 5. vLLM 想让 P/D 两端对齐 KV 分段：字节不变，搬运区间变少

**12 月 14 日｜RFC 与 CPU 模拟。** 源端和目标端即使各自都是连续页，只要断点落在不同的逻辑 token 位置，传输就得多切几段。提案不改分配器选中的空闲块，只在新目标块绑定到请求之前调整它们的顺序。

在两种碎片分布下各 **1,000 条、每条 2,048 块**的合成轨迹里，配对区间数分别下降 **37.3%** 和 **24.1%**。下降的是逻辑区间数，实际的 NIXL 传输描述符、带宽和 TTFT 都还没测。首轮范围拟只覆盖 TP1、等块大小、单一全注意力组。 [vLLM RFC](https://github.com/vllm-project/vllm/issues/74238)

**怎么看：** 建议先从线上并发、长短混合的流量里抽取成对页号，在字节量不变的前提下同时测描述符数、调度 CPU 和传输尾时延。对照中，完全连续的一端没有获益，所以模拟出的百分比别外推成端到端提速。

**今日图解：** [GDN 检查点压小一半，为什么命中反而暴跌？](/LLMNews/2026/12/15/gdn-checkpoint-compression-publication/) 讨论另一个容易漏掉的时间点：压缩后的数据什么时候才真正对下一条请求可见。
