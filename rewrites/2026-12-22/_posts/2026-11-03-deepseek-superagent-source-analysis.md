---
title: "DeepSeek Super-agent 源码深读：从事件流到有授权边界的协作"
date: 2026-11-03T20:40:00+08:00
summary: "拆解 DeepSeek 研究原型的事件流、工单授权、并发调度和恢复机制，结合实验数据与社区实操，分析长期 Agent 的收益、成本与边界。"
last_modified_at: "2026-12-22"
section: explainer
label: "源码深读"
tags: [DeepSeek, 智能体, 开源]
demo: false
sources:
  - title: "项目理念"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/000-philosophy.md"
  - title: "固定版本"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/tree/8c32a9dc5d72c033816c6a8110b37f40cf94fba4"
  - title: "设计文章镜像"
    url: "https://xitter.cf/DeepSeekHarness/article/2116857257245987236"
  - title: "README 第 3 至 9 行"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/README.md#L3-L9"
  - title: "角色模型实现"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/role-models.ts#L8-L43"
  - title: "领域模型"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/001-domain.md"
  - title: "Engine 入口"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/engine.ts#L19-L48"
  - title: "Trigger 接收与扇出"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/intake.ts#L19-L60"
  - title: "准入与权限代码"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L167-L240"
  - title: "授权文档"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/002-authorization.md"
  - title: "默认配置"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L79-L95"
  - title: "方向检查与评估校验"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L18-L60"
  - title: "默认主动规则"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L62-L65"
  - title: "Mandate 数据结构"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/model.ts#L125-L133"
  - title: "恢复前验证"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/tickets.ts#L246-L269"
  - title: "后续消息的所有权"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/002-authorization.md#subscriptions-continuing-existing-work"
  - title: "策略变更通知"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/tickets.ts#L196-L207"
  - title: "重验证实现"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L213-L240"
  - title: "执行器实现"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/executor/dsh.ts#L24-L110"
  - title: "并发规则"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#concurrency"
  - title: "执行与后台任务"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#the-executor"
  - title: "主会话工具与等待限制"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#main-session-tools"
  - title: "SQLite Store"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/store.ts#L51-L89"
  - title: "持久化 effect"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/effects.ts#L40-L68"
  - title: "Outbox"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/outbox.ts#L21-L51"
  - title: "GitHub 渠道"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/sources/github-channel.ts#L18-L46"
  - title: "飞书渠道"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/sources/feishu-channel.ts#L19-L27"
  - title: "重启与恢复"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#restart"
  - title: "工单阶段"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#ticket-stages"
  - title: "持久化结构"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#persistence"
  - title: "模型读取接口"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#read-resources"
  - title: "memory.ts"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/memory.ts#L1-L16"
  - title: "数据保留现状"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#L482-L486"
  - title: "冯若航评论"
    url: "https://vonng.com/ai/ds-super-agent/"
  - title: "个人实践报告"
    url: "https://geekcoding101.com/posts/deepseek-dsh-superagent-deep-dive"
  - title: "Anthropic 官方工程文章"
    url: "https://www.anthropic.com/research/managed-agents"
  - title: "会话权限配置"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/sessions.ts#L137-L154"
  - title: "合并规则"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#merging"
  - title: "部署中的独立健康检查"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/006-deployment.md#L133-L141"
  - title: "执行目录与进程准备"
    url: "https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/executor/dsh.ts#L242-L261"
---

DeepSeek 开源的 `dsh-superagent-prototype` 直奔一个很具体的工程问题：编码 Agent 能独立改 bug 之后，真正拖住团队的是派单和协作。请求源源不断涌进来，谁来接？Issue、群聊和代码审查怎么串成同一件事？任务做完几天又冒出新意见，该恢复旧任务还是开新单？机器重启了，怎么避免重复回复、重复干活？

这份原型最值钱的地方，在于它把**工作状态、授权依据和人的注意力**直接写进了数据模型。哪些消息值得处理、凭什么开工、追问归谁接手、什么时候叫人拍板，都落在了明确的结构上，不再靠聊天窗口里的临场发挥硬扛。[项目理念](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/000-philosophy.md)

这也指出了接下来 Agent 产品的一道分水岭：模型能力已经摆在台面上，胜负手在于系统能不能把它组织成可持续、可追踪、少打扰人的工作流。

