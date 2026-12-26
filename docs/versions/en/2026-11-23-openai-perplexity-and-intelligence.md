---
title: "OpenAI's 14 Pretraining Loss Measurements: Reading the Chart in Perplexity and Intelligence"
permalink: /en/2026/11/23/openai-perplexity-and-intelligence/v1/
date: 2026-11-23T10:34:00+08:00
summary: "From GPT‑3.5 at 0.986 to an unnamed internal model at 0.732, a closer look at base models on OpenAI's fixed code set, capability milestones, the 2027 hypothesis and a proposed shared safety limit."
section: explainer
label: "Pretraining and AI evaluation"
tags: [OpenAI, Pretraining, Perplexity, Scaling Law, AI Safety]
demo: false
sources:
  - title: "Jakub Pachocki: Perplexity and Intelligence (2026-11-22)"
    url: "https://openai.com/index/perplexity-and-intelligence/"
  - title: "Original interactive chart: Base model log-perplexity"
    url: "https://openai.com/index/perplexity-and-intelligence/#base-model-log-perplexity"
  - title: "GPT-4 Technical Report"
    url: "https://arxiv.org/abs/2303.08774"
  - title: "OpenAI's Navier–Stokes work and experimental account"
    url: "https://openai.com/index/navier-stokes-solution/"
  - title: "Clay Mathematics Institute: Navier–Stokes announcement"
    url: "https://www.claymath.org/news/navier-stokes-announcement/"
  - title: "OpenAI: Research acceleration, the jagged frontier"
    url: "https://openai.com/index/research-acceleration-jagged-frontier/"
  - title: "OpenAI: How CoT monitorability changes over a model's lifecycle"
    url: "https://openai.com/safety-alignment/cot-monitorability-model-lifecycle/"
translated_on: "2026-12-03"
source_sha256: 3ccb8b0e9b7f8ca187cf9e0012c971571123d590e9d02597a234e5db786f6d6f
layout: post
lang: en
version_of: /en/2026/11/23/openai-perplexity-and-intelligence/
alternate: /2026/11/23/openai-perplexity-and-intelligence/v1/
---

