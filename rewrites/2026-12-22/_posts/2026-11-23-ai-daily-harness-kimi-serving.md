---
title: "AI 日报：DeepSeek Harness 接入代码审阅，Kimi B300 高并发先过首 token 这一关"
date: 2026-11-23T05:31:00+08:00
summary: "DeepSeek Harness alpha 加入任务时间线与代码审阅；Kimi K3.1 Pro B300 配方合入主线，高并发下的首 token 延迟仍待实测核验。其余四条覆盖 Inkling 小矩阵优化、DFlash2 启动兼容、MiniMax-H3 视频冷启动和 SGLang KV 传输。"
last_modified_at: "2026-12-22"
section: daily
label: "AI 动态"
tags: [DeepSeek, Kimi, B300, vLLM, SGLang, 推理性能]
demo: false
sources:
  - title: "DeepSeek Harness 0.2.3-alpha.1 发布说明"
    url: "https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.3-alpha.1"
  - title: "vLLM #69264：Kimi B300 PD 配方"
    url: "https://github.com/vllm-project/vllm/pull/69264"
  - title: "vLLM #69168：Inkling 小 M 矩阵核"
    url: "https://github.com/vllm-project/vllm/pull/69168"
  - title: "vLLM #68827：DFlash2 anchor-first 布局"
    url: "https://github.com/vllm-project/vllm/pull/68827"
  - title: "SGLang #52225：MiniMax-H3 视觉塔预热"
    url: "https://github.com/sgl-project/sglang/pull/52225"
  - title: "SGLang #46460：MooncakeTransport"
    url: "https://github.com/sgl-project/sglang/pull/46460"
---

以下汇总北京时间 2026 年 11 月 22 日 05:31 至 23 日 05:31 之间公开的预览版本与上游主线合入；进入稳定版或公开镜像仍需后续发版。

## 1. DeepSeek Harness 把任务阻塞和代码审阅搬进客户端

代码审阅和任务状态开始下沉成运行时能力，不再全靠聊天摘要硬塞等待状态、阻塞原因和子任务进展。11 月 22 日 11:19 发布的 [DeepSeek Harness alpha.1](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.3-alpha.1) 带来实验性任务时间线、GitHub PR 审阅页、GitLab 审阅与合并，以及可选的 Linear、Notion、腾讯文档、飞书、企业微信、腾讯会议和钉钉连接器。当天 19:00 跟进的 [alpha.2](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.3-alpha.2) 只调整了 Node.js 版本要求，没有新增功能。

这轮更新聚焦在工作流和可观测性上，目前仍在 alpha 阶段。如果要接进团队流程，建议先测三件事：能不能定位一个真实阻塞、恢复后任务状态是否一致、审阅权和合并权能不能拆开授权。

## 2. Kimi K3.1 Pro 的 B300 配方合入主线，容量先看首 token 延迟

