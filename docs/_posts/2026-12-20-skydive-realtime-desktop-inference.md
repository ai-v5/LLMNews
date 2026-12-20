---
title: "Skydive 为什么能在你说完前动手？拆开 OpenAI 的实时电脑操作系统"
date: 2026-12-20T12:25:00+08:00
summary: "同一个 Terra，为什么点击响应快 17–26 倍，而完整任务约快 5.5 倍？拆开实时桌面链路、容量账和可验证的优化。"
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
---

**Skydive 不是 OpenAI 又发了一套大模型。它是把 GPT‑6.1 Terra 接进实时桌面控制回路：屏幕、语音、模型和鼠标不再轮流等对方。** 同一个模型切换运行方式后，OpenAI 报告的局部响应快了 17–26 倍，但完整桌面任务是约 5.5 倍。两个数字都重要，也都不能直接换算成显卡速度。

## 先看效果：反应快，不等于活都干得好

| 对比项目 | 官方结果 | 怎么读 |
|---|---:|---|
| 屏幕出现新信息→基于该信息点击 | Default 17×，Fastest 26× | 旧版 ChatGPT 电脑操作、同款 Terra 的 Fast 档作为分母；不是 token/s |
| OSWorld 2.1 桌面任务 | 约 11→2 分钟；官方称准确率相近 | 约 5.5×、时长少约 82%；不是成功率提高，也没有给出可用于 SLO 的 P95/P99 |
| 参考人类用时 | 约 1.6 小时中位数 | 公布的背景值；不能当作同一用户、同一熟练度与任务预算的对照 |
| Pro 500 用满共享额度 | 默认约 25 小时/周，最快约 2.7 小时/周 | 用量口径约相差 9.3×，不是成本或 GPU 数量的实测 |

