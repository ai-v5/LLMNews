---
title: "AlphaGenome 2：把细胞条件变成输入，每条输出都得配着证据标签读"
date: 2026-11-12T05:39:00+08:00
summary: "AlphaGenome 2 支持显式传入细胞条件或原始单细胞表达数据，填补了大量未测实验轨道。接入时别只盯住基准涨幅，要把每条轨道的 imputation_mode 标签一起落库。"
last_modified_at: "2026-12-22"
section: explainer
label: "基因组 AI"
tags: [AlphaGenome, 单细胞, 科学AI, 模型评估]
demo: false
sources:
  - title: "Google DeepMind：AlphaGenome 2 官方公告"
    url: "https://deepmind.google/blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/"
  - title: "AlphaGenome 2 原始论文"
    url: "https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/alphagenome-2.pdf"
  - title: "官方指南：Navigating imputed tracks"
    url: "https://www.alphagenomedocs.com/user_guides/imputation.html"
  - title: "官方指南：Migrating from AlphaGenome 1"
    url: "https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/docs/source/user_guides/ag1_vs_ag2.md"
  - title: "官方教程：Choosing a condition"
    url: "https://www.alphagenomedocs.com/colabs/v2/choosing_a_condition.html"
  - title: "官方 FAQ"
    url: "https://www.alphagenomedocs.com/faqs.html"
  - title: "AlphaGenome 2 客户端源码与许可"
    url: "https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/README.md"
---

