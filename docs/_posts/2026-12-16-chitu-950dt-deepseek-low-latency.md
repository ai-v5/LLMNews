---
title: "赤兔如何在昇腾 950DT 跑到 1321 token/s"
date: 2026-12-16T22:10:00+08:00
summary: "拆开清程极智八卡低延迟解码的三项优化，区分 843 token/s 的合成回放与真实生成，并追溯赤兔和 KernelMan 的相关工作。"
section: explainer
label: "推理系统"
tags: [昇腾, DeepSeek, 赤兔, AgentX]
demo: false
last_modified_at: '2026-12-26'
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
editorial_version: v2
---


*证据口径截至 2026 年 12 月 16 日 22:10（北京时间）。*

## 结论

清程极智在单台 8×昇腾 950DT 上跑 DeepSeek-V4.1-Flash，拿出了两组单路解码数字：四条真实提示词做到 **1,055–1,321 token/s**；AgentX 轨迹回放在固定投机接受率 0.502 下，平均用户输出约 **843 token/s**。前者展示高命中请求的生成速度；后者用于观察相同接受率假设下服务端能跑多快，**不能用这批输出评价智能体是否真的完成了任务**。目前公开的是独立 Apptainer 二进制镜像、启动文档和部分测试条件；这套优化尚不能算作赤兔主线已经交付，也没有公开证据能把成绩锁定到 1214 权重。

工程上真正有料的是它怎么压短单轮解码：FP4 权重不展开，把格式转换挪到更小的激活侧；八卡分着算每个专家，靠通道轮换消掉对齐空算；再把本地计算、跨卡归约和采样的交接塞进融合内核。这是一条面向低并发、小批量的路径。想拿它给多租户上线定容量，先补齐同质量、同延迟目标下的并发曲线。

## 一、两种成绩分开看

| 实验 | 公开条件 | 结果 | 能说明什么 |
| --- | --- | ---: | --- |
| 单提示词：背诵四篇古文 | 不组 batch，不开思考；temperature=1、top_p=1 | 接受 4.25/5；1,321 token/s | 公开四例中的最高值，不是随机线上流量的均值 |
| 单提示词：默写四首长诗 | 同上 | 3.75/5；1,191 token/s | 真实采样路径下的一个例子 |
| 单提示词：写十种 Python 算法模板 | 同上 | 3.60/5；1,156 token/s | 提示词是代码任务，不等于验证代码通过 |
| 单提示词：整理三类命令 | 同上 | 3.20/5；1,055 token/s | 命中较低时仍有较高生成速率 |
| AgentX Harness 1.0.7 | `semianalysis_cc_traces_weka_062126`，并发参数 1，固定接受率 0.502 | 用户输出均值 843.01；有效解码 843.51、活跃解码 846.80 token/s；ITL 均值 1.19 ms、P99 1.58 ms | 回放轨迹上的合成解码性能，不是 agent 成功率、生产 QPS 或整任务耗时 |

