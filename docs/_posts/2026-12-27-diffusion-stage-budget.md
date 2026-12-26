---
title: "VAE 耗时降了四成，为什么图像请求只缩短了 5%？"
date: "2026-12-27T05:30:00+08:00"
summary: "两项 H200 扩散推理补丁，一项针对 VAE，另一项加速提示扩写；用代码、分块工作区和阶段时间预算解释端到端收益。"
section: "explainer"
label: "扩散推理系统"
tags: ["SGLang","H200","扩散推理","VAE","CUDA Graph"]
demo: false
sources: [{"title":"Hopper VAE fast paths #61591","url":"https://github.com/sgl-project/sglang/pull/61591"},{"title":"Hopper VAE merged code","url":"https://github.com/sgl-project/sglang/commit/e24bf01898913ff98c18e0944c163546d7d260ff"},{"title":"ERNIE-Image prompt enhancement #61628","url":"https://github.com/sgl-project/sglang/pull/61628"},{"title":"Prompt enhancement merged code","url":"https://github.com/sgl-project/sglang/commit/0e2c1d078baa06188c7609ffd5347d61cd7d6eb7"},{"title":"MiniMax-H3-Image Ascend proposal #12650","url":"https://github.com/vllm-project/vllm-omni/pull/12650"}]
editorial_version: "v2"
---

图像生成不能只盯最快的算子。SGLang 刚合入的两项补丁给出了鲜明对照：单张 H200 上，FLUX.2-klein-4B 的 VAE 耗时缩短了 44.10%，HTTP 端到端仅缩短 5.329%；ERNIE-Image 的提示扩写省掉约 5 秒，整个离线请求也少等了近乎同样长的时间。数据来自贡献者公开测量，本文检查过代码并复算数值，尚未启动 GPU 重跑。

## 一、去噪只是图片生成链路的一环

这类扩散服务可以让自回归语言模型扩写提示词，再交给文本编码器；扩散主干在潜变量空间反复去噪，最后由 VAE 恢复像素。VAE 解码偏重高空间分辨率卷积、注意力和上采样；语言模型逐 token Decode 则反复读写 KV 状态。两项补丁分别切入去噪之前和之后，拿不同模型的加速幅度相加毫无意义。

![从提示扩写到像素输出的计算和计时边界]({{ '/assets/diffusion-stage-budget.svg' | relative_url }})

