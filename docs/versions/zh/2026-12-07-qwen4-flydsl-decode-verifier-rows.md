---
title: "Qwen4 在 MI350X 上：为什么并发 4 有加速，并发 16 就没了？"
date: 2026-12-07T05:30:00+08:00
summary: "vLLM 通过融合验证步骤降低小并发 Decode 延迟，验证行数超过上限就回退；这不是草稿接受变长。"
section: explainer
label: "推理系统"
tags: [Qwen4, vLLM, ROCm, MTP]
demo: false
sources:
  - title: "vLLM #71973：实现说明和作者实测"
    url: "https://github.com/vllm-project/vllm/pull/71973"
  - title: "vLLM #71659：Qwen4 模型接入主线"
    url: "https://github.com/vllm-project/vllm/pull/71659"
  - title: "vLLM #71967：草稿器量化配置修复"
    url: "https://github.com/vllm-project/vllm/pull/71967"
layout: post
lang: zh-CN
version_of: /2026/12/07/qwen4-flydsl-decode-verifier-rows/
permalink: /2026/12/07/qwen4-flydsl-decode-verifier-rows/v1/
alternate: /en/2026/12/07/qwen4-flydsl-decode-verifier-rows/v1/
---

## 先看这组有边界的加速

单张 MI350X 跑 Qwen4-35B-A3B，并发 1 时，打开 vLLM 的专用 Decode 路径，平均输出 token 间隔（TPOT）从约 **2.11 ms 降到 1.40 ms**，总输出速率从 **451 到 663 tok/s**。并发 4 仍有收益，并发 16 基本没有。这是 [12 月 6 日合入 vLLM main 的 #71973](https://github.com/vllm-project/vllm/pull/71973) 的作者对照，不是新正式版本承诺，也不是 AMD 卡之间的跑分。

这组数据最好读成：**把一轮验证做得更便宜，在小并发、少行数时能提速；它没有把 MTP 的接受长度变长。** 性能压测强制各组以同一合成接受长度运行，恰好把这两件事分开。资料核对截至北京时间 12 月 7 日 05:30。

## 专用路径到底融合了什么

通用执行路径会为模型层里各个阶段分别启动计算。Qwen4 的模型实现包含门控递推层（GDN）、稀疏注意力（QSA）、PLE、残差混合和 MoE。Decode 一轮只有几行输入时，许多小算子的启动、同步和中间数据读写很难被计算摊薄。设备上常驻的 kernel 把连续阶段放进少量较长的启动里，不是把整个模型变成一次 GPU 调用。

![两种 Qwen4 专用 Decode 路径的计算分工和回退条件]({{ '/assets/qwen4-flydsl-path.svg' | relative_url }})

- **分段模式，最多 16 行：** 12 次常驻 FlyDSL 启动覆盖连续 GDN 层以及相邻 QSA 层中不直接访问 KV 的算子。QSA attention、PLE 等仍由同一张完整执行图中的其他算子处理，不能把 12 当成整轮实际 kernel 总数。
- **全量模式，最多 20 行：** 主干分成 11 次常驻启动，覆盖 QSA attention、PLE 与最终混合。需要支持的 BF16/FP8 QSA cache、融合 QSA 准备路径，配置的最大长度不超过 294,912；这不是压测跑到了这个长度。MTP 草稿器另有捕获路径，不纳入主干的 11 次计数。
- **精度与代价：** 实测以 BF16 checkpoint 加载，路由专家在线量化为 MXFP4；共享专家和投影仍用 BF16，作者报告有约 2.5 GB 打包副本。这里的 MXFP4 是路由专家的权重格式，不能据此给整个模型或累加器标为 FP4。

该专用入口是 opt-in，目标是 gfx950 上单卡 TP1。Prefill、混合步、超过行数上限和 PIECEWISE 图走通用执行；开启标志却使用不支持的部署，如张量/流水/数据并行大于 1 或启用 EP，则不是静默回退，配置会在启动时被拒绝。全量与分段条件见 [PR 修改说明和配置](https://github.com/vllm-project/vllm/pull/71973)。

## 别把并发和验证行数混成一个指标

在这组 MTP-3 压测里，一条活跃序列的目标轮次可占 **1 个基础位置 + 3 个草稿位置**。并发 4 的整齐批形状是 16 行，仍可进入专用路径；并发 16 可达 64 行，超过全量模式 20 行，就回到常规路径。实际服务有请求进出、分段 Prefill 和不齐的输入；并发数不是验证行数的可靠替代量。

| 并发 | 主线 TPOT / 输出吞吐 | 加 #71973 并启用专用路径 | 再加草稿器配置修复 |
| ---: | ---: | ---: | ---: |
| 1 | 2.11 ms / 451 tok/s | 约 1.40 ms / 663 tok/s | 约 1.32 ms / 703 tok/s |
| 4 | 约 2.58 ms / 1,425 tok/s | 约 1.92 ms / 1,890 tok/s | 约 1.84 ms / 1,951 tok/s |
| 16 | 3.56 ms / 4,145 tok/s | 约 3.54 ms / 4,169 tok/s | 约 3.54 ms / 4,161 tok/s |

同节点四组各用一张完整 MI350X、相同镜像，随机 1,024 输入/1,024 输出，忽略 EOS，预热后跑三轮，输出列为总 tok/s，不是每用户速率。表中的时间取三轮数据近似；这些是合成接受条件下的作者结果。对照另有真拒绝采样 GSM8K，只提供这一题集的质量检查，不证明逐 token、所有任务或长上下文质量等价。草稿器配置由[同日合入的 #71967](https://github.com/vllm-project/vllm/pull/71967) 单独修复：如果继承了目标量化方法却没继承例外配置，原来应是 BF16 的线性层会被量化，专用草稿路径会拒绝，主干加速仍在。不能把第三列的收益都归给 #71973。

## 怎么用这组数据做决策

做交互推理，先采实际服务的**验证行数分布和专用路径命中率**，再看是否值得花显存换更短的 TPOT。最小对照是相同模型、相同精度和同一请求轨迹，做普通 Decode、通用 MTP、融合验证三个配置，并分别测合成固定接受与真实接受。至少同时报每轮提交 token 数、平均与尾部 TPOT、SLO 内有效吞吐、TTFT、显存峰值与启动成本。并发高到反复过门槛时，该优先调调度和回退路径，而不是把 33% 直接写进容量模型。