On November 22, 2026, OpenAI chief scientist Jakub Pachocki published base-model measurements that the company had long tracked internally. On **the same held-out snapshot of internal code**, the series runs from GPT‑3.5 at **0.986** to GPT‑6.2 Astra at **0.761**, with a separate unnamed internal model at **0.732**. He asks two larger questions. Can pretraining progress give advance notice of capabilities we have yet to measure? Could the industry use shared measurements to agree when to pause until monitoring catches up? [Original article and chart](https://openai.com/index/perplexity-and-intelligence/)

The evidence differs for each claim. **The curve represents measurements published by OpenAI. The connection to capabilities is the author's historical interpretation. The 0.68–0.70 band and the year 2027 are two distinct extrapolations. Neither is a new measurement or a formal safety threshold.** The practical question is how researchers can use a leading indicator without mistaking it for a general intelligence score.

## 1. Reading the chart: 13 connected points and one separate internal model

The first three columns below come from `datasets.points` in the page's embedded Vega-Lite chart, at the same three-decimal precision as the tooltips. No figures were estimated from screenshots or published at greater precision. The x-axis gives the **release or evaluation date**, accurate only to the month. A shared label denotes **one point**. It cannot be split into two observations or establish that two products used the same checkpoint. GPT‑3.5's March 2022 point does not date ChatGPT's launch. The anonymous model is a square **outside** the line connecting the released models. The y-axis starts near 0.68, well above zero. We illustrate the conversion to PPL assuming natural logarithms. The original gives neither the log base nor its full scoring protocol. [Interactive chart and tooltip data](https://openai.com/index/perplexity-and-intelligence/#base-model-log-perplexity) · [Original ChatGPT launch](https://openai.com/index/chatgpt/)

| Month shown | Base model or family label | log-PPL | Approx. PPL with natural logs | Milestone on original chart |
| --- | --- | ---: | ---: | --- |
| 2022-03 | GPT‑3.5 | 0.986 | 2.680 | Fluent conversation |
| 2023-03 | GPT‑4 | 0.913 | 2.492 | Reasoning before answering pays off |
| 2023-11 | GPT‑4 Turbo | 0.909 | 2.482 | |
| 2024-05 | GPT‑4o / o1 | 0.904 | 2.469 | |
| 2025-02 | GPT‑4.5 | 0.876 | 2.401 | |
| 2025-04 | GPT‑4.1 / o3 | 0.902 | 2.465 | |
| 2025-08 | GPT‑5 / 5.1 | 0.893 | 2.442 | |
| 2025-12 | GPT‑5.2 | 0.888 | 2.430 | |
| 2026-02 | GPT‑5.3-Codex / 5.4 | 0.871 | 2.389 | A practically useful coding assistant |
| 2026-04 | GPT‑5.5 | 0.848 | 2.335 | |
| 2026-07 | GPT‑5.6 Sol | 0.828 | 2.289 | Expert-level cybersecurity, in the author's annotation |
| 2026-09 | GPT‑6 Astra | 0.783 | 2.188 | |
| 2026-11 | GPT‑6.2 Astra | 0.761 | 2.140 | Millennium mathematics problem breakthrough, in the author's annotation |
| 2026-11 | Anonymous internal model (separate point) | 0.732 | 2.079 | Unlabeled |

Three details are easily lost in a news brief.

- **The generations do not form a strictly monotonic curve.** From GPT‑4.5 at 0.876 to the later GPT‑4.1 / o3 point at 0.902, the reported metric rose by 0.026. These models need not belong to the same training lineage. Without matched conditions, that reversal neither demonstrates a training failure nor ranks product capabilities. An envelope tracing the best result to date differs from a line joining every release over time.
- **The drop during 2026 is conspicuous.** From December 2025 (0.888) to November 2026 (0.761), the decrease was 0.127. From the start (0.986) to December 2025 (0.888), it was 0.098. These windows span different durations, the points were selected, and no error bars are shown. The later segment of these observations fell faster. The data cannot identify a future timetable or attribute the change in rate to automation.
- **The lowest point is an observation.** The 0.732 internal result was reported anonymously. Its relationship to any released model, mathematics-project checkpoint or architecture is unknown. Farther down, a question mark accompanies the shaded 0.68–0.70 band, an unexplored region the author wants readers to watch. No measurement or projected arrival date is given there. [Original chart](https://openai.com/index/perplexity-and-intelligence/#base-model-log-perplexity)

## 2. Loss measures how much probability the model assigns to the right answer

Fix the tokenizer, document boundaries and context rules, and treat each observed token in the held-out corpus as the answer. Under the usual natural-log negative log likelihood (NLL) convention:

```text
L = −(1/N) × Σᵢ ln qθ(xᵢ | available ground-truth prefix)
PPL = exp(L)
exp(−L) = geometric mean of probabilities assigned to the observed tokens
```

With **teacher forcing**, the model receives the actual prefix when scoring position i, instead of generating its own prefix. Two models could get the top‑1 choice right every time yet have very different cross-entropy if one assigns the observed token 0.51 and the other 0.95. The logarithmic penalty makes extremely small probabilities on the correct answer costly. PPL is the number of equiprobable choices with the same average coding cost. A value of 2.14 does not mean the model always chooses between two words, and its reciprocal is not token accuracy. [Hugging Face on causal language model perplexity and windowing](https://huggingface.co/docs/transformers/en/perplexity)

Three conversions illustrate the scale under natural logarithms.

| Comparison | Change in log-PPL | Equivalent PPL change | Change in geometric mean probability of the observed token |
| --- | ---: | ---: | ---: |
| 0.986 → 0.761, GPT‑3.5 to the end of the public line | −0.225 | −20.15% | +25.23% |
| 0.761 → 0.732, end of the public line to the anonymous point | −0.029 | −2.86% | +2.94% |
| 0.732 → 0.70 / 0.68, anonymous point to either edge of the hypothetical band | −0.032 / −0.052 | −3.15% / −5.07% | +3.25% / +5.34% |

The formula is `PPL_new/PPL_old = exp(L_new − L_old)`. The first row also corresponds to saving approximately **0.325 bit/token** of ideal coding cost (0.225 divided by ln 2). It says nothing about a 20% or 25% capability gain. Changing the log base changes the numerical loss, and exponentiating with the matching base recovers PPL. **The paper does not disclose its entire scoring protocol.** These are illustrative conversions, not additional measurements. In particular, do not splice the **bits per word** in [Figure 1 of the 2023 GPT‑4 technical report](https://arxiv.org/pdf/2303.08774) onto the 2026 chart. The two sources do not establish a common snapshot, tokenization or normalization.

### Why a predictor can also compress

If a probability model assigns a symbol probability q, arithmetic coding and related methods can give it an ideal length of about −log₂q. Using **the same model** and observed prefix at both ends, the encoder and decoder can represent more confidently predicted content in fewer bits. Predicting subsequent variable names, closing brackets, interface conventions across files or longer semantic dependencies may yield both shorter codes and transferable structure. Footnote 1 makes an important distinction. **The compressor is the tool that predicts new examples**, as opposed to a gzip archive of the training text. Predicting held-out data does not rule out memorizing training examples. If an archive requires separate distribution of the model, end-to-end accounting must include the model and encoder. [Original footnotes 1–2](https://openai.com/index/perplexity-and-intelligence/) · [DeepMind: Language Modeling Is Compression](https://deepmind.google/research/publications/39768/)

## 3. Why use internal code as the test set?

Footnotes 3–4 explain that OpenAI has primarily tracked code from its own repositories since GPT‑3.5. The data published here concern a **fixed held-out snapshot**. Holding the data constant reduces drift in the test across years and gives a continuous record of fit to a defined distribution. Internal code may also contain real structures that resist saturation on public benchmarks. The source gives no snapshot contents or size, language mix, tokenization, context length or stride, cross-document handling, deduplication details or error intervals. **OpenAI describes the data as held out.** Outside readers cannot independently rule out overlap with examples, derived text or neighboring historical versions, or rerun the base checkpoints.

GPT‑2 and GPT‑3 are absent for historical reasons. The author says that, given their training distributions, today's internal code would poorly summarize their general capabilities. General text could serve for comparisons across those eras. GPT‑2 achieved strong perplexity on contemporary datasets and reliably generated coherent paragraphs. GPT‑3 demonstrated few-shot in-context learning. These are historical observations **without corresponding loss points in the table**. Many older benchmarks were close to saturation by GPT‑4, while modern tasks are difficult to apply fairly to early models. This motivates a long-running predictive measure while leaving a role for new task benchmarks. [Original footnotes 3–4](https://openai.com/index/perplexity-and-intelligence/) · [GPT‑2 paper](https://cdn.openai.com/better-language-models/language-models.pdf) · [GPT‑3 paper](https://arxiv.org/abs/2005.14165)

The mixture weights matter. Suppose logs and templates constitute 90% of tokens and their NLL improves by 0.10. If the remaining rare but important code deteriorates by 0.20, overall loss still improves by 0.07. The slice requiring cross-line or cross-file semantics can move against the average. Keep both overall and stratified measurements by language, length, rare token, context dependency and source. A single mean cannot recover what happened on difficult cases.

## 4. Pretraining and capability milestones: a continuously improving base can produce discrete system changes

Pachocki sketches three stages: building compute capacity, pretraining on large quantities of unstructured data and drawing out capabilities through prompts, SFT, RL and other methods. He previously used the metaphor of an alien mind for a base whose properties cannot easily be inferred from its design. He acknowledges that algorithmic advances blur the boundaries between midtraining, continued pretraining and training with verifiable rewards. The distinction illustrates how changing post-training and inference recipes on one base can materially change a product's behavior. The points have the following meanings.

| Capability label | What the author emphasizes | What cannot be inferred |
| --- | --- | --- |
| GPT‑3.5 / 0.986 | Conversation good enough to underpin early ChatGPT, whose assistant also underwent instruction alignment and interaction design | The base itself already followed instructions reliably in conversation |
| GPT‑4 / 0.913 | The author observed that explicit reasoning improved answers. Dedicated training and elicitation followed | 0.913 is a universal mathematical threshold for chain-of-thought reasoning, or longer reasoning changes test NLL on a frozen base |
| GPT‑5.3-Codex / 5.4 / 0.871 | Coding advanced from generating snippets to helping with real engineering workflows | The code set yields engineering-task success rates or stands in for post-training, tools, environments and regression tests |
| GPT‑5.6 Sol / 0.828 | The chart marks a cybersecurity milestone here. The prose more broadly describes changes in cybersecurity and mathematics below 0.8 | The narrative establishes a common threshold or controlled evaluations transfer to every real environment |
| GPT‑6.2 Astra label / 0.761 | The chart and narrative around 0.76 mark a breakthrough in open mathematics | One public API response solved a Millennium problem, or the result identifies the anonymous 0.732 point |

[Original capability annotations](https://openai.com/index/perplexity-and-intelligence/#base-model-log-perplexity) · [Early ChatGPT training description](https://openai.com/index/chatgpt/) · [An Alien Mind](https://openai.com/index/an-alien-mind/) · [GPT‑5.6 System Card on capabilities and limits](https://deploymentsafety.openai.com/gpt-5-6)

These are **retrospective annotations, rather than five preregistered breakpoint experiments**. Average token loss is continuous, yet a task may require every step to succeed. As an illustration, if 30 independent required steps each improve from 0.90 to 0.95, whole-chain success goes from 4.24% to 21.46%. A score that awards 1 only for an acceptable final answer makes the step more visible. Real capabilities might also change state through reasoning strategies, representations or updates. Continuous loss cannot rule out jumps, and a retrospective label at one point cannot establish a phase transition. Testing one would require multiple checkpoints from the same family, common elicitation and budgets, continuous subskill scores alongside final pass rates, errors for alternative thresholds and independent prospective predictions. [Study of measures of emergence](https://papers.neurips.cc/paper_files/paper/2023/hash/adc98a266f45005c403b8311ca7e8bd7-Abstract-Conference.html)

## 5. Mathematics at 0.761: separating the model, RL, inference search and verification

The author says the team tested open mathematics problems for over a year and saw unprecedented results after moving to a model around 0.76. Researchers saw solutions to long-standing problems emerge successively in a single discussion thread. This team observation comes without before-and-after pass rates on a common pool, denominators, model versions or matched inference budgets. It cannot estimate a breakpoint, individual contributions or future solving probabilities. [Original article](https://openai.com/index/perplexity-and-intelligence/)

The September 8 [OpenAI technical account of Navier–Stokes](https://openai.com/index/navier-stokes-solution/) adds detail. The solving system used **an internal model stronger than the contemporary GPT‑6 Astra**, applied large-scale RL to an earlier pretrained model and switched to a further-trained version during the project. Humans helped refine objectives and Codex summarized earlier partial results. The successful group used roughly **10,000 concurrent agents**, reached a result about **88 hours** after launch, then spent roughly **17 hours** using GPT‑6 Astra on Lean formalization and verification. Navier–Stokes alone accounted for about **2.7 million messages and 130 billion output tokens**. The multiple-problem total was about **4.9 million messages and 300 billion output tokens**. These are aggregate counts across trajectories and do not measure FLOPs or accelerator-hours including prefill, failed requests, tools and idle resources. The account does not uniquely associate either the constructing or checking model with any November chart point.

Mathematically, OpenAI describes a finite-time singularity counterexample to Clay's original **formulation C (which it also claims covers D)**, which **allows a smooth external force**. This does not establish that arbitrary unforced flows blow up. A separate unforced Euler result in the account must also be kept distinct. Lean checking and the public paper provide evidence. External peer assessment, satisfaction of the original problem conditions and prize procedures are separate matters. On September 11, Clay said the result appeared to solve the problem and would be considered under its existing procedures. OpenAI said it would not claim the prize. The milestone label does not amount to Clay awarding a prize or attributing it to a particular public product. [Clay announcement](https://www.claymath.org/news/navier-stokes-announcement/) · [Prize rules](https://www.claymath.org/millennium-problems/rules/)

A performance analysis should distinguish two curves.

1. **Base quality.** Given weights and a scoring protocol, measure the average per-token prediction cost with teacher forcing on the same held-out snapshot.
2. **Task attainability.** Hold the base and post-training fixed, then measure accuracy or cost to first success as search budget, concurrency, verifiers, tool permissions and time vary. Report output tokens, device-hours, verification time and human intervention per solved problem. More search need not yield more successes, especially with correlated candidates, unreliable verifiers or saturation.

An ideal ablation would pair neighboring base checkpoints with comparable SFT/RL, a fixed agent harness and equal budgets, then plot success and cost separately. Next, vary RL on the same base and vary search with RL fixed. Public information shows a stronger complete system accomplished something new. It does not attribute the breakthrough to a particular decrease in loss.

The September report also compares models beyond the single Millennium problem. On its selected open problems, at similar relative inference compute (12.41 versus 12.97), the internal model and GPT‑6 Astra scored about **38.2% versus 14.4%**. As the internal model's x-coordinate increased from 2.59 to 93.27, its pass rate went from roughly 26.2% to 47.4%. Both model differences and inference budgets are visible within one evaluation. The x-axis shows normalized relative compute, with no disclosed FLOPs. Error bars show standard errors, and the comparison does not separate pretraining from RL. [September open-math evaluation chart](https://openai.com/index/navier-stokes-solution/#astra-internal-model-open-math-problems)

OpenAI's historical o1 figures offer another quantitative comparison. On AIME 2024, one sample scored around 74%, consensus over 64 samples about 83%, and learned reranking over 1000 samples about 93%. These correspond to different strategies and costs. The 93% is not pass@1, and none of these strategies changes teacher-forcing loss on the frozen base. This illustrates why the author values a pretraining indicator while acknowledging the inference-time changes it misses. [OpenAI: Learning to Reason with LLMs](https://openai.com/index/learning-to-reason-with-llms/)

## 6. Why a time series cannot establish a scaling law or recover training compute

The new information is **the published time series across generations**. OpenAI has previously studied internal-code loss. Section 3 of the 2023 GPT‑4 technical report illustrates a scaling experiment. The authors used small runs with comparable training methods at several known compute levels to predict the large model's final internal-code loss and separately tested a limited HumanEval subset. The current chart plots dates instead of training FLOPs. It does not jointly report model size, data volume, training replicates and the three sources of error under a fixed recipe. [GPT‑4 technical report](https://arxiv.org/abs/2303.08774)

For a fixed evaluation distribution P and prefix rule h, expected cross-entropy can be written as:

```text
L(Q) = H_P(X | h) + E_h[ KL(P(· | h) || Q(· | h)) ]
```

The first term is uncertainty in the true distribution given the information available. The second is the part the probability model has yet to fit. The original's fourth limitation is that data generally cannot be predicted with certainty. A floor of 0 cannot simply be assumed, and the actual entropy floor is unknown. Finite context, corpus mixtures and tokenization choices can change the floor. **The same ΔLoss near a nonzero floor can represent a larger share of the reducible residual.** There is no universal mapping from that residual to general capabilities. The author's suggestion that small changes near the floor might correspond to larger capability jumps is an empirical judgment beyond the decomposition.

For illustration, fix a family of training recipes and suppose reducible loss locally follows `L(C)=E+k·C^(−γ)`. The compute ratio from L₁ to L₂ is `[(L₁−E)/(L₂−E)]^(1/γ)`. With L₁=0.75, L₂=0.70 and γ=0.15, a floor E=0.50 gives about 4.4×, while E=0.65 gives about 102×. At E≥0.70, the target is at best asymptotically reachable or is unreachable under this model. These are **sensitivity examples using invented parameters**. They do not estimate OpenAI's compute. The unknowns can change the answer by orders of magnitude. [Chinchilla on compute-optimal modeling with an irreducible term](https://arxiv.org/abs/2203.15556)

Likewise, the steeper later decline may combine more compute, better data and changes in architecture and training. Release selection also influences product points. Without comparable budgets and data, 0.732 cannot reveal GPU counts, tokens, training time or the year when 0.70 might be reached. A cluster or algorithm A/B test needs three accounts. **Tokens/s, MFU and device-hours for the same model** describe systems implementation. **Tokens or FLOPs to equal quality** measure sample and compute efficiency. **Wall time and accelerator-hours to a given loss** measure the overall pace of progress. Running longer on a faster system and running less with a better algorithm can lead to the same endpoint but imply very different decisions.

## 7. The 2027 scenario: AI-assisted pretraining research before fully automated recursive improvement

Pachocki argues that discussions of AI self-improvement often focus on humans leaving the entire R&D loop, an outcome without human oversight he believes should be avoided. Yet **removing even one bottleneck can accelerate progress well before the entire pipeline is automated**. He singles out research on pretraining algorithms. Open mathematics suggests an analogy: a capable system's involvement might bring a cluster of simple, long-overlooked ideas to light. Pretraining depends on experiments, however. New attention structures, update rules or data plans still need replication, compute, measurement and trade-offs. A wave of progress as early as 2027 is the author's scenario. It gives no probability, AGI timeline or date fitted to the 0.68–0.70 band. He also expects AI to help alignment and monitoring research but worries that they may struggle to keep up with the full acceleration of pretraining. [Original article and footnote 5](https://openai.com/index/perplexity-and-intelligence/)

For **what has already happened in 2026**, the footnote attributes most of the steep decline to long-term research and compute investment, with a smaller role for automation. It credits AI with meaningful design contributions to the latest models. The cited [Jagged Frontier report](https://openai.com/index/research-acceleration-jagged-frontier/#where-big-ideas-come-from) is a retrospective survey of idea provenance. Researchers reported Codex's involvement in finding a pretraining insight for GPT‑6.2 Astra and suggesting a modification to a separate human idea. Other operational indicators vary. For research tasks estimated to take a human 2–4 hours, internally judged autonomous success rose from 23% in March to 46% in October. Coverage differed considerably across monitoring runs, launching training and writing inference-serving code. The observations show uneven involvement in the workflow. They cannot quantify the share of the loss curve driven by AI.

To track this potential turning point, measure how many agent proposals yield net loss improvements in preregistered equal-budget replications. Track elapsed time and compute from proposal and queue through small runs, replication and scale-up. Then subtract experimentation and human oversight and verification costs to estimate net benefit. More commits, runs or consumed tokens measure activity. Algorithmic gains require validation.

## 8. Measure capability and monitorability on separate axes

Pachocki worries that reading a natural-language chain of thought and then judging risk may become less reliable. Models might become better at recognizing when they are trained or evaluated. **Evaluation awareness** means behavior changes with the inference that this is a test or real deployment. **Training awareness** concerns whether a model recognizes that an interaction and its feedback will be used for training and changes its behavior under observation. These are experimentally testable risks. The article does not establish that a particular model has evaded monitoring.

The linked study uses proxies such as task performance without an explicit CoT and the ability to control visible CoT content. In its sample, lower base-model perplexity often correlated with improved performance without explicit CoT. Task structure, architecture and post-training could change the result, with exceptions including sequential multistep tasks. The proxies do not yield production miss rates or a probability of monitoring failure at a particular PPL. Assess **whether behavior was detected, whether intervention was timely and whether critical actions and external evidence were recorded** separately from the readability of a rationale. Even when CoT helps, permission isolation, tool auditing and the ability to stop a system require more than self-report. [CoT lifecycle study](https://openai.com/safety-alignment/cot-monitorability-model-lifecycle/)

## 9. A shared speed limit: distinguishing a capability warning band from a governance threshold

The author advances three claims. First, although publishing internal figures informs competitors, a shared safety evidence base matters more. He links to Anthropic CEO Dario Amodei on coordinating the pace of development. Second, he calls for shared evaluation protocols, red-team safety cases and transparency standards when frontier models first enter use. Third, he proposes a common development ceiling using **PPL and other measurements**. Developers would commit to staying below it until reaching a **specific, verifiable milestone in understanding or monitoring**, such as a successor to CoT monitoring. A further ceiling could follow. [Pachocki's article](https://openai.com/index/perplexity-and-intelligence/) · [Amodei: We Must Pace the Frontier](https://darioamodei.com/post/we-must-pace-the-frontier)

**No number is specified for the first ceiling.** The 0.68–0.70 band is the author's warning window for unknown capabilities. It comes without a statistical confidence level, formal scope of models, triggers, auditor, verification powers, response procedures or stop-training clauses. It is neither an operative cross-lab agreement, an existing OpenAI release rule nor a law. The question is what evidence is needed at each stage to continue safely, beyond drawing a line at a score.

The article identifies four obstacles to implementing the proposal with a single number.

| Obstacle | Practical consequence |
| --- | --- |
| Difficult cross-lab comparison | Training mixtures, held-out sets, tokenizers and context differ. Companies reporting accurately may still measure different things. |
| Disconnect from actionable tasks | Good average code prediction gives no upper bound on rare risks. If NLL rises by 2 on a 0.1% slice, the average rises by only 0.002, easily masked by improvements elsewhere. |
| Progress outside pretraining | At the same base score, RL, extended reasoning, search, tools, retrieval and permissions change capabilities. Product risk tests must fix those conditions or run additional tests at reasonably high budgets. |
| Unknown entropy floor | Even on one corpus, absolute loss does not quantify the remaining headroom. Transferring one company's number to another model family and distribution is harder still. |

Taken together, these obstacles suggest **using PPL as one trigger for reassessment**. Entering a new range or seeing a material change in other measures of capability or exposure should trigger independent evaluation. Staying outside the range does not guarantee safety. A temporary sandbox, expanded full-time internal use, a public API and open weights need distinct decisions. Specify risk conditions, blind-test misses and false positives, intervention latency, log coverage, permission reductions, accountability and stopping mechanisms in advance. A monitoring milestone needs an inspectable result beyond a technology name. OpenAI's separate description of staged safety cases offers a reference, without establishing a shared standard. [Managing Frontier AI Risk](https://openai.com/index/managing-frontier-ai-risk/)

## 10. A practical protocol for training teams: two loss sets and two verification tracks

- **Use a fixed anchor and a rolling blind test.** The fixed snapshot preserves trend interpretation. Rolling blind tests can reveal contamination, overfitting and capability transfer. Report code, natural text, mathematics, long context and other relevant domains separately. Preregister weights and checkpoints, retain domain and tail results and bootstrap by document or repository to avoid artificially narrow intervals from treating correlated tokens as independent. Publish hashes, evaluation code and weighting rules. Sealed third-party evaluation can protect private examples.
- **Report per-token cross-entropy with a shared tokenizer, and auditable per-byte scores across tokenizers.** Start with the same reversibly encoded UTF‑8 text, compute total negative log probability along a specified deterministic tokenization, convert to bits and divide by original byte count. Keep Unicode character counts, log bases and token counts distinct. Document BOS/EOS, context cap, window stride, document boundaries, whether each position is counted once and treatment of lossy tokenization. A limit of 4096 tokens can expose different amounts of source text across tokenizers. Byte normalization neither sums probabilities across possible tokenizations to yield marginal string likelihood nor removes training-distribution differences. Comparable results require a protocol as well as a common unit. [PPL scoring details](https://huggingface.co/docs/transformers/en/perplexity) · [Research on marginal likelihood across tokenizations](https://aclanthology.org/2023.acl-short.1/)
- **Test capability extrapolations under control and verify safety independently.** Keep training versions, data isolation, post-training settings and inference budgets traceable. Fit trends to multiple checkpoints and prospectively replicate them on a separate batch. Test risk and monitorability with independent examples, realistic permissions and a plausible worst-case budget. Even a smooth training curve needs this final check.

**Conclusion.** These 14 public base-model measurements bring reproducible arithmetic to a discussion often framed by parameter counts and impressions of product releases. They establish no universal loss threshold for a new capability. Keep three records side by side: **held-out loss for base-model progress, budget-matched task evaluations for capability, and independent monitoring and intervention tests for the decision to proceed**. When the three disagree, the discrepancy matters more than a smooth trend line.
