---
layout: post
title: "llama.cpp 0.9.0 拆解：统一 KV、Gemma 4 预填充与 NCCL 多节点各自快在哪"
date: 2026-11-05T05:52:00+08:00
summary: "llama.cpp 0.9.0 合入了多序列 KV 行索引、Gemma 4 图裁剪和 NCCL 多节点通信，分别砍掉无关注意力、冗余 token 计算和跨节点通信开销。三项改动面向的并发条件、模型结构和对比基线各不相同，评估时要拆开看。"
last_modified_at: "2026-12-22"
section: explainer
label: "开源推理解读"
tags: [llama.cpp, ggml, 推理优化, KV缓存, 张量并行]
demo: false
sources:
  - title: "llama.cpp v0.9.0 官方发行说明"
    url: "https://github.com/ggml-org/llama.cpp/releases/tag/v0.9.0"
  - title: "v0.9.0 Release API：published_at"
    url: "https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/v0.9.0"
  - title: "同源码 nightly b12110 的发布记录"
    url: "https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/b12110"
  - title: "PR #29510：多序列 Flash Attention KV 行索引"
    url: "https://github.com/ggml-org/llama.cpp/pull/29510"
  - title: "PR #31356：Gemma 4 计算图优化"
    url: "https://github.com/ggml-org/llama.cpp/pull/31356"
  - title: "PR #28967：NCCL 多节点张量并行"
    url: "https://github.com/ggml-org/llama.cpp/pull/28967"
  - title: "PR #27512：OCP FP8 E4M3"
    url: "https://github.com/ggml-org/llama.cpp/pull/27512"
  - title: "PR #30881：批量张量拷贝 API"
    url: "https://github.com/ggml-org/llama.cpp/pull/30881"
  - title: "v0.9.0 对应的固定源码提交"
    url: "https://github.com/ggml-org/llama.cpp/tree/cd959bae99ff4bed22bef2604f45241c09bbb8c8"
---

llama.cpp 0.9.0 值得升级测试，核心原因是它把推理路径里的三类浪费拆开砍掉了：多序列请求不必再为别人的 KV 支付同等注意力开销，不再写 KV 的上层网络可以跳过无关提示词 token，跨进程张量并行也能切到后端集合通信。

三项改动解决的瓶颈互不重叠。读这一版的性能数字，要把多请求吞吐、单请求预填充速度、解码速度和加卡扩展收益分开看。

## 版本与时间线：11 月 4 日正式合入，底层 PR 早有公开

