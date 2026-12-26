---
title: "Why do better problem solvers still write hard-to-read answers? Language compression, post-training, and conversation with Fable and Opus"
date: 2026-11-10T19:00:00+08:00
summary: "Frontier models favor some structures associated with reading difficulty. A length-penalty experiment shows that post-training can change those preferences, but model size does not dictate readability. Linguistics, preference training, human comprehension studies and Claude system cards help distinguish capability, clarity and conversational quality."
section: explainer
label: "Research and post-training"
tags: ["Post-training", "Readability", "RLHF", "RLVR", "Human-computer interaction", "Claude"]
demo: false
sources:
  - title: "Why is AI-generated language so hard to understand? v1"
    url: "https://arxiv.org/html/2610.29162v1"
  - title: "Claude Fable 5.2 & Mythos 5.2 System Card (2026-11-09)"
    url: "https://assets.claude.com/27d60918d218125e7504bc7354c4b4626ec56b11.pdf"
  - title: "Prompting Claude Fable 5.2"
    url: "https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5-2"
  - title: "Do LLMs write like humans? (2025 v2)"
    url: "https://arxiv.org/html/2410.16107v2"
  - title: "Disentangling Length from Quality in Direct Preference Optimization (ACL 2024)"
    url: "https://aclanthology.org/2024.findings-acl.297/"
  - title: "Why Does Surprisal From Larger Transformer-Based Language Models Provide a Poorer Fit to Human Reading Times? (TACL 2023)"
    url: "https://aclanthology.org/2023.tacl-1.20/"
  - title: "From complexity to clarity (PNAS Nexus 2024, abstract)"
    url: "https://pubmed.ncbi.nlm.nih.gov/39290437/"
  - title: "Generalization bias in large language model summarization of scientific research (2025, abstract)"
    url: "https://pubmed.ncbi.nlm.nih.gov/40309181/"
  - title: "Do language models accommodate their users? (EACL 2026)"
    url: "https://aclanthology.org/2026.eacl-long.34/"
permalink: /en/2026/11/10/ai-language-comprehension/v1/
translated_on: "2026-12-03"
source_sha256: 32553bf6cd7a03f770e128edf61eb37fcd0a434f255fa8825454a95f961bd73b
layout: post
lang: en
version_of: /en/2026/11/10/ai-language-comprehension/
alternate: /2026/11/10/ai-language-comprehension/v1/
---

## Separate three questions first

A model can get better at solving problems, produce harder prose and feel less natural in conversation at the same time. These are different outcomes and need not share a cause.

*Why is AI-generated language so hard to understand?* provides evidence that **some frontier models favor expressions that compress information, potentially leaving more interpretive work to the reader**. A controlled experiment on a small model also shows that a length penalty in the training objective can alter grammatical choices.

A claim that adding parameters inevitably makes language harder to understand exceeds the evidence. Using the paper to explain why someone might find Fable 5.2 a poorer conversationalist than Opus 5.5 also requires accounting for model versions, evaluation metrics and the causal chain.

Our assessment:

- **There is evidence for the phenomenon.** AI text can depart from common human usage in syntax, word combinations and information structure. A rise on a capability leaderboard need not improve communication.
- **Post-training is a plausible contributor with some causal evidence.** Instruction data, reward functions, register, context, system prompts and product settings all affect language.
- **Size is not an established causal explanation.** The evidence better describes a gap between training objectives and communication goals than a monotonic law of parameter count.

We use the October 21, 2026 v1 of the arXiv preprint and checked the product materials on November 10, 2026. This is an original interpretation. The main paper is licensed CC BY 4.0. Below we distinguish the authors' experiments, vendor evaluations and our analysis. We did not retrain models or reproduce the experiments.

## 1. What the main paper measures

Thomas Hikaru Clark, Matias B. Martin and Kyle Mahowald went beyond using sentence length as a stand-in for difficulty. They selected features that psycholinguistic research associates with reading effort.

