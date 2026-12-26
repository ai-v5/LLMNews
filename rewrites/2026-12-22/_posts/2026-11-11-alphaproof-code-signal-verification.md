---
title: "AlphaProof Code：把协议安全证明落到机器码，工程上还要信任什么"
date: 2026-11-11T05:39:00+08:00
summary: "AlphaProof Code 把 Signal 协议安全声明接到编译后的 libsignal，并公开 Lean 证明材料。它让 AI 交付物接受独立内核验收，也把规范、机器语义、密码假设和应用边界摆到了台前。"
last_modified_at: "2026-12-22"
section: explainer
label: "AI 与形式化验证"
tags: [AlphaProof Code, Lean, Signal, 形式化验证, 智能体, 软件安全]
demo: false
sources:
  - title: "Google DeepMind：Introducing AlphaProof Code，2026-11-10"
    url: "https://deepmind.google/blog/introducing-alphaproof-code/"
  - title: "Google DeepMind 官方 RSS：公告时间"
    url: "https://deepmind.google/blog/rss.xml"
  - title: "AlphaProof Code: Verifying Signal’s Security at the Machine-Code Level，2026-11-10"
    url: "https://deepmind.google/documents/36/Formal_Verification_of_Signal_4.pdf"
  - title: "公开验证材料固定快照 808b4b7"
    url: "https://github.com/google-deepmind/code-verification/tree/808b4b7ffef198e6a91f71ed776d641a1c236882"
  - title: "计算安全主定理"
    url: "https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/Computational/Theorems/Main.lean"
  - title: "符号安全主定理"
    url: "https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/Symbolic/Theorems/Security.lean"
  - title: "Comparator 的检查方式与边界"
    url: "https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/comparator/README.md"
---

## 证明直接落到了可识别的机器码上

AlphaProof Code 把抽象的协议安全性质直接连到了一份编译后的机器码上。AI 写完代码，工程师往往还得靠测试和代码审查兜底；这条路线换了一种交付方式：让 AI 针对既有代码生成证明，再交给独立的 Lean 内核核验。

Google DeepMind 在 11 月 10 日公开了这项针对 Signal 协议实现的研究和 Lean 验证材料，官方 RSS 记录的公告时间为 12:02:28 UTC（北京时间 20:02:28），源码固定在 `808b4b7ffef198e6a91f71ed776d641a1c236882`。评估这份成果的工程价值，既要看证明本身成不成立，也要看被证明的对象、运行环境和攻击模型有没有盖住实际需求。

## 验证对象锁死在一份 ELF 文件

按[仓库说明](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/README.md)，验证对象是 libsignal v0.105.4 和 spqr v1.6.0。项目把既有 Rust 实现接入一个命令行封装程序，编译成 AArch64 Linux 可执行文件。核心入口是初始化会话、发送和接收；密钥生成和完整手机应用都在范围之外。

具体证明了哪份程序，由 [`cliElfBytes`](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/LibsignalBinary/Specifications/SignalSession/CliElf.lean) 绑定到一份 SHA-256 固定的 ELF 文件。主定理同时核对了代码布局、地址和重定位怎么落在这份文件里。审阅者拿到手，可以追问到具体哪一串字节，不用光信一个版本号。

这么做缩小了设计与实现之间的缝隙。协议写在纸上成立，到了序列化、会话状态更新、内存处理或编译结果里照样可能跑偏。直接证明目标机器码，就把这类偏离纳进了必须处理的范围。代价也明确：只要改了编译参数、链接方式或运行环境，这层对应关系就得重新证一遍。

## 证明链条分三步接通

公开的[计算安全入口](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/Computational/Theorems/Main.lean)和[符号安全入口](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/Symbolic/Theorems/Security.lean)走的是同一条三步链路：

1. 写明安全目标：哪些状态泄露后，哪些消息仍要保密，以及攻击者能安排哪些交互。
2. 证明机器码在给定环境下实现了 Lean 模型描述的状态变化。
3. 把模型层的安全结论转移到该二进制的执行轨迹上。

第二步最关键。模型本身再安全，也得靠精化（refinement）证明搭桥，主定理再把模型安全和实现对应关系接起来。

两条安全路线各管一摊。符号路线把密码操作抽象成带规定性质的运算，适合分析状态和交互；计算路线把攻击成功率挂钩到底层密码假设、查询预算和统计项。两者提供互补证据，各自成立在自己的假设里。

## AI 负责写证明，人负责守住规范

Lean 检查的是形式化命题和它的证明。要是前提提前排除了困难情况，证明写得再长也补不回来。比如一条服务可靠性声明限定输入“永远不会失败”，形式上成立，对工程验收却毫无用处。

