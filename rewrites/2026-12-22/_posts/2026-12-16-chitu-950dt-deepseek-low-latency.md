---
title: "赤兔如何在昇腾 950DT 上跑到 1321 token/s"
date: 2026-12-16T22:10:00+08:00
summary: "拆解清程极智八卡低延迟解码的三项优化，理清 843 token/s 合成回放和真实生成的区别，并串联赤兔与 KernelMan 的演进脉络。"
section: explainer
label: "推理系统"
tags: [昇腾, DeepSeek, 赤兔, AgentX]
demo: false
last_modified_at: "2026-12-22"
sources:
  - title: "赤兔 950DT 镜像和实验文档"
    url: "https://github.com/thu-pacman/chitu/blob/public-main/docs/zh/LOW_LATENCY_INFER_ON_950.md"
  - title: "首发报道与测试图"
    url: "https://mp.weixin.qq.com/s?__biz=MzA3MzI4MjgzMw==&mid=2651080768&idx=1&sn=14f7d9ba9ce2e2abde68f0630247962a"
  - title: "AgentX 1.0.7"
    url: "https://pypi.org/project/agentx-harness/1.0.7/"
  - title: "赤兔公开仓与时间线"
    url: "https://github.com/thu-pacman/chitu"
  - title: "CANN Bench 2 论文"
    url: "https://arxiv.org/html/2612.04382v1"
  - title: "曙光 scaleX40 公告"
    url: "https://www.sugon.com/product/storage/news_detail/3087?cate_p_id="
---

## 结论

清程极智在单台 8×昇腾 950DT 上跑 DeepSeek-V4.1-Flash，拿出了两组单路解码数字：四条真实提示词做到 **1,055–1,321 token/s**；AgentX 轨迹回放在固定投机接受率 0.502 下，平均用户输出约 **843 token/s**。前者看的是高命中提示词的生成速度；后者锁死接受率，测的是服务端在同等命中假设下的解码上限，任务到底做没做对得关掉该开关实跑。公开的是一份独立 Apptainer 二进制镜像、启动文档和部分测试参数；目前只看到独立镜像，没见到主线合入记录，权重版本也没锁到 1214。

工程上真正有料的是它怎么压短单轮解码：FP4 权重不展开，把格式转换挪到更小的激活侧；八卡分着算每个专家，靠通道轮换消掉对齐空算；再把本地计算、跨卡归约和采样的交接塞进融合内核。这是一条面向低并发、小批量的路径。想拿它给多租户上线定容量，先补齐同质量、同延迟目标下的并发曲线。

## 一、两种成绩分开看

| 实验 | 公开条件 | 结果 | 说明 |
| --- | --- | ---: | --- |
| 单提示词：背诵四篇古文 | 不组 batch，不开思考；temperature=1、top_p=1 | 接受 4.25/5；1,321 token/s | 四例最高值，高命中背诵场景 |
| 单提示词：默写四首长诗 | 同上 | 3.75/5；1,191 token/s | 真实采样路径下的单次样本 |
| 单提示词：写十种 Python 算法模板 | 同上 | 3.60/5；1,156 token/s | 代码生成提示词，只记速度 |
| 单提示词：整理三类命令 | 同上 | 3.20/5；1,055 token/s | 命中偏低时仍有千级速率 |
| AgentX Harness 1.0.7 | `semianalysis_cc_traces_weka_062126`，并发参数 1，固定接受率 0.502 | 用户输出均值 843.01；有效解码 843.51、活跃解码 846.80 token/s；ITL 均值 1.19 ms、P99 1.58 ms | 回放轨迹上的合成解码吞吐 |