来源：[OpenAI 发布页及演示](https://openai.com/index/meet-skydive/)、[OSWorld 2.1](https://osworld-v2.xlang.ai/)。这些是厂商测试。本篇没有把演示成功当作独立复测，也没有拿不同平台的榜单分数来补缺失的端到端数据。

我最看好的是**人在场、动作密集、结果能立刻看出来**的任务：比如在副本里改表格格式，或讲解修图软件按钮。用户可以改口、接回鼠标，而不必等代理跑完。反过来，导出渲染、慢网页、登录、审批等环节，模型点得再快也不能压缩它们的等待。对长链路任务，还要数误点后的恢复与人工返工；否则 300 个很快的点击也可能交不出一个对的文件。

## 输入、输出与系统：从截图轮询变成闭环

![桌面控制闭环 ]({{ '/assets/skydive-realtime-desktop-inference.svg' | relative_url }})

图是根据[发布页](https://openai.com/index/meet-skydive/)和[系统卡](https://deploymentsafety.openai.com/gpt-6-1-terra/skydive)重画的逻辑链路，不是其进程或数据中心拓扑。旧方式是“要一张截图→传完→想→执行→再要一张”；现在画面在动作执行时也持续送达。语音按音频 token 送入，而不是等用户整句说完才交一段转写。对应用还在更新的场景，这相当于把观察与执行重叠起来。输出不仅是文字，也有鼠标键盘动作和叠加层标注；具体动作协议、图像切片与实际采样帧率未披露。

安全检查仍在动作放行前。系统卡披露快筛和升级复核两级，并且同步运行；高风险动作还可能暂停请用户审阅。用户移动鼠标优先，不等于能撤销已经提交的动作。OpenAI 表示不保存原始屏幕图像、视频和麦克风音频；被安全检查标记时，可能保留文字转写、屏幕文字摘要和动作记录。这与“全在本机处理”不是一回事。

## 模型到底多大、要什么推理机器？

公开证据只落到 **GPT‑6.1 Terra**，总参、激活参、Dense/MoE、量化、显卡、并行切分都没有公布。17× 或 26× 在同名模型不同系统间出现，恰好说明延迟不能反推参数。[Terra API 文档](https://developers.openai.com/api/docs/models/gpt-6.1-terra)列的是 1,050,000 上下文、128,000 最大输出、文本输入输出及图像输入，音频与视频模态标为不支持；**这些不是 Skydive 流式会话的公开规格**。也不应把 API 单价拿来倒推内部流媒体推理定价。

可以算的是**条件需求**，而不是 OpenAI 实际 BOM：

- **权重容量：**若假想模型为 100B/300B/1T 总参，权重按 1 字节/参约占 100/300/1,000 GB（十进制），2 字节则翻倍。用假设的 192 GB HBM 器件，1 字节三个情景权重下限分别是 1/2/6 卡，尚未计 KV、视觉编码器工作区、量化元数据、碎片和冗余。这不是 Terra 的估计，也不保证低延迟可行。如果是 MoE，激活参左右每 token 的算术，总参仍影响驻留和专家路由。
- **输入带宽：**1080p RGB8 若内部直接按原始帧搬运，一帧约 6.22 MB；5 帧/秒约 31.1 MB/s/会话，100 路约 3.11 GB/s。假设客户端压成 2 Mb/s/路，100 路上行约 200 Mb/s；解包后的内存流量另计。16 kHz、16 bit、单声道 PCM 只有 256 kb/s，但它的低抖动与是否卡住交互比字节数重要。以上不是官方帧率、码率、编码器或 token 化率。
- **状态容量：**假设平均 5 帧/秒、每帧进入持续上下文 256 token，单视频即 1,280 token/s，1 分钟 76,800 token，5 分钟 384,000 token。采样帧率或每帧 token 数的改动都线性影响账本；真实视觉选择率与 token 数未披露。用标准 GQA 参考场景（64 层、8 KV 头、head dim 128、BF16、K+V），每 token 约 256 KiB KV，76,800 token 约 18.75 GiB/会话。压缩、局部窗口、状态摘要、不同 attention 或缓存精度都能大幅改变这个值。这个计算说明**不控制历史，就不能用只看模型权重的方式算并发**，而非断言 Terra 使用了 GQA。
- **时延容量：**在假设的 300 ms 屏变→动作目标下，固定 5 fps 本身出现一次最多 200 ms 采样等待，均匀到达平均 100 ms；远端排队、网络、推理、安全和动作注入只能共享剩余窗口。若慢页面占了任务一半时间，加速另一半 17 倍，端到端加速也只有约 1.89×。因此既要评估推理服务器，也要看客户端采集、关键路径和应用渲染。

把账落实到 100 路：如果都达到上面的 1 分钟状态，光 KV 就约 1.83 TiB，还没算模型。若按 64K 上下文和同一 KV 结构则是每路 16 GiB；如果每路有不同的活跃时段，容量规划仍应按同时需要保留的状态算，不能拿同时发动作的人数代替。在计算侧，可用 `2 × 激活参数 × 每秒需过主干的 token 数` 做线性层粗估，再加入视觉编码、注意力与安全复核；对 40B 活参、每路都完整处理 1,280 个视觉 token/s 的极端假设，100 路的线性层项约 10.24 PFLOP/s，既不是卡数也不是 Terra 实测。持续采集不代表每帧完整进入主干，这正是决定规格的第一项待测数据。

## 哪些优化已坐实，哪些只值得去试？

**公开确认：**OpenAI 改造了推理栈的实时音视频输入、电脑连接与控制软件，并重做同步两级安全检查。**合理的系统方向，尚未证实是官方实现：**便宜地处理未变画面、对变化区域保留高分辨率、给优先级更高的输入或动作抢占、复用活跃会话的编码与历史状态、独立部署视觉与动作推理阶段、让小批次按截止时间调度。需要验证的反例也很具体：区域裁剪可能漏掉对话框，压缩可能看不清小字，过期动作可能点到已经变化的控件，分离阶段可能引入更多排队与传输。

建议验收时按本地/慢网、多显示器/高 DPI、只听/高动作密度、普通动作/需人工确认分别切组。记录首个**正确生效**动作、画面变化到反馈的 P50/P95/P99、接管后是否还有动作、误点和重试、忙时并发、成本或耗能/合格完成任务。匹配版本、任务、权限与成功判据，单独报告后台监听时长。**衡量对象不该是点击或 token，而应该是系统在时延预算内交出的正确任务数。**

## 能不能用 DeepSeek 1214 做一个开源版？

**能替换“看画面、选下一步”的大脑；不能直接替换 Skydive 的实时音视频和桌面控制系统。** [DeepSeek 发布页](https://api-docs.deepseek.com/news/news261214/)确认 `deepseek-flash` 指向 1214。[图像指南](https://api-docs.deepseek.com/guides/vision/)确认 Chat Completions 接受 `image_url`、Responses 接受 `input_image`，后者允许在函数工具结果中回传图像；[Responses 文档](https://api-docs.deepseek.com/api/create-response/)也列出由客户端执行的函数工具。开源权重的[编码器说明](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/main/encoding/README.md)确认交错图像和工具调用。但这些是离散图像请求，不是已开放的连续桌面视频加原生音频 token 接口；流式输出也不等于流式输入。官方 OSWorld 2.1 的 83.3% 带星号，来自 82 道不联网任务的官方离线子集，不能和 Skydive 的端到端时延直接对比。

**Windows 想先用起来，我会选 DeepSeek 官方的开源 [DeepSeek Harness（DSH）](https://github.com/deepseek-ai/deepseek-harness)，而不是先写执行器。** [官方指南](https://api-docs.deepseek.com/guides/computer_use/)已确认 1214 能在 DSH 里看应用窗口、请求点击／输入／滚动，由客户端执行并回传结果。支持 Windows 11 x64、macOS 14+；Windows 子系统 WSL 不支持该功能。先在隔离 Windows VM、单个演示应用验证，只授予该应用，关闭系统鼠标键盘额外授权，不在真实桌面上开启无人值守。这个方案是桌面操作原型；并不自带 Skydive 的连续语音、叠加层和低时延系统。需要自己做交互层时，Windows 捕获用 [Graphics Capture 系统选择器](https://learn.microsoft.com/en-us/windows/apps/develop/media-authoring-processing/screen-capture)；Linux 单窗口试验走下述 portal 路线。

**我会先做“副本里的表格助手”，而不是上来就控制整个桌面。** 在断网、无凭证、无主机文件挂载的测试 VM 中放一份有已知正确答案的示例表格。用[whisper.cpp 的麦克风流式示例](https://github.com/ggml-org/whisper.cpp/tree/master/examples/stream)做本地按键说话转写，只有用户确认的完整片段才可授权执行；用 [XDG ScreenCast](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.ScreenCast.html) 在用户批准后只取演示窗口，每步提交最新图像或明确裁剪；用 [RemoteDesktop portal](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.RemoteDesktop.html) 在受控会话执行预批准的可逆操作。模型只提出动作；本地代理独立核对窗口、快照版本、有效区域及白名单，串行执行，画面一变就重新观察，用户确认后才继续。默认只有标注，点击模式单独开启；停止即撤销执行许可和丢弃未提交动作。不要授权命令行、任意文件、联网、剪贴板、系统设置或真实登录。工具支持并行不代表两次修改同一窗口可以无视顺序并行。

```text
按键说话 → 本地 ASR → 已确认文本 ┐
隔离窗口 → 经同意取最新截图 ───┼→ 1214 → 一个提议动作 → 本地校验/预览 → 受控执行
用户停止 ─────────────────────────────────────────────→ 取消未提交动作
隔离窗口状态改变 ←─────────────────────────────── 执行后复验
```

最快验证路线是用官方 API 发送明确允许外发的合成窗口；VM 保持离线，由受限宿主转发这类测试数据。全部本地化时，再用[官方模型卡](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214)所列 SGLang 路线核对精确版本和视觉/工具组合。公开模型索引的文件张量约 510 GB（475 GiB），是文件内张量大小，不等于部署显存或笔记本可承载；还要为视觉、KV、运行时与并发留空间。[官方权重索引](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/main/model.safetensors.index.json)。先比较截图纯文字指令、截图加本地语音、状态变化触发截图三组，用同一任务、成功条件和用户批准规则；记录正确动作延迟 P95、完成率、人工接管和每次成功成本。**如果能稳定完成隔离任务，这是可用性证据；要说追平 Skydive，还必须测同条件的画面变化到动作尾延迟与中断后是否残留动作。** 本文没有部署或跑分。

截至 2026 年 12 月 20 日：[发布页](https://openai.com/index/meet-skydive/)记载 12 月 18 日上线 Windows；[帮助中心](https://help.openai.com/en/articles/20001745-using-skydive-on-mac-and-windows)列出 Mac/Windows 权限、地区和套餐条件，符合条件的 Plus/Business Standard 用户另有分批节日试用，不等于普遍、长期开放。
