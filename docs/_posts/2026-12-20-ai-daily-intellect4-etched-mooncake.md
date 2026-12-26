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
editorial_version: v2
last_modified_at: '2026-12-26'
---

能跨轮工作的 Agent 已经把执行环境纳入后训练，陌生芯片的调优也出现具体工程数据。资料截止北京时间 12 月 20 日 05:29，主要覆盖此前 24 小时；GitHub 时间统一为北京时间，模型公告沿用来源日期。

## 1. INTELLECT-4 在后训练阶段就接入持久 Python

Prime Intellect 官方公告标注 12 月 18 日，12 月 19 日权重与报告可核验：284B 总参、13B 激活、1M 上下文，由 DeepSeek-V4-Flash-Base 后训练而来，[权重](https://huggingface.co/PrimeIntellect/INTELLECT-4)采用 MIT。训练中的 Prime Agent 能跨轮保存 Python 变量、从代码调用工具、向子任务委派。报告列出 136B SFT token，异步 RL 为 1,130 步、456 张 B200、9.5 天。**超过 1M 继续工作**靠环境存储、压缩和重新读取，模型一次前向可见内容仍有限。生产上统一工具和预算，比较验收任务完成率及相应推理、沙盒成本。[报告](https://www.primeintellect.ai/papers/intellect-4.pdf)

## 2. OpenAI × Etched：97% 只衡量单算子 roofline

OpenAI 文章标注 12 月 18 日，称提供架构及编程模型文档后，模型用 28 小时完成 Kimi K3 Gated MLA kernel 编写、调优，达到估计 roofline 的 97%，余弦相似度高于 0.999。另一个起点已经过人类、AI 优化的案例，Kimi K3 2.8T 的每芯片 Prefill 吞吐增 14.2%。前者限算子，整模型 MFU 仍未知，后者也有待并发服务验证。墙钟时间缺少芯片试验用时数据。新芯片验收应看形状覆盖、参考误差、P95，失败试验和人工投入分开记。[原始报告](https://openai.com/index/faster-inference-with-etched/)

## 3. Mooncake 合并层间 GET 请求，KV 读取量另算

12 月 19 日 22:38 合入的 vLLM-Ascend 改动允许预取窗口内合并相邻层读取，提前准备首层传输。早期两层合并原型在 32 张 A5、GLM-5.3、并发 16、约 128K 输入下，两段 Prefill 每 rank 采样 GET 数为 42→23、37→20，平均首字 6.305→6.109 秒。Decode 本地命中率也从 67.38% 到 72.55%，且合入组合仍待整套实机复跑，首字变化须分离这些因素，不能与其它缓存层收益直接相加。[合入记录](https://github.com/vllm-project/vllm-ascend/pull/27136)

## 4. SGLang 的 BF16 KDA 状态仍用 FP32 计算

12 月 19 日 23:31 合入，CUDA KDA fused decode 支持 BF16 递推状态读写，运算仍拓宽至 FP32。作者用四张 B200、GLM-5.3-Flash、显式 Triton 后端、合成 1,024 入／1,024 出、并发上限 128，报告 6,079→6,315 output tok/s。H100 NVL、H200 融合转折点不同，BF16 分别限 640、2,048 个 token-head block。默认 SM100 后端、其他 batch 的端到端收益仍需单独测。[合入记录](https://github.com/sgl-project/sglang/pull/54885)

## 5. vLLM 按缓存组配置确定前缀匹配粒度

12 月 19 日 11:23 公开，截稿仍未合入。混合模型缓存组块大小可能不同，提案等组配置完成后选合法子块作为匹配单位。作者 8×H800、TP8 上的 GLM-5.3-Flash 日志选出 64，外部缓存分块设 8 又回到整块匹配。配置决策是确定性的，在线吞吐、任一分叉历史的可恢复状态需另外验证。[提案](https://github.com/vllm-project/vllm/pull/75743)
