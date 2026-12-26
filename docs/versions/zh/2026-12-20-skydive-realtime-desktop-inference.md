---
title: "Skydive 为什么能在你说完前动手？拆解 OpenAI 的实时桌面闭环"
date: 2026-12-20T12:25:00+08:00
summary: "同一个 GPT-6.1 Terra，为什么点击响应快了 17–26 倍，完整任务却只快约 5.5 倍？拆开实时桌面链路、950DT 容量账与开源替代路线。"
last_modified_at: "2026-12-20"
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
layout: post
lang: zh-CN
version_of: /2026/12/20/skydive-realtime-desktop-inference/
permalink: /2026/12/20/skydive-realtime-desktop-inference/v1/
alternate: /en/2026/12/20/skydive-realtime-desktop-inference/v1/
---

Skydive 并不是 OpenAI 新发的一套模型权重。它做的是把 **GPT‑6.1 Terra** 塞进一套实时桌面控制闭环里——屏幕画面、语音、推理和鼠标操作不再轮流排队等对方。光换运行方式，OpenAI 给出的局部点击响应就快了 17–26 倍，不过拉到完整桌面任务上，提速约 5.5 倍。这两个数字差得挺远，拆开看才明白瓶颈在哪。

## 实际效果：反应快了，但任务耗时受别的环节拖累

| 对比项目 | 官方数据 | 怎么理解 |
|---|---:|---|
| 屏幕出现新信息 → 做出对应点击 | Default 17×，Fastest 26× | 对比旧版 ChatGPT 电脑操作（同款 Terra Fast 档），衡量的是交互延迟，不是 token/s |
| OSWorld 2.1 桌面任务耗时 | 约 11 → 2 分钟；准确率相近 | 约 5.5×，省掉约 82% 时间；未给出 P95/P99 尾延迟 |
| 人类参考用时 | 中位数约 1.6 小时 | 背景参照，不是同熟练度用户的严格对照 |
| Pro 500 共享额度全砸在 Skydive 上 | Default 约 25 小时/周，Fastest 约 2.7 小时/周 | 额度消耗比约 9.3×，反映的是配额口径 |

