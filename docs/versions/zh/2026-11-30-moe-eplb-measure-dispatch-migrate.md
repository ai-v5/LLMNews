---
layout: post
title: "MoE 推理怎么做专家负载均衡：看哪一层、派给谁、何时搬权重"
date: 2026-11-30T04:40:00+08:00
last_modified_at: "2026-11-30"
summary: "把 EPLB 拆成逐层测量、已有副本分流和权重重排三个控制点。用 MI355X 和昇腾的公开实验说明：负载更平，为什么未必更快。"
section: weekly
label: "推理系统"
tags: [MoE, EPLB, SGLang, vLLM, 昇腾, ROCm]
demo: false
sources:
  - title: "vLLM #70343：按层判断同步 EPLB 是否值得更新"
    url: "https://github.com/vllm-project/vllm/pull/70343"
  - title: "vLLM #70258：ROCm AITER MegaMoE 接入动态 EPLB"
    url: "https://github.com/vllm-project/vllm/pull/70258"
  - title: "SGLang #50975：Ascend 线性规划分流"
    url: "https://github.com/sgl-project/sglang/pull/50975"
  - title: "SGLang #49701：Ascend 就地搬运物理专家权重"
    url: "https://github.com/sgl-project/sglang/pull/49701"
  - title: "SGLang #53290：检查间隔实测与在线试探（提案）"
    url: "https://github.com/sgl-project/sglang/pull/53290"
lang: zh-CN
version_of: /2026/11/30/moe-eplb-measure-dispatch-migrate/
permalink: /2026/11/30/moe-eplb-measure-dispatch-migrate/v1/
alternate: /en/2026/11/30/moe-eplb-measure-dispatch-migrate/v1/
---

**两张卡总共各处理 16 份专家路由，仍可能每层都在等慢卡。** 11 月 29 日合入的 vLLM 和 SGLang 更新把这个问题拆得很清楚：先量对瓶颈，再决定能不能用已有副本分流，最后才决定要不要搬整块专家权重。三件事处在不同时间尺度，成本也完全不同。

![三种操作各自的数据流：从逐层负载到瓶颈观测，从逻辑 ID 到已有副本，以及从历史计数到新权重布局]({{ '/assets/eplb-measure-dispatch-move.svg' | relative_url }})

[打开原图]({{ '/assets/eplb-measure-dispatch-move.svg' | relative_url }})。图中数字用于说明机制；不是跨平台性能对比。

## 一、量哪一层：为什么总路由数会骗你

设两层各有 16 次专家 assignment，第一层的两张卡做 12 和 4 次，第二层反过来。旧指标先把每卡跨层相加，得到 16 和 16，最大值／均值是 1.0。实际执行里，第一层先被卡 0 拖慢，第二层再被卡 1 拖慢。若每份 assignment 的代价相同且各层串行，这两层的临界路径与 12+12 成正比，不是 16。

