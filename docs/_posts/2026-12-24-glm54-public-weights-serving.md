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
editorial_version: v2
last_modified_at: '2026-12-26'
---

GLM-5.4 的权重开放后，终于可以把本地部署和性能测算落到真实硬件上。12 月 23 日的 vLLM 工程报告与合入记录、12 月 24 日上午核实的 Z.ai 权重仓，给出了直接可查的材料（仓库创建和最后修改时间无法确定首次公开的精确时刻）。已有的 [11 月的 Loop Transformer 架构分析]({{ '/2026/11/24/glm54-loop-kv-decode-budget/' | relative_url }}) 仍是那时的有效快照；这次不重复两遍循环层的推导，关注部署所需的资源与性能。

| 关心的问题 | 这次得到的证据 |
|---|---|
| 权重多大？ | 754B 参数，MXFP8 约 780.25 GB、BF16 约 1,507.99 GB 的 safetensors 文件 |
| 每 token 算多大模型？ | vLLM 报告约 32B 活跃参数；中段重复调用，不能把 32B 直接套进普通单遍模型的 FLOPs 公式 |
| GB300 能跑多快？ | 单会话 465 tok/s/user（P90 ITL 的倒数）；512 会话 65.6K 输入+输出 tok/s/GPU，不是同一种吞吐指标 |
| 昇腾部署方案？ | 950DT 32 卡、A3 64 卡、A2 64 卡的实验性 1M P/D 组合，文档 PR 没有重新运行 NPU 推理 |
| 是 MIT 协议吗？ | 不是。权重附有定制许可，对特定大型模型服务运营者设有商业使用前安全审查条件 |

## 一、754B 要全量存储，每 token 激活 32B

两套 checkpoint 在仓库元数据里有同一个参数计数，753,985,860,610。按包含格式开销的 safetensors 总文件大小计算：

| 权重版本 | 十进制 GB | 二进制 GiB | 相对 BF16 |
|---|---:|---:|---:|
| MXFP8 | 780.25 | 726.67 | 51.74% |
| BF16 | 1,507.99 | 1,404.42 | 100% |

