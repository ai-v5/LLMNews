---
title: "DeepSeek Super-agent 源码深读：从事件流到有边界的自主协作"
date: 2026-11-03T20:40:00+08:00
summary: "从事件流、工单授权、并发调度与恢复机制读懂 DeepSeek 的研究原型，结合实验和社区评论分析长期 Agent 的价值、成本与边界。"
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
editorial_version: v2
last_modified_at: '2026-12-26'
---


DeepSeek 开源的 `dsh-superagent-prototype` 直奔一个很具体的工程问题：编码 Agent 能独立改 bug 之后，真正拖住团队的是派单和协作。请求源源不断涌进来，谁来接？Issue、群聊和代码审查怎么串成同一件事？任务做完几天又冒出新意见，该恢复旧任务还是开新单？机器重启了，怎么避免重复回复、重复干活？

这份原型最值钱的地方，在于它把**工作状态、授权依据和人的注意力**直接写进了数据模型。哪些消息值得处理、凭什么开工、追问归谁接手、什么时候叫人拍板，都落在了明确的结构上，不再靠聊天窗口里的临场发挥硬扛。[项目理念](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/000-philosophy.md)

这条路线能帮助解释 Agent 产品接下来的一项核心竞争：模型已经能做的事，系统能否把它们组织成可持续、可追踪、少打扰人的工作流程？

