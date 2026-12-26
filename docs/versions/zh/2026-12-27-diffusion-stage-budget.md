---
title: "VAE 耗时降了四成，为什么图像请求只缩短了 5%？"
date: "2026-12-27T05:30:00+08:00"
summary: "两项 H200 扩散推理补丁，一项针对 VAE，另一项加速提示扩写；用代码、分块工作区和阶段时间预算解释端到端收益。"
section: "explainer"
label: "扩散推理系统"
tags: ["SGLang","H200","扩散推理","VAE","CUDA Graph"]
demo: false
sources: [{"title":"Hopper VAE fast paths #61591","url":"https://github.com/sgl-project/sglang/pull/61591"},{"title":"Hopper VAE merged code","url":"https://github.com/sgl-project/sglang/commit/e24bf01898913ff98c18e0944c163546d7d260ff"},{"title":"ERNIE-Image prompt enhancement #61628","url":"https://github.com/sgl-project/sglang/pull/61628"},{"title":"Prompt enhancement merged code","url":"https://github.com/sgl-project/sglang/commit/0e2c1d078baa06188c7609ffd5347d61cd7d6eb7"},{"title":"MiniMax-H3-Image Ascend proposal #12650","url":"https://github.com/vllm-project/vllm-omni/pull/12650"}]
layout: "post"
lang: "zh-CN"
version_of: "/2026/12/27/diffusion-stage-budget/"
permalink: "/2026/12/27/diffusion-stage-budget/v1/"
alternate: "/en/2026/12/27/diffusion-stage-budget/v1/"
---

两项刚合入 SGLang 的优化说明，图像生成服务的优化空间取决于每个阶段在整条请求链路中所占的时间，而不仅取决于算子速度。单张 H200 上，FLUX.2-klein-4B 的 VAE 耗时缩短了 44.10%，HTTP 端到端却只缩短 5.329%。在相同硬件上，ERNIE-Image 的提示扩写阶段缩短约 5 秒，整条离线生成请求也几乎同幅缩短。以下数据均来自贡献者公开测量；代码与算术经核对，但没有重新启动 GPU 复跑。

## 一、先把图像生成的三个主要计算阶段拆开

在这类扩散系统中，输入提示词可以先由一个自回归语言模型扩写，再交给文本编码器；扩散主干在潜变量空间迭代去噪，随后 VAE 把潜变量还原成像素。VAE 解码和大语言模型逐 token Decode 是两种不同的计算工作：前者往往包含高空间分辨率卷积、注意力和上采样，后者则逐 token 访问 KV 状态。下面两条合入分别针对去噪之前和之后的计算，不能把它们的结果累加在同一个模型上。

![从提示扩写到像素输出的计算和计时边界]({{ '/assets/diffusion-stage-budget.svg' | relative_url }})

