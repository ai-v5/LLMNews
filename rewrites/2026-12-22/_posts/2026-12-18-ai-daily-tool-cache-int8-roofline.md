---
title: "AI 日报｜工具约束缓存起来，INT8 两份实现可能一起算错"
summary: "SGLang 缓存工具约束，昇腾修正 INT8 舍入并加速专家计数，Megatron 隔离测试状态，ServeRoofline 用单点校准推理估算。"
last_modified_at: "2026-12-22"
label: "AI 动态"
tags: [推理系统, 算子, 训练系统]
date: 2026-12-18T05:30:00+08:00
section: daily
demo: false
sources:
  - title: "SGLang schema"
    url: "https://github.com/sgl-project/sglang/pull/47018"
  - title: "SGLang EBNF"
    url: "https://github.com/sgl-project/sglang/pull/58976"
  - title: "QSA INT8"
    url: "https://github.com/vllm-project/vllm-ascend/pull/26830"
  - title: "A3 rounding evidence"
    url: "https://github.com/vllm-project/vllm-ascend/issues/26748"
  - title: "Ascend EPLB"
    url: "https://github.com/vllm-project/vllm-ascend/pull/26254"
  - title: "Megatron GDN"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/10759"
  - title: "ServeRoofline v1"
    url: "https://arxiv.org/html/2612.25078v1"
---

本期截至北京时间 2026 年 12 月 18 日 05:30，主要覆盖过去 24 小时。性能数字均为项目作者或论文报告的结果。文中的“合入”指源码合入，和安装包发布是两回事。

## 1. SGLang：Agent 每轮带一长串工具，约束不用每次重做

12 月 17 日，SGLang 合入了两处改动：一处缓存结构化工具约束，一处缓存 EBNF 文法。

在作者的 177 个工具的用例里，严格工具调用的约束处理从 **16.26 ms 降到 0.98 ms**。把消息处理等工作也算进去，同一组测量从 **21.64 ms 降到 6.97 ms**。EBNF 那边，GLM 文法重建耗时 **4.579 ms**，缓存命中只要 **0.222 ms**。

这两组是不同阶段的局部计时，各看各的，也和 TTFT 是不同的量。我会在 Agent 服务里把冷编译、缓存命中和每 token 的约束处理拆成三项分别监控。工具集随会话变化的场景尤其需要这样做，因为缓存命中率直接决定你拿到的是 16 ms 还是 1 ms。

来源：[结构化约束](https://github.com/sgl-project/sglang/pull/47018)、[EBNF](https://github.com/sgl-project/sglang/pull/58976)。

## 2. 昇腾 A3：两份实现逐位一致，也可能一起舍入错

12 月 17 日，vLLM Ascend 把 Qwen4 稀疏注意力（QSA）的一项 INT8 舍入修复合入 v0.35.0rc 源码分支。

报告里的例子很典型：FP32 商本应是 **63.5**，实际算成 **63.499996**，最终整数就从 **64** 变成 **63**。Triton 和 torch_npu 会同时走偏，所以两者逐位对齐只能说明它们一致，说明不了它们正确。

建议的检查方法：用设备实际编码时采用的 FP32 scale，在 CPU 上算一份参考整数码来比对；scale 的生成和打包另外单独测。

代价方面，作者在 4,096 行上测了五个单算子，耗时增加 **3.0%–28.8%**。这是单算子层面的开销，整个服务的变化幅度要另外测；任务准确率是否因此提高，目前也没有配对数据。

来源：[发行候选分支改动](https://github.com/vllm-project/vllm-ascend/pull/26830)、[问题记录](https://github.com/vllm-project/vllm-ascend/issues/26748)。

## 3. 昇腾 950：17 倍加速落在专家计数上，与 AllGather 无关

12 月 17 日合入的 vLLM Ascend 改动，把 MoE 专家负载统计从逐项累加改成了直方图。

单卡、20,480 行、Top-10、路由全部有效时，计数耗时从 **644.50 µs 降到 37.61 µs**。

端到端看的是另一组测试：**8 卡 950**，Qwen3.5-397B-A17B W4A8，并发 4，64K 输入，只输出一个 token。平均首 token 延迟下降 **3.40%**，输入吞吐提高 **3.52%**。这组测试里没有发生专家迁移。

算子快了 17 倍，端到端只有 3% 出头，这个落差本身就是信息。动网络之前，应该先把统计、通信和迁移三段耗时拆开，看清时间到底花在哪。

来源：[EPLB 改动与表格](https://github.com/vllm-project/vllm-ascend/pull/26254)。

## 4. Megatron：测试顺序改变了执行路径，精度比较因此失真

12 月 17 日合入的 Gated DeltaNet 测试修正，记录了一个容易踩的坑。

默认 **8 次**重编译预算被前面跑的测试耗尽，结果一边走已编译的 SBHD 布局路径，另一边以 eager 模式跑 THD 路径。作者在 GB200 上看到两边相差 **1 ULP BF16**，比较的其实是两条不同的执行路径。

补丁做了两件事：按测试类重置 Dynamo 缓存；把局部断言挪到两轮含集合通信的前向都执行完之后，避免某个 rank 提前退出、把其他 rank 卡死。

这个改动的价值在测试框架：它补上了两个控制条件，训练速度不受影响。

来源：[Megatron 测试修正](https://github.com/NVIDIA/Megatron-LM/pull/10759)。

## 5. ServeRoofline：用一个测点校准，再验证比例能否迁移

ServeRoofline 的 arXiv v1 把经验回归和简化的解码性能模型放在同一套检查里对比。

论文表 6 用了 **45 个留出测试**，每组 GPU/模型用于校准的那个测点不计入。解码 TPOT 的中位绝对相对误差如下：

- 只用 InferenceX 拟合的校正器：**63.0%**
- 不加校正的简化模型：**17.6%**
- 每组加一个测点做比例校准：**5.5%**

单点校准的效果因设备而异。在 MI350X 上，实验中的两个配置误差仍在两成左右。

做容量预算时，我建议再取第二个负载点，检验校准比例是否还成立。这组实验评估的是解码 TPOT；P99、分离式服务和 Agent 请求的尾延迟需要另外评估。

来源：[论文 v1，表 6](https://arxiv.org/html/2612.25078v1)。
