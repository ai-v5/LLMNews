---
layout: post
title: "AI 日报｜950DT 64K Prefill 提速、MI355X KV 容量拐点、verl 分片同步权重"
date: 2026-11-28T05:34:00+08:00
last_modified_at: "2026-12-22"
summary: "SGLang 合入两条面向不同阶段的上下文并行方案；verl 用分片 NIXL 压短大模型权重同步；昇腾落地两处 decode 提速，并补上 Kimi K3.1 的 DFLASH 适配。"
section: daily
label: "AI 动态"
tags: [昇腾, AMD, SGLang, vLLM, verl, 推理系统, 强化学习]
demo: false
sources:
  - title: "SGLang #51185：GLM-5.3-Flash 交错 Prefill CP"
    url: "https://github.com/sgl-project/sglang/pull/51185"
  - title: "verl #8395：sharded NIXL"
    url: "https://github.com/verl-project/verl/pull/8395"
  - title: "SGLang #53486：MI355X 的 GLM-5.3 DCP4 配方"
    url: "https://github.com/sgl-project/sglang/pull/53486"
  - title: "vLLM Ascend #20345：GDN 元数据复用"
    url: "https://github.com/vllm-project/vllm-ascend/pull/20345"
  - title: "vLLM Ascend #21782：DSA 小批次投影派发"
    url: "https://github.com/vllm-project/vllm-ascend/pull/21782"
  - title: "SGLang #52518：Kimi K3.1 DFLASH 昇腾路径"
    url: "https://github.com/sgl-project/sglang/pull/52518"
---

统计窗口：北京时间 11 月 27 日 05:34 至 11 月 28 日 05:34。节点按各公开仓库合入时间计，性能数字均出自 PR 或文档作者报告。

## 1. 8 张 950DT：GLM-5.3-Flash 的 64K Prefill 吞吐提升 11.44%

