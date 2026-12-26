---
title: "Why sharper problem solvers still write harder prose: language compression, post-training, and chatting with Fable and Opus"
date: 2026-11-10T19:00:00+08:00
summary: "Frontier models more often adopt syntactic structures linked to higher reading effort, and a length-penalty experiment confirms that post-training can shift grammatical choices. Training objectives and product configuration drive readability far more than parameter count. Drawing on preference tuning, human comprehension studies, and Claude system cards, this piece separates capability, clarity, and conversational feel."
last_modified_at: "2026-12-22"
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
permalink: /en/2026/11/10/ai-language-comprehension/
translated_on: "2026-12-22"
source_sha256: "a6cc9d8ac98aacce7b3cd06b581aa360c2f60775cf9b212cd6f0c6a7e434fb71"
---

## Separate three questions first

Stronger problem solving, harder prose, and stiff conversation often get lumped together, though each has its own causes.

*Why is AI-generated language so hard to understand?* puts two solid pieces of evidence on the table: some frontier models favor compressed phrasing that pushes parsing work onto the reader, and in a controlled small-model experiment, a length penalty in the training objective shifts grammatical choices.

Turning that into a rule that bigger models always write worse leaves key causal links missing. Using it to explain why Fable 5.2 feels less natural to chat with than Opus 5.5 also requires lining up model versions, evaluation metrics, and settings first.

Reading across the available research, three judgments stand out:

- **The phenomenon holds:** AI text drifts away from common human syntax, word combinations, and information structure. Higher leaderboard scores do not automatically buy clearer communication.
- **Post-training has partial causal evidence:** It acts alongside instruction data, reward functions, register, context, system prompts, and product settings to shape final prose.
- **Objective mismatch drives the gap:** The evidence points to training goals drifting away from communication goals. Parameter count raises capability ceilings; it dictates little about writing style.

This analysis draws on the October 21, 2026 arXiv v1 preprint (CC BY 4.0) and product documentation published through November 10, 2026.

## 1. What the main paper actually measures

Thomas Hikaru Clark, Matias B. Martin, and Kyle Mahowald skipped sentence length as a shortcut for readability and tracked six linguistic features tied to reading effort in psycholinguistics.

| Linguistic feature | Extra reading burden | Contextual boundary |
|---|---|---|
| Rare phrases, higher n-gram perplexity | Harder to anticipate what comes next; readers must re-parse word pairings | New terms or unusual combinations can be completely accurate |
| Longer syntactic dependency distance | Earlier material sits in memory until later words resolve the relation | Long sentences read smoothly when clearly structured |
| Object relative clauses with an omitted relativizer | Fewer words leave fewer syntactic parsing cues | Selective omission keeps prose brisk |
| Stacks of three or more nouns | Readers must infer how the nouns relate to one another | Standard technical compounds earn their place |
| Nouns used as verbs | Readers infer an unfamiliar action sense on the fly | Established noun-to-verb uses follow normal usage |
| Inanimate subjects with verbs normally taking animate agents | Readers resolve personification, metonymy, or semantic friction | Familiar personifications and tool subjects rarely slow reading |

These six metrics serve as text-side proxies for comprehension difficulty, tracking shifts in the distribution of effort-linked features. Pinning down a percentage-point drop in comprehension or extra seconds spent reading requires direct human tests—comprehension quizzes, reading times, or eye-tracking.

### Data and controls go beyond cherry-picked awkward replies

The authors evaluated 14 models, spanning proprietary frontier systems, Kimi K2.5, GLM 5, and Llama and OLMo checkpoints across training stages. Coverage varied across three settings: 12 models for chat, 9 for coding-agent tasks, and 14 for argumentative essays.

Sonnet 4.6 played a simulated user in chat across 10 starting topics, usually capped at 12 turns. Coding tasks spanned 5 public repositories. Essays used 7 PERSUADE prompts with 70 essays per model. Base models struggle with multi-turn chat and tool workflows, so they appeared only in essays. Each setting was analyzed on its own terms, totaling 120 chats, 1,428 responses, 45 coding sessions, 980 model essays, and 2,934 student essays.

Two controls anchored the comparison:

1. **Human corpora in comparable registers:** Subtitles for chat, StackExchange for coding discussions, student essays for argumentative writing, plus Wikipedia as reference.
2. **Round-trip translation:** NLLB-200 translated each English sentence into Japanese and back into English, producing a more conventional syntactic rendering of roughly the same content.

