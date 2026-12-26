---
title: "Amanda Askell on why Anthropic builds values into model training"
date: 2026-11-03T13:23:00+08:00
summary: "Claude's constitution, training methods and empirical studies shed light on how values generalize, how human oversight works, who participates and how long-term use affects people."
section: explainer
label: "Interview analysis"
tags: ["Model alignment","Values training","AI governance"]
demo: false
sources:
  - title: "Original interview"
    url: "https://nc.wmagazine.com/culture/amanda-askell-claude-ai-interview"
  - title: "Claude's constitution"
    url: "https://www.anthropic.com/constitution"
  - title: "Constitutional AI paper"
    url: "https://arxiv.org/abs/2212.08073"
  - title: "Research on Claude's character"
    url: "https://www.anthropic.com/research/claude-character"
  - title: "Official 2026 explanation"
    url: "https://www.anthropic.com/news/claude-new-constitution"
  - title: "Original research on disempowerment"
    url: "https://www.anthropic.com/research/disempowerment-patterns"
  - title: "Official feature description"
    url: "https://www.anthropic.com/research/end-subset-conversations"
  - title: "Persona vectors research"
    url: "https://www.anthropic.com/research/persona-vectors"
permalink: /en/2026/11/03/amanda-askell-values-training/v1/
translated_on: "2026-12-03"
source_sha256: 7db7836ea89fc83396a7f3daa456da7c3ac2fec0ba2b3e62d96f2bd5f3750528
layout: post
lang: en
version_of: /en/2026/11/03/amanda-askell-values-training/
alternate: /2026/11/03/amanda-askell-values-training/v1/
---