把 Prefill 的 query 计算拆到 8 张卡上，同卡数下 64K 输入吞吐抬高了 11.44%。11 月 27 日 19:13，[SGLang #51185](https://github.com/sgl-project/sglang/pull/51185) 合入交错 Prefill Context Parallelism；20:08 [回移到昇腾维护分支](https://github.com/Ascend/sglang/pull/1492)，目前仍停留在源码分支阶段，发布镜像另行跟进。

测试跑在单机 8 张 950DT 上：W8A8 MXFP8、BF16 KV、TP8/EP8，eager prefill、decode graph，开启 MTP。负载为并发 8、128 个请求，每条 65,536 输入、只生成 1 token。PCP 关闭切到 CP8 后，总输入吞吐从 16,337.51 升至 18,207.02 tok/s，平均首 token 延迟从 31.43 s 降到 28.20 s，P99 从 33.40 s 压到 31.59 s。

工程上这组数据给 64K 纯 Prefill 立了个校准点。交错分配分摊的是 query 计算；KPool 的 key 和 gate 仍要跨 rank 收集重排，索引和未池化尾段也继续保留副本。做容量和带宽预算时，得把这部分通信与显存复制单算，显存和通信量不会按 8 线性均摊。涉及 decode、P/D 分离或其他输入长度时，建议各自压测。

## 2. verl 分片 NIXL：235B 权重同步从 21.7 s 压到 6.35 s，小模型收益倒挂

大模型 RL 权重同步慢，瓶颈常常在单 rank 串行扇出。11 月 27 日 11:06，[verl #8395](https://github.com/verl-project/verl/pull/8395) 合入分片 NIXL：每个训练 rank 直接并发发送自己持有的权重切片给目标 rollout rank，去掉单点搬运完整权重流的瓶颈。

在 8 卡 B300 节点组成的 RoCE 环境里，Qwen3-235B-A22B 的 16→16 卡独立同步对比中，NCCL 耗时 21.7 s，原 NIXL 耗时 21.1 s，分片 NIXL 只需 6.35 s。同在 NIXL 上，把发送负载摊给真正持有权重的 rank，耗时就从 21.1 s 降到了 6.35 s。这里的数字是关闭切片校验后第 2–4 次同步的均值；开启合入版校验后的完整系统耗时还需要补测。

模型变小时账就算反了。小规模 GRPO 测试中，30B-A3B 的 `update_weights` 中位数从 9.4 s 降到 7.5 s；到了 0.6B，反而从 3.3 s 涨到 6.1 s，小模型上固定同步开销可能盖过分片收益。规划 RL 资源时，我会把固定同步开销和分片字节量拆开评估，并实测它占训练迭代关键路径的比例。这套基准跑在 vLLM 0.24 上，升级到目前锁定的 0.32 后建议复测确认。

## 3. MI355X：GLM-5.3 的 Decode CP 要等缓存吃紧才划算

DCP4 靠换大 KV 容量赢高并发，低并发时反而背着额外通信成本。11 月 27 日 15:40，[SGLang #53486](https://github.com/sgl-project/sglang/pull/53486) 合入 GLM-5.3（非 Flash）在 8 张 MI355X 上的 FP8 高并发配方。把 Decode KV 切到 DCP4 后，公开对照显示 GPU KV 池从 3.28M 扩到 10.5M token，AgentX 前缀命中率从 93% 升到 96.9%。

[InferenceX 作者的一小时对照](https://github.com/SemiAnalysisAI/InferenceX/pull/5168) 把拐点画得很清楚。C16 下，DCP4 相比旧配方本地复现，总输入加输出吞吐从 8,173 升到 9,369 tok/s/GPU；按 P90 token 间隔换算的用户出字速度从 45.4 提到 59.9 tok/s（约 22.0 ms 降至 16.7 ms），容量红利压过了单步开销。再往上推到 C24，总吞吐冲到 13,304 tok/s/GPU，用户出字速度却回落到 39.7 tok/s。低负载的 C8/C10 档，测试中的 DCP4 反而落后于先前的 DCP1 配方。

背后的取舍很直白：高负载避免驱逐和重算省下的时间，能补上 decode 每步多出的代价；低负载缓存本来宽松，这笔账就倒过来了。这组对照连带改了 HiCache、prefill graph 和调度策略，也用了合成的推测接受设定，反映的是整套配方效果。C16 是当前机器和配置下的拐点，迁到其他集群时建议重找临界并发。[已上线 cookbook](https://docs.sglang.io/cookbook/autoregressive/GLM/GLM-5.3#mi355x-fp8-high-concurrency-deployment-with-dcp4) 里另有一组 DCP4 数据，引用时和这套对照分开看。

## 4. 昇腾 A3：验证轮数不变，GDN 元数据复用让每轮更快

投机解码优化未必都要动接受率，砍掉每轮重复准备照样能直接压低 TPOT。11 月 27 日 22:08，[vLLM Ascend #20345](https://github.com/vllm-project/vllm-ascend/pull/20345) 为 Model Runner V2 合入 GDN 元数据复用：兼容的缓存组共用请求布局，各自仍绑定独立的物理状态索引；开启状态 checkpoint 的组维持独立构建。

在单张 A3 上跑 Qwen3.5-9B BF16（DFlash 7 个草稿、16K 输入 / 256 输出），平均 TPOT 在 C1 从 5.787 ms 降到 3.829 ms，在 C4 从 6.941 ms 降到 4.836 ms。另一次带计数的 C1 测试给出了原因：两边都跑了 34 轮目标模型推理，完整构建次数从 816 次降到 34 次，剩下 782 次变成了组内更新。

十组配对输出逐 token 一致，覆盖了窄范围的功能回归。看那组 24 倍数字时要盯紧对象：它反映的是完整构建次数从 816 压到 34 的比例；元数据耗时本身降了多少，以及换模型、换硬件能拿到多少 TPOT 收益，都要按实际负载单独测。

## 5. 910B：DeepSeek-V4.1-Flash 小矩阵改走普通 matmul，TPOT 降约 4.2%

模型整体标称量化，关键投影层仍可能走未量化路径。11 月 27 日 19:57，[vLLM Ascend #21782](https://github.com/vllm-project/vllm-ascend/pull/21782) 合入 DSA 输出投影分流：同时满足 `wo_a` 未量化、单 rank 仅 1 个本地组、输入至多 128 个 token 行这三个条件时，改走普通二维 matmul。

测试环境为 910B、1017 W4A8、TP8/DP1、C6、关闭 MTP，输入为 46.5K 前缀加 3.5K 随机 token，每组跑两次。平均 TPOT 从约 31.28 ms 降到 29.96 ms，总输出吞吐提高约 3.5%。

评估这类算子 PR 的收益，第一步是确认线上请求有没有命中新派发分支。低 TP 部署若在每 rank 放多个本地组，会绕开这条新分支；上线前先核对实际派发路径和拓扑，确认对上条件后再预期这约 4.2% 的 TPOT 收益。

## 6. Kimi K3.1 DFLASH：四节点跑通 GSM8K，性能数据待补

Kimi K3.1 DFLASH 在昇腾上已经有了可运行的四节点配置，但速度账还算不出来。11 月 27 日 15:32，[SGLang #52518](https://github.com/sgl-project/sglang/pull/52518) 合入相关昇腾适配，包含 draft 侧滑窗 MLA，以及空闲 DP rank 的目标模型验证图处理。

作者报告了四节点 TP64、Kimi K3.1 Pro W4A8 的验证结果：GSM8K 得分 198/200。目前 PR 里还没有吞吐、延迟和同配置关闭 DFLASH 的精度对照。

现阶段拿它当联调基线合适；想评估每秒输出、每轮接受数或能省下多少卡，还得等下一轮基准。建议固定模型与采样参数，在同负载下补齐目标验证步时、接受长度、TPOT 和尾延迟四项指标。

配套解读：[950DT 上的百万 token KV 命中，为什么还是超时？](/LLMNews/2026/11/28/950dt-kv-read-lease/) 把单次读租约、整个恢复时间和客户端首 token 延迟拆开测量。
