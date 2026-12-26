---
layout: post
title: "CUDA 13.5 拆解：Rubin 进入 GA 后，推理系统该重验哪些边界"
date: 2026-11-05T05:50:00+08:00
summary: "CUDA 13.5 带来的远不止 Vera Rubin 正式支持。资源分配、Tile 跨卡通信、GPU 驻留控制量和图执行都有更新，但也各自卡在驱动、拓扑、形状和封装契约上。结合官方文档和 CCCL v3.5.0 源码，拆解升级评估时该测什么、该防什么。"
last_modified_at: "2026-12-22"
section: explainer
label: "GPU 软件栈解读"
tags: [CUDA, NVIDIA, 推理系统, GPU, CUDA Graph, 编译器]
demo: false
sources:
  - title: "CUDA 13.5 官方发布解读"
    url: "https://developer.nvidia.com/blog/nvidia-cuda-13-5-brings-nvidia-vera-rubin-ga-support/"
  - title: "CUDA Toolkit 13.5 Release Notes"
    url: "https://docs.nvidia.com/cuda/cuda-toolkit-release-notes/index.html"
  - title: "MPS v3 interface"
    url: "https://docs.nvidia.com/deploy/mps/latest/mpsv3-interface.html"
  - title: "CUDA Tile IR programming model"
    url: "https://docs.nvidia.com/cuda/tile-ir/latest/sections/prog_model.html"
  - title: "CCCL v3.5.0 Release"
    url: "https://github.com/NVIDIA/cccl/releases/tag/v3.5.0"
  - title: "CCCL v3.5.0 batched Top-K API 与约束"
    url: "https://github.com/NVIDIA/cccl/blob/v3.5.0/cub/cub/device/device_batched_topk.cuh"
  - title: "cuda.core 1.2.0 Release Notes"
    url: "https://nvidia.github.io/cuda-python/cuda-core/1.2.0/release/1.2.0-notes.html"
---

