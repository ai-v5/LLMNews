---
title: "GLM-5.4 权重开放：780 GB 的模型，465 tok/s 的数字该怎么看？"
date: 2026-12-24T08:14:00+08:00
summary: "GLM-5.4 的 MXFP8、BF16 权重已可公开下载，GB300 有 AgentX 报告，昇腾有 1M P/D 部署预设。把权重容量、实际性能、许可证条件和部署证据分开看。"
section: explainer
label: "模型部署与性能"
tags: [GLM-5.4, vLLM, MXFP8, KV缓存, 推理]
demo: false
sources:
  - title: "Z.ai GLM-5.4 MXFP8 权重与模型卡"
    url: "https://huggingface.co/zai-org/GLM-5.4"
  - title: "Z.ai GLM-5.4 BF16 权重"
    url: "https://huggingface.co/zai-org/GLM-5.4-BF16"
  - title: "Hugging Face MXFP8 元数据"
    url: "https://huggingface.co/api/models/zai-org/GLM-5.4"
  - title: "Hugging Face BF16 元数据"
    url: "https://huggingface.co/api/models/zai-org/GLM-5.4-BF16"
  - title: "GLM-5.4 许可原文"
    url: "https://huggingface.co/zai-org/GLM-5.4/resolve/main/LICENSE"
  - title: "vLLM day-0 报告（12 月 23 日）"
    url: "https://vllm.ai/blog/2026-12-23-glm54-day0"
  - title: "vLLM #77221：GPU 部署与验证"
    url: "https://github.com/vllm-project/vllm/pull/77221"
  - title: "vLLM-Ascend #28052：1M P/D 预设"
    url: "https://github.com/vllm-project/vllm-ascend/pull/28052"
  - title: "vLLM-Ascend #28054：实验性部署指南"
    url: "https://github.com/vllm-project/vllm-ascend/pull/28054"
layout: post
lang: zh-CN
version_of: /2026/12/24/glm54-public-weights-serving/
permalink: /2026/12/24/glm54-public-weights-serving/v1/
alternate: /en/2026/12/24/glm54-public-weights-serving/v1/
---

**GLM-5.4 现在从可调用的产品变成了可以下载权重、自己做推理实验的模型。** 本次补充报道依据 12 月 23 日公开的 vLLM 报告和合入记录，以及 12 月 24 日上午核实的 Z.ai 权重仓；精确的首次公开时刻尚不能从仓库的创建或最后修改时间确定。此前 [11 月的 Loop Transformer 架构分析]({{ '/2026/11/24/glm54-loop-kv-decode-budget/' | relative_url }}) 仍是当时的有效快照，本文不重复推导两遍循环层，而是回答现在部署要花多少资源、性能数字能说明什么。

| 关心的问题 | 这次得到的证据 |
|---|---|
| 权重多大？ | 754B 参数，MXFP8 约 780.25 GB、BF16 约 1,507.99 GB 的 safetensors 文件 |
| 每 token 算多大模型？ | vLLM 报告约 32B 活跃参数；中段重复调用，不能把 32B 直接套进普通单遍模型的 FLOPs 公式 |
| GB300 能跑多快？ | 单会话 465 tok/s/user（P90 ITL 的倒数）；512 会话 65.6K 输入+输出 tok/s/GPU，不是同一种吞吐指标 |
| 昇腾部署方案？ | 950DT 32 卡、A3 64 卡、A2 64 卡的实验性 1M P/D 组合，文档 PR 没有重新运行 NPU 推理 |
| 是 MIT 协议吗？ | 不是。权重附有定制许可，对特定大型模型服务运营者设有商业使用前安全审查条件 |

## 一、754B 权重实际占多少盘，为什么不是 32B？

模型仓元数据给出两份 checkpoint 的相同参数计数：753,985,860,610。按 safetensors 总文件大小（含文件格式开销）复算：

| 权重版本 | 十进制 GB | 二进制 GiB | 相对 BF16 |
|---|---:|---:|---:|
| MXFP8 | 780.25 | 726.67 | 51.74% |
| BF16 | 1,507.99 | 1,404.42 | 100% |