11 月 23 日 00:25，[vLLM #69264](https://github.com/vllm-project/vllm/pull/69264) 合入了 Kimi K3.1 Pro 在 B300 上的 Dynamo + vLLM 分离式配方。它固定了镜像和 Dynamo 版本，并按并发档位切分 P/D 副本数与 draft token 配置。

在 InferenceX 作者[已跑完的旧 sweep](https://github.com/SemiAnalysisAI/InferenceX/actions/runs/44931328829) 里，48、96、660 客户端的 P90 TTFT 分别是 1.07、3.84、10.72 秒。到最高并发点，一成请求要等 10 秒以上才能吐出首字。看曲线时得留意配置差异：48 和 96 都是 1P3D，但 draft token 从 5 调成了 4；660 换成了另一套 4P5D 拓扑。也就是说，这组点把并发、副本配比和草稿长度绑在了一起。

[InferenceX #5175](https://github.com/SemiAnalysisAI/InferenceX/pull/5175) 随后把 4P5D 测点从 660 降到 600 客户端。作者另报了 7.04 秒，但对应的[新 sweep 测点](https://github.com/SemiAnalysisAI/InferenceX/actions/runs/45060814796/job/137326484028)当时还在排队，旧 sweep 里也没有这条记录。10.72 秒和 7.04 秒踩在 660 和 600 两档并发上，得等新测点出结果再复核。评估容量时，我会先用 TTFT 和 TPOT 卡出达标档位，再比有效输出和 GPU 数，并把输入 token、缓存命中 token 和模型实际生成的 token 分开算。

## 3. Inkling-2-Mini：单个小矩阵核快了近 7 倍，整机 ITL 降约 7.5%

单算子跑出漂亮倍率，落到整机延迟往往只省下不到一毫秒。11 月 22 日 08:09 合入的 [vLLM #69168](https://github.com/vllm-project/vllm/pull/69168) 在 RTX 5090 上把 M=8、N=32 的短卷积投影从 13.9 µs 压到了 2.0 µs，GB10 审阅者也测出同形状算子从 15.1 µs 降到 2.6 µs。

提速来自 Split-K。N=32 这种窄输出拆不出足够的并行 tile，改由多个 CTA 算出 FP32 部分和，再按固定切分顺序归并，才把 GPU 并行度拉起来。这个设计锁住的只是归并顺序，未涉及与未切分路径的逐位一致性或 Tensor Core 内部累加位宽。

回到端到端，作者测的是三条改动打包的结果——包括此次 Split-K、loop blend 和 Q/K/V 合并。在 Inkling-2-Mini + DSpark、合成负载、并发 1 的条件下，两组冷启动服务对照的平均 ITL 从 10.70 ms 降到 9.89 / 9.91 ms，降幅约 7.5%。GB10 那边只有单算子数据，没有配套的整机 ITL 测试。做选型评估时，建议把热点形状分布、kernel 耗时和端到端延迟拆成三本账来看。

## 4. DFlash2 的 anchor-first 草稿打通了主线启动路径

这项改动解决的是模型产物和运行时之间的布局对齐，让此前会被拒之门外的 checkpoint 能在主线正常启动。11 月 23 日 00:07 合入的 [vLLM #68827](https://github.com/vllm-project/vllm/pull/68827) 修复了旧路径拒绝 `sample_from_anchor: true` 的问题。运行时现在会按配置区分 anchor-first 的 K 个查询与普通布局的 K+1 个查询，并用统一宽度处理 KV lookahead 和对应的卷积分块。

在公开的 Qwen3.8-27B-DFlash2-Exp 草稿配置上，作者测得启动后的 acceptance length 为 6.03；另一款普通布局草稿的 128 条对照输出则完全一致。这一步补齐了布局和分配约定。部署侧建议分两步验收：先确认目标 checkpoint 能否正常拉起，再在相同负载下把验证开销、TPOT 和接受长度放在一起算 decode 收益。

## 5. MiniMax-H3：把首条视频请求的编译耗时挪到启动阶段

11 月 23 日 02:37–02:39，SGLang 连续合入三项围绕 MiniMax-H3 冷启动和部署密度的改动，核心取舍是用更长的启动时间换更稳的首请求体验。

[视觉塔预热 #52225](https://github.com/sgl-project/sglang/pull/52225) 把部分 cuDNN JIT 提前到服务 ready 之前。在两张 B300、编码器 TP2、空编译缓存的单次对照中，首个 16:9 关键帧请求的文本编码阶段从 7.182 秒降到 2.676 秒，省下约 4.5 秒；代价是 FL2VA 进程从启动到健康检查通过多花了约 14.5 秒（190.38 → 204.85 秒）。省下的时间发生在文本编码这一段，配合 [Triton 改动 #52224](https://github.com/sgl-project/sglang/pull/52224) 还可以减少形状变化触发的重编译，遇到新的 top-k bucket 时仍会现场编译。

[双分区部署 #52023](https://github.com/sgl-project/sglang/pull/52023) 则允许 FL2VA 和 Ref2VA 在同一服务里共享文本编码器与两个 VAE。不过两个 DiT 仍各占约 61.73 GiB 权重，显存吃紧时可能会随请求切换来回搬运。上线验收建议盯紧三项指标：启动到健康耗时、首请求分阶段延迟，以及混合流量下的权重切换频率。

## 6. SGLang 抽出 MooncakeTransport，削减细粒度 KV 的 CPU 计划开销

11 月 22 日 17:43 合入的 [SGLang #46460](https://github.com/sgl-project/sglang/pull/46460) 把 Mooncake 的缓冲区注册、计划执行和生命周期收进公共 Transport 接口，线上协议与线格式保持不变。

当 KV 切得足够细时，瓶颈往往先落在主机侧的页表准备和注册寿命上。作者在最终 rebase 前的早期版本里做过一组 CPU mock：72 层、每层 2,048 页组时，传输计划中位耗时从 46 ms 降到 10 ms，直接砍掉 36 ms 的主机准备开销；如果每层只有 16 组，耗时则从 0.28 ms 略升至 0.33 ms。两张 H100 上跑 Qwen3-8B 1P1D 的对照吞吐基本持平，高并发点为 8.90 → 8.90 req/s。基准数据采自最终 rebase 之前的版本，测试环境覆盖 CPU mock 和双 H100，昇腾端到端仍需另跑验证。落到真实传输链路压测时，建议把碎片程度、计划耗时、TTFT 和异常后的缓冲区回收放在一起看。

相关阅读：[vLLM 的两次前缀缓存修复]({{ '/2026/11/23/vllm-kv-contiguous-prefix-offload/' | relative_url }})。它处理的是另一条路径上的问题：已经写进 CPU 或磁盘的 KV，下一次请求来时仍可能拼不出连续前缀。
