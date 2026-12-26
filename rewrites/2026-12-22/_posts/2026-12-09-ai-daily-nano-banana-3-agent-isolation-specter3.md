---
title: "AI 日报｜Nano Banana 3 进入搜索，AWS 拆开智能体权限"
date: 2026-12-09T05:31:00+08:00
summary: "六条进展：搜索改图、智能体三层隔离、Perplexity 端云分工、SPECTER3 检索基线、昇腾 GRPO 短跑与 Hugging Face SSH 主机密钥轮换。"
last_modified_at: "2026-12-22"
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
---

覆盖北京时间 2026 年 12 月 8 日 05:31 至 12 月 9 日 05:31，文内日期按发布方标注。

## 今日要点

- 模型入口：Google 把 Nano Banana 3 直接放进搜索框、AI Mode 和 Lens，生成和改图发生在搜索链路里，不必再打开独立工具。
- 系统边界：AWS 把智能体的执行隔离、工具授权和凭证托管拆成三层；NVIDIA 也摊开了 Perplexity 的端云分工，明确哪些留在本地、哪些走云端。
- 训练配方：verl 社区放出 64 颗昇腾芯片跑 DeepSeek-V4.1-Flash 的 GRPO 脚本。100 步短跑已经通了，但检查点关着、Adam 状态还无法恢复，离长跑投产还差断点续训这一关。

## 1. Google 在 Search 推送 Nano Banana 3

改图离搜索和拍照入口又近了一步。Google 在 12 月 8 日宣布，开始向 AI Mode 支持的地区和语言推送 Nano Banana 3，要求用户登录且年满 18 岁。搜索框和 AI Mode 现在可以直接上传图片继续编辑，Google Lens 也加上了创建入口。

按 Google 的说法，这一版重点提升了指令遵循、角色一致性和现实物体处理能力，同时支持输出透明背景。做产品评估时，我会优先测局部编辑的稳定性：改完指定区域，原图里不该动的人脸、文字和布局有没有跟着变形。官方发布页放的是对照示例，真实场景的成功率得拿自家样本跑一遍。

来源：[Google，12 月 8 日](https://blog.google/products-and-platforms/products/search/nano-banana-3-search/)。

## 2. AWS 拆开智能体的隔离、权限与凭证

虚拟机只负责把会话隔开，拦不住越权的业务操作。AWS 在 12 月 8 日拆解了 Strands Box 在 Bedrock AgentCore Runtime 上的部署架构，把权限边界切成了三层：底层用 Firecracker microVM 隔离每个会话；沙盒内部由 Box 和 Dogwood 管控可访问的文件路径、可执行命令和可调用工具；沙盒外部由 AgentCore Gateway 给放行的工具请求挂载凭证。需要更紧的出口管控时，还可以叠加可选的私有 VPC。

这种拆法抓住了要点：即使模型选错工具，外部层也能把请求拒掉。做设计验收时，建议把会话隔离、单个连接器的授权范围、凭证是否始终留在沙盒外这三件事拆开测。文章聚焦安全架构，未公开同负载下的端到端延迟数据。

来源：[AWS，12 月 8 日](https://aws.amazon.com/blogs/machine-learning/deploy-ai-agents-with-layered-policy-governed-isolation-using-strands-box-on-amazon-bedrock-agentcore-runtime/)。

## 3. NVIDIA 公开 Perplexity Computer 的端云分工

所谓“本地智能体”，实际落地通常是端云混跑。NVIDIA 在 12 月 8 日介绍，Perplexity 的核心搜索、在线索引和 API 仍跑在云端 NVIDIA GPU 上，推理栈用了 Dynamo、FlashInfer 和定制 CuTeDSL 算子。端侧这边，DGX Spark 上的 Portable Computer 支持用 Nemotron 3.5 Bolt 做本地任务编排，并支持本地 ASR；需要更广的研究时，可以启用云端模型。

对要引入类似架构的团队，关键是把数据路径画清楚：本地编排归本地，查外部资料和调云模型走的是另一条链路。部署验收建议逐项追踪代码、文档内容和工具调用的最终去向。这篇案例稿没有提供同负载下的本地时延、吞吐或总成本数据。

来源：[NVIDIA，12 月 8 日](https://blogs.nvidia.com/blog/perplexity-computer-accelerated-computing-productivity/)。

## 4. Ai2 发布 SPECTER3，补强论文与专利检索基线

科研助手的瓶颈往往不在生成，而在先把证据找准。Ai2 在 12 月 8 日发布了四个科学检索嵌入模型（参数量覆盖 2.7 亿到 40 亿），并同步推出 SPECTER-Bench。按作者公布的评测，SPECTER3-base 在 54 组候选排序测试上的平均 nDCG@10 为 0.828，高于 SPECTER2 的 0.721；在另外 48 组全候选池检索测试上，Recall@100 从 SPECTER2 的 67.1% 升至 82.4%。

看这组数字要分清两个任务：nDCG@10 看的是短清单里的排序准不准，Recall@100 看的是全池召回有没有漏材料，两者对应不同环节，别混为一谈。同理，引文邻近只是其中一种信号，定位答疑段落和比对专利先前技术对嵌入模型的要求并不一样。这批成绩取自作者基准，落到自家语料前建议重新跑一遍评测。

来源：[Ai2，12 月 8 日](https://huggingface.co/blog/allenai/specter3)。

## 5. verl 社区展示 DeepSeek-V4.1-Flash 的 64 卡 GRPO 短跑

比起一张只写“支持某模型”的清单，这份 PR 给出的节点数、序列长度和显存取舍要实在得多。12 月 8 日提交的公开 PR 显示，DeepSeek-V4.1-Flash 在昇腾 910 上跑完了 100 步 GRPO，使用 DAPO-Math-17K、训练批量 64、回复长度上限 6,144 token。从固定版本脚本看，拓扑是 4 台 × 16 颗芯片，实际只用 64 颗物理芯片：训练与采样共置，两侧各有 64 个逻辑 rank，复用同一批卡（而非 128 颗）。配方采用 BF16，训练侧文本路径启用打包 TND 和 KV AllGather CP4。

把它当长跑模板之前，有几件事还没闭环：训练检查点关着，主机上的 Adam 状态尚无法恢复，PR 还没合并，也没公开绝对步时。真要排长任务，我会先验收杀进程后的断点续训，再谈生产就绪。

来源：[verl PR #9104，12 月 8 日](https://github.com/verl-project/verl/pull/9104) · [固定版本训练脚本](https://github.com/menjiantong/verl/blob/3ac4ced8090379900b6d5af90794d4285185d279/examples/ascend_extras/grpo_trainer/run_deepseek_v4_1_flash_fsdp_turbo.sh)。

## 6. Hugging Face 公布 SSH 主机密钥轮换

在 CI 中固定了服务端密钥、或靠 SSH 拉权重的团队，切换时会碰到远端身份不匹配。Hugging Face 在 12 月 8 日公告，计划于 **12 月 9 日 17:00 北京时间（09:00 UTC）**轮换 hf.co、ssh.hf.space、ssh.hf.jobs 的 SSH 主机密钥，新密钥组加入了抗量子密钥。公告同时明确，仍在支持范围内的常规用户密钥不必仅因这次主机密钥轮换而更换。

走 SSH 的团队，建议提前对照官方公告核验并更新受信任的主机指纹，继续开启严格校验。不用 SSH 的流水线不受这次切换影响。

来源：[Hugging Face，12 月 8 日](https://huggingface.co/blog/ssh-post-quantum)。