数据来自 [OpenAI 发布页](https://openai.com/index/meet-skydive/)和 [OSWorld 2.1](https://osworld-v2.xlang.ai/)，均属厂商披露，本文未做独立复测。

最适合这套模式的是**人在旁边看着、动作密集、改完立刻能确认**的场景，比如在副本表格里调格式，或者让它边指边教修图软件。你可以随时打断、抢回鼠标，不用等它跑完一整轮。但要是碰到导出渲染、慢网页、登录或审批流程，模型点得再快也缩不了等待时间。长链路任务里更要盯紧误点恢复——否则连点 300 下很快，最后交不出对的结果也是白搭。

## 从轮询截图改成实时闭环

![桌面控制闭环]({{ '/assets/skydive-realtime-desktop-inference.svg' | relative_url }})

上图按[发布页](https://openai.com/index/meet-skydive/)和[系统卡](https://deploymentsafety.openai.com/gpt-6-1-terra/skydive)画出了逻辑链路（并非其内部部署拓扑）。老做法是“截一张图 → 上传 → 思考 → 执行 → 再截图”；Skydive 改成一边执行动作一边持续接收画面，语音也直接按音频 token 流式喂进去，不用等用户整句话说完再交转写稿。输出除了文字，还有鼠键动作和屏幕标注叠加层。具体的动作协议、图像切片和采样帧率，OpenAI 都没有公开。

安全检查依然卡在动作放行之前。系统卡披露了同步运行的“快筛 + 升级复核”两级检查，遇到高风险操作会停下来等用户确认。用户动鼠标有最高优先级，能随时接管，不过已经发出去的动作没法自动撤销。隐私方面，OpenAI 称不保存原始屏幕图像、视频和麦克风音频；但如果触发安全标记，可能会保留转写文本、屏幕文字摘要和动作记录。这跟“全本地处理”是两码事。

## 模型体量与算力、带宽账

公开资料只确认底层是 **GPT‑6.1 Terra**，参数量、Dense 还是 MoE、量化精度、卡型和并行策略全没披露。同一模型换套框架就能快出 17–26 倍，正好说明没法靠延迟反推参数。[Terra API 文档](https://developers.openai.com/api/docs/models/gpt-6.1-terra)写的是 1,050,000 上下文、128,000 最大输出，支持文本和图像输入，不支持音视频——那是普通 API 规格，不等于 Skydive 流式会话的能力边界。

如果自己想搭一套类似的实时系统，可以用下面四笔条件账摸个底：

- **权重显存**：假设总参 100B / 300B / 1T，按 1 字节/参估算裸权重约占 100 / 300 / 1,000 GB（2 字节翻倍）。放在 192 GB HBM 的卡上，光装权重至少需要 1 / 2 / 6 张卡，还没算 KV、视觉编码工作区、量化缩放因子和冗余。若为 MoE，活参决定单 token 计算量，总参仍决定常驻显存和路由开销。
- **输入带宽**：1080p RGB8 原始帧约 6.22 MB/帧；5 fps 就是 31.1 MB/s/路，100 路合计 3.11 GB/s。若客户端先压到 2 Mb/s/路，100 路上行带宽只要约 200 Mb/s（解压后的内存流量另计）。16 kHz / 16-bit 单声道 PCM 只有 256 kb/s，真正要紧的是低抖动、不卡顿。
- **会话状态**：按 5 fps、每帧 256 个视觉 token 算，单路视频就是 1,280 token/s，1 分钟 76,800 token，5 分钟 384,000 token。套一个标准 GQA 参考结构（64 层、8 个 KV 头、head dim 128、BF16、K+V），每 token 约 256 KiB，光 1 分钟历史就吃掉 18.75 GiB/路。可见不做历史压缩或滑窗，光靠权重算并发完全不准。
- **端到端时延**：如果目标是从屏变到动手压在 300 ms 内，固定 5 fps 采样光等下一帧最多就要 200 ms（平均 100 ms），留给网络、排队、推理、安全检查和动作注入的时间很紧。而且按阿姆达尔定律，如果慢网页占了一半耗时，另一半哪怕快 17 倍，总耗时也只快约 1.89×。

拉到 100 路规模感受一下：如果每路都留满上面的 1 分钟状态，光 KV 就要约 1.83 TiB；就算压到 64K 上下文，按同一结构也要 16 GiB/路。算力上，用 `2 × 活参 × 每秒进主干的 token 数` 粗估线性层，若 40B 活参、100 路每路完整吃满 1,280 视觉 token/s，光线性层就要约 10.24 PFLOP/s。所以“持续采视频”绝不等于“每帧都完整过主干”——真正决定成本的，是到底有多少画面变化真的进了模型。

## 哪些做法已经确认，哪些只是工程候选

目前能坐实的只有三件事：OpenAI 改了音视频流式输入链路、重写了桌面连接与控制软件、上了同步的两级安全检查。

至于具体怎么省算力，以下属于合理的工程方向（官方未证实）：对没变化的画面做便宜跳过、只对变化区域保留高分辨率、让新输入/急停动作抢占队列、复用活跃会话的编码与历史状态、把视觉编码和动作生成拆开部署、按截止时间做小批调度。真往里做时，反例也很好测：裁剪太狠容易漏弹窗，压缩太狠看不清小字，动作过期会点到已经变动的控件，阶段拆分又可能多出排队和传输开销。

做验收时，建议按网络条件（本地/慢网）、多屏/高 DPI、只听/高频点击、普通/需审批拆开测，核心只看：**首个正确生效动作耗时、屏变到反馈的 P50/P95/P99、接管后有无残留误动作、误点重试率，以及时延预算内能稳定完成多少合格任务。**

## 按 950DT 公开规格算一遍：100 路视频先卡在哪

结论很直观：**100 路压缩视频根本用不到 100G 网卡。真正把规格顶高的，要么是跨机搬运解码后的裸帧，要么是把每一帧都塞成长上下文里的几百个 token。**

以 100 路 1080p30、2 Mb/s/路为例，压缩入口只有 **0.20 Gb/s**；CPU 软解加抽帧预算 **32–65 个物理核**；抽 5 fps 后走本机 PCIe 搬 NV12，带宽仅 **1.56 GB/s**。可一旦每帧变成 256 个视觉 token，每秒就给主干平添 **12.8 万 token**——光新增视频侧算力就要 **3.52–3.92 PFLOP/s**，只留 10 秒，视觉 KV 也能占掉 **39–313 GiB**。

*说明：以下均基于公开参数做条件推算，不代表 Skydive 内部实现或昇腾 950DT 整机实测。[昇腾 950 NPU 架构白皮书表 3-1](https://public-download.obs.cn-east-2.myhuaweicloud.com/ascend/%E6%98%87%E8%85%BE950%20NPU%E6%9E%B6%E6%9E%84%E7%99%BD%E7%9A%AE%E4%B9%A6.pdf#page=13)列出 96/144 GB 显存、4 TB/s 片上带宽、BF16 Cube 378/432/486 TFLOP/s、最高 PCIe 5.0 ×16 及可复用 UBoE 端口；下文取 **432 TFLOP/s** 和 **96 GB**（[华为云 A5 文档](https://support.huaweicloud.com/resmgmt-modelarts/resmgmt-a5_0002.html)公开列有 96 GB 形态）作算术基准。外网、PCIe、片上内存和 UBoE 是各自独立的通路，别混淆；网络均按单向计，GB/s 用十进制，KV 用 GiB。*

```text
客户端：1080p30 压缩流
  → 普通以太网入口 → Host：解包 / 解码全部依赖帧 → 变化检测 / 选最新帧
  → 本机 PCIe H2D → NPU：视觉编码 → 追加主干 Prefill → KV → 生成动作
  → 可选跨主机边界：优先传压缩流；确需角色拆分时再传裸帧或 KV
```

### 网卡与 H2D：先决定在哪一侧解码

1080p（1,920×1,080）单帧未对齐体积：NV12（8-bit 4:2:0）约 **3.11 MB**，RGB8 约 **6.22 MB**；如果在 Host 侧先缩放到 **448×448 RGB FP16**，紧密张量只有 **1.20 MB/帧**。下表规划值按 **20% 流量余量、60% 目标端口占用**（即平均载荷 ×2）估算：

| 数据路径（100 路合计） | 有效载荷 | 配置建议 |
|---|---:|---|
| 入口收 2 Mb/s/路压缩流 | 0.20 Gb/s | 规划 0.40 Gb/s；独立入口 10/25GbE 绰绰有余，没必要上 RoCE |
| 同机 CPU 解码，抽 5 fps 后走 H2D | NV12 **1.56 GB/s**；RGB8 **3.11 GB/s**；448² FP16 **0.60 GB/s** | 三选一。单看视频输入吃不满一条 ×16，重点查共享 PCIe、NUMA 和 H2D P95 |
| 远端解码，抽 5 fps 后裸帧跨机传输 | NV12 **12.44 Gb/s**；RGB8 **24.88 Gb/s** | 规划 **24.9 / 49.8 Gb/s**；25G/50G 几乎踩线，建议测 **50G/100G** 或改回同机解码 |
| 不抽帧，30 fps 裸帧全送推理侧 | NV12 / RGB8 **9.33 / 18.66 GB/s** | 跨机即 **74.65 / 149.30 Gb/s** 载荷（规划 **149 / 299 Gb/s**），这才需要 **200G/400G**；同机则只走 H2D |

[PCI-SIG](https://pcisig.com/sites/default/files/files/PCI-SIG-Seamless_Transition_to_PCIe_5.0_in_System_Implementations_FINAL.pdf#page=6) 的 Gen5 ×16 单向理论带宽约 **63 GB/s**。就算平均带宽不高，突发同步也很伤：假如单根口有效 H2D 为 **35–50 GB/s**，100 路同时吐出一帧 NV12 就是 **311 MB**，光拷贝就要 **6–9 ms**；要是串行过一条 50GbE 链路，线速下也得约 **50 ms**。工程上最好错开抽帧相位、每路只留最新待处理帧、预分配 pinned ring buffer，并把 NIC/CPU/NPU 绑在同 NUMA 上。

如果做 P/D 分离，跨机传 KV 得单独算账。同一份新视觉 KV 只传一次、不复制，100 路持续流量在 **32 KiB/token** 下是 **33.6 Gb/s** 载荷（规划 **67.1 Gb/s**）；到了 **256 KiB/token** 就飙到 **268.4 / 536.9 Gb/s**，单张 400G 口扛不住。

### CPU：模型只看 5 fps，不等于 H.264 可以只解 5 fps

带帧间参考的 H.264 一般得先解完整条依赖链，再挑最新帧进模型。按 100×30 = **3,000 解码帧/s**、500 选中帧/s 计算：假设单物理核解 **80–160 fps**、选中帧另花 **0.5–2 ms·核/帧**预处理、媒体线程目标占用 60%，则 `(3000 ÷ 单核fps + 500 × 预处理核秒) ÷ 0.6` 大约需要 **32–65 个物理核**（不含安全复核、RPC/加密和重试）。[公开单线程 FFmpeg 测试](https://github.com/go-avkit/decode/issues/2)可以帮你钉住测试方法，但具体到目标服务器还是得拿真实桌面流测 p95、RSS 和关键帧突发。起步阶段我会先按 **48–80 物理核/100 路**预留。

顺便避个坑：白皮书里写的 **VPC 2,880/5,760 fps@1080p** 和 **JPEGD 4,096 fps@1080p**，分别是预处理和静态图片解码能力，不是 H.264/H.265 实时解码。[CANN 文档](https://www.hiascend.com/document/detail/en/CANNCommunityEdition/910/acce/dvpp/aclpythondevg_01_0492.html)在 950DT 条目下明确写的是 JPEGD 通道，目标 SKU 没验实前别把软解核扣掉。如果客户端改为按变化发独立 JPEG（假设 50–150 KB/张、500 张/s，载荷 **25–75 MB/s**），倒是可以试 JPEGD+VPC，只是要重新验小字清晰度和多路并发表现。

### NPU 算力与 KV：真正烧钱的是每秒新增的视觉 token

按一组示例主干来算敏感度：**每视觉 token 8B 活参、40 层、查询头总宽 4,096、有效注意上下文 16,384（含文本和视频），视觉编码器 0.2–1.0 TFLOP/帧**。KV 按保留 10 秒，分别看 **32 KiB/token**（紧凑布局）和 **256 KiB/token**（较大参考布局）两档：

| 进模型的档位 | 100 路视觉 token/s | 仅主干线性层 | 10 秒额外 KV（32 / 256 KiB） |
|---|---:|---:|---:|
| 变化触发等效 2 fps × 128 token | 25,600 | 0.41 PFLOP/s | 7.8 / 62.5 GiB |
| 基准 5 fps × 256 token | 128,000 | 2.05 PFLOP/s | 39.1 / 312.5 GiB |
| 高频 15 fps × 512 token | 768,000 | 12.29 PFLOP/s | 234.4 / 1,875 GiB |

设 `R = 会话数 × 视觉帧率 × 每帧 token`，线性层约 `2 × 活参 × R`，注意力 QK/AV 约 `4 × 层数 × 查询总宽 × 有效上下文 × R`。按基准档拆开看：

- **纯算力折算**：主干线性层 **2.05 PFLOP/s** + 注意力 **1.37 PFLOP/s** + 视觉编码 **0.10–0.50 PFLOP/s** = **3.52–3.92 PFLOP/s**。若按单卡 432 TFLOP/s 的 **40%** 算力利用率折算，纯算术约需 **21–23 张卡**（未含文本任务、MoE 通信和调度）。换到一台 8 卡机上，理论上只够撑 **35–39 路**新增视频算力，小试起步建议压在 **25–30 路/8 卡**。
- **KV 显存压力**：256 KiB/token 档下，就算 8 卡理想均分，基准 10 秒也要 **39.1 GiB/卡**。保留时间拉到 60 秒，KV 直接翻到 **234.4 / 1,875 GiB**；高频档 10 秒就已经超了 16K 有效窗口，必须做截断、摘要或外置。
- **解码期附带开销**：假设 100 路各以 20 tok/s 生成文本，回看基准 10 秒留下的 12,800 个视觉位置，会多出约 **16.8 TFLOP/s** 注意力算量；如果每步都从 HBM 全读一遍且无复用，逻辑读带宽为 `2,000 × 12,800 × 每 token KV 字节`，集群合计约 **0.84 / 6.71 TB/s**。

所以真正该最先测的不是 400G 网卡，而是**保证操作精度下最少需要看多少画面**。把 2/5 fps 固定采样、变化触发补帧、固定高频三组放在同一批桌面任务（弹窗、滚动小字、缩放、过期帧）上跑，对比屏变→正确动作 P95/P99、误点率和单机合格交付数。

## 用 DeepSeek 1214 搭一个开源替代原型

简单说：**1214 可以顶上“看画面、决定下一步”的大脑，但替代不了 Skydive 那套连续音视频和低延迟桌面控制栈。**

[DeepSeek 发布页](https://api-docs.deepseek.com/news/news261214/)确认 `deepseek-flash` 指向 1214。[图像指南](https://api-docs.deepseek.com/guides/vision/)和[Responses 文档](https://api-docs.deepseek.com/api/create-response/)支持 `image_url`、`input_image`、工具结果回传截图及客户端函数调用；开源权重的[编码器说明](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/main/encoding/README.md)也支持交错图像和工具。但它仍然是离散图像请求接口，不是连续视频流 + 原生音频 token。官方公布的 OSWorld 2.1 成绩 83.3%* 来自 82 道不联网任务的离线子集，和 Skydive 的端到端实时性不是同一套东西。

- **Windows 端最快上手**：直接用官方开源的 [DeepSeek Harness（DSH）](https://github.com/deepseek-ai/deepseek-harness)。[官方指南](https://api-docs.deepseek.com/guides/computer_use/)已确认 1214 能在 DSH 里看窗口、发点击/输入/滚动请求，支持 Windows 11 x64 和 macOS 14+（不支持 WSL）。起步先放在隔离 VM 的单个演示应用里，只给该应用授权。若想自己写捕获层，Windows 用 [Graphics Capture 系统选择器](https://learn.microsoft.com/en-us/windows/apps/develop/media-authoring-processing/screen-capture)。
- **最小可行原型**：别一上来就接管整个桌面，先做个“副本表格助手”。在断网、无凭证、无主机挂载的测试 VM 里，用 [whisper.cpp 流式示例](https://github.com/ggml-org/whisper.cpp/tree/master/examples/stream)做本地按键说话转写（用户确认文本后才授权执行）；Linux 端用 [XDG ScreenCast](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.ScreenCast.html) 只采演示窗口，配合 [RemoteDesktop portal](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.RemoteDesktop.html) 执行可逆操作。本地代理负责校验窗口、快照新鲜度、目标区域和白名单，默认只标注、点击单独开，串行执行，画面一变就重新观察；按下停止立刻撤销授权并丢弃未提交动作。

```text
按键说话 → 本地 ASR → 已确认文本 ┐
隔离窗口 → 经同意取最新截图 ───┼→ 1214 → 一个提议动作 → 本地校验/预览 → 受控执行
用户停止 ─────────────────────────────────────────────→ 取消未提交动作
隔离窗口状态改变 ←─────────────────────────────── 执行后复验
```

验证阶段可以先让受限宿主转发合成测试图到官方 API；真要全本地部署，按[官方模型卡](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214)的 SGLang 路线对齐版本和视觉/工具组合。[权重索引](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/main/model.safetensors.index.json)显示模型张量约 510 GB（475 GiB），再加上视觉、KV 和并发余量，绝不是普通笔记本能扛下来的配置。先对比“截图+文字”“截图+本地语音”“变化触发截图”三组的正确动作延迟 P95、完成率和每次成功成本，跑通再谈追赶 Skydive 的尾延迟和打断体验。

截至 2026 年 12 月 20 日，[发布页](https://openai.com/index/meet-skydive/)记载 Skydive 已于 12 月 18 日上线 Windows；[帮助中心](https://help.openai.com/en/articles/20001745-using-skydive-on-mac-and-windows)列明了 Mac/Windows 权限、地区和套餐限制，符合条件的 Plus/Business Standard 用户有分批节日试用。
