---
title: "每日AI新闻｜桌面智能体、MCP 连接与供电布局"
date: 2026-11-09T05:31:00+08:00
summary: "Open WebUI 上线桌面伴侣，Activepieces 补齐 MCP OAuth2，LiteLLM 和 llama.cpp 修复网关与算子问题，FT 披露 Anthropic 供电设备交易。"
last_modified_at: "2026-12-22"
section: daily
label: "每日AI新闻"
tags: [智能体, 开源, 推理系统, 数据中心]
demo: false
sources:
  - title: "Open WebUI v0.13.2 补丁"
    url: "https://github.com/open-webui/open-webui/releases/tag/v0.13.2"
  - title: "Open WebUI v0.13.1"
    url: "https://github.com/open-webui/open-webui/releases/tag/v0.13.1"
  - title: "Activepieces 0.93.0"
    url: "https://github.com/activepieces/activepieces/releases/tag/0.93.0"
  - title: "LiteLLM v1.108.3 LTS"
    url: "https://github.com/BerriAI/litellm/releases/tag/v1.108.3"
  - title: "llama.cpp b12208"
    url: "https://github.com/ggml-org/llama.cpp/releases/tag/b12208"
  - title: "FT：Anthropic 发电设备交易报道"
    url: "https://www.ft.com/content/41bf5c6a-9735-4f1a-a8e3-2bcccad58ba0"
  - title: "Piper Sandler：OnePWR 交易记录"
    url: "https://www.pipersandler.com/investment-banking-transactions/onepwr-solutions-20260901"
---

本期覆盖北京时间 2026 年 11 月 8 日 05:31 至 11 月 9 日 05:31。筛查涵盖模型、智能体、芯片与推理系统、开源及产业应用，只留了五条有实质增量的动态，没有拿旧闻凑数。GitHub 版本时间统一取对应 API 的 `published_at`。

## 1. LiteLLM 1.108.3 LTS：修掉大体积 MCP 返回截断和重复审核