Round-trip translation is a sharp control: when a clearer, more familiar phrasing conveys the same point, compression in the original output becomes harder to blame entirely on technical complexity. Translation also nudges nuance, register, and word choice toward common forms, making it a strong syntactic baseline rather than a human editing gold standard.

### Results: clear directional trend, wide version and setting gaps

Compared with their round-trip translations, most frontier models leaned more heavily on rare word combinations, certain verb uses, and omitted relativizers. Noun stacking and dependency length moved the same way in chat and code. Essays shifted far less, with several metrics diverging.

Two findings deserve close attention:

- Across OLMo Base, Instruct, and Think, several departures widened markedly. Training stage and objective clearly leave their mark, though pinning each change on a specific algorithm takes finer ablations.
- **Opus 5.5 scored lower than Opus 5 on 19 of 21 setting-by-metric comparisons, with nonoverlapping 95% confidence intervals on 8.** Newer generations can move back toward clearer prose.

Appendix B.4 includes a detail easy to miss in the abstract: noun-to-verb uses and inanimate subjects were not scored on human corpora in chat and code, and the n-gram reference corpora doubled as the human corpora in those two settings, so no human baseline was plotted there. Read the findings model by model, setting by setting, and metric by metric.

All experiments used English only, across limited topics and repositories, with no multiple-comparison adjustment. Chinese modifier chains and noun stacks make a handy engineering analogy, but the paper measures English.