| Feature | Potential extra cost to the reader | Unwarranted inference |
|---|---|---|
| Rare phrases, higher n-gram perplexity | The next expression is harder to anticipate, requiring reinterpretation of the combination | New terms or unusual combinations must be wrong |
| Longer syntactic dependencies | Earlier material must stay in memory until the relationship resolves | Long sentences are necessarily difficult |
| Object relative clauses with an omitted relativizer | Fewer words also mean fewer parsing cues | Every omission is bad writing |
| Stacks of three or more nouns | The reader must infer how the nouns relate | Technical nouns should be removed |
| Using a noun as a verb | An unfamiliar action sense has to be inferred on the fly | Established noun-to-verb uses are ungrammatical |
| Inanimate subjects with verbs that typically take animate agents | The reader must resolve personification, metonymy or a semantic mismatch | All inanimate subjects are hard to read |

These metrics are theoretically motivated **proxies for comprehension difficulty**. The study did not ask human readers to read all model responses and directly measure accuracy, time or eye movements. It demonstrates changes in the distribution of difficulty-related features. It does not quantify a percentage-point loss of user comprehension for a given model.

### Data and controls go beyond a few awkward excerpts

The authors studied 14 models, including proprietary frontier models, Kimi K2.5, GLM 5 and Llama and OLMo at different training stages. The three settings were chat, coding-agent tasks and argumentative essays. Coverage differed: 12 models for chat, 9 for code and 14 for essays.

A simulated user drove conversations from 10 starting topics, usually capped at 12 turns. Coding tasks covered 5 public repositories. Essays used 7 PERSUADE prompts and 70 essays per model. Base models could not naturally follow the same chat and tool workflows, so appeared only in the essay comparison. The settings are not symmetric experimental replications. The samples totaled 120 chats, 1,428 responses, 45 coding sessions, 980 model essays and 2,934 student essays. Sonnet 4.6 played the simulated user.

The paper uses two controls:

1. **Human corpora of roughly comparable register.** Subtitles for chat, StackExchange for coding conversations, student essays for argumentative writing, plus Wikipedia for reference.
2. **Round-trip translation.** NLLB-200 translated each English sentence into Japanese and back into English, providing a different rendering of approximately the same content for syntax comparisons.

The second control is clever. If the same point can be expressed in a more familiar, more easily parsed form, the original compression cannot be attributed entirely to technical complexity. But translation can shift nuance, register and wording and tends toward familiar formulations. It neither perfectly preserves semantics nor supplies a human editing gold standard.

### A general trend with substantial differences across versions and settings

The main paper reports that most frontier models used more rare combinations, certain verb uses and omitted relativizers than their round-trip translations. Noun stacking and dependency length pointed in a similar direction in chat and code. Essay changes were smaller, and some metrics moved in different directions.

Two results are particularly informative:

- Across OLMo Base, Instruct and Think, some departures grew markedly. The order implicates training stages and objectives, without isolating a single algorithm as the cause of every change.
- **Opus 5.5 scored lower than Opus 5 on 19 of 21 setting-by-metric comparisons, with nonoverlapping 95% confidence intervals on 8.** A newer generation need not become harder to understand.

Appendix B.4 adds a detail easy to miss in the abstract. Noun-to-verb uses and inanimate subjects were not scored on human corpora in chat and code. Their n-gram reference corpora also served as the human corpora, so corresponding human baselines were not plotted. The evidence does not show that every model significantly exceeds humans on every metric in every setting.

The experiments covered English only, with limited topics and repositories and no multiple-comparison adjustment across the many comparisons. Chinese modifier chains and noun stacks may be useful analogies. The paper did not measure them.

