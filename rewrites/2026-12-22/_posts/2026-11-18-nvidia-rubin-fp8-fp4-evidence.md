---
title: "NVIDIA Rubin 低精度实测：FP8 训练、FP4 推理与 50 PFLOPS 的真实边界"
date: 2026-11-18T17:50:00+08:00
summary: "拆解 Rubin 的稠密与稀疏峰值、SM107 实测算子、模型精度和 MLPerf 整机成绩。FP8 训练和 FP4 推理证据扎实，FP4 大模型从零训练还缺 Rubin 同机等质量对照。"
last_modified_at: "2026-12-22"
section: explainer
label: "芯片与训推系统"
tags: [NVIDIA, Rubin, FP8, FP4, NVFP4, MLPerf, 低精度]
demo: false
---

Rubin 已经坐实了两件事：MXFP8 能显著拉快千卡训练，FP4 能在真实推理栈里兑现收益。还悬着的那件事是：同一套大型 MoE 训练跑在 Rubin 上，把 MXFP8 换成 NVFP4，等质量能净赚多少速度。

峰值规格、算子 A/B、精度消融和整机成绩各自回答一个问题。下面按这四层逐一拆开。

## 一、R200、VR200 和 50 PFLOPS 各指什么

NVIDIA 正式规格叫 Rubin GPU，基准表里写的是 VR200-288GB。部署商 [Verda](https://verda.com/blog/nvidia-vr200-r200-early-deployments) 在标题中用 R200 指代 HGX Rubin NVL8，用 VR200 NVL72 指代 Vera Rubin 整架。做芯片级 Time-to-Train 估算前，先核对落地的实际系统配置，别按缩写拆成两套数字。

Rubin 的 CUDA 计算能力是 10.7 / SM107（别误写成 SM110）。每颗 Rubin GPU 封装两个计算 die；一个 Vera Rubin Superchip 是 2 GPU 加 1 CPU，NVL72 整架是 72 GPU 加 36 CPU。下表每列都按 NVL72 系统内单颗 GPU 计算。

| 单 GPU 官方峰值 / 带宽 | GB200 NVL72 | GB300 NVL72 | Vera Rubin NVL72 | Rubin / GB300 |
|:--|--:|--:|--:|--:|
| FP8/FP6 稠密，PFLOPS | 5 | 5 | 17.5 | 3.50× |
| FP4 稠密，PFLOPS | 10 | 15 | 35（训练标称） | 2.33× |
| FP4 稀疏，PFLOPS | 20 | 20 | 50（推理标称） | 2.50× |
| BF16/FP16 稠密，PFLOPS | 2.5 | 2.5 | 4 | 1.60× |
| HBM 容量 | 186 GB（当前规格页） | 288 GB | 288 GB | 1.00× |
| HBM 带宽 | 8 TB/s | 8 TB/s | 19.2 TB/s | 2.40× |
| NVLink 双向合计带宽 | 1.8 TB/s | 1.8 TB/s | 3.0 TB/s | 1.67× |

来源：[Rubin NVL72 规格与脚注](https://www.nvidia.com/en-us/data-center/vera-rubin-nvl72/)、[GB200 NVL72](https://www.nvidia.com/en-us/data-center/gb200-nvl72/)、[GB300 NVL72](https://www.nvidia.com/en-us/data-center/gb300-nvl72/)、[Blackwell Ultra 数据表](https://resources.nvidia.com/en-us-gpu-resources/blackwell-ultra-datasheet)。Rubin 整架 3600 / 2520 / 1260 PFLOPS 分别对应稀疏 FP4、稠密 FP4 和稠密 FP8/FP6。

读这张表抓准一个比例：50 PFLOPS 是稀疏推理值，稠密 FP4 是 35 PFLOPS，从稠密 FP8 切到稠密 FP4 的纸面倍率是 2.00×（GB300 是 3.00×）。算代际增幅，真正跳得最大的是 FP8 的 3.50×，高于 FP4 的 2.33× 和 2.50×。表中把 FP8 和 FP6 并在一行，实际能跑到多少取决于 FP8 配方、缩放方式和 GEMM 形状。

带宽和功耗同样要锁定系统版本。Rubin NVL72 官方产品页现在写 19.2 TB/s（HBM）和 3.0 TB/s（NVLink），早期架构博文及 [HGX 页](https://www.nvidia.com/en-us/data-center/hgx/)部分单卡栏仍保留 22 / 3.6；做容量和性能预算时，统一取选定系统的那一组数。整架的 MaxP、MaxQ、MaxLPS 是三种机架运行档位，单卡 TDP 和电表实测功耗要另外核对。GB200 的 186 GB 按当前产品页双卡 372 GB 折半换算；遇到标称 192 GB 的机器，按具体 SKU 和运行时可用容量为准。

## 二、低精度究竟改了哪一段

| 公开格式 / 路径 | 数值与缩放 | 工程含义 |
|:--|:--|:--|
| FP8 E4M3 / E5M2 | E4M3 多一位尾数；E5M2 指数范围更大。张量或分块缩放另记。 | 都是 8 位输入，训练前向与反向常选用不同格式，精度和吞吐也随之分化。 |
| MXFP8 / MXFP4 | OCP MX：每 32 个元素共享 E8M0，FP4 元素为 E2M1。 | MXFP8 约 8.25 bit/元素，MXFP4 约 4.25 bit/元素，还要另算 padding、额外元数据和未量化模块。 |
| NVFP4（常规 E4M3 配方） | E2M1 数据，每 16 个元素配一个 E4M3 局部 scale，再叠加张量级缩放。 | 约 4.5 bit/元素，加张量尺度和对齐开销。更小的块和更细的局部尺度压住了部分离群损失，舍入误差仍在。 |
| W4A8 / W4A4 / W4A16 | 分别指权重和激活位宽；KV、累加与输出单列。 | W4A8 能走原生混合 MMA；W4A16 常先解包或反量化，实跑离 W4A4 峰值很远。 |

格式依据：[OCP MX 规范](https://www.opencompute.org/documents/ocp-microscaling-formats-mx-v1-0-spec-final-pdf)、[Transformer Engine NVFP4](https://docs.nvidia.com/deeplearning/transformer-engine/features/low_precision_training/nvfp4/nvfp4.html)。具体累加策略看实际 kernel：比如 CUTLASS 的 SM107 FP4 测试用了 FP32 累加，其他变体和训练图会按各自需求选择。

结合 [NVIDIA 架构说明](https://developer.nvidia.com/blog/inside-nvidia-rubin-gpu-architecture-powering-the-era-of-agentic-ai/)和 [PTX ISA](https://docs.nvidia.com/cuda/parallel-thread-execution/index.html)，Rubin 有三项具体改动：

- 加宽 K 维 MMA。支持的指令每拍吃进更多 K 维元素，收益来自发射、搬运和循环开销下降，叠加峰值提升。
- 3-bit LUT 存的是索引，区别于通用 FP3 运算。`tcgen05.mma` 的 `.decompress::lut::b` 通过片上 LUT 把 B 操作数还原成 E4M3，PTX 对 B 的类型、布局和架构目标都有约束。厂商称精度可接近 MXFP8，逐模型、逐层效果要按实测核验。此外，特定 NVFP4 指令支持 UE5M3 缩放，和常规 E4M3 配方、LUT 压缩是三条独立路径。
- 注意力中间值支持稀疏。架构示例先算稠密 QK，把中间值压成 2:4，再跑 softmax 和稀疏 PV。这是独立于 FP4 的稀疏通路，动态压缩本身带精度和执行开销。

## 三、SM107 上真正跑过的算子

| 实测项 | 测试条件 | 实测变化 | 工程含义 |
|:--|:--|:--|:--|
| vLLM MegaMoE | DeepSeek-V4.1-Flash；同 Rubin 上对比旧 MMA 与 SM107 K64 MXFP8×MXFP4；每 rank ≥8K tokens | 吞吐 +8–11% | 原生混合 MMA 和打包布局在大 token 批上兑现了实打实的收益。 |
| vLLM routed GEMM | 同 Rubin，低 batch 路由专家 GEMM | 快约 12% | 这组小批 shape 也吃到了红利，新 shape 仍需单测。 |
| vLLM query up-projection | `[M,1280]×[1280,32768]`，M=4K–32K；旧 cuDNN 内核换 FlashInfer CuTe DSL 的 SM107 K64 路径 | 内核快 13–18%；16K–32K 的 DEP2 step 耗时降 1.1–1.7% | 局部十几个点的加速摊到整步只剩 1% 出头；且库和内核同步更换，属组合优化收益。 |
| vLLM decode MQA logits | 同步启用 K128 FP4 MMA 和 6-token query tile | 快 15–22% | 指令与 tile 联合带来的增益。 |
| cuDNN FROST gated attention block | Rubin 212 SM，B=1，d_model=4096，Q/KV heads=32/2，head dim=256；同 causal shape 下比融合路径 | 4K：MXFP8 4.75×，MXFP4 weights 4.84×，MXFP4 weights＋NVFP4 O 4.87×；32K 对应 3.39× / 3.41× / 3.47× | 三列都相对同一条 BF16 PyTorch 链。4K 仅将权重换成 MXFP4，融合 block 提速约 1.9%；长序列部分差异落在控制组波动内，且伴随功耗限频。32K 非因果场景下，两个融合 NVFP4 O 模式比各自未融合版慢 11–12%，须按 shape 开关。 |

数据来自 [vLLM 真实权重与 token 的 forward profiling](https://vllm.ai/blog/2026-11-12-deepseek-v41-flash-vera-rubin)和 [cuDNN Gated Attention Block](https://docs.nvidia.com/cudnn/fe-oss-apis/gated_attention_block/)。cuDNN 这个 block 串了 projection、归一化、RoPE、SDPA、gate 和输出投影，FP4 只改了其中几段。vLLM 的 A/B 则发生在同一张 Rubin 上的指令路径切换。

[CUTLASS 4.8](https://docs.nvidia.com/cutlass/4.8.0/overview.html) 已提供 SM107 稠密 FP8、分块 FP8/FP4 测试和 CuTe 示例，Rubin 新接口仍处于预览阶段。目前公开数据能给具体 kernel、shape 和软件版本打分；要得出通用的 SM107 FP8/FP4 GEMM 利用率，或者验证跨代 2.33× 到底能落地多少，还缺两套 sweep：固定 M/N/K、scale、累加类型、频率和功率上限的跨芯片大矩阵测试，以及带真实专家负载分布的小 M grouped GEMM 测试。

## 四、训练：Rubin 强在 FP8，FP4 配方主要来自 Blackwell

| 实测 / 报告 | 规模、精度与对照 | 怎么读这组数 |
|:--|:--|:--|
| Rubin 实机，MLPerf Training v6.1 | DeepSeek-V3 671B，1024 GPU：GB200 12.360 min、GB300 8.033 min、Rubin 4.142 min。Rubin 跑的是 MXFP8，显式启用 FP8 attention 和 param gather。 | 相对 GB300 拿到 1.94× 的达标时间优势，属硬核整机成绩。跨代同时换了硬件、软件和并行实现，Tensor Core 只是其中一环。 |
| Rubin 实机，MLPerf RL | 1024 GPU 的 vLLM 路线：GB300 13.78 min、Rubin 10.94 min。Rubin actor 仅把路由专家线性层切到 MXFP8，rollout 保留多处高精度模块。 | 混合精度配置下的整套 RL 达标时间，关注的是端到端收敛耗时而非单一 decode 吞吐或 actor MFU。 |
| NVIDIA，12B hybrid，10T tokens | 低精预训练 NVFP4 对比 FP8，MMLU-Pro 62.58 vs 62.62（高精度评测）。 | 证明这套配方能稳住长程收敛；部署量化精度和 Rubin 加速幅度需要另测。 |
| NVIDIA，8B，1T tokens，Blackwell | B200 精度：MMLU 45.64 / 45.98（NVFP4 / BF16，均为 BF16 评测）。另组 GB200 吞吐：BF16 / MXFP8 / NVFP4 为 1165 / 1540 / 1850 TFLOPS/GPU。 | NVFP4 相对 MXFP8 为 1.20×，相对 BF16 为 1.59×；同时放大了 microbatch，并在尾部层保留 BF16。 |
| Thinking Machines，Inkling 2 Small，GB300 | 594B 总参 / 17B 激活；MoE 前向用 NVFP4，梯度路径主要 MXFP8，最后约六分之一层维持更高精度。作者报告比全 MXFP8 MoE 预训练快 8%、RL 快 20%，预训练等 loss 约有 2% 计算效率代价。 | 大模型落地的混合配方样本。全 NVFP4 试验掉点过多；在 GB300 上实得 8% 预训练提速，远低于其 3× 的 FP4/FP8 峰值比。 |

训练来源：[MLCommons v6.1 原始提交](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7)、[DS-V3 Rubin 精度配置](https://github.com/mlcommons/training_results_v6.1/blob/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA/benchmarks/deepseekv3_671b/implementations/hecate_ngpu1024_ngc26.09_nemo_cudnnv9.26.1/config_common_mxfp8.sh)、[Qwen actor 精度配置](https://github.com/mlcommons/training_results_v6.1/blob/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA/benchmarks/qwen35_397b_grpo/implementations/hecate_ngpu1024_nemo_rl_vllm/conf/te_routed_mxfp8_fwd_bwd.yaml)、[NVIDIA v6.1 报告](https://developer.nvidia.com/blog/nvidia-vera-rubin-nvl72-achieves-up-to-2x-blackwell-ultra-performance-in-mlperf-training-v6-1/)、[12B 论文](https://arxiv.org/abs/2509.25149)、[8B 实验](https://developer.nvidia.com/blog/using-nvfp4-low-precision-model-training-for-higher-throughput-without-losing-accuracy/)、[Inkling 数值配方](https://thinkingmachines.ai/blog/end-to-end-4-bit-training/)。

工程里的 NVFP4 训练通常只把部分 GEMM、激活或通信降到 4 位，主权重、累加器和优化器状态仍留高精度。小块缩放、Hadamard 变换、权重 2D scaling、梯度 stochastic rounding 以及高精度保底各自都吃算力。评估训练方案时，我会以相同评测精度下达到目标质量的 GPU 小时数为准，把同 token 数的吞吐放在次位。

上一篇 [MLPerf 千卡拆解](https://ai-v5.github.io/LLMNews/2026/11/17/mlperf-61-deepseek-mfu-qwen-rl/)按 FP8 峰值归一，算出名义 MFU 为 Rubin 约 17.8%、GB300 约 31.7%。账其实很清楚：Rubin 的有用吞吐领先约 1.96×，只是 FP8 峰值跳了 3.50×，加上混合算子和通信仍占大头，归一化数字自然往下走。

## 五、FP4 推理消融：同 Rubin、同预算对比 FP8 与 FP4 MLA

[NVIDIA 的 NVFP4-MLA 论文 v1](https://arxiv.org/html/2611.18972v1) 给出了比跨代榜单更干净的对照：同一张 Rubin、同一套 TensorRT-LLM 运行时，比较既定 FP8 MLA 与残差补偿版 NVFP4 MLA。它的做法比压缩 KV 再反量化回 FP8 彻底得多——NoPE latent 用 16×16 分块，让 QK 和 PV 共用低精数据和尺度；RoPE 离群通道挂一份 NVFP4 残差；Q 和 softmax score 在线量化，两次 BMM 直接走原生 FP4。

| 指标 | DeepSeek-R1 | Kimi-K3 |
|:--|--:|--:|
| 九项任务均分：BF16 MLA → 直接 NVFP4 MLA → 补偿版 | 59.80 → 54.09 → 59.82 | 80.27 → 63.79 → 80.28 |
| 存储的 MLA KV：相对 FP8 MLA 压缩比 | 1.60× | 1.52× |
| 单卡 attention kernel：相对 FP8 MLA 最高加速 | 2.82× | 2.71× |
| AgentX 等 KV 容量，代表并发下 p90 TTFT | 48 sessions：108 → 30.9 s | 128 sessions：11.0 → 5.24 s |

这组作者实验挑明了三件事：

1. 朴素 FP4 掉点很狠。直接上 NVFP4 让 Kimi-K3 九项均分跌了约 16.5 个百分点。加残差补偿后均分拉平，落地前仍要逐项验收长上下文和工具成功率。另外，Kimi-K3 有两层 MLA 留在 FP8；1.52× 只算了 MLA KV，另 69 层 KDA recurrent state 不在其中。这里的模型是 Kimi-K3，与 Kimi K3.1 Pro 不同。
2. 算子峰值随场景浮动。同一张 Rubin 上，attention kernel 加速幅度随 KV 长度、batch、split-KV 和 MTP 变化。带宽、tile 和数据通路跟位宽一起动，所以 2.82× 的单点加速和 2× 稠密峰值比并不打架。论文中 DeepSeek-R1 的 MTP=3 把 FP8 MLA 算术强度从 484 拉到 1934 FLOP/B，跨过按 17.5 PFLOPS / 19.2 TB/s 算出的 911 FLOP/B 拐点——只省 KV 显存、仍跑 FP8 MMA 的路线在这里明显不够看。
3. TTFT 暴降的主因是少做了重复 prefill。等 KV 容量下 FP4 存得下更多历史，DeepSeek-R1 代表点的前缀命中率从 77.0% 涨到 87.1%。缓存吃紧时收益最明显；缓存本来就塞得下的负载，这部分红利会大幅收窄。

权重降精也建议按这个思路验。在 [NVIDIA Model Optimizer 的 Qwen3.6-35B-A3B 实验](https://nvidia.github.io/Model-Optimizer/announcements/20260916-qwen36-w4a4-qad.html)里，走反量化的 W4A16 在 12 个 shape 中有 10 个慢于 BF16；原生 FP4 的 W4A4 有 9 个更快，最高 1.30×。同一个案例里，MMMU-Pro 得分为 BF16 74.6、PTQ 73.4、500 步 QAD 73.9；而 QAD 后 SciCode 平均输出长度涨了约 91%，分数却纹丝不动。这个案例测的是通用量化链路（不在 Rubin 硬件对比范围），却踩中了部署最容易犯的错：权重变小、kernel 变快、完成同任务更省钱，这是三道独立的关。

## 六、整机：72 卡对 72 卡能看清什么

下表取自 MLPerf Inference v6.1 Closed 中 NVIDIA 的 72 卡提交（Rubin 栏为 Preview），数值从 [GB300 原始日志](https://github.com/mlcommons/inference_results_v6.1/tree/main/closed/NVIDIA/results/GB300-NVL72_GB300-288GB_aarch64x72_TRT)与 [Rubin 原始日志](https://github.com/mlcommons/inference_results_v6.1/tree/main/closed/NVIDIA/results/VR200-NVL72_GR200-288GB_aarch64x72_TRT_preview)四舍五入。

| 场景 | 单位 | GB300 NVL72 | Vera Rubin NVL72 | 倍率 |
|:--|:--|--:|--:|--:|
| DeepSeek-R1 Offline | 输出 tok/s | 679,740 | 1,183,327 | 1.74× |
| DeepSeek-R1 Server | 输出 tok/s | 596,944 | 1,175,890 | 1.97× |
| DeepSeek-R1 Interactive | 输出 tok/s | 253,506 | 652,750 | 2.57× |
| Qwen3-VL-235B Offline | samples/s | 1,305.0 | 2,392.7 | 1.83× |
| Qwen3-VL-235B Server | queries/s | 1,210.5 | 2,323.3 | 1.92× |
| Qwen3-VL-235B Interactive | queries/s | 349.3 | 1,306.6 | 3.74× |

两代 R1 都申报了 FP4 权重。[Rubin R1 配置说明](https://github.com/mlcommons/inference_results_v6.1/blob/main/closed/NVIDIA/src/configs/VR200-NVL72_VR200-288GB_aarch64x72_TRT/deepseek-r1/README.md)指向 NVFP4 checkpoint、P/D 分离和关闭 prefix reuse，省略了完整的服务端 engine 与 scheduler 配置，逐 kernel 和 KV 精度留待更细日志核对。两代 Qwen 都指向文件名包含 NVFP4 与 FP8-KV 的 checkpoint，而粗粒度 measurements 字段写的是 BF16。整张表刻画的是低精推理整机系统的代际跃升。

至于宣传里常见的 58× 或 10×，放到日常负载前得先拆条件。vLLM 的 [AgentX 58×](https://vllm.ai/blog/2026-11-12-deepseek-v41-flash-vera-rubin) 取的是指定交互速度处的系统点，吞吐把缓存输入、未缓存输入和输出混在一起算。更透明的 [MLPerf Endpoints 对比](https://developer.nvidia.com/blog/nvidia-vera-rubin-nvl72-leads-agentic-inference-performance-on-mlperf-endpoints-v1-0/)里，Kimi K3 在最低 50 tok/s/user 门槛下拿到约 11.1× TPS/预配置 kW，对应并发是 1024 对 48、卡数是 32 对 48。一旦把并发锁死在 1024，交互速率变成约 50.4 对 16.8 tok/s/user，TPS/预配置 kW 收窄到约 1.77×。注：Rubin 的 Endpoints 点为 provisional，GB300 对照为 verified；预配置 kW 是配额功率，实际耗电以电表读数为准。比资源成本前，先对齐质量、SLO、上下文和计数单位。

## 七、竞争力判断与验收清单

**对标 GB300：** Rubin 的本钱远不止更大的 4-bit 数字。训练侧最扎实的公开收益由 MXFP8 整条路径兑现；推理侧则是 FP4 加上更快的 HBM、互联、布局、稀疏、融合和 KV 容量一起抬升可用吞吐。最容易踩的三个坑：把 35 PFLOPS 当成整图实跑算力，把 50 PFLOPS 当成通用稠密吞吐，或者以为 FP4 精度达标就能直接照搬同一套吞吐倍率。

**对标同代 AMD：** [MI455X 官方规格](https://www.amd.com/en/products/accelerators/instinct/mi400/mi455x.html)列出稠密 MXFP4 40.3 PFLOPS、MXFP8 20.1 PFLOPS、432 GB HBM4 和 23.3 TB/s；对比峰值要把稠密对稠密，Rubin 的 50 PFLOPS 稀疏 NVFP4 得单列。AMD 自测 DeepSeek-R1 Offline 为 21,333 output tok/s/GPU，比本文 72 卡 Rubin 提交折算的 16,435 tok/s/GPU 高约 30%。[AMD 原始披露及脚注](https://newsroom.amd.com/news/amd-advances-instinct-mi400-series-ai-scientific-computing/)写明这是厂商按 MLPerf Offline 配置跑的内部测试，用来对照 NVIDIA 已发布条目。这至少提醒我们：单靠峰值或一张榜单挑不出通吃所有低精场景的赢家；Rubin 目前更过硬的优势，是在多套可追溯的软件栈和真实负载上把性能交付了出来。

选型验收建议从快到慢分三层推进，前一层过关再往下一层投卡时：

- **硬件 / 算子：** 固定 dense、grouped 和低 M decode 三组 shape，记录 W/A/scale/accumulator/output、稀疏度、实测频率、功率上限以及单 die 与跨 die 内存布局；量化、重排、GEMM 和 EP 通信分开计时。有用 FLOPs 和实际执行 FLOPs 拆开报，填充和重计算剔出有用吞吐。
- **训练：** 同一 Rubin 软件版本跑三组基线：BF16、MXFP8、NVFP4 前向＋MXFP8 反向。先逐层查 loss、梯度和路由尾部，再做多 seed 等质量对比。记录 tokens/s、达到目标 loss/能力的 GPU·h、低精覆盖率、通信字节和失败重跑；RL 分开记 rollout、actor 和评测墙钟。
- **推理：** 固定模型版本、数据集、并发、上下文、P/D 配比和功率模式，至少拆三组：FP8 基线、仅 W4、W4A4 / 原生 FP4 attention。主指标看输出 tok/s、p90 TTFT、p99 TPOT、前缀命中和实测焦耳/成功任务，缓存输入 TPS 单列。质量跌破门槛的点直接踢出 Pareto 曲线。

我的分级结论：FP8 训练已经是靠谱的强基线；FP4 推理在命中原生 kernel 且做好精度校准的模型上，竞争力证据充足；FP4 大规模训练值得小步试点，交付承诺里暂不把 35 PFLOPS 折算进去。下一份真正值得等的公开数据，是 Rubin 上同一个 MoE、同一套训练 recipe、只切精度，同时晒出等质量耗时和回退算子比例。