BF16 文件约是 MXFP8 的 1.93 倍，权重落盘只是第一笔预算，运行时的 HBM 峰值还要计入 KV、推测解码模型、缓冲区、参数复制、量化元数据和临时张量。GPU recipe [#77221](https://github.com/vllm-project/vllm/pull/77221) 将 780 GB × 1.2 ≈ 936 GB 定为该 recipe 的最低显存规划值；实际能容纳多少 1M 会话还得另算。

32B 采用稀疏激活算法的计数方式。按 PR 的拆分，总参中 MTP 层约 10B、视觉编码器约 0.7B、路由专家 734B，每次从 256 个专家中挑 8 个；循环内虽然共用一套权重，访存量还得看两个 pass 选中的专家、并发复用及 kernel 实现。按 32B × 1 byte 得到的只是名义字节数，实际每 token 的 HBM 读取量要另测。

## 二、GLM-5.4 的 465 和 65.6K 衡量不同负载

[vLLM day-0 工程报告](https://vllm.ai/blog/2026-12-23-glm54-day0) 在 12 月 23 日发表，收录 12 月 13 日的一次非官方 AgentX replay。测试覆盖 393 个 Claude Code 会话，提示约 300K token、前缀命中约 97%、输出约 2K token；26 个测试点分属 8 类布局，剔除请求错误率大于 1% 的点。

| GB300 NVL72 测试点 | 实际部署布局 | 数字的分母 |
|---|---|---|
| 并发 1 | P：PCP4×DCP4；D：TP8，共 12 GPU；DFlash2 K=7 | 465 tok/s/user = 1/P90 ITL，约 2.15 ms；P90 TTFT 1.19s |
| 并发 512 | 五个 P 实例，D：DEP16 | 65.6K 输入+输出 tok/s/GPU，P90 交互速度仍超过 100 tok/s/user |

把这些点连成 batch scaling 曲线会误导：P 池、D 池和指标分母随布局一起变，高命中率还把许多历史 token 计入输入吞吐，实际新 Prefill 只处理其中一部分。因此 65.6K 无法用来估算 Decode TPS、MBU 或 MFU。replay 外部填入接受长度，DFlash2 K=5 时 4.34、K=7 时 5.02 是另一个 coding benchmark 的结果，真实请求会有自己的接受长度。

合入 GPU recipe 时 GLM-5.4 要用专用镜像，普通 vLLM pip 包的支持仍需确认。PR 另报了 GB300 上专用镜像配合 DFlash2 K=5、NVFP4 KV 的 1,319 道 GSM8K 结果：TP4+EP 94.39%、DEP4 94.16%；P/D 测试走 TCP 和简化代理，与上面的 Dynamo 布局不同。8 张 MI350X 用 DP8+EP8 通过推理及工具调用 smoke test，MTP K=3 接受长度 2.56；MI355X 虽被列为同架构支持，PR 未在该硬件验证。这几批测试只提供各自场景的信息，无法据此推出精度等价或全负载性能。

## 三、1M 预设的 32/64 卡还需要主机缓存

12 月 23 日 UTC 合入的 [Ascend recipe PR](https://github.com/vllm-project/vllm-ascend/pull/28052) 与 [部署文档 PR](https://github.com/vllm-project/vllm-ascend/pull/28054) 列出三个组合：

| 设备 | 权重与序列 | P 池 | D 池 | 缓存 |
|---|---|---|---|---|
| 950DT | 官方 MXFP8，1,048,576 tokens | 2×8 卡，DP2、PCP8 | 2×8 卡，DP16 | 每 P 主机 512 GB 内嵌 MemCache |
| A3 | W8A8C8 社区 checkpoint，1,048,576 tokens | 2×16 卡，DP2、PCP16 | 2×16 卡，DP32 | 每 P 主机 256 GB 独立 MemCache |
| A2 | W8A8C8 社区 checkpoint、仅文本，1,000,000 tokens | 4×8 卡，DP4、PCP8 | 4×8 卡，DP8×TP4 | SSD 支持的 MemCache |

P 侧共同使用 Ascend Store/MemCache 存前缀 KV，再由 MooncakeConnectorV2 逐层交接，D 侧则让 HiSparse 按稀疏查询选择保留或读取的历史 KV。预设无法确定最小卡数和 32 卡冷启动 1M 吞吐，两个 PR 的验证只覆盖配置、文档、渲染、已有测试、模拟设备等。实际 NPU 推理、实体 SSD 及跨机 KV 性能都还需要重新实验。A2 建新池可能清空目标盘；严格按官方文档使用专用空盘，生产共享盘上不要尝试。

要比三种硬件的效率，我会先固定权重（量化有差异则标明）、有效 KV 容量和任务，在输出质量一致时测试冷长输入、高前缀复用的多轮任务。统计实际 P、D 卡数、缓存读写和网络传输字节、TTFT、TPOT、P95/P99 尾延迟、请求错误、完成任务数；单独验收存储容量和性能。

## 四、大型模型服务有额外许可条件

两份官方 checkpoint 的 LICENSE 完全相同，允许下载、运行、复制、修改、微调、发布及分发等，同时要求保留版权和许可声明、遵守法律。经营模型服务业务的主体及其关联方，若任意连续 12 个月的关联集团累计总收入超过 10 亿美元，在商业使用软件或衍生作品前就需要通过 Z.ai 安全审查；阈值看集团总收入，远不止此模型的收入。模型服务指第三方可以实质控制输入、参数或训练数据的服务，仅嵌入某项产品功能、仅向其他托管模型转发请求有明确排除条款。企业部署请法务按 [原许可](https://huggingface.co/zai-org/GLM-5.4/resolve/main/LICENSE) 审查，别误标 MIT。

权重和部署材料公开之后，现在终于可以在机器上检验 GLM-5.4 的循环结构。资源规划时，780 GB 计入权重文件，465 tok/s 衡量特定长会话的交互速度，32/64 卡用于实验性部署参考，三个数字各有用途，合起来也画不出一条性能曲线。
