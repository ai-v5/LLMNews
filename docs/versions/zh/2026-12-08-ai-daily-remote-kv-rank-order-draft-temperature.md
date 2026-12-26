---
title: "AI 日报｜远程 SSD 接住 KV，128 颗 NPU 换 rank 顺序就更快"
date: "2026-12-08T05:30:00+08:00"
summary: "CENT$ 实测远程 KV 的吞吐与尾延迟；Ascend 组网、Kimi INT4 和草稿温度都有可核对的更新。"
section: "daily"
label: "AI 动态"
tags: ["KV cache", "分布式训练", "推理", "MoE"]
demo: false
sources:
  - title: "CENT$ 远程 KV 论文 v1"
    url: "https://arxiv.org/html/2612.07902v1"
  - title: "Rank-Provenance Gap 论文 v1"
    url: "https://arxiv.org/html/2612.06664v1"
  - title: "SGLang：NVLink-C2C 页拷贝"
    url: "https://github.com/sgl-project/sglang/pull/55753"
  - title: "SGLang：gfx950 INT4 MoE"
    url: "https://github.com/sgl-project/sglang/pull/55953"
  - title: "vLLM：草稿模型温度"
    url: "https://github.com/vllm-project/vllm/pull/72219"
  - title: "vLLM Ascend：P/D 示例代理"
    url: "https://github.com/vllm-project/vllm-ascend/pull/24911"
layout: post
lang: zh-CN
version_of: /2026/12/08/ai-daily-remote-kv-rank-order-draft-temperature/
permalink: /2026/12/08/ai-daily-remote-kv-rank-order-draft-temperature/v1/
alternate: /en/2026/12/08/ai-daily-remote-kv-rank-order-draft-temperature/v1/
---

核验截至北京时间 **12 月 8 日 05:30**，覆盖之前约 24 小时。下文将论文列表日期与代码合入时间分开；合入不代表稳定版已可用。数字是作者报告或注明的复算，本站未复跑。

## 1. 远程 KV 放 SSD，吞吐还能保住多少？

**12 月 7 日 arXiv 新列出。** [CENT$](https://arxiv.org/html/2612.07902v1) 把四块 CXL 混合设备接在存储端：8 TB SSD 存 KV，128 GB 设备 DRAM 做中转。工作卡不走 CXL；存储端把窗口暂留在设备 DRAM，再经 GPUDirect RDMA 送到 GPU HBM，在本地发送完成后释放中转空间。

两台计算节点共 8 张 H200，用 Qwen3-Coder-30B-A3B 回放 Opus 4.5 和 Kimi-K2 的代码 Agent 轨迹。相对 1.5 TB 远程 DRAM，输入加输出总吞吐保住 **82.7% / 95.2%**，P99 首 token 时间却分别长 **20.61% / 16.90%**。按论文中每块控制器 5,000 美元的假设，远程池部件约 **3.10 万美元 vs 10.8 万美元**，省约七成。不是整机 TCO，也不是同容量报价；文中另一处「约十分之一」只与不计控制器的部件小计接近。另一个对比用的是模拟 CMX 的 CPU/SPDK 软件，不是实机 BlueField-4。

## 2. 同一批 128 颗 NPU，重排 rank 后训练步时少 12.3%

**12 月 7 日 arXiv 新列出。** [Rank-Provenance Gap](https://arxiv.org/html/2612.06664v1#S5) 报告 16 台主机、128 颗昇腾 910C 的 GRPO 对照：同样的节点与桶化权重刷新，历史按 IP 字符串排序的步时均值为 **178.65 秒**，均匀排列 **161.19 秒**，机箱内连续排列 **156.70 秒**。按同一工作量换算，最后一项的名义步频约高 14.0%。

两种排列同样发生四次环形相邻机箱切换，速度仍不同。那是主机顺序的指标，不是 HCCL 的实测链路。论文缺少用同一 override 路径复现原始顺序的对照，结论不要外推到任意 EP/TP 布局。更实用的做法：进程组初始化后导出实际 rank→设备→机箱映射，以及各集合通信的真实成员，重启后再核对一次。

## 3. SGLang 把 GB300 的 KV 回读并发拉起来，收益主要在短后缀

**12 月 8 日 00:33 合入 main。** [SGLang #55753](https://github.com/sgl-project/sglang/pull/55753) 给 NVLink-C2C 主机上的 NVFP4 HiCache 按页拷贝从 2 个 CTA 提到 8 个，非 C2C 的 CUDA 路径仍为 2 个。GB300 四张 GPU 同时从主机回读，报告每卡约 **78→173 GB/s**。但在 64K 已缓存前缀、8 并发、只新增 128 token 时，P50 TTFT 是 **188.5→170.5 ms**；新增 16K 时则几乎不变。设备缓存命中也基本不变。链路测得更快，不等于每个请求更快：还是要看回读在首 token 关键路径上占多少。

## 4. Kimi 的 W4A16 回归：读同一个字节两次，影响了编译器选布局

**12 月 7 日 18:48 合入 SGLang 的 AMD 分支。** [#55953](https://github.com/sgl-project/sglang/pull/55953) 将 gfx950 上的 INT4 MoE kernel 改为每个打包字节读一次，再拆两个半字节；同时给包含 Kimi-K2.5/K2.6 的实测形状增加调参。作者发现，Triton 3.8 和 3.9 在原写法下选不同的访存布局。四张 MI355X、32 并发、8K 输入/1K 输出的 K2.6 合成请求中，输出吞吐从 3.8 的 **430.5 tok/s** 掉到 3.9 的 **130.1**；3.9 加上这次整组改动恢复到 **505.6**。这不是原生 FP4，也不是只改解包的单因素收益。作者另做过 main 回测；不把 AMD 分支合入写成已有稳定版。

## 5. vLLM 允许调低草稿温度，验证侧也必须跟着改

**12 月 8 日 00:02 合入 main。** [vLLM #72219](https://github.com/vllm-project/vllm/pull/72219) 增加 `draft_temperature_scale`：目标模型采样温度不变，草稿的提议温度及拒绝采样所使用的提议概率要一致。零缩放选择贪心草稿，非零路径对过小温度做保护。原补丁在 SPEED-Bench 的八组配置里，按对话做平均的接受长度提升 **3.27–13.09%**。这是接受长度，不是时延；上线前还得量每步草稿成本、验证耗时和最终输出速度。

## 6. 昇腾 P/D 代理优化：模拟快十倍，真模型只多 2.62%

**12 月 7 日 19:47 合入 v0.34.0 发布分支。** [vLLM Ascend #24911](https://github.com/vllm-project/vllm-ascend/pull/24911) 少复制一次长 prompt，并让示例代理默认开四个工作进程。64K、并发 128 的模拟后端从 **9.37→95.86 请求/s**，但模拟只有 HTTP、回调、SSE，没有模型计算和 KV 传输。同一套 A3 layerwise P/D 后端跑 DeepSeek-V4-Flash-0731-W8A8，在固定热前缀和 32 并发、两轮测试下，输出吞吐从 **428.45→439.68 tok/s**，增 **2.62%**。复制优化和工作进程数同时改变，不能单独归因。默认端口和回调端口也有变化，部署时比纸面十倍更值得先查。

今天的独立图解：[MiniMax MSA2 为何会漏掉平移了几个 token 的记录]({{ '/2026/12/08/minimax-msa2-index-phase-blind-spots/' | relative_url }})。
