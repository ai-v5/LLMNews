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
editorial_version: v2
last_modified_at: '2026-12-26'
---

MiniMax-M3.1-Flash 在 H200 上把稀疏注意力转成了规整的稠密 Tensor Core 矩阵乘：相邻 8 个 query token 的 KV 块先取并集，64 条 query-head 计算行共用读取，各 token 仍有自己的掩码。12 月 22 日北京时间 08:45 合入的 [SGLang #55242](https://github.com/sgl-project/sglang/pull/55242) 将这套办法引入服务，作者在 8×H200 上测试，128K 提示 C=1 首字耗时由 6.821 秒缩至 4.329 秒。混合 32K 请求 TPOT 也降了，纯 Decode 步时几乎纹丝不动。**扩整段 KV 需要额外开销，短后缀的收益未必抵得过。**

这里研究的是**同一层邻近 query token 怎样读 KV、凑矩阵形状**：模型和各层分数照旧，与此前 [MiniMax MSA2 索引相位分析]({{ '/2026/12/08/minimax-msa2-index-phase-blind-spots/' | relative_url }}) 研究候选是否找对、[DeepSeek 跨层候选复用]({{ '/2026/12/21/hopper-deepseek-verification-candidate-reuse/' | relative_url }}) 研究四层共用列号，是不同的事。资料截至北京时间 2026 年 12 月 23 日 05:35，性能取自作者的公开记录，未经本站另行硬件测试。

## 一、八条 token 的十六块可以一起搬

这个 Hopper 配置每 token 有 8 个 Q 头、共用一个 KV 头，头维 128。主 K/V 和索引 K 存 FP8 e4m3，Q 与索引 Q 输入 BF16。一个稀疏块覆盖 128 个 token（一页），索引器为每行找 15 个非局部块和自己的局部块，合计 16；不足或恰好 16 个可见块则全选，索引分数独立于主注意力分数。

![八行的块并集、独立掩码和共用 KV 加载]({{ '/assets/minimax-union-tile-prefill.svg' | relative_url }})

图中每行简化成四块，实际最多十六块。[#55234](https://github.com/sgl-project/sglang/pull/55234) 逐行算块分数，写入位图，最后一行整理出有序块号、每块 8-bit 的成员掩码，清空临时位图。长块列表另走并集 kernel。例如块 7 的掩码 0x55 表示八条 query 中第 0、2、4、6 行要它，共用搬运也不会让另外几行看到它。

[#55236](https://github.com/sgl-project/sglang/pull/55236) 随后把主注意力接进来：先将缓存主 K/V 扩为 FP16，按逻辑位置落在连续工作区，把 8 token × 8 head = 64 行 Q 凑成一个 tile。TMA 每次搬入 64-key 小块，QK 计算之后加成员掩码和逐行因果掩码，各行的 softmax 独立，再与 V 相乘。BF16 Q 转成 FP16 才参与计算，softmax 中间累积采用 FP32。**存 FP8 KV 时，这套注意力矩阵乘仍不走 FP8。** 多做些无用矩阵元素，换的是规整的形状和共享读取。

## 二、并集的大小决定了读写这笔账

拿八行都选满 16 个完整块的情景计算，先不管因果裁剪、缓存命中、对齐：8×16=128 个「token-块」关系，并集 U 取 16–128。块 K+V 有 2×128×128=32 KiB（FP8），扩成 FP16 占 64 KiB。下表只算**逻辑载荷和矩阵工作量**，HBM 计数器还得实测。

| 八行的并集大小 | U | 旧 per-token 逻辑读（FP8） | 新 attention 逻辑读（FP16） | 完整 tile 矩阵工作量 / 仅选中关系 |
| --- | ---: | ---: | ---: | ---: |
| 完全重叠 | 16 | 4 MiB | 1 MiB | 1.00× |
| 中间情景 | 64 | 4 MiB | 4 MiB | 4.00× |
| 完全不重叠 | 128 | 4 MiB | 8 MiB | 8.00× |

末列按 U/16 算：U=16 时，64×128×128×4×16 ≈ 67.1 MFLOPs（QK、PV 两次矩阵乘，每次乘加计 2 FLOPs），U=128 时约 536.9 MFLOPs。实际可能跳过末块的一部分，旧版还可能借 L2 等路径复用数据。再算上尚未计入的整段 KV 扩位读写，就知道表中的四倍逻辑读差异不足以推出真实 HBM 流量或 MFU，关键还是重叠度和实际形状。

## 三、历史很长时，新增 token 得足够多

合入的 [union_tile_fp8_plan](https://github.com/sgl-project/sglang/blob/f044fe7574f97ed2c89eedfa9eeb384276f30853/python/sglang/kernels/ops/attention/minimax_sparse/prefill/union_tile_fp8_sm90.py) 完全依赖 batch 元数据。令 T 为新增 token 总数，B 为请求数，L 为 batch 最长总上下文（含新后缀），则 D=B×ceil(L/128)×128 表示预留 dense KV 行数上界，S 为设备 SM 数。以下条件同时满足才走稠密分支：

- D ≤ 262,144；
- 且满足 (T ≥ 4S 且 8D/T ≤ 256) 或 D/T ≤ 4。

262,144 限制 dense buffer 总行数，代码支持的上下文覆盖上限另为 2,048 个块。8 则是每 tile 的 token 数。作者公布的验证只到约 140K，尚未覆盖所有 256K workload。看单请求的例子：

| 形状 | T | D | 8D/T | 判断 |
| --- | ---: | ---: | ---: | --- |
| 8000 新 token，无历史 | 8000 | 8064 | 8.06 | 扩位量相对新增 token 很小 |
| 8000 新 token，131072 历史 | 8000 | 139136 | 139.14 | 在 256 行阈值内，还须满足 SM 波次 |
| 200 新 token，16384 历史 | 200 | 16640 | 665.60 | 不满足，回退通用 kernel |

依 workspace capacity 计算，K、V 各需预留 262144×128×2=64 MiB，共 **128 MiB**，这只是每个创建 workspace 的实例固定的主 KV scratch 部分。各层共用这 128 MiB。分数、并集、掩码和原始 KV cache 等另算，准入同样受工作区预留限制。

服务 gate 看 SM90、上述头布局、128-token 页、unit scale 等条件。BF16 KV、非单位缩放、MSA prefill、HiSparse、确定性模式等都走回退。确定性模式的回退尤其有价值：邻居请求不同可能触发不同批次内核，BF16 输出末位也可能随之改变，删掉回退就失去这层保障。

## 四、6 倍局部加速到了服务端会缩水

#55242 的 H200 单层报告用冷 L2、20 次中位数，测的是索引加注意力整段耗时。

| 新输入 @ 缓存前缀 | 旧路径 μs | 新路径 μs |
| --- | ---: | ---: |
| 8000 @ 0 | 1915 | 243 |
| 8000 @ 131072 | 4958 | 809 |
| 4 请求合计 8192 token | 1625 | 192 |
| 8 条聊天提示 | 568 | 59 |
| 200 @ 16384 | 459 | 459（回退） |

整机换成 H200×8、TP8，checkpoint、官方 Balanced 配方、FP8 KV 保持相同，预热后两组各启动两次交替对照，取中位值。基线 f0707d2d2e，对照 f583245eb2，最终合入 f044fe7574。单层表来自更早修订。

| 并发 1，提示长度 | 旧 TTFT | 新 TTFT | 降幅 |
| --- | ---: | ---: | ---: |
| 1K | 74.5 ms | 66.7 ms | 10.4% |
| 8K | 269.3 ms | 206.1 ms | 23.5% |
| 32K | 1043.5 ms | 775.8 ms | 25.7% |
| 128K | 6820.9 ms | 4328.6 ms | 36.5% |

8000@131072 的 6.13× 与 128K 服务形状有别。假设某段原来花掉关键路径 45% 的时间，其余保持不变，则总时间比为 0.55+0.45/6.13=0.6234，约降 37.7%。量级演算之后，要由服务降幅求真实 attention 占比还得补同条件逐段计时。

C=64 时一起递交 32K 提示，TPOT 从 208.45 ms 降至 149.00 ms（28.5%），纯聊天 Decode 步时在 C=1–64 却仅变 −0.2% 到 +0.2%。原因很简单，PR **没有改 Decode kernel**：本地追加 Prefill 会挤占流式输出的时间（本站此前讲过），其他请求早做完 Prefill，已经开始生成的请求就少等一会儿。纯 Decode 算力原地不动。

## 五、短轮次要单列，数值正确性也要验

截至截稿 [#55244](https://github.com/sgl-project/sglang/pull/55244) 尚未合入，方案改为只读选中的 FP8 page、在寄存器里转 FP16，tile 太少就拆分再合并。作者另一次单层测试报告 200@16K 由 463→62 μs（与上表 459 μs 不是同一轮）。更贴近多轮服务的已缓存 16K、增加 200 token 的 C1 案例，首字比 #55242 档从 60.1→35.2 ms，均属未合入分支的结果。

数值方面，#55236 要求无精确并列的行 top-k 匹配，FP32 reference 的输出容差 atol 8e-3 / rtol 1.6e-2。#55242 最终测试中回退结果须逐位一致，融合仍用容差。完整服务两档 GSM8K 每次 1319 题，原档 95.75% / 95.83%，新档 96.29% / 96.06%。长行、并列分数乃至真实任务的等价性还待逐项验收。

我会固定权重、输出预算、精度、显存预算做交替对照，把长新输入、长缓存短后缀、高/低重叠 query、纯 Decode 与混合 Prefill/Decode 分成四类。TTFT/TPOT P95/P99、U 的分布、扩位实际读写字节、workspace、回退比例、SM 活跃和正确结果一起报，再计联合延迟门槛内的有效产出。多轮 Agent 服务中，**历史存得越多，扩位越贵；token 想要的相同页越多，tile 复用越划算。** 两者可能越走越远。