Source: [main paper §3 and Appendices A and B](https://arxiv.org/html/2610.29162v1).

## 2. The causal experiment: rewarding token savings changes grammar

Observing compressed language in reasoning models cannot by itself establish that reinforcement learning causes difficulty. The paper therefore adds a controlled intervention.

Starting from Qwen2.5-1.5B-Instruct, the authors used GRPO to train a model to describe structured events in English. Each event allowed a correct long and short expression. They varied length penalties and KL regularization, testing whether the model favored the short form and whether the preference transferred to untrained constructions.

The experiment did not reward ill-formed sentences. Both formulations satisfied the task's correctness requirement, isolating how an additional incentive to use fewer tokens changed the choice.

Stronger length penalties increased preference for short forms. Without KL regularization, any positive length penalty pushed short-form preference above 98% for both trained constructions involving omission of *that*. The preference transferred to similar, untrained *that* constructions. **Far transfer was limited: among four distant construction types, it appeared only for possessives without KL regularization.**

This supports a specific claim: **post-training can encode a preference for token efficiency into grammatical choices without explicitly asking for a different style**. It does not establish that:

- Every frontier model uses the same length penalty.
- RLVR inherently produces this language.
- The short construction is harder than its long counterpart in every context.
- This mechanism explains the perceived difference with Fable 5.2.

KL regularization moderated the changes. Style therefore depends on the combination of reward, constraints, data, training volume and initial model distribution, beyond whether reinforcement learning was used at all.

Source: [main paper §4 and Appendix C](https://arxiv.org/html/2610.29162v1).

## 3. Long answers can still be too densely packed

Difficult AI writing need not be short. An answer can have abundant headings, disclaimers and closing summaries while cramming its critical sentence with undefined nouns.

Distinguish at least three quantities:

- **Total length:** words or tokens in the full answer.
- **Local density:** concepts per sentence and how many relationships the writer leaves implicit.
- **Reading cost:** total time spent finding the conclusion, parsing relationships, supplying missing background and checking conditions.

A preference for long answers under RLHF is therefore compatible with grammatical compression under other training pressures. These may arise at different training stages or act at different levels of the same output. A hard word cap can leave more abbreviations, noun strings and missing steps.

Here is our own technical example, separate from the paper:

> Compressed: Cache-miss-rate-driven cross-domain communication growth may increase request tail latency.

The same content can be unpacked:

> When the cache misses more often, communication across domains increases. That extra communication may make the slowest requests take longer, increasing tail latency.

This is an illustrative causal scenario, not a measured law for all cache systems. Both versions preserve “rising miss rate → more communication → possible increase in tail latency.” The second separates the relationships and explains a term without adding an operational recommendation. The compressed form may suit colleagues who share the context. The expanded form is usually safer for newcomers. **The right density depends on what the reader already knows.**

## 4. Why the paper cannot conclude that larger models are harder to read

First, the paper does not vary only parameter count within one family while holding the data, post-training recipe and inference configuration fixed. Several closed models do not disclose sizes, ruling out reliable ranking by parameter count.

Second, a related finding cited in the background is that probability distributions from larger models may predict human reading times less well. That asks how well a model acts as a **predictor of human cognition**. The difficulty of sentences it produces as a **writer** is a related but distinct question. [Oh and Schuler, TACL 2023](https://aclanthology.org/2023.tacl-1.20/)

Third, a base model's closeness to human corpora on some statistics does not automatically make it a better chat product. A base model may struggle to follow instructions, maintain a role or finish a task. A direct product recommendation would ignore costs in capability and controllability.

A more plausible hypothesis is that scale expands expressive and reasoning capacity, while post-training and product objectives determine what those capabilities optimize. If the system optimizes only verifiable correctness, preference score or speed, reader effort may get less attention. Same-base ablations and human experiments are needed before treating that explanation as a general law.

## 5. Related research does not point uniformly toward less readable, more capable models

### Investigate the register change from instruction training

In *Do LLMs write like humans?*, Reinhart and colleagues compared Llama 3 base and instruction variants and the GPT-4o family. Instruction models used present-participial clauses about 2–5 times as often as humans and nominalizations about 1.5–2 times as often. Base models were closer to human text on these statistics. The 8B and 70B models in the same family had similar styles. That scale difference did not produce radically different prose.

This complements the main paper. Divergence extends beyond the latest reasoning models and also involves convergence on a register after instruction training. These statistics describe style rather than human comprehension scores. Instruction tuning includes multiple data and optimization steps, preventing precise attribution to RLHF or a particular reward term. [Original paper, 2025 v2](https://arxiv.org/html/2410.16107v2)

### Preference optimization can reward verbosity

Park and colleagues' ACL 2024 paper directly examines length bias in DPO and proposes length regularization that maintains or improves quality after controlling length. Preference scores can absorb surface features such as length and format. This fits the compression hypothesis: one objective rewards longer answers while another rewards token efficiency in individual reasoning steps, potentially producing long answers with locally crowded prose. [Paper and abstract](https://aclanthology.org/2024.findings-acl.297/)

### A human comprehension experiment finds that AI can clarify science

In a PNAS Nexus study, Markowitz used GPT-4 to simplify scientific abstracts. In Study 3, readers of the simplified GPT abstracts better understood and retold the science than readers of more complex PNAS abstracts. This counters the idea that AI text is inherently hard to understand and suggests that task instructions and audience goals can materially change results.

It is not a general result about current reasoning models or a guarantee that all AI abstracts are accurate. We verified the direction of the experiment from the public abstract. We did not reproduce it as part of this model comparison. [2024 abstract](https://pubmed.ncbi.nlm.nih.gov/39290437/)

### More fluent can also be less accurate

Peters and Chin-Yee's 2025 study of original scientific texts and LLM summaries found that models can omit scope limits and generalize beyond the research. In a direct comparison with human summaries, the odds ratio for broad generalizations was 4.85 (95% interval 3.06–7.70). **An odds ratio does not mean “4.85 times the probability of an error.”** Nor can it characterize Fable 5.2.

The finding constrains any rewriting strategy: preserve conditions, populations and the scope of the evidence. Changing “observed in this experiment” into a universal statement may read smoothly while misleading the reader. [Public abstract, Royal Society Open Science](https://pubmed.ncbi.nlm.nih.gov/40309181/)

### Natural conversation includes accommodation, with limits

An EACL 2026 study across 16 models and 3 dialogue corpora found that models converge on conversational style, sometimes more strongly than humans. Instruction models and larger models generally showed weaker convergence than their corresponding base or smaller models. This reveals systematic differences in accommodation, without establishing that more convergence makes better conversation. Excessive imitation can also be inappropriate. [Original abstract](https://aclanthology.org/2026.eacl-long.34/)

Together these findings support a multifactor explanation. **Training changes style, rewards may diverge from comprehension, prompts and audience can change outcomes, and fluency and fidelity must both be tested.** They do not jointly establish a law of parameter count.

## 6. Direct evidence for Fable 5.2 and Opus 5.5

The main paper studied **Fable 5, not Fable 5.2**. Transferring its ranking to 5.2 would extrapolate across versions.

The official Fable/Mythos 5.2 system card published November 9, 2026 provides a related signal on conversational feel. In the automated behavioral audit in §6.4.7 and Figure 6.4.7.A, Mythos 5.2's warmth score was 6.45 against 6.66 for Opus 5.5. Mythos also scored higher on intellectual depth and lower on condescending tone. **This looks like a trade-off across dimensions, rather than an across-the-board deterioration in personality.**

Keep three qualifications. The figure labels Mythos 5.2. Fable and Mythos are different safeguard configurations of the same underlying model. The scores come from an automated behavioral audit, not a double-blind human chat preference experiment with Fable 5.2 and Opus 5.5. They motivate measuring differences in warmth, but cannot establish a particular user's experience on a particular task or reveal the training recipe.

The official Fable 5.2 prompting guide also says that rigid writing rules can fragment prose. Effort primarily affects thinking and tool use and does not substantially change response length. An investigation of conversational quality should therefore vary model, prompt and interaction settings separately, beyond changing reasoning effort.

Sources: [system card, pages 119–121](https://assets.claude.com/27d60918d218125e7504bc7354c4b4626ec56b11.pdf#page=119), [official prompting guide](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5-2).

## 7. Measuring conversational quality takes at least four scorecards

This is our proposed evaluation framework. The papers above did not conduct this experiment.

| Dimension | Outcome to measure | Inadequate substitute |
|---|---|---|
| Content correctness | Accurate facts, reasoning, code tests and conditions | Natural prose or user approval |
| Comprehensibility | Post-reading answers, retelling accuracy, reading time, misunderstanding rate | Word count, vocabulary difficulty or model self-rating alone |
| Conversational fit | Addresses the question, adapts to user knowledge, retains needed context | Generic enthusiasm or formulaic empathy |
| Interaction efficiency | Total task time, clarification turns, reading and waiting time | First-token latency or tokens/s |

For a fair, small and interpretable comparison of Fable 5.2 and Opus 5.5:

1. Choose technical explanations, design discussions, everyday questions and corrective follow-ups. Include both novice and knowledgeable readers in each category.
2. Fix tasks, context, tool results and system prompt. Record exact model ID and effort. Analyze new and long sessions separately.
3. Compare both natural response lengths and approximately matched lengths. The former captures the product experience. The latter reduces length confounding.
4. Hide model names, randomize order, have human readers score independently and ask comprehension questions. Preference alone is insufficient.
5. Score warmth, clarity, accuracy, initiative and appropriateness of detail separately. Report distributions and confidence intervals beyond a single aggregate.
6. Test the default prompt, a few clarity requirements and hard length rules separately. If a gap appears under only one prompt, investigate the model–prompt interaction first.

This still evaluates outputs and product behavior only. Identifying the post-training change responsible requires checkpoints from different training stages on the same base or ablations of the recipe. Outside researchers usually lack these for closed models.

## 8. What training and products should optimize

We favor optimizing communication quality as a separate objective instead of expecting it to follow automatically from task capability.

**Training.** Express the same content at different densities for different reader backgrounds and evaluate whether readers understand it correctly. Rewarding brevity or the appearance of completeness alone misses that outcome. Linguistic proxies can detect anomalies, but using them as hard rewards risks penalizing technical terms, effective omissions and vivid expressions alike.

**Evaluation.** Combine human comprehension tasks with correctness. Check whether shortening drops a condition, conversational phrasing distorts meaning, or accommodation suppresses necessary corrections. Comprehensibility is distinct from pleasing the reader.

**Product.** Separate internal model reasoning from delivery to people. A system can retain dense working state internally and reorganize background, conclusions and next steps for the user. The last rewrite still needs to check facts, values and qualifications, or smoother language can conceal errors.

**Prompting.** Specify who the readers are, what they know and what they need to do instead of piling up rules about concision and sentence length. One testable starting point is to answer directly, then give reasons, define a new term briefly on first use, name the actor, action and conditions, avoid packing new concepts into an invented noun, and put secondary details after necessary qualifications. This is a starting point for testing, with no guarantee across models.

From a systems perspective, optimize the **total cost of completing a task correctly**. Count inference, waiting, reading, clarification and rework caused by misunderstanding. Saving a few dozen output tokens at the cost of minutes of human interpretation can be a poor trade.

## Conclusion

The paper's main contribution is to break “AI-sounding” and “hard to understand” into linguistic phenomena we can study, and to show that training objectives can change grammatical preferences. It does not establish that large models have become less intelligent.

Post-training can move a model further from good communication or bring it closer. Opus 5.5's improvement over Opus 5 in the main paper, and the system card's divergence between capability and warmth, reinforce the point: **problem-solving ability, clarity and conversational experience are distinct optimization targets. Measure each separately. Parameter count and leaderboard rank cannot stand in for them.**
