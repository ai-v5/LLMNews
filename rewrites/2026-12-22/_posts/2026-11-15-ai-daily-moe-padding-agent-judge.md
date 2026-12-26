---
title: "每日 AI 新闻｜MoE 跳过填充行，浏览器智能体默认复核结果"
date: 2026-11-15T05:30:00+08:00
summary: "vLLM 砍掉 MoE 无效路由计算并补齐 DeepGEMM 预热，Browser Use 上线结果复核，跨 rank 预填充提案权衡了首 token 延迟与解码吞吐。"
last_modified_at: "2026-12-22"
section: daily
label: "每日AI新闻"
tags: [vLLM, MoE, DeepGEMM, 智能体, 推理系统]
demo: false
sources:
  - title: "vLLM #66799：grouped top-k 跳过 padding"
    url: "https://github.com/vllm-project/vllm/pull/66799"
  - title: "vLLM #64827：DeepGEMM 预热"
    url: "https://github.com/vllm-project/vllm/pull/64827"
  - title: "Browser Use 1.0.5 发布说明"
    url: "https://github.com/browser-use/browser-use/releases/tag/1.0.5"
  - title: "Browser Use #6403：评判器实验"
    url: "https://github.com/browser-use/browser-use/pull/6403"
  - title: "vLLM #67689：跨 rank 对齐 prefill 放行"
    url: "https://github.com/vllm-project/vllm/pull/67689"
  - title: "vLLM #67688：原始回放对照"
    url: "https://github.com/vllm-project/vllm/issues/67688"
---

北京时间 2026-11-15 05:30 前的 24 小时里，挑出 4 条值得关注的动态：两条 vLLM 改动已合入源码，Browser Use 发了新版本，还有一个仍在审查的跨 rank 调度提案。

## 1. vLLM 让 MoE 路由跳过填充行

11 月 14 日 10:18，vLLM 合并 [#66799](https://github.com/vllm-project/vllm/pull/66799)，开始处理 DP 对齐和 CUDA Graph 补出来的填充行。在适用的 grouped top-k 路由里，这些补齐行现在默认标为无效专家，模块化 MoE 内核直接跳过。

拉高吞吐有时比打磨矩阵乘更简单：少做无效工作就行。在作者的配对 ShareGPT 实验里，GLM-5.3 NVFP4 的 DP8+EP 配置吞吐提高了约 5%–21%，MiMo-V2.6-Flash 的 DP4 配置在部分并发点提高了约 5%–7%。

这组数据跑在特定的 CUDA 内核与部署配置上，实际收益很看模型和并发档位。DeepSeek-V3.2 在最高并发点的总收益落在波动区间内，其中一段解码还变慢了；DeepSeek-V4/V4.1 自有路由和 ROCm AITER 走的是各自路径，维持原状。如果你的线上是高并发档位，建议升级后先拿自家流量压一遍。

## 2. DeepSeek-V4/V4.1 补齐 DeepGEMM 预热，砍掉无用变体

11 月 14 日 10:01，vLLM 合并 [#64827](https://github.com/vllm-project/vllm/pull/64827)，把 DeepGEMM 版输出投影 einsum 和 mHC prenorm 等原先遗漏的编译路径补进预热，同时删掉了实际模型配置不可能用到的编译变体。

在 DP+EP 服务里，只要某个 rank 在真实请求上触发 JIT，其他 rank 也可能跟着卡住。把必要编译前移到上线前，保的是扩容接流量时的尾延迟；砍掉无用变体，则避免了把耗时全堆到启动期。

作者在 GB200 上跑了两次对照：V4.1 的 prenorm 编译变体从 37 种减到 6 种，可接流量时间从 381/390 秒降到 310/320 秒，缩短了 70–71 秒。这组数测的是只清空 DeepGEMM 缓存的启动流程，保留了其余环境缓存；speculative decoding 仍有部分预热路径留在这轮测试之外。

## 3. Browser Use 1.0.5 默认增加结果复核

11 月 14 日 16:24，Browser Use 发布 [1.0.5](https://github.com/browser-use/browser-use/releases/tag/1.0.5)。每次运行结束后，评判模型会默认结合执行轨迹、末尾截图和页面状态做复核，给出任务是否完成、失败原因以及站点操作注意事项。评判标准可以改，功能也可以关。

只返回一串执行轨迹很难排障，让智能体把“为什么没办成”说清楚要实用得多。据 [PR #6403 的评判改动和样本说明](https://github.com/browser-use/browser-use/pull/6403)，开发者拿 13 次会话各评了三遍：在 5 个有障碍的会话里，注意事项记录从 6/15 升到 15/15，39 次评审里的成功判定停在 27/39。改善的是诊断覆盖面，成功判定数本身没动。

开着它有两笔现实开销：每次运行多一次模型调用，送去评判的截图也未经脱敏。我会把它当排障辅助留着；涉及安全把关或独立验收的环节，还得放在这套复核之外。

## 4. vLLM 提议让 MoE 的 DP rank 同步放行预填充

11 月 15 日 03:41，[vLLM #67689](https://github.com/vllm-project/vllm/pull/67689) 公开，目前尚未合并。在启用预填充间隔限制的 MoE 部署里，只要某个 DP rank 因过载提前放行预填充，提案就让其他 rank 下一步也跟着放行，把已经拉长的同步步利用起来，避免空等。

这套策略盯着的是系统级瓶颈，比单看某个 rank 的排队时间贴近现实，但代价压在了轻载 rank 头上。在作者[用修改版 v0.32.0 做的回放](https://github.com/vllm-project/vllm/issues/67688)中，4 张 B300 跑长上下文突发负载时，预填充吞吐提高 22%，冷请求中位 TTFT 从 9.8 秒压到 6.0 秒，少等 3.8 秒；切到持续偏斜负载后，轻载 rank 的单流中位解码速率约减半，合计生成吞吐约降 15%。

这组数据出自修改版 v0.32.0 回放，对应的是移植到当前 main 之前的实现。按目前暴露出的取舍，建议只在突发长上下文场景里按需开启，默认常开会在持续偏斜时拖慢解码。
