---
title: "Skydive 为什么能在你说完前动手？拆解 OpenAI 的实时桌面闭环"
date: 2026-12-20T12:25:00+08:00
summary: "同一个 GPT-6.1 Terra，为什么点击响应快了 17–26 倍，完整任务却只快约 5.5 倍？拆开实时桌面链路、950DT 容量账与开源替代路线。"
last_modified_at: '2026-12-26'
section: explainer
label: "深度洞察"
tags: [实时推理, 电脑操作, 系统架构]
demo: false
sources:
  - title: "OpenAI 发布与实测"
    url: "https://openai.com/index/meet-skydive/"
  - title: "Terra 系统卡"
    url: "https://deploymentsafety.openai.com/gpt-6-1-terra/skydive"
  - title: "OSWorld 2.1"
    url: "https://osworld-v2.xlang.ai/"
  - title: "客户端帮助"
    url: "https://help.openai.com/en/articles/20001745-using-skydive-on-mac-and-windows"
editorial_version: v2
---


Skydive 不是一套新的模型权重。OpenAI 做的是把 **GPT‑6.1 Terra** 放进一个实时桌面控制闭环：屏幕画面、语音、推理和鼠标操作不再轮流排队。只换了运行方式，局部点击响应就快了 17–26 倍；但放到完整桌面任务上，提速约 5.5 倍。两个数字差这么多，瓶颈在哪一拆就清楚。

## 实际效果：反应快了，任务耗时被别的环节拖住

| 对比项目 | 官方数据 | 怎么理解 |
|---|---:|---|
| 屏幕出现新信息 → 做出对应点击 | Default 17×，Fastest 26× | 对比旧版 ChatGPT 电脑操作（同款 Terra Fast 档），衡量的是交互延迟，不是 token/s |
| OSWorld 2.1 桌面任务耗时 | 约 11 → 2 分钟；准确率相近 | 约 5.5×，省掉约 82% 时间；未给出 P95/P99 尾延迟 |
| 人类参考用时 | 中位数约 1.6 小时 | 背景参照，不是同熟练度用户的严格对照 |
| Pro 500 共享额度全砸在 Skydive 上 | Default 约 25 小时/周，Fastest 约 2.7 小时/周 | 额度消耗比约 9.3×，反映的是配额口径 |

