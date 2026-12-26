---
layout: post
title: "DeepSeek 昇腾开源两个月：拆解 950DT 通信、低精算子与 V4.1 推理链"
date: 2026-11-27T18:23:00+08:00
last_modified_at: "2026-12-22"
summary: "梳理 DeepEP-Ascend V1.1、DeepGEMM、FlashMLA、DeepSelect、DeepJIT 和 DeepInfer 的公开提交，核对 950DT 的 EP 带宽、低精算子与实际运行时依赖，并给出下一轮训推测试重点。"
section: explainer
label: "DeepSeek 源码与昇腾系统"
tags: [DeepSeek, 昇腾, 950DT, DeepEP, MoE, 低精度, 推理]
demo: false
sources:
  - title: "DeepEP-Ascend V1.1 合入 #32"
    url: "https://github.com/deepseek-ai/DeepEP-Ascend/pull/32"
  - title: "DeepGEMM-Ascend 11 月更新 #35"
    url: "https://github.com/deepseek-ai/DeepGEMM-Ascend/pull/35"
  - title: "FlashMLA 昇腾融合与 head128 #255"
    url: "https://github.com/deepseek-ai/FlashMLA/pull/255"
  - title: "DeepInfer 公共主线快照与子模块"
    url: "https://github.com/deepseek-ai/DeepInfer/tree/a679bb86ce36e883a98a97733492b686e5b9a08e/vendor"
  - title: "vLLM Ascend 950DT V4.1 Flash 双机部署更新"
    url: "https://github.com/vllm-project/vllm-ascend/pull/23365"
---

过去两个月，DeepSeek 在昇腾上的开源从单点算子推进到了能追到源码的 V4.1 运行链。9 月底放出 950 算子与通信库，10 月开源 DeepInfer 离线引擎，11 月底集中更新通信、注意力和融合 MoE。但顺着代码往下查，有个细节比峰值数字更关键：公开的 DeepInfer 主线既锁着较早版本的 FlashMLA，模型层又把融合注意力开关限定在 GPU 上。库里有算子、模型能跑通、线上真走到了新算子，排查时得按三件事分别核实。

