---
title: "AI 日报｜MTP 接受率回归、A5 MXFP8 PCP 与 Kimi Prefill 缓存扩容"
date: 2026-12-27T05:35:00+08:00
summary: "推测解码的正确性与性能，A5 PCP、Kimi 权重分片，Intel XPU 增量 KV、Qwen3-Omni 视频与语音以及多模态缓存内存。"
section: daily
label: "AI 动态"
tags: [推理, 昇腾, KV 缓存, MTP, 多模态]
demo: false
sources:
  - title: "DeepSeek V4 MTP"
    url: "https://github.com/vllm-project/vllm-ascend/pull/28572"
  - title: "A5 MXFP8 PCP"
    url: "https://github.com/vllm-project/vllm-ascend/pull/26251"
  - title: "Kimi DWDP"
    url: "https://github.com/sgl-project/sglang/pull/55067"
  - title: "XPU KV transfer"
    url: "https://github.com/sgl-project/sglang/pull/50829"
  - title: "Qwen3-Omni incremental history"
    url: "https://github.com/vllm-project/vllm-omni/pull/12892"
  - title: "Qwen3-Omni A5 recipe"
    url: "https://github.com/vllm-project/vllm-omni/pull/13018"
  - title: "vLLM encoder cache"
    url: "https://github.com/vllm-project/vllm/pull/77549"
layout: post
lang: zh-CN
version_of: /2026/12/27/ai-daily-mtp-pcp-kimi-kv/
permalink: /2026/12/27/ai-daily-mtp-pcp-kimi-kv/v1/
alternate: /en/2026/12/27/ai-daily-mtp-pcp-kimi-kv/v1/
---

资料截至北京时间 12 月 27 日 05:35，以下合入时间均为北京时间。性能和功能测试来自各项目贡献者的公开记录，本站没有重跑硬件实验。

## 1. DeepSeek V4 Flash 推测解码接受率异常

vLLM-Ascend 于 12 月 26 日 15:16 合入修复。作者用 4 张 A3，DeepSeek V4 Flash W4A8、TP2×PCP2、EP、3 个 MTP 草稿，发现输出前缀检查正常，连续三个统计窗口却出现 3,033 个验证 token 无一接受。修复恢复注意力和 FFN 的 hc_pre 前各一次残差复制，让 hc_post 读取独立快照。

在相同无池化测试中，三个草稿位置的接受率由 25.76% / 16.89% / 8.45% 恢复至 71.43% / 45.07% / 20.77%。作者完成四个 prompt，但 teardown 时容器停止，最终 pytest 状态未核实；精确根因仍在调查，复制也可能增加峰值激活内存。现有绝对接受率门槛从 52% / 26% / 12% 提至 62% / 35% / 16%，相对比值门槛仍为 0.65，没有新增 TPOT 数据。这是尚未发布的 main 回归，输出能对上不代表推测解码真的加速。

