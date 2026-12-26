---
title: "AI 日报｜11 月 5 日：腾讯发布 Hy4，CUDA 与智能体工程工具同步更新"
date: 2026-11-05T05:39:00+08:00
summary: "五条动态：腾讯发布 Hy4，权重待公布；CUDA 13.5 将 Vera Rubin 支持推进到 GA；Dify 与 NeMo 补强追踪和评测；Dharma-AI 测试了 2B 文档字段抽取模型。"
last_modified_at: "2026-12-22"
section: daily
label: "AI 日报"
tags: [模型发布, CUDA, 智能体, 文档处理]
demo: false
sources:
  - title: "腾讯自发 PRNewswire 新闻稿"
    url: "https://en.prnasia.com/releases/apac/tencent-launches-hy4-joining-the-ranks-of-the-world-s-leading-open-source-ai-models-554689.shtml"
  - title: "NVIDIA CUDA 13.5 技术博客"
    url: "https://developer.nvidia.com/blog/nvidia-cuda-13-5-brings-nvidia-vera-rubin-ga-support/"
  - title: "Dify 官方 Release"
    url: "https://github.com/langgenius/dify/releases/tag/1.19.0"
  - title: "NVIDIA NeMo 实践教程"
    url: "https://developer.nvidia.com/blog/use-nvidia-nemo-to-turn-agent-failures-into-tests-and-harness-fixes/"
  - title: "Dharma-AI 作者团队文章"
    url: "https://huggingface.co/blog/Dharma-AI/dharma-field-extractor"
---

检索窗口覆盖北京时间 11 月 5 日 05:39:00（UTC 11 月 4 日 21:39:00）前 24 小时，即 UTC 11 月 3 日 21:39:00 至 11 月 4 日 21:39:00。各条时间均取来源标注的发布时间。

今天的主线是工程落地：怎么部署、怎么追踪、怎么验证改动是否有效。腾讯上线了 Hy4 产品服务，权重待放；CUDA 13.5 把 Vera Rubin 支持推到了 GA；Dify 和 NeMo 分别补了嵌套追踪和失败转测试的流程。

## 1. 腾讯发布 Hy4：视觉与电脑操作已进产品，权重待公布

腾讯发布了 Hy4，补上视觉理解和电脑操作能力，可通过命令行和图形界面执行任务，发布当日已在 TokenHub、WorkBuddy、CodeBuddy 等产品上线。公告称模型权重和系统卡会在未来几天放出，当日落地的是模型与产品服务，开放权重还在后面。

智能体模型的评估重心正从单次问答转向长任务工具调用、跨应用执行和结果可用性。能直接调产品入口属于部署进展，独立能力测试还得单独做。公告引用的金融、办公评测来自厂商或合作方；开源范围等权重、许可证和系统卡发布后再核验。

