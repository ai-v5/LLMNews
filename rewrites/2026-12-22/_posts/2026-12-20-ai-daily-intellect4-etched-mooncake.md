---
title: "AI 日报：INTELLECT-4 在训练里用上持久 Python，OpenAI 让模型给 Etched 调算子"
date: 2026-12-20T05:29:00+08:00
summary: "开放权重的长任务智能体，陌生芯片上的算子调优，外加三条有据可查的推理系统改动。"
last_modified_at: "2026-12-22"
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
---

本期主要覆盖北京时间 12 月 20 日 05:29 之前的 24 小时。GitHub 事件按北京时间记，模型公告沿用来源标注的日期。

## 1. INTELLECT-4：执行环境从训练阶段就在，而不是部署时再外挂

官方公告标注 12 月 18 日，权重和技术报告 12 月 19 日可以拿到。

Prime Intellect 给出的规格是 284B 总参、13B 激活、1M 上下文，基于 DeepSeek-V4-Flash-Base 做后训练，[权重](https://huggingface.co/PrimeIntellect/INTELLECT-4)用 MIT 许可。关键在训练方式：模型训练时就跑在 Prime Agent 里，Python 变量能跨轮保留，工具调用和子任务委派都通过代码完成。

报告列出的训练量是 136B SFT token，异步 RL 跑了 1,130 步，用 456 张 B200，耗时 9.5 天。

“超过 1M 还能继续工作”靠的是环境、上下文压缩和重新读取，单次前向能看到的原文仍然有限。生产验收时，我会在同样的工具和预算下比任务完成率，并把每个验收任务的推理成本和沙盒成本一起算进去。[报告](https://www.primeintellect.ai/papers/intellect-4.pdf)

## 2. OpenAI × Etched：97% 是单个算子对估计上限的比例

OpenAI 文章标注 12 月 18 日。

给模型提供芯片架构和编程模型文档后，OpenAI 报告它在 28 小时内写出并调优了 Kimi K3 的 Gated MLA kernel，达到估计 roofline 的 97%，余弦相似度高于 0.999。另一个案例的起点已经由人和 AI 优化过，Kimi K3 2.8T 的每芯片 Prefill 吞吐又提高了 14.2%。

两个数字要分开读。97% 衡量的是这一个算子，离整模型 MFU 还有距离；14.2% 是单芯片 Prefill 吞吐，并发流量下的服务收益要另测。28 小时是墙钟时间，试跑消耗了多少芯片小时，从这里算不出来。

给新芯片做验收，建议要求三样东西：形状覆盖、相对参考实现的误差、P95；失败的试验和人工投入单独列账。[原始报告](https://openai.com/index/faster-inference-with-etched/)

## 3. Mooncake：相邻层 GET 合并，省的是请求数，KV 读取量没变

12 月 19 日 22:38 合入。

vLLM-Ascend 现在可以在预取窗口内选择合并相邻层的读请求，并提前启动首层的传输准备。

数据来自之前的两层合并原型：32 张 A5、GLM-5.3、并发 16、输入约 128K。两段 Prefill 的采样每 rank GET 次数分别从 42 降到 23、从 37 降到 20，平均首字时间从 6.305 秒降到 6.109 秒。

读这组首字数据时要考虑两点。一是两次运行的 Decode 本地命中率分别是 67.38% 和 72.55%，命中率本身就会影响首字时间；二是这组数据跑的是原型，当前合入版本没有整套实机复跑。所以首字时间的改善只能部分记在合并头上，也不该和其他缓存层的收益直接相加。[合入记录](https://github.com/vllm-project/vllm-ascend/pull/27136)

## 4. SGLang：递推状态用 BF16 存，递推用 FP32 算

12 月 19 日 23:31 合入。

CUDA 上的 KDA fused decode 现在可以直接读写 BF16 递推状态，递推计算仍拓宽到 FP32。

作者的测试环境是四张 B200、GLM-5.3-Flash、显式指定 Triton 后端、合成负载 1,024 输入／1,024 输出、并发上限 128，输出吞吐从 6,079 提到 6,315 tok/s。这个收益对应的就是这套配置，默认的 SM100 后端和其他 batch 规模要各自测。

融合路径的转折点因卡而异：H100 NVL 上 BF16 路径限制在 640 个 token-head block，H200 保持 2,048。[合入记录](https://github.com/sgl-project/sglang/pull/54885)

## 5. vLLM：前缀匹配粒度在启动时选定，与在线吞吐无关

12 月 19 日 11:23 公开，截稿时尚未合入。

混合模型的各个缓存组可能用不同的块大小。这个提案等缓存组配置确定后，再从合法的子块里挑一个匹配单位。作者在 8×H800、TP8 上跑 GLM-5.3-Flash 的日志里，从候选中选出了 64；外部缓存分块设为 8 时，回退到整块匹配。

这是启动时的一次确定性配置选择，运行时吞吐要另外测。它决定的是匹配粒度，某条分叉历史上是否真的保留了可恢复状态，是另一个问题，这个提案不处理。[提案](https://github.com/vllm-project/vllm/pull/75743)
