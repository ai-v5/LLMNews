---
layout: post
title: "MTP、DSpark、DFly2：投机解码要一轮接受 32 个 Token，还差什么？"
date: 2026-11-28T08:35:00+08:00
summary: "从 DeepSeek V3 单步 MTP、DSpark 半自回归与验算预算，到 DFly2 复用目标模型稀疏 KV，结合统一条件下的论文数据与前缀存活模型，算清一轮接受 16、32、64 个 token 的算法与系统门槛。"
last_modified_at: "2026-12-22"
section: explainer
label: "推理系统解读"
tags: [投机解码, MTP, DSpark, DFly2, 长上下文, 推理性能]
demo: false
sources:
  - title: "DeepSeek-V3 Technical Report，§2.2 / §5.4.3"
    url: "https://arxiv.org/abs/2412.19437"
  - title: "DSpark 技术报告，架构、调度与线上对照"
    url: "https://arxiv.org/html/2607.05147v1"
  - title: "Tencent Hy DFly2 技术报告，v1"
    url: "https://arxiv.org/html/2611.34776v1"
  - title: "AngelSpec 开源训练实现和 draft 权重入口"
    url: "https://github.com/Tencent/AngelSpec"
  - title: "DFlash 原始论文"
    url: "https://arxiv.org/abs/2602.06036"
  - title: "Speculative Decoding 原始论文"
    url: "https://proceedings.mlr.press/v202/leviathan23a.html"
---

先厘清一个常见误读：DFly2 论文里的「128K」指的是输入上下文长度。它每轮仍然只提议 5 个候选，表中均值还算进了目标模型补出的那 1 个 token。长上下文跑得动，和一轮验算平均通过 32 个 draft token，完全是两道题：前者压的是草稿模型反复搬运历史 KV 的开销，后者则要求预测本身足够稳、验算足够便宜，而且高并发下收益还留得住。

把这三代方法排在一起看，分工其实很清楚：MTP 让同一个模型学会多往前看一步；DSpark 把昂贵的多步预测改成块并行，后面挂轻量串行修正和动态验算预算；DFly2 让草稿直接复用目标模型已经算出来的稀疏位置和 KV。下文按公开论文和开源实现拆解三者的真实边界，并用前缀存活模型推算单轮 16–64 个 token 的门槛。

## 1. 四个关键动作：提议、验算、接受、提交

![候选 c₁ 和 c₂ 通过，c₃ 首次拒绝；提交 c₁、c₂ 和目标在第三位的修正 token，c₄ 与被拒绝部分的试算状态不提交。]({{ '/assets/specdecode-verify-token-flow.svg' | relative_url }})

*图解：目标可用一次因果前向算出各位置分布，但能否接受必须沿前缀决定。以首次拒绝为界保留可复用状态，修正 token 的状态按引擎推进；图中省略了 EOS 和长度截断。* [查看原图]({{ '/assets/specdecode-verify-token-flow.svg' | relative_url }})。

一轮 decode 从已确认的前缀出发，由 draft 提议 K 个 token，引擎可以只送前 V 个给目标模型验算。目标靠因果 mask 一次 forward 就能给出所有位置的分数，但只能提交从头连续通过的 A 个 draft token——一旦某一位被拒，后面所有位置的 logits 都算在错误前缀上，只能作废。另外通常还会提交 1 个目标 token：拒掉时在拒绝点修正，全过时顺手补出下一个。忽略 EOS、停止串、工具停点和输出截断时，单轮提交长度就是 τ = A + 1。

| 指标 | 测量什么 |
|---|---|
| K / V | draft 生成多少、目标实际验多少；kernel padding 后物理执行的行数需另记 |
| A / τ | A 是连续接受的 draft 数；τ 是最终提交数。报告时写清是否包含目标补发 |
| S(j) | 第 j 个候选仍落在有效连续前缀内的概率，比平均值更能看清长尾 |
| TPOT / 系统 goodput | 单用户输出速度 vs 在 TTFT/TPOT 等约束内交付的总 token 或请求；两者都要看 |

