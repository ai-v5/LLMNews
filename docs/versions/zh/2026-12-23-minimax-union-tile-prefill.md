---
title: "稀疏注意力为什么用稠密矩阵乘反而更快？"
date: 2026-12-23T05:35:00+08:00
summary: "拆开 MiniMax-M3.1-Flash 在 H200 上的块并集、掩码和扩位开销，解释为何长 Prefill 更快、纯 Decode 不变。"
section: explainer
label: "稀疏注意力"
tags: ["MiniMax","H200","SGLang","推理"]
demo: false
sources:
  - title: "SGLang #55242 serving 接入"
    url: "https://github.com/sgl-project/sglang/pull/55242"
  - title: "SGLang #55234 选择与块并集"
    url: "https://github.com/sgl-project/sglang/pull/55234"
  - title: "SGLang #55236 dense 路径"
    url: "https://github.com/sgl-project/sglang/pull/55236"
  - title: "精确合入版本的 plan 和工作区"
    url: "https://github.com/sgl-project/sglang/blob/f044fe7574f97ed2c89eedfa9eeb384276f30853/python/sglang/kernels/ops/attention/minimax_sparse/prefill/union_tile_fp8_sm90.py"
  - title: "SGLang #55244 后续提案（截止时未合入）"
    url: "https://github.com/sgl-project/sglang/pull/55244"
layout: post
lang: zh-CN
version_of: /2026/12/23/minimax-union-tile-prefill/
permalink: /2026/12/23/minimax-union-tile-prefill/v1/
alternate: /en/2026/12/23/minimax-union-tile-prefill/v1/
---

