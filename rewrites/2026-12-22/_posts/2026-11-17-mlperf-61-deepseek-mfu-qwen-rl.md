---
title: "拆解 MLPerf v6.1 千卡成绩：DeepSeek-V3 有效算力与 Qwen3.5 RL 瓶颈"
date: 2026-11-17T14:11:44+08:00
summary: "基于 MLPerf v6.1 原始日志复算 GB200、GB300 与 Rubin 的 DeepSeek-V3 模型 FLOPs，并拆解 Qwen3.5-397B GRPO 的达标时间、有效 token、卡时与等待开销。"
last_modified_at: "2026-12-22"
section: explainer
label: "性能分析"
tags: [MLPerf, DeepSeek, Qwen, MoE, 强化学习, 性能建模]
demo: false
sources:
  - title: "MLPerf Training v6.1 官方结果"
    url: "https://results.mlcommons.org/training"
  - title: "MLCommons v6.1 原始提交（固定版本）"
    url: "https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA"
  - title: "MLCommons DeepSeek-V3 参考实现与训练口径"
    url: "https://github.com/mlcommons/training/blob/e309244f7f81ecb00da434cae98355a73fc50ff0/llm_moe_pretraining/nemo/README.md"
  - title: "MLCommons Qwen3.5-397B GRPO 参考实现与计时规则"
    url: "https://github.com/mlcommons/training/blob/e309244f7f81ecb00da434cae98355a73fc50ff0/llm_post_training/README.md"
---

千卡规模下，Rubin 跑 DeepSeek-V3 的吞吐是 GB300 的 **1.96×**，但按各自 dense FP8 名义峰值算，模型算力利用率（MFU）只有 **17.8%**，低于 GB300 的 **31.7%**。换成 Qwen3.5 GRPO，同后端（vLLM）下 Rubin 的达标加速更是压到 **1.26×**；千卡虽然更快收工，却烧掉了 256 卡约 **3 倍的 GPU 卡时**。两项基准的底层形态完全不同：前者每步计算量基本固定，后者还要等 Agent 交互、有效轨迹、异步队列和权重同步。

下文分析 MLPerf Training v6.1 Closed 组中 NVIDIA 的提交。卡数均按作业实际分配的 GPU 计（16 个 NVL72 机柜共 1,152 张卡，这里跑的是 1,024 卡）。数字分三类标注：官方达标成绩、日志派生量、模型估算。

## 1. DeepSeek-V3：先算每步有效工作，再谈 MFU

这项 **671B MoE** 基准用 C4 数据从指定 checkpoint 续训到验证 loss ≤ 3.60，与原论文 14.8T tokens 的从零预训练是两套任务。三份千卡提交统一用 4,096 序列长度、全局 batch 15,360，每步处理 **62,914,560 个序列 token 位置**。九份日志都在第 47 或 48 步达标，合计约 **2.96–3.02B** 个 token 位置。下表吞吐用各日志 `tracked_stats.train_step_time` 汇总计算（总 token ÷ 总 step 时间），与排行榜分钟数分开核算。

| 1,024 GPU，NVIDIA 提交 | 官方达标分钟 | 平均 step | 全集群 token/s | 每卡 token/s | 模型计算 PFLOP/s/卡（估） | dense FP8 归一化 MFU（估） |
|---|---:|---:|---:|---:|---:|---:|
| GB200，[6.1-0045](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA/results/tyche-hsg_ngpu1024_ngc26.09_nemo_cudnnv9.27.0/deepseekv3_671b) | 12.360 | 15.57 s | 4.04M | 3,947 | 1.029 | **20.6%** |
| GB300，[6.1-0030](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA/results/theia-jhb_ngpu1024_ngc26.09_nemo_cudnnv9.26.1/deepseekv3_671b) | 8.033 | 10.11 s | 6.22M | 6,078 | 1.584 | **31.7%** |
| VR200 / Rubin，[6.1-0116](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA/results/hecate_ngpu1024_ngc26.09_nemo_cudnnv9.26.1/deepseekv3_671b) | 4.142 | 5.16 s | 12.20M | 11,918 | 3.106 | **17.8%** |