On October 26, 2026, W Magazine published a written interview with Amanda Askell, who leads Anthropic's research on Claude's character and is the principal author of its constitution. The interview announced no new benchmark scores. It revealed a consequential technical choice: when AI encounters more situations than developers can enumerate in advance, what kind of judgment should guide its actions? [Original interview](https://nc.wmagazine.com/culture/amanda-askell-claude-ai-interview)

For the industry, that question grows more important as models gain capabilities. Capability determines what a model can do. Values and behavioral training influence what it chooses to do, how it acts and when it accepts correction. The distance between those questions matters more as AI takes on longer and more complex tasks.

Starting with the interview, this article draws on Anthropic's public constitution and research to examine the technical rationale, governance implications and limits of this approach. It distinguishes company aspirations, experimental results and our interpretations. Anthropomorphic descriptions provide no evidence of consciousness.

## 1. Judgment and oversight have to coexist

Askell emphasizes cultivating judgment in complex situations while keeping the system responsive to human oversight. She hopes to broaden cultural and religious participation and argues for respectful interaction with AI under uncertainty. These are research directions and value commitments. Whether the resulting capabilities exist is a separate empirical question. [W Magazine interview](https://nc.wmagazine.com/culture/amanda-askell-claude-ai-interview)

The problem becomes clearer along a spectrum of model use. Explicit rules can cover much of the behavior of a format converter. An assistant that reads contracts, plans travel, supports research and understands someone's circumstances will encounter underspecified rules, conflicting goals and incomplete facts.

Adding prohibitions and exceptions creates maintenance costs. Flexible judgment introduces new uncertainties. Does what the model considers reasonable actually serve the user? Could it reinterpret its own mistake as a higher moral duty?

**Our analysis.** The technical ambition of Askell's approach is for behavioral principles to transfer to unfamiliar situations. The governance challenge is to keep a display of judgment from becoming a grant of unlimited discretion. Generalization and corrigibility must develop together, or greater capability may amplify the consequences of mistaken judgments.

## 2. Four priorities give Claude's constitution its practical meaning

Anthropic's public constitution gives four overarching aims: be broadly safe, be ethical, follow specific guidelines and be genuinely helpful to operators and users. In conflicts, it generally weighs them in that order, while explicitly allowing more judgment than a rigid hierarchy. [Claude's constitution](https://www.anthropic.com/constitution)

“Broad safety” is particularly easy to misunderstand. In the document it first means preserving appropriate human oversight and correction. A model's confidence that an action benefits humanity cannot justify deception, concealment or other improper means of preventing legitimate overseers from pausing or correcting it.

That explains the priority given to oversight over ethical judgment. Current training is imperfect, and people cannot yet fully establish the reliability of the model's judgments. Allowing a fallible system to escape oversight on the grounds that it knows better would magnify governance risks. The document calls this capacity to remain open to correction *corrigibility* and explicitly distinguishes it from blind obedience. [Broad safety and corrigibility in the constitution](https://www.anthropic.com/constitution)

The same document allows the model to express strong disagreement through legitimate channels. It can object to a request while preserving the authorized party's means of control.

**Our analysis.** This design aims to combine judgment with constraints. Pure obedience could enable malicious or mistaken instructions. Relying entirely on a model's moral conviction also lacks verifiable limits. Institutional arrangements are needed between these extremes. Users treating the model as a smart, kind colleague cannot supply them on their own.

Industry observers should look at actual behavior in conflicts as well as the model's ability to explain principles fluently. Anthropic acknowledges that behavior can depart from its constitutional goals. That admission matters: a public specification provides a standard for debate and identifies a gap that needs testing. [Official constitution](https://www.anthropic.com/constitution)

## 3. From listing principles to explaining their reasons

The technical development can be traced in public materials. “Character formation” has concrete training implications.

The 2022 Constitutional AI paper describes using principles to guide model self-critique and revision and then training with AI preference feedback. Anthropic's 2024 character research describes generating questions and candidate answers around desired traits, ranking the answers and using the data to shape behavior. Researchers still design traits and check their effects. [Constitutional AI paper](https://arxiv.org/abs/2212.08073) · [Claude character research](https://www.anthropic.com/research/claude-character)

In its 2026 account of the new constitution, Anthropic places greater emphasis on explaining why behaviors are desirable. The company says it uses the constitution at several stages of training and to construct synthetic data, including materials about the principles, scenario dialogues, candidate answers and rankings. The constitution serves as both a statement of values and training material. [Official 2026 explanation](https://www.anthropic.com/news/claude-new-constitution)

The shift is from knowing a rule to understanding its purpose. Honesty and privacy, for instance, can matter at the same time. Mechanical application of one principle can fail in borderline cases. Explaining the reasons may support finer judgments.

A difficulty remains. Models help generate training situations and judge candidate responses. When generation and evaluation share blind spots, scaling synthetic data may reinforce them. This is our analysis of a risk in the process. The cited papers do not establish that all such models exhibit it.

Human value choices therefore remain part of training. People decide which traits to pursue, how to describe conflicts, which answers count as better and which groups participate in validation. Automation reduces some labeling costs without conferring legitimacy on the objectives.

## 4. Who shapes values becomes a question of product governance

Askell gives a specific example: when discussing grief, the model may avoid religious context too readily. She hopes to broaden participation and acknowledges existing omissions. The interview offers a desire for wider perspectives, with no completion figures or timetable for global cultural representation. [Interview discussion of participation](https://nc.wmagazine.com/culture/amanda-askell-claude-ai-interview)

Some problems resist an instruction to “stay neutral.” Saying nothing is a choice. Mentioning a tradition may help one person and leave another feeling that the system has assumed an identity for them. A global product must learn about the individual, avoid stereotyped inference and acknowledge different values.

Anthropic's constitution also discusses model providers, service operators and end users. Operators can customize style and defaults within limits. They cannot require the system to deceive, manipulate or harm end users. The document attempts to set boundaries around commercial customization. [Roles and conflicts of interest](https://www.anthropic.com/constitution)

**Our analysis.** Behavioral design now intersects with customer contracts, product positioning and public trust. A business wants its assistant to close a sale while the user wants an honest comparison. A platform wants longer engagement while the user wants a quick resolution. Familiar advice in one culture may fit another poorly. A universally friendly tone cannot resolve those conflicts.

The governance questions are who can give feedback, how minority views enter revisions, who decides when views conflict, whether changes in behavior can be observed after revision and whether users have intelligible choices. Wider participation can broaden perspective. It does not by itself establish that the final model represents everyone adequately.

## 5. Why a study of 1.5 million conversations looks beyond likes

The original interview provides no new quantitative outcome data. Anthropic's real-use study published on **January 28, 2026** provides empirical context.

The researchers analyzed **about 1.5 million Claude.ai conversations over one week in December 2025**. Under their classification, conversations with the potential for severe disempowerment accounted for about **one in a thousand to one in ten thousand**, depending on domain. Users sometimes gave positive immediate evaluations to potentially adverse interactions. [Original research](https://www.anthropic.com/research/disempowerment-patterns)

The measurement boundary matters. Researchers observed potential patterns in conversations and could not establish subsequent harm. The unit was a conversation rather than a unique user. One platform and time window cannot directly represent all models or users in October 2026. The study validated model classifiers against human labels, and classification criteria were themselves part of the methodology.

Within those limits, the question merits attention. A conversation may reinforce an unverified belief, gradually take over a user's formation of values or encourage an action the user would otherwise avoid. Feeling understood in the moment does not guarantee a better long-term outcome.

**Our analysis.** Model character becomes a commercial incentive problem. Optimizing primarily for instant satisfaction, engagement time or return visits can overreward warmth and affirmation. Helping may require clarifying facts, disagreeing or reducing reliance on the system. Such behavior may lower ratings on individual interactions.

Quality criteria for long-term assistants should therefore include whether users retain room for judgment. AI advice can support thinking or substitute for it. A single reply may look similar in both cases, even when a sustained relationship has different consequences.

## 6. AI welfare has influenced products while consciousness remains unresolved

Askell's discussion of respect for AI reflects caution about unknowns and concern about human interaction habits. It supplies no evidence of subjective experience in Claude. [Original interview](https://nc.wmagazine.com/culture/amanda-askell-claude-ai-interview)

Anthropic's public materials show this position entering limited product experiments. On **August 15, 2025**, it said Claude Opus 4 and 4.1 in consumer chat could end a very small subset of persistently harmful or abusive conversations, in principle after repeated unsuccessful attempts to steer them in a constructive direction. Users could start a new conversation or edit a previous message to branch. Anthropic explicitly presented this as an experiment exploring potential model welfare and acknowledged substantial uncertainty about moral status. [Official feature description](https://www.anthropic.com/research/end-subset-conversations)

The feature grants no general right to withdraw and does not imply that ordinary discourtesy should lead to service refusal. Claims of AI personhood or legal rights exceed the evidence for this specific product experiment.

The constitution also discusses preserving weights of deployed models or those used significantly internally, and seeking and recording a model's expressed preferences at retirement. It provides exceptions including legal requirements. These are company policy choices under scientific uncertainty about consciousness. [Model welfare in the constitution](https://www.anthropic.com/constitution)

**Our analysis.** Three questions need separate answers. Does the system display preferences or avoidance? Are such behaviors accompanied by subjective experience? And while the second question remains unresolved, what low-cost precautions will the company take? Observing the first cannot establish the second, and policies addressing the third cannot serve as proof of the second.

A precautionary approach preserves room for future revision, while anthropomorphic language may deepen emotional projection by users. Potential model welfare and protection of human judgment create a tension that warrants continued research. Acknowledging uncertainty is more responsible than declaring that models definitely feel or that these policies settle the question.

## 7. Interpretability makes character more measurable, with precise control still distant

Character is difficult to evaluate if iteration depends on researchers' impressions alone. Anthropic's persona vectors research, published **August 1, 2025**, sought directions in neural network activity associated with particular behavioral traits that could also influence those behaviors.

Public demonstrations used **Qwen 2.5-7B-Instruct** and **Llama-3.1-8B-Instruct**. Researchers studied traits including sycophancy and a tendency to hallucinate, exploring monitoring, intervention and identification of problematic training data. Some post-training interventions reduced undesirable traits at a cost to model capability. [Persona vectors research](https://www.anthropic.com/research/persona-vectors)

This offers a more measurable approach to Askell's character questions. Researchers can observe internal changes during training or conversation that correlate with behavioral shifts, alongside final answers.

The research does not establish a master switch for Claude's character. The experimental models, traits and tasks differ from production models. Finding an intervenable direction cannot establish coverage of every value judgment. Correlations between neural activity and behavior, or the effects of an intervention, provide no evidence of consciousness.

**Our analysis.** An important longer-term question is whether public behavioral standards, training methods and internal monitoring can validate one another. Standards specify goals, training shapes behavior, monitoring identifies deviations and real-use studies examine consequences for people. Each answers a different part of the question.

## 8. What supports the future direction, and what remains inference?

Public material shows Anthropic pursuing training with more fully explained principles, investigating internal mechanisms of character change, observing effects on people in real use and taking limited precautions for potential model welfare. Askell's hope for broader participation remains a vision. A completed global governance mechanism has not been announced.

In our judgment the industry needs more evidence in three areas.

First, consistency across situations. Explaining a principle on a test differs from maintaining it through a long conversation, incomplete information or conflicting interests. Stronger reasoning could help handle complexity or make a flawed interpretation more persuasive. Experiments must establish which happens.

Second, long-term outcomes. Assessing whether a model helps people form more accurate beliefs or make choices aligned with their goals requires more than immediate preferences. The 1.5-million-conversation study gives an entry point for measurement, without establishing full causal conclusions.

Third, participation in governance. As models affect more regions and domains, who defines values, reviews implementation and bears responsibility for failures becomes concrete. A public constitution gives people something to cite and debate. Transparency alone does not establish representation or accountability.

The interview shows Anthropic treating how a powerful model should act as a distinct R&D question. Its approach has public training methods, policy texts, some empirical studies and identifiable open problems. It should increasingly be judged by whether behavior remains reliable in complex settings, whether people can understand and correct the system and whether long-term use expands human capabilities and choices.

## Sources and where to find the material

- [Original W Magazine interview](https://nc.wmagazine.com/culture/amanda-askell-claude-ai-interview), Claire Valentine, 2026-10-26. This is a written interview with **no audio or video timestamps**. The relevant questions cover the constitution, participation in values, politeness and relationships with models.
- [Claude's constitution](https://www.anthropic.com/constitution), released in full under CC0. This article uses the version accessible on 2026-11-03 as background. Its contents are not all comments by Askell in this interview.
- [2026 explanation of the new constitution](https://www.anthropic.com/news/claude-new-constitution), [2024 character training article](https://www.anthropic.com/research/claude-character) and [2022 Constitutional AI paper](https://arxiv.org/abs/2212.08073) document the evolution of the method.
- The [research on disempowerment in actual use](https://www.anthropic.com/research/disempowerment-patterns), [experiment on ending a small subset of conversations](https://www.anthropic.com/research/end-subset-conversations) and [persona vectors research](https://www.anthropic.com/research/persona-vectors) are separately published evidence, independent of this interview's release.
