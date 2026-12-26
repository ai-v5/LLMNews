---
layout: post
title: "SGLang v0.5.23 深读：长上下文、融合解码与专家分页到底省了什么"
date: 2026-11-04T05:47:00+08:00
summary: "沿着原始 PR 和 v0.5.23 代码，拆解长提示词尾部重放、持久融合解码与 MoE 专家分页的真实基线——看清 1.5 倍、44% 和 30 倍各自测在什么条件下，以及数值差异、流式工具调用和 PD 升级要注意的边界。"
last_modified_at: "2026-12-22"
section: explainer
label: "开源推理系统解读"
tags: [SGLang, 推理优化, MoE, DeepSeek, GPU, 强化学习]
demo: false
sources:
  - title: "SGLang v0.5.23 Release"
    url: "https://github.com/sgl-project/sglang/releases/tag/v0.5.23"
  - title: "PR #44403：Decoder bounded replay 默认启用与配对实验"
    url: "https://github.com/sgl-project/sglang/pull/44403"
  - title: "PR #45107：Tail graphs 扩展至 prefill graph 与 DP attention"
    url: "https://github.com/sgl-project/sglang/pull/45107"
  - title: "PR #45450：NVIDIA megakernel 路径的主机侧开销优化"
    url: "https://github.com/sgl-project/sglang/pull/45450"
  - title: "PR #44353：AMD monokernel 集成"
    url: "https://github.com/sgl-project/sglang/pull/44353"
  - title: "PR #42557：Paged Experts 设计与对照实验"
    url: "https://github.com/sgl-project/sglang/pull/42557"
  - title: "PR #45787：Paged Experts 量化格式扩展"
    url: "https://github.com/sgl-project/sglang/pull/45787"
  - title: "PR #44850：Replay 下的 prompt logprobs 支持"
    url: "https://github.com/sgl-project/sglang/pull/44850"
  - title: "PR #45075：PD attention 默认值与 KV layout 握手"
    url: "https://github.com/sgl-project/sglang/pull/45075"
---

SGLang 在北京时间 2026 年 11 月 3 日 06:14:10 发布了 v0.5.23，对应提交 `297e54fd105e974cdf401e5b4d20253a22c16f90`。发布说明汇总了 257 位贡献者的 1007 个 PR，覆盖模型支持、推测解码、量化、缓存、多平台和服务接口。比起通读更新列表，部署团队更关心三件事：改了哪类开销、代价挪到了哪儿、升级会掀翻哪些旧假设。

这一版最值得细看的是三条路径：DeepSeek-V4.1 长提示词的 decoder SWA bounded replay、面向小批量解码的持久融合内核，以及让 MoE 突破显存上限的 Paged Experts。它们砍的分别是计算行数、算子与主机调度间隙、主机到显卡的权重搬运量——三笔账彼此独立，收益分开量，也互相替代不了。

文中性能数字都取自对应 PR 的贡献者报告。这些实验跑在各自开发分支、硬件和提交基线上，阅读时要连同实验分母一起看。

## 一、长上下文：先砍后段计算行，再压调度间隙

### 1. Bounded replay 省掉了哪些行

Prefill 阶段要扫完输入 token、搭好生成所需的模型状态。长提示词里，哪怕最后只吐一个 token，前面大批层也得把所有行算一遍。

DeepSeek-V4.1 的 decoder SWA bounded replay 抓住了 KV 来源层结构，让后段层只处理每个请求本次 extend 的尾部行。v0.5.23 的 `deepseek_v4.py` 把切换点放在最后一个 KV source layer：先为完整输入行写入压缩 KV，再把后续计算切到尾部。代码也加了架构护栏——这个来源层不能带 Engram，后面的层不能自行执行特定压缩——防止该优化误套到别的模型结构上。[模型实现](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/srt/models/deepseek_v4.py)

尾部长度来自 SWA 窗口，当前是 128。对普通请求，`late_layer_tail_layout` 只保留最近 `min(128, extend_len)` 行，并给滑窗定下绝对起点。较早的尾部行不会再去读这个边界之前的滑窗位置。结果是完整输入的压缩信息留住了，但后段层的局部依赖发生了改变。

