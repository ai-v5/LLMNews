---
title: "AlphaGenome 2 Predicts More Cell States. How Strong Is the Evidence for Each Output?"
date: 2026-11-12T05:39:00+08:00
summary: "AlphaGenome 2 takes cell conditions as explicit inputs and predicts more assays that have never been measured in those conditions. Interpreting the results requires checking both the reported benchmark gains and the training observations and validation behind each output."
section: explainer
label: "Genomics AI"
tags: ["AlphaGenome", "Single-cell analysis", "AI for science", "Model evaluation"]
demo: false
sources:
  - title: "Google DeepMind's official AlphaGenome 2 announcement"
    url: "https://deepmind.google/blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/"
  - title: "Original AlphaGenome 2 paper"
    url: "https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/alphagenome-2.pdf"
  - title: "Official guide to navigating imputed tracks"
    url: "https://www.alphagenomedocs.com/user_guides/imputation.html"
  - title: "Official migration guide from AlphaGenome 1"
    url: "https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/docs/source/user_guides/ag1_vs_ag2.md"
  - title: "Official tutorial on choosing a condition"
    url: "https://www.alphagenomedocs.com/colabs/v2/choosing_a_condition.html"
  - title: "Official FAQ"
    url: "https://www.alphagenomedocs.com/faqs.html"
  - title: "AlphaGenome 2 client source and license"
    url: "https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/README.md"
permalink: /en/2026/11/12/alphagenome2-condition-evidence/v1/
translated_on: "2026-12-03"
source_sha256: 61bdf6e7b291a7bfea67d8183b646c67ebd3039a99c594f6feeb70d30be7581c
layout: post
lang: en
version_of: /en/2026/11/12/alphagenome2-condition-evidence/
alternate: /2026/11/12/alphagenome2-condition-evidence/v1/
---

The same DNA sequence can have different effects in different cells. Studying a variant requires asking both which letter changed and in which cell type or state the effect was observed. AlphaGenome 2 makes the latter an explicit model input.

Google DeepMind released the update at **15:00 UTC on November 11, 2026, or 23:00 Beijing time**. We checked the material through **05:39 Beijing time on November 12, 2026**. This article draws on the official announcement, original paper, and public code and documentation for Python client 2.0.0 to explain how to interpret and use the new capabilities. **We did not call the hosted model or independently reproduce the paper's benchmarks.** [Official announcement](https://deepmind.google/blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/)

## Making cell state a selectable input

