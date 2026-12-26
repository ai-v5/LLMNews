---
title: "美国公开 H200 对华许可明细：87.99 万颗获批，离到货上线还差几步"
date: 2026-11-20T17:00:00+08:00
summary: "美国众议院披露了 BIS 截至 2026 年 5 月 11 日的出口许可快照：344.42 万颗申请中有 87.99 万颗获批，涵盖 NVIDIA H200 和 AMD MI325X，21 条获批记录在当时均列为未发货。"
last_modified_at: "2026-12-22"
section: explainer
label: "算力与出口管制"
tags: [H200, AMD, AI算力, 出口管制]
demo: false
sources:
  - title: "美国众议院外交事务委员会：11 月 19 日披露公告"
    url: "https://foreignaffairs.house.gov/news/press-releases/chairman-brian-mast-exercises-legislative-authority-to-publicly-release-ai-chip-license-information-for-china"
  - title: "众议院外交事务委员会：两页官方摘要"
    url: "https://democrats-foreignaffairs.house.gov/wp-content/uploads/2026/11/11.19.26-ECRA-Information-Disclosure-HFAC-Summary.pdf"
  - title: "BIS 许可决定：四页逐项明细"
    url: "https://democrats-foreignaffairs.house.gov/wp-content/uploads/2026/11/11.19.26-ECRA-Information-Disclosure-of-BIS-License-Decisions.pdf"
  - title: "1 月 15 日《联邦公报》：先进计算芯片许可审查政策"
    url: "https://www.govinfo.gov/app/details/FR-2026-01-15/2026-00789"
  - title: "11 月 19 日《联邦公报》：另行发布的临时最终规则"
    url: "https://www.govinfo.gov/content/pkg/FR-2026-11-19/pdf/2026-23529.pdf"
---