[vLLM #70343](https://github.com/vllm-project/vllm/pull/70343) 改为 `Σ(每层最忙 rank 的 assignment) / Σ(每层 rank 均值)`，例子变成 (12+12)/(8+8)=1.5。等价地，它是按该层平均路由量加权的各层 max/mean，并不是简单平均。这个比值适合做候选布局筛选，仍不是延迟：不同层的 GEMM 形状、跨域流量、去重、共享专家、padding 和通算重叠都会改变一份 assignment 的代价。如果两个 rank 接到相同数量的 token，但其中一张要走跨机 All-to-All，也可能一样慢卡突出。

改动仅作用于 ROCm **同步**重排 gate；原 5% 改善门槛保留，异步路径不受这一门控影响。8×MI355X Qwen3-30B-A3B 的两轮交错测试复现了不同的搬／不搬选择：旧版本第一次之后全跳过，新版本后面又搬两次，两轮观察到的 balancedness 约 0.76→0.80。另有 DeepSeek 回放估算，不是实际吞吐对照。

## 二、派给谁：路由器选逻辑专家，运行时选物理副本

跟一个 token 走一遍：路由模块从激活 `X[T,D]` 选出 `[T,k]` 个逻辑 expert ID 与对应 combine 权重。设 token 选了 E7，当前映射里 E7 的同权重副本分别为 R0:S2 和 R1:S4。运行时可以把这个 activation 发往 R1:S4，完成专家计算再返回来源 rank，按原权重合并。它没有把 E7 改成 E8，也没有搬模型权重。

[SGLang #50975](https://github.com/sgl-project/sglang/pull/50975) 给昇腾的这一层增加 LP 分流：从本批 routed ID 统计逻辑专家计数，所有 EP rank 在单独通信组做 all-reduce，空 rank 也贡献零；求解器依据已有物理映射生成各可选副本的选择概率，再采样实际槽位并 dispatch。例如 E7 需求 12、E8 需求 4，假设 E8 只有 R0 副本，E7 在两边都有，不妨分成 E7 的 4 次给 R0、8 次给 R1，目标期望就是 8:8。概率采样在小 batch 并不保证恰好分到 4/8，这也是要记录实际 rank tail 的原因。没有副本或副本落在错误的拓扑域时，求解器无法凭空创造可选目标。

PR 的 DeepSeek-Coder-V2-Lite 4K 输入、TP8、16 个冗余专家测试，相比其 dynamic dispatch 方案，平均／最大 rank token 数比值 0.91→0.97，TTFT 201→196 ms。作者未在性能段落注明具体 NPU 型号或复测次数。它证明该路径跑通并有一个公开样本，不能当成任意模型的收益。每层统计、求解和 A2A 仍需各算各的，尤其在 decode 小 batch 下。

## 三、何时搬：新映射只有在目标权重就绪后才可用

慢控制环读过去一个窗口的路由计数，算候选 layout，判断收益是否够大；要搬时，先保全源权重、交换物理权重及其量化附属数据，在安全边界将映射与物理内容对齐，后续 token 才能使用新表。同一 kernel 指针可以保持不变，但不能提前把新 ID 映射到尚未就绪的槽位。启动时加载一张冻结布局又是另一条路径，适合稳定的流量，不会自动处理在线漂移。[此前的昇腾启动时布局报道]({{ '/2026/11/29/ai-daily-kv-lease-eplb-verify/' | relative_url }})。

在 [vLLM AITER MegaMoE #70258](https://github.com/vllm-project/vllm/pull/70258) 里，通信把权重复制到现有 expert-major 存储，这样 graph replay 的权重地址保持不变。在 [SGLang Ascend #49701](https://github.com/sgl-project/sglang/pull/49701) 里，一个专家被视作覆盖完整物理存储的字节段，连 NZ 的 padding 也一起搬，不再做整层 NZ→ND→NZ 的中间转换；仍须保留来源和接收所需的 scratch。这两个具体实现不意味着所有平台自动共用一套迁移路径。

AITER 的 DeepSeek-V4.1-Flash、8×MI355X DEP8、AgentX C512 实验包含上面的 gate 修订。对比 EPLB off，R=0 在该轮的报告口径下每 GPU 吞吐 +4.6%、`1/p90 ITL` +5.2%；R=8 分别 +2.0%、+6.4%。R 表示冗余物理槽数，R=0 仍能重排。每臂一次 1,200 秒，启用两臂均有十次检查、四次实搬，单次移动 0.3–1 秒；另一个从不搬权重的测试报告 KV 池容量因 EPLB 缓冲下降 8%。不要把这里的吞吐当作纯输出吞吐，也不能把 8% 与 AgentX 时延直接相减，更不能拿另一套静态布局且同时换 kernel 的提交来当严格 A/B。

## 四、查太勤也会慢：一组 950DT 定间隔实验

[SGLang #53290](https://github.com/sgl-project/sglang/pull/53290) 仍为提案。其 8×950DT 同机混部 DeepSeek-V4.1-Flash、C32、相同 384 个请求的三次固定间隔运行：每 64→128→64 次 target forward 检查，输出吞吐是 **569.6→661.7→547.1 tok/s**；检查次数 47→23→49，总检查时间 **75.0→35.8→77.9 秒**。粗除一下，每次约 1.60→1.56→1.59 秒，变化主要在检查**次数**。三臂平均接受长度都约 3.26。中间一臂相对第一臂增 16.2%；两个 64 档自身也不同。三次运行不是充分的交错多轮复测，也没有证明全部提速都由检查减少解释。

在线自动选择是另一个实验：提案会在后续流量里找可比 batch shape，并把检查和搬迁计入，再检查尾时延、必要时回退。独立混合请求试验只有 68/256 个可匹配样本，低于该次所需的 192，保持原间隔。在较稳定的小试验里才保留更长间隔。不要把 16.2% 写成自动模式或 P/D 分离收益。一轮 target forward 也不是一个 token：不同 batch、prefill chunk 和投机验证形状改变每轮工作量。

## 五、如何判断上线值不值

1. **先做等布局 A/B。** 固定权重、物理槽、arrival trace 与 KV 资源，比较现有 dispatch 和副本分流。记录每层 rank assignment、最慢 rank 的实际 expert kernel 和 A2A 时间，以及 LP 额外成本。
2. **再固定 dispatch 比重排。** 用相同请求轨迹分别跑冻结布局、固定周期检查、带门控检查。把只检查、实际搬迁、搬后首次运行分开计时；只累计在关键路径上不能重叠的时间。最简单的 break-even 是：在下一次流量漂移前，累计每步节省超过检查及迁移的额外暴露成本。示意：若一次搬迁暴露 300 ms，此后每步节省 0.5 ms，至少约 600 步才抵平，尚未计空检查、显存以及 tail 的代价。
3. **最后看用户拿到了什么。** 同时报 P50/P95/P99 TTFT、ITL、TPOT、完成率、SLO goodput、KV 有效槽位和 preemption；分别回放 Prefill、Decode、混合尖峰。做两组资源对照：固定 KV 槽数看调度本身，再固定总 HBM 预算看冗余专家挤走 KV 后是否还赚。若跑 MoE RL，还要保存逻辑专家 ID，不能把运行时物理槽位当成训练路由。

我的判断：先做**按层观测与固定布局**，再决定要不要为仅分配副本增加每层通信。只有能复现热点漂移且有足够回收期时，才值得打开在线搬迁。最大的工程风险，是把某一个负载比值做漂亮，同时把本来要留给长请求的 KV 容量让了出去。
