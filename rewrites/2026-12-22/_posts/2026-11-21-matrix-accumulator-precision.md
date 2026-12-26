---
title: "矩阵乘法到底用多少位累加？拆开 H100、B200 和其他 AI 芯片的精度链"
date: 2026-11-21T12:45:00+08:00
summary: "覆盖 FP4、FP8、FP16、BF16、TF32 与真 FP32，拆解乘数、指令累加槽、内部归约、跨卡求和和写回五层精度，并给出分层验证方法。"
last_modified_at: "2026-12-22"
section: explainer
label: "芯片与数值计算"
tags: [Tensor Core, H100, B200, FP4, FP8, 精度, GEMM]
demo: false
sources:
  - title: "NVIDIA PTX ISA 9.5：矩阵指令与目标架构约束"
    url: "https://docs.nvidia.com/cuda/parallel-thread-execution/"
  - title: "NVIDIA cuBLAS：GEMM 数值行为和 fast accumulation"
    url: "https://docs.nvidia.com/cuda/cublas/"
  - title: "DeepSeek-V3 技术报告：FP8 高精度累加"
    url: "https://arxiv.org/html/2412.19437v2"
  - title: "Khattak、Mikaitis：Tensor Core 算术微基准"
    url: "https://arxiv.org/html/2512.07004v4"
  - title: "SF Tensor：B200 tcgen05 位级测量及模型"
    url: "https://sf-tensor.com/engineering/bitwise-tcgen05"
  - title: "AMD CDNA4 ISA"
    url: "https://www.amd.com/content/dam/amd/en/documents/instinct-tech-docs/instruction-set-architectures/amd-instinct-cdna4-instruction-set-architecture.pdf"
---

规格表里最容易误读的一行是「FP8 输入、FP32 累加」。它通常只保证 MMA 接口用 FP32 接收和吐出部分和；硬件内部是不是逐项做 IEEE FP32 FMA、沿 K 连跑几百条指令后精度掉多少、Split-K 切给多个 CTA 以及跨卡求和时又用什么位宽，都得逐层拆开看。H100 就是现成例子：原生 FP8 WGMMA 就算选 FP32 输出，中间累加精度仍卡在半精度和单精度之间。到了 B200，普通 FP8、MXFP8、MXFP4 和 NVFP4 各走各的低精度路径，内部累加位宽也得分开算。

## 1. 先把「多少位」问完整

矩阵指令 MMA（matrix multiply-accumulate）算的是一个小块 D = A × B + C。这里的 C 是传入指令的部分和，D 是这条指令的输出；库最后写回显存的结果也常叫 D，但两者处在不同层级。读规格表时，至少把下面五栏问齐：

| 边界 | 该问什么 | 常见误读 |
|---|---|---|
| 内存与互联 | 权重、激活、scale、跨卡 buffer 各存什么格式？ | 把 W4A16 当成 FP4 Tensor Core |
| 乘数、乘积 | 硬件直接收低精乘数，还是先反量化？乘积如何对齐？ | 以为两个 8 bit 相乘就出 8 bit 乘积 |
| 单条 MMA | C/D 格式是什么？指令内合并多少项？公开承诺了哪些舍入规则？ | 看到 FP32 槽就以为逐项跑单精度 FMA |
| 跨 MMA / Split-K | 每个输出 tile 的局部和放哪里？何时提升？部分和怎么跨 CTA 汇总？ | 以为 tile 越多，归约层数必然越多 |
| 跨卡与写回 | send/recv dtype、通信算法、归约、bias 和最终 cast 怎么排序？ | 以为单卡 FP32 局部和就能保住端到端 FP32 |