The original AlphaGenome mainly used DNA to predict a fixed set of experimental tracks at once. AlphaGenome 2 accepts DNA and a target condition, which may be a tissue, cell type or state, and incorporates the condition early in the network. Users can also supply their own single-cell expression data. An encoder produces the condition representation without fine-tuning on the new dataset. [Official announcement](https://deepmind.google/blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/)

The interface offers two paths:

- **Reference condition.** Use `condition=` to select a supported tissue, cell type or cell line.
- **Expression conditioning.** Supply raw human scRNA-seq counts with `cell_conditioning=` and name the cell group with `cell_condition_name=`.

The latter still requires measured single-cell expression data, which may come from an existing experiment. Skipping fine-tuning removes the need to train the model on a new dataset. Describing an arbitrary cell state still requires input data. [Condition selection tutorial](https://www.alphagenomedocs.com/colabs/v2/choosing_a_condition.html)

**In our view, this changes the unit of analysis. Each result should identify the variant, target gene and cell condition together.** Omitting the condition strips a prediction of the biological context needed to check it.

## Reading “nearly doubled” with the metric and data split

On the TenK10K single-cell eQTL benchmark, the authors report that recall for identifying causal candidates rose from 16% to 30% at **90% precision**. For direction of effect, the fraction retained rose from 23% to 43% at **90% directional accuracy**. The baseline was AG1 fine-tuned on single-cell data. The first task used 6,346 variant–gene associations with high posterior inclusion probability (PIP) and an equal number of matched controls. These are distinct from clinically confirmed pathogenic variants, and the result cannot be summarized as “accuracy doubled.” [Paper, pp. 4, 35–36](https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/alphagenome-2.pdf)

The paper uses different splits for genomic intervals, experimental tracks, new datasets and variant tasks. Temporal extrapolation uses a dedicated holdout model. The whole-genome model does not use that same holdout setup. Establish which dimension was unseen before interpreting a result. Combining them into a single claim of validation on new genomes, cells and populations would overstate the evidence. [Paper, pp. 19–20, 31–32](https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/alphagenome-2.pdf)

## Three evidence labels to keep in the analysis table

AlphaGenome 2 can output an assay track that has never been measured under a particular condition. The documentation assigns each track an `imputation_mode` describing its training observations and basis for inference. We use “evidence level” as shorthand for the role of those categories. It does not specify per-variant accuracy probability, a confidence interval or a clinical evidence grade.

| Label | Official meaning | Interpretation |
| --- | --- | --- |
| `observed` | This assay channel had measured training data for this condition. | The present output remains a prediction. The variant effect has not thereby been measured again. |
| `imputed_supported` | The channel was unmeasured in this condition, but information supports the direction of inference and it has been benchmarked. | Useful for generating hypotheses. Direct measurement is still needed. |
| `imputed_exploratory` | Constraints are insufficient and the relevant extrapolation has not been benchmarked. | Treat it as an exploratory lead. It can mislead systematically. |

These definitions come from the [official guide to imputed tracks](https://www.alphagenomedocs.com/user_guides/imputation.html). In particular, `observed` describes **training-data coverage**, separate from experimental validation of the current prediction.

One subtlety can disappear in an interface. For each output type, `supported_conditions()` shows the best label among its channels. If CTCF alone was measured for a cell type, TF binding as a category may show `observed`, while other unmeasured transcription factors in that category remain exploratory. Filter final results using each track's own `imputation_mode` rather than the summary column in the condition list. [Official explanation](https://www.alphagenomedocs.com/user_guides/imputation.html#where-the-labels-appear)

**The broader the range of outputs, the more important provenance becomes.** A report retaining only striking curves and large effect scores makes these three categories look equivalent. Preserve the labels in exported tables, captions and candidate lists.

## Cross-modal prediction has a direction, and missing data differ from zero

The documentation gives different levels of support to different cross-modal imputations. Accessibility and gene expression can support inferences about one another. Supported inference of histone modifications and CpG methylation requires accessibility. Expression alone is insufficient. Unmeasured TF binding, splicing, CAGE and 3D contact maps are exploratory. User-supplied expression does not correspond to a training reference condition, so none of its tracks is labeled `observed`. [Cross-modal rules](https://www.alphagenomedocs.com/user_guides/imputation.html#cross-modality-rules)

The documentation describes two specific failure modes.

**First, a plausible splice track can lack sufficient splicing evidence.** Common 3′/5′ single-cell counts do not span internal splice junctions and cannot directly supervise cell-specific exon usage. DNA motifs can give the model plausible boundaries without validating isoform proportions. With only single-cell inputs, the official guidance prioritizes total transcriptional effects and cautions against interpreting imputed exon coverage as validated isoform usage. [Splicing caveats](https://www.alphagenomedocs.com/user_guides/imputation.html#splicing-effects-from-single-cell-assays-only)

**Second, a high TF-binding prediction can lack evidence that the factor is expressed in that cell.** TF ChIP experiments usually select cells expressing the factor. Unmeasured combinations are masked in the training loss instead of being supplied as zero-signal negatives. A matching motif in open chromatin can score highly even if the factor is absent from the target cell. The guide recommends checking expression evidence separately. [TF false positives](https://www.alphagenomedocs.com/user_guides/imputation.html#false-positives-in-tf-chip-seq-for-unexpressed-transcription-factors)

The shared engineering issue is that an unmeasured combination cannot automatically stand in for one with no effect. Expanding the model's outputs also expands the gaps that must be documented.

## What changes in an API workflow

The official migration guide and client source suggest four steps. This is a reading of the interface. We did not run the experiment.

### 1. Choose the biological condition before requesting predictions

Import the client from `alphagenome.models.v2` and inspect `supported_conditions()` and `observed_metadata()`. A reference condition can combine ontology CURIEs for tissue and cell type. For example, blood CD14-positive monocytes use `UBERON:0000178_CL:0001054`, specifying both the cell and its tissue of origin. [Condition selection tutorial](https://www.alphagenomedocs.com/colabs/v2/choosing_a_condition.html)

Each call to `predict_interval`, `predict_variant` or `score_variant` corresponds to one condition. Comparing tissues requires a loop or matching conditions item by item in a batch method. Condition-string encoding checks structure only. Check even a well-formed string against the supported condition catalog. [Migration guide](https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/docs/source/user_guides/ag1_vs_ag2.md)

### 2. Check the input requirements for your own cells

Expression conditioning takes `AnnData` with raw UMI counts and Ensembl gene IDs. A log-transformed expression matrix cannot be substituted for raw counts. The client strips version suffixes from gene IDs, checks for duplicates and serializes counts. Verify upstream processing before this conversion. [Input conversion source](https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/src/alphagenome/models/v2/gene_counts_condition.py)

The current client accepts up to **256 cells** per expression-conditioning request and supports only human input. Supplying both a reference condition and expression conditioning raises an error. The 256-cell limit is a request-size cap, not a biological guarantee of sufficiency. The official FAQ warns that the model may miss changes in inputs far outside the training distribution. [Client validation code](https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/src/alphagenome/models/v2/dna_client.py), [FAQ](https://www.alphagenomedocs.com/faqs.html#condition-vs-cell-conditioning)

### 3. Preserve the label and score semantics when reading results

Use `filter_to_observed()` to select tracks with direct training observations, or use `imputation_mode` in the tidy variant-score table to retain supported imputations and exclude exploratory results. Such filtering reduces the risk of mixing evidence classes. The remaining predictions still require clinical evidence before they could support a clinical conclusion. [Imputed-track guide](https://www.alphagenomedocs.com/user_guides/imputation.html)

AG2 currently returns `raw_score`, without AG1's `quantile_score`. Different modalities and scorers also assign different meanings to their numbers. Ranking all of them together on one scale is unwarranted. We suggest saving the version, condition, output channel and scorer together. Avoid one threshold for all outputs or treating a raw score as a probability of pathogenicity. [Official migration notes](https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/docs/source/user_guides/ag1_vs_ag2.md#variant-scores)

### 4. Include request volume and extrapolation limits in the study plan

One condition per prediction means that more candidate conditions generate more requests. The documentation recommends live prediction for smaller analyses. Service rates vary with demand, while queries against precomputed atlases can run faster. A working example does not imply an unlimited whole-genome service commitment. [Official README](https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/README.md)

API acceptance of a valid DNA sequence does not establish validation for that class of input. The FAQ lists other species, synthetic sequences, large structural variants and sequences with substantial N padding as unbenchmarked. [Input scope FAQ](https://www.alphagenomedocs.com/faqs.html#arbitrary-sequences)

## What is available and what remains to validate

At launch, AG2 offered an API for noncommercial research, with commercial research in private preview. The client repository uses Apache-2.0, while examples and documentation use CC BY 4.0. Opening the client code does not release model weights or grant unrestricted commercial use. [Official announcement](https://deepmind.google/blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/), [code and use statement](https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/README.md#terms)

The official FAQ describes direct API outputs and Atlas scores as intended for noncommercial research and prohibits their use to train other machine-learning models or make clinical decisions. The README notes exceptions for specific downloadable artifacts. These cannot be generalized to every output. Check the applicable [official FAQ](https://www.alphagenomedocs.com/faqs.html#terms-and-commercial) and [terms of service](https://alphagenome.google/terms) when choosing a service or dataset, alongside the client software license.

The paper's code-availability section says that **AG2 model source and weights will be provided upon final publication**. The current description is therefore API access with AG2 weights not yet publicly obtainable. A download for the original AlphaGenome does not cover the new model. [Paper, p. 53](https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/alphagenome-2.pdf)

The authors also acknowledge that condition representations derive from observational data. Their ability to predict responses to gene knockout, overexpression or dynamic state transitions remains unclear. This study included no new wet-lab experiments. [Paper, pp. 14, 52](https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/alphagenome-2.pdf)

AlphaGenome 2 can help researchers connect candidate variants, candidate genes and relevant cell conditions to plan subsequent experiments. Its mechanistic leads require independent evidence. The official materials restrict it to research and state that it has neither been validated nor approved for clinical or diagnostic use. The results support no individual diagnosis, prescription or treatment guarantee. [Paper, p. 53](https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/alphagenome-2.pdf), [official use statement](https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/README.md#terms)

The original Chinese article summarized the documentation and provided independent engineering analysis. Google DeepMind supplied the documentation and examples, copyright Google LLC, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The client code uses [Apache-2.0](https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/LICENSE). The code review was pinned to commit `f7b58d65f1dca93f9050086908b505a3304945fb`. We have not reproduced the paper's figures or tables and do not treat public access to the paper as an open reuse license.
