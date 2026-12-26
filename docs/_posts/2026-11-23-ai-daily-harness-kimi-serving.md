---
title: "AI 日报：DeepSeek Harness 接入代码审阅，Kimi B300 基准遇到首 token 门槛"
date: 2026-11-23T05:31:00+08:00
summary: "DeepSeek Harness alpha 增加任务时间线和审阅；Kimi K3.1 Pro 的 B300 配方更新后，高并发点仍需核验首 token 延迟。另看 Inkling 小矩阵、DFlash2 启动兼容，以及 SGLang 的视频冷启动和 KV 传输。"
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
editorial_version: v2
last_modified_at: '2026-12-26'
---

代码审阅逐渐成为 Agent 运行时的一部分，推理服务的容量评估也要先划清达标门槛。资料核验截至北京时间 2026 年 11 月 23 日 05:31，覆盖前 24 小时内正式公开的预览与上游合入；进入稳定版和公开容器仍需各自核实。

## 1. DeepSeek Harness 在客户端追踪阻塞与审阅

11 月 22 日 11:19 发布的 alpha.1，[DeepSeek Harness 发布说明](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.3-alpha.1)公开了实验性任务时间线、GitHub PR 审阅页、GitLab 审阅及合并，还有可选 Linear、Notion、腾讯文档、飞书、企业微信、腾讯会议、钉钉连接器。当天 19:00 的 [alpha.2](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.3-alpha.2)只公布调整 Node.js 要求，功能发布以此前版本为准。

运行时直接管理审阅、等待和子任务状态，可以少占聊天摘要篇幅。这批改动围绕可观察性和工作流，代码智能有待单独评测，且仍为 alpha。使用前测试真实阻塞能否定位、恢复任务后状态是否一致。审阅、合并授权也应分离验证。

## 2. Kimi K3.1 Pro 在 B300 上的并发点须过首字门槛

11 月 23 日 00:25，[vLLM #69264](https://github.com/vllm-project/vllm/pull/69264)合入，B300 上的 Dynamo + vLLM 分离式配方锁定镜像与 Dynamo 版本，按并发调整 P/D 副本、draft token 等配置。InferenceX 作者在[已完成的旧 sweep](https://github.com/SemiAnalysisAI/InferenceX/actions/runs/44931328829)报告 48、96、660 客户端的 P90 TTFT 分别为 **1.07、3.84、10.72 秒**。48 和 96 同用 1P3D，draft token 从 5 改为 4。660 改用 4P5D，曲线涉及并发之外的配置变动。

[InferenceX #5175](https://github.com/SemiAnalysisAI/InferenceX/pull/5175)后来将 4P5D 的测点从 660 改到 600，作者另报 7.04 秒，相关[新 sweep 测点](https://github.com/SemiAnalysisAI/InferenceX/actions/runs/45060814796/job/137326484028)截至核验仍排队，未被旧 sweep 覆盖。**10.72 与 7.04 秒的并发不同，尚无同负载加速证据。** 容量验收应先按 TTFT、TPOT 筛达标点，再比较有效输出与 GPU 数量，并分开统计输入、缓存命中和实际生成 token，报告真实输出吞吐。

## 3. Inkling-2-Mini 在 5090 的微秒优化只拉低整机 ITL 约 7.5%

11 月 22 日 08:09，[vLLM #69168](https://github.com/vllm-project/vllm/pull/69168)合入。作者用 RTX 5090 跑短卷积投影，M=8、N=32 由 **13.9 降到 2.0 µs**。窄输出不足以给 tile 充分并行，Split-K 分给多个 CTA 算 FP32 部分和，按固定切分顺序归并。由此可知合并顺序，是否与未切分路径逐位相同、Tensor Core 内部累加位宽均须其他证据。

端到端同时包含三项变更，另有 loop blend 和 Q/K/V 合并。Inkling-2-Mini + DSpark 在合成负载、并发 1 的两个 fresh-server 对照中，作者报告平均 ITL **10.70 → 9.89／9.91 ms**。这项延迟改善远低于全模型 7 倍提速。GB10 审阅者另测短卷积同形状 **15.1 → 2.6 µs**。尚无匹配整机 ITL 对照，选型需分开衡量热点形状分布、kernel 与 end-to-end。

## 4. DFlash2 anchor-first 草稿接通主线的启动布局

11 月 23 日 00:07，[vLLM #68827](https://github.com/vllm-project/vllm/pull/68827)合入，过去声明 `sample_from_anchor: true` 的 checkpoint 会被拒绝。现在按配置识别 anchor-first 的 K 个查询和普通布局的 K+1 个查询，以统一宽度处理 KV lookahead 和卷积分块。作者用公开 Qwen3.8-27B-DFlash2-Exp 草稿配置启动后报告 acceptance length 6.03，另一个普通布局草稿的 128 个对照输出全部一致。

这里打通的是产物与运行时布局、分配约定，没有同一模型的速度 A/B，接受长度不足以确定全局 decode 提速。部署先核对 checkpoint 能否正常启动，同负载下再比较验证开销、TPOT、接受长度。

## 5. MiniMax-H3 的视频冷启动换成进程预热

11 月 23 日 02:37–02:39，SGLang 合入三项改动，[视觉塔预热 #52225](https://github.com/sgl-project/sglang/pull/52225)将部分 cuDNN JIT 挪到 ready 之前。两张 B300、编码器 TP2、空编译缓存的单次测试，首个 16:9 关键帧请求的**文本编码阶段 7.182 → 2.676 秒**，FL2VA 启动至健康时间却 **190.38 → 204.85 秒**。[另一项 Triton 改动 #52224](https://github.com/sgl-project/sglang/pull/52224)减少形状变化带来的重编译，新 top-k bucket 仍需编译。

[双分区部署 #52023](https://github.com/sgl-project/sglang/pull/52023)支持单服务的 FL2VA、Ref2VA 共享文本编码器和两个 VAE；两个 DiT 权重仍各约 61.73 GiB，显存吃紧时可能随请求搬运。启动到健康、首请求分阶段延迟、混合负载权重切换都要验收；7.182 → 2.676 秒只改进单阶段，整个视频请求尚需验证。

## 6. MooncakeTransport 精简了部分 SGLang 主机计划工作

11 月 22 日 17:43，[SGLang #46460](https://github.com/sgl-project/sglang/pull/46460)合入，统一 Transport 接口下的 Mooncake 缓冲区注册、计划执行和生命周期，保留线上协议、线格式。作者早期 CPU mock 里，72 层、每层 2,048 页组的计划中位耗时 **46 → 10 ms**；每层 16 组时为 **0.28 → 0.33 ms**。两张 H100 的 Qwen3-8B 1P1D 实测吞吐基本不变，高并发点 **8.90 req/s → 8.90 req/s**。这些数字早于最终 rebase，昇腾端到端尚待验证。

KV 碎片越多，主机页表准备和注册寿命越值得优先于 RDMA 本身考察。CPU mock 之外仍需真实传输测试，合看碎片程度、计划耗时、TTFT 及失败后缓冲区安全回收。

相关阅读：[vLLM 的两次前缀缓存修复]({{ '/2026/11/23/vllm-kv-contiguous-prefix-offload/' | relative_url }})，这属于不同路径，写入 CPU 或磁盘的 KV 在下一请求未必能组成连续前缀。