有效位和存储位要分开记。FP32 是 1 符号位、8 指数位、23 显式小数位，正规数算上隐含首位共 24 个有效二进制位；FP16 是 1/5/10（11 个有效位），BF16 是 1/8/7（8 个），TF32 是 1/8/10（11 个）；常见 FP8 E4M3、E5M2 分别是 4 和 3 个有效位，FP4 E2M1 是 2 个。以上按正规数算，不同 FP8 编码对特殊值、指数偏置和次正规数各有各的定义。算浮点数时，两个正规乘数的完整有效数乘积，最多要占两者有效位数之和；把不同指数的乘积对齐相加，则是另一道精度和动态范围的关口。

「FP32 的 24 个有效位」「探针看到的 14 个有效位」「定点归约器 33 位总宽」衡量的是三件事，直接相减或横比会出错。[CUDA 浮点说明](https://docs.nvidia.com/cuda/floating-point/index.html) · [PTX 数据类型与矩阵指令](https://docs.nvidia.com/cuda/parallel-thread-execution/)

## 2. H100、B200：逐格式对照

下表的「累加槽」专指所列原生密集矩阵指令的架构接口；显存输出 dtype 和物理加法树位宽另算，实际内核还要核对变体、形状、稀疏性和目标架构。

| 输入/工作模式 | H100（Hopper，SM90） | B200（数据中心 Blackwell，SM100） | 实际读法 |
|---|---|---|---|
| FP4 E2M1 | Hopper 无原生 FP4 浮点 WGMMA；4 bit 权重由内核先反量化成硬件支持的格式再做 MMA | 非块缩放的 tcgen05 f8f6f4 支持 FP4/FP6，按变体有 FP16/FP32 D；原生 MXFP4/NVFP4 块缩放的相应变体用 FP32 D | 同为 4 bit，非块缩放与块缩放走的是两条指令路径 |
| INT4 / W4A16 | 兼容的 warp-level S4/U4 整数 MMA 变体用 S32；W4A16 是低位权重存储配高精激活，并非双 INT4 乘加 | 同理；兼容 warp 指令独立于 tcgen05 FP4，weight-only 量化按实际执行的指令估吞吐 | 写清乘数是整数还是浮点、有无反量化，以及哪条指令实际执行 |
| FP8 E4M3/E5M2 | 原生 WGMMA 支持 FP16/FP32 累加槽；FP32 D 变体的中间累加低于单精度（官方有明确说明） | 非块缩放 f8f6f4 支持 FP16/FP32 D；MXFP8 对应块缩放变体用 FP32 D | 调 Hopper FP8 时盯紧周期性提升；B200 路径单独核对 |
| INT8 S8/U8 | WGMMA 整数路径用 S32 | tcgen05 i8 用 S32 | 溢出和饱和规则按指令查，量化 zero point 和重缩放另算 |
| FP16 | WGMMA 提供 FP16 或 FP32 累加槽 | tcgen05 f16 类提供 FP16 或 FP32 D | 混合精度常选 FP32 槽，它是多个选项之一 |
| BF16 | WGMMA 用 FP32 | tcgen05 用 FP32 | 与 FP16 同为 16 bit 存储，但输入精度和指数范围不同 |
| TF32 | TF32 乘数，WGMMA FP32 累加槽 | TF32 乘数，tcgen05 FP32 D | 乘数是 TF32 而非 FP32。Hopper PTX 指明 WGMMA 乘法前会截取 TF32 操作数位；FP32 转 TF32 的舍入是前一步独立操作 |
| 真 FP32 × FP32 | 基本路径是标量/向量 FP32 FMA，峰值与 TF32 矩阵峰值分开算 | 同理；库有时用 BF16 多分量仿真，按具体算法和误差评估 | 看到 FP32 张量类型时，查清[库的 compute 策略](https://docs.nvidia.com/cuda/cublas/#cublascomputetype-t)，确认乘法实际走了哪条路 |

核对源：[Hopper WGMMA 的类型、K 形状与精度说明](https://docs.nvidia.com/cuda/parallel-thread-execution/#asynchronous-warpgroup-level-matrix-multiply-accumulate-instructions-wgmma-mma-async)、[PTX warp-level MMA](https://docs.nvidia.com/cuda/parallel-thread-execution/#warp-level-matrix-instructions-mma)、[Blackwell 指令描述符](https://docs.nvidia.com/cuda/parallel-thread-execution/#tcgen05-instruction-descriptor)、[CUTLASS SM100 支持矩阵](https://github.com/NVIDIA/cutlass/blob/main/python/CuTeDSL/cutlass/cute/nvgpu/tcgen05/mma.py)及[原生 NVFP4 示例](https://github.com/NVIDIA/cutlass/blob/main/examples/72_blackwell_narrow_precision_gemm/72b_blackwell_nvfp4_nvfp4_gemm.cu)。接口只给了精度下限，省去加法顺序、舍入和次正规数规则，写不出逐位一致的仿真公式；同品牌的下一代产品，微架构也得重新确认。

### H100/H800 的 FP8：为什么已经写回 FP32 还要再加一次？

[NVIDIA PTX 9.5](https://docs.nvidia.com/cuda/parallel-thread-execution/#asynchronous-warpgroup-level-matrix-multiply-accumulate-instructions-wgmma-mma-async) 的特例专门写给 FP8 E4M3/E5M2、FP32 D 型 WGMMA：当前实现的中间累加宽于半精度、窄于单精度。[NVIDIA Tile IR 数值文档](https://docs.nvidia.com/cuda/tile-ir/latest/sections/stability.html#execution-numerical-guarantees)同样把 Hopper 的快速累加与周期性提升分开列。读文档时要同时看泛化段落和这条特例。Hopper 的 WGMMA 由 4 个 warp（128 线程）协同发起；以密集 FP8 `m64nNk32` 为例，单条指令逻辑上为每个输出元素合入 32 个 K 项，门级加法树结构没有公开。

- **H100 实测**：[PyTorch 托管的原始微基准](https://pytorch.org/blog/some-matrix-multiplication-engines-are-not-as-accurate-as-we-thought/)在 native QGMMA 的 K=32/128 探针上看到，FP32 结果低 10 个小数位已无有效信息，只剩约 13 个显式小数位，加上隐含首位约 14 个有效位。工程上把它当成「FP32 槽里的有效尾数缩了约 10 位」来理解就行，硬件并没有对外暴露可读写 FP22 类型。
- **H800 实测与训练做法**：[DeepSeek-V3 §3.3.2/§3.5.2](https://arxiv.org/html/2412.19437v2) 测到相近现象，在其随机 K=4096 示例里最大相对误差接近 2%（具体到每一层误差会不同）。做法是在 Tensor Core 先算 128 个 K 元素的局部点积（4 条 K32 WGMMA），再把 chunk 的 FP32 结果送进 CUDA Core，用 FP32 累加块级部分和，并在对应位置合入 K 分块缩放。提升保住的是块与块之间的和，块内丢掉的位补不回来。128 这个间隔是 DeepSeek-V3 选的工程参数，不是 H100 的硬件固定值。
- **库的开关**：[cuBLASLt](https://docs.nvidia.com/cuda/cublas/#cublasltmatmuldescattributes-t) 把 `FAST_ACCUM` 属性定义为跳过周期性较高精度提升、以精度换速度，当前影响 Ada 和 Hopper。关掉它能恢复周期提升，单条指令内部仍按硬件中间累加跑；其他架构的行为要查各自文档和探针。想看细节可以直接翻 [CUTLASS 实现](https://github.com/NVIDIA/cutlass/blob/main/include/cutlass/gemm/collective/fp8_accumulation.hpp)：独立的临时累加器、提升间隔和余下部分和的并入位置都写得很直白。

### B200 的块缩放：scale 并不是片尾乘一次就完了

Blackwell `tcgen05` 可以由单线程发起，架构可见的部分和留在 Tensor Memory（TMEM）里，不同于 Hopper WGMMA 暴露的线程寄存器片段。TMEM 槽是架构接口，单线程只负责发指令，乘加本身仍由硬件矩阵单元并行完成。[NVIDIA tcgen05 编程指南](https://docs.nvidia.com/cutlass/4.8.0/media/docs/pythonDSL/guides/mma/tcgen05_programming.html)

拿同一个输出元素来看，每个 K 分段 b 有各自的 A/B scale（可随输出行或列变化）。数学等价式如下，硬件实现可以采用等价变形：

```text
P[b] = sum over k in block b of qA[i,k] * qB[k,j]
Y[i,j] = C[i,j] + sum over b of sA[i,b] * sB[b,j] * P[b]
```

只有当 scale 在整条点积的所有 K 项上都恒定时，才能算完整条点积再乘一次 scale。比如两块部分和 P₀=8、P₁=8，scale 乘积分别是 1 和 1/8，正确结果是 9；把两块加到 16 再乘其中某块的 scale 就算错了。常见配置：MXFP4 通常是 32 个元素配 E8M0 scale；NVFP4 典型是 16 个元素配 E4M3 scale，软件格式还能再叠一层张量级缩放；MXFP8 典型是 32 个元素配 E8M0。量化分组大小、单条 MMA 的 K 宽度、软件跨 MMA 提升间隔是三个独立参数，调算子时别混为一谈。[PTX 块缩放语义](https://docs.nvidia.com/cuda/parallel-thread-execution/#tcgen05-block-scaling) · [NVIDIA NVFP4 格式说明](https://developer.nvidia.com/blog/introducing-nvfp4-for-efficient-and-accurate-low-precision-inference/)

目前关于内部细节最硬的公开证据，来自针对指定指令的数值探针：

| 独立原始研究 | 实验拟合结果 | 适用范围 |
|---|---|---|
| [Khattak 与 Mikaitis，v4 表 3/4、图 5](https://arxiv.org/html/2512.07004v4#S5) | 密集 native FP8、K32：H100 WGMMA 对齐参数 (2,13)，定点求和模型宽 21；B200 非块缩放 tcgen05 对齐参数 (2,25)，定点宽 33。同文 FP16/BF16→FP32 两代均拟合为 25 个小数对齐位 / 32 位求和宽 / K16；TF32→FP32 为 25 / 31 / K8 | 模型宽含符号位、整数空间与对齐位，刻画的是所测指令的定点行为，而非 21/33 位浮点格式或物理布局。所测工具链下同名 PTX 可能降成不同 SASS，分析时得核对 native 指令 |
| [SF Tensor 的 B200 探针、公开数据及模型](https://sf-tensor.com/engineering/bitwise-tcgen05) | 非块缩放 F8/F6/F4 及所测 MXF8F6F4 符合以最大原始指数为参考、向低位延伸 25 位的对齐模型；MXF4/NVFP4 家族符合更宽、由原始乘积和 scale 指数共同影响的窗口，NVFP4 路径可拟合「先合 4 项再截断」的局部分组；在 C 指数主导的特定探针中还能看到 K16 块级截断边界 | 25 是对齐窗口模型参数，和上一行 33 位总和宽口径一致、互不冲突；更宽的窗口只刻画所测路径，并非通用的「39 位 FP4 累加器」。模型解释了外部观测，实际 RTL、流水阶段数和 Rubin 行为仍未公开 |

## 3. 真正经历了哪几次累加？

以 M×K 乘 K×N 为例。切 M/N 算的是不同输出，切 K 才是在给同一个输出攒部分和。记住这句，大部分「只要并行就一定有全局累加」的误会就消掉了。

```text
乘数 + scale
    ↓
MMA 指令内部：若干乘积 / 块部分和 → 对齐 → 局部归约 → C/D 槽
    ↓
同一输出 tile 沿 K 循环：保留局部和，可定期提升到另一累加槽
    ↓
[仅当 Split-K] 多个 CTA 的部分和 → workspace / 原子或第二步归约
    ↓
[仅当跨设备切 K] rank partial → AllReduce / ReduceScatter
    ↓
完整和 → α/β、bias / 激活等 epilogue → 最终输出格式
```

1. **指令内部**：典型做法是并行生成乘积，按指数对齐到共同或分组的定点空间，再归约进入下一级。对齐时会把小项的低位截掉，树或阵列的分组决定了舍入位置。多操作数归约的 MMA 和标量 FMA 链是两码事：单条 IEEE 标量 FMA 只保证单个 `ab+c` 融合后舍入一次，长点积仍会经过多次舍入。
2. **CTA 内沿 K**：同一个 tile 由同一条 warp 或线程块持续发 MMA。比如 K=4096 配 K32 指令，共需 128 次逻辑 MMA 贡献；每 4 条提升一次，外层就合入 32 个部分和。只要局部 C 在每条指令里都重新对齐，就不能光看槽位叫 FP32 就按标量 FP32 加法估误差。流水重叠和双缓冲属于执行调度，数值上没有多出独立部分和。[CUTLASS GEMM 分块](https://docs.nvidia.com/cutlass/4.8.1/media/docs/cpp/efficient_gemm.html)
3. **单设备跨 CTA**：M/N 小、K 大时，Split-K 能多拉起 CTA 提并行度，代价是多出部分和归约、workspace 或原子更新。排查时盯紧三点：partial 用哪种格式写出、归约途中是否又窄化、最后哪一步做 cast。[cuBLAS 数值行为](https://docs.nvidia.com/cuda/cublas/#gemm-algorithms-numerical-behavior)给出了计算类型高于输出类型时的中间溢出案例。`CUBLAS_MATH_DISALLOW_REDUCED_PRECISION_REDUCTION` 约束的是对应 cuBLAS 路径的低精归约，会保留 Split-K，也不会改写 Tensor Core 内部精度；cuBLASLt 要另查算法和 reduction scheme。
4. **跨设备**：行并行线性层前向切 K，必须汇总各 rank 的 partial；列并行前向通常切 N，拼的是不同输出分片（反向要另看）。各 rank 可以先在 FP32 攒好局部和，再转成 BF16 发送。通信 API 的 datatype 只定义接口契约，协议和算法内部的临时精度另算。拓扑、环或树结构、分块方式都会改变加法顺序。[Megatron Core 并行层](https://docs.nvidia.com/megatron-core/developer-guide/latest/apidocs/core/core.tensor_parallel.layers.html) · [NCCL 集合接口](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/api/colls.html)
5. **片尾**：bias 和 βC 只应作用一次，要等完整归约完成；非线性通常也如此。库常常把这段融合进主算子，记录时把 epilogue 计算类型和最终存储类型拆开写。最后写 BF16 一样可能是前面 FP32 累加；反过来，最后转 FP32 也救不回前面已经丢掉的位。

再往深走一层：定点对齐后，如果同号项幅度相近，无溢出地合并 p 项，整数侧最坏要多留约 ⌈log₂ p⌉ 个增长位，但加宽整数侧救不回指数对齐时截掉的小数位。硬件既能用归约树并行合并，也能用输出驻留的脉动阵列，让部分和留在处理单元（PE）里、随 A/B 沿阵列流动逐拍更新。两种做法算出同一个矩阵乘法，中间舍入点却可以不同。Hopper 和 Blackwell 的门级拓扑目前未公开。按阵列数据流打个比方：输出驻留在一个 PE 里，每拍吃进新的 aₖ、bₖ 更新局部和，搬运部分和少；在空间上并行切开 K 分段，则需要再把多个局部和合起来，换取小 M/N 下的并行度。光看 PE 个数推不出归约位宽。

三个可以手算的边界案例：

- **标准 FP32 加法也看顺序。** RNE 下，(2²⁴+1)−2²⁴ 得 0，(2²⁴−2²⁴)+1 得 1。
- **跨卡 cast 自己就能制造误差。** 精确的 rank partial 是 257 和 −256，真值为 1；257 转 BF16 恰好落在 256 与 258 中间，RNE 取 256，之后就算拿 FP32 归约也只剩 0。
- **FP16 的 Split-K workspace 能把有限值变成 NaN。** 取四个可由 FP16 乘数构成的贡献：40000、40000、−40000、−40000。两个 FP32 局部和是 ±80000，先合再转 FP16 得 0；各自先写进 FP16 的话，RNE 下直接变 ±Inf，再相加就成了 NaN。

整数边界好算得多，但照样会溢出。S8×S8 最坏同号积达 16384；从 C=0 开始，连加 131072 项就会越过有符号 32 位正上限，实际还要算进已有 C、zero point 修正和中间归约。S32 出口既保不住任意长的 K，也没写死饱和还是回绕：Hopper WGMMA INT8 默认溢出回绕，加 `satfinite` 才饱和；B200 要查 `i8` 描述符里的模式。至于 INT4，兼容的 warp-level PTX 只是保留指令接口，要确认芯片有没有原生高吞吐双 INT4 路径，直接看目标架构编译后的机器指令。

## 4. 其他芯片：公开规格与未披露细节

| 芯片/单元 | 公开资料确认的路径 | 仍未披露或需单独核对 |
|---|---|---|
| AMD MI300X / CDNA3 | MFMA 支持 FP16/BF16、FP8/BF8 乘数和 F32 C/D；INT8 路径用 I32；另有 F32 乘数的 F32 MFMA | CDNA3 FP8 遵循该代 FNUZ 等约定，比特布局与 H100 同名格式不直接互通 |
| AMD MI355X / CDNA4 | 缩放 MFMA 支持 FP8/FP6/FP4，沿 K 每 32 元素配 E8M0 scale、F32 C/D；ISA 描述为块点积缩放后累加；另有 BF16/FP16、F32 与整数路径 | 公开了 F32 槽及指令级舍入/次正规数规则，未披露内部保护位，也不等于逐项 IEEE FMA |
| Google Cloud TPU MXU | Google 明确 BF16 乘数配 FP32 累加；新代按代际另列 FP8、INT8 支持，与 BF16 文档分开 | 公开了 FP32 累加与 systolic 阵列数据流，未对每种低精度变体给出逐位等价保证 |
| Intel Gaudi 3 MME | 公布 FP32 累加器，列出 FP8 E4M3/E5M2、BF16、FP16、TF32、FP32 矩阵路径；公开材料描述为输出驻留 systolic MME | 各模式的内部归约位数、分组和舍入行为未公开 |
| 昇腾 950DT/PR | MmadMx 公开 FP4 族内 E1M2/E2M1、FP8 族内 E4M3FN/E5M2 的混合组合，按 K32 用 E8M0 缩放、FP32 bias 与 FP32 L0C；C 接口允许将 L0C 原值作累加初值；另有 BF16/FP16 的 float MMAD 路径 | 文档未涉及 FP4×FP8 混乘，也未披露阵列内部归约、保护位和逐项舍入；普通 Mmad 的原生 FP8 模式与 MmadMx 分开查 |

来源：[AMD CDNA3 ISA](https://www.amd.com/content/dam/amd/en/documents/instinct-tech-docs/instruction-set-architectures/amd-instinct-mi300-cdna3-instruction-set-architecture.pdf) · [AMD CDNA4 ISA](https://www.amd.com/content/dam/amd/en/documents/instinct-tech-docs/instruction-set-architectures/amd-instinct-cdna4-instruction-set-architecture.pdf) · [Google TPU 架构](https://docs.cloud.google.com/tpu/docs/system-architecture-tpu-vm)与[BF16 精度说明](https://docs.cloud.google.com/tpu/docs/bfloat16) · [Gaudi 3 白皮书](https://cdrdv2-public.intel.com/817486/gaudi-3-ai-accelerator-white-paper.pdf)及[MME 架构资料](https://cdrdv2-public.intel.com/845118/gaudi-3-ai-accelerator-30-3-30.pdf) · [昇腾 MmadMx 类型表](https://asc.gitcode.com/api/SIMD-API/basic_api/cube_compute_ISASI/mmad_compute/MmadMx.html)、[FP32 累加初值 C 接口](https://asc.gitcode.com/api/SIMD-API/c_api/cube_compute/mmad_compute/asc_mmad_mx.html) · [CANN Mmad 类型](https://www.hiascend.com/document/detail/zh/canncommercial/83RC1/API/ascendcopapi/atlasascendc_api_07_0249.html)及 [L0C 留存说明](https://www.hiascend.com/doc_center/source/en/CANNCommunityEdition/900/programug/Ascendcopdevg/atlas_ascendc_best_practices_10_0023.html)。

## 5. 怎么测，才能定位该修哪一层？

先建两份参考，别直接拿最终 BF16 结果去减 FP32 GEMM。第一份用 FP64 或更高精度算原始 A、B 的乘积和；第二份用同一套参考算法算实际量化码值加实际 scale 对应的 Â、B̂。两份参考之差主要反映输入量化误差；设备输出与第二份之差，才装进了 MMA、跨块/跨卡归约和片尾误差。逐元素误差能拆开看，误差范数不能直接相减。抵消严重的输出真值接近零，最大相对误差极易失真；建议同时报非有限值、绝对误差分位数、相对 Frobenius 误差，以及逐输出绝对误差除以 Σ|aₖbₖ|（零分母单独标记）。

| 顺序 | 固定什么 | 只切什么 / 观测什么 |
|---|---|---|
| 1. 确认真实算子 | 卡型、编译器/驱动、同一输入码值、同一 scale | 单卡单 tile、FP32 写回、关 Split-K，记下实际指令；对单条 MMA 探测一个大项加一串小项、正负相消、指数差、tie 与次正规数 |
| 2. 确认长 K 漂移 | 同一算子家族与输出类型 | 扫 K、K-block 边界和提升间隔；对照 fast 与较高精路径，同时看时间、吞吐以及额外寄存器和带宽 |
| 3. 确认 kernel 级归约 | 输入及量化参考 | 分别改 Split-K 开关、分片数量、workspace 精度和输出格式；抓中间 partial，把调度变化和精度变化拆开测 |
| 4. 确认跨卡归约 | 每个 rank 的部分和语义和业务输入 | 对比写回前后、发送前后及归约输出；对同样部分和在主机侧做高精度参考，扫通信 dtype、算法、TP 规模与拓扑 |
| 5. 回到训练/推理业务 | 相同模型与质量条件 | 训练拆测 fwd、dgrad、wgrad，覆盖真实 K、长尾梯度和收敛；推理拆测 prefill/decode、长上下文、MoE 小/大 batch，看质量与性能的 Pareto |

做性能建模时，我会给每条 GEMM 记齐这条链路：**存储格式 → 真实乘数 → MMA C/D → 周期提升 → Split-K partial → collective dtype → epilogue/output**。计算上限按实际指令峰值选，带宽按物理 dtype 加 scale、workspace 和通信 buffer 算；软件 FP32 提升或额外归约单独计账，别藏进低精 TFLOPS 规格表。跨平台对比也用同一套起手式：先跑单卡、FP32 输出、固定真实输入的探针锁住各自数值路径，再到相同精度目标下比吞吐。

公开文档和已有实验能钉住指令契约与外部可测的舍入行为；未披露的晶体管级加法宽度，就老实留白，别用一个看着精确的数字去填。同品牌换代也得重新测——例如 [NVIDIA Rubin 架构说明](https://developer.nvidia.com/blog/inside-the-NVIDIA-rubin-platform-six-new-chips-one-ai-supercomputer/)公布了格式和编程兼容性，它和 B200 是否逐位一致、内部位宽是多少，都得等后续披露或实测确认，本文不把 B200 的位宽移植过去。