若改用完整的原始 `run_start → run_stop` 窗口和中位日志的实际样本数，三项 MFU 分别是 **20.4% / 31.4% / 17.4%**。榜单成绩还统一乘了提交目录里约 1.0053 的 scaling factor，核算时和原始 step 时间分开看。按官方达标时间算，256→1,024 卡的扩展效率为 GB300 **97.7%**、Rubin **97.3%**（256 卡分别为 31.404、16.124 分钟）——这反映加卡的边际收益，与单卡 MFU 各算各的。

### 260.64 GFLOP/token 怎么算

直接套 `6 × 37B` 粗估会得出 **17.5% / 27.0% / 15.1%**。为了补齐 MLA 的序列长度项和提交中实际启用的一层 MTP，我按 [DeepSeek-V3 参考架构](https://arxiv.org/html/2412.19437v2) 与日志张量维度逐项复算。按 1 FMA = 2 FLOPs、反传取前向的 2 倍，分子只计模型核心运算（排除激活重算、padding 空算、优化器、通信、norm 和 softmax）：

- 隐宽 H=7168，61 层（3 层 dense、58 层 MoE），Top-8 路由加 1 个共享专家。Dense FFN 隐宽 18432，MoE 每专家 2048，两者每 token 的三矩阵有效权重都是 `3 × H × 18432`；MoE 层另加 256 路 router 投影。
- MLA 的 Q/KV 低秩为 1536/512，128 头，每头 QK 192、V 128，每层 Q/K/V/O 投影折合 **187.105M** 权重。词表 129,280，主模型每 token 触达线性等价权重约 **36.625B**，加上 1 层 MTP、融合投影与复用的输出头（**1.615B**），线性训练量约 **229.44 GFLOP/token**。
- 因果 Attention 按半个方阵算，QK+AV 训练项约 `3 × 4096 × 128 × (192+128) × 62` = **31.21 GFLOP/token**。两项合计 **260.64 GFLOP/token**，与公开日志打印的约 **3.1 PFLOP/s/卡**量级吻合（日志的 `MODEL_TFLOP` 同为软件 FLOPs 估算，与 Tensor Core 硬件计数器不同）。

公式为 `MFU_proxy = token/s/GPU × 260.64 GFLOP/token ÷ 单 GPU dense FP8 名义峰值`。分母取 **5 / 5 / 17.5 PFLOP/s**，来源分别为 [GB200 NVL72 规格](https://www.nvidia.com/en-us/data-center/gb200-nvl72/)、[Blackwell Ultra GPU datasheet（第 5 页）](https://dam-cdn.nvd.orangelogic.com/AssetLink/1k0p832eq8r5ca0u5383ie5o4tp3bst1.pdf)和 [Rubin 规格](https://www.nvidia.com/en-us/data-center/vera-rubin-nvl72/)。Blackwell 标注的 10 PF 是单卡 2:4 **sparse** FP8 峰值，MoE 路由给不出结构化稀疏加速；[DGX GB300 网页](https://www.nvidia.com/en-us/data-center/dgx-gb300/) 对 720 PF/rack 的标注方式不同，这里以 GPU datasheet 明确的 sparse/dense 脚注为准。如果改用 10 PF 做分母，GB300 的 MFU 会掉到 15.8%——因此报 MFU 时必须同时写清分母，并附上与分母无关的 PFLOP/s。

分母用的是名义 dense FP8 上限。三份提交的主路径虽是 MXFP8，累加、其他算子和通信仍会落到别的精度。Rubin 的 dense BF16 名义峰值是 4 PF，Blackwell 为 2.5 PF。做个敏感性测试：假设 20% 有效 FLOPs 走 BF16、80% 走 FP8，按 `Σ(F_precision / peak_precision)` 计算单卡理想串行耗时，三项比率分别来到 **24.7% / 38.0% / 29.7%**。这里的 20% 是用于敏感性分析的假定比例，实际精度路径也不必然严格串行。

### 系统变化能解释多少

从 GB200 到 GB300，dense FP8 名义峰值没变，有效吞吐却跳了 **1.54×**，说明容量、并行布局和实现本身就能撬动效率。三代均采用 PP4 / EP32 / CP1（vPP4）；GB200 开了 TP2 和选择性 MLP 重算，GB300 与 Rubin 则改用 TP1 且提交配置中未启用该重算。名义 HBM 为 GB200 约 186 GB / 8 TB/s、GB300 约 279 GB / 8 TB/s、Rubin 288 GB / 19.2 TB/s——更大的显存腾出了减 TP 和关重算的空间。与此同时，节点间网络和部分软件版本也换了：Tyche 用 CX7 InfiniBand，Theia 用 CX8 Ethernet，Hecate 用 CX8 InfiniBand，多因素叠加，现有日志拆不开各自的单项贡献。NVLink 方面，两代 Blackwell 名义值均为 1.8 TB/s/卡；Rubin 产品规格写 3.0 TB/s、发布博客写 3.6 TB/s，提交里未填实测链路速率。详情见 [三套系统描述](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA/systems)和 [三套 DS 配置](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA/benchmarks/deepseekv3_671b/implementations)。

Rubin 每卡模型 PFLOP/s 接近翻倍，但 FP8 峰值分母扩了 3.5×，名义 HBM 带宽只扩了 2.4×。粗算 `FP8 peak/HBM peak` 算子带宽平衡点，从 **625** 抬到了约 **911 FLOP/byte**。算力配比更激进的同时，EP dispatch/combine、流水线气泡、算子精度和 GPU 频率都会左右整步吞吐。当前配置里缺少跨柜流量、有效 A2A 带宽和峰值时钟计数器：同样挂着 EP32，通信耗时依然会分化，**17.8%** 之外那 **82.2%** 的差距也涵盖上述所有损耗，绝非纯 GPU 空转。

## 2. Qwen3.5 RL：先看达标时间，Decode tok/s 只排第二

Qwen3.5-397B-A17B 从预训练 checkpoint 起跑，用 GRPO 在 R2E-Gym 的 SWE 任务里跑多轮轨迹、调工具，按测试通过给奖励。评估集固定 held-out 251 题、每题采样 4 条，至少一条通过即算该题成功；达标线 **pass@4 ≥ 0.69** 对应至少 **174/251** 题通过（区别于训练均分 reward 或 4 条全过）。

榜单计时有个关键边界：它先找到首个通过离线验证的 checkpoint，再把停表时间**回填到该 checkpoint 最后一次权重更新**。写盘和离线验证都在计时窗外；准备与排队是否计入则取决于 `run_start`。上线到生产环境时，建议另记一套 submit-to-verified 全链路耗时。参考千卡三条中位日志：离线 `eval_start → eval_stop` 分别耗时 **227 / 251 / 145 秒**；GB300 中位原始日志从 `run_start` 到写出 pass@4 约 **26.33 分钟**，而榜单只计 **13.78 分钟**——多出的部分里还包含 checkpoint 保存和离线作业切换。

### 同后端、同提交方的达标时间与卡时

| GPU / 生成后端 | GB300 用时 / 分配 GPU·h | Rubin 用时 / 分配 GPU·h | Rubin 加速 |
|---|---:|---:|---:|
| 64 / vLLM（0035、0122） | 42.48 min / 45.31 | 32.18 min / 34.33 | 1.32× |
| 64 / TensorRT-LLM（0034、0121） | 36.99 min / 39.46 | 25.93 min / 27.65 | 1.43× |
| 256 / vLLM（0040、0131） | 20.11 min / 85.82 | 14.33 min / 61.15 | 1.40× |
| 512 / vLLM（0043） | 14.52 min / 123.89 | 无对照 | — |
| 1,024 / vLLM（0031、0118） | 13.78 min / 235.22 | 10.94 min / 186.77 | **1.26×** |
| 1,024 / TensorRT-LLM（0117） | 无对照 | **10.44 min / 178.26** | — |

分配 GPU·h = GPU 数 × 榜单小时数，只覆盖计时窗口（与实际计费、活跃时长和能耗各有差异）。千卡档 **10.44 对 13.78 分钟**是 Rubin TRT-LLM 对 GB300 vLLM 的跨方案加速（**1.32×**），同后端硬件增益仍是 **1.26×**。往千卡扩的边际收益衰减很猛：GB300 从 512 加到 1,024 卡只省了 **44 秒**，卡时却涨了 **90%**；Rubin 从 256 加到 1,024 卡省 **3.39 分钟**，卡时却飙到 **3.05×**。256→1,024 卡的达标扩展效率只有 GB300 **36.5%**、Rubin **32.7%**。这套数据最适合用来按时延预算挑卡数——若只要求 vLLM 在 15 分钟内达标，现有提交里 GB300 上 512 卡或 Rubin 上 256 卡就够了。

### 千卡日志：256 卡训练，768 卡生成

三项千卡配置均为 **32 prompts × 16 trajectories = 512/步**，分置 **256 actor + 768 rollout GPU**，全部在第 10 步达标。消耗的 5,120 是名义 trajectory slots（统计槽位总数，独立于题目去重、通过率或梯度权重）。下表取每项三份提交里榜单时间居中的日志；有效 token 累计第 1–10 步，阶段计时只取前 9 步以避开第 10 步保存 checkpoint，单位均为秒。

| 1,024 卡 | 原始中位日志 / pass@4 | 轨迹槽位/s（榜单窗口） | 有效 loss token/s（榜单窗口，约） | 前 9 步外层用时 | policy training | exposed generation | 权重同步 | Actor MFU（混精估算） | Decode MBU（实测 / 情景） |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GB300 vLLM | [result_1](https://github.com/mlcommons/training_results_v6.1/blob/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA/results/theia-jhb_ngpu1024_nemo_rl_vllm/qwen35_397b_grpo/result_1.txt) / .7570 | 6.19 | 34,001 | 451.0 | 295.7 | 109.8 | 31.6 | **7.0–8.9%** | 未公开；示例 **10.6%** |
| Rubin vLLM | [result_0](https://github.com/mlcommons/training_results_v6.1/blob/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA/results/hecate_ngpu1024_nemo_rl_vllm/qwen35_397b_grpo/result_0.txt) / .7410 | 7.80 | 43,502 | 378.8 | 237.2 | 104.3 | 24.9 | **4.8–6.3%** | 未公开；示例 **4.4%** |
| Rubin TRT-LLM | [result_1](https://github.com/mlcommons/training_results_v6.1/blob/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA/results/hecate_ngpu1024_nemo_rl_trtllm/qwen35_397b_grpo/result_1.txt) / .7570 | 8.17 | 44,868 | 401.6 | 234.4 | 89.7 | 70.3 | **4.9–6.4%** | 未公开；示例 **4.4%** |

三条日志累计 `global_valid_toks` 约 **28.12M / 28.56M / 28.12M**，折合全分配卡时 **33.2 / 42.5 / 43.8 loss tokens/s/GPU**。这个计数器合并了 token mask 与样本 mask，只覆盖参与 loss 归一化的有效 token（独立于全量前后向输入、生成总量与训练 FLOPs）。三项都在首个允许验证的 checkpoint（第 10 步）达标，表里的 pass@4 差异仅反映当次运行波动，用来排模型能力并不合适。

两个卡池重叠运行，`exposed generation` 是暴露在训练关键路径上的生成与数据等待（buffer starvation 已包含在内，部分阶段计时互相嵌套，因此各列之和会与外层耗时有出入）。同跑 vLLM，Rubin 把前 9 步 policy time 砍掉 **58.6 s（20%）**，exposed 等待却只少了 **5.4 s（5%）**，等待占比反倒从 **24.3% 升到 27.5%**——算得越快，没被掩盖的生成长尾就越刺眼。对比 Rubin 上的 TRT-LLM，它前 9 步等待更短、权重同步更久、9 步总耗时反而更长，但官方达标时间更快；首批轨迹差异、计时窗口和第 10 步耗时都影响了最终读数，排查时宜当诊断线索看。

生成池有一条能核实的容量数据：千卡 vLLM 日志中，代表性 worker 报告的可用 KV cache 预算分别是 GB300 **159.46 GiB**、Rubin **161.0 GiB**。这是静态分配预算，实际的 KV 水位、HBM 带宽、访存速度与并发能力还要另外测。

阅读日志还要避开两个字段陷阱。第一，提交版 [NeMo RL 吞吐实现](https://github.com/NVIDIA-NeMo/RL/blob/a6ec8a93df4062e5991e225166f60ea981d170e3/nemo_rl/algorithms/utils.py#L797-L909) 里，生成组的 `Tokens/sec` 用 `total_num_tokens` 当分子，分母却掺进了异步下的 policy、logprobs 与 exposed 等待时间，而非纯 decode GPU 工作时长。第二，`Training Worker Idle Time Ratio` 在 exposed 等待超过 **0.1 秒**时代码直接**返回 0**，看见 0 千万别以为训练卡一直满载。

### 补算：Actor MFU 与 Decode MBU 分属两套卡池

**Actor MFU 只算前 9 步和 256 张训练卡。** [NeMo RL 固定版代码](https://github.com/NVIDIA-NeMo/RL/blob/a6ec8a93df4062e5991e225166f60ea981d170e3/nemo_rl/algorithms/grpo.py#L5754-L5790) 用展开后的 `input_lengths` 记录完整输入 token。把每步日志的 `Policy Training (Tokens/sec/gpu)` 乘 `policy_training_time × 256`，可还原三项各约 **135.86M / 137.20M / 136.83M** 个输入 token，折合 **1,795 / 2,260 / 2,280 token/s/训练卡**。这是包含对话上下文的前后向工作量代理（区别于 loss token、padding 后内核执行量和生成输出）。

按 [Qwen 固定 checkpoint 架构](https://huggingface.co/Qwen/Qwen3.5-397B-A17B/blob/8472618112abcbd45acbcdc58436aff4233c23f7/config.json) 建模：60 层 MoE（Top-10 加共享专家），其中 45 层 Gated DeltaNet、15 层全注意力，日志里 actor MTP=0。每输入 token 粗算 **98.8 + 0.00073728 × L_eff GFLOP**，路由专家线性项占约 **45.3 GFLOP**；常数项涵盖专家、共享 FFN、注意力与 GDN 投影、输出头及 GDN 递推近似，二次注意力项按因果半三角取 `L_eff = ΣL² / ΣL`。由于日志未给出逐序列长度，这里假定每条展开轨迹是一个注意力段，用约 **29.5–29.8K** 的均长到 **65,536** 上下文上限拉出长度敏感性区间，省略了细粒度的 padding、重算、优化器与冻结参数影响。

[提交的精度配方](https://github.com/mlcommons/training_results_v6.1/blob/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA/benchmarks/qwen35_397b_grpo/implementations/theia-jhb_ngpu1024_nemo_rl_vllm/conf/te_routed_mxfp8_fwd_bwd.yaml) 让路由专家矩阵走 MXFP8，其余按 BF16 名义峰值近似。表里的混精 MFU 用 `token/s/训练卡 × [F_MXFP8 / P_dense_FP8 + (F_total − F_MXFP8) / P_dense_BF16]` 计算，通信等耗时留在墙钟分母里。估出的有效算力三行分别为 **216–264 / 273–333 / 275–335 TFLOP/s/训练卡**；若改用 DeepSeek 表统一的 dense FP8 分母，则约 **4.3–5.3% / 1.6–1.9% / 1.6–1.9%**。两组值均为模型估算代理。

**Decode MBU 需要 DRAM 计数器，公开日志里没有。** 规范做法是在 decode-active 窗口算 `Σ(HBM 实际读字节 + 写字节) / Σ(每卡 HBM 峰值 × 同窗秒数)`，把 CUPTI/Nsight 的 DRAM 计数器与引擎 trace 对齐以拆开 prefill 和 decode。公开日志缺了这些字节计数，也缺逐 engine 的 decode batch size、迭代耗时和上下文长度。

下面给一个三行同负载的可复算敏感性场景：**TP8、每副本单次 decode 迭代推进 16 条活跃序列、旧上下文 8,192、迭代耗时 20 ms**。按 Top-10 跨序列均匀独立近似，每层预计读入不同专家 `512 × [1 − (1 − 10/512)^16] ≈ 139` 个；路由专家按 MXFP8（每 32 权重加约 1 字节 scale），其余投影、共享专家与输出头按 BF16，每专家 `3 × 4096 × 1024` 权重，合计约 **125.4 GB/迭代/副本**。15 层全注意力的 BF16 KV 逻辑读写为 `16 × (8192+1) × 15 × 2(K/V) × 2头 × 256 × 2字节` ≈ **4.0 GB**；45 层 GDN 按 FP32 状态各读写一次，`16 × 45 × 64 × 128² × 4字节 × 2` ≈ **6.0 GB**。总计 **135.5 GB**，除以 `8 × 20 ms` 得每卡 **0.85 TB/s** 负载等效带宽，分别是 8 与 19.2 TB/s 名义 HBM 峰值的 **10.6% / 4.4%**。该场景省去了 TP8 下的 KV 头复制、激活流量、缓存命中、路由倾斜与算子融合差异，只作基线参考；Rubin 两种后端在这里算出相同的 4.4%，实测值取决于各自引擎实现。

### 原始日志复算步骤

解析每行 `:::MLLOG` 后的 JSON。DeepSeek 取 `tracked_stats.value.train_step_time`，三条日志汇总 `条数 × 15360 × 4096 / Σ(step_time) / 1024`；原始达标窗口用 `run_stop.metadata.samples_count × 4096` 做分子。RL 先按三条 `(run_stop.time_ms - run_start.time_ms)/1000` 选出中位日志，用 `samples_count / global_batch_size` 定位达标步，按步累加 `tracked_stats.value.global_valid_toks`，并对前 9 步分别累加 `train_step_time`、`policy_training_time`、`exposed_generation_time` 和 `weight_sync_time`（剔除达标后的第 11 步）。

## 3. 下一轮基准怎么测，才能直接指导选卡和配并行

1. **DeepSeek 式预训练：先标定有效模型 PFLOP/s，再追瓶颈。** 固定序列长度、batch、精度、EP/TP/PP 布局和 GPU 频率，拆开对照 TP1/TP2 与 MLP 重算开关。每步采集 Tensor Core 活跃度、实际 HBM read/write bytes、MoE token 分布和 exposed A2A；NVLink 与 NIC 的 TX/RX 分开统计，对单向峰值做除法。用 Nsight/CUPTI、DCGM 和交换机端口时序对照满载微基准，把 GPU·h、有效模型 PFLOP/s、带宽和 MFU 四个数分开记。
2. **RL 训练：先量质量与成本，再切分卡池。** 指标锚定首个达标 checkpoint 的耗时、分配 GPU·h，以及生产环境的验证确认耗时。固定模型、任务集、每题采样数、seed、上下文与工具超时，再统计实际消费的轨迹数、正奖励有差异的 prompt group、保留的 loss-mask token、过长/失败/过期丢弃率与轨迹新鲜度——光把冗长输出吐得更快，往往拖慢训练。
3. **Decode 吞吐当诊断看，至少配两个分母。** 从推理引擎单独捞取真正交付的 assistant output tokens（去掉 prompt、工具输出和未接受的 speculative token），分别除以 rollout 池整段墙钟与卡级 decode-active 时长：前者包进工具等待、排队和空闲，后者贴近引擎本身。同时补上 TTFT、TPOT、未命中缓存的 prefill tokens、KV 占用/抢占、工具队列 p95/p99、测试沙箱 CPU/IO，以及每次 refit 的实际链路字节与停顿。现有公开日志缺了 768 卡计分窗口的纯 decode 吞吐、HBM%、NVLink%、Tensor Core 活跃度与焦耳/达标，而且明确标出当前 Qwen 配置不支持内置 FLOPs tracker——前文的 actor MFU 来自独立建模，测算时切忌拿 `loss token × 6×17B` 或千卡全作业墙钟顶替 actor 分母。
4. **第一轮实验先扫卡池比例和长尾。** 固定总节点数、质量协议和任务预算，用同一套 seed 扫描 actor:rollout 配比与环境 CPU 并发，画出 time-to-target 对 GPU·h 的 Pareto 前沿。trainer 常等 buffer，就拉同步 trace 分清卡在 decode 还是工具/沙箱；buffer 常满或触及年龄上限，我会先砍无效生成、压 refit 耗时或扩 actor 吞吐，再考虑加 rollout 卡。

**结论：** 这轮千卡实测最值得留底的数字只有两对。DeepSeek 上是 **GB300 1.58、Rubin 3.11 PFLOP/s/卡**的有效训练速率，用来校准 MoE 训练模型；Qwen3.5 RL 上是同 vLLM **13.78 → 10.94 分钟、235 → 187 GPU·h**，用来校准达标成本。Decode 吞吐、HBM 带宽和通信计数器负责解释原因，真正拍板选卡与配比靠的是这两组系统级结果。
