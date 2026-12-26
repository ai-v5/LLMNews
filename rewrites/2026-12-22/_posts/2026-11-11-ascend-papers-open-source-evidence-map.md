---
title: "昇腾到底谁在用：论文实验与开源代码证据地图"
date: 2026-11-11T21:30:00+08:00
summary: "梳理大模型训练、强化学习、多模态、推理与系统研究中的昇腾公开证据，拆开论文实测、可执行代码和支持声明，并说明 torch_npu 检索的盲区。"
last_modified_at: "2026-12-22"
section: explainer
label: "昇腾生态调查"
tags: [昇腾, Ascend, 910B, torch_npu, 训练, 推理, 开源]
demo: false
sources:
  - title: "PanGu-α 原始论文"
    url: "https://arxiv.org/abs/2104.12369"
  - title: "CodeGeeX 原始论文"
    url: "https://arxiv.org/html/2303.17568"
  - title: "Intern Lumina U2 技术报告"
    url: "https://arxiv.org/html/2610.20818v1"
  - title: "Ascend Extension for PyTorch"
    url: "https://github.com/Ascend/pytorch"
  - title: "vLLM Ascend 官方项目"
    url: "https://github.com/vllm-project/vllm-ascend"
---

公开证据已经覆盖大模型训练、后训练、推理服务、多模态和底层系统，参与者也远不止华为。训练端从早期的 PanGu-α、CodeGeeX 延伸到运营商、互联网公司和高校；软件端并行跑着 PyTorch `torch_npu`、MindSpore 和直连 CANN 的 C++ 三条路线。

问题在于，“用了昇腾”常把四件事混成一锅：在昇腾上训过模型；论文在昇腾上做过单项算子或推理实验；开源仓库里实现了可选昇腾后端；厂商或社区放了一份移植文档。混在一个名单里，既会夸大生态，也会淹没真正扎实的工程进展。看这份清单时，与其数条目总数，不如逐条核对六个信息：谁在用、哪个阶段、哪代芯片、多大算力规模、来自论文实验还是仓库代码、还有哪些条件没交代清楚。

本稿汇总公开论文、技术报告、官方文档和开源仓库中的历史与近期记录，实验数字取自作者公开报告，仓库链接尽量锁定到具体提交。**修订说明（2026 年 11 月 11 日）：** 首版漏收了 SemBlock 和 SAID，本次补入开源表，并沿扩散语言模型、相关团队及算子/通信库扩大排查。SemBlock 自带可执行 NPU 路径，SAID 提供官方手工移植步骤，两篇论文的主实验都跑在非 910B 平台上。同时补入了 SGLang #23565 的 LLaDA2.1-flash 历史运行案例，并拆开记录原始测量、后续异配置结果和 PR 状态；覆盖缺口与补查做法见第六节。结构化清单同步更新，原有链接与记录标识保持稳定。

配套下载：[结构化证据清单（JSON）]({{ '/assets/data/2026-11-11-ascend-evidence-map.json' | relative_url }})。条目数记录的是证据项，不同于独立用户数。

## 一 先确定什么才算证据

### 证据等级

| 等级 | 纳入条件 | 证明了什么 | 仍需另查 |
|---|---|---|---|
| A 实验或实际运行 | 原始论文、技术报告、官方实验或单独标注的社区一手记录写明昇腾与运行场景 | 作者报告在该硬件上跑过指定工作负载 | 第三方复现、全生命周期使用、跨硬件普遍优势 |
| B 可执行实现 | 上游或身份明确的适配仓库含实际设备、分布式或算子调用 | 存在昇腾执行路径 | 具体功能、模型、版本和卡型的覆盖范围 |
| C 支持声明 | 官方安装指南、兼容列表、路线图或迁移文档 | 维护方声明的支持范围 | 论文实测与生产部署情况 |
| D 待核线索 | 搜索摘要、转载、型号不明的 NPU、前后冲突的材料 | 值得继续追查 | 确凿的使用证据 |

同一条目可能同时满足 A 和 B，表中取最直接的等级。A 级代表作者公开的实验报告；“上游项目”里的适配也常由昇腾团队、社区贡献者和原团队共同完成。

### 关键词怎样消歧

- `Ascend` 和 `昇腾` 通常能锁定平台，但要剔除参考文献、相关工作和未来规划里的顺带提及。
- `910`、`910B` 必须挂在芯片、实验平台或 CANN 上下文里，避免把相近字符串、表格编号或其他设备算进来。原文只写 Ascend NPU 时，保留“未披露 SKU”。
- `NPU` 只是设备类别。Intel NPU、NVIDIA DLA、手机 NPU 都会混进搜索结果；XSched 的实验包就塞了好几种 NPU，只取明确标为 Ascend 的部分。
- `import torch_npu` 是好线索，但要继续看它是否在主执行路径上，是否配套 `torch.npu`、HCCL、`npu_fusion_attention`，还是仅为可选依赖探测、测试桩或第三方 fork。
- 搜不到 `torch_npu` 也会漏检：MindSpore、Paddle 自定义设备以及 llama.cpp 的 CANN/AscendC/ACLNN 后端都不经过这个包。
- 即便在 PyTorch 里，新版 TorchNPU 支持自动注册，无显式导入也很常见，须结合依赖清单、设备分支和后端注册一起看。

## 二 论文与报告中的实际使用

下面三张表拆开“原始模型训练”“继续预训练或后训练”“推理与系统实验”。团队栏写的是论文署名或项目主体，实际贡献、资金和卡源可能横跨多方；非华为主导也只反映归属，属于项目级记录而非跨厂商公平基准。

### 大模型与多模态训练

