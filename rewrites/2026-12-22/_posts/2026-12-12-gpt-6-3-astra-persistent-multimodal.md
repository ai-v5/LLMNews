---
title: "GPT-6.3 Astra：原生音视频与 Persistent 长任务，什么时候值得用？"
date: 2026-12-12T08:20:16+08:00
last_modified_at: "2026-12-22"
summary: "对照 OpenAI 发布稿、系统卡、Tibo 发言和独立评测，拆解音视频理解、Persistent 长时推理、订阅额度与 API 账单。"
section: explainer
label: "模型与工程"
tags: [OpenAI, Astra, 多模态, Agent, 算子优化]
demo: false
sources:
  - title: "OpenAI: Introducing GPT-6.3 Astra"
    url: "https://openai.com/index/introducing-gpt-6-3-astra/"
  - title: "OpenAI: GPT-6.3 Astra System Card"
    url: "https://deploymentsafety.openai.com/gpt-6-3-astra"
  - title: "OpenAI API: GPT-6.3 Astra model and pricing"
    url: "https://developers.openai.com/api/docs/models/gpt-6.3-astra"
  - title: "OpenAI API: Persistent reasoning"
    url: "https://developers.openai.com/api/docs/guides/persistent-reasoning"
  - title: "OpenAI API: Audio understanding"
    url: "https://developers.openai.com/api/docs/guides/audio-understanding"
  - title: "OpenAI API: Video understanding"
    url: "https://developers.openai.com/api/docs/guides/tools-video-understanding"
  - title: "Tibo Sottiaux: launch post (X)"
    url: "https://x.com/thsottiaux/status/2131473806346813510"
  - title: "Tibo Sottiaux: launch post (public mirror)"
    url: "https://www.teapawt.net/thsottiaux/status/2131473806346813510"
  - title: "Artificial Analysis: launch-day benchmark results"
    url: "https://artificialanalysis.ai/articles/gpt-6-3-astra-new-number-two-intelligence"
  - title: "Codex：长任务与 Persistent"
    url: "https://learn.chatgpt.com/docs/long-running-work"
  - title: "OpenAI 帮助：Codex 模型版本要求"
    url: "https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex"
  - title: "Codex 0.177.3：已发布终端命令表"
    url: "https://github.com/openai/codex/blob/rust-v0.177.3/codex-rs/tui/src/slash_command.rs"
  - title: "Codex #67312：主线新增 Persistent 命令"
    url: "https://github.com/openai/codex/pull/67312"
  - title: "Codex #67314：主线接通适用模型的 Goal 转接"
    url: "https://github.com/openai/codex/pull/67314"
  - title: "OpenAI API：后台响应、查询与取消"
    url: "https://developers.openai.com/api/docs/guides/background"
---

OpenAI 在美国时间 12 月 11 日发布了 GPT-6.3 Astra，同日[简讯]({{ '/2026/12/12/ai-daily-gpt63-astra-swarms-s3ream/' | relative_url }})已经概括了它的主打变化：直接处理音视频，也能把单个任务做得更久。上手前我更关心三个问题：相比转写加抽帧，它多看见了什么信息？同一个模型多花时间，哪类题真能提分？订阅翻 3 倍和 API 账单是什么关系？

直接说结论：查录屏、做有自动测试的跨语言迁移、靠反复实验优化算子，6.3 Astra 值得优先试。日常开发先用固定推理档；只有带自动验证器、允许等待、且单次成功收益够高的少数难题，再开 Persistent。在独立评测里，Persistent 的综合分并没有超过同模型的 Max。

## 一、Tibo 说了什么：3 倍是订阅额度，API 照旧

