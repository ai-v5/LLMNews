---
title: "LLMRSIHarness：先锁住裁判，再让候选持续进化"
date: 2026-12-31T21:10:00+08:00
summary: "一个 Rust RSI 内核把权限、评测、崩溃恢复、休眠唤醒和可观测性放进同一条控制链路，并公开划出已验证能力与原型边界。"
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
editorial_version: v2
---
LLMRSIHarness 把“智能体不断尝试”提升成一套有权限边界、有评测证据、有崩溃恢复的 RSI（Recursive Self-Improvement，递归自我改进）运行时。Rust 内核将目标契约、候选版本、评测、预算、权限和运行状态串成一条可审计链路。

[交互展示页](https://ai-v5.github.io/LLMRSIHarness-public/) 与 [GitHub 仓库](https://github.com/ai-v5/LLMRSIHarness-public) 均已公开，采用 Apache-2.0。展示页给出的公开指标是 **177 Verified Tests**、**8 Crates**、**5 Core Tasks**、**10 Data Conduits**、**60 FPS Live** 和 **32 KiB Cap**；README 把真实验证、机制验证和原型边界分开。

## 候选不能同时当选手和裁判

可信控制面与不可信演化面由 **L4B_CORE_PREFIXES** 隔开，控制、存储、评测路径默认拒绝写入，候选在隔离 Git worktree 中演化。**GoalContract**、**AgentCharter**、**PackManifest** 用 Owner HMAC-SHA256 冻结；加密 **HoldoutVault** 只通过 **--holdout-stdin** 向评测进程提供保留集。

候选晋升要过配对 ABBA 门禁：Mann-Whitney U、Bonferroni 校正和 holdout 不退化约束共同决定结果。它的核心设计是把评测权威留在控制面，候选只负责提出改动。

## 五种中断被写进状态机

SQLite WAL 是权威账本，**atomic_commit_candidate_decision** 用单事务 CAS 提交候选裁决和指针变化，覆盖 **LockedParent**、**Dispatched**、**Evaluating**、**Post-Commit**、**Paused**。重启读取账本和幂等键后再继续，减少未知外部副作用被重复执行的风险。

**Infinite Mode** 让休眠成为正式阶段：写入 **Resting**、释放锁、等待 X 分钟，唤醒后复核数据库、变更指纹和 **STOP**，再选 **Continue**、**RestAgain** 或 **Stop**。长时间算子搜索和调度器实验都需要这种可追踪的休眠语义。

## 领域评测通过协议接入

外部 **TOML/JSON DeclarativeDomainPack** 负责描述评测领域，**rsi.provider.v1** 通过 JSON-RPC stdio 连接执行后端。八个 crate 覆盖核心实体、协议、存储、评测、Provider、运行时、Dashboard 和 CLI。**TASK-000** 已在独立评测检出中真实执行 cargo build / cargo test，**rsi-supervisor** 可切换二进制并回滚失败版本；这项证据对应公开仓库的离线闭环。

## 观测路径不碰关键锁

**rsi-dashboard** 只读 SQLite WAL，借助零依赖 HTTP/1.1 和 SSE 提供 **/api/stream**，不争抢 **DataDirLock**。**presenter** 角色把吞吐、延迟或其他指标转成 **rsi.presenter.v1**。执行提示上限是 **32 KiB**，系统记录原始/裁剪提示的字节数和 SHA-256；相同或持平候选会收到 **CandidateFeedback / AttemptFeedback**，评测、晋升和预算规则保持不变。

## 能力矩阵把边界摆在台面上

WAL 账本、Owner HMAC 与加密 holdout、**L4B_CORE_PREFIXES**、五点恢复、Dashboard/Presenter 和 Infinite Mode 属于“真实可用（已验证）”。DomainPack 与 Rubric 属于“机制已验证”，范围是 CPU 或合成回放。OS 级多用户沙箱和经审计密码库仍是“尚未引入（原型边界）”：已有应用层权限、密钥文件 ACL、Git worktree 和可选 **ExternalSandbox**，**ed25519** 与 **chacha20poly1305** 尚未接入。

这份分层说明很重要。它把测试通过、离线自举和生产级隔离放在不同台阶上，没有用交互页面替代系统证据。对 Ascend、GPU 或异构集群，算子、通信策略、调度参数和编译产物可以变成 DomainPack，MFU、P99、goodput、错误率和回滚成本可以进入 GoalContract。OS 级沙箱、密钥管理、资源配额和硬件故障注入补齐后，这条控制面才更接近生产。

来源：[LLMRSIHarness 交互展示页](https://ai-v5.github.io/LLMRSIHarness-public/)；[LLMRSIHarness-public GitHub](https://github.com/ai-v5/LLMRSIHarness-public)；[README](https://github.com/ai-v5/LLMRSIHarness-public/blob/main/README.md)。
