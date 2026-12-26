---
permalink: /en/2026/11/05/pretraining-data-engineering/v1/
title: "Pretraining data engineering: filtering, knowledge exposure, deduplication and synthetic data"
date: 2026-11-05T18:42:00+08:00
summary: "Original studies shed light on how filtering, repetition and exposure affect learning. We distinguish a secondhand 100T target for GLM from documented historical figures and controlled experiments. This article focuses on selected topics from the broader subject."
section: explainer
label: "Pretraining data engineering"
tags: [pretraining, data engineering, GLM, synthetic data, knowledge acquisition]
demo: false
sources:
  - title: "Gopher paper v2"
    url: "https://arxiv.org/abs/2112.11446v2"
  - title: "Study of repeated data"
    url: "https://arxiv.org/abs/2205.10487v1"
  - title: "Study of factual knowledge acquisition v3"
    url: "https://arxiv.org/abs/2406.11813v3"
  - title: "Auxiliary perspectives study v2"
    url: "https://arxiv.org/abs/2609.04180v2"
  - title: "Official GLM repository"
    url: "https://github.com/zai-org/GLM-5"
translated_on: "2026-12-03"
source_sha256: 27efcb56aab869ad6f45f5713786c186cf2580a07b2b434c56a90cf00905e40a
layout: post
lang: en
version_of: /en/2026/11/05/pretraining-data-engineering/
alternate: /2026/11/05/pretraining-data-engineering/v1/
---

**Scope.** This article covers filtering, knowledge exposure, deduplication and synthetic data in pretraining, drawing on publicly available original papers. It offers a partial exploration of data engineering. We have yet to verify the complete slides and video from the referenced lecture in Jie Tang’s *Advanced Machine Learning*. Secondhand notes cannot stand in for the lecturer’s own words, and external research should not all be attributed to Zhipu’s training experience. We have not reproduced the circulating slide images.

With a limited training budget, what should a model see, how often, in which form, and how can we establish whether it helped? Filters change what the model encounters, deduplication changes sample weights, rewriting changes how knowledge is expressed, and synthetic data raises new verification questions. Token counts alone cannot answer them.

## The reported 100T target for the next GLM