稀疏注意力不一定要用稀疏矩阵乘法。MiniMax-M3.1-Flash 的 H200 新实现先把相邻 8 个 query token 选中的 KV 块取并集，再让 64 条 query-head 计算行共用块读取，用稠密 Tensor Core 矩阵乘并保留每条 token 自己的掩码。12 月 22 日北京时间 08:45 合入的 [SGLang #55242](https://github.com/sgl-project/sglang/pull/55242) 把路径接入服务。作者的 8×H200 对照中，128K 提示 C=1 首字从 6.821 秒降到 4.329 秒；混合 32K 请求的 TPOT 也下降，纯 Decode 步时却几乎没变。**限制是整段 KV 的扩位成本必须摊得开，短后缀未必值得用。**

本文资料截至北京时间 2026 年 12 月 23 日 05:35；未独立复跑。此前 [MiniMax MSA2 索引相位分析]({{ '/2026/12/08/minimax-msa2-index-phase-blind-spots/' | relative_url }}) 讨论候选是否找对，[DeepSeek 跨层候选复用]({{ '/2026/12/21/hopper-deepseek-verification-candidate-reuse/' | relative_url }}) 讨论四层共用列号。这里是**同一层相邻 query token 的实际 KV 读取和矩阵形状**，不是改变模型或跨层共用分数。

## 一、八条 token 为什么不分别读取自己选出的十六块？

该 Hopper 配置下，每个 token 有 8 个 Q 头共享一个 KV 头，头维 128。主 K/V 和索引 K 以 FP8 e4m3 存储，Q 与索引 Q 输入是 BF16。每个稀疏块对应 128 个 token（一页），索引器每行选 15 个非局部块加自己的局部块，总数 16；可见块不超过 16 时则全选。索引分数和主注意力分数是两条数据流。

![八行的块并集、独立掩码和共用 KV 加载]({{ '/assets/minimax-union-tile-prefill.svg' | relative_url }})

图里为便于看清只画每行四个块，真实路径每行最多十六个。[#55234](https://github.com/sgl-project/sglang/pull/55234) 计算每行块分数并生成位图；最后一行把位图压成已排序块号列表、每块的 8-bit 成员掩码，然后将临时位图清零。长块集合用单独并集 kernel。比如图中块 7 的掩码为 0x55，即八条 query 中第 0、2、4、6 行选中它，别的行不能因共用加载就看到该块。

[#55236](https://github.com/sgl-project/sglang/pull/55236) 接上实际注意力：把缓存的主 K/V 扩成 FP16，按逻辑位置写到连续工作区。一个 tile 的 8 token × 8 head = 64 行 Q 一起做矩阵乘。TMA 把并集里每个 K/V 块分成 64-key 小块搬进计算操作数；QK 后应用成员掩码与逐行因果掩码，再用各行独立的 softmax 和 V 得出结果。BF16 Q 在该内核转换为 FP16，softmax 中间累积为 FP32。**FP8 KV 存储不等于注意力矩阵乘以 FP8 执行。** 这套方法多算一些不需要的矩阵元素，换来规则形状与共享读取。

## 二、相邻 token 找同一批页，能节省多少？

假定八行都选满 16 个完整块，不考虑因果裁剪、缓存命中和对齐。有 8×16=128 个「token-块」关系；并集 U 在 16–128 之间。每个块 K+V 是 2×128×128=32 KiB（FP8），扩成 FP16 后 64 KiB。下表是**逻辑载荷与矩阵工作量算例**，不是 HBM 计数器实测。

| 八行的并集大小 | U | 旧 per-token 逻辑读（FP8） | 新 attention 逻辑读（FP16） | 完整 tile 矩阵工作量 / 仅选中关系 |
| --- | ---: | ---: | ---: | ---: |
| 完全重叠 | 16 | 4 MiB | 1 MiB | 1.00× |
| 中间情景 | 64 | 4 MiB | 4 MiB | 4.00× |
| 完全不重叠 | 128 | 4 MiB | 8 MiB | 8.00× |

末列为 U/16。U=16 时，64×128×128×4×16 ≈ 67.1 MFLOPs（QK 与 PV 两次矩阵乘，乘加算 2 FLOPs），U=128 则约 536.9 MFLOPs。实际内核可能跳过最后一块的一部分，旧路径也可能通过 L2 或其他实现复用数据。这笔账还没算整段 KV 扩位的读写，不能宣称 HBM 流量下降四倍，也不能直接求出 MFU。它只说明为什么重叠度和实际形状是关键变量。

## 三、什么时候值得先扩整段历史？

合入版本的 [union_tile_fp8_plan](https://github.com/sgl-project/sglang/blob/f044fe7574f97ed2c89eedfa9eeb384276f30853/python/sglang/kernels/ops/attention/minimax_sparse/prefill/union_tile_fp8_sm90.py) 只看 batch 元数据。设 T 是新增 token 总数，B 是请求数，L 是批次最长总上下文（含新后缀），D=B×ceil(L/128)×128 是预留 dense KV 行数上界，S 是设备 SM 数。稠密分支要求：

- D ≤ 262,144；
- 且满足 (T ≥ 4S 且 8D/T ≤ 256) 或 D/T ≤ 4。

262,144 是 dense buffer 总行数限制，代码另有 2,048 个块的上下文覆盖上限；作者实际验证范围只到约 140K，不等于所有 256K workload 已测。8 是 tile 的 token 数。以单请求为例：

| 形状 | T | D | 8D/T | 判断 |
| --- | ---: | ---: | ---: | --- |
| 8000 新 token，无历史 | 8000 | 8064 | 8.06 | 扩位量相对新增 token 很小 |
| 8000 新 token，131072 历史 | 8000 | 139136 | 139.14 | 在 256 行阈值内，还须满足 SM 波次 |
| 200 新 token，16384 历史 | 200 | 16640 | 665.60 | 不满足，回退通用 kernel |

从代码的 workspace capacity 推算，K 和 V 各预留 262144×128×2=64 MiB，共 **128 MiB**。这是每个建立该 workspace 的实例的固定主 KV scratch 部分，跨层共享，不是每层都花 128 MiB；还须另算分数、并集、掩码等，以及原始 KV cache。实际准入还受 workspace 预留约束。

服务 gate 要求 SM90、上述头布局、128-token 页、unit scale 等。BF16 KV、非单位缩放、MSA prefill、HiSparse、确定性模式等回退。最后一项有实际原因：请求同不同邻居拼 batch 时可能选不同内核，BF16 末位不一定一样。不能把回退当成不必要的保守开销去掉。

## 四、6 倍 kernel 加速，到了整机剩多少？

#55242 报告 H200 单层、冷 L2、20 次中位数；计时包含索引和注意力，不是纯矩阵乘。

| 新输入 @ 缓存前缀 | 旧路径 μs | 新路径 μs |
| --- | ---: | ---: |
| 8000 @ 0 | 1915 | 243 |
| 8000 @ 131072 | 4958 | 809 |
| 4 请求合计 8192 token | 1625 | 192 |
| 8 条聊天提示 | 568 | 59 |
| 200 @ 16384 | 459 | 459（回退） |

服务对照为 H200×8、TP8、同 checkpoint、官方 Balanced 配方和 FP8 KV，预热后每组两次交替启动，取中位值。基线 f0707d2d2e，对照 f583245eb2，后来合入 f044fe7574；单层表采自更早修订。

| 并发 1，提示长度 | 旧 TTFT | 新 TTFT | 降幅 |
| --- | ---: | ---: | ---: |
| 1K | 74.5 ms | 66.7 ms | 10.4% |
| 8K | 269.3 ms | 206.1 ms | 23.5% |
| 32K | 1043.5 ms | 775.8 ms | 25.7% |
| 128K | 6820.9 ms | 4328.6 ms | 36.5% |

单层 8000@131072 的 6.13× 和 128K 服务不是同一形状。仅做量级算例：若该段旧时占关键路径 45%，其余不变，总时间比 0.55+0.45/6.13=0.6234，降约 37.7%。不可反过来用服务降幅推算真实 attention 占比，仍缺同条件逐段计时。

还有一个很实用的反例。C=64、32K 提示同时提交时，TPOT 从 208.45 ms 降至 149.00 ms（28.5%）；但纯聊天 Decode 步时在 C=1–64 仅变 −0.2% 到 +0.2%。此 PR **没有改 Decode kernel**。其他请求的 Prefill 早做完，正在生成的请求少等一会儿。此前讲过本地追加 Prefill 可能拖慢流式输出；这次是在同设备上减少这个干扰，不是纯 Decode 算力涨了。

## 五、短轮次还没解决，验收也不能省

截至本文截止，[#55244](https://github.com/sgl-project/sglang/pull/55244) 仍未合入。它尝试不扩整段上下文，而是读所选 FP8 page 时在寄存器中转为 FP16；tile 太少则分割并合并结果。作者另一轮单层测量报 200@16K 从 463→62 μs（不是上表 459 μs 那一轮）。更直接的多轮对照是已缓存 16K 后增 200 token，C1 首字从 #55242 档 60.1→35.2 ms。不能算成今天 main 的结果。

数值上，#55236 对无精确并列的行要求 top-k 匹配、FP32 reference 输出容差 atol 8e-3 / rtol 1.6e-2；#55242 最终测试对回退要求逐位一致，融合路径仍是容差对照。完整服务 GSM8K 每次 1319 题，原档 95.75% / 95.83%，新档 96.29% / 96.06%。这些数据不能证明所有长行、并列分数和真实任务都等价。

我会按四类流量验收：长新输入、短后缀长缓存、高/低重叠 query、纯 Decode 与混合 Prefill/Decode。固定权重、输出预算、精度、显存预算交替测试；报 TTFT/TPOT P95/P99、U 的分布、扩位实际读写字节、workspace、回退比例、SM 活跃及正确结果，最后看联合延迟门槛内的有效产出。**全段扩位的开销看留了多少历史；tile 复用的收益看多少 token 要同一页。** 到多轮 Agent 服务里，这两条规律可能朝不同方向走。