BF16 文件大约是 MXFP8 的 1.93 倍。这里的文件大小不是启动后 HBM 的峰值；KV、推测解码模型、运行时缓冲、复制的参数、量化元数据和临时张量都会加到显存预算中。GPU recipe [#77221](https://github.com/vllm-project/vllm/pull/77221) 使用 780 GB × 1.2 ≈ 936 GB 作为该 recipe 的最低显存估计，属于规划口径，不是 1M 多会话可用容量保证。

32B 是稀疏激活口径。PR 说明总参包括约 10B 的 MTP 层和约 0.7B 的视觉编码器、734B 路由专家参数；每次选 256 个专家中的 8 个。权重只存一份不意味着循环中的权重只读一次。实际 HBM 读量取决于两个 pass 的专家选择、并发复用和 kernel，不能把 32B × 1 byte 当作每 token 实测 HBM 读量。

## 二、GLM-5.4 的 465 和 65.6K，为什么不能直接比较？

[vLLM day-0 工程报告](https://vllm.ai/blog/2026-12-23-glm54-day0) 于 12 月 23 日发表，数据来自 12 月 13 日的非官方 AgentX replay：393 个 Claude Code 会话，提示约 300K token、前缀命中约 97%、输出约 2K token。26 个测试点涉及 8 类布局，请求错误率大于 1% 的点被排除。

| GB300 NVL72 测试点 | 实际部署布局 | 数字的分母 |
|---|---|---|
| 并发 1 | P：PCP4×DCP4；D：TP8，共 12 GPU；DFlash2 K=7 | 465 tok/s/user = 1/P90 ITL，约 2.15 ms；P90 TTFT 1.19s |
| 并发 512 | 五个 P 实例，D：DEP16 | 65.6K 输入+输出 tok/s/GPU，P90 交互速度仍超过 100 tok/s/user |

这两点不是简单的 batch scaling 曲线：P 池、D 池以及指标分母都变化了。高缓存命中意味着输入计数中有大量历史 token，不等于每个输入 token 都经过一次新 Prefill。不应将 65.6K 看作 Decode TPS，更不能用于计算 MBU 或 MFU。DFlash2 的接受长度（K=5 时 4.34，K=7 时 5.02）来自另一个 coding benchmark，在 replay 中被外部提供，并非同一批请求的真实接受长度。

GPU recipe 合入时明确需要 GLM-5.4 专用镜像，不能把文档上线理解为普通 vLLM pip 包已经支持该模型。独立于上述 replay，recipe PR 还披露 GB300 用专用镜像、DFlash2 K=5、NVFP4 KV 的 1,319 道 GSM8K，TP4+EP 94.39%、DEP4 94.16%。P/D 测试使用 TCP 和一个简化代理，不是上述 Dynamo 性能布局。8 张 MI350X 的 DP8+EP8 通过推理和工具调用 smoke test，MTP K=3 接受长度 2.56；MI355X 列为同架构支持，但 PR 未验证该硬件。没有把这些评测混为精度等价或全负载性能的依据。

## 三、1M 部署参考方案：32/64 卡背后还有主存和存储

12 月 23 日 UTC 合入的两个 [Ascend recipe PR](https://github.com/vllm-project/vllm-ascend/pull/28052) 与 [部署文档 PR](https://github.com/vllm-project/vllm-ascend/pull/28054) 给出三个组合：

| 设备 | 权重与序列 | P 池 | D 池 | 缓存 |
|---|---|---|---|---|
| 950DT | 官方 MXFP8，1,048,576 tokens | 2×8 卡，DP2、PCP8 | 2×8 卡，DP16 | 每 P 主机 512 GB 内嵌 MemCache |
| A3 | W8A8C8 社区 checkpoint，1,048,576 tokens | 2×16 卡，DP2、PCP16 | 2×16 卡，DP32 | 每 P 主机 256 GB 独立 MemCache |
| A2 | W8A8C8 社区 checkpoint、仅文本，1,000,000 tokens | 4×8 卡，DP4、PCP8 | 4×8 卡，DP8×TP4 | SSD 支持的 MemCache |

共同的数据路径是 P 侧 Ascend Store/MemCache 持有前缀缓存，经 MooncakeConnectorV2 逐层交接；D 侧 HiSparse 按稀疏查询保留或读取需要的历史 KV。上表是预设拓扑，不等于最小卡数，更不能证明 32 卡已在 1M 冷启动时跑出某个吞吐。两个 PR 只验证配置、文档、渲染、已有测试和模拟设备等，未重新进行 NPU 推理、实 SSD 或跨机 KV 性能试验。A2 的新池初始化可能清空其目标存储设备，使用前必须确保专用空盘并遵循官方文档；不要在生产共享盘试跑。

要判断三种硬件上的部署效率，建议先固定权重（或者明确不同量化）、实际可用 KV 容量和任务，在相同输出质量下比较两种负载：冷的长输入与高前缀复用的多轮任务。分别记录 P、D 卡数、缓存实际读写/网络传输字节、TTFT、TPOT、P95/P99 尾延迟、请求错误和完成任务数。性能验证与存储预算验证必须分开。

## 四、公开权重不是无条件商业许可

两份官方 checkpoint 中的 LICENSE 文件内容相同。条款允许下载、运行、复制、修改、微调、发布及分发等，但要求保留版权和许可声明、遵守法律。另有针对经营模型服务业务的主体及其关联方的条件：如果任意连续 12 个月的关联集团累计总收入超过 10 亿美元，在商业使用该软件或衍生作品前，需要通过 Z.ai 的安全审查。模型服务的定义针对第三方可以实质控制输入、参数或训练数据的服务；仅将能力嵌入某项产品功能、或仅转发其他托管模型请求有明确的排除条款。这个阈值是集团总收入，不只计算该模型收入。具体义务以 [原许可](https://huggingface.co/zai-org/GLM-5.4/resolve/main/LICENSE) 为准，企业部署应由法务核对，不应把其标成 MIT。

**结论：** 这次最有价值的是权重和部署资料可公开复核，终于可以把 GLM-5.4 的循环模型设计放到实际机器上验证。在做规划时，780 GB 是权重文件大小，465 tok/s 是特定长会话交互指标，32/64 卡是实验性部署参考。三者都是真正有用的数字，但不能沿着同一条性能曲线直接换算。
