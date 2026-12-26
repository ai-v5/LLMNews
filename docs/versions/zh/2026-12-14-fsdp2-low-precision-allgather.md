---
title: "FSDP2 权重传得少，为什么有时反而训得慢？"
date: 2026-12-14T04:40:00+08:00
summary: "VeOmni 的两组双 B200 实验，把通信字节、打包成本和训练步时拆开算。"
section: weekly
label: "训练系统"
tags: [FSDP2, FP8, VeOmni]
demo: false
sources:
  - title: "VeOmni #1590"
    url: "https://github.com/ByteDance-Seed/VeOmni/pull/1590"
  - title: "VeOmni #1591"
    url: "https://github.com/ByteDance-Seed/VeOmni/pull/1591"
  - title: "PyTorch FSDP2"
    url: "https://docs.pytorch.org/docs/stable/distributed.fsdp.fully_shard.html"
  - title: "OCP MX v1.0"
    url: "https://www.opencompute.org/documents/ocp-microscaling-formats-mx-v1-0-spec-final-pdf"
layout: post
lang: zh-CN
version_of: /2026/12/14/fsdp2-low-precision-allgather/
permalink: /2026/12/14/fsdp2-low-precision-allgather/v1/
alternate: /en/2026/12/14/fsdp2-low-precision-allgather/v1/
---

## 先说结论

**FSDP2 用 FP8 传权重，传得少不一定训得快；MXFP8 用同样多的字节，也能靠打包方式训得更快。** 字节 Seed 的 VeOmni 两个公开 PR 都保持矩阵计算精度不变，只比较权重怎么准备、怎么传。这比直接拿 BF16 训练对比 FP8 训练，更适合回答集群该怎么配带宽、框架该优化哪里。

两项都是截至北京时间 12 月 14 日 04:40 尚未合入的提案，数据为作者在双 B200 上测得。一个是 MLP 代理负载，一个是完整小模型加合成数据；都不是大集群实测。

## 一张图：权重从分片走到矩阵乘

![FSDP2 权重分片、打包、通信与计算的数据流]({{ '/assets/fsdp2-low-precision-allgather.svg' | relative_url }})

