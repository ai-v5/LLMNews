---
title: "AI 日报：SGLang 1.0 堵住缓存雪崩，OpenAI 公开四维庞加莱稿件，Dot 构造可复核"
date: 2026-12-06T05:30:00+08:00
summary: "SGLang 的 59% 吞吐涨幅来自高拥塞下保住前缀缓存；另两则 AI 数学进展，各自只撑起一部分结论。"
last_modified_at: "2026-12-22"
section: daily
label: "AI 动态"
tags: ["推理","AI 数学","智能体"]
demo: false
sources:
  - title: "SGLang v1.0.0 发布说明"
    url: "https://github.com/sgl-project/sglang/releases/tag/v1.0.0"
  - title: "SGLang P/D 调度改动与对照"
    url: "https://github.com/sgl-project/sglang/pull/46812"
  - title: "OpenAI 数学仓库发布 PR"
    url: "https://github.com/openai/math/pull/7"
  - title: "OpenAI 第 381 组形式化范围"
    url: "https://github.com/openai/math/blob/231fff3/lean/docs/381.md"
  - title: "Clay 数学研究所：三维庞加莱猜想"
    url: "https://www.claymath.org/millennium/poincare-conjecture/"
  - title: "Dot 用户的一手记述"
    url: "https://echo.ls/dots-cwc/"
  - title: "Brouwer 定重码公开表"
    url: "https://aeb.win.tue.nl/codes/Andw.html"
  - title: "Stapleton 的 630 码字种子"
    url: "https://aeb.win.tue.nl/codes/cwc/d12/a32.12.15.630H"
  - title: "表中 640 码字构造"
    url: "https://aeb.win.tue.nl/codes/cwc/d12/a32.12.15.640H"
  - title: "OpenAI、Anthropic 的联合声明"
    url: "https://openai.com/index/joint-statement-recent-advances-cryptography/"
  - title: "LocalAI v5.2.0 发布说明"
    url: "https://github.com/mudler/LocalAI/releases/tag/v5.2.0"
---

今天两条主线值得盯紧。SGLang 1.0 报出的 59% 提速，干的其实是堵住高负载下的缓存雪崩；OpenAI 放出的四维数学稿件，目前停在公开证明材料的阶段，距离独立核验还差着检查器实跑和同行审稿。以下动态覆盖北京时间 12 月 6 日 05:30 之前的 24 小时，没有公开时分的来源按原页日期标注。

## 1. SGLang 1.0：59% 的提速来自堵住缓存雪崩

