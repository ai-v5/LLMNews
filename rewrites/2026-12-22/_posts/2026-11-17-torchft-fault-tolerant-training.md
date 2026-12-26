---
title: "TorchFT 解读：坏一张卡，为什么要退一整组？"
date: 2026-11-17T19:18:24+08:00
summary: "TorchFT 把全局停训改成外层 DP 副本的摘除和在线回补。放到 MoE 上，关键要算清三件事：完整副本有多大、幸存副本能不能持续提交，以及跨域梯度和回补流量会不会抢同一个瓶颈。"
last_modified_at: "2026-12-22"
section: explainer
label: "训练系统"
tags: [TorchFT, 容错训练, HSDP, MoE, 超节点]
demo: false
sources:
  - title: "TorchFT 源码快照，2026-11-10"
    url: "https://github.com/meta-pytorch/torchft/tree/3a55d0241c38cd73798af3e0604ffe07ab77190f"
  - title: "PyTorch × Crusoe：300 张 L40S 的合成故障压力测试，2025-06-20"
    url: "https://pytorch.org/blog/fault-tolerant-llama-training-with-2000-synthetic-failures-every-15-seconds-and-no-checkpoints-on-crusoe-l40s/"
  - title: "Reve 2.0 训练基础设施报告：Ray auto-shrink 与 TorchFT"
    url: "https://app.reve.com/training-infra"
---

TorchFT 的核心做法很直接：一张卡挂了，只重启它所在的完整模型副本，其余副本照常往前跑。副本内部维持静态的 TP、PP、EP、CP 或 FSDP 分片拓扑；外层数据并行组可以缩容，等替补组从活着的同伴那里同步到最新版本，再放回来。放到大 MoE 训练上，该先问的是故障落在哪个通信域、会拖垮多大的一个完整副本，其次才是能扛住几张坏卡。

下文基于 2026 年 11 月 10 日的公开源码 `3a55d02` 梳理机制，并把代码行为、公开实验和工程估算分开讲。规模和成本只看公开实验与定量估算；README 里的支持列表仅作接口覆盖参考。

## 1. 两层并行，两种故障边界

| 边界 | 正常运行 | 某个 rank 掉线后 |
|---|---|---|
| 副本内：一个完整分片模型 | FSDP all-gather / reduce-scatter、TP collective、PP 点对点、MoE token dispatch/combine 按静态拓扑执行 | 若该 rank 不可替换且组内 collective 失败，通常整组摘除重启；TorchFT 不会把缺失的专家、PP stage 或参数 shard 自动重编排到其他卡 |
| 副本间：同坐标 rank 的外层 DP | HSDP 中，同一 shard 位置跨副本归约梯度 | 外层成员可变。新 quorum 满足约束时，幸存副本继续训练；新组用在线状态修复后再加入 |
| 控制面：Lighthouse 与每副本 Manager | 收心跳，协调副本成员、quorum 版本和恢复；Manager 在组内收齐各 rank 的决定 | Lighthouse 是单点，没有高可用共识集群；故障域规划必须把控制面、bootstrap store 和调度器一起覆盖 |

举个具体例子。四个各 128 卡的完整模型副本，坏掉一组后，还能继续跑的是 384 卡，直接丢掉 128 卡，做不到只剔 1 张留 511 卡。一旦 EP 或 PP 跨过这四个所谓「副本」的边界，它们就合并成更大的故障域。动手切最小完整副本之前，先把参数、专家、pipeline stage 和数据流的依赖图画出来；物理机柜边界未必等于副本边界。

## 2. 一步怎么提交，旧副本怎么回来

每一步的容错流程分三段：

1. 确定成员与版本。各副本的 Manager 先对齐本组 rank，再向 Lighthouse 参与 quorum；Lighthouse 结合心跳、上一轮成员和加入等待窗口给出新成员。非快速路径比较的是当前心跳健康的副本数（而非初始分配卡数的多数），同时满足最低副本数。Manager 收到 quorum ID、最大已提交步 `max_step` 和恢复信息；成员变化时重建外层进程组。异步 quorum 可以和前向重叠，但反向通信和提交仍有依赖，重配与数据恢复耗时省不掉。
2. 归约并过提交门。TorchFT 托管的集体通信把异常登记给 Manager；梯度只在有效参与者之间归约，并按有效参与数取平均。异步恢复中的成员可以留在通信组里，但不贡献本轮有效梯度。反向之后、optimizer 更新之前，各 rank 调用 `should_commit()`；本组任一 rank 报错或有效副本数不够，就跳过这次更新。决定只在副本内部达成，各副本可以对同一次尝试步给出不同结果，跨副本之间没有全局两阶段提交。
3. 在线修复。落后组或新组从协调器指定的最新版本同伴拉取状态。分片布局一致时，直接按相同的组内 rank 坐标传输，不用先在单卡上聚齐全模型。状态走 HTTP 或进程组 transport；用户状态在安全点应用，异步模式下落后组要等追平版本并满足后续成员条件，才会重新贡献有效梯度。整作业掉电、有效状态全丢和线上版本回滚，仍由持久化 checkpoint 兜底。

