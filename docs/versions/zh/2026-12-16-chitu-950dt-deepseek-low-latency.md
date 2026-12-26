---
title: "赤兔如何在昇腾 950DT 跑到 1321 token/s"
date: 2026-12-16T22:10:00+08:00
summary: "拆开清程极智八卡低延迟解码的三项优化，区分 843 token/s 的合成回放与真实生成，并追溯赤兔和 KernelMan 的相关工作。"
section: explainer
label: "推理系统"
tags: [昇腾, DeepSeek, 赤兔, AgentX]
demo: false
last_modified_at: "2026-12-16"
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
layout: post
lang: zh-CN
version_of: /2026/12/16/chitu-950dt-deepseek-low-latency/
permalink: /2026/12/16/chitu-950dt-deepseek-low-latency/v1/
alternate: /en/2026/12/16/chitu-950dt-deepseek-low-latency/v1/
---

*证据口径截至 2026 年 12 月 16 日 22:10（北京时间）。*

## 先看结论

清程极智在单台 **8×昇腾 950DT** 上，用 DeepSeek-V4.1-Flash 做出了两类单路解码成绩：四条真实提示词得到 **1,055–1,321 token/s**；AgentX 轨迹回放在 **固定投机接受率 0.502** 时，平均用户输出吞吐约 **843 token/s**。前者展示高命中请求的生成速度；后者用于观察相同接受率假设下服务端能跑多快，**不能用这批输出评价智能体是否真的完成了任务**。目前公开的是独立 Apptainer 二进制镜像、启动文档和部分测试条件；这套优化尚不能算作赤兔主线已经交付，也没有公开证据能把成绩锁定到 1214 权重。

更值得看的是它怎么把单轮解码做短：**FP4 权重不展开，拆更小的激活；八卡分着读每个专家，并用通道轮换消除对齐空算；最后把本地计算、跨卡归约和采样的交接挪进融合内核。** 这是一条针对低并发、批量很小的路径。要拿它给多租户上线定容量，还缺同质量、同延迟目标的并发曲线。

## 一、先把两种成绩分开

| 实验 | 公开条件 | 结果 | 能说明什么 |
| --- | --- | ---: | --- |
| 单提示词：背诵四篇古文 | 不组 batch，不开思考；temperature=1、top_p=1 | 接受 4.25/5；1,321 token/s | 公开四例中的最高值，不是随机线上流量的均值 |
| 单提示词：默写四首长诗 | 同上 | 3.75/5；1,191 token/s | 真实采样路径下的一个例子 |
| 单提示词：写十种 Python 算法模板 | 同上 | 3.60/5；1,156 token/s | 提示词是代码任务，不等于验证代码通过 |
| 单提示词：整理三类命令 | 同上 | 3.20/5；1,055 token/s | 命中较低时仍有较高生成速率 |
| AgentX Harness 1.0.7 | `semianalysis_cc_traces_weka_062126`，并发参数 1，固定接受率 0.502 | 用户输出均值 843.01；有效解码 843.51、活跃解码 846.80 token/s；ITL 均值 1.19 ms、P99 1.58 ms | 回放轨迹上的合成解码性能，不是 agent 成功率、生产 QPS 或整任务耗时 |

