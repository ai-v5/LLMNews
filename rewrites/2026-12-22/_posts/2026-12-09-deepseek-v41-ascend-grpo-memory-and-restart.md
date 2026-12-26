---
title: "64 张昇腾卡跑 DeepSeek-V4.1-Flash：显存怎么省下来的，为什么还不能续跑"
date: 2026-12-09T05:36:00+08:00
summary: "拆解 100 步共置 GRPO 配方：文档打包、模型内 CP4、词表分块和 Adam 状态交换各省了什么，成本挪去了哪里，以及为何禁用了检查点。"
last_modified_at: "2026-12-22"
section: explainer
label: "训练系统"
tags: [DeepSeek, 昇腾, GRPO, 强化学习]
demo: false
sources:
  - title: "verl PR #9104：公开验证"
    url: "https://github.com/verl-project/verl/pull/9104"
  - title: "固定版本：作业脚本"
    url: "https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/examples/ascend_extras/grpo_trainer/run_deepseek_v4_1_flash_fsdp_turbo.sh"
  - title: "固定版本：训练引擎"
    url: "https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/verl/workers/engine/fsdp/fsdp_turbo_dsv41_impl.py"
  - title: "固定版本：优化器"
    url: "https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/verl/workers/engine/fsdp/utils/dsv41_swap_optim.py"
---

verl PR #9104 把 DeepSeek-V4.1-Flash 的训练和生成塞进了同一批 64 张昇腾卡，作者报告跑通了 100 步 GRPO。这套配方最值得拆的是两件事：显存到底怎么省出来的，以及它为什么在续跑这一关主动踩了刹车。以下分析基于该 PR 的 `b971505a` 提交（PR 尚未合并），100 步运行结果出自作者报告。代码明确关掉了训练检查点，所以更该把它看作一份配置具体的短跑样本；想拿去长期值守训练，还差关键拼图。

## 一、64 卡里为何同时出现两组 64 rank

| 维度 | 公开 PR 或脚本里的配置 | 读数时的关键边界 |
| --- | --- | --- |
| 物理部署 | 4 台 × 16 颗昇腾芯片，共 64 颗；训练和 rollout 共置 | 两组 64 rank 共用同一批机器，算卡时按 64 卡算 |
| 训练进程 | 启动脚本默认 FSDP 64、TP 1、EP 64，另配 KV-AllGather CP4 | 这些并行维度重叠在同一批卡上，物理通信拓扑在脚本之外 |
| 生成进程 | vLLM 默认 TP 8 × DP 8、EP 64，跑在同一批芯片上 | 这是 rollout 侧的切法，独立于训练侧并行配置 |
| 作业负载 | 作者报告 DAPO-Math-17K、训练批量 64、回复上限 6,144 token、跑完 100 步。脚本默认提示上限 2,048、每提示采样 8 次 | 6,144 单指单条回复的生成预算（模型上下文上限和实测最长回复另算）；各上限相乘只算得出 token 数的上界 |
| 验证范围 | 作者称步时和损失与内部参考一致 | 公开信息里缺绝对步时、完整曲线、卡时和峰值显存，算 MFU 或跨框架比速度还缺这些数据 |

这里说的共置，是训练和生成分时复用一池硬件。衡量效率，得把采样、参考模型算 log-prob、actor 更新、权重刷新四段拆开计时，盯住哪几段重叠、哪几张卡在空等。哪怕只看步时，也建议把生成 token 数和真正参与 loss 的 token 数并排报出来。

