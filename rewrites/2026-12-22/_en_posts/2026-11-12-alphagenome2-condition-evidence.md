---
title: "AlphaGenome 2 Takes Cell State as Input. Read Every Output with Its Evidence Label."
date: 2026-11-12T05:39:00+08:00
summary: "AlphaGenome 2 accepts explicit cell conditions or raw single-cell expression counts and fills in many unmeasured assay tracks. When integrating it, look past headline benchmark gains and store each track's imputation_mode label alongside the score."
last_modified_at: "2026-12-22"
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
permalink: /en/2026/11/12/alphagenome2-condition-evidence/
translated_on: "2026-12-22"
source_sha256: "38cb69cabe79bb805726baf84a89838162a47de56929937cdd2db098cf1c8deb"
---

AlphaGenome 2 turns “which cell, what state” into an explicit model input. Google DeepMind released the update at 15:00 UTC on November 11, 2026 (23:00 Beijing time) ([official announcement](https://deepmind.google/blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/)). For engineering and bioinformatics teams, the bigger shift is result hygiene: the model predicts plenty of assay tracks that were never measured in the target condition, so every score belongs next to its cell condition and evidence label.

The same DNA sequence behaves differently across cells. Studying a variant means asking both which base changed and which cell type or state you are looking at. Below, drawing on the official announcement, the original paper, and the public code and docs for Python client 2.0.0, I break down how conditioning works, what the benchmark gains measure, how the three evidence labels behave, and what matters when integrating the API.

## Making cell state an explicit input

The original AlphaGenome primarily took DNA and output a fixed bundle of assay tracks at once. AlphaGenome 2 takes both DNA and a target condition—a tissue, cell type, or state—and feeds that condition in early in the network. Users can also pass their own single-cell expression data so an encoder builds the condition representation on the fly, skipping fine-tuning on the new dataset. [Official announcement](https://deepmind.google/blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/)

That splits the interface into two entry points:

- **Reference condition**: pass `condition=` to pick a supported tissue, cell type, or cell line.
- **Expression conditioning**: pass raw human scRNA-seq counts through `cell_conditioning=` and name the cell group with `cell_condition_name=`.

The second path still requires measured single-cell expression data, which can come from an existing experiment; “without fine-tuning” saves the cost of retraining the model. [Condition selection tutorial](https://www.alphagenomedocs.com/colabs/v2/choosing_a_condition.html)

I view this upgrade as changing the basic unit of analysis: when storing results or writing reports, tie the variant, target gene, and cell condition together on every record. Drop the condition, and a biologically grounded prediction collapses into a vague claim nobody can audit.

## Reading the benchmark gains alongside metrics and splits

On the TenK10K single-cell eQTL benchmark, the paper reports two nearly twofold gains against an AG1 baseline fine-tuned on single-cell data ([paper, pp. 4, 35–36](https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/alphagenome-2.pdf)):

- **Causal candidate identification**: at 90% precision, recall climbed from 16% to 30%—nearly twice as many candidate associations cleared the same precision bar.
- **Effect direction**: at 90% directional accuracy, the retained fraction climbed from 23% to 43%, again nearly doubling usable coverage.

The first task evaluates 6,346 variant–gene associations with high posterior inclusion probability (PIP) alongside an equal number of matched controls. Those positives come from statistical fine-mapping, and both numbers track recall or retention at strict thresholds—very different from clinically confirmed pathogenic variants or “doubling overall accuracy.”

Data splits also need to be read separately ([paper, pp. 19–20, 31–32](https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/alphagenome-2.pdf)). The paper uses distinct splits for genomic intervals, experimental tracks, new datasets, and variant tasks. Temporal extrapolation runs on a dedicated holdout model, while the whole-genome model follows a different setup. Check which dimension was actually held out before quoting a score, rather than collapsing several evaluations into one claim across unseen genomes, cells, and populations.

## Three evidence labels belong in every results table

AlphaGenome 2 can output assay tracks for a target condition where those assays were never measured. The documentation attaches `imputation_mode` to every track to show its training observations and basis for inference ([official imputed-track guide](https://www.alphagenomedocs.com/user_guides/imputation.html)). Below I refer to these three values as “evidence levels”; they describe track-level training provenance and benchmark status:

| Label | Official meaning | Engineering and research use |
| --- | --- | --- |
| `observed` | This assay channel had measured training data for this condition | Confirms training coverage for the channel; the variant effect itself is still a model prediction |
| `imputed_supported` | Unmeasured in this condition, but the inference direction has support and benchmark evaluation | Useful for screening and generating hypotheses; confirm conclusions with direct assays |
| `imputed_exploratory` | Under-constrained extrapolation with no benchmark validation | Exploratory lead only; watch for systematic errors |

Keep the subject of `observed` straight: it records training-data coverage and says nothing about experimentally re-testing the variant in front of you.

A summary column in the API hides an easy trap. `supported_conditions()` displays the best label among the channels inside an output type ([official explanation](https://www.alphagenomedocs.com/user_guides/imputation.html#where-the-labels-appear)). If a cell type only measured CTCF, TF binding as a category can show `observed` while every other unmeasured transcription factor remains exploratory. When filtering final results, I read each track's own `imputation_mode` and ignore the summary column in the condition list.

Broader output coverage demands stricter provenance. Reports that keep only clean curves and large effect scores flatten all three categories into one. Making `imputation_mode` a required column in exported tables, captions, and candidate lists is the bare minimum for using this model well.

## Cross-modal inference is directional, and missing data trigger false positives

The documentation draws sharp directional lines across cross-modal imputations ([cross-modal rules](https://www.alphagenomedocs.com/user_guides/imputation.html#cross-modality-rules)):

- **Mutually supportive**: chromatin accessibility and gene expression.
- **Requires accessibility**: supported inference of histone modifications and CpG methylation needs accessibility data; gene expression alone will not carry it.
- **Exploratory only**: unmeasured TF binding, splicing, CAGE, and 3D contact maps.
- **Custom expression input**: because it maps to no training reference condition, zero output tracks receive `observed`.

The docs also call out two concrete failure modes that matter more than generic model error:

- **Realistic splice tracks without splicing supervision.** Standard 3′/5′ single-cell counts do not span internal splice junctions, so they provide no direct supervision for cell-specific exon usage. DNA motifs alone can sketch plausible splice boundaries while isoform ratios remain unvalidated. When single-cell counts are the only input, the official guide prioritizes total transcriptional effects over treating imputed exon coverage as validated isoform usage. [Splicing caveats](https://www.alphagenomedocs.com/user_guides/imputation.html#splicing-effects-from-single-cell-assays-only)
- **High TF-binding scores for factors the cell never expresses.** TF ChIP assays typically pick cells where that factor is expressed, so unmeasured combinations are masked in the training loss rather than supplied as zero-signal negatives. A matching motif sitting in open chromatin can score high even when the target cell lacks the TF. The guide advises checking expression evidence separately. [TF false-positive note](https://www.alphagenomedocs.com/user_guides/imputation.html#false-positives-in-tf-chip-seq-for-unexpressed-transcription-factors)

Both pitfalls stem from the same engineering issue: unmeasured combinations in training are never automatically zero-effect negatives. As model outputs expand, pipelines have to surface those observation gaps explicitly.

## Four steps to integrate the API

Mapping the official migration guide and client source into a clean workflow breaks down into four steps.

### 1. Check the condition catalog before sending requests

Import the client from `alphagenome.models.v2`, then pull `supported_conditions()` and `observed_metadata()`. Reference conditions combine tissue and cell-type ontology CURIEs—for example, blood CD14-positive monocytes use `UBERON:0000178_CL:0001054`, specifying both cell type and tissue origin in one string. [Condition selection tutorial](https://www.alphagenomedocs.com/colabs/v2/choosing_a_condition.html)

`predict_interval`, `predict_variant`, and `score_variant` accept one condition per call. Comparing across tissues means looping externally or passing item-aligned conditions to batch methods. String encoding validates structure only, so check every condition against the supported catalog before sending requests. [Migration guide](https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/docs/source/user_guides/ag1_vs_ag2.md)

### 2. Enforce the input contract for custom cells

Expression conditioning takes `AnnData` holding raw UMI counts and Ensembl gene IDs—block log-transformed matrices upstream. The client strips version suffixes from gene IDs, checks for duplicates, and serializes the counts; verify upstream preprocessing before that handoff. [Input conversion source](https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/src/alphagenome/models/v2/gene_counts_condition.py)

Client validation enforces three hard checks: at most **256 cells** per request, human data only, and reference vs. expression conditioning are mutually exclusive (passing both raises an error) ([client validation code](https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/src/alphagenome/models/v2/dna_client.py)). That 256 limit caps request size; how many cells biologically represent a state depends on your sample. The official FAQ also warns that inputs far outside the training distribution may cause the model to miss shifts. [FAQ](https://www.alphagenomedocs.com/faqs.html#condition-vs-cell-conditioning)

### 3. Store evidence labels and scorer context together

Use `filter_to_observed()` to keep tracks with direct training observations, or filter tidy variant-score tables on `imputation_mode` to retain supported imputations and drop exploratory rows. [Imputed-track guide](https://www.alphagenomedocs.com/user_guides/imputation.html)

Scoring fields changed too: AG2 currently returns `raw_score` only, dropping AG1's `quantile_score`. Different modalities and scorers sit on incompatible scales, so pooling them into one ranking or sweeping one global threshold across the table distorts the shortlist. I would store model version, condition, output channel, and scorer right beside `raw_score`, analyze scores per channel and scorer downstream, and avoid reading raw scores as pathogenicity probabilities. [Official migration notes](https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/docs/source/user_guides/ag1_vs_ag2.md#variant-scores)

### 4. Budget for request multiplication and extrapolation limits

One condition per call multiplies request volume as candidate conditions grow. The official README steers live inference toward small analyses—service throughput varies with demand—while queries against precomputed atlases run much faster. Plan capacity accordingly instead of reading a working snippet as an unlimited whole-genome SLA. [Official README](https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/README.md)

API validation covers DNA string syntax, whereas the benchmarked envelope is narrower. The FAQ places nonhuman species, synthetic sequences, large structural variants, and heavily N-padded sequences outside what has been benchmarked. [Input scope FAQ](https://www.alphagenomedocs.com/faqs.html#arbitrary-sequences)

## Availability, licensing, and open boundaries

At launch, AG2 offered an API for noncommercial research, with commercial research in private preview. Repository licenses split cleanly: Apache-2.0 for the client code and CC BY 4.0 for docs and examples; model weights did not ship with the client ([official announcement](https://deepmind.google/blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/), [code and use statement](https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/README.md#terms)).

Compliance reviews need the output terms, not just the software license. The official FAQ limits direct API outputs and Atlas scores to noncommercial research and bars using them to train other machine-learning models or make clinical decisions; exceptions mentioned in the README apply only to specific downloadable artifacts. Read both the [official FAQ](https://www.alphagenomedocs.com/faqs.html#terms-and-commercial) and the [terms of service](https://alphagenome.google/terms) before integrating.

Skip scheduling local hosting for now. The paper's Code availability section states that **AG2 model source and weights will be provided upon final publication**. Right now access goes through the hosted API, and AlphaGenome 1 weight downloads do not cover the new model. [Paper, p. 53](https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/alphagenome-2.pdf)

Scientifically, these condition representations derive from observational data. The authors acknowledge that it remains unclear whether the model can predict responses to gene knockout, overexpression, or dynamic state transitions, and the study added no new wet-lab experiments. [Paper, pp. 14, 52](https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/alphagenome-2.pdf)

With those boundaries clear, AlphaGenome 2 has a straightforward role: it links candidate variants, target genes, and relevant cell conditions to prioritize follow-up experiments, and its mechanistic leads still require independent evidence. Official policy restricts it to research; clinical diagnosis, prescribing, and efficacy decisions sit outside its validated, approved, and supported scope. [Paper, p. 53](https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/alphagenome-2-deciphering-how-cells-read-dna-to-better-understand-disease/alphagenome-2.pdf), [official use statement](https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/README.md#terms)

This article adapts official documentation with independent engineering analysis. Google DeepMind provides the docs and examples, copyright Google LLC, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); the client source uses [Apache-2.0](https://github.com/google-deepmind/alphagenome/blob/f7b58d65f1dca93f9050086908b505a3304945fb/LICENSE). Code analysis is pinned to commit `f7b58d65f1dca93f9050086908b505a3304945fb`, and this article reproduces no figures or tables from the paper.
