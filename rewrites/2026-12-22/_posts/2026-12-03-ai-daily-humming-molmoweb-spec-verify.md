---
title: "AI 日报：vLLM 批次不变低精 Decode 提速，Ai2 开放 MolmoWeb 2"
date: 2026-12-03T05:39:00+08:00
summary: "vLLM 省去低精权重每步整份解包，Ai2 在真实网站上训练视觉浏览器 Agent，另有投机采样纠偏、MI355X 验证融合与 verl 迁移 Transformers v5。"
last_modified_at: "2026-12-22"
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
---

文中 PR 合入时间均为北京时间，Ai2 条目按官方发布日期计。

## 1. vLLM #69020：批次不变的低精权重走 Humming

开启批次不变模式后，vLLM 现在可用 Humming 直接基于打包的 WNA16 权重做矩阵计算，省掉每次前向整份解包的开销。改动于 12 月 3 日 05:11 合入（[vLLM #69020](https://github.com/vllm-project/vllm/pull/69020)）。

作者在单张 H100 上跑 Qwen3-8B W4A16（随机输入、关闭前缀缓存，单次运行），结果如下：

- 并发 1、2 输入 / 512 输出：输出吞吐从 43.33 升至 145.35 tok/s（3.35×）
- 并发 32 混合负载：输出吞吐从 1,329.82 升至 3,241.41 tok/s
- Prefill 为主的用例：总 token 吞吐提高约 13%

低并发 Decode 会反复读取权重，整份解包尤其吃时间，并发 1 的涨幅也因此最高。到了以 Prefill 为主的场景，收益回落到约 13%。作者验证了所测路径的批次不变性，GSM8K 得分一致。这项快路径只覆盖开启批次不变模式且受支持的 WNA16 线性层。关闭该模式时，新旧版本都会选中 Machete。

## 2. Ai2 开放 MolmoWeb 2：把视觉浏览器 Agent 放到真实网站上练

12 月 2 日，Ai2 公开了 MolmoWeb 2 的权重、训练数据和代码（[官方博客](https://allenai.org/blog/molmoweb2) · [技术报告](https://allenai.org/papers/molmoweb2)）。27B 模型在真实网站上做异步 RL 后，Online-Mind2Web 任务成功率从 64.8% 升至 75.3%，长流程 Odysseys 的完全完成率从 37.8% 升至 46.0%。

论文里的约 3× 加速算在 RL 单训练步上（相对其较慢的设置），来自异步训练和单次调用的裁判设计，加快的是训练迭代速度。真实网站 RL 中，页面加载、工具等待和裁判延迟都会直接计入步时，这也是该设计的切入点。后续对比同类模型的进度时，建议固定同一裁判、浏览器设置和任务时点，以免线上页面随时间变化干扰判断。

## 3. vLLM 修投机解码概率偏差：小草稿词表不能截掉大词表

12 月 3 日 02:28，vLLM 合入 #61152，修了 V2 概率草稿拒绝采样里的一处分布错误（[vLLM #61152](https://github.com/vllm-project/vllm/pull/61152)）。旧路径拿草稿词表宽度限制目标分布，导致只在目标模型词表里的 token 永远抽不到。修复后，目标模型按全词表参与验证和重采样。草稿未包含的 token 只在草稿分布里按零概率处理，省去了给草稿张量实体补齐。

只盯验收长度和吞吐，很容易漏掉这类采样分布错误。作者用受控 EAGLE 实验做了一次构造分布验证：目标独有 token 的预设概率为 0.20，修复前观测为 0，修复后回到约 0.2009。

## 4. SGLang 在 MI355X 上把共享页表的验证行一起算

12 月 2 日 19:31，SGLang 合入 #51127，优化 GLM-5.3-Flash 的 MTP 验证路径（[SGLang #51127](https://github.com/sgl-project/sglang/pull/51127)）。同一请求的 6 个候选位置共享索引缓存页表，新路径把这些查询行一起交给 AITER 计算，同时更新适用的 Top-k 路径，并融合了一部分 RMSNorm 和 FP8 量化。

在 MI355X TP4、AgentX 并发 32 且固定验收长度的对照下，P90 交互速率提升 6.9%，每卡吞吐提升 3.1%。测试固定了验收长度，收益来自三处改动叠加后每轮验证成本的下降。这组数字反映的是 MI355X 上满足合并条件的整体效果；页表或行不满足条件时，仍退回逐行执行。

## 5. verl 清理旧模型补丁，切换 Transformers v5 时先查配置

12 月 2 日 21:28，verl 合入 #8968，改用 Transformers v5 原生能力替换多处旧 forward 补丁，并让 Hugging Face 与 VeOmni 共享考虑 FSDP2 分片生命周期的融合输出头逻辑（[verl #8968](https://github.com/verl-project/verl/pull/8968)）。旧的 `torch` 融合后端、`TiledMLP` 和 `PrefixGrouper` 配置被移除；Hugging Face 的融合 forward 改为绑定到模型实例，隔离同进程里的其他实例。

同进程跑 actor 和 reference 时，实例边界以及输出头的反分片／再分片时点直接影响正确性。建议升级前先清查旧配置，并在自家训练并行下复测 log-prob、显存和梯度一致性。端到端提速和昇腾回归不在 PR 已有测试结论内，升级时需在自家环境补跑验证。