FSDP2 平时每张卡只保留参数分片。算到某一层，才用 AllGather 把各卡分片拼成临时完整权重；如果前向后立即重新切分，反向就要再收集一次。前向用权重做矩阵乘，反向算输入梯度 **dX** 也要用权重；算权重梯度 **dW** 则用输入和上游梯度。梯度的 ReduceScatter 是另一条路。这两个提案没有把 FP32 梯度归约或优化器状态改成 FP8。见 [PyTorch FSDP2 文档](https://docs.pytorch.org/docs/stable/distributed.fsdp.fully_shard.html)。

## 实验一：少传一半，步时却有两个方向

[VeOmni #1590](https://github.com/ByteDance-Seed/VeOmni/pull/1590) 比的是两种收集方式：先收 BF16 再给 FP8 GEMM 转换，或先在分片上转成 FP8 再收集。后者按投影做标量 MAX AllReduce，建立分片共同使用的缩放值，再传 E4M3 字节。前向和 dX 可以复用一种物理布局。这不是简单改 dtype：**缩放值在关键路径上先于打包，打包又先于发出 AllGather。**

| 每卡 token | BF16 收集 | FP8 收集 | 同工作量吞吐变化 |
|---:|---:|---:|---:|
| 512 | 29.84 ms | 39.75 ms | −24.94% |
| 4,096 | 46.07 ms | 40.03 ms | +15.09% |

测试是四个残差 SwiGLU 块，宽度 4096→11008→4096，无 Attention、数据加载和激活重算。两边均为原生张量级 FP8 GEMM、前向后重新切分、FP32 归约；双 B200、两次反序运行，以较慢 rank 的 14 个分块均值取中位数。每步每卡 8 次 AllGather 的输入合计 **1,032→516 MiB**，不含 MAX 或梯度通信，不能直接当链路字节。峰值已分配显存分别从 5.17→4.72 GiB、5.97→5.68 GiB。此前另一对 B200 上，短负载曾测到正收益，但没复现，原因未确认。两档数据不能定出通用交叉点，也不能把短负载退化全归给 MAX。

## 实验二：一字节都没省，旧打包还是可以更快

[VeOmni #1591](https://github.com/ByteDance-Seed/VeOmni/pull/1591) 是另一种精度方案。MXFP8 按 32 元素组保存共享缩放；前向和 dX 沿不同轴分组，不能只把量化好的值转置，就当作另一方向重新量化。这里发送两套：每个方向每权重 1 字节，再加每 32 个权重 1 字节的缩放。**理想排布下，两套合计 2 × (1 + 1/32) = 2.0625 B/权重**，反而比一份 BF16 的 2 B 多 3.125%；这只是选中张量的逻辑载荷，不含对齐，不能反推真实链路流量。规则参见 [OCP MX 格式](https://www.opencompute.org/documents/ocp-microscaling-formats-mx-v1-0-spec-final-pdf)。

融合方案每个 32×32 tile 只做一遍 BF16 舍入，分别算行列缩放，再把两套值和缩放直接写入收集布局。它减少重复准备和转置拷贝，不改变收集格式。

| 每卡 token | BF16 收集 | 原 MXFP8 打包 | 融合 MXFP8 打包 | 相对原 MXFP8 / 相对 BF16 |
|---:|---:|---:|---:|---:|
| 512 | 723.28 ms | 938.74 ms | 659.41 ms | +42.36% / +9.7% |
| 4,096 | 719.37 ms | 923.44 ms | 649.46 ms | +42.19% / +10.8% |

这是双 B200、完整 28 层 Qwen3-1.7B、随机初始化和合成 token。三组都用原生 MXFP8 计算。**42% 是修掉旧打包成本后相对旧路径的收益；约 10% 才是相对 BF16 收集基线的收益。** 作者核对 2,352 个分片打包的四个输出缓冲区逐字节一致；长负载常规跑法有注意力反向的非确定性，另跑三步确定性测试才得到完全匹配的损失。这不是长训收敛证明。

## 给系统设计的建议：先看谁在等，再决定买带宽还是改软件

同工作量的吞吐变化按旧步时 ÷ 新步时 − 1 算。短负载多花 9.91 ms、长负载少花 6.04 ms，是**整步差值**，不是某个算子的独立耗时。如果用公式做一阶判断，可把优势写成“省掉的未重叠收集时间 − 新增的未重叠准备时间”，再纳入显存压力、预取深度和慢 rank。已经藏在 GEMM 后面的通信字节，减半也不会直接给整步省时间。反过来，缩放或打包哪怕短，只要卡住了下一次收集，也能拖慢全组。

验收可以从以下三步开始：

1. **做对照。** 固定算子计算精度、分片组、重算、预取、输入形状和有效 token；测 BF16 收集、低精收集、低精融合打包。推远到跨机时，分别给机内和跨机 AllGather 记账，不能照搬双卡结果。
2. **量关键路径。** 每步记录准备、MAX、AllGather、布局转换、GEMM 和 ReduceScatter 的时间线与实际重叠；数清前/后向收集次数、对齐填充、实际链路流量和各 rank 尾部。单列峰值显存、有效 token/s、跑满后的 p95 步时。既测小 microbatch，也测长序列。
3. **独立验收训练。** 先验证缩放、权重、dX、dW、更新后的权重和恢复，再做长训损失与任务质量对照。不要把通信格式的测试结果扩展成某种芯片、集群规模或真实模型的性能承诺。

**部署判断：** 先把 BF16 收集当作对照项，不必把低精收集开成全局默认。更值得尝试的是按“投影布局 × 每卡 token × 分片范围”选择路径。两篇提案说明这三项值得测，但没有给出能直接照抄的阈值。