[SGLang #61591](https://github.com/sgl-project/sglang/pull/61591) 于北京时间 12 月 26 日 05:40 合入，[SGLang #61628](https://github.com/sgl-project/sglang/pull/61628) 于同日 11:43 合入。它们均已进入主分支，本文只据该版本的公开代码和贡献者记录讨论，不预设已经进入特定发行包。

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

## 二、VAE 的宽头注意力如何减少中间工作

FLUX.2 的 VAE 中间块采用 512 维单头注意力。原来 SM90 的宽头注意力和卷积 bias 向量化路径被限制在 SM100+，所以 Hopper 转向另一条 PyTorch SDPA 路径。[合入代码](https://github.com/sgl-project/sglang/commit/e24bf01898913ff98c18e0944c163546d7d260ff) 把两种优化入口放宽到 SM90+。对符合条件的 BF16 连续 Q、K、V，按 Q 和 K 双维度切块，分别用矩阵乘生成 FP32 logits、BF16 的未归一化概率和 FP32 的 P×V 累积。卷积 bias 则走向量化或与后接归一化、激活融合路径，减少张量回写和小算子开销。

![宽头注意力分块后如何更新每一行的累积值]({{ '/assets/diffusion-tiled-attention.svg' | relative_url }})

对于长度 S 的注意力矩阵，算法仍扫描全部 Q、K 配对。每个 Q 块遍历所有 K 块，每个块更新行最大值 m、指数和 l 与输出分子 o；上一块的 l 和 o 乘上 exp(m_old−m_new) 后再加入本块的和，最后输出 o/l。这个 online softmax 不需要完整物化 S×S 大矩阵；实际内核把概率转换成 BF16 后执行 P×V，因此数学上的同一种 softmax 公式不保证浮点逐位相等。

新代码在 Hopper SM90 上、S≥16384 时，把默认 4096×4096 的 Q/K tile 增至 8192×8192；其他情形保留较小 tile，并在工作区分配失败后尝试较小块，仍失败就退回常规实现。S=65536 时，逻辑块对数由 16×16=256 降至 8×8=64。每块有更大的 GEMM，减少 softmax、更新和调度开销，但总配对数和主要算术量不变。贡献者独立算子实验中，S=65536 的宽头注意力从 70.78 ms 到 22.33 ms（3.17×），这不是请求端到端的加速。

工程代价也能直接算：FP32 logits 与 BF16 概率每元素合计 6 字节，4096²×6=96 MiB，8192²×6=384 MiB，尚未算输出、FP32 累积及其他工作区。因此更大的 tile 不能简单叫作整个驻留 L2，也不能把服务显存峰值增量全部归因于这两个矩阵。

## 三、用整条请求的时间预算复算收益

第一条 PR 的 FLUX 实验使用单张 H200、4 次去噪、CFG=1.0、可中断 CUDA Graph 开启，HTTP 性能计时关闭 profiler。A/A 检查后做新进程 ABBA，两个提示词共 12 对配对记录。2048×2048 基线 HTTP 中位数中，VAE 同步计时约占 166.55/1393.82=11.95%。如果其余支出不变，Amdahl 时间缩减估算为 11.95%×44.10%=5.27%，预测 1320.37 ms，接近实测 1319.54 ms。同步 stage 计时和 HTTP 测量彼此独立，这只是近似解释，并非逐请求时间精确分解。

这也给出另一条上限：假设整个 VAE 消失，其余路径完全不变，原请求最多减少约 11.95% 时间。PR 同时报出文本编码 8.60→8.80 ms、去噪 1195.65→1195.75 ms，说明该次实验的主瓶颈仍在去噪。两个尺寸各自 A/A 噪声为 0.153% 和 0.368%，均有 12/12 配对获胜，但没有高并发排队、P95/P99 或生产吞吐测量。相同提示下每一组自身重复生成 PNG 字节一致，两组之间 PSNR 为 44.91–49.51 dB、SSIM 为 0.999802–0.999930；仅两提示的视觉一致性证据并非广泛质量评估。要求精确模式的流程仍可 bypass；作者报告 47 项 H200 单元测试通过。

## 四、另一个真正昂贵的阶段是提示扩写

ERNIE-Image 的默认提示扩写使用 BF16、3.4B 的 Ministral3，自回归生成用于去噪的更详尽文本。原来在每个 token 上执行动态图和动态 KV；贡献者的 [第二项补丁](https://github.com/sgl-project/sglang/commit/0e2c1d078baa06188c7609ffd5347d61cd7d6eb7) 将 QKV 与 gate/up 的权重组装后以切片共享，构建静态 KV 缓冲和单 token CUDA Graph，用 FA3 访问 KV，CPU 每 8 token 检查 EOS 并裁到首个 EOS。只在满足无量化、单 GPU、BF16 等约束的 Hopper 路径启用，其他情况仍回原生成流程。

容量估算也容易复核：假定预算上限 4096 token，26 层、8 个 KV 头、维度 128、K 和 V 两份、每元素 2 字节，纯静态 KV 上限为 4096×26×8×128×2×2=416 MiB。实际按预算分配；贡献者报告峰值显存增加 386 MB，与上述理论上限属于不同统计。

第二项测试采用 1024×1024、50 次去噪、CFG=5.0、两组均启用提示扩写，四个固定提示、四个独立进程，共 16 次计时请求，采用离线生成器而非 HTTP 服务。平均总时间减少 5013.8 ms，提示扩写减少约 4990.0 ms，几乎覆盖全部收益。随机采样的文本长度在不同组之间不同，基线进程之间波动明显；作者另测固定设置贪心扩写，351 token 从 5575.7 ms 缩至 1082.1 ms（5.15×）。日志显示后段贪心输出仍发生差异，16 步 logit 余弦相似度大于 0.9995；因此加速并未建立图像语义等价，更没有与第一条 FLUX 结果作同条件对照。

## 五、昇腾上也有类似的局部与整机差异

另一条公开的 [vLLM-Omni #12650](https://github.com/vllm-project/vllm-omni/pull/12650) 截至检索时仍未合入，默认关闭。其 MiniMax-H3-Image 方案在 2 张 Ascend 910C 64GB 上，对 4096×4096、441 个空间 tile、24 层 2D-ViT VAE 做 QKV-Norm-RoPE、残差与 RMSNorm、SwiGLU 融合。作者给出单图微基准 664.3→411.7 ms；另一个跨版本实验并发 5、15 图总耗时 248.337→247.258 s，仅约 0.43% 缩短，且峰值 HBM 维持 53.0 GiB。跨版本对照不能隔离本次补丁的贡献，公开的两图 PSNR 54.07/55.00 dB、SSIM 0.998903/0.998756 也有原始图像与真实设备测试覆盖尚待完善的审查意见。此例只用来说明必须在同版本打开或关闭同一个优化复测端到端，不能据此给 H200 与 910C 排名。

## 六、部署验收应怎样从算子走到合格图片

服务商应该将 prompt 增强、文本编码、每步去噪、VAE、图片编码、排队及网络时间分开记账，形成统一端到端 trace。优先去掉占时间最多且可控的计算；不要简单相加两个不同模型的收益。下一轮测试应固定 prompt、seed、扩写文本和去噪步数，分别扫分辨率、并发、可用 HBM 和是否启用提示增强；同时记录回退比例、P95/P99、合格图片/秒/卡、失败率和峰值 HBM。要分别报告像素一致性、语义与提示遵从质量，保留可复查的原图。

本文的 Amdahl 复算只覆盖贡献者的单卡实验，不能直接用于集群 SLA 与成本预测；memory-bound 或计算-bound 的判断应通过实际算力利用率、HBM 流量和 kernel 时间联合验证。最有价值的指标是同质量、同延迟目标下，每张卡真正交付多少图片，而不是局部算子的峰值加速。

资料核对截止：北京时间 2026-12-27 05:38。
