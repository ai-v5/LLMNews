---
layout: post
title: "AI 日报：文心开放 280B 权重，Agent 评测别只看跑完的任务"
date: 2026-11-25T05:34:00+08:00
summary: "文心 5.5 Flash Preview 开放三种权重包；MASSys 量化了高负载下的任务流失；两组实验拆解 PD 配比与稀疏索引带宽；Kimi 形状 MoE 算子给出同轮微基准；火山方舟一批旧模型到达下线节点。"
last_modified_at: "2026-12-22"
section: daily
label: "模型、推理与部署"
tags: [文心, 智能体, 推理系统, SLO, 稀疏注意力, MoE]
demo: false
sources:
  - title: "百度：ERNIE 5.5 Flash Preview 权重与许可"
    url: "https://huggingface.co/baidu/ERNIE-5.5-Flash-Preview"
  - title: "百度与 vLLM：11 月 24 日发布支持与技术说明"
    url: "https://vllm.ai/blog/2026-11-24-ernie-5-5-flash-preview"
  - title: "MASSys：论文 v1"
    url: "https://arxiv.org/html/2611.28671v1"
  - title: "SGLang 推理拆分对照：论文 v1"
    url: "https://arxiv.org/html/2611.29104v1#S5"
  - title: "IndexerStage：论文 v1"
    url: "https://arxiv.org/html/2611.28625v1"
  - title: "GC-MoE K3：论文 v1"
    url: "https://arxiv.org/html/2611.30542v1#S5"
  - title: "火山方舟：模型下线公告"
    url: "https://docs.volcengine.com/docs/ark/model-deprecation-notice?lang=zh"
---

文心 5.5 Flash Preview 开放的是后训练权重，想跑 1M 上下文还得单独算显存账。今天的几组推理实验指向同一个结论：评估系统实际能交付多少活，只看卡忙不忙、单算子快多少，或者跑完的那批任务拿几分，都会漏掉关键流失。

本文覆盖北京时间 11 月 24 日 05:34 至 11 月 25 日 05:34。论文按该窗口内的 arXiv 公告计入（作者提交时间可能更早），产品迁移按公告给出的生效节点收录。

## 1. 文心 5.5 Flash Preview 开放 280B/14B 权重，8×80 GB 示例只到 256K

