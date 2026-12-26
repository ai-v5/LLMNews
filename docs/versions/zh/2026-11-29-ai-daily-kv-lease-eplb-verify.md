---
layout: post
title: "AI 日报｜DeepSeek 缓存少锁几页，950DT 专家布局改为直接加载"
date: 2026-11-29T05:36:00+08:00
last_modified_at: "2026-11-29"
summary: "SGLang 收紧 Mooncake 恢复租约，vLLM Ascend 接通静态专家布局；AMD 路径的验证时延、确定性和 Gemma 注意力，也有各自的新数据。"
section: daily
label: "AI 日报"
tags: [SGLang, vLLM, DeepSeek, GLM, AMD, 昇腾, KV Cache]
demo: false
sources:
  - title: "SGLang #53586：Mooncake 恢复窗口租约"
    url: "https://github.com/sgl-project/sglang/pull/53586"
  - title: "vLLM Ascend #21260：导出已提交的专家部署"
    url: "https://github.com/vllm-project/vllm-ascend/pull/21260"
  - title: "vLLM Ascend #22895：加载时应用静态专家布局"
    url: "https://github.com/vllm-project/vllm-ascend/pull/22895"
  - title: "SGLang #44416：GLM 小批次路由融合与 KDA 验证"
    url: "https://github.com/sgl-project/sglang/pull/44416"
  - title: "SGLang #49812：ROCm 确定性 mHC 前处理"
    url: "https://github.com/sgl-project/sglang/pull/49812"
  - title: "vLLM #62666：Gemma 4 ROCm 分段 Attention"
    url: "https://github.com/vllm-project/vllm/pull/62666"
lang: zh-CN
version_of: /2026/11/29/ai-daily-kv-lease-eplb-verify/
permalink: /2026/11/29/ai-daily-kv-lease-eplb-verify/v1/
alternate: /en/2026/11/29/ai-daily-kv-lease-eplb-verify/v1/
---

**资料窗口：北京时间 11 月 28 日 05:36 至 11 月 29 日 05:36。** 本期关注推理系统的五项公开合入。文中的性能数字来自原 PR 的报告，不是独立复测；合入主分支也不等于已进入稳定版本。

## 1. SGLang 减少 Mooncake 恢复时租约占住的对象

**11 月 28 日 23:55 合入。** [SGLang #53586](https://github.com/sgl-project/sglang/pull/53586) 把滑窗 Attention、Mamba 和部分 DeepSeek 状态的查找拆成两步：先不加租约地探测候选，确定恢复点后，只给实际需要读取的窗口加租约。如果这段间隙有对象已被逐出，就回退到全池带租约重查；不支持探测的旧版 Mooncake 也走原路径。需要读取所有页的 KV 池不改这条语义。

**为什么值得看：** 在作者的 DeepSeek-V4.1-Flash TP4/EP4、DSpark、RDMA 实验里，8 GB store 的缓存 token 相对于无限容量对照从 89.7% 到 99.9%，但单 rank 查找 P50 由 1.08 升至 1.35 ms。取舍是多一点查找工作，少把不再需要的对象锁在有限容量里。跨 rank 取交集后若恢复点更浅，实际读取的窗口仍可能没拿到租约；不能据此推断所有并行配置的恢复都受租约保护，也不能直接换算成端到端时延收益。

## 2. 950DT：动态 EPLB 的布局现在可以导出，下次直接照布局加载

**11 月 28 日 20:44 和 11 月 29 日 04:23 分别合入。** [vLLM Ascend #21260](https://github.com/vllm-project/vllm-ascend/pull/21260) 将已生效的物理槽位到逻辑专家映射导出为快照，按观测到的峰均负载比择优。[#22895](https://github.com/vllm-project/vllm-ascend/pull/22895) 在 MRv2 的静态模式下先校验快照，再让加载器把权重直接放进对应槽位，跳过加载后的动态迁移。

**为什么值得看：** 同一模型、相近流量可先用动态采样找布局，再用静态方式部署，少付启动迁移的代价。PR 报告在 8 张 950DT 上用 DeepSeek-V4.1-Flash、EP8、384 个逻辑专家加 16 个冗余专家，接上了 DSpark K=5 与静态目标模型布局。日志是 `target_layers=40, draft_layers=0`；不能把它当成 draft 专家布局实测，更没有给出静态相对动态的长期吞吐对照。业务流量变化后，还要重测热点与重新生成快照的频率。

## 3. MI355X 上，GLM-5.3-Flash 的验证轮缩短，但接受量也变了

**11 月 28 日 17:08 合入。** [SGLang #44416](https://github.com/sgl-project/sglang/pull/44416) 将小批次 MoE 路由合成一次 kernel launch，并缩小 KDA 验证 kernel 的 V tile，让更多计算单元分到工作。作者用 MI355X TP4、MXFP4、EAGLE 配置，在并发 1 的八个合成请求中报告：每轮中位耗时 9.98 → 9.46 ms，中位 TPOT 1.98 → 1.75 ms，接受长度 5.09 → 5.22。

**为什么值得看：** 输出速度取决于每轮提交多少 token，以及每轮花多久。两者在该对照里都变了；每轮耗时还由服务日志推算，不能把 TPOT 的变化全部归给某个算子。融合路由路径不覆盖 EP/EPLB，这个数字不能外推到跨卡专家路由。

## 4. ROCm 确定性：同一个 token 的归约顺序不再随同批请求变动

**11 月 29 日 05:25 合入。** [SGLang #49812](https://github.com/sgl-project/sglang/pull/49812) 在确定性模式下，给 GLM 等模型进入 Attention 和 MoE 前的 mHC 混合固定了 split-K 和归约顺序。原路径会因批次 token 数量切换，浮点加法顺序不同，同一请求跟不同邻居合批时就可能出现数值差异。

**为什么值得看：** 这是复测、前缀复用和 RL logprob 归因的基础。合入的是 mHC 组件；PR 的 GLM 端到端结果还应用了同系列其他改动，而且用于放开确定性 DSA 的 [#50078](https://github.com/sgl-project/sglang/pull/50078) 在截止时未合入。不要把组件通过等同于默认主分支已经覆盖整个 GLM 确定性链路，更不能外推到开启投机解码的组合。

## 5. 同样约 68% 的接受率，Gemma 4 换后端后才显出 MTP 收益

**11 月 28 日 22:08 合入。** [vLLM #62666](https://github.com/vllm-project/vllm/pull/62666) 为显式启用的 ROCm 分段 Attention 加了 Gemma 4 的 head dimension 512 支持。PR 在两张 Radeon AI PRO R9700 上做了单次探索性对照：26B-A4B、8 个并发流，开 MTP 后，默认 Triton 每请求输出从 10.12 到 10.15 tok/s，分段后端从 35.67 到 41.15 tok/s；两条路径开 MTP 后的接受率分别为 67.87% 和 67.47%。

**为什么值得看：** 应比较同一后端开启和关闭 MTP，而不是把两个后端的速度差算作 MTP 增益。接受率相近并不意味着验证成本相近。PR 给出的 26B-A4B 主性能区间 1.60–2.50× 来自另一套没有 drafter 的工作负载，与这次单次 MTP 对照不能混用。

**延伸阅读：** [MoE 做 RL，为什么命中 KV 还要重算 Prefill？]({{ '/2026/11/29/moe-rl-r3-kv-route-replay/' | relative_url }}) 跟着一条请求看专家路由行在哪生成、为何没随 KV 到 D、怎样对齐回训练端。
