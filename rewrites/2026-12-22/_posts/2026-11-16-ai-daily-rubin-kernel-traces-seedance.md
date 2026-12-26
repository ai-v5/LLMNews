---
title: "每日 AI 新闻｜Rubin 上的 GLM-5.2 专用路径、GPU 算子追踪与 Seedance Flash 接口"
date: 2026-11-16T05:30:00+08:00
summary: "TensorRT-LLM 给 Rubin 上的 GLM-5.2 合入高吞吐专用路径，SGLang 支持记录算子内部事件；另有 ROCm 上的 DeepSeek 优化、llama.cpp、AutoGPT 与视频 API 更新。"
last_modified_at: "2026-12-22"
section: daily
label: "AI 动态"
tags: [推理系统, Agent, 多模态, 开源]
demo: false
sources:
  - title: "TensorRT-LLM #21585"
    url: "https://github.com/NVIDIA/TensorRT-LLM/pull/21585"
  - title: "vLLM #67377：ROCm MXFP8 路径"
    url: "https://github.com/vllm-project/vllm/pull/67377"
  - title: "SGLang #50374"
    url: "https://github.com/sgl-project/sglang/pull/50374"
  - title: "llama.cpp #31904"
    url: "https://github.com/ggml-org/llama.cpp/pull/31904"
  - title: "AutoGPT Platform beta v0.11.3"
    url: "https://github.com/Significant-Gravitas/AutoGPT/releases/tag/autogpt-platform-beta-v0.11.3"
  - title: "BytePlus ModelArk：Dreamina Seedance 2.5 系列"
    url: "https://docs.byteplus.com/en/docs/ModelArk/seedance-2-5"
---

本期覆盖北京时间 2026 年 11 月 16 日 05:36 前的 24 小时：仓库条目按主线合入时间计，软件按版本公开时间计，文档更新单独标出。性能数字均取自对应 PR 作者的记录。

## 1. TensorRT-LLM 给 Rubin 上的 GLM-5.2 开了高吞吐专用路径

做高吞吐推理，prefill 和 decode（P/D）的并行组、KV cache 表示和推测长度得一起定。11 月 15 日 12:20（北京时间），TensorRT-LLM 主线合入了 GLM-5.2 NVFP4 面向 Rubin 的专用实现，列出 28、32、36 卡三种拓扑：prefill 实例走 TP4/EP4，decode 实例走 TP16/EP16，同时启用 attention DP、NVFP4 KV cache 和 MTP。除了新增配置，模型加载以及 attention、MoE、推测解码的执行路径都做了对应改动。[合入记录](https://github.com/NVIDIA/TensorRT-LLM/pull/21585)

读这组 PR 数据要看清两个前提：性能验证还挂在一份尚未合入的 [Mooncake 实验草稿](https://github.com/NVIDIA/TensorRT-LLM/pull/21586) 上，并且固定了接受的草稿 token 数。真要评估线上吞吐，建议在自由采样下单独复测。

## 2. vLLM 在 ROCm 上换了 DeepSeek-V4.1-Flash 的两条算子路径

两条优化各砍各的耗时，合在一起看才能分辨哪些改进真正落到了端到端。11 月 15 日 09:46（北京时间），vLLM 为 MI355X 合入 AITER FlyDSL MXFP8 GEMM 路径；作者离线加权计时里，所测 dense GEMM 的 prefill 耗时从 189.8 ms/step 降到 106.7 ms/step，压缩的是计算时间。当天 20:56，vLLM 又在 gfx950 上把 mHC 接缝从两次 Triton 启动合并为一次 HIP Mega-MHC；单接缝微基准快了 16%–41%，但在每组 3 次的服务对照里，整体增益淹没在波动中。[MXFP8 PR](https://github.com/vllm-project/vllm/pull/67377) · [Mega-MHC PR](https://github.com/vllm-project/vllm/pull/65992)

微基准里省掉的启动开销，放到整条服务链路上未必显眼，也和 GEMM 节省的计算时间分属不同环节。我会把这两项放到相同权重、上下文和并发条件下做端到端对比，重点盯吞吐、交互速度和显存。

## 3. SGLang 把 GPU 算子内部的停顿导出成时间线

总耗时变长只能揪出慢算子，要定位启动后哪一段在等，得靠算子内部事件。11 月 16 日 00:41（北京时间），SGLang 合入 JIT 算子调试追踪：可在 warp 内标记阶段，记录驻留 warp 和线程块更替，结果直接导出到 Perfetto。实现提供两条路径，一条走 NVIDIA IKET（需可选组件及受支持硬件），另一条直接在内核里读时钟。[SGLang #50374](https://github.com/sgl-project/sglang/pull/50374)

插桩本身会扰动执行，作者测得 IKET 的开销在 0.5%–10% 之间，具体取决于设置。排查卡顿时打开它定位瓶颈，测最终性能时关掉追踪即可。

## 4. llama.cpp 给 Ripple 接上 DFlash2，并补了两款本地语音转写

在消费级设备上提速，除了压低模型精度，还可以让辅助模型打草稿、目标模型做验证。11 月 15 日 19:36（北京时间），llama.cpp 为 Ricursive Ripple-65B-Preview 合入 DFlash2 推测解码适配；11 月 16 日 04:25，多模态模块又接入 Boson Higgs Audio v3 STT 与微软 VibeVoice-ASR-HF，扩充了本地转写选项。两笔合入都落在推理引擎适配层面。[DFlash2 合入](https://github.com/ggml-org/llama.cpp/pull/31904) · [语音转写合入](https://github.com/ggml-org/llama.cpp/pull/32329)

DFlash2 PR 给出一组 M5 Max 上的结果：特定 GGUF 量化、温度 0、单流下，输出速度从 11.9 提到 36.5 token/s。提速幅度受草稿接受率牵制，而接受率会随配置和任务变化；这组数据测的是零温度单流，多并发、长提示或其他设备需要另测。

## 5. AutoGPT Platform 新增本地电脑执行目标

工作流从托管沙箱落到个人设备上，执行位置、文件权限和审计记录就成了部署清单里的必管项。11 月 15 日 16:59（北京时间），AutoGPT 发布 Platform beta v0.11.3，带来远程 Local PC 执行目标、原生移动端服务基础和排程修正。发布说明同时提到修复了多项私下报告的问题，并计划在生产修复上线后发公告，细节和影响等级要等公告放出。[官方 release](https://github.com/Significant-Gravitas/AutoGPT/releases/tag/autogpt-platform-beta-v0.11.3)

这一版在移动端先搭了原生服务基础，完整客户端尚未向所有用户开放。评估本地执行方案时，我会先把这几项权限与审计边界定清楚。

## 6. BytePlus 补入 Dreamina Seedance 2.5 Flash 接口文档

判断一款视频模型能不能接进生产，看接口里有没有把参考素材、编辑和延长单独列清楚，比单看模型名实在得多。11 月 15 日的 BytePlus 文档更新（页面未标更新时间的时区）补入了 `dreamina-seedance-2-5-flash-261115`：支持文生视频、首尾帧与多模态参考，以及编辑和延长；规格表标明 480p/720p、4–30 秒。[官方教程](https://docs.byteplus.com/en/docs/ModelArk/seedance-2-5) · [官方模型目录](https://ai.byteplus.com/ark/region%3Aap-southeast-1/docs/model-list)

Flash 与完整版在分辨率和功能边界上存在差异。真要切换时，建议拿同一批输入跑对照，直接比耗时、可用率和返工次数。