对应源码入口：[Lighthouse 成员选择](https://github.com/meta-pytorch/torchft/blob/3a55d0241c38cd73798af3e0604ffe07ab77190f/src/lighthouse.rs#L141)、[Manager 恢复](https://github.com/meta-pytorch/torchft/blob/3a55d0241c38cd73798af3e0604ffe07ab77190f/torchft/manager.py#L643)、[提交门](https://github.com/meta-pytorch/torchft/blob/3a55d0241c38cd73798af3e0604ffe07ab77190f/torchft/manager.py#L849)、[进程组 checkpoint transport](https://github.com/meta-pytorch/torchft/blob/3a55d0241c38cd73798af3e0604ffe07ab77190f/torchft/checkpointing/pg_transport.py#L170)。

工程落地时，有两条一致性边界最容易漏看：

- 版本号本身不做状态校验。协议默认同一有效步上的模型状态一致。官方部署说明要求新旧成员有重叠，也明确警告多个独立 Lighthouse 可能脑裂；它的强一致假设只覆盖无任意网络分区的场景，也查不出静默权重损坏。故障注入时，建议除了查 step counter，直接校验参数和 optimizer shard 的哈希。
- 副本数一变，训练语义跟着变。有效全局 batch 会随参与副本数浮动，副本梯度等权平均和按有效 token 加权也有差别。你要先写清 token 归一化、梯度累积、LR scheduler、数据游标和随机状态分别怎么推进：哪些全局共享、哪些按副本重建、哪些写入持久 checkpoint。TorchFT 自带的 [DistributedSampler](https://github.com/meta-pytorch/torchft/blob/3a55d0241c38cd73798af3e0604ffe07ab77190f/torchft/data.py#L23) 明确允许掉组时丢弃部分样本，语义是尽力而为，做不到 exactly-once。另外，提交门放行之后、optimizer 或调度器还没跑完就 crash 的窗口，也要补测。

具体假设和部署要求见[官方故障假设与部署建议](https://meta-pytorch.org/torchft/assumptions_and_recommendations.html)。

## 3. 健康时有多贵？坏了以后怎么量？

PyTorch × Crusoe 的公开压测跑在 300 张 L40S 上（30 个 10 卡副本），模型是 Llama 3 1B，组内走 NCCL，跨组走 TCP Gloo。部分故障靠取消整组 Slurm 作业注入，覆盖的是整组突退场景，真实 fabric 故障需要另行验证。

| 合成故障频率 | 尝试步 / 提交步 | 提交率 | 平均参与副本 | 原报告定义的训练效率 |
|---|---:|---:|---:|---:|
| 约每 60 秒 | 6,249 / 5,145 | 82.3% | 29.6 / 30 | 81.2% |
| 平均约每 15 秒 | 888 / 268 | 30.2% | 18.9 / 30 | 13.4% |

这组数字很直白。每 60 秒掉一组还能保住 81.2% 的效率；加密到平均每 15 秒一次，提交率跌到 30.2%，训练效率只剩 13.4%——作业确实没停，但大部分算力都在空转。最后一列按原报告自己的效率定义算出，反映的是这套 1B / L40S / Gloo 实验的损耗；生产 MoE 的表现和 MFU 得在目标集群重测。

实验选 Gloo 是为了快速失败和重建。固定版本文档同时列出了原生重配路径（要求 PyTorch 2.14+ 和受支持后端，文档列举 Gloo 与 nccl2），前提是 bootstrap store 存活、外层 PG 独立、collective 受托管。上线前得在目标版本和后端上测稳态开销与可用性，把组内 NCCL 故障、超时级联、重配首个 collective 卡死这几类情况补齐。见[源码版本的进程组说明](https://github.com/meta-pytorch/torchft/blob/3a55d0241c38cd73798af3e0604ffe07ab77190f/docs/source/process_group.rst)。

另一个公开参考是 Reve 2.0 团队的技术报告：Ray 负责集群 auto-shrink，TorchFT 维护幸存副本的成员和提交。它展示了编排层怎么接；至于全部 Reve 训练作业的启用比例，以及迁到千卡 MoE 时的开销系数，报告里没有披露。

评估时，建议拉齐模型、精度、数据和质量目标，把「定期持久 checkpoint + 整作业重启」当对照，同时跑一条无故障基线，盯紧四组指标：

| 指标 | 怎么量 |
|---|---|
| 稳态税 | 无故障时比较有效 tokens/s、step P50/P99 和 MFU；单列 quorum、梯度归约、提交门、诊断同步的暴露时间。对比时保持后端一致，免得把 Gloo 和 NCCL 的差异混进容错开销 |
| 保进度能力 | 报 `已提交的有效 token / 墙钟秒` 和 `已提交的有效 token / 分配卡时`，分母把预留替补和仍被占用的失组资源都算进去；再补尝试/提交比、每步有效副本数、达同等质量的卡时 |
| 两只恢复时钟 | `故障 → 幸存组第一次有效提交` 与 `故障 → 修复组重新贡献有效梯度` 分开报 P50/P95/P99；后者拆成检测、隔离、调度、重配、状态传输和应用六段。只有有效进度恢复才算恢复 |
| 恢复干扰 | 测 donor/receiver 的 HBM、NIC 与交换机割集带宽；对比回补前后健康组 step P99、EP all-to-all 和外层 DP 的暴露时间。把长尾停顿和成功恢复放在同一份统计里 |

三层能力分开看更清楚：[NCCL shrink/grow](https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2326/user-guide/docs/usage/communicators.html) 只管 communicator 成员变化，optimizer 状态版本和数据语义归上层负责；TorchFT 把底层通信接到训练提交与在线修复，配合持久 checkpoint 一起用；[LocalSGD / DiLoCo](https://meta-pytorch.org/torchft/local_sgd.html) 改的是跨副本同步对象和频率。把同步间隔从 1 拉到 H 步，正常期跨域流量会降，但掉组时最多会丢掉整个同步区间的本地计算，收敛曲线也要重新对照；TorchFT 官方仍把 DiLoCo 标为实验性。

划不划算，可以算一条盈亏线：把损失全折算成「满配集群的等效损失秒」。R 个等大副本少一个 τ 秒，假设健康组吞吐线性且零干扰，损失就是 `τ/R`；再加检测/中止期间的全局停顿、未提交计算和回补争用（重叠窗口去重）。定期 checkpoint 的全局恢复代价约等于重启耗时加平均重算量；只有故障均匀落入 checkpoint 间隔时，平均重算才是间隔的一半。在线容错省下来的损失得盖过健康期一直交的稳态税，这套账比单报「恢复用了几秒」有用得多。

## 4. 给大 MoE 超节点算两笔账

第一笔是稳态梯度。高频的 EP/CP/FSDP 通信尽量留在完整副本内，外层 DP 跨隔离的故障域。MoE 每 token 激活参数少，但只要一个全局 batch 更新了全部专家、且分片梯度走稠密归约，跨副本流量就按参与归约的总 gradient payload 计算。用均匀 ring all-reduce 模型估：R 个同构副本、每副本合计 G 字节梯度，每个副本发送和接收各约 `2 × (R−1)/R × G`。这是纯通信量模型，估算耗时要把单向发送量对准单向有效带宽，别混用交换机或 TOR 端口的双向标称带宽。分层归约、压缩和 EP 组真实映射也会改变割集流量。

第二笔是修复流量。看一个假想算例：4T 总参数，128 卡完整分片，仅计 2 B 权重和 4 B optimizer 状态需要传输（实际还要加上 master weights、冗余副本和其他状态）。回补一组的总 payload 是 24 TB，均摊到每个发送–接收 rank 对约 187.5 GB。端到端瓶颈如果能给该组留出 2 TB/s 单向有效带宽，纯传输的理论下限是 12 秒；健康训练只能让出 0.5 TB/s 时，拉长到 48 秒；两个回补共享同一条 2 TB/s 割集，聚合带宽下限就是 24 秒。再叠上最慢 shard、状态打包、链路拥塞、GPU copy 和应用状态，实际耗时会更高。把「版本正确的状态量」和「真正挤得出来的备用带宽」分开核算。

这两笔账决定了我优先验证三件事：

1. 完整副本多大才划算。副本规模可以小于超节点，但每放大一档，单次故障牵连的健康卡就多一档。独立故障近似会漏掉机柜供电、交换机和同版本驱动带来的相关故障；副本放置和 quorum 必须拿联合失效场景去压。
2. 先打通外层恢复，再追求组内单卡替换。在目标 CUDA/NCCL 或昇腾/HCCL 栈上，注入 rank 退出、collective 超时、慢卡、交换路径中断和 Lighthouse/定位服务不可用，逐项验证 communicator abort、重建、P2P 恢复、状态一致性和回退。公开源码走的是 CUDA 路径，昇腾/HCCL 的等价能力得在目标栈单独验证。
3. 把回补限速纳入调度器。至少对比三档：无回补、受限单组回补、并发回补。健康组长尾太高时，分散给少量 donor 传输或错峰回补。上线门禁卡在状态一致性和达标 GPU·h 上，换卡耗时仅作辅助指标。

说到底，TorchFT 靠换一个更合适的重启单位保住已完成的工作。作业只要能拆出多个独立、完整的分片副本，跨域梯度可控，回补又不会把健康组拖进长尾，它就值得当在线容错基线。如果模型只能依赖单个巨型分片域运行，优先级最高的仍是域内替换、冗余和 checkpoint 恢复。另一条研究方向 [ElasWave](https://arxiv.org/html/2510.00606v1#S7) 尝试用 DP/PP 重映射回收失组后的健康卡——TorchFT 解决「先保进度」，ElasWave 解决「再把剩余卡用起来」。比较这两种机制，得在同一后端上做对照实验。