美国当地时间 11 月 19 日，众议院外交事务委员会公开了美国商务部工业与安全局（BIS）处理 H200 和 MI325X 对华相关出口许可的逐项记录。当天的新进展是委员会公开了明细；审批决定由 BIS 作出，快照停在 2026 年 5 月 11 日，21 条获批记录覆盖近 88 万颗芯片，当时全部处于未发货状态。[委员会公告](https://foreignaffairs.house.gov/news/press-releases/chairman-brian-mast-exercises-legislative-authority-to-publicly-release-ai-chip-license-information-for-china) · [11 月 19 日委员会会议说明](https://democrats-foreignaffairs.house.gov/2026/11/meeks-delivers-remarks-during-hfac-disclosure-of-bis-licenses-of-nvidia-amd-chips-to-china/)

## 四笔账：获批未出货、退回、待审、拒绝

[两页委员会摘要](https://democrats-foreignaffairs.house.gov/wp-content/uploads/2026/11/11.19.26-ECRA-Information-Disclosure-HFAC-Summary.pdf)给出了总量，[四页 BIS 决定表](https://democrats-foreignaffairs.house.gov/wp-content/uploads/2026/11/11.19.26-ECRA-Information-Disclosure-of-BIS-License-Decisions.pdf)列出了每条记录的出口方、数据中心运营方或最终收货方、芯片数量、状态和最终地点。表里的日期是提交日，状态截点是 2026 年 5 月 11 日。把附件里可见的 54 条记录加总，刚好对上摘要总量：

| 5 月 11 日表列状态 | 记录数 | 颗数 | 实际含义 |
| --- | ---: | ---: | --- |
| 获批、尚未发货 | 21 | 879,868 | BIS 已放行交易，表内未记发货 |
| 退回未作决定（RWA） | 9 | 1,888,950 | 未签发许可，与实质性拒绝分开算 |
| 已提交 | 23 | 600,342 | 仍在队列里，表内无批准或拒绝结论 |
| 拒绝 | 1 | 75,000 | 明确被拒，与 RWA 单列 |
| 合计 | 54 | 3,444,160 | 公开明细覆盖的申请总量 |

按[BIS 对 RWA 的官方说明](https://www.bis.gov/media/documents/snapr-faqs.pdf)，申请方主动取消、逾期未补交信息等情形都会触发退回；公开表只给了状态，逐条退回原因不在表内。879,868 除以 3,444,160 约为 25.55%，这是快照里按芯片颗数加权的已批份额。其余 74.45% 拆成退回、待审和拒绝三块，明确被拒的只有 1 条、75,000 颗。表内数字统计的是向 BIS 递交的申请量，和去重后的实际采购订单是两套口径。

## 哪些公司在表里：看清出口方和最终地点

下表摘出 21 条已批记录里的部分企业。型号范围依摘要界定，条目按出口方归类；板型、服务器整机配置和交付规模没有逐条公开。

| 企业或集团 | NVIDIA 项 | AMD 项 | 合计获批颗数 |
| --- | ---: | ---: | ---: |
| 腾讯及列明子公司 | 75,000 | 75,000 | 150,000 |
| 字节跳动及列明子公司 | 75,000 | 75,000 | 150,000 |
| 滴滴 | 24,780 | 75,000 | 99,780 |
| 阿里巴巴 | 75,000 | 0 | 75,000 |
| 快手 | 0 | 75,000 | 75,000 |
| 百度 | 43,000 | 0 | 43,000 |
| 京东 | 41,300 | 0 | 41,300 |
| 比亚迪 | 4,000 | 0 | 4,000 |
| **全部 21 条** | **579,868（17 条）** | **300,000（4 条）** | **879,868** |

解读这份名单时，有三个细节最容易被转述弄混：

1. **腾讯的 44.5 万颗是单列申请量。** 委员会提到，NVIDIA 另为腾讯递交过一笔 445,000 颗 H200 申请，没有完整纳入 5 月 11 日摘要。表里已批给腾讯的 150,000 颗拆开看，NVIDIA 和 AMD 各占 75,000 颗；这 445,000 颗是独立提到的申请数，与表内条目是否重叠公开材料没交代，汇总时单独列账，和已批的 150,000 颗分开算。
2. **“中国企业”按主体归属划，落地地点另看。** 摘要按所在地、总部或最终母公司界定“中国企业”。阿里及子公司名下的 948,950 颗申请中，有两条最终地点写着马来西亚，状态都是 RWA。表末另记了两张联想获批许可，涵盖包括 H200 在内的芯片，授权用途为境外服务器制造与研发，授权范围限中国境外。
3. **名单、申报角色和违规认定各归各的。** 委员会把这份 5 月的记录对照 2026 年 6 月的 1260H 名单，意在提出监管问题。名单发布晚于快照，也和 BIS 实体清单、单笔交易是否违规相互独立。申请表里写为“可能安装服务器”的公司只是申报的潜在部署方，和最终收货方是两栏信息，是否发生转流需要另行举证。

## 规则怎么审：逐案审查只是进门门槛

[2026 年 1 月 15 日生效的 BIS 最终规则](https://www.govinfo.gov/content/pkg/FR-2026-01-15/pdf/2026-00789.pdf)把合规的对中国及澳门最终用户出口申请，从原则上拒绝改为逐案审查。硬件上要同时卡住两条线：TPP 低于 21,000，总 DRAM 带宽低于 6,500 GB/s。TPP 是法规口径的技术指标；真要评估模型吞吐，还得单看实测 FLOPS、MFU 和 tokens/s。

- **供应与产能：** 申请方须证明不会延误美国用户订单，也不会挤占原本服务美国终端用户的同级或更先进晶圆代工能力。同时要满足 50% 上限：相关对中国及澳门出口的累计 TPP，须控制在规定窗口内同款产品对美国终端用户已出货累计 TPP 的一半以内。这是出口配比上限，按同款产品的美国出货量锚定规模。
- **最终用户、用途与远程访问：** 申请方要过筛查、落实物理安全并提交声明；面向 IaaS 的部分远程用户和用途另有附加条件。芯片过了两项硬件门槛，才算拿到进场审查的资格。
- **发货前验证：** 许可批下来后，从美国出口的相关批次还得经合格的美国第三方实验室验证技术规格，验完才进入出货、进口和验收环节。

同一美国日期还生效了另一份独立文件——[11 月 19 日 BIS 临时最终规则](https://www.govinfo.gov/content/pkg/FR-2026-11-19/pdf/2026-23529.pdf)。修订后的 §742.6 保留了上述中国和澳门合资格出口的逐案审查门槛；新增的 §744.24 则切入数据中心最终用途，在规定情形下，限制单一或互联数据中心向总部或最终母公司位于特定地区的企业提供合计超过 1,200 万 TPP 的访问。这个 1,200 万算的是聚合 TPP，和 1 月份的单芯片门槛、芯片颗数是三个量纲。5 月存档只记录旧时点的审批状态；11 月新规落到哪笔交易上，得逐笔对照新规条款。

## 对算力供给的实际意义

从政策放行到真正跑起任务，中间隔着四个独立里程碑：美国许可、厂商发货、目的地到货、集群可用。

5 月表里的“未发货”只记录 5 月 11 日当天的状态。到 11 月，NVIDIA 在财报电话会上透露，上一季度对华卖了 24 亿美元获许可的 Hopper 数据中心产品，当时已停发此类产品，下一季指引也排除了中国数据中心计算收入。[NVIDIA 财报](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Announces-Financial-Results-for-Third-Quarter-Fiscal-2027/) · [路透社对财报电话会的报道](https://www.reuters.com/world/china/nvidia-stops-shipping-us-approved-ai-chips-china-2026-11-18/) 24 亿美元是营收口径，折算成 H200 颗数需要另补单价和产品组合信息。停发反映的是 NVIDIA 当时的发货安排，历史许可状态和 AMD 的交付情况需要各自核查。

做训练或推理容量规划时，我会把“已获批、未确认交付”的卡放进情景分析，基线盘子只收已经拿到分批交付和验收凭据的机器，再逐项确认 SKU、节点间互联、供电散热、软件栈和可用机时。以 [NVIDIA 的 HGX H200 规格](https://docs.nvidia.com/enterprise-reference-architectures/hgx-ai-factory-h100-h200-b200/latest/components.html)为例，单卡 141 GB HBM3e、4.8 TB/s 显存带宽，适合先用来估算长上下文和低批量解码的容量与带宽边界；实际 tokens/s 和大规模同步训练池能力，还得结合并行方式、网络拓扑和端到端效率来算。

这份公开文件量化的是美国截至 5 月曾放行的潜在供应规模。至于中国市场实际多出了多少可调度算力，账要等到货、验收和集群上线之后再算。
