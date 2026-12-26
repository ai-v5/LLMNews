---
title: "AI 日报｜MLPerf 新增 397B GRPO，Rubin HPC 亮相，昇腾推理补齐 MoE 与 KV 路径"
date: 2026-11-17T05:37:00+08:00
summary: "MLPerf 开始覆盖大模型工具调用后训练；Rubin HPC 押注科学仿真；开源推理更新围绕量化正确性、KV 搬运与显存容量展开。"
last_modified_at: "2026-12-22"
section: daily
label: "AI 动态"
tags: [MLPerf, Rubin, MoE, vLLM, 昇腾]
demo: false
sources:
  - title: "MLCommons：MLPerf Training v6.1"
    url: "https://mlcommons.org/2026/11/mlperf-training-v6-1-results/"
  - title: "NVIDIA：Rubin HPC"
    url: "https://blogs.nvidia.com/blog/rubin-hpc/"
  - title: "OpenAI：Science at the Frontier"
    url: "https://openai.com/index/science-at-the-frontier/"
  - title: "SGLang：昇腾 MoE 路线图"
    url: "https://github.com/sgl-project/sglang/issues/50795"
  - title: "SGLang：整数 W4A8 MoE 补偿修复"
    url: "https://github.com/sgl-project/sglang/pull/40880"
  - title: "vLLM：Mooncake 数组提交接口"
    url: "https://github.com/vllm-project/vllm/pull/67656"
  - title: "vLLM-Ascend：P/D 双边 DCP"
    url: "https://github.com/vllm-project/vllm-ascend/pull/21622"
  - title: "vLLM-Ascend：Qwen PLE 权重卸载"
    url: "https://github.com/vllm-project/vllm-ascend/pull/21751"
---

今天的三条主线很清楚：MLPerf 把后训练拉进正式基准；NVIDIA 公布远期科学计算芯片 Rubin HPC；SGLang、vLLM 和 vLLM-Ascend 集中在修量化、减 CPU 搬运开销和腾显存。官方发布沿用原站日期，PR 时间均为北京时间。

## 1. MLPerf Training v6.1 纳入 397B 模型的 GRPO 后训练

