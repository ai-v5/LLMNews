---
title: "AI 日报：INTELLECT-4 把持久 Python 纳入训练，OpenAI 在 Etched 上调算子"
date: 2026-12-20T05:29:00+08:00
summary: "开放权重的长任务智能体、陌生芯片算子调优，以及三条可追溯的推理系统改动。"
section: daily
label: "每日 AI 新闻"
tags: [系统, 开源]
demo: false
sources:
  - title: "Prime Intellect 发布说明"
    url: "https://www.primeintellect.ai/blog/intellect-4"
  - title: "INTELLECT-4 技术报告"
    url: "https://www.primeintellect.ai/papers/intellect-4.pdf"
  - title: "OpenAI 与 Etched 原始报告"
    url: "https://openai.com/index/faster-inference-with-etched/"
  - title: "vLLM-Ascend Mooncake 变更"
    url: "https://github.com/vllm-project/vllm-ascend/pull/27136"
  - title: "SGLang KDA 变更"
    url: "https://github.com/sgl-project/sglang/pull/54885"
  - title: "vLLM 子块匹配提案"
    url: "https://github.com/vllm-project/vllm/pull/75743"
layout: post
lang: zh-CN
version_of: /2026/12/20/ai-daily-intellect4-etched-mooncake/
permalink: /2026/12/20/ai-daily-intellect4-etched-mooncake/v1/
alternate: /en/2026/12/20/ai-daily-intellect4-etched-mooncake/v1/
---

资料截止：北京时间 12 月 20 日 05:29，主要覆盖此前 24 小时。GitHub 时间为北京时间；模型公告保留来源标注日期。

## 1. INTELLECT-4：把执行环境放进后训练，不只在部署时外挂

**官方公告标注 12 月 18 日，12 月 19 日可核验权重与技术报告。** Prime Intellect 公布 284B 总参、13B 激活、1M 上下文，基于 DeepSeek-V4-Flash-Base 后训练；[权重](https://huggingface.co/PrimeIntellect/INTELLECT-4)采用 MIT 许可。它在训练时就使用能跨轮保留 Python 变量、从代码调用工具和委派子任务的 Prime Agent。报告给出 136B SFT token，以及异步 RL 的 1,130 步、456 张 B200、9.5 天。**超过 1M 仍能继续工作**依赖环境、压缩与重新读取，不是一次前向能看见无限原文。生产验收要比较同工具、同预算的任务完成率，以及每个验收任务的推理和沙盒成本。[报告](https://www.primeintellect.ai/papers/intellect-4.pdf)

## 2. OpenAI × Etched：97% 是一个算子相对估计上限

**OpenAI 文章标注 12 月 18 日。** 在提供芯片架构和编程模型文档后，OpenAI 报告模型在 28 小时内写出并调优 Kimi K3 Gated MLA kernel，达到估计 roofline 的 97%，余弦相似度高于 0.999。另一个起点已有人和 AI 优化的案例，Kimi K3 2.8T 的每芯片 Prefill 吞吐提高 14.2%。前者不是整模型 MFU，后者不是并发流量下的服务收益；也不能用墙钟时间反推出试跑芯片小时。给新芯片做验收时，应要求形状覆盖、参考误差与 P95，并另列失败试验和人工投入。[原始报告](https://openai.com/index/faster-inference-with-etched/)

## 3. Mooncake：把相邻层的 GET 合起来，少发请求不等于少读 KV

**12 月 19 日 22:38 合入。** vLLM-Ascend 在预取窗口内可选择合并相邻层读请求，并提前启动首层的传输准备。先前的两层合并原型在 32 张 A5、GLM-5.3、并发 16、约 128K 输入下，两段 Prefill 的采样每 rank GET 次数分别 42→23、37→20，平均首字 6.305→6.109 秒。不过 Decode 本地命中率从 67.38% 到 72.55%，而且数据并非当前合入版本的整套实机复跑。不能把全部首字差异归因于合并，也不能与其他缓存层收益叠加。[合入记录](https://github.com/vllm-project/vllm-ascend/pull/27136)

## 4. SGLang：BF16 保存递推状态，FP32 做递推

**12 月 19 日 23:31 合入。** CUDA 的 KDA fused decode 可读取和写回 BF16 递推状态，计算仍拓宽到 FP32。作者在四张 B200、GLM-5.3-Flash、显式 Triton 后端、合成 1,024 入／1,024 出、并发上限 128 下报告 6,079→6,315 output tok/s。H100 NVL 与 H200 的融合转折点不同，前者 BF16 路径限制在 640 个 token-head block，后者保持 2,048。不要把这组端到端结果当默认 SM100 后端或任意 batch 的收益。[合入记录](https://github.com/sgl-project/sglang/pull/54885)

## 5. vLLM：启动时选前缀匹配粒度，不是在线调吞吐

**12 月 19 日 11:23 公开，截稿未合入。** 混合模型缓存组可能使用不同块大小。vLLM 提案等缓存组确定后，再从合法子块选择一个匹配单位；作者的 8×H800、TP8 日志在 GLM-5.3-Flash 上从候选选出 64，外部缓存分块设为 8 时回到整块匹配。这是一次确定性的配置选择，不测运行时吞吐，也不能决定某条分叉历史上是否真的保留了可恢复状态。[提案](https://github.com/vllm-project/vllm/pull/75743)
