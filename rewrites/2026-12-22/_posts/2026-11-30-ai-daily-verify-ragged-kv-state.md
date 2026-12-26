---
layout: post
title: "AI 日报：投机验证省下两笔开销，Hy4-Flash 不再给填充位排序"
date: 2026-11-30T05:35:00+08:00
last_modified_at: "2026-12-22"
summary: "Inkling 2 跳过远端注意力的 bias 计算，ROCm 用阈值搜索替代 top-p 全词表排序；另有 Hy4-Flash 变长选择、GDN 状态提交、KV 异步生命周期与 Kimi 集合通信精度。"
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
---

草稿接受得略少，服务照样能跑得更快。今天其中两项合入分别砍掉了目标模型前向的历史注意力开销，以及前向之后的词表采样开销。这两段成本相互独立，评估时建议拆开计账，别让一个接受长度把收益全盖住。本期覆盖北京时间 11 月 29 日 05:35 至 11 月 30 日 05:35 的 GitHub 合入；文中时间均为合入时间，性能数字取自各 PR 的公开实验。

## 1. 投机验证：旧 KV 照读，旧 bias 跳过；采样省掉全词表排序

- **Hopper 注意力（11 月 29 日 15:52）**：[SGLang #53096](https://github.com/sgl-project/sglang/pull/53096) 把 Inkling 2 Small 的 global verify attention 拆成两条路径。远端键照样参与 QK 和加权求和，但距离 query 足够远时相对位置 bias 本来就是零，整块有效的旧 tile 可以直接跳过 bias gather 和冗余 mask；最近尾段保留原有逻辑，最后合并两段结果。远端快路径依赖按 64 对齐的 query-head 行等条件，任意 64 个 query token 未必吃得到同样的收益。8×H200、16 路×128K 稳态 decode 下，接受长度从 6.68 降到 6.60，中位投机 step 仍从 28.1 ms 压到 25.2/25.3 ms，输出吞吐 +11.5%。换到 64 路×2K，吞吐微降 0.5%。算子层面，长上下文指定形状的注意力组件提速 2.25×。
- **ROCm 采样（11 月 29 日 12:30）**：[SGLang #46808](https://github.com/sgl-project/sglang/pull/46808) 优化了 target logits → 温度 softmax → top-p 重归一化 → rejection sampling 整条链。top-p 改为在非负 FP32 概率的有序位表示上做阈值搜索，保留阈值及以上的项再重归一化；阈值贴着 FP32 舍入边界时，结果会和排序版相差一个 token。在 384 行×154,880 词表的形状上，top-p 从 4.426 ms 降到 0.739 ms，softmax 从 0.261 ms 降到 0.129 ms。放到 MI355X TP4 的 GLM-5.3-Flash 上，另一组 C64 长提示 decode step 从 35.86 ms 降到 31.35 ms，但到了 C32 混合 AgentX 实验，每 GPU 输入+输出吞吐只涨了 1.2%。这组改动只针对 ROCm 采样链路，与上面的 CUDA 注意力优化各自独立。

## 2. Hy4-Flash：图按上界分配，排序只看每行实际长度

11 月 29 日 21:23，[SGLang #52400](https://github.com/sgl-project/sglang/pull/52400) 让 Decode 的 IndexPool logits kernel 额外输出每行实际评分的 group 数，随后做 ragged top-k，把选中的组展开成 token 索引，空位填 −1。Graph 的 logits 缓冲依然按最大长度分配，但每轮省掉了给无效列填 −∞ 再排序的开销；Prefill 维持原样。B300 上单层 16 行选择组件从 30.5 μs 降到 17.6 μs；同 PR 的 B300 TP4 FP8 8K/1K 服务对照在 C16 下，输出吞吐从 1,337.6 升到 1,395.2 tok/s，TPOT 从 10.27 ms 降到 9.77 ms，组件收益直接传到了在线吞吐和延迟。随后的 B200 补测对比的是该 PR 的两个版本，主要改善小行数越界 padding，和上面的 B300 服务对照分开看。

## 3. 本轮草稿清零时，GDN 还得取上轮提交的状态

11 月 29 日 19:54，[vLLM-Ascend #18612](https://github.com/vllm-project/vllm-ascend/pull/18612) 修掉了 MRV2 结构化输出下的一个边界 bug：语法过滤可能把本轮 MTP 草稿全部裁掉，但下一次单 token forward 仍须按上轮接受数选出对应的递归状态，走普通 decode 元数据会拿错状态。代码把运行时的零草稿行与 graph capture 占位行分开处理。单 NPU 的 ragged 复现核对了索引；PR 记录的 325 项相关测试跑在最后一次对齐改动之前。对混合注意力模型来说，验证阶段除了 token 和 KV，还得同步管好线性注意力状态的提交。

## 4. KV 写入要保住源页，读端命中也得等恢复落地

11 月 29 日 17:06，[vLLM-Ascend #23179](https://github.com/vllm-project/vllm-ascend/pull/23179) 合入了异步 SWA 保存的生命周期修复。Core 记录本步的物理块表，调度侧去重并保住要读的源页，直到最终 worker 确认完成。纯设备路径在入队后就能返回，后续写入由覆盖前的 fence 拦住；HiSparse host mirror 路径继续等队列排空，因为设备页引用保护不了 Host 内存。PR 附带了隔离 CPU 和双 worker 确认测试，暂无吞吐与合入版多卡 NPU 数据。

读端也有一个对应的例子：11 月 29 日 15:31 合入的 [SGLang #51255](https://github.com/sgl-project/sglang/pull/51255) 处理 host-only Mamba checkpoint 模式。两个 Decode 请求撞上同一个仍在恢复的前缀时，后到者保持 pending，留到下轮重试，避免提前消耗 L3 span 元数据。PR 报告了 H200 上的 18 项聚焦测试。看 profile 时建议拆出三个时间点：键命中、恢复入队、设备可用。

## 5. Kimi 单机配方：低精通信没必要一路压到 INT4

11 月 29 日 16:33，[vLLM #65958](https://github.com/vllm-project/vllm/pull/65958) 新增了 MI325X 单机 Kimi K3.1 Pro 的 TP8/DCP8 配方。符合条件的 ≥4 MiB Prefill all-reduce 改走 INT6 QuickReduce，小的 Decode 规约继续留在 BF16。同配置 C1 下，32K 和 128K 的 TTFT 均下降 4.6%，没有测出 C1 TPOT 变化。作为对比，INT4 能把 TTFT 多压一截（约 9.5%），14 项 passkey 也全答对，但在 120K 的七个插入深度里，有六个答案 logprob 下滑。做通信量化验收，单看 passkey 这类离散命中率靠不住，得配对检查长上下文答案概率、规模放大后的误差以及完整任务质量。该配方针对单机 TP8/DCP8 场景，跨机 P/D、EP 和投机验证需要单独测。

今天最值得抄走的是这套测法：同一轮运行里同时记下每 step 已提交 token 数、注意力与采样的分段耗时、设备状态提交时间与实际恢复完成时间。先对齐形状比单项，再放进混合负载看请求体验，这样才容易看清单阶段省下的几毫秒到底有没有变成整机吞吐。
