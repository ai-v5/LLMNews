---
layout: post
title: "AI 日报：投机验证省下两笔开销，Hy4-Flash 不再给填充位排序"
date: 2026-11-30T05:35:00+08:00
last_modified_at: "2026-11-30"
summary: "Inkling 2 省掉远端注意力的 bias 工作，ROCm 省掉 top-p 全词表排序；同时关注 Hy4 的变长选择、GDN 状态提交、KV 异步生命周期与 Kimi 集合通信精度。"
section: daily
label: "AI 系统日报"
tags: [推理, SGLang, vLLM, KV Cache, 投机解码]
demo: false
sources:
  - title: "SGLang #53096：Inkling 2 Hopper 验证注意力"
    url: "https://github.com/sgl-project/sglang/pull/53096"
  - title: "SGLang #46808：ROCm 投机验证 top-p 和 softmax"
    url: "https://github.com/sgl-project/sglang/pull/46808"
  - title: "SGLang #52400：Hy4-Flash 变长 IndexPool"
    url: "https://github.com/sgl-project/sglang/pull/52400"
  - title: "vLLM-Ascend #18612：GDN 零草稿状态"
    url: "https://github.com/vllm-project/vllm-ascend/pull/18612"
  - title: "vLLM-Ascend #23179：SWA 保存源页生命周期"
    url: "https://github.com/vllm-project/vllm-ascend/pull/23179"
  - title: "SGLang #51255：Decode 恢复等待"
    url: "https://github.com/sgl-project/sglang/pull/51255"
  - title: "vLLM #65958：Kimi K3.1 Pro MI325X 部署配方"
    url: "https://github.com/vllm-project/vllm/pull/65958"
lang: zh-CN
version_of: /2026/11/30/ai-daily-verify-ragged-kv-state/
permalink: /2026/11/30/ai-daily-verify-ragged-kv-state/v1/
alternate: /en/2026/11/30/ai-daily-verify-ragged-kv-state/v1/
---

**草稿接受得略少，服务仍然可以更快。** 今日两项合入分别压低了目标模型前向的历史注意力开销和前向后的词表采样开销。两段成本不能相加，也不应被一个接受长度掩盖。筛选窗口：北京时间 11 月 29 日 05:35 至 11 月 30 日 05:35；下文以 GitHub 合入时间为准，性能来自各提交者公开实验。

## 1. 投机验证：旧 KV 仍读，旧 bias 不必算；采样也不必全排序

