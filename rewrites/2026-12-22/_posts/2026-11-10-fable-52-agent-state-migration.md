---
title: "Java SDK 3.7.0 接入 Fable 5.2：升级模型前先查 Agent 历史"
date: 2026-11-10T05:46:00+08:00
summary: "Anthropic Java SDK 3.7.0 新增了 Fable/Mythos 5.2 的模型常量，但真正的升级难点在服务端会话协议。结合源码差异与官方迁移文档，梳理历史绑定、动态工具、模型回退、成本和数据保留五个迁移要点。"
last_modified_at: "2026-12-22"
section: explainer
label: "API 与 Agent 工程"
tags: [Anthropic, Fable, Java, SDK, Agent, API]
demo: false
sources:
  - title: "Anthropic Java SDK v3.7.0 官方发布"
    url: "https://github.com/anthropics/anthropic-sdk-java/releases/tag/v3.7.0"
  - title: "v3.6.0 至 v3.7.0 源码差异"
    url: "https://github.com/anthropics/anthropic-sdk-java/compare/v3.6.0...v3.7.0"
  - title: "Anthropic：Claude Fable 5.2 与 Mythos 5.2 发布"
    url: "https://www.anthropic.com/claude-fable-and-mythos-5-2"
  - title: "Fable 5.2 模型规格"
    url: "https://platform.claude.com/docs/en/models/fable-5-2/overview"
  - title: "Fable 5.2 迁移指南"
    url: "https://platform.claude.com/docs/en/models/fable-5-2/migration-guide"
  - title: "Fable 5.2 变化说明"
    url: "https://platform.claude.com/docs/en/models/fable-5-2/whats-new-fable-5-2"
  - title: "Preserved thinking 文档"
    url: "https://platform.claude.com/docs/en/build-with-claude/preserved-thinking"
  - title: "会话中系统消息与工具变更"
    url: "https://platform.claude.com/docs/en/build-with-claude/mid-conversation-system-messages"
  - title: "Fast mode 文档"
    url: "https://platform.claude.com/docs/en/build-with-claude/fast-mode"
  - title: "Enterprise Frontier Safeguards 原始说明"
    url: "https://www.anthropic.com/news/enterprise-frontier-safeguards"
---

升级 Fable 5.2 的真正门槛不在依赖版本，而在你如何保存、修改和回放 Agent 历史。Anthropic Java SDK v3.7.0 于 `2026-11-09T18:52:55Z`（北京时间 11 月 10 日 `02:52:55`）发布，补上了新模型常量；Anthropic 的模型主公告只标了 11 月 9 日，没有给出精确发布时间。如果你自己拼装历史消息，建议把升级单位当成“模型 + 历史状态 + 工具协议”的组合来处理。

## SDK 改了什么，留给应用什么

