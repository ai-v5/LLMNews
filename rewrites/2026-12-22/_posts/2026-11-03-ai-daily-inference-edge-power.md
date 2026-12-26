---
title: "AI 日报｜11 月 3 日：vLLM 0.33.0 升级依赖，REGULUS 与 800V 直流供电进入部署"
date: 2026-11-03T08:00:00+08:00
summary: "过去 24 小时四条值得关注的工程动态：vLLM 0.33.0 收紧依赖并加入有损加速选项，Ceva 与 Mobilint 的端侧 SoC 出货，远景 800V 直流系统带载运行，Tripo 把 3D 生成做成可复用工作流。"
last_modified_at: "2026-12-22"
section: daily
label: "AI 日报"
tags: [推理, 端侧AI, 数据中心, 3D生成]
demo: false
sources:
  - title: "vLLM v0.33.0 发布记录"
    url: "https://github.com/vllm-project/vllm/releases/tag/v0.33.0rc3"
  - title: "Ceva 与 Mobilint REGULUS 公告"
    url: "https://www.prnewswire.com/news-releases/ceva-and-mobilint-advance-physical-ai-with-regulus-edge-ai-soc-302925294.html"
  - title: "远景 800V DC 系统部署公告"
    url: "https://www.prnewswire.com/news-releases/envision-achieves-worlds-first-commercial-deployment-of-integrated-800v-dc-sst-based-power-system-in-large-scale-ai-data-center-302926109.html"
  - title: "Tripo Agentic Canvas 发布公告"
    url: "https://www.prnewswire.com/news-releases/tripo-ai-unveils-agentic-canvas-to-make-ai-3d-more-accessible-and-scalable-302926715.html"
---

过去 24 小时，四条公开动态分别落在推理框架、端侧芯片、机房供电和 3D 生产管线上。共同的工程信号很清楚：重心正从“能不能跑出来”转向“能不能在确定的成本、质量和运行条件下持续交付”。统计窗口为北京时间 2026 年 11 月 2 日 07:30 至 11 月 3 日 07:30（UTC 11 月 1 日 23:30 至 11 月 2 日 23:30），四条均按原始发布记录收录，规格与部署进展引自发布方公告。

## 1. vLLM 0.33.0：升级依赖，也收紧了上线条件

vLLM 在 11 月 2 日 10:10:05 UTC（北京时间 18:10:05）发布了 v0.33.0（[项目发布记录](https://github.com/vllm-project/vllm/releases/tag/v0.33.0rc3)）。查看时 GitHub 标签仍停在 `v0.33.0rc3`，但发布记录里的 `prerelease` 已设为 `false`，上述时间取发布记录时间，与标签创建时间分开计算。

这一版把底座升到 PyTorch 2.14.0，并停发额外的 CUDA 12.9 wheel 与镜像；CUDA 13.0 在此前已是默认变体。同时，它引入了需手动启用的有损推测验证策略 FLy，并把 NIXL connector 的最低依赖抬高到 NIXL 1.5。

升级推理引擎时，吞吐只是其中一项指标。依赖版本、镜像标签和输出语义同样决定能否顺利上线。我会把 FLy 明确标为可选的有损策略，避免把它当成无损加速默认打开；准备切到 0.33.0 的团队，建议先核对 CUDA 13.0 镜像标签和 NIXL 1.5 的依赖要求。

## 2. Ceva 与 Mobilint：REGULUS 量产，MLD-R1 加速器开始出货

美国东部时间 11 月 2 日 00:00（05:00 UTC，北京时间 13:00），Ceva [宣布](https://www.prnewswire.com/news-releases/ceva-and-mobilint-advance-physical-ai-with-regulus-edge-ai-soc-302925294.html)，Mobilint 的 REGULUS 边缘 AI SoC 集成了其 SensPro AI DSP 与 NeuPro-Nano NPU。按 Ceva 公告，这是 NeuPro NPU 家族的首次生产部署，搭载 REGULUS 的 MLD-R1 USB 加速器也已出货。

厂商给出的规格是 10 TOPS、功耗低于 3W、最高支持 8GB 内存。这组数字划定的是低功耗端侧形态，单看峰值 TOPS 推不出大模型生成速度。工程选型时，建议重点看感知、信号处理和神经网络推理能否在目标设备上协同跑通，同时把精度、目标模型、算子覆盖和端到端功耗一起算清楚。

## 3. 远景：800V 直流供电系统在 AI 园区带载运行

美国东部时间 11 月 2 日 02:42（07:42 UTC，北京时间 15:42），远景[公告](https://www.prnewswire.com/news-releases/envision-achieves-worlds-first-commercial-deployment-of-integrated-800v-dc-sst-based-power-system-in-large-scale-ai-data-center-302926109.html)其集成固态变压器、储能与控制系统的 800V 直流供电方案，已在乌兰察布 Galaxy AI 数据中心园区为实际计算负载供电。远景在公告中将其称为“全球首个”商业部署。公告里的 3GW 是整个园区的规划总容量；实际已投运多少、当前有多少张加速器在跑，要看单独的数据。

高密度算力把供电转换和瞬时负载响应直接推上了主路径。这套方案开始带真实负载运行，本身是一个值得跟踪的节点。但它能不能带来成本优势，靠的是实测效率、可靠性、维护成本和长期运行数据，单看电压等级得不出答案。

## 4. Tripo：把单次 3D 生成改成可编辑工作流

美国东部时间 11 月 2 日 12:08（17:08 UTC，北京时间 11 月 3 日 01:08），Tripo [发布 Agentic Canvas](https://www.prnewswire.com/news-releases/tripo-ai-unveils-agentic-canvas-to-make-ai-3d-more-accessible-and-scalable-302926715.html)。据公告介绍，用户可以让 AI 搭建节点式 3D 工作流，检查并修改单个节点，把生成、纹理、重拓扑、绑定和导出串成一条链路，并保存、复制和批量复用。

这次更新的价值在于流程可编辑、可复用；生成质量是否跃迁仍有待证实。想评估它到底能不能减少返工，我会直接拿目标资产走一遍验收，盯紧拓扑、材质、绑定和导入结果。

## 今日观察

四条消息放在一起看，工程落地卡住的地方都很具体：推理引擎卡在依赖、镜像标签和有损语义开关；端侧芯片卡在多任务协同和真实算子功耗；机房供电卡在效率、可靠性与维护成本；3D 工具卡在下游资产验收。模型和硬件继续往前走，决定它们能否真正进生产的，还是这些硬条件。