本文基于仓库提交 `8c32a9dc5d72c033816c6a8110b37f40cf94fba4` 做源码与文档静态阅读；配套设计文章读的是公开第三方英文镜像（页面注明为中文原文机翻）。[固定版本](https://github.com/deepseek-ai/dsh-superagent-prototype/tree/8c32a9dc5d72c033816c6a8110b37f40cf94fba4) · [设计文章镜像](https://xitter.cf/DeepSeekHarness/article/2116857257245987236)

## 一 先分清模型、Harness 与这套原型

仓库首页写得很坦诚：这是供参考的研究原型，非 DeepSeek 正式产品，离生产就绪还有距离。公开代码经过整理，与内部版本和配套设计文章都有出入，文章里一部分设想还没落地。[README 第 3 至 9 行](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/README.md#L3-L9)

看代码前先切开三层：

- **模型**：负责理解、推理和生成。这个仓库没发新权重，也和模型训练无关。
- **DeepSeek Harness**：运行时底座，提供会话、工具、模型调用和后台任务。
- **dsh-superagent**：跑在 Harness 上的 bundle，监听一个 GitHub 仓库的事件（也可接飞书），把消息转成有授权依据的工单，再协调执行和回复。

`src/app/role-models.ts` 的写法印证了这种分层：宿主解析 provider、model 和 reasoning effort，只给新会话设置角色模型，不动全局默认配置。协调和执行可以配不同模型，上限则由 Harness 实际接通的能力决定。[角色模型实现](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/role-models.ts#L8-L43)

调度做得好不好，量的是模型外面这层软件的工程水平，和模型代码能力涨没涨是两码事。下面拆开看这层软件到底增加了哪些实打实的能力。

## 二 源码的中心是一张工单账本

只画 Router 和 Worker 两个框，会看漏项目真正的重心。

`docs/001-domain.md` 定了一组贯穿代码、工具和界面的核心对象：Source 接入外部事件，Trigger 是不可变事件，Thread 是同一讨论里的事件序列，Ticket 是获准执行的工作单元，Mandate 记录授权范围与依据，Assignment 把工单派给执行器，Subscription 把工单和讨论绑在一起。[领域模型](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/001-domain.md)

这里最关键的设计是把**工单、讨论和模型会话彻底拆开**。

一条讨论能拆出好几件活，一张工单也能同时跟多条讨论；同一张工单可以多次派工，做完后还能恢复。底层会话跑完一轮，业务任务往往还在路上，所以代码用独立的 Ticket 状态管进度，把 Session 状态和项目状态分开。

这直击一个常见坑：任务进度该跟着业务事实走，跟着“模型停没停输出”走一定会乱套。代码写好等审查，和任务彻底做完，是两回事。两者混为一谈，后续审批、CI 变化和补充意见就全得靠人肉重新解读。

顺着 `src/core/engine.ts` 和 `src/core/intake.ts` 能捋出整条事件链路：

1. Source 把平台事件转成 Trigger，入口先去重、卡来源范围。
2. Trigger 落盘，同时投递给订阅了相关 Thread 的工单，充当后续上下文。
3. 没被执行器接手的人类消息，以及其他需要独立判断的事件，进入 Eval 路径。
4. 准入通过后，创建带 Mandate 的 Ticket，再经 Assignment 拉起执行器。
5. 执行结果压成结构化报告，驱动回复和状态流转。

注意第 2 步排在“要不要新建工单”前面。有了这个顺序，代码审查意见、CI 状态和后续讨论会直奔在途任务，省掉每条消息都重新派单的开销。[Engine 入口](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/engine.ts#L19-L48) · [Trigger 接收与扇出](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/intake.ts#L19-L60)

我认为这套账本比“多个 Agent 一起聊天”实在得多。模型迟早会换，但团队始终要查清：每条请求去了哪、凭什么接下、此刻归谁负责。

## 三 主动工作被拆成代码准入与语义判断

听到“主动”，很容易以为是让模型见什么干什么。公开版的默认策略克制得多。

第一关是确定性 gate，查来源、发件人、有没有直接 @ Agent、允许名单、机器人身份和来源准入配置。过了这一关才轮到模型看语义：是不是具体请求、方向定没定、符不符合团队规则。明确请求和推断候选走的是两条路——机器人发一段指令风格的文本，过不了身份校验，拿不到明确请求的资格。[准入与权限代码](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L167-L240)

针对推断候选，系统开了三档：`off` 直接拒，`observe` 只记判断不执行，`auto` 才真放行。**默认是 `observe`。** 合格的明确请求照常开工，团队可以先观察系统原本打算接哪些活，心里有数再开自动执行。[授权文档](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/002-authorization.md) · [默认配置](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L79-L95)

卡得更细的检查在 `directionAllowed()` 里。推断候选想过关，模型必须交出结构化判断：有明确实现意图、目标已确定、无需待拍板的设计决策，同时至少命中一条启用规则并给出意图依据。宿主会验字段完整度，空口说“我觉得值得做”直接拦下。符合准入条件的明确请求则走 `orchestrator_route` 直接接单，免去逐条匹配主动规则。[方向检查与评估校验](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L18-L60)

默认主动规则同样收得很窄：改文案、修标点、订正已有翻译，以及目标明确的小范围视觉调整。代码刻意把“有人觉得不好看”和“已经有可执行的改法”切开，挡住模型顺手重做整个产品。[默认主动规则](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L62-L65)

这种分工很干净：代码管身份、模式和结构完整性，模型管意图和上下文，把概率判断关进可检查的笼子里。字段结构让每次放行都可审计，而判断本身的对错依然吃模型的理解力——所以 `observe` 模式最大的价值是攒误判样本、调规则、摸清边界。

## 四 Mandate 让授权跨越任务生命周期

比起普通 Agent 演示，这份源码更下功夫的地方在于：任务接下之后，权限跟着时间怎么走。

Mandate 存下了接单时的策略版本、工作范围、请求强度、命中规则和来源发件人身份。工单完结后这份记录继续保留；后面有人类消息追进来，符合条件的旧工单按当前策略重验通过就能恢复。一旦人工叫停，授权当场撤回，旧单再想动就得重新接单。[Mandate 数据结构](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/model.ts#L125-L133) · [恢复前验证](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/tickets.ts#L246-L269)

这样既记住了“当初让你干什么”，又在重启旧活前核对“现在的授权还作不作数”。碰到跨好几天、过好几轮审查的开发任务，这比每条消息都从零评估顺手得多。

另一条铁律是：**来新上下文，权限原地不动。** 订阅线程里的机器人消息、CI 结果和日常讨论会送到执行器手里，角色仅限上下文，工单边界照旧。执行器觉得新要求超范围，就得把消息退回主会话重新路由；直到没有工单再认领它，才重新进 Eval。

这套归属权也消除了双头处理：某条人类追问既然归了执行器，主会话就不能再私自接单、附加、忽略或重评，下一拍谁说了算写得清清楚楚。[后续消息的所有权](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/002-authorization.md#subscriptions-continuing-existing-work)

策略更新时的行为边界也要看准：正在评估的候选作废重排，受影响的活跃工单收到变更通知，在途任务本身照常跑到自然停点；已结束的工单等到恢复时才重验 Mandate。也就是说，它管的是工单级授权生命周期，工具调用级的实时撤权在源码之外。[策略变更通知](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/tickets.ts#L196-L207) · [重验证实现](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L213-L240)

我会按三层去落权限治理：业务层存授权依据，执行层卡实际能力，代码托管平台守审查和合并门槛。把三层全交给提示词，流程画得再漂亮也约束不住真实风险。

## 五 并发设计把人的插话放在新任务之前

每个 Ticket 独占一个 Executor Session 和工作目录，执行器啃细节，主会话管协调。默认普通 worker 并发上限是 3，另给人的追问和状态查询留出 1 个专属槽位——新任务再多，也堵不住人插话跟进旧任务。[执行器实现](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/executor/dsh.ts#L24-L110) · [并发规则](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#concurrency)

这个取舍我很认同。光把吞吐跑满没用，一旦你喊“先停一下”，它永远占线，根本没法协作。

长命令也按响应性问题处理。路由和 worker 预设把前台 shell 等待卡在 5 秒，超时的自动转后台，结果走事件回传。这样一来，长命令还在跑，新输入就能在后续推理步骤里被接住，响应时机跟着推理步骤和调度周期走。[执行与后台任务](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#the-executor)

源码同样给主会话加了等待限制，但“协调者别自己读代码干重活”还没靠工具权限彻底锁死：公开版主会话依然握有部分 shell 和读取工具，文档坦白说这里用到了提示词规则。看任何 Agent 架构图都要多核实一层——职责分离到底靠代码、预设，还是靠提示词撑着。[主会话工具与等待限制](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#main-session-tools)

## 六 可靠性来自持久化副作用与失败账本

多 Agent 系统最爱在模型拍板之后出岔子，也是演示最容易藏住的地方。接下工单到拉起执行器之间崩了，任务会不会石沉大海？回复发出去网络断了，重试会不会刷两条？活干完了没来得及写状态，重启会不会重改一遍？

原型的解法是把状态和副作用都放进事务。`src/app/store.ts` 走 SQLite，开了 WAL 和 `synchronous=FULL`；业务状态与待执行 effect 同事务落库，提交完再动外部接口。`src/app/effects.ts` 则负责按键合并、代际检查、重试和退避。[SQLite Store](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/store.ts#L51-L89) · [持久化 effect](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/effects.ts#L40-L68)

对外回复另起一张 Outbox，记录待发、已发和丢弃等状态。同一工单发往同一会话的消息按顺序排；排在前面的消息连挂 3 次就标成问题，不再卡死后面的队列。GitHub 渠道查消息标记，飞书渠道带幂等标识，把重试重发的概率压下去。[Outbox](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/outbox.ts#L21-L51) · [GitHub 渠道](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/sources/github-channel.ts#L18-L46) · [飞书渠道](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/sources/feishu-channel.ts#L19-L27)

发评论、推代码、调远端服务都落在本地数据库事务边界外，网络结果悬而未决时仍得去核对外部事实。项目自己的恢复文档也直说：执行器动手重做前，先查目录、git 历史和 GitHub。[重启与恢复](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#restart)

另一个狠实用的设计是把失败摆到明面上。`ready`、`blocked`、`failed`、等待回答、投递失败各归其位，面板直接读结构化记录决定什么该叫人。只要 Agent 失败了，状态就是失败，没法靠再吐几段流畅文本糊弄过去。人也不用通读会话日志，扫一眼就知道谁等审查、谁缺输入、谁在后台正常跑。[工单阶段](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#ticket-stages)

## 七 记住业务事实与拥有长期记忆仍是两件事

别急着把这套持久化吹成“永久记忆”，源码干的事具体得多。

公开版存下了 Trigger、Thread、Ticket、Decision、授权依据、发送回执和版本化配置等业务状态，会话历史归 Harness 管。模型按资源 ID 调取相关工单、消息、线程和报告，接口带紧凑预览和分页，避免把整个库一口气塞进上下文。[持久化结构](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#persistence) · [模型读取接口](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#read-resources)

跨回合接着干活，这套够用；说到长期知识整合，还是空白。顺带排个雷：仓库里的 `src/core/memory.ts` 只是领域测试和临时 Engine 实例用的内存仓库实现，跟训练出来的长期记忆毫无关系。[memory.ts](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/memory.ts#L1-L16)

文档也直接摊牌：眼下没有旧记录清理机制，多类状态会一路涨下去。真跑成长期服务，这迟早是个运维问题。[数据保留现状](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#L482-L486)

把所有历史原样存下来，只解决了“数据还在不在”。真正的长期记忆还得啃下检索、过期和边界三块骨头：该捞哪条、哪条早就作废、哪条严禁跨权限使用。跑得越久，冲突消解、遗忘和权限变更越要命，光堆上下文长不出好判断。

## 八 实验显示了调度收益，也显示了 token 代价

配套设计文章公布了一组端到端调度实验：每轮约 300 条消息，夹着约 20 条工作请求，每种方案跑 5 轮，编码环节由耗时工具模拟。完成时间从发出请求算到结果消息落地，缓存读取 token 把全部会话加在一起。测的是调度与协调，真实代码质量不在测量范围内。[实验来源 第 7.1 节 第三方镜像](https://xitter.cf/DeepSeekHarness/article/2116857257245987236)

| 设计 | 完成时间 p50 | 完成时间 p95 | 每轮缓存读取 token |
| --- | ---: | ---: | ---: |
| Super-agent | 12.4 分钟 | 15.7 分钟 | 23.2M |
| 去掉直通机制 | 12.6 分钟 | 15.5 分钟 | 31.8M |
| 单 Session 加 subagent 中性提示词 | 20.4 分钟 | 29.5 分钟 | 6.1M |
| 单 Session 加 subagent 委派优先提示词 | 13.8 分钟 | 29.0 分钟 | 10.8M |

第一眼最直观的结论是：**稳定委派本身就是性能**。单 Session 靠中性提示词跑时，p50 拖到 20.4 分钟、p95 飙到 29.5 分钟；改成委派优先后 p50 压到 13.8 分钟，长尾 p95 却还悬在 29.0 分钟。用户等到的延迟，除了模型吐字速度，更大一块取决于请求有没有堵在协调会话里，以及无关消息有没有反复打断执行。

第二眼要看账本。独立会话要付上下文开销，Super-agent 的 p95 压到了 15.7 分钟，代价是每轮烧掉 23.2M 缓存读取 token，是委派优先单 Session 的两倍多。速度快和省资源是两条独立指标。想算真实总费用，这张表还缺输出 token、非缓存输入、模型单价和其他工具成本。

第三眼盯住直通机制。有直通（12.4 / 15.7 分钟）和没直通（12.6 / 15.5 分钟）的完成时间几乎打平，差别全砸在了缓存读取上：以无直通为分母，加直通省了约 27%；换以有直通为分母，去掉直通多了约 37%。引用同一组数时，别把两个分母混着讲。

这组数字的适用范围止步于 5 次模拟运行。放到真实仓库里验收，建议盯死正确率、回归缺陷、人工审查耗时、返工率和总成本；至于省没省团队注意力，直接数打断次数、人工接管和误报，拿 p95 延迟替代太糙了。

## 九 业界讨论的分歧在工作上下文是否足够显式

眼下外部讨论主要是架构评论和小规模实操，离行业共识还远。

冯若航认可异步派单的工程价值，但要求工作上下文更显式：仓库、机器、规则、权限和历史决定，别全指望一个全局 Router 去猜。他主张用群聊或项目空间装上下文，让不同模型围绕可迁移的共享状态协作。[冯若航评论](https://vonng.com/ai/ds-super-agent/)

这条建议抓得很准：你可以对用户藏起底层 Session，但得让人一眼看清这活归哪个项目、跑在哪台环境、手握什么权限。藏实现细节和露业务边界，完全不冲突。

再核对源码，原型倒也没走到“全靠 Router 瞎猜”的地步——Source、Thread、Ticket、Mandate 和 Subscription 都是显式对象。真正棘手的拷问在扩容之后：从单仓库扩到多项目、多团队，这套映射和授权还能不能保持清爽？模型判断范围时，需要补多少显式界面和确定性规则来托底？

GeekCoding101 发过一份 Apple Silicon Mac 上的小仓库实操记录：首个工单约 25 分钟，拿到带回归测试的 PR 约 1 分 42 秒，自述总 API 花费 0.06 美元。该测试只跑了少量预置问题，代码停在提交 `6337fc8`，和本文快照版本不同。[个人实践报告](https://geekcoding101.com/posts/deepseek-dsh-superagent-deep-dive)

这份记录印证了接单、修复、追问、恢复这条链路能跑通；换到大仓库，任务体量、验证难度和缓存条件全变，耗时和花费都得重测。

再看厂商一手资料。Anthropic 在 2026 年 4 月的 Managed Agents 工程文章里，同样把持久会话日志、Harness 和执行环境拆开，强调组件独立恢复，并把凭据放在执行环境之外。[Anthropic 官方工程文章](https://www.anthropic.com/research/managed-agents)

两边走到一块的信号很明确：长期 Agent 的工程重心正在往会话之外的状态、执行环境和身份边界挪。产品入口长得各不相同，要啃的恢复与隔离难题却如出一辙；至于最后哪套架构跑赢，现在定论还早。

## 十 安全边界决定它能进入什么样的工作现场

公开原型把风险摊得很明白：Executor 直接拿操作者的 OS 身份跑命令，逐次审批默认关着；工作目录和命令包装只是默认环境，无安全隔离作用。源码里也确实配了对应的宽权限执行模式。[执行文档](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#the-executor) · [会话权限配置](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/sessions.ts#L137-L154)

合并规则同样分软硬两层。交付要求可以写上“必须审查、限制自动合并”，但宿主里没写独立的 merge 专用决策逻辑；真要硬卡审批，得靠仓库分支保护这类平台能力。[合并规则](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#merging)

前面的准入、Mandate、版本校验和审计记录，回答的是“凭什么准许它干”；机器隔离要回答的却是另一题：“万一判断错了，它最多能碰到什么”。

建议拿这类原型做评估的团队先画死可信范围：放进隔离环境、配最小权限账号、把生产凭据搬出执行代码，高影响动作全部拦在模型之外。安全测试重点打三处——外部消息进上下文后怎么处置、跨任务信息会不会串、叫停和撤权能不能真挡住后续动作。靠硬约束兜底，别指望模型自觉守提示词。

同样，队列能恢复、进程还活着，只说明管道通着；Agent 照样可能健康地原地打转、重复无效尝试。工程可靠性与语义进展，必须分两条线看。

## 十一 后续演进应沿可验证的缺口推进

配套设计文章还画了独立 Watchdog、执行与状态解耦、Router 扩展、长期记忆和跨边界 Agent 协作等蓝图，这些都超出了公开 bundle 的当前交付。[设计文章 第 5 至 8 节 第三方镜像](https://xitter.cf/DeepSeekHarness/article/2116857257245987236)

有两个细节要切准。公开版已经自带健康状态、重试和后台任务控制，部署文档还教操作者在另一个 Harness profile 里配每小时健康检查——基础监控早就有了，缺的是语义层面的进度监督。执行器这边，公开插件展示的是本地工作目录和进程执行，没带远程机器注册、离线重连和跨设备调度控制面；整个 Harness 底座做到哪一步，这份插件代码覆盖不到。[部署中的独立健康检查](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/006-deployment.md#L133-L141) · [执行目录与进程准备](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/executor/dsh.ts#L242-L261)

顺着源码里的真实缺口，下面五个方向比“还能再塞多少 Agent”更值得盯：

**第一，从能恢复走到能判断有没有前进。** 现有状态机能记失败、重试和等待；下一步得认出任务有没有跑偏、有没有掉进低价值死循环。监督者自身的权限、误判和停手条件也得卡死，免得监控变成一层新的自动化噪声。

**第二，从单仓库上下文走到显式工作空间。** 每个工作空间把仓库、执行位置、人员权限和交付规则绑清楚。跨项目任务走可审计的交接，光拉长 Router 上下文解不了题；信息共享和隔离得作为正式设计对象摆上桌面。

**第三，从工单授权走到执行能力约束。** 记下 Mandate 只是第一步，高风险动作还得有独立权限检查、可靠撤权和凭据隔离。授权账本一旦和实际能力脱节，系统就会一边“知道不该做”，一边“手里照样能做”。

**第四，从只管存走到治理长期状态。** 保留多久、怎么归档、如何检索、过期知识和权限变化怎么处置，全要有硬规矩。换个模型或换个执行器，还能不能准确读懂历史工作，才是可迁移性的真考题。

**第五，从调度实验走到端到端价值评估。** 下一轮公开测评应该把成功率、人工干预、返工、延迟和完整成本摆在同一张表上，把任务取消、权限变更、服务中断和跨线程协作全测一遍。成功路径和失败路径一起量，才知道哪些复杂度真换回了收益。

## 结语

`dsh-superagent-prototype` 是份很值得拆开的工程样本：它把源源不断的外部消息，变成了有来源、有范围、有状态的工单，又给后续追问、失败恢复和人的介入铺好了明路。

它离“复杂研发无人托管”和“通用自主系统”还差得远，但把问题往前推了一大步：团队缺的早就不只是一个会调工具的模型，而是一套能守住授权依据、分清责任、扛住恢复、并在该叫人时把问题摆到眼前的系统。

往后比拼 Agent，除了看谁能攻下单次难题，更要看谁能在更长的周期、更杂的环境里稳稳交货，同时把人的管理成本压得更低、更可预期。