四条自然提示词出自[镜像 README](https://github.com/thu-pacman/chitu/blob/public-main/docs/zh/LOW_LATENCY_INFER_ON_950.md)，AgentX 数据出自[发布报道](https://mp.weixin.qq.com/s?__biz=MzA3MzI4MjgzMw==&mid=2651080768&idx=1&sn=14f7d9ba9ce2e2abde68f0630247962a)贴出的测试图和复现说明。测试里到第二个 token 的时间均值 4.47 ms、P99 5.01 ms，TTFT 得另算；报道也明说这版没优化 Prefill。读这组数时把用户吞吐、token 间隔、首字等待和整任务耗时分开，四者分母各不相同。另外，Harness 的并发参数约束的是会话或请求树，同一棵树下子请求仍可能重叠，具体行为见 [AgentX 方法](https://github.com/SemiAnalysisAI/agentx-harness/blob/master/docs/benchmark-modes/semianalysis-agentx-faq.md)和[固定版本](https://pypi.org/project/agentx-harness/1.0.7/)。

用固定接受率控制变量是讲得通的。真实回放轨迹保住了负载形状，匿名文本却未必保留原任务的投机命中分布，模拟接受正好拿来对齐基准。代价是只锁住了均值，接受长度分布和模型语义都没锁住。[InferenceX 的 Golden AL](https://github.com/SemiAnalysisAI/InferenceX/blob/main/inferencex-e2e/infx/golden_al_distribution/README.md) 按模型和推测配置分开定基准；[vLLM 配方](https://github.com/vllm-project/recipes/blob/main/models/deepseek-ai/DeepSeek-V4.1-Flash.yaml)给的是五 token DSpark、黄金长度 3.51。按“五个候选 + 每轮另发一个目标 token”算，`1 + 5 × 0.502 = 3.51`，刚好吻合。[Golden YAML](https://github.com/SemiAnalysisAI/InferenceX/blob/main/inferencex-e2e/infx/golden_al_distribution/deepseek-v4.1-flash__dspark__native__probabilistic-block.yaml) 还把 K=5 的 thinking-on/high（3.51）和 thinking-off（4.07）分开了，镜像实际的分布、验证逻辑和榜单对齐情况还需要对照核实。README 写得很直白：这个参数会忽略 EOS，输出会出错，跑真实任务必须关掉。

做个简单反推就能看清节奏：假设表里的接受长度不含额外的目标 token，按 `(接受长度 + 1) / 输出速度` 算，四条提示词每轮耗时分别是 **3.97、3.99、3.98、3.98 ms**；AgentX 那组 `3.51 / 843.01 ≈ 4.16 ms/轮`。数字齐得说明一件事——高 token/s 来自一轮吐出多个 token，实际单轮墙钟时间在 4 ms 左右。折算下来 0.76 ms 只是单轮吐出多个 token 的均摊值，单次模型前向和每个流式包的等待时间得靠 profiler 看。发布方同时给出相对 DeepInfer 2.6×、相对 vLLM-Ascend 5.3× 的倍数；想给三家引擎排座次，得补齐同版本、同权重、同采样、同缓存和逐请求日志，何况[DeepInfer 的公开昇腾部署配置](https://github.com/deepseek-ai/DeepInfer)和这次测试的基线也不是一套。

## 二、单轮解码省在哪里

![解码模块和数据流：激活拆分、权重分片、八卡融合和验证]({{ '/assets/chitu-950dt-decode-flow.svg' | relative_url }})

### FP4 权重不展开，转换成本移到激活侧

低并发时，庞大的专家矩阵搬上来只喂给少数几个 token。对照路径的做法是把 MXFP4 权重展开成 FP8 再送进矩阵单元。[DeepGEMM-Ascend](https://github.com/deepseek-ai/DeepGEMM-Ascend/blob/main/README.md) 的接口虽然收 FP8×FP4，但接口格式和 Cube 内部实际输入精度是两码事。清程的做法反过来：权重保持压缩，把 MXFP8 激活拆成六路带缩放的 FP4 分量，Cube 拿同一份权重逐路相乘，Vector 再以 FP32 合并。省略缩放符号，式子就是 `W·x = Σ_i W·x_i`。原文拿 1.625 演示分量求和还原原值，说明激活拆分这一步能精确对上；整网输出、归约次序和采样的逐位一致性，还是要按端到端测试验。至于六路计算本身，因为有权重块复用和预取，耗时不会简单乘六，但各分支指令、活跃周期和 HBM 计数还没公开。

这项优化想赚到时间，条件很直接：省掉的权重搬运和格式展开，必须大于多路 Cube 运算、Vector 合并以及新增同步里没被掩盖的那部分。两条路径都可能从 HBM 读压缩权重，所以省掉的主要是重排和片上搬运，HBM 读字节未必减半。小 batch 下这账很好算；一旦 batch 变大，同一份权重本来就能摊给更多 token，搬运成本被稀释，瓶颈可能切回算力。我会建议把同一轮的 HBM 实际读取量、Cube/Vector 活跃时间和跨卡等待拆开记——算 MBU 和 MFU 要用实测字节和真实吞吐，别拿“总参数 × 精度”或峰值 FP4 算力倒推。

### 八卡 TP：轮的是工作，不是权重

按常规 EP 放专家，单条请求只选中 6 个路由专家时，搬运和计算容易扎堆在少数几张卡上。清程改成把每个专家的中间通道铺到八卡上，让所有卡一起干活。但这里有个对齐坑：专家宽 2,304，均分到八卡是 288；Down 投影按公开要求得 64 对齐，每卡补到 320 的话，2,304 个有效通道会膨胀成 2,560 个计费通道，白多算 **11.1%**。

办法很巧：两卡配一对，各留 256 个专属通道，再共同复制一份 64 通道。一个专家让一张卡算 320、另一张算 256，下个专家就对调。6 个专家跑完，每张卡刚好三重三轻。成对算下来，每个专家只跑 576 个有效通道，比 640 个补齐通道省了 10%。轮换的是任务归属，权重本身原地不动。代价是复制了一部分权重，卡间归约也照旧发生。这个账只覆盖受影响的专家分片，共享专家和整网峰值显存要另算；合批多 token 后还能不能维持均衡，得拿真实路由和调度跑一遍。

### 融合：把层间等待压进内核

| 报道披露的融合项 | 数据怎么走 | 后续最该拆的指标 |
| --- | --- | --- |
| MoE + TP 通信 | 专家投影、激活和本地加权合并后，在同一内核内跨八卡求和 | 每层完成时间、归约尾部等待（通信流量仍在） |
| 复用层注意力 | 沿用已有稀疏索引，合并归一化、Q 投影、滑窗 KV 写入和稀疏注意力 | KV 命中、索引读取、长上下文尾部（仅覆盖复用层） |
| 注意力输出 + 通信 | 卡内连续跑完两级输出投影，再做卡间汇总 | 省掉的中间同步和字节（最终汇总仍在） |
| 词表分片采样 | 各卡先算分片 logits 并筛选，再跨卡交换必要信息 | 采样与结束条件正确性（不传全量 logits，仍有跨卡通信） |

这四项是发布方披露的设计说明，目前没有源码审计，也没有逐项消融告诉我们 843 或 1,321 里每一块贡献了多少。但方向很对：把单 token 生成里的小算子、设备间等待和 HBM 往返捆在一起治，专砍小批量下的固定开销。

## 三、放回清程极智的技术路线里看

| 公开节点 | 原来要解决的问题 | 与本次方案的关系 |
| --- | --- | --- |
| 2025 年 3–4 月赤兔 v0.1.0–0.3.0 | 在线 FP8→BF16、FP4→FP8/BF16，让现有设备先跑起来；CPU/GPU 异构降低显存门槛 | 当时重在格式兼容；这次在支持 FP4 矩阵路径的硬件上反过来保留压缩权重 |
| 2025 年 6–12 月 v0.3.5–0.5.0 | 支持昇腾 910B，扩展多硬件并推进集群部署 | 体现公开引擎的适配轨迹；这次镜像内核尚未见到合入主线的公开记录 |
| 2026 年 7 月 v0.6.0 | `chitu.run` 多节点、多实例和 P/D 分离 | 管请求调度和 KV 边界传输，和压短单机 Decode 轮次是两条链 |
| 2026 年 CANN Bench / KernelMan | 模型生成算子，工具编译、验正确性、测速再反馈迭代 | 扩大形状和调度组合的覆盖；算子榜和整服务性能分属两层 |
| 2026 年 12 月 950DT 镜像 | 在八卡固定配置上跑通低并发解码 | 提供二进制复现入口；主线合入、生产并发和长稳运行待补验 |

时间线对照[赤兔公开仓](https://github.com/thu-pacman/chitu)和[清程极智的早期开源公告](https://www.qc-ai.cn/news/te7upl2wkvqrey3703yl6c4x)。周边还有清华 PACMAN 团队的两项工作：[FastDecode](https://arxiv.org/abs/2403.11421) 把内存受限的 KV attention 挪到分布式 CPU 侧，[FasterMoE](https://pacman.cs.tsinghua.edu.cn/~zjd/projects/fastermoe/) 主打 MoE 调度和通算重叠。问题意识一脉相承，但它们分别是论文系统和学术项目，和这次镜像里的具体实现及成绩要分开看。

同期行业里还冒出另外两条路线。[曙光的 scaleX40 公告](https://www.sugon.com/product/storage/news_detail/3087?cate_p_id=)给出了赤兔跑 Kimi K3.1 Pro 的成绩：约 85K 输入长度、同 TTFT 门槛下做到 **20.26M 输入 token/min**，称领先未具名对照约 19%。这是长提示词的输入吞吐，和 950DT 的单用户输出速度根本不在一个维度。赤兔路线图还列了[异构集群降成本](https://mp.weixin.qq.com/s/0EYaYTapomicdG_f0jQDJg)，把 P 和 D 拆到不同硬件上，成败系于 KV 格式、转运和两边供需配平；公开数字还不够重算全栈成本。[赤兔 CLI](https://github.com/thu-pacman/chitu/blob/public-main/docs/en/CLI.md#argument-multi_instpd_disaggregationkv_transfer_backend) 已经带了独立 P/D 并行配置和 Mooncake/NCCL 转运开关，厂商两次实验具体怎么配的还得看部署日志。

这三条线分别解决生成流畅度、长输入消化和混部成本，各自独立，没法把成绩乘到一块。另一端的对照可以看 [DeepInfer 的投机解码 FAQ](https://github.com/deepseek-ai/DeepInfer/blob/main/doc/inference_deployment_qa.md#speculative-decoding)：在 EP64/DP64 上把固定验证改成动态验证，每 rank 并发 16/60/96 时，估算吞吐变化分别是 −1.5%、+5.4%、+11.0%。这给八卡方案提了个醒——验证策略必须跟着批量一起调。

KernelMan 最准确的定义是**实机算子搜索闭环**：写候选、编译、逐形状校验、上板计时、再迭代。[CANN Bench 2](https://arxiv.org/html/2612.04382v1) 靠分层测试和硬件锚定得分，能把只在公开样例上投机的实现筛掉，但端到端稳定性、资源争抢和移植成本还得在业务服务里检验。团队报的榜单数字是阶段性结果，到底给整服务贡献了多少收益目前拆不开。接下来最值得公开的，是固定内核接口、测试形状与误差标准，以及融合开关和手写基线的消融。

## 四、部署前先跑这两条实验

1. **先复现回放，再跑实任务。** 镜像是 aarch64 SIF，内置 CANN 9.2.2；README 配的是 8×96 GB、指定驱动、宿主通信库和独立挂载的模型。先把镜像哈希、权重 revision、驱动以及 Harness/数据版本锁死。按 0.502 复跑性能，留全原始请求日志和接受长度分布；然后关掉合成接受，用同一模型和固定任务验正确率、工具调用结果、长序列停止条件和自然接受率。镜像日期字样 `20261211` 区分不了 1017 和 1214 权重，直接记录权重哈希最干脆。
2. **从 C1 一路扫到容量拐点。** 按短/长请求、缓存冷热、并发和到达率分开压测，把排队、TTFT、首个与后续生成包、P99 ITL、工具耗时、重试和整任务完成拆开记。同权重同硬件下先做三组消融：MTP 开关、原路径对六路拆分、融合开/关，再去比多副本和调度策略。硬件侧记下八卡 HBM 占用与读字节、设备功耗和链路利用率。横评统一用**满足 TTFT/ITL 目标且验收通过的任务/小时/节点**；单用户 token/s 衡量的是交互手感，卖给多租户得靠并发账。

这次发布很适合作为低延迟服务档位的验证起点。同一套机制能不能扛住高并发、低命中或长 agent 任务，核心就看三件事：投机省下的轮数、原本被摊薄的权重读取，以及跨卡同步尾部。先拿完整请求的实测数据回答这三个问题，再拍板节点和带宽怎么配。
