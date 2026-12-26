---
title: "2 bit 存权重，4 或 8 bit 做矩阵乘：大模型低精度还能走多远？"
date: "2026-12-07T11:10:00+08:00"
summary: "从 MXCode 的单卡实测出发，拆开权重存储、FP4/FP8 数据流、训练收敛和工程选型。"
section: "explainer"
label: "模型量化"
tags: ["低精度", "量化", "推理", "训练系统"]
demo: false
sources:
  - title: "OCP MX 数据格式规范"
    url: "https://www.opencompute.org/documents/ocp-microscaling-formats-mx-v1-0-spec-final-pdf"
  - title: "MXCode v2：压缩权重与原生 FP4"
    url: "https://arxiv.org/html/2611.00403v2"
  - title: "Microsoft BitNet b1.58 2B4T 报告"
    url: "https://arxiv.org/html/2504.12285"
  - title: "E8-QAT v1"
    url: "https://arxiv.org/html/2610.27699v1"
  - title: "DeepSeek-V4 技术报告"
    url: "https://arxiv.org/html/2606.19348v1"
  - title: "原生 MXFP4 上的预训练"
    url: "https://arxiv.org/html/2605.09825"
  - title: "NVIDIA NVFP4 预训练"
    url: "https://arxiv.org/html/2509.25149"
  - title: "ParetoQ 极低位量化"
    url: "https://arxiv.org/html/2502.02631"
  - title: "QTIP 量化与内核"
    url: "https://arxiv.org/html/2406.11235"
editorial_version: v2
last_modified_at: '2026-12-26'
---


## 结论先说：2 bit 是下一档权重存储，不一定是下一档矩阵乘

