---
title: "SenseNova-Loop 的部署账：9B 权重背后的两遍计算与独立 KV"
date: 2026-11-19T05:35:00+08:00
summary: "官方 AWQ/GGUF 已放出。拆开共享权重、重复执行、长上下文缓存与后端支持，讲清 4-bit 权重只管参数存储，公开容量数据也只覆盖到 256K（上限标称 512K）。"
last_modified_at: "2026-12-22"
section: explainer
label: "模型部署与缓存"
tags: [SenseNova, 循环模型, KV缓存, 量化, 推理性能]
demo: false
sources:
  - title: "SenseNova-Loop 正式模型卡"
    url: "https://huggingface.co/sensenova/SenseNova-Loop-9B"
  - title: "官方 AWQ 模型卡与提交历史"
    url: "https://huggingface.co/sensenova/SenseNova-Loop-9B-AWQ/commits/main"
  - title: "官方 GGUF 模型卡"
    url: "https://huggingface.co/sensenova/SenseNova-Loop-9B-GGUF"
  - title: "vLLM 原生支持 PR"
    url: "https://github.com/vllm-project/vllm/pull/64832"
---

Loop 把参数存储和执行深度拆开了：磁盘和显存里只放一份共享权重，但前向计算、访存和 KV 缓存并不会缩成普通 9B 模型的体量。量化权重解决的是“塞进显存”，速度和长上下文并发得另算。