这一版在受支持的 CUDA 配置上默认打开了 decoder bounded replay，PD 的 prefill 和 decode 两个角色都会生效，实际是否启用以启动解析结果为准。

这也解释了发布说明里的核心提醒：bounded replay 与 full prefill 数值不等价。跨多层截断后隐藏状态已经不同，验收时要同时盯住任务质量、概率分布和实际业务场景。[尾部布局与窗口边界代码](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/kernels/ops/attention/dsv4/attn_metadata_kernels.py)

### 2. 首 token 降 28% 的实验条件

[#44403](https://github.com/sgl-project/sglang/pull/44403) 的对照实验跑在同一台 4×GB300 上：DeepSeek-V4.1-Flash、TP4/EP4、FlashMLA、DSpark block size 5，使用确定性合成 token ID，关闭 EOS 提前结束，清掉 radix cache，预热后采样。

单请求、固定输出 1 个 token 时，客户端看到的 TTFT 如下：

| 输入长度 | Replay 关闭 TTFT | Replay 开启 TTFT | 延迟变化 |
|---|---:|---:|---:|
| 1,024 token | 42.89 ms | 42.92 ms | 基本不变 |
| 8,192 token | 174.50 ms | 172.54 ms | 约下降 1.1% |
| 32,768 token | 480.92 ms | 346.89 ms | 约下降 27.9% |
| 65,536 token | 974.77 ms | 700.62 ms | 约下降 28.1% |

测的是端到端首 token 时间。长提示词到 32K 以上，省掉后段行才真正转化为近 28% 的首字提速；在 1K 甚至 8K 上几乎感觉不到。另一组并发 16、固定输出 128 token 的测试里，32K 输入的输出吞吐从 256.38 涨到 337.22 token/s（1.315 倍），衡量的是并发吞吐，和单流 TTFT 各算各的。

看这组数据时还要留意三个实验条件：每档只测了 3 次，且先关后开、没做顺序交叉平衡；运行环境用的是保留下来的修复后环境，而非最终 PR head 全新部署。短输入反而会撞上额外开销——并发 1K 输入的 TTFT 从 163 ms 涨到了 184 ms。业务里长短提示词的占比，直接决定了打开它到底是赚是亏。

质量测得也比较克制。无显式输出上限时，AIME 2026 两组都是 469/480；DeepSWE 从 78/113 变为 77/113；MMMU-Pro 从 1152/1730 变为 1147/1730。样本有限且带随机性，MMMU 两组生成长度拉开了明显差距，总耗时反而从约 7292 秒涨到 8636 秒。评估真实加速时，要按固定工作量重新卡耗时。

### 3. Tail graphs 吃的是另一层开销

每条请求压到最多 128 行后，后段层算力负担小了，逐个 launch 内核的主机开销就冒了出来。后续 [#45059](https://github.com/sgl-project/sglang/pull/45059) 和 [#45107](https://github.com/sgl-project/sglang/pull/45107) 把这些尾部层装进了按行数分桶的 CUDA graphs。

做法并不是重复回放整张 prefill 图。`DecoderReplayTail` 负责选桶；较大的 prefill 图在切换点退出到真实尾部元数据，跑完尾部图后再借桥接缓冲区把结果交回后续图段。DP attention 下，各 rank 要挑兼容的桶，空闲 rank 也跟着跑，避免部分 rank 走图、另一部分走别的通信路径。[v0.5.23 尾部图实现](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/srt/models/deepseek_v4_replay_tail.py)

发布说明里“最高 1.5 倍 prefill 吞吐”就来自 #45107：GB300、DeepSeek-V4.1-Flash、DSpark、DP4 attention + TP MoE、eager prefill、8K 输入、并发 64，吞吐从 93.7K 升至 140.9K token/s，基线是 #45059 之前的 main。换成 TP4 加 breakable prefill graph，吞吐从 59.9K 升至 82.1K（约 +37%）；DP4 加 prefill graph 则只有约 +12%。

同一套尾部图在不同调度路径上收益差这么远，道理很简单：原本 eager 派发间隙越大，打包成图省得越多。这组 1.5 倍和前面 replay 的 1.39 倍基线、配置、指标全不一样，分开记账就好，乘到一起只会虚高。

显存代价也要算进来。#45059 报告，GB300 TP4 上 16 个桶额外吃掉约 2.2 GiB/GPU，而且不在原先的 KV sizing 里。显存贴顶的集群上线前要重核余量；想单独关尾部图，设 `SGLANG_DSV4_DECODER_TAIL_GRAPH_MAX_ROWS=0`，它和 bounded replay 是两个独立开关。

## 二、融合解码：内核跑快后，CPU 成了关键路径

### 1. 小批量解码为什么吃持久融合

小批量逐 token 解码很难把 GPU 喂饱。一个 decoder layer 拆成投影、归一化、路由、MoE、张量并行归约、下层输入准备等一串短任务，单个矩阵乘已经够快，任务之间的启动与同步缝隙却吞掉了大片时间。

NVIDIA megakernel 和 AMD monokernel 走的是同一条思路：把多个算子和部分跨卡同步压进更连续的执行流。NVIDIA 插件的公开设计用 mailbox 和 programmatic dependent launch 做内核间交接；AMD PR 把一个 decoder layer 的大部分计算连同 TP all-reduce 收进一到两次启动。两者都有明确的形状和硬件覆盖范围，覆盖不到的 step 照常回退标准路径。[NVIDIA 对应实验版本说明](https://github.com/sgl-project/sgl-nvidia-mega/blob/547bf4486e9/README.md)、[AMD 集成 PR](https://github.com/sgl-project/sglang/pull/44353)

SGLang 负责插件的配置校验、加载后构建和 forward 分发。v0.5.23 的 NVIDIA binding 还会检查各 TP rank 的构建宽度是否一致，并验证捕获好的 decode graphs 确实命中了插件，堵住“开关开了却一张图没用到”的静默失效。[固定版本 binding](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/srt/kernel_plugins/nvidia/binding.py)

这类融合瞄准的是低并发交互。并发一旦拉高，矩阵计算、显存带宽和资源占用的比例跟着重排，单用户收益要放在真实批量下重新量。

### 2. NVIDIA 的 44% 与 AMD 的 75% 各测了什么

[#45450](https://github.com/sgl-project/sglang/pull/45450) 的拆分实验把账算得很清楚：4×GB300、DeepSeek-V4.1-Flash、TP4、AgentX、并发 1、3600 秒窗口，跑同一批 220 个请求。所有组都基于 main 提交 `f0b65907227`，并回退 #45421（`7d9bc104932`），以保住合成接受条件下的正常接受采样：

| 配置 | 每用户解码速度 P50 |
|---|---:|
| 实验基线 main `f0b65907227`（已回退 #45421） | 694.0 token/s |
| 基线 + PR 前 18 项主机侧优化 | 709.7 token/s |
| 基线 + 默认 slots 的 megakernel 插件 | 762.2 token/s |
| 基线 + 全部 20 项优化 + 插件 42 slots | 995.7 token/s |

最后一行比基线高 43.5%，这就是发布说明里约 44% 的出处。拿到这个数字要同时开多项在最终 PR 中仍默认关闭的主机优化，并把插件 slots 调到 42。

实验里还把 synthetic acceptance 固定在 3.51，专门控住推测解码接受长度、把执行开销剥离出来。真实接受条件下的质量测试，PR 里单列了一组，读的时候分开看。

另有一个容易忽略的生产隐患：PR 报告在 `NCCL_CUMEM_ENABLE=1` 且 `NCCL_MNNVL_ENABLE=1` 时，延迟提交 context-KV 会让超过 256K token 的请求在最后一个流式 token 前多停 45–105 ms；一次 AgentX 测试里 209 个长请求撞上了 87 个。上表跑的时候没开这两个环境变量，生产打开 NCCL 这两个开关时，建议专门盯流式尾延迟。

比峰值数字更值钱的是瓶颈迁移信号：只做主机侧优化时只涨了 2.3%，GPU 路径提速后，原先不起眼的主机工作突然成了大头——输入准备、verify 元数据、接受记账、KV 提交被塞进图、并成更少的启动或挪出关键路径。GPU 内核压得越狠，CPU 到 GPU 的交接就越容易卡脖子。

再看 AMD 的 [#44353](https://github.com/sgl-project/sglang/pull/44353)：MI350X、TP4、真实 DSpark 接受下，单请求从 444.1 提到 776.0 token/s（约 +75%）；4 请求和 8 请求时，单用户增速回落到约 22%。它另跑了一组强制接受长度的 AgentX 测试，P50 提升约 34.9%。一边是单流真实接受，一边是 AgentX 合成接受，两套数字各自对照自己的基线即可。

### 3. RL rollout 要过权重更新这一关

v0.5.23 的 NVIDIA binding 明确给在线权重更新设了拒绝提示：捕获内核里存着从权重派生的状态，常规权重更新刷新不掉。Paged Experts 也做了同样的保护，防止已驻留 GPU 的专家继续读旧权重。

静态推理服务启动一次能复用很久，RL rollout worker 却得高频拉取新策略权重。把这些低延迟路径放进训练链路之前，我会先验证框架怎么拦截更新、派生状态怎么重建，再算一笔账：重启重建的开销，每轮采样量到底摊不摊得薄。

## 三、Paged Experts：用路由局部性省 PCIe 搬运

### 1. 把专家权重做成 GPU 工作集

MoE 每层有 E 个专家，单个 token 只命中 top-k 个。只要相邻 token 反复踩到同一批专家，每步把所有 offload 权重全量搬回 GPU 就纯属浪费带宽。

Paged Experts 在每层 GPU 上留出 K 个专家槽位，完整专家库放在主机内存。路由算出结果后，只把这一步缺席的专家换进 GPU，计算全程留在 GPU 上。v0.5.23 的 `LRUPolicy` 会锁住当前 wave 需要的专家，淘汰其余最久未用的槽位；需求超过 K 时拆成多个 wave 执行。[驻留与分批规划代码](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/srt/layers/moe/paged_experts/residency.py)

调度交给两条执行器：

- `DeviceExecutor` 直接在 GPU 上规划换入并完成 gather，绕开主机同步，适合所有路由条目能塞进 K 个槽位的单 wave 场景。
- `EagerExecutor` 在主机规划多个 wave，逐波换入和计算，再按 runner 约定合并 top-k 输出。

正因如此，完整 decode CUDA graph 的捕获批量上限卡在 `K // top_k`——哪怕每个请求挑的专家全不重合，总量也越不过 K。超出这个批量就退出完整图路径。[执行器](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/srt/layers/moe/paged_experts/executor.py)、[兼容性与捕获上限](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/srt/layers/moe/paged_experts/method.py)

K 和 KV cache 抢同一块显存：调大 K 少换入，调小 K 给长上下文让地方。定这个参数得把并发、路由局部性、PCIe 带宽、上下文长度、KV 占用和模型体量摆在一张表里一起权衡。

### 2. “最高 30 倍”到底在跟谁比

[#42557](https://github.com/sgl-project/sglang/pull/42557) 里那 30 倍，测在 RTX 5070 Ti 16 GB、PCIe 5.0 x16、Qwen3-30B-A3B FP8 单流解码上：Paged Experts 约 87.7 token/s，对照组 SGLang `--cpu-offload-gb 18` 只有 2.9 token/s。在反复搬运大量 offload 权重的场景下，按需换入把差距拉开了一个量级以上。

换成调优过的 llama.cpp，画风就务实多了。相近字节规模的 Q8_0 跑出约 45.2 token/s，Paged Experts 大约快 1.94 倍（两者量化格式不同）；16 GB 显卡跑 INT4 时是 205.7 对 194.4 token/s，只差约 6%。原 PR 也主动修正了早期只和“全专家 CPU 计算”比较导致的夸大表述。

短 prompt 首字延迟还可能倒挂：prefill 会同时戳到大量专家，冷换入没法像连续解码那样摊薄。FP8 短 prompt 下，分页 TTFT 约 284 ms，llama.cpp 部分配置约 226–235 ms；到 2K prompt 后，GPU 计算优势才把分页推回领先。

小 K 配高并发最容易抖动换入。RTX 4070 Laptop 8 GB、PCIe 4.0 x8、K=26/128 的 INT4 测试里，单流约 30.6–32.9 token/s；拉到 4 并发时，输出吞吐掉到约 11–12 token/s，而调优后的 llama.cpp 某配置还能跑到约 41 token/s。模型塞进内存能起来，是一回事；目标并发下跑不跑得赢现有方案，得用真实流量验。

### 3. 量化支持卡在附属状态与求和顺序

[#45787](https://github.com/sgl-project/sglang/pull/45787) 把支持面扩到了 AWQ、compressed-tensors、MXFP4、NVFP4、W8A8 等格式。真正的难点藏在权重旁边的附属状态：scale、zero point、bias、padding 得和权重同步换入，repack 也得支持按 K 个专家独立分块。

PR 举了两个实在的坑：AWQ 对照组故意跳过换入 zero points，logprob 中位偏差立刻从正常的约 0.003 nats 飙到 1.67 nats；gpt-oss 的 Marlin padding 初始化问题也曾让所有回答直接截断。最终方案从层参数推导专家张量，并加上分块 repack 独立性校验，把格式适配变成了可测的执行契约。

数值表现按路径分：所测 BF16 和部分 FP8 路径做到了逐位一致；Marlin 的分块与求和随 batch shape 变化，会带有数值容差。部分 NVFP4 路径走的是 Marlin W4A16（4 bit 权重、16 bit 激活计算），反映的是 W4A16 的吞吐特性。

当前版本把 Paged Experts 限定在单 GPU。兼容性检查会拦下多种并行配置、推测解码和在线权重更新，主机专家库还要留足可锁页内存。如果打算接多机 MoE，或者把它与新 LoRA 引擎、各种融合路径叠在一起跑，都要先单独做一轮测试。

## 四、升级时最容易踩的三个行为变化

### Prompt logprobs 已支持，RL 对齐仍需关回 full prefill

早期 #44403 文案写过 bounded replay 暂不支持 prompt logprobs，v0.5.23 实际已经合入了 [#44850](https://github.com/sgl-project/sglang/pull/44850)：读 prompt 行的请求会在后段保留 whole extend，并恢复这些行的普通滑窗；尾部超出图容量就切到 eager。对应 tag 的代码已实现这条分支。[后端逻辑](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/srt/layers/attention/deepseek_v4_backend.py)

接口能返回概率是一回事，rollout 和 trainer 数值对不对齐是另一回事。Release 给的建议很干脆：RL rollout 若需要 logprobs 对齐训练端，显式加 `--no-enable-decoder-swa-bounded-replay` 保住 full prefill；关掉之后，再去排查量化、attention backend 和采样带来的差异。

### DeepSeek 官方 codec 改了客户端协议细节

DeepSeek-V4/V4.1 chat 现改用 `deepseek-recipe` 0.2.0 编码；配好对应的 DeepSeek reasoning/tool-call parser 后，输出也走官方实现解析。判断现行行为时，直接看最终的 [serving adapter](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/srt/entrypoints/openai/serving_deepseek_recipe.py) 比翻中途 PR 的实验开关描述靠谱。

客户端回归清单有六项：

- 流式工具参数从整段变成增量片段，首片段的 `arguments` 可能为空，客户端要按工具调用索引拼完整再解析 JSON。
- tool-call ID 换成官方格式。
- `developer` 消息按 system 渲染。
- V4 数字型 `reasoning_effort` 返回 400。
- `tools` 和 `continue_final_message` 同传返回 400。
- 原生 `/parse_function_call` 可能吐出不在传入 `tools` 里的调用，并标成 `tool_index=-1`。

这些改动直击 agent 的工具分发和历史回放。建议应用层继续守住自己的工具白名单和参数校验，解析器只负责拆格式。另外 Release 提到 `sgl-router` 和 `sglang-server` 暂时保留 Rust parser，网关各入口都要逐一回归。[编码 PR](https://github.com/sgl-project/sglang/pull/45315)、[输出解析 PR](https://github.com/sgl-project/sglang/pull/45907)、[原生端点 PR](https://github.com/sgl-project/sglang/pull/46219)

### PD 升级必须对齐两端 KV layout

受支持的 SM100/SM103 配置上，DeepSeek-V4.1 的 PD 两端默认切到了 MegaAttention。FlashMLA 和 MegaAttention 的 KV 排布不同，dtype 一致也互读不了。

[#45075](https://github.com/sgl-project/sglang/pull/45075) 把 KV layout 加进了握手，decode 发现不匹配直接报错。旧 decode 解析不了新增字段，升级时 prefill 和 decode 得成对换。想继续留用 FlashMLA，就按发布说明在两端同时显式传 `--dsv4-attn-backend flashmla`；跨硬件配对时尤其要核对这一项。

聚合服务走的是另一套默认值。MegaAttention 的 64-head tile 在 attention TP 分片后容易产生填充开销，[#46263](https://github.com/sgl-project/sglang/pull/46263) 因此让相关聚合配置继续默认 FlashMLA。该 PR 还点出一个缓存坑：不同 layout 的服务共享 HiCache 时，所述存储 key 没把 layout 编进去。上线前务必检查缓存隔离策略，别让同名模型串读旧缓存。

## 五、怎么把这一版落成可验证的生产收益

主线之外，还有两项改动适合放进部署清单。一是 FlashInfer CUTLASS MoE 把 autotune 范围对齐了 prefill 尺寸，H200 上部分模型的 8K TTFT 自报下降 30%–58%，代价是冷启动变长、需要额外工作缓冲区；[#43363](https://github.com/sgl-project/sglang/pull/43363) 专门区分了新启动基线和已服务过流量的基线，点出了旧版 tactic 状态对比较分母的影响。

二是新 plan-driven LoRA 引擎推进了 FP8、NVFP4 量化 MoE 的 adapter 服务。这是一个需要显式开启的新路径，合并 PR 自身没跑独立的新 benchmark。接入前我会把目标模型、provider、adapter 路由和图捕获打包跑通一遍，再决定覆盖哪些量化格式和后端。[#45892](https://github.com/sgl-project/sglang/pull/45892)

给现有线上服务做评估，我会按这四步走：

1. **先钉死语义。** 固定 checkpoint、tokenizer、完整启动参数和依赖版本，记下解析后的实际 backend（别只留脚本里的 `auto`）。拿同一批请求核对 prompt token IDs、工具流、停止条件和 usage。
2. **再拆性能变量。** 把 replay、tail graphs、插件和主机优化逐个打开量差值，固定冷/热 cache、输入/输出长度、并发和真实接受长度。至少同时采集 TTFT、ITL/TPOT、吞吐和峰值内存。
3. **单测训练契约。** RL rollout 场景专门验 logprob 对齐、策略权重更新和派生状态重建，这几项没法用答案准确率代替。
4. **摸清部署边界。** 过一遍 PD 新旧版本组合、两端 KV layout、持久缓存隔离、冷启动预热时长，以及目标最大上下文与并发下的稳定性。

SGLang v0.5.23 的工程落点很扎实：长上下文靠有边界的后段重算砍计算量，小批量解码靠融合与主机优化挤缝隙，MoE 靠路由局部性省权重搬运。真正能沉淀下来的收益，都带着明确的配置、质量和生命周期边界——把边界摸清楚，比搬运一个最大的加速倍数更管用。
