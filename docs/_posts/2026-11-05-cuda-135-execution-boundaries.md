---
layout: post
title: "CUDA 13.5 深读：Rubin 进入 GA，推理系统还需要重验哪些执行边界"
date: 2026-11-05T05:50:00+08:00
summary: "CUDA 13.5 的重要性不止是 Vera Rubin 正式支持。资源分配、Tile 内跨卡通信、GPU 驻留控制量和图执行各有进展，也各有驱动、拓扑、形状与兼容限制。沿官方文档和固定版本代码，拆解哪些变化值得评估，哪些结论不能直接外推。"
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
editorial_version: v2
last_modified_at: '2026-12-26'
---


北京时间 2026 年 11 月 5 日 02:46:07，NVIDIA 发布了 CUDA 13.5 技术解读（时间戳取自页面 `article:published_time` 和 JSON-LD，两者一致；页面展示的是美国当地日期 11 月 4 日）。这次更新把 Vera Rubin 从早期开发推进到 GA，同时配套调整了资源管理、Tile 编程、工具和库。[官方文章](https://developer.nvidia.com/blog/nvidia-cuda-13-5-brings-nvidia-vera-rubin-ga-support/)

对推理系统团队，最有价值的问题是：**哪一层获得了新能力，原有的哪些执行假设因此需要重新验证？** 把这些变化笼统归结为“升级 CUDA 就更快”，会漏掉软件栈中真正决定收益和风险的条件。

本文依据 CUDA 13.5 发布资料、查阅时的官方接口文档，以及 CCCL v3.5.0 固定版本源码。下面的工程评估框架属于本文分析，不是 NVIDIA 已测得的业务收益；本文没有在 Rubin 或其他 GPU 上运行性能实验。

## 一、先拆清四层“支持”，别把兼容下限当功能下限

CUDA 13.5 对应的驱动分支是 R620。发布说明明确区分：既有 CUDA 13.x 应用可在满足小版本兼容条件的 R580 及以上驱动运行；13.5 新功能和新启用平台则需要支持它们的 R620 或更新驱动。另外，Toolkit 早就不再默认捆绑驱动安装了，Linux 从 13.4 开始，Windows 从 13.1 开始。[驱动兼容说明](https://docs.nvidia.com/cuda/cuda-toolkit-release-notes/index.html#cuda-driver)

这里应当分开管理四个问题：

1. 平台支持：目标 GPU、操作系统和驱动组合在不在支持列表里。
2. 程序可运行：编译产物能否被当前驱动加载，既有接口满不满足兼容条件。
3. 功能可用：新 API、通信方式或编译路径所需的硬件和驱动门槛够不够。
4. 工作负载获益：应用实际走到哪条实现，目标请求分布下的成本和时延有没有真降下来。

一层过了，只说明满足了这一层的条件。容器里装对了 Toolkit，新功能能不能开还得看宿主机驱动；程序跑起来了，目标算子走了哪条路径也得查运行记录。生产验收至少要把宿主驱动、GPU 架构、关键库版本、编译目标和实际执行路径一起落下来，别只留一个镜像标签。

还要区分“新版本的组成部分”和“当天首次公开的技术”。组件时间线也值得分清：文章里一起介绍的 CCCL 3.5.0 实际发于 10 月 7 日，cuda.core 1.2.0 的版本说明标注 9 月 2 日。它们适合放进 CUDA 13.5 的整体升级评估，但不能重新包装成 11 月 4 日才出现的独立成果。[CCCL 发布记录](https://github.com/NVIDIA/cccl/releases/tag/v3.5.0)、[cuda.core 版本记录](https://nvidia.github.io/cuda-python/cuda-core/1.2.0/release/1.2.0-notes.html)

## 二、资源管理：保底多少、能借多少、何时收回，是三件不同的事

GPU 共享不只是把若干进程放在同一张卡上。在线推理、离线评估与后台任务通常具有不同的到达模式，资源分配同时要考虑最低服务能力和闲置容量利用率。

CUDA 13.5 的 locality-domain 分区给了两个选项：等量 SM，或者把域内额外的 SM 也包含进来。后一种方式提高可分配资源的覆盖度，但各域的 SM 数可能不同，需要查询实际分区容量后安排工作。[Runtime 资源接口](https://docs.nvidia.com/cuda/cuda-runtime-api/cuda_runtime_api/group__CUDART__EXECUTION__CONTEXT.html)

**本文分析：** 等量分区更容易做对称调度；不等量分区则要求调度器理解容量差别。如果仍给每个分区固定等量任务，最慢分区可能决定整批完成时间。增加可用 SM 是资源条件变化，不是同步任务自动加速的证明。

MPS v3 需要显式选择协议版本 3，v2 仍是默认接口；升级 Toolkit 不等于已经启用 v3。[启用条件](https://docs.nvidia.com/deploy/mps/latest/mpsv3-interface.html#enabling-mps-v3)

MPS v3 又提供了两种不同的调节方式：

- 时间片权重调整每个 server 的计算时间片长度，不保证相同百分比的 GPU 利用率。
- 静态 SM 分区可配置借用容量与出借容量；允许出借的分区必须**没有挂接客户端**，不是“客户端还在但暂时不忙”就能出借。借用和出借分别控制，默认关闭。

这些条件来自 [MPS v3 接口文档](https://docs.nvidia.com/deploy/mps/latest/mpsv3-interface.html#sm-partition-load-balancing)。因此，“设置 50% 权重”不应直接被运维系统解释成“买到了半张卡的确定吞吐”，而“可共享分区”也不能替代严格的独占容量承诺。

部署时还有两项不能省略的约束：**同一 server 的 locality domains 与静态 SM 分区互斥**；时间片设置也不是任意在线热调。全局 `compute-policy` 必须在创建任何 server 前设定，只要仍有 server 条目就不能修改。每个 server 的 `timeslice-pct` 只能在启动前，或没有任何挂接客户端时修改；任一 namespace 仍有客户端时，更新会被拒绝。[分区互斥条件](https://docs.nvidia.com/deploy/mps/latest/mpsv3-interface.html#locality-domains)、[设置变更条件](https://docs.nvidia.com/deploy/mps/latest/mpsv3-interface.html#changing-settings)

一个更有解释力的测试是让后台任务先使用额外容量，再让在线流量到来，观察回收过程中的尾延迟，而非只测两个服务稳定运行时的平均吞吐。客户端退出重连、批量突增、通信密集与计算密集任务混跑也都要测到。**弹性收益通常发生在负载变化时，风险也应在负载变化时测。**

## 三、Tile 跨卡与 SIMT 互操作：融合边界前移了，部署门槛没变

CUDA Tile 的跨 GPU 内存访问区分单播和多播：单播依赖参与卡之间的 NVLink 连接；多播还要求支持 NVLink SHARP 的 NVSwitch fabric。内存映射和指针建立必须在内核启动前完成。[Tile 跨 GPU 模型](https://docs.nvidia.com/cuda/tile-ir/latest/sections/prog_model.html#multi-gpu-communication)

这为把计算与跨卡操作放进更连续的执行路径提供了条件。其潜在收益，是减少阶段之间的启动、落回全局内存和调度交接。它不会消除数据传输量，也不会自动使任意 PCIe 多卡或跨机网络获得相同能力。

从算法设计看，融合有两面：生产者能更早把数据交给消费者，但它们的进度也会更紧密地相互依赖。做对照时，我会固定相同的拓扑、数值语义和工作量，把通信等待、资源占用和端到端完成时间分开记。一个更少启动次数的内核，如果占用更多寄存器或使慢参与者拖住其他 GPU，并不必然更快。这是性能分析假设，仍需实测。

另一项变化是 Tile 内调用 SIMT 库函数的预览支持。它目前限于受支持 NVIDIA 库提供的函数，不支持任意用户自定义 device 函数；相关 bytecode 不能直接交给 driver JIT，需经相应工具与 tile 库编译链接为 cubin。官方也写明：13.5 的这类预览字节码和 13.6 等后续版本不兼容，配套库独立发布，可能晚于 Toolkit。[互操作限制与兼容性](https://docs.nvidia.com/cuda/tile-ir/latest/sections/prog_model.html#simt-interoperability)

因此，Rubin 的 GA 与 Tile-SIMT 的 preview 是两个不同成熟度层级。更稳妥的落地方式是挑一个对照基线清晰的算子试点，把工具链和库版本一起冻结，保留原有路径。把预览接口当成长期稳定的插件 ABI，今天的优化成本很容易变成下次升级的迁移债。

## 四、GPU 驻留控制量：省掉一次主机往返，形状上界还得照管

CCCL 3.5 的 `cuda::args::deferred` 允许归约操作直接读取设备内存里的元素数。比如上一步筛选算出有效元素个数，下一步归约直接接手，省去了先把这个数传回 CPU 的动作；已捕获的图在不同 replay 里可以直接读不同数量，不必为此更新或重捕图。[CCCL 3.5 发布说明](https://github.com/NVIDIA/cccl/releases/tag/v3.5.0)

它瞄准的是推理流水线里常见的控制依赖：GPU 已经算出了下一步需要多少工作，CPU 却还得等结果、拼参数、再发回来。对于每个阶段都很短的流水线，这次往返可能比算术本身更显眼。

但“数量可以动态变化”不等于“图可以容纳无限形状”。缓冲区容量、参数上界、算法可接受范围仍然存在。一个实用的设计是把**已分配容量**与**本轮有效长度**分开：容量按可证明的上界准备，执行时只处理有效部分，并对越界显式处理。

评估对象也要覆盖整条流水线。假如省下了一次主机同步，却为了统一上界而分配过大的临时区，导致可并发请求变少，局部优化可能被系统级损失抵消。CPU 等待、GPU 空隙、临时存储峰值和目标并发下的完成时延，这四个数得放一块看。

## 五、Batched Top-K 的硬约束，决定它能不能进采样路径

官方发布解读把批量 Top-K 和 token 选择、稀疏注意力挂在一起，但光看应用标签没用，真正决定选型的是 API 约束。

固定到 CCCL v3.5.0 的 `DeviceBatchedTopK`，其公开 API 文档将初始适用范围限定为一个 thread block 可处理的小 segment，需要编译期可知的大小上界，并受 shared memory 容量约束。接口检查还要求调用方显式接受非确定、无排序输出，tie-break 也不保证固定次序。[v3.5.0 API 文档与接口检查](https://github.com/NVIDIA/cccl/blob/v3.5.0/cub/cub/device/device_batched_topk.cuh)

这意味着，面向更大候选空间时，不能不检查形状就把旧 Top-K 调用机械替换成这个 API。可能需要分段候选选择再合并，也可能适合保留其他实现；这些属于调用方设计，而非该 API 已经替用户完成的工作。

动手替换前，我会把三个性质拆开验：选出的集合正不正确、相同分数怎么打破平局、输出有没有排序。对于只需要无序候选集合的后续算子，后一项可能不重要；对于依赖固定排列或确定平局规则的采样与测试流程，它就可能改变结果。性能回归与行为回归不能共用一张“通过”标签。

同一版 `DeviceScan` 提供浮点求和的逐次可复现模式，保证范围是相同 GPU、相同输入和相同构建配置。它不等价于跨 GPU 型号一致，更不能被外推为整个模型输出确定。[CCCL 确定性说明](https://github.com/NVIDIA/cccl/releases/tag/v3.5.0)

## 六、Python 封装有自己的契约，别拿底层 C API 当依据

本次 CUDA 发布文章同时介绍原生 batched 1D copy 的图捕获支持，以及 Python `copy_batch()`。两项放一起看，很容易顺手以为 Python 封装也自动支持相同用法。

实际查阅 **cuda.core 1.2.0** 的版本说明，其 `copy_batch()` 明确拒绝 graph capture，批内复制也不能相互 alias。它的 PDL 接口要求 compute capability 9.0 及以上。这些都是 Python 包本身的条件，不能由 Toolkit 版本号替代。[cuda.core 1.2.0 说明](https://nvidia.github.io/cuda-python/cuda-core/1.2.0/release/1.2.0-notes.html)

软件栈上下层同名能力之间，经常隔着版本和语义适配。对图执行相关功能，最小验证应覆盖应用实际调用的封装，而不是用一个 C++ 示例通过，就宣布 Python 服务已支持。包版本、bindings、驱动、默认 stream、缓冲区生命周期和 capture 状态，都要收进可复现环境记录里。

## 七、按瓶颈挑评估项，别被版本号推着升级

这一版更适合按瓶颈选择评估项目：

- 宿主调度空隙明显：先验证 GPU 驻留控制量、图复用和批量操作，盯实际请求延迟。
- 跨卡阶段切换昂贵：挑一个通信与计算能连续组织的算子，核对完拓扑，再跑融合与未融合对照。
- 共享 GPU 利用率低：给弹性容量补上回收和尾延迟测试，别把平均吞吐当作服务保障。
- 在维护自定义 Top-K 或 scan：把形状、排序、平局和数值重复性要求对整齐，再谈替换。

验收时先留一个可回退的旧环境，优先做输出与错误路径回归，再做性能对照。写自定义 Tile 内核的团队尤其要注意，发行说明仍列有循环携带 load 结果、某些大尺寸索引等已知问题，可能引发错误结果或误编译。使用了相关构造时，需要针对性测试，不能仅因编译成功就放行。[CUDA 13.5 已知问题](https://docs.nvidia.com/cuda/cuda-toolkit-release-notes/index.html#known-issues)

CUDA 13.5 展示的是一条清楚的工程方向：让资源分配更可控，让通信与计算结合得更紧，让动态执行少依赖主机往返。它没有把性能工程变成一键升级。**越多控制权下沉到运行时、编译器和设备端，应用越需要把拓扑、形状、数值与生命周期约束写进自己的验收标准。**

## 资料范围与未验证部分

查阅截至北京时间 2026 年 11 月 5 日。本文以新公开的 CUDA 13.5 官方文章为入口，辅以相关版本与接口资料；旧版独立组件的日期已单独说明。CCCL 代码链接固定到 v3.5.0；带 `latest` 的 NVIDIA 文档会继续更新，复现时应保存相应版本。

本文未实测 Rubin、MPS 混部、Tile 跨卡融合或各 Python/C++ 组合，也未验证上述改动对具体模型的吞吐、尾延迟和成本收益。本文给出的是带边界的评估路径，不是生产容量或兼容性承诺。