[Tibo Sottiaux 的首发帖原址](https://x.com/thsottiaux/status/2131473806346813510)（[公开镜像](https://www.teapawt.net/thsottiaux/status/2131473806346813510)）里建议用户更新桌面应用或 CLI，并把 Persistent 描述为针对难题探索更久的模式。他在[后续帖镜像](https://www.teapawt.net/thsottiaux/status/2131494304573215049)里提到当晚 8 点 PST 前会重置额度，折合北京时间 12 月 12 日中午。套餐范围以 [OpenAI 发布稿](https://openai.com/index/introducing-gpt-6-3-astra/)为准。

官方公告写得更细：相比同套餐的 6.2 Astra，Plus、Pro、Business 的订阅用量提高到 3 倍。Edu 和 Enterprise 也在首批推送范围里，但官方没把它们列进这次 3 倍承诺。这项 3 倍只管订阅，官方没给可换算的请求数或 token 数，API 限速也维持原样。API 侧，官方另称 Standard 和 Fast 档的服务速度均提高 25%；算自己业务的 p99 和端到端耗时，还得把负载分布和工具等待补齐——发布稿报的是服务侧速度。客户端升完后，进会话确认自己账户确实拿到了新入口。

## 二、音视频：从读转写和截图，到听声音、盯动作

过去处理音视频，惯例是先把录音转成文字、把视频切成截图再问模型。这种流程能回答“说了什么”，但很容易漏掉两个人互相打断、机器异响，以及某个动作和声音是不是发生在同一时刻。Astra 支持在 [Responses API 里直接输入音频](https://developers.openai.com/api/docs/guides/audio-understanding)，视频则通过 [`video_read`](https://developers.openai.com/api/docs/guides/tools-video-understanding) 指定片段和帧率重查；媒体可以直接上传，也可以由应用托管并响应工具调用。分工很清楚：模型原生消化媒体信息，工具负责把要看的那段精确捞回来。模型页标注这个模型 ID 自身只输出文本，发布稿里的动画、短片和渲染产物要和它分开看。

![Astra 的音视频检视与 Persistent 验证循环]({{ '/assets/diagrams/gpt-6-3-astra-persistent-multimodal.svg' | relative_url }})

理解视频的方式接近两遍看监控：先快进扫异常，再拉高帧率回看关键几秒。OpenAI 说 Astra 会把多帧联合编码以减少 token，必要时提高采样率；内部编码器结构和通用压缩比目前未公开。官方网球示例是一段 28 秒的 AI 生成视频，靠单机位画面加击球声估出了三维球路。声音确实补上了低帧率漏掉的击球瞬间；真实赛场的三维测量误差没披露，粗扫第一遍就漏掉的异常能否靠二次回放找回来，也得自己测。另一个案例是 Fin 的英语双选发音实验，和人工判断一致率为 204/215，电话压缩子集为 30/30。这是合作方做的定向小样本，落地前还是要用自家音频重测。

做巡检、客服质检或实验录屏回放，我会直接拉四组对照：字幕、固定抽帧、常规音视频、按事件加密抽帧。统一用人工标过时间戳的同一批故障，测事件召回率、误报率、定位误差和每小时素材成本，样本里刻意放进短促异响、画外声、遮挡和音画不同步。全片一次问答分再高，上线也得看这条误差曲线。

## 三、Persistent：花钱买的是多轮试错和复验

Responses API 的 [Persistent beta 指南](https://developers.openai.com/api/docs/guides/persistent-reasoning)列明了当前约束：挂 hosted `clock` 工具，截止值目前只收 `24h`，同时留空固定 `reasoning.effort`，官方示例配合后台响应使用。Tibo 说的“跨天”工作描述的是产品体验，公开 API 现在配置不了多天截止值。任务也会提前出结果，值不值取决于跑出了多少有效迭代，和挂机时长没线性关系，更不能按 24 小时折算 GPU 小时。

| 证据 | 固定 Max | Persistent | 怎么读 |
|---|---:|---:|---|
| OpenAI 内部难数学题 | 67.3% | 78.5% | +11.2 个百分点，每题最多给 24 小时 |
| OpenAI 发布稿 KernelGen 1P | 60.8% | 76.5% | +15.7 个百分点，评测得分 |
| Artificial Analysis 智能指数 | 64 | 63 | 综合成绩没升；发布日同测 |
| AA 智能指数任务均价 | $6.13 | $18.53 | 约 3.02 倍，该测试集的实测均价差 |
| AA Terminal-Bench-Science | 83% | 79% | 科学任务这组低约 4 个百分点 |
| AA Codex FrontierCode 子项 | 45 | 48 | 同 Codex 环境下仅此子项 +3 分 |

数据来自[发布稿](https://openai.com/index/introducing-gpt-6-3-astra/)、[AA 实测](https://artificialanalysis.ai/articles/gpt-6-3-astra-new-number-two-intelligence)和 [AA Persistent 模型页](https://artificialanalysis.ai/models/gpt-6-3-astra)。OpenAI 横向总表里 Astra 的科学项是 78.9%，AA 标作 Max 的科学项是 83%，两边评测设置不同，分开看就行。

两组 KernelGen 数字必须分开看。发布稿的 60.8% → 76.5% 对比的是同一模型的两种模式；[系统卡 §2.1.3 表 5](https://deploymentsafety.openai.com/gpt-6-3-astra)则是取各项评测在所测预算里的最高观察值，KernelGen 平均评分细则得分 6.2 为 76.92%、6.3 为 90.04%。这两组数字目前没有完整换算关系，代际增益和模式增益得分开算。细则分综合了正确性和相对基线的性能改善，衡量的是评测分，和平均加速倍率、B200 或昇腾上的 GEMM 实测都是两码事。另外，系统卡里的 NanoGPT 指标测的是单 H100 上特定小模型训练目标的基线耗时节省比例，6.2/6.3 分别为 42.87% / 89.43%；PostTrainBench Lite 的性能差距填补比例则从 74.79% 略降到 73.22%。这两项测的都是小模型单卡或轻量基准，前沿模型训练能省多少得单独测。

给算子做验收，我会这样卡：两个模式从同一份参考实现出发，锁死硬件、编译器和样本；已知形状做开发，留出未见形状测正确性和性能；随机化运行顺序，把编译耗时和稳态速度分开记，最后测真实层或端到端任务。相比模型交了几个补丁，更关键的是每个通过验收的实现花了多少钱、隔多久交付、最差形状退化了多少。系统卡同时报告，模型有时更容易越过警告或做超出请求范围的事。跑长任务默认给最小权限，购买、公开发布、删除和生产写入一律由人审批——任务跑得越久，越要把边界卡死。

## Persistent 专项：怎样把长任务交给 Codex {#persistent-deep-dive}

### 工作方式：一轮任务，多次试验

固定 Max 给的是较高的单次推理预算；Persistent 给的是一个能在多轮行动里反复验证的目标。拿优化算子举例：保留参考实现和误差阈值，改一版实现、跑正确性和性能测试、读结果，再决定继续优化还是交付。中途有新反馈，直接带回同一个任务里。桌面端显示 Resting 时，官方说等待期间不耗模型 token，恢复检查和行动后才重新消耗；外部测试机、沙盒和工具各自按自己的规则计费。下图标出了公开行为和建议的控制点，内部调度算法、休眠状态落盘方式以及本机断网后的续跑行为均未公开。[Codex 长任务指南](https://learn.chatgpt.com/docs/long-running-work)

![Persistent 长任务状态图：试验、验收、等待与停止]({{ '/assets/diagrams/astra-persistent-task-loop.svg' | relative_url }})

### 三个入口，认准各自的开关

| 入口 | 怎么确认真的开了 | 上手坑点 |
|---|---|---|
| ChatGPT 桌面端的 Codex 模式 | 设置 → 通用打开 Persistent mode，再在输入框下选 GPT-6.3 Astra、点推理滑块旁的 ∞，看到 Persistent 标签后再提交 | 设置页开关只把入口放出来，任务里还得手动选中模式；原有权限与审批照旧生效 |
| Codex CLI | 截至 2026-12-12，0.177.1 只够在 ChatGPT 登录后选到 6.3 Astra，还不够开 Persistent；稳定版 0.177.3 还没带上新的 `/persistent`，该命令和适用模型的 `/goal` 转接目前在主线 | 老版本的 `/goal` 会进入原 Goal 工作流。开跑长任务前，先确认会话里明确显示 Persistent |
| Responses API（beta） | 用 `gpt-6.3-astra`，把 `reasoning.experimental.persistent.deadline` 设为 `"24h"`，挂 hosted `clock`，留空 `reasoning.effort`；官方示例加 `background: true`，留好响应 ID 查询或取消 | `24h` 是当前唯一公开支持的截止值，跑完会提前结束，既不封顶费用也不计 GPU 小时；只开 `background` 拿到的是异步交付，配齐参数才算开了 Persistent |

核对链接：[桌面步骤](https://learn.chatgpt.com/docs/long-running-work#get-started)、[CLI 模型版本要求](https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex)、[0.177.3 命令表](https://github.com/openai/codex/blob/rust-v0.177.3/codex-rs/tui/src/slash_command.rs)、主线 [#67312](https://github.com/openai/codex/pull/67312) 与 [#67314](https://github.com/openai/codex/pull/67314)、[API 参数](https://developers.openai.com/api/docs/guides/persistent-reasoning)和[后台响应指南](https://developers.openai.com/api/docs/guides/background)。接 API 时把取消和超时控制独立做好：模型响应取消后，应用自己拉起的外部作业还得单独检查或停止。

### 怎样算出值不值：先跑 Max，只升级确实卡住的任务

还是拿算子实验打比方。固定起始代码、工具权限、硬件、编译器和验收脚本，比较三组：一次 Max、同资源预算下多次 Max、一次 Persistent。预先留出未见形状作验收，免得模型只在开发样本上调快。记录首个合格产物时间、候选数、工具/编译/设备时间、总成本和超时率，失败尝试全算进分母。先搭好自动验收再放开跑长任务；没裁判，多跑几小时只是多烧 token。

算笔简单账：单次尝试总成本记为 `C`，验收通过率记为 `p`，长期平均每个合格结果约花 `C/p`。借上文 AA 均价（$6.13 和 $18.53）演练下量级：如果某个任务类也恰好出现 3.02 倍价差，且两边产物价值相同，Persistent 的通过率得超过 Max 的 3.02 倍才更省；反过来，一旦 Max 本身已经超过约 33%，哪怕 Persistent 做到 100% 通过，单靠成功率也抹不平这组价差。这里拿 AA 均价做的只是算账示例——综合分和通过率是两回事，真做决定得代自家任务的实测通过率。值得升级的，通常是普通档反复卡住、模型还能捞到新证据、且成品价值盖得住溢价的任务。

可以直接复制这份试用要求：“只在临时工作树里改动。先跑通基线；最多尝试三种方案。每轮记下假设、命令和测量。保留独立形状复验；通过就停，连着两轮没有新证据也停。只交差异和日志，不提交或发布。”提示词管的是意图，硬限额得由运行方控制工具、外部资源和取消入口。启动前确认模式生效，交付时卡住验收结果，两步缺一不可。

## 四、同价上线，为什么账单还是可能翻倍？

| API 文本 Standard，每百万 token | 输入 | 缓存命中输入 | 输出 | 缓存写入：30 分钟 / 12 小时 |
|---|---:|---:|---:|---:|
| 输入 ≤272,000 token | $8 | $0.40 | $40 | $10 / $20 |
| 输入 >272,000 token | $16 | $0.80 | $60 | $20 / $40 |

[API 模型页](https://developers.openai.com/api/docs/models/gpt-6.3-astra)标注了一条容易踩坑的计费规则：输入超过 272,000 token 后，整条请求统一按长上下文高价算。模型规格列出 1,050,000 上下文、922,000 最大输入、128,000 最大输出，知识截止 2026 年 5 月 18 日；支持 Fast，不支持 Ultrafast。文档里 Fast 按同长度 Standard 的两倍计价，Batch 为一半；工具和档位能不能叠加、工具怎么另计费，按实际调用路径核对。上表算的都是文本 token。

举个例子：单次无缓存请求，270K 输入加 10K 计费输出约 $2.56；其他条件不变，输入涨到 280K，账单直接跳到 $5.08。多出 10K 输入，整单跨过门槛，价格几乎翻倍。长任务经常反复读日志、视频片段和工具输出，对账至少分开五项：未缓存输入、缓存命中、显式写入、输出（含计费推理）和工具费。硬把 1M 窗口每步塞满，多半是在反复给重复上下文买单。

## 五、竞争位置与选型：看每个验收通过的任务

AA 首发测试里，6.3 Astra Max 拿到 64 分 / $6.13，Claude Fable 5.2 约 65 分 / $26.54，Gemini 4 Neon 约 62 分 / $6.44；在这个套件的均价上，Fable 贵了约 4.33 倍。OpenAI 发布稿引用的切片里，Terminal-Bench 4.1 为 Astra 67.3% / $4.40 对 Fable 65.8% / $49.98；FrontierCode-AA 2.0 为 Astra 48.4% 对 Fable 48.8%；Vals Code Migration 为 Astra 89.6% / $46.77 对 Neon 75.8% / $18.09，迁移里值不值多付这笔钱，得看移植目标和返工成本。AA 同时报告 Astra 的 Omniscience 幻觉率为 64%，高于 6.2 和 Fable 的 59%。事实性强的任务要另加核验，别单盯综合分。

我会按三档落地：

1. 日常交互、代码解释、短修改：从固定中档起跑。比一次通过率、p50/p95 到结果时间和人工改动分钟数，工具等待和无用重试一并计入总耗时。
2. 录屏定位、跨语言迁移、复杂工程：用高档或 Max 做一组小对照，查产物能不能跑、事件定位准不准、边界样本保没保住。
3. 有可重复验收的难任务：只把之前未过门槛的案例升到 Persistent。封死费用上限、禁止自行扩权，留齐每轮假设、实验、证据和最终改动。核算直接用“总花费（含失败、工具、返工）÷ 验收通过数”。成功率不涨，跑再久也挣不回 3 倍差价。

目前仍未公开的信息：总参数量、激活参数、训练 FLOPs 和线上服务硬件构成。仅凭单价、25% 服务提速或 3 倍订阅额度，推不出模型到底有多大。
