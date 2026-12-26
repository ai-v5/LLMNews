---
title: "AI 日报｜Hy4 开放正式权重，TensorRT-LLM 接入 Rubin，智能体运行时补齐状态管理"
date: 2026-11-21T05:32:00+08:00
summary: "五条新进展：Hy4 发布 BF16、FP8 与 Base 权重；TensorRT-LLM 1.3 带来 Rubin 预览和后端迁移；Codex CLI 与 Hermes 更新远程执行、线程状态及提示缓存管理；OpenAI 发布药物化学推理基准。"
last_modified_at: "2026-12-22"
section: daily
label: "AI 动态"
tags: [开源模型, Rubin, 推理系统, 智能体, 性能工程]
demo: false
sources:
  - title: "Tencent Hy4 官方模型卡"
    url: "https://huggingface.co/tencent/Hy4"
  - title: "TensorRT-LLM v1.3.0"
    url: "https://github.com/NVIDIA/TensorRT-LLM/releases/tag/v1.3.0"
  - title: "Codex CLI 0.171.0"
    url: "https://github.com/openai/codex/releases/tag/rust-v0.171.0"
  - title: "Hermes Agent v0.23.3"
    url: "https://github.com/NousResearch/hermes-agent/releases/tag/v0.23.3"
  - title: "OpenAI MedChemBench 公告"
    url: "https://openai.com/index/introducing-medchembench/"
---

今天的主线很清楚：大模型比拼正在落到三件工程实事上——能自己拉下来跑的权重、真正省带宽的低精度路径，以及长周期运行不丢状态的智能体基础设施。以下五条覆盖北京时间 2026 年 11 月 21 日 05:32 之前的 24 小时，GitHub 版本统一按 Release 的 `published_at` 计时。

## 1. Hy4 开放正式权重：长上下文投机解码有了新样本

