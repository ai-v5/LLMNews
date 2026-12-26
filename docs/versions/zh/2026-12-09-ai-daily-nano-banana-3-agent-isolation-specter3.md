---
title: "AI 日报｜Nano Banana 3 进入搜索，AWS 拆开智能体权限"
date: 2026-12-09T05:31:00+08:00
summary: "六条进展：搜索改图、智能体隔离、Perplexity 端云分工、论文检索、昇腾 GRPO 短跑和 Hugging Face SSH 切换。"
section: daily
label: "AI 动态"
tags: [模型, 智能体, 推理, 训练]
demo: false
sources:
  - title: "Google：Nano Banana 3 进入搜索"
    url: "https://blog.google/products-and-platforms/products/search/nano-banana-3-search/"
  - title: "AWS：Strands Box 与 AgentCore 隔离方案"
    url: "https://aws.amazon.com/blogs/machine-learning/deploy-ai-agents-with-layered-policy-governed-isolation-using-strands-box-on-amazon-bedrock-agentcore-runtime/"
  - title: "NVIDIA：Perplexity Computer 的端云部署"
    url: "https://blogs.nvidia.com/blog/perplexity-computer-accelerated-computing-productivity/"
  - title: "Ai2：SPECTER3 与 SPECTER-Bench"
    url: "https://huggingface.co/blog/allenai/specter3"
  - title: "verl：DeepSeek-V4.1-Flash 昇腾训练适配 PR"
    url: "https://github.com/verl-project/verl/pull/9104"
  - title: "verl：固定版本的训练脚本"
    url: "https://github.com/menjiantong/verl/blob/3ac4ced8090379900b6d5af90794d4285185d279/examples/ascend_extras/grpo_trainer/run_deepseek_v4_1_flash_fsdp_turbo.sh"
  - title: "Hugging Face：SSH 主机密钥轮换"
    url: "https://huggingface.co/blog/ssh-post-quantum"
layout: post
lang: zh-CN
version_of: /2026/12/09/ai-daily-nano-banana-3-agent-isolation-specter3/
permalink: /2026/12/09/ai-daily-nano-banana-3-agent-isolation-specter3/v1/
alternate: /en/2026/12/09/ai-daily-nano-banana-3-agent-isolation-specter3/v1/
---

观察窗口：北京时间 2026 年 12 月 8 日 05:31 至 12 月 9 日 05:31。来源日期按发布方显示；仅公开日期的资料不写具体时刻。

## 先看这三件事

- **看模型：**Google 把 Nano Banana 3 推到搜索入口。生成和改图不再需要先打开独立工具。
- **看系统：**AWS 把执行隔离、工具权限和凭证拆成三层；NVIDIA 则公布了 Perplexity 的端侧和云端分别跑什么。
- **看训练：**verl 提交了 64 颗昇腾芯片跑 DeepSeek-V4.1-Flash 的 GRPO 配方。跑完 100 步和中断后能接着跑，是两项不同的验收。

## 1. Google 在 Search 推出 Nano Banana 3

**发生了什么：**Google 12 月 8 日宣布开始在 Search 推送 Nano Banana 3。搜索框和 AI Mode 可上传图片继续编辑，Google Lens 也有创建入口。Google 称新版改善指令遵循、角色一致性，以及对现实物体的处理，并支持透明背景。范围是 AI Mode 支持的地区和语言，需登录且年满 18 岁。

**为什么重要：**改图离用户已有的搜索和拍照动作更近了。对做产品的人，值得测的是改动指定区域后，原图里不该变的人脸、文字和布局能否保住。发布页用的是官方对照示例，还不能据此判断普遍成功率。

