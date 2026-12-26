---
title: "Greg Brockman 访谈深读：答案和代码变便宜后，稀缺资源去了哪里"
date: 2026-11-03T13:23:00+08:00
summary: "从科学发现、生命科学、持续代理到网络安全，看生成成本下降后，验证、数据与可靠交付为什么越来越值钱。"
last_modified_at: "2026-12-22"
section: explainer
label: "访谈深读"
tags: ["智能体", "生命科学", "软件产业"]
demo: false
sources:
  - title: "节目原视频"
    url: "https://www.youtube.com/watch?v=AwuTTOJGEi0"
  - title: "发布方节目页与章节目录"
    url: "https://podcasts.apple.com/us/podcast/the-changing-physics-of-cybersecurity-and/id1668002688?i=1000796472163"
  - title: "完整机器转录"
    url: "https://podscripts.co/podcasts/no-priors-artificial-intelligence-technology-startups/revolutionizing-cybersecurity-and-ai-driven-science-with-openai-president-greg-brockman"
  - title: "OpenAI 数学仓库"
    url: "https://github.com/openai/math"
  - title: "AI safety via debate"
    url: "https://openai.com/index/debate/"
  - title: "GPT-Rosalind 发布及更新"
    url: "https://openai.com/index/introducing-gpt-rosalind/"
  - title: "收购 Orchestra Bio 公告"
    url: "https://openai.com/index/openai-to-acquire-orchestra-bio/"
  - title: "Dots 产品公告"
    url: "https://openai.com/index/introducing-dots/"
  - title: "GPT-6 发布公告"
    url: "https://openai.com/index/gpt-6-for-everyone/"
  - title: "OpenAI 安全专项公告"
    url: "https://openai.com/index/preparing-our-next-security-sprint-to-harden-openai/"
  - title: "Daybreak 支持计划"
    url: "https://openai.com/index/daybreak-for-frontline-defenders/"
---

生成一个答案、一份证明或一段代码正越来越便宜，但验证它、把它嵌进真实流程、让它在长期运行里值得信任，依然昂贵。这是 Greg Brockman 在 2026 年 10 月 15 日 No Priors 访谈里最核心的产业主线。这位 OpenAI 联合创始人兼总裁聊了科学发现、持续工作的个人代理和网络安全三个看似分散的话题，合起来指向同一件事：模型能力依然重要，它每上一台阶，过去藏在生成后面的瓶颈就会浮出来。科研缺新数据和实验，代理缺持久授权与协作关系，软件缺安全与可靠性。价值正在从单次生成迁往完整工作过程。

