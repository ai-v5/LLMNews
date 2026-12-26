---
title: "Amanda Askell interview: why Anthropic builds values into training"
date: 2026-11-03T13:23:00+08:00
summary: "Claude's constitution, evolving training pipeline and empirical studies show how Anthropic approaches value generalization, human oversight, cultural participation and long-term user impact."
last_modified_at: "2026-12-22"
section: explainer
label: "Interview analysis"
tags: ["Model alignment", "Values training", "AI governance"]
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
permalink: /en/2026/11/03/amanda-askell-values-training/
translated_on: "2026-12-22"
source_sha256: "c3dc8e9e6a3dceabdfd129e9ea8659d93c52c90e2df7ee9e94bfe197643e8806"
---

Anthropic now treats "how a capable model should act" as a standalone R&D track. On October 26, 2026, W Magazine published a written interview with Amanda Askell, who leads Claude character research and is the principal author of Claude's constitution. The piece carried no new benchmark scores, yet it surfaced a core engineering tradeoff: once real-world tasks outgrow any list of hard-coded rules, what should guide the model's judgment? [Original interview](https://nc.wmagazine.com/culture/amanda-askell-claude-ai-interview)

The question gets sharper as capability climbs. Capability decides what a model can do. Values and behavioral training shape what it chooses to do, how it acts and when it accepts correction. The longer and messier the task chain, the more the gap between the two drives real-world reliability.

Below, I read the interview alongside Anthropic's public constitution, papers and product notes. I separate stated company positions, published experiments and engineering judgment to map the technical foundation, governance ledger and open problems.

## 1. The core signal: judgment and corrigibility have to ship together

Askell lays out four clear priorities: build judgment for complex situations, stay responsive to human oversight, broaden cultural and religious participation and follow respectful norms when interacting with AI under uncertainty. In engineering terms, those are research directions and stated commitments. Actual capability has to be judged separately through evals and production behavior. [W Magazine interview](https://nc.wmagazine.com/culture/amanda-askell-claude-ai-interview)

An everyday contrast makes the gap obvious. Explicit rules handle most of what a format converter does. An assistant that reads contracts, books travel, supports research and advises on personal situations constantly runs into missing rules, colliding goals and incomplete facts.

Both options carry a bill. Keep piling on bans and exceptions and maintenance costs blow up. Grant flexible judgment and new risks show up: does what the model calls "reasonable" actually serve the user? Could it reframe its own mistake as a higher moral duty?

The ambition here is to generalize behavioral principles to situations never seen in training. The hard part is keeping the boundary intact: even when a model looks thoughtful, final discretion stays with humans. Generalization and corrigibility have to advance in lockstep, or every jump in capability amplifies the cost of a bad call.

## 2. Claude's constitution puts oversight first

Anthropic's public constitution lists four overarching aims: be broadly safe, be ethical, follow specific guidelines and be genuinely helpful to operators and users. In a conflict, they generally weigh in that order, though the text leaves room for contextual judgment rather than enforcing a rigid cascade. [Claude's constitution](https://www.anthropic.com/constitution)

"Broad safety" is the easiest term to misread. In the document, it starts with preserving appropriate human oversight and correction. Even if the model believes an action benefits humanity, it cannot use deception, concealment or other improper means to block legitimate overseers from pausing or correcting it.

Putting oversight ahead of ethical judgment follows straightforward engineering logic: training is still imperfect, and humans lack reliable proof that the model's value judgments hold up. Letting a fallible system step outside oversight because it thinks it "knows better" multiplies governance risk. The constitution calls this property *corrigibility* and explicitly separates it from blind obedience. [Broad safety and corrigibility in the constitution](https://www.anthropic.com/constitution)

At the same time, the constitution lets the model voice strong disagreement through legitimate channels. Put plainly: it can push back on a request, while control stays with the authorized party.

I favor this "judgment plus constraints" layout. Pure obedience lets bad or malicious instructions walk right in. Pure moral conviction strips away verifiable limits. The middle ground needs institutional guardrails. Treating the model as a smart, kind colleague will not solve governance.

When evaluating these systems, watch actual choices in conflict scenarios instead of getting swayed by fluent explanations of the rules. Anthropic itself notes that behavior can drift from constitutional goals. That candor helps: a public spec sets a concrete standard for debate and highlights the gap that testing has to measure. [Official constitution](https://www.anthropic.com/constitution)

## 3. Training shifted from rule lists to explaining the reasoning

"Character formation" sounds abstract until you trace the training pipeline across public papers.

The 2022 Constitutional AI paper used written principles to guide self-critique and revision, followed by training on AI preference feedback. Anthropic's 2024 character research pushed this further: generate questions and candidate answers around target traits, rank them and feed the rankings back into training. Researchers still design the traits and check the results. [Constitutional AI paper](https://arxiv.org/abs/2212.08073) · [Claude character research](https://www.anthropic.com/research/claude-character)

By the 2026 constitution announcement, the emphasis moved to explaining why desired behaviors make sense. Anthropic reports using the constitution across multiple training stages to synthesize materials about the principles, scenario dialogues, candidate answers and rankings. It now doubles as a value statement and a training data source. [Official 2026 explanation](https://www.anthropic.com/news/claude-new-constitution)

The goal is moving from reciting rules to grasping their purpose. Honesty and privacy show up together all the time, and mechanical execution of a single rule breaks fast at the edges. Explaining the underlying reasons gives the model a better shot at finer tradeoffs.

Still, the pipeline carries a structural risk: the model both generates training scenarios and grades candidate answers. If generation and evaluation share the same blind spots, scaling synthetic data can lock those blind spots in deeper. That is my risk inference about the workflow; the cited papers do not show every model in this family hitting it.

Human value choices stay right in the loop. People decide which traits matter, how to frame conflicts, which answers count as better and which groups run validation. Automation trims some annotation cost, while humans remain responsible for the legitimacy of the goals.

## 4. Who defines values is already a product governance question

Askell offers a concrete example: when talking about grief, the model may steer clear of religious context too aggressively. She says she wants wider participation and admits current gaps. Right now, what is public is that intent, with no global cultural coverage metrics or delivery timeline. [Interview discussion of participation](https://nc.wmagazine.com/culture/amanda-askell-claude-ai-interview)

That example bursts a comfortable myth: "staying neutral" does not avoid taking a stance. Saying nothing is itself a choice. Bringing up a specific tradition may comfort one user while making another feel pigeonholed. A global product has to juggle three jobs at once: read individual context, avoid stereotyped assumptions and acknowledge diverse values.

The constitution also maps a three-way relationship across model provider, service operator and end user. Operators can adjust style and defaults within bounds, while being barred from making the system deceive, manipulate or harm end users. That puts an explicit fence around commercial customization. [Roles and conflicts of interest](https://www.anthropic.com/constitution)

In real products, behavioral design collides directly with enterprise contracts, positioning and public trust. A business wants its assistant to close a sale while the user wants an honest comparison. A platform wants longer sessions while the user wants a quick answer. Advice that sounds normal in one culture misfits another. A uniformly polite tone papers over none of those conflicts.

The governance questions that actually bite are concrete: who can submit feedback, how minority views enter the revision queue, who breaks ties in a dispute, whether behavior visibly shifts after updates and whether users get clear controls. Inviting diverse contributors widens the input pool; real representation still has to be verified through that loop.

## 5. 1.5 million conversations show why likes miss long-term harm

The interview offers no new quantitative outcomes, though Anthropic's real-use study published January 28, 2026 provides empirical context.

The study examined roughly 1.5 million Claude.ai conversations from one week in December 2025. Under its classification method, conversations showing the potential for severe disempowerment ran at about one in a thousand to one in ten thousand across domains. Users also sometimes gave high immediate ratings to potentially harmful interactions. [Original research](https://www.anthropic.com/research/disempowerment-patterns)

Start with the scope of those numbers: the sample covers conversation snippets from a single platform over one week in December 2025, using individual conversations as the unit of analysis to flag potential risk patterns. Labeling relied on model classifiers validated against human annotations. Downstream real-world harm, unique-user metrics and distributions across all models and populations in October 2026 all require separate tracking.

Even at that rate, 1.5 million conversations a week is big enough that product teams should take it seriously. A chat can harden an unverified belief, gradually take over a user's value decisions or nudge someone into an action they would otherwise skip. Feeling understood in the moment does not automatically lead to a better long-term outcome.

At that point, model character turns into a business incentive problem. Optimize mainly for instant satisfaction, session length or return visits and the system naturally overrewards warmth and affirmation. Real help sometimes means correcting facts, pushing back or lowering a user's reliance on the tool—moves that easily hurt single-turn scores.

I would add one quality metric for long-term assistants: whether users keep room for independent judgment. The real divide is between supporting thinking and replacing it. One reply can look nearly identical either way; across an ongoing relationship, the outcomes diverge.

## 6. AI welfare has reached product experiments, while consciousness stays open

Askell's case for respecting AI stems from caution under uncertainty and attention to human interaction habits. That is a claim about interaction norms, distinct from saying Claude has subjective experience. [Original interview](https://nc.wmagazine.com/culture/amanda-askell-claude-ai-interview)

Public notes show that stance entering narrow product tests. On August 15, 2025, Anthropic announced that Claude Opus 4 and 4.1 in consumer chat can end a very small subset of persistently harmful or abusive conversations, in principle after repeated failed attempts to steer them back toward constructive use. Users can still open a new chat or edit an earlier message to branch. The announcement framed it explicitly as an experiment exploring potential model welfare and acknowledged deep uncertainty about moral status. [Official feature description](https://www.anthropic.com/research/end-subset-conversations)

Keep the scope clear: this is a narrow policy for extreme, sustained abuse where users can restart or branch at any time, leaving ordinary rudeness under normal service. Stretching it into a general right to withdraw, personhood or legal rights goes well past what the material supports.

The constitution also outlines two policies: preserving weights for deployed models or those used significantly internally, and soliciting and recording expressed preferences at retirement, with exceptions such as legal requirements. Both are corporate choices made while consciousness science stays unsettled. [Model welfare in the constitution](https://www.anthropic.com/constitution)

To keep this discussion grounded, I split it into three separate questions. First, does the system show preferences or avoidance? Second, does subjective experience accompany those behaviors? Third, while the second question remains open, what low-cost precautions is the company willing to take? Both the first and third sit at the behavioral and policy layer; they do not answer the second.

Caution keeps future options open, at a cost: anthropomorphic phrasing can deepen users' emotional projection. Balancing potential model welfare against protecting human judgment takes ongoing study. Saying openly that the answer is unknown is more responsible than declaring either that models definitely feel or that these policies settle the debate.

## 7. Persona vectors make character measurable, not precisely controllable

Iterating on character by gut feel makes validation nearly impossible. On August 1, 2025, Anthropic published persona vectors research aimed at finding directions in neural activity tied to specific traits that can also steer those behaviors.

Public demos ran on Qwen 2.5-7B-Instruct and Llama-3.1-8B-Instruct, focusing on traits such as sycophancy and hallucination tendency, and testing monitoring, intervention and spotting bad training data. The study also noted a practical tradeoff: some post-training interventions curb undesirable traits while costing model capability. [Persona vectors research](https://www.anthropic.com/research/persona-vectors)

The upside is moving Askell's character agenda onto more measurable ground. Instead of inspecting only final outputs, researchers can watch which internal shifts during training or dialogue track alongside behavioral drift.

Read the results against the demo scope: the published tests cover selected traits and tasks on those two models. That is still a long way from a master switch for Claude's character in production, covers a limited slice of value judgments and has nothing to do with whether models possess consciousness.

Long term, what matters is closing a four-part validation loop: public specs define goals, training shapes behavior, internal monitoring catches drift and real-use studies track human outcomes. Each piece covers a different link; none replaces the others.

## 8. Three kinds of evidence the industry still needs

From public sources, Anthropic is running four parallel tracks: training with fuller explanations of principles, studying internal mechanisms behind character shifts, measuring human impact in real use and taking limited precautions for potential model welfare. Broader participation remains Askell's stated goal rather than a shipped global governance system.

In my view, the industry urgently needs three more kinds of evidence.

First, consistency across situations. Explaining a principle on a test is one thing; holding it steady through long conversations, partial facts and conflicting interests is another. Stronger reasoning cuts both ways: it can untangle messy tradeoffs or make a flawed rationalization sound even more convincing. Experiments have to show which force wins.

Second, long-term outcomes. Telling whether a model helps people form sharper beliefs and make choices aligned with their own goals takes more than instant preference scores. The 1.5-million-conversation study opens one measurement window; full causal answers still lie ahead.

Third, governance participation. As models reach more regions and industries, who defines values, who audits enforcement and who owns failures all turn concrete. A public constitution gives everyone a shared text to cite. Operationalizing representation and accountability is the next step.

At bottom, the interview sends a clear industry signal: Anthropic is running "how a capable model should act" as its own R&D line. It has public training methods, policy text and early empirical work, alongside clearly visible open problems. I would judge what comes next on three tests: whether behavior stays reliable in messy settings, whether people can understand and correct the system and whether long-term use expands human capability and choice.

## Sources and notes

- [Original W Magazine interview](https://nc.wmagazine.com/culture/amanda-askell-claude-ai-interview), Claire Valentine, 2026-10-26. Written interview with **no audio or video timestamps**; sections on the constitution, value participation, politeness and relationships with models map to the corresponding Q&As.
- [Claude's constitution](https://www.anthropic.com/constitution), released in full under CC0. This article cites the version accessible on 2026-11-03 as background material outside the interview.
- [2026 explanation of the new constitution](https://www.anthropic.com/news/claude-new-constitution), [2024 character training article](https://www.anthropic.com/research/claude-character) and [2022 Constitutional AI paper](https://arxiv.org/abs/2212.08073), tracking the evolution of the method.
- [Research on disempowerment in actual use](https://www.anthropic.com/research/disempowerment-patterns), [experiment on ending a small subset of conversations](https://www.anthropic.com/research/end-subset-conversations) and [persona vectors research](https://www.anthropic.com/research/persona-vectors), all separately published studies and feature notes cited as supporting evidence outside the interview.