来源：[DeepSeek V4 MTP](https://github.com/vllm-project/vllm-ascend/pull/28572)。

## 2. A5 上 MXFP8 KV 缓存支持 PCP

12 月 26 日 19:46，vLLM-Ascend 为 A5 的 GQA QuantFlashAttn 合入 Prefill Context Parallel 支持，DCP 仍不支持。K/V 先跨 PCP rank gather，再量化和按一致槽位 scatter，动态 K scale 与 K/V 槽位对齐；V 使用静态 scale，Q 留在本地。作者报告 33 个单测、87/87 个实际 NPU KV/cache scale 对照通过。

另一个四卡 P/D 分离实验采用 Qwen3-32B-W8A8-MXFP8、MooncakeConnectorV2、MXFP8 KV、16K 输入 / 1K 输出、并发 16，100 个请求。Prefill 从 TP2+PCP1 改为 TP1+PCP2，两个 Decode 实例始终 TP1。

| 指标 | TP2+PCP1 | TP1+PCP2 |
| --- | ---: | ---: |
| 成功请求 | 100/100 | 100/100 |
| 平均 TTFT (ms) | 3460.81 | 2655.39 |
| 平均 TPOT (ms) | 21.53 | 21.66 |
| 输出吞吐 (tok/s) | 607.18 | 621.29 |

平均首字延迟降低 23.27%，输出吞吐增加 2.32%。卡数一致但并行拓扑不同，未给尾延迟、准确率或确切 A5 SKU；适合继续测长输入和缓存压力，而非直接推广到所有场景。

来源：[A5 MXFP8 PCP](https://github.com/vllm-project/vllm-ascend/pull/26251)。

## 3. Kimi-K3 Prefill 用权重分片换 KV 容量

SGLang 12 月 26 日 11:51 合入 Ascend KDA DWDP：将部分注意力投影权重分散至 attention-DP 副本，CANN VMM 预映射各 rank 的内存，在计算前用双缓冲重构本层权重。跨主机仍需传输，作者 profile 显示重叠时计算本身也变慢。

全模型在两个 16 卡节点、TP32/EP32 下，ADP2 与 ADP2+DWDP2 比较：每 rank 权重加载后 HBM 占用由 53.03 GiB 降至 51.39 GiB，自动配置 KV 槽从 65,536 增至 129,536（+97.7%）。32K 仅生成一个 token，单请求 TTFT 15.055→15.822 s，并发 8 输入吞吐 3,450→3,467 tok/s。另一个 40 层 ADP4/DWDP4 实验每 rank 释放 4.20 GiB，但 32K 并发 4 输入吞吐下降 7.1%。这些是不同配方，KV 增容源于权重少占 HBM，而非 KV 单 token 变小；未公布确切 SKU 或 Decode 性能。工程上要同时测固定池的代价和自动扩池后的有效并发。

来源：[Kimi DWDP](https://github.com/sgl-project/sglang/pull/55067)。

## 4. Intel XPU：只发 Decode 尚未缓存的 KV 页

12 月 26 日 12:16，SGLang 合入 XPU P/D 增量 KV 传输。此前 NIXL 发送器使用 CUDA 指针和流，改动让其用当前设备的指针、流及事件。另一个修正将 NIXL 的计时终点移至工作线程报告成功（或最后 staging 排空），不再混入 Prefill 下一次轮询等待；Mooncake 的指标仍含排队，两者不宜直接比较。

作者使用两张 Arc Pro B60，Qwen3-4B BF16、P/D 各 TP1，比较开关 Decode radix cache。NIXL 多轮任务每请求 KV 936→288 MB、传输 321→18 ms，平均 TTFT 481→478 ms，几乎不动；共享前缀任务 KV 630→103 MB、P99 TTFT 4,741→1,614 ms。低到达率下输出吞吐不变，无复用的对照也变化很小。这里节约的是重复传输，端到端收益取决于通信是否在关键路径；作者报告 23/23 设备功能测试通过，有限 GSM8K 数据不能保证普遍等价。

来源：[XPU KV transfer](https://github.com/sgl-project/sglang/pull/50829)。

## 5. Qwen3-Omni 的长视频历史改按 token 压缩

vLLM-Omni 12 月 26 日 20:24 合入新的实验性 incremental history 默认值：15,360 token 触发，最近对话保留目标 8,192 token、视觉目标 2,048 token，对话摘要目标 768 token，对话和视觉各自上限 4,096 token，视觉摘要每 3 份合并。原来的 8 条消息窗口可能容纳两轮 8K token 交流而不触发压缩。全局默认仍是 full_history，只有主动启用 incremental 才用新配方。

作者报告本次 552 项 CPU 测试通过，没有新的 GPU 延迟或长会话语音质量实验。值得关注的是，持续视频需要给历史设定 token 预算而非仅按消息数；实际部署还应把后台摘要消耗、历史问答准确率和原始媒体缓存一起计入。

来源：[Qwen3-Omni incremental history](https://github.com/vllm-project/vllm-omni/pull/12892)。

## 6. 三张 950DT 的 Qwen3-Omni 语音服务配方

12 月 26 日 11:40 合入了 vLLM-Omni 的部署文档，采用 Qwen3-Omni-30B-A3B-Instruct BF16、3 张 96 GiB 950DT。Thinker 用 TP2 放两卡，Talker 和 Code2Wav 同占第三卡，配置显存比例 0.60 / 0.30，比例并非实测分配。

作者在开发容器里单请求非流式测试，生成非静音 24 kHz mono PCM16 WAV，含 28,245 帧，并把这段声音送回服务得到对应文本。改动仅为文档，模型部署 YAML 不变；这次测试没有覆盖正式镜像、流式、并发、视觉、吞吐或音质。分开部署理解和语音合成阶段的资源需求，还需压测阶段间排队和实时性。

来源：[Qwen3-Omni A5 recipe](https://github.com/vllm-project/vllm-omni/pull/13018)。

## 7. 多模态缓存驱逐完成，底层存储却没释放

vLLM 12 月 26 日 16:32 合入编码器缓存修复。批量图片 embedding 的多个条目可能只是同一个底层 tensor 的切片，驱逐其中一个不会释放底层内存；调度器却按条目算可用空间。新路径只复制底层 storage 大于自身数据的 encoder output，已有独立 storage 的输出不复制。

作者在 DGX Spark（GB10）用 Gemma-4-31B 的尺寸，8 张图片、每张 280 视觉 token、hidden 5376、BF16 复现。旧实现驱逐 7/8 张后仍保留 24,084,480 bytes，新实现只保留 3,010,560 bytes。最后一个条目退出时旧实现也释放，因而不是永久泄漏；这是实际编码器缓存路径的尺寸实验，未测服务可接纳并发、吞吐和额外复制成本。缓存预算应以底层真实持有量核对，不能只数逻辑槽。

来源：[vLLM encoder cache](https://github.com/vllm-project/vllm/pull/77549)。
