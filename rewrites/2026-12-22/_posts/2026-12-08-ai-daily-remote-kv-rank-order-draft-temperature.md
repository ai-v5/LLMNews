---
title: "AI 日报｜远程 SSD 接住 KV，128 颗 NPU 重排 rank 步时少 12.3%"
date: "2026-12-08T05:30:00+08:00"
summary: "CENT$ 量化了远程 KV 用 SSD 的吞吐与尾延迟代价；另外覆盖昇腾 rank 排布、SGLang KV 回读、Kimi INT4 回归、vLLM 草稿温度和 P/D 代理改动。"
last_modified_at: "2026-12-22"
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
---

本期梳理北京时间 12 月 8 日 05:30 前约 24 小时的动态。论文按 arXiv 挂网日期、代码按合入时间和目标分支分开标注，数据取自对应论文、PR 及文中注明的复算。

## 1. 远程 KV 放 SSD，吞吐保住 82.7%–95.2%，部件省约 71%

12 月 7 日挂网 arXiv。用 SSD 顶替远程 DRAM 存 KV，账面能省约七成（约 71%）远程池部件成本，代价是长尾首 token 变慢。[CENT$](https://arxiv.org/html/2612.07902v1) 把四块 CXL 混合设备全放在存储端（8 TB SSD 存 KV，128 GB 设备 DRAM 做中转），计算卡无需接入 CXL 互联。数据路径很直接：存储端先把窗口数据暂存进设备 DRAM，经 GPUDirect RDMA 送到 GPU HBM，本地发送完成后释放中转空间。

实验在两台计算节点共 8 张 H200 上跑 Qwen3-Coder-30B-A3B，回放 Opus 4.5 和 Kimi-K2 的代码 Agent 轨迹。对比 1.5 TB 远程 DRAM 方案，总吞吐（输入加输出）分别保住 82.7% 和 95.2%，P99 TTFT 分别拉长 20.61% 和 16.90%。异步或批处理代码 Agent 很适合做这笔折中；卡死 P99 交互延迟的业务，则要盯紧多出来的 17%–21%。

成本账要算细：按每块控制器 5,000 美元计，远程池部件约 3.10 万美元对 10.8 万美元。这笔账只算上述配置下的远程池部件，整机 TCO 和同容量报价要另算；论文另提的「约十分之一」，对应剔除控制器后的部件小计。文中的 CMX 对照跑的是 CPU/SPDK 模拟软件，拿它推 BlueField-4 实机表现时别直接套这个数。

## 2. 同一批 128 颗 NPU，重排 rank 后训练步时少 12.3%

12 月 7 日挂网 arXiv。节点没换，只改 rank 排布，GRPO 训练就能快出一截。[Rank-Provenance Gap](https://arxiv.org/html/2612.06664v1#S5) 在 16 台主机、128 颗昇腾 910C 上固定节点与桶化权重刷新做了对照：历史按 IP 字符串排序的步时均值为 178.65 秒，均匀排列降到 161.19 秒，机箱内连续排列压到 156.70 秒。按同一工作量换算，最后一种方案步时少 12.3%，名义步频约高 14.0%。

其中两种排列在环形相邻机箱切换上都是四次，步时依然拉开了差距。那个切换次数只刻画主机排列，HCCL 的实测链路状态得单独看。实验缺少走同一条 override 路径复现原始顺序的对照，结论适用在论文这套布局上；换到其他 EP/TP 布局前建议先测基线。

工程上我会落一个便宜的检查：进程组初始化后，导出真实的 rank→设备→机箱映射和各集合通信组成员，重启后再核对一次。

## 3. SGLang 拉高 GB300 的 KV 回读并发，短后缀收益最直接

12 月 8 日 00:33 合入 main。[SGLang #55753](https://github.com/sgl-project/sglang/pull/55753) 把 NVLink-C2C 主机上 NVFP4 HiCache 的按页拷贝从 2 个 CTA 提到 8 个，非 C2C 的 CUDA 路径保持 2 个。四张 GB300 同时从主机回读时，单卡带宽从约 78 GB/s 抬到了 173 GB/s。

落到请求延迟，收益集中在大前缀配短输入的场景：64K 已缓存前缀、8 并发、新增 128 token 时，P50 TTFT 从 188.5 ms 降到 170.5 ms（少 18 ms）；新增 16K token 时几乎不变，设备缓存命中也基本持平。拷贝带宽翻了一倍多，端到端能兑现多少，全看主机回读在首 token 关键路径上占多大比例。

## 4. Kimi W4A16 回归：打包字节读两次，带偏了 Triton 布局选择

12 月 7 日 18:48 合入 SGLang 的 AMD 分支。升到 Triton 3.9 后的大幅掉速，出在 kernel 对打包字节的读取写法上。[SGLang #55953](https://github.com/sgl-project/sglang/pull/55953) 将 gfx950 上的 INT4 MoE kernel 改为每个打包字节只读一次再拆两个半字节，同时给覆盖 Kimi-K2.5/K2.6 的实测形状增加调参。按作者排查，原写法下 Triton 3.8 和 3.9 会选中不同的访存布局。

在四张 MI355X、32 并发、8K 输入 / 1K 输出的 K2.6 合成请求里，W4A16 INT4 路径的输出吞吐从 Triton 3.8 的 430.5 tok/s 跌到 3.9 的 130.1 tok/s；3.9 打上整组改动（单次读字节解包加形状调参）后，恢复到 505.6 tok/s，比 3.8 还高出一截。作者另做过 main 回测；本次改动目前落在 AMD 分支，跟进稳定版的团队留意后续合入与发版进度。

## 5. vLLM 新增草稿温度缩放，验证侧同步对齐提议分布

12 月 8 日 00:02 合入 main。[vLLM #72219](https://github.com/vllm-project/vllm/pull/72219) 增加 `draft_temperature_scale`：目标模型采样温度保持不变，草稿的提议温度和拒绝采样所用的提议概率则同步调整、保持一致。系数设零时切到贪心草稿，非零路径对过小的正温度做下限保护。

按原补丁在 SPEED-Bench 八组配置上的报告，按对话平均的接受长度提升了 3.27–13.09%。这组数字衡量的是接受长度；上线前建议把每步草稿成本、验证耗时和最终输出速度拆开实测，确认接受率提升能换成真实的端到端加速。

## 6. 昇腾 P/D 代理优化：模拟快约十倍，真模型涨 2.62%

12 月 7 日 19:47 合入 v0.34.0 发布分支。[vLLM Ascend #24911](https://github.com/vllm-project/vllm-ascend/pull/24911) 做了两处改动：减少一次长 prompt 深拷贝，并把示例代理的默认工作进程数提到 4 个。

在 64K 长度、128 并发下，模拟后端从 9.37 请求/s 拉到 95.86 请求/s，快了约十倍；但模拟压测只覆盖 HTTP、回调和 SSE 转发。换回同一套 A3 layerwise P/D 后端跑 DeepSeek-V4-Flash-0731-W8A8（固定热前缀、32 并发、两轮均值），输出吞吐从 428.45 tok/s 提到 439.68 tok/s，实涨 2.62%。这是省拷贝和四进程并发两处改动叠加后的综合收益。部署时我会优先核对变动后的默认端口和回调端口，这比盯着十倍的模拟数据实在得多。

当日独立图解：[MiniMax MSA2 为何会漏掉平移了几个 token 的记录]({{ '/2026/12/08/minimax-msa2-index-phase-blind-spots/' | relative_url }})。
