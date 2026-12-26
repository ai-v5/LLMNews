---
title: "BitDecoding-FP4：KV 缓存压到 4 位后，怎样兼顾精度与吞吐"
date: 2026-11-10T05:46:00+08:00
summary: "BitDecoding-FP4 把查询量化、概率下溢、键异常值与 GPU 内核放进同一条计算路径，在特定长上下文负载下报告接近 BF16 KV 的均分和更高吞吐。本文拆解它的核心改动，以及单项掉点、硬件依赖、MLA 适配与当前实现的工程约束。"
last_modified_at: "2026-12-22"
section: explainer
label: "低比特推理解读"
tags: [KV缓存, FP4, 推理优化, vLLM, 开源]
demo: false
sources:
  - title: "BitDecoding-FP4 论文 v1"
    url: "https://arxiv.org/abs/2611.09825v1"
  - title: "BitDecoding-FP4 完整正文与附录"
    url: "https://arxiv.org/html/2611.09825v1"
  - title: "arXiv cs.AI 公告列表"
    url: "https://arxiv.org/list/cs.AI/recent"
  - title: "arXiv 公告日程说明"
    url: "https://info.arxiv.org/help/availability.html"
  - title: "arXiv cs.AI 官方 RSS"
    url: "https://rss.arxiv.org/rss/cs.AI"
  - title: "官方实现，核验版本4e2907d"
    url: "https://github.com/OpenBitSys/BitDecoding-FP4/tree/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f"
  - title: "官方基准运行说明"
    url: "https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/benchmark/README.md"
  - title: "官方准确率评测说明"
    url: "https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/evaluation/README.md"
---

## 核心改动与发布节点

爱丁堡大学与腾讯混元研究者提出的 BitDecoding-FP4，把低比特 KV 缓存直接送进 FP4 张量核计算，并把数值误差处理、算子布局和在线服务拧到同一条计算路径里。4 位压缩本身并不稀奇，真正拉开差距的是它省显存的同时把计算开销和掉点都按住了。