参考：[PR 验证说明](https://github.com/verl-project/verl/pull/9104) · [固定版本启动脚本](https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/examples/ascend_extras/grpo_trainer/run_deepseek_v4_1_flash_fsdp_turbo.sh)。

## 二、从 token 到 loss，显存省在哪三处

![训练数据流：文档打包、CP4、分块 log-prob 和训练更新；Adam 状态在主机流转。]({{ '/assets/2026-12-09-dsv41-grpo-flow.svg' | relative_url }})

**按文档边界打包。** 这里的 TND 可以看成一条串起来的 token 长带，额外记着每篇文档的起止位置。模型自带压缩粒度，每篇文档先向上补齐到这个粒度的倍数，省去了全批拉齐到同一个最大长度的浪费。打个比方，两篇长度 5 和 9 的文档按 4 对齐后是 8 和 12，合计 20 个位置；若全按对齐后的最长值 12 补齐，就要占 24 个位置。实际压缩倍数和省下的比例取决于模型与样本分布，代码在算 loss 前按原始边界裁掉每篇文档的补齐尾巴。

**模型内做 CP4。** verl 把带边界信息的 packed stream 直接交给模型，由 FSDP-Turbo 运行时决定每个 CP rank 切哪一段，注意力靠 KV AllGather 拉齐上下文。引擎同时打开了支持梯度的输出汇聚，让结果对齐回训练 token。整套切分收在模型内部，外面没再叠一层 Ulysses。多卡 packed CP 路径直接拒收图片输入，视觉训练需要单独走 CP1。每个 rank 本地要处理的 token 少了，代价是通信和对齐开销；按 CP=4 直接折算四倍显存节省或四倍速度会高估真实收益。

**词表打分分块算。** 选中 token 的 log-prob 依然要在完整词表上归一化，省法是按 token 分块算，避免把整个微批的 FP32 logits 一次全铺进 HBM。算一笔账：8,192 个 token、129,280 词表，满量 FP32 张量光是这一项就有 8,192 × 129,280 × 4 字节，约 3.95 GiB。单卡实际峰值还要叠加 CP 分片、分块大小、激活和算子临时缓冲。另外，这条分块路径整条微批共用一个温度，暂不支持同批混用多温度。

参考：[固定版本训练引擎](https://github.com/verl-project/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/verl/workers/engine/fsdp/fsdp_turbo_dsv41_impl.py) · [启动脚本及依赖](https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/examples/ascend_extras/grpo_trainer/run_deepseek_v4_1_flash_fsdp_turbo.sh)。

## 三、显存省出来了，为什么还不能断点续跑

参数和梯度都留在设备上，搬去主机内存的是 Adam 的历史状态（梯度一阶、二阶矩）。每次更新时，优化器分批把需要的状态调进 HBM，算完再写回。它只是给优化器状态换了存放位置，参数、梯度和训练计算照旧，没走 2 bit 低比特压缩。成本也只是搬了家：主机内存容量、H2D/D2H 有效带宽、更新瞬间的 HBM 峰值、NUMA 位置和拷贝等待时间，一项都跑不掉。

续跑卡死在状态绑定方式上。这版实现用运行时的参数对象关联主机侧状态。进程重启会新建参数对象；缺少稳定的参数名和分片映射，保存下来的状态就接不回新对象。设备端留着的只是占位对象，里面没有真实历史值。所以优化器直接拒绝保存和加载状态，启动脚本也把 `trainer.save_freq` 设成了 `-1`。就算另存一份模型权重，也续不上原来的 GRPO 作业。

另外别把权重刷新当成训练检查点。把新权重推给 vLLM 只是同步推理端：引擎提供了一条共置专家分片导出路径，前提是训练和生成两侧的对应 rank 持有同一段连续的全局专家编号；分片形状对不上时会退回分块汇聚。形状校验只核对张量维度；验收时还得对照实际 rank 表，把两端的专家编号逐项对上。

参考：[优化器实现](https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/verl/workers/engine/fsdp/utils/dsv41_swap_optim.py) · [专家权重导出路径](https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/verl/workers/engine/fsdp/fsdp_turbo_dsv41_impl.py)。

## 四、真要上长跑，建议先过这三道验收

1. **先把数值对齐做实。** 锁死模型、工具包和 FSDP-Turbo 版本，再用同一批固定文本逐段对比 CP1 和 CP4 的 loss、log-prob、梯度和去 padding 边界。长短混排、文档刚好跨过压缩对齐点或 CP 分片边界这几类用例必须测到；eager 与图回放、训练侧与 rollout 侧的同版本对比也要各自单列。
2. **把资源账算清。** 分别拉出采样、参考模型、actor 前反向、优化器更新、刷权重五段的时间线和显存峰值。主机状态交换另记三项：每步 H2D/D2H 字节数、没被计算盖住的拷贝时间、主机内存占用。然后在同样的采样和更新设置下，比较有效 loss token/s 和跑到同一验证目标的总卡时。
3. **验证中断真能接上。** 换用可保存状态的优化器，或者补齐稳定的分片状态恢复机制。实打实走一遍“保存 → 杀进程 → 新进程恢复”，逐项核对权重、Adam 状态、步数、随机状态、数据游标和 rollout 在用的权重版本，再拿同种子的不中断任务做对照，检查恢复后紧接着的若干步更新。这一关过了，100 步才算长跑的起点。

同日其他动态见[AI 日报](/LLMNews/2026/12/09/ai-daily-nano-banana-3-agent-isolation-specter3/)。
