---
title: "每日 AI 新闻｜MoE 权重同步提速，Qwen Flash-Next 训练与混合缓存实测"
date: 2026-11-22T05:37:00+08:00
summary: "Megatron 打包专家权重同步，TorchTitan 落地 Flash-Next 图回放训练配方；另附昇腾 DSA 缓存分片、Blackwell 动态 EP 与 Qwen Code 更新。"
last_modified_at: "2026-12-22"
section: daily
label: "AI 动态"
tags: [MoE, 强化学习, 训练系统, 昇腾, Blackwell, 智能体]
demo: false
sources:
  - title: "Megatron-LM #8606：按投影族打包 MoE 权重重分片"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/8606"
  - title: "TorchTitan #6052：PLE 固定槽位"
    url: "https://github.com/pytorch/torchtitan/pull/6052"
  - title: "TorchTitan #6053：Flash-Next 训练配方"
    url: "https://github.com/pytorch/torchtitan/pull/6053"
  - title: "vLLM Ascend #22181：稀疏注意力 DCP"
    url: "https://github.com/vllm-project/vllm-ascend/pull/22181"
  - title: "TensorRT-LLM #22363：DeepSeek 动态 EP"
    url: "https://github.com/NVIDIA/TensorRT-LLM/pull/22363"
  - title: "TorchTitan #6172：混合注意力状态检查点"
    url: "https://github.com/pytorch/torchtitan/pull/6172"
  - title: "TorchTitan #6261：统一 KV 和状态内存池"
    url: "https://github.com/pytorch/torchtitan/pull/6261"
  - title: "vLLM #69028：Inkling 2 Mini"
    url: "https://github.com/vllm-project/vllm/pull/69028"
  - title: "llama.cpp b12600：Inkling 2 Mini"
    url: "https://github.com/ggml-org/llama.cpp/releases/tag/b12600"
  - title: "Qwen Code v0.28.3"
    url: "https://github.com/QwenLM/qwen-code/releases/tag/v0.28.3"
---

> 北京时间 11 月 22 日 05:37 前 24 小时：PR 按合入 main 时间计，版本按公开发布时间计，硬件数据取自上游作者报告。

看今天的更新，我会把三笔账分开算：权重拷贝耗时、能容纳的上下文、完成一批 rollout 的时间。三者分别卡在通信粒度、缓存布局和调度效率上，落到 RL 单步端到端表现时还得合并再算。

## 1. Megatron：按投影族打包专家权重，机柜内同步快 2.27×

