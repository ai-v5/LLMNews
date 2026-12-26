---
permalink: /en/2026/11/05/pretraining-data-engineering/
title: "Pretraining data engineering: filtering, knowledge exposure, deduplication, and synthetic data"
date: 2026-11-05T18:42:00+08:00
summary: "Drawing on primary papers, this piece breaks down filtering, knowledge exposure, deduplication, and synthetic data, and separates a secondhand 100T GLM target claim from official historical training figures."
last_modified_at: "2026-12-22"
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
translated_on: "2026-12-22"
source_sha256: "eb2b5f5c719754d564bdcc1d1d3d70aed91d9b3a49d1590ab410ce968f965da6"
---

On a fixed compute budget, pretraining data engineering comes down to four questions: what the model sees, how often it sees it, in what form, and how we verify that any of it helped. Filtering changes the slice of the world the model encounters. Deduplication shifts sample weights. Rewriting reshapes how knowledge is expressed, and synthetic data adds a fresh verification problem. Token counts alone answer none of them.

This piece works through those four areas against the public primary papers. It grew out of circulating secondhand notes on Jie Tang’s *Advanced Machine Learning* course. With no public slides or video available to verify those notes, I treat the cited papers as standalone evidence and skip reproducing the circulating slide images.

## The secondhand claim of a 100T target for the next GLM