[SGLang 1.0](https://github.com/sgl-project/sglang/releases/tag/v1.0.0) 于 12 月 5 日 06:25（北京时间）发布。它删掉了部分 0.5 时代就已弃用的参数，以前只打印告警的配置，现在会在启动时或请求入口直接报错。网关换成了 Rust 实现的 `sgl-router 0.1.0`，实验性 Rust HTTP 前端默认保持关闭；模型列表新增了 Kimi K3.1 Pro 等支持。

发布说明里最高 +59% 的吞吐涨幅，出处是 [P/D 调度改动对照](https://github.com/sgl-project/sglang/pull/46812)。测试在 GB300 上跑 FP4 DeepSeek-V4.1-Flash，重放 7,480 并发会话的多轮智能体流量。原来 Decode 槽位打满时，请求卡在 Prefill 预备队列里，队列中的前缀不续期就会被挤出显存；下一轮再从外部缓存读回来，Prefill 反而更慢，越堵越慢。改动只做了一件事：把排队前缀纳入缓存刷新。

效果很直白：
- 设备前缀命中所服务的 prompt token 占比从 20.5% 升到 73%，是原来的 3.5 倍多；L3 占比从 74% 降到 22%，超过一半的 prompt token 不用再走外部缓存回源。
- P90 首 token 延迟从 147 秒掉到 59.8 秒，直接砍掉近六成，拥塞时的长尾明显收敛。
- +59% 吞吐就出在这组拥塞工况；健康对照组的吞吐变化是 −2.5%，作者判断在噪声范围内。

这组收益吃的是高并发拥塞和多轮前缀复用的场景。我会建议在升级前单列一步，把旧启动参数逐项过一遍，再用自己的并发度、前缀复用率和 P90 延迟目标重压一次。

## 2. OpenAI 公布光滑四维庞加莱猜想的反例稿件

12 月 5 日 09:03（北京时间），[OpenAI 数学仓库](https://github.com/openai/math/pull/7)合入六篇稿件及 Lean 材料，主张存在一个光滑流形，它与标准四维球面拓扑同胚，却不微分同胚。通俗点说：只看连续变形，两者是同一种空间；一旦计入光滑结构，它们就分道扬镳。这和佩雷尔曼已经解决的[三维庞加莱猜想](https://www.claymath.org/millennium/poincare-conjecture/)是两个不同的命题，三维结论照旧。

看这批材料时，先划清覆盖面。[形式化范围说明](https://github.com/openai/math/blob/231fff3/lean/docs/381.md)把机器核验目标严格收口在「四维光滑猜想的否定」这一条结论上，稿件里的精确 Yamabe 不变量、无穷多个反例等主张都在目标之外。发布 PR 也明写了，准备这次合入时没有运行 Lean 或 Comparator。

所以目前的材料停在公开待跑的阶段。接下来各看三条线：仓库里给了哪些形式化材料、Lean/Comparator 实跑输出什么、同行专家逐篇审稿怎么说。

## 3. 常驻智能体给出 633 个定重码字，公开表随后升到 640

一位用户在 12 月 4 日的[记述](https://echo.ls/dots-cwc/)里提到，自己只让 Dot 跟踪这个问题的最新进展，结果收到了一个基于 630 码字种子改出的 633 码字构造。我们拿 [630 码字种子](https://aeb.win.tue.nl/codes/cwc/d12/a32.12.15.630H)套上原文补丁重建了候选，三项硬指标全部通过：633 个码字互不相同，每个 32 位字恰有 15 个 1，全部 200,028 对码字的最小汉明距离是 12。

不过 12 月 5 日更新的 [Brouwer 公开表](https://aeb.win.tue.nl/codes/Andw.html)已经挂出另一位构造者的 [640 码字方案](https://aeb.win.tue.nl/codes/cwc/d12/a32.12.15.640H)，同样通过这三项检查。633 已被刷新，640 也是当前已知下界而非最优证明。

构造本身随时可复算；Dot 在后台怎么决定搜索路径，目前只有用户的一手记述。把它当成常驻智能体能交出可复核小成果的样本很合适，要上升到通用自主科研能力，还缺更硬的证据。

## 4. OpenAI 与 Anthropic 把后量子迁移目标提到 2027 年上半年

12 月 5 日，两家公司在[联合声明](https://openai.com/index/joint-statement-recent-advances-cryptography/)中表示，对未发布模型的内部测试发现了部分现有密码体系的弱点，已经上报美国政府。按声明说法，这些发现不影响 NIST 的后量子标准，对公众也没有即时威胁。两家计划在 2027 年上半年迁完自家系统，关键系统会更早启动。

这份时间表只约束两家公司自己的系统；对外来看，眼下既没有行业统一期限，也看不到公开系统普遍受波及。对基础设施团队，我建议现在就顺手把家底摸清：证书、密钥管理和第三方依赖分别归谁管，把迁移演练和回退路径提前排进升级计划里。

## 5. LocalAI 5.2.0：兼顾显存调度与工作流人工审批

[LocalAI v5.2.0](https://github.com/mudler/LocalAI/releases/tag/v5.2.0) 于 12 月 5 日 17:08（北京时间）发布。推理侧更新了 `llama.cpp` 路径，支持随排队负载动态调整草稿生成，也支持在显存紧张时流式加载模型专家。工作流这边可由文件到达、事件或定时任务触发，在把结果发出去之前插一道人工审批节点。

专家流式加载的账很好算，就是拿数据搬运换显存。验收别停在「模型能拉起来」，得压上持续负载看吞吐和尾延迟。工作流侧同样要划清边界：触发、读取输入和对外发送是三份独立权限，就算任务跑自动化，外发出口依然该卡在明确授权上。
