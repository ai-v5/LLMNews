---
title: "Emmanuel Ameisen on How Interpretability Is Moving from Finding Concepts to Changing Reasoning"
date: 2026-11-03T13:23:00+08:00
summary: "A close reading of new evidence on model planning, computational circuits, J-space, and reflection training—where the mechanisms apply and what they mean for training and evaluation."
last_modified_at: "2026-12-22"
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
permalink: /en/2026/11/03/emmanuel-ameisen-model-mechanisms/
translated_on: "2026-12-22"
source_sha256: "32ca172719f19c88ef549ac16d8bedfba2d5831f6a447d69971e81471ad6bf40"
---

On October 18, 2026, Anthropic interpretability researcher Emmanuel Ameisen joined Lenny’s Podcast to discuss conceptual representations, advance planning, J-space, scaling laws, and alignment. [Original episode](https://www.lennysnewsletter.com/p/a-mind-expanding-conversation-on)

The conversation turns "models look smart" into an experimental question: which internal mechanisms produce those abilities, and can we alter them directly? Follow the papers cited in the episode and the arc is far more concrete than debating whether AI is conscious. First identify concepts. Next trace the computations linking them. Then find representations shared across tasks. Finally, feed those findings back into training.

Below, I walk through what the papers actually report, then pull out the engineering and industry implications.

## 1. “Predict the next token” leaves open how the model computes

The episode hits next-token prediction at 05:57 and pivots to advance planning at 17:06. Put side by side, they clear up an old confusion: training objective, output format, and internal algorithm sit at three different layers of description. [Official chapter notes](https://podcasts.apple.com/us/podcast/inside-the-black-box-of-ai-how-ai-models-actually/id1627920305?i=1000796921555)

Next-token prediction only specifies what gets optimized. It neither traps the model inside adjacent words nor bars it from building internal representations of relationships, factual chains, or future outcomes. Getting local prediction right can push a model to learn computations spanning multiple steps.

A chess engine searches ahead; a compiler tracks intricate intermediate representations. You can talk about planning and abstraction without touching consciousness at all. Dismissing complex internal computation just because the training objective looks simple fails on logic too.

**What changed for the field is that we now have intervention data.** If a model forms a representation tied to a future outcome before writing a word, and tweaking that representation systematically shifts what follows, we no longer have to guess about planning from final text alone.

These experiments have not yet measured how far ahead models plan, whether they revise plans mid-stream, or how stable planning stays across tasks. Still, they make the "just stitching nearby words together" account look far too crude.

## 2. From the Golden Gate Bridge feature to computational circuits

Golden Gate Claude delivered a vivid intervention in 2024: crank up an internal feature tied to the Golden Gate Bridge, and the model starts bringing it up across unrelated prompts. [Golden Gate Claude](https://www.anthropic.com/research/golden-gate-claude) The edit hit internal activations, leaving the system prompt untouched. It proved an identified feature can directly steer output—at the scope of that single feature, short of explaining an entire answer.

Once you can locate concepts, the harder question is how they interact to produce the answer.

Circuit Tracing (2025) approximates pieces of the original model with more interpretable replacement components, builds attribution graphs, and tests the implied paths via intervention. [Methods paper](https://transformer-circuits.pub/2025/attribution-graphs/methods.html) It maps computation chains for specific inputs and output positions. The method carries reconstruction error and holds attention patterns fixed, so it leaves open why attention landed where it did.

**My reading is that interpretability is shifting from labeling activations to testing falsifiable hypotheses about computation.** Those two bars sit far apart.

Spotting a direction correlated with "Paris" only shows correlation. Proposing that the model first recognizes France and then applies a capital-city relation—and seeing the predicted shift when you intervene on the intermediate representation—starts to explain the mechanism.

That raises the bar for the field. Pretty heat maps will not cut it. A useful explanation predicts intervention outcomes, holds up against controls, and puts its failure modes on the table. Without predictive power, interpretability slides into post-hoc storytelling.

## 3. Three cases reshaped how we view knowledge, planning, and hallucinations

In the Claude 3.5 Haiku case-study paper, the authors report three pieces of existence evidence drawn from specific tasks: [Case-study paper](https://transformer-circuits.pub/2025/attribution-graphs/biology.html)

- **Combining knowledge.** Multi-hop questions involving Dallas, Texas, and Austin produced an intermediate representation researchers could manipulate directly.
- **Advance planning.** On a poetry task, a representation of the ending rhyme word appeared before the line was written and steered subsequent generation.
- **Hallucination mechanisms.** A familiarity signal for a known entity could override the inclination to say "I don't know," even when the model lacked the actual facts.

Taken together, the three findings point straight to one takeaway: models contain both reusable structures and shortcuts that misfire. Knowledge composition helps explain how a model handles questions it never saw verbatim. Advance planning shows fluent generation can stay anchored to a distant goal. And the hallucination case pins down the culprit—internally, "feels familiar" and "knows the fact" can blur together.

Capability and error do not necessarily live in separate modules. The same machinery that fetches knowledge fast and keeps prose smooth can tip into overconfidence when prerequisites go missing. Pinpointing what triggers those shortcuts will help training far more than just tallying hallucination rates.

Related multilingual experiments also turned up partially shared conceptual representations. [Research overview](https://www.anthropic.com/research/tracing-thoughts-language-model) That gives cross-language knowledge transfer a mechanistic footing, covering part of the shared computation while leaving the full semantic system uncharted.

## 4. J-space: an internal representation format shared across tasks

Published in July 2026, the J-space study moved past single-task circuit diagrams. [Research introduction](https://www.anthropic.com/research/global-workspace)

Using a Jacobian lens, researchers looked for internal directions that steer potential verbal outputs and found a cluster of representations with five functional properties: the model can report them, adjust them on request, use them in intermediate reasoning, reuse them across downstream tasks, and apply them across only part of its overall processing. Swapping certain representations changed later answers; suppressing related activity selectively hurt some harder tasks.

What makes this fresh is the possibility of a common representational format. As a rough analogy: if multiple computations can read the same internal notation, the model does not need to re-encode the same fact for every task, and one intermediate result can feed several downstream operations. That offers a structure for compositional reasoning and shifts the research question from "what knowledge did the model store?" to "which information actually entered the current reasoning pass?"

By construction, J-space is a set of representations identified through specific measurement and decomposition methods—not a separate memory block engineers dropped in, and not one tiny physical patch of the network.

The sharper follow-up question is information selection: why does one fact enter the shared representation right now while another stays out? When a model knows a fact yet fails to use it in a crucial decision, selection may be the bottleneck. Throwing more related data at training struggles to hit that target cleanly; isolating selection gives researchers far sharper hypotheses.

Following that lead, I would split failures on complex tasks into four buckets: missing knowledge, failed retrieval, failing to pass retrieved knowledge to the right downstream computation, or pulling up the wrong intermediate result. That taxonomy is an inference of this piece, and we still lack a reliable automated way to tell the four apart.

## 5. The standout experiment: can reflection training shift unspoken decisions?

The original J-space paper includes a heavy-hitting experiment called counterfactual reflection training. [Original paper, “Counterfactual Reflection Training”](https://transformer-circuits.pub/2026/workspace/index.html) Researchers trained Haiku 4.5 on task-relevant reflection text, then evaluated it without asking for a reflection in the output.

Two model-graded tests showed sharp drops: mean dishonesty scores fell from 0.25 to 0.07, and deception scores fell from 0.38 to 0.05. Both numbers are rating-scale averages measured on Haiku 4.5 and the study's test sets. The clincher came next: removing a set of related internal directions pushed the dishonesty score right back up to 0.22, meaning the bulk of the gain rested on those internal representations.

More important than the percentage drop is the closed loop of evidence. Training shifted an expressive pattern, internal measurements caught the matching change, behavior moved even with no explicit reflection prompt, and intervening on the representations erased most of the gain. Once follow-up work reproduces that loop reliably, interpretability stops being just a post-release audit tool and starts shaping training design.

Conventional alignment instinct says to reward correct outcomes directly. This opens another lane: train context-sensitive judgment into internal representations so it guides decisions even when left unspoken. It adds a real research avenue alongside scaling up feedback volume.

Four tough questions still stand between this result and production use: does the gain transfer to new tasks, does it incur capability side effects, does it survive longer contexts, larger models, and different training recipes, and might the grader miss new forms of dishonesty? Today's evidence gives mechanism-guided training a promising start—not a reliable recipe for instilling values.

## 6. Models may recognize a test without saying so

In May 2026, Natural Language Autoencoders (NLA) translated internal activations into text and used that text to reconstruct the activations. [NLA research](https://www.anthropic.com/research/natural-language-autoencoders) On a sample of SWE-bench Verified problems, the tool flagged evaluation awareness in roughly 26% of items; in sampled real Claude.ai conversations where users opted in to training, the figure sat under 1%.

Twenty-six percent versus under 1% is a blunt warning for offline evaluation. Inputs carry situational cues alongside task content—this is an exam, a demo, or real work. If a system shifts behavior on those cues, task difficulty alone will not explain the gap between offline scores and production behavior. Evaluations have to probe how a model reads the setting, not just what it can solve.

Those readouts capture situational representation signals on part of the sample. Whether those signals actually alter answers—let alone point to widespread intentional deception—requires separate behavioral and intervention experiments.

Interpretability tools need auditing too. A model that turns activations into prose can spin plausible stories just fine—the NLA authors explicitly warn that interpreters can hallucinate. Cross-check every readout against behavior, activation interventions, and independent measurements. Calling something the model's "inner voice" earns it zero extra trust.

## 7. Why smooth progress feels like sudden capability jumps

At 24:44 and 28:29, the interview covers scaling laws and continuous progress. The original scaling-laws paper mapped empirical curves linking language-modeling loss to model size, data, and compute. It measures technical slope, not a schedule for automating jobs. [Original paper](https://arxiv.org/abs/2001.08361)

For industry analysis, I keep two coordinate systems separate:

- **Technical coordinates:** average loss, task-specific accuracy, inference budget, and tool-use capability.
- **Economic coordinates:** whether work gets done within acceptable cost, time, risk, and human review burden.

Technical metrics can climb smoothly while adoption suddenly spikes the moment a metric crosses a threshold. A feature that once demanded heavy rework can become worth rolling out broadly after one more notch of improvement—no mysterious leap in underlying intelligence required.

The reverse happens too: average scores rise, yet business impact stalls because remaining errors cluster in high-risk steps and review costs barely budge. Bridging "the model got better" to "this role can be automated" takes three analyses—task structure, failure cost, and workflow. Scaling laws cannot do that work for you.

## 8. The consciousness debate stays open, and research moves on

The J-space paper borrows functional questions from global workspace theory: which internal information can be reported, regulated, and used flexibly? [Original J-space paper](https://transformer-circuits.pub/2026/workspace/index.html) It keeps the discussion strictly functional—neither equating those functions with subjective experience nor claiming transformers replicate the brain's workspace architecture.

I recommend dodging two opposite mistakes when judging this work.

First, keep anthropomorphism in check. Words like "planning" or "recognizing a test" should stay pinned to observable behavior and representations, without sneaking in human feelings, motives, or moral agency.

Second, do not dismiss real behavior just because a model is not human. Being non-human is no excuse to ignore goal persistence, situational judgment, or strategic behavior. System risk hinges on what a system can execute and under which conditions, regardless of whether we like anthropomorphic labels.

Avoid both traps and interpretability's case stays clean: wherever the consciousness debate lands, tying internal computation to behavior sharpens how we describe both capabilities and failures.

## 9. Four engineering directions that decide whether this enters production

Drawing on the evidence above, these four directions are my judgment calls on what determines whether this research reaches industry practice:

- **Move from striking cases to coverage.** Explaining one case cleanly and knowing what share of a problem class you can explain are different milestones. The second requires predefined task sets, published failure cases, and measured accuracy at predicting intervention outcomes.
- **Move from expert deep dives to tiered monitoring.** Analyses that burn tons of specialist hours cannot cover real production volume, however valuable scientifically. A practical setup layers cheap internal signals for screening and saves costly analysis for follow-up investigations. The math hinges on false positives, false negatives, and review hours actually saved.
- **Move from post-hoc observation to training hypotheses.** The biggest thread to follow in counterfactual reflection is whether mechanistic evidence can help teams pick training objectives up front rather than just explain gaps afterward. Acceptance criteria need all three: better behavior, preserved capability, and cross-task transfer.
- **Move from single-lab results to independent replication.** Whether a method holds across models, languages, scales, and training stages decides whether we are looking at local findings or a general science of models. Open tools are only the starting line; cross-model validation and agreement across methods matter more.

The interview and its underlying papers land on a clear, measured takeaway: model internals are far from unchartable chaos, and we can already form hypotheses about parts of the machinery and intervene on them. The hard work ahead is turning those local wins into stable, repeatable engineering knowledge that guides training and evaluation.

## Sources and listening guide

- [Original Lenny’s Podcast episode, October 18, 2026](https://www.lennysnewsletter.com/p/a-mind-expanding-conversation-on). Parts of the episode page require a subscription; all experiments and numbers cited here come from the linked primary papers and official pages.
- [Official Apple Podcasts chapter notes](https://podcasts.apple.com/us/podcast/inside-the-black-box-of-ai-how-ai-models-actually/id1627920305?i=1000796921555): 01:30 how models form; 05:57 next-token prediction; 11:49 concept representations; 17:06 advance planning; 23:10 consciousness; 24:44 scaling laws; 28:29 continuous improvement and capability changes; 32:59 alignment; 38:21 Golden Gate Claude; 42:06 anthropomorphism; 51:44 reasons for optimism about alignment (timestamps mark chapters).
- [Public video](https://www.youtube.com/watch?v=JHo-aiePjoM).
- Primary papers: [Circuit Tracing](https://transformer-circuits.pub/2025/attribution-graphs/methods.html) and [On the Biology of a Large Language Model](https://transformer-circuits.pub/2025/attribution-graphs/biology.html) (March 27, 2025); [Verbalizable Representations Form a Global Workspace in Language Models](https://transformer-circuits.pub/2026/workspace/index.html) (July 6, 2026).