[A public Xiaohongshu note](https://xhslink.cn/o/3DT8Jx8c63B) credits Jie Tang’s eighth lecture with a “100T training-token target for the next-generation GLM,” and adds that this 100T covers cleaned plain internet text without synthetic data. Both details come from the same secondhand source, with no original lecture record or official document backing them up. “Target” signals a planned scale, completely distinct from completed training. Here T counts tokens at 1T = 10¹², so 100T means 100 trillion tokens—a unit unrelated to 100 TB of storage or parameter count.

Looking at historical GLM releases, each published figure spans different training stages and data mixes:

- **15T**: The official description scopes this figure to one model, **GLM-4-32B-Base-0414** (released in 2025), and explicitly notes that it includes substantial synthetic reasoning data. [Official GLM-4 repository, Model Introduction](https://github.com/zai-org/GLM-4/blob/main/README.md)
- **23T**: The GLM-4.5 technical report lists this as a multistage training total covering both pretraining and mid-training. [GLM-4.5 report v1, abstract and Section 2](https://arxiv.org/html/2508.06471v1)
- **28.5T**: Section 2 of the GLM-5 report calls this the total token budget across base-model training stages, including pretraining and mid-training. The pipeline runs through a 27T corpus first and then mid-training, so 28.5T tracks cumulative budget rather than the stock of deduplicated web text. [GLM-5 report v1, Section 2 and Figure 5](https://arxiv.org/html/2602.15763v1)
- **30T**: The official repository describes GLM-5.3-Flash’s 30T figure as multimodal pretraining data, putting it in a different category from plain-text totals. [Official GLM-5 repository](https://github.com/zai-org/GLM-5/blob/main/README.md)

Because these numbers measure quite different things, lining them up into a rising trend tells us little about actual data supply or training gains—and far less about whether concerns over a “data wall” are overblown. To treat 100T as an analyzable engineering plan, I would first pin down four details: unique corpus size versus cumulative training exposures, sampling epochs, tokenizer choice, and the definition of quality.

## 1. Filtering rules encode a definition of “good text”

### Ask what a rule drops by mistake

Every heuristic carries built-in preferences: length floors discard short answers, alphabetic-character ratios punish math and code, and English stop-word checks only fit English corpora. These follow from how the rules operate; the original papers did not measure per-rule false-rejection rates.

### What the original papers actually specify

Documents of 50–100,000 words, average word length of 3–10 characters, at least 80% of words containing an alphabetic character, and at least two of eight common English words all come from Gopher’s **MassiveWeb** quality filters. The repetition-filter table right after it sets thresholds of 0.30 for repeated lines and paragraphs and 0.20 for repeated characters, each with its own denominator. Read them as parameters tuned for that English recipe. [Gopher v2, Appendix A.1.1, PDF pp. 40–41 and Table A1](https://arxiv.org/pdf/2112.11446v2#page=40)

C4 is a separate recipe altogether. Section 2.2 of the T5 paper covers sentence-final punctuation, minimum page and line lengths, word-list and boilerplate filters, and handling of repeated three-sentence spans, with English filtering driven by its English task objectives. Labeling Gopher’s cutoffs as “C4 thresholds” simply mixes up two papers. [T5 v4, Section 2.2, PDF p. 6](https://arxiv.org/pdf/1910.10683v4#page=6)

### RefinedWeb’s 11.67% measures one pipeline

Figure 2 of the 2023 RefinedWeb paper lands on roughly **11.67%** cumulative retention for its specific English CommonCrawl pipeline. The caption spells out the units: document counts through preparation, then tokens afterward; each step’s removal rate uses the prior stage as its denominator, distinct from cumulative retention. Roughly half the documents were dropped for being non-English, which reflects language scoping rather than web junk. [RefinedWeb v1, Section 3 and Figure 2](https://arxiv.org/html/2306.01116v1)

That 11.67% therefore describes retention for one language, one parser, and one accounting convention. Extrapolating from it to the usable share of the global web or a worldwide ceiling on trainable tokens produces numbers with no solid footing.

### haruka-parser: the package exists, the gain claims lack public backing

The same Xiaohongshu note claims haruka-parser recovers about 50% more tokens and about 150% more high-quality tokens than conventional methods. [A package by that name appears on PyPI](https://pypi.org/project/haruka-parser/), yet its listed GitHub link returned 404 when checked, and there is no public experiment report or benchmark backing either percentage. Whether Zhipu owns the tool, and what the lecturer actually said, likewise lacks firsthand documentation.

For claims like these, I would ask for five items: the baseline, page sample, tokenizer, quality rubric, and results on identical pages at equal budget. Extracting more body text and preserving more tables can certainly pay off, but “more extracted tokens,” “more high-quality tokens,” and “stronger model performance” are three separate claims requiring separate proof.

### Beyond thresholds, pipeline order often matters more

A filter decides what is worth learning. Statistical cues from English prose clear out plenty of web spam, yet math equations, code, glossary entries, and tables follow different structures; forcing everything to look like an English paragraph sweeps specialized material out alongside the noise.

Pipeline order introduces a subtler trap: if an extractor flattens a table into garbled characters first, the downstream filter only sees junk. Loosening thresholds rarely fixes that—you need to inspect and repair parsing upstream. A pipeline should log three failure buckets separately: bad source page, bad extraction, and domain-mismatched rule.

In practice, I recommend sampling retained and rejected slices separately by language, source, and domain, and asking three questions of every rule: what does it mostly drop, what does it falsely drop, and when stacked with other rules does it nearly wipe out an entire category?

## 2. Knowledge exposure: track frequency, form, and retention together

### Frequency, diversity, and context all need testing

Exposure frequency, diversity of expression, and context are three levers for studying knowledge acquisition, with no off-the-shelf formula turning them into a predicted knowledge score. A figure of roughly 40 exposures on a teaching diagram works fine as an illustration; lifting it straight into a training recipe as “repeat every fact 40 times” goes wrong fast. Below is a study that does examine roughly 40 exposures, with no confirmed citation link tying it to the circulating slides.

To measure whether a model actually learned something, I follow a three-tier split close to Chang et al. below:

- **Verbatim memory**: Can the model continue the exact sentence from training?
- **Semantic retrieval**: When phrased differently, does it still return the right fact?
- **Compositional use**: Can it combine that fact with new conditions to solve an unseen question?

A bump on one probe only clears that tier.

### A 2024 study: learned facts still decay

Chang and colleagues ran continued pretraining from intermediate OLMo checkpoints, injecting fictional facts to compare verbatim repetition, paraphrasing, and single exposure. The main repetition setup spaced 10 injections 100 training steps apart while probes tracked answer probabilities for memorization, semantic generalization, and compositional generalization. Probabilities rose after each injection and dropped afterward; verbatim repetition spiked harder in the short run but usually decayed faster. Evaluating right after learning paints an overly optimistic picture of final retention. [Chang et al., v3, Sections 3–4.3, PDF pp. 3–7](https://arxiv.org/pdf/2406.11813v3#page=3)

Counting “how many times seen” hides both the spacing between exposures and how much other training happened in between. Ten clustered appearances behave differently from ten spaced ones, and rewriting a fact as Q&A or an explanation differs mechanically from repeating the sentence verbatim. The practical engineering question is what sticks at the target evaluation point.

“Context entropy” calls for the same rigor: define how it is estimated first. Tacking on irrelevant background raises surface variety without adding clues about the target fact. Controlled experiments should separate wording changes, genre shifts, derivations and explanations, relevant background, and irrelevant noise rather than lumping them together as “higher diversity.”

### More recent evidence: what happens around 40 exposures

Section 6 of a 2026 paper by Lee and colleagues offers a sharp comparison. Figure 6 (left panel) runs with batch size 64 and six documents (the caption reads OLMo-2-7B, while the legend plots 1B, 7B, 13B, and 32B curves): on inference probes, verbatim repetition saturates and degrades after roughly 20 exposures, whereas the original plus nine paraphrases keep improving through about 40. The y-axis tracks **log probability of the inference probe target**, a separate metric from general fact recall; around 40 marks a turning point under that setup rather than a fixed threshold where knowledge locks into the weights. [Lee et al., v2, Section 6 and Figure 6, PDF p. 8](https://arxiv.org/html/2609.04180v2#S6)

Those paraphrase gains appeared at 7B and above, turned slightly harmful at 1B, and shifted with batch size: larger batches mixing in more general data narrowed part of the advantage and reversed certain factual metrics. The main study runs controlled continued pretraining across 36 documents in three domains, and the authors note how that differs from large-scale pretraining from scratch. We pulled this paper as recent related work; there is no direct evidence identifying it as the source of the circulating slide. [Same study, Sections 3 and 6 and Limitations](https://arxiv.org/html/2609.04180v2#S3)

The takeaway breaks the single-axis habit of assuming more repetition is always better. Gains emerge from the interaction of phrasing, data mixture, and optimization. Plucking a single coordinate off an x-axis as a rule of thumb strips away the controls that gave the finding meaning.

## 3. Why deduplication helps—and why varied expressions still belong

### A concrete experiment on repeated data

In 2022, Hernandez and colleagues held total training budget fixed while varying the repeated subset and repetition count. In one headline result, repeating a subset equal to 0.1% of the budget roughly 100 times—consuming about 10% of total tokens while the other 90% stayed unique—pushed an 800M model’s test loss down near the level of a 400M model. The abstract cites roughly 400M, while the corresponding body figure sits closer to 340M. That comparison specifically tracks test loss, which need not scale identically across every downstream capability; the study also maps affected regions and double descent over training. [Hernandez et al., Sections 1–2 and Figures 1–3, PDF pp. 1–4](https://arxiv.org/pdf/2205.10487v1#page=1)

The paper also inspects copying behavior and changes to induction heads, proposing that excessive memorization may crowd out generalization. Treat that as a mechanistic hypothesis supported within those experimental conditions. [Same paper, Section 2](https://arxiv.org/pdf/2205.10487v1#page=6)

### Define which kind of duplicate you are cutting

In practice, “duplicates” lump together at least four distinct cases:

1. The same page crawled or republished repeatedly.
2. Boilerplate templates, navigation bars, and disclaimers shared across pages.
3. Independent texts explaining the same fact from different angles.
4. High-value examples deliberately upweighted by the training recipe.

Each calls for its own handling. The first two quietly skew the training distribution. The third often supplies valuable semantic links. The fourth belongs out in the open as an explicit experimental knob.

Simple sampling math makes the skew obvious: if one text appears in 100 mirror copies while every other document appears once, uniform document sampling draws it roughly 100 times as often. It burns 100× the sampling budget while adding far less than 100× the knowledge. Real training layers length, chunking, and mixing on top, yet the weighting effect follows the same logic.

Corpus deduplication and controlled repetition during training therefore fit together cleanly. I would strip accidental copies first to build a traceable base corpus, then assign explicit category weights at training time. Watch out for extending literal deduplication into “one appearance per fact”: a proof, a counterexample, and an applied problem share a topic while giving very different supervision.

In pipeline logs, track exact duplicates, near-duplicates, template overlap, and semantic relatedness separately, keeping provenance for representative documents. In reviews, pair “TB removed” with validation loss, target-task scores, and long-tail coverage under fixed budgets.

## 4. Synthetic data: look at where information and verification come from

### Three sources of information

Breaking down synthetic data by information source gives three buckets: reorganizing existing information, turning successful search attempts into training examples, and bringing in fresh observations from experiments or environments. This is the analytical framework used here, independent of any single company’s recipe or lecture attribution.

### 1. Re-expression makes existing material easier to learn

A technical result can be written as a definition, Q&A, worked example, or derivation. The underlying facts stay constant while the supervision structure changes. Matching target-knowledge token budgets, Lee et al. compared original text, wording paraphrases, and conceptually distinct auxiliary perspectives, finding that auxiliary perspectives outperformed wording tweaks alone in their setup. Whether automated rewriting actually helps depends on whether it builds a better learning path. [Lee et al., Sections 3–4](https://arxiv.org/html/2609.04180v2#S4)

Rewriting brings risk alongside upside. Expanding a dense passage into steps can make it easier to absorb—or quietly drop a boundary condition, mutate a number, or invent an unsupported explanation. At minimum, QA should check three things: preserved facts, preserved conditions, and newly introduced errors. Smoother prose and semantic accuracy remain separate qualities.

### 2. Search and filtering compress compute into reusable supervision

STaR offers a clean blueprint for the mechanism: the model generates reasoning chains, filters them against correct answers, regenerates rationales given the right answer after a mistake, and trains on the survivors. It is a reasoning fine-tuning study used here to illustrate the generate-filter-learn loop; pretraining gains need separate validation. Its core lesson is straightforward: tie self-generated data to an external answer signal rather than relying on the model’s confidence in its own text. [STaR v2](https://arxiv.org/abs/2203.14465v2)

In production, code tasks get feedback from test execution, and formal problems lean on checkers to verify constraints. Filtering compresses search compute into reusable winning patterns. Still, passing tests covers only the tested paths, and a correct final answer can hide shaky intermediate steps. Verifier bugs, coverage gaps, and training-set leakage all call for separate audits.

### 3. External observations add fresh constraints

New experimental results, real-environment feedback, and independent human checks differ fundamentally from rewriting source text: they inject observations absent from the original material and can rule out plausible-sounding mistakes.

That explains why generating ten times more samples stops short of making data ten times more reliable. A generator stuck repeating one error simply amplifies the noise at higher volume; extra candidates only sharpen the dataset when an independent filter can catch the flaws. What matters is where information and constraints originate—permanent quality labels for “human” or “synthetic” help very little.

## 5. Putting the pieces into one attributable experiment

To separate these variables cleanly, I would run a controlled comparison like this:

Pick a set of verifiable target facts or skills. Hold the model, base corpus, optimization settings, and total token budget constant, then compare five conditions:

- A few exposures to the original text;
- Higher repetition weight on the same original;
- Faithful wording paraphrases at equal budget;
- Explanations, Q&A, and worked examples at equal budget;
- Generated samples screened by an independent verifier.

Beyond total token budget, log target-knowledge token budget, exposure count, and spacing between exposures. Explanations and paraphrases usually run longer; whenever those quantities remain unmatched, state plainly whether the test compares data recipes at fixed total budget or forms of expression at fixed target exposure, so extra target tokens are never miscredited to phrasing quality.

Score each group on at least four dimensions—verbatim continuation, rephrased questions, compositional use, and delayed retention—while monitoring general capabilities for regressions. Build test questions independently so the eval never re-scores prompts copied out of generated training samples.

Filtering ablations demand the same rigor. Changing filtering rules, model size, and training budget simultaneously leaves you with unattributable gains. Log how each pipeline step shifts weights across sources, languages, and domains so the final numbers remain interpretable.

One thread runs through all of these studies: **a training corpus is a learning environment defined by selection, weighting, expression, and verification, far more than a passive pile of text.** Better data engineering often needs zero extra files—just fewer accidental copies, stronger ways of expressing the signal, and one check that can actually catch errors.

## Sources and unresolved questions

Public primary materials read for this piece:

- Rae et al., Gopher, arXiv:2112.11446v2, 2022-01-21 version, Appendix A.1.1.
- Raffel et al., T5/C4, arXiv:1910.10683v4, 2023-09-19 version, Section 2.2.
- Hernandez et al., repeated data, arXiv:2205.10487v1, 2022-05-21.
- Chang et al., factual knowledge acquisition, arXiv:2406.11813v3, 2024-11-12 version.
- Lee et al., auxiliary perspectives, arXiv:2609.04180v2, 2026-10-20 version (included as recent related research, with no confirmed citation link to the circulating slides).
- Penedo et al., RefinedWeb, arXiv:2306.01116v1, 2023 version, Section 3 and Figure 2.
- The official GLM-4 repository and the GLM-4.5 and GLM-5 technical reports; versions and specific training scopes are detailed in the body.
- Zelikman et al., STaR, arXiv:2203.14465v2, 2022-05-20 version (a supplementary case for synthetic supervision).

Still unresolved: the complete original slides, lecture number, date, and spoken commentary behind the secondhand note; the direct reference for the “roughly 40 exposures” annotation; an operational definition of “context entropy” in that context; and which views actually describe Zhipu’s own training practice. Those items wait for direct evidence.