[v3.7.0 发布说明](https://github.com/anthropics/anthropic-sdk-java/releases/tag/v3.7.0) 列出了 `claude-fable-5-2` 和 `claude-mythos-5-2`。该标签指向提交 `80c906a17bcefb4611ed39cce8ff1347b1e2e6b1`，直接对照 v3.6.0 就能看清真实改动。

[Messages 的 Model 类型](https://github.com/anthropics/anthropic-sdk-java/blob/80c906a17bcefb4611ed39cce8ff1347b1e2e6b1/anthropic-java-core/src/main/kotlin/com/anthropic/models/messages/Model.kt)同时加入了两个新模型的常量，并接入字符串转换、`Known` 和 `Value` 分支。[Managed Agents 模型类型](https://github.com/anthropics/anthropic-sdk-java/blob/80c906a17bcefb4611ed39cce8ff1347b1e2e6b1/anthropic-java-core/src/main/kotlin/com/anthropic/models/beta/agents/BetaManagedAgentsModel.kt)只新增了 Fable 5.2，两个接口的枚举清单不同。

这次升级的实际收益很明确：依赖已知常量的 Java 代码可以直接引用新型号，读取模型值时也不用走未知分支。至于请求本身，该类本来就支持 `of(String)` 传任意字符串（只是 `known()` 遇到未知值会抛异常）；升级依赖解决的是客户端识别问题，Mythos 准入和具体平台功能仍由服务端控制。

[新增模型的补丁](https://github.com/anthropics/anthropic-sdk-java/commit/195b48862312e526d474f9a387a2d256326712d0)只动了型号识别，没替自建历史的业务代码重写会话。下文讨论的服务端协议大多早于 SDK 3.7.0；Java SDK 和负责管理会话的 Agent SDK 也分属不同层级。

## 规格之外，先查会话历史

Anthropic 称 Fable 5.2 与 Mythos 5.2 来自同一个底层模型，差异在部署防护和准入条件。[发布公告](https://www.anthropic.com/claude-fable-and-mythos-5-2)

[模型规格](https://platform.claude.com/docs/en/models/fable-5-2/overview)列出了三组关键参数：

- 上下文窗口 100 万 token，最大输出 128K token。长对话和长工具链装得下，历史状态漂移的风险也会同步放大。
- 标准单价为输入 8 美元、输出 40 美元每百万 token。
- API 默认 `effort` 是 `high`，Claude 产品的默认档位是 `medium`，两边别混着用。

把模型名替换成 `claude-fable-5-2` 后，单轮问答的冒烟测试很容易通过，真正会出问题的是长会话。我会优先排查应用怎么存历史、改历史和回放历史。下文面向自行构造消息历史的集成；按[迁移指南](https://platform.claude.com/docs/en/models/fable-5-2/migration-guide)，Claude Code、claude.ai、Managed Agents 和 Agent SDK 已经处理了相关请求构造。

## 一、思考块绑定：别再悄悄改写历史

Preserved thinking 会把模型之前生成的思考块带进后续请求。每个块都绑定到生成时的请求前缀——系统提示、工具定义和更早的消息都在内。一旦改了前面的内容，该块及后续思考块都会失效。

Fable 5.2 把这项前缀检查推广到了所有账户。Fable 5.1 曾按账户创建时间区分默认行为，Mythos 5.1 则已经全量执行。老账户在 Fable 5.1 上沿用旧默认没触发检查，切到 5.2 后就会直接撞上这条规则；这套机制本身在这次发布前就已存在。[变化说明](https://platform.claude.com/docs/en/models/fable-5-2/whats-new-fable-5-2)

遇到前缀不匹配，普通 Messages 请求默认返回 400。开启对应 beta 控制项后可以选 `drop_block`，丢弃失效块及后续思考块继续跑，代价是缓存失效、重新推理和延迟上升。Message Batches 是个例外：未显式配置时，文档规定默认丢弃，而非逐条报错。[思考块绑定文档](https://platform.claude.com/docs/en/build-with-claude/preserved-thinking)

应用层要把两类写入拆开：

- 追加新事实：用户补充要求、工具返回新结果，放到后续消息里。
- 重写旧事实：清洗历史工具输出、重新编码旧图片、修改工具定义，都会改变思考块依赖的前缀。

隐私清理或上下文裁剪有时确实要重写旧事实。真要改，就明确重建会话，或者接住丢块后的行为变化，别指望旧推理原样复用。保留历史只是 API 协议约束，业务侧该清理的数据照常按合规周期处理。

## 二、动态工具：记下变化发生的位置

不少 Agent 每轮都会重建工具列表。如果顶层 `tools` 跟着权限、服务发现或 MCP 工具目录实时变动，受影响的除了工具可见性，还有缓存命中率和思考块绑定。

现有的中途系统消息机制允许在历史末端记录新指令，配合对应内容块还能增删工具。Claude API、Claude Platform on AWS 和 Google Cloud（Anthropic managed）上的 `inline-tools-2026-09-15` beta 也支持在消息里直接携带新工具定义。按引用增删和完整定义在不同云平台上的覆盖范围各不相同，上线前要按实际渠道分别核对请求格式。[会话中消息与工具文档](https://platform.claude.com/docs/en/build-with-claude/mid-conversation-system-messages)

工程上建议把工具变更当成会话里可定位的事件记下来，保留前后阶段的区别，而不是回头覆盖会话开头的工具清单。比如前半段没有数据库读取权限、后半段才开通，历史记录就该留住这个分界点。

模型侧能看见工具，业务权限仍得由服务端自己管。每次操作都要校验当前用户和具体授权；缓存优化只管性能和命中率，访问控制还是得老老实实落在服务端。

## 三、模型回退：HTTP 200 照样可能丢状态

按[迁移指南](https://platform.claude.com/docs/en/models/fable-5-2/migration-guide)和[模型切换文档](https://platform.claude.com/docs/en/build-with-claude/preserved-thinking#switching-models-mid-conversation)，在 Claude API 与 Google Cloud（Google managed）渠道上，Fable 5.2 可以读取 Fable 5.1 的思考块；反向切换时，5.1 读不了 5.2 的块，API 会在送入模型前过滤它们，请求仍会返回成功。客户端历史不会被改写：持续原样回传完整历史，切回 5.2 后旧块还能接着用；客户端一旦自己删掉，就永久丢失了。

账户边界同样如此：5.2 思考块只能由原账户或关联账户使用，未关联账户回放时会被静默丢弃。[变化说明](https://platform.claude.com/docs/en/models/fable-5-2/whats-new-fable-5-2)

所以，限流触发 5.2 → 5.1 → 5.2 回退时，别只看负载均衡器的成功状态码。应该检查整个往返过程的状态完整性、成本和任务结果。

回归样本建议至少分成四类：

1. 长会话存储、恢复后继续执行。
2. 工具目录、系统策略或旧消息在中途改变。
3. 模型降级再升级，以及跨账户转交会话。
4. 客户端裁剪历史与服务端压缩分别运行。

监控重点放在任务通过率、400 原因、缓存读写量和端到端延迟；支持的 beta 响应再顺手记下 `input_transformations` 报告的丢弃原因。排查归排查，别为了监控多存不必要的用户内容。

此外还有几项独立兼容项：5.2 上旧 `computer_20251124` 工具需改用新版工具集，Amazon Bedrock 是文档列出的例外；advisor 配置也要满足 5.2 的兼容要求。始终开启思考和不支持强制指定工具这两条限制，从 5.1 就已经存在。[迁移指南](https://platform.claude.com/docs/en/models/fable-5-2/migration-guide)

## 四、Fast mode：算完整任务账，别只看单价和倍数

官方写给 fast mode 的“最高 2.5 倍”只衡量输出 token 速率；首 token 延迟和整条 Agent 任务的耗时是另外两个指标。标准输入/输出单价是 8 / 40 美元每百万 token，fast 翻倍到 16 / 80 美元，并配有独立的容量与限流约束。按当前文档，Fable 5.2 fast 在 Managed Agents 中暂不可用。[Fast mode 文档](https://platform.claude.com/docs/en/build-with-claude/fast-mode)

算笔账：假设一次任务只有一半时间耗在输出生成上，而且这段恰好跑满 2.5 倍，其余耗时不变，总提速只有约 1.43 倍，即 `1 ÷ (0.5 + 0.5 ÷ 2.5)`。工具执行、网络等待、重试和缓存未命中，都不会随输出速率等比例缩短。

选型时按“完成一个合格任务的成本与时间”来比，同时盯住成功率。旧模型单价低、新模型重试少、fast 更贵但等得短——这些权衡都要放在同一批任务上测出来，单看价目表定不了策略。

## 五、数据保留：别为了绕报错放松隐私配置

按当前文档，Fable/Mythos 5.2 默认适用 30 天数据保留。零数据保留（ZDR）需要明确授权，默认仅向获批账户开放。发布公告提到，Enterprise Frontier Safeguards（EFS）私测为符合条件的客户提供了一条接入路径，合资格客户在实际部署 EFS 前也可能获批继续使用 ZDR；想在 ZDR 工作区调用 5.2，得先确认对应授权已经落地。[模型规格](https://platform.claude.com/docs/en/models/fable-5-2/overview)、[发布公告](https://www.anthropic.com/claude-fable-and-mythos-5-2)

EFS 早在 9 月 1 日的原始说明中就已提出，涉及客户控制的存储、监控和访问安排。迁移前先核对自己的数据协议和获批配置；遇到请求报错就排查权限与配置，别为了消除报错放松隐私要求。[EFS 原始说明](https://www.anthropic.com/news/enterprise-frontier-safeguards)

## 结论

Fable 5.2 给出的工程信号很清楚：长任务 Agent 的升级单位已经变成“模型 + 历史状态 + 工具协议”的组合。保持可回放的历史、显式处理状态不兼容、按合格任务核算成本，比追逐单一速度数字更能压低迁移风险。上线前也记得对照最新官方文档再核一遍 beta 接口参数。
