---
title: "2 bit 存权重，4 或 8 bit 做矩阵乘：大模型低精度还能走多远？"
date: "2026-12-07T11:10:00+08:00"
summary: "结合 MXCode 单卡实测，拆解 2 bit 权重存储、FP4/FP8 计算数据流、训练收敛边界与验证顺序。"
last_modified_at: "2026-12-22"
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
---

## 2 bit 先管权重存储，矩阵乘仍交给 FP4 和 FP8

我最看好这条工程路线：权重按约 2 bit/参数驻留 HBM，按 tile 还原成 FP4 或 FP8，再喂给现有矩阵引擎。[MXCode v2](https://arxiv.org/html/2611.00403v2) 已经跑通了前半段：它把约 2 bit 的专家权重索引接到原生 FP4×FP4，在单张 GB300 上跑起了 Qwen3-235B。底层算子仍是原生 FP4，收益主要落在容量与搬运上，每层算力并未比原生 FP4 翻倍。FP8 出口也值得拿同一批权重做质量和吞吐对照；这篇论文只测了 W2→FP4 的端到端服务，W2→MXFP8 还要等同等条件的服务实测出来，再考虑放进生产栈。

训练这边要拆开看。压冻结权重、压快照、用 QAT 练出可导出的 W2 模型，现在都有明确价值。把前向、反向、梯度和优化器更新全部压到 2 bit，是另一道难得多的题。目前更扎实的路线是 4 bit 前后向 GEMM 混合精度训练，外加 2 bit 权重 QAT；全链路原生 2 bit 训练要在前沿大 MoE 上追平 FP8 质量，公开界还缺少可复现证据。

![两条路径：存储索引与矩阵乘操作数不是同一种格式]({{ '/assets/two-bit-weight-dataflow.svg' | relative_url }})

## 一、先分清六个层面的数字

| 层面 | 要问清楚的问题 | 对工程意味着什么 |
|---|---|---|
| 文件、SSD、网络 | 权重打包后实际占多少字节？ | 决定加载、传输和落盘开销。启动时若全量展开，稳态 HBM 一字节也省不下 |
| HBM 驻留 | 算上 scale、码本、outlier 和对齐，每权重几 bit？ | 决定单副本能放几张卡、给 KV 留多少空间，以及外存要搬多少字节 |
| 矩阵乘输入 | 解码后的 W 和激活 A 各自以什么格式进引擎？ | W2 存储可接 FP4×FP4、FP8×FP8、FP16 或 INT8 路径，和原生 INT2 是两码事 |
| 累加与输出 | 指令累加器、分块部分和、输出 cast 各用什么精度？ | 以实际指令和 kernel 为准。SM100 部分 block-scaled 浮点 MMA 在 FP4 输入下仍用 FP32 累加 |
| 可更新训练状态 | 主权重、梯度、优化器矩各自是什么精度？ | 决定训练显存、数值稳定性和收敛，推理时的权重 bit 数管不到这里 |
| 推理状态 | KV 的 K/V、scale 和高精度残留窗口各是什么？ | KV2 和 W2 正交。KIVI 把 2-bit K 按通道量化、V 按 token 量化，说的是 KV，跟 W2A2 无关 |

按 [MX 格式规范](https://www.opencompute.org/documents/ocp-microscaling-formats-mx-v1-0-spec-final-pdf)，MXFP4 是 E2M1 元素加每 32 个元素一个 E8M0 scale；MXFP8 是 8-bit 浮点元素，同样 32 个元素共享 scale。无填充时分别是 **4.25 和 8.25 bit/元素**。NVFP4 也用 E2M1，但常见块长为 16、scale 用 E4M3，还可能叠加张量级缩放，块内成本是 **4.5 bit/元素**，跟 MXFP4 得区分开算。[NVIDIA 格式说明](https://developer.nvidia.com/blog/introducing-nvfp4-for-efficient-and-accurate-low-precision-inference/) · [PTX 指令](https://docs.nvidia.com/cuda/parallel-thread-execution/index.html) · [KIVI](https://arxiv.org/abs/2402.02750)。

“2 bit”本身也指代至少三种格式：

- **标量 INT2 或非均匀 2 bit。** 每个权重只有四个码。每 32 个权重共用一个 8-bit scale，实际是 2.25 bit/权重；再加一个 8-bit 零点就涨到 2.50。离群值容易挤占码位。INT2 码属于整数编码，和 FP4 位模式要分开处理。
- **三值。** BitNet 取 −1、0、+1，定长信息理论下界是每项 log₂3≈1.585 bit。按最朴素的四权重塞一字节打包仍是 2 bit，实际模型还要带上未量化层和元数据。它本质是三值符号集，跟 IEEE FP2 无关。
- **向量码本。** 一个 8-bit 索引挑 256 个四维向量之一，平均每权重 2 bit。四个数联合编码，自由度高于逐个选四值。一张 256×4 的 FP4 码本占 512 B；如果给一个 128×128 权重块共享，单码本就摊到 0.25 bit/权重，scale 还要另加。引入更复杂的查表、旋转和异常值残差能改善精度，也会推高数据路径成本。

## 二、推理的三条数据流

**路线 A：W2 索引 → W4 操作数 + A4 → 原生 FP4 GEMM。** 离线完成校准和码本设计；在线把压缩 tile 从 HBM 拉进片上缓冲，查表还原 E2M1 值并取回配套 block scale，激活走匹配量化路径，再交由矩阵引擎做 block-scaled 点积和归并输出。Decode 阶段我会优先在投影算子内直接重建 tile，省掉整张 FP4 矩阵写回。Prefill 里同一专家常命中多个 token，分批展开热点专家后接 grouped GEMM 可以摊薄解码开销，代价是多出一笔临时 HBM 空间和读写流量。

**路线 B：W2 索引 → W8 操作数 + A8 → 原生 FP8 GEMM。** 适合对激活精度敏感、硬件 FP8 吞吐强，或者 FP4 舍入误差占主因的层。把同一份 W2 重建结果无损升到 W8，权重本身丢掉的信息并不会回来；真正带来收益的是 A8、scale 布局，或者直接针对 FP8 建码本提高重建精度。后者换了量化器，实验里要单列一组对照。FP4 权重搭 FP8 激活是否有原生指令要查平台：普通 FP8、MXFP8 和混合位宽指令是三条不同后端，选型得核对具体 GPU/NPU SKU、算子、scale 布局和实际派发的 kernel，按峰值相乘会算错账。公开代码里也有解回 FP16/BF16 或 INT8 的实现，都算独立路线。

**路线 C：绕开浮点矩阵乘。** 三值可以在 CPU 上靠查表、整数 dot 和加减跑；在 GPU 上也能拆成位平面做若干二值点积，再移位加权。比如无符号 2×2 点积拆为四项，权重是 1、2、2、4，符号与零点另做修正。语义上是 W2A2，底层靠多条指令拼装，打包、部分和归并和溢出范围都会影响结果。[APT-LLM](https://arxiv.org/html/2508.19087) 给出了低位宽矩阵微基准，A2 下大模型整体质量还有待验证。硬件公开文档方面，NVIDIA Blackwell/Rubin Tensor Core 精度表未列原生 INT2/FP2；AMD CDNA4 的公开路径集中在 block-scaled FP4/FP8 等格式；CANN 列出了昇腾 950PR/DT 的 MXFP4/MXFP8 量化格式。后两份文档只覆盖硬件格式支持，通用 W2 查表融合服务内核需另行核实。[NVIDIA](https://www.nvidia.com/en-us/data-center/tensor-cores/) · [AMD](https://github.com/AMD-AGI/GEAK/blob/main/perf_knowledge/hardware/cdna4_mi350/matrix_core_blockscale.md) · [CANN](https://www.hiascend.com/doc_center/source/en/CANNCommunityEdition/910/devaids/amct/atlasamct_16_0049.html)。

## 三、MXCode：目前最贴近这条硬件路线的实测

[微软与卡内基梅隆大学的 MXCode v2](https://arxiv.org/html/2611.00403v2) 对冻结预训练权重做无梯度 PTQ，包含三个变体：**PostScale** 先学码本再把码本压成 FP4；**PreScale** 先提取块缩放，再为归一化权重学码本；**PreScale+** 继续压缩 scale。质量评估在兼容数值仿真上覆盖了 Qwen3-235B、DeepSeek-R1 671B 和 GLM-5.2 753B；真正上 GB300 跑服务的是 Qwen3-235B，PreScale+ 暂未纳入实测内核。论文的原生 FP4 基线是 E4M3-B16-FP4，同栈当时没有可用的 E8M0-B32 原生 MoE 基线，因此最后一列同时改变了存储压缩和块缩放格式。

| 单张 GB300，32K 输入 / 1K 输出，论文作者实测 | 原生 FP4 E4M3-B16 | MXCode E4M3-B16 | MXCode E8M0-B32 |
|---|---:|---:|---:|
| 无前缀缓存，并发 1，输入+输出吞吐（千 token/s） | 1.77 | 2.00 | 2.03 |
| 同条件，平均 TPOT 相对原生 FP4 | 基准 | −15.1% | −16.7% |
| 无前缀缓存，并发 32，输入+输出吞吐（千 token/s） | 4.70 | 4.84 | 4.96 |
| 并发 32 时可容纳的完整 32K/1K 上下文 | 20 | 31 | 31 |
| 另一个 28 文档前缀复用负载，P90 TTFT（秒） | 8.688 | 0.486 | 0.477 |
| 同一复用负载，完整前缀命中率 | 73.4% | 100% | 100% |

把结果拆成三件事来看：

1. **容量收益最稳。** 四卡部署组合中，模型加载占用相对原生 FP4 最多约减半；省出的 HBM 可以补给 KV，或者缩 TP、加 DP 副本。这笔账算的是模型加载占用，KV 与服务运行开销另算。
2. **低并发 Decode 提速实在，但远没到翻倍。** C1 下平均 TPOT 降了 15–17%，TTFT 变化在 1% 以内。到了 C32，总吞吐只涨 3–6%，更大的活跃批反而可能拖慢单用户 TPOT。
3. **P90 TTFT 骤降 94.5%，靠的是缓存跨过工作集门槛。** BF16 KV 槽从约 72 万扩到 111 万，28 文档复用负载的完整前缀命中率从 73.4% 拉到 100%，大幅削掉了重复 Prefill。算子侧，显式权重重建占 MXCode Prefill 专家层 GPU 时间的 20.4%；哪怕把这段时间完全消掉，该专家层的理论上限也只有 1/(1−0.204)≈1.26×。

质量验收不能只盯均值。原文 Qwen3-235B 在 E4M3-B16 FP4 基线下 HumanEval 为 96.95%，三个 W2 方案落在 90.24% 到 98.17% 之间，单项任务、具体方案和误差栏都会左右结论。建议上线门槛覆盖数学、代码、工具调用和长上下文，短文本 perplexity 只够做初筛。

## 四、研究与开源工具选型

| 路线 | 公开实例 | 适用场景与边界 |
|---|---|---|
| 本地、CPU、边缘 | [llama.cpp GGUF](https://github.com/ggml-org/llama.cpp/wiki/Tensor-Encoding-Schemes) 的 IQ2_XXS（量化张量 2.0625 BPE）；[microsoft/BitNet](https://github.com/microsoft/BitNet) | 适合先跑通原型。GGUF 混放高精度层后整文件位宽会高于 2.0625；BitNet 跑的是专门训练的三值模型，针对性不同于事后压缩任意 BF16 |
| GPU 标量 W2 | [HQQ / GemLite](https://github.com/dropbox/gemlite) 的 A16W2_HQQ_INT | 适合测解包开销和做 A16 回退基线。单个 Linear 的支持范围需要再核对整个 MoE、目标卡型与 serving 后端 |
| GPU 向量 W2 | [QuIP#](https://github.com/Cornell-RelaxML/quip-sharp)、[QTIP](https://arxiv.org/html/2406.11235)、[AQLM](https://arxiv.org/abs/2401.06118)、[VPTQ](https://github.com/microsoft/VPTQ) | QTIP 用 trellis 减少码本访问或改由计算生成；AQLM 用加性码本并带 Transformers 接口；VPTQ 提供 DeepSeek-V3 混合位宽样例。各自权重格式、kernel、质量和 runtime 相互独立 |
| 已实测低位宽 INT 路径 | [BitNet W2A8 GPU 内核](https://github.com/microsoft/BitNet/blob/main/gpu/README.md) | A100 40GB 上作者公布的投影形状达到 BF16 的 1.27–3.63×；端到端生成对比的是相近尺寸的 BF16 Gemma（模型与精度基线都不同），这里的 A8 也是整数而非 MXFP8 |
| 量化框架与原语 | [Transformers AQLM](https://huggingface.co/docs/transformers/main/quantization/aqlm)、[vLLM 量化矩阵](https://docs.vllm.ai/en/stable/features/quantization/)、[CUTLASS SM100](https://github.com/NVIDIA/cutlass/blob/main/media/docs/cpp/blackwell_functionality.md) | 上手先查版本、实际 kernel dispatch 与落盘/驻留位宽。CUTLASS 提供 FP4 矩阵原语，MXCode W2 格式和论文内核还需自行集成打包 |

QTIP 论文里有一组很有说服力的软件差距：RTX 6000 Ada、batch 1 跑 Llama 2-70B，2-bit AQLM、QuIP#、QTIP 分别是 8.78、22.2、23.5 tok/s，FP16 直接放不下。同贴“2 bit”标签，内核实现拉开的差距比位宽本身更大。这组数据测的是单卡 batch 1，跟 GB300 服务吞吐不在一个量纲里。

## 五、一笔能复算的容量与速度账

以下按十进制 GB 计算，只看纯权重（KV、激活、临时区和未量化参数另计），拿一个假设所有参数都可压的 70B 模型做量级测算：

- BF16：**140 GB**
- MXFP4（4.25 bit）：**37.19 GB**
- W2 含元数据（均值 2.25 bit）：**19.69 GB**
- 留 10% 权重在 8.25 bit：均值 **2.85 bit、24.94 GB**

如果 HBM 同时常驻 W2 和一份完整展开的 FP4 副本，合计约 **56.88 GB**，比直接存原生 FP4 还占地方。只把 W2 留在 SSD 上依然能省加载流量，稳态 HBM 还是展开后的体积。

再看速度。相同形状和有效带宽下，**单看权重读取流**，理论上限是 4.25/2.25≈**1.89×**。假设权重读取占原关键路径的 60%，其余部分不变且暂不算解包，端到端上限约为 1/[0.40+0.60×(2.25/4.25)]≈**1.39×**。换算下来，解码、重排和同步引入的**不可重叠**耗时只要超过原总时间的 **28.2%**，收益就归零了。高并发 Prefill 的 M 很大，同一份权重被大量 token 复用，瓶颈容易移到 GEMM、展开 tile 的片上带宽或路由不均上；这时显存能省，tokens/s 却可能不动。

MoE 还要补一条基本规律：**总参数决定驻留，激活参数约束单 token 算量，每步实际读多少权重则看这一步命中了多少不同专家、落在哪些卡、是否仍在片上。** 估算 HBM 流量按“每步触达的不同专家”算，EP All-to-All 激活流量也要单算。实验里建议同时记四项：每卡触达专家数、每专家的 M、HBM 真实读写，以及重建耗时占比。

## 六、训练里的 2 bit：冻结权重与可更新主权重分开看

**先拆清三次矩阵乘。** 对于 Y=XW，前向 Fprop 用 X 和 W，Dgrad 用 dY 和 Wᵀ，Wgrad 用 Xᵀ 和 dY。W2 码本和 scale 通常沿着 K 维排布，转置会打乱分组，翻一下指针就会改掉数值语义。W2→A4/A8 前向跑通，两段反向仍得单独过关。尤其是 Wgrad 沿 token 和批维累加，小而有效的梯度很容易被大值和共享 scale 吞掉。所以误差、累加器、输出、优化器更新和收敛所需 tokens 必须分开记账。

- **在已训模型上做 QAT。** 前向模拟导出时的离散权重，反向常用 STE 把梯度回传给高精度主权重。ParetoQ 在统一研究设置里发现，低于 4 bit 后纯 PTQ 经常不够用，训练预算和量化格点影响很大；它的 2-bit 速度点来自 ExecuTorch CPU 内核。E8-QAT 用隐式八维晶格做 W2，在 Qwen3.6-35B-A3B 上六项均值 76.95，高于同位宽 LC-QAT 的 75.97；论文里的 1.97× 解码加速是在各自最大可行 batch 下测的，与固定并发单 token 延迟不同。核心区别在于：**训出能容忍 W2 的模型，训练每一步仍在更高精度上跑。** [ParetoQ](https://arxiv.org/html/2502.02631) · [E8-QAT v1](https://arxiv.org/html/2610.27699v1)。
- **从头训练低位权重。** Microsoft BitNet b1.58 2B4T 报告了约 2B 模型用 4T tokens 从头训练三值权重的结果。它验证了该路线能练出可用模型；百 B 或万亿级 MoE 能否追平质量，以及梯度、优化器和主权重全部转成 2 bit，还有待证明。[报告](https://arxiv.org/html/2504.12285)。
- **压快照、冻结底座、低秩适配。** 冻结底座能实实在在地省下驻留和基座优化器显存，LoRA 或适配器继续用高精度更新。单压 checkpoint 或网络快照也能省字节，不过各卡恢复主权重用的 workspace、恢复精度和重启耗时要单独核算——2 bit 导出文件替代不了无损训练恢复点。RL 场景如果 rollout 与 learner 走了不同数值路径，建议直接比对逐 token logprob、KL、路由分布和更新曲线，光看生成文本是否一致会漏掉偏差。
- **4 bit 训练才是更近的校准点。** [DeepSeek-V4 技术报告](https://arxiv.org/html/2606.19348v1) 把 FP32 专家主权重先量化到 FP4，学习计算走 FP8，反向梯度回传主权重；推理和 RL rollout 直接读 FP4 权重以减少流量。这正是“压缩精度与计算精度分开”，不过落在 W4 上。[AMD MI355X 的 MXFP4 8B 实验](https://arxiv.org/html/2605.09825) 在验证 PPL 3.3 对齐 FP8 时，Fprop-only 多用 8–9% tokens，加上 Dgrad 涨到 10–11%，再加 Wgrad 涨到 26–27%；引入确定性 Hadamard 后，全开额外开销压回到 8–9%。[NVIDIA NVFP4 12B/10T 训练报告](https://arxiv.org/html/2509.25149) 也依赖混合精度和 Wgrad 稳定手段，并保留部分层为 BF16。这两套 4 bit 配方是很好的参照系，但 2 bit 的收敛门槛要重新实测。

**算一笔训练显存账：** 假设每参数占 4 B 的 FP32 主权重、2 B 的 BF16 梯度、8 B 的两个 FP32 Adam 矩和 2 B 的 BF16 工作副本，合计 16 B。只把最后的 BF16 工作副本换成 2.25 bit，总量变成 14.28125 B，静态显存只少了约 **10.7%**，离“省 8 倍”差得很远。真实收益取决于优化器、切分、重算、缓冲以及能不能干掉多余副本。评价训练速度则看**达到同一验证损失的 GPU/NPU 小时**：低精版若多吃 9% tokens，每秒有效 tokens 至少得快 9% 才能打平总时间。

## 七、建议的验证顺序

1. **先固定权重语义，再换矩阵乘。** 拿同一个模型建好 BF16、成熟 W4A4 和现有 FP8 基线。同一份 W2 索引先过高精度参考解码确认数值，再对照 W2→FP4 与 W2→FP8。每次只动一个变量，把码本、激活精度和访存布局分开归因。敏感层先试 2/3/4/8-bit 混合：优先压缩 MoE 专家线性权重，路由、关键注意力投影和首尾层先保原精度，后续靠消融决定取舍——冷专家未必对质量不重要。
2. **按 M 拆开 Decode 和 Prefill 两条 kernel。** 用真实稀疏路由和对齐形状扫 M=1、4、16、64、256。Decode 盯紧压缩读带宽、码本命中、片上查表重建和 TPOT；Prefill 并排测 tile 内重建、按专家预展开和直接 FP4 三组。暂时做不到融合时，可以先上混合方案：热专家留 FP4，冷专家放 W2，避免整份副本常驻展开。同时记录有效带宽、双份权重驻留和解包与矩阵乘的重叠度；MFU 和峰值占比只在算子精度与负载同档时才有比较意义。
3. **把压缩收益拆成“同拓扑”和“部署重排”两轮。** 第一轮锁死 TP/EP、KV 预算、批大小、请求轨迹和输入/输出长度；第二轮再把省下的 HBM 投入 KV 或 DP，测固定 TTFT/TPOT SLO 下的有效 tok/s、每百万合格输出 token 能耗、前缀命中率和 P95/P99。把缓存容量收益和矩阵算力收益分开记账。
4. **训推同源分阶段推进。** 先做冻结底座或小规模 QAT，确认导出可复现；再按 Fprop→Dgrad→Wgrad 逐段放开，每步记录收敛曲线、数值异常和真实 step time，并备好跨步、跨节点、跨重启的精度校验。**采购与硬件优先级上，我会先把现有 FP4/FP8 引擎的供数能力拉满，再评估原生 INT2。** 看硬件规格书时，比起单个“2 bit TOPS”数字，更该追问解码索引/周期、码本带宽与容量、scale 广播、直喂 tile 的队列、临时内存和实际吞吐。

归根结底，2 bit 就看两个硬指标：**到底有多少有效字节少过了 HBM**；**在质量和延迟稳住的前提下，每张卡能多交付多少合格 token**。这两个数只要能兑现，用今天的 FP4/FP8 Tensor Core 就能做出能上线的系统。
