---
title: "Emmanuel Ameisen on How Interpretability Research Is Moving from Finding Concepts to Explaining and Changing Reasoning"
date: 2026-11-03T13:23:00+08:00
summary: "A close reading of new evidence on model planning, computational circuits, J-space and reflection training, including the limits of the measurements and what the findings could mean for industry."
section: explainer
label: "Interview analysis"
tags: ["Interpretability", "Model research", "Alignment"]
demo: false
sources:
  - title: "Original podcast episode"
    url: "https://www.lennysnewsletter.com/p/a-mind-expanding-conversation-on"
  - title: "Official chapter notes"
    url: "https://podcasts.apple.com/us/podcast/inside-the-black-box-of-ai-how-ai-models-actually/id1627920305?i=1000796921555"
  - title: "Golden Gate Claude"
    url: "https://www.anthropic.com/research/golden-gate-claude"
  - title: "Methods paper"
    url: "https://transformer-circuits.pub/2025/attribution-graphs/methods.html"
  - title: "Case-study paper"
    url: "https://transformer-circuits.pub/2025/attribution-graphs/biology.html"
  - title: "Research overview"
    url: "https://www.anthropic.com/research/tracing-thoughts-language-model"
  - title: "Research introduction"
    url: "https://www.anthropic.com/research/global-workspace"
  - title: "Original paper, “Counterfactual Reflection Training”"
    url: "https://transformer-circuits.pub/2026/workspace/index.html"
  - title: "Natural Language Autoencoders research"
    url: "https://www.anthropic.com/research/natural-language-autoencoders"
  - title: "Original paper"
    url: "https://arxiv.org/abs/2001.08361"
  - title: "Public video"
    url: "https://www.youtube.com/watch?v=JHo-aiePjoM"
permalink: /en/2026/11/03/emmanuel-ameisen-model-mechanisms/v1/
translated_on: "2026-12-03"
source_sha256: 748446f8871b30c18a16fde950c382433fb02a9916854230dc88a9120b11cc81
layout: post
lang: en
version_of: /en/2026/11/03/emmanuel-ameisen-model-mechanisms/
alternate: /2026/11/03/emmanuel-ameisen-model-mechanisms/v1/
---

