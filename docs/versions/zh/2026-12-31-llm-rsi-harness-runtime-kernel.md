---
title: "LLMRSIHarness：把递归自我改进做成可审计的运行时"
date: 2026-12-31T21:10:00+08:00
summary: "一个 Rust RSI 内核把权限、评测、崩溃恢复、休眠唤醒和可观测性放进同一条控制链路，公开矩阵也清楚划出已验证能力与原型边界。"
section: explainer
label: "RSI / Agent 运行时"
tags: [RSI, Agent, Rust, Evaluation, Reliability]
demo: false
sources:
  - title: "LLMRSIHarness 交互展示页"
    url: "https://ai-v5.github.io/LLMRSIHarness-public/"
  - title: "LLMRSIHarness-public GitHub"
    url: "https://github.com/ai-v5/LLMRSIHarness-public"
  - title: "LLMRSIHarness README"
    url: "https://github.com/ai-v5/LLMRSIHarness-public/blob/main/README.md"
layout: post
lang: zh-CN
version_of: /2026/12/31/llm-rsi-harness-runtime-kernel/
permalink: /2026/12/31/llm-rsi-harness-runtime-kernel/v1/
alternate: /en/2026/12/31/llm-rsi-harness-runtime-kernel/v1/
translated_on: "2026-12-31"
---
LLMRSIHarness 把“让智能体持续改进”做成了可审计、可恢复、可暂停的运行时内核。它用 Rust 实现 RSI（Recursive Self-Improvement，递归自我改进），把目标、候选版本、评测、预算、权限和恢复状态放在一条可追踪链路里。

项目主页和源码公开：[交互展示页](https://ai-v5.github.io/LLMRSIHarness-public/) · [GitHub 仓库](https://github.com/ai-v5/LLMRSIHarness-public)。项目采用 Apache-2.0，展示页列出 **177 Verified Tests**、**8 Crates**、**5 Core Tasks**、**10 Data Conduits**、**60 FPS Live** 和 **32 KiB Cap**。这些数字来自项目公开说明，仓库 README 还区分了已验证能力、机制验证和原型边界。

## 先把裁判和候选分开

RSI 最危险的状态，是候选智能体既改代码，又改评测规则。LLMRSIHarness 把系统分成可信控制面和不可信演化面。**L4B_CORE_PREFIXES** 保护控制、存储和评测目录，默认拒绝写入；候选在隔离的 Git worktree 中工作。

**GoalContract**、**AgentCharter**、**PackManifest** 由 Owner HMAC-SHA256 签名冻结。保留集放进加密的 **HoldoutVault**，评测时经 **--holdout-stdin** 管道送入，避免明文进入候选工作区。晋升要经过配对 ABBA 统计门禁：Mann-Whitney U、Bonferroni 校正和 holdout 不退化约束共同裁决。

## 五类中断都有恢复路径

SQLite WAL 是唯一权威账本，单事务 CAS **atomic_commit_candidate_decision** 负责候选裁决和指针提交，覆盖 **LockedParent**、**Dispatched**、**Evaluating**、**Post-Commit**、**Paused** 五类中断点。重启时先读取账本和幂等键，再决定继续路径，避免未知外部副作用被盲目重放。

**Infinite Mode** 把休眠纳入状态机：阶段结束写入 **Resting**、释放锁，等待 X 分钟后重新读取数据库、变更指纹和 **STOP** 信号，在 **Continue**、**RestAgain**、**Stop** 中选择。对算子搜索、调度器调参和长实验，这种语义比“脚本挂着继续跑”可靠得多。

## DomainPack 让同一内核服务不同目标

外部 **TOML/JSON DeclarativeDomainPack** 描述评测领域，**rsi.provider.v1** 用 JSON-RPC stdio 接入执行后端。八个 workspace crate 分别覆盖核心实体、协议、WAL 存储、评测、Provider、运行时、Dashboard 和 CLI。

**TASK-000** 已能在独立评测检出中真实执行 cargo build / cargo test，再由 **rsi-supervisor** 切换二进制并回滚失败版本。这说明公开仓库已有离线真编译闭环，证据范围还没有扩展到任意生产集群的自动改进。

## 看板读 WAL，不抢内核锁

**rsi-dashboard** 只读 SQLite WAL，通过零依赖 HTTP/1.1 和 SSE 提供 **/api/stream** 等接口，不争抢 **DataDirLock**。任务可以挂 **presenter** 角色，把领域指标转换成 **rsi.presenter.v1** 视图。执行提示限制为 **32 KiB**，原始/裁剪提示的字节数和 SHA-256 都会记录；连续出现持平候选时注入 **CandidateFeedback / AttemptFeedback**，不改变评测和预算不变量。

## 公开边界写得很诚实

WAL 账本、Owner HMAC 与加密 holdout、**L4B_CORE_PREFIXES**、五点恢复、Dashboard/Presenter 和 Infinite Mode 被列为“真实可用（已验证）”。DomainPack 和 Rubric 属于“机制已验证”，范围是 CPU 或合成回放。OS 级多用户沙箱和经审计密码库仍是“尚未引入（原型边界）”：目前使用应用层权限、密钥文件 ACL、Git worktree 和可选 **ExternalSandbox**，**ed25519** 与 **chacha20poly1305** 尚未接入。

我的判断是，这个项目最有价值的地方不是把 RSI 说成已经成熟，而是把可信评测、幂等恢复和可插拔领域接入做成了控制面。对 Ascend、GPU 和异构集群，可以把算子、通信策略、调度参数和编译产物包装成 DomainPack，把 MFU、P99、goodput、错误率和回滚成本写入 GoalContract。生产部署仍要补 OS 级沙箱、密钥管理、资源配额和硬件故障注入，但作为 RSI 系统的可审计起点，它的工程骨架已经清楚。

来源：[LLMRSIHarness 交互展示页](https://ai-v5.github.io/LLMRSIHarness-public/)；[LLMRSIHarness-public GitHub](https://github.com/ai-v5/LLMRSIHarness-public)；[README](https://github.com/ai-v5/LLMRSIHarness-public/blob/main/README.md)。
