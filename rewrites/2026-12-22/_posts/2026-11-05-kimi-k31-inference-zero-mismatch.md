---
layout: post
title: "Kimi K3.1 Pro 与 zero-mismatch：把推理做快，也把训练对齐到推理引擎"
date: 2026-11-05T10:00:00+08:00
summary: "拆解 Kimi K3.1 Pro 的推理优化与 RL 对齐工程：从 DSA 稀疏注意力、混合缓存与并行切分，到批不变 KDA、有序归约、LoRA 同步和失配诊断，并按固定源码与 Day-0 PR 梳理 vLLM、verl、Megatron、SGLang 和 Miles 各自的交付状态。"
last_modified_at: "2026-12-22"
section: explainer
label: "推理与强化学习"
tags: [Kimi, vLLM, 稀疏注意力, 强化学习, zero-mismatch, LoRA]
demo: false
sources:
  - title: "vLLM：Kimi K3.1 Pro Day-0 支持，2026-11-04"
    url: "https://vllm.ai/blog/2026-11-04-kimi-k31-pro"
  - title: "zero-mismatch K3.1 案例与实验结果，固定版本"
    url: "https://github.com/Inferact/zero-mismatch-rl/blob/abdcc241b847fc97da03e5fc05bc7c897a795de2/cases/kimi-k3.1/README.md"
  - title: "verl K3.1 训练配方，固定版本"
    url: "https://github.com/Inferact/zero-mismatch-rl/blob/4a177e27f6714942af695ab6de938aa55f540679/examples/grpo_trainer/run_k31_true_on_policy_preview_megatron.sh"
  - title: "vLLM K3.1 数值对齐实现，固定版本"
    url: "https://github.com/Inferact/zero-mismatch-rl/tree/5735778f43f7d94108d432706dc5b17765bf723a"
  - title: "Megatron K3.1 训练实现，固定版本"
    url: "https://github.com/Inferact/zero-mismatch-rl/tree/8dd1d2bcb8561380c0341391ecd5d1bda9a55380"
  - title: "debugging-mismatch 公开诊断指南，固定版本"
    url: "https://github.com/Inferact/zero-mismatch-rl/tree/abdcc241b847fc97da03e5fc05bc7c897a795de2/skill/guides/debugging-mismatch"
  - title: "vLLM K3.1 Pro GPU 模型适配 PR #65685"
    url: "https://github.com/vllm-project/vllm/pull/65685"
  - title: "SGLang K3.1 Pro cookbook，固定版本"
    url: "https://github.com/sgl-project/sglang/blob/bf40ca98f4287347ec8d19662aa390eacc253a1e/docs/cookbook/autoregressive/Moonshotai/Kimi-K3.1-Pro.mdx"
  - title: "Miles 模型适配与 LoRA RL 配方 PR"
    url: "https://github.com/radixark/miles/pull/4667"
---

Kimi K3.1 Pro 这次发布，核心就两条线：推理侧少读数据、少做重复计算；RL 侧让生成轨迹的策略和训练算概率的策略严格对齐。前者定服务成本和首字/解码延迟，后者定训练信号可不可信。

两条线最后撞在同一个地方：kernel。矩阵乘法、缓存量化、专家归约和线性注意力怎么排布，既决定了跑多快，也决定了浮点算出来的概率是多少。权重相同，只是对齐的起点。

