---
title: "DeepSeek 线上推理拆账：950DT 的 277ms、137.9 tok/s 与 117.9 元/卡时从哪里来？"
date: 2026-12-02T09:45:00+08:00
last_modified_at: "2026-12-02"
summary: "追溯 DeepSeek 12 月 1 日的真实流量披露和 DeepInfer 代码更新，图解 98K 前缀如何复用、宽 EP 与 DSpark 如何生成，并复算卡时收入、混合精度 MFU/MBU 情景和 SM100 机架形态。"
section: explainer
label: "推理系统深度研究"
tags: [DeepSeek, DeepInfer, 昇腾, KV缓存, DSpark, 推理经济性]
demo: false
sources:
  - title: "深度求索公众号：12 月 1 日发布原址"
    url: "https://mp.weixin.qq.com/s/8Y1J1SYx3F6qTCtIlD3pWg"
  - title: "IT之家转载：可读的公开数据图"
    url: "https://www.ithome.com/1/035/314.htm"
  - title: "DeepInfer 主线提交 7008148"
    url: "https://github.com/deepseek-ai/DeepInfer/commit/700814822b63fd04b73146b7deb346380cd90351"
  - title: "DeepInfer 部署 Q&A（12 月 1 日版本）"
    url: "https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/doc/inference_deployment_qa.md"
  - title: "DeepSeek V4.1 Flash 技术报告"
    url: "https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash/blob/main/DeepSeek_V41_Tech_Report.pdf"
layout: post
lang: zh-CN
version_of: /2026/12/02/deepinfer-950dt-production-economics/
permalink: /2026/12/02/deepinfer-950dt-production-economics/v1/
alternate: /en/2026/12/02/deepinfer-950dt-production-economics/v1/
---

**结论先讲：** DeepSeek 公开的是一组高缓存命中、长上下文真实业务的线上运行数据，以及一批可查代码的 DeepInfer 更新。950DT 在这个采样窗口做到了 **277 ms 的 P50 首字、137.9 tok/s 的单流输出、7.409K tok/s 的 Decode 单卡汇总吞吐**。对照侧分别是 205 ms、238.9 tok/s 和 17.84K tok/s。单流速度差距小于集群产出差距：把 Prefill 卡也计入，在原表的 P/D 配比下，950DT 的归一化产出约 **3.31K 输出 tok/s/计算卡**，对照约 **8.92K**。这说明 950DT 已有可量化的生产能力；同时也说明，交互速度达标和同等规模交付相同产量，是两道不同的题。

## 1. 这张图出自哪里，新在何处？