11 月 17 日正式模型发布后，官方在 11 月 18 日放出了 AWQ 和 GGUF 权重。Hugging Face 提交记录显示，AWQ 权重及 MTP 草稿于 08:53 UTC 上传，GGUF 于 09:28 UTC 上传；20:52 UTC，AWQ 模型卡又把部署路径明确指向 LightLLM 的专用分支。下文基于公开模型卡、提交记录和后端 PR 拆账。[AWQ 历史](https://huggingface.co/sensenova/SenseNova-Loop-9B-AWQ/commits/main)、[GGUF 历史](https://huggingface.co/sensenova/SenseNova-Loop-9B-GGUF/commits/main)。

## 一、先分清三种“大小”

正式版有约 9B 独立参数、32 个物理 decoder 层。中间 [4, 28) 共 24 层各跑两遍，一次前向实际执行 56 次层计算。厂商另外给出约 14.6B 的推理等效参数量——这个数字衡量等效计算规模，既非 14.6B 份独立权重，也不直接对应同硬件下的延迟倍比。每四层里有三层线性注意力、一层全注意力，循环区还带双流 mHC。[正式模型卡](https://huggingface.co/sensenova/SenseNova-Loop-9B)。

| 计量维度 | Loop 改了什么 | 工程上的真实含义 |
| --- | --- | --- |
| 独立权重字节 | 两次执行指向同一份参数，省去重复存储 | 省的是静态显存，每 token 仍可能多次读权重 |
| 实际算子执行次数与 FLOPs | 共享层每次前向完整重算 | 9B 参数量压不掉多出来的 24 次层计算延迟 |
| 每次访问的注意力/循环状态 | 同一层的两次访问吃到不同的隐藏状态 | 权重能共用，两遍的 KV 和循环状态必须分开存 |
| 整条请求的成本 | 叠加 prefill、输出长度、草稿验证与工具等待 | 单个 decode token 更快，整条任务未必更省 |

估端到端耗时别直接套 `56/32`。这个比例只算了 decoder 层执行次数，embedding、视觉编码器、输出头、算子融合和调度开销都不会同比例缩放。

## 二、共享 W，为什么不能共享 KV？

拿单层线性投影看一眼就明白：第一遍的键是 `K₁ = h₁Wₖ`，第二遍是 `K₂ = h₂Wₖ`。共用的只是 `Wₖ`。经过前一轮计算后，`h₂` 已经变了，把第一遍的 K/V 历史直接拿去给第二遍用，算出来的结果就是错的。

后端实现印证了这一点。[vLLM #64832](https://github.com/vllm-project/vllm/pull/64832) 为每次 loop visit 保留独立的 attention/recurrent state，等权重处理完再绑定共享参数。这个 PR 还暴露了一个容易被忽略的启动坑：加载阶段的权重峰值会高于稳态权重占用。只拿模型文件大小去卡显存启动线，很可能在加载时直接 OOM。

按公开层模式推算，56 次访问里有 14 次全注意力、42 次线性注意力。如果图省事按 32 个物理层只配 8 份全注意力缓存，就把实际需要的 14 份算成了 8 份，少估了 `(14−8)/14 ≈ 42.9%`——单这一项就足够把长上下文并发打穿。mHC 的双流倒不用再乘二：残差流数、KV head 数和逻辑缓存槽本来就是三件事。

### 可复算的全注意力缓存估算

[Preview 公开配置](https://huggingface.co/sensenova/SenseNova-Loop-9B-Preview/blob/main/config.json)给出 4 个 KV heads、head dimension 256。正式模型卡同样写的是 4 个 KV heads；正式版 BF16 配置文件目前设了门禁，下面的 head dimension 暂沿用 Preview 的 256。前提是正式版和目标后端保留这两项维度，并按 14 次访问各自独立分配缓存。单条 262,144-token 序列的全注意力 KV 净载荷为：

```text
M_KV = 14 × 2(K、V) × 4(KV heads) × 256(head dim)
       × 262144(tokens) × 每元素字节数
```

| 缓存元素精度 | 全注意力 KV 净载荷 |
| --- | ---: |
| BF16 | 14 GiB |
| 8-bit | 7 GiB |
| 4-bit | 3.5 GiB |

这组数字只覆盖全注意力 KV 净载荷。真正排卡时，还要往上加 scale、分页碎片、权重、42 次线性注意力访问的 recurrent/conv state、视觉和 MTP 开销，以及运行时 buffer，才算得清一张卡能扛几路并发。

## 三、KV 从 8-bit 压到 4-bit，总显存不会减半

官方低内存表给的是固定 W4 时的预计最低 GPU 内存，用来估算起步门槛：[官方容量说明](https://huggingface.co/sensenova/SenseNova-Loop-9B#low-memory-deployment)。表格本身按理论预算列示，没有绑定具体硬件、后端和并发曲线。

| 上下文 | W4 + KV8（官方估算） | W4 + KV4（官方估算） | 按表复算的总量下降 |
| --- | ---: | ---: | ---: |
| 64K | 约 10 GiB | 约 9 GiB | 约 10% |
| 128K | 约 12 GiB | 约 10 GiB | 约 16.7% |
| 256K | 约 15 GiB | 约 12 GiB | 约 20% |

就算理想状态下 KV 净载荷砍半，总显存里还有一堆固定项纹丝不动，所以 256K 下总量也只降了约 20%，64K 下只省了约 10%。另有一个单位细节：表里写的约 4.9 **GB** 权重是十进制单位，和 GiB 相加前记得先换算。

这张表的公开估算点只到 256K；模型标称的 512K 是上下文上限，官方目前还没放出 512K 的部署数据。做在线服务时，也没法照着最低内存预算直接开高并发：batch 一拉大，权重能被多路请求摊薄，每条序列的状态和缓存却会线性涨上去。

## 四、当前能跑的路径和证据缺口

| 路径 | 公开已有 | 仍待验证 |
| --- | --- | --- |
| 官方 AWQ | 4-bit 权重（含已量化的 embedding/output head）及可选 MTP 草稿；模型卡最新指向 LightLLM `sensenovaloop_awq` 分支和单卡文本服务示例 | 相对 BF16 的独立质量消融；该示例下的多模态、KV4 和 256K 表现 |
| 官方 GGUF | 多种量化格式；快速开始指定 OpenSenseNova 的 llama.cpp fork，示例上下文为 4096 | 上游版本开箱兼容；256K 或 512K 的部署数据 |
| vLLM PR #64832 | Preview 未量化文本路径、独立 visit 状态、共享权重处理和若干正确性检查 | 正式 AWQ、KV4 与多模态进入稳定版 |

来源：[AWQ 卡片](https://huggingface.co/sensenova/SenseNova-Loop-9B-AWQ)（读取版本 `64bd16e`）、[GGUF 卡片](https://huggingface.co/sensenova/SenseNova-Loop-9B-GGUF)（读取版本 `11c1210`）、[vLLM PR](https://github.com/vllm-project/vllm/pull/64832)（目前仍为 open）。

还有两个归因坑要避开。第一，AWQ 页面明说了，展示的基准分数和 BF16 示例沿用自基础模型卡，量化后的精度变化得自己补测。第二，正式版相对 Preview 的能力提升，来自模型其他改动；两者默认都跑两遍 loop，多出来的好处跟“加一遍循环”没关系。

## 五、我会怎么测它的真实性价比

要摸清它的性价比，建议按下面五步搭基准。先锁死 checkpoint、后端 commit、硬件、输入输出长度和采样配置，再每次只动一个变量：

1. **拆容量。** 分别打点加载峰值、prefill 峰值、decode 稳态占用。跑 4K、64K、128K、256K 四档，用多点斜率反推每 token 的真实缓存字节数，别把预留池大小当成有效数据量。
2. **拆低精度。** 先固定 W4 比 KV8 和 KV4，再固定 KV 精度比 BF16 和 W4，免得把权重、缓存和换后端的收益混在一起。长上下文检索、工具调用和图文质量测试同步跑。
3. **拆延迟和吞吐。** 固定并发测 p50/p95 TTFT 和 TPOT；再卡住同一条延迟红线，探出最大并发和合格输出 tokens/s。单序列峰值和满卡吞吐分开报，别揉成一个加速倍数。
4. **拆重复计算。** 记录 GEMM、注意力、mHC、量化转换和 kernel launch 的耗时占比，加上真实 HBM 读写量。共享权重省下的是容量；两遍访问之间隔着整个循环块，权重未必能一直留在片上缓存里。
5. **单独开关 MTP。** 除吞吐外，记下接受率、每步接受 token 数、草稿和验证开销。交付吞吐只认最终接受的 token。

如果是带工具调用的 agent 场景，建议在同任务集、同成功判据下补两项指标：**成功任务数/GPU 小时**和每个成功任务的端到端耗时。省显存能换来更高的合格并发，才是实打实的收益；要是代价变成尾延迟拉长、重试变多，光盯着 tokens/s 很容易误判。

## 结论

SenseNova-Loop 押注的是用更少的独立参数跑出更深的计算。11 月 18 日放出的量化权重和后端指引让部署路线落了地，接下来就差同条件的基准、吞吐和长上下文测试。评估它时把四本账分开记：**独立权重容量、实际执行工作量、每访问缓存状态、成功任务成本**。四项拆清楚，才能判断“装得下”到底能不能变成跑得快、答得准、扛得住并发。