本文基于 2026 年 11 月 4 日的 [vLLM 发布文章](https://vllm.ai/blog/2026-11-04-kimi-k31-pro)，以及 11 月 5 日拉取的 Inferact 开源案例和固定源码。实验数字全部引自原项目报告，简化公式推导和工程判断会在文内直接标明。文章聚焦 K3.1 Pro 的推理与 LoRA RL 工程。

## 一、先画一张系统地图

看这套架构，第一步要把三种“稀疏”拆开。混在一起聊，后面一定会算错账。

| 结构 | 在系统里干什么 | 容易踩的认知坑 |
|---|---|---|
| KDA 线性注意力 | 用递推状态承载历史信息 | 递推在数学上等价，换个 kernel 算出的浮点结果照样不同 |
| MLA 加 DSA 索引 | 先筛出历史位置，再去读对应 latent | 索引器仍要扫全历史，计算量依然随上下文长度增长 |
| MoE | 每个 token 只激活部分专家 | 活跃计算少了，全部专家权重照样得驻留显存并参与调度 |

按 vLLM 博客公布的规格，模型共 93 层：69 层 KDA、24 层 MLA，MLA 层挂了 top-2048 的 DSA 索引；总参数 2.8T、激活参数 104B；896 个专家里每 token 激活 16 个，支持 1M 上下文。[架构与公开数据](https://vllm.ai/blog/2026-11-04-kimi-k31-pro#whats-new-in-kimi-k31-pro)

落到工程上，服务栈得同时管好三样东西：逐 token 的历史缓存、逐请求的递推状态、分布式专家权重。单换一个更快的注意力 kernel，整网收益会被另外两样和通信摊薄。

## 二、稀疏注意力省的是每步读多少历史

### 2.1 先用小索引筛一遍，到底省了多少带宽

长上下文 decode 时，每个新 query 都要读历史。每步都搬全量 latent，历史越长，显存带宽越早打满。DSA 把读取拆成两级：先扫一遍小 key 做初筛，再只读入选位置的完整 latent。

省带宽靠的是两个宽度之间的落差。按发布材料的 FP8 格式，带 scale 的索引 key 是 132 字节，MLA latent 是 576 字节，最多选 2,048 个位置。设历史长度为 N，忽略输出、元数据和缓存重用，单个注意力层的简化读取模型是：

```text
稠密 MLA：576 × N
DSA：    132 × N + 576 × min(N, 2048)

当 N ≥ 2048：
DSA / 稠密 MLA ≈ 132/576 + 2048/N
               ≈ 22.92% + 2048/N
```

上下文足够长时，这个比值趋近 23%。把 22.92% 取倒数是 4.36 倍，但那只是单层 FP8 读取字节数的理论比例；整网跑起来，索引打分、top-k、稀疏 gather、MoE、KDA、通信和调度全都要花时间。[字节口径与机制](https://vllm.ai/blog/2026-11-04-kimi-k31-pro#sparse-attention-in-k31-pro)

这条公式直接给出两个部署结论：短上下文时，固定 `top-2048` 带来的 full latent 读取占比很高，稀疏优势发挥不出来；超长上下文时，`132 × N` 的索引扫描本身变成一条实打实的线性开销。指望挂个稀疏注意力就通吃所有长度的延迟，不太现实。

### 2.2 “exact”到底跟谁对齐

谈精确性时，至少得分清两层：

- 选中集合上的注意力：算出来的是这个稀疏模型本身定义的精确注意力。
- 分布式 top-k 合并：与对同一组索引分数做全局 top-k 的结果一致。

这两层描述的都是稀疏注意力自身的一致性，和稠密全量注意力不是一回事。DSA 本来就是模型训出来的筛选机制，量化索引 key 也会改动分数排序和入选集合。迁移量化格式后，我会把生成质量和路由稳定性一起测，光确认 kernel 没报错远远不够。

## 三、容量和带宽是两笔账

加了索引之后有个反直觉的结果：每步读的字节少了，常驻显存反而可能变多。latent 还在原地，旁边又多存了一整条历史索引。

看长上下文系统，我习惯把资源分成三本账：

1. 持久状态账：模型权重、所有活跃请求的 KV、KDA 递推状态。
2. 工作区账：prefill、通信、量化和 CUDA graph 的临时与预留显存。
3. 传输账：每个生成步读写多少字节，跨 GPU、跨 prefill/decode 实例搬多少字节。

省第三本账（带宽），未必省第一本账（容量）；给通信多划一块工作区，甚至会挤掉一点可缓存 token 数来换更低延迟。只盯“模型显存占用”一个数，这些取舍全会被抹平。

### 3.1 混合缓存为什么要重做布局

逐 token 的 MLA latent、索引 key 和逐请求的 KDA 状态，体积各不相同。硬塞进统一的大页，小对象会被 padding 浪费；拆开各自管，调度和跨节点搬运又会碎片化。

发布方案按 block 打包多种状态，把物理分配单元和 kernel 看到的逻辑页解耦：分配器只管连续块，计算入口按映射取各自的地址。分离部署时，这也方便把 P/D 传输合并成一次。[缓存布局](https://vllm.ai/blog/2026-11-04-kimi-k31-pro#a-kv-cache-for-three-kinds-of-state)

在混合模型里，缓存早就不是 attention 的私有实现，而是调度、前缀复用、抢占恢复和跨实例搬运共用的底层接口。每加一种递推状态或换一次量化格式，这条生命周期都得从头过一遍。

### 3.2 “能塞下几个 1M 请求”测的是预算，不是并发速度

原文的[容量交互图](https://vllm.ai/blog-assets/interactive_pages/kimi-k31-kv-capacity.html)用的是 8×GB300、dummy weights、`max-model-len=1M`、`max-num-seqs=64`。图里的 “contexts fit” 是用引擎报出的 KV token 容量直接除以上下文长度算出来的，实际并发还会另受 `max-num-seqs` 封顶。

这个数衡量的是缓存预算能装多少历史。真要上生产，容量验收得换成最终配置，带上真实权重加载、工作区、请求长度分布、KDA 状态、前缀共享和碎片一起看；并发速度则要单独跑延迟和吞吐压测。

## 四、并行的核心：省下来的计算别又吐给通信

### 4.1 Prefill 为什么要按 token 切，而不是按 head

MLA 的 latent 由多个 head 共享。按 head 切分时，每张卡分到的 head 变少了，却仍要把整份历史重复读一遍，卡数加倍，这部分开销几乎摊不薄；再叠加重复执行的索引器，浪费更刺眼。

改成按 token 切分后，每张卡处理一段 query 位置和完整的 head 集合，算完再把结果倒回后续模块需要的布局。代价是两次布局交换，换掉的是多份重复读取和重复索引。因果注意力里不同 query 位置看到的历史长度不同，切分时还得做负载均衡。

这背后是个挺通用的工程原则：模型内部的并行布局不用从头锁到尾。两个子模块各偏爱一种布局时，只要省下的计算盖得过转换通信，切一下就赚，用不着迷信某一个并行策略的名字。

在 8×GB300、真实权重、单请求、340K prompt 的测试下，原文报告 token-sharded prefill 把 TTFT 从 15.89 秒降到 9.42 秒，节省超过 40%。这是端到端首字延迟，量纲和后面的单层 attention 微基准不同。[测试条件](https://vllm.ai/blog/2026-11-04-kimi-k31-pro#prefill-shard-the-attention-by-token-not-by-head)

### 4.2 DCP 把历史拆开后，全局 top-k 成了新麻烦

KV 按 token 摊到多张卡后，每张卡只看得到自己手里那一截历史。稀疏注意力需要全局 top-k，局部排完名还得合并。

省通信的常见做法是先交换少量候选，再检测有没有漏掉本该入选的位置，漏了就补发。核心约束很硬：平均少传通信，最坏情况下也得保住正确集合，不然稀疏筛选本身会被通信近似改写。vLLM 的方案在这里保留了检测与补发。

权衡也很直观：历史分片榨干了多卡显存容量，但每层多了一轮跨卡协作。低并发、显存本身富余的业务，这笔通信未必值。选型时把 TP 和 DCP 拉到一张表里，同时看容量、TPOT 和尾延迟。

原文给出的 4.1–4.3 倍 DCP prefill 加速测的是单个注意力层；fused decode 则在 DCP8、32K 上下文、单并发下报告 TPOT 从 11.48 ms 降到 5.96 ms，接近减半。两者测的是不同阶段和不同口径，各自独立看。[DCP 与 decode 数据](https://vllm.ai/blog/2026-11-04-kimi-k31-pro#long-context-decode-context-parallelism-with-a-sparse-indexer)

### 4.3 投机解码和 AgentX 曲线要拆开读

投机解码是用便宜草稿模型提出候选，让大模型批量验证，省掉串行前向。净赚多少，由接受长度、验证成本、batch 大小和请求长度共同决定，不只看 draft token 个数。

发布材料里，DSpark preview 在 GSM8K、temperature 1.0、top-p 0.95、7 个 draft token 下报出平均接受长度 4.597，在 8×GB300、TP8、batch 1 上带来约 3 倍 decode 加速。

AgentX 那张前沿图用的则是 synthetic acceptance length——也就是把接受率固定成输入参数，去扫服务系统的性能前沿。图上还分开了“每用户速度”和“每 GPU 总吞吐”，最快交互点和最高吞吐点落在不同配置上；原图里的 `total tokens/s` 指的是总工作负载吞吐，阅读时别跟纯输出生成速度混为一谈。[DSpark 与 AgentX 原始说明](https://vllm.ai/blog/2026-11-04-kimi-k31-pro#speculative-decoding-with-dspark)

看这组数据，我会把真实采样接受率和调度前沿曲线分开读；真要做容量和成本决策，再拉同一批真实业务请求做联合测量。

## 五、zero-mismatch 到底在消什么

### 5.1 权重一样，算出来的策略也会漂

RL rollout 引擎按当前策略采样回答，顺手存下生成 token 的 log-prob；训练器拿同一条轨迹重算概率，构建策略更新。

照理说，同一版权重、同一个 token 前缀，两边算出来的概率应该分毫不差。现实里完全不是这样：推理侧逐 token 解码、连续批处理、读量化 KV；训练侧整段序列打包成大矩阵，走另一套 attention 和归约 kernel。浮点加法不满足结合律，算序一变，尾数就飘。

碰上 MoE 和 DSA，误差还会跨过离散 top-k 的悬崖。两个挨得很近的分数一旦换位，选中的专家或历史位置就变了。尾数差一点，后面的计算路径直接分叉。

记同一前缀上 rollout 给的行为概率为 `p_rollout`，训练器用同一版旧权重重算得到 `p_train_old`，最直接的体检指标是：

```text
数值失配：Δ = log p_train_old − log p_rollout
对应比值：exp(Δ)

理想对齐：Δ = 0，因此比值 = 1
```

只要 Δ 非零，训练器看到的策略差异里就掺进了执行引擎的噪声，不全是策略学习本身。zero-mismatch 要干掉的就是这部分执行差。至于异步 rollout 用旧权重带来的策略陈旧（policy staleness），是另一码事——policy version 本身不一致时，得靠版本对齐或离策略校正，数值一致管不到那儿。

### 5.2 四个“零”别混着读

1. 同一权重、同一轨迹下 rollout/trainer 数值失配为零：这是本次工作的核心主张。
2. 新策略与旧策略差异为零：更新之后真成这样，说明策略根本没学动。
3. 策略与 reference model 的 KL 为零：这是另一对比较对象和约束。
4. 全词表概率分布的数学 KL 严格为零：采样 token 的运行日志覆盖的只是已采样位置，查不到全词表。

所以，博客摘要里写的“PPO KL 为零”，结合正文和代码应该读成该次运行里的 rollout/trainer 对齐指标。优化器更新照样会推开策略差异，更新幅度依然要靠算法控制。[案例与配方](https://github.com/Inferact/zero-mismatch-rl/blob/abdcc241b847fc97da03e5fc05bc7c897a795de2/cases/kimi-k3.1/README.md)

## 六、源码里的硬活：让训练前向直接复用推理的数值定义

这比“两边锁同一个随机种子”重得多。它约束的是每个 token 的计算表达式、量化落点、归约顺序、LoRA 合并方式，以及不同执行形状下的 kernel 行为。

### 6.1 最难啃的是 KDA

线性注意力平时有两条高速路径：prefill 分块并行，decode 逐 token 递推。实数域上它们等价，到了浮点里，舍入和累加顺序全不一样，很难逐 bit 对齐。混批更棘手：同一个 decode token 只要被调度塞进另一条执行路径，算出来的概率就会受别的请求牵连。

CF-BI 的办法是给两条路径签同一份行级计算契约：每个位置都依赖 chunk 入口状态和它前面的行；prefill 批量算这些行，decode 算新来的那一行，但遵循同一套运算顺序。代价是系统除最终递推状态外，还得额外保存开放 chunk 所需的行缓存与位置。

这里有个值得记一笔的版本差异：案例 README 和早期设计文档里写的还是 64-token chunk，但固定提交里的 `k31_kda_cfbi.py` 默认已经是 contract v6、16-token chunk，每个 head 挂一块 FP32 `[17][256]` 行缓存，v5 要靠环境变量显式切。下面按固定提交的默认实现说明。[当前 KDA runtime](https://github.com/Inferact/zero-mismatch-rl/blob/5735778f43f7d94108d432706dc5b17765bf723a/vllm/models/kimi_k3/nvidia/k31_kda_cfbi.py)、[v6 CUDA 实现](https://github.com/Inferact/zero-mismatch-rl/blob/5735778f43f7d94108d432706dc5b17765bf723a/csrc/k31/kda/kda_cfbi_v6.cu)

设计开销很实在：更多状态要分配、拷贝、恢复。动前缀缓存边界或者改权重同步逻辑时，这些状态都要一起兜住，确定性和缓存管理是绑死的。

### 6.2 TP/EP 变了，求和顺序也得锁死

张量并行把矩阵乘法拆给多张卡，再把局部和拼回去。换一个 TP 切法，如果分块和加法树跟着变，低精度舍入结果就会变。只做到“固定拓扑内每次跑一样”还不够——训练和推理经常不在同一套拓扑上。

`k31_tp_ordered.py` 的做法是按全局 chunk 顺序合并行并行输出，中间累加用 FP32，在约定位置统一舍入回 BF16，把“在哪张卡上算”和“按什么顺序加”彻底拆开。[TP ordered 实现](https://github.com/Inferact/zero-mismatch-rl/blob/5735778f43f7d94108d432706dc5b17765bf723a/vllm/distributed/device_communicators/k31_tp_ordered.py)

MoE 同理，必须锁死专家输出的组合顺序。专家放哪张卡是部署的事，但不能让部署拓扑左右求和顺序。对齐方案把这些数值约定直接写进推理和训练共用的前向里，而不是在输出端糊一个容差。

### 6.3 LoRA 同步远不止搬两个矩阵

这套配方冻结基座，只训 adapter，每次更新完把 adapter 同步给常驻 rollout 引擎。真要逐 bit 对上，只查 A、B 同名同值远不够，还得核对：`alpha/r` 在哪一步乘、何时转 BF16、基座和增量先相加还是先舍入，以及跨专家共享的 adapter 参数怎么归约梯度。

举个最直观的例子：`round(base + delta)` 通常不同于 `round(base) + round(delta)`；先把 scaling 乘进高精度 B 再降精度，也不同于先降精度再乘 scaling。纸上写出来像同一个式子，逐 bit 校验时就是两个算法。[训练线性层与 LoRA](https://github.com/Inferact/zero-mismatch-rl/blob/8dd1d2bcb8561380c0341391ecd5d1bda9a55380/experimental/lite/megatron/lite/model/k31/vllm/primitive/linear.py)

发布口径里的“whole-model LoRA”，意思是 adapter 大范围覆盖了注意力投影和全部专家，2.8T 基座权重保持冻结，离散索引等路径也在冻结边界内。[训练配方的 LoRA targets](https://github.com/Inferact/zero-mismatch-rl/blob/4a177e27f6714942af695ab6de938aa55f540679/examples/grpo_trainer/run_k31_true_on_policy_preview_megatron.sh)

### 6.4 锁完模型还得锁环境

配方把 `VLLM_BATCH_INVARIANT=1` 跟指定的 KV dtype、attention/top-k 后端、工作区和运行时环境绑在一起校验。镜像安装脚本会记录文件清单和哈希，确认装依赖没把关键文件覆盖掉；启动时再核查每个 Ray GPU 节点实际 import 进来的包是不是同一套。

思路很清醒：单靠一个环境变量兜不住，训练和 rollout 只要不小心装串了一个小版本，数值契约在第一步训练前就破了。[镜像定义](https://github.com/Inferact/zero-mismatch-rl/blob/4a177e27f6714942af695ab6de938aa55f540679/docker/Dockerfile.k31_true_on_policy_preview)、[安装校验](https://github.com/Inferact/zero-mismatch-rl/blob/4a177e27f6714942af695ab6de938aa55f540679/docker/k31/install_k31.sh)

## 七、别漏掉反向：前向对齐了，梯度还是代理的

翻源码最值得提醒同行的，其实是标题没写出来的这一层。

Megatron 侧的 `primitive/kda.py` 写得很明白：CF-BI 没有专用 backward kernel。前向走 rollout 的计算路径；反向重算 FLA `chunk_kda` 的可微函数图，拿它的 vector-Jacobian product 往回传梯度。代码自己把它叫作相邻函数的 straight-through 梯度。

所以系统同时处于两种状态：

- 前向：rollout 和 trainer 算出的 token log-prob 逐 bit 相等。
- 反向：部分算子走近似代理梯度，跳过了实际的舍入、量化和离散选择步骤的精确求导。

低精度训练里用代理梯度很常见，关键是验收要分两笔做：一笔验前向概率一致，一笔验反向梯度质量。源文件里附带了特定梯度测试的误差数据，拉长训练步数、换数据分布和配置后，还得另补验证。[KDA autograd 实现与边界](https://github.com/Inferact/zero-mismatch-rl/blob/8dd1d2bcb8561380c0341391ecd5d1bda9a55380/experimental/lite/megatron/lite/model/k31/vllm/primitive/kda.py)

顺手提一句：zero-mismatch 消的是系统执行误差这一大块；奖励噪声、数据偏差、优势估计方差、过大的策略更新这些 RL 老问题，还得靠训练算法自己解。

## 八、实验跑通了什么，还有哪些没补齐

### 8.1 已经拿得出手的数字

[固定案例 README](https://github.com/Inferact/zero-mismatch-rl/blob/abdcc241b847fc97da03e5fc05bc7c897a795de2/cases/kimi-k3.1/README.md) 报告：在 4 节点 × 4 张 GB300、rank-32 LoRA、100 个 DAPO 训练步里，rollout/trainer 的 log-prob mismatch 每一步都是零；AIME 2024/2025/2026 的 mean@8 从 0.451 涨到 0.664，pass@8 从 0.633 涨到 0.867。训练侧是 Megatron/mLite 加 verl，rollout 是 vLLM。

这证明对齐路径能跑通真实长训，而且评测分实实在在涨上去了。至于涨分里有多少是 zero-mismatch 贡献的，还需要补一套同数据、同种子、同预算、同 adapter 初值和评测规则的对照实验，顺便把波动区间报出来。

读配置时还要留个心眼：README 的通用支持配置里 rollout 写的是 TP8/EP8，而 100 步实验那一行硬件写的是 DP16/EP16。两边分别对应各自实验，复现时别跟后面的成本表混拼。

### 8.2 一致性要交速度税

案例 README 测了 BI on/off 对照：同一镜像和配方，每个请求都带 LoRA，rollout 是 4 个 GB300 节点上的两个 TP8/EP8 副本：

| 比较项 | BI off | BI on | 项目报告变化 |
|---|---:|---:|---:|
| RL 第 1 步 rollout，显存利用率 0.87 | 353 秒 | 412 秒 | 耗时增加约 17% |
| RL 第 1 步整体耗时 | 1,330 秒 | 1,525 秒 | 耗时增加约 15% |
| 带 LoRA serving，利用率 0.90、并发 128 | 1,708 token/s | 1,543 token/s | 吞吐降低约 9.7% |

读这张表时注意两点：前两行测的是第 1 步耗时（不是 100 步均值），第三行是独立的 serving 场景，开销比例会随 workload 浮动。案例还提到，换到另一档显存利用率后，BI off 的 CUDA graph 占用挤了可用 KV，速度对比会变，README 注明根因还在测量中。[成本表与说明](https://github.com/Inferact/zero-mismatch-rl/blob/abdcc241b847fc97da03e5fc05bc7c897a795de2/cases/kimi-k3.1/README.md)

对训练团队而言，更实在的指标是“打到目标质量的总 GPU 小时数”，而不止一轮 rollout 的 token/s。对齐确实可能省掉排障、重跑和 off-policy 补偿的开销，不过目前公开数据还算不出通用的净收益。

### 8.3 公开代码离“拉下来就用”还有距离

项目明确写了，这三个代码分支只是工作树的单提交快照，还没整理成能干净 cherry-pick 到任意上游版本的补丁集。打 Docker 镜像得对上基镜像和 vLLM、Megatron、verl 的源码版本；当前 KDA kernel 的构建目标包含 `sm_100a/sm_103a`。另外，案例里的 CP=2 目前只跑过与 CP=1 的逐 bit 微基准对照，还没上过 RL 训练。

把工程能力拆开看最清楚：推理能跑、最快服务路径、批不变路径、训练反向支持——这是四件独立的事，上哪种硬件就得逐项核实这四项。

## 九、Day-0 适配到底交到了哪一步

发布日喊一句“Day-0 支持”，背后可能是完全不同的交付水位：模型注册刚合入、专用镜像已推、性能路径还在预览分支、训练脚本在 Draft PR、或者某个后端得源码编译。Day-0 是时间表，不是成熟度认证。

以下仓库和 PR 状态拍自 2026-11-05 02:05 UTC（北京时间 10:05）的公开快照。正文讨论的对象是 Kimi K3.1 Pro；其他仓库若用了“Kimi-K3.1”简称，保留原名，具体范围看其 checkpoint 和架构说明。

### 9.1 第一关：把 checkpoint 读对

以 [vllm-torchtpu #2775](https://github.com/vllm-project/vllm-torchtpu/pull/2775) 为例，老版 K3 路径会把 MLA 层建造成 dense attention，压根没有 K3.1 indexer 权重的模块。适配远远不止多注册一个名字，至少得做完四件事：

- 识别新的 config 和 `dsa_config`，在指定层建出稀疏 MLA。
- 注册模型类，映射 `indexer.wk`、`indexer.weights_proj` 等 checkpoint 张量。
- 保住 K3 的聊天模板渲染和工具调用 token 语义，防止 logits 算对了、接口却吐错格式。
- 在开始加载几 TB 权重之前，先把不支持的配置拦在门外。

这是 Day-0 最基础、也最容易被性能数字盖过去的活：权重读对、架构搭对、输入输出协议对。这三项歪了一项，后面的吞吐数字就失真了。

### 9.2 vLLM：把新结构塞进整套服务栈

vLLM 的硬活不只是写了 DSA kernel，而是把它缝进了混合缓存、前缀复用、并行策略和投机验证。前面拆过的 packed cache、token-sharded prefill、DCP 和 fused decode，分别盯住了分配、重复计算、容量扩展和低延迟这四个痛点。

GPU 主线的模型适配 [vLLM #65685](https://github.com/vllm-project/vllm/pull/65685) 建于 11 月 4 日 15:35:36 UTC，快照时仍处于 Open。[官方 recipe 源码](https://github.com/vllm-project/vllm/blob/7ecc83a9877552a5f4be31c133ab8502dd40f50e/recipes/models/moonshotai/Kimi-K3.1-Pro.yaml) 标了 `nightly_required`、禁了 pip 安装，注明支持还没进 wheel；目前靠专用镜像交付，NVIDIA 是 `vllm/vllm-openai:kimi-k31`，AMD 是 `vllm/vllm-openai-rocm:kimi-k31`。页面上标着最低版本 0.34.0，但实际安装仍要走专用镜像。

recipe 也把低延迟路径锁死了特定 TP/DCP 布局，写清了 NVFP4 KV 和独立索引精度，并按硬件生成不同启动命令。博客里讲的各项优化有明确组合约束，这份可执行 recipe 本身就是交付的一部分。

跨硬件更不是把 CUDA kernel 换个后端重编。TPU PR 得理顺统一缓存池和 per-layer 数组的关系，保住共享 block id 在 prefix-cache copy-on-write 时的正确拷贝，还得单独给 DSpark draft 预留 dense MLA 缓存预算——核心是把状态生命周期补齐。

快照时，TPU 模型 PR 和 [vLLM recipe #65725](https://github.com/vllm-project/vllm/pull/65725) 都还是 Open。后者写明了当时没有正式发行或公开镜像，得源码安装，只支持 text-only；DSpark 和 DCP 互斥，异步投机调度依赖另一个 PR，P/D 分离暂不支持。顺带一提，博客和 recipe 对 TPU slice 的芯片计数表述略有出入，做跨平台每芯片效率折算前最好先核实。

### 9.3 verl、Megatron 和 vLLM 的三方分工

zero-mismatch 把对齐工程拆给了三个专用分支：

| 角色 | 具体工作 | 关键约束 |
|---|---|---|
| vLLM 专用分支 | 批不变 KDA、固定顺序归约、LoRA-aware kernel、可给训练复用的前向 | 切回普通最快 serving 路径就会打破原数值契约 |
| Megatron/mLite 专用分支 | 把推理前向包成训练模块、补可微反向、管 PP/EP、checkpoint 和 adapter 布局 | 前向一致性和代理梯度质量分开验收 |
| verl 专用分支 | 编排 rollout、评分、更新和 adapter 同步，校验配置与各节点包来源 | 配方、模型、镜像、拓扑必须成套匹配 |

这三份代码都来自 Inferact/zero-mismatch-rl 的专用工作树快照，不在 `vllm-project/vllm`、`verl-project/verl` 或 NVIDIA Megatron 的上游正式发行里。接进来之后，与上游同步、私有接口变更和构建来源管理都得团队自己兜。

一个挺扎实的工程细节：配方除了 theta0 对齐，还带了 `quick_alignment_test` 和完整的 `aligned` 模式，前者会跑多轮更新与同步校验。这比拿未训练的 adapter 截一张“零误差”图更能压出真实 RL 里的故障。[配方与启动检查](https://github.com/Inferact/zero-mismatch-rl/blob/4a177e27f6714942af695ab6de938aa55f540679/examples/grpo_trainer/run_k31_true_on_policy_preview_megatron.sh)

### 9.4 Miles 走了另一条路线

[Miles #4665](https://github.com/radixark/miles/pull/4665) 文档在 11 月 4 日 21:44:59 UTC 合入了 main，但它依赖的模型实现 [#4666](https://github.com/radixark/miles/pull/4666) 和 W4A16 LoRA 配方 [#4667](https://github.com/radixark/miles/pull/4667) 在快照时还是 Draft。文档要求用 `radixark/miles:kimi-k31` 镜像和 SGLang 的 `sglang-miles-kimi-k31` 专用分支。

里面有三个很值得看的做法：

- 对齐稀疏训练和 rollout 的离散路径。模型 PR 在 MLA 层加了 DSA indexer，支持 replay rollout 选出来的索引；跑 zigzag CP 时，还要把局部 query、gather 回来的 KV 和 replay 索引统一映回全局 packed 坐标。它管住的是“训练到底看了哪些历史位置”。
- 冻结专家保留 MXFP4，免得为训 LoRA 把 2.8T 基座全展开成 BF16。配方保留 `weight_packed/weight_scale`，算专家时现场反量化，训练状态基本只有 BF16 adapter；导出改按模块和 PP stage 流式同步，压低一次性聚合的峰值显存。这招盯的是显存可行性和同步成本。
- 抠工具调用 token 协议。TITO 路径得解决“引擎在工具调用分隔符处停下”和“chat template 闭合整条消息”之间的差异。模板补全差一个 token，rollout 和训练看到的就不是同一段输入，数值对齐无从谈起。

配方列出了 32 H200 和 16 B300 两条路径，不过报告的 log-prob gap 依然非零。Miles 的 replay + 量化 LoRA 适配和 Inferact 的 zero-mismatch 目标有交集，但内核约束和验证指标各算各的。

### 9.5 SGLang：把长会话策略拆成可选配方

固定版本的 [SGLang cookbook 源码](https://github.com/sgl-project/sglang/blob/bf40ca98f4287347ec8d19662aa390eacc253a1e/docs/cookbook/autoregressive/Moonshotai/Kimi-K3.1-Pro.mdx) 要求使用 `kimi-k3.1-day-0` 分支或 `lmsysorg/sglang:dev-kimi-k31-pro` 等专用镜像。按服务形态拆开看，它的设计重点在四处：

- Prefill 和 decode 分开选并行布局。吞吐型 prefill 给出了 PP4×PCP2 和 MegaMoE，decode 则备了 TP8、DCP8 等不同目标的路径，各取所需。
- DFlash2 接上状态恢复。混合 KDA 模型的投机验证得连递推状态一起管，配方要求打开对应的 ReplaySSM；P/D 分离部署时，prefill 和 decode 两端都要跑 draft，因为前者要生成后者读的 draft KV ring。
- HiCache 不只管 MLA KV。KDA 状态的 host slot 可能先卡住前缀命中率，所以 AMD 配方给 host KV 和 KDA 状态分别配了预算，并标明部分 monokernel 路径暂不兼容 HiCache。
- 验证状态细化到每条命令。文档逐条区分了 Verified、验证进行中和未验证；同一套硬件派生的 Playground 配置需单独核验。

再看一眼 GB300 AgentX 的来历：cookbook 里的那组命令是 11 月 3 日调优活动的状态快照，固定了接受长度，镜像由 `9ab3c28176` 加未合并改动打成；文档直接注明它不属于 InferenceX 提交，与公开 dev 镜像的一致性也还没对齐。工程思路很值得借鉴，但快照、路由器和验收状态都不同，拿这些数字跟 vLLM 硬排座次没有意义。

### 9.6 我会怎么看这批 Day-0 工作

比起数支持列表有多长，我更看重模型的新结构有没有真正穿透整条工程链：

```text
config / 权重映射
      ↓
attention 与 MoE 的真实计算
      ↓
KV / 递推状态 / 前缀缓存的生命周期
      ↓
并行、通信、投机验证和调度
      ↓
训练反向、adapter 导出与权重更新
      ↓
功能、质量、数值和性能的分层验收
```

K3.1 的棘手处就在于这六层全耦合在一起。真正决定系统能不能长期跑稳的，往往是权重映射、缓存拷贝、权重更新后重建派生状态、锁死归约顺序、以及让测试真走到目标分支这些苦力活，很少能缩成一个漂亮的加速倍数。

## 十、debugging-mismatch：把“数值不对”变成可定位的 Bug

仓库里的 [debugging-mismatch](https://github.com/Inferact/zero-mismatch-rl/tree/abdcc241b847fc97da03e5fc05bc7c897a795de2/skill/guides/debugging-mismatch) 是一套证据驱动的排障规程。它规定了比较对象、观察边界和排查顺序，治的是“KL 一抖就盲切高精度、乱开确定性开关”的坏习惯。

### 10.1 先切开问题在哪一侧

排障先拆成四组实验：

| 实验组 | 固定什么、改变什么 | 主要回答 |
|---|---|---|
| 推理内部 | 固定输入和权重，比较重复运行、单请求与混合 batch、prefill 与 decode | rollout 是否受调度或执行形状影响 |
| 训练内部 | 同一轨迹同一权重，比较重复计算与不同 packing | 训练前向是否自己就飘 |
| 训练与推理之间 | 固定 token、policy version 和评分定义 | 是否存在跨引擎语义或数值差 |
| scorer | 输入同一份 logits，核对 dtype、temperature、logsumexp、词表分片归约 | 差异是不是出在模型之后的概率计算里 |

这么排能省很多冤枉工。如果两边 logits 一样、log-prob 不同，死磕 attention 精度纯属找错门；如果同一 prompt 的多条回答在共享前缀上就分道扬镳，先查引擎侧执行，别急着怀疑奖励函数。

### 10.2 找最早的语义分歧，别盯着最大误差

指南的套路是先按 block 边界粗扫，再扎进第一个可疑模块，喂相同输入做算子 A/B。比较点语义必须对死：norm 前还是 norm 后、residual 相加之前还是之后、LSE 是自然对数还是 log2。

这里的“bisect”千万别做成机械二分：中间某次舍入可能把差异吃掉，误差并不随层数单调放大。拿到第一个输出不同的算子后，还得回头确认它的输入确实一致，才能把锅扣在它头上。

推荐排查顺序：输入与 mask → 权重及版本 → top-k 等离散路径 → kernel 数值 → 精度契约。遇到 MoE 或稀疏索引，先比选中集合、顺序、tie-break 和 flip rate；路由都分叉了，拿浮点容差去宽慰后面的输出，只会把语义错误掩盖成数值噪声。

### 10.3 消融最怕隐藏联动

关掉 CUDA graph 后误差没了，别急着给 graph 判死刑——这个开关可能顺带改变了 batch、调度、kernel 选择甚至工作区分配。靠谱的归因得固定离线输入与 batch，并用日志或计数器确认待测路径真跑进去了。

另一种常见假阳性是空验证（VACUOUS）：测试吐了个 `max_abs=0`，结果里面一个有效 token 都没有，或者压根没走进目标分支。同样，跨节点初始化成功也只说明进程拉起来了，跨节点传输通不通、带宽正不正常，得真传数据验。

做 bitwise 校验时，保住原始 dtype 直接比位模式。普通浮点相等会把 `+0.0` 和 `-0.0` 判成一样；先做类型转换或者从打印日志还原数值，原始比特就丢了。比较时一并留着 request id、有效 token mask、权重版本和 packing 映射，防止悄悄漏掉样本、只比了个交集。

### 10.4 它给的是规程，不是一键脚本包

`06-artifacts.md` 写得很直白：仓库里没附带通用的 log-prob、逐层 trace 和 replay 比较脚本，文中提到的 `fixed_token_oracle.py`、`rl_source_snapshot.py` 属于外部 companion toolkit。能直接拿来用的是操作规程、实验模板和小段示例，具体框架的采集与比对工具还得自己写。[工具与证据边界](https://github.com/Inferact/zero-mismatch-rl/blob/abdcc241b847fc97da03e5fc05bc7c897a795de2/skill/guides/debugging-mismatch/06-artifacts.md)

指南里也混着历史案例、source audit 和待验的机制猜想，拿来起假设很顺手；至于修复有没有合入上游、哪种 TIS 策略更好，要另外逐项确认。

把这份指南和 K3.1 放在一起看很搭：zero-mismatch 给了一个严格对齐的样本，debugging-mismatch 教你怎样证实或证伪这类主张。它最通用的价值是让差异可复现、可定位、可归因；其他项目完全可以按自己的成本账决定要不要追到逐 bit 一致。

## 十一、自己做验收时，我会查什么

基于前面读到的公开实现，我会把验收拆成下面这份清单：

### 推理验收

1. 锁死版本和格式：模型、adapter、vLLM 和 kernel 依赖版本全部落档，权重、latent、index key 的精度分开记。
2. 拆开看四类指标：长 prompt TTFT、命中前缀后的短追加 TTFT、生成 TPOT、带尾延迟约束的吞吐。
3. 喂真实会话分布：混装长短上下文、前缀共享、持续会话和高并发，顺手盯住抢占和重计算次数。
4. 容量和性能分两轮测：先按真实权重配置摸清可用 KV，再看目标并发下能不能守住延迟 SLA。
5. 投机解码测真实接受率：记下采样参数、draft 版本和分任务的接受长度，别拿 synthetic acceptance 当业务预期。

### RL 对齐验收

1. 同权重同输入起手：统计采样 token log-prob 的非零差数量、最大绝对差和比特一致比例，别让平均值把正负误差抵消掉。
2. 主动搅动 batch 组成：拿同一样本单独跑、混长短序列跑、过 chunked prefill、接续 decode，看数值稳不稳。
3. 跑满状态生命周期：前缀命中、缓存拷贝、抢占恢复、LoRA 加载卸载和多轮更新后全查一遍，首次 adapter 同步成功远远不够。
4. 按部署矩阵测并行：TP/EP/PP/CP 支持哪几组就实测哪几组，别把单个微基准外推给全排列。
5. 单独验梯度：检查有限值、参考梯度误差、共享专家参数归约，以及长跑 reward 和验证集曲线。
6. 最后算总账：在同样目标质量和资源预算下比 BI on/off，别把不同后端、不同缓存容量的差值全算在一个环境变量头上。

## 结语：推理引擎正在变成训练方法的一部分

K3.1 在推理侧做的事情，是围绕长上下文重排数据流和计算量：更窄的索引筛选、贴合混合状态的缓存布局、按模块切并行、压低小 batch 路径开销。

zero-mismatch 再往前走了一步：直接让训练前向服从部署引擎的数值契约。推理实现由此变成了训练所优化策略定义本身的一部分，而不再只是模型训完之后的加速器。

接下来看这条路线成不成熟，盯三个指标就够：前向一致性覆盖到多大范围、代理梯度和长跑训练稳不稳、打到目标质量的总成本划不划算。K3.1 已经提供了一个够硬的工程样本，换模型、换精度、换硬件时，照着这份账本重新取证就行。

### 阅读与复现入口

- [vLLM 原始发布文章与交互图](https://vllm.ai/blog/2026-11-04-kimi-k31-pro)
- [K3.1 案例结果，main 文档固定提交 abdcc241](https://github.com/Inferact/zero-mismatch-rl/blob/abdcc241b847fc97da03e5fc05bc7c897a795de2/cases/kimi-k3.1/README.md)
- [训练配方，verl 固定提交 4a177e27](https://github.com/Inferact/zero-mismatch-rl/blob/4a177e27f6714942af695ab6de938aa55f540679/examples/grpo_trainer/run_k31_true_on_policy_preview_megatron.sh)
- [推理代码，vLLM 固定提交 5735778f](https://github.com/Inferact/zero-mismatch-rl/tree/5735778f43f7d94108d432706dc5b17765bf723a)
- [训练代码，Megatron 固定提交 8dd1d2bc](https://github.com/Inferact/zero-mismatch-rl/tree/8dd1d2bcb8561380c0341391ecd5d1bda9a55380)