- **公开传播链。** 原址是深度求索公众号 2026 年 12 月 1 日发布的[《DeepSeek 开源生产级昇腾推理代码：国产算力换挡提速》](https://mp.weixin.qq.com/s/8Y1J1SYx3F6qTCtIlD3pWg)。核验时公众号页面无法直接读取，所以数据逐项核对的是[同日报道](https://www.ithome.com/1/035/314.htm)所载的[公开发布图](https://img.ithome.com/newsuploadfiles/2026/12/baf94c87-238a-47e6-8368-968018ca2610.png)。图中观测窗口是北京时间 **12 月 1 日 16:00–18:00**。本文用原创图解，不搬运原图。
- **官方代码锚点。** DeepInfer 10 月 20 日已开源，最初 README 就列了 Ascend 950 支持，但只展示 SM100 性能曲线。新 README 条目标为 **11 月 28 日**；核到把新增内容推入主线的 [7008148](https://github.com/deepseek-ai/DeepInfer/commit/700814822b63fd04b73146b7deb346380cd90351) 提交时间为 **12 月 1 日 19:03 北京时间**。这是引擎和依赖更新，不是当天发布新一代权重：公开引擎默认 checkpoint 仍是 [V4.1 Flash-1017](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017)。两小时生产数据没有逐项列出模型哈希、编译选项或内部二进制版本。
- **匿名对照可以认到哪。** 图上仍写「某竞品」。同一提交的[官方部署 Q&A](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/doc/inference_deployment_qa.md) 把精确配对的 **17.6/47.5 美元**标成 **950DT-PC16 UBL128 / SM100**，是识别这组对照最强的证据。具体 SKU、整机拓扑、线上各池 EP 配置和流量抽样策略没有随图公开，不能据此断言是某一款 GB200/GB300 或某种 NVL 整机。
- **旧数字别当新进展。** [上一版官方 Q&A](https://github.com/deepseek-ai/DeepInfer/blob/a679bb86ce36e883a98a97733492b686e5b9a08e/doc/inference_deployment_qa.md) 已经写了单集群 **155 万亿 tokens/天**和整体 **38 美元/卡时**。本次 155 万亿原样保留，收入改成分平台披露；不能用 47.5/38 当作同卡同负载提速。日 token 数也没有拆成输入、命中、输出及具体卡数，不是 155 万亿个新生成 token。

## 2. 线上数据逐项对齐

| 指标 | 950DT-PC16 UBL128 | 对照（Q&A 指向 SM100） | 950DT 相对值 |
| --- | ---: | ---: | ---: |
| Prefill 满载，每 P 卡仅计未命中输入 | 26.03K tok/s | 77.74K tok/s | 33.5% |
| Prefill 满载，每 P 卡计全部输入 | 929.6K tok/s | 2.776M tok/s | 33.5% |
| TTFT P50 | 277 ms | 205 ms | 慢 35.1% |
| TTFT P90 | 459 ms | 380 ms | 慢 20.8% |
| Decode，每 D 卡输出合计 | 7.409K tok/s | 17.84K tok/s | 41.5% |
| Decode，单流输出速度 | 137.9 tok/s | 238.9 tok/s | 57.7% |
| 单流平均 token 间隔量级（速度倒数） | 7.25 ms | 4.19 ms | 1.73 倍 |
| P:D 卡数 | 1.24:1 | 1:1 | — |
| 按 P+D 卡数平均的输出速率（复算） | 3.308K tok/s | 8.920K tok/s | 37.1% |
| 按闲时价折算的每 P+D 卡时收入 | ¥117.9 / $17.6 | ¥318.1 / $47.5 | 37.1%（按人民币） |

图上 **97.20%** 平均输入缓存命中、**98.44K** 平均输入长度、KV 不活跃后保留 **超过 72 小时**是跨列展示的统计/说明；没有两边独立分布、尾部请求分桶或分位数样本量。单流速度倒数是平均量级的换算，不是实测 TBT 分位数；投机解码可以成批提交，用户看到的 token 间隔未必均匀。

### 929.6K 不是每秒计算 929.6K 个新位置

设总输入率为 Q、未命中率为 1−h。则未命中计数 C = Q × (1−h)。将表中值代入，950DT 为 **26.03K / 929.6K = 2.800%**，对照为 **77.74K / 2.776M = 2.800%**。所以全输入口径上的 **35.7 倍**主要是同一批流量换了分子，不等于算子做了 35.7 倍计算，更不是换平台提速。26.03K 也不是独立的零缓存冷启动跑分：它统计的是线上混合流量中的未命中 token，仍会对命中的历史前缀做注意力读取。

若 97.2% 按输入 token 加权（表内比值与此一致），每个请求平均对应约 **2,756 个未命中输入位置**。这不是典型单条请求的固定长度，更不能把 2,756 除以卡上吞吐去重建 P50。TTFT 同时受排队、前缀匹配、KV 获取、后缀计算、跨池交接与采样影响；其线上首字快，不能外推到 **98K 全冷输入**。

## 3. 图解：前缀命中后，数据还走什么路径？

![DeepInfer Prefill 数据流：分词和前缀查找后，块 KV 从 3FS 搬入 HBM，SWA 从 RAM 读取或用 128 token 重建，最后交接给 Decode]({{ '/assets/deepinfer-online-prefill-kv-flow.svg' | relative_url }})

**第一，缓存要分两类。** 请求进入时查哈希链元数据；已命中的压缩主 KV 和索引 K 块从 3FS/SSD 异步读到主机共享内存，再上设备。短窗口 SWA 状态单独留在主机 RAM，可跨机拉取；运行中的 block/state 在 HBM。公开设计不依赖活跃 Decode 逐 token 从 SSD 读。Decode 新生成、后续可能重用的块可以异步写回。Q&A 所举的 CUDA GDR 上卡路径是 GPU 实现，不应照搬成 NPU 实测路径。[缓存与存储架构](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/doc/inference_deployment_qa.md#kv-cache-storage)

**第二，SWA 缺失不必推倒全前缀。** 原始块命中在 128 token 边界上，还要给尾部窗口和投机回退留空间，Q&A 的上限为 L−134。举例：L = 1,024，块命中位置 768。如果 SWA 到位，从 768 起计算后缀 256 个位置；若 SWA 缺失，就从 640 起运行 128 个回放位置再接 256 个后缀，回放用于重建滑窗，已存在的块 KV 不覆盖。这里的窗口重放是有边界的近似，不是声称与全前缀逐层重算 bitwise 相同。

**第三，模型让复用有足够大的收益。** CED 将 decoder 的全局 KV 由 encoder 末层隐状态投影得到；decoder 端只需在尾窗补局部 SWA。技术报告给的是 552B backbone、Prefill/Decode 分别激活 8B/16B，以及 **890 B/token** 的全局 KV（不含局部滑窗、页表和系统开销）。拿 98.44K 作量级示意，只算全局 KV 约 **87.6 MB/请求**；不是网络实测流量，也不是全量 cache 容量。Q&A 的参考配置给出每 8 GPU 约 400 Gbps 的互连预算；独立存储服务器建议 20×30.73 TB SSD，至少 40 GB/s 读、5 GB/s 写，实际逻辑盘容量约 14.4 TB/GPU。这些是官方设计参考，不是本表 950DT 的 BOM 或流量记录。[模型技术报告](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash/blob/main/DeepSeek_V41_Tech_Report.pdf) · [部署 Q&A](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/doc/inference_deployment_qa.md#cluster--storage)

**第四，调度要按代价而非按长度平均。** 官方说明按上下文分桶，Prefill 调度器拿已算前缀 c 和新块 q 拟合步耗时 cost(q,c)，解出剩余时间预算能塞的最大 chunk；分离的共享 KV 存储允许任何引擎复用前缀，避免为了「找得到缓存」一直把请求压到同一台机器。Decode 则同时配平活跃请求数和 KV 总长度。对复现者，最重要的是把「前缀可用」和「搬运能赶在首字前完成」分成两个指标。

## 4. 图解：Decode 的 7,409 与 137.9 分别取决于什么？

![DeepInfer Decode 数据流：DSpark 草稿和置信度分配验证预算，目标模型读 KV、分发 token 给专家并聚合，验证后仅提交接受的前缀]({{ '/assets/deepinfer-online-decode-verification-flow.svg' | relative_url }})

**Attention 用 DP，MoE 用宽 EP。** DP rank 对自己负责的序列读 KV；MoE router 决定 token 去哪个专家，跨 rank dispatch 后做 grouped GEMM，再 combine 回原 rank。宽 EP 分摊每卡专家权重，更多序列共享专家，可提高权重读的摊销效率。代价是多对多交换和慢 rank 屏障；EPLB 把热点专家复制到多个 rank，让重路由后每一步等得更少。官方 Q&A 的 GPU 参考是 P 用 EP2–8、D 用 EP64–128，不等于两小时线上记录逐池都按该区间部署。公开 Decode EP64 的新离线曲线标明 384 个专家加 64 个冗余槽，平均每 rank 7 个槽，不包括 shared expert。

**DSpark 减少一步里的无效验证。** 草稿生成候选，Confidence Head 估计各位置的接受前景。验证某个远端候选的收益取决于先前候选也通过，不能只按该位置单点置信度挑。目标模型批量验证，若示意中的 A、B 通过、C 拒绝，只提交已接受前缀与按目标分布得到的纠正 token；C、D 的候选状态不成为可用前缀。官方 Q&A 的 Open-PerfectBlend 示例中，60 seq/rank 从固定验证 5 改到平均 3.58 个候选，平均接受长度 3.30→3.21，用 EP64/DP64 剖面推算吞吐 **+5.4%**；16 seq/rank 时反而 **−1.5%**。这些是特定实验与模型推算，不是线上 950DT 的 DSpark 消融。

**单流不是吞吐，吞吐也不是并发计数。** 稳态且口径一致时，每卡输出约等于「活跃序列 × 每步实际提交数 × 步频」。将每 D 卡吞吐除以单流速度，可得 **53.7 / 74.7** 的等效并行流量。它只是一个诊断量：均值、卡级归一或请求分布不一致时，不能拿它当实测 batch，也不能从中孤立出 HBM、通信或投机接受率的功劳。端到端对比应一起给出 TBT/TPOT P50/P99、掉线重试、并发分布、分段上下文和候选接受/提交分布。

## 5. 这次代码改了什么？哪些还不是开源交付物？

| 改动层 | 在 12 月 1 日代码里能看到什么 | 优先验证什么 |
| --- | --- | --- |
| 稀疏 Attention | 原生 DeepSelect 接入 indexer 的 Top-K，主 KV 写入走融合归一化/旋转/转型；部分投影走 FP8 einsum 输出，受量化 granularity 与 clamp 条件约束。[索引](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/model_executor/models/v4_modules/index_attn.py) · [Attention](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/model_executor/models/v4_modules/attn.py) | Top-K 索引行为、实际 HBM 字节、融合后 kernel 数与长序列 P99 |
| MoE/残差及专家搬迁 | README 列出 Mega Gate、Mega-MHC，并更新 DeepGEMM-Ascend、DeepEP-Ascend 等子模块；NPU 的 EPLB 权重搬迁使用 SHMEM UDMA 专用流，可与本地 copy 和下一层规划重叠。[搬迁后端](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/model_executor/eplb/shuffle_ops.py) | 将每步 token A2A 与低频 expert weight shuffle 分开记账；看最慢 rank、带宽利用和搬迁尖峰 |
| 内存、调度与复现 | 共享内存支持 hugepage 路径；runtime 尝试将 CPU 后处理跟下一次 forward 叠加，最终 Prefill chunk 的采样可直接交接 Decode；Ascend 增加 batch-invariant 与固定种子的 deterministic 路径，后者的 README 配置会关闭可变长度 MTP 验证。[共享内存](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/shared_memory.py) · [README](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/README.md) | 尾包、abort 下 KV 正确性，数值复现模式与最大吞吐模式分别测 |

这里的关键边界是：**生产引擎代码开源，不等于开箱复制线上服务。** README 把完整的 KV 系统、VE/P/D 解耦的服务层、P/D 间 DP 副本负载均衡都列为未随引擎交付。公开代码要求 Ascend/aarch64 + CANN 9.3，依赖要按提交配套锁定。生产数据未拆各项优化增益，也未给每条请求 profiler。另一个可复现入口是 [vLLM Ascend 的 V4.1 Flash 配方](https://docs.vllm.ai/projects/ascend/en/latest/tutorials/models/DeepSeek-V4.1-Flash.html)，有 DP8/TP1/EP8 的 1P1D 示例、DSpark、MegaMoE 与 Mooncake；那是另一套软件栈和部署规模，不能当作本数据的同测重现。

### 离线曲线怎么跟线上对照？

[固定提交的 sweep 方法](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/examples/README.md#sweeps-and-pareto-curves)用 131,072 上下文；P 分别为 SM100 EP4 和 Ascend EP8，D 都是 EP64。按官方图读数，64 请求/rank 的 D 点约为 **8.4K/131 tok/s**（950）和 **18.0K/281 tok/s**（SM100），分别是每卡汇总/每用户速度。P、D 曲线测的不是同一种量：P 横轴是单步时延，不是 API TTFT；D 的输出率用**实测步频乘假定的 3.25 token/步**（3 个草稿、假定 75%接受），不是实测接受分布。样本构造、D 批量、KV 层级、线上故障与抢占都不匹配，不能用线上点除离线峰值当作 MFU，也不宜把两小时的两个操作点当作完整 Pareto 排名。

## 6. 收入、P/D 配比、利用率：三个容易混的账

### 6.1 117.9 元能复算，仍然不是毛利

设 C 是每 P 卡未命中 tok/s、Q 是含命中的总 tok/s，D 是每 D 卡输出 tok/s，r 是 P 卡数除以 D 卡数。从表中单价和 80% P 负载复算：

```text
P 卡收入 = 0.8 × [C × 1.00 + (Q − C) × 0.02] × 3600 / 1e6
D 卡收入 = D × 4.00 × 3600 / 1e6
P+D 池平均卡时收入 = (r × P 卡收入 + D 卡收入) / (r+1)
```

| 按原表价与负载假设 | 950DT | 对照 |
| --- | ---: | ---: |
| 一张 P 卡，元/小时 | 127.01 | 379.31 |
| 一张 D 卡，元/小时 | 106.69 | 256.90 |
| 按 P/D 配比加权，元/卡时 | 117.94 | 318.10 |
| 输入收入占总折算收入 | 59.6% | 59.6% |

命中输入每 token 只卖未命中的 1/50，但量约 34.7 倍，仍贡献约 **41% 的输入收入**。80% 是这项收入公式的 P 侧负载假设，不能当作算力使用率或 HBM 使用率；表中也没有乘第二个 Decode 利用率因子。「闲时」是采用的 API 单价，不是按谷电价算电费。不包含真实账单折扣、失败或闲置的损失，也未扣除折旧、电力、网络与存储成本，也没计入 vision encoder 卡数。若把相同工作负载下的折算收入作为产出代理，950DT 的**全口径每计算卡时成本**大约要不高于对照的 **37%**，才有相近的成本/产出；这是等比例的条件，不是观察到的采购成本或盈利水平。

### 6.2 配比背后是一道流量守恒题

在两端效率固定、稳定输入输出的简化模型中，令 α 为每个输入 token 对应的输出 token 数，平衡条件是 r × 0.8Q × α = D。代入得到 **0.8034%** 和 **0.8033%**，两边几乎完全相同。再乘平均输入 98.44K，约 **791 输出 tokens/请求**。这是「表内近似平衡」反推的结构，不是公开的实际平均输出，也不说明两侧收到逐请求完全相同的 trace。

举例：请求、输出与每个未命中位置的平均成本不变，命中从 97.2% 下滑到 95% 时，P 端需重算的量变为 **1.79 倍**。如果原来按 80% 规划，相同 P 池对应 **143%** 的简化需求；若仍留 20% 余量，950DT 的 P:D 就要从 1.24:1 增到约 **2.21:1**。因此，高复用 agent 流量的 P:D 不能借给低复用的 RAG 或新会话流量。这个推算假设未命中单位成本不变，且没加入缓存 I/O 或排队变化，不是外推实测。

### 6.3 MFU：先算模型 FLOPs，再选分母

在接近 98K 上下文的参考输入下，用公开配置重建模型计算量：**Prefill 约 19.45 GFLOP/未命中位置，Decode 约 38.05 GFLOP/目标模型验证行**。以表中吞吐代入，按混合精度分档估算，950DT 的 P/D 约 **48–64% / 42–55%**，GB200 候选约 **25–33% / 18–23%**。D 基准假设每提交一个输出平均要执行 1.5 条目标行。以下是**情景估算，不是线上 profiler**。

#### 算一行：MoE、Attention、Indexer 分开

用 1017 的[公开配置](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/blob/main/config.json)、DeepInfer 的 [FLOPs 估算器](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/csrc/engine/flops_estimator.hpp)和 [HF 配置映射](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/hugging_face/config.py)建模。取一条长 98,440 的**合成**请求：P 有 2,756 个未命中位置，consumer 只跑尾部 140 个位置，暂不加 SWA miss 的额外 replay；D 的当前位置约 98K。

- **MoE：**每层每行 2 × 3 × 5120 × 2304 × (6+1) = **0.49545 GFLOP**。3 是 SwiGLU 的 gate/up/down 三个矩阵，6+1 是路由/共享专家数；P 每新行平均摊到 20 + 20×140/2756 ≈ 21.02 层，D 是 40 层。
- **主 Attention：**QK 和 AV 合计每 query-key 对 4 × 64 × 512 = **131,072 FLOP**。P producer 中 18 层使用至多 512 个压缩条目，20 层用至多 128 个滑窗条目；D 中是 35 层压缩 Attention 加 40 层滑窗，**共享 KV 存储不等于共享每层 query 计算**。
- **Indexer：**每配对 2 × 32 × 128 = **8,192 FLOP**。层 2/8/14 扫半长；层 20 扫全长找候选；24/28/32/36 只扫最多 2048×8 = 16,384 个候选位置。P 下，层 20 及以后只记尾部 query，但写压缩 KV 的投影仍要覆盖新后缀。

| 目标模型，GFLOP/位置 | Prefill 未命中位置 | Decode 验证行 |
| --- | ---: | ---: |
| MoE，含共享专家 | 10.41 | 19.82 |
| Attention 投影，含压缩和 indexer 投影 | 5.39 | 10.25 |
| 主 QK/AV + SWA | 1.62 | 3.22 |
| Indexer 的 QK | 1.26 | 2.55 |
| Engram 投影、router、mHC、LM head | 0.77 | 2.21 |
| **总计** | **19.45** | **38.05** |

敏感性：新后缀固定 2,756，从 64Ki 拉到 192Ki 上下文，P 约 **19.04→20.70 GFLOP/新行**，D 约 **37.38→40.06 GFLOP/目标行**。固定 98K，若只有 512 个新位置，P 升到约 **23.48**，因为尾窗开销摊到更少的新 token。线上平均长度和整体命中率不能唯一决定平均 FLOPs，仍需要两者的联合分布。本模型未计视觉、小算子、投机草稿和额外 cache replay。

#### 从位置数到每卡有效算力：区分输出和执行

P = 每 P 卡未命中 tok/s × 19.45G。D = 每 D 卡输出 tok/s × 38.05G × γ，γ 是目标验证行数/最终输出数。γ=1 是有用输出代理，不意味着关掉 DSpark 还能维持吞吐。官方离线图假设 3 草稿、4 行目标验证、3.25 token/步，γ≈1.23。如果固定 5 草稿、平均提交仍是 3.25，γ≈1.85。线上可变长验证没公开这两个量，以下取 **γ=1.5**，另扫 1.25–1.75。

| P / D 各自按单卡 | 950DT | GB200 情景 | HGX B200 情景 |
| --- | ---: | ---: | ---: |
| P 满载目标 FLOP/s | 0.506 PFLOP/s | 1.512 PFLOP/s | 1.512 PFLOP/s |
| D 有用输出代理，γ=1 | 0.282 PFLOP/s | 0.679 PFLOP/s | 0.679 PFLOP/s |
| D 目标执行账，γ=1.5 | 0.423 PFLOP/s | 1.018 PFLOP/s | 1.018 PFLOP/s |
| P / BF16 分母，日志等价口径 | 117% | 60% | 67% |
| D / BF16 分母，γ=1.5，日志等价口径 | 98% | 41% | 45% |
| **P 混合精度峰值时间占比** | **48–64%** | **25–33%** | **28–37%** |
| **D 混合精度峰值时间占比，γ=1.5** | **42–55%** | **18–23%** | **20–25%** |

**117% 不代表超峰值。** [DeepInfer 的设备定义](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deep_cluster/hardware/device.py#L148-L160)给 Ascend 的 BF16 分母为 432 TFLOP/s，NVIDIA major 10 按 Arm/x86 host 取 2,500/2,250 TFLOP/s。[日志](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/engine/stats_logger.py)却对各精度 FLOPs 等权求和，计被拒的目标行、不计 draft，因此 0.506/0.432 ≈117%。表内不是从生产环境取得的日志。

混合精度用 **Σ(分项 FLOP/s ÷ 对应假设峰值)**：主 QK/AV 以 BF16 计，少量 router/mHC、LM head 也保守放到此档；投影/Indexer 等以 FP8 档近似；**MoE 整体**扫 FP8 同速到 2×FP8 两端。[MegaMoE 代码](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/model_executor/models/v4_modules/mlp.py)可见 FP8 激活 + FP4 权重路径，不能直接把 W4A8 当原生 W4A4，也不能把 KV 的 FP4 存储当 Attention 的 FP4 算力。950DT 用 0.432/0.865 PFLOP/s 工程基线（FP8 以 432 档约 2×建模）；若按[华为公开的系列理论规格](https://www.huawei.com/en/news/2025/9/hc-xu-keynote-speech)改用 FP8/FP4 1/2 PFLOP/s、保留 432 的 BF16 锚点，P 约 **43–57%**、D 约 **38–49%**。GPU 按厂商 dense 规格：GB200 2.50/5.00，HGX B200 2.25/4.50 PFLOP/s。[GB200 规格](https://www.nvidia.com/en-us/data-center/gb200-nvl72/) · [HGX 规格](https://www.nvidia.com/en-sg/data-center/hgx/)

D 若把 γ 从 1.25 扫至 1.75，950DT 混合精度情景约 **35–64%**，GB200 约 **15–27%**。串行等效的峰值时间账不等于矩阵单元实测忙时；不应由此断言哪一项内核一定更高效。P 使用表中满载吞吐；收入模型的 80% 只能当规划场景，如按它计算整池的 P 有效供给，可再乘 0.8。

### 6.4 MBU：分开权重、KV、激活三笔账

![Decode HBM 流量图：每步读取专家权重和索引/主 KV，叠加激活和验证行工作区，以步频换算带宽]({{ '/assets/deepinfer-decode-mbu-data-flow.svg' | relative_url }})

这里 MBU = 估计 HBM 读写总字节/s ÷ 标称 HBM 带宽（950DT **4 TB/s**、GB200 **8 TB/s**，十进制），不把 NVLink/URMA、PCIe 或 SSD 的链路速率算进来。

**Decode 每步的三项：**

1. **权重。** MXFP4 每参数约 0.5 B 数据加 1/32 B scale。单专家 3×5120×2304×(0.5+1/32) ≈ **18.80 MB**；用离线 EP64 + 64 冗余参考，40 层×7 槽/rank，路由专家约 **5.26 GB/卡**。加上复制的 Attention/shared expert/LM head、草稿等，设 **12 GB/步**有效权重读取，扫 10–16 GB/步。它不是静态显存占用，是否读满和重读由路由及 tile 决定。
2. **KV。** 按 [cache 布局](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/worker/cache_engine.py)，每条 index K / FP4 主 KV / MXFP8 SWA 各 **68 / 288 / 528 B**。L=98,440 时，单 query 的逻辑层访问：Indexer (3×L/2 + L + 4×16384)×68 ≈ **21.19 MB**；主 KV 35×512×288 ≈ **5.16 MB**；SWA 40×128×528 ≈ **2.70 MB**；合计 **29.06 MB/序列**。多验证行之间可复用，跨层和 kernel 也可能重读，基础场景设每序列每步的有效 HBM 字节为该逻辑量的 **1.5×**，扫 1–3×，不是已测放大，也不是理论上下界。**890 B/token** 是全局 KV 的存储密度，由 (3/2+1)×(288+68) 得到；98K 约 87.6 MB/序列，和每步读了多少是两个问题。
3. **激活与工作区。** 每条执行行留 **3 MB**，扫 1–6 MB，代表投影与 mHC 中间量、索引暂存、专家搬运在 HBM 的部分。融合越深，重复访存可以越少；这一项没公开计数器。

设每步提交 **τ=3.25**，则 950DT / 对照是 **42.43 / 73.51 step/s**（单流速度÷τ），等效 **53.7 / 74.7 流/rank**（每卡输出÷单流速度）。D 的公式是：步频×权重 + (每卡输出÷τ)×每流 KV×倍率 + 每卡输出×γ×每行激活。950DT 中值为 **0.509 + 0.099 + 0.033 ≈ 0.642 TB/s**；GB200 为 **0.882 + 0.239 + 0.080 ≈ 1.202 TB/s**。这要求单流与汇总速度能近似对应同一稳态，所得流数不是硬件实测并发。

**Prefill 按新行数摊销权重，按 query 复用摊销 KV。** 参考离线 EP8/EP4，producer 路由专家约 **19.55/39.11 GB/卡**，包含每 rank 4/8 个冗余槽。加其他权重和一部分 consumer 后，例子用 **32/64 GB/步**除以 **8,192 新行/rank/步**。索引、主 KV、SWA 暂按 **32/8/32** 条 query 复用，每新行的参考 KV 读为 3×(L−2756/2)/2×68/32 + 18×512×288/8 + 20×128×528/32 ≈ **0.683 MB**，再留 3 MB/行给激活。上述每行字节乘未命中 tok/s，即 **0.198/0.894 TB/s**。作为量级比较，假设所有命中块只从外存搬一次，满载总输入率×97.2%×890B 对应 **0.80/2.40 GB/s/P 卡**的逻辑 KV 写入，未叠加进表，也不是 3FS 或链路实测。

| HBM 建模场景 | 950DT，4 TB/s | GB200，8 TB/s |
| --- | ---: | ---: |
| P 中值带宽 / MBU | 0.198 TB/s / **4.9%** | 0.894 TB/s / **11.2%** |
| P 轻/重访存组合 | 0.086–0.395 TB/s / 2.1–9.9% | 0.408–1.787 TB/s / 5.1–22.3% |
| D 中值带宽 / MBU | 0.642 TB/s / **16.0%** | 1.202 TB/s / **15.0%** |
| D 轻/重访存组合 | 0.408–1.219 TB/s / 10.2–30.5% | 0.749–2.338 TB/s / 9.4–29.2% |

P 轻/重设定：新行批量 16,384/4,096；索引/主 KV/SWA 复用 64/16/64 与 16/4/16；激活 1/6 MB/行，权重不变。D 轻/重设定：τ 4/2.5，权重 10/16 GB/步，KV 倍率 1/3，γ 1.25/1.75，激活 1/6 MB/行。这些是可替换参数的压力测试，不是置信区间；事务放大、具体 layout、草稿 KV 等未单独校准。

**整步只有 16% MBU，也可能是某段访存卡住。** 950DT 参考一步 23.6 ms；若 12 GB 权重集中在 5 ms 读，那个阶段就是 **2.4 TB/s（60% 标称）**，其余时间还可能花在 A2A、同步、调度或其他算子。vLLM 的[独立 GB200 剖面](https://vllm.ai/blog/2026-10-23-deepseek-v41-flash-pd-wide-ep#decode-scaling-wide-ep-and-balancing-experts-with-eplb)也见到 DEP4→DEP32 时 MegaMoE 13.4→6.0 ms，其余路径仍约 10 ms。优先测 **MoE kernel 的 HBM bytes/time、每层最慢 rank 的 A2A+等待、实际 τ/γ**，不要把整步平均余量当成可直接兑现的吞吐。

### 6.5 SM100 形态：Decode 首选按 GB200 NVL72 建模

| 候选 | 与证据的匹配与局限 |
| --- | --- |
| **GB200 NVL72** | CUDA CC **10.0**；72 GPU 单 NVLink 域，能部署离线参考的 EP64；Grace Arm，8 TB/s HBM/GPU，FP8 dense 5 PFLOP/s。**Decode 的首选工作假设** |
| **HGX/DGX B200** | CC **10.0**；8 GPU 单节点，FP8 dense 4.5 PFLOP/s。**Prefill 很合理**；八个 8 卡节点虽可组成 64 GPU，却需跨 scale-out，不能解释离线图明确的单 scale-up 域 |
| **GB300 NVL72 / B300** | CC **10.3**，严格说是 SM103；NVL72 可容纳 EP64。若团队只是用“NVIDIA major 10”作宽口径，软件不能排除。适合作备选，而非默认给生产对照套上 Blackwell Ultra 数字 |

- **官方明说了什么：**Q&A 把 $47.5/卡时标为 SM100。[NVIDIA CC 表](https://developer.nvidia.com/cuda/gpus)将 B200/GB200 放在 10.0、B300/GB300 放在 10.3；但 [DeepInfer 辅助函数](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deep_cluster/hardware/device.py#L148-L160)只判断 GPU major==10，并用主机 Arm/x86 选分母，不是线上设备识别记录。
- **拓扑最有判别力：**[DeepInfer 离线基准](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/README.md#performance-benchmarks)P=4、D=64，每个组在一个 scale-up 域。[NVIDIA 机架指南](https://docs.nvidia.com/dgx/dgxgb200-user-guide/dgxgb200-user-guide.pdf)给 GB200 NVL72 是一个 72 GPU NVLink 域。**64 是加入 EP communicator 的逻辑 rank 数，不是物理机架卡数**；另外 8 卡怎么用，资料没说。
- **外部复测是旁证：**10 月 [vLLM 独立复测](https://vllm.ai/blog/2026-10-23-deepseek-v41-flash-pd-wide-ep#compared-to-deepinfer)在 GB200 上按相近配置（131K、nextn=3）测早期 DeepInfer 的 Decode 曲线，8–256 batch 各点吞吐约 6% 内；同文用 GB300 做了另外的整机架 AgentX 实验。这只验证了可行性和数量级，不能确认 12 月生产机器身份。
- **一套可落地的 1:1 示意：**D 在一个 NVL72 域内取 64 rank（例如 16 个四 GPU tray 上的 rank）；P 另配 64 张逻辑配额，可用 8 台 B200 8 卡服务器，每台两个 EP4，或用另一组 GB200。D 专家 A2A 留在 NVLink 域；P→D 走跨池网络传 KV。不是 1 个机架塞 36P+36D，也不是 DeepSeek 实际 BOM。要定案，最值钱的是 **线上 P/D 各自的 PCI Device ID、GPU SKU、每组 NVLink 域与 rank 列表**。


**建议按三组实验拆差距：**

1. **锁请求负载。** 回放同一批匿名 trace 或控制生成的等形请求，按 16K/64K/128K/256K、冷/部分/热命中、输出长度和工具回合分桶；固定 checkpoint、量化、精度容差和 SLO，同时记录被限流、失败的请求。不要用均值掩掉全冷长文。
2. **锁延迟再比效率。** 比如先约定 TTFT P90≤500ms，再按相同 TBT P99 画每全池卡的输出 goodput 曲线。P 分开报哈希查找、3FS 读、H2D、encoder/consumer 和 P→D；D 分开报 HBM 字节、每步 MoE A2A 最慢 rank、接受长度、排队与 CPU 空窗。对 EP64/EP128 和长上下文带来的约束独立扫点。
3. **最后扫 P:D 与成本。** 把 hit rate、输出/输入比、存储并发峰值作为输入，按 SLO 扫 P:D、存储、读放大与容灾余量，输出有效 token/元、token/J 及每请求成本。高缓存复用且只受 P 限制时，先验证前缀 I/O 和调度；在 Decode 忙、单流够快但每卡产出低时，先看并发、专家负载和每步已提交 token，不能只追最高单流 tok/s。

**这份更新最有价值的证据，是把两个平台的生产单点和开源引擎放在一起。** 950DT 的 277ms 与 137.9 tok/s 是达到的一组交付指标；对照侧在同表仍有 2.41 倍 Decode 卡吞吐和约 2.70 倍含 P 卡的输出密度。哪部分来自硅片、拓扑、缓存/调度和负载选择，需要下一轮受控测试才能分开。

延伸阅读：[DeepSeek 与昇腾上游栈]({{ '/2026/11/27/deepseek-ascend-upstream-stack/' | relative_url }}) · [MoE EPLB 如何测量、派发和搬迁]({{ '/2026/11/30/moe-eplb-measure-dispatch-migrate/' | relative_url }}) · [DSpark 草稿 KV 如何逐层变成可用状态]({{ '/2026/12/01/dspark-draft-kv-layerwise-ready/' | relative_url }})
