---
title: "常驻 Agent 不用一直跑：拆解 Anthropic 架构，写一个不乱发消息的 CI 助手"
date: 2026-11-16T14:53:00+08:00
summary: "持续运行的是事件、状态和权限，模型按需唤醒就行。以 GitHub CI 观察员为例，拆出能直接试点的状态机、恢复逻辑、预算和验收标准。"
last_modified_at: "2026-12-22"
section: explainer
label: "Agent 工程"
tags: [Agent, 事件驱动, 工程实践]
demo: false
sources:
  - title: "Anthropic / William Hu：Building always-on agents（2026-11-13）"
    url: "https://claude.com/resources/articles/building-always-on-agents"
  - title: "Anthropic：Claude Managed Agents（产品页）"
    url: "https://claude.com/platform/claude-managed-agents"
  - title: "Claude Code：延迟工具调用的适用条件"
    url: "https://code.claude.com/docs/en/hooks#defer-a-tool-call-for-later"
  - title: "Anthropic：提示缓存文档"
    url: "https://platform.claude.com/docs/en/build-with-claude/prompt-caching"
  - title: "GitHub Docs：Webhook 最佳实践"
    url: "https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks"
  - title: "GitHub Docs：Actions 工作流运行 API"
    url: "https://docs.github.com/en/rest/actions/workflow-runs"
  - title: "AWS：事务发件箱与重复投递边界"
    url: "https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html"
  - title: "GitHub Docs：处理失败投递"
    url: "https://docs.github.com/en/webhooks/using-webhooks/handling-failed-webhook-deliveries"
---

常驻的应该是任务状态和授权边界，模型只在有活干时醒来。

PR 刚跑红，一分钟后自己绿了——助手该立刻打扰你，还是等确认问题还在再开口？通知发出去超时了——是对方没收到，还是收到了、只丢了回执？把这两个问题想清楚，比纠结“Agent 能不能 24 小时挂着跑”实在得多。