Source: [main paper §3 and Appendices A and B](https://arxiv.org/html/2610.29162v1).

## 2. The causal experiment: rewarding token savings rewrites grammar

Seeing tight prose in reasoning models leaves the cause open—correlation alone cannot convict reinforcement learning. The authors added a controlled intervention.

Starting from Qwen2.5-1.5B-Instruct, they used GRPO to train the model to express structured events in English. Each event permitted a correct long phrasing and a correct short one. Sweeping length penalty and KL regularization tested whether the model shifted toward short forms and whether that habit transferred to untrained constructions.

Both options earned full correctness credit, isolating how a token-saving incentive steers grammatical choices once accuracy is locked.

The result was blunt: stronger length penalties drove higher short-form preference. With KL regularization turned off, any positive length penalty pushed both trained *that*-omission constructions above 98% short-form preference. Closely related untrained *that* structures shifted as well. Far transfer stayed narrow: among four distant construction types, it appeared only on possessives without KL regularization.

That nails down a concrete mechanism: post-training can bake compression habits straight into syntax simply by rewarding fewer tokens, with zero explicit style instructions. How much length penalty each frontier lab uses, how often RLVR triggers the same pattern in production, where short forms genuinely read better, and whether Fable 5.2 reflects this mechanism all require recipe-level ablations and controlled evaluations. Because KL regularization visibly tempered the shift, final prose hinges on the mix of reward, constraints, data, training volume, and base distribution—far more than a binary switch for whether RL was used.

Source: [main paper §4 and Appendix C](https://arxiv.org/html/2610.29162v1).

## 3. Why long answers and overly dense prose coexist

Hard-to-read AI output rarely suffers from too few words. A reply can pile up headings, disclaimers, and closing summaries while jamming unexplained new nouns into its single crucial sentence.

In engineering practice, track three separate quantities:

- **Total length:** Words or tokens across the whole reply.
- **Local density:** Concepts packed into one sentence and relationships left implicit.
- **Reading cost:** Total time spent locating the conclusion, parsing links, filling in background, and verifying conditions.

Seen this way, RLHF favoring longer answers and other training pressures compressing syntax fit together cleanly: they act at different stages or different layers of the same response. Slapping a hard word cap on top pushes the model toward more abbreviations, noun strings, and skipped steps.

Consider a technical example I wrote to illustrate the structure:

> Compressed: Cache-miss-rate-driven cross-domain communication growth may increase request tail latency.

Unpacked:

> When the cache misses more often, communication across domains increases. That extra communication may make the slowest requests take longer, raising tail latency.

Both versions encode the exact same illustrative causal chain ("rising miss rate → more communication → possible increase in tail latency"). The second adds no operational advice; it just breaks up the nesting and defines tail latency. For teammates steeped in the system, the compressed line scans fine. For someone ramping up, the unpacked version saves effort. Good density matches what the reader already knows—stripping density blindly just creates bloat.

## 4. Why "larger models write harder prose" fails to hold up

Testing a scaling law requires holding training data, post-training recipe, and inference settings fixed within one family while varying only parameter count. The main paper leaves that control out, and several closed models keep their sizes secret, making size rankings unworkable.

The paper also cites Oh and Schuler's finding that probability distributions from larger models fit human reading times more poorly ([Oh and Schuler, TACL 2023](https://aclanthology.org/2023.tacl-1.20/)). That asks how accurately a model predicts human cognition, a related but distinct measurement from how hard its own generated prose is to read.

Base models sit closer to human corpora on certain statistics, yet shipping one directly backfires: base models trail post-trained models sharply on instruction following, role stability, and task completion, giving up capability and controllability.

A tighter working hypothesis is that scale expands expressive and reasoning capacity while post-training and product objectives aim it. When rewards fixate on verifiable accuracy, preference scores, or speed, reading effort gets pushed to the margins. Same-base ablations and human studies are the right way to test that hypothesis further.

## 5. Related research breaks any simple link between capability and density

### Instruction training alone shifts register

Reinhart and colleagues (*Do LLMs write like humans?*) compared Llama 3 base and instruct variants alongside the GPT-4o family. Instruct models used present-participial clauses roughly 2–5 times as often as human text and nominalizations about 1.5–2 times as often; base models stayed closer to human statistics. Within the same family, 8B and 70B models wrote in similar styles—nearly a tenfold size jump with little stylistic divergence.

This fills in the other half of the picture: register drift already consolidates during instruction tuning, well before the latest reasoning models. Those metrics capture statistical style across a bundle of data and optimization steps; separating RLHF from specific data mixes requires opening the tuning pipeline. [Original paper, 2025 v2](https://arxiv.org/html/2410.16107v2)

### Preference optimization rewards verbosity—post-training pulls both ways

Park and colleagues (ACL 2024) dissected length bias in DPO and introduced length regularization that holds or improves quality once length is controlled. Preference scores readily soak up surface cues like length and formatting. That pairs cleanly with the main paper's compression hypothesis: one objective rewards longer overall answers while another squeezes per-step tokens, producing prose that rambles globally yet crowds locally. [Paper and abstract](https://aclanthology.org/2024.findings-acl.297/)

### A human comprehension counterexample: AI can make science clearer

Markowitz used GPT-4 to simplify scientific abstracts for *PNAS Nexus*. According to the 2024 public abstract, Study 3 found that readers understood and retold the science better from simplified GPT versions than from the denser PNAS originals. Change the prompt and target audience, and AI readability can beat the human source text. That result tracks GPT-4 on abstract simplification; performance on newer models and tasks calls for fresh testing. [2024 abstract](https://pubmed.ncbi.nlm.nih.gov/39290437/)

### Smoother prose can strip out boundaries

Peters and Chin-Yee (2025, public abstract in *Royal Society Open Science*) compared original scientific papers with LLM summaries. Models dropped scope limits and generalized past the underlying studies. Directly against human summaries, the odds ratio for broad generalizations hit 4.85 (95% interval 3.06–7.70). Odds ratios compare odds, so reading that as "4.85 times the error probability" distorts the metric, and the study covers scientific summarization specifically.

Still, it sets a hard guardrail for rewriting: preserve conditions, target populations, and scope of evidence. Turning "observed in this experiment" into "true in general" reads effortlessly while misleading readers faster. [Public abstract, Royal Society Open Science](https://pubmed.ncbi.nlm.nih.gov/40309181/)

### Conversational feel needs accommodation—and restraint

An EACL 2026 study (public abstract) across 16 models and 3 dialogue corpora found that models converge toward conversational style, sometimes harder than humans do. Instruct and larger models generally converged less than their base or smaller counterparts. Accommodation shifts systematically, and imitation has a sweet spot—clinging too tightly feels forced. [Original abstract](https://aclanthology.org/2026.eacl-long.34/)

Laid side by side, these five lines of work sketch a multifactor model: training reshapes style, rewards drift away from comprehension, prompts and audience goals reshape clarity, and fluency has to be measured right next to factual fidelity.

## 6. Direct evidence on Fable 5.2 and Opus 5.5

Start by matching versions: the main paper tested Fable 5, leaving Fable 5.2 outside its benchmarks.

The closest direct signal comes from the official Fable/Mythos 5.2 System Card published November 9, 2026. In §6.4.7 and Figure 6.4.7.A's automated behavioral audit, Mythos 5.2 scored 6.45 on warmth versus 6.66 for Opus 5.5, while Mythos 5.2 scored higher on intellectual depth and lower on condescending tone. That profile looks like a trade-off across traits, nowhere near an across-the-board personality drop.

Keep three framing facts attached to those numbers: the chart labels Mythos 5.2; Fable and Mythos share one underlying model under different safeguard configurations; and the scores come from an automated behavioral audit. They flag warmth as worth testing directly, and settling real user experience on specific tasks still calls for a double-blind human chat preference study.

The official Fable 5.2 prompting guide adds a practical clue: rigid writing rules fragment prose, while `effort` mainly steers thinking and tool use with minimal effect on response length. When debugging chat quality, I would vary model, prompt, and interaction settings separately—turning the reasoning-effort knob alone leaves prose style largely untouched.

Sources: [system card, pages 119–121](https://assets.claude.com/27d60918d218125e7504bc7354c4b4626ec56b11.pdf#page=119), [official prompting guide](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5-2).

## 7. Breaking conversational feel into four scorecards

Here is the evaluation framework I recommend for turning vague chat impressions into four measurable dimensions:

| Dimension | Real outcome to measure | Unreliable substitute |
|---|---|---|
| Content correctness | Accurate facts, reasoning, code tests, and conditions | Smooth prose or user liking |
| Comprehensibility | Post-reading quiz scores, retelling accuracy, reading time, misunderstanding rate | Word count, vocabulary difficulty, or model self-rating alone |
| Conversational fit | Answers the question, adapts to user knowledge, retains needed context | Generic enthusiasm or formulaic empathy |
| Interaction efficiency | Total task time, clarification turns, reading and waiting time | First-token latency or tokens/s |

To compare Fable 5.2 and Opus 5.5 fairly without bloating scope, I would run a compact, interpretable study:

1. Cover four task types—technical explanations, design discussions, everyday Q&A, and corrective follow-ups—pairing novice and experienced readers in each.
2. Lock tasks, context, tool outputs, and system prompt; log exact model IDs and `effort`; split new sessions from long sessions.
3. Run both natural-length and roughly length-matched comparisons: the first captures live product feel, while the second strips out length confounding.
4. Hide model names, randomize order, collect independent human ratings, and include comprehension questions. Asking only which reply reads nicer misses whether readers actually understood it.
5. Score warmth, clarity, accuracy, initiative, and appropriateness of detail separately, reporting distributions and confidence intervals so trade-offs stay visible.
6. Ablate prompts across default instructions, a few clarity targets, and hard length rules. Gaps appearing under only one prompt point first to model–prompt interaction.

That study characterizes outputs and product behavior. Tracing differences back to a specific post-training change takes checkpoints from multiple training stages on the same base or recipe ablations—materials external researchers rarely get for closed models.

## 8. What training and products should optimize

Hoping clearer writing rides along automatically with higher task scores leaves too much to chance. I favor treating communication quality as an explicit target.

**Training.** Build multiple versions of the same content tuned to different densities and reader backgrounds, grading directly on reader comprehension rather than brevity or superficial completeness. Linguistic proxies work well as anomaly monitors; wiring them in as hard rewards punishes legitimate jargon, helpful omissions, and crisp phrasing alongside bad habits.

**Evaluation.** Pair human comprehension tasks with correctness checks. Watch three regressions closely: whether tightening drops conditions, whether casual phrasing warps accuracy, and whether accommodating the user suppresses necessary corrections. Clarity and sycophancy pull in opposite directions.

**Product.** Separate internal reasoning from human-facing delivery. Let the system keep dense working state inside, then reorganize background, conclusions, and next steps on the way out. That final rewrite must verify facts, numbers, and qualifications—smoother prose hides bugs effortlessly.

**Prompting.** Replace stacks of "be concise" and per-sentence word limits with who the reader is, what they already know, and what they need to do. A testable starting point: answer first, then give reasons; briefly define new terms on first use; name the actor, action, and conditions; avoid packing multiple new concepts into invented nouns; keep essential qualifications up front and push secondary details later. Expect variance across models, and benchmark on real tasks before locking the prompt.

From a systems perspective, optimize **total cost to complete the task accurately**—inference compute, waiting, reading, clarification turns, and rework from misunderstandings. Saving a few dozen output tokens while making an engineer burn extra minutes parsing the answer is a bad trade.

## Conclusion

The paper's strongest contribution is turning "AI-sounding" and "hard to read" into measurable linguistic phenomena and demonstrating that training objectives directly reshape grammatical preferences.

Post-training can push models away from clear communication or pull them back. Opus 5.5's improvement over Opus 5 in the paper, paired with the system card's divergence between intellectual depth and warmth, underscores one plain engineering fact: **problem-solving ability, clarity, and conversational feel are three separate optimization targets. Measure each on its own—parameter count and leaderboard rank cover none of them.**