数据来自 [OpenAI 发布页](https://openai.com/index/meet-skydive/)和 [OSWorld 2.1](https://osworld-v2.xlang.ai/)，属于厂商披露。

这套模式最适合**人在旁边看着、动作密集、改完马上能确认**的场景，比如在副本表格里调格式，或者让它边指边教你用修图软件。你可以随时打断、抢回鼠标，不必等它跑完一整轮。导出渲染、慢网页、登录、审批流程则是另一回事：模型点得再快，等待时间也省不下来。长链路任务要重点盯误点恢复。连点 300 下再快，最后结果不对也是白做。

## 从轮询截图到实时闭环

![桌面控制闭环]({{ '/assets/skydive-realtime-desktop-inference.svg' | relative_url }})

上图按[发布页](https://openai.com/index/meet-skydive/)和[系统卡](https://deploymentsafety.openai.com/gpt-6-1-terra/skydive)画出了逻辑链路（并非其内部部署拓扑）。老做法是“截一张图 → 上传 → 思考 → 执行 → 再截图”；Skydive 改成一边执行动作一边持续接收画面，语音也直接按音频 token 流式喂进去，不用等用户整句话说完再交转写稿。输出除了文字，还有鼠键动作和屏幕标注叠加层。具体的动作协议、图像切片和采样帧率，OpenAI 都没有公开。

安全检查仍然放在动作放行之前。系统卡披露了同步运行的“快筛 + 升级复核”两级检查，遇到高风险操作会停下来等用户确认。用户动鼠标拥有最高优先级，随时可以接管，但已经发出去的动作不会自动撤销。隐私方面，OpenAI 称不保存原始屏幕图像、视频和麦克风音频；触发安全标记时，可能保留转写文本、屏幕文字摘要和动作记录。这和“全本地处理”是两码事。

## 模型体量、算力与带宽账

公开资料只确认底层是 **GPT‑6.1 Terra**，参数量、Dense 还是 MoE、量化精度、卡型和并行策略全没披露。同一个模型换套框架就能快 17–26 倍，这本身就说明靠延迟反推参数量行不通。[Terra API 文档](https://developers.openai.com/api/docs/models/gpt-6.1-terra)写的是 1,050,000 上下文、128,000 最大输出，支持文本和图像输入，不支持音视频——那是普通 API 规格，不等于 Skydive 流式会话的能力边界。

想自己搭类似的实时系统，可以先用下面四笔账摸底：

- **权重显存**：假设总参 100B / 300B / 1T，按 1 字节/参估算裸权重约占 100 / 300 / 1,000 GB（2 字节翻倍）。用 192 GB HBM 的卡，光装权重就至少要 1 / 2 / 6 张，KV、视觉编码工作区、量化缩放因子和冗余还没算。如果是 MoE，活参决定单 token 计算量，总参依然决定常驻显存和路由开销。
- **输入带宽**：1080p RGB8 原始帧约 6.22 MB/帧；5 fps 就是 31.1 MB/s/路，100 路合计 3.11 GB/s。客户端先压到 2 Mb/s/路的话，100 路上行只要约 200 Mb/s（解压后的内存流量另算）。16 kHz / 16-bit 单声道 PCM 只有 256 kb/s，音频的难点在低抖动、不卡顿，而不在字节数。
- **会话状态**：按 5 fps、每帧 256 个视觉 token，单路视频就是 1,280 token/s，1 分钟 76,800 token，5 分钟 384,000 token。套一个标准 GQA 参考结构（64 层、8 个 KV 头、head dim 128、BF16、K+V），每 token 约 256 KiB，1 分钟历史就要 18.75 GiB/路。不做历史压缩或滑窗，只按权重算并发会严重偏乐观。
- **端到端时延**：目标如果是屏幕变化到动手控制在 300 ms 内，固定 5 fps 采样光等下一帧最多就要 200 ms（平均 100 ms），留给网络、排队、推理、安全检查和动作注入的时间很紧。再按阿姆达尔定律：慢网页占一半耗时，另一半哪怕快 17 倍，总耗时也只快约 1.89×。

放到 100 路规模：每路都留满上面 1 分钟的状态，光 KV 就约 1.83 TiB；压到 64K 上下文，按同一结构也要 16 GiB/路。算力用 `2 × 活参 × 每秒进主干的 token 数` 粗估线性层：40B 活参、100 路每路吃满 1,280 视觉 token/s，光线性层就约 10.24 PFLOP/s。所以“持续采视频”绝不等于“每帧都完整过主干”——真正决定成本的，是到底有多少画面变化真的进了模型。

## 已确认的做法与工程候选

能坐实的只有三件事：OpenAI 改了音视频流式输入链路，重写了桌面连接与控制软件，上了同步的两级安全检查。

至于具体怎么省算力，以下属于合理的工程方向（官方未证实）：对没变化的画面做便宜跳过、只对变化区域保留高分辨率、让新输入/急停动作抢占队列、复用活跃会话的编码与历史状态、把视觉编码和动作生成拆开部署、按截止时间做小批调度。每一项的反例都好测：裁剪太狠会漏弹窗，压缩太狠看不清小字，动作过期会点到已经移动的控件，阶段拆分可能多出排队和传输开销。

验收时，建议按网络条件（本地/慢网）、多屏/高 DPI、只听/高频点击、普通/需审批分组测试，核心指标只看这几个：**首个正确生效动作的耗时、屏变到反馈的 P50/P95/P99、接管后有无残留误动作、误点重试率，以及时延预算内能稳定完成多少合格任务。**

## 按 950DT 公开规格算一遍：100 路视频先卡在哪

结论：**100 路压缩视频根本用不到 100G 网卡。把规格顶高的只有两件事：跨机搬运解码后的裸帧，或者把每一帧都变成长上下文里的几百个 token。**

以 100 路 1080p30、2 Mb/s/路为例，压缩入口只有 **0.20 Gb/s**；CPU 软解加抽帧预算 **32–65 个物理核**；抽 5 fps 后走本机 PCIe 搬 NV12，带宽仅 **1.56 GB/s**。可一旦每帧变成 256 个视觉 token，主干每秒就多出 **12.8 万 token**，新增视频侧算力要 **3.52–3.92 PFLOP/s**；只保留 10 秒，视觉 KV 也要 **39–313 GiB**。

*说明：以下均基于公开参数做条件推算，不代表 Skydive 内部实现或昇腾 950DT 整机实测。[昇腾 950 NPU 架构白皮书表 3-1](https://public-download.obs.cn-east-2.myhuaweicloud.com/ascend/%E6%98%87%E8%85%BE950%20NPU%E6%9E%B6%E6%9E%84%E7%99%BD%E7%9A%AE%E4%B9%A6.pdf#page=13)列出 96/144 GB 显存、4 TB/s 片上带宽、BF16 Cube 378/432/486 TFLOP/s、最高 PCIe 5.0 ×16 及可复用 UBoE 端口；下文取 **432 TFLOP/s** 和 **96 GB**（[华为云 A5 文档](https://support.huaweicloud.com/resmgmt-modelarts/resmgmt-a5_0002.html)公开列有 96 GB 形态）作算术基准。外网、PCIe、片上内存和 UBoE 是各自独立的通路；网络一律按单向计，GB/s 用十进制，KV 用 GiB。*

```text
客户端：1080p30 压缩流
  → 普通以太网入口 → Host：解包 / 解码全部依赖帧 → 变化检测 / 选最新帧
  → 本机 PCIe H2D → NPU：视觉编码 → 追加主干 Prefill → KV → 生成动作
  → 可选跨主机边界：优先传压缩流；确需角色拆分时再传裸帧或 KV
```

### 网卡与 H2D：先定在哪一侧解码

1080p（1,920×1,080）单帧未对齐体积：NV12（8-bit 4:2:0）约 **3.11 MB**，RGB8 约 **6.22 MB**；在 Host 侧先缩放到 **448×448 RGB FP16**，紧密张量只有 **1.20 MB/帧**。下表的规划值按 **20% 流量余量、60% 目标端口占用**（即平均载荷 ×2）估算：

| 数据路径（100 路合计） | 有效载荷 | 配置建议 |
|---|---:|---|
| 入口收 2 Mb/s/路压缩流 | 0.20 Gb/s | 规划 0.40 Gb/s；独立入口 10/25GbE 绰绰有余，没必要上 RoCE |
| 同机 CPU 解码，抽 5 fps 后走 H2D | NV12 **1.56 GB/s**；RGB8 **3.11 GB/s**；448² FP16 **0.60 GB/s** | 三选一。单看视频输入吃不满一条 ×16，重点查共享 PCIe、NUMA 和 H2D P95 |
| 远端解码，抽 5 fps 后裸帧跨机传输 | NV12 **12.44 Gb/s**；RGB8 **24.88 Gb/s** | 规划 **24.9 / 49.8 Gb/s**；25G/50G 几乎踩线，建议测 **50G/100G** 或改回同机解码 |
| 不抽帧，30 fps 裸帧全送推理侧 | NV12 / RGB8 **9.33 / 18.66 GB/s** | 跨机即 **74.65 / 149.30 Gb/s** 载荷（规划 **149 / 299 Gb/s**），这才需要 **200G/400G**；同机则只走 H2D |

[PCI-SIG](https://pcisig.com/sites/default/files/files/PCI-SIG-Seamless_Transition_to_PCIe_5.0_in_System_Implementations_FINAL.pdf#page=6) 给出的 Gen5 ×16 单向理论带宽约 **63 GB/s**。平均带宽不高，突发同步照样伤人：假设单根口有效 H2D 为 **35–50 GB/s**，100 路同时吐出一帧 NV12 就是 **311 MB**，光拷贝要 **6–9 ms**；如果串行走一条 50GbE 链路，线速下也要约 **50 ms**。工程上建议错开抽帧相位，每路只留最新的待处理帧，预分配 pinned ring buffer，并把 NIC/CPU/NPU 绑在同一个 NUMA 节点上。

做 P/D 分离的话，跨机传 KV 要单独算。同一份新视觉 KV 只传一次、不复制，100 路持续流量在 **32 KiB/token** 下是 **33.6 Gb/s** 载荷（规划 **67.1 Gb/s**）；到 **256 KiB/token** 就是 **268.4 / 536.9 Gb/s**，单张 400G 口扛不住。

### CPU：模型只看 5 fps，不等于 H.264 可以只解 5 fps

带帧间参考的 H.264 通常得先解完整条依赖链，再挑最新帧送进模型。按 100×30 = **3,000 解码帧/s**、500 选中帧/s 计算：假设单物理核解 **80–160 fps**，选中帧另需 **0.5–2 ms·核/帧**预处理，媒体线程目标占用 60%，则 `(3000 ÷ 单核fps + 500 × 预处理核秒) ÷ 0.6` 约等于 **32–65 个物理核**，安全复核、RPC/加密和重试另算。[公开单线程 FFmpeg 测试](https://github.com/go-avkit/decode/issues/2)可以用来定测试方法，落到目标服务器上还是要拿真实桌面流测 p95、RSS 和关键帧突发。起步阶段我会按 **48–80 物理核/100 路**预留。

顺便避个坑：白皮书里写的 **VPC 2,880/5,760 fps@1080p** 和 **JPEGD 4,096 fps@1080p**，分别是预处理和静态图片解码能力，不是 H.264/H.265 实时解码。[CANN 文档](https://www.hiascend.com/document/detail/en/CANNCommunityEdition/910/acce/dvpp/aclpythondevg_01_0492.html)在 950DT 条目下明确写的是 JPEGD 通道，目标 SKU 没验实前别把软解核扣掉。如果客户端改为按变化发独立 JPEG（假设 50–150 KB/张、500 张/s，载荷 **25–75 MB/s**），倒是可以试 JPEGD+VPC，只是要重新验小字清晰度和多路并发表现。

### NPU 算力与 KV：真正烧钱的是每秒新增的视觉 token

用一组示例主干做敏感度分析：**每视觉 token 8B 活参、40 层、查询头总宽 4,096、有效注意上下文 16,384（含文本和视频），视觉编码器 0.2–1.0 TFLOP/帧**。KV 保留 10 秒，分 **32 KiB/token**（紧凑布局）和 **256 KiB/token**（较大参考布局）两档：

| 进模型的档位 | 100 路视觉 token/s | 仅主干线性层 | 10 秒额外 KV（32 / 256 KiB） |
|---|---:|---:|---:|
| 变化触发等效 2 fps × 128 token | 25,600 | 0.41 PFLOP/s | 7.8 / 62.5 GiB |
| 基准 5 fps × 256 token | 128,000 | 2.05 PFLOP/s | 39.1 / 312.5 GiB |
| 高频 15 fps × 512 token | 768,000 | 12.29 PFLOP/s | 234.4 / 1,875 GiB |

设 `R = 会话数 × 视觉帧率 × 每帧 token`，线性层约 `2 × 活参 × R`，注意力 QK/AV 约 `4 × 层数 × 查询总宽 × 有效上下文 × R`。按基准档拆开：

- **纯算力**：主干线性层 **2.05 PFLOP/s** + 注意力 **1.37 PFLOP/s** + 视觉编码 **0.10–0.50 PFLOP/s** = **3.52–3.92 PFLOP/s**。按单卡 432 TFLOP/s、**40%** 利用率折算，纯算术约需 **21–23 张卡**，文本任务、MoE 通信和调度另算。一台 8 卡机理论上只够撑 **35–39 路**新增视频算力，小规模试点建议压在 **25–30 路/8 卡**。
- **KV 显存**：256 KiB/token 档下，即便 8 卡理想均分，基准 10 秒也要 **39.1 GiB/卡**。保留时间拉到 60 秒，KV 直接涨到 **234.4 / 1,875 GiB**；高频档 10 秒内就超出 16K 有效窗口，必须做截断、摘要或外置。
- **解码期开销**：假设 100 路各以 20 tok/s 生成文本，回看基准 10 秒留下的 12,800 个视觉位置，会多出约 **16.8 TFLOP/s** 注意力算量；如果每步都从 HBM 全量读一遍、没有复用，逻辑读带宽是 `2,000 × 12,800 × 每 token KV 字节`，集群合计约 **0.84 / 6.71 TB/s**。

所以最该先测的不是 400G 网卡，而是**在保证操作精度的前提下，最少要看多少画面**。把 2/5 fps 固定采样、变化触发补帧、固定高频三组放在同一批桌面任务（弹窗、滚动小字、缩放、过期帧）上跑，对比屏变→正确动作的 P95/P99、误点率和单机合格交付数。

## 用 DeepSeek 1214 搭一个开源替代原型

一句话：**1214 能顶替“看画面、决定下一步”的大脑，Skydive 那套连续音视频和低延迟桌面控制栈还得自己补。**

[DeepSeek 发布页](https://api-docs.deepseek.com/news/news261214/)确认 `deepseek-flash` 指向 1214。[图像指南](https://api-docs.deepseek.com/guides/vision/)和 [Responses 文档](https://api-docs.deepseek.com/api/create-response/)支持 `image_url`、`input_image`、在工具结果里回传截图，以及客户端函数调用；开源权重的[编码器说明](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/main/encoding/README.md)也支持图像与工具交错。但它仍然是离散图像请求接口，不是连续视频流 + 原生音频 token。官方公布的 OSWorld 2.1 成绩 83.3%* 来自 82 道不联网任务的离线子集，和 Skydive 的端到端实时性不是同一套东西。

- **Windows 上最快的起步方式**：直接用官方开源的 [DeepSeek Harness（DSH）](https://github.com/deepseek-ai/deepseek-harness)。[官方指南](https://api-docs.deepseek.com/guides/computer_use/)确认 1214 能在 DSH 里看窗口、发起点击/输入/滚动请求，支持 Windows 11 x64 和 macOS 14+（不支持 WSL）。先放在隔离 VM 里的单个演示应用上跑，只给这个应用授权。想自己写捕获层，Windows 上用 [Graphics Capture 系统选择器](https://learn.microsoft.com/en-us/windows/apps/develop/media-authoring-processing/screen-capture)。
- **最小可行原型**：别一上来就接管整个桌面，先做一个“副本表格助手”。在断网、无凭证、无主机挂载的测试 VM 里，用 [whisper.cpp 流式示例](https://github.com/ggml-org/whisper.cpp/tree/master/examples/stream)做本地按键说话转写，用户确认文本后才授权执行；Linux 上用 [XDG ScreenCast](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.ScreenCast.html) 只采演示窗口，配合 [RemoteDesktop portal](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.RemoteDesktop.html) 执行可逆操作。本地代理负责校验窗口、快照新鲜度、目标区域和白名单；默认只做标注，点击单独开启；串行执行，画面一变就重新观察；按下停止立即撤销授权并丢弃未提交的动作。

```text
按键说话 → 本地 ASR → 已确认文本 ┐
隔离窗口 → 经同意取最新截图 ───┼→ 1214 → 一个提议动作 → 本地校验/预览 → 受控执行
用户停止 ─────────────────────────────────────────────→ 取消未提交动作
隔离窗口状态改变 ←─────────────────────────────── 执行后复验
```

验证阶段可以先让受限宿主转发合成测试图到官方 API；真要全本地部署，按[官方模型卡](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214)的 SGLang 路线对齐版本和视觉/工具组合。[权重索引](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/main/model.safetensors.index.json)显示模型张量约 510 GB（475 GiB），再加上视觉、KV 和并发余量，绝不是普通笔记本能扛下来的配置。先对比“截图+文字”“截图+本地语音”“变化触发截图”三组的正确动作延迟 P95、完成率和单次成功成本，跑通之后再去追 Skydive 的尾延迟和打断体验。

截至 2026 年 12 月 20 日，[发布页](https://openai.com/index/meet-skydive/)显示 Skydive 已于 12 月 18 日上线 Windows；[帮助中心](https://help.openai.com/en/articles/20001745-using-skydive-on-mac-and-windows)列出了 Mac/Windows 的权限、地区和套餐限制，符合条件的 Plus/Business Standard 用户可分批获得节日试用。