如果你的智能体经由 LiteLLM 网关回传大体积工具结果，建议优先回归这个补丁。[官方发布说明](https://github.com/BerriAI/litellm/releases/tag/v1.108.3)列了三项修复：MCP 工具结果超过 1 MiB 时，SSE 流可能提前结束，这个问题自 v1.103.0 起就存在；模型级 `post_call` guardrails 会把同一份响应检查两次，导致审核提供方被重复调用；Bedrock 部署将 `api_base` 设为空字符串时请求会报错。

这是紧接昨日 1.108.2 的 LTS 补丁，发布于北京时间 11 月 8 日 06:29:58（UTC 11 月 7 日 22:29:58），[版本 API](https://api.github.com/repos/BerriAI/litellm/releases/tags/v1.108.3) 标为正式版。修掉重复审核能省掉多余请求，实际费用和延迟降多少取决于具体部署。

## 2. llama.cpp b12208：让 Top-K 并列候选选择更可复现

[b12208](https://github.com/ggml-org/llama.cpp/releases/tag/b12208) 收录了 CUDA/Metal radix Top-K 的确定性更新（[PR #31084](https://github.com/ggml-org/llama.cpp/pull/31084)），发布于北京时间 11 月 8 日 23:47:03（UTC 15:47:03），[版本 API](https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/b12208) 标为预发布版。

Metal 之前用原子计数器收集候选，阈值处一旦出现并列值，排序乃至入选子集就会受线程调度影响。新方案改用确定性的排名与写入机制，并开启了 Metal 后端的确定性自检。改动落在 Top-K 基础算子层，适合用来排查并列值引发的运行差异。

使用 CUDA 时要留意一个例外：PR 指出，CCCL 3.4.3 及以上版本的单行或双行输入仍走 DeviceTopK，并列选择依旧受调度影响。PR 讨论与发布记录里还涉及不同硬件上的性能回退和后续调整，这里不引用单一加速百分比。

## 3. FT 披露 Anthropic 发电设备交易：新的是报道，不是签约

新消息是 11 月 8 日的报道披露，按报道说法，交易本身发生在 9 月底。《金融时报》称，Anthropic 以约 34 亿美元拿下 OnePWR Solutions 的 1.7 GW 燃气发电机采购承诺——算力扩张的竞争正从芯片数量延伸到供电设备交付。[路透社同日报道](https://www.reuters.com/business/energy/anthropic-secures-34-billion-generator-deal-ai-data-centers-ft-reports-2026-11-08/)也将消息归因于 FT。

交易顾问 [Piper Sandler 的公开记录](https://www.pipersandler.com/investment-banking-transactions/onepwr-solutions-20260901)列出一笔 2026 年 9 月、34 亿美元的 OnePWR 发电平台出售交易，买方只写“一家前沿 AI 实验室”，未点名 Anthropic。这能印证交易规模与月份。由于 FT 与路透全文未能直接读取，报道细节依据公开索引核对，目前也未取得合同或 Anthropic 的直接确认。

时间上，顾问记录对应 9 月，FT 和路透报道发于 2026 年 11 月 8 日，属于本期新披露。如果报道属实，拿到采购承诺离真正送电还有距离，实际部署仍要过工程、许可、燃料和交付这几关。

## 4. Open WebUI 0.13.1 / 0.13.2：桌面智能体入口与 HTTP 补丁

Open WebUI 正在把聊天界面推向执行工作台。[0.13.1 官方说明](https://github.com/open-webui/open-webui/releases/tag/v0.13.1)引入了面向 macOS、Windows 和 Linux 的 Tether 桌面伴侣，把本机文件、仓库和工具接到 Open WebUI；在提供智能体的 Open Terminal 上，Claude Code、Codex、Pi 等可以出现在模型选择器里。版本还加了默认关闭的自动工具权限模式：由审核模型评估工具请求，无法完成审核时转为请求用户批准。

0.13.1 发布于北京时间 11 月 8 日 19:07:53（UTC 11:07:53），[版本 API](https://api.github.com/repos/open-webui/open-webui/releases/tags/v0.13.1) 标为正式版。接入本机意味着可操作范围明显变大；自动审核会把工具、参数和最近消息发给配置的评分 API，部署前得先把数据边界划清楚。发布方还提示本版含安全修复，细节待 CVE 分配后公开。

**补充核验（北京时间 11 月 9 日 05:35）。** 同一窗口内，[0.13.2](https://github.com/open-webui/open-webui/releases/tag/v0.13.2) 在约 46 分钟后紧随发布（北京时间 11 月 8 日 19:53:42 / UTC 11:53:42），[版本 API](https://api.github.com/repos/open-webui/open-webui/releases/tags/v0.13.2) 标为正式版。它修复了经普通 HTTP 访问局域网或 Docker 地址时，聊天因 `crypto.randomUUID is not a function` 卡在加载态的问题；评论和含渲染块的 Markdown 编辑也修了同类 UUID 错误；Side Chat 权限开关不再依赖 Temporary Chat 开关。我会把 0.13.2 当作评估 0.13.1 的必带补丁。普通 HTTP 仍是明文传输，内网部署需自行处理传输加密。

## 5. Activepieces 0.93.0：补齐 MCP OAuth2 与批量操作审批

对自动化平台来说，连接认证和写操作审批的重要性不亚于模型选择。[0.93.0 发布记录](https://github.com/activepieces/activepieces/releases/tag/0.93.0)为 MCP 客户端补上 OAuth2 支持，调整了连接页面，并增加五个 AI 客户端入口；修复列表涵盖聊天在批量操作改变数据前请求批准，以及部分 OAuth2 连接刷新问题。

该版本发布于北京时间 11 月 8 日 22:30:22（UTC 14:30:22），[版本 API](https://api.github.com/repos/activepieces/activepieces/releases/tags/0.93.0) 标为正式版。自托管用户升级前，建议先查看项目的破坏性变更说明，并回归现有工作流。

## 编辑说明

这个窗口内没有核实到够格纳入的重磅模型或新芯片发布。选稿时间只认原始发布日期，而非聚合页面的刷新日期。比如 [OpenAI 官方更新日志](https://developers.openai.com/api/docs/changelog)把 Agents API 自动审核列在 10 月 30 日、Live API 外呼 SIP 列在 11 月 2 日，因此没有按 11 月 8 日的新功能重报。