[SGLang #61591](https://github.com/sgl-project/sglang/pull/61591) 北京时间 12 月 26 日 05:40 合入，[SGLang #61628](https://github.com/sgl-project/sglang/pull/61628) 同日 11:43 合入；下文依据主分支对应的公开代码和贡献者记录，具体发行包需另查。

| 单卡 H200；同模型、同分辨率 | 原实现 | 新实现 | 耗时变化 |
|---|---:|---:|---:|
| FLUX.2-klein-4B 2048×2048 HTTP 中位数 | 1393.82 ms | 1319.54 ms | −5.329% |
| 同分辨率 VAE 同步计时 | 166.55 ms | 93.10 ms | −44.10% |
| 同分辨率 NVML 峰值显存 | 26743 MiB | 28279 MiB | +1536 MiB |
| FLUX.2-klein-4B 1024×1024 HTTP 中位数 | 273.28 ms | 264.40 ms | −3.252% |
| 同分辨率 VAE 同步计时 | 31.05 ms | 21.95 ms | −29.31% |
| 同分辨率 NVML 峰值显存 | 17907 MiB | 18003 MiB | +96 MiB |
| ERNIE-Image 1024×1024 离线生成平均耗时 | 20318.1 ms | 15304.4 ms | −24.68% |
| 同配置 Prompt Enhancement 平均耗时 | 6526.1 ms | 1536.2 ms | −76.46% |
| ERNIE-Image 离线生成中位数 | 20042.1 ms | 15025.3 ms | −25.03% |

## 二、宽头注意力少调度，多算大块

FLUX.2 的 VAE 中间块用 512 维单头注意力。宽头注意力和卷积 bias 向量化入口原先限 SM100+，SM90 Hopper 只能使用另一条 PyTorch SDPA 路径；[合入代码](https://github.com/sgl-project/sglang/commit/e24bf01898913ff98c18e0944c163546d7d260ff) 将两条入口都放宽到 SM90+。符合条件的连续 BF16 Q、K、V 沿 Q、K 两维切块，矩阵乘分别使用 FP32 logits、BF16 未归一化概率和 FP32 P×V 累积；卷积 bias 向量化或与后续归一化、激活融合，省掉回写和小算子开销。

![宽头注意力分块后如何更新每一行的累积值]({{ '/assets/diffusion-tiled-attention.svg' | relative_url }})

长度 S 的注意力仍需扫描全部 Q、K 配对：每个 Q 块遍历所有 K 块，跟踪行最大值 m、指数和 l、输出分子 o。将旧 l 和 o 乘 exp(m_old−m_new)，加上本块的贡献，最后输出 o/l。Online softmax 避免完整物化 S×S；概率在 P×V 前转成 BF16，所以沿用同一数学公式仍可能产生不同浮点结果。

在 Hopper SM90、S≥16384 时，补丁把 4096×4096 的默认 Q/K tile 换成 8192×8192，其他情形仍用小块；分配工作区失败就试小块，再失败退回常规实现。S=65536 的逻辑块对从 16×16=256 降至 8×8=64，GEMM 更大，softmax 更新和调度次数更少，但主要算术量和配对总数照旧。作者隔离测试的宽头注意力在 S=65536 时由 70.78 ms 降至 22.33 ms（3.17×），仅限算子。

代价在工作区：FP32 logits 加 BF16 概率共 6 字节/元素，4096²×6=96 MiB，8192²×6=384 MiB，还没计输出、FP32 累积或其他空间。显然不能假设全部驻留 L2，服务峰值显存上涨也有别的可能来源。

## 三、时间占比才决定整机收益

FLUX 的实验用单张 H200、4 次去噪、CFG=1.0，打开可中断 CUDA Graph，测 HTTP 性能时关掉 profiler；A/A 检查之后，新进程依 ABBA 运行两个提示词，共 12 对配对记录。2048×2048 的 VAE 同步计时约占 HTTP 基线中位数的 166.55/1393.82=11.95%。其余支出若保持不变，Amdahl 估算耗时缩减 11.95%×44.10%=5.27%，即 1320.37 ms，和实测 1319.54 ms 很近；同步 stage 与 HTTP 独立测量，不能逐请求精确拆账。

哪怕 VAE 整段消失，其他路径照旧也只会令请求减少约 11.95% 的时间。文本编码 8.60→8.80 ms，去噪 1195.65→1195.75 ms，主要时间仍压在去噪。两个尺寸的 A/A 噪声分别为 0.153% 和 0.368%，配对均获胜（12/12），尚没有高并发排队、P95/P99 或生产吞吐数据。同一组重复生成的 PNG 自身字节一致，两组比较 PSNR 44.91–49.51 dB、SSIM 0.999802–0.999930，但仅覆盖两个提示；需要精确模式可 bypass，作者还报告 47 项 H200 单测通过。

## 四、提示扩写竟占了大段时间

ERNIE-Image 默认用 BF16、3.4B 的 Ministral3 自回归扩写提示，再交给去噪。原先逐 token 跑动态图、动态 KV；[第二项补丁](https://github.com/sgl-project/sglang/commit/0e2c1d078baa06188c7609ffd5347d61cd7d6eb7) 组装 QKV 与 gate/up 权重，以切片共享，静态 KV 配合单 token CUDA Graph 和 FA3。CPU 每 8 token 检查 EOS，输出裁到首个 EOS；符合无量化、单 GPU、BF16 等条件的 Hopper 路径才启用，其余回原生成流程。

按预算上限 4096 token、26 层、8 个 KV 头、维度 128、K/V 两份和每元素 2 字节算，静态 KV 上限为 4096×26×8×128×2×2=416 MiB。实际依预算分配，作者测得峰值增加 386 MB，与 KV 理论上限的统计不同。

两组测试均启用扩写，1024×1024、50 次去噪、CFG=5.0，四个固定提示、四个独立进程、16 次计时请求，仅测离线生成器（未测 HTTP）。总平均时间少 5013.8 ms，其中提示扩写贡献约 4990.0 ms。随机采样使组间文本长短不同，基线进程也明显波动；固定设置的另一次贪心扩写，351 token 从 5575.7 ms 降至 1082.1 ms（5.15×）。16 步 logit 余弦相似度大于 0.9995，但后段贪心输出发生差异，图像语义等价待验，也无从与第一条 FLUX 实验做同条件对照。

## 五、昇腾案例也要核对端到端

截至检索时，[vLLM-Omni #12650](https://github.com/vllm-project/vllm-omni/pull/12650) 的默认关闭方案仍未合入：在 2 张 Ascend 910C 64GB 上为 MiniMax-H3-Image 的 4096×4096、441 个空间 tile、24 层 2D-ViT VAE 融合 QKV-Norm-RoPE、残差和 RMSNorm、SwiGLU。单图微基准 664.3→411.7 ms；另一次跨版本实验并发 5、15 图总耗时 248.337→247.258 s，少约 0.43%，峰值 HBM 仍为 53.0 GiB。两图的 PSNR 54.07/55.00 dB、SSIM 0.998903/0.998756 来自作者记录，审查意见还要求补足原始图片和真实设备测试覆盖。跨版本不能隔离补丁自身贡献，需同版本切换复测；这项实验也不适合给 H200 与 910C 排名。

## 六、验收目标是每卡多交付合格图片

把 prompt 增强、文本编码、每步去噪、VAE、图片编码、排队和网络放进统一端到端 trace，优先消掉占时长且可控的计算，避免叠加不同模型的收益。测试固定 prompt、seed、扩写文本及去噪步数，分辨率、并发、可用 HBM 和提示增强开关分别扫；记录回退比例、P95/P99、合格图片/秒/卡、失败率及峰值 HBM。像素一致性、语义、提示遵从质量分开报告，原图留档。

这里的 Amdahl 复算限于贡献者的单卡实验，集群 SLA 和成本还需单独测；算力利用率、HBM 流量与 kernel 时间合看才能判断 memory-bound 或计算-bound。部署最终要的是同质量、同延迟目标下每卡交付的图片，算子峰值加速只是中间指标。

资料核对截止：北京时间 2026-12-27 05:38。