北京时间 2026 年 11 月 5 日 02:46:07，NVIDIA 发布了 CUDA 13.5 技术解读（时间戳取自页面 `article:published_time` 和 JSON-LD，两者一致；页面展示的是美国当地日期 11 月 4 日）。这次更新把 Vera Rubin 从早期开发推进到 GA，同时配套调整了资源管理、Tile 编程、工具和库。[官方文章](https://developer.nvidia.com/blog/nvidia-cuda-13-5-brings-nvidia-vera-rubin-ga-support/)

对做推理系统的团队，最有价值的问题很直接：哪一层多了新能力，手上原有的哪些执行假设得跟着重验？只盯着“升级 CUDA 就更快”，最容易漏掉决定收益和踩坑的条件。下面对照 CUDA 13.5 官方接口文档和固定版本的 CCCL v3.5.0 源码逐层拆解；带 `latest` 的 NVIDIA 文档会随版本更新，留档复现时建议保存对应快照。

## 一、先拆清四层“支持”，别把兼容下限当功能下限

CUDA 13.5 对应的驱动分支是 R620。发行说明分得很清楚：既有 CUDA 13.x 应用满足小版本兼容条件时，R580 及以上驱动都能跑；13.5 的新功能和新启用平台则必须配 R620 或更新驱动。另外，Toolkit 早就不再默认捆绑驱动安装了，Linux 从 13.4 开始，Windows 从 13.1 开始。[驱动兼容说明](https://docs.nvidia.com/cuda/cuda-toolkit-release-notes/index.html#cuda-driver)

做升级评估时，我会把“支持”拆成四个独立问题逐层查：

1. 平台支持：目标 GPU、操作系统和驱动组合在不在支持列表里。
2. 程序可运行：编译产物能否被当前驱动加载，既有接口满不满足兼容条件。
3. 功能可用：新 API、通信方式或编译路径所需的硬件和驱动门槛够不够。
4. 工作负载获益：应用实际走到哪条实现，目标请求分布下的成本和时延有没有真降下来。

一层过了，只说明满足了这一层的条件。容器里装对了 Toolkit，新功能能不能开还得看宿主机驱动；程序跑起来了，目标算子走了哪条路径也得查运行记录。生产验收至少要把宿主驱动、GPU 架构、关键库版本、编译目标和实际执行路径一起落下来，别只留一个镜像标签。

组件时间线也值得分清：文章里一起介绍的 CCCL 3.5.0 实际发于 10 月 7 日，cuda.core 1.2.0 的版本说明标注 9 月 2 日。做 CUDA 13.5 整体升级评估时可以把它们放一块看，但两者的发布节点都早于 11 月 4 日。[CCCL 发布记录](https://github.com/NVIDIA/cccl/releases/tag/v3.5.0)、[cuda.core 版本记录](https://nvidia.github.io/cuda-python/cuda-core/1.2.0/release/1.2.0-notes.html)

## 二、资源管理：保底多少、能借多少、何时收回，是三件不同的事

GPU 共享远不止把几个进程塞进同一张卡。在线推理、离线评估和后台任务的到达模式各不相同，资源分配得同时顾好最低服务能力和闲置容量利用率。

CUDA 13.5 的 locality-domain 分区给了两个选项：等量 SM，或者把域内额外的 SM 也包含进来。后一种能覆盖更多可分配算力，但各域的 SM 数可能不一样，派活前必须先查每个分区的实际容量。[Runtime 资源接口](https://docs.nvidia.com/cuda/cuda-runtime-api/cuda_runtime_api/group__CUDART__EXECUTION__CONTEXT.html)

等量分区做对称调度最省心；上了不等量分区，调度器就得感知容量差异。要是还按固定份数均分任务，最慢的分区会卡住整批完成时间。SM 变多改的是资源池大小，同步批次能不能加速，取决于慢分支有没有变快。

再看 MPS v3。升级 Toolkit 后默认协议仍是 v2，启用 v3 得显式选择协议版本 3。[启用条件](https://docs.nvidia.com/deploy/mps/latest/mpsv3-interface.html#enabling-mps-v3)

MPS v3 提供两套旋钮，语义差别很大：

- 时间片权重：调整每个 server 的计算时间片长度。实际 GPU 利用率还会受负载形态影响，运维系统别把 50% 权重折算成“半张卡的确定吞吐”。
- 静态 SM 分区：借用容量和出借容量分别配置，默认都关闭。能出借的前提是分区上没有挂接客户端——客户端挂着但暂时空闲也不符合条件。需要严格独占容量承诺的服务，还是得用独占分区，别指望可共享分区。

这些规则见 [MPS v3 接口文档](https://docs.nvidia.com/deploy/mps/latest/mpsv3-interface.html#sm-partition-load-balancing)。部署时还有两条硬限制得提前写进方案：同一 server 上的 locality domains 和静态 SM 分区互斥；时间片参数也没法随意在线热调——全局 `compute-policy` 必须在创建任何 server 前设定，只要仍有 server 条目就改不动；每个 server 的 `timeslice-pct` 只能在启动前或没有挂接客户端时修改，任一 namespace 里只要还有客户端挂着，更新就会被拒绝。[分区互斥条件](https://docs.nvidia.com/deploy/mps/latest/mpsv3-interface.html#locality-domains)、[设置变更条件](https://docs.nvidia.com/deploy/mps/latest/mpsv3-interface.html#changing-settings)

测这套机制时，只看两个服务稳态混跑的平均吞吐没多少信息量。我会先让后台任务用起额外容量，再打入在线流量，重点盯回收过程中的尾延迟。客户端退出重连、批量突增、通信密集与计算密集任务混跑也都要测到。弹性的收益出在负载变化时，风险同样要放在负载变化时测。

## 三、Tile 跨卡与 SIMT 互操作：融合边界前移了，部署门槛没变

CUDA Tile 的跨 GPU 内存访问区分单播和多播：单播依赖参与卡之间的 NVLink 连接；多播还要求支持 NVLink SHARP 的 NVSwitch fabric。内存映射和指针建立必须在内核启动前完成。[Tile 跨 GPU 模型](https://docs.nvidia.com/cuda/tile-ir/latest/sections/prog_model.html#multi-gpu-communication)

这给计算和跨卡操作塞进一条更连续的执行路径创造了条件，能减少阶段间的启动、全局内存往返和调度交接。总数据搬运量还是那么多，硬件前提也锁在 NVLink 或 NVSwitch 拓扑内。

但融合是双刃剑。生产者能更早把数据交给消费者，两边的进度也会绑得更紧。做对照时，我会固定相同的拓扑、数值语义和工作量，把通信等待、资源占用和端到端完成时间分开记。内核启动次数少了，可如果多吃寄存器，或者慢参与者拖住了其他卡，端到端耗时反而可能变慢。

另一项变化是 Tile 内调用 SIMT 库函数的预览支持。目前它只覆盖受支持 NVIDIA 库提供的函数，自定义 device 函数进不去；生成出来的 bytecode 没法直接交给 driver JIT，必须经对应工具和 tile 库编译链接成 cubin。官方也写明：13.5 的这类预览字节码和 13.6 等后续版本不兼容，配套库独立发布，可能晚于 Toolkit。[互操作限制与兼容性](https://docs.nvidia.com/cuda/tile-ir/latest/sections/prog_model.html#simt-interoperability)

Rubin 的 GA 和 Tile-SIMT 的预览成熟度差着档。更稳妥的落地方式是挑一个对照基线清晰的算子试点，把工具链和库版本一起冻结，保留原有路径。把预览接口当成长期稳定的插件 ABI，今天的优化成本很容易变成下次升级的迁移债。

## 四、GPU 驻留控制量：省掉一次主机往返，形状上界还得照管

CCCL 3.5 的 `cuda::args::deferred` 允许归约操作直接读取设备内存里的元素数。比如上一步筛选算出有效元素个数，下一步归约直接接手，省去了先把这个数传回 CPU 的动作；已捕获的图在不同 replay 里可以直接读不同数量，不必为此更新或重捕图。[CCCL 3.5 发布说明](https://github.com/NVIDIA/cccl/releases/tag/v3.5.0)

它瞄准的是推理流水线里常见的控制依赖：GPU 已经算出了下一步需要多少工作，CPU 却还得等结果、拼参数、再发回来。阶段都很短时，这次往返比算术本身更显眼。

不过动态的是本轮有效元素数，缓冲区容量、参数上界和算法可接受范围照样存在。工程上建议把“已分配容量”和“本轮有效长度”拆开管：容量按可证明的上界准备，执行时只处理有效部分，越界时显式处理。

评估对象也要覆盖整条流水线。要是省下一次主机同步，却为了统一上界开了过大的临时区，把并发请求数压低了，局部收益就会被系统级损失抵消。CPU 等待、GPU 空隙、临时存储峰值和目标并发下的完成时延，这四个数得放一块看。

## 五、Batched Top-K 的硬约束，决定它能不能进采样路径

官方发布解读把批量 Top-K 和 token 选择、稀疏注意力挂在一起，但光看应用标签没用，真正决定选型的是 API 约束。

在固定到 CCCL v3.5.0 的源码里，`DeviceBatchedTopK` 公开 API 文档把初始适用范围限定在单个 thread block 能处理的小 segment，需要编译期可知的大小上界，并受 shared memory 容量限制。接口检查还要求调用方显式接受非确定、无排序的输出，tie-break 也没有固定次序。[v3.5.0 API 文档与接口检查](https://github.com/NVIDIA/cccl/blob/v3.5.0/cub/cub/device/device_batched_topk.cuh)

候选空间超出这个规模时，得由调用方自己做分段候选选择再合并，或者继续留用其他实现。动手替换前，我会把三个性质拆开验：选出的集合正不正确、相同分数怎么打破平局、输出有没有排序。下游只需要无序候选集时，顺序无所谓；依赖固定排列或确定平局规则的采样和测试流程，结果就会跟着变。性能回归和行为回归得分开出结论。

同一版 `DeviceScan` 提供浮点求和的逐次可复现模式，保证范围是相同 GPU、相同输入和相同构建配置。跨 GPU 型号一致性和整个模型的输出确定性不在它的保证范围内。[CCCL 确定性说明](https://github.com/NVIDIA/cccl/releases/tag/v3.5.0)

## 六、Python 封装有自己的契约，别拿底层 C API 当依据

发布文章同时提到了原生 batched 1D copy 的图捕获支持和 Python `copy_batch()`。两项放一起看，很容易顺手以为 Python 封装也自动支持相同用法。

去翻 cuda.core 1.2.0 的发行说明就能看到真实边界：`copy_batch()` 明确拒绝 graph capture，批内复制也禁止相互 alias；它的 PDL 接口要求 compute capability 9.0 及以上。这些约束挂在 Python 包本身，只看 Toolkit 版本号根本看不出来。[cuda.core 1.2.0 说明](https://nvidia.github.io/cuda-python/cuda-core/1.2.0/release/1.2.0-notes.html)

软件栈上下层同名能力之间，经常隔着版本和语义适配。涉及图执行，最小验证必须压在应用实际调用的封装上，拿 C++ 示例跑通就给 Python 服务放行很容易翻车。包版本、bindings、驱动、默认 stream、缓冲区生命周期和 capture 状态，都要收进可复现环境记录里。

## 七、按瓶颈挑评估项，别被版本号推着升级

我会按当前系统的真实瓶颈挑测试项：

- 宿主调度空隙明显：先验证 GPU 驻留控制量、图复用和批量操作，盯实际请求延迟。
- 跨卡阶段切换昂贵：挑一个通信与计算能连续组织的算子，核对完拓扑，再跑融合与未融合对照。
- 共享 GPU 利用率低：给弹性容量补上回收和尾延迟测试，别把平均吞吐当作服务保障。
- 在维护自定义 Top-K 或 scan：把形状、排序、平局和数值重复性要求对整齐，再谈替换。

验收时先留一个可回退的旧环境，优先做输出与错误路径回归，再做性能对照。写自定义 Tile 内核的团队尤其要注意，发行说明仍列有循环携带 load 结果、某些大尺寸索引等已知问题，可能引发错误结果或误编译。用到了相关构造，就得做针对性测试，编译通过不算放行。[CUDA 13.5 已知问题](https://docs.nvidia.com/cuda/cuda-toolkit-release-notes/index.html#known-issues)

CUDA 13.5 的工程方向很清楚：资源分配更可控，通信与计算贴得更紧，动态执行少绕一次主机。代价也很直接——越多控制权下沉到运行时、编译器和设备端，应用侧越得把拓扑、形状、数值和生命周期约束写进自己的验收标准。
