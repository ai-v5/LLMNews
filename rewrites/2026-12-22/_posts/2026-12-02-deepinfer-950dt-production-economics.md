---
title: "DeepSeek 线上推理拆账：950DT 的 277ms、137.9 tok/s 和 117.9 元/卡时从哪来"
date: 2026-12-02T09:45:00+08:00
last_modified_at: "2026-12-22"
summary: "基于 DeepSeek 12 月 1 日披露的线上流量与 DeepInfer 代码更新，拆解 98K 前缀复用、宽 EP 与 DSpark 生成链路，并复算卡时收入、混合精度 MFU/MBU 情景和 SM100 机架形态。"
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
---

DeepSeek 公开了一组高缓存命中、长上下文真实业务的线上运行数据，同时合入了 DeepInfer 新代码。在两小时采样窗口里，950DT 跑出 277 ms 的 P50 首字、137.9 tok/s 单流输出和 7.409K tok/s 的 Decode 单卡汇总吞吐；对照平台分别是 205 ms、238.9 tok/s 和 17.84K tok/s。

单流体验的差距明显小于集群产出。按原表 P/D 配比把 Prefill 卡折算进去，950DT 每张计算卡输出约 3.31K tok/s，对照约 8.92K tok/s。950DT 已经能稳住交互式生产流量；但要靠同样规模的卡池扛起同等产量，还得另算一笔账。

## 1. 数据出处和这次到底更新了什么