| 工作与公开版本 | 团队或来源 | 明确的昇腾使用 | 证据与边界 |
|---|---|---|---|
| PanGu-α，2021 | 华为与鹏城等联合团队 | 2,048 颗 Ascend 910，最大 200B 语言模型训练 | A；[原始论文](https://arxiv.org/abs/2104.12369)。硬件为初代 910，早于 910B |
| PanGu-Σ，2023 | 华为主导 | 1.085T 参数稀疏模型，512 颗 Ascend 910，329B tokens | A；[v1 论文](https://arxiv.org/html/2303.10845v1)。基于 PanGu-α 扩展为稀疏架构，总参数量高于单 token 激活量 |
| CodeGeeX，KDD 2023，训练于 2022 | 清华、智谱主导，含华为合作者 | 13B 代码模型，1,536 颗 Ascend 910、192 节点，850B tokens，约两个月 | A；[v2 §2.3 与表 2/3](https://arxiv.org/html/2303.17568v2)。原训练栈为 MindSpore 1.7；PyTorch 版是后续公开版本 |
| FRAME，ACL Findings 2025 | 美团、北大、北航、清华 | 3B 预训练用 512 颗 910B、单模型超 180 小时；1.3B 用 96 颗 | A；[附录 B.1](https://aclanthology.org/2025.findings-acl.1040.pdf)。两档规模的训练预算分开读取 |
| Haidass-143M-v1 / 1.5，2026 | DALabCommunity | v1 报告 64 颗 910B 从零训练约 100B tokens；v1.5 约 400B tokens、MindSpeed-LLM | A，作者模型卡（非同行评审）；[v1](https://huggingface.co/DALabCommunity/Haidass-143M-v1)、[1.5](https://huggingface.co/DALabCommunity/Haidass1.5-143M)。v1.5 未披露卡数 |
| Pangu Ultra，2025 | 华为主导 | 135B dense，8,192 颗 Ascend NPU，13.2T tokens | A；[v1 报告](https://arxiv.org/html/2504.07866v1)。原文仅标到 Ascend NPU 平台 |
| Pangu Ultra MoE，2025 | 华为主导 | 718B MoE，约 6K 颗 Ascend NPU | A；[v1 报告](https://arxiv.org/html/2505.04519v1)。独立报告，原文未标具体子型号 |
| TeleChat2 / 2.5 / T1，2025 | 中国电信团队 | Atlas 900 A2 训练集群，上限 8,000 颗 Ascend NPU | A；[报告](https://arxiv.org/html/2507.18013v1)。原文写的是集群上限，未披露具体子型号与单实验卡数 |
| TeleChat3-MoE，2025 | 中国电信与华为等联合团队 | 105B 至超 1T 的 MoE 家族，Ascend 集群端到端训练 | A；[报告](https://arxiv.org/html/2512.24157v1)。原文未写 910B；含华为参与 |
| JIUTIAN-139MoE，2024 | 中国移动九天 | 原报告写明从 A800 迁至 910B 继续训练 | A，阶段细节不全；[§2.5](https://www.modelscope.cn/models/JiuTian-AI/JIUTIAN-139MoE-chat/resolve/master/JIUTIAN-139MOE%20TECHNICAL%20REPORT.pdf)。910B 阶段卡数、token 与时长未拆分，“896 张 910B 训练两个月”无原文支撑 |
| Open-Sora-Plan v1.5.0 | 北大 YuanGroup / LanguageBind 社区 | 图像四阶段分别 512/384/256/256 颗 910B；视频五阶段均 512 颗 910B | A；[官方版本报告](https://huggingface.co/LanguageBind/Open-Sora-Plan-v1.5.0/blob/main/Report-V1.5.0.md)。8.5B 视频生成模型，MindSpeed-MM；卡数仅对应 v1.5 |
| Intern Lumina U2，2026-10，v1 | 上海 AI 实验室主导，含高校与华为作者 | 五个训练阶段均为 1,024 颗 910B，并附昇腾推理与评估路径 | A；[§5.2 与附录 D](https://arxiv.org/html/2610.20818v1)。基于 LLaDA2.0-mini 继续训练；1,024 为训练阶段卡数 |
| DiC，CVPR 2025，v2 | 北大、北邮、华为 | DiC-XL / H 图像扩散模型，8 颗 910B 训练 | A；[§4.1](https://arxiv.org/html/2501.00603v2)。吞吐基准测自单张 A100 |
| MindVL，2025-09，v1 | 华为 | MindVL-8B / 32B，千卡规模 910B 集群训练 | A；[§2、§4.2.2](https://arxiv.org/html/2509.11662v1)。原文仅写千卡规模（未给精确数字 1,024）；基于既有 Qwen2.5ViT 与 Qwen3 / DeepSeek V3 语言底模 |
| BitCPM-CANN，2026 模型卡 | OpenBMB | Megatron-LM、MindSpeed 与 910B 分布式量化感知训练，覆盖 0.5B / 1B / 3B / 8B | A，作者模型卡；[官方说明](https://huggingface.co/openbmb/BitCPM-CANN-8B)。另附 16 卡 910C 吞吐（独立列报）；发布权重为 fake-quantized 浮点格式 |
| OSUM-Pangu，2026-03，v1 | 西北工业大学 ASLP | 基于 openPangu 7B，训练与推理均用 Ascend | A；[报告](https://arxiv.org/html/2603.10862v1)。原文未给出具体 910 SKU |
| Spark-Audio 1.0，2026-10，v1 | 科大讯飞 | 国产平台训练音频模型，明确含 910B 与海光 BW1000 | A；[报告](https://arxiv.org/html/2610.31292v1)。未拆分两种芯片的逐阶段份额 |

“只有华为自己用昇腾”已经站不住脚：FRAME 预训练研究、讯飞后训练、京东推理报告各自出自独立主体。但 CodeGeeX、Intern Lumina U2 这类联合发表，华为参与关系仍应照实标出。

### 继续训练 强化学习与任务研究

| 工作与公开版本 | 团队或来源 | 明确的昇腾使用 | 证据与边界 |
|---|---|---|---|
| Spark-Prover-X1，v3 | 科大讯飞研究院 | 7B 模型继续预训练 512 颗 910B；Prover SFT 256 颗；Formalizer SFT 128 颗；GRPO 320 颗 | A；[§4.2](https://arxiv.org/html/2511.13043v3)。在既有数学底模上做 CPT、SFT 与 RL |
| SummOrchestra / Beyond Overlap Metrics，ACL Findings 2026 | 浙江师范、华为与多所高校联合 | 8 颗 910B 64GB，Qwen2.5 / Qwen3 对话摘要模型 SFT 后接 GRPO | A；[§4.1](https://aclanthology.org/2026.findings-acl.1161.pdf)。硬件仅对应作者自训模型；外部 GPT teacher / judge 另跑 |
| verl Async RL Training Tuning Guide，2026-10-26 | verl 官方工程报告 | 910B 调优 Qwen3-30B、Qwen3.5-35B、Qwen3-Omni 异步 RL 资源配比与流水 | A，工程报告；[原文](https://verl-project.github.io/posts/2026-10-23-async-rl-training-tuning/)。完整 run 配置未公开，收益绑定所测任务；URL 日期不同于页面发布日期 |
| MindSpeed RL，2025-07，v1 | 昇腾官方训练系统 | 16 颗 Ascend NPU 端到端对比；671B MoE 扩至 384 颗，每颗 128GB | A；[实验设置](https://arxiv.org/html/2507.19017v1)。未写 910 SKU；384 卡对应 671B MoE 扩展实验。当前维护状态见第三节 |
| Pangu Embedded，2025-05，v1 | 华为主导 | 7B 模型 GRPO；policy 训练与推理 1,024 颗 Ascend NPU，reference model 另占 256 颗 | A；[§2.6](https://arxiv.org/html/2505.22375v1)。未写 910 SKU；两组资源池分开核算 |
| Attention Editing，2026-04，v1 | 招商银行 AI 实验室 | 910B 集群将 Qwen3 注意力改造成 MLA / GateSWA 并蒸馏；另有单张 910B 推理实验 | A；[§5.2、§6.2](https://arxiv.org/html/2604.05688v1)。未披露训练卡数；图 4 实验运行在 H800 |
| Enhancing Cross-Lingual Emotion Detection with Data Augmentation and Token-Label Mapping，WASSA 2024 | 中国电信云团队 | 8 颗 910B（64GB），跨语言情绪识别与触发词检测微调 | A；[§4](https://aclanthology.org/2024.wassa-1.53.pdf)。面向 XLM-R 等任务模型 |
| Decoding Matters，EMNLP 2024 | 中科大、新加坡国立大学、华为联合 | 六个数据集推荐解码实验，单颗 910B 32GB | A；[§6.1](https://aclanthology.org/2024.emnlp-main.589.pdf)。场景为推荐解码 |
| ECHO-LLaMA，EMNLP Industry 2025 | 华为多伦多 Ascend 团队、滑铁卢大学 | LLaMA 共享 KV 架构转换及训练性能，对比 V100 与 910B | A；[论文](https://aclanthology.org/2025.emnlp-industry.156.pdf)。包含短步数性能基准 |

这一栏的关键在于训练阶段。同在一张卡上跑 LoRA、一轮 GRPO 或从随机初始化预训练，工程含金量相差甚远。Spark-Prover-X1 难得地公开了每个后训练阶段的卡数；Attention Editing 则表明企业用户已经在昇腾上动模型结构，不再只推理开源权重。

### 推理 系统与非 LLM 工作负载

| 工作与公开版本 | 平台与用途 | 可追溯证据 | 边界与背景 |
|---|---|---|---|
| xLLM Technical Report，2025-10，v1；京东与高校联合 | 910B / 910C 推理服务；DeepSeek-R1 用 16 颗 910B 或 8 颗 910C，报告京东业务部署 | A；[§5](https://arxiv.org/html/2510.14686v1) | 加速数字来自特定软件版本、模型与 SLO 下的框架对比 |
| Serving Large Language Models on Huawei CloudMatrix384，2025，v3；华为与 SiliconFlow | 系统含 384 个文中称 Ascend 910 的双 die NPU；§5.1 分配 256 个（prefill 96，decode 160） | A；[§5.1、表 2](https://arxiv.org/html/2506.12708v3) | 保留原文“910”写法，区别于 910B 与 2019 初代。384 为整机容量，Perfect EPLB 属理想预测项 |
| 大模型服务 Field Study，2026-07，v1 | 16 设备 Ascend 910 系统，CANN / vLLM-Ascend，MoE 与多模态推理 | A，作者现场报告；[论文摘要](https://arxiv.org/abs/2607.08215) | 单作者现场报告，未标 B/C 子型号 |
| THOR，AAAI 2021 | 8 / 256 颗 Ascend 910 上的 ResNet-50 训练与二阶优化 | A；[会议原文](https://ojs.aaai.org/index.php/AAAI/article/view/16867) | 视觉训练与优化器研究 |
| APOLLO，MLSys 2022 | §6.4 在 Ascend 910 上训 BERT、PanGu-α 2.6B，含 64 / 128 卡设置 | A；[会议论文](https://proceedings.mlsys.org/paper_files/paper/2022/file/e175e8a86d28d935be4f43719651f86d-Paper.pdf) | §6.6 推理实验运行在 GPU |
| RazorAttention，ICLR 2025 | 附录 A.3 用 8 颗 910B 对 GLM-9B-1M 做 128K / 256K 长上下文推理 | A；[会议论文](https://proceedings.iclr.cc/paper_files/paper/2025/file/2a98af4fea6a24b73af7b588ca95f755-Paper-Conference.pdf) | 聚焦 KV 缓存与推理优化 |
| XSched，OSDI 2025 | Ascend 910b、CANN 8.0.0 抢占式调度实验 | A+B；[固定版实验材料](https://github.com/XpuOS/xsched-artifacts/blob/e5ed1086200798ff1a81ea160d6aca30555bd1a2/README.md) | 对应原 artifact fig7 与终稿 Figure 9；其余 Intel NPU3720 / NVIDIA DLA 实验另计 |
| Automatically Planning Optimal Parallel Strategy for Large Language Models，2024-12 / arXiv 2501 | 两台服务器、16 颗 910b 64GB，用 ModelLink 对 Baichuan2 / Qwen / Aquila2 做训练 profiling | A；[实验设置](https://arxiv.org/html/2501.00254v1) | 兼有模拟估计与实机测量，结论限所测模型与层数 |
| Segmented Operations using Matrix Multiplications，2025 | 910B 上实现并测试 segmented scan / sum，含合成与 LLM 数据 | A；[正式摘要](https://arxiv.org/abs/2506.23906) | 算子算法实验 |
| NeutronSparse，2026 预印本 | 910B 上协调异构计算引擎的 SpMM 稀疏矩阵乘 | A；[正式摘要](https://arxiv.org/abs/2606.22482) | 与 MindSpore 及 GPU 库的对比须附带原配置；页面标注 SIGMOD 2027（会议尚未举行） |
| AcOrch，2026 公开预印本 | 910B 上 CPU–NPU 协同采样式 GNN 训练 | A；[正式摘要](https://arxiv.org/abs/2606.01161) | 对照 MindSporeGL；Frontiers of Computer Science 的 2027 标记为期刊卷期 |
| AgenticCANN，2026 | 910B 上评测生成的 Ascend C 算子，六种算子、五类模式 | A；[正式摘要](https://arxiv.org/abs/2607.26661) | 测的是生成算子的昇腾执行，生成它的 Agent / LLM 在外部运行 |
| W4A16 Mixed-Precision Matrix Multiplication on Decoupled Architecture，2026 | Ascend 910 上的 INT4 解量化、FP16 GEMM、Split-K 内核 benchmark | A；[正式摘要](https://arxiv.org/abs/2601.16536) | 摘要未标 B/C 子型号，测得的是内核层收益 |
| Hermes，USENIX ATC 2025 | Ascend 训练性能分析与优化系统，含 2022–2024 年生产案例 | A；[会议资料](https://www.usenix.org/conference/atc25/presentation/zhou) | 作者报告 135 个案例、40 个客户，未核得具体 910 SKU |
| Squeezing Operator Performance Potential for the Ascend Architecture，ASPLOS 2025 | Ascend 算子性能分析，含 MobileNetV3、PanGu 100B 等 | A；[作者论文 PDF](https://grace-liu.github.io/static/papers/25-ASPLOS-ascend.pdf) | 平台确认为 Ascend，未标具体 910 SKU |
| DataHelix，2026-11 | 8 颗 910B，11 类视频与多模态训练负载的输入数据调度 | A；[论文](https://arxiv.org/abs/2611.09411) | 聚焦输入流水线系统实验 |
| Ascend to Science，2026-07，v1；鹏城实验室 | 分实验使用 910A / 910B / 910C，覆盖 HPL-MxP、低秩 SVD、GEMM、量子仿真与蒙特卡洛 | A；[论文与实验附录](https://arxiv.org/html/2607.20120v1) | 科学计算场景，各代硬件、精度与基线分开读取 |
| Tensor Yard，2021；华为与莫斯科大学联合 | Ascend 310 上的 ResNet 推理与张量分解优化 | A；[原文](https://arxiv.org/html/2108.04029v1) | 310 推理场景，避免把昇腾生态看成只有 910 训练卡 |

### 补查发现的扩散模型 系统与算子实验

以下是首版漏掉、修订时回到原论文核实的条目。名称很像的 AscSpMM 与 Ascend-SpMM 来自不同团队和仓库，分开记账。

| 工作与公开版本 | 平台与用途 | 可追溯证据 | 边界与背景 |
|---|---|---|---|
| ENEC，2026-04，v2；中科院计算所、国科大与华为 | Ascend 910B2 权重无损压缩、解压与推理；端到端用 Qwen3-32B / Falcon-40B | A；[§VI 与 artifact 附录](https://arxiv.org/html/2604.03298v2) | 对照基线为单卡放不下权重、需部分 CPU 卸载的未压缩推理，与全驻留 HBM 场景不同 |
| AscSpMM，2026-11-09，v1；西安交通大学 | 910B3、CANN 8.5.0 上的 Vector–Cube 流水 SpMM；含 TorchNPU / MindSpore 两层 GCN 推理 | A；[§V-A](https://arxiv.org/html/2611.11823v1) | 稀疏算子与图网络推理；A100 作跨平台参考，结果随稀疏度与矩阵形状变化 |
| Ascend-SpMM，2026-11-01，v1；北京邮电大学与华为 | Atlas 800I A2、CANN 8.5.0；820 个稀疏矩阵与两层 GCN 端到端训练 | A；[§4.1、§4.5](https://arxiv.org/html/2611.01936v1) | 原文仅给整机产品名（独立于上行 AscSpMM）；模板中的 2027 为未来会议年份 |
| Streaming-dLLM，2026，v3 | 官方仓库将 OpenPangu 扩展标为 910B 并提供 NPU 推理路径；表 7 与仓库列出同组六任务结果 | A+B，硬件依据为[固定版仓库说明](https://github.com/xiaoshideta/Streaming-dLLM/blob/c4320c2d42f049f4610d8273217f5d168146d016/README.md)；[论文 §4.4、表 7](https://arxiv.org/html/2601.17917v3) 对照数据 | 仓库报告该扩展约 1.4–1.6 倍；论文 §4.1 仍总述单 A800，两处硬件说明未同步。最高 68.2 倍出自其他实验配置 |
| AURORA-LM，2026-08，v1；南京大学、南洋理工与帝国理工等 | 作者训练与评测均声明在 Ascend；含 130M 与 1.01B 去噪器 | A+B；[§4、§6.2](https://arxiv.org/html/2608.02602v1)、[设备实现](https://github.com/fyv587/AURORA-LM/blob/cfa6cfe87fb612880cd9158e43f31e0d7b91d178/src/aurora/utils/device_utils.py) | 参数量不含自编码器；SKU 与卡数未公开；部分对照数字引自其他工作 |
| PV-Decoding，Findings of EMNLP 2026 | 单 Ascend 上的 Dream-7B / GSM8K 推理，与 Fast-dLLM 按并发 1/4/8 对照 | A；[正式论文 §5.3、表 2](https://aclanthology.org/2026.findings-emnlp.2228.pdf) | PV1/2 吞吐升约 7–13.6%，multi 变体下降；arXiv HTML 与正式 PDF 在 910B3 描述上不一致，表内保留泛型号 Ascend |
| FastAttention，2024-10，v1 | 单 910B 注意力算子与 LLaMA2-7B 吞吐；8×910B PanGu-38B/71B 端到端推理及 attention/Linear/AllReduce 组合测试 | A；[§5.2–5.3、表 2、4、6](https://arxiv.org/html/2410.16663v1) | 最高 10.7 倍指注意力算子；表 6 单 910B、512-token 输入、batch=1 下 LLaMA2-7B 吞吐约 5.16 倍。256K 结果跑在 V100；未见正式开源代码 |
| Laga，2026-07，v1；中国移动九天作者 | 单节点 8×910B、跨节点 16 ranks，研究 MLA 训练通信与激活内存 | A；[§4.1、§4.4–4.7](https://arxiv.org/html/2607.17644v1) | 通信字节数为解析计算，内存与吞吐为实机测量；基于 DeepSeek-V3 公开维度的单层/四层 stack 原型 |
| AVSG，2026-09，v1 | 12 节点 910B 集群、64GB/chip，GLM-5.3 稀疏 KV 卸载服务实验 | A；[§4.5、表 2、附录 G](https://arxiv.org/html/2609.37538v1) | 配置为 5 prefill / 1 decode；相比无卸载吞吐上升，TPOT 与 TTFT 仍有代价 |
| VPP，2026-08，v1 | Atlas 900 A3 SuperPoD、16 个 910C NPU，最长 1M 输入 chunked prefill | A；[§6.1](https://arxiv.org/html/2608.26523v1) | 每请求只产 1 个输出 token，聚焦 prefill；保留原文 NPU 计数 |
| FlashOffloading，2026-11，v1 | 910C KV 卸载：内核单 die；端到端 4 服务器、32 卡/64 die，1P1D | A；[§6.1–6.4](https://arxiv.org/html/2611.07542v1) | 内核与端到端跑在真机，部分缓存策略评估用离线 trace 模拟 |
| OmniInfer，2025-11，v1；华为 Theory Lab | 910C 服务 DeepSeek-R1 INT8；最佳 6P8-1D32 共 10 节点 | A；[§6.1–6.2、表 2](https://arxiv.org/html/2511.22481v1) | 综合了 OmniAttn、专家调度、PD 等多项优化；QPM 为每分钟请求数 |
| Boundary-Protection W8A8 HiFloat8，2026，v1 | 910B 64GB、CANN 8.2.RC1 上的 Wan2.1-T2V-14B 量化视频生成 | A；[§IV-F](https://arxiv.org/html/2606.00957v1) | 49 帧卸载配置（仅 5 个 prompt）下 PTQ 为 887 秒，BF16 为 763 秒，耗时反而增加；原生映射与 QDQ 开销尚待进一步核实 |
| Rethinking Streaming Video Diffusion Model，2026-09，v1 | 训练 16×Ascend 910B2C、DP=16、BF16；推理 4/8/12 个 910B2C 流式视频 DiT + context parallel | A；[§5、表 3、附录 A 表 4](https://arxiv.org/html/2609.22283v1) | 学生全参数更新，fake-score 网络对比 LoRA 与全参微调。推理收益测稳态 DiT（含通信/cache，省去 VAE 与流水填充/排空） |
| Efficient Multi-Scale Deformable Attention on NPU，2025-05，v1；腾讯微信 | Ascend 多尺度可变形注意力算子 forward/backward profiling，CANN 8.1.RC1.beta1 | A；[§5.1–5.2](https://arxiv.org/html/2505.14022v1) | 未标 910 子型号；表内 Train(Fwd+Bwd) 是算子组合耗时 |
| HA-NPU / Empowering Hybrid Attention Models on NPUs，2026-09，v1 | Ascend 310P/310B 线性与混合注意力；310P 上做端到端模型评估 | A；[§7.1、图 13–15](https://arxiv.org/html/2609.32114v1) | 310B 仅含部分内核测试（vLLM-Ascend 无其端到端路径）；与 910 系列及其他 NPU 分开统计 |
| openPangu-R-7B-Diffusion，官方模型卡；华为 | 基于 openPangu-Embedded-7B 继续训练的 block diffusion 模型，训练与推理全程基于 Ascend | A，作者模型卡；[固定版本说明](https://huggingface.co/openpangu/openPangu-R-7B-Diffusion/blob/c708886fb188687e862230c61d45c0e65d863e7e/README_EN.md) | 部署要求列 Atlas 800T A2 64GB（训练型号与卡数未单列）；与 Streaming-dLLM 第三方推理分别记载 |

相比“支持哪些模型”的名单，系统论文往往更有信息量：它们分别卡在算子布局、通信与调度、KV 缓存和输入等待上，直接标出了昇腾迁移真正烧时间的地方，也能解释为什么单看峰值算力一定会低估迁移成本。

## 三 开源项目的昇腾执行路径

下文的“主线”指上游默认分支，部分改动尚未进入稳定发行版。注意区分“仓里有硬件 CI 配置文件”与“近期真机 CI 跑绿”——表中仅按实际检查到的配置项记载。

### 训练框架与设备基础设施

| 项目与归属 | 具体实现或文档证据 | 等级 | 支持范围 |
|---|---|---|---|
| DeepSpeed，deepspeedai 上游 | [NPU 安装与验证指南](https://github.com/deepspeedai/DeepSpeed/blob/b9100c541ac1b8e25148bc8000d1ad45c4c095db/docs/_tutorials/accelerator-setup-guide.md)，配 NPU Accelerator / op_builder | B+C | 验证平台写明 Atlas 300T A2，v0.12.6 起自动识别；部分 CUDA 算子缺少等价实现 |
| Accelerate，Hugging Face 上游 | [设备与分布式状态](https://github.com/huggingface/accelerate/blob/f47439c1fb24721ea71ab98f9b512726b5a97828/src/accelerate/state.py)、NPU 启动参数和大模型派发 | B | 已有实质调度逻辑；落地前需核对训练策略与依赖版本 |
| Transformers，Hugging Face 上游 | [NPU FlashAttention 集成](https://github.com/huggingface/transformers/blob/a72a1c385297bfaf1c8a07b5f4e689a315b90b77/src/transformers/integrations/npu_flash_attention.py)，直接调用 NPU attention | B | 落地了特定 attention 执行路径 |
| Diffusers，Hugging Face 上游 | [attention_processor](https://github.com/huggingface/diffusers/blob/0905b667fe3f37f43b6ef9c6e05ad20636206938/src/diffusers/models/attention_processor.py) 调用 `torch_npu.npu_fusion_attention`；DreamBooth 示例带 NPU 分支 | B | 扩散模型已进适配范围；各模型硬件 CI 待逐个确认 |
| LlamaFactory，hiyouga 上游 | [v1 NPU 指南](https://github.com/hiyouga/LlamaFactory/blob/f28b1b45ae175b55778a78ebe49961b03a684ac0/docs/zh/multi-backend/npu/index.md)，含融合 RMSNorm / RoPE / SwiGLU / MoE | B+C | v1 文档支持 SFT、LoRA、DPO、RM，不支持 QLoRA；旧 README 指向另一分支方案 |
| ms-swift，ModelScope 上游 | [固定版 NPU 文档](https://github.com/modelscope/ms-swift/blob/4c21511f00d610e88bbc186d86dc7b7269b5a4ab/docs/source_en/BestPractices/NPU-support.md) 列 8×910B3 64GB 验证与具体组合 | B+C | 覆盖 CPT/SFT/DPO/RM/GRPO/PPO；对 QLoRA、Liger、SGLang 的限制仅针对该项目集成 |
| ColossalAI，hpcaitech 上游 | [NpuAccelerator](https://github.com/hpcaitech/ColossalAI/blob/da8f5c2dd56f97d3d23d3d222b114e1a3d4710f5/colossalai/accelerator/npu_accelerator.py) 导入 `torch_npu`、设 HCCL 并调 `torch.npu` | B | 另含 `npu_fusion_attention`；各 booster、插件和模型的硬件验证覆盖面未确认 |
| Ray，ray-project 上游 | [NPU 资源管理器](https://github.com/ray-project/ray/blob/16aa1bb8588e0729ba2ecb37b0a4e191b091ed53/python/ray/_private/accelerators/npu.py) 与调度文档 | B | 覆盖设备发现、资源管理与调度 |
| PaddleCustomDevice，PaddlePaddle 上游 | [Ascend 自定义设备后端](https://github.com/PaddlePaddle/PaddleCustomDevice/blob/d0e25eef753eadf23a2ab4a5d90de4fcca123c74/backends/npu/README.md)，`paddle_custom_npu` 及示例 | B+C | 当前文档标 910B，910A 指向 release/2.6；独立于 `torch_npu` |
| MindSpore Transformers / MindFormers，MindSpore 生态 | [2.0.0 安装指南](https://www.mindspore.cn/mindformers/docs/en/stable/installation.html) 与[架构文档](https://www.mindspore.cn/mindformers/docs/en/r1.3.0/start/overview.html) | C，框架路线明确 | 预训练、微调、推理与评估；2.0.0 安装页列 Atlas A2/A3 与对应依赖，需按版本分开核对矩阵 |

### 强化学习与后训练

| 项目与归属 | 具体实现或文档证据 | 等级 | 支持范围 |
|---|---|---|---|
| verl，verl-project 上游 | [Ascend 工作流配置](https://github.com/verl-project/verl/blob/81464bb6d35cbb43962be42b0088a591e7020f21/.github/workflows/model_ascend.yml)、[安装指南](https://github.com/verl-project/verl/blob/main/docs/ascend_tutorial/en/get_start/install_guidance.rst) | B+C | 含训练后端与 vLLM/SGLang rollout 组合；部署时需留意依赖版本冲突并逐组合核对 |
| ROLL，Alibaba 上游 | [NpuPlatform](https://github.com/alibaba/ROLL/blob/7c0ded3d621ad4f45fb4d6675914de5eae8918eb/roll/platforms/npu.py) 与 [Ascend RLVR 指南](https://github.com/alibaba/ROLL/blob/7c0ded3d621ad4f45fb4d6675914de5eae8918eb/docs_roll/docs/User%20Guides/Hardware%20Support/ascend_npu_rlvr.md) | B+C | 文档写明 Atlas 900 A2 PODc / 910B1 与 A3 产品，须按硬件系列选镜像 |
| slime，THUDM 上游及配套适配 | [NPUAccelerator](https://github.com/THUDM/slime/blob/79aa41a884ab0bf65222c94418f6357d3c31192b/slime/utils/accelerator/npu.py)、[补丁说明](https://github.com/THUDM/slime/blob/79aa41a884ab0bf65222c94418f6357d3c31192b/docker/npu_patch/README.md) | B | 依赖外部 ascend-slime、特定 SGLang 分支和 Megatron 补丁 |
| AReaL，areal-project 官方适配分支 | [NPUPlatform](https://github.com/areal-project/AReaL/blob/2262610b8c87abe355b98194afcb6d0846c57795/areal/infra/platforms/npu.py)、[固定版安装指南](https://github.com/areal-project/AReaL/blob/2262610b8c87abe355b98194afcb6d0846c57795/docs/en/tutorial/installation_npu.md) | B+C | 走 ascend-v1.0.5 专用分支与 A2/A3 镜像，支持 vLLM-Ascend rollout + FSDP/Megatron 训练（该集成不含 SGLang） |
| TRL，Hugging Face 上游 | [vLLM generation](https://github.com/huggingface/trl/blob/6a7764ac47291f290521e5e6f8ef1176d068281c/trl/generation/vllm_generation.py) 含 NPU cache、内存与 sleep mode 处理 | B，局部范围 | 有实际集成代码，具体 RL 算法仍待逐项核实 |

RL 适配远不止训练器本身。rollout 引擎、权重同步、休眠/唤醒、显存复用、分布式通信都会影响端到端跑通。在 CUDA 上顺滑的 PPO/GRPO，换个设备名通常跑不动；反过来，这些专用 NPU 路径的工程量也已经超过“厂商 demo”的量级。

### 推理服务与轻量部署

| 项目与归属 | 具体实现或文档证据 | 等级 | 支持范围 |
|---|---|---|---|
| vLLM Ascend，vllm-project 社区插件 | [官方版本文档](https://docs.vllm.ai/projects/ascend/en/v0.23.0/)、[固定版 NPU LoRA 实现](https://github.com/vllm-project/vllm-ascend/blob/c251a6a5ed5cc10f7ec6daa5b87d410d731bf6fd/vllm_ascend/lora/punica_npu.py) | B+C | 官方推荐的独立硬件插件（置于 vLLM 核心之外），各发行版支持矩阵分开读取 |
| SGLang，sgl-project 上游 | [Ascend attention 后端](https://github.com/sgl-project/sglang/blob/23a45fd33921164fa440fd7c28cc63341259c28c/python/sglang/srt/hardware_backend/npu/attention/ascend_backend.py)、[A3 quickstart](https://github.com/sgl-project/sglang/blob/23a45fd33921164fa440fd7c28cc63341259c28c/docs/docs/hardware-platforms/ascend-npus/getting-started/quick_start.mdx) | B+C | 上游内置 NPU 路径，依赖独立的 sgl-kernel-npu（与 ms-swift 自身的集成限制是两回事） |
| LMDeploy，InternLM 上游 | [Ascend PyTorchEngine 指南](https://github.com/InternLM/lmdeploy/blob/cf52797ec6890fb6fe99aee8c4768d209d5a720b/docs/en/get_started/ascend/get_started.md)、[模型矩阵](https://github.com/InternLM/lmdeploy/blob/cf52797ec6890fb6fe99aee8c4768d209d5a720b/docs/en/supported_models/supported_models.md) | B+C | 依赖 dlinfer-ascend，列 A2/A3/300I Duo；同版 quickstart 与模型矩阵对 A3 范围有出入，部署前先确认具体组合 |
| llama.cpp，ggml-org 上游 | [CANN 后端文档](https://github.com/ggml-org/llama.cpp/blob/b8abe41a5081728f9f4c824ef810902a11ab7ffd/docs/backend/CANN.md)，直调 AscendC / ACLNN | B+C | 明确支持 910B 与 310P；310P 缺 BF16 且量化矩阵乘受限，硬件表中 910/910C 验证栏留空 |
| sherpa-onnx，k2-fsa 上游 | [Ascend 模型、命令和运行输出](https://k2-fsa.github.io/sherpa/onnx/ascend/models.html) | B+C，语音推理路径 | 提供 910B 推理部署资料 |

### 算子 编译器 视觉与语音

| 项目与归属 | 具体实现或文档证据 | 等级 | 支持范围 |
|---|---|---|---|
| TileLang 主线，tile-ai | [固定版 README](https://github.com/tile-ai/tilelang/blob/348e8072a824e217caf6d09c70272a8a5661c25f/README.md) 与 [Ascend 后端](https://github.com/tile-ai/tilelang/blob/348e8072a824e217caf6d09c70272a8a5661c25f/tilelang/ascend/README.md) | B+C | 当前主线声明支持 Ascend 950，与 A2/A3 独立后端分仓维护 |
| TileLang-Ascend，tile-ai 独立后端 | [固定版 README](https://github.com/tile-ai/tilelang-ascend/blob/4805777d691b0c586e647fc0f975fa4cc306c00e/README.md) 声明 A2/A3 测试与验证，含 GEMM / attention 示例 | B+C | 与 TileLang 主线分仓按硬件计录，属同一项目生态 |
| Liger-Kernel，LinkedIn 上游 | [Ascend 安装与后端](https://github.com/linkedin/Liger-Kernel/blob/42dc23c41dcaf1f95d858837aed5301fd4faa27a/README.md)、[backend 说明](https://github.com/linkedin/Liger-Kernel/blob/42dc23c41dcaf1f95d858837aed5301fd4faa27a/src/liger_kernel/ops/backends/README.md) | B+C | 主线含 Ascend 派发与 HCCL；页面挂有 CI badge（具体测试日志未逐项拆查） |
| FlagGems，flagos-ai 上游 | [Ascend 后端注册](https://github.com/flagos-ai/FlagGems/blob/4d3d9f70c9c92ae9adf004ed0202355fe26fd511/src/flag_gems/runtime/backend/_ascend/__init__.py)、[BMM 实现](https://github.com/flagos-ai/FlagGems/blob/4d3d9f70c9c92ae9adf004ed0202355fe26fd511/src/flag_gems/runtime/backend/_ascend/ops/bmm.py) | B | 有实际 Triton/CANN 算子执行与 NPU 派发，存在逐算子排除项 |
| MMCV，OpenMMLab 上游 | [逐算子 Ascend 支持表](https://github.com/open-mmlab/mmcv/blob/d2111bda571f3b3eb53954af6f9cff25f34e626f/docs/en/understand_mmcv/ops.md)，配 NPU C++ 实现 | B | 算子级支持，上层 MMDetection / 3D 模型需另行核对 |
| DIOPI，DeepLink 上游 | [Ascend 构建实现](https://github.com/DeepLink-org/DIOPI/blob/b179d61735ce26bcc6585f38d194455afe28d2dc/impl/ascend/CMakeLists.txt)、[Ascend NPU 实现](https://github.com/DeepLink-org/DIOPI/blob/b179d61735ce26bcc6585f38d194455afe28d2dc/impl/ascend_npu/CMakeLists.txt) | B | 第三方适配层，逐算子通过表待查 |
| timm / pytorch-image-models，Hugging Face 上游 | [NPU 分布式设备代码](https://github.com/huggingface/pytorch-image-models/blob/43b549bfe9d680bc94284cfd0b611152d18e97d7/timm/utils/distributed.py) | B | changelog 标注昇腾支持（措辞为“should work”） |
| WeNet，wenet-e2e 上游 | [AISHELL NPU 训练脚本](https://github.com/wenet-e2e/wenet/blob/be6ad97fdb512589df113042f7ff3a29d392fb38/examples/aishell/s0/run_npu.sh) 与 README 安装说明 | B+C | 语音模型训练入口，未附硬件 benchmark |
| CogAgent，zai-org 上游 | [微调文档](https://github.com/zai-org/CogAgent/blob/27498ca74268e05fdddd27f83c64671d50bc7146/finetune/README_en.md) 含 Atlas A2、`torch_npu`、`transfer_to_npu` 迁移步骤 | C，项目内示例 | 仅记录迁移示例（无持续硬件 CI 或原训练平台信息） |
| ContentV，ByteDance 上游 | [demo.py](https://github.com/bytedance/ContentV/blob/8ad3ca206e4c9f0a29885de87476ce190a6c746d/demo.py) 含 `USE_ASCEND_NPU` 与实际迁移分支 | B，demo 范围 | 提供了昇腾推理 demo 入口 |
| FunASR，ModelScope 上游 | [Ascend 说明](https://github.com/modelscope/FunASR/blob/2b4a0623613013b2b59ae289b189768426006cfa/docs/ascend_npu.md) 记录贡献者在 310P3 上的局部运行；[部署矩阵](https://github.com/modelscope/FunASR/blob/2b4a0623613013b2b59ae289b189768426006cfa/docs/deployment_matrix_zh.md) 列限制 | B+C，局部兼容 | 早期贡献者运行记录与后续 CPU 检查结果有差异；FunASR-Nano 暂无官方生产 NPU runtime |

### 补查发现的模型推理与通信实现

| 项目与归属 | 具体实现或文档证据 | 等级 | 支持范围 |
|---|---|---|---|
| SemBlock，TH-AI-Lab-PKU 官方仓 | [NPU 设备与精度处理](https://github.com/TH-AI-Lab-PKU/SemBlock/blob/c9507dbc82cbd17b900192596dfc1e80bc11cbea/llada/accelerator_utils.py)、[环境与运行指南](https://github.com/TH-AI-Lab-PKU/SemBlock/blob/c9507dbc82cbd17b900192596dfc1e80bc11cbea/README.md) | B+C | 训练与评估入口调用 `torch_npu` 及设备/BF16/缓存封装；SKU 与昇腾 benchmark 未公开。[论文 §5.1](https://arxiv.org/html/2606.04964v1) 主实验用单张 NVIDIA H20 |
| SAID，TH-AI-Lab-PKU 官方仓 | [Ascend-adapted 指南](https://github.com/TH-AI-Lab-PKU/SAID/blob/792d6d3ec5d646262a11b2c7979bb46716af038e/README.md) 要求手动添加 `torch_npu` 并改写设备、同步调用 | C，需手工修改 | 主分支运行入口默认仍是 CUDA 配置；[论文](https://arxiv.org/html/2606.04974v1) 未披露昇腾型号或对应加速比 |
| DeepInfer，deepseek-ai 官方仓 | [固定版支持范围](https://github.com/deepseek-ai/DeepInfer/blob/a679bb86ce36e883a98a97733492b686e5b9a08e/README.md)、[NPU attention 调用](https://github.com/deepseek-ai/DeepInfer/blob/a679bb86ce36e883a98a97733492b686e5b9a08e/deepinfer/npu_ops/vit_attn.py) | B+C | 写明 Ascend 950、CANN 9.2 与 DeepSeek-V4.1-Flash。发布版为离线推理核心，完整线上服务还需 KV 系统、分离部署与负载均衡；README 性能图测自 SM100 |
| DeepEP-Ascend，deepseek-ai 官方仓 | [950DT 验证配置与限制](https://github.com/deepseek-ai/DeepEP-Ascend/blob/4dfccac4fc345519427e1019557301c9e59e9c76/README.md)、[dispatch 内核启动](https://github.com/deepseek-ai/DeepEP-Ascend/blob/4dfccac4fc345519427e1019557301c9e59e9c76/csrc/kernels/ep/dispatch.hpp) | A+B，作者通信微基准 | Ascend 950DT、CANN 9.2.0 上的 MoE dispatch/combine，依赖未公开分发的 PoC HDK 与手工配置；PP/Engram/Bucket 含实验性或未实现部分 |
| Helios，PKU-YuanGroup 官方仓 | [固定版 README](https://github.com/PKU-YuanGroup/Helios/blob/f1a8aadd7c42df29968b9ed73b5c3bc6ae2980c4/README.md) 声明单 Ascend NPU 视频生成约 10 FPS | A，项目方运行声明；C | 未披露 910 SKU；现行 CUDA/NCCL 入口的 NPU 复现路径待查。19.5 FPS 与训练优化测在 H100 |
| LightX2V，ModelTC 上游 | [固定版双 NPU 启动脚本](https://github.com/ModelTC/LightX2V/blob/7d9cd357919478ee6f26b85f814595d6c3c06425/scripts/wan22/inference/distill/run_wan22_moe_i2v_distill_int8_4step_ulysses_npu.sh) 配 Ascend 与 Wan2.2 INT8/4step/Ulysses | B | 实质部署入口，尚无公开 910B/C 性能与 CI 结果 |
| vLLM-Omni / RainFusion，vllm-project 集成 | [官方 RainFusion 文档](https://docs.vllm.ai/projects/vllm-omni/en/latest/user_guide/diffusion/attention_backends/rainfusion/) 描述 Ascend 调 MindIE-SD 稀疏视频注意力 | C，官方集成指南 | 依赖 `mindiesd`；开序列并行时仅用 Ulysses、`ring_degree=1`。[源码](https://github.com/vllm-project/vllm-omni/blob/c47ea33839041e6b835c4b39eb489123b15cd480/vllm_omni/diffusion/attention/backends/rainfusion_attn.py) 排除 ring 与 AllGather-KV 并行（关掉序列并行可跑）。warmup、跳过层、短视频段会回退 dense |
| DeepGEMM-Ascend，deepseek-ai 官方仓 | [固定 README 与 benchmark](https://github.com/deepseek-ai/DeepGEMM-Ascend/blob/3a35326271b069b8b5bf1a754435acd6cc91575b/README.md)、[数值测试](https://github.com/deepseek-ai/DeepGEMM-Ascend/blob/3a35326271b069b8b5bf1a754435acd6cc91575b/tests/common.py) | A+B，作者算子微基准 | BF16/FP8/FP4 GEMM、MQA/MegaMoE 等；benchmark 测自 32-core 950DT（原文写 CANN 9.20），反映特定 shape 利用率，scale 布局需按平台适配 |
| FlashMLA，deepseek-ai 上游 | [固定支持矩阵](https://github.com/deepseek-ai/FlashMLA/blob/395cb3afbb331fef7b1b21e9340861b9436b42d8/README.md)、[Ascend sparse prefill 派发](https://github.com/deepseek-ai/FlashMLA/blob/395cb3afbb331fef7b1b21e9340861b9436b42d8/csrc/api/sparse_prefill.cpp) | A+B，作者 950 算子报告 | Ascend 覆盖 sparse prefill/decode；融合 norm/RoPE 与 dense forward/backward 为 CUDA-only。形状、缓存与 ABI 限制随版本变化 |
| DeepSelect，deepseek-ai 上游 | [Ascend TopK 内核](https://github.com/deepseek-ai/DeepSelect/blob/bfa4507d935f17ebfc3d0f00ff7d3c9a4d0e5c18/csrc/ascend_kernels/kernel.asc)、[固定 README](https://github.com/deepseek-ai/DeepSelect/blob/bfa4507d935f17ebfc3d0f00ff7d3c9a4d0e5c18/README.md) | B+C | Ascend 限 BF16 输入、int32 索引、topk≤4096，限制词表大小与布局且不支持按 value 排序；FP32 sampling 为 CUDA-only；默认构建架构参数仅供编译参考 |
| TileKernels，deepseek-ai 上游 | [950 环境要求](https://github.com/deepseek-ai/TileKernels/blob/c1cf914a82e6901c679445f872051ce44ac2cc63/README.md)、[Ascend Engram backward](https://github.com/deepseek-ai/TileKernels/blob/c1cf914a82e6901c679445f872051ce44ac2cc63/tile_kernels/engram/engram_gate_bwd_asc.py)、[参考数值测试](https://github.com/deepseek-ai/TileKernels/blob/c1cf914a82e6901c679445f872051ce44ac2cc63/tests/engram/test_engram_gate_bwd.py) | B+C | 含训练反向算子，要求 950 与 CANN≥9.2.0。仅证库级算子支持，完整 950 训练尚无公开实录 |

这批新组件的复现条件同样要盯紧。DeepGEMM-Ascend [维护者说明](https://github.com/deepseek-ai/DeepGEMM-Ascend/issues/1#issuecomment-5907944599) 把性能数字限定在 32-core 950DT；README 的“CANN 9.20”仍在 [笔误讨论](https://github.com/deepseek-ai/DeepGEMM-Ascend/issues/29) 中，精确构建版本待定。FlashMLA [#242](https://github.com/deepseek-ai/FlashMLA/issues/242) 有用户在特定 950DT/CANN 环境下报编译缺符号，目前无维护者确认或官方补丁。按固定提交查了 DeepGEMM-Ascend、FlashMLA、DeepSelect、TileKernels 四个仓库的公开 Actions，里面只有 CodeQL 等常规检查，没有 950 真机正确性或性能记录（内部测试是否运行，外界无从得知）。

### 历史运行案例：LLaDA2.1-flash 的 910B profiling

前表已收录 SGLang 通用 NPU 后端，这里单拆一条带运行日志的社区案例，单独看过程而非重复计项目数。PR 与 issue 状态记录于 2026 年 11 月 11 日。

| 案例与来源 | 实际运行配置 | 原始报告结果 | 证据与背景 |
|---|---|---|---|
| LLaDA2.1-flash / SGLang 历史运行案例，2026-04 至 08 | [4 月 23 日 issue #23565](https://github.com/sgl-project/sglang/issues/23565)：SGLang 0.5.10、TP=8、BF16、JointThreshold；32 请求，输入 4096 / 输出 1536 token，并发上限 1；H20 用 FlashInfer，910B 用 Ascend 后端 | H20 / 910B 输出吞吐 519.55 / 212.40 tok/s，平均 TTFT 1355.06 / 3131.61 ms；[5 月 15 日补充](https://github.com/sgl-project/sglang/issues/23565#issuecomment-4463490781) 附算子与主机等待 profiling，命令仅跑 2 请求、4096 输入、100 输出 | A 类社区一手日志。后端、完整拓扑与生成轨迹未严格对齐。[6 月 9 日结果](https://github.com/sgl-project/sglang/issues/23565#issuecomment-4661538231) 换了 fork、新软件栈及 NPU FP16/在线量化。mini 相关优化 [#27127](https://github.com/sgl-project/sglang/pull/27127)、[#31772](https://github.com/sgl-project/sglang/pull/31772)、[#21094](https://github.com/sgl-project/sglang/pull/21094) 已合入；flash 的 [#29433](https://github.com/sgl-project/sglang/pull/29433) 关闭未合入；多块 prefill [#31586](https://github.com/sgl-project/sglang/pull/31586) 仍开放且要求 FlashInfer。issue [因不活跃被机器人关闭](https://github.com/sgl-project/sglang/issues/23565#issuecomment-5228946254) |

这条案例的价值是把“能跑起来”拆成可排查的瓶颈日志。4 月主帖虽然两边都开 BF16 和 TP8，却用了两套注意力后端，总输入 token 和重新分词后的输出 token 也对不上，缺少生成轨迹、互联拓扑与完整软件栈的对齐信息。日志输出吞吐和重分词吞吐是两个口径，单看这一组数字，没法把差距全压到峰值算力或带宽头上。

5 月与 6 月是另两轮不同条件的测量。5 月 15 日用 SGLang 0.5.10-post1，NPU 栈为 CANN 8.5.0、torch/torch_npu 2.9.1、sgl-kernel-npu 2026.04.15.rc4，operator profiling 的请求长度也跟完整 serving 基准不同；报告者据此提出的注意力、MoE、主机调度和内存管理优化方向属于作者判断。6 月 9 日切到 SGLang 0.5.12 相关 fork（仅给出可变分支名，未锁 SHA）：NPU 换成 CANN 9.0、torch 2.8.0、torch_npu 2.8.0.post4，精度改成 FP16 加在线量化，H20 仍跑 BF16 与 torch 2.11.0。NPU 平均 TTFT 降到 1367.51 ms，但精度、分支、软件栈和批处理同时变了，没法把差值归功于某一项改动，原 BF16 场景也未见复测。

后续合入代码同样集中在 mini。7 月 20 日 #27127 合入 NPU 融合 QKV/RMSNorm/RoPE，7 月 21 日 #31772 修正 NZ 权重转换后的内存问题，7 月 30 日 #21094 合入向量化解码并跳过重复 attention 初始化；公开模型测试主要覆盖 LLaDA2.0/2.1-mini，提交分别锁在 [e856eae](https://github.com/sgl-project/sglang/commit/e856eae921980e58a38975fac36b0eb07e55f9b5)、[c0ed009](https://github.com/sgl-project/sglang/commit/c0ed009f5b566be023661bd4e93065b8b4b8b31f)、[36afd44](https://github.com/sgl-project/sglang/commit/36afd442c7a96c4997f14fbc30058616581810b0)。针对 flash 的 #29433 虽然报了分支性能，但在 8 月 27 日关闭未合入；仍开放的 #31586 在 [1859d14 固定代码](https://github.com/sgl-project/sglang/blob/1859d14d5a424a733f42c676e2a4ec296c00d035/python/sglang/srt/dllm/config.py#L13-L22) 里要求多块 prefill 使用 FlashInfer，Ascend 路径用不上。8 月 9 日原 issue 因长期不活跃被机器人自动关闭，与问题修复无关。

### 华为基础生态单列

基础适配栈是整个生态能跑起来的前提，统计时单独列，免得把同一个底座的组件重复算成独立企业采纳：

- TorchNPU / Ascend Extension for PyTorch：向 PyTorch 注册昇腾设备、算子、内存和分布式能力。官方 README 说明自 2.5.1 起可自动注册，显式 `import torch_npu` 变为可选（仍推荐）。代码排查必须连依赖与设备注册一起搜。[官方说明](https://github.com/Ascend/pytorch/blob/master/README.md)
- MindSpeed 及 LLM、RL、MM 组件：提供昇腾训练加速和专项流水线，在 Open-Sora-Plan、Haidass 等项目里按实际使用记录。注意维护动态：MindSpeed-RL 的 README 写明自 2026 年 4 月起暂停新增功能集成，保留现有优化与问题响应，并建议新方案参考 verl。[MindSpeed](https://github.com/Ascend/MindSpeed)、[MindSpeed-LLM](https://github.com/Ascend/MindSpeed-LLM)、[MindSpeed-RL](https://github.com/Ascend/MindSpeed-RL)
- TorchAir：昇腾图编译路线，属于执行栈本身。[项目](https://github.com/Ascend/torchair)
- MindSpore / MindFormers、MindIE 与 ModelZoo：分别对应框架/大模型套件、推理引擎与适配示例生态，[MindIE-LLM](https://github.com/Ascend/MindIE-LLM) 是其中的 LLM 推理引擎。示例库里出现某模型，只表明该版本放了迁移或运行脚本；原模型用什么卡训出来的，还是要回查论文。

看代码结构，昇腾支持已经落进多家非华为维护的上游仓，打通了设备发现、分布式、attention、MoE 与推理服务。准确说法是“主流开源栈里有了可审计的昇腾实现”，距离全功能对等 CUDA 还有距离。

## 四 不应混入强证据清单的材料

下面保留有追查价值的线索与排除理由。

| 条目或情况 | 当前判断 | 原因与来源 |
|---|---|---|
| AcceLLM，2024 | 模拟评估，单列 | [摘要](https://arxiv.org/abs/2411.05555) 写明 simulated evaluations，含 H100 与 910B2，属仿真而非真机评测 |
| UNIT，NeurIPS 2024 | 作者硬件描述前后矛盾 | [正式论文附录 A.1](https://proceedings.neurips.cc/paper_files/paper/2024/file/dcfb4b195fe1ec750ef13312974b620e-Paper-Conference.pdf) 同时写 128×910B 64GB（150 小时）和 CUDA 11.7，原文保留矛盾，暂不替作者解释 |
| Parallel Scan on Ascend AI Accelerators | 候选，待核全文 | [OpenReview](https://openreview.net/forum?id=wPepcNWMhs) 搜索索引提到 910B；直接访问被浏览器验证挡住，全文尚未核对 |
| AMLA、IndexSLM、A-IO、NPUMeter、AscQLUT | 待深挖 | [AMLA](https://arxiv.org/abs/2509.25224)、[IndexSLM](https://arxiv.org/abs/2607.09885)、[A-IO](https://arxiv.org/abs/2604.09752)、[NPUMeter](https://doi.org/10.1145/3820380)、[AscQLUT](https://www.sciencedirect.com/science/article/pii/S1383762126001578) 尚停在索引层，未完成主表同等深度的正文核查 |
| Rethinking Expert Trajectory Utilization、RLKD | RL 候选，全文待核 | [ACL 条目](https://aclanthology.org/2026.acl-long.1528/) 大文件超出读取上限；[RLKD 原 PDF](https://ojs.aaai.org/index.php/AAAI/article/download/40710/44671) 遇反机器人拦截 |
| LMGL-WD | 候选，硬件与阶段待核 | [AAAI 原 PDF](https://ojs.aaai.org/index.php/AAAI/article/download/38577/42539) 无法直接读取；后续即使确认任务训练用昇腾，也需与语言底模预训练拆开 |
| 大气与海洋模型迁移相关工作 | 候选，配置待核 | [AAAI 原 PDF](https://ojs.aaai.org/index.php/AAAI/article/download/41497/45458) 无法直接读取，暂不引硬件参数 |
| MagicDrive-V2 | 兼容性线索，待核 | [ICCV 2025 补充材料](https://www.openaccess.thecvf.com/content/ICCV2025/supplemental/Gao_MagicDrive-V2_High-Resolution_Long_ICCV_2025_supplemental.pdf) 返回 403，主训练硬件与兼容范围待原文复核 |
| AntAngelMed | 部署支持，无训练硬件信息 | [官方模型卡](https://huggingface.co/MedAIBase/AntAngelMed) 给出了 8×64GB 910B 与 vLLM-Ascend 部署说明；训练平台与医院生产情况无公开披露 |
| 原模型在昇腾的第三方复现 | 仅归入复现方 | 第三方 MindSpore / NPU 移植与原论文训练硬件分开计 |
| Qwen 等模型的 MindIE / vLLM-Ascend 指南 | 仅证指定部署路线 | 与模型原预训练硬件、原仓是否内置 NPU 后端分开计 |
| OpenRLHF | 上游未合入，有第三方 fork 线索 | [Ascend PR #605](https://github.com/OpenRLHF/OpenRLHF/pull/605) 关闭未合并；第三方 fork 需另查版本、执行路径与维护状态 |
| HiFA4，2026 | 理论时延估算 | [§7、附录 B/J](https://arxiv.org/html/2607.04302v1) 基于指令调度推算，目标 NPU 尚未公开，硬件计时留待后续 |
| HATA，2025 | 原论文 GPU 实验与 NPU RFC 分开 | [原论文 §5.1](https://arxiv.org/html/2506.02572v1) 用 CUDA/GPU；[后续 vLLM-Ascend RFC](https://github.com/vllm-project/vllm-ascend/issues/5507) 引用该方法，适配进度需另查代码与实跑 |

媒体报道同理。“计划采用”“采购设备”“适配完成”“上线服务”是四个阶段。没有可查的实验或代码，单凭采购消息、路标或匿名爆料，没法把某家公司整条训练线记到昇腾名下。

## 五 如何解读这张生态地图

### 真实采用已出现，但条目数不是市场份额

厂商自研、联合研发、外部独立模型实验和上游开源适配同时出现，说明昇腾已经跳出单一封闭栈。最有分量的信号，是越来越多机构开始公开可核查的硬件与软件配置。

不过，这批记录算不出装机量、收入、市场份额或集群利用率。一个模型家族会发多篇报告，一个后端撑起多个上层框架，几篇论文也可能共用一个集群。论文数、仓库数、用户数、芯片数是四个量纲，不能加在一起。

### 迁移难度取决于整条软件栈，而非一行 import

真实迁移要过整条链：设备运行时与内存、算子覆盖、自动微分、分布式通信、训练并行策略、权重格式与同步、推理调度，最后才是效果指标与服务 SLO。

Intern Lumina U2 的附录 D 是极佳的工程样本：光靠迁移模块远远不够，团队还要逐一处理 grouped matmul、MoE 反向、attention mask 语义和内存上限。`transfer_to_npu` 省掉了机械替换设备名的体力活，却管不了算子语义、性能与数值对齐。该报告同时提醒，代码里残留 CUDA 字符串，并不妨碍它最终跑在昇腾上。[适配细节](https://arxiv.org/html/2610.20818v1)

另一方面，llama.cpp 直调 CANN、Paddle 走自定义设备、MindSpore 自成体系。拿 `torch_npu` 当检索入口效率很高，拿它当唯一筛子一定会系统性漏掉大量项目。

### 上游集成在扩面，落地卡在版本矩阵

Transformers、Accelerate、Diffusers、DeepSpeed、Ray、SGLang、Liger 这些上游仓里有了真实代码，可审计性远高于宣传页。但工程落地永远锁在一个具体组合上：芯片子型号、驱动、固件、CANN、框架、适配包、模型、精度和分布式策略，动任何一个都可能踩坑。

这次核查抓到的几个边界很有代表性：LlamaFactory 新旧版对 QLoRA 的口径不一样；ms-swift 的 Liger/SGLang 集成范围窄于这两个上游本身；LMDeploy 同一版的两份文档对 A3 模型范围写的不一致；llama.cpp 在 310P 和 910B 上走了不同精度路径。“支持昇腾”只有落成可执行配置清单才有工程意义。

### 性能对比必须保留原始分母

这里刻意不做跨论文的“昇腾 vs GPU 加速倍数榜”，因为各家比的对象根本对不齐：

- xLLM 主要在同一套昇腾硬件上比不同服务框架，含版本与 SLO 差异。
- CloudMatrix384 的整机容量、实验分配卡数和理想负载均衡预测是三个数。
- Intern Lumina U2 的 NVIDIA 对照线训练预算更小，算不上等预算硬件比拼。
- DiC 用 910B 训练、A100 测吞吐；Attention Editing 的图 4 用了 H800。
- 算子微基准、每步耗时、端到端生成速度、服务 goodput、能耗和总成本互相替代不了。

引用任何性能数字，至少要把这些分母留全：模型与权重版本、精度、卡数、软件版本、输入输出长度、batch、延迟约束、基线对象、实测还是预测。缺一项，结论的可信度就掉一截。

## 六 检索覆盖 方法与盲区

### 首版为什么漏了 SemBlock 和 SAID

这两项是首版的真实漏收。复查时，用项目全名加 `Ascend` 就能搜到官方仓；SemBlock 的 [2026 年 6 月 5 日 NPU 适配提交](https://github.com/TH-AI-Lab-PKU/SemBlock/commit/ff1c3fde209682741f7b6742b601befe10fc535c) 与 SAID [8 月 14 日前就已上线的迁移指南](https://github.com/TH-AI-Lab-PKU/SAID/blob/a2d7f60dca8b5c1fb4d9defa9e5a9c296485cf5a/README.md)，都早于首版成稿，不存在“尚未发布”或“被搜索引擎屏蔽”的问题。

真正的缺口在于排查结构：首版围绕芯片词、知名大模型和主流框架展开，没把扩散语言模型子领域、论文配套仓库和同团队周边项目串起来。SemBlock 和 SAID 的论文标题、摘要都不强调昇腾，核心证据藏在仓库里——前者把执行路径包在 `accelerator_utils.py` 中，后者的手工适配步骤干脆写在 README 里。光搜代码正文里的 `import`，天然漏掉 README 方案；论文实验平台与后续开源适配必须分开检索。

首版原本就收了 B/C 类适配项目，也没只靠 `910B` 或 `import torch_npu` 两个词过滤，因此不能拿“非 910B 实测”或“单关键词误筛”来解释漏收。由于首版没留存逐条可复现的查询日志、排序结果和筛选记录，具体在哪一步漏掉已无从倒推，这里只确认覆盖缺口本身。

### 补查怎样改变方法

本次除了补上两个名字，还加了五条交叉检索线：

- 按子领域铺开：把扩散语言模型、block decoding、KV 缓存与卸载、长上下文通信、量化、稀疏矩阵、图网络逐一组合 Ascend、Atlas、CANN、HCCL 和 NPU 消歧词。
- 论文与仓库双向互查：从论文摸到作者仓，核 README、依赖、设备抽象、算子、运行入口和测试；也从仓库反查论文，免得把 GPU 论文的数字安到后加的昇腾路径上。
- 沿团队与依赖延伸：顺着同实验室项目、相关工作、引用链和显式依赖找候选（例如从推理框架下探到通信和算子库），底层库与上层调用方去重记数。
- 放开 910B 窄框：分别保留 910C、950、Atlas 整机名和型号不明的 Ascend，不猜 SKU。
- 如实记录负面与未完成项：手工适配、未合并 PR、GPU 基准、访问受阻和纯依赖提及各自归位，不凑数字。

建议后续维护时留存每次查询的日期、命中、纳排理由和阅读版本，拆开标记摘要、正文和代码核验；页内搜索零命中顶不了通读实验章节。PV-Decoding 在 HTML、PDF 和正式版之间的硬件差异也提醒我们，不同一手源打架时要把分歧摊出来，不要挑写得最细的那句当定论。新发现条目均按一手版本标注日期，与补查日期分开。

### 检索范围与仍然存在的盲区

检索按主题和来源分批推进：先借搜索引擎摸候选，再回一手论文、会议附录、官方模型卡和仓库文件。代码端除 `import torch_npu` 外，同时查 `torch.npu`、`npu_fusion_attention`、HCCL、CANN、AscendC、ACLNN、NPU 后端目录、依赖清单与 CI 配置，并对镜像、fork 和上下游组件去重。

常用组合覆盖五类维度：

- 硬件词：`Ascend`、`昇腾`、`Ascend 910`、`910B`、`910C`、`NPU`，配 Atlas / CANN 上下文。
- 任务词：pretraining、fine-tuning、inference、serving、RL、GRPO、multimodal、diffusion、GNN、operator、compiler、scheduling、HPC。
- 来源与域名：arXiv、ACL Anthology、NeurIPS / ICLR / MLSys / USENIX 会议材料，GitHub、Hugging Face、ModelScope、Gitee / GitCode 及官方文档。
- 反向追溯：顺着已发现论文的实验设置、README、适配指南和运行示例反查硬件与实现。
- 分支与身份核查：跟进仓库迁移、更名、官方专用分支与 release 分支。AReaL 的昇腾专用分支、FlagGems 的上游后端，只盯旧仓名或默认路径极易漏掉。

全程遵守工具限额与站点访问限制，没用代理轮换、验证码破解或高频抓取；聚合站、自动摘要页和抓取日期只作线索，核心判断全部回查一手材料。

即便如此，这份清单仍有明显盲区：未发表的企业部署、私有仓库、全部论文附录、尚未入索引的新提交，以及大量只在 GitCode/Gitee 或中文社区流传的资料都不在覆盖内。ONNX、TVM、JAX、传统 CV/语音、小型学术任务与边缘端也未逐仓穷举；遇验证或下载失败的原文一律标为待核。

接下来最值得补的四件事：逐条核实硬件 CI 实跑日志；收集公开训练日志与复现实验；把文档兼容矩阵对齐到具体发行版；补全未标型号报告的 SKU 披露及候选论文的正式版与勘误。纳新规则保持不变：证据写到哪，结论就停在哪。

## 七 给读者的使用建议

如果只关心“真有人在用”，优先翻 FRAME、CodeGeeX、Spark-Prover-X1、Open-Sora-Plan、Intern Lumina U2 和 xLLM 的逐阶段硬件记录。如果准备把自家项目往昇腾上迁，直接查目标框架与推理后端在对应版本上的兼容矩阵，别照搬别人模型的配方。如果做性能对比或采购评估，建议在同一质量、延迟和成本约束下跑自己的真实工作负载。

落到一句判断：昇腾已经跑进多家机构的真实训练和推理链路，开源支持也铺到了多个主流上游仓；具体成不成熟，要按“任务 + 版本 + 硬件”这个三元组逐个看。相比继续往名单里塞名字，把现有每一条的证据粒度磨实更值钱。
