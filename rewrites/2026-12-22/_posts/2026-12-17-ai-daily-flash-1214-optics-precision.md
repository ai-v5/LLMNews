---
date: 2026-12-17T05:33:33+08:00
title: "AI 日报：Flash-1214 部署配方、AWS 光互联激光器采购与 MI355X 精度问题"
summary: "五条动态：Flash-1214 怎么部署，AWS 向 ST 买什么光源，低精度推理在什么配置下才算得对。"
last_modified_at: "2026-12-22"
section: "daily"
label: "AI 动态"
tags: ["推理","互联","量化"]
demo: false
sources:
  - title: "SGLang Flash-1214 A3/A5 配方"
    url: "https://github.com/sgl-project/sglang/pull/58774"
  - title: "Artificial Analysis 更新记录"
    url: "https://artificialanalysis.ai/changelog"
  - title: "Artificial Analysis 1017 结果"
    url: "https://artificialanalysis.ai/models/deepseek-v4-1-flash-1017"
  - title: "Artificial Analysis 1214 结果"
    url: "https://artificialanalysis.ai/models/deepseek-v4-1-flash"
  - title: "意法半导体 AWS 公告（原始发行稿）"
    url: "https://www.globenewswire.com/fr/news-release/2026/12/16/3422337/0/en/stmicroelectronics-further-expands-strategic-engagement-with-amazon-web-services-to-supply-lasers-at-scale-for-cloud-optical-interconnect-deployment-in-ai-data-centers.html"
  - title: "意法半导体 Lumiere 平台公告"
    url: "https://newsroom.st.com/media-center/press-item.html/stmicroelectronics-acquires-laser-capabilities-from-almae-and-unveils-st-lumiere-2026-c3430.html"
  - title: "SGLang MI355X 准确度对照"
    url: "https://github.com/sgl-project/sglang/pull/58733"
  - title: "SGLang Ergo 融合实测"
    url: "https://github.com/sgl-project/sglang/pull/58696"
  - title: "Megatron-Bridge MLA 导出"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/10580"
---

本期收录北京时间 2026 年 12 月 17 日 05:33 之前 24 小时的动态，更早的对照资料作为背景引用。

## 1. SGLang 补上 Flash-1214 的 A3/A5 配方，独立评测也出了分数

北京时间 12 月 16 日 21:12，SGLang 合入两套单机 Balanced 启动配方：A3 用预处理好的 ModelSlim W4A8 权重，TP16；A5 直接用官方 1214 检查点，TP8。贡献者在较早的 SGLang `933ebc8e5a1a` 和 CANN 9.2.0 B067 上跑了 GPQA Diamond，A3 答对 182/198，950DT 答对 181/198。

这次合并只动了文档和测试。上面的分数来自旧基线，新版 PR 基线上的 NPU 没有重跑，950PR 也没有单独测。A3 的性能样本提示缓存命中率为 70.3%，反映的是热缓存场景，冷请求的表现要另测。

**为什么值得看：** [此前的 1214 专题]({{ '/2026/12/14/deepseek-v4-1-flash-1214-capability/' | relative_url }}) 发出时还没有第三方分数。现在 Artificial Analysis 补上了，更新页标注 12 月 15 日，没有具体时刻。按其 v5.0.2 Max 设置，1017 → 1214 的变化如下：

- 综合指数：**32 → 41**
- Terminal-Bench 4.1：**32.3% → 53.0%**
- Terminal-Bench Science 0.1：**12.9% → 30.5%**
- HLE-Diamond：**25.3% → 33.1%**
- FrontierCode-AA 2.0：**28.2% → 28.4%**，基本持平

终端类任务涨幅最大，代码基准几乎没动。这些是独立测评的成绩，和上面 A3/A5 的部署测试是两回事，而且比的是分数，没有按相同时间或相同花费对齐。我的建议是拿自己的终端任务先试新版：和 1017 用同一套工具、同样的时限和账单预算，比验收通过率和尾部完成时间。