贪心解码逐位比 argmax 就够了。随机采样要严得多：给定已通过的前缀，标准验算从分布 q 提议 x，以 min(1, p(x)/q(x)) 接受；一旦拒绝，就从归一化的 max(p−q,0) 里重采样。这里的 p 是目标分布，q 是真正生成该候选时的条件分布。单位置接受概率为 1−TV(p,q)，衡量的是分布重合度而非 top-1 命中率。只要验算和回退实现正确，draft 弱一点也照样保住目标分布；这套保证针对的是同一量化和采样精度下的统计分布，固定随机种子时具体走出的 token 序列仍会随草稿变化。[标准 speculative sampling](https://proceedings.mlr.press/v202/leviathan23a.html)

## 2. MTP、DSpark 和 DFly2 的架构，究竟差在哪

![V3 式 MTP 做浅预测；DSpark 块并行、轻量串行修正并控制实际验算量；DFly2 复用目标稀疏索引和 KV。]({{ '/assets/specdecode-draft-paths.svg' | relative_url }})

*图解：按三份公开报告重绘，展示草稿侧机制；三者最终都要经过目标模型验算。* [查看原图]({{ '/assets/specdecode-draft-paths.svg' | relative_url }})。

| 方法 | 如何生成候选 | draft 从哪里取上下文 | 最适合解决的问题 |
|---|---|---|---|
| DeepSeek V3 式 MTP | 主干 hidden + 前一 token embedding，附加 Transformer 沿因果链预测；V3 常用 1 个额外候选 | 主干当前表征输入附加模块，历史状态依实现 | 简单的一步投机；额外目标也顺带改善主干训练 |
| DFlash | anchor + 多个 mask，轻量骨干一次并行铺开多个位置 | 多层目标 hidden 投影到 draft 自己的 KV；原版看全前缀 | 摊薄多步提议的骨干开销 |
| DSpark | 重的 Transformer 并行，轻的低秩 Markov head 逐 token 修正；另有置信度头 | 同样把多层 hidden 注入 draft KV；官方 V4.1 的三层 draft 用滑窗，避免重读整段历史 | 提高同一草稿块内部的自洽性，按负载调验算预算 |
| DFly2 | 三层小 MoE 块并行，slot 内挂轻量顺序修正 | 复用目标已缓存的 KV latent 和选好的索引，额外注入 anchor 对应的末层 hidden | 长上下文下保住远端可达性，压低 draft KV 容量和读取 |

MTP 本质上是一类训练目标，具体的推理写法分好几种。[Gloeckle 等](https://arxiv.org/abs/2404.19737)做的是独立多头；DeepSeek V3 则把不同深度串起来，共享 embedding 和 LM head，训练时喂入真实上一个 token 再预测下一个。原报告说的「预测两个」指主干 1 个加 MTP 额外 1 个。第二个 token 接受率达到 85–90%，带来约 1.8× TPS，省下的是目标模型的 forward 次数。如果拿单个模块递归拉长多步，草稿侧会重新长出一条因果链，还要面对训练真前缀和线上自生成前缀之间的分布偏移——85–90% 是单步成绩，拖成一长串后掉得很快。[V3 §2.2、§5.4.3](https://arxiv.org/html/2412.19437v2)

DFlash 并行化的是草稿侧的重计算，目标 verifier 依然按因果顺序逐位裁决。典型做法是抽出目标多层的 hidden，投影进 draft 层的 KV，再用 anchor 和 mask 跑一次小模型。几次小 forward 压成了一次块 forward，代价是各位置的基础预测没看到同轮已采样的前一个候选。只要第 1 位在变量名、数字或工具参数上挑了另一条分支，后面几位就可能继续顺着错的分支往下写。另需分清项目名：DFlash 2 和 DFly2 彼此独立，DFlash 2 也在补块内依赖，上面说的弱点主要针对原版 DFlash。[DFlash](https://arxiv.org/abs/2602.06036) · [DFlash 2](https://inco.ai/blog/dflash2/)

![MTP 用主干 hidden 与已知 token 的嵌入驱动附加模块；DSpark 主干并行生成各槽表示，前槽的采样结果只送到下一槽的轻量 Markov 修正，置信分支用于验算预算。]({{ '/assets/specdecode-mtp-dspark-module-flow.svg' | relative_url }})

*图解：对照 V3 式 MTP 和 DSpark。DSpark 的置信调度决定算多少，目标 verifier 决定能提交什么；绿色主干每个块只跑一次。* [查看原图]({{ '/assets/specdecode-mtp-dspark-module-flow.svg' | relative_url }})。

DSpark 的聪明之处在于用极低成本补了块内依赖，同时管住了目标验算量。骨干先并行算出多个位置的 base logits，再由低秩 Markov 修正根据前一个已采样 token 改写当前 logits，这条轻量串行链不用重跑整个 Transformer。训练时冻结主干，用交叉熵、分布匹配和置信度损失联合优化 draft；线上则靠条件置信估计每个位置的前缀存活率。往目标批次里多塞候选，多接受几个 token 是收益，目标每秒能跑的验算轮数下降是代价。DSpark 不给每个请求固定验 5 个，而是在整个 batch 里按优先级分名额。论文还证明了随机采样下若偷看当前候选再决定送不送验，会引入选择偏差；因此线上版本改用前两轮的置信信息定下全批容量，再按当前前缀的累计置信度排序分配，把预算决策和当轮提议结果彻底隔开。当然，真跑起来后，kernel 台阶、padding 和长序列不均衡都会把实际成本曲线掰弯。[DSpark §§3、5 与附录 A](https://arxiv.org/html/2607.05147v1)

![DFly2 的单层数据流：上一轮目标提供 anchor 前一行的索引和目标层 KV latent；草稿按索引和近窗读缓存，和当前草稿槽一起计算，轻量修正后交给目标验算。]({{ '/assets/specdecode-dfly2-kv-module-flow.svg' | relative_url }})

*图解：DS‑V4.1 Flash 的单个配对层。不含本块位置时，历史读取预算是 512 个远端位置加 128 个近窗位置；本块 6 个位置为 anchor 加 5 个草稿槽。末层 hidden 作为额外输入，不在共享 KV 中。* [查看原图]({{ '/assets/specdecode-dfly2-kv-module-flow.svg' | relative_url }})。

DFly2 要同时共享索引和 KV，少共享一样都不够。只共用 KV 却还扫全前缀，draft 的计算和带宽照样随 L 涨；只共用 top-k 索引却自带一套 KV，长上下文显存和 prefill 投影全都在。DFly2 把每个 draft 层和目标的一个稀疏 attention 层配对，直接读上一轮验算在 anchor 前一行已经选出的索引，外加目标现成的 KV latent，同层几个候选位共用这组索引，隔离掉当轮后续的验证结果。训练时用冻结的目标 indexer 重算索引，线上直接拿现成结果。目标自己的 indexer 和 verifier 照常工作，省掉的是 draft 对整段历史的额外索引、持久 context KV 和 prefill 构建；留下来的是局部工作区、draft 权重，以及 prefill/decode 分离时要传的那一份 anchor hidden。[DFly2 §§3–4](https://arxiv.org/html/2611.34776v1)

- DeepSeek V4.1 Flash 的三层配对索引是 28/32/36，读取预算 646：512 个远端候选位 + 128 个近窗位 + 6 个块内位。GLM-5.3-Flash 的 Top-512 按每组 4 个位置算，总计 2,054；Hy4 flash 的 Top-2048 也是 2,054。这些都是单个 draft 层的预算，分组粒度不同，Top-512 对应的实际 KV token 数和整机读写字节数差别很大。
- 复用上一行为什么管用？在 DS-V4.1 Flash 的短块实验里，拿上一行的 Top-512 去覆盖各个候选位自己会选出的 Top-512，按 index score 权重算平均覆盖约 0.80；多看两行历史升到约 0.86，叠多层和历史还能更高，但接受串长度只略微改善。记住这组 0.80–0.86 量的是当前短块里的索引分数覆盖率；至于它换算成 softmax 注意力质量或最终接受率是多少、到了第 32 和 64 位还能留住几成，论文目前没有给出数据。
- 共享 KV 之外，draft 仍带着自己的重量。三层 draft 从配对层初始化 attention 和部分专家，再额外注入末层 hidden，补上共享 KV 里缺的最新输出语义；slot 修正同时看前一个候选、共享上下文和已生成的块内前缀。训练用按位置加权的目标分布做蒸馏。论文里三套 draft 总参数 6B–14B、每 token 激活 0.4B–1.1B——算力开销看激活量，显存常驻和专家派发仍按完整权重发生。
- 开源进度方面，腾讯在 11 月 26 日放出了技术报告、训练实现和三套权重：[DS-V4.1-Flash B6](https://huggingface.co/AngelSlim/DS-V4.1-Flash-DFly2-B6)、[GLM-5.3-Flash B6](https://huggingface.co/AngelSlim/GLM-5.3-Flash-DFly2-B6)、[Hy4-flash B6](https://huggingface.co/AngelSlim/Hy4-flash-DFly2-B6)。B6 表示 1 个 anchor 加 5 个 draft 槽。我们核对过 [AngelSpec 固定提交的 DeepSeek 配置](https://github.com/Tencent/AngelSpec/blob/9f11dd0450c44ec5a0a7c18eb35f8a8565fb52ee/angelspec/config/dfly2_dsv41_flash_draft_config.json)，配对层、Top-512、128 窗和 slot0 融合都在里面。权重和代码虽已开源，要直接跑进手头的 checkpoint 或 vLLM／SGLang 镜像，还得先对齐共享 KV 的布局、压缩格式、分页和索引语义。

其实腾讯初代 [DFly／AngelSpec](https://arxiv.org/abs/2607.25852) 就已经做出了块生成、轻量串行修正和 batch 级验算调度；DFly2 真正往前跨的一步，是把草稿改造成了稀疏目标模型的原生消费者。顺带一提，DeepSeek 官方 [V4.1-Flash-1017](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017) 用的是 DSpark。模型权重名里带 `mtp` 的，实际未必还是 V3 式 MTP；DSpark 研究版、DFly2 论文里同配方重训的 DSpark 基线和官方线上部署版，也分别是三个不同的 checkpoint。

## 3. 论文对照：为什么 DFly2 的提速比接受长度更显眼

下表是 [DFly2 v1 表 6–7](https://arxiv.org/html/2611.34776v1) 的三类任务组均值。每格顺序为 DFlash → DSpark → DFly2，已计入目标补发。接受长度在 H20、TP8 上测得，场景为 2K chat／不思考，K=5；三个 draft 都是作者同配方重训、体量相近的三层模型，独立于 DeepSeek 线上原厂 checkpoint。表中取 T=0 贪心解码方便横比，各任务的随机采样成绩见原论文，高温 RL rollout 需另行对照。

| 目标模型 | 通用 τ，T=0 | 长上下文 τ，T=0 | Agentic τ，T=0 |
|---|---:|---:|---:|
| DeepSeek V4.1 Flash | 3.65 → 3.81 → **4.12** | 3.40 → 3.23 → **3.74** | 3.55 → 3.35 → **4.06** |
| GLM-5.3-Flash | 3.43 → 3.68 → **3.96** | 2.86 → 3.05 → **3.85** | 2.95 → 3.10 → **4.03** |
| Hy4 flash | 3.58 → 3.81 → **3.96** | 1.63 → 3.20 → **3.63** | 2.00 → 3.16 → **4.11** |

看 Hy4 flash 长上下文那一格时留意一下：原版全历史 DFlash 掉到了 1.63，换成同窗局部版 DFlash† 就能回到 3.13。随机采样下，DS-V4.1 Flash 的 CodeSpan 64K 分别是 3.13、2.92、3.59；GLM 128K LongSWE 分别是 2.64、2.79、3.52。输入拉长后 DFly2 明显更稳，不过每一轮真实多提交的也就零点几到约一个 token，离 32 还很远。

- 单请求下，算不算 Prefill 结论会反转。DS-V4.1 Flash 的 agentic 组里，相对无投机解码，DFlash 是 2.78× decode / 0.90× 端到端，DSpark 是 2.61× / 1.44×，DFly2 是 3.10× / 1.50×。DFlash 多出来的 Prefill 直接把 decode 省的时间吃光了；DFly2 在个别任务也没赢过不投机，比如 GLM 的 MemAgent 端到端只有 0.98×。[表 9](https://arxiv.org/html/2611.34776v1)
- 高并发下要对齐单用户速度来看吞吐。DS-V4.1 Flash 图 7 对比同配方 DSpark：短文本（1P1D）+28%，CodeSpan 64K +62%，SWE 64K +81%（两个 64K 场景均用 8P1D、每实例 DP8×TP1/EP8、贪心、并发 1–32）。这些数取自曲线上相同单用户速度的工作点，叠加了更长的接受串、更薄的 draft 上下文和更大的服务容量；现有数据还没拆开 +81% 里各占几成。
- 容量账可以反推，但得区分理论配置值和实测显存。论文表 2 给了随 L 增长的 BF16 KV：DS-V4.1 Flash 是 4.4 KiB/token，三层全历史自有 KV draft 再加 3.4 KiB/token。按 64 Ki tokens 算，后者每请求理论多占约 217.6 MiB（未计分页碎片、rank 切分和量化口径）。论文的 1.73× 是 32K 固定 KV 池下相对全历史自有 KV 的并发容量估算；换成 DSpark 那种滑窗 draft 后，共享 KV 还能再挤出的余量会小得多。
- DSpark 自己的线上对照是另一组独立数据。DeepSeek 在 V4 Preview 真实流量上拿 DSpark-5 对比当时的 MTP-1：V4 Flash 在 80 tok/s/user 时总吞吐 +51%，V4 Pro 在 35 tok/s/user 时 +52%；更高交互门槛下出现的更大倍数，背后是 MTP 基线已经贴近容量上限。这套数据反映的是整套线上系统的曲线，和 DFly2 论文来自不同的基线与流量环境，两者的 +51% 和 +62%／+81% 没法直接相乘。[DSpark 图 7](https://arxiv.org/html/2607.05147v1)

## 4. 为什么把 5 改成 64 行不通：前缀存活是连乘

![每位条件通过率恒为 95% 时，第 16、32、64 位的前缀存活率约 44.0%、19.4%、3.75%。K=64 平均接受 18.29 个草稿，不含目标补发。]({{ '/assets/specdecode-prefix-survival.svg' | relative_url }})

*图解：按后文恒定条件通过率模型推算。* [查看原图]({{ '/assets/specdecode-prefix-survival.svg' | relative_url }})。

设 qⱼ 为前 j−1 位都已经通过时，第 j 位也通过的条件概率（暂不考虑预算剪裁）。按条件概率链式法则，S(j) = q₁×…×qⱼ，平均接受的 draft 数 E[A] = S(1)+…+S(K)，整个推导不依赖各位置独立假设。下表把每位条件概率设成常数，用来单独看 K 拉大后的效果，均值不含目标补发。

| 每位条件通过率 | K=5 平均 A | K=16 | K=32 | K=64 | 64 位全部通过 |
|---|---:|---:|---:|---:|---:|
| 90% | 3.69 | 7.33 | 8.69 | 8.99 | 0.12% |
| 95% | 4.30 | 10.64 | 15.32 | 18.29 | 3.75% |
| 97% | 4.57 | 12.47 | 20.13 | 27.73 | 14.24% |
| 99% | 4.85 | 14.71 | 27.23 | 46.97 | 52.56% |

这组数字卡出了两个很骨感的事实。第一，90% 在 K=5 时看起来挺体面，硬拉到 K=64 平均也就接受 8.99 个，剩下 55 个位置大半白验了。第二，哪怕每位高达 99%，K=32 平均也只有 27.23。想让一半轮次完整通过 32／64／128 位，等效每位条件通过率分别得冲到 97.86%／98.92%／99.46%——这比「平均接受 32」严苛得多。如果只追平均值 32，靠更长候选加上高存活曲线还能凑出来，比如 K=64、平坦 98% 在这个模型里能给到约 35.55；但真实任务后半段通常越掉越快，工具调用边界还会把草稿直接打断。

真把单轮固定目标拉满太贵，工程上更现实的路子是混合服务：状态稳、源文本能照抄、代码补齐或结构化 JSON 这类低熵片段给足深度；一旦进入自由回答、刚拿到新一轮工具结果或推理分叉，立刻把长度缩回来。无损 verifier 不会因为某段替代代码「写得也对」就多放行一位——想提高接受率，要么让 q 逼近 p，要么换用经过证明的新 verifier，要么干脆显式调整质量合约。

## 5. 真正拉到 16–64，四道门槛得同时过

第一道：用草稿自己的前缀训练，直接优化存活曲线。Teacher forcing 喂的是正确前缀，线上后半段草稿吃的是自己生成的错漏前缀。应该在同版本目标模型、同温度、同 top-p 和约束下采样草稿，再用目标蒸馏或面向期望接受长度的目标函数训练。层级方案可以先并行铺出 8–16 位，再跟进窄因果修正、稀疏重取或少量分支验证；64 次串行 LM-head、跨卡路由或小 GEMM 绝无可能塞进原来短轮的延迟预算。评估时先在 8、16、32 位把 S(j) 和条件 qⱼ 拆出来看，定位尾部崩盘是因为词表预测偏了、长程检索丢了还是分支猜错了。低熵片段还能拿可复制的原文、仓库代码或受约束语法分支当廉价提议，只要目标模型套用同一套约束并照常验算就行。[D-REAL](https://arxiv.org/abs/2611.10432) 在 Qwen3-8B 配 DSpark／DFlash 2 上把损失改成单轮期望接受长度，拿到最多约 +0.23 token、最高 +9.4% 服务吞吐——方向是对的，离 32 token 还差着量级。另一项[受控复测](https://arxiv.org/abs/2610.24993v3)也提醒，一旦对齐训练和推理配置，方法间差距会收窄，昂贵的 token 间依赖并非总能赚回成本。

第二道：长块必须动态刷新「读哪里」，但别重扫全历史。局部主题稳定时，DFly2 那 5 个位置共用一组索引很划算；可一旦第 24 位切进新文件、引用老函数或者换了数学证明路径，上一行的 Top-k 很可能直接漏掉关键上下文。值得先试的做法包括按子块增减或刷新索引、保留近窗保底、按层合并目标已算出的索引、只给低置信位置补做检索，再评估能否异步预取选中页。对 dense 目标模型来说没有现成的稀疏选择可借，得走 [LongSpark](https://arxiv.org/abs/2609.37029) 那类固定全局摘要、局部窗口加边界 hidden，或者依靠模型原生压缩上下文。这些近似只要留在草稿侧，精确 verifier 照样保分布；一旦动到目标侧的近似 top-k，参考分布本身就变了。

第三道：目标 verifier 得把长块当小型 Prefill 来吃，同时守住精确提交语义。单轮目标 forward 次数少了，每轮要啃的行数却暴涨。高并发下目标侧的 GEMM、MoE、attention、索引或 LM-head 很可能先顶满。工程上要用 ragged pack 把不同请求的实际 V 扁平拼在一起，别傻乎乎全 pad 到 64；同一前缀的多行共用 KV tile，把 sparse gather、去重和验算融进算子；再配分页 scratch、版本化 KV 和事务式提交，拒绝点之后的 KV、压缩池、滚动窗口、Mamba/GDN 这类递归状态和 RNG 全部要精确回退。树形提议能多兜几条分支，但分支数绝不能指数膨胀，得在相同 token budget 下实测多分支到底比单长串强不强。[ICLR Block Verification](https://proceedings.iclr.cc/paper_files/paper/2025/file/3e710b42b1a9ed898f607ec0f4fcc971-Paper-Conference.pdf) 给出了一套不同于逐 token 规则、却依然保分布的验算路径；其中的修正机制是保分布的关键，前提仍是跑完同一批目标打分并按规则处理不匹配 token。多分支、动态截断和约束采样也都得各自过分布证明或回归测试。

第四道：把候选 token 当稀缺资源记进调度账，先护住 p99。粗算单用户延迟是 `TPOT ≈ (T_draft + T_verify + T_commit + T_sched)/E[τ]`，各项取暴露在关键路径上的时间（重叠部分不要直接相加）；系统吞吐的分子则是同轮所有请求提交 token 之和。简化一下判定：设当前整轮期望提交量为 G、轮时延为 C，多验一位能换来存活收益 s、带来增量耗时 ΔC，只有满足 `s > G×ΔC/C` 时瞬时吞吐才会涨，再叠加上队列、设备和 SLO 约束。举个直观数字：G=100、C=10 ms，额外一位若多花 0.1 ms，门槛就是 s>1，绝无可能回本；如果只是填进同一个 tile 的空行、仅多花 0.01 ms，门槛降到 s>0.1 就值得验。把预校准的 GPU/NPU shape 台阶、最忙 EP rank、KV 读流量和队列反馈写进预算器，远比给每个请求写死 32 靠谱。

### 硬件上最先撞哪一道墙？

拿一个简单形状算笔账：32 个活跃请求，K 全量送验，加上每请求本来就有的一行目标工作，K=5 对应约 192 个逻辑行，K=32 是 1,056 行，K=64 飙到 2,080 行——后两者分别是前者的 5.5× 和 10.8×。这算的是 verifier 的逻辑输入行数，实际 step 时延还会随算子融合与瓶颈转移而变。如果不提前削减，沿用前面 95% 的假设，K=64 每轮平均只提交 19.29 个 token，等于烧 65 行目标计算换 19.29 个产出，约 3.37 行/提交；而 K=5 只要 6/5.30≈1.13 行/提交。低并发原本卡在读权重上，多塞几行反倒能抬高 GEMM 利用率；一旦打到高 batch，瓶颈就会转去矩阵算力、稀疏 KV gather、Top-k、LM head 和专家 all-to-all。更麻烦的是，草稿块会放大请求长度不均和专家热点，最慢 rank、跨机流量和 rollback scratch 峰值都会比均值更早炸开。NPU 上必须实测物理 padding、稀疏页带宽、EP 尾部和 graph bucket 切换；H20 论文的吞吐数字只能当参考，填不到 950DT 或 GB300 的预算表里。[vLLM Ascend 的公开投机文档](https://docs.vllm.ai/projects/ascend/en/v0.30.0/user_guide/feature_guide/speculative_decoding.html)也记录了类似现象：在通用投机解码下，batch size × draft 深度过大时 TPOT 会不升反降。

## 6. 我会怎么验收一个声称「接受 32」的系统

| 试验 | 固定／扫参 | 要拿到的证据 |
|---|---|---|
| 算法上限 | 同 target/checkpoint 与采样策略；扫 K=1/5/8/16/32/64，拆开代码、推理、开放聊天和工具输出 | 分别报提议 K、实际 V、有效 A、提交 τ、S(8/16/32/64) 以及拒绝原因，涵盖部分接受和零接受轮次 |
| 长上下文 | 长度 4K/32K/128K；固定冷启动、热缓存、PD 配比与 KV 预算。对照短窗、仅 KV Share、KV+Index Share、动态刷新 | draft 读了多少物理页、占多少持久显存、prefill 重算与搬运开销多大，看增量收益能否盖过更大的稀疏 gather |
| 集群收益 | 同硬件卡数、target 量化与 serving engine；从低并发扫到入队过载，固定 RL 采样温度／截断和 max output | TTFT、TPOT、p99、SLO goodput、tokens/卡秒；RL 另报有效轨迹/卡小时、工具时间和 rollout 尾部，不能拿无工具的纯 decode 峰值代表整作业 |
| 无损和稳定 | Greedy 逐 token 一致性；随机采样查小分布精确性、长规模分布回归、停点和约束；注入拒绝、EOS、换页和抢占 | 把已提交 KV 和递归状态对到 target-only 基线，验 sampler、logprobs、回退和版本兼容，分清采样波动和真实质量退化 |

我的判断很直接：DFly2 最容易被广泛抄走的思想，是让草稿直接消费目标模型已经付过费的上下文状态，解决的是「长输入下多猜几位依然划算」。真要把混合负载的平均接受长度推到 16、32 甚至 64 个 draft token，得先啃下逐段存活率和成本感知的 ragged 验算，盲目把固定 K 调大没用。下一步真正能服人的报告，是在公开的混合、带工具、长上下文负载上，同时摆出前缀存活曲线，以及同 SLO、同卡数下的 goodput。至于某个代码片段一轮蒙对几十位，那说明不了什么。
