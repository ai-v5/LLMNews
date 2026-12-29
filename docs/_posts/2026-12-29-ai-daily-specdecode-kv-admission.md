---
title: "AI 日报｜推测解码、KV 准入与多租户缓存的工程细节"
date: 2026-12-29T05:35:00+08:00
summary: "vLLM 与 SGLang 的最新公开改动，集中暴露推测解码校准、H20 集群限制、PD KV 准入和租户缓存隔离。"
section: daily
label: "AI 动态"
tags: [推理, 推测解码, KV缓存, 多模态, vLLM, SGLang]
demo: false
editorial_version: v2
sources:
  - title: "vLLM Muse streaming parser"
    url: "https://github.com/vllm-project/vllm/pull/78333"
  - title: "vLLM adaptive verification profiling"
    url: "https://github.com/vllm-project/vllm/pull/78332"
  - title: "vLLM DFlash-2 Tree-16"
    url: "https://github.com/vllm-project/vllm/pull/78331"
  - title: "vLLM grammar cache salt"
    url: "https://github.com/vllm-project/vllm/pull/78329"
  - title: "vLLM GLM-5.3-Flash on H20"
    url: "https://github.com/vllm-project/vllm/pull/78328"
  - title: "SGLang PD KV admission"
    url: "https://github.com/sgl-project/sglang/issues/62240"
  - title: "SGLang inline MP4 input"
    url: "https://github.com/sgl-project/sglang/issues/62420"
---

推理系统这 24 小时的主线很清楚：平均吞吐之外，真正决定可用性的往往是边界条件。资料截点为北京时间 12 月 29 日 05:35，数字来自公开 PR 和 issue，未做硬件复跑。

## 1. Muse 工具调用把首个 delta 提前

vLLM PR #78333 让 Python 版 Muse / Muse Glimmer 不必等完整 invoke 块结束才交付工具调用。工具名先发，字符串参数按 escaped JSON 片段流出，非字符串参数在闭合后解码；截断参数、重复键、字符串内 ATEM 标记和跨 delta 的 close tag 都有专门处理。

测试覆盖 9 个 turn 的切分、逐字符扫描、频道隔离，以及 17,945 字符报告产生的 3,719 个 delta。非流式结果不变，改善的是交互路径，不是模型算力。