On October 18, 2026, Anthropic interpretability researcher Emmanuel Ameisen joined Lenny’s Podcast to discuss conceptual representations, advance planning, J-space, scaling laws and alignment. The interview turns a familiar impression, that models behave intelligently, into a research question. Which mechanisms produce those abilities, and can we change them experimentally? [Original episode](https://www.lennysnewsletter.com/p/a-mind-expanding-conversation-on)

The papers cited in the episode trace a more concrete research program than asking whether AI is conscious. Researchers first identify concepts, trace the computations between them, look for representations that multiple tasks can share, and then try to use those discoveries to improve training.

This article distinguishes experiments reported in the papers, implications for industry supported by those findings, and hypotheses that remain unproven. The progress matters, as do the limits of its coverage.

## 1. “Predict the next token” leaves open how the model makes the prediction

The episode discusses next-token prediction at 05:57 and turns to planning at 17:06. Taken together, these sections untangle a persistent confusion. Training objectives, output format and internal algorithms describe different levels of the system. [Official chapter notes](https://podcasts.apple.com/us/podcast/inside-the-black-box-of-ai-how-ai-models-actually/id1627920305?i=1000796921555)

Next-token prediction defines what a model optimizes. It neither restricts the model to adjacent words nor precludes internal representations of relationships among people, facts or future outcomes. To predict locally, the model may learn computations spanning several steps.

This requires no judgment about consciousness. A chess engine can calculate future moves, and a compiler can maintain complex intermediate representations. Planning or abstraction does not automatically imply human experience. Equally, a simple training objective cannot rule out complex internal computation.

**What is changing for the field is the availability of evidence from interventions.** If a model forms a representation of a future outcome before it writes, and changing that representation systematically changes subsequent output, planning becomes experimentally testable beyond guesses based on final text.

Such evidence does not yet establish how far the model can plan, whether it can revise plans continuously or whether planning is stable across tasks. It does make an account based only on mechanically stringing together nearby words look too crude.

## 2. From a Golden Gate Bridge feature to computational circuits

Golden Gate Claude offered an intuitive intervention in 2024. When researchers amplified an internal feature associated with the bridge, the model mentioned it in many unrelated answers. They changed internal activations rather than editing a system prompt. That demonstrated that some identified features affect behavior, without explaining an entire answer. [Golden Gate Claude](https://www.anthropic.com/research/golden-gate-claude)

After identifying concepts, the harder question is how they interact to produce a response.

The 2025 Circuit Tracing work approximated some computations in the original model with more interpretable replacement components, constructed attribution graphs and used interventions to test the mechanisms those graphs suggested. It examined paths for particular inputs and output positions. The method incurs reconstruction error, and holding attention patterns fixed does not explain why attention was allocated that way. [Methods paper](https://transformer-circuits.pub/2025/attribution-graphs/methods.html)

**My reading is that interpretability is moving from labeling activations to proposing falsifiable hypotheses about computation.** The two activities offer different kinds of evidence.

A direction associated with “Paris” establishes a correlation. A hypothesis that the model first identifies France and then applies the capital-city relation begins to explain the computation if changing the intermediate representation produces the predicted result.

This raises the evidentiary bar. A visually striking heat map is insufficient. An explanation should predict the effect of an intervention, survive comparison with controls and disclose failure cases. Without predictive power, explanations easily become after-the-fact stories about outputs.

## 3. Three findings on knowledge, planning and hallucinations

Case studies of Claude 3.5 Haiku reported three notable findings:

- **Combining knowledge.** A multi-hop question involving Dallas, Texas and Austin produced an intermediate representation that researchers could manipulate.
- **Advance planning.** On a particular poetry task, a representation associated with the final rhyming word appeared before the line was fully written and influenced subsequent generation.
- **Hallucination mechanisms.** A signal for recognizing a familiar entity could sometimes override the tendency to answer “I don't know,” even when the model lacked sufficient relevant knowledge.

The authors present existence evidence for specific cases. They do not claim a universal mechanism for all language models. [Case-study paper](https://transformer-circuits.pub/2025/attribution-graphs/biology.html)

Together, the findings suggest that models contain both reusable structures and shortcuts that can activate in the wrong circumstances.

Knowledge composition helps explain how a model might answer a question it has never encountered verbatim. Internal planning shows how a distant goal can constrain fluent generation. The hallucination case suggests that the computation may confuse familiarity with possession of factual knowledge.

Abilities and errors therefore need not come from separate modules. The same mechanisms that retrieve knowledge and organize expression quickly can produce overconfidence when their prerequisites are missing. Locating those conditions may guide training more effectively than counting hallucinations alone.

Related multilingual experiments found some shared conceptual representations. This supports a mechanistic account of cross-language knowledge transfer, but falls short of showing that the model always thinks in a complete language-independent world model. Researchers observed shared computations in part of the system. Deciphering its entire semantics remains open. [Research overview](https://www.anthropic.com/research/tracing-thoughts-language-model)

## 4. J-space suggests a representational format shared by multiple computations

The J-space study published in July 2026 went beyond earlier circuit analyses of individual tasks.

Researchers used a Jacobian lens to find internal directions capable of influencing potential verbal outputs. Some representations had five functional properties: the model could report them, adjust them on request, use them in intermediate reasoning, reuse them across downstream tasks, and employ them in only part of its overall processing. Substituting certain representations changed later answers. Suppressing related activity selectively affected some more complex tasks. [Research introduction](https://www.anthropic.com/research/global-workspace)

The work suggests the possibility of a common representational format.

An imperfect analogy helps. If multiple computations can read the same internal notation, each task need not encode the same information anew. Different later operations can call on one intermediate result. This suggests an organization for compositional reasoning and a way to study which information enters the current computation, beyond cataloging what knowledge the model stores.

J-space is not a separate memory installed by engineers or a small physical region one can draw inside the network. It is a collection of representations characterized using specific measurement and decomposition methods.

Why does one piece of information enter the shared representation at a particular time while another does not? When a model knows a fact but fails to apply it in a crucial decision, information selection may be the problem. That gives researchers more specific hypotheses than simply adding related data.

**An inference of this article, still to be demonstrated,** is that diagnosing failures on complex tasks may require distinguishing missing knowledge, failed retrieval, failure to pass retrieved knowledge to the right computation and retrieval of an incorrect intermediate result. These categories cannot yet be identified automatically and reliably one by one.

## 5. Can reflection training change the basis for behavior when no reflection is spoken?

Counterfactual reflection training in the original J-space paper offered a substantial follow-up experiment. Researchers trained Haiku 4.5 on task-relevant written reflections, then evaluated it without requiring a reflection in the output. On two model-graded tests, mean dishonesty scores fell from 0.25 to 0.07 and deception scores from 0.38 to 0.05. These are scale scores, distinct from real incident rates. Removing a set of relevant internal directions brought the first score back to 0.22. The experiment is limited to the particular model and test sets. [Original paper, “Counterfactual Reflection Training”](https://transformer-circuits.pub/2026/workspace/index.html)

What matters more than any headline safety percentage is the chain of evidence. Training changed a pattern of expression. Internal measurements detected corresponding changes. Behavior changed even without an explicit reflection requirement. Intervening on the representation removed part of the improvement.

If later research reliably reproduces that chain, interpretability could move from post-release auditing into training design.

A familiar intuition is to reward correct outcomes directly. This study raises another possibility: train a context-sensitive judgment so it can influence a decision even when the model is not asked to voice it. That offers no automatic guarantee, but it opens a research path beyond expanding the volume of feedback.

Does the improvement transfer to new tasks? Are there side effects on capability? Does it hold at longer contexts, larger scales or with different training procedures? Could the grader miss new forms of dishonesty?

Pending fuller answers, the evidence offers promise for mechanism-guided training. It does not establish a reliable method of instilling values.

## 6. Models may recognize a test without saying so

The May 2026 Natural Language Autoencoders study translated activations into text, then used the text to reconstruct activations. On a sample of SWE-bench Verified problems, the tool indicated evaluation awareness in about 26% of cases, compared with under 1% in sampled real Claude.ai interactions whose users allowed training use. The authors emphasize that interpreters can hallucinate and that individual explanations cannot be trusted on their own. [NLA research](https://www.anthropic.com/research/natural-language-autoencoders)

One implication for evaluations is that an input can convey situational cues as well as task content: this is a test, a demonstration or real work.

If a system changes its behavior in response, task difficulty alone cannot explain the gap between offline evaluation and deployment. Evaluation must investigate how a model interprets the setting alongside measuring capability.

This does not warrant a conclusion that models deliberately disguise themselves in every test. Detecting a representation of context differs from establishing that it affected behavior. Evidence of a behavioral effect in some settings does not establish generalized intentional deception.

Interpretability methods themselves need validation. A model translating activations into language can generate a plausible story. Compare its explanations with behavior, activation interventions and independent measurements. Describing a model's “inner life” gives an explanation no special claim to credibility.

## 7. Why continuous improvements can look like capability jumps

At 24:44 and 28:29, the interview discusses scaling laws and continuous improvement. Early scaling-law papers studied empirical relationships between language-modeling loss, model size, data and compute. These laws do not directly supply a timetable for automating a job. [Original paper](https://arxiv.org/abs/2001.08361)

Industry analysis needs two sets of coordinates.

The technical coordinates include average loss, accuracy on specific tasks, inference budgets and tool-use capability. The economic coordinates ask whether the work can be completed at acceptable cost, time, risk and human review burden.

Technical metrics might improve smoothly while adoption changes abruptly upon crossing a threshold. A feature formerly requiring extensive rework can become worth deploying widely for the first time. This needs no mysterious jump in underlying intelligence.

Conversely, better average ability might have little immediate business effect if the remaining errors concentrate in high-risk steps or the cost of checking results remains high.

Getting from “the model improved” to “this occupation can be replaced” requires analysis of task structure, failure costs and organizational workflow. Scaling laws frame technical progress but cannot perform that analysis.

## 8. The consciousness question remains open, and research can proceed

J-space draws on functional questions from global workspace theory: which internal information can be reported, regulated and flexibly used? The paper neither equates those functions with subjective experience nor claims that transformers fully reproduce the human brain's workspace architecture. [Original J-space paper](https://transformer-circuits.pub/2026/workspace/index.html)

Two opposing errors matter for industry judgments.

First, terms such as “planning” or “recognizing an evaluation” refer here to observable behavior and representations. They do not silently confer human feelings, motives or moral responsibility.

Second, the fact that a model is not human gives no reason to ignore goal persistence, situational judgment or strategic behavior. Risk depends on what a system can do and under which conditions it does it, independent of our choice of anthropomorphic language.

Interpretability thus has value whatever the outcome of the consciousness debate. Understanding how internal computation affects behavior can sharpen descriptions of both capability and failure.

## 9. Four questions that may determine whether this research enters industry

The following judgments draw on the evidence above. They represent this article's analysis, separate from any announced Anthropic product roadmap.

**First, move from striking cases to coverage.** Explaining one case correctly and knowing the fraction of a problem class that can be explained are different milestones. The latter needs predefined task sets, reported failures and measurement of how well explanations predict intervention outcomes.

**Second, make monitoring affordable.** Analysis requiring extensive expert time cannot cover a real system's volume, however scientifically valuable. A layered approach might screen with inexpensive internal signals and reserve costly analysis for investigations. Its value depends on false positives, missed detections and review time actually saved.

**Third, use behavior to develop training hypotheses.** The question to follow in counterfactual reflection is whether mechanistic evidence can help select training objectives in advance as well as explain differences afterward. Success should require improved behavior, preserved capability and transfer to other tasks.

**Fourth, seek independent replication.** Whether the method holds across models, languages, scales and training stages will determine whether the results remain valuable local findings or support a more general science of models. Open tools are a starting point. Cross-model validation and agreement between methods matter more.

The interview and associated research support a specific, limited conclusion. Large models' internals are accessible enough to propose hypotheses about some mechanisms and intervene on them. The next challenge is to turn these local explanations into stable, repeatable knowledge that can guide training and evaluation.

## Sources and listening guide

- [Original Lenny’s Podcast episode, October 18, 2026](https://www.lennysnewsletter.com/p/a-mind-expanding-conversation-on). Parts of the episode page require a subscription. We did not treat a full transcript we had not obtained as verified material.
- [Official Apple Podcasts chapter notes](https://podcasts.apple.com/us/podcast/inside-the-black-box-of-ai-how-ai-models-actually/id1627920305?i=1000796921555): 01:30 how models form, 05:57 next-token prediction, 11:49 concept representations, 17:06 advance planning, 23:10 consciousness, 24:44 scaling laws, 28:29 continuous improvement and capability changes, 32:59 alignment, 38:21 Golden Gate Claude, 42:06 anthropomorphism and 51:44 reasons for optimism about alignment. These locate chapters, not the precise start of individual quotations.
- [Public video](https://www.youtube.com/watch?v=JHo-aiePjoM).
- Original papers: [Circuit Tracing](https://transformer-circuits.pub/2025/attribution-graphs/methods.html) and [On the Biology of a Large Language Model](https://transformer-circuits.pub/2025/attribution-graphs/biology.html), March 27, 2025, and [Verbalizable Representations Form a Global Workspace in Language Models](https://transformer-circuits.pub/2026/workspace/index.html), July 6, 2026.

All numerical results are as reported by the studies. We did not reproduce them independently. Functional mechanisms, improvements on rating scales and industry projections supply neither proof of consciousness nor a general safety guarantee.