来源：[Google，12 月 8 日](https://blog.google/products-and-platforms/products/search/nano-banana-3-search/)。

## 2. AWS 拆开智能体的隔离、权限与凭证

**发生了什么：**AWS 12 月 8 日详解 Strands Box 在 Bedrock AgentCore Runtime 的部署。每个会话由 Firecracker microVM 隔离；内部由 Box 和 Dogwood 决定能访问什么路径、执行什么命令以及调用哪些工具；外部 AgentCore Gateway 为允许的工具请求附上凭证。可选私有 VPC 再收紧网络出口。

**为什么重要：**虚拟机把会话隔开，但不能代替具体业务授权。即使模型选错工具，系统也应能在外部拒绝调用。设计验收可分开检查会话隔离、每个连接器的授权和凭证是否留在沙盒外；公开材料没有提供同负载下的端到端延迟对照。

来源：[AWS，12 月 8 日](https://aws.amazon.com/blogs/machine-learning/deploy-ai-agents-with-layered-policy-governed-isolation-using-strands-box-on-amazon-bedrock-agentcore-runtime/)。

## 3. NVIDIA 公开 Perplexity Computer 的端云分工

**发生了什么：**NVIDIA 12 月 8 日写道，Perplexity 的核心搜索、在线索引和 API 使用云端 NVIDIA GPU，推理栈采用 Dynamo、FlashInfer 和定制 CuTeDSL 算子。DGX Spark 上的 Portable Computer 支持 Nemotron 3.5 Bolt 做本地任务编排，也支持本地 ASR；需要更广研究时可以启用云端模型。

**为什么重要：**“本地智能体”可以只把特定路径留在本地，查外部资料或调用云模型是另一条路径。部署验收应逐项核对代码、文档内容和工具调用最终去哪。NVIDIA 的文章给出了采用案例，但没有给出同负载下的本地时延、吞吐或总成本对照。

来源：[NVIDIA，12 月 8 日](https://blogs.nvidia.com/blog/perplexity-computer-accelerated-computing-productivity/)。

## 4. Ai2 发布 SPECTER3，让论文和专利检索有更细的基线

**发生了什么：**Ai2 12 月 8 日发布四个科学检索嵌入模型，规模从 2.7 亿到 40 亿参数，并发布 SPECTER-Bench。作者评测中，SPECTER3-base 在 54 组测试的候选排序平均 nDCG@10 为 0.828，SPECTER2 为 0.721；在另一个全候选池检索口径的 48 组测试中，Recall@100 为 82.4% 和 67.1%。

**为什么重要：**科研助手要先把证据找对，才谈得上回答。引文邻近只是一个信号，能否找到回答问题的段落、支撑专利比对的先前技术，属于不同任务。两项指标也不能混用：一个看短清单排得好不好，一个看全池检索有没有漏掉相关材料。这是作者基准上的结果，换语料仍要复测。

来源：[Ai2，12 月 8 日](https://huggingface.co/blog/allenai/specter3)。

## 5. verl 社区展示 DeepSeek-V4.1-Flash 的 64 卡 GRPO 短跑

**发生了什么：**12 月 8 日提交的公开 PR 报告，DeepSeek-V4.1-Flash 在昇腾 910 上跑了 100 步 GRPO，DAPO-Math-17K、训练批量 64、回复上限 6,144 token。固定版本脚本显示 4 台 × 16 颗，训练和采样共置；两边各 64 个逻辑 rank 不等于 128 颗物理芯片。此配方使用 BF16，训练侧文本路径采用打包 TND 和 KV AllGather CP4。

**为什么重要：**能看到具体输入长度、节点数和显存取舍，比只有“支持某模型”的列表更有用。但该配方关闭训练检查点，主机上的 Adam 状态尚不能恢复；PR 仍未合并，也没有公开绝对步时。长跑前先验收杀进程后能否从检查点恢复，别把短跑当作生产就绪。

来源：[verl PR #9104，12 月 8 日](https://github.com/verl-project/verl/pull/9104) · [固定版本训练脚本](https://github.com/menjiantong/verl/blob/3ac4ced8090379900b6d5af90794d4285185d279/examples/ascend_extras/grpo_trainer/run_deepseek_v4_1_flash_fsdp_turbo.sh)。

## 6. Hugging Face 公布 SSH 主机密钥轮换

**发生了什么：**Hugging Face 12 月 8 日公告，计划在 **12 月 9 日 17:00 北京时间（09:00 UTC）**轮换 hf.co、ssh.hf.space、ssh.hf.jobs 的 SSH 主机密钥，新密钥组包含抗量子密钥。公告同时说明，仍受支持的常规用户密钥无需仅因主机密钥轮换而换掉。

**为什么重要：**用 SSH 拉权重或在 CI 中固定了服务端密钥的团队，可能在切换时看到远端身份不匹配。先按官方公告核对并更新受信任的指纹，保留严格校验；没有在用 SSH 的流水线不受这次 SSH 切换直接影响。

来源：[Hugging Face，12 月 8 日](https://huggingface.co/blog/ssh-post-quantum)。
