---
title: "AI 日报｜研究推理有了总控台，FP4 索引缓存、GRPO 与 GB300 算子迎来更新"
date: 2026-12-24T05:30:00+08:00
summary: "OpenAI 公布研究推理停止机制；GLM-5.2 在 A5 上测试 256K FP4 索引；Qwen4 GRPO 跑了 200 步；Mistral 5 在 GB300 上融合通信和归一化；Mooncake、Megatron 和推测解码均有新合入。"
section: daily
label: "AI 动态"
tags: [大模型, 推理, 强化学习, 开源, 芯片, 系统]
demo: false
sources:
  - title: "OpenAI Control Room"
    url: "https://openai.com/index/control-room/"
  - title: "SGLang #60545"
    url: "https://github.com/sgl-project/sglang/pull/60545"
  - title: "verl #9338"
    url: "https://github.com/verl-project/verl/pull/9338"
  - title: "verl #8645"
    url: "https://github.com/verl-project/verl/pull/8645"
  - title: "vLLM #76066"
    url: "https://github.com/vllm-project/vllm/pull/76066"
  - title: "Mooncake #6610"
    url: "https://github.com/kvcache-ai/Mooncake/pull/6610"
  - title: "Mooncake #6364"
    url: "https://github.com/kvcache-ai/Mooncake/pull/6364"
  - title: "Megatron-LM #10329"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/10329"
  - title: "vLLM #74608"
    url: "https://github.com/vllm-project/vllm/pull/74608"
editorial_version: v2
last_modified_at: '2026-12-26'
---

研究任务的推理权限正在成为新的控制单元，缓存、规约与推测验证也在重算各自的性能账。统计覆盖北京时间 12 月 23 日 05:30 至 12 月 24 日 05:30，开源动态以 GitHub 实际合入时间计（PR 初次打开不计入）；性能采用提交者公开数据，本站没有另行跑硬件对照。

## 1. OpenAI Control Room 把停机指令落到研究任务

