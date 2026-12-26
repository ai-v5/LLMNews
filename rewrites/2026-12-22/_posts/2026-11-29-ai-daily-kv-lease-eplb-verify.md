---
layout: post
title: "AI 日报｜DeepSeek 缓存少锁几页，950DT 专家布局直接按快照加载"
date: 2026-11-29T05:36:00+08:00
last_modified_at: "2026-12-22"
summary: "SGLang 收紧 Mooncake 恢复租约，vLLM Ascend 打通静态专家布局加载；AMD 侧的验证时延、确定性和 Gemma 注意力也各自更新了数据。"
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
---

北京时间 11 月 28 日 05:36 至 11 月 29 日 05:36，主分支新增五项值得关注的推理系统公开合入。文中性能数据均来自原 PR 报告。

## 1. SGLang 收紧 Mooncake 恢复租约，用微小的查找开销换回缓存容量

在有限容量的缓存池里，少锁用不到的页，比省下零点几毫秒查找时间更划算。11 月 28 日 23:55 合入的 [SGLang #53586](https://github.com/sgl-project/sglang/pull/53586) 把滑窗 Attention、Mamba 和部分 DeepSeek 状态的查找拆成两步：先不加租约探测候选，敲定恢复点后，再只给实际要读的窗口加租约。间隙里若有对象已被逐出，就回退到全池带租约重查；不支持探测的旧版 Mooncake 保留原路径。需要读取所有页的 KV 池语义不变。

作者用 DeepSeek-V4.1-Flash、TP4/EP4、DSpark 和 RDMA 跑了一组实验：8 GB store 里的缓存 token 相对无限容量基线从 89.7% 升到 99.9%，几乎追平无限容量基线；代价是单 rank 查找 P50 从 1.08 ms 升至 1.35 ms。这套改动在跨 rank 阶段还有一个边界——如果取交集后恢复点更浅，实际读取窗口仍可能落在这轮租约之外。落地时我会按自己的并行拓扑核对租约覆盖，再把单 rank 查找开销放进端到端时延里权衡。

## 2. 950DT 接通静态 EPLB 快照加载，跳过启动后的动态迁移

对同一模型、流量分布相近的服务，先靠动态采样摸清热点，后续部署时直接按快照加载权重，能省掉启动后的专家迁移。11 月 28 日 20:44 合入的 [vLLM Ascend #21260](https://github.com/vllm-project/vllm-ascend/pull/21260) 把已生效的物理槽位到逻辑专家映射导出为快照，并按观测到的峰均负载比择优；11 月 29 日 04:23 合入的 [#22895](https://github.com/vllm-project/vllm-ascend/pull/22895) 在 MRv2 静态模式下先校验快照，再让加载器直接把权重放进目标槽位。

PR 在 8 张 950DT 上跑通了 DeepSeek-V4.1-Flash（EP8、384 个逻辑专家加 16 个冗余专家），接上了 DSpark K=5 和静态目标模型布局。日志打印为 `target_layers=40, draft_layers=0`，验证范围集中在目标模型层；draft 侧专家布局和静态相对动态的长期吞吐对照还需要后续补测。业务流量一变，热点专家跟着迁移，建议同时定好重测热点和刷新快照的周期。

## 3. MI355X 上 GLM-5.3-Flash 验证轮变短，但接受长度也跟着动了

解码速度由“每轮提交多少 token”和“每轮耗时”共同决定。11 月 28 日 17:08 合入的 [SGLang #44416](https://github.com/sgl-project/sglang/pull/44416) 把小批次 MoE 路由合成一次 kernel launch，并缩小 KDA 验证 kernel 的 V tile，让更多计算单元分到工作。

作者在 MI355X TP4、MXFP4、EAGLE 配置下测了并发 1 的 8 个合成请求：每轮中位耗时从 9.98 ms 降到 9.46 ms，中位 TPOT 从 1.98 ms 降到 1.75 ms，同时接受长度从 5.09 升到 5.22。三项指标一起变了，而且每轮耗时是从服务日志反推的，看成整组改动与接受长度变化的合力更准。另外，融合路由只覆盖非 EP/EPLB 的小批次路径，涉及跨卡专家路由的部署需要单独评估。

## 4. ROCm 确定性修复：同一 token 换 batch 邻居不再改变归约顺序

想做好复测对比、前缀复用和 RL logprob 归因，前提是同一个 token 的计算结果不随同批邻居漂移。11 月 29 日 05:25 合入的 [SGLang #49812](https://github.com/sgl-project/sglang/pull/49812) 在确定性模式下，为 GLM 等模型进入 Attention 和 MoE 前的 mHC 混合固定了 split-K 和归约顺序。原路径会随批次 token 数切换，浮点加法顺序一变，同一请求换批邻居就会算出不同数值。

这次落进主分支的是 mHC 前处理组件。PR 附带的 GLM 端到端结果叠加了同系列其他改动，用于放开确定性 DSA 的 [#50078](https://github.com/sgl-project/sglang/pull/50078) 在统计窗口结束时仍未合入。建议等配套补丁收齐后，再验收完整的 GLM 确定性链路和投机解码组合。

## 5. Gemma 4 在两边都有约 68% 的接受率，但只有分段后端跑出了 MTP 提速

接受率差不多，实际验证开销也能差出很远。11 月 28 日 22:08 合入的 [vLLM #62666](https://github.com/vllm-project/vllm/pull/62666) 给需显式启用的 ROCm 分段 Attention 补上了 Gemma 4 的 head dimension 512 支持。

作者在两张 Radeon AI PRO R9700 上跑了一次探索性对照（26B-A4B、8 个并发流）：打开 MTP 后，默认 Triton 每请求吞吐从 10.12 到 10.15 tok/s，几乎原地踏步；分段后端则从 35.67 涨到 41.15 tok/s，收益明显。两条路径的接受率分别是 67.87% 和 67.47%。评价 MTP 收益，必须在同一后端内比开与关，否则很容易把后端本身的速度差算到 MTP 头上。选型时我会先把注意力后端的验证开销测清楚，再去调 drafter。PR 另给出的 26B-A4B 主性能区间 1.60–2.50× 来自一套无 drafter 的负载，看数据时和这次 MTP 对照分开算。

延伸阅读：[MoE 做 RL，为什么命中 KV 还要重算 Prefill？]({{ '/2026/11/29/moe-rl-r3-kv-route-replay/' | relative_url }}) 顺着一条请求看专家路由行在哪生成、为何没随 KV 到 D，以及怎么对齐回训练端。