本文对照[论文 v1 及全部附录](https://arxiv.org/html/2611.09825v1)与官方仓库提交 `4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f` 梳理。论文的[提交记录](https://arxiv.org/abs/2611.09825v1)为 11 月 6 日 18:13 UTC，收录在[arXiv 官方 11 月 9 日公告批次](https://arxiv.org/list/cs.AI/recent)。[官方 RSS](https://rss.arxiv.org/rss/cs.AI) 将该 v1 标为新稿，条目 `pubDate` 为 11 月 9 日 00:00（UTC−5），即北京时间 13:00，属于 feed 日批次时间戳。按[公告日程](https://info.arxiv.org/help/availability.html)，该提交批次通常在周日 20:00 美东时间公开，换算为 11 月 9 日北京时间 09:00。仓库此前已有更早提交，这次围绕的是论文新公告。

## 为什么存成 4 位还不够

每生成一个新词元，注意力都要拿当前查询 Q 匹配历史键 K，再用得到的概率 P 给值 V 加权。上下文越长、并发越高，KV 缓存的容量和读取带宽越吃紧。

低比特存储先砍掉的是显存搬运量。计算前要是还得把每块缓存还原回高精度，解码照样得付转换成本。BitDecoding-FP4 让 GQA 主路径的 QK 和 PV 两次矩阵乘都直接走 FP4 张量核，Q 和 P 因此也得跟着适应低精度。

实现采用微缩放格式：NVFP4 每 16 个 4 位值共享一个 8 位 E4M3 缩放值；MXFP4 每 32 个值共享一个 E8M0 缩放值。具体定义可对照[源码](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_decode_kernel/_decode.py#L44-L49)与[NVIDIA 格式说明](https://developer.nvidia.com/blog/introducing-nvfp4-for-efficient-and-accurate-low-precision-inference/)。按页面数据与块缩放布局计算，NVFP4 平均占 4.5 位（还未计入其他开销），所以整套服务的显存压缩比会低于 BF16 的 16 位直接除以 4。

术语上先说清楚：这里的“分组”指共享缩放值，双残差只用在 Q 上；KV 依然是单份低比特表示，没有拆成多个位平面再重组。下面结合公开源码拆解三处数值处理。

## 三处误差，各用一招

### 查询 Q：双残差补回第一轮舍入

一个查询要和大量历史键相乘，Q 上的舍入误差会放大到整行注意力分数。作者先量化 Q，再量化原 Q 与首次近似值的差额，得到两项各带独立缩放的 FP4 表示。两项分别与 K 相乘后相加，用来逼近原始分数。

思路很直白：先记粗值，再补一份修正量。[查询量化源码](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_decode_kernel/quantize_q_kernel.py)里，第二项确实取自第一次近似后的残差，直接压低这一步的量化误差。

### 概率 P：放大 8 倍抬离下溢区

长上下文里，大量概率块本身很小。FP4 能表达块内的相对比例，但共享的 E4M3 缩放值受表示范围所限，容易直接舍入成 0，让整块历史信息直接归零。

实现先把概率统一放大 8 倍，这一步折进 softmax 指数计算，最后由归一化抵消；碰到更小的概率块，再根据校准阈值切换缩放规则，把缩放值抬出下溢区。[概率配置](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_decode_kernel/p_scale.py)列出了具体模式。这么做的目的很纯粹：保住长尾小概率的动态范围。

### 键 K：旋转后减均值，压住异常通道

一组通道里只要冒出一个特别大的值，共享缩放就得迁就它，其余小值会被粗糙舍入。偏偏硬件要求沿每个词元的通道方向分组，没法按统计分布重排。

方法用离线校准均值搭配匹配的 Hadamard 旋转，抹平静态偏移并把异常通道打散，再从少量缩放候选中挑重建误差更小的那个。看源码顺序，实际是先旋转 K，再减去旋转后的均值（见[键写入实现](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_decode_kernel/quantize_kv_kernel.py#L123-L162)、[旋转](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_vllm/rotation.py)与[量化参考实现](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_decode_kernel/reference.py)）。数学上，共同平移不改 softmax 分布，匹配的正交变换保持内积。实际量化误差仍取决于数据分布；换到新的业务领域、模型版本或上下文长度时，建议重新检查离线校准集的覆盖情况。

## 补救精度，怎么不把内核拖慢

FP4 矩阵乘提速后，softmax 容易成为新瓶颈。常见布局按查询头分配工作，但解码阶段查询头组很小，结果部分线程空转，少数线程却要串行扫过大量键。

作者改用转置布局，让线程沿历史键展开，通过并行归约算 softmax。概率量化要用的块最大值直接复用中间结果，省掉一次扫描。对应实现见[解码内核片段](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_decode_kernel/fp4_decode_kernel.py#L5382-L5508)。

双残差 Q 表面上看多了一次矩阵乘。实现把两项 Q 堆进张量核原本要填零的空位，一次较宽的乘法同时产出两份分数，再用 FP32 相加。当前提交只在每 KV 头对应 4、8 或 16 个查询头、单 Q 阶段等条件同时满足时开启这条路径，见[启用条件](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_decode_kernel/fp4_decode_kernel.py#L859-L866)。

在线缓存采用混合精度：主实现保留最前 16 个词元和尚未填满 128 词元页面的近期内容为 BF16，页面填满后再量化。缓冲与分页缓存由设备端控制内核管理，压低元数据开销。入口在[解码内核](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_decode_kernel/fp4_decode_kernel.py)和[缓存升级实现](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_vllm/promote.py)。

## 三类数字，别揉成一个倍率

准确率看的是七项均分。官方 README 报告，Qwen3-4B-Thinking-2507 与 Qwen3-30B-A3B-Thinking-2507 相对 BF16 KV 的七项均分都只低了不到 0.5 个百分点，涵盖 LongBench Pro、MRCR、RULER-NIAH、AIME 2024／2025、LiveCodeBench v6 和 GPQA-Diamond（见[官方结果与评测入口](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/README.md)）。拆开看单项波动更大：4B 模型的 MRCR 从 38.82 掉到 36.68，跌了 2.14 个点，是靠其他任务涨分才把均值拉平的。作者用“接近无损”概括总分，但落到检索类业务上，单项成绩和具体输出仍得逐个盯。

解码内核与完整服务要分开读。官方基准把合成输入的内核测试和完整 vLLM 吞吐测试拆开跑。评估时保留这个边界很有必要：算子提速只压缩解码这一环，排队、预填充和调度照样决定用户等了多久。

服务吞吐同时吃进了显存容量的红利。README 展示的 B300 实验覆盖 64K 输入（单卡 TP=1）和 128K 输入（双卡 TP=2），并发档位为 1、8、16、32、64；论文报告这些长上下文场景的峰值每 GPU 吞吐为 BF16 KV 的 2.4 至 3.0 倍（见[基准配置](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/benchmark/README.md)）。缓存缩小后能同时多塞进一批请求，峰值倍率里既包含算子提速，也包含更高并发的贡献。

做选型时，建议固定模型、上下文、并发和质量门槛，直接画出完整的吞吐—延迟曲线。内核峰值、单请求延迟和服务吞吐各有各的口径，分开摆出来才看得清收益来源。

## MLA 适配走的是半原生路径

论文[附录 G](https://arxiv.org/html/2611.09825v1#A7)里的 Hy4-preview MLA 适配保留了 BF16 位置分支，分数乘法用 FP4，加权汇总则反量化回 FP16 计算，省掉了 P 量化。作者没有报告它的延迟收益。这条路径不同于 GQA 主路径的两次原生 FP4 乘法，目前看得到的变化落在精度边界和容量一侧。

## 生产迁移前要过的几道关

[官方 README](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/README.md)标明，这是 vLLM 的外置 CUSTOM 后端，尚未合入主干，安装入口要求 B200 或 B300、CUDA 13 及以上和 Python 3.12。论文里涉及其他硬件的内核数据来自独立的实验配置。许可方面，原创实现采用 MIT，第三方组件保留各自许可，部分 softmax 辅助代码为 BSD 派生代码，详见 [NOTICE](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/NOTICE)。

源码约束比 README 更具体：[后端](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_vllm/backend.py)把 FP4 路径限定在头维度 128、页面 128 词元；[配置检查](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/src/nvfp4_vllm/guards.py)直接拒绝前缀缓存、分块预填充、推测解码、KV 卸载和多级流水线并行等组合。这些都是当前提交的工程实现限制。横向对比基线前，先把精度、混合缓存和服务框架配置拉齐。

真要启动试点，我会拆开问三个问题：

1. 同一模型、同一批请求下，业务最在意的子任务有没有掉点？把单项拉出来看，别只盯七项均分。
2. 固定并发时，每个用户的延迟到底降了多少？还是总吞吐涨了，主要靠腾出来的显存塞进了更多请求？
3. 为了切到新后端关掉前缀缓存等功能后，重复计算会吃掉多少收益？这是由当前禁用项直接推出来的迁移风险，论文没有测这部分损耗。

对于关键业务，建议拿自由生成时的任务成功率和长尾失败分析来验收，按任务、按负载逐项核对。

我的判断是：BitDecoding-FP4 最有价值的地方，是让低比特存储、数值稳定性和 GPU 执行真正协同起来。手里已经有 Blackwell 硬件、业务卡在长上下文高并发显存瓶颈上的团队，值得按[官方基准](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/benchmark/README.md)和[评测流程](https://github.com/OpenBitSys/BitDecoding-FP4/blob/4e2907d74d8b1cdb3bce2b4795fc86bf76385e7f/evaluation/README.md)直接跑一遍验证。短请求场景、不同模型架构，或者线上离不开上述服务特性的系统，建议先摸清真实负载下的任务质量和延迟分布，再决定要不要迁。