AlphaGenome 2 把“哪种细胞、什么状态”变成了模型的显式输入。Google DeepMind 于 2026 年 11 月 11 日 15:00 UTC（北京时间 23:00）发布了这次更新[官方公告](https://deepmind.google/blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/)。对工程和生信团队来说，更关键的改动在于结果管理：模型现在会输出大量目标条件从未实测过的轨道，每条结果都必须连着细胞条件和证据标签一起读。

同一段 DNA 在不同细胞里作用迥异。研究一个变异时，既要问改了哪个碱基，也要问观察窗口是哪种细胞、什么状态。下文基于官方公告、原始论文，以及 Python 客户端 2.0.0 的公开代码和文档，拆解新增的条件机制、基准涨幅、三类证据标签与 API 接入要点。

## 把细胞状态变成显式输入

原版 AlphaGenome 主要靠 DNA 序列一次输出固定的一组实验轨道。AlphaGenome 2 改成同时接收 DNA 和目标条件——组织、细胞类型或状态——并在网络早期就把条件注入计算。用户也可以直接传入自己的单细胞表达数据，由编码器现场生成条件表示，省掉针对新数据集微调的步骤。[官方公告](https://deepmind.google/blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/)

接口由此拆出两条入口：

- **参考条件**：用 `condition=` 选定模型支持的组织、细胞类型或细胞系。
- **表达条件化**：用 `cell_conditioning=` 传入人类 scRNA-seq 原始计数，再用 `cell_condition_name=` 给这组细胞命名。

走第二条路依然要备好实测的单细胞表达数据，可以复用已有实验；所谓“无需微调”，省掉的是重训模型的开销。[条件选择教程](https://www.alphagenomedocs.com/colabs/v2/choosing_a_condition.html)

我会把这次升级看成分析基本单位的变化：往后落库或出报告，每条结果都要把变异、目标基因和细胞条件绑在一起。一旦省掉条件，有明确生物学背景的预测就会退化成没法复核的泛泛判断。

## 基准涨幅要连着指标和划分方式读

论文在 TenK10K 单细胞 eQTL 基准上报告了两组接近翻倍的提升，基线是经单细胞数据微调的 AG1[论文，第 4、35–36 页](https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/alphagenome-2.pdf)：

- **因果候选识别**：在 90% 精确率下，召回率从 16% 升至 30%。在相同的精确率门槛下，能筛出的候选关联几乎多了一倍。
- **效应方向预测**：在 90% 方向准确率下，保留比例从 23% 升至 43%，可用结果的覆盖面同样接近翻倍。

前一项任务用的是 6,346 个高后验纳入概率（PIP）的变异—基因关联，外加等量匹配对照。这批正例来自统计精细定位，两个数字衡量的都是高阈值下的召回或保留比例，跟临床确证的致病变异或“整体准确率翻倍”是两码事。

数据划分也要分开看[论文，第 19–20、31–32 页](https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/alphagenome-2.pdf)。论文对基因组区间、实验轨道、新数据集和变异任务各自设了不同的切分；时间外推测试跑的是专门的留出模型，全基因组模型用的是另一套设置。看分数时先认准“未见过”的到底是哪个维度，别把几组实验拼成一个同时跨新基因组、新细胞和新人群的结论。

## 结果表里必须留着三个证据标签

AlphaGenome 2 会给目标条件输出从未在那里实测过的实验轨道。官方文档为每条轨道打上 `imputation_mode` 标签，标明训练观测和推断依据[官方填补轨道指南](https://www.alphagenomedocs.com/user_guides/imputation.html)。下文把这三个值简称为“证据等级”，它描述的是轨道级的训练来源与基准验证状态：

| 标签 | 官方含义 | 工程与科研用法 |
| --- | --- | --- |
| `observed` | 该条件的这个实验通道在训练中有实测数据 | 证明训练覆盖了该通道；当前变异效应仍是模型预测 |
| `imputed_supported` | 该条件未测此通道，但推断方向有信息支持并做过基准评估 | 适合筛查和提出假设，确认结论仍需实测 |
| `imputed_exploratory` | 缺乏足够约束，相关外推未做基准验证 | 仅作探索线索，需防范系统性误导 |

看 `observed` 时尤其要分清对象：它记录的是训练数据覆盖情况，不包含对眼前这个变异的实验复测。

接口汇总列还藏着一个容易踩的坑。`supported_conditions()` 按输出大类展示各通道中的最佳标签[官方说明](https://www.alphagenomedocs.com/user_guides/imputation.html#where-the-labels-appear)。假如某种细胞只测过 CTCF，TF 结合这一整类就可能标成 `observed`，而其他未测的转录因子其实仍是探索性推断。做最终筛选时，我会直接查每条结果自带的 `imputation_mode`，跳过条件列表里的汇总列。

输出范围拉得越宽，数据出处越要硬性留痕。导出表格、图注和候选清单时如果只留漂亮曲线和高效应分，三类证据就会混成一锅。把 `imputation_mode` 做成下游表的必填字段，是接这套模型的基本门槛。

## 跨模态推断有方向，缺失数据也会造假阳性

官方把跨模态填补的可靠性分得很细，不同组合之间有明显方向性[跨模态规则](https://www.alphagenomedocs.com/user_guides/imputation.html#cross-modality-rules)：

- **互相支持**：染色质可及性与基因表达。
- **依赖可及性**：组蛋白修饰和 CpG 甲基化的支持性推断需要可及性信息，只给基因表达撑不起来。
- **归为探索性**：未测的 TF 结合、剪接、CAGE 和三维接触图。
- **自定义表达输入**：因为不对应训练参考条件，所有输出轨道都不会拿到 `observed`。

文档还点出了两个比笼统误差更棘手的失效模式：

- **剪接图看着像真的，其实缺剪接监督。** 常见的 3′/5′ 单细胞计数跨不到内部剪接连接，给不了细胞特异外显子使用的直接监督信号。模型单靠 DNA 基序就能画出像样的剪接边界，但异构体比例没有验证依据。只有单细胞输入时，官方建议优先看总转录效应，别把推断出的外显子覆盖当成已验证的异构体使用。[剪接风险说明](https://www.alphagenomedocs.com/user_guides/imputation.html#splicing-effects-from-single-cell-assays-only)
- **TF 结合给了高分，转录因子可能压根不表达。** TF ChIP 实验通常专门挑该因子表达的细胞来做，未测组合在训练损失里是被遮罩的，模型从未见过它们作为零信号负例。只要开放染色质上有匹配基序，哪怕目标细胞不表达这个 TF，也能打出高分。官方因此要求额外核对对应的表达证据。[TF 假阳性说明](https://www.alphagenomedocs.com/user_guides/imputation.html#false-positives-in-tf-chip-seq-for-unexpressed-transcription-factors)

这两个坑背后是同一个工程问题：训练里缺测的组合，不会被自动当成无效应的负例。模型输出范围越宽，管线里就越要把观测空缺显式标出来。

## 接入 API 的四个步骤

对照官方迁移指南和客户端源码，接入 AlphaGenome 2 可以按下面四步搭建工作流。

### 1. 先查条件目录，再发请求

从 `alphagenome.models.v2` 导入客户端后，先拉取 `supported_conditions()` 和 `observed_metadata()`。参考条件支持把组织和细胞类型的 ontology CURIE 拼起来，比如血液 CD14 阳性单核细胞写成 `UBERON:0000178_CL:0001054`，把“什么细胞、来自哪个组织”一次写清。[条件选择教程](https://www.alphagenomedocs.com/colabs/v2/choosing_a_condition.html)

`predict_interval`、`predict_variant` 和 `score_variant` 每次调用只对应一个条件。跨组织对比得在外部循环调用，或者给批量接口逐项传入对齐的条件。编码层只校验字符串结构，真正发请求前仍要和模型支持的条件目录对一遍。[迁移指南](https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/docs/source/user_guides/ag1_vs_ag2.md)

### 2. 自定义表达数据先过输入契约

表达条件化要求传入 `AnnData`，内容必须是原始 UMI 计数加 Ensembl 基因 ID，做过对数变换的矩阵得先拦在外面。客户端会负责剥离基因 ID 版本后缀、查重并序列化计数，上游管道在交接前要把格式校干净。[输入转换源码](https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/src/alphagenome/models/v2/gene_counts_condition.py)

源码里的硬校验有三条：每次请求最多 **256 个细胞**、只收人类数据、参考条件与表达条件二选一（同时传会直接报错）[客户端验证代码](https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/src/alphagenome/models/v2/dna_client.py)。256 只是接口请求大小上限，生物学上要多少细胞代表一个状态得看具体样本。官方 FAQ 也提醒，输入一旦明显偏离训练分布，模型可能捕捉不到对应的变化。[FAQ](https://www.alphagenomedocs.com/faqs.html#condition-vs-cell-conditioning)

### 3. 落库时保留证据标签和评分上下文

想把证据分层做干净，可以用 `filter_to_observed()` 直接筛出训练里有实测的轨道，或在整理后的变异分数表里按 `imputation_mode` 保留支持性推断、剔除探索性结果。[填补轨道指南](https://www.alphagenomedocs.com/user_guides/imputation.html)

评分字段也有变化：AG2 目前只返回 `raw_score`，去掉了 AG1 的 `quantile_score`。不同模态、不同 scorer 的数值量纲各不相同，混在一起排序或用同一条阈值横扫全表都会失真。我会把模型版本、条件、输出通道和 scorer 四个字段与 `raw_score` 绑在同一行落库，下游按通道和 scorer 分开看，也避免把原始分数当成致病概率。[官方迁移说明](https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/docs/source/user_guides/ag1_vs_ag2.md#variant-scores)

### 4. 把请求放大和外推范围算进预算

单次请求只带一个条件，候选条件一多，API 调用量就会成倍放大。官方 README 写明实时推理适合小规模分析，吞吐速率随需求波动；查预计算图谱的速率则高得多。做容量规划时，别拿示例代码能跑通当成无限量全基因组服务承诺。[官方 README](https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/README.md)

接口校验的是 DNA 字符串格式，真正的基准验证范围要窄一截。FAQ 明确把非人物种、合成序列、大型结构变异以及大量 N 填充的序列划在未做基准验证的范围之外。[输入范围 FAQ](https://www.alphagenomedocs.com/faqs.html#arbitrary-sequences)

## 开放范围、许可与待验证边界

发布时，AG2 开放的是非商业研究 API，商业研究处于私有预览。仓库层面的许可分开计算：客户端代码用 Apache-2.0，文档和示例用 CC BY 4.0，模型权重并未随客户端一起开源。[官方公告](https://deepmind.google/blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/)、[代码与用途声明](https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/README.md#terms)

合规评审时别只翻软件许可证，输出数据的条款管得更细。官方 FAQ 规定直接 API 输出和 Atlas 分数仅限非商业研究，禁止拿去训练其他机器学习模型或做临床决策；README 提到的例外只针对特定可下载工件。接入前把[官方 FAQ](https://www.alphagenomedocs.com/faqs.html#terms-and-commercial)和[服务条款](https://alphagenome.google/terms)一并过一遍。

本地部署暂时也不用排期。论文的 Code availability 写明 **AG2 模型源码和权重会在最终发表时提供**，现阶段只能走托管 API，旧版 AlphaGenome 的权重入口覆盖不到新模型。[论文，第 53 页](https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/alphagenome-2.pdf)

回到科学本身，这套条件表示来自观察性资料。作者承认，目前还不清楚它能否预测基因敲除、过表达或动态状态转变后的响应，本研究也没有补做新的湿实验。[论文，第 14、52 页](https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/alphagenome-2.pdf)

把这些边界摆齐，AlphaGenome 2 的定位就很清晰：它负责把候选变异、目标基因和相关细胞条件串起来，给后续实验排优先级，给出的机制线索仍要靠独立证据验证。官方将其限定在科研用途，临床诊断、用药和疗效决策不在验证、批准与支持范围内。[论文，第 53 页](https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/alphagenome-2.pdf)、[官方用途声明](https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/README.md#terms)

本文基于官方文档整理并补充工程分析。文档与示例由 Google DeepMind 提供，版权归 Google LLC，采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 许可；客户端源码为 [Apache-2.0](https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/LICENSE)。代码分析固定在提交 `f7b58d65f1dca93f9050086908b505a3304945fb`，文中未转载论文图表。