四条自然提示词来自[镜像 README](https://github.com/thu-pacman/chitu/blob/public-main/docs/zh/LOW_LATENCY_INFER_ON_950.md)，AgentX 数字来自[发布报道](https://mp.weixin.qq.com/s?__biz=MzA3MzI4MjgzMw==&mid=2651080768&idx=1&sn=14f7d9ba9ce2e2abde68f0630247962a)披露的测试图及复现说明。时间到第二个 token 的均值 / P99 为 4.47 / 5.01 ms，不能写成 TTFT；报道也明确指出这一版未优化 Prefill。用户吞吐、token 间隔、首字等待和整条任务时间分母不同。Harness 的并发参数约束会话或请求树，不能只凭参数就断言子请求一定没有重叠；参看 [AgentX 方法](https://github.com/SemiAnalysisAI/agentx-harness/blob/master/docs/benchmark-modes/semianalysis-agentx-faq.md)和[固定版本](https://pypi.org/project/agentx-harness/1.0.7/)。

固定接受率本身并非不合理。真实回放轨迹保留负载形状，匿名文本不必然有原任务的投机命中分布，模拟接受可用来控制变量。问题在于**控制了均值，不等于控制了接受长度分布**，也没有保留模型语义。[InferenceX 的 Golden AL](https://github.com/SemiAnalysisAI/InferenceX/blob/main/inferencex-e2e/infx/golden_al_distribution/README.md)会按模型与推测配置区分基准；[vLLM 配方](https://github.com/vllm-project/recipes/blob/main/models/deepseek-ai/DeepSeek-V4.1-Flash.yaml)列出五 token 的 DSpark、黄金长度 3.51。若按“五个候选、每轮另发一个目标 token”的口径，`1 + 5 × 0.502 = 3.51`，数字正好对上。[Golden YAML](https://github.com/SemiAnalysisAI/InferenceX/blob/main/inferencex-e2e/infx/golden_al_distribution/deepseek-v4.1-flash__dspark__native__probabilistic-block.yaml)还明确区分 K=5 的 thinking-on/high 3.51 和 thinking-off 4.07；不能据此认定镜像采用同一分布、验证细节或正式榜单口径。README 明说该参数忽略 EOS，输出会错误，真实任务应关闭。

**一个可复算的检查：**假设表中的接受长度不含额外目标 token，用 `(接受长度 + 1) / 输出速度` 反推，四条提示词约为 **3.97、3.99、3.98、3.98 ms/轮**。将同一假设用到 AgentX，`3.51 / 843.01 ≈ 4.16 ms/轮`。两者说明高 tok/s 与一轮发出多个 token 相容；这不是 profiler 测量，也不意味着每次模型前向或每个流式包只等 0.76 ms。发布方报道相对 DeepInfer / vLLM-Ascend 为 2.6× / 5.3×；没有可核对的三方同版本、同权重、同采样、同缓存与逐请求日志，就不据此给引擎做普遍排名。[DeepInfer 的公开昇腾部署配置](https://github.com/deepseek-ai/DeepInfer)也不是此处的基线配置。

## 二、一个解码轮次到底省在哪里？

![解码模块和数据流：激活拆分、权重分片、八卡融合和验证]({{ '/assets/chitu-950dt-decode-flow.svg' | relative_url }})

### FP4 权重不展开，转换成本移到激活侧

低并发时，专家的大矩阵搬来只给很少几个 token 用。公开报道的对照路径把 MXFP4 权重展开为 FP8 再进矩阵单元。[DeepGEMM-Ascend](https://github.com/deepseek-ai/DeepGEMM-Ascend/blob/main/README.md)的接口可以接 FP8×FP4，但接口精度不等于 Cube 内部输入精度，清程方案则保留压缩权重，把 MXFP8 激活表示成六路带缩放的 FP4 分量。Cube 对同一份权重做分量乘法，Vector 再以 FP32 合并。把缩放省略在符号里，就是 `W·x = Σ_i W·x_i`。例如原文用 1.625 展示分量之和能还原原值；这解释的是**激活拆分本身**，不保证整个模型、归约次序或采样逐位相同。六路计算也不等于实际一定执行六倍时长：公开材料描述权重块复用与预取，仍缺各分支指令、活跃周期和 HBM 计数。

从工程上看，能赢要满足：省下的权重搬运及格式展开时间，大于多路 Cube 运算、Vector 合并及新增同步中没有被隐藏的部分。两条路径都可能从 HBM 读压缩权重，省重排或片上搬运不代表 HBM 字节减半。小 batch 容易满足；batch 变大后同一权重本来就能喂更多 token，原来的搬运成本被摊薄，瓶颈可能切回算力。建议将**同一轮的 HBM 实际读取量**、Cube/Vector 活跃时间、跨卡等待分开，不用“总模型参数 × 精度”直接倒算 MBU，也不用峰值 FP4 算力推 MFU。

### 八卡 TP：轮的是工作，不是权重

普通 EP 按专家放置，在一条请求只选六个路由专家时，搬运和计算可能集中在少数卡。这里把每个专家的中间通道沿八卡铺开，八张卡都有活干。问题是专家宽 2,304，均分得到 288，Down 投影公开口径要求 64 对齐；每卡补到 320 会将 2,304 个有效通道变成 2,560 个计费通道，比有效通道多 **11.1%**。

把每两卡作为一对：各自留 256 个专属通道，再复制共同的 64 通道。某个专家由一张算 320、另一张算 256，下个专家对调；六个专家时两卡各做三重三轻。于是每专家成对只算 576 个有效通道，相对 640 个补齐通道少算 10%；轮换的是任务归属，不是每轮跨卡搬那组权重。代价是复制权重、卡间仍需归约；这个算式也没有计共享专家或整体模型的峰值显存。多 token 合批后是否维护同样的均衡，要看真实路由与调度。

### 融合：目标是减少层与层之间的等待

| 报道披露的融合项 | 数据如何走 | 后续最值得拆的指标 |
| --- | --- | --- |
| MoE + TP 通信 | 专家投影、激活和本地加权合并后，在同一内核跨八卡求和 | 每层完成时间、归约尾部等待；不是通信流量为零 |
| 复用层注意力 | 沿用已有稀疏索引，将归一化、Q 投影、滑窗 KV 写入和稀疏注意力放在一起 | KV 命中、索引读、长上下文尾部；不是所有层都省掉索引 |
| 注意力输出 + 通信 | 卡内连续跑两级输出投影，再做卡间汇总 | 减少的中间同步及字节，最终汇总仍在 |
| 词表分片采样 | 先各卡计算分片 logits 并筛选，再在设备间交换必要信息 | 不传全量 logits 不等于不通信；验证采样和结束条件 |

上述是发布方披露的设计，不是对镜像的源码审计，也没有逐项消融能把 843 或 1,321 分摊给四个模块。技术价值在把一次 token 生成中的小算子、设备间等待和 HBM 往返一起优化，尤其是小批量时的固定成本。

## 三、把这次发布放回清程极智的技术路线

| 公开节点 | 原来要解决的问题 | 与本次方案的关系 |
| --- | --- | --- |
| 2025 年 3–4 月赤兔 v0.1.0–0.3.0 | 在线 FP8→BF16、FP4→FP8/BF16，让已有设备先能跑权重；CPU/GPU 异构路径降低显存门槛 | 那时侧重适配格式，这次在有 FP4 矩阵路径的设备上反过来保留压缩权重 |
| 2025 年 6–12 月 v0.3.5–0.5.0 | 昇腾 910B 支持，扩展多硬件，再推进集群部署 | 证明公开引擎的适配路线，不证明这次独立镜像的内核已经合入 |
| 2026 年 7 月 v0.6.0 | `chitu.run` 多节点、多实例和 P/D 分离 | 决定请求放哪、KV 怎么过边界，与压缩单机每轮 Decode 是两条链 |
| 2026 年 CANN Bench / KernelMan | 模型生成算子，工具编译、跑正确性和性能，实测反馈再改 | 有助覆盖更多形状和调度组合；算子榜不是整服务榜 |
| 2026 年 12 月 950DT 镜像 | 在八卡固定配置证明低并发解码路径可运行 | 提供二进制复现入口；核心实现合入、生产并发和长期运行仍待验证 |

时间线以[赤兔公开仓](https://github.com/thu-pacman/chitu)为准，并对照[清程极智的早期开源公告](https://www.qc-ai.cn/news/te7upl2wkvqrey3703yl6c4x)。这条路线周边也有清华 PACMAN 团队的 [FastDecode](https://arxiv.org/abs/2403.11421) 与 [FasterMoE](https://pacman.cs.tsinghua.edu.cn/~zjd/projects/fastermoe/)：前者把内存受限的 KV attention 放到分布式 CPU 侧，后者工作的主轴是 MoE 的调度和通算重叠。它们有相近的系统问题意识，但分别是论文系统和学术项目，不能当作这次镜像的实现或性能证据。

同一时期还出现了两条不同的产业路径。[曙光的 scaleX40 公告](https://www.sugon.com/product/storage/news_detail/3087?cate_p_id=)给出赤兔跑 Kimi K3.1 Pro、约 85K 输入长度、同 TTFT 门槛下 **20.26M 输入 token/min**，称领先未具名对照约 19%。这是长提示的输入吞吐，不能和 950DT 的单用户输出速度横比。赤兔路线图还列了[异构集群降成本](https://mp.weixin.qq.com/s/0EYaYTapomicdG_f0jQDJg)：P 与 D 放在不同硬件，关键是 KV 格式、转运和两边供需配平；公开口径仍不足以复算全栈成本。[赤兔 CLI](https://github.com/thu-pacman/chitu/blob/public-main/docs/en/CLI.md#argument-multi_instpd_disaggregationkv_transfer_backend)已有独立 P/D 并行配置与 Mooncake/NCCL 转运选项，但不能把公开 CLI 当作两次厂商实验的精确部署日志。这三条线分别解决生成流畅度、长输入消化能力和资源组合成本，不能把成绩相乘。作为另一端的对照，[DeepInfer 的投机解码 FAQ](https://github.com/deepseek-ai/DeepInfer/blob/main/doc/inference_deployment_qa.md#speculative-decoding)给出 EP64/DP64 的固定到动态验证对照：每 rank 并发 16/60/96 时估算吞吐变化分别为 −1.5%/+5.4%/+11.0%，说明验证策略也要随批量调整，不是这次八卡成绩的横测。

KernelMan 最可信的描述是**实机算子搜索闭环**：写候选→编译→逐形状校验→上板计时→再改。[CANN Bench 2](https://arxiv.org/html/2612.04382v1)的分层测试和硬件锚定得分能筛掉只在公开样例快的实现，但仍不能回答端到端稳定性、资源争抢或移植成本。团队报告的榜单阶段性成绩不等于当前榜首；更不能从榜单推导“自动优化贡献了多少服务收益”。值得公开的下一份材料是固定内核接口、测试形状与误差口径，以及融合开关和人写基线的消融。

## 四、部署前，先做两条实验线

1. **先复现回放，再做实任务。** 镜像为 aarch64 SIF，包含 CANN 9.2.2；README 使用 8×96 GB、指定驱动、宿主通信库与单独挂载的模型。固定镜像哈希、权重 revision、驱动和 Harness/数据版本；先按 0.502 重做性能，记录原始请求日志和接受长度分布，再关闭合成接受，用同模型和固定任务验证正确率、工具结果、长序列停止条件与自然接受率。镜像日期字样 20261211 不能证明权重是 1017，也不能证明是 1214；记录权重哈希才有答案。
2. **从 C1 走到容量点。** 分别扫本地短/长请求、缓存冷热、并发与到达率；把排队、TTFT、首个与后续生成包、P99 ITL、工具耗时、重试和整任务完成分开。先在同权重同硬件下做 MTP 开关、原路径/六路拆分、融合 on/off，再比较多副本以及调度策略。记录八卡 HBM 容量和读字节、设备功耗、链路利用率。横向比较请用**符合 TTFT/ITL 目标且验收通过的任务/小时/节点**，不把单用户 tok/s 当作可售的多租户吞吐。

这次公开成果适合作为**低延迟服务档位**的验证起点。能否把同样的机制带到高并发、低命中或长 agent 任务，取决于投机节省的轮数、原本被摊薄的权重读取，以及跨卡同步尾部。先让完整请求的测量回答这三个问题，再决定节点和带宽怎么配。