- **Hopper 注意力，11 月 29 日 15:52。** [SGLang #53096](https://github.com/sgl-project/sglang/pull/53096) 把 Inkling 2 Small 的 global verify attention 分成两条路：远端键仍参与 QK 与加权求和，但距 query 足够远时相对位置 bias 本来为零，整块有效的旧 tile 可跳过 bias gather 和冗余 mask；最近尾段仍保留相应逻辑，最后合并两段结果。特殊远端路径受 64 个对齐后的 query-head 行等条件限制，不等于支持任意 64 个 query token 的同样收益。8×H200、16 路×128K 的稳态 decode，接受长度 **6.68→6.60**，中位投机 step **28.1→25.2/25.3 ms**，输出吞吐 **+11.5%**；64 路×2K 反而 **−0.5%**。2.25× 是长上下文指定形状的注意力组件，不是整机。
- **ROCm 采样，11 月 29 日 12:30。** [SGLang #46808](https://github.com/sgl-project/sglang/pull/46808) 优化 target logits → 温度 softmax → top-p 重归一化 → rejection sampling。Top-p 对非负 FP32 概率的有序位表示做阈值搜索，保留阈值及以上的项并重新归一化；阈值临近 FP32 舍入边界时和排序版本可能差一个 token。384 行×154,880 词表，top-p **4.426→0.739 ms**，softmax **0.261→0.129 ms**。MI355X TP4 上 GLM-5.3-Flash 的另一组 C64 长提示 decode step **35.86→31.35 ms**；C32 混合 AgentX 实验的每 GPU **输入+输出**吞吐只增 **1.2%**。这组优化不涉及 CUDA 或前面的 Inkling 注意力。

## 2. Hy4-Flash：图按最大长度分配，排序只看每行实际长度

**11 月 29 日 21:23**，[SGLang #52400](https://github.com/sgl-project/sglang/pull/52400) 让 Decode 的 IndexPool logits kernel 额外输出每行实际评分的 group 数，再做 ragged top-k，把选中的组展开为 token 索引；空位以 −1 表示。即使 graph 的 logits 仍按上界分配，也不用在每轮为所有无效列填 −∞ 再排序。Prefill 不变。B300 单层 16 行选择组件 **30.5→17.6 μs**；同 PR 的 B300 TP4 FP8 8K/1K 服务对照在 C16 为 **1,337.6→1,395.2 输出 tok/s**，TPOT **10.27→9.77 ms**。后来 B200 补测比的是两个 PR 版本，主要改善的是小行数超界 padding，和前述 B300 服务测试分开看。

## 3. 本轮草稿清零，GDN 仍需上轮已经提交的状态

**11 月 29 日 19:54**，[vLLM-Ascend #18612](https://github.com/vllm-project/vllm-ascend/pull/18612) 修复 MRV2 结构化输出场景：语法过滤可能把本轮 MTP 草稿全部裁掉，但下一次单 token forward 仍须用**上轮接受数**选对应的递归状态，不能误走普通 decode 元数据。运行时零草稿行与 graph capture 的占位行分开处理。单 NPU 的 ragged 复现核对了索引；325 项对应测试早于最后一次对齐改动，不能写成合入版整链已测。对混合注意力模型，验证不只处理 token 与 KV，也要提交正确的线性注意力状态。

## 4. KV 写入要保住源页；读端命中也不代表已经恢复

**11 月 29 日 17:06**，[vLLM-Ascend #23179](https://github.com/vllm-project/vllm-ascend/pull/23179) 合入异步 SWA 保存的生命周期修复：Core 记录本步物理块表，调度侧去重并保留要读的源页，直到最终 worker 完成确认。纯设备路径可在入队后返回，后续仍受覆盖前的 fence 限制；HiSparse host mirror 路径继续等待队列排空，因为设备页引用不能保护 Host 内存。PR 报告了隔离 CPU 和双 worker 确认测试，未给出吞吐或合入版多卡 NPU 结果。

对应的读端例子是 **11 月 29 日 15:31** 合入的 [SGLang #51255](https://github.com/sgl-project/sglang/pull/51255)：在 host-only Mamba checkpoint 模式，两个 Decode 请求遇到同一个还在恢复的前缀时，后到者保持 pending 并下轮重试，不提前消耗 L3 span 元数据。PR 报告 H200 上 18 项聚焦测试。看 profile 时应把「键命中」「恢复入队」「设备可用」作为三个时间点。

## 5. Kimi 单机配方：低精通信不必一路降到 INT4

**11 月 29 日 16:33**，[vLLM #65958](https://github.com/vllm-project/vllm/pull/65958) 新增 MI325X 单机 Kimi K3.1 Pro TP8/DCP8 配方。符合条件的 ≥4 MiB Prefill all-reduce 用 INT6 QuickReduce，小 Decode 规约保持 BF16。同配置 C1 的 32K/128K TTFT 都降 **4.6%**，没有观测到 C1 TPOT 变化。INT4 的 TTFT 改善更大（约 9.5%），14 项 passkey 也都答对，但 120K 的七个插入深度里有六个答案 logprob 下降。**离散命中率不适合单独做通信量化验收**：还应配对看长上下文答案概率、规模扩张后的误差和完整任务质量。这个配方并非跨机 P/D、EP 或投机验证结果。

**今天最值得复用的测法：** 同场记录每 step 已提交 token 数、注意力与采样的分段耗时、设备状态提交与实际恢复完成时间。对应指标先在同形状下比较，再测混合负载的请求体验，否则一个阶段节省的毫秒很容易被误读成整个系统的吞吐。
