---
title: "AI 日报：vLLM 低精 Decode 补上快路径，Ai2 开放 MolmoWeb 2"
date: 2026-12-03T05:39:00+08:00
summary: "vLLM 避免低精权重每步整份解包，Ai2 把视觉浏览器 Agent 放到真实网站上练，另看投机验证的分布正确性、MI355X 优化与 verl 配置迁移。"
section: daily
label: "AI 系统日报"
tags: [vLLM, Humming, Ai2, MolmoWeb, SGLang, verl]
demo: false
sources:
  - title: "vLLM #69020：批次不变的低精权重走 Humming"
    url: "https://github.com/vllm-project/vllm/pull/69020"
  - title: "Ai2 发布 MolmoWeb 2：把视觉浏览器 Agent 放到真实网站上练"
    url: "https://allenai.org/blog/molmoweb2"
  - title: "vLLM 修投机解码的一处概率偏差：小草稿词表不能截掉大词表"
    url: "https://github.com/vllm-project/vllm/pull/61152"
  - title: "SGLang 在 MI355X 上把共享页表的验证行一起算"
    url: "https://github.com/sgl-project/sglang/pull/51127"
  - title: "verl 清理旧的模型补丁，切换 Transformers v5 时要查配置"
    url: "https://github.com/verl-project/verl/pull/8968"
  - title: "Ai2 MolmoWeb 2 技术报告"
    url: "https://allenai.org/papers/molmoweb2"
layout: post
lang: zh-CN
version_of: /2026/12/03/ai-daily-humming-molmoweb-spec-verify/
permalink: /2026/12/03/ai-daily-humming-molmoweb-spec-verify/v1/
alternate: /en/2026/12/03/ai-daily-humming-molmoweb-spec-verify/v1/
---

**资料截止：北京时间 2026 年 12 月 3 日 05:39。** 代码合入时间统一换算为北京时间；Ai2 按官方发布日期。

## 1. vLLM #69020：批次不变的低精权重走 Humming

**发生了什么。** 北京时间 12 月 3 日 05:11，vLLM 合入 #69020。开启批次不变模式时，受支持的 WNA16 线性层现在可用 Humming 直接从打包权重做矩阵计算，避免每次前向先把整份低精权重展开。作者用一张 H100 跑 Qwen3-8B W4A16，随机输入，关闭前缀缓存：并发 1、2 输入／512 输出时，输出吞吐 43.33→145.35 tok/s（3.35×）；并发 32 的混合负载 1,329.82→3,241.41 tok/s；以 Prefill 为主的用例总 token 吞吐提高约 13%。每个数字只有一次运行。

**为什么重要。** 低并发 Decode 重复读权重，解包整份权重的开销尤其明显。作者验证了所测路径的批次不变性与 GSM8K 一致得分；不开该模式时两版都选 Machete，不应期待 3.35×，其他量化路径也不能直接套用。 [原始资料](https://github.com/vllm-project/vllm/pull/69020)

## 2. Ai2 发布 MolmoWeb 2：把视觉浏览器 Agent 放到真实网站上练

**发生了什么。** Ai2 于 12 月 2 日公开 MolmoWeb 2 的权重、训练数据和代码。作者报告：在真实网站上进行异步 RL 后，27B 模型的 Online-Mind2Web 任务成功率从 64.8% 升至 75.3%；长流程 Odysseys 的完全完成率从 37.8% 到 46.0%。论文中约 3× 的数字是单训练步相对其较慢的设置所获的加速，归于异步训练与单次调用的裁判设计，不是 Agent 回答速度。

**为什么重要。** 网站加载、工具等待和裁判延迟都会进入 RL 的步时。模型进步应按同一裁判、浏览器设置和任务时点比较；真实网站会变，不能拿跨时间的榜单直接算能力增益。 [原始资料](https://allenai.org/blog/molmoweb2) · [技术报告](https://allenai.org/papers/molmoweb2)

## 3. vLLM 修投机解码的一处概率偏差：小草稿词表不能截掉大词表

**发生了什么。** 北京时间 12 月 3 日 02:28，vLLM 合入 #61152，修正 V2 概率草稿的拒绝采样。旧路径用草稿词表宽度限制目标分布，导致只在目标模型词表中的 token 永远抽不到。现在目标按自己的全词表参与验证和重采样，草稿未包含的 token 只在草稿分布里按零概率处理，无须给草稿张量实体补齐。

**为什么重要。** 检查验收长度和吞吐不一定看得出分布错了。作者受控 EAGLE 实验中，目标独有 token 的预设概率为 0.20；修复前观测为 0，修复后约为 0.2009。这是构造的分布验证，不是实用模型的质量提升测量。 [原始资料](https://github.com/vllm-project/vllm/pull/61152)

## 4. SGLang 在 MI355X 上把共享页表的验证行一起算

**发生了什么。** 北京时间 12 月 2 日 19:31，SGLang 合入 #51127。在 GLM-5.3-Flash 的 MTP 验证中，同一请求的六个候选位置共享索引缓存页表。新路径把这些查询行一起交给 AITER，同时更新适用的 Top-k 路径、融合一部分 RMSNorm 和 FP8 量化。作者在 MI355X TP4、AgentX 并发 32 报 P90 交互速率提升 6.9%、每卡吞吐提升 3.1%；该对照固定了验收长度。

**为什么重要。** 这组三处变更合起来减少的是每轮验证的成本，不是草稿更容易被接受；结果也不能单独归给任一个子优化。页表或行不满足条件时仍退回逐行执行，不能把这个倍率套到所有模型。 [原始资料](https://github.com/sgl-project/sglang/pull/51127)

## 5. verl 清理旧的模型补丁，切换 Transformers v5 时要查配置

**发生了什么。** 北京时间 12 月 2 日 21:28，verl 合入 #8968，改用 Transformers v5 原生能力替代多处旧 forward 补丁，并让 Hugging Face 与 VeOmni 共享考虑 FSDP2 分片生命周期的融合输出头逻辑。旧的 `torch` 融合后端、TiledMLP 与 PrefixGrouper 配置被移除；Hugging Face 融合 forward 改为绑定到模型实例，避免影响同进程里其他实例。

**为什么重要。** 在同进程跑 actor 和 reference 时，实例边界以及输出头的反分片／再分片时点直接影响正确性。升级前先查旧配置，并在自己的训练并行下复测 log-prob、显存和梯度一致性。PR 的测试不能证明端到端提速，也没有给出昇腾回归结论。 [原始资料](https://github.com/verl-project/verl/pull/8968)