本文截至 2026 年 11 月 3 日，固定分析公开仓库提交 `8c32a9dc5d72c033816c6a8110b37f40cf94fba4`，采用源码与文档静态阅读，未独立部署或运行测试。设计文章通过公开的第三方英文镜像查阅，该页注明为中文原文的机器翻译；文中将开源实现、设计设想、作者实验和社区实践分开讨论。[固定版本](https://github.com/deepseek-ai/dsh-superagent-prototype/tree/8c32a9dc5d72c033816c6a8110b37f40cf94fba4) · [设计文章镜像](https://xitter.cf/DeepSeekHarness/article/2116857257245987236)

## 一 先分清模型、Harness 与这套原型

仓库首页把边界写得很清楚：这是供参考的研究原型，不是 DeepSeek 正式产品，也不应直接当作生产就绪的软件。公开代码经过整理，与团队内部版本及配套设计文章并不完全一致，文章中的部分方向尚未实现。[README 第 3 至 9 行](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/README.md#L3-L9)

理解项目，最好区分三个层次。

- **模型**：负责理解、推理和生成。这个仓库没有发布新的基础模型权重，也不是一次模型训练成果。
- **DeepSeek Harness**：运行时底座，提供会话、工具、模型调用和后台任务。
- **dsh-superagent**：跑在 Harness 上的 bundle，监听一个 GitHub 仓库的事件（也可接飞书），把消息转成有授权依据的工单，再协调执行和回复。

源码里的模型配置进一步说明了这种分工。`src/app/role-models.ts` 的写法印证了这种分层：宿主解析 provider、model 和 reasoning effort，只给新会话设置角色模型，不动全局默认配置。协调与执行可以采用不同配置，但最终能用什么模型，仍取决于 Harness 的实际连接和能力。[角色模型实现](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/role-models.ts#L8-L43)

因此，评价它时不能把“系统更会并发调度”直接写成“模型代码能力提高”，也不能把架构探索当成某项正式服务的功能清单。本文关心的是，现有模型外面的这一层软件，究竟增加了哪些可验证的能力。

## 二 源码的中心是一张工单账本

只画 Router 和 Worker 两个方框，很容易漏掉项目真正的工程重心。

`docs/001-domain.md` 定了一组贯穿代码、工具和界面的核心对象：Source 接入外部事件，Trigger 是不可变事件，Thread 是同一讨论里的事件序列，Ticket 是获准执行的工作单元，Mandate 记录授权范围与依据，Assignment 把工单派给执行器，Subscription 把工单和讨论绑在一起。[领域模型](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/001-domain.md)

这里最关键的设计是把**工单、讨论和模型会话彻底拆开**。

同一条讨论可以产生多项工作，一个工单可以关注多个相关讨论；工单可以经历多次派工，也可以在完成后恢复。底层模型会话的某一轮结束，并不意味着业务任务已经结束。代码用独立的 Ticket 状态表达这些关系，没有直接把 Session 状态当成项目管理状态。

这解决了一个经常被忽视的问题：Agent 的工作进度应该由业务事实决定，而不能只由“模型这次是否停止输出”决定。例如，代码已经准备好等待审查，与任务已经完成，是两个不同的状态。系统若把它们混为一谈，后续审批、CI 变化和补充意见就只能靠人重新解释。

从 `src/core/engine.ts` 和 `src/core/intake.ts` 可以追到一条完整的事件路径：

1. Source 把平台事件转成 Trigger，入口先去重、卡来源范围。
2. Trigger 落盘，同时投递给订阅了相关 Thread 的工单，充当后续上下文。
3. 没有被工单执行器接手的人类消息，以及需要独立判断的其他事件，进入 Eval 路径。
4. 准入通过后，创建带 Mandate 的 Ticket，再经 Assignment 拉起执行器。
5. 执行结果压成结构化报告，驱动回复和状态流转。

订阅投递发生在“是否创建新工作”的判断之前。有了这个顺序，代码审查意见、CI 状态和后续讨论会直奔在途任务，省掉每条消息都重新派单的开销。[Engine 入口](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/engine.ts#L19-L48) · [Trigger 接收与扇出](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/intake.ts#L19-L60)

我的判断是，这比“多个 Agent 一起聊天”更接近可复用的系统能力。参与执行的模型可以变化，但团队仍需要知道每个请求去了哪里、为什么被接下、现在由谁处理。

## 三 主动工作被拆成代码准入与语义判断

“主动”最容易被误读成模型看到什么就决定做什么。公开实现的默认选择明显更谨慎。

第一关是确定性 gate，查来源、发件人、有没有直接 @ Agent、允许名单、机器人身份和来源准入配置。过了这一关才轮到模型看语义：是不是具体请求、方向定没定、符不符合团队规则。明确请求和推断候选走的是两条路——机器人发一段指令风格的文本，过不了身份校验，拿不到明确请求的资格。[准入与权限代码](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L167-L240)

对推断出来的候选，系统提供三种模式：`off` 不接受这类候选，`observe` 只记录判断，`auto` 才允许符合条件的候选进入执行。**默认是 observe。** 合格的明确请求照常开工，团队可以先观察系统原本打算接哪些活，心里有数再开自动执行。[授权文档](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/002-authorization.md) · [默认配置](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L79-L95)

对推断候选的完整 assessment，更具体的限制藏在 `directionAllowed()` 里。模型必须给出结构化判断：存在实现意图，目标不是未确定状态，并且不需要尚未做出的设计决策。这条路径接单还必须至少匹配一条启用规则，并提供意图依据。宿主会验证规则评估是否完整，而不是只接收一句“我认为值得做”。符合准入条件的明确请求则走 `orchestrator_route` 直接接单，免去逐条匹配主动规则。[方向检查与评估校验](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L18-L60)

默认主动规则同样收得很窄：改文案、修标点、订正已有翻译，以及目标明确的小范围视觉调整。代码特意区分“有人觉得不好看”和“已有可执行的修改方向”，不允许把前者自动扩展成重新设计产品。[默认主动规则](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L62-L65)

这套分工的价值，是让概率判断受到可检查条件的约束。代码适合判断身份、模式和结构是否满足要求，模型适合理解意图与上下文。二者都不能替代另一方。

不过，结构化字段只让判断过程可校验，并不能证明语义判断一定正确。“目标是否已经确定”仍然需要模型理解。因此，observe 模式的重要性不只是保守：它给团队留下了收集误判、调整规则和检验边界的阶段。

## 四 Mandate 让授权跨越任务生命周期

比起普通 Agent 演示，这份源码更下功夫的地方在于：任务接下之后，权限跟着时间怎么走。

Mandate 存下了接单时的策略版本、工作范围、请求强度、命中规则和来源发件人身份。工单完结后这份记录继续保留；后面有人类消息追进来，符合条件的旧工单按当前策略重验通过就能恢复。一旦人工叫停，授权当场撤回，旧单再想动就得重新接单。[Mandate 数据结构](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/model.ts#L125-L133) · [恢复前验证](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/tickets.ts#L246-L269)

这可以理解为：系统既记得“曾经让你做过什么”，也要检查“现在这项授权是否还成立”。碰到跨好几天、过好几轮审查的开发任务，这比每条消息都从零评估顺手得多。

与此同时，**上下文到达不等于授权扩大。** 订阅线程里的机器人消息、CI 结果和日常讨论会送到执行器手里，角色仅限上下文，工单边界照旧。工单仍应受原有范围约束。执行器认为新请求超出范围时，需要把消息交回主会话重新路由；只有没有其他工单继续拥有该消息时，才重新进入评估。

这层设计还防止协调者与执行者同时处理同一条追问：某条人类后续消息已经由执行器负责时，主会话不能再随意接受、附加、忽略或重新评估它。系统为“谁负责接下来的决定”建立了明确所有权。[后续消息的所有权](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/002-authorization.md#subscriptions-continuing-existing-work)

边界同样需要讲清楚。策略改变会使正在评估的候选失效并重新排队，也会向受影响的活跃工单发送变更信息，**不会立即硬停所有在途工作**。结束的工单恢复时，才进行对应的 Mandate 重验证。它是一套工单级授权与生命周期机制，还不能描述成实时收回每一次工具调用权限的能力系统。[策略变更通知](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/tickets.ts#L196-L207) · [重验证实现](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/policy.ts#L213-L240)

对于工程团队，这意味着权限治理需要分层：业务层保存授权依据，执行层限制实际能力，代码托管平台再执行审查与合并要求。把三者都交给提示词，会让一条看似完善的流程失去真正的约束力。

## 五 并发设计把人的插话放在新任务之前

每个 Ticket 独占一个 Executor Session 和工作目录，执行器啃细节，主会话管协调。默认正常 worker 并发数为 3，同时给人的后续消息或状态请求留出一个额外槽位；新任务不能持续占满队列，让人无法继续已有任务。[执行器实现](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/executor/dsh.ts#L24-L110) · [并发规则](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#concurrency)

这种优先级很有代表性。系统并不只追求把机器跑满，也要为人的纠正与决策保留响应能力。一个吞吐量很高、却总在用户说“先停一下”时忙不过来的 Agent，很难成为可靠的协作者。

长命令也按响应性问题处理。路由和 worker 预设把前台 shell 等待卡在 5 秒，超时的自动转后台，结果走事件回传。这样，新输入可以在后续模型步骤被处理，而不必等一条长命令跑完。这里的“随时响应”仍受当前推理步骤与调度时机限制，不能理解为任意时刻都能中断模型计算。[执行与后台任务](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#the-executor)

源码还为主会话设置了等待限制，但协调者“不要自己读代码做重活”并不是一个完全由工具权限强制实现的隔离。公开版本的主会话仍具备部分 shell、读取等工具，文档明确承认相关约束包含提示词规则。这一点也提醒我们，设计图上的职责分离，需要逐层检查它到底由代码、预设还是提示词保证。[主会话工具与等待限制](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#main-session-tools)

## 六 可靠性来自持久化副作用与失败账本

多 Agent 系统最容易被演示掩盖的问题，往往发生在模型已经作出决定之后。

如果“接下工单”和“启动执行器”之间崩溃，会不会留下永远没人处理的任务？回复发出去网络断了，重试会不会刷两条？如果工作已经完成，但结果尚未写回，重启会不会重复修改？

原型的解法是把状态和副作用都放进事务。`src/app/store.ts` 走 SQLite，开了 WAL 和 `synchronous=FULL`；业务状态与待执行 effect 同事务落库，提交完再动外部接口。`src/app/effects.ts` 则负责按键合并、代际检查、重试和退避。[SQLite Store](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/store.ts#L51-L89) · [持久化 effect](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/effects.ts#L40-L68)

对外回复还有独立的 Outbox。它保存待发、已发与丢弃等状态，同一工单发往同一会话的消息通常按顺序等待；较早消息连续失败三次后会被标记为问题，不再阻塞后续消息。GitHub 渠道查消息标记，飞书渠道带幂等标识，把重试重发的概率压下去。[Outbox](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/outbox.ts#L21-L51) · [GitHub 渠道](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/sources/github-channel.ts#L18-L46) · [飞书渠道](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/sources/feishu-channel.ts#L19-L27)

这些是实质性的工程措施，但仍不应该概括成“所有外部动作都只执行一次”。发送评论、推送代码、调用远端服务与本地数据库事务处在不同边界，结果不确定时仍需要核对外部事实。项目自己的恢复文档也直说：执行器动手重做前，先查目录、git 历史和 GitHub。[重启与恢复](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#restart)

另一个有用的取舍是失败显式化。`ready`、`blocked`、`failed`、等待回答、投递失败等状态有不同含义，面板依据结构化记录判断什么需要人。失败不会因为 Agent 还能继续生成文本，就被自动包装成成功。

这让系统具备了运营视角：人不必逐条读完整会话，也应该能够知道哪些工作等待审查、哪些必须补充信息、哪些只是后台正常运行。[工单阶段](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#ticket-stages)

## 七 记住业务事实与拥有长期记忆仍是两件事

这个项目容易引出“Agent 已经拥有永久记忆”的联想，但源码支持的结论应更具体。

公开版存下了 Trigger、Thread、Ticket、Decision、授权依据、发送回执和版本化配置等业务状态，会话历史归 Harness 管。模型按资源 ID 调取相关工单、消息、线程和报告，接口带紧凑预览和分页，避免把整个库一口气塞进上下文。[持久化结构](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#persistence) · [模型读取接口](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#read-resources)

这些能力足以支持跨回合继续工作，却不等于已经解决长期知识整合。源码中的 `src/core/memory.ts` 尤其容易被误会：它是用于领域测试和临时 Engine 实例的内存仓库实现，并不是一个训练出来的长期记忆系统。[memory.ts](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/core/memory.ts#L1-L16)

文档甚至明确写出，目前没有清理旧记录的机制，多类状态会持续增长。它诚实地暴露了长期运行还要补的工程问题。[数据保留现状](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/007-architecture.md#L482-L486)

这里可以提出一个独立于具体厂商的判断：**保存所有历史，只解决“数据还在不在”；长期记忆还要解决“该取什么、哪些已经过时、哪些不得跨边界使用”。** 运行时间越长，检索质量、冲突消解、遗忘与权限变化就越重要。更多上下文并不会自动带来更好的判断。

## 八 实验显示了调度收益，也显示了 token 代价

配套设计文章公布了一组端到端调度实验：每轮约 300 条消息，夹着约 20 条工作请求，每种方案跑 5 轮，编码环节由耗时工具模拟。完成时间从发出请求算到结果消息落地，缓存读取 token 把全部会话加在一起。因此它测试的是调度与协调，并不测真实代码质量。[实验来源 第 7.1 节 第三方镜像](https://xitter.cf/DeepSeekHarness/article/2116857257245987236)

| 设计 | 完成时间 p50 | 完成时间 p95 | 每轮缓存读取 token |
| --- | ---: | ---: | ---: |
| Super-agent | 12.4 分钟 | 15.7 分钟 | 23.2M |
| 去掉直通机制 | 12.6 分钟 | 15.5 分钟 | 31.8M |
| 单 Session 加 subagent 中性提示词 | 20.4 分钟 | 29.5 分钟 | 6.1M |
| 单 Session 加 subagent 委派优先提示词 | 13.8 分钟 | 29.0 分钟 | 10.8M |

这组数据首先提示，任务是否被稳定委派，本身就是系统性能的一部分。用户面对的最终延迟，不只取决于模型生成速度，也取决于请求是不是卡在协调会话里，以及不相关消息是否不断干扰执行。

第二，不能只挑更漂亮的延迟。独立会话有上下文成本，表中的 Super-agent 使用了更多缓存读取 token。**完成更快，与使用更少资源，是两个指标。** 缓存读取量也不能直接换算成总费用：还缺输出、非缓存输入、模型价格以及其他工具成本。

第三，从表里不能得出“直通让任务完成更快”。两种 Super-agent 的完成时间相近，去掉直通后主要增加的是缓存读取量。按表内数值计算，加入直通后这项读取量约少 27%；换一个分母，去掉直通后则约多 37%。两种说法描述同一组数字，不应混用。

样本规模与模拟任务也决定了外推上限。要证明真实研发收益，还需要实际仓库中的正确率、回归缺陷、人工审查时间、返工率与总成本。要证明节省团队注意力，则需要直接测量打断次数、人工接管与错误提醒，而不是把 p95 延迟当作注意力收益的替代品。

## 九 业界讨论的分歧在工作上下文是否足够显式

目前值得参考的外部讨论，主要是架构评论和小规模实践，还不足以称为行业共识。

冯若航在评论中认可异步派单的工程价值，但更强调工作上下文应明确呈现：仓库、机器、规则、权限和历史决定不能都让全局 Router 猜。他主张用群聊或项目空间装上下文，让不同模型围绕可迁移的共享状态协作。这是作者的架构主张，不是对本项目完成的对照实验。[冯若航评论](https://vonng.com/ai/ds-super-agent/)

这个批评指出了一个值得保留的产品原则：用户可以不用管理底层 Session，但仍要能看清当前工作属于哪个项目、在哪个环境执行、具有什么权限。藏实现细节和露业务边界，完全不冲突。

同时，源码也不支持把这份原型简单描述成“全靠一个 Router 猜”。它已经有明确的 Source、Thread、Ticket、Mandate 和 Subscription。更准确的问题是：当范围从一个仓库扩大到多个项目、多个团队时，这套映射与授权能否继续保持清晰？模型判断范围时，需要补多少显式界面和确定性规则来托底？这是从现有实现延伸出的产品与工程问题。

GeekCoding101 发过一份 Apple Silicon Mac 上的小仓库实操记录：首个工单约 25 分钟，拿到带回归测试的 PR 约 1 分 42 秒，自述总 API 花费 0.06 美元。该测试只跑了少量预置问题，代码停在提交 `6337fc8`，和本文快照版本不同。这些数字只能作为单次实践记录，不能作为普遍成本或相对竞品性能。[个人实践报告](https://geekcoding101.com/posts/deepseek-dsh-superagent-deep-dive)

它提供的价值，是表明有人尝试走完了接单、修复、追问与恢复的真实流程；它没有提供足够证据说明复杂仓库也能维持相同速度。任务规模、验证难度和缓存条件发生变化后，也不能原样套用这组成本与时间。

再看厂商一手资料。Anthropic 在 2026 年 4 月的 Managed Agents 工程文章里，同样把持久会话日志、Harness 和执行环境拆开，强调组件独立恢复，并把凭据放在执行环境之外。[Anthropic 官方工程文章](https://www.anthropic.com/research/managed-agents)

两边走到一块的信号很明确：长期 Agent 的工程重心正在往会话之外的状态、执行环境和身份边界挪。不同系统可能采用不同产品入口，但都会遇到相似的恢复与隔离问题。这说明问题具有共性，并不证明某一种架构已经胜出。

## 十 安全边界决定它能进入什么样的工作现场

公开原型对风险的说明很直接：Executor 以操作者的 OS 身份执行命令，不逐次请求批准；工作目录与命令包装提供默认环境，并不构成安全隔离。源码里也确实配了对应的宽权限执行模式。[执行文档](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#the-executor) · [会话权限配置](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/app/sessions.ts#L137-L154)

合并规则同样分软硬两层。文档中的交付要求可以要求审查、限制自动合并条件，但宿主没有独立的 merge 专用决策逻辑。真正需要强制的审批，应由仓库分支保护等平台能力执行。[合并规则](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/003-execution.md#merging)

这不意味着项目没有权限设计。前面的准入、Mandate、版本检查和审计记录已经覆盖了重要问题。它意味着这些设计主要回答“为什么允许一项工作”，而机器隔离还必须回答“即使判断出错，最多能碰到什么”。

建议拿这类原型做评估的团队先画死可信范围：放进隔离环境、配最小权限账号、把生产凭据搬出执行代码，高影响动作全部拦在模型之外。安全测试重点打三处——外部消息进上下文后怎么处置、跨任务信息会不会串、叫停和撤权能不能真挡住后续动作。这些是部署前的防御性要求，不能用“Agent 会遵守提示词”替代。

同样，恢复队列和进程存活也不等于工作方向始终正确。一个 Agent 可以技术上健康，却持续重复无效尝试。工程可靠性与语义进展，必须分两条线看。

## 十一 后续演进应沿可验证的缺口推进

设计文章继续讨论了独立 Watchdog、执行与状态解耦、Router 扩展、长期记忆及跨边界 Agent 协作等方向。它们不应被列成这个公开 bundle 已交付的完整能力。[设计文章 第 5 至 8 节 第三方镜像](https://xitter.cf/DeepSeekHarness/article/2116857257245987236)

这里有两个需要精确说明的层次。公开版已经有健康状态、重试和后台任务控制，部署文档还指导操作者在另一个 Harness profile 中设置每小时健康检查，因此不能说它完全没有监控；但这不等于已经实现完整的语义进度监督。类似地，公开插件的执行器展示的是本地工作目录和进程执行，没有展示完整的远程机器注册、离线重连与跨设备调度控制面，也不能据此推断整个 Harness 的能力边界。[部署中的独立健康检查](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/docs/006-deployment.md#L133-L141) · [执行目录与进程准备](https://github.com/deepseek-ai/dsh-superagent-prototype/blob/8c32a9dc5d72c033816c6a8110b37f40cf94fba4/src/executor/dsh.ts#L242-L261)

结合源码，下面五个演进问题比“还能再加多少 Agent”更值得跟踪。这是本文的工程判断，不是项目已经承诺的发布时间表。

**第一，从能恢复走到能判断有没有前进。** 当前状态机可以记录失败、重试和等待，下一步还需要识别工作是否偏离目标、是否陷入低价值循环。监督者自身的权限、判断误差和停止条件也要受到约束，否则监控只会再增加一层自动化噪声。

**第二，从单仓库上下文走到显式工作空间。** 每个工作空间把仓库、执行位置、人员权限和交付规则绑清楚。跨项目任务则需要可审计的交接，而不只是更长的 Router 上下文。扩展时，信息共享与隔离应成为正式设计对象。

**第三，从工单授权走到执行能力约束。** 记下 Mandate 只是第一步，高风险动作还得有独立权限检查、可靠撤权和凭据隔离。授权记录和执行能力若不一致，系统就可能在“知道不该做”的同时仍然“有能力做”。

**第四，从只管存走到治理长期状态。** 记录保留、归档、检索、过期知识与权限变化都要有规则。更换模型或执行器之后，历史工作能否继续被准确解释，也是系统可迁移性的检验。

**第五，从调度实验走到端到端价值评估。** 下一轮公开测评应该把成功率、人工干预、返工、延迟和完整成本摆在同一张表上，把任务取消、权限变更、服务中断和跨线程协作全测一遍。只有把成功路径和失败路径一起测量，才能判断哪些复杂度真正换来了收益。

## 结语

`dsh-superagent-prototype` 是份很值得拆开的工程样本：它把源源不断的外部消息，变成了有来源、有范围、有状态的工单，又给后续追问、失败恢复和人的介入铺好了明路。

它还没有证明复杂研发可以完全无人管理，也没有交付一个覆盖所有场景的通用自主系统。但源码已经把问题推进了一步：团队不只需要一个会调用工具的模型，还需要一个能保存授权依据、安排责任、处理恢复，并在合适时刻让人看见问题的系统。

未来值得比较的，除了谁能完成更难的单次任务，还有谁能在更长时间、更复杂环境里，稳定交付有用结果，同时让人付出更少、也更可预期的管理成本。
