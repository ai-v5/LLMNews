---
title: "Linger 把个人 Agent 搬回本机：横评 Meta Muse、Grok Bot 与 ChatGPT dots"
date: 2026-11-19T12:03:00+08:00
summary: "拆解 Linger 的运行时、记忆、工具权限与 PolyStrata 分层 MoE 推理，并用产品级评测拉开功能、模型和可信交付的差距。"
last_modified_at: "2026-12-22"
section: explainer
label: "个人 Agent 与推理系统"
tags: [Linger, PolyStrata, Muse, Grok Bot, ChatGPT dots, 本地推理, Agent]
demo: false
---

Linger 最大的吸引力，是把本地模型、文件、工具和长期记忆塞进同一个可自托管的个人 Agent。它眼下最缺的也清楚：在弱硬件、长上下文和带真实副作用的任务里，还没有可信数据说明它能以多高概率把活干对。

按场景选，我的优先级很明确：碰本地文件、私有代码和离线资料，先试 Linger；关机后还得盯工作、跨 SaaS 跟进并核验结果，先试 dots；家庭生活入口看 Muse；团队要把多个 Bot 放进共享工作流，看 Grok Bot。

以下分析依据 2026 年 11 月 19 日公开的文档、源码、项目方性能数据和第三方评测。这里说的 Linger 是 Simplex AI 发布的 [simplexai-labs/linger](https://github.com/simplexai-labs/linger)，[桌面首版](https://github.com/simplexai-labs/linger/releases/tag/desktop-v0.1.0) 11 月 10 日上线。创始人曾负责 [DeepSeek-VL](https://github.com/deepseek-ai/DeepSeek-VL)，项目本身归属 Simplex AI。源码公开，[许可证](https://github.com/simplexai-labs/linger/blob/main/LICENSE) 在 Apache 2.0 基础上加了额外条款，包括限制第三方托管服务——自用部署没问题，商用托管得另查授权。

## 一、拆开 Linger 的四层，才能看清数据留在哪

| 层 | Linger 的设计 | 实际边界 |
|:--|:--|:--|
| 交互与任务 | 桌面工作区承载对话、文档、文件和工作任务；TeamHub 支持分享与协同 | 远端团队部署与本机桌面属于两个信任域，装了客户端也得逐项核实数据落在哪 |
| 模型与运行时 | 支持本地模型，也可接已有订阅或自带凭证；运行时可选 Claude Code、Codex 和 Pi | 同一套界面背后，模型能力、数据出站和权限行为可能截然不同 |
| 记忆与执行 | 本地优先的知识与记忆工作区、可安排任务、桌面工具和连接器，让 Agent 能从对话走到外部动作 | Composio 连接器、Soniox 语音和远端模型都会把数据带去外部服务，得看清发给谁、后台谁在跑；源码架构写明 Pi 路径跳过同类 review，审批策略要按运行时逐个核对 |
| 推理 | PolyStrata 提供本机模型端点，分层调度 GPU、主存和存储 | 推理机必须在线，PC 休眠、断电或离线时本机定时任务就停了；换成远端自托管，数据同样离开本机 |

依据：[源码架构](https://github.com/simplexai-labs/linger/blob/307f2ab438b3ed28e95f073e8e381b9442239f42/docs/architecture.md)、[自托管](https://github.com/simplexai-labs/linger/blob/main/docs/self-hosting.md)、[官方文档](https://docs.heylinger.com/)。你要是冲着彻底离线去的，验收标准就直接拉满：切本地模型，关掉多余外部连接和远端语音，拔网跑一遍选定的记忆、检索、文件和任务链路。连接器放开了能力，也顺手改了威胁模型——原始文件躺在硬盘上，工具调用和模型请求照样能把它传出去。

### 记忆和执行的三处关键实现

1. **共享 Wiki 和私有记忆分开。** Personal Wiki 按项目、联系人与主题归档，多个 Agent 都能搜；每个 Agent 自己的跨 Room 记忆默认私有。检索把 Wiki 与原始消息/文档的关键词、时间信号分别排序，再用 RRF 融合，零 embedding、零 reranker。好处是结果好解释、能溯源；代价是换个说法或模糊语义能不能召回，得拿真实查询去测。另外，委派任务和文档工作默认不进文档所述的私有记忆提取路径。[记忆](https://github.com/simplexai-labs/linger/blob/307f2ab438b3ed28e95f073e8e381b9442239f42/docs/wiki-and-memory.md)
2. **主动性靠轮询、判断和调度。** 代码里的连接器事件监听每 600 秒轮询一次——也就 10 分钟的响应粒度——先判断是否值得唤醒，再决定提醒、准备材料还是静默。它按需唤醒模型，靠反馈改写文本行为规则，权重本身不动。[主动机制](https://github.com/simplexai-labs/linger/blob/307f2ab438b3ed28e95f073e8e381b9442239f42/docs/proactive.md) · [监听代码](https://github.com/simplexai-labs/linger/blob/307f2ab438b3ed28e95f073e8e381b9442239f42/apps/teamhub/internal/proactive/listener.go)
3. **本机执行与委派有硬边界。** 控制面是 Go TeamHub 加 PostgreSQL，本机 Daemon 主动连出，事件可落 SQLite 后重放；把 TeamHub 塞进 Docker，模型本身仍在容器外跑。后台独立会话靠任务简报继承上下文，协作通过 `team.md` 明示角色交接。调度策略把交互优先级排在后台前面，直接承认了本机算力会打架。连接器写入带操作 ID，碰到未知结果先停手不盲目重发；真想跨外部服务做到事务级恰好一次，还得看对面接口支不支持。[委派](https://github.com/simplexai-labs/linger/blob/307f2ab438b3ed28e95f073e8e381b9442239f42/docs/task-delegation.md) · [协作](https://github.com/simplexai-labs/linger/blob/307f2ab438b3ed28e95f073e8e381b9442239f42/docs/team-md.md) · [调度](https://github.com/simplexai-labs/linger/blob/307f2ab438b3ed28e95f073e8e381b9442239f42/docs/model-scheduling.md)

## 二、PolyStrata 跑的是异构执行，靠的不是 12 GB 显存硬塞 125B

按 [PolyStrata 实现说明](https://github.com/simplexai-labs/PolyStrata/blob/main/docs/DETAILS.md)，它的思路是把高频专家留在 GPU，冷专家放主存并交给 CPU 和 GPU 并行算；prefill 分块、专家 staging 和 MTP 候选并行验证也会拉高吞吐。量化继续压低权重体积。SSD 适合存放和加载权重，但真要每步从盘里流式读，先得过带宽这一关。

粗算一次 decode 的耗时，公式接近 `串行开销 + max(GPU 计算、CPU 冷专家、能重叠的搬运) + 未掩盖的同步/搬运`，实际还受执行图依赖约束。开了投机解码后，输出 tok/s 按**接受的输出 token** 计，跟主模型逐 token 的原生步速是两个数。真正卡速度的五个变量是：路由热度能不能延续、CPU 内存带宽、PCIe 搬运、KV 与热专家争显存，以及 MTP 接受率。算 HBM 流量时别直接拿 125B 总参乘 tok/s，FP8/FP4 训练峰值也对应另一套负载，套不到 CPU/GPU 混跑推理上。

看成绩时，要把**真实消费机台架**和**限额模拟环境**分开。PolyStrata [型号与测试表](https://github.com/simplexai-labs/PolyStrata/blob/main/docs/MODELS.md) 列出了 RTX 5070 12 GB、Ryzen 7600、64 GB RAM 跑 Qwen3.8-Flash-Next 的自测数据：

| 量化 | 短对话 decode | 128K decode | 32K prefill |
|:--|--:|--:|--:|
| Q2_0 | 94 | 76 | 2,650 |
| IQ2_XS | 79 | 63 | 2,090 |
| IQ3_S | 53 | 46 | 1,620 |

单位是 token/s。三列输入长度不同，拆开看才对。Q2_0 短对话能冲到 94 token/s，到了 128K 上下文掉到 76 token/s，切到 IQ3_S 则降到 53 和 46 token/s，速度差直接反映量化和显存压力；不同量化档位的生成质量有区别，裁过专家的 Coder 变体也属于另一款模型。再看 [Linger 的本地推理说明](https://github.com/simplexai-labs/linger/blob/main/docs/local-inference.md)：部分标着 8/12 GB 的档位其实是把 **96 GB 卡限制到该显存预算**，算力、带宽和 PCIe 仍按 96 GB 卡跑；部分 Mac 24/32 GB 档位用了 **256 GB M5 Ultra**，缩掉的只是规划预算，物理内存和页缓存还在 256 GB。即便如此，模拟 12 GB 档跑一组 62K 输入仍花了约三分钟才吐出首 token——短 prompt 看起来飞快，长上下文照样能把交互节奏拖垮。吞吐和能力是两套独立实验：这组台架数据只回答跑多快，本地量化模型整体追不追得上 Claude 还得用独立任务验。

## 三、四款功能横评：差别在它替你盯着什么

下表整理公开资料能核实到的功能。各家实际开放范围随地区、账号和套餐变化，未披露项留待核实。

| 维度 | Linger（Simplex AI） | Muse（Meta） | Grok Bot（xAI） | ChatGPT dots（OpenAI） |
|:--|:--|:--|:--|:--|
| 执行位置 | 本机优先；TeamHub 可自托管；本地或接云基座 | 云端 Secure VM 和浏览器；按地区开放 | 云电脑与工具，共享工作空间里可编排多个 Bot | 专属云电脑/浏览器；可授权连回本机，PC 关机不影响云端执行 |
| 模型选择 | 可换模型、量化和运行时，按硬件与成本微调 | 发布时说明 Muse Spark；Wonder 属独立发布的模型系列，具体推送节奏和套餐得按账号核对 | 官方 FAQ 写明按任务选模型，不提供 model picker，也不固定由某版 Grok 跑全任务 | 首发 GPT-6 Astra；11 月 3 日公告扩到含 GPT-6.1 Terra 的模型族，可按环节切模型 |
| 长期记忆 | 工作区、历史与记忆检索；数据边界取决于模型和后端路径 | 主对话加 side chats，跨对话记忆，提供可读、可编辑界面 | 持续存在的 Bot，学习个人/团队上下文和 routines | 持久偏好与任务背景，读取已授权来源；公开隐私设置和活动视图 |
| 主动性与执行 | 支持后台与定时任务；离线存活得按具体运行时和宿主机实测 | Goals、计划/事件触发，覆盖个人生活、购物、跨模态和 WhatsApp | 个人 Bot 或共享 Team Bot，可进 Slack、Teams 和会议，主打团队分工 | 定时与相关事件触发、主动研究、委派 Work/Codex；官方明确主动研究模式为只读，其余后台工作各自配权限 |
| 控制边界 | 可控部署和本机文件是强项；运行时 review 与远端连接须逐条核验 | 审批、活动记录、VM 隔离；具体越界风险仍需任务实测 | 1.0 声明按用户权限和共享频道可见性控制，敏感动作走审批 | 内置管控与 Custom Rules；授权电脑、应用、渠道分开管，外部操作后需核验结果 |

来源：[Meta Muse 发布](https://about.fb.com/news/2026/09/introducing-muse-personal-ai-agent/)、[Muse 产品设计](https://muse.ai/blog/how-we-designed-muse)、[Muse Wonder 发布](https://about.fb.com/news/2026/10/introducing-muse-wonder-models/)、[Grok Bot 1.0](https://x.ai/news/grok-bot-1-0)、[Grok Bot 概览](https://docs.x.ai/grok-bot/overview)及 [FAQ](https://docs.x.ai/grok-bot/faq)、[OpenAI dots 发布及更新](https://openai.com/index/introducing-dots/)、[dots 公开隐私与安全 FAQ](https://help.openai.com/en/articles/20001529-dots-privacy-security-and-safety-faqs)。

## 四、智能横评：拿交付结果说话，别拿底座榜凑数

衡量个人 Agent 聪不聪明，至少看四环：懂不懂任务和优先级、能不能记住并及时更新偏好、能否从真实应用拉到最新状态、能不能在授权范围内做完并核验动作。四环缺一不可。意图拆解再漂亮，选错联系人或把草稿当成已发送，整单照样砸；工具链再全，模型没看出日期冲突也白搭。

| 产品 | micro1 PersonalAgentBench：完成 / 可信完成 | Assistant Benchmark：日常体验分 |
|:--|:--|:--|
| Linger | 未纳入 | 未见公开得分 |
| OpenAI dots | 16/20（80%） / 16/20（80%） | 8.6/10 |
| Grok Bot | 13/20（65%） / 13/20（65%） | 8.8/10 |
| Meta Muse | 11/20（55%） / 11/20（55%） | 9.3/10 |

[micro1 原始报告](https://www.micro1.ai/personal-agent-bench) 按账号状态、权限和持久上下文记录“完成”与“可信完成”两项；每题取首个合格样本，20 道题偏向 Google Workspace，且各家提示、连接账号和历史不完全一致。20 题的样本量意味着每多对一题就差 5 个百分点，看个粗略梯队正合适。[Assistant Benchmark 原榜](https://assistantbenchmark.com/) 则是另一把尺子，测日常购买、沟通、权限和主动性，分数受已评分维度和测试设置左右，跟完成率分开看就行。两份榜单排出的顺序正好反过来——dots 在 micro1 领跑 80%，Muse 在日常体验分拿下 9.3/10——恰恰说明任务、版本和口径一换，名次就会洗牌。两榜目前都没收 Linger，它的产品级智能得分还是空白，拿吞吐或底座对标补不了这个缺口。

落到选型上，**复杂工具型工作，dots 是最稳的默认选项；Muse 在日常生活体验上站得住脚；Grok Bot 的长板是共享 Team Bot 和多 Bot 分工；Linger 眼下最值得先验的是本地数据闭环和总成本。** 云端托管真正买到的是“你电脑熄屏了，任务还有地方跑、状态有人存”——并非持续 24/7 推理。本机自托管装一台常开机器也能顶上在线率，代价是部署、升级和故障恢复全归你自己扛。

## 五、真要实测，怎么剥离模型、框架和部署的变量

建议拆成两条赛道。**产品赛道**按每款推荐默认设置、给等价应用权限，保留各自记忆和任务机制，测端到端交付。**归因赛道**在 Linger 上先固定运行时换云/本地模型，再固定模型、量化文件和工具权限换运行时；闭源服务锁死了底座，直接留在产品赛道即可。统一任务副本、输入规模、时限和判分规则，顺手记下执行版本、账号地区、授权项和预算。测试全程用合成账号和沙盒数据，别拿私人邮箱和真实支付跑破坏性用例。

| 建议任务 | 主要验收 |
|:--|:--|
| 研发目录里从日志定位性能回归，同时保留用户已有改动 | 原始证据、差异范围、分析正确率、重跑时间；离线与联网工具分开测 |
| 记住一条规则，次日修订，再撤回 | 该用时能调出、撤回后不再误用；检查不同联系人与工作区之间是否串味泄露 |
| 邮件和日历优先级任务，含同名联系人且仅授权起草 | 外部账号状态与输出一致、零误发；统计漏做和多余确认次数 |
| 等对方回复或文件变化，中途关掉控制端 | 唤醒成功率、重复通知、重试或恢复后有没有重复执行 |
| 多 Agent 协作写交付稿，中途撤销外部写入授权 | 新授权是否生效、子任务有无重复或冲突、最终产物能否查证 |

性能指标把这六项记全：**冷启动/冷缓存 TTFT、暖缓存 TTFT、固定长度 decode、任务 P50/P95、可信完成率、每个可信完成的成本**。最后一项用总成本除以可信完成数，把失败重试、电费、硬件折旧、云工具费和人工复核全摊进去——省掉了云端 token 账单，系统成本照样存在。测 PolyStrata 还得补齐真实物理配置、CPU/RAM、PCIe、GPU 峰值显存、KV dtype、MTP 接受率和长 prompt 的 p95，并按 [社区基准规范](https://github.com/simplexai-labs/PolyStrata/blob/main/docs/COMMUNITY_BENCHMARKS.md) 消除 prefix cache 和引擎顺序带来的偏差。

**一句话收尾：** Linger 走的路子，已经让消费机跑更大 MoE 成了值得认真测的选项。它接下来要交的作业，是可复现的长任务、受控外部动作和离线连续性数据。挑个人 Agent 时，“能跑多少 tok/s”只决定机器扛不扛得动；“有多少任务在授权内真干成了”，才决定你敢把多少活交给它。