Anthropic 的 [《Building always-on agents》](https://claude.com/resources/articles/building-always-on-agents) 给的解法很干脆：把持续性放到模型之外，没事件就休眠，来事件就短跑一次、写回进度、退出。下面先拆原文那五个部件，再按这套思路给出一个 GitHub CI 观察员的试点设计，涵盖状态机、表结构、故障恢复和验收指标。

## 一、五个部件各管一件事

| 部件 | 解决的问题 | 容易踩的坑 |
|---|---|---|
| 收件箱（Inbox） | 用户消息、Webhook 和定时任务统一入库，等 Worker 领取 | 推送只是敲门铃，落库事件才是工作记录；单队列单活只约束这一条队列，系统仍可并发 |
| 定时器（Timers） | 存好将来的回访和周期任务，到期投递事件 | 定时器不直接唤起模型；重复触发、停机补跑和取消都得有规则 |
| 记忆（Memory） | 让下次短跑知道上次进度、用户偏好和说过什么 | 会话记录用来续聊，业务账本要单独存；外部事实留可查指针，权限永远独立于记忆 |
| 权限（Permissions） | 区分自动执行、明确禁止和人工确认 | 模型只管提议，执行层独立裁决；等审批时直接结束本次 run，把 Worker 让出来 |
| 发件箱（Outbox） | 控制什么时候把结果送给人，而不是把每一步都推出来 | 简单场景原文允许直接发；正式发件箱负责节流和恢复，只送一次还得靠幂等和对账 |

原文专门分清了 run 和 session。run 是一次有起止的执行，session 是承载消息和工具调用的对话记录。用户回复可以续上旧 session，独立事件另开一个就行。跨跑保留的状态要单独存，否则换会话、压上下文或换模型，任务就会丢。我会把三类信息彻底分开：会话负责恢复对话，文字笔记记偏好，结构化账本记待办和外部操作结果。哪怕摘要改写了，“已发”也不能变回“待发”。

这套设计的价值在于把运行时长和服务持续性拆开了。模型休眠时不消耗连续推理 token，但数据库、轮询、日志、通知和待命 Worker 的开销照样在跑。原文的成本降幅测于特定 benchmark；落到你的系统里，实际能省多少要扣掉这些底座开销。至于 [Claude Managed Agents](https://claude.com/platform/claude-managed-agents)，把它当成一层可替换的执行器就行。决定托管还是自建前，先查清两件事：它替你持久化了哪层状态，审批和投递能不能对账。

## 二、先做个窄任务：只读 GitHub CI 观察员

试点范围故意收得很窄：一个公开仓库，一个固定私有通知目的地，只盯白名单里的 Actions 工作流。规则写死：最新 PR head 上同一个工作流最终失败、且持续满 2 分钟，通知一次；已报红的失败在同一 head 上转绿，再通知一次恢复。新提交顶掉旧 head 时撤销旧候选，旧 SHA 的红灯不算当前阻塞。用户可以随时暂停和查看状态。首版只读：不改 PR、不重跑、不发评论、不合并，也不上传完整日志。

| 决策点 | 首版做法 |
|---|---|
| 输入 | GitHub App Webhook，只订必需事件；配合定时对账补漏 |
| 服务 | 轻量 HTTP 接收器、Postgres、API 查询 Worker 和通知派发 Worker；同一套部署里分进程跑 |
| 事实判定 | 代码查 GitHub API，核对当前 PR head、工作流和 run attempt；只对明确关联 PR 的工作流发通知，试点只启能稳定绑定实际 PR head 的工作流 |
| 模型 | 可选。把已核实的失败步骤和来源链接压成两句话；超时、输出不合规或超预算就退回模板 |
| 通知出口 | 试点先写自己的私有收件列表，按逻辑消息 ID 唯一展示；接第三方渠道时再逐个验证重试语义 |

最关键的取舍是：先把“失败还在不在、值不值得打扰”写成确定性规则，别先交给提示词。模型只做有价值的语言工作。纯模板够用，首版就先不开模型；以后真要解释多个失败的共因，再加摘要做 A/B。

## 三、把流程落到可实现的程度

```text
Webhook → 验签 → Inbox 落库 → 快速应答
定时扫描 / 对账 ──────────────┘
          ↓
Worker 取有效租约 → 查 PR 当前 head 与工作流结论
          ↓
同一事务：更新事件与状态；到时复查、生成通知意图或静默
          ↓
Outbox → 派发 / 对账 → 私有通知列表
```

1. 接收：HTTP 2xx 只代表事件已落库。按 [GitHub Webhook 最佳实践](https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks)，用原始请求体验签，校验仓库安装和事件白名单，按 `(source, delivery_id)` 去重。验签通过才写入，落库成功才回 2xx，接收路径不挂模型。GitHub [不会自动重投失败交付](https://docs.github.com/en/webhooks/using-webhooks/handling-failed-webhook-deliveries)，定时对账少不了。我建议先每 5 分钟对账一次：分页查当前 open PR 和最新 head 对应的 runs（见 [Actions 工作流运行 API](https://docs.github.com/en/rest/actions/workflow-runs)），每个受监控 run 单独复核 attempt。以后用增量游标，记得留重叠窗口、处理完再推进，因为 rerun 未必改变创建时间。超出回看窗或权限失效时，显式标出“观测有缺口”。
2. 领取：并发靠唯一有效提交者兜底，别指望进程永远只有一个。短事务领任务，写入租约和递增代号；外部 API 读取和模型调用放事务外。提交时在 SQL 里校验代号和业务状态版本，超时接管后就算旧 Worker 恢复，旧结论也写不进去。首版同一 PR 串行、不同 PR 并发，免得一条慢日志分析阻塞全仓。
3. 归并：传输去重只拦同一条推送重复抵达；Webhook 和对账会给同一故障发不同 ID，业务去重得单独做。业务状态按 `仓库 / PR / head SHA / workflow_id` 分组，以 API 复查的 run attempt 为准，不按抵达顺序覆盖。发件箱按 `业务键 / 故障轮次 / 通知类型` 去重。重跑进行中算未定态，先挂起旧失败候选，等新执行出终态再处理。一轮失败到恢复只报警一次；恢复后再红，开新轮次。从没报过红灯的短暂故障，静默跳过，不发恢复提醒。
4. 定时：两分钟等待是业务状态，别让模型睡两分钟。初次确认红灯就写 `due_at`；调度器在同一事务里把到期复查写入 Inbox 并更新定时器，事件按 `(timer_id, scheduled_for)` 去重。停机补跑时，常规巡检合并为一次最新全量核对，不用积攒几十个旧 tick；审批过期和即时失败复查保持独立，不能被旧事件覆盖。时间戳存 UTC；以后支持当地日程，再另存时区和补跑语义。
5. 发送：数据库事务锁住的是“发送意图”，对方收没收到要另外确认。按[事务发件箱模式](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)把业务状态和 outbox 放进同一事务提交，避免“事办完了但忘了发”。试点自带私有收件列表，dispatcher 可以在一个数据库事务里按消息 ID 插入并标记已写入。接第三方渠道时，优先用官方幂等键；超时又查不到是否接收，标成 `unknown` 并对账，别盲目重发。发出前再核对状态版本、暂停状态和目的地授权。消息一旦被外部接收，数据库回滚也撤不回来；落进收件箱也只说明投递完成，用户读没读另算。

最少四张表就够启动：

- `inbox(delivery_key, payload_ref, status, lease_until, lease_epoch, attempts)`
- `timers(timer_id, due_at, schedule_rule, status)`
- `subjects(domain_key, state, version, incident_generation, source_ref)`
- `outbox(message_key, subject_version, recipient_ref, status, provider_ref)`

同时留结构化运行审计：输入引用、规则版本、决策理由、模型预算和派发结果。原文日志默认不进记忆，密钥和用户授权凭证不碰模型。首版状态迁移如下：

| 当前条件 | 动作与下一状态 |
|---|---|
| 最新 head 红灯，观察期未满 | 进 `failure_pending`，登记到期复查，不发消息 |
| 到期仍红且观测新鲜 | 当前轮次失败通知入队；投递确认后标记已通知 |
| 满期前恢复或 head 变化 | 撤销候选，按新事实更新，不补发旧告警 |
| 已通知的失败在同一 head 恢复 | 按本轮 ID 写一次“恢复”；再失败开新轮 |
| API 不可达或事件关联不明 | 退避、对账，把未知态与绿灯分开 |
| 重试超过阈值 | 进死信供人工重放，保留原身份和审计 |

## 四、试点怎么验收：权限、指标和预算一起卡住

第 1 阶段跑回放和影子模式。第 1–2 天接一个公开仓库，只收集事实不推送。用历史数据和合成事件把八类边界场景跑全：重复投递、旧失败在新成功之后抵达、同一 workflow rerun、Webhook 漏投、租约过期后旧 Worker 返回、写状态后派发器崩溃、通知回执丢失、暂停后队列里还留着通知。工具输出和日志一律当数据看，没有指令效力。根因不明就写“不确定”，模型概括只做辅助表达、不做证据。

第 2 阶段放开小流量真实通知。第 3–7 天开启私有通知，配好一键暂停和纯模板降级。我会卡这几条验收门槛：重复与乱序回归包内零重复、零过时推送；每次推送都能追到 head、run 和原始来源；人工标注的历史集里，有效失败通知的召回和精确率分别至少 95%，同时报出绝对分母、误报和漏报；Webhook 正常时，失败观察窗口结束到落进私有收件箱的 P95 低于 60 秒。漏投场景的对账恢复单独测，别混进正常路径延迟。这组指标用于小流量试点验收；升级为生产 SLA 前，还要靠更大样本的线上数据说话。

再加一个独立健康检查，每分钟查三件事：最近一次成功对账、最老待处理事件年龄、`unknown` 状态的通知数量。连续两个 5 分钟对账周期未成功，就亮出“观测中断”。静默应该意味着真没事，而不是观察员自己停摆了。

预算也要设硬顶。按每天入队 300 条原始事件算，规则合并后留 30 条值得摘要，再卡住最多 20 次模型调用，单次上限约 2,000 输入、300 输出 token——这样每天的摘要预算上限约 4 万输入 + 6,000 输出 token。在这笔假设预算之外，API 配额、入队与对账开销，以及每条有效提醒带来的阅读成本，也要分开统计。软超时、硬预算和熔断由服务层强控，不靠提示词自觉。拿不出摘要比模板更有用的证据，就直接关掉模型。[Claude 提示缓存](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)默认 5 分钟、另有 1 小时选项；跨小时唤醒的任务容易冷启动，预算按缓存未命中也能跑来设计。

扩展路径先写清楚，试点期保持只读。以后要放开“重跑某次 CI”，就把具体命令、目标 run/head、调用方、时限和权限版本封成一条审批记录；用户回复只产生审批事件，恢复执行时重新确认目标和当前许可，会话文本本身没有任何授权效力。[Claude Code 的 defer](https://code.claude.com/docs/en/hooks#defer-a-tool-call-for-later) 仅适用于非交互运行、且该轮只有一次工具调用的场景，并行调用或交互会话得另做暂停机制。哪怕首版不做写操作，也先把只读查询、模型生成和通知凭证隔离：日志里的命令、请求外发的文字或所谓审批一律无效；GitHub App 令牌只由查询进程持有，配最小范围的 Actions/PR 只读权限；模型只收精简字段和获准链接。默认只留结构化观察，不落整份日志；确实需要排查时，另走短期、受限访问的留存。

首版成败就看三件事：没漏掉真需要处理的问题、没为已消失的问题打扰人、碰到未知投递状态没乱重试。把这三条做稳，再加更聪明的判断和更广的权限。