发布时间：11 月 4 日 11:13 UTC／北京时间 19:13。[腾讯原始新闻稿](https://en.prnasia.com/releases/apac/tencent-launches-hy4-joining-the-ranks-of-the-world-s-leading-open-source-ai-models-554689.shtml)。

## 2. CUDA 13.5：Vera Rubin 进入 GA，聚焦调度与跨卡编程

CUDA 13.5 技术说明已发布，Vera Rubin 支持从早期开发者访问进入 GA。主要更新包括 MPS 资源共享改进、CUDA Tile 内的多 GPU 通信，以及 Tile 调用 SIMT 库设备函数的公开预览。Windows on Arm 支持也扩展到了 DGX Station for Windows。

做训练和推理平台，峰值算力只是纸面指标。资源隔离是否干净、空闲算力能不能用起来、通信和计算能不能协同，才决定硬件最终能交付多少稳定服务。

几处落地细节值得提前看清：GA 标记的是软件支持状态，硬件交付进度和各负载的实际收益要分情况看；Tile–SIMT 互操作处于公开预览阶段，开放范围限于库函数，需要对应库在具体版本中启用后才能用，任意 SIMT 代码混用尚未开放。Windows 下的 Rubin 走 WDDM/MCDM 模式，不再沿用旧有 TCC 模式，有迁移计划的团队建议先排查兼容性。

发布时间：11 月 4 日 18:46:07 UTC／北京时间 11 月 5 日 02:46:07。[NVIDIA 技术博客](https://developer.nvidia.com/blog/nvidia-cuda-13-5-brings-nvidia-vera-rubin-ga-support/)。

## 3. Dify 1.19.0：补齐嵌套工作流追踪与工具依赖打包

Dify 推出了正式非预览版 1.19.0。外部追踪可展开被调用 Workflow Tool 的内部步骤，保留嵌套层级和 LLM 上下文；应用包支持携带绑定版本的工作流工具及其传递依赖；Skill 管理也加上了 API 和命令行入口。

智能体应用要走出演示阶段，靠的就是可观测性和可迁移性。一旦出现工具套工具的调用链，能看到完整执行路径，成本、延迟和报错的源头才查得出来。

升级前建议把它当成一次迁移来做。新版追踪只覆盖升级后的新执行，历史数据不会回填；组件版本、追踪队列和应用包格式都涉及兼容，官方最低要求是 Docker Compose 2.35.0，先做迁移检查再升更稳。

发布时间：11 月 4 日 07:36:16 UTC／北京时间 15:36:16，依据 GitHub Release 的 `published_at`。[官方 Release](https://github.com/langgenius/dify/releases/tag/1.19.0)。

## 4. NVIDIA NeMo 教程：先把失败转成测试，再改运行逻辑

NVIDIA 发布了一篇实践教程，用 NeMo Compass 和 Eval Author 把失败轨迹分析、评测生成、运行逻辑修复和保留集测试串成闭环。示例针对一类典型越界错误——“只要求起草却直接发送”。教程先围绕失败用例建评测，再修改指令，最后在未参与修改的任务上复测。

这套流程的价值，是把“感觉提示词顺了”变成可复测的工程变更。测智能体时，我会把约束遵循和工具调用行为跟任务完成率绑在一起看。

这是工程方法和实操示例的分享。教程搭的是虚构办公场景，保留集有 2 个任务、各重复 3 次，属于小样本演示；放到线上，建议补真实业务样本、隐藏测试和持续回归。

发布时间：11 月 4 日 16:00 UTC／北京时间 11 月 5 日 00:00。[NVIDIA 原文](https://developer.nvidia.com/blog/use-nvidia-nemo-to-turn-agent-failures-into-tests-and-harness-fixes/)。

## 5. Dharma-AI 2B 字段抽取模型：高频窄任务值得算小模型账

Dharma-AI 介绍了一款 20 亿参数的文档字段抽取模型，做法是在专用 OCR 底座上挂 LoRA，按指定结构输出 JSON。在 546 份文档、1,638 个测试案例上，作者报出综合得分 0.834，高于其对照的通用模型配置。这个分数是字段级 F1、匹配值 Levenshtein 相似度与有效 JSON 输出比例三项的乘积，同时约束字段查准查全、匹配值相似度和 JSON 合法率。

做企业文档处理，核心指标是字段正确率、结构有效性和单任务成本，比参数量本身更有参考价值。边界清晰的高频任务，我会把专用小模型放进选型里一起测。

读这组数字要看清测试条件：这是作者团队的自测结果。文中“成本低 6—147 倍”算的是单卡 GPU 时间成本对 API 标价，自建服务的完整运维成本要另加；对照里的通用模型开了低推理预算，Claude 用的是自适应 effort，换到其他推理预算档位，排序可能变化。新抽取权重和许可证尚未核验，开源发布状态待确认。

发布时间：11 月 4 日 17:50:10.868 UTC／北京时间 11 月 5 日 01:50:10.868。[作者团队原文](https://huggingface.co/blog/Dharma-AI/dharma-field-extractor)。

## 今日观察

模型能力之外，行业明显把更多精力放在可交付、可观测和可验证上。看这类发布公告，建议把三组概念拆开：服务上线和权重开放要分开记，开发者预览和生产级普及是两回事，厂商评测和合作计划还要等独立验证才能算业务收益。