[A public Xiaohongshu note](https://xhslink.cn/o/3DT8Jx8c63B) attributes a “100T target for the training token count of the next-generation GLM” to Jie Tang’s eighth lecture. **This is the note author’s secondhand account. We have found no original lecture or official material that independently confirms it.** The word “target” matters. It cannot be read as 100T tokens of completed training. T here means 10¹² tokens, so 100T is 100 trillion tokens. It does not denote 100 TB of storage or a parameter count.

The note further says 100T refers to cleaned plain text from the internet and excludes synthetic data. This detail comes from the same secondhand source. Its specificity does not establish an official plan. In particular, historical token figures should not all be interpreted as deduplicated web text.

- **15T** applies in the official description to **GLM-4-32B-Base-0414**, released in 2025. It explicitly includes substantial synthetic reasoning data. That scale cannot be ascribed to the entire GLM-4 family. [Official GLM-4 repository, Model Introduction](https://github.com/zai-org/GLM-4/blob/main/README.md)
- **23T** is the multistage training scale in the GLM-4.5 technical report. The process includes pretraining and mid-training. It does not describe 23T distinct tokens from raw web pages. [GLM-4.5 report v1, abstract and Section 2](https://arxiv.org/html/2508.06471v1)
- **28.5T** is the total token budget across base-model training stages in Section 2 of the GLM-5 report, including pretraining and mid-training. The process first uses a 27T-token corpus, followed by mid-training. The 28.5T figure cannot be equated with the stock of deduplicated web text. [GLM-5 report v1, Section 2 and Figure 5](https://arxiv.org/html/2602.15763v1)
- **30T** refers explicitly to multimodal pretraining material in the official repository’s GLM-5.3-Flash description. It cannot be ranked directly alongside plain-text figures. [Official GLM-5 repository](https://github.com/zai-org/GLM-5/blob/main/README.md)

Historical data cannot disprove an unverified future target. The changes in counting conventions also make it unreasonable to infer data supply or training effects from a rising sequence of numbers. To analyze a 100T plan, we would need the distinction between unique material and cumulative training exposures, sampling rounds, tokenization and the definition of quality. These figures alone do not show that concerns about a “data wall” are exaggerated.

## 1. Filtering rules encode a definition of good text

### Ask what a rule might discard by mistake

Length rules can reject short answers. Alphabetic-character ratios may be a poor fit for mathematics and code, and English stop-word rules do not transfer directly to other languages. These are concerns about where rules apply. The original studies did not quantify an error rate for each of these cases.

### What the original sources establish

Gopher’s **MassiveWeb** quality filters specified documents of 50–100,000 words, average word length of 3–10 characters, at least 80% of words containing an alphabetic character, and at least two of eight common English words. The 0.30 threshold for the fraction of repeated lines or paragraphs comes from the following repetition-filter table. The corresponding threshold measured by duplicate characters is 0.20. These thresholds describe a particular data recipe and use different denominators. They are not universal quality standards. [Gopher v2, Appendix A.1.1, PDF pp. 40–41 and Table A1](https://arxiv.org/pdf/2112.11446v2#page=40)

C4 is another frequently cited filtering recipe. Section 2.2 of the original T5/C4 paper lists sentence-final punctuation, minimum page and line lengths, word-list and boilerplate filters, and treatment of repeated three-sentence spans. Its English-language task objectives help explain the language filter. Calling Gopher’s numerical cutoffs “C4 thresholds” would conflate the two recipes. [T5 v4, Section 2.2, PDF p. 6](https://arxiv.org/pdf/1910.10683v4#page=6)

### RefinedWeb’s 11.67% measures retention in one pipeline

Figure 2 in the 2023 RefinedWeb paper gives a final cumulative retention figure of about **11.67%** for its particular English-language CommonCrawl processing pipeline. The caption specifies document counts for the preparation stage and tokens thereafter. Each step’s removal rate uses the previous stage as its denominator, distinct from cumulative retention. About half the documents were excluded for being in languages other than English. Describing those documents as junk would be inaccurate. [RefinedWeb v1, Section 3 and Figure 2](https://arxiv.org/html/2306.01116v1)

Thus 11.67% is no general estimate of what fraction of the world’s web pages can be used for training. Ignoring languages, parsers and counting units makes it especially unsuitable for inferring a global ceiling on trainable tokens. It characterizes one recipe under specific conditions.

### haruka-parser exists, but the reported gains remain unverified

The same public note says haruka-parser recovered about 50% more tokens than conventional methods and about 150% more high-quality tokens. [PyPI lists a project of that name](https://pypi.org/project/haruka-parser/), but its GitHub source link returned 404 when we checked. We found no public experimental report or benchmark description supporting the two percentages. This does not confirm that Zhipu owns the tool, verify the claimed gains or establish the lecturer’s exact words.

What we need is the baseline, page sample, tokenizer, method for judging quality and results on identical pages at equal budget. Extracting more body text and preserving more tables could help. Recovering more tokens, obtaining more high-quality tokens and improving the final model are three separate claims that each require evidence.

### Our analysis: thresholds shape what survives

A filter implicitly selects what is worth learning. Features of English prose help remove web junk, but equations, code, reference entries and tables have their own structures. Requiring everything to resemble an English paragraph can remove useful specialized material along with noise.

Order matters. If an extractor first destroys table structure, the filter may see only jumbled characters. Loosening its threshold may achieve little until the parsing problem is diagnosed. Data pipelines should distinguish poor source pages, poor extraction and rules unsuitable for the domain.

A practical audit would sample retained and rejected items separately by language, source and domain. For each rule, ask what it primarily removes, what it removes by mistake, and whether its interaction with other rules nearly eliminates a whole category. This is a proposed audit, and we have not run it.

## 2. Knowledge exposure depends on frequency, form and retention time

### Frequency, diversity and context are factors to test

Exposure frequency, diversity of expression and context offer three ways to investigate knowledge acquisition. They do not constitute a fitted law for calculating how much a model knows. In particular, a teaching illustration marking roughly 40 exposures cannot establish a universal instruction to repeat each fact 40 times. We examine a study below that actually discusses about 40 exposures and describe its conditions. We have not verified any citation link between it and the circulating slides.

It also helps to distinguish three levels.

- **Verbatim memory.** Can the model continue the original sentence from training?
- **Semantic retrieval.** Can it still give the correct fact when asked in a different way?
- **Compositional use.** Can it combine the fact with other conditions to answer a new question?

This division resembles the probes used by Chang and colleagues below. A gain on one probe alone does not establish mastery across all three levels.

### A 2024 study shows that learning can be followed by forgetting

Chang and colleagues injected fictional facts during continued pretraining from intermediate OLMo checkpoints. They compared repetitions of the original text, paraphrases and a single injection. The main repetition condition used 10 injections spaced 100 training steps apart. Probes tracked answer probability for memorization, semantic generalization and compositional generalization. The authors observed gains after each injection followed by declines. Verbatim repetition could produce a larger short-term gain but generally led to faster forgetting. A measurement immediately after learning does not establish the endpoint result. [Chang et al., v3, Sections 3–4.3, PDF pp. 3–7](https://arxiv.org/pdf/2406.11813v3#page=3)

**Our analysis.** A count of exposures says nothing about their spacing or the amount of other training between them. The same count can have a different effect when clustered or spaced out. Turning a fact into a question and answer or an explanation also differs from copying its original sentence. For training data, the practical question is which capabilities persist at the intended measurement time.

“Context entropy” also needs an operational definition before it can serve as a single quality measure. Adding unrelated background can diversify the surface text without supplying more clues about the target fact. Controlled experiments should distinguish wording changes, genre changes, explanatory derivations, relevant background and irrelevant distractions. Calling all of them “higher diversity” would hide important differences.

### What about the more recent result at around 40 exposures?

Section 6 of a 2026 paper by Lee and colleagues offers a useful comparison. The left panel in Figure 6 describes an experiment with batch size 64 and six documents. The caption mentions OLMo-2-7B, while the legend actually lists 1B, 7B, 13B and 32B curves. On inference probes, verbatim repetition saturated and deteriorated after about 20 exposures, while the original plus nine paraphrases continued improving through about 40. The y-axis is **log probability of the inference probe target**. It is distinct from a general fact-recall rate. Roughly 40 does not establish a threshold at which knowledge is written to the network. Log probability and recall rate cannot be compared as the same metric. The similarity of the number does not identify this study as the source of a lecture slide. [Lee et al., v2, Section 6 and Figure 6, PDF p. 8](https://arxiv.org/html/2609.04180v2#S6)

The study reports these paraphrase benefits for models of 7B and above, with a slightly detrimental effect at 1B. The benefits also depend on batch size. When larger batches mixed in more general data, some advantages narrowed and certain factual metrics even reversed. The main design used 36 documents across three domains in controlled continued pretraining. The authors explicitly caution against treating this as representative of large-scale pretraining from scratch. [Same study, Sections 3 and 6 and Limitations](https://arxiv.org/html/2609.04180v2#S3)

**Our analysis.** The results challenge a one-dimensional view in which more repetition always helps. Benefits depend on how expression, data mixture and optimization interact. Lifting one point off the x-axis to use as an industry rule discards the controls that make the experiment informative.

## 3. Why deduplication can help without reducing each fact to a single appearance

### A specific experiment on repeated data

In a 2022 study by Hernandez and colleagues, a small subset equivalent to 0.1% of the total training token budget was repeated about 100 times, consuming about 10% of the budget. The other 90% of tokens were unrepeated. An 800M model performed similarly to a roughly 400M model. The abstract uses about 400M, while the relevant figure in the body is closer to 340M. The metric was the corresponding test loss. It does not show that all capabilities were cut in half. The authors fixed total training volume, varied the repeated subset and repetition count, and identified affected regions and double descent during training. [Hernandez et al., Sections 1–2 and Figures 1–3, PDF pp. 1–4](https://arxiv.org/pdf/2205.10487v1#page=1)

The original paper also tested copying ability and changes to induction heads. It proposed that excessive memorization could crowd out generalization. The experiments support this hypothesis under the conditions tested and do not establish it for all repeated training. [Same paper, Section 2](https://arxiv.org/pdf/2205.10487v1#page=6)

### Our analysis: define what is being removed

“Duplicates” can mean at least four things.

1. A single page crawled or republished many times.
2. Templates, navigation and disclaimers reused across pages.
3. Independent texts explaining the same fact from different perspectives.
4. Deliberately higher sampling weights for a class of high-value examples.

These cases call for different treatment. The first two often change the training distribution unintentionally. The third may supply valuable semantic connections. The fourth should be controlled explicitly as an experimental variable.

A simple weighting example illustrates the effect. Suppose one text has 100 mirror copies while each other document appears once. Uniform document sampling gives that text roughly 100 times the chance of selection. It consumes that sampling budget without necessarily providing 100 times the knowledge. This is a counting illustration. Real training also depends on length, segmentation and mixing strategy.

Corpus deduplication is therefore compatible with controlled repetition during training. Remove accidental copies to create a traceable base set, then explicitly assign training weights to categories. Enforcing literal deduplication should not become a rule allowing each fact to appear only once. A proof, a counterexample and an application problem may share a topic while providing different supervision.

Record exact duplicates, near-duplicates, template overlap and semantic relatedness separately and retain the provenance of representative examples. Compare validation loss, target-task performance and long-tail coverage under fixed budgets as well as reporting the amount of storage removed.

## 4. Synthetic data: where do the information and verification come from?

### Three sources of information

Synthetic data can reorganize existing information, turn successful search attempts into examples, or add observations from experiments and environments. This is our analytical framework. We have not verified a lecture source for it and do not ascribe it to any one company’s training recipe.

### 1. Re-expression can make the same material easier to learn

A technical conclusion can take the form of a definition, question and answer, example or derivation. The underlying facts may stay the same while the supervision is organized differently. Lee and colleagues compared original text, wording changes and conceptually distinct auxiliary perspectives with matched target-knowledge token budgets. Under their settings, auxiliary perspectives helped more than changes in wording alone. That result does not guarantee gains from arbitrary automated rewriting. [Lee et al., Sections 3–4](https://arxiv.org/html/2609.04180v2#S4)

**Our analysis.** Expanding a difficult passage into steps could aid learning, but it might also drop a condition, change a number or introduce an unsupported explanation. At minimum, review whether facts and conditions survive and whether new errors appear. Smoother language does not establish greater semantic accuracy.

### 2. Search and selection turn compute into reusable supervision

In a separate line of work, STaR generates reasoning, filters it using correct answers, and uses a known correct answer to regenerate rationales after an error. Accepted examples go into training. This is fine-tuning on reasoning tasks. We use it to illustrate generation, filtering and learning, and it offers no direct evidence of pretraining data gains. It shows how self-generated data can be paired with an external answer signal beyond the model’s confidence in its own text. [STaR v2](https://arxiv.org/abs/2203.14465v2)

**Our analysis.** Test execution provides feedback on programming tasks, and checkers can validate constraints in formal problems. Filtering turns computation spent on search into examples from which later models can learn successful patterns. Passing tests establishes only what those tests cover, and a correct final answer can accompany faulty intermediate reasoning. Verifier flaws, insufficient coverage and leakage between verification and training data need separate checks.

### 3. External observations add constraints

**Our analysis.** New experimental results, feedback from real environments or independent human verification can provide observations absent from the source material. Unlike restating a text, they may rule out mistaken hypotheses that previously looked plausible.

Generating ten times as much data therefore does not automatically make it ten times more reliable. A generator that consistently repeats one error may amplify it with more samples. If an independent filter can recognize errors, extra candidates may improve the training set. The relevant distinction is where the information and constraints originate. Neither human-generated nor synthetic data has a permanent quality rating.

## 5. How could one test these questions together?

The following experimental design is our proposal. It has neither been validated by the lecturer nor run by us.

Choose verifiable target facts or skills. Fix the training model, background data, optimization settings and total token budget, then compare the following conditions.

- A few exposures to the original text.
- Higher repetition weight for the same original.
- Faithful rewrites at equal budget.
- Explanations, questions and answers, and application examples at equal budget.
- Generated examples screened by an independent verifier.

Alongside total token budget, record target-knowledge token budget, number of target exposures and spacing between exposures. Explanations and rewrites tend to be longer. If these quantities are unmatched, say whether the test compares data recipes at fixed total budget or forms of expression at fixed target exposure. Extra tokens containing the target knowledge can contribute gains independently of expression quality.

Measure at least verbatim continuation, rephrased questions, compositional use and delayed retention in each group. Check for side effects on general capabilities. Construct test questions independently rather than rescoring questions already present in generated examples.

Filtering experiments require the same discipline. Simultaneously changing filters, model size and training budget prevents attributing all improvement to data quality. Record changes to weights by source, language and domain at each step to make the results interpretable.

Across these studies, **a training corpus is a learning environment defined by selection, weighting, expression and verification**. Better data engineering can mean fewer unintended copies, more informative expressions and an additional check capable of detecting real errors, without increasing the file count.

## Sources and unresolved questions

We read the following public primary materials.

- Rae et al., Gopher, arXiv:2112.11446v2, version of 2022-01-21, Appendix A.1.1.
- Raffel et al., T5/C4, arXiv:1910.10683v4, version of 2023-09-19, Section 2.2.
- Hernandez et al., repeated data, arXiv:2205.10487v1, 2022-05-21.
- Chang et al., factual knowledge acquisition, arXiv:2406.11813v3, version of 2024-11-12.
- Lee et al., auxiliary perspectives, arXiv:2609.04180v2, version of 2026-10-20. We include it as recent related research and do not identify it as the source of the circulating slides.
- Penedo et al., RefinedWeb, arXiv:2306.01116v1, 2023 version, Section 3 and Figure 2. Counting conventions are discussed above.
- The official GLM-4 repository and GLM-4.5 and GLM-5 technical reports. Their versions and training measures are given above.
- Zelikman et al., STaR, arXiv:2203.14465v2, version of 2022-05-20, as a supplementary example of synthetic supervision.

Still unknown are the complete original slides, confirmed lecture number, date and spoken explanation for the account, the direct reference for the roughly 40-exposure annotation, an operational definition of “context entropy” as used there, and which views actually describe Zhipu’s own training practice. We leave these points open pending direct evidence. We did not reproduce the cited experiments.