本文依据[节目原视频](https://www.youtube.com/watch?v=AwuTTOJGEi0)、[发布方节目页与章节目录](https://podcasts.apple.com/us/podcast/the-changing-physics-of-cybersecurity-and/id1668002688?i=1000796472163)及公开的[完整机器转录](https://podscripts.co/podcasts/no-priors-artificial-intelligence-technology-startups/revolutionizing-cybersecurity-and-ai-driven-science-with-openai-president-greg-brockman)整理，正文采用转述，章节时间取自发布方目录，关键数字核对原始公告；访谈之后发布的新材料全部标注日期。

## 一、科学 AI 的分水岭：产出新知识，还是让人类真正掌握它

章节：01:11 数学进展，05:55 沟通与监督。

Brockman 的判断很直白：AI 已经能产出新知识，离建立宏大新理论还有一段路；在他眼里，人类能不能理解这些结果，和“又解出了多少道题”同样重要。[访谈转录](https://podscripts.co/podcasts/no-priors-artificial-intelligence-technology-startups/revolutionizing-cybersecurity-and-ai-driven-science-with-openai-president-greg-brockman)

2026 年 11 月 3 日查看 OpenAI 数学仓库时，上面列有 721 份文稿，归为 373 个成果组。同一组可能包含主结果、配套论证、推论或另一种证明；按仓库说明，这些条目处在不同的核验阶段，定位是原始研究资料。约 42% 的顶层结果已有形式化证明，其余仍处在人工与后续核验阶段。这样拆开看，721 是原始文稿总量，节目宣传里的“近 400”对应的是 373 个成果组这一量级，涵盖各类研究进展，和数学界已审定的重大猜想或百年难题是两回事。[OpenAI 数学仓库](https://github.com/openai/math)

按产业视角，科学 AI 的价值得拆成三层：

- **产生候选结果。** 模型找到此前没人写明的解法、关系或假说。
- **建立可信结论。** 结果扛得住形式检查、专家审查、复现或实验检验。
- **形成可迁移的理解。** 研究者能从中提炼出新工具、新概念或新方向，再去解决别的问题。

三层得用三把尺子量。候选量大，既可能是探索变强，也可能只是验证队列堵车。一个结果算对了，离大家看懂它为何重要还有距离；它足够新颖，离改变一个学科的方法论也有距离。

所以评估科研平台，我会跳过“每小时吐多少篇文稿”，改盯三个数：单位算力能换来多少通过审查的有价值结果，专家理解它要花多久，以及它后来有没有被其他研究复用。生成成本越低，帮研究者筛选、核验和吸收成果的工具就越值钱。

数学话题紧接着滑向监督，道理就在这里。强系统给自己写一份漂亮解释，远够不上可靠监督。OpenAI 早在 2018 年做的 debate 研究，就是让不同系统互相挑论证漏洞，再由人裁定局部争议；原论文坦承这套机制给不出绝对正确性保证，人类自身的偏差和判断力仍是硬约束。[AI safety via debate](https://openai.com/index/debate/)

这里的生意不只是解释模型，而是压缩可靠判断所需的专家时间。坑也很具体：两个系统要是共用同一处盲点，表面上的交叉校验增加不了独立证据。监督工具最终得拿错误发现率和实际审查效果说话，光看有来有回的辩论没用。

## 二、生物学走不出数学曲线，瓶颈卡在实验数据

章节：07:45 生物数据瓶颈，11:28 药物发现，14:18 监管。

Brockman 没把数学的推进直接外推到生物学。他提到自然语言证明同样难审，只拿“数学好验证”解释进展太单薄；到了生物学，决定进度的是手头有没有足够数据，以及缺失的数据能不能拿得到。[访谈转录](https://podscripts.co/podcasts/no-priors-artificial-intelligence-technology-startups/revolutionizing-cybersecurity-and-ai-driven-science-with-openai-president-greg-brockman)

这直接改写了评估 AI 制药的方式。模型提出可检验假设的速度会快得多，但只要核心不确定性还得靠新实验拍板，堆算力就换不来等比例加速。实验设计、样本质量、测量方法和反馈周期，一起卡住了模型下一轮能学到什么。

产业分工因此很清晰：

- 模型提供者负责扩大搜索与推理范围。
- 实验与数据平台决定哪些问题能拿到可靠反馈。
- 药物开发组织决定科学线索能不能闯过研究、制造和临床。

一家公司全包也好，多方合作也罢，再多模型调用量也顶替不了独特、可信、能持续更新的实验数据。真正要盯的壁垒，是模型和实验之间能不能转出更高效的学习闭环；孤立的基准榜单给不出这个信号。

OpenAI 在这块已经落地了产品。2026 年 4 月 16 日发布的 GPT-Rosalind 面向生命科学研究，覆盖文献与数据综合、假设形成和实验规划；9 月 11 日更新后退出研究预览，向符合条件的组织开放。这说明生命科学是条实打实的产品线，不过产品上线和药物研发结果改善，得各自用证据说话。[GPT-Rosalind 发布及更新](https://openai.com/index/introducing-gpt-rosalind/)

更有信号意义的一步发生在访谈五天后。10 月 20 日，OpenAI 宣布已收购 Orchestra Bio，把药物开发协同平台接到 Rosalind 上。公告的重心越过了分子设计，延伸到研究任务、团队、外部伙伴和进度之间的依赖，比如制造环节出状况会怎样牵动后续试验安排。[收购 Orchestra Bio 公告](https://openai.com/index/openai-to-acquire-orchestra-bio/)

我的判断是，OpenAI 在尝试从帮研究者思考跨进帮研发组织推进项目。前者卖的是知识工作效率，后者得接住信息更新、跨团队协同和实际责任边界。两者的产品价值和销售打法完全不同。

检验这步棋，文档写得快不算数。真正过硬的证据有四条：无效实验少没少，不值得投的项目有没有更早叫停，交接返工降没降，可重复的研发结果有没有变好。收购和发版定下了战略方向，结果还在路上。

监管这块，Brockman 态度克制。他给流程变革设了前提：先证明结果更好。在他看来，现阶段模型预测替代不了临床试验。[访谈转录](https://podscripts.co/podcasts/no-priors-artificial-intelligence-technology-startups/revolutionizing-cybersecurity-and-ai-driven-science-with-openai-president-greg-brockman)

材料准备、研究分析和临床证据是三个层级。文书提速能切掉一部分等待时间，人体疗效和长期安全性的不确定性一点没少。把这几件事揉成一句“研发效率提高”，会高估短期商业回报，也会低估重构临床证据生产方式的难度。

## 三、持续代理的产品本质，是替人保管未完的责任

章节：16:51 主动代理，19:19 工作与消费场景。

节目把 Dots 当作持续在线、主动干活的代理来讨论。[发布方节目说明](https://podcasts.apple.com/us/podcast/the-changing-physics-of-cybersecurity-and/id1668002688?i=1000796472163) 真正的拐点在于人机关系变了：过去用户每步发起一次请求，现在系统持续盯着一项工作。

传统问答里，用户得自己记下一步、判断何时再问、每次把上下文带回来。持续代理如果真能打，接手的就是这部分组织成本：任务没完就替你留着，条件变了重新判断，需要拍板时交回给人。

9 月 29 日的 Dots 公告已经画出了这个轮廓：它由 GPT-6 Astra 驱动，配云端计算机，能围绕目标持续工作；公告同时预告了面向组织、拥有独立身份、深度接入业务系统的专用代理，作为后续路线图推进。[Dots 产品公告](https://openai.com/index/introducing-dots/)

形态一旦成立，评测标准就得换。单次演示跑通说明不了长期扛事的能力，我会用四个问题来审：

- 用户还用不用反复提醒同一件事？
- 条件变了，它是更新判断，还是照着旧计划硬推？
- 它替人省下了注意力，还是制造了更多通知？
- 遇上权限不足、信息冲突或重大后果，它能不能及时停手并说清原因？

这套维度和单轮模型跑分是两码事。在不少岗位上，回答能力稍弱、但稳稳守住承诺和处理例外的系统，比偶尔惊艳一把的更好用。反过来，持续在线也会放大失误：错误会顺着时间线和协作关系往外传，影响范围远超一段文本。

从产品经济性看，代理赛道接下来拼的会是“用户敢把哪些责任放心交出去”，而不是“模型能演示多少种动作”。广度好做演示，被托付的责任才贴近留存和付费意愿。

## 四、消费与企业共享一个助手入口，算的是两套经济账

章节：19:19 工作与消费代理。

Brockman 倾向把个人和工作助手看成连贯体验，同时也点明了算力经济上的差异：低成本大并发的消费服务和高价值专业工作，花钱逻辑不同。[访谈转录](https://podscripts.co/podcasts/no-priors-artificial-intelligence-technology-startups/revolutionizing-cybersecurity-and-ai-driven-science-with-openai-president-greg-brockman)

这比笼统喊“消费和企业产品会合并”准得多。一个人的注意力不会拆成两套系统，但个人偏好和组织授权得严格分开。个人想要少打扰、多主动；企业还要管数据归谁、哪些行动能代表组织、员工离职后撤回哪些信息和权限。

成本结构同样互相拉扯。低频、低价值的小任务扛不起大量后台算力，替高价值专业人员省时间的任务却能消化更高开销。一套配置通吃所有人，要么高价值场景喂不饱，要么平均成本兜不住。

所以统一入口底下，大概率会长出分层的服务等级。区别会超出模型名字本身，落到代理肯为一个任务投入多久、检验几轮、等待多长、给怎样的完成保障。商业上的考题是：用户能不能看懂这些差异、对得上价格和价值，别把复杂成本全埋在一个订阅价里。

流量规模能证明分发优势，替不了经济账。10 月 7 日，OpenAI 披露 ChatGPT 每周使用人数超过 12 亿。这个数字统计的是整体周活，和付费用户、企业席位以及 Dots 的采用规模各自独立。[GPT-6 发布公告](https://openai.com/index/gpt-6-for-everyone/)

大入口压低了新产品找用户的成本。真正的考验在下一步：有多少人愿意交出必要上下文，把真正要紧的工作托付给系统。跨过这一步靠信任和持续效果，靠不住存量流量本身。

## 五、“最好的界面是没有界面”：固定流程退场，设计责任上移

章节：22:02 界面演进。

节目重点提了 Brockman 的界面判断。[发布方节目说明](https://podcasts.apple.com/us/podcast/the-changing-physics-of-cybersecurity-and/id1668002688?i=1000796472163) 把它读成“以后只剩聊天框”，就看浅了。

访谈前发布的 Intelligent UI 给出了具体解法：按问题动态组织文字、图表、按钮和表单，简单场景照样回纯文本。底层靠原生组件加渐进呈现，模型还在思考时就能先给出部分答案。[Intelligent UI 产品说明](https://openai.com/index/gpt-6-for-everyone/)

被省掉的，是用户为了办事去迁就固定软件流程的力气，可视化和交互本身都在。多方案对比时，临时生成的比较视图胜过长篇文字；碰上重大动作，清晰的状态和确认步骤依然刚需。界面从固定入口变成了按任务组装的工作材料。

这对软件行业的冲击很有选择性。靠把几个固定字段摆在页面上收钱的产品，最容易被新交互层绕过去；握有权威业务记录、复杂协作关系、行业规则和可靠执行能力的产品，资产依然硬。

新的价值分配问题随之浮出来：谁留住用户关系，谁掌握任务入口，底层服务还能不能靠独特能力赚钱。界面越灵活，业务责任越显眼。跨应用办事越深，越得让人看清系统用了什么信息、遇到了什么限制、哪些结果待确认。

还有一个常被漏掉的矛盾：更早开始回答省了等待，却容易让人过早相信半成品判断。评价渐进响应的质量，除了首字有多快，还得看它有没有区分临时发现和最终结论，以及后续信息能不能把前面的印象纠回来。这是新的设计责任，离界面设计终结还远。

## 六、网络安全的“防守窗口”，要把时间差变成真实修复

章节：26:08 网络安全。

Brockman 的判断很现实：前沿能力扩散之前，防守方有一段先加固现有系统的窗口期。[发布方节目说明](https://podcasts.apple.com/us/podcast/the-changing-physics-of-cybersecurity-and/id1668002688?i=1000796472163) 这是一笔时间账。手里有强模型带来的优势会随能力扩散衰减，唯有落地成真实风险下降，才算把窗口变现了。

这里有两个速度得拆开看：发现问题的速度，以及组织确认问题、排期修复、安全上线的速度。前者提得越快，后者越容易卡成瓶颈。成堆的漏洞报告本身产不出安全收益，还会挤占本来就紧张的工程和维护人力。

关于组织投入，11 月 2 日的官方公告给出了更准的数字：OpenAI 上一轮内部安全专项调集了 25% 的产品工程师，下一轮已在筹备中。这个数对应的是单次专项里的产品工程师投入比例，按公告原文读，有别于全公司员工占比或永久编制。[OpenAI 安全专项公告](https://openai.com/index/preparing-our-next-security-sprint-to-harden-openai/)

25% 的分量在于它把安全拉进了产品组织的资源盘子。修复如果得懂业务逻辑、改现有系统，光靠安全部门拿着好工具根本扛不动。模型变强，可能会推着企业把安全做成持续的产品维护，告别外围检查工序。

用最强模型跑完、没再报出新问题，只说明在当时的能力、覆盖范围和条件下暂未发现更多。下一代模型、系统变更或新用法一出现，结论随时会变。

所以看企业安全，建议别盯单次冲刺宣传或累计发现数，改查四件事：关键问题真修了没，修复有没有打挂原有服务，同类问题复发没，关键系统还有没有无人负责的空白。这几项才贴近用户和社会拿到的真实收益。

## 七、“安全支出超过软件支出”是一份价值迁移预测

章节：32:55 安全投资变化。

整场访谈里，Brockman 最锋利的预测是：软件生成变便宜后，安全投入可能远超软件本身。他也给这个判断留了落空的空间。[访谈转录](https://podscripts.co/podcasts/no-priors-artificial-intelligence-technology-startups/revolutionizing-cybersecurity-and-ai-driven-science-with-openai-president-greg-brockman)

背后的商业逻辑站得住脚。客户买的从来不只是代码，还包括它在真实环境里能用、可靠、有人对后果负责。代码生产成本往下走，验证、治理和保障吃掉的价值份额自然可能往上走。

不过，占比上升和绝对支出增加是两回事，软件支出这个分母本身也在动。一旦企业用更低价格造出远超以往的软件，代码总量和运行环境会跟着膨胀；要是安全能力并进了现有平台，预算分类又会重写。这句预测适合用来推演价值结构，直接拿去拍市场规模或给每家企业套统一预算比例就跳步了。

真正可核查的大动作，是 OpenAI 的 10 亿美元防守支持承诺。9 月 3 日的公告写明，这项全球计划以补贴 Daybreak 使用为核心，配套培训、技术支持和合作，目标是在随后六个月内消耗完相关额度。它属于服务与支持额度承诺，不同于已经拨付给机构的现金或已确认的产品收入。[Daybreak 支持计划](https://openai.com/index/daybreak-for-frontline-defenders/)

补贴最终管不管用，取决于资源薄弱的机构能不能把模型能力变成可维护的改进。免费或低价算力减掉了部分开销，人手、流程和长期维护责任还得组织自己接住。所以技术支持和合作网络是出实效的核心配置，远不止送算力的附赠品。

## 八、接下来拿什么证据检验这三条路线？

把访谈和公开动作拼起来，眼前是三条成熟度不同的路线：

**科学路线已备齐模型和研究材料，正等更硬的领域结果。** 数学成果需要持续审查和学科吸收；生命科学产品已上线，收购也把版图推向了工作流，后续要看药物开发周期和成功率有没有发生结构性变化。

**代理路线已端出新产品形态，正等长期使用验证。** 持续工作和动态界面都有了对应产品，真正的考卷是用户能不能少操心、少返工、稳稳托付重要任务。入口规模、演示成功率和长期采用可靠度，得拆开记账。

**安全路线已落了组织投入和支持计划，正等可持续的风险下降。** 工程师占比和补贴额度亮出了优先级，终局指标仍是更多关键漏洞得到可靠修复，且这套能力能真正覆盖资源不足的组织。

贯穿三条线的共同考题，是人怎么握住有效判断权。发布方把“人类掌握方向”排在了访谈最后一章。[节目章节与说明](https://podcasts.apple.com/us/podcast/the-changing-physics-of-cybersecurity-and/id1668002688?i=1000796472163) 落到工程实践里，放一个确认按钮远远不够。人得看清有哪些选项、证据有多强、行动会产生什么后果，手里还得真有否决或改道的能力。

这场访谈最值得留下的，是比“AI 加速一切”具体得多的观察：生成能力飙升之后，稀缺资源会流向能让产出成立的东西，包括实验数据、专业判断、组织协同、可靠交付和信任。

模型厂商能把这些环节串多紧，决定它们能走多远；专业机构能守住多少不可替代的环节，决定自己还有没有主动权。未来几年的赢家，多半属于能证明更多事情真正做完的那一边。

## 原始访谈与核查索引

- [No Priors 原视频](https://www.youtube.com/watch?v=AwuTTOJGEi0)，2026 年 10 月 15 日。
- [发布方节目页](https://podcasts.apple.com/us/podcast/the-changing-physics-of-cybersecurity-and/id1668002688?i=1000796472163)：01:11 数学，05:55 监督，07:45 生物数据，11:28 药物发现，14:18 监管，16:51 Dots，19:19 消费与工作，22:02 界面，26:08 安全，32:55 投资，35:49 人类控制。
- [完整机器转录](https://podscripts.co/podcasts/no-priors-artificial-intelligence-technology-startups/revolutionizing-cybersecurity-and-ai-driven-science-with-openai-president-greg-brockman)：覆盖完整讨论，章节时间以发布方目录为准。