## 2. ST 与 AWS 扩大数据中心激光器合作

北京时间 12 月 16 日 14:15，意法半导体（ST）在公开发行的公告中宣布，与 AWS 签下第二项多年期、数十亿美元规模的商业合作，为云数据中心光互联供应磷化铟（InP）连续波激光器。同一天，ST 发布 Lumiere 光互联技术平台，并宣布取得 Almae 的激光技术能力。

**为什么值得看：** 光源设计和规模化制造已经进入超大规模云厂商的采购合同。公告的信息停留在合同层面：端口速率、单位成本、交付数量、部署在哪种训练网络拓扑里，都没有披露。所以每柜功耗、集群带宽和光学覆盖范围暂时还算不出来。

## 3. MI355X 上的 DeepSeek-V4 Pro：缩小 Prefill 分块后，两路精度门禁恢复

北京时间 12 月 16 日 18:10，SGLang 调整了两个 DeepSeek-V4 Pro FP8 2P1D、EP16 配方：Prefill 分块从 131,072 缩到 32,768，MoRI 派发容量同步调整。贡献者用同一个基线提交和同一个容器镜像做对照，GSM8K 8-shot 全部 1,319 题：

- 不开 MTP：**40.7% → 95.8%**
- 开 MTP：**16.6% → 95.5%**

两路都回到 91% 门槛以上。另一个独立的算子测试固定 16,384 个有效行，补齐到 131,072 行后，有 1,820 个有效行输出全零。

**为什么值得看：** 在某些长 Prefill 场景下，软件分块和中间张量的大小已经影响到答案本身，而不只是吞吐。这次合并的是配方层面的规避，底层根因还没查清。旧基线跑到精度关卡就停了，没有同镜像的性能数据，因此这项修改的性能代价目前无法量化；拿不同镜像的历史跑分去扣算也不可靠。

## 4. Ergo 专家后处理融合：算子快 8.40 倍，整机吞吐最多提升约 7%

北京时间 12 月 16 日 17:31，SGLang 在 gfx950（MI355X）上合入一条 Amazon Ergo 路径：把每个专家输出的 RMSNorm 和加权求和融合成一个算子，省掉中间值写回显存再读出来的一趟。

两层数据：

- 算子层：单卡重放合成专家张量，8,192 token 下中位耗时从 **562.16 µs 降到 66.95 µs**。
- 整机层：8 张 MI355X，随机任务，8,192 输入、1,024 输出，并发 32。输出吞吐不开 DSpark **+4.05%**，开 DSpark **+7.04%**；中位首 token 延迟分别 **−7.82%** 和 **−8.07%**。

**为什么值得看：** 这组对照把局部访存收益和端到端收益分开摆了出来：算子快了 8 倍多，落到整机只剩几个百分点。另外，测试用的是重复提示，DSpark 平均接受量约 9 token；真实 Agent 负载的接受量和吞吐增幅都要按自己的流量重新测。

## 5. Megatron-Bridge 补齐 MLA 量化 KV 的导出元数据

北京时间 12 月 16 日 18:42，Megatron-LM 合入一项 ModelOpt 导出改动：把 MLA 的 K/V 缓存缩放挂到对应的投影上，并按下游加载器的需要在两种命名之间选择。贡献者在两张 SM89 GPU 上跑通了 20 项导出一致性用例，覆盖 GLM-5、GLM-5.3-Flash 和 DeepSeek-V4 的小型模型配置；另外还有 Kimi K3 小模型在 TP1/TP2 下的缩放导出测试。

**为什么值得看：** 检查点写出来了，推理端未必读到了对应的缩放。建议上线前先看加载日志和实际生效的 scale，再用固定输入核对输出。vLLM fake-quant 的 MLA latent-cache 对应关系目前仍不支持。这批测试覆盖的是导出正确性，完整大模型部署的精度和速度还要另外验证。
