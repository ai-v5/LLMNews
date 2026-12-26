---
layout: post
title: "AI 日报：星辰 4.1 上架原生权重，TransferQueue 合入 Rust 控制器，GB200 重测 KV 预算"
date: 2026-11-26T05:31:00+08:00
last_modified_at: "2026-12-22"
summary: "Xing4.1-Preview 补齐 MindSpore 原生权重；TransferQueue 新增可选 Rust 控制器；InferenceX 移除额外主机 DRAM 重测 MiniMax；昇腾合入细粒度 TP；百炼上线决策模型，Claude Code 接入远程 Skills。"
section: daily
label: "AI 动态"
tags: [星辰, 昇腾, TransferQueue, GB200, KV Cache, 智能体]
demo: false
sources:
  - title: "Xing4.1-Preview：MindSpore 原生权重提交"
    url: "https://huggingface.co/XingChen-AGI/Xing4.1-Preview-MindSpore/tree/3cea0634dc6e8509ddb4ab6182245280ba104ebb"
  - title: "FlagOS：Xing4.1-Preview 多芯片适配"
    url: "https://flagos.csdn.net/6b064e4040858c2d881db546.html"
  - title: "TransferQueue #223：可选 Rust 控制器"
    url: "https://github.com/Ascend/TransferQueue/pull/223"
  - title: "InferenceX #5226：移除额外 DRAM 并重测"
    url: "https://github.com/SemiAnalysisAI/InferenceX/pull/5226"
  - title: "vLLM-Ascend #21624：Kimi 细粒度 TP"
    url: "https://github.com/vllm-project/vllm-ascend/pull/21624"
  - title: "阿里云百炼：11 月 25 日北京地域模型发布记录"
    url: "https://help.aliyun.com/en/model-studio/newly-released-models"
  - title: "Claude Code v2.1.332 发布记录"
    url: "https://github.com/anthropics/claude-code/releases/tag/v2.1.332"
---

本文汇总北京时间 2026 年 11 月 26 日 05:31 之前 24 小时的公开发布与上游合入。全文时间统一使用北京时间；厂商仅给出发布日期的条目保留日期粒度。数据取自原作者测试、上游基准记录和官方文档。

## 1. Xing4.1-Preview 补齐 MindSpore 原生权重，适配测试露出首 token 代价