- 传播链与观测窗口：首发于深度求索公众号 2026 年 12 月 1 日的[《DeepSeek 开源生产级昇腾推理代码：国产算力换挡提速》](https://mp.weixin.qq.com/s/8Y1J1SYx3F6qTCtIlD3pWg)。当时公众号原页无法直接读取，本文所有数值逐项核对自[同日报道](https://www.ithome.com/1/035/314.htm)附带的[公开发布图](https://img.ithome.com/newsuploadfiles/2026/12/baf94c87-238a-47e6-8368-968018ca2610.png)，观测窗口为北京时间 12 月 1 日 16:00–18:00。配图均为本文重绘。
- 代码锚点：DeepInfer 在 10 月 20 日开源时，README 就列了 Ascend 950 支持，性能曲线只给了 SM100。新版 README 落款 11 月 28 日，对应主线提交 [7008148](https://github.com/deepseek-ai/DeepInfer/commit/700814822b63fd04b73146b7deb346380cd90351) 推入时间为 12 月 1 日 19:03（北京时间）。这次升级集中在引擎和依赖，默认权重仍是 [V4.1 Flash-1017](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017)。图里没附两小时窗口的模型哈希、编译选项或内部二进制版本。
- 对照平台线索：发布图把另一侧标为「某竞品」。同一提交下的[官方部署 Q&A](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/doc/inference_deployment_qa.md) 给出了完全相同的 17.6 / 47.5 美元组合，分别对应 950DT-PC16 UBL128 和 SM100，是目前最硬的定位依据。具体 SKU、整机拓扑、各池 EP 配置和抽样策略未随图公开，机架形态留在第 6.5 节单独推演。
- 哪些是旧数字：[上一版官方 Q&A](https://github.com/deepseek-ai/DeepInfer/blob/a679bb86ce36e883a98a97733492b686e5b9a08e/doc/inference_deployment_qa.md) 已披露单集群 155 万亿 tokens/天和整体 38 美元/卡时。这次 155 万亿原样保留，只把整体卡时收入拆成分平台口径，因此 47.5 和 38 属于不同统计维度，没法直接相除算提速。日 token 总量涵盖汇总流量，未拆输入、命中、输出和卡数。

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

97.20% 平均输入缓存命中、98.44K 平均输入长度和 KV 不活跃保留超过 72 小时这三项在图上跨列展示，未分开列出两侧分布、尾部请求分桶和分位数样本量。表中 7.25 ms / 4.19 ms 是单流速度倒数换算的平均间隔；投机解码会成批提交，用户体感间隔会起伏，实际 TBT 分位数需另行实测。

### 929.6K 里真正重算的只有 2.8%

设总输入率为 Q，未命中率为 1−h，未命中输入率 C = Q × (1−h)。代入表内数值，950DT 是 26.03K / 929.6K = 2.800%，对照是 77.74K / 2.776M = 2.800%。全输入口径放大 35.7 倍，本质上是同一批流量换了分子，底层计算量没变。26.03K 统计的是混合线上流量里的未命中 token，算子同时还要读命中的历史前缀做注意力，属于典型高命中线上负载。

按 token 加权算（表内比值正好符合这一假设），97.2% 命中率下每条请求平均约 2,756 个未命中位置。TTFT 叠着排队、前缀匹配、KV 拉取、后缀计算、跨池交接和采样整条链路，单拿 2,756 除以卡上吞吐推不出 P50；线上这组快首字刻画的是高命中业务，98K 全冷输入得另跑基准。

## 3. 前缀命中后，数据还走什么路径

![DeepInfer Prefill 数据流：分词和前缀查找后，块 KV 从 3FS 搬入 HBM，SWA 从 RAM 读取或用 128 token 重建，最后交接给 Decode]({{ '/assets/deepinfer-online-prefill-kv-flow.svg' | relative_url }})

缓存分两类存放。请求进来先查哈希链元数据，命中的压缩主 KV 和索引 K 块从 3FS/SSD 异步读进主机共享内存，再搬上设备；短窗口 SWA 状态单独驻留主机 RAM，支持跨机拉取；正在跑的 block 和 state 放在 HBM。这套设计让活跃 Decode 全程在 HBM 上推进，无需逐 token 读 SSD。Decode 新产出、后面可能复用的块再异步写回。Q&A 举的 CUDA GDR 上卡路径对应 GPU 实现；昇腾 NPU 侧的搬运实现需按 NPU 栈单独确认。[缓存与存储架构](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/doc/inference_deployment_qa.md#kv-cache-storage)

SWA 丢了也不用推倒重算。原始块命中对齐 128 token 边界，并给尾窗和投机回退留余量，Q&A 给的上限是 L−134。比如 L = 1,024、块命中到 768：SWA 在位就直接算尾部 256 个位置；SWA 缺失就退回 640，重放 128 个位置重建滑窗，再接这 256 个后缀，已有块 KV 原封保留。窗口重放换来的是可控的近似重建，语义上不同于从头逐层重算。

架构本身放大了复用收益。CED 直接用 encoder 末层隐状态投影出 decoder 全局 KV，decoder 只需在尾窗补局部 SWA。技术报告给出了 552B backbone、Prefill/Decode 分别激活 8B/16B 参数，以及 890 B/token 的全局 KV（不含局部滑窗、页表和系统开销）。按 98.44K 算，光全局 KV 每条请求约 87.6 MB。Q&A 的 GPU 参考配置给出每 8 GPU 约 400 Gbps 互连预算；独立存储服务器建议配 20×30.73 TB SSD，至少 40 GB/s 读、5 GB/s 写，折合每 GPU 约 14.4 TB 逻辑盘容量。这组配置供工程规划参考，950DT 线上机组的实际 BOM 和流量另当别论。[模型技术报告](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash/blob/main/DeepSeek_V41_Tech_Report.pdf) · [部署 Q&A](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/doc/inference_deployment_qa.md#cluster--storage)

调度按代价切块，避免按长度硬凑。线上按上下文分桶，Prefill 调度器拿着已算前缀 c 和新块 q 拟合步耗时 cost(q,c)，反解剩余时间预算内能塞下的最大 chunk。共享 KV 存储和计算解耦后，任何引擎都能复用前缀，省掉为了追缓存命中把请求死压到同一台机器的问题。Decode 同时配平活跃请求数和 KV 总长度。如果你在复现这套架构，建议把“前缀可命中”和“数据赶在首字前搬完”拆成两个指标盯。

## 4. Decode 的 7,409 和 137.9 取决于什么

![DeepInfer Decode 数据流：DSpark 草稿和置信度分配验证预算，目标模型读 KV、分发 token 给专家并聚合，验证后仅提交接受的前缀]({{ '/assets/deepinfer-online-decode-verification-flow.svg' | relative_url }})

Attention 走 DP，MoE 走宽 EP。DP rank 各自读名下序列的 KV；MoE router 分发 token，跨 rank dispatch 后做 grouped GEMM，再 combine 回原 rank。宽 EP 把专家权重摊到更多卡上，让更多序列共用同一批专家，权重读成本大幅摊薄。代价是多对多通信和慢 rank 屏障，EPLB 把热点专家复制到多个 rank，缩短重路由后的每步等待。Q&A 的 GPU 参考区间是 P 用 EP2–8、D 用 EP64–128；公开的 Decode EP64 新离线曲线标明 384 个专家加 64 个冗余槽，平均每 rank 7 个槽（不含 shared expert）。两小时线上各池的精确 EP 配置未随图披露。

DSpark 用来砍掉每步里的无效验证。草稿吐出候选后，Confidence Head 估每个位置的接受前景。远端候选要想派上用场，前面所有位置得先通过，所以预算分配看的是整条前缀的联合通过率。目标模型批量验证，如果示意里的 A、B 通过而 C 被拒，就只提交已接受前缀和按目标分布抽出的纠正 token，C、D 状态直接丢弃。在 Q&A 的 Open-PerfectBlend 实验里，60 seq/rank 把固定验证 5 个改为平均 3.58 个候选，平均接受长度 3.30→3.21，按 EP64/DP64 剖面推算吞吐提升 +5.4%；掉到 16 seq/rank 时反而跌 −1.5%。这组数据刻画的是高并发和低并发的收益反转，来自离线实验与模型推算，线上 950DT 自身没有单独披露 DSpark 消融。

三个核心指标各管一摊。稳态下每卡输出约等于「活跃序列 × 每步实际提交数 × 步频」。用每 D 卡吞吐除以单流速度，得到 53.7 / 74.7 条等效并行流。这是稳态下的诊断参考值；真要拆开算并发、HBM、通信和投机接受率各自的贡献，端到端对比必须补齐 TBT/TPOT P50/P99、掉线重试、并发分布、上下文分段以及候选接受和提交分布。

## 5. 代码改了什么，哪些还没开源

| 改动层 | 在 12 月 1 日代码里能看到什么 | 优先验证什么 |
| --- | --- | --- |
| 稀疏 Attention | 原生 DeepSelect 接入 indexer 的 Top-K，主 KV 写入走融合归一化/旋转/转型；部分投影走 FP8 einsum 输出，受量化 granularity 与 clamp 条件约束。[索引](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/model_executor/models/v4_modules/index_attn.py) · [Attention](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/model_executor/models/v4_modules/attn.py) | Top-K 索引行为、实际 HBM 字节、融合后 kernel 数与长序列 P99 |
| MoE/残差及专家搬迁 | README 列出 Mega Gate、Mega-MHC，并更新 DeepGEMM-Ascend、DeepEP-Ascend 等子模块；NPU 的 EPLB 权重搬迁使用 SHMEM UDMA 专用流，可与本地 copy 和下一层规划重叠。[搬迁后端](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/model_executor/eplb/shuffle_ops.py) | 将每步 token A2A 与低频 expert weight shuffle 分开记账；看最慢 rank、带宽利用和搬迁尖峰 |
| 内存、调度与复现 | 共享内存支持 hugepage 路径；runtime 尝试将 CPU 后处理跟下一次 forward 叠加，最终 Prefill chunk 的采样可直接交接 Decode；Ascend 增加 batch-invariant 与固定种子的 deterministic 路径，后者的 README 配置会关闭可变长度 MTP 验证。[共享内存](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/shared_memory.py) · [README](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/README.md) | 尾包、abort 下 KV 正确性，数值复现模式与最大吞吐模式分别测 |

开源的是生产引擎本体，搭建完整线上服务还得自备外围组件。README 明确把完整 KV 系统、VE/P/D 解耦服务层和 P/D 间 DP 副本负载均衡列在未随仓交付的范围。运行公开代码需要 Ascend/aarch64 和 CANN 9.3，依赖按提交锁定。生产数据未拆分单项优化收益和每请求 profiler。想先在昇腾上跑通一套参考链路，可以去看 [vLLM Ascend 的 V4.1 Flash 配方](https://docs.vllm.ai/projects/ascend/en/latest/tutorials/models/DeepSeek-V4.1-Flash.html)：它提供 DP8/TP1/EP8 的 1P1D 示例，带 DSpark、MegaMoE 和 Mooncake，属于另一套软件栈和部署规模，适合工程对照。

### 离线曲线怎么和线上对表

[该提交下的 sweep 方法](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/examples/README.md#sweeps-and-pareto-curves)固定 131,072 上下文：P 用 SM100 EP4、Ascend EP8，D 统一 EP64。从官方图读数，64 请求/rank 的 D 点在 950 上约 8.4K/131 tok/s，在 SM100 上约 18.0K/281 tok/s（单卡汇总 / 单用户）。

读图时要对齐口径：P 曲线横轴是单步时延，线上 API TTFT 还要加上排队和搬运；D 曲线的输出率按实测步频乘 3.25 token/步折算（3 个草稿、假设 75% 接受率）。加上离线与线上在样本构造、D 批量、KV 层级以及故障抢占上差异很大，这两小时的两个运行点只代表当下流量下的局部表现，离线峰值和线上单点各有各的用途。

## 6. 收入、P/D 配比和利用率三笔账

### 6.1 复算 117.9 元/卡时：收入账而非毛利

令 C 为每 P 卡未命中 tok/s，Q 为含命中的总 tok/s，D 为每 D 卡输出 tok/s，r 为 P/D 卡数比。按表内单价和 80% P 负载复算：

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

命中 token 单价只有未命中的 1/50，体量却是约 34.7 倍，仍撑起输入收入的约 41%。式中的 80% 是 P 侧规划负载假设，Decode 侧直接取表内满载输出；「闲时」指 API 报价档位。这组数字算的是理想折算收入，未扣账单折扣、故障与空转损耗、折旧、电力、网络、存储和 vision encoder 卡数。把相同工作负载下的折算收入视作产出代理，950DT 全口径每计算卡时成本压到对照的 37% 以内，单位产出成本就基本持平。

### 6.2 P/D 配比背后的流量守恒

在两端效率固定、输入输出稳态的简化模型里，设 α 为每输入 token 对应的输出 token 数，平衡条件是 r × 0.8Q × α = D。代入两边得到 0.8034% 和 0.8033%，几乎完全重合；乘上 98.44K 平均输入，对应约 791 输出 tokens/请求。这是用表内近似平衡反推的结构比例，实际输出均值和双侧 trace 细节未公开。

配比对命中率非常敏感。固定请求、输出和单未命中位置成本，如果命中率从 97.2% 滑到 95%，P 端重算量立刻跳到 1.79 倍。原来按 80% 规划的 P 池要扛 143% 负载；如果想保住 20% 余量，950DT 的 P:D 得从 1.24:1 拉到约 2.21:1。真切到低复用的 RAG 或新会话流量时，缓存 I/O 和排队放大还会推高压力，高复用 agent 业务的 P:D 没法直接照搬。

### 6.3 MFU：先算模型 FLOPs，再选分母

按接近 98K 上下文的参考请求建模：Prefill 每未命中位置约 19.45 GFLOP，Decode 每条目标验证行约 38.05 GFLOP。代入表内吞吐，按混合精度分档做情景拆算，950DT 的 P/D 约 48–64% / 42–55%，GB200 候选约 25–33% / 18–23%（D 基准假设平均每提交 1 个输出执行 1.5 条目标行）。

#### 算一行：MoE、Attention、Indexer 分开记账

参数取自 1017 [公开配置](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/blob/main/config.json)、DeepInfer [FLOPs 估算器](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/csrc/engine/flops_estimator.hpp)和 [HF 配置映射](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/hugging_face/config.py)。构造一条 98,440 长的合成请求：P 侧 2,756 个未命中位置，consumer 只跑尾部 140 个位置（不含 SWA miss 额外 replay）；D 侧当前位置约 98K。

- MoE：每层每行 2 × 3 × 5120 × 2304 × (6+1) = 0.49545 GFLOP（3 是 SwiGLU 的 gate/up/down，6+1 是路由加共享专家）。P 每新行平均摊 20 + 20×140/2756 ≈ 21.02 层，D 跑满 40 层。
- 主 Attention：QK 和 AV 合计每对 4 × 64 × 512 = 131,072 FLOP。P producer 有 18 层读至多 512 个压缩条目、20 层读至多 128 个滑窗条目；D 有 35 层压缩 Attention 加 40 层滑窗。共享 KV 存储省的是容量，每层 query 计算照跑不误。
- Indexer：每对 2 × 32 × 128 = 8,192 FLOP。层 2/8/14 扫半长，层 20 扫全长找候选，层 24/28/32/36 只扫至多 2048×8 = 16,384 个候选位置。P 从层 20 起只算尾部 query，但写压缩 KV 的投影仍覆盖整段新后缀。

| 目标模型，GFLOP/位置 | Prefill 未命中位置 | Decode 验证行 |
| --- | ---: | ---: |
| MoE，含共享专家 | 10.41 | 19.82 |
| Attention 投影，含压缩和 indexer 投影 | 5.39 | 10.25 |
| 主 QK/AV + SWA | 1.62 | 3.22 |
| Indexer 的 QK | 1.26 | 2.55 |
| Engram 投影、router、mHC、LM head | 0.77 | 2.21 |
| **总计** | **19.45** | **38.05** |

看敏感性：固定 2,756 个新后缀，把上下文从 64Ki 拉到 192Ki，P 从约 19.04 涨到 20.70 GFLOP/新行，D 从 37.38 涨到 40.06 GFLOP/目标行。固定 98K 上下文但新后缀缩到 512 个位置，P 会升到约 23.48，因为尾窗成本摊到了更少的新 token 上。估算平均 FLOPs 需要上下文长度和命中率的联合分布；上述拆算只覆盖主干目标模型，视觉、小算子、投机草稿和额外 cache replay 另算。

#### 从位置数到每卡有效算力

计算式为 P = 每 P 卡未命中 tok/s × 19.45G，D = 每 D 卡输出 tok/s × 38.05G × γ（γ 是目标验证行数除以最终输出数）。γ=1 衡量的是纯有效输出；如果真关掉 DSpark，步频和并发也会跟着变。离线图假设 3 草稿、4 行验证、提交 3.25 token/步，γ≈1.23；若固定 5 草稿而提交仍是 3.25，γ≈1.85。线上可变长验证没披露这两个数，下面取 γ=1.5 作基准，并扫 1.25–1.75。

| P / D 各自按单卡 | 950DT | GB200 情景 | HGX B200 情景 |
| --- | ---: | ---: | ---: |
| P 满载目标 FLOP/s | 0.506 PFLOP/s | 1.512 PFLOP/s | 1.512 PFLOP/s |
| D 有用输出代理，γ=1 | 0.282 PFLOP/s | 0.679 PFLOP/s | 0.679 PFLOP/s |
| D 目标执行账，γ=1.5 | 0.423 PFLOP/s | 1.018 PFLOP/s | 1.018 PFLOP/s |
| P / BF16 分母，日志等价口径 | 117% | 60% | 67% |
| D / BF16 分母，γ=1.5，日志等价口径 | 98% | 41% | 45% |
| **P 混合精度峰值时间占比** | **48–64%** | **25–33%** | **28–37%** |
| **D 混合精度峰值时间占比，γ=1.5** | **42–55%** | **18–23%** | **20–25%** |

为什么日志等价口径会算出 117%？看源码就知道：[DeepInfer 设备定义](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deep_cluster/hardware/device.py#L148-L160)给 Ascend 设的 BF16 分母是 432 TFLOP/s，NVIDIA major 10 按 Arm/x86 主机分别是 2,500 / 2,250 TFLOP/s；[stats_logger](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/engine/stats_logger.py) 把各精度 FLOPs 等权相加，算进被拒的目标行、不算 draft。低精度算子折算进 BF16 分母，自然得出 0.506/0.432 ≈ 117%。

混合精度改成 Σ(分项 FLOP/s ÷ 对应假设峰值)：主 QK/AV 以及体量小的 router/mHC、LM head 按 BF16 算，投影和 Indexer 按 FP8 档估算，MoE 整体从 FP8 同速扫到 2×FP8。[MegaMoE 代码](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/model_executor/models/v4_modules/mlp.py)走的是 FP8 激活 + FP4 权重（W4A8），按自身精度档位记账；KV 的 FP4 存储省的是容量与带宽，Attention 计算本身仍在 BF16/FP8 上执行。950DT 基线取 0.432 / 0.865 PFLOP/s（FP8 按 432 档约 2× 建模）；换成[华为公开的系列理论规格](https://www.huawei.com/en/news/2025/9/hc-xu-keynote-speech)（FP8/FP4 为 1 / 2 PFLOP/s、保留 432 BF16 锚点），P 约 43–57%、D 约 38–49%。GPU 取厂商 dense 规格：GB200 为 2.50 / 5.00，HGX B200 为 2.25 / 4.50 PFLOP/s。[GB200 规格](https://www.nvidia.com/en-us/data-center/gb200-nvl72/) · [HGX 规格](https://www.nvidia.com/en-sg/data-center/hgx/)

把 D 侧 γ 从 1.25 扫到 1.75，950DT 混合精度情景落在约 35–64%，GB200 落在约 15–27%。这套串行等效占比反映整卡离各精度理论峰值的距离；要定位单个内核快慢，还得拉算子级 profiler。表内 P 按满载吞吐计；如果要套收入模型的 80% 规划场景算整池有效 P 供给，再乘 0.8。

### 6.4 MBU：拆开权重、KV、激活三笔账

![Decode HBM 流量图：每步读取专家权重和索引/主 KV，叠加激活和验证行工作区，以步频换算带宽]({{ '/assets/deepinfer-decode-mbu-data-flow.svg' | relative_url }})

这里把 MBU 定义为估计 HBM 读写总字节/s 除以标称 HBM 带宽（十进制：950DT 4 TB/s，GB200 8 TB/s），只看片上 HBM，单列于 NVLink/URMA、PCIe 和 SSD 链路之外。

Decode 每步有三笔访存：

1. 权重：MXFP4 每参数约 0.5 B 数据加 1/32 B scale。单专家 3×5120×2304×(0.5+1/32) ≈ 18.80 MB；按离线 EP64 加 64 个冗余槽参考，40 层 × 7 槽/rank，路由专家约 5.26 GB/卡。加上复制的 Attention、shared expert、LM head 和草稿等，基准取 12 GB/步有效权重读取（扫 10–16 GB/步）。这是单步流量估计，实际读满和重读比例取决于路由与 tile 策略。
2. KV：按 [cache 布局](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deepinfer/worker/cache_engine.py)，index K、FP4 主 KV、MXFP8 SWA 每条分别是 68 / 288 / 528 B。L=98,440 时，单 query 逻辑层访问为：Indexer (3×L/2 + L + 4×16384)×68 ≈ 21.19 MB，主 KV 35×512×288 ≈ 5.16 MB，SWA 40×128×528 ≈ 2.70 MB，合计 29.06 MB/序列。多验证行能复用，跨层和 kernel 又会重读，基准给每序列每步有效 HBM 字节取逻辑量的 1.5×（扫 1–3× 作压力测试）。890 B/token 来自 (3/2+1)×(288+68)，衡量的是全局 KV 存储密度（98K 约 87.6 MB/序列），和每步读多少字节是两笔账。
3. 激活与工作区：每执行行留 3 MB（扫 1–6 MB），覆盖投影、mHC 中间量、索引暂存和专家搬运落到 HBM 的部分。算子融合越深，重复访存越少；这一项没有公开计数器。

假设每步提交 τ=3.25，用单流速度 ÷ τ 得到 950DT / 对照步频约 42.43 / 73.51 step/s；用每卡输出 ÷ 单流速度得到等效并行流约 53.7 / 74.7 流/rank。D 侧带宽 = 步频×权重 + (每卡输出÷τ)×每流 KV×倍率 + 每卡输出×γ×每行激活。中值下，950DT 是 0.509 + 0.099 + 0.033 ≈ 0.642 TB/s，GB200 是 0.882 + 0.239 + 0.080 ≈ 1.202 TB/s。这套换算基于单流和汇总处于同一稳态的前提，流数用作量级诊断。

Prefill 按新行数摊权重、按 query 复用摊 KV。参考离线 EP8/EP4，producer 路由专家约 19.55 / 39.11 GB/卡（含每 rank 4 / 8 个冗余槽）。加上其他权重和部分 consumer，示例用 32 / 64 GB/步除以 8,192 新行/rank/步。索引、主 KV、SWA 按 32 / 8 / 32 条 query 复用，每新行参考 KV 读取为 3×(L−2756/2)/2×68/32 + 18×512×288/8 + 20×128×528/32 ≈ 0.683 MB，再加 3 MB/行激活。乘以未命中 tok/s 得到 0.198 / 0.894 TB/s。作为量级旁证，如果所有命中块从外存只搬一次，总输入率×97.2%×890B 约合 0.80 / 2.40 GB/s/P 卡的逻辑 KV 写入（未计入下表）。

| HBM 建模场景 | 950DT，4 TB/s | GB200，8 TB/s |
| --- | ---: | ---: |
| P 中值带宽 / MBU | 0.198 TB/s / **4.9%** | 0.894 TB/s / **11.2%** |
| P 轻/重访存组合 | 0.086–0.395 TB/s / 2.1–9.9% | 0.408–1.787 TB/s / 5.1–22.3% |
| D 中值带宽 / MBU | 0.642 TB/s / **16.0%** | 1.202 TB/s / **15.0%** |
| D 轻/重访存组合 | 0.408–1.219 TB/s / 10.2–30.5% | 0.749–2.338 TB/s / 9.4–29.2% |

这组上下限是可替换参数的压力测试范围：P 轻/重取新行批量 16,384 / 4,096，索引/主 KV/SWA 复用 64/16/64 与 16/4/16，激活 1 / 6 MB/行，权重不变；D 轻/重取 τ 为 4 / 2.5，权重 10 / 16 GB/步，KV 倍率 1 / 3，γ 为 1.25 / 1.75，激活 1 / 6 MB/行。事务放大、具体 layout 和草稿 KV 留待硬件实测校准。

整步只有 16% MBU，局部阶段照样可能堵在访存上。950DT 参考一步耗时 23.6 ms；如果 12 GB 权重扎堆在 5 ms 内读完，这段突发就需要 2.4 TB/s（标称带宽的 60%），其余时间还分散在 A2A、同步、调度和其他算子上。vLLM 的[独立 GB200 剖面](https://vllm.ai/blog/2026-10-23-deepseek-v41-flash-pd-wide-ep#decode-scaling-wide-ep-and-balancing-experts-with-eplb)也看到了类似现象：从 DEP4 扩到 DEP32，MegaMoE 从 13.4 ms 降到 6.0 ms，其余路径仍停在约 10 ms。优化时会先把整步平均余量放一边，优先盯着 MoE kernel 的 HBM bytes/time、每层最慢 rank 的 A2A 等待和实际 τ/γ。

### 6.5 SM100 机架形态：Decode 优先按 GB200 NVL72 建模

| 候选 | 与证据的匹配与局限 |
| --- | --- |
| **GB200 NVL72** | CUDA CC **10.0**；72 GPU 单 NVLink 域，能部署离线参考的 EP64；Grace Arm，8 TB/s HBM/GPU，FP8 dense 5 PFLOP/s。**Decode 的首选工作假设** |
| **HGX/DGX B200** | CC **10.0**；8 GPU 单节点，FP8 dense 4.5 PFLOP/s。**Prefill 很合理**；八个 8 卡节点虽可组成 64 GPU，却需跨 scale-out，无法匹配离线图明确的单 scale-up 域 |
| **GB300 NVL72 / B300** | CC **10.3**，严格说是 SM103；NVL72 可容纳 EP64。软件按“NVIDIA major 10”宽口径判断时可兼容。适合作备选情景，拿到确切型号前沿用 GB200 基准 |

- 官方明说的：Q&A 将 $47.5/卡时标为 SM100。[NVIDIA CC 表](https://developer.nvidia.com/cuda/gpus)把 B200/GB200 归在 10.0，B300/GB300 归在 10.3。[DeepInfer 辅助函数](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/deep_cluster/hardware/device.py#L148-L160)只判断 `major==10` 再按 Arm/x86 主机选算力分母，起的是软件分档作用。
- 拓扑最有判别力：[DeepInfer 离线基准](https://github.com/deepseek-ai/DeepInfer/blob/700814822b63fd04b73146b7deb346380cd90351/README.md#performance-benchmarks)明确 P=4、D=64 且各自落在单 scale-up 域内。[NVIDIA 机架指南](https://docs.nvidia.com/dgx/dgxgb200-user-guide/dgxgb200-user-guide.pdf)里 GB200 NVL72 正是 72 GPU 单 NVLink 域。这里的 64 是加入 EP communicator 的逻辑 rank 数；机架物理卡数按 72 算，剩下 8 卡的用途文档没提。
- 外部复测作旁证：10 月 [vLLM 独立复测](https://vllm.ai/blog/2026-10-23-deepseek-v41-flash-pd-wide-ep#compared-to-deepinfer)在 GB200 上按相近配置（131K、nextn=3）跑早期 DeepInfer Decode 曲线，8–256 batch 各点吞吐差约 6% 以内；同一篇文章还用 GB300 跑了整机架 AgentX 实验。这印证了 GB200 跑出该曲线的可行性和数量级，12 月生产池的具体机型仍待确认。
- 一套能落地的 1:1 拓扑示意：D 在单个 NVL72 域内占 64 rank（例如取 16 个四 GPU tray）；P 另配 64 张逻辑卡，可以上 8 台 8 卡 B200 服务器（每台两个 EP4），或者另一组 GB200。D 的专家 A2A 留在 NVLink 域内，P→D 的 KV 走跨池网络。这套参考布局按每池独立扩展（不同于单机架混塞 36P+36D）。要彻底敲定机器身份，直接查线上 P/D 的 PCI Device ID、GPU SKU、NVLink 域和 rank 列表。

如果要进一步拆开两边差距，建议按三组实验推进：

1. 锁死请求负载。回放同一批匿名 trace 或构造等形请求，按 16K/64K/128K/256K、冷/部分/热命中、输出长度和工具回合分桶；固定 checkpoint、量化、精度容差和 SLO，连被限流和失败的请求一起记下来。别让均值盖住全冷长文。
2. 先锁延迟再比效率。约定统一门槛（比如 TTFT P90≤500ms），然后在相同 TBT P99 下画每全池卡的输出 goodput 曲线。P 分项报哈希查找、3FS 读、H2D、encoder/consumer 和 P→D；D 分项报 HBM 字节、每步 MoE A2A 最慢 rank、接受长度、排队与 CPU 空窗，并对 EP64/EP128 和长上下文约束单独扫点。
3. 最后扫 P:D 和成本。把 hit rate、输出/输入比、存储并发峰值当输入，按 SLO 扫 P:D、存储、读放大与容灾余量，输出有效 token/元、token/J 和每请求成本。高复用且只卡在 P 时，先查前缀 I/O 和调度；Decode 忙、单流够快但每卡产出低时，别急着追最高单流 tok/s，先排查并发、专家负载和每步已提交 token 数。

这份更新最大的价值，是把双平台的线上单点和开源引擎摆到了同一张桌上。950DT 跑出了 277 ms 与 137.9 tok/s 这组达标交付线；同表下对照平台仍有 2.41 倍 Decode 单卡吞吐和约 2.70 倍含 P 卡输出密度。接下来要搞清的，是这截差距里硅片、拓扑、缓存调度和业务流量各占多少——靠受控对照实验才能给出答案。

延伸阅读：[DeepSeek 与昇腾上游栈]({{ '/2026/11/27/deepseek-ascend-upstream-stack/' | relative_url }}) · [MoE EPLB 如何测量、派发和搬迁]({{ '/2026/11/30/moe-eplb-measure-dispatch-migrate/' | relative_url }}) · [DSpark 草稿 KV 如何逐层变成可用状态]({{ '/2026/12/01/dspark-draft-kv-layerwise-ready/' | relative_url }})
