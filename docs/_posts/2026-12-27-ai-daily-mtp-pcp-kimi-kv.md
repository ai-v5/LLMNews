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
editorial_version: v2
---

今天值得盯住的是系统实测里的正确性和资源账。资料截至北京时间 12 月 27 日 05:35，合入时间均按北京时间列出；硬件性能与功能数字来自各项目贡献者的公开实验记录，本站没有重跑。

## 1. DeepSeek V4 Flash 草稿一度全部落空

前缀检查过了，推测解码也可能失速：在 4 张 A3 上运行 DeepSeek V4 Flash W4A8、TP2×PCP2、EP 和 3 个 MTP 草稿的作者，遇到连续三个统计窗口共 3,033 个验证 token 全部拒绝。vLLM-Ascend 于 12 月 26 日 15:16 合入修复，在注意力、FFN 的 hc_pre 前各恢复一次残差复制，hc_post 因而读取独立快照。

相同无池化测试的草稿接受率从 25.76% / 16.89% / 8.45% 回升到 71.43% / 45.07% / 20.77%；四个 prompt 都跑完，容器却在 teardown 停下，最终 pytest 状态未核实，精确根因仍在调查，复制可能抬高激活峰值。已有绝对接受率门槛也由 52% / 26% / 12% 提到 62% / 35% / 16%，相对比值仍为 0.65。此次修复针对未发布的 main 回归，没有新增 TPOT 数据。