AlphaProof Code 因此把规范审阅和证明生成拆开。按公开的 [Comparator 配置与说明](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/comparator/README.md)，检查器要同时核对命题、它递归依赖的定义以及允许使用的公理，最后在全新的 Lean 内核环境里重放导出的证明。光比对最外层那一行定理声明会漏掉问题——底层被引用的定义同样能改变它的含义。

我会把这套验收思路搬进 AI 工程流程。任务目标必须带可追踪的版本，干活的一方无权靠改目标来宣布交差。规范可以修订，但每次改动都得走单独审阅。

落地时还要看清脚本本身的前提。Comparator 文档写明，检查过程依然信任规范依赖，且流程上先构建不可信解答、再准备挑战目标；这套流程面向的是配合审查的开发场景，防恶意代码篡改不在它的设计之内。要用于外部投稿、供应链或自动合并平台，得另行加上构建隔离和目标保护。

## 仍需人工审查的五层可信基

形式化验证省掉了逐行相信证明推导的成本，剩下的信任集中在这五处：

- **Lean 检查内核。** 接受核验结果，前提是检查器本身可靠。
- **规范。** 它是否真的表达了用户需要的安全，还是退化成了更容易成立的弱化版本。
- **机器与进程语义。** Lean 里的指令、内存、加载器和系统调用模型得对应真实运行环境。项目把这些放进独立的[可信定义目录](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/arm64-semantics/Arm64/Trusted/README.md)，与内核能检查的推导分层管理。
- **外部例程合约。** 部分底层密码原语、库函数和输出操作用了 hook，按规定行为代替逐条执行真实实现。这些合约与密码安全假设仍需成立。
- **对象与环境对应关系。** 固定的二进制、符号提取、构建过程和部署环境，落地时都要核对。

这样审计资源就有了更清楚的去向：集中看“证明了什么、假设了什么、对应哪份产物”，不用逐行读 AI 生成的证明。

## 读结论先看前提和边界

[公开定理定义](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/Symbolic/Specifications/Security/Binary.lean)直接带着合约、初始化、随机性和碰撞分支等条件；[执行轨迹定义](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/Symbolic/Specifications/Refinement/Statement.lean)也明确约束了调用和会话状态。看见定理名字带 “secure”，得先翻开这些条件。

[原始论文第 5 节](https://deepmind.google/documents/36/Formal_Verification_of_Signal_4.pdf)划出了几条实用边界：

- 计算安全结果面向经典攻击者。
- 符号路线允许碰撞例外，不计算其概率。
- 棘轮结论不覆盖 SPQR 带来的抗量子入侵后恢复。
- 侧信道、群聊、多设备和完整应用环境都在范围之外。
- 概率界受会话规模影响，上界过宽时会失去实际信息。

这些边界决定了这份成果怎么复用。做安全关键系统，建议拿自己的攻击模型、状态生命周期和部署差异逐项对照，分清哪些条件已有机器码级证据，哪些还得补新证明或测试。

## 开源材料给了入口，维护成本留待检验

按[原始论文第 7 节](https://deepmind.google/documents/36/Formal_Verification_of_Signal_4.pdf)，项目产出约 650 万行 Lean 证明，由 5 位研究者在四周内完成。这四周把规范制定、审阅和代理持续运行都算进去了，反映的是完整人机协作周期的总投入；直接当成无人值守工期或固定的人力节省倍数会误读。

公开材料给了读者直接检查的入口。[README](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/README.md) 固定了 Lean、Rust 等工具版本，并给出构建、二进制校验和 Comparator 重放路线。代码原则上按 Apache 2.0 发布，libsignal 等第三方材料保留各自许可，引入前要把这两部分分开看。

静态对比论文和源码还能看到一个常见现象：文档落后于代码。论文映射表对历史漏洞反证迁移状态的表述还停留在旧版，而[具体反证声明](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/Symbolic/BugInjection/Disproofs/Cheval26WeakStateCli.lean)已经用上了当前的 placed 安全谓词。部分辅助合成反证还留有未完成项，位于[非默认构建目标](https://github.com/google-deepmind/code-verification/blob/808b4b7ffef198e6a91f71ed776d641a1c236882/lakefile.lean#L664-L675)里，和默认构建是分开的。文档里提到了 CI 流程，实际构建结果仍要看外部重放。

AlphaProof Code 最值得关注的方向，是给 AI 的大规模产出配上明确对象、明确规范和独立验收路线。下一步能走多远，要看三件事：外部团队能否顺利重放、规范能否持续审计、软件升级后维护证明要花多大代价。证明生成变快之后，工程重心会更明显地落在定目标、守可信边界和盯版本一致上。