权重总量一字节没减，靠拉粗通信粒度就把单柜 8 节点同步拉快了 2.27×。11 月 21 日 08:27 合入的 [Megatron-LM #8606](https://github.com/NVIDIA/Megatron-LM/pull/8606) 在训练池向推理池更新权重时，把布局兼容的同类专家投影集中成 EP 分片张量，替代按专家逐个发起 NCCL M2N 重分片。可连续读取时直接走视图，必要时暂存或散写；不支持的专家布局仍回落到逐专家路径。

| Nemotron-3-Ultra BF16，作者测试 | NCCL send/recv | 旧 M2N | 打包 M2N |
|---|---:|---:|---:|
| 单 GB200 NVL72 机柜，8 节点，2,248 GB 逻辑数据 | 4,597 ms | 1,602 ms | 706 ms |
| 单机柜，16 节点，4.50 TB | 3,410 ms | 3,210 ms | 1,302 ms |
| 双机柜，32 节点，8.99 TB | 32,042 ms | 35,891 ms | 22,615 ms |

两组 M2N 对照都启用了拆分通信器，差距主要来自传输粒度。单柜下 8 节点压到 706 ms、16 节点压到 1,302 ms；双机柜时训练与推理各占一柜、数据经过 InfiniBand，同布局内新路径快 1.59×，但耗时仍停在 22,615 ms，跨柜带宽依旧是大体量权重同步的卡点。第一行和第三行同时变了权重体量与副本数，估算跨柜带宽时应在同布局内比较。作者已核对目标权重张量指纹与 send/recv 一致；此次测试覆盖拷贝本身，旧请求中途切换版本的正确性和 RL 端到端耗时要另测。

## 2. TorchTitan：Flash-Next 哈希嵌入表改行分片，固定槽位换图回放

把超大嵌入表从全表 all-gather 里摘出来，再去掉 CPU 同步，训练图就能顺利回放。11 月 21 日 16:42–16:45，TorchTitan 连合五项改动，涵盖 [模型与行分片 #6046](https://github.com/pytorch/torchtitan/pull/6046)、[固定槽位 #6052](https://github.com/pytorch/torchtitan/pull/6052) 和[训练配方 #6053](https://github.com/pytorch/torchtitan/pull/6053)。Qwen3.8-Flash-Next 额外的哈希嵌入表约 51.2B 参数，BF16 体积约 95.37 GiB；按 DP 行所有权分片后，它脱离了主模型的 FSDP 全表 all-gather。每卡只需发查表 ID、取回向量，反向把梯度发回所有者。固定槽位在设备侧去重，消除了每批把动态 split 读回 CPU 的同步开销。

每卡 16K packed token 时，DP16 固定槽位的最坏 distinct-ID 数是旧路径的 1.03×，DP64 下推算到 4.10×。这两个数字算的是最坏上界，实际通信流量要上机测。另一组 16 张 GB300 的 30 步微调配方给出 378.6–379.0 TFLOP/s/GPU、峰值显存 243.59 GiB；416.4 TFLOP/s/GPU 是强制均匀路由下的诊断值。现有成绩覆盖 16 卡 30 步，256 卡实测和收敛结果另待验证。给超节点建模时，建议把嵌入查表通信和 MoE 派发分开记账。

## 3. 昇腾 DSA：Decode 组分摊历史 KV，逻辑容量涨 4.65×

长上下文冷请求只付出约 1.5% 的时延代价，就换来 4.65× 的逻辑容量。11 月 21 日 14:58 合入的 [vLLM Ascend #22181](https://github.com/vllm-project/vllm-ascend/pull/22181) 为稀疏注意力引入 DCP：各 rank 留住本地查询，跨 DCP 组收集该步引用的主注意力与索引器历史。没有本地查询的 rank 同样必须参加对应集合通信。MLA 的 DSpark draft 使用独立缓存，其他 draft 路径需各自补齐并行支持。

作者在 64 张 A5、32P+32D 测试中，P 侧实际 DCP 从 1 扩到 8 后，单引擎启动时的逻辑 token 容量从约 114 万涨到 530 万（4.65×）。这反映的是启动时的逻辑分摊容量，物理 HBM 体积不变，稳态吞吐也另测。在另一组约 128K 的长输入冷请求对照中，服务端 TTFT 增约 1.5%，输入吞吐降约 1.5%。单看长上下文，这笔账很划算；落地生产前要单测热前缀、索引器通信与排队，评估时把 DCP 从多项组合优化里拆开归因。

## 4. Blackwell 动态 EP：多驻一份权重，小批 Decode 少等慢 rank

6 行小批 Decode 下，每卡多占约 35.6 GiB 常驻显存，换每个 MoE 半层省 1.44 μs。11 月 21 日 12:41，[TensorRT-LLM #22363](https://github.com/NVIDIA/TensorRT-LLM/pull/22363) 为 DeepSeek-V4.1 NVFP4 合入试验性小批动态 EP 路径。受 MoE TP/EP 约束，EP 两侧都保留全套 routed experts 的本地 TP 分片；运行时可把部分专家计算迁到另一侧，top-k 专家和权重不变，途中不临时搬运专家权重。实现均衡的是本步**不同专家数**，与单个专家收到多少 token 行数无关。

早期 GB300 对照（Attention TP8、MoE TP4/EP2、6 行 Decode）里，两个 EP 半组的用时差从约 2.8 μs 降到 0.7 μs，每个 MoE 半层省下约 1.44 μs。按公开模型形状、FP4 权重加块 scale 估算，该拓扑下仅 routed expert 权重就额外占约 35.6 GiB/rank，未含其他层和暂存。决策时建议直接拿省掉的尾部时间对比这笔 HBM 账，并等最终发布版复核。

## 5. TorchTitan：混合注意力得同时给 KV 和递归状态做预算

状态检查点能加快重复前缀的批量完成，同时会把并发上限往下压。11 月 21 日 15:53 合入的 [#6172](https://github.com/pytorch/torchtitan/pull/6172) 带来 64-token 状态检查点与 overlap 调度：150-token 重复 prompt 可以恢复到第 128 token，免去全部重算；反过来，原本能精确恢复到 200 的下一轮，新路径可能只恢复到 192。单 GB300 跑 Qwen3.5-9B（32 prompt × 8 sample）时，全部完成时间中位数从 15.22 s 降到 11.50 s；代价是每活跃请求从 3 个状态槽增到 5 个，默认并发上限从 512 降到 428。

同日 14:45 合入的 [#6261](https://github.com/pytorch/torchtitan/pull/6261) 是独立的内存池实验。在单 GB300 上，统一分配对比默认静态切分，长输入测试从 819 s 降到 771 s，短输入却从 234 s 升到 248 s；针对长输入专门调过的静态方案还能做到 739 s。统一池的好处是减少对固定比例的依赖，代价是短输入吃亏，天花板也低于专门调优的静态方案。两项改动目前各自单测，叠加部署前要合在一起重测。

## 6. Inkling 2 Mini 落地两套引擎：权重能循环复用，状态要逐轮计账

循环层省下的是权重字节，省不下运行态缓存。11 月 22 日 00:19 合入的 [vLLM #69028](https://github.com/vllm-project/vllm/pull/69028) 与 11 月 21 日 07:30 发布的 [llama.cpp b12600](https://github.com/ggml-org/llama.cpp/releases/tag/b12600) 分别为已公开的 Inkling 2 Mini 补上引擎支持。vLLM 支持固定三轮循环、逐轮保留独立 KV 与卷积状态以及 DSpark 推测解码，同时接入可变循环的研究权重。

vLLM 作者在 TP1、约 51K 上下文、开启 DSpark 时，测得 1/8/32/64 个请求的验证步耗时分别为 5.87 / 10.40 / 21.16 / 35.02 ms。这组数覆盖验证步本身，缺同配置无推测解码基线。评估循环模型时，我会先按层访问次数算清 KV 与卷积状态总量，再看可接受 token 的吞吐与端到端服务时延。

## 7. Qwen Code：工程事件直接唤醒已绑定的会话

这次更新改的是 Agent 运行时闭环，让 PR 事件直接接回已有任务。11 月 21 日 09:45 发布的 [Qwen Code v0.28.3](https://github.com/QwenLM/qwen-code/releases/tag/v0.28.3) 支持在已绑定并被跟踪的 PR 出现 CI 失败、冲突或 head 改变时，[私下唤醒 Managed Session](https://github.com/QwenLM/qwen-code/pull/17665)，这次唤醒本身不自动发公共评论。此版同时新增[无界面后台工作流](https://github.com/QwenLM/qwen-code/pull/17809)和跨会话产物库。

这类运行时能力建议换一套指标验收：看事件绑定是否正确、重复唤醒率、产物可追溯性，以及需审批的操作有没有越界。单轮代码评分覆盖不到这些工程可靠性维度。