工程上，首个工具增量更早到达，意味着客户端可以更早开始准备下一步动作；它并没有减少模型生成的工作量，也不应被当成吞吐提升。
来源：[vLLM Muse streaming parser](https://github.com/vllm-project/vllm/pull/78333)。

## 2. Adaptive verification 先把测量做对

PR #78332 修补了 speculative decoding 启动探测中的几类状态污染：KV block 别名、seq_lens 被重置为 1、MoE dummy token 被当作 padding、Mamba/GDN 状态槽残留，以及全局中位数 KV slope 误扣。

Qwen3.6-35B-A3B 的公开异常是 verify_curve 在 N=1..256 只由 2.44 ms 走到 3.54 ms，却在 256→384 形成 3.2× 假悬崖。PR 仍 open，数字说明的是测量风险，不是新的线上加速结果。

这类修补的价值在于把探测曲线变成可信的测量对象。只有先排除缓存别名和状态残留，后续的接受率或延迟比较才有意义。
来源：[vLLM adaptive verification profiling](https://github.com/vllm-project/vllm/pull/78332)。

## 3. DFlash-2 用 Tree-16 扩大候选覆盖

vLLM 新增可选 dflash2_selector=tree：beta0=0.5、beta_deep=0.5、tau=1.5 做概率校准，FP32 点积负责排序，Triton kernel 无 host sync 选择 16 节点树，目标模型一次验证整棵树。

默认仍是线性链，树模式需要显式打开。PR 没有给出接受率或 TPOT，所以它是验证路径更新，不是已量化的端到端收益。

树形候选的实际收益取决于候选质量、验证成本和调度开销。当前公开材料只说明实现路径，不能据此推导服务端加速比例。
来源：[vLLM DFlash-2 Tree-16](https://github.com/vllm-project/vllm/pull/78331)。

## 4. Tenant boundaries move into the grammar cache key

PR #78329 用 cache_salt 隔离编译后的 structured-output grammar。租户 B 不会因为复用了租户 A 的 schema 而得到编译命中，也看不到由 TTFT 差异暴露的使用痕迹。xgrammar 的各 salt 共用 VLLM_XGRAMMAR_CACHE_MB 上限并按 LRU 淘汰，outlines 只把 salt 的 SHA-256 放入磁盘 key，默认隔离打开。

作者测得 25-field JSON schema 在 Python 3.12、gpt2 tokenizer 下，miss 约 8 ms，hit 约 0.01–0.04 ms。代价是每个 salt 都要各编译一次。

这是一项隔离与性能之间的取舍：缓存命中少了，但租户之间不会因为共享编译结果而互相影响。多租户服务应把编译次数和缓存占用一起纳入容量规划。
来源：[vLLM grammar cache salt](https://github.com/vllm-project/vllm/pull/78329)。

## 5. H20 的 78 个 SM 不够跑现有 cluster stage

PR #78328 发现 H20 在 v0.36.0 的 TP8+MTP、小于等于 64 token CUDA graph 上触发 error 912；更大的图使用 stock kernel 后能 capture。公开原因包括 8-CTA 的 fused all-reduce + mHC 与 16-CTA 的 dsa_indexer cluster。

方案是：SM90 且少于 114 SM 时，把 boundary、dsa_indexer 退回 stock；H100 PCIe 的 114 SM 和 H100/H200 SXM 的 132 SM 保持专用阶段。CPU 单测为 2 passed，但 8×H20 服务没有重跑，PR 还是 draft。

这里暴露的是硬件资源约束与内核假设之间的错位。回退到通用内核可以保住可运行性，但是否牺牲延迟和吞吐，仍需服务级复测。
来源：[vLLM GLM-5.3-Flash on H20](https://github.com/vllm-project/vllm/pull/78328)。

## 6. PD KV 池的一个边界值能拖住整条队列

SGLang issue #62240 在 8,192-token Decode pool 上复现了这个问题：7,600-token prompt 可在 1.4 s 完成，10 个短请求在 0.3 s 内返回；7,800-token prompt 进入后 300 s 超时，短请求被拖住 298 s。带修复的版本分别为 1.1 s、0.3 s。20,000-token 输入在 allow-auto-truncate 下会被裁到 8,186 tokens，修复后 2.4 s，短请求 0.6 s 内完成。

公开根因是 admission 同时预留 prompt 和完整 512-token reserve，而 intake 已按 max_new_tokens 调整过输出空间。建议把 reserve 限制到 min(reserve, max_new_tokens - len(output_ids))；目前这是 issue 中的修复方案，不是主线已合入事实。

这个案例提醒我们，准入逻辑本身就是性能关键路径。一个看似保守的预留策略，可能把单请求边界问题放大成全局队首阻塞。
来源：[SGLang PD KV admission](https://github.com/sgl-project/sglang/issues/62240)。

## 7. inline MP4 还在需求阶段

SGLang #62420 提议把 inline MP4 统一接入 Chat Completions、Messages 和 Responses。它是 12 月 28 日新开的 feature issue，尚无实现、性能或兼容性数据。

接口统一不等于后端已经支持。真正上线前还要确认编码格式、流式语义、显存生命周期以及不同请求入口之间的行为是否一致。
来源：[SGLang inline MP4 input](https://github.com/sgl-project/sglang/issues/62420)。

从工程视角看，今天的共同主题不是再堆一个峰值数字，而是让测量、隔离和准入在边界上仍然可解释。
本篇同时保留 v1 与 v2 两个版本，方便读者逐项核对来源、数字和判断。

## 一句话判断

部署验收要把 token pool 临界值、P99、探测曲线、缓存租户隔离、SM/CTA 约束和失败恢复一起测。只看平均 tok/s，会把这些真正能让服务卡死的条件藏掉。
