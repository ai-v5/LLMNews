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
layout: post
lang: zh-CN
version_of: /2026/12/24/ai-daily-control-room-fp4-rl/
permalink: /2026/12/24/ai-daily-control-room-fp4-rl/v1/
alternate: /en/2026/12/24/ai-daily-control-room-fp4-rl/v1/
---

**统计窗口：北京时间 12 月 23 日 05:30 至 12 月 24 日 05:30。** 开源动态按 GitHub 实际合入时间，而非 PR 初次打开时间。性能数字均来自提交者的公开测试，本站未独立复跑。

## 1. OpenAI 披露 Control Room：研究推理可以按任务停止

12 月 23 日公开的 [Control Room](https://openai.com/index/control-room/) 介绍了 OpenAI 研究基础设施上的统一任务管理系统，用于在安全或监管需要时停止模型输出。OpenAI 报告从决定停止任务到阻止进一步模型输出的最长时间为 35 秒，前沿研究已部署故障时拒绝继续推理的机制，其他研究负载正在完成推广。

为什么重要：训练、评估及数据生成都可能调用一个或多个共享模型，控制目标不应只是一台机器或一个进程，而应是该研究任务的推理权限。35 秒是停止输出的公开报告值，不是从风险出现到检测、判断、处置的完整时间，也不是外部 API 服务等级。

## 2. SGLang：GLM-5.2 的 FP4 索引缓存不是整个 KV 缓存变成 FP4

[SGLang #60545](https://github.com/sgl-project/sglang/pull/60545) 于 12 月 24 日 02:43 合入。Ascend DSA 稀疏注意力的索引器新增独立量化选择：128 维的 Index Key 使用 MXFP8 时每 token、每索引层为 128 字节数据加 4 字节缩放因子，即 132 字节；MXFP4 则为 64+4=68 字节，减少 48.5%。主 KV 缓存仍是 FP8 路径，并没有一起降到 FP4。FP4 索引目前也不能与分层缓存共同启用。

提交者用 GLM-5.2-w4a8c8、A5 TP8、单请求 262,144 输入 token、1 输出 token 测试：

| 配置 | TTFT | 输入吞吐 |
|---|---:|---:|
| 未量化 KV 和索引 | 116.34 s | 2,252 tok/s |
| KV MXFP8 / 索引 MXFP8 | 102.55 s | 2,556 tok/s |
| KV MXFP8 / 索引 MXFP4 | 99.53 s | 2,633 tok/s |

相对于未量化基线，FP4 方案 TTFT 降低 14.4%；相对已量化的 FP8 索引方案，约再降 2.9%。这比直接将全部收益都归因于 FP4 更准确，因为前一个比较还改变了主 KV 精度和内核路径。在全部 1,319 道 GSM8K 上，准确率分别为 94.4%、94.2%、94.5%，输出吞吐 416.6、395.6、401.0 tok/s；短提示下吞吐反而下降，且不能凭这组数学题证明 256K 长文本能力无损。

## 3. verl：Qwen4 的 GRPO 与共享 rollout KV 池

[verl #9338](https://github.com/verl-project/verl/pull/9338) 于 12 月 23 日 21:46 合入。Qwen4-35B-A3B 的 BF16 PLE 表在 Host 内存冻结，训练其他参数；Actor 使用 rollout 记录的专家选择做路由重放。公开验证是单机 8 张 950DT，提示与响应上限分别为 1,024/2,048 token：

| 方式 | 记录步数 | 平均绝对 LogP 差 | 最大步均值 | Actor 不匹配 |
|---|---:|---:|---:|---:|
| 共置，训练 FSDP/EP/Host VP8，rollout TP4 | 200/200 | 0.006966 | 0.009760 | 0 |
| 4 张训练卡 + 4 张 rollout 卡，HCCL | 2/2 | 0.007151 | 0.007763 | 0 |

第一组前 50 步训练平均奖励为 −0.1065，后 50 步为 +0.3000。这只是该次训练的过程指标，不等于独立测试集智能增益。第二组用了开发版 vLLM 的临时进程组兼容处理，尚未验证原生 NPU 权重传输。38.15 GiB 冻结表按 VP8 切分，约 4.77 GiB/模型/Rank 主机内存；没有全量训练这些表，也没有 1M 序列训练证据。

12 月 23 日 23:26，[verl #8645](https://github.com/verl-project/verl/pull/8645) 另合入可选 Mooncake rollout KV 池，同一 Ray 作业内的 vLLM 副本共享前缀缓存。已有权重更新路径会清理旧权重下写入的外部 KV；目前独立异步训练模式不支持该池，PR 未提供端到端训练吞吐或重新运行 NPU P/D 测试的数据。两个 PR 是不同功能，不可把上述 200 步算到共享缓存验证上。

## 4. Mistral 5：GB300 的优化先从小算子和通信做起

[vLLM #76066](https://github.com/vllm-project/vllm/pull/76066) 于 12 月 24 日 03:07 合入。作者将 routed-expert 的 TP AllReduce 与 RMSNorm 融合，同时缓存 GDP 路径 MTP 验证的窗口元数据并直接生成需要的 K/V 布局，减少逐层的重排。

4 张 GB300、TP4、CUDA Graph 条件下，Flash latent 维度 1536、M=16 的归一化与规约路径从 22.59 降到 5.50 µs/次（4.11 倍），按 72/92 层分别估计节省 1.23/1.57 ms。Nano latent 768、M=16 从 19.54 降到 4.32 µs（4.53 倍）。其中规约融合未出现跨 Rank 差异，但相对参考有最多 0.03125 的绝对误差；不能称为完全逐位相同。64 层 GDN 验证路径的 Nano B=1 从 1587.4 降到 704.6 µs，14/14 配置中的输出及循环状态逐位相同。

意义不是 GB300 整机突然快了四倍，而是每层几个微秒的开销在几十层、每次解码都执行时会积累。尚无端到端 Mistral 5 吞吐、尾延迟或请求质量对比。

## 5. Mooncake：跨 Rank 内存地址与 GPU 传输等待分别升级

[Mooncake #6610](https://github.com/kvcache-ai/Mooncake/pull/6610) 12 月 23 日 12:50 合入 C++ MemoryEngine，通过 MemFabric BM 提供跨 Rank 的 Host DRAM、设备 HBM 统一虚拟地址管理视图与批量复制接口。作者报告 A2 DEVICE_RDMA、A3 DEVICE_SDMA、A5 DEVICE_URMA 的跨 Rank 回读、缓冲注册与退出重入均通过；A2 还用四 Rank（两个贡献内存、两个只消费）测试。当前后端在创建时预分配物理内存，通用 Allocate/Free 接口尚未实现，不能据此认为已有透明全局内存分配器或获知任何跨机带宽。

同日 17:33，[Mooncake #6364](https://github.com/kvcache-ai/Mooncake/pull/6364) 合入 GPU 流顺序等待接口，对 NVLink/MNNVL TENT 路径允许 GPU 后续工作等待传输完成事件，而不是强制 CPU 轮询等待。接口仅覆盖符合条件的批次；CUDA Graph 捕获和已发生故障切换的批次不支持，并且等待提交后不允许动态追加。双 H20 提交者测试通过 64/64、26/26、12/12 及另一组 33 通过、1 跳过（无 FABRIC 分配）。没有端到端延迟或 CPU 节省实测。

## 6. Megatron：MoE 的 CUDA Graph 不要求把动态 EP 一起装进去

[Megatron-LM #10329](https://github.com/NVIDIA/Megatron-LM/pull/10329) 于 12 月 23 日 17:14 合入。Transformer Engine 的部分 Graph 包含 Attention、Router 和路由准备；接收计数、动态缓存分配、派发、专家计算、Combine 和共享专家保持 eager 路径。这样避免强行把动态 Token 数固定为单一缓冲形状。作者在 4 张 GB200 上验证每 Rank 276 个用例；另在 8 张 GB200 上用 Qwen3-30B-A3B 做 20 步自然路由对照，最大绝对 loss 差为 0.000301，无跳步。两次强制均衡配对测试的吞吐差 +0.20%、−0.17%，还没有证明吞吐提升或长期收敛一致。原生路径目前有 EP≥2、expert TP1 等限制。

## 7. 推测解码：验证草稿 token 时，不应把已有请求的 KV 读取再算一遍

[vLLM #74608](https://github.com/vllm-project/vllm/pull/74608) 于 12 月 23 日 06:09 合入。Adaptive verification 按接受 token 的期望收益与验证时间选择草稿长度。此前每个额外草稿被按引入一个新请求进行计价，重复算入整个请求的 KV 读取；新模型将 dense 计算成本与 KV token 读取成本分开估计。

单卡 GB200、Spec-Bench、每配置 3 次基线 + 3 次修改版，Qwen3-8B+DSpark（7 草稿，estimator）在并发 32/128 时输出吞吐分别提升 14.1%/21.0%，报告配对 95% 区间为 +8%～+20%/+8%～+34%。并发 8 时平均验证的草稿数由约 3.3 到 7.0；这是**验证数**，不是全部被接受。混合线性 Attention 的两个目标模型则没有证实同类收益；更少的全注意力层会改变成本结构。这是真正值得基于模型结构标定调度参数的例子。

## 今日结论

今天的系统进展体现的是三种不同节省：少读数据（FP4 索引）、少做重复动作（融合规约和元数据、减少主机等待）、少算错调度账（推测验证重新计价）。工程验收不能只测某个内核的倍率，也不能拿短序列数学正确率代替长上下文任务质量。端到端应同时量吞吐、TTFT/TPOT、尾延迟以及相同质量约束下的完成量。