按 GitHub Release API 记录，v0.9.0 的 `published_at` 为 2026-11-04 13:08:06 UTC（北京时间 11 月 4 日 21:08:06）。对应源码提交为 `cd959bae99ff4bed22bef2604f45241c09bbb8c8`，配套 ggml 版本为 v0.29.0。本文所有源码核对都锁定在这个提交上。[发行记录](https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/v0.9.0)、[版本说明](https://github.com/ggml-org/llama.cpp/releases/tag/v0.9.0)

同一份源码的 nightly 构建 b12110 早 16 分 02 秒发出，时间为 11 月 4 日 12:52:04 UTC（北京时间 20:52:04）。本文按编号发行日记录这次更新，两者算同一条发布。[b12110 发布记录](https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/b12110)

底层代码其实更早就在公开 PR 里了：KV 行索引 PR 创建于 9 月 27 日，NCCL PR 创建于 9 月 15 日，Gemma 4 PR 创建于 10 月 29 日。11 月 4 日的变化是它们正式进了编号发行版。下文性能数字全部取自各 PR 的贡献者测试，按原表重算的比值会单独标出。

## 1. 统一 KV：共享缓存池，按需索引有效行

KV cache 存下历史 token 的 key 和 value，省去解码阶段的重复计算。统一 KV cache 把多个序列放进同一个池子管理，但每条查询仍然只能看自己的有效历史。

旧实现要在更大的统一缓存上构建稠密 mask，把其他序列的 token 屏蔽掉。PR #29510 新增 `ggml_flash_attn_ext_rows`：K/V 继续共享同一块存储，每个 query slice 额外携带紧凑的整数行索引 `kv_rows`，直接指向自己需要的 K/V 行；负数行号表示 padding，对应 mask 填负无穷。[PR 说明](https://github.com/ggml-org/llama.cpp/pull/29510)、[固定版本接口定义](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/ggml/include/ggml.h#L2518-L2535)

打个比方：仓库还是共用一个，但每个请求拿到了自己的取货清单。历史 token 一个不少，省掉的只是扫过无关缓存区域的开销。

### PR 实测数据

贡献者在 RTX Pro 6000 上测了两组 Q8_0 模型，开启 Flash Attention 和统一 KV。负载为 4 个并行序列，每条 99,936 个提示词 token、生成 64 个 token，上下文容量 400,000，batch 和 ubatch 都是 2,048。

| 模型 | 原 master 提示词总吞吐 | PR 提示词总吞吐 | 重算吞吐比 | 生成总吞吐，原→新 |
|---|---:|---:|---:|---:|
| Gemma 4 26B-A4B Q8_0 | 2,982.14 token/s | 8,625.75 token/s | 约 2.89 倍 | 273.42→288.11 token/s |
| Qwen3.8-27B Q8_0 | 1,106.13 token/s | 2,778.22 token/s | 约 2.51 倍 | 90.29→102.08 token/s |

先看分母。对于非共享提示词，`llama-batched-bench` 的 `S_PP` 用所有并行序列的提示词 token 总数除以提示词阶段耗时。这组测试合计处理 399,744 个提示词 token、生成 256 个 token，所以 8,625.75 token/s 是 4 并发的总预填充吞吐，和单用户解码速度、首 token 延迟（TTFT）是两回事。[基准源码中的计数公式](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/tools/batched-bench/batched-bench.cpp)

换算到墙钟时间，效果就很直观：Gemma 的预填充耗时从 134.046 秒压到 46.343 秒，Qwen 从 361.390 秒压到 143.885 秒，长提示词批处理排队明显缩短。生成总吞吐分别涨了约 5.4% 和 13.1%，幅度远小于预填充。PR 作者将结果描述为保留统一缓存的前提下接近非统一 KV 路径的表现，表中直接对比的基线是当时的 master 分支。[完整实验记录](https://github.com/ggml-org/llama.cpp/pull/29510)

### 代码里的启用门槛

v0.9.0 会在运行时探测后端是否支持行索引，启用前提是同时打开统一 KV 和 Flash Attention。源码注释写明，后端不支持时会自动回退到统一缓存的稠密 mask 路径；排查问题或做 A/B 对照时，可以用 `LLAMA_KV_ROWS_DISABLE` 关掉它。[路径选择代码](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/src/llama-context.cpp#L396-L407)、[探测与回退](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/src/llama-context.cpp#L717-L723)

单项优化的后端覆盖面比 llama.cpp 本体窄。在这个固定提交里，SYCL 和 Vulkan 对带 K/V 行列表的操作都明确返回不支持，跑在这两个后端上的部署会继续走旧路径。[SYCL 判断](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/ggml/src/ggml-sycl/ggml-sycl.cpp#L7655-L7657)、[Vulkan 判断](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/ggml/src/ggml-vulkan/ggml-vulkan.cpp#L15684-L15690)

## 2. Gemma 4 预填充：跳过不再写 KV 的上层计算

PR #31356 针对 Gemma 4 E2B 和 E4B。这两个模型有部分上层直接复用前面层的 KV，自己不再写入新状态，旧计算图却仍让提示词的全部 token 穿过去。

新图在第一个共享 KV 层之前做了裁剪，只保留需要输出的 token 行。常规提示词处理只要最后位置的 logits，中间 ubatch 的这些上层直接跳过，最后一个 ubatch 也只算需要输出的那一行。PR 还顺手简化了 per-layer embedding 投影的缩放和数据布局。[PR #31356](https://github.com/ggml-org/llama.cpp/pull/31356)

收益完全跟着层结构走。作者给出的顺序是 E2B 收益最大、E4B 次之；26B 的每一层都在写 KV，吃不到层裁剪。

| M4 Pro、Metal、10 线程，官方 Google QAT Q4_0 | 原 master | PR | 重算比值 |
|---|---:|---:|---:|
| E2B，pp512 | 1,613.78 token/s | 4,603.18 token/s | 约 2.85 倍 |
| E4B，pp512 | 805.91 token/s | 1,318.62 token/s | 约 1.64 倍 |
| E2B，tg128 | 109.65 ± 1.86 token/s | 110.98 ± 0.55 token/s | 均值约 1.01 倍 |
| E4B，tg128 | 63.39 ± 0.22 token/s | 63.62 ± 0.21 token/s | 均值约 1.004 倍 |

`pp512` 测 512-token 预填充，`tg128` 测 128-token 解码。E2B 预填充快到 2.85 倍，E4B 快到 1.64 倍，首字等待会显著下降；解码速度则基本在误差范围内原地踏步。放到整段对话里，体感提升取决于提示词和生成的长度比例。表中基线是 PR 当时的 master 分支。[原始硬件、误差范围与其他长度测试](https://github.com/ggml-org/llama.cpp/pull/31356)

源码里的触发条件很明确：裁剪要求 `n_seq_max == 1`，关闭 embeddings 输出模式，同时检查相关层无需保留中间表示。PR 说明也把层裁剪限定在统一 KV 下。[v0.9.0 Gemma 4 源码](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/src/models/gemma4.cpp#L200-L231)

也就是说，第 1 节赚的是多序列并发下的缓存访问账，本节核心裁剪赚的是单序列预填充的账，两者适用场景互斥，各算各的。PR 作者另外记录了文本、图像、音频的输入输出检查和长提示词测试。

## 3. NCCL 多节点张量并行：把加机器和换通信拆开算

PR #28967 给跨进程 rank 新增了一层后端集合通信接口，CUDA 后端用 NCCL 实现，RPC server 在条件满足时直接调用。引导阶段交换建连信息，之后集合通信直接在后端之间跑。[PR #28967](https://github.com/ggml-org/llama.cpp/pull/28967)、[CUDA 实现](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/ggml/src/ggml-cuda/ggml-cuda.cu#L1406-L1488)

这里的并行模式是跨节点张量并行：各 rank 共同完成同一条请求的计算并交换结果，走的是专门的集合通信原语。

作者贴了 DGX Spark 上的三组结果，重复参数 `-r 3`。这里取没有叠加 8,192-token 历史长度的 pp512/tg128 两列：

| 条件 | pp512 | tg128 |
|---|---:|---:|
| 单节点 | 846.54 token/s | 13.02 token/s |
| 双节点，pairwise | 961.61 token/s | 22.33 token/s |
| 双节点，NCCL | 1,348.29 token/s | 23.51 token/s |

把两笔账拆开算就很清楚：双节点 NCCL 相比单节点，预填充约 1.59 倍、解码约 1.81 倍；同样是双节点，把 pairwise 换成 NCCL，预填充约 1.40 倍、解码约 1.05 倍。解码速度的大跳升主要来自多加一台设备，NCCL 本身吃到的主要是预填充那 40% 的提速。

复现这组数据时要注意一处标签差异：命令里引用的是 `Qwen3.8-27B-GGUF:UD-Q4_K_M`，结果表的内部模型标签却写着 `qwen35 27B Q4_K - Medium`。建议直接锁定实际 GGUF 文件与哈希、源码提交、NCCL 编译参数和互联条件。公开测试覆盖的是双节点规模。[原始三组测试](https://github.com/ggml-org/llama.cpp/pull/28967)

代码路径也有门槛：所有 rank 都具备后端 communicator 才走 NCCL，否则回退到旧 pairwise 路径，而这条回退路径只支持两个 rank；NCCL 相关函数还受编译选项控制。组网部署时得同时查构建参数和各节点探测结果。[RPC 协商与双 rank 回退限制](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/ggml/src/ggml-rpc/ggml-rpc.cpp#L2338-L2387)

## 4. 其余更新：FP8 格式、批量拷贝与新模型

v0.9.0 新增了 OCP FP8 E4M3 数据类型及对应模型文件类型，采用饱和模式。原 PR 把 KV cache、CUDA/Vulkan 支持和尺度处理拆到了后续工作里，所以这一版先落了表示与接口层。[FP8 PR](https://github.com/ggml-org/llama.cpp/pull/27512)

`ggml_backend_tensor_set_n/get_n/copy_n` 提供批量张量拷贝接口，也用于 context 保存和加载。Metal 和 CUDA 实现了对应批处理钩子，其余后端走旧二维路径或逐张量操作。它减少了搬运调用和重复实现，PR 没有附带端到端加速数字。[批量拷贝 PR](https://github.com/ggml-org/llama.cpp/pull/30881)

模型清单方面，新增了 Clover 的 AR 模式、Limite、Metis-1.6 和 Mistral Large 4，音频侧加入了 Chatterbox TTS 和 Nemotron 3.5 Transcribe。升级前按目标模型单独验证文件兼容性、功能可用性和资源占用。[完整发行说明](https://github.com/ggml-org/llama.cpp/releases/tag/v0.9.0)

## 升级建议：对照自己的瓶颈选验收项

这一版的共同思路很清晰：让运行时更精确地表达哪些计算和通信真正必要——把统一缓存管理与注意力访问范围拆开，用模型层拓扑裁剪计算图，把跨节点集合通信交给后端。

我会直接按业务瓶颈挑验收项：

1. 长提示词多并发：先确认 KV 行索引路径真的生效，再固定缓存配置和请求长度分布，同时盯总吞吐、每请求 TTFT 和尾延迟。
2. Gemma 4 E2B/E4B 单请求交互：预填充和解码分开记；业务涉及 embeddings、中间层表示或多序列时，先核对裁剪条件是否命中。
3. 双节点部署：用同一份模型权重跑单节点、双节点 pairwise 和双节点 NCCL，记下网络与编译配置，把新增算力的收益和成本、功耗、运维复杂度放在一起算账。
4. 调用 C/C++ API 或音频接口：先过编译、接口和功能回归，再谈性能；新类型、新 API 和后端原生支持分三关验收。

生产请求分布下的尾延迟、超过双节点的扩展曲线以及具体模型和后端的实际收益，建议在固定版本、固定权重和可复现负载下自己跑一遍。