11 月 24 日。[百度与 vLLM 的首日支持说明](https://vllm.ai/blog/2026-11-24-ernie-5-5-flash-preview)和[模型卡](https://huggingface.co/baidu/ERNIE-5.5-Flash-Preview)确认，此前仅走 API 的 Preview 现已开放下载。Preview 采用 Apache 2.0 许可，早先的 Base 继续沿用其原有许可。模型目前仍是后训练阶段的预览版，总参数 280B，每 token 激活 14B。默认权重包是 MXFP4 路由专家配其余 FP8，另提供 FP8 和 BF16 包，三个包都带 DSpark 草稿头。装载显存要按 280B 全量权重算，14B 对应的是单步计算量。

模型共 43 层：37 层 HCA 每 128 token 压成一个历史条目并保留 128-token 滑窗，其余 6 层 MLA-DSA 从完整历史里选 top-2048。按 1,048,576 token 粗估（忽略滑窗、索引和对齐），这 6 层 DSA 占了全部保留历史条目数的约 95%。由于各层数据表示可能不同，这个 95% 计的是条目数，显存字节占比需要另算；容量规划要按完整历史长度计入，top-2048 只是每步读取的条目数。[官方部署代码](https://github.com/baidu/vLLM-ERNIE#serve)里，四卡 Preview 示例设在 128K；8×80 GB 的 FP8 示例标称支持 256K，够不到 1M。建议选型时把权重、常驻 KV 与索引、长 prefill 临时空间拆成三笔账分开算。

## 2. MASSys：高负载下，Agent 得分和按时交付会各走各的

11 月 24 日 arXiv 公告。[MASSys v1](https://arxiv.org/html/2611.28671v1) 用多 Agent 真实工作流重放，对比了五套 serving 栈。在两张 H200、三组配对种子上，总提交速率从 0.05 提到 0.10 作业/秒后，五个后端在共同的 30 分钟到达窗口内，完成比例平均掉了约 32–40 个百分点。该比例按整段 30 分钟到达窗口统一结算，各任务共用窗口结束时刻；要看吞吐变化，还得另查每小时完成数。

一个 ResearchBench 种子把问题摊得很明白：Continuum/vLLM-Omni 产出可评分结果的任务从 22/22 变成 23/40。只看已评分任务，平均余弦分 0.777→0.785，看上去毫发无损；按全部提交折算，分数直接掉成 0.777→0.451。两组提交的任务集合不同，这组对照说明只给幸存样本打分会掩盖交付流失，模型质量变化需要同批任务另测。做 Agent 服务评测，建议同步报出提交数、按时可评分数、存活任务延迟和得分。如果迁到 Agentic RL，我会再加一项统计：真正进入训练的完整、合格且未过期轨迹组数量，把服务失败和模型零奖励分开记账。

## 3. 同一台四卡机，50% 忙和 99.7% 忙都会大量丢请求

11 月 24 日 arXiv 公告。[SGLang 五种架构对照](https://arxiv.org/html/2611.29104v1#S5)在一台 4×A100-40GB 服务器上跑 Qwen3-8B，重放固定请求。在 32K 输入、32 token 输出上限、0.8 req/s 的压力下，固定 TP2 prefill + TP2 decode 的 GPU 平均利用率只有 50.1%，失败率却高达 92.92%。统一 TP4 把卡跑到了 99.7% 利用率，调度队列峰值冲到 145，失败率仍有 89.58%。换成四个单卡副本，P95 端到端时延是 4.732 s。流量降到 0.4 req/s 时，PP4 把 P95 首 token 时间从单卡副本的 3.806 s 压到了 1.554 s。

这组实验跑在单卡放得下的小模型和静态切分上，真正值得抄作业的是它的诊断方法：盯住 prefill 和 decode 各自的队列有没有持续堆积，加上 KV 交接开销，再数同时满足两类时延目标的 req/s。这三个指标能帮你直接拍板，下一步该调配比、加副本还是砍并行通信。

## 4. IndexerStage：把索引搬出 HBM，换来一条逐层取数带宽账

11 月 24 日 arXiv 公告。[IndexerStage v1](https://arxiv.org/html/2611.28625v1) 抓住了 DSA 的一个实际痛点：选完 top-k 后虽然只读命中的 latent KV，但负责挑位置的 Indexer-K 还是得扫一遍全部可见历史。原型按层串流已封页的 Indexer-K，用共享暂存区复用本地 HBM，避免所有层的历史索引同时驻留；调度器同时检查链路带宽能不能逐层按时送达。

实验平台用了 16 张执行 H800 加 16 张做背板与搬运的 H800，走 NVLink/NVSwitch 全 GPU 互联。相对主机内存背板的 HiSparse，16K–64K 静态 decode 吞吐做到 1.08–1.14×。固定 latent-KV 背板路径后，64K 下靠放大批次仍拿到 1.10×，但如果固定 batch 24 开启串流，每输出 token 时间反而增加了 2.42%。工程上的账很清楚：释放 HBM 只有在批处理收益压过逐层搬运开销时才划算。算每卡吞吐和部署成本时，必须把那 16 张背板 GPU 算进分母。另外，这套实现与文心使用的 FlashIndexer 各自独立。

## 5. GC-MoE K3：按 GPU 内部角色拆瓶颈，比直接套加速倍数靠谱

11 月 24 日 arXiv 公告。[GC-MoE K3 v1](https://arxiv.org/html/2611.30542v1#S5) 用 CUDA Green Contexts 把 dispatch 和专家计算划给不同的 SM 分区，再靠每个 token 所需专家所在 rank 的就绪信号触发收尾。在 GB200 上跑 24 个 EP8/16/32 合成形状，完整 MoE FFN 子层相对同轮 SGLang-style 参考实现的时延比均值为 1.1324×。EP32 下，每 rank 2 token 能跑出 1.2222×，128 token 时收敛到 1.0413×，说明小批量下收益更明显。

这组数据测的是单层 CUDA Graph 重放，指标取各 rank 中位时延的最大值；论文另附的历史 vLLM 对照运行在另一套软件环境中。要不要把这类算子优化搬上生产，建议先量出完整 decode 步里该子层占多大比例，再在低并发、真实路由偏斜和尾时延场景下核对收益。

## 6. 火山方舟旧模型下线：推荐迁移和自动替代未必是同一个 SKU

11 月 24 日 14:00，北京时间。[方舟第十批下线公告](https://docs.volcengine.com/docs/ark/model-deprecation-notice?lang=zh)列出了这批特定版本模型的停服生效节点，个别 SKU 的下线日期有所不同。以 `deepseek-v4-pro-260425` 为例，公告推荐主动迁移到 `deepseek-v4-1-flash-261017`，表格里的自动替代却是 `deepseek-v4-1-flash-economy-261017`，且仅覆盖公告指明的可自动迁移接入点。代码里直传旧模型 ID 的服务，建议直接显式改配置切到目标 SKU，别指望平台帮你兜底重定向。这次停服范围限于方舟平台上的这批特定版本。

**延伸阅读：** [Loop-PP 专题]({{ '/2026/11/25/loop-pp-recurrent-training/' | relative_url }})从训练侧拆解了另一个容易看走眼的数字：共享权重省下了显存，循环结构却会在流水线里留出新的等待。