四条自然提示词出自[镜像 README](https://github.com/thu-pacman/chitu/blob/public-main/docs/zh/LOW_LATENCY_INFER_ON_950.md)，AgentX 数据出自[发布报道](https://mp.weixin.qq.com/s?__biz=MzA3MzI4MjgzMw==&mid=2651080768&idx=1&sn=14f7d9ba9ce2e2abde68f0630247962a)贴出的测试图和复现说明。时间到第二个 token 的均值 / P99 为 4.47 / 5.01 ms，不能写成 TTFT；报道也明确指出这一版未优化 Prefill。用户吞吐、token 间隔、首字等待和整条任务时间分母不同。Harness 的并发参数约束会话或请求树，不能只凭参数就断言子请求一定没有重叠；参看 [AgentX 方法](https://github.com/SemiAnalysisAI/agentx-harness/blob/master/docs/benchmark-modes/semianalysis-agentx-faq.md)和[固定版本](https://pypi.org/project/agentx-harness/1.0.7/)。

固定接受率本身并非不合理。真实回放轨迹保住了负载形状，匿名文本却未必保留原任务的投机命中分布，模拟接受正好拿来对齐基准。问题在于**控制了均值，不等于控制了接受长度分布**，也没有保留模型语义。[InferenceX 的 Golden AL](https://github.com/SemiAnalysisAI/InferenceX/blob/main/inferencex-e2e/infx/golden_al_distribution/README.md)会按模型与推测配置区分基准；[vLLM 配方](https://github.com/vllm-project/recipes/blob/main/models/deepseek-ai/DeepSeek-V4.1-Flash.yaml)列出五 token 的 DSpark、黄金长度 3.51。若按“五个候选、每轮另发一个目标 token”的口径，`1 + 5 × 0.502 = 3.51`，数字正好对上。[Golden YAML](https://github.com/SemiAnalysisAI/InferenceX/blob/main/inferencex-e2e/infx/golden_al_distribution/deepseek-v4.1-flash__dspark__native__probabilistic-block.yaml)还明确区分 K=5 的 thinking-on/high 3.51 和 thinking-off 4.07；不能据此认定镜像采用同一分布、验证细节或正式榜单口径。README 写得很直白：这个参数会忽略 EOS，输出会出错，跑真实任务必须关掉。

**一个可复算的检查：**假设表中的接受长度不含额外目标 token，用 `(接受长度 + 1) / 输出速度` 反推，四条提示词约为 **3.97、3.99、3.98、3.98 ms/轮**。将同一假设用到 AgentX，`3.51 / 843.01 ≈ 4.16 ms/轮`。两者说明高 tok/s 与一轮发出多个 token 相容；这不是 profiler 测量，也不意味着每次模型前向或每个流式包只等 0.76 ms。发布方报道相对 DeepInfer / vLLM-Ascend 为 2.6× / 5.3×；没有可核对的三方同版本、同权重、同采样、同缓存与逐请求日志，就不据此给引擎做普遍排名。[DeepInfer 的公开昇腾部署配置](https://github.com/deepseek-ai/DeepInfer)也不是此处的基线配置。

## 二、单轮解码省在哪里

![解码模块和数据流：激活拆分、权重分片、八卡融合和验证]({{ '/assets/chitu-950dt-decode-flow.svg' | relative_url }})

### FP4 权重不展开，转换成本移到激活侧

低并发时，庞大的专家矩阵搬上来只喂给少数几个 token。对照路径的做法是把 MXFP4 权重展开成 FP8 再送进矩阵单元。[DeepGEMM-Ascend](https://github.com/deepseek-ai/DeepGEMM-Ascend/blob/main/README.md)的接口可以接 FP8×FP4，但接口精度不等于 Cube 内部输入精度，清程方案则保留压缩权重，把 MXFP8 激活表示成六路带缩放的 FP4 分量。Cube 对同一份权重做分量乘法，Vector 再以 FP32 合并。省略缩放符号，式子就是 `W·x = Σ_i W·x_i`。例如原文用 1.625 展示分量之和能还原原值；这解释的是**激活拆分本身**，不保证整个模型、归约次序或采样逐位相同。六路计算也不等于实际一定执行六倍时长：公开材料描述权重块复用与预取，仍缺各分支指令、活跃周期和 HBM 计数。

从工程上看，能赢要满足：省下的权重搬运及格式展开时间，大于多路 Cube 运算、Vector 合并及新增同步中没有被隐藏的部分。两条路径都可能从 HBM 读压缩权重，所以省掉的主要是重排和片上搬运，HBM 读字节未必减半。小 batch 容易满足；batch 变大后同一权重本来就能喂更多 token，原来的搬运成本被摊薄，瓶颈可能切回算力。建议将**同一轮的 HBM 实际读取量**、Cube/Vector 活跃时间、跨卡等待分开，不用“总模型参数 × 精度”直接倒算 MBU，也不用峰值 FP4 算力推 MFU。

### 八卡 TP：轮的是工作，不是权重

普通 EP 按专家放置，在一条请求只选六个路由专家时，搬运和计算可能集中在少数卡。清程改成把每个专家的中间通道铺到八卡上，让所有卡一起干活。但这里有个对齐坑：专家宽 2,304，均分到八卡是 288；Down 投影按公开要求得 64 对齐，每卡补到 320 的话，2,304 个有效通道会膨胀成 2,560 个计费通道，白多算 **11.1%**。

办法很巧：两卡配一对，各留 256 个专属通道，再共同复制一份 64 通道。某个专家由一张算 320、另一张算 256，下个专家对调；六个专家时两卡各做三重三轻。于是每专家成对只算 576 个有效通道，相对 640 个补齐通道少算 10%；轮换的是任务归属，不是每轮跨卡搬那组权重。代价是复制权重、卡间仍需归约；这个算式也没有计共享专家或整体模型的峰值显存。多 token 合批后是否维护同样的均衡，要看真实路由与调度。

### 融合：把层间等待压进内核

| 报道披露的融合项 | 数据如何走 | 后续最值得拆的指标 |
| --- | --- | --- |
| MoE + TP 通信 | 专家投影、激活和本地加权合并后，在同一内核跨八卡求和 | 每层完成时间、归约尾部等待；不是通信流量为零 |
| 复用层注意力 | 沿用已有稀疏索引，将归一化、Q 投影、滑窗 KV 写入和稀疏注意力放在一起 | KV 命中、索引读、长上下文尾部；不是所有层都省掉索引 |
| 注意力输出 + 通信 | 卡内连续跑两级输出投影，再做卡间汇总 | 减少的中间同步及字节，最终汇总仍在 |
| 词表分片采样 | 先各卡计算分片 logits 并筛选，再在设备间交换必要信息 | 不传全量 logits 不等于不通信；验证采样和结束条件 |

上述是发布方披露的设计，不是对镜像的源码审计，也没有逐项消融能把 843 或 1,321 分摊给四个模块。但方向很对：把单 token 生成里的小算子、设备间等待和 HBM 往返捆在一起治，专砍小批量下的固定开销。

## 三、放回清程极智的技术路线里看

| 公开节点 | 原来要解决的问题 | 与本次方案的关系 |
| --- | --- | --- |
| 2025 年 3–4 月赤兔 v0.1.0–0.3.0 | 在线 FP8→BF16、FP4→FP8/BF16，让已有设备先能跑权重；CPU/GPU 异构路径降低显存门槛 | 那时侧重适配格式，这次在有 FP4 矩阵路径的设备上反过来保留压缩权重 |
| 2025 年 6–12 月 v0.3.5–0.5.0 | 昇腾 910B 支持，扩展多硬件，再推进集群部署 | 证明公开引擎的适配路线，不证明这次独立镜像的内核已经合入 |
| 2026 年 7 月 v0.6.0 | `chitu.run` 多节点、多实例和 P/D 分离 | 决定请求放哪、KV 怎么过边界，与压缩单机每轮 Decode 是两条链 |
| 2026 年 CANN Bench / KernelMan | 模型生成算子，工具编译、跑正确性和性能，实测反馈再改 | 有助覆盖更多形状和调度组合；算子榜不是整服务榜 |
| 2026 年 12 月 950DT 镜像 | 在八卡固定配置证明低并发解码路径可运行 | 提供二进制复现入口；核心实现合入、生产并发和长期运行仍待验证 |

时间线对照[赤兔公开仓](https://github.com/thu-pacman/chitu)和[清程极智的早期开源公告](https://www.qc-ai.cn/news/te7upl2wkvqrey3703yl6c4x)。周边还有清华 PACMAN 团队的两项工作：[FastDecode](https://arxiv.org/abs/2403.11421) 把内存受限的 KV attention 挪到分布式 CPU 侧，[FasterMoE](https://pacman.cs.tsinghua.edu.cn/~zjd/projects/fastermoe/) 主打 MoE 调度和通算重叠。问题意识一脉相承，但它们分别是论文系统和学术项目，和这次镜像里的具体实现及成绩要分开看。

同期行业里还冒出另外两条路线。[曙光的 scaleX40 公告](https://www.sugon.com/product/storage/news_detail/3087?cate_p_id=)给出了赤兔跑 Kimi K3.1 Pro 的成绩：约 85K 输入长度、同 TTFT 门槛下做到 **20.26M 输入 token/min**，称领先未具名对照约 19%。这是长提示词的输入吞吐，和 950DT 的单用户输出速度根本不在一个维度。赤兔路线图还列了[异构集群降成本](https://mp.weixin.qq.com/s/0EYaYTapomicdG_f0jQDJg)，把 P 和 D 拆到不同硬件上，成败系于 KV 格式、转运和两边供需配平；公开数字还不够重算全栈成本。[赤兔 CLI](https://github.com/thu-pacman/chitu/blob/public-main/docs/en/CLI.md#argument-multi_instpd_disaggregationkv_transfer_backend) 已经带了独立 P/D 并行配置和 Mooncake/NCCL 转运开关，厂商两次实验具体怎么配的还得看部署日志。

这三条线分别解决生成流畅度、长输入消化和混部成本，各自独立，没法把成绩乘到一块。另一端的对照可以看 [DeepInfer 的投机解码 FAQ](https://github.com/deepseek-ai/DeepInfer/blob/main/doc/inference_deployment_qa.md#speculative-decoding)：在 EP64/DP64 上把固定验证改成动态验证，每 rank 并发 16/60/96 时，估算吞吐变化分别是 −1.5%、+5.4%、+11.0%。这给八卡方案提了个醒——验证策略必须跟着批量一起调。

KernelMan 最准确的定义是**实机算子搜索闭环**：写候选、编译、逐形状校验、上板计时、再迭代。[CANN Bench 2](https://arxiv.org/html/2612.04382v1)的分层测试和硬件锚定得分能筛掉只在公开样例快的实现，但仍不能回答端到端稳定性、资源争抢或移植成本。团队报告的榜单阶段性成绩不等于当前榜首；更不能从榜单推导“自动优化贡献了多少服务收益”。接下来最值得公开的，是固定内核接口、测试形状与误差标准，以及融合开关和手写基线的消融。

## 四、部署前先跑这两条实验

1. **先复现回放，再跑实任务。** 镜像是 aarch64 SIF，内置 CANN 9.2.2；README 配的是 8×96 GB、指定驱动、宿主通信库和独立挂载的模型。固定镜像哈希、权重 revision、驱动和 Harness/数据版本；先按 0.502 重做性能，记录原始请求日志和接受长度分布，再关闭合成接受，用同模型和固定任务验证正确率、工具结果、长序列停止条件与自然接受率。镜像日期字样 20261211 不能证明权重是 1017，也不能证明是 1214；记录权重哈希才有答案。
2. **从 C1 一路扫到容量拐点。** 按短/长请求、缓存冷热、并发和到达率分开压测，把排队、TTFT、首个与后续生成包、P99 ITL、工具耗时、重试和整任务完成拆开记。同权重同硬件下先做三组消融：MTP 开关、原路径对六路拆分、融合开/关，再去比多副本和调度策略。硬件侧记下八卡 HBM 占用与读字节、设备功耗和链路利用率。横评统一用**满足 TTFT/ITL 目标且验收通过的任务/小时/节点**；单用户 token/s 衡量的是交互手感，卖给多租户得靠并发账。

这次发布很适合作为低延迟服务档位的验证起点。能否把同样的机制带到高并发、低命中或长 agent 任务，取决于投机节省的轮数、原本被摊薄的权重读取，以及跨卡同步尾部。先拿完整请求的实测数据回答这三个问题，再拍板节点和带宽怎么配。