来源：[DeepSeek V4 MTP](https://github.com/vllm-project/vllm-ascend/pull/28572)。

## 2. A5 让 PCP 与 MXFP8 KV 槽对齐

K/V 先跨 PCP rank gather，再量化、按相同槽位 scatter，让动态 K scale 和 K/V 对齐，V 保持静态 scale，Q 留在本地。vLLM-Ascend 于 12 月 26 日 19:46 合入 A5 GQA QuantFlashAttn 的 Prefill Context Parallel 支持（DCP 仍不支持），作者报告 33 个单测和 87/87 个真实 NPU KV/cache scale 对照通过。

另一项四卡 P/D 分离实验用 Qwen3-32B-W8A8-MXFP8、MooncakeConnectorV2 和 MXFP8 KV，16K 输入 / 1K 输出、并发 16，100 个请求；Prefill 由 TP2+PCP1 换为 TP1+PCP2，两个 Decode 实例仍为 TP1。

| 指标 | TP2+PCP1 | TP1+PCP2 |
| --- | ---: | ---: |
| 成功请求 | 100/100 | 100/100 |
| 平均 TTFT (ms) | 3460.81 | 2655.39 |
| 平均 TPOT (ms) | 21.53 | 21.66 |
| 输出吞吐 (tok/s) | 607.18 | 621.29 |

平均首字延迟降 23.27%，输出吞吐增 2.32%；两组卡数相等、拓扑各异，尾延迟、准确率和确切 A5 SKU 未公布，下一步宜测长输入及缓存压力，暂不推广到其他场景。

来源：[A5 MXFP8 PCP](https://github.com/vllm-project/vllm-ascend/pull/26251)。

## 3. Kimi-K3 Prefill 减少常驻权重，扩出缓存

把部分注意力投影权重分到 attention-DP 副本、计算前才用双缓冲重构本层权重，是 SGLang 12 月 26 日 11:51 合入的 Ascend KDA DWDP 路径；CANN VMM 预映射各 rank 内存，跨主机传输仍在，作者 profile 中重叠还拖慢了计算本身。

全模型两台 16 卡节点 TP32/EP32，ADP2 对 ADP2+DWDP2：加载权重后每 rank 占用 53.03 GiB→51.39 GiB，自动 KV 槽 65,536→129,536（+97.7%）。32K 仅生成一个 token，单请求 TTFT 15.055→15.822 s，并发 8 输入吞吐 3,450→3,467 tok/s；独立的 40 层 ADP4/DWDP4 配方每 rank 腾出 4.20 GiB，32K 并发 4 输入吞吐却少了 7.1%。两者均未公布确切 SKU 或 Decode 性能。扩容来自权重少占 HBM，KV 每 token 大小没变，应同时测固定池代价和自动扩池后的有效并发。

来源：[Kimi DWDP](https://github.com/sgl-project/sglang/pull/55067)。

## 4. Intel XPU 减少重复 KV 传输

Decode 已有前缀时只传缺少的 KV 页；SGLang 12 月 26 日 12:16 合入 XPU P/D 支持，NIXL 发送器从 CUDA 指针和流改用当前设备的指针、流、事件。计时也改到工作线程成功时（或最后 staging 排空），剔除 Prefill 下一次轮询等待；Mooncake 的指标还包含排队，不能直接横比。

两张 Arc Pro B60 跑 Qwen3-4B BF16、P/D 各 TP1，作者切换 Decode radix cache：NIXL 多轮每请求 KV 936→288 MB，传输 321→18 ms，平均 TTFT 却几乎不变（481→478 ms）；共享前缀 KV 630→103 MB、P99 TTFT 4,741→1,614 ms。低到达率的输出吞吐持平，无复用对照变化也小，因为端到端收益看通信是否卡在关键路径。作者报告 23/23 设备功能测试通过，有限 GSM8K 结果仍不足以推广普遍等价。

来源：[XPU KV transfer](https://github.com/sgl-project/sglang/pull/50829)。

## 5. Qwen3-Omni 用 token 预算管历史

原来的 8 条消息窗口里，两轮 8K token 交流可能避开压缩。vLLM-Omni 12 月 26 日 20:24 合入实验性 incremental history 新默认值：15,360 token 触发，最近对话、视觉分别保留目标 8,192 token、2,048 token；对话摘要目标 768 token，对话和视觉各 4,096 token 上限，视觉摘要每 3 份合并。全局默认仍为 full_history，须主动开启 incremental。

此次 552 项 CPU 测试据作者报告全部通过，无新 GPU 延迟或长会话语音质量实验。持续视频还应一同核算后台摘要消耗、历史问答准确率、原始媒体缓存，不能只数消息。

来源：[Qwen3-Omni incremental history](https://github.com/vllm-project/vllm-omni/pull/12892)。

## 6. 950DT 三卡把 Qwen3-Omni 的语音合成单放

Thinker 占两张卡、TP2，Talker 与 Code2Wav 共用第三卡，显存比例分别配置为 0.60 / 0.30（非实际分配量）。这是 vLLM-Omni 12 月 26 日 11:40 合入的 Qwen3-Omni-30B-A3B-Instruct BF16、3 张 96 GiB 950DT 部署文档。

开发容器中，作者以单请求非流式方式生成非静音 24 kHz mono PCM16 WAV，含 28,245 帧，送回服务得到对应文本。改动仅为文档，部署 YAML 未动；正式镜像、流式、并发、视觉、吞吐和音质均未覆盖。两阶段的资源规划仍须压测排队与实时性。

来源：[Qwen3-Omni A5 recipe](https://github.com/vllm-project/vllm-omni/pull/13018)。

## 7. 图片缓存按真实 storage 释放

批量图片 embedding 若共享底层 tensor，驱逐一个切片并不释放内存，调度器却按条目释放可用空间。vLLM 12 月 26 日 16:32 合入编码器缓存修复，只复制 storage 大于自身数据的 encoder output，独立 storage 保持原样。

DGX Spark（GB10）上的作者实验使用 Gemma-4-31B 尺寸，8 张图、每图 280 视觉 token、hidden 5376、BF16：驱逐 7/8 张后，旧路径仍占 24,084,480 bytes，新路径只占 3,010,560 bytes；旧路径最后一个条目退出也释放，并非永久泄漏。真实编码器缓存路径的尺寸实验尚无服务并发、吞吐和额外复制成本，缓存预算要核对底层持有量。

来源：[vLLM encoder cache](https://github.com/vllm-project/vllm/pull/77549)。