11 月 20 日（北京时间），腾讯放出了正式版权重：Hy4、Hy4-FP8 和 Hy4-base（区别于此前上线的 API 和 Hy4 flash）。三个官方仓库的提交时间戳分别是当日 11:05:49、11:05:53 和 11:05:54，这里记录的是仓库更新时刻。模型采用 Tencent Hy License，和 Apache 2.0 不同，接入业务或再分发前先核对条款。[官方模型卡](https://huggingface.co/tencent/Hy4)、[FP8 权重](https://huggingface.co/tencent/Hy4-FP8)、[Base 权重](https://huggingface.co/tencent/Hy4-base)。

规模上，语言骨干是 770B 总参数、每 token 激活 49B，另外带一个视觉编码器和 3.3B 的 DFly2 草稿模型。工程预算要分开算：49B 激活参数用来估算计算量，显存容量预算仍得按 770B 总权重去配。Base 属于预训练基座，只适合继续训练或微调，做对话直接上指令版 Hy4。

最有看点的设计是 DFly2 复用主模型对应层的 KV 和稀疏索引。模型卡显示，每个草稿层只读索引器选出的约 2K 个位置，省掉了单独维护草稿 KV 的开销；在 PD 分离架构里，草稿模型也不用参与 prefill。这套机制很适合用来研究长上下文投机解码的真实增量成本，不过草稿那 3.3B 权重和前向执行依然要算进成本。落地到现有工具链时约束也很明确：当前 SGLang 的 DFly2 部署路径暂不支持 P/D 分离和上下文并行，权重可以跑 FP8，KV 仍须用 BF16。[SGLang 部署说明](https://docs.sglang.io/cookbook/autoregressive/Tencent/Hy4)、[DFly2 与部署说明](https://huggingface.co/tencent/Hy4#dfly2-for-speculative-decoding)。

以上参数与设计来自模型卡。真要评估，我会把硬件、输入输出长度和并发固定下来，跑两组对照——BF16 对比 FP8，以及开、关草稿模型——重点看准确率、接受率、每请求延迟和每卡吞吐。

## 2. TensorRT-LLM 1.3：Rubin 预览落地，旧后端正式退场

NVIDIA 在 11 月 20 日 10:45（北京时间）发布了 TensorRT-LLM v1.3.0。这一版加入 Rubin SM107 预览支持，官方已在 Vera Rubin 上完成验证，并列出 DeepSeek-V4、Kimi K3 等模型支持。同时，它移除了 TensorRT 后端和旧版 C++ Executor/runtime API，PyTorch 成为唯一后端——依赖 `trtllm-build` 的老链路需要重做迁移。[官方 Release](https://github.com/NVIDIA/TensorRT-LLM/releases/tag/v1.3.0)。

低精度方向有几处实质更新：Rubin NVFP4 MoE 默认启用 uGPU locality，尽量把访存留在各 GPU die 本地；新增 MXFP8 W8A8 linear/MoE 与 DSA FP4/FP8 decode 内核；同时通过 Marlin 给 Hopper/Ada 补了 NVFP4 W4A16 低精度权重路径。

收益吃到的主要是具体硬件和算子的红利。原生 FP4 乘法吞吐属于具备对应硬件单元的平台，Hopper/Ada 走的是 Marlin 的 W4A16 低精度权重路径。落到自己的模型上能快多少、精度掉多少，得逐项查清权重存储、激活精度、实际命中的算子后端、HBM 流量和模型质量。

RL 场景也有两个实用接口：返回逐 token 专家路由的 Router Replay，以及运行中的权重更新。它们补上了训推衔接的底层通道，至于能带来多少收敛或吞吐收益，还得放到实际 RL 任务里测。

我不会直接拿这个大版本替掉线上环境，建议单拉一条回归分支。目前 Rubin 仍处于预览阶段，官方 Release 也还列着部分 NVFP4、PD 分离和 FP8 KV 配置的已知问题。迁移评估要把模型质量、稳定性、迁移后的配置一致性和性能打包一起验。

## 3. Codex CLI 0.171：远程执行和子代理状态收进同一工作台

11 月 20 日 08:44:47（北京时间），Codex CLI 发布稳定版 rust-v0.171.0。这一版默认开启终端工作台，把文档、图片和子代理记录直接摆在主对话旁边；新增 `codex exec --remote <ADDR>`，支持在已有 app server 上启动或恢复非交互会话，终端内也多了远程控制入口。模型目录同步加入了 GPT-6.2 Sol 和 Astra。[官方 Release](https://github.com/openai/codex/releases/tag/rust-v0.171.0)。

比起界面改版，底层的状态修复更实用：
- 切换或恢复会话时，草稿、排队输入和中断输入继续归属原线程。
- 更换工作目录时，权限配置保持不变。
- 上一轮迟到的完成事件不会再取消新一轮审批。
- 执行中途调整方向时，较早编辑的累计差异得以保留。

评估多智能体工具，并发能开多少个 worker 只是一面；日常真正决定能不能用起来的，是能否追查谁改了什么、每条输入属于哪条线程，以及旧任务事件会不会污染当前上下文。这版补齐的是控制面和可观测性，子代理变多后正确率能不能跟着涨，还得看实际编排效果。启用远程执行时，独立配置访问权限和安全边界这一步省不掉。

## 4. Hermes Agent 0.23.3：提示缓存生命周期做成显式机制

GitHub 发布时间为 11 月 20 日 08:34:38（北京时间，按 UTC `published_at` 换算；Release 正文写的是 November 19）。这一版把上一版以来攒下的大批改动打包成稳定发布，完整整理后的更新说明要等 v0.24.0。[官方 Release](https://github.com/NousResearch/hermes-agent/releases/tag/v0.23.3)。

工程上最值得看的是提示缓存生命周期管理：在长工具调用期间做缓存预热、在一小时缓存过期前压缩闲置会话，`cache_ttl` 默认改为自动选择。配套还有两项上下文策略：压缩时把移除的工具结果归档留存，同时默认开启主动工具结果裁剪。

常驻智能体的账单由模型单价、工具等待、空闲间隔、缓存命中和上下文压缩共同决定。预热本身耗资源，压缩又可能丢掉任务细节，默认配置未必更省钱。我会用四个指标做对照：单位成功任务成本、缓存命中 token 比例、恢复任务延迟，以及归档信息的找回准确率。

另一个容易踩坑的地方在交付渠道：CLI、Store、容器和安装器桌面版的推送节奏并不同步，看到 GitHub 打了新标签，还是得去自己用的那一端确认是否已经带上这些能力。

## 5. OpenAI 发布 MedChemBench：把药物化学推理拆成四个评分环节

11 月 20 日（原始公告仅标注日期），[OpenAI 公告](https://openai.com/index/introducing-medchembench/)推出了 MedChemBench。它把 99 道源自公开研究的问题拆成四个环节：结构识别、证据推理、候选排序和性质预测。在厂商报告的 xhigh 设置下，GPT-6.2 Astra 拿到 84.5% 的可得分值，GPT-6 Astra 为 83.3%。这两个分数包含部分得分，按得分点累计，反映公开文献题上的分步得分情况——既区别于整题答对率，也不同于新药研发成功率。

这种拆法能直接看出短板：模型究竟卡在读图、解释已知实验，还是预测新结果上。因为题目取材于公开文献，这组分数反映的是回顾性表现；要判断模型在未来未见实验上的能力，还得做前瞻性验证。

## 今日判断

按优先级，我会先看 Hy4 权重和 TensorRT-LLM 1.3，再看两个智能体运行时的更新。前两项直接关系到新模型和底层执行路径，后两项解决的是长周期运行中的状态、缓存与远程控制问题。

这几条消息指向同一笔工程账：部署开销不会随着权重开放自动降下来，峰值算力也取决于硬件实际执行的算子，而并发子代理的可靠度最终要靠状态追踪和故障恢复兜底。验收指标始终是固定质量目标下的成本、吞吐、延迟和故障恢复。