MLPerf 开始考后训练了，光靠预训练 MFU 以后估不准效率。11 月 16 日，MLCommons 发布 Training v6.1，新增两项任务：使用 Yambda 数据的注意力式推荐模型 DLRMv4-HSTU，以及 Qwen3.5-397B 的 GRPO 后训练，涉及工具调用等软件工程能力。本轮共收到 153 个系统提交、250 项测试结果，NVIDIA Rubin 和 Google TPUv7（Ironwood）首次进榜。[MLCommons 公告](https://mlcommons.org/2026/11/mlperf-training-v6-1-results/) · [结果表](https://results.mlcommons.org/training)

GRPO 把生成、训练更新和任务评估全部拉进了同一条性能链路，跟纯预训练的瓶颈分布完全不同。读榜时，我会先对齐任务、达标条件、加速器数量和系统可用性类别，再去比各家的完成时间。

## 2. NVIDIA 公布面向科学计算的 Rubin HPC

Rubin HPC 瞄准仿真、工程和分析，走的是远期专用路线，预计 2028 年才可用，和眼下能采购的通用训练 SKU 是两条线。11 月 16 日，NVIDIA 在 SC26 公布了它的主要参数：单 GPU 超过 5 万个 CUDA 核心、面向稀疏数据搬运的加速能力，以及第七代 NVLink。[NVIDIA 原文](https://blogs.nvidia.com/blog/rubin-hpc/)

当科学 Agent 持续调用仿真求解器时，瓶颈可能落在稀疏访存、数据搬运和跨 GPU 同步上，未必卡在模型生成 token。CUDA 核心数和 LLM 训练速度是两套账；现阶段评估，建议直接盯目标求解器跑出的实测。

## 3. OpenAI 公开科研人员使用 ChatGPT 的试点研究

这份研究最实用的价值，是帮我们圈出 AI 在科研流程里已经跑通的真实环节。11 月 16 日，OpenAI 发布对 1,819 位试点科研人员、超过 58 万条科学类消息的分析，另有 251 人参与问卷。受访者自估，没有 AI 时完成同质工作需要约 1.9 倍时间。这组数来自问卷自报，缺随机对照，实际省下多少工时仍待实测。[OpenAI 报告](https://openai.com/index/science-at-the-frontier/)

读文献、写代码和分析证据已经跑出了真实用量，但想判断科研发现有没有提速，光看调用量和自评还不够。建议直接测包含核验和返工在内的完整任务耗时。

## 4. SGLang 昇腾 MoE：拆开量化格式，合入整数 W4A8 修复

SGLang 理清了昇腾 MoE 的量化清单，顺手合入了一个 TP 分片补偿修复。路线图于 11 月 16 日 22:20 发布，把整数 INT4/INT8 与 MXFP 拆开单列；MXFP W4A4 里，离线 ModelSlim 已合入，在线量化还在推进。17 日 04:19 合入的整数 W4A8 修复，让 MoE TP 各 rank 只累加自身 K 分片对应的补偿项。修复依据来自此前在 910B2 上做的 TP8/EP1 和 TP16/EP1 冒烟对照；全模型精度和吞吐还要等最终提交再补测。[路线图](https://github.com/sgl-project/sglang/issues/50795) · [修复 PR](https://github.com/sgl-project/sglang/pull/40880)

W4A8 只写了位宽。做昇腾部署时，格式、量化发生位置、后端和 TP/EP 组合这四项都得单独核对。路线图进度也要分清阶段：A5 MegaMoE 依赖 A3 的前期工作，950 DeepEP V2.5 目前还是拟评估项，尚未进入交付。

## 5. vLLM Mooncake 改用数组提交 KV 传输描述符

KV 传输慢的时候先别急着怪网络，CPU 侧拼描述符可能就把时间吃掉了。11 月 16 日 20:40，vLLM 合入新提交接口：在支持新 API 的 Mooncake 引擎上直接提交连续数组，减少 Python 列表装箱和逐项转换，底层保留一次批量拷贝，老引擎继续走原接口。作者在 8 张 H20、Qwen3-32B 的合成 PD 实验里报告 KV 传输带宽提升 10.4%–17.7%，省掉逐项转换后传输路径拿到了两位数涨幅。这一数值测的是该组合成实验里的传输指标，链路物理带宽和端到端模型吞吐需另行评估。[vLLM PR](https://github.com/vllm-project/vllm/pull/67656)

提交前的 CPU 开销一旦卡住进度，我会把描述符构造、提交和传输本体拆开计时，通常比直接升级互联更快定位问题。同日另一篇解读讨论的是 Mooncake Pull 故障恢复，和这条正常路径优化分属不同实验。

## 6. vLLM-Ascend Mooncake Push 支持 P/D 双边不同 DCP 布局

P 侧和 D 侧现在可以各自挑选合适的上下文并行布局，不用为了迁就 KV 传输强行对齐。11 月 16 日 21:23 合入的 PR，让 Push 路径按 P/D 两侧的分片和块表来映射准备好的 token 区间。作者在 16 张 A3 上对 DeepSeek V3.1 做了有限验证，配置为 P 侧 TP8/DCP4、D 侧 TP8/DCP2，运行环境里还带了 PR 之外的兼容改动。目前跑通的是这组小范围功能验证，吞吐收益尚未单独对比，DeepSeek V4.1 Engram 对该组合的支持情况也待确认。[vLLM-Ascend PR](https://github.com/vllm-project/vllm-ascend/pull/21622)

解绑 P/D 布局扩大了部署调优空间，但真要选型上线，建议先补齐高并发下的 KV 搬运、尾延迟和不同块布局的正确性测试。

## 7. Qwen PLE 表可卸载到主机内存，按 TP 分片共享

这是个拿主机内存换设备显存的务实方案。11 月 16 日 23:32，vLLM-Ascend 合入该 PR，把 Qwen PLE 的 BF16 表放进 CANN 注册的主机内存，经 Triton UVA 按需查询；符合条件的节点内进程共享同一份 TP 分片。按作者计算，单 worker 的表体积为 47.684 GiB；卸载前后实际的峰值显存差仍需实测。最后补上的清理修复尚未在作者的设备冒烟环境重新部署。[vLLM-Ascend PR](https://github.com/vllm-project/vllm-ascend/pull/21751)

常驻权重卸载，本质是用主机容量和访问开销换回设备显存水位。除了算能多装多少 KV，建议在真实访问局部性下一起对照尾延迟、主机内存占用和故障清理表现。