11 月 25 日 09:13，官方模型仓库出现了首个带权重的可见提交。该[固定修订](https://huggingface.co/XingChen-AGI/Xing4.1-Preview-MindSpore/tree/3cea0634dc6e8509ddb4ab6182245280ba104ebb)包含 128 个 safetensors 分片，总计约 573.19 GB（533.82 GiB）；部署存储、拉取和校验就得按这个体量预留预算。此前修订没有这些分片，这次落地的是 11 月 23 日权重公告之后的原生格式文件，提交范围仅限权重本身，恢复原训练所需的优化器、数据和运行时状态不在仓内。

同日 [FlagOS 适配报告](https://flagos.csdn.net/6b064e4040858c2d881db546.html)给了一组同硬件对照：8 卡 NVIDIA、vLLM 0.24.0、W8A8、并发 64、1K 输出。输入从 4K 拉到 16K 再到 32K，输出吞吐分别提升 6.8%、4.1%、1.7%，平均每输出 token 时间下降 8.6%、18.7%、20.9%，但平均首 token 时间上升 11.8%、21.5%、6.0%。稳态吐字明显更快，代价是首包变慢，而且吞吐涨幅随上下文拉长收窄。这组数据量的是整套软件栈的差异，榜单里其他适配各自用了不同框架和权重精度。

模型文件、可恢复训练状态和可交付推理服务是三类完全不同的产物。做推理选型时，建议把首 token 和逐 token 延迟门槛绑在一起卡，再算真实有效吞吐、MFU 和成本；单看一个均值或跨芯片归一图，很容易误判。

## 2. TransferQueue 合入 Rust 控制器，先盯元数据尾延迟

11 月 25 日 10:44，[TransferQueue #223](https://github.com/Ascend/TransferQueue/pull/223) 合入主干。Rust 后端目前作为可选项提供，默认路径仍是 Python。作者在单台主机上压测：128 条 TCP ZMQ 连接、4,096 条活跃样本，控制器绑在 4 个物理核。索引跨度为 4,096 时，闭环元数据请求率从 1,917 拉到 65,819 RPC/s；活跃样本不变、跨度扩到 262,144 时，从 158 飙到 66,786 RPC/s。跨度放大 64 倍，Python 控制器吞吐塌到百余次，Rust 后端依然稳在 6.6 万 RPC/s 上下。

另一定速到达测试把客户端排队也算了进去。稀疏索引配置下，满足计划到达至完成 P99 ≤25 ms 且确认窗口零丢弃、零错误、零超时的最高试验速率，从 90 推到了 64,000 RPC/s。一旦带上排队延迟约束，旧实现的有效容量只剩两位数。这次变动把元数据负载、索引结构和实现语言一起换了，量到的是控制面本身；样本吞吐、GPU 通信带宽和训练加速得另外单测。截至整理时，[最新稳定 Release](https://github.com/Ascend/TransferQueue/releases/tag/v0.1.12) 仍是 v0.1.12，想上生产还要等发版节奏。

高并发 rollout 排查瓶颈时，我会把三层数据拆开记：控制面 RPC 排队、轨迹数据面字节量、learner 实际消费的样本数。先测清每个有效样本组要打多少次控制请求，才能把控制器压测数字折算成系统预算。

## 3. InferenceX 重测 GB200：均值几乎没动，首 token 长尾炸穿红线

11 月 25 日 12:45，[重测任务](https://github.com/SemiAnalysisAI/InferenceX/actions/runs/45490780339)标记成功；12:50，[配方修订 #5226](https://github.com/SemiAnalysisAI/InferenceX/pull/5226) 合入。原先 GB200 上跑 MiniMax-M3.1-Flash FP4 的 Dynamo-SGLang 分离式配方，在没有推理 worker 的基础设施节点上额外部署了 600 GB Mooncake KV 存储，超出了项目的资源计入规则。删掉这部分池子后，团队重跑了五个分离式点。下面的旧数据已经退出有效成绩表，只用来对照前后落差。

五个同配置测试点中，平均 QPS 只降了 0.46%–2.45%，P95 TTFT 却拉长了 12.42%–62.12%。看 2P、并发 480 这一档最直观：平均 QPS 从 21.95 掉到 21.61，P95 TTFT 从 2.73 秒跳到 4.43 秒。如果只扫均值，几乎看不出波澜；按每配置 P95 TTFT ≤4 秒卡线，这一档直接从过关掉到了超线（这里判的是整档配置的分位数，逐请求 goodput 需另算）。两次运行的请求到达、机器和系统条件未必逐项对齐，想拟合 DRAM 容量的因果曲线还得另做受控实验。此外，[#1860 回填修订](https://github.com/SemiAnalysisAI/InferenceX-app/pull/1860) 把这次重测标为追加回填，另外九个未受影响的聚合式点继续有效。

外部 KV 池放多大、挂在哪类节点、算不算进账单，会直接改写一张延迟门槛图上的达标点。看分离式基准时，先把账本里的内存边界核对清楚，再比吞吐。

## 4. 昇腾 Kimi 细粒度 TP：权重借 DP 轴摊平，KV 留在请求 owner

11 月 25 日 21:24，[vLLM-Ascend #21624](https://github.com/vllm-project/vllm-ascend/pull/21624) 合入。它允许运行时沿 DP 轴分摊选定的 KDA 投影、共享专家等权重，同时把卷积、递归状态和注意力/KV 留在请求 owner 上。代价是每步要多做输入交换、投影分片恢复和输出归约；被测布局里的路由专家仍走独立的 EP64。对 Kimi 来说，QKV/G 和共享专家路径要求原生 TP、PCP、DCP、PP 全设为 1，并且依赖分离式 decode 的图执行、重算调度和对应 offload 连接器。

作者按张量和量化 scale 估算，localTP8 让 7 组目标权重从每卡 64.862 GiB 降到 8.108 GiB；分摊收益限于这 7 组权重。早期修订在八台 A5、64 NPU 上跑过 decode 对比：等额 33 GiB/卡 KV 预算、模拟 128K 前缀、1,024 输出，对照为 DP8 TP8 DCP8，新配置为 DP64 TP1 localTP8：

| 客户端并发 | 对照→新配置：平均 TPOT | 对照→新配置：输出 tok/s |
|---:|---:|---:|
| 256 | 27.87→26.14 ms | 8,796→9,140 |
| 512 | 41.83→33.06 ms | 11,262→13,392 |

把门槛定在 30 ms 平均 TPOT，两档里只有并发 256 在两组配置下都过线。并发 512 虽然压低了 8.77 ms、吞吐涨了 2,130 tok/s，但两组都落在延迟红线外，算不上达标容量。另外，这轮改动同时拧了 DP、TP、DCP 三个旋钮，测试又采用合成投机接受长度和确定性路由，EP 的单独贡献无法拆开，完整 P→D 传输和真实任务质量也还要上真流量验一遍，外推前需要重压。

## 5. 阿里云百炼上线 `decision-model`，把分类、是非和评分拆成专用入口

11 月 25 日，北京地域[发布记录](https://help.aliyun.com/en/model-studio/newly-released-models)新增 `decision-model`。按[服务规格](https://help.aliyun.com/en/model-studio/decision-model-stable)，这是一个面向文本和图像的专用决策接口，能并行返回分类、是非或评分的概率与置信信息。它交付的是固定结构的结果，通用生成接口的任意 JSON schema 和函数调用不在其能力范围内。记录日期对应北京地域上线时间，其他地域节奏各自独立。

工单路由、轻量校验这类确定性高的环节，很适合切到这种固定入口，把低置信度和高风险样本留给后续推理或人工。替换通用 LLM 之前，我会先拿同一批真实业务决策跑对照，把置信度校准、低置信度回退率、错误代价和端到端耗时都量清楚——接口吐出了概率值，校准得好不好、到底快多少，都要拿线上样本说话。

## 6. Claude Code 接入 MCP 服务端 Skills，托管流程与执行授权分开

11 月 25 日 09:32，[Claude Code v2.1.332](https://github.com/anthropics/claude-code/releases/tag/v2.1.332) 发布。新版支持 MCP 服务端托管的 Skills（beta），在命令菜单里按服务端名称区分，同时新增 `PreSkillShellCommand` hook，用于在技能或命令加载阶段拦截内联 shell 指令。[Anthropic 的功能说明](https://claude.com/fr/resources/articles/skills-over-mcp-tasks-and-more)同期介绍了更宽的产品进展：Claude 的 Tasks 和 Elicitation 已普遍可用，文件上传后续推出；CLI v2.1.332 这次上线的就是远程 Skills 和这个 hook 两项。

把工具使用流程下沉到服务端，能省去各个客户端重复维护手册的麻烦；但信任哪份指南、放行哪些工具调用和外部写操作，执行拍板权仍留在客户端手里。上线接入前，建议把三个场景单测一遍：服务端版本升级、运行中途等待用户输入、权限被拒后的状态恢复。

## 今日判断

这几条新闻最值钱的落点在于**资源账和验收标准**，比单纯盯峰值倍数管用得多。做部署和评测时，把权重归属和请求状态归属拆开，把控制器 RPC 和训练样本拆开，再把计入账本的 DRAM 容量、平均吞吐和过延迟线的配置点绑在一起报。另外可以对照今天的[缓存命中的三道正确性闸门]({{ '/2026/11/26/ascend-kv-hit-correctness-gates/' | relative_url }})，把只看吞吐容易漏掉的正确性验收补齐。