**最值得投入的路线是「权重以约 2 bit/参数驻留，按 tile 还原成 FP4 或 FP8，再喂现有矩阵引擎」。** 已经有正面证据：[MXCode v2](https://arxiv.org/html/2611.00403v2) 把约 2 bit 的专家权重索引与原生 FP4×FP4 连起来，在单张 GB300 上跑了 Qwen3-235B。它不是原生 INT2，也不是把原生 FP4 上的每层计算提速一倍。FP8 出口值得做同权重的质量与吞吐对照，但没有从这篇论文找到同等条件的 W2→MXFP8 端到端实测，不能当成同样成熟的产品路径。

**训练则要分开：压冻结权重、压快照、用 QAT 练出可导出的 W2 模型，都有现实用途；2 bit 跑前向、反向、梯度和优化器更新，不是同一件事。** 当前更扎实的是 4 bit 前后向 GEMM 的混合精度实验，以及 2 bit 权重 QAT。没有找到公开可复现、与 FP8 同质量比较、足以外推到前沿大 MoE 的全链路原生 2 bit 训练证据。资料核对截至 2026 年 12 月 7 日；本文未在目标硬件复跑。

![两条路径：存储索引与矩阵乘操作数不是同一种格式]({{ '/assets/two-bit-weight-dataflow.svg' | relative_url }})

## 一、先把六个数字分清

| 口径 | 要问什么 | 工程含义 |
|---|---|---|
| 文件、SSD、网络 | 权重打包后实际多少字节？ | 只影响加载、传输和落盘；启动时若全部展开，稳态 HBM 不省 |
| HBM 驻留 | 每个量化张量含 scale、码本、outlier、对齐后几 bit/权重？ | 确定单副本放在哪些卡、给 KV 留多少、外存搬多少 |
| 矩阵乘输入 | 解码后的 W 与激活 A 分别是什么格式？ | W2 存储能接 FP4×FP4、FP8×FP8、FP16 路径或 INT8 路径；不等于原生 INT2 |
| 累加与输出 | 指令累加器、分块部分和、输出 cast 各是什么？ | 看指令和实际内核。FP4 输入并不表示 FP4 累加；例如 SM100 部分 block-scaled 浮点 MMA 指令使用 FP32 累加 |
| 可更新训练状态 | 主权重、梯度、优化器矩分别是什么精度？ | 决定训练显存、数值稳定性和收敛，不能用推理权重 bit 代替 |
| 推理状态 | KV 的 K/V、scale 和残留高精度窗口各是多少？ | KV2 与 W2 正交。KIVI 的 2-bit K 按通道量化、V 按 token 量化，不能据此称 W2A2 |

按 [MX 格式规范](https://www.opencompute.org/documents/ocp-microscaling-formats-mx-v1-0-spec-final-pdf)，MXFP4 是 E2M1 元素加每 32 个元素一个 E8M0 scale；MXFP8 是 8-bit 浮点元素，同样 32 个元素共享 scale。无填充时分别是 **4.25 和 8.25 bit/元素**。NVFP4 也用 E2M1，但常见块长为 16、scale 用 E4M3，还可能叠加张量级缩放，块内成本是 **4.5 bit/元素**，跟 MXFP4 得区分开算。[NVIDIA 格式说明](https://developer.nvidia.com/blog/introducing-nvfp4-for-efficient-and-accurate-low-precision-inference/) · [PTX 指令](https://docs.nvidia.com/cuda/parallel-thread-execution/index.html) · [KIVI](https://arxiv.org/abs/2402.02750)。

2 bit 本身也不是一个统一格式：

- **标量 INT2 或非均匀 2 bit。** 每个权重只有四个码。比如 32 权重共用一个 8-bit scale，就是 2.25 bit/权重；再加一个同宽零点变 2.50。离群值容易挤占码位。INT2 码并不能直接解释成 FP4 位模式。
- **三值。** BitNet 的 −1、0、+1，理论定长信息下界按每项 log₂3≈1.585 bit 理解；最直接四个权重塞一字节仍是 2 bit，实际模型含未量化层与元数据。它不是 IEEE FP2。
- **向量码本。** 一个 8-bit 索引挑 256 个四维向量之一，平均每权重 2 bit。四个数共同选择，不是每个数只有四个取值。一张 256×4 的 FP4 码本占 512 B；如果给一个 128×128 权重块共享，单码本就摊到 0.25 bit/权重，scale 还要另加。更复杂的码本查找、旋转、异常值残差，可能改善质量，也会增加数据路径开销。

## 二、推理的三条数据流

**路线 A：W2 索引 → W4 操作数 + A4 → 原生 FP4 GEMM。** 离线完成校准和码本设计；在线把压缩 tile 从 HBM 拉进片上缓冲，查表还原 E2M1 值并取回配套 block scale，激活走匹配量化路径，再交由矩阵引擎做 block-scaled 点积和归并输出。Decode 阶段我会优先在投影算子内直接重建 tile，省掉整张 FP4 矩阵写回。Prefill 里同一专家常命中多个 token，分批展开热点专家后接 grouped GEMM 可以摊薄解码开销，代价是多出一笔临时 HBM 空间和读写流量。

**路线 B：W2 索引 → W8 操作数 + A8 → 原生 FP8 GEMM。** 适合对激活精度敏感、硬件 FP8 吞吐强，或者 FP4 舍入误差占主因的层。若 W8 只是把同一份 W2 重建值用更宽格式无损表达，**不会找回压缩丢掉的权重信息**；收益主要来自 A8、scale 布局或直接用 FP8 码本重建得更准。后一种是换量化器，应该另列对照。FP4 权重加 FP8 激活不一定有对应原生指令：普通 FP8、MXFP8、混合位宽指令是不同后端；按 GPU/NPU SKU、算子、scale 布局与实际 kernel 校验，不要拿两个峰值相乘。公开实现也可能先解到 FP16/BF16、或者 INT8；这些是独立路径。

**路线 C：绕开浮点矩阵乘。** 三值可以在 CPU 上靠查表、整数 dot 和加减跑；在 GPU 上也能拆成位平面做若干二值点积，再移位加权。比如无符号 2×2 点积拆为四项，权重是 1、2、2、4，符号与零点另做修正。这个算法语义是 W2A2，但底层不是一条原生 INT2 MMA；打包、部分和归并与溢出范围都会影响结果。[APT-LLM](https://arxiv.org/html/2508.19087) 有低位宽矩阵微基准，不代表高质量的大模型整体已经能用 A2。硬件公开文档方面，NVIDIA Blackwell/Rubin Tensor Core 精度表未列原生 INT2/FP2；AMD CDNA4 的公开路径集中在 block-scaled FP4/FP8 等格式；CANN 列出了昇腾 950PR/DT 的 MXFP4/MXFP8 量化格式。后两者也不能据此认定已有通用的 W2 查表融合服务内核。[NVIDIA](https://www.nvidia.com/en-us/data-center/tensor-cores/) · [AMD](https://github.com/AMD-AGI/GEAK/blob/main/perf_knowledge/hardware/cdna4_mi350/matrix_core_blockscale.md) · [CANN](https://www.hiascend.com/doc_center/source/en/CANNCommunityEdition/910/devaids/amct/atlasamct_16_0049.html)。

## 三、MXCode：目前最贴近这条硬件路线的实测

[微软与卡内基梅隆大学的 MXCode v2](https://arxiv.org/html/2611.00403v2) 是冻结预训练权重、无梯度 PTQ。它做了三个版本：**PostScale** 先学码本再把码本压成 FP4；**PreScale** 先提取块缩放，再为归一化权重学码本；**PreScale+** 进一步压缩 scale。质量实验覆盖 Qwen3-235B、DeepSeek-R1 671B、GLM-5.2 753B，用兼容数值仿真；不要把三者都写成 GB300 实跑。硬件服务跑的是 Qwen3-235B；PreScale+ 没有纳入实测内核。论文的原生 FP4 对照是 E4M3-B16-FP4，未给同栈可用的 E8M0-B32 原生 MoE 对照，因此后一列不完全是同格式只改存储。

| 单张 GB300，32K 输入 / 1K 输出，论文作者实测 | 原生 FP4 E4M3-B16 | MXCode E4M3-B16 | MXCode E8M0-B32 |
|---|---:|---:|---:|
| 无前缀缓存，并发 1，输入+输出吞吐（千 token/s） | 1.77 | 2.00 | 2.03 |
| 同条件，平均 TPOT 相对原生 FP4 | 基准 | −15.1% | −16.7% |
| 无前缀缓存，并发 32，输入+输出吞吐（千 token/s） | 4.70 | 4.84 | 4.96 |
| 并发 32 时可容纳的完整 32K/1K 上下文 | 20 | 31 | 31 |
| 另一个 28 文档前缀复用负载，P90 TTFT（秒） | 8.688 | 0.486 | 0.477 |
| 同一复用负载，完整前缀命中率 | 73.4% | 100% | 100% |

三件事分开看：

1. **容量更确定。** 四卡部署组合中，模型加载占用相对原生 FP4 最多约减半；省出的 HBM 可以补给 KV，或者缩 TP、加 DP 副本。这里是模型加载占用，不是整套服务总内存。
2. **低并发 Decode 提速实在，但远没到翻倍。** C1 平均 TPOT 省约 15–17%，TTFT 差距在 1% 内。C32 总吞吐只多约 3–6%，更大的活跃批里单用户 TPOT 可能变差。
3. **94.5% 是缓存门槛，不是算子加速。** BF16 KV 槽约 72 万→111 万，完整命中越过工作集阈值，重复 Prefill 大减。与此同时，显式权重重建占 MXCode Prefill 专家层 GPU 时间的 20.4%。即使这一段完全消失，该专家层理想上限也是 1/(1−0.204)≈1.26×，不能外推整模型。

质量也不该只看平均值。原文 Qwen3-235B 在 E4M3-B16 FP4 基线下 HumanEval 为 96.95%，三个 W2 方案落在 90.24% 到 98.17% 之间，单项任务、具体方案和误差栏都会左右结论。上线门槛必须包括数学、代码、工具调用与长上下文，不应只用短文本 perplexity。

## 四、研究与开源工具选型

| 路线 | 公开实例 | 适合试什么；不能证明什么 |
|---|---|---|
| 本地、CPU、边缘 | [llama.cpp GGUF](https://github.com/ggml-org/llama.cpp/wiki/Tensor-Encoding-Schemes) 的 IQ2_XXS（量化张量 2.0625 BPE）；[microsoft/BitNet](https://github.com/microsoft/BitNet) | 先跑得起来。GGUF 混合层后整个文件不一定 2.0625；BitNet 用专门训练的三值模型，不是任意 BF16 模型压一下 |
| GPU 标量 W2 | [HQQ / GemLite](https://github.com/dropbox/gemlite) 的 A16W2_HQQ_INT | 可做解包成本和 A16 回退基线。单个 Linear 的实现不保证整个 MoE、全部卡型和任意 serving 后端都覆盖 |
| GPU 向量 W2 | [QuIP#](https://github.com/Cornell-RelaxML/quip-sharp)、[QTIP](https://arxiv.org/html/2406.11235)、[AQLM](https://arxiv.org/abs/2401.06118)、[VPTQ](https://github.com/microsoft/VPTQ) | QTIP 用 trellis 减少码本访问或改为计算生成；AQLM 是加性码本，Transformers 有接口；VPTQ 有 DeepSeek-V3 混合位宽例子。各自的权重格式、kernel、质量和 runtime 都不同，不能互换 |
| 已实测低位宽 INT 路径 | [BitNet W2A8 GPU 内核](https://github.com/microsoft/BitNet/blob/main/gpu/README.md) | A100 40GB 作者列出的投影形状为 BF16 的 1.27–3.63×；端到端对照用类似大小的 BF16 Gemma，不是同模型同质量或 FP4 对照。A8 这里不是 MXFP8 |
| 量化框架与原语 | [Transformers AQLM](https://huggingface.co/docs/transformers/main/quantization/aqlm)、[vLLM 量化矩阵](https://docs.vllm.ai/en/stable/features/quantization/)、[CUTLASS SM100](https://github.com/NVIDIA/cutlass/blob/main/media/docs/cpp/blackwell_functionality.md) | 验证版本、实际 kernel dispatch 和落盘/驻留。CUTLASS 有 FP4 矩阵原语不等于内建 MXCode W2 格式；论文硬件实现不等于可 pip 部署 |

QTIP 论文里有一组很有说服力的软件差距：RTX 6000 Ada、batch 1 跑 Llama 2-70B，2-bit AQLM、QuIP#、QTIP 分别是 8.78、22.2、23.5 tok/s，FP16 直接放不下。说明同样标 2 bit 的实现，性能差距可以比位宽差异更大。这组数不能拿来和 GB300 的服务吞吐相除。

## 五、一笔能复算的容量与速度账

统一十进制 GB，不含 KV、激活、临时区、非量化参数，不把假设当产品规格。假设 70B 参数全部可压，BF16 140 GB；MXFP4 4.25 bit 是 **37.19 GB**；若 W2 含元数据平均 2.25 bit，则 **19.69 GB**。若保留 10% 权重用 8.25 bit，平均位宽是 **2.85 bit、24.94 GB**。如果 HBM 同时常驻 W2 和一份完整展开的 FP4 副本，合计约 **56.88 GB**，比直接存原生 FP4 还占地方。只把 W2 用于 SSD 仍可省加载流量，但不能拿这笔账声称稳态 HBM 获益。

在同形状和有效带宽下，**仅权重读流**的理想收益上限是 4.25/2.25≈1.89×。假设权重读取占原关键路径的 60%，其余部分不变且暂不算解包，端到端上限约为 1/[0.40+0.60×(2.25/4.25)]≈**1.39×**。新解码、重排、同步带来的**不可重叠**时间如果超过原总时间约 28.2%，就会吃掉收益。高并发 Prefill 的 M 大，算同一份权重的次数多，瓶颈更可能变成 GEMM、加载展开 tile 的片上带宽或路由不均；此时容量可能仍省，但 tokens/s 未必增长。

MoE 还要补一条基本规律：**总参数决定驻留，激活参数约束单 token 算量，每步实际读多少权重则看这一步命中了多少不同专家、落在哪些卡、是否仍在片上。** 不要直接拿单 token 激活参数乘并发做 HBM 流量，也不要把节省的专家权重流量当作省了全部 EP All-to-All 激活流量。实验同时记每卡触达专家数、每专家 M、HBM 真实读写和重建占比。

## 六、训练里的 2 bit：冻结权重与可更新主权重分开看

**先拆清三次矩阵乘。** 对于 Y=XW，前向 Fprop 用 X 和 W，Dgrad 用 dY 和 Wᵀ，Wgrad 用 Xᵀ 和 dY。W2 的码本和 scale 常沿 K 方向布局，转置会换分组，不是翻一个指针就保住同一数值语义。W2→A4/A8 的前向成功，不代表两类反向都能用原样压缩。Wgrad 沿 token/批维累加，小的有效梯度容易被大值和共同 scale 吞掉；因此要单列误差、累加器、输出、优化器更新，以及收敛所需 tokens。

- **在已训模型上做 QAT。** 前向模拟导出时的离散权重，反向常用 STE 把梯度回传给高精度主权重。ParetoQ 在统一研究设置中发现低于 4 bit 时直接 PTQ 并不总够，训练预算及量化格点影响很大；其 2-bit 速度点来自 ExecuTorch CPU，不是 GPU FP2。E8-QAT 用隐式八维晶格做 W2，Qwen3.6-35B-A3B 对照同位宽 LC-QAT 的六项平均 76.95 对 75.97；论文的 1.97× 解码是在各自最大可行 batch，不是固定并发单 token 提速。**训练目标学会容忍 W2，不等于训练每一步只使用 2 bit。** [ParetoQ](https://arxiv.org/html/2502.02631) · [E8-QAT v1](https://arxiv.org/html/2610.27699v1)。
- **从头训练低位权重。** Microsoft BitNet b1.58 2B4T 报告了约 2B 模型用 4T tokens 从头训练三值权重的结果。证明该路线能发展出可用模型，不证明 100B/万亿 MoE 一律质量持平，也没有证明梯度、优化器和主权重都是 2 bit。[报告](https://arxiv.org/html/2504.12285)。
- **压快照、冻结底座、低秩适配。** 冻结底座能实实在在地省下驻留和基座优化器显存，LoRA 或适配器继续用高精度更新。只压 checkpoint 或网络快照能省字节，但各卡复原主权重的 workspace、恢复精度与重启时间要单列。2 bit 导出文件不能代替无损的训练恢复点；RL 利用不同数值路径时，要比对 rollout 与 learner 的逐 token logprob、KL、路由和更新曲线，而非只看生成字符串是否一样。
- **4 bit 训练才是更近的校准点。** [DeepSeek-V4 技术报告](https://arxiv.org/html/2606.19348v1) 把 FP32 专家主权重先量化到 FP4，学习计算走 FP8，反向梯度回传主权重；推理和 RL rollout 直接读 FP4 权重以减少流量。这正是「压缩精度与计算精度分开」，但这里是 W4，不是 W2。[AMD MI355X 的 MXFP4 8B 实验](https://arxiv.org/html/2605.09825) 在验证 PPL 3.3 对齐 FP8 时，Fprop-only 多用 8–9% tokens，加上 Dgrad 涨到 10–11%，再加 Wgrad 涨到 26–27%；引入确定性 Hadamard 后，全开额外开销压回到 8–9%。[NVIDIA NVFP4 12B/10T 训练报告](https://arxiv.org/html/2509.25149) 也依赖混合精度和 Wgrad 稳定手段，并保留部分层为 BF16。两套配方不代表 2 bit 会保有同等收敛。

**算一笔训练显存账：** 假设每参数占 4 B 的 FP32 主权重、2 B 的 BF16 梯度、8 B 的两个 FP32 Adam 矩和 2 B 的 BF16 工作副本，合计 16 B。只把最后一项替换成 2.25 bit，变成 14.28125 B，静态合计少约 **10.7%**，不是 8 倍。真实收益取决于优化器、切分、重算、缓冲以及能不能干掉多余副本。性能看「达到同验证损失的 GPU/NPU 小时」：若低精版多用 9% tokens，每秒有效 tokens 至少提升 9% 才刚好追平训练用时。

## 七、建议的验证顺序

1. **先固定权重语义，再换矩阵乘。** 按单模型做 BF16、成熟 W4A4 与已有 FP8 基线；同一份 W2 索引，先用高精度参考解码验证数值，再比较 W2→FP4 与 W2→FP8。批量改码本、激活精度、访存布局会混淆归因。针对敏感层做 2/3/4/8-bit 混合：优先试 MoE 专家线性权重，路由、注意力关键投影、首尾层先保持原来精度，并依据消融决定，不把「冷专家」直接等同于「不重要」。
2. **按 M 拆开 Decode 和 Prefill 两条 kernel。** 用真实稀疏路由和对齐形状扫 M=1、4、16、64、256。Decode 盯紧压缩读带宽、码本命中、片上查表重建和 TPOT；Prefill 并排测 tile 内重建、按专家预展开和直接 FP4 三组。若框架不能融合，允许先用可上线的混合方案：热专家保留 FP4，冷专家放 W2，避免把整副本都展开。统计有效带宽、两份权重是否同时驻留、解包与矩阵引擎能否重叠；只有跑对同口径内核，才谈 MFU 或达到峰值的比例。
3. **把压缩的收益拆成「同拓扑」与「部署重排」两轮。** 第一轮同 TP/EP、同 KV 预算、同批、同请求轨迹和输入/输出长度；第二轮给 W2 用省下的 HBM 加 KV 或 DP，再记录固定 TTFT/TPOT SLO 下的有效 tok/s、每百万合格输出 token 能耗、前缀命中，以及 P95/P99。把容量命中收益与矩阵性能分开。
4. **训推同源分阶段推进。** 先做冻结底座/小规模 QAT、确认导出可复现；再测 Fprop→Dgrad→Wgrad，每一步记录收敛、数值异常和真实 step time。准备跨步、跨节点、跨重启的精度校验。**采购与硬件优先级上，我会先把现有 FP4/FP8 引擎的供数能力拉满，再评估原生 INT2。** 有价值的硬件指标是解码索引/周期、码本带宽与容量、scale 广播、直接喂 tile 的队列、临时内存与吞吐，不能只报「2 bit TOPS」。

归根结底，2 bit 就看两个硬指标：**到底有多少有效字节少过了 HBM**；**在质量和延迟稳住的前提下，每张卡能多交付多少合格 token**。只要两个数字都拿得到，就不必等原生 2 bit Tensor Core 才能做出可用的系统。