本文梳理 2026 年 9 月 27 日至 11 月 27 日的公开变动。在 [deepseek-ai 的 47 个公开 GitHub 仓](https://github.com/orgs/deepseek-ai/repositories)里，组织级检索命中 66 个已合 PR 候选；同时核对了重点仓的默认分支历史、直接提交和子模块引用。下文按上游主线、上游开发分支、生态适配和作者自报实测分开陈述。

## 一、两个月到底合了什么？

| 时间 | 公共仓与改动 | 对昇腾工程的意义 |
|---|---|---|
| 9/29–30 | [DeepEP-Ascend 首次公开](https://github.com/deepseek-ai/DeepEP-Ascend/tree/3b25377)、[DeepGEMM-Ascend 首发](https://github.com/deepseek-ai/DeepGEMM-Ascend/tree/8491bbb)、[FlashMLA #229](https://github.com/deepseek-ai/FlashMLA/pull/229)、[DeepSelect #23](https://github.com/deepseek-ai/DeepSelect/pull/23)、[TileKernels v2.0 #34](https://github.com/deepseek-ai/TileKernels/pull/34) | 集齐 950 的 EP、低精 GEMM、V4.1 稀疏注意力、TopK 与通用量化算子。FlashMLA 同步切换缓存格式，移除了主线旧模型和 Hopper 支持。 |
| 10/14–20 | [DeepGEMM-Ascend #12](https://github.com/deepseek-ai/DeepGEMM-Ascend/pull/12)、[TileKernels v2.1 #38](https://github.com/deepseek-ai/TileKernels/pull/38)、[DeepInfer 首发快照](https://github.com/deepseek-ai/DeepInfer/tree/d585e6542c0571176272d703f03c4807ae901284)、[deepseek-recipe 0.2](https://github.com/deepseek-ai/deepseek-recipe/blob/93b0fd2/CHANGELOG.md) | 算子端补齐 sparse/paged MQA 打分与 GEMM 接口；引擎支持 V4.1-Flash-1017 离线运行。recipe 负责 prompt 编码与流式解析，覆盖工具调用、续写、推理段和 logprobs。 |
| 11/3–24 | [EP #8](https://github.com/deepseek-ai/DeepEP-Ascend/pull/8)、[DeepJIT #38](https://github.com/deepseek-ai/DeepJIT/pull/38)、[#48](https://github.com/deepseek-ai/DeepJIT/pull/48)、[#53](https://github.com/deepseek-ai/DeepJIT/pull/53) | 迁移到官方 SIMT API，加入并行预编译和按需 AICPU 启动；PyTorch 2.13+ 通过稳定 C++ ABI 取 NPU stream。 |
| 11/26–27 | [DeepGEMM-Ascend #35](https://github.com/deepseek-ai/DeepGEMM-Ascend/pull/35)、[FlashMLA #255](https://github.com/deepseek-ai/FlashMLA/pull/255)、[DeepSelect #37](https://github.com/deepseek-ai/DeepSelect/pull/37)、[DeepEP-Ascend V1.1 #32](https://github.com/deepseek-ai/DeepEP-Ascend/pull/32)、[TileKernels v2.2 #51](https://github.com/deepseek-ai/TileKernels/pull/51) | 从单算子扩到注意力与 MoE 融合、FP32 TopK 和归约、冗余专家及 CP/DP 通信原语。v2.2 的源码改动覆盖两套后端上的量化、SwiGLU、mHC、Engram 和 MoE gate 路径。 |

## 二、DeepEP-Ascend V1.1：从搬 token 到管理专家与多类通信

初始化和数据面要分开看。[拓扑发现代码](https://github.com/deepseek-ai/DeepEP-Ascend/blob/f5ea304/csrc/comm/topology.cpp#L127-L152)先从本地 CANN 拓扑接口读出域与 plane 信息，再用 PyTorch ProcessGroup 交换各 rank 的报告；本地探测失败也会参与交换，避免一端抛错导致其他 rank 干等。新版移除了 HCOMM bootstrap、拓扑探测和 UBMEM 通道对 HCCL runtime 的直接依赖。[构建脚本仍链接](https://github.com/deepseek-ai/DeepEP-Ascend/blob/f5ea304/setup.py#L130) HCOMM、AscendCL、torch_npu 和 topoaddrinfo，应用层仍可选 HCCL ProcessGroup。跨 scale-up 域则另需 UB_RTP 通道。这里的 plane 指该通信栈自身的拓扑划分，与以太网的多轨或多平面部署分属两套概念。

DeepJIT 的 [AICPU bootstrap #48](https://github.com/deepseek-ai/DeepJIT/pull/48) 把按需编译的 loader 放进应用的 AICPU 调度进程，使其直接访问该进程的 URMA/UBMEM 资源；并行预编译则把编译开销挪出正式运行。[DeepJIT #53](https://github.com/deepseek-ai/DeepJIT/pull/53) 在 950/CANN 9.3/PyTorch 2.13 上跑通了作者自报的 AICPU 和 SIMD/SIMT 等功能测试。稳定 ABI 解除了扩展对 `libtorch_npu.so` 的直接链接，模型运行时仍由 torch_npu 支撑。另外，DeepEP-Ascend V1.1 锁的 DeepJIT 子模块还是 `b1221a1`，早于 #53；要用上最新构建能力，得单独升级子模块。

![DeepEP-Ascend 冗余专家流程：负载统计生成 slot 映射、原权重预取给副本、原体和副本分担同一逻辑专家的 token，然后按映射将副本梯度用 FP32 累加至原专家。]({{ '/assets/deepseek-ascend-eplb-module-flow.svg' | relative_url }})

*算法图解：沿单个逻辑专家 E 跟踪数据流——路由指向物理 slot，权重与梯度走独立路径。图里串起的是 V1.1 提供的原语，框架侧需显式接入。* [查看原图]({{ '/assets/deepseek-ascend-eplb-module-flow.svg' | relative_url }})。

训练侧最值得盯的是冗余专家的完整闭环。[三个公开接口](https://github.com/deepseek-ai/DeepEP-Ascend/blob/f5ea304/deep_ep/buffers/ep.py#L642-L728)分别负责统计与物理 slot 重映射、向冗余 slot 预取专家权重，以及按同一张映射把副本的 FP32 梯度累加回原专家。预取提交、CQ 完成和退出屏障彼此解耦，调用方得显式等待对应的 handle。重映射能缓解最慢 rank 的负载压力，代价是复制权重吃显存和带宽，反向还要多一轮梯度回收；只有省下来的关键路径时间盖过新增的暴露开销，整步才会提速。目前开源仓交付的是这组原语，百卡训练收敛和端到端 MFU 数据尚未公开。

EP 与 Bucket 的能力边界也得划清。V1.1 新增 buffer resize、FP32 combine、确定性 FP32 all-reduce、可跨域的 Bucket reduce-scatter/all-gather、CP ring 以及 standby buffer 接管。其中 CP ring 和冗余专家的权重/梯度交换留在 scale-up 域内，Bucket 则支持混合域；EP 自身的 hybrid dispatch/combine 和图捕获仍不在已支持清单里。[README 的限制说明](https://github.com/deepseek-ai/DeepEP-Ascend/blob/f5ea304/README.md#ongoing)也继续把 PP/Engram 标为实验性质。备用 buffer 和可恢复错误给了上层更大的处置空间，能否真正继续训练，要盯恢复后的首个成功 collective 和第一次完成的优化器更新。

### EP64/128 的三百多 GB/s 测了什么？

| 规模 | Dispatch | Combine |
|---|---:|---:|
| EP8 | 373–375 GB/s | 345–347 GB/s |
| EP64 | 323–327 GB/s | 294–298 GB/s |
| EP128 | 313–320 GB/s | 272–278 GB/s |

这组数来自 [DeepEP-Ascend README](https://github.com/deepseek-ai/DeepEP-Ascend/blob/f5ea304/README.md#performance)，测试环境为 950DT、CANN 9.2、手工配置 PoC HDK，走外部 Clos，配置为 16,384 tokens/rank 容量、hidden 7168、top-6、256 experts、FP8 dispatch 和 BF16 combine。规模从 EP8 扩到 EP128 后，dispatch 仍保持在 310 GB/s 以上，combine 保持在 270 GB/s 以上。表格区间取自各 rank，反映的是卡间分布。两列各自按本阶段时长计时，包含 issue/drain，不含最终 epilogue。[测试代码](https://github.com/deepseek-ai/DeepEP-Ascend/blob/f5ea304/tests/ep/test_ep.py#L412-L416)按接收 token 的逻辑张量字节做分子，本地 token 也计入在内，因此它反映的是逻辑吞吐，与板端 TX+RX 物理计数分属两套指标，两列 GB/s 也各自独立。这张表在初版 [`3b25377`](https://github.com/deepseek-ai/DeepEP-Ascend/blob/3b25377/README.md#performance) 里就已存在，衡量的是首发基线；要看 V1.1 的通信改动，建议把逻辑字节吞吐、双向物理链路计数、完整调用耗时和整层暴露时间四项分开重测。

## 三、低精栈：把位宽、搬运和融合分开算账

### DeepGEMM-Ascend：4-bit 权重有两条不同的上限

![950DT 大形状稠密 GEMM 微基准：BF16 乘 BF16 431，FP8 乘 FP8 和 FP8 乘 FP4 均为 861，FP4 乘 FP4 为 1701 TFLOP/s。]({{ '/assets/deepseek-ascend-bench-gemm.svg' | relative_url }})

*图解：据下文 DeepGEMM-Ascend README 重绘，取自 CANN 9.2 大形状微基准。* [查看原图]({{ '/assets/deepseek-ascend-bench-gemm.svg' | relative_url }})。

[950DT 冷 L2 大矩阵基准](https://github.com/deepseek-ai/DeepGEMM-Ascend/blob/fd5d22d/README.md#dense-gemm)统一取 M=4096、N=7168、K=16384：

| 输入乘法格式 | 实测 | 项目采用的峰值 |
|---|---:|---:|
| BF16 × BF16 | 431 TFLOP/s | 432 TFLOP/s |
| FP8 × FP8 | 861 TFLOP/s | 865 TFLOP/s |
| FP8 × FP4 | 861 TFLOP/s | 865 TFLOP/s |
| FP4 × FP4 | 1,701 TFLOP/s | 1,730 TFLOP/s |

在这个大形状下，W4A8 和 W8A8 撞到的是同一条矩阵算力上限（861 TFLOP/s，对项目峰值 865 TFLOP/s），只有切到 W4A4 才会翻倍到 1,701 TFLOP/s。W4A8 的价值在权重体积更小，有望减轻小 M 时的搬运压力；但大矩阵打满算力单元的前提在小 M 上并不成立。同一份基准换到 FP8、N=2112、K=7168，M=4096 能跑到 790 TFLOP/s，降到 M=128 就掉到 258 TFLOP/s。真跑模型 decode 时，expert token 偏斜还会把各分组的 M 拆得更散。此外，README 这组数据测于 CANN 9.2，11 月新源码已要求最低 CANN 9.3.0，评估 #35 的收益需在 9.3.0 上重新跑对照。

[11 月的 #35](https://github.com/deepseek-ai/DeepGEMM-Ascend/pull/35) 真正值钱的地方在削减重复读写和串行段。MegaMoE 把 dispatch、两次 grouped GEMM、SwiGLU 和 combine 合进一段，可选在 combine 后接 FP32 RMSNorm，并针对偏斜与低延迟 decode 补了路径；Shifted mHC 推理支持 NPU 图回放。FP8 随机舍入目前作为部分输出 epilogue 的选项提供，面向局部输出控制，训练全图的 FP8 梯度和收敛仍待单独验证。跨平台移植还有个容易踩的坑：昇腾按 K 方向两两把 UE8M0 scale 打包进 int16，布局采用 MN-major。接口兼容归接口兼容，权重、scale 和 KV 布局还得按后端各自转换。

### FlashMLA 与 DeepSelect：DSA 得连着整条链一起测

![DSA 的数据路径：MQA 打分、TopK 选位置、按索引读稀疏 KV。核对版本和开关后，再检查实际调用的算子。]({{ '/assets/deepseek-ascend-dsa-stack.svg' | relative_url }})

*图解：按公开调用链重绘；各模块名称对应具体实现，实际版本与融合路径随引擎而异。* [查看原图]({{ '/assets/deepseek-ascend-dsa-stack.svg' | relative_url }})。

![DSA：索引 Q 用 index key cache 打分，TopK 只给位置；独立 attention Q 用这些位置取到的 KV 重新计算注意力输出。]({{ '/assets/deepseek-ascend-dsa-module-flow.svg' | relative_url }})

*算法图解：索引器的 TopK 分数只用来选位置，最终 softmax 权重由注意力分支重新算。图里的 gather 表示逻辑读取阶段，后端可按融合能力省掉选中 KV 的 HBM 物化。* [查看原图]({{ '/assets/deepseek-ascend-dsa-module-flow.svg' | relative_url }})。

V4.1 的索引器先做 MQA logits 打分，再做 TopK，最后按索引读稀疏 KV。从 [DeepInfer 的索引器实现](https://github.com/deepseek-ai/DeepInfer/blob/a679bb8/deepinfer/model_executor/models/v4_modules/index_attn.py)能看到 paged/sparse MQA 怎么接上 DeepSelect。11 月 DeepSelect 给昇腾追加了 FP32 TopK，补上了采样和 logits 提取的又一段开销；README 报的是特定形状相对 `torch.topk` 的算子对比，落到整模型里的收益比例还要另测。

[FlashMLA #229](https://github.com/deepseek-ai/FlashMLA/pull/229) 把 V4.1 decode KV 改成了量化值与 scale 按 token 相邻存放。典型 FP8 记录为 512+16=528 B；FP4 为 256+32=288 B，且接口规定 FP4 仅作 FP8 主 cache 旁的 extra cache 使用。这两个字节数是算子层单条记录的格式尺寸，与整模型每 token 的 KV 占用分开计算，旧版引擎、P/D 传输和外部 KV 池之间也得先对齐格式再互通。11 月 [#255](https://github.com/deepseek-ai/FlashMLA/pull/255) 扩到 128 个 Q heads，并新增融合路径，把 Q 侧 RoPE、注意力、O 侧逆 RoPE 和 FP8 cast 连成一步；接口支持可选 Q-norm，V4.1 当前不用。

README 把普通稀疏 prefill/decode 的最高值从 410/360 提到了 425/372 TFLOP/s，新融合路径单报 406/350。这些数字各取独立测试的最高点，评估时要统一形状。看融合路径合不合算，我会直接拿它和拆开跑各阶段的耗时总和比——只要省下 launch 和中间张量的 HBM 写回，就算核心矩阵 FLOP/s 略低，端到端也赚了。另外，该仓的稠密 MHA 前反向核目前仅面向 CUDA，昇腾版 FlashMLA 覆盖的是推理前向。

## 四、调用链核查：11 月这批合入跑到哪了？

| 路径 | 公开快照确认的现状 | 尚未闭环的缺口 |
|---|---|---|
| DeepInfer 上游默认分支 | [`a679bb8` 的 vendor](https://github.com/deepseek-ai/DeepInfer/tree/a679bb86ce36e883a98a97733492b686e5b9a08e/vendor) 固定了 EP `3b25377`、GEMM `3a35326`、FlashMLA `2e5429f`、DeepSelect `bfa4507`。[注意力开关](https://github.com/deepseek-ai/DeepInfer/blob/a679bb8/deepinfer/model_executor/models/v4_modules/attn.py#L84-L92)要求 `PLATFORM.is_gpu`；[MegaMoE 开关](https://github.com/deepseek-ai/DeepInfer/blob/a679bb8/deepinfer/model_executor/models/v4_modules/mlp.py#L177-L188)放行了昇腾 FP8×FP4；名为 `is_within_nvl_domain` 的[拓扑辅助函数](https://github.com/deepseek-ai/DeepInfer/blob/a679bb8/deepinfer/model_executor/parallel_utils/parallel_state.py#L130-L134)在 NPU 分支直接返回 `True`，实际上没做域检查。 | 只升子模块还开不出 Ascend fused attention，11 月新算子进入正式服务的调用记录也尚未公开。README 里的离线吞吐曲线出自 SM100，batch-invariant 和确定性采样同样限定 NVIDIA。 |
| vLLM Ascend 独立适配 | [1017 部署文档](https://github.com/vllm-project/vllm-ascend/blob/main/docs/source/tutorials/models/DeepSeek-V4.1-Flash.md#72-accuracy-results)列出 A3 W4A8 与 950DT 原生 MXFP 两套部署，GPQA 分别为 89.9 和 90.4。[#23365](https://github.com/vllm-project/vllm-ascend/pull/23365) 补了双机 DP8/TP1、Mooncake V2 传输和 Memcache，`enable_fused_mc2: 3` 依赖 `cann_ops_transformer`。 | 0.5 分差跨越了不同硬件与量化方案，归因需要控制变量。新双机配方目前只过了文档、脚本和 CI 校验，PR 说明尚未实机验证；名字同样叫 MegaMoE，是否调用 DeepGEMM-Ascend #35 还要核对符号。 |

真正决定能不能上线的往往是运行时小约束。[#21397](https://github.com/vllm-project/vllm-ascend/issues/21397) 记录过 950DT 原生 MXFP routed-expert 路径的一个对齐限制：1017 中间维度 2304 在 TP8 下 gate+up 是 576，撞不上该 SwiGLU 量化核的 128 对齐要求，卡在了特定版本与这条路径的对齐条件上。[外部 KV 命中](https://github.com/vllm-project/vllm-ascend/blob/3ed46a4360b375b0bd28d8382d8d310bcb66f157/docs/source/tutorials/models/DeepSeek-V4.1-Flash.md#L1922-L1953)也建议单拉出来验：关掉本地 prefill 前缀缓存，复用同一前缀、更换后缀，采集所有 prefill rank 计数、MetaService DRAM get-hit 增量和实际 load 日志。Decode 侧的 external hit 混进了 PD 传输，单看它分不清 DRAM 命中。

## 五、旁线动态：NVIDIA、存储与客户端

- **NVIDIA 通信和算子同步演进。** [DeepEP V2.5](https://github.com/deepseek-ai/DeepEP/pull/763) 拆出 EP/PP/Engram/Bucket，移除了 V1/NVSHMEM，切到 DeepJIT；[V2.6](https://github.com/deepseek-ai/DeepEP/pull/841) 补了跨域冗余映射、copy-engine collective 图捕获、CP ring 和 FP32 combine。[CUDA DeepGEMM 11 月版](https://github.com/deepseek-ai/DeepGEMM/pull/525) 同样加上了低延迟 MegaMoE、RMSNorm 和 FP8 随机舍入。API 趋同方便上层复用，底层同步与访存仍各走各的：NVIDIA 是 NVLink/RDMA，昇腾是 UBMEM/URMA。
- **RTX PRO 6000 展示了拓扑本身的分量。** DeepInfer 的 [SM120 #289](https://github.com/deepseek-ai/DeepInfer/pull/289) 和 [Cake MegaMoE #291](https://github.com/deepseek-ai/DeepInfer/pull/291) 合进了 `nv-dev` 开发分支。八卡实测 decode 从 7.18 升到 9.93 steps/s，prefill 从 4520 降到 4457 tok/s/GPU。旧路径有大量 peer 流量绕道 NIC，新路径利用了可达的 PCIe P2P 并融合 MoE 步骤。这次同时改了传输和算子执行两层，收益对应的是整组改动在 PCIe 拓扑上的表现。
- **3FS 修的是正确性，Harness 属于客户端生态。** 3FS 补了 [COW 截断并发读保护](https://github.com/deepseek-ai/3FS/pull/461)、[崩溃恢复保留删除意图](https://github.com/deepseek-ai/3FS/pull/462) 和 [RocksDB 迭代错误传播](https://github.com/deepseek-ai/3FS/pull/464)，加固的是数据一致性和错误处理。[DeepSeek Harness 0.2.3-alpha.2](https://github.com/deepseek-ai/deepseek-harness/tree/dsh-v0.2.3-alpha.2) 聚焦客户端与插件生态，独立于 NPU 算子链。

## 六、资源有限时，优先跑哪三组测试？

1. **通信：把 EP 数字折算回 step 瓶颈。** 在固定的商用 HDK、拓扑、rank 映射和路由分布下对照 V1.0 与 V1.1。分档扫小 batch、饱和流量和真实偏斜，在 EP64/128 记录 dispatch、combine、epilogue、最慢 rank 以及与 GEMM 重叠后的暴露时间。开冗余专家后，再补权重搬运字节、等待时间、梯度归约、峰值显存和整步 A/B。跨域场景先验实通道与拓扑，别只看 API 名字。
2. **推理：先盯住符号调用，再比性能。** 锁死 1017 权重、引擎和 CANN 版本，记录实际加载的模块、算子名和图模式。attention 融合、MoE 融合、KV 池三项拆开测：前两项固定 KV 精度/预算和路由，KV 池另扫复用率和容量。统一到达率、输入输出分布和推测解码配置，记下真实接受率，再报 TTFT/TPOT、p95/p99、客户端 SLO goodput 和接受的输出 token。具体排查项可对照[此前的昇腾 KV 命中正确性解读]({{ '/2026/11/26/ascend-kv-hit-correctness-gates/' | relative_url }})。
3. **训练：先过数值与故障恢复门禁，再算 MFU。** 锁定框架调用路径，对比 FP32 归约、EPLB 梯度回收、CP ring 与基线的数值、重算、显存和暴露时间，重点测恢复后首个真正完成更新的 step。计算 MFU 时，分子取模型约定的有效 FLOPs，分母取同一精度下的硬件峰值乘实际总步时；EP 有效 GB/s、GEMM 峰值和训练 MFU 分三栏记账。

**结论：** 950DT 现在已经备齐公开实现、单项数据和可查源码的 1017 部署，EP 专家复制闭环和低精融合都值得持续跟进。眼前最缺的是一份在同一运行栈上对比 11 月新提交前后的端到端结果。下一轮验证我会先确认新路径真的被调到，再量它到底削掉了哪一段关键路径。