当安全或监管需要停止模型输出时，可以从一个总控台收回推理权限。12 月 23 日 OpenAI 公开 [Control Room](https://openai.com/index/control-room/)，介绍研究基础设施的统一任务管理，报告从决定停止任务到阻止进一步模型输出最长 35 秒；前沿研究已经部署故障时拒绝继续推理的机制，其余研究负载正在完成推广。

训练、评估、数据生成都有可能调用一个或多个共享模型，所以控制单元宜设在研究任务的推理权限上，粒度可以跨机器、进程。35 秒只是阻止输出环节的公开值，风险何时发生、如何检测判断和处置的全过程未包含在内，亦未给出外部 API 服务等级。

## 2. SGLang 为 GLM-5.2 单开 FP4 索引，主 KV 没降到 FP4

Ascend DSA 的稀疏注意力索引器可以单独选量化精度了，[SGLang #60545](https://github.com/sgl-project/sglang/pull/60545) 于 12 月 24 日 02:43 合入。128 维 Index Key 在 MXFP8 下每 token、每索引层用 128 字节数据、4 字节缩放因子，共 132 字节；MXFP4 为 64+4=68 字节，省 48.5%。主 KV 仍走 FP8，未随索引降到 FP4，FP4 索引目前和分层缓存互斥。

测试为 GLM-5.2-w4a8c8、A5 TP8，提交者发了单请求 262,144 输入 token、1 输出 token：

| 配置 | TTFT | 输入吞吐 |
|---|---:|---:|
| 未量化 KV 和索引 | 116.34 s | 2,252 tok/s |
| KV MXFP8 / 索引 MXFP8 | 102.55 s | 2,556 tok/s |
| KV MXFP8 / 索引 MXFP4 | 99.53 s | 2,633 tok/s |

FP4 档比未量化基线 TTFT 低 14.4%，但这个对照同时改变了主 KV 精度和内核路径，若想只看 FP4 的效果，与 FP8 索引档比才更合适，约再低 2.9%。全部 1,319 道 GSM8K 准确率分别为 94.4%、94.2%、94.5%，输出吞吐 416.6、395.6、401.0 tok/s。短提示吞吐实际走低。数学题成绩之于 256K 长文本能力的无损性还需额外验证。

## 3. verl 冻结 Qwen4 PLE 表，另添共享 rollout KV

Qwen4-35B-A3B 不必把 BF16 PLE 表也放进训练：[verl #9338](https://github.com/verl-project/verl/pull/9338) 于 12 月 23 日 21:46 合入，表冻结在 Host 内存，其余参数参与训练，Actor 重放 rollout 时记录的专家路由。作者用单机 8 张 950DT 验证，提示/响应上限 1,024/2,048 token：

| 方式 | 记录步数 | 平均绝对 LogP 差 | 最大步均值 | Actor 不匹配 |
|---|---:|---:|---:|---:|
| 共置，训练 FSDP/EP/Host VP8，rollout TP4 | 200/200 | 0.006966 | 0.009760 | 0 |
| 4 张训练卡 + 4 张 rollout 卡，HCCL | 2/2 | 0.007151 | 0.007763 | 0 |

共置组前 50 步平均奖励 −0.1065，后 50 步升到 +0.3000；两者是该次训练过程信号，独立测试集的智能变化还得实测。第二组借助开发版 vLLM 的临时进程组兼容处理，原生 NPU 权重传输尚未验证。38.15 GiB 冻结表按 VP8 分摊，约占主机 4.77 GiB/模型/Rank 内存，表本身没有全量训练，也缺 1M 序列训练证据。

另一个功能是 12 月 23 日 23:26 合入的 [verl #8645](https://github.com/verl-project/verl/pull/8645)：可选 Mooncake rollout KV 池，让同一 Ray 作业 vLLM 各副本共享前缀，权重更新时清掉旧权重写入的外部 KV。独立异步训练尚不支持该池，PR 也没有端到端训练吞吐或重新运行 NPU P/D 测试的数据；上述 200 步仅为前一个 PR 的验证。

## 4. Mistral 5 的 GB300 解码优化按微秒累计

[vLLM #76066](https://github.com/vllm-project/vllm/pull/76066) 于 12 月 24 日 03:07 合入，将 routed-expert TP AllReduce 与 RMSNorm 做成融合路径，GDP 路径的 MTP 验证则复用窗口元数据并直接产出所需 K/V 布局，少做逐层重排。

4 张 GB300、TP4、CUDA Graph 下，Flash latent 维度 1536、M=16 的归一化和规约由 22.59 缩至 5.50 µs/次（4.11 倍），72/92 层估省 1.23/1.57 ms。Nano latent 768、M=16 从 19.54 到 4.32 µs（4.53 倍）。融合的规约无跨 Rank 差异，对参考最多还差 0.03125，逐位相同的证据只在另一条验证路径：64 层 GDN 的 Nano B=1 从 1587.4 到 704.6 µs，14/14 配置输出及循环状态逐位相同。

几十层反复在每个解码步做小算子，每层省下几微秒就有累积收益；局部四倍加速离 GB300 整机性能还有距离，Mistral 5 端到端吞吐、尾延迟及请求质量尚无对照。

## 5. Mooncake 建跨 Rank 地址视图，也让 GPU 自己等传输

12 月 23 日 12:50 合入的 [Mooncake #6610](https://github.com/kvcache-ai/Mooncake/pull/6610) 新增 C++ MemoryEngine，借助 MemFabric BM 给跨 Rank 的 Host DRAM、设备 HBM 提供统一虚拟地址管理视图与批量复制接口。作者在 A2 DEVICE_RDMA、A3 DEVICE_SDMA、A5 DEVICE_URMA 上的跨 Rank 回读、缓冲注册和退出重入测试均通过，A2 另试四 Rank，两 Rank 贡献内存、其余两 Rank 只消费。后端创建时预分配物理内存，通用 Allocate/Free 还没实现，透明全局分配器和跨机带宽均待验证。

同日 17:33，[Mooncake #6364](https://github.com/kvcache-ai/Mooncake/pull/6364) 让 NVLink/MNNVL TENT 路径的后续 GPU 工作能按流顺序等待传输完成事件，省去强制 CPU 轮询等待。适用的批次有条件限制：排除 CUDA Graph 捕获、发生故障切换的批次，提交等待后也不能动态追加。双 H20 作者测试结果为 64/64、26/26、12/12，另一组 33 通过、1 跳过（无 FABRIC 分配）。端到端延迟和 CPU 节省仍需测量。

## 6. Megatron 把动态 EP 留在 MoE 图外

[Megatron-LM #10329](https://github.com/NVIDIA/Megatron-LM/pull/10329) 于 12 月 23 日 17:14 合入 Transformer Engine 部分 CUDA Graph，把 Attention、Router 和路由准备录入图，接收计数、动态缓存分配、派发、专家计算、Combine 和共享专家继续走 eager。这样就能让动态 Token 数沿用动态缓存，无需固定为单一缓冲形状。作者用 4 张 GB200 验证每 Rank 276 个用例，另用 8 张 GB200、Qwen3-30B-A3B 做 20 步自然路由对照，最大绝对 loss 差 0.000301，无跳步；两次强制均衡配对吞吐差仅 +0.20%、−0.17%。长期收敛一致性和加速还待实测。原生路径当前要求 EP≥2、expert TP1 等条件。

## 7. 推测验证把同一请求的 KV 读取单独计价

[vLLM #74608](https://github.com/vllm-project/vllm/pull/74608) 于 12 月 23 日 06:09 合入。Adaptive verification 依接受 token 的期望收益和验证耗时选择草稿长度，原先每多验证一个草稿就当成新增一个请求，导致同一请求完整的 KV 读取反复计价；现在分开估 dense 计算和 KV token 读取成本。

在单卡 GB200 的 Spec-Bench 上，每配置 3 次基线 + 3 次修改版，Qwen3-8B+DSpark（7 草稿，estimator）并发 32/128 时输出吞吐涨 14.1%/21.0%，配对 95% 区间报 +8%～+20%/+8%～+34%。并发 8 时平均验证的草稿数由约 3.3 增到 7.0，计的是**验证数**，实际接受数另算。两个混合线性 Attention 目标模型尚无同类收益证据。全注意力层少会改变成本结构，调度参数应据具体架构标定。

## 验收最终看完整请求

今天三类节省分别发生在数据读取（FP4 索引）、重复动作（融合规约和元数据、减少主机等待）、调度计价（推测验证）。单内核倍率、短序列数学正确率都只能回答验收的一部分。固定质量约束，端到端一起量吞吐、TTFT/TPOT、尾延迟和完成量，才能看长上下文任务的实际收益。
