---
title: "Jack Clark’s IMF Lecture: Has the Singularity Begun? Scientific Agents and the Assumptions Behind $44.4 Trillion"
permalink: /en/2026/11/03/jack-clark-science-growth-scenarios/v1/
date: 2026-11-03T13:23:00+08:00
summary: "A theoretical physics benchmark and an economic model help disentangle the still-unverified links between research capability, growth scenarios, infrastructure, and self-improvement."
section: explainer
label: "Lecture analysis"
tags: ["AI for science", "Economic scenarios", "Infrastructure"]
demo: false
sources:
  - title: "IMF event page"
    url: "https://www.imf.org/en/meetings/2026/annual/schedule/2026/10/17/per-jacobsson-foundation-lecture-212473"
  - title: "Clark’s lecture text"
    url: "https://jack-clark.net/2026/10/19/import-ai-477-in-which-i-tell-the-imf-the-singularity-has-begun/"
  - title: "TheoPhysEval paper, sections III and IV"
    url: "https://arxiv.org/html/2610.16733v1"
  - title: "Model release page"
    url: "https://www.anthropic.com/claude-opus-5-5"
  - title: "HLE official site"
    url: "https://www.lastexam.ai/"
  - title: "Anthropic economic scenarios tool"
    url: "https://www.anthropic.com/institute/econ-scenarios"
  - title: "Economic Scenarios for Transformative AI, Table 3"
    url: "https://www-cdn.anthropic.com/files/4zrzovbb/website/cf58f84d46a4a76bf5a5b039ac695fba6b80041c.pdf"
  - title: "IMF article, October 15, 2026"
    url: "https://www.imf.org/en/blogs/articles/2026/10/15/the-world-cant-afford-to-get-ai-wrong"
translated_on: "2026-12-03"
source_sha256: af457f47df2232e22e1083520ae55b5a31a27ab85f493aa22f5a79da31cc4ce7
layout: post
lang: en
version_of: /en/2026/11/03/jack-clark-science-growth-scenarios/
alternate: /2026/11/03/jack-clark-science-growth-scenarios/v1/
---

On October 17, 2026, Anthropic co-founder Jack Clark argued at the Per Jacobsson Foundation lecture in Bangkok that AI was entering a stage in which it could accelerate scientific progress. Two days later, he published the text in Import AI under a headline declaring that the singularity had begun. [IMF event page](https://www.imf.org/en/meetings/2026/annual/schedule/2026/10/17/per-jacobsson-foundation-lecture-212473) · [Clark’s lecture text](https://jack-clark.net/2026/10/19/import-ai-477-in-which-i-tell-the-imf-the-singularity-has-begun/)

The lecture connects three questions often discussed independently. How do model capabilities enter scientific research? How might expanded research capacity affect economic growth? What should countries build in advance?

The breadth of the argument makes it important to distinguish evidence from interpretation. Benchmark results are observations. Entering the singularity is Clark’s interpretation. GDP in 2030 is an output of a model under specified assumptions. Each has a different evidentiary status.

Our central judgment is that progress on some research tasks is already significant enough to deserve attention, whatever one thinks of the word “singularity.” The causal steps from scientific task scores to rapid economic growth and recursive self-improvement still need to be demonstrated individually.

## 1. Clark wants to change how we think about the supply of research labor

The lecture argues that AI’s impact will extend beyond helping developers to science and robotics. Human researchers take years to train, while digital research capacity can scale with computing resources. Clark advocates building power supplies, data centers, experimental equipment, and robots in advance, alongside oversight and restraint in high-risk research and AI development itself. These are his expectations and policy proposals, with outcomes still to be seen. [Lecture text](https://jack-clark.net/2026/10/19/import-ai-477-in-which-i-tell-the-imf-the-singularity-has-begun/)

As a growth mechanism, this is more radical than saving employees a few hours.

Ordinary automation improves the efficiency of existing work. If automation reaches R&D, it may affect which tools, materials, drugs, and production methods we will have tomorrow. One raises current output. The other can change the future technological frontier.

A falling cost to copy a research agent does not secure every prerequisite for copying effective research capacity. Direction, reliable material, tools, means of validation, and experimental resources are still necessary. Without more of these complements, additional agents may repeat calculations, generate similar candidates, or lengthen the review queue.

The more useful question is which parts of scientific labor can already be replicated cheaply and which still determine overall progress. That is closer to industrial reality than asking a single score to say whether AI has surpassed scientists.

## 2. Solving hard problems, conducting research, and improving oneself are different capabilities

To interpret the evidence, we distinguish four levels. This is our analytical framework rather than an official classification.

**First, completing knowledge and computational tasks.** The problem and criteria for success are largely defined. The system retrieves information, derives results, codes, or computes. Relatively clear evaluations are possible.

**Second, organizing open-ended research.** A system decides which questions deserve investigation, changes direction after failure, and chooses what uncertainty the next experiment should reduce. A correct answer may not yet exist. Experts may need to judge the value of the task itself.

**Third, producing and validating new discoveries.** Candidate conclusions need independent checking, physical experiments, or other external tests, and evidence that they do more than restate known results.

**Fourth, sustained, accelerating self-improvement.** AI contributions to its own development must reliably produce stronger successor systems, with feedback rapid enough to change the pace of R&D. Occasionally producing training code cannot establish that conclusion on its own.

Progress at one level can improve the chances of success at the next without proving that the next has been reached. Clark links these levels into a view of the future. An industry analysis must examine the strength of each connection.

## 3. TheoPhysEval’s 98% matters when read with the experimental conditions

TheoPhysEval collected 50 unpublished theoretical physics problems with verifiable answers. With internet access and local tools, GPT-6-Astra with Codex solved 49, and Opus 5.5 with Claude Code solved 46. Without the internet, both solved 46. Each system completed only one full run. Based on API usage, the paper puts Astra’s online run at $116.28, about $2.33 per problem. This excludes costs of the wider research process. [TheoPhysEval paper, sections III and IV](https://arxiv.org/html/2610.16733v1)

The systems did more than guess among choices. Theoretical physics often requires translating assumptions in the literature into calculations, selecting a method, and running code or symbolic tools. Reliably carrying out such well-defined tasks can change the cost of exploring new directions.

This is evidence that some expert-level computation is becoming available at scale. It does not support a claim that 98% of physics research can be automated.

First, 50 problems are not a random sample of theoretical physics. Second, a correct final answer need not imply every reasoning step was sound. Third, the benchmark compares models paired with tool frameworks. The base model alone cannot be credited with the entire difference. A single run is also insufficient to establish a stable ranking between close scores.

An unpublished problem may use methods and background knowledge already present in training. Old knowledge can be combined into a new problem. Combining it to solve a new question is valuable in its own right and differs from creating a new scientific framework.

The authors express reservations about topic selection, research taste, and adjusting direction dynamically. They identify those observations as experiential and as yet unquantified. Their reservations do not support a claim that AI can never display research creativity. [Paper, section V](https://arxiv.org/html/2610.16733v1)

**In my view, the nearer-term change is likely to be a redistribution of work within research jobs.** Scientists can try more approaches in parallel on well-defined calculations. Deciding what to compute, spotting errors, and interpreting results become more important. This stage alone could change how scientific organizations work, even with further automation still to come.

## 4. Benchmark curves show progress but cannot set the pace of economic returns

Clark cites evaluations including Humanity’s Last Exam. Anthropic’s official HLE score of 67.7% for Opus 5.5 is a vendor-reported result with tools. [Model release page](https://www.anthropic.com/claude-opus-5-5)

Interpreting it requires five details: dataset version, allowed tools, reasoning budget, scoring method, and who ran the evaluation.

The official HLE site itself updates the evaluation. In September 2026 it released HLE-Diamond to provide a new path as the original dataset approached its noise ceiling. Leaderboard changes need to be read alongside dataset versions and question quality. [HLE official site](https://www.lastexam.ai/)

For industry analysis, benchmark results serve two purposes. They rule out overly pessimistic assumptions when a system can demonstrably perform tasks it could not before. They can also identify which jobs are worth trying first in a pilot.

Benchmarks generally cannot say when an industry’s profits will rise by a given amount or when a particular occupation will lose a particular number of jobs. Adoption, business processes, verification costs, responsibility, customer demand, and existing capital all intervene.

Rapid research progress can therefore coexist with limited movement in macroeconomic data. Lagging aggregates do not invalidate demonstrated capabilities, and a capability curve cannot bypass the conditions for converting them into economic value.

## 5. Read $44.4 trillion alongside all three scenarios

Clark mentions US GDP reaching about $44 trillion by 2030. The associated economic tool’s extreme scenario gives $44.4 trillion in 2025 prices. The other scenarios return $34.1 trillion and $36.3 trillion. The tool treats capability improvement, adoption speed, and autonomous execution as distinct inputs. [Anthropic economic scenarios tool](https://www.anthropic.com/institute/econ-scenarios)

The technical report makes assumptions comparable without assigning probabilities to the three outcomes. Its default scenarios give:

| 2030 measure | Modest scenario | Substantial-change scenario | Extreme scenario |
| --- | ---: | ---: | ---: |
| GDP increase relative to no-AI path | 1.6% | 8.3% | 32.4% |
| Annual GDP growth rate | 2.4% | 5.4% | 15.4% |
| Cognitive-worker unemployment rate | 2.9% | 4.5% | 17.9% |
| Labor share of total income | 59.4% | 56.1% | 45.2% |

Source: [Economic Scenarios for Transformative AI, Table 3](https://www-cdn.anthropic.com/files/4zrzovbb/website/cf58f84d46a4a76bf5a5b039ac695fba6b80041c.pdf). The table follows the report’s beginning-of-2030 convention. Growth is the log change over the preceding twelve months. These model outcomes are neither observed changes nor a most-likely forecast. Cognitive-worker unemployment is distinct from the unemployment rate for the whole economy.

The table conveys more than a GDP figure in isolation. Growth and distribution can move in different directions. Higher aggregate output does not guarantee gains in income, employment, or bargaining power for every group.

For a company, falling costs, rising demand, and staffing adjustments can coincide. Improved employee efficiency alone cannot determine eventual headcount. For policymakers, a larger economy does not automatically address income interruptions during transitions, retraining, or the distribution of opportunities.

The unemployment figures need not materialize. They illustrate a mechanism worth preparing for. If tasks are displaced faster than people can move and new tasks can form, the gains from growth and the costs of transition may fall on different groups.

## 6. The economic model does not generate a research singularity endogenously

The technical report explicitly says that new knowledge does not feed back endogenously into AI capability improvement. The effects of recursive self-improvement are folded into exogenous scenario parameters. By 2030 the increase in labor productivity from the innovation channel is below 1% in every scenario. The model also cannot generate the explosive research feedback found in some other theories. [Technical report, sections 1 and 2.2](https://www-cdn.anthropic.com/files/4zrzovbb/website/cf58f84d46a4a76bf5a5b039ac695fba6b80041c.pdf)

This detail changes how to use $44.4 trillion.

The figure illustrates possible consequences of task automation and economic adjustment if capability and adoption advance on a specified strong trajectory. It cannot then prove that scientific self-acceleration is already occurring or must deliver that outcome.

Assuming a capability path to calculate its economic consequences and deriving the inevitability of that path from an economic model are fundamentally different arguments. Treating the former as the latter makes the proof circular.

This is not a direct rebuttal of Clark’s scientific judgment. Omitting feedback does not establish its absence. Without other evidence, neither can that omitted mechanism be treated as quantitatively verified.

**In my view, future analyses of AI growth should report three things separately: the basis for the capability path, the changes to specific production tasks, and any additional contribution from research feedback.** Mixing them makes it difficult to tell whether a large number comes from new evidence or stronger assumptions.

## 7. The next infrastructure competition may center on validation and translation

Clark extends the discussion from computing to experimental facilities. If digital research capacity expands, can the physical world accommodate more candidate discoveries?

The following implications are our industry analysis.

First, **screening quality becomes more important as candidate numbers rise.** Generating a thousand proposals quickly does not warrant sending all thousand through expensive experiments. Early screening, experimental design, and independent checking will affect whether incremental compute creates value.

Second, **constraints vary widely by field.** Some mathematical results admit formal checks and software changes can run through tests. Materials research requires sample preparation and characterization. Clinical value needs more complex validation. Progress in digital environments cannot directly determine translation times in the physical world.

Third, **greater parallelism leaves some sequential steps in place.** Certain experiments must wait on prior results, certain processes require elapsed physical time, and some decisions require someone accountable. Additional agents may reduce cognitive costs during a wait without shortening those external cycles.

Fourth, **data infrastructure may gain value.** Researchers need failed experiments, measurement conditions, versions, and sources of error alongside successes. Without reliable aggregation, models may repeatedly invest in similar-looking proposals and organizations may struggle to identify the source of an improvement.

Valuable capabilities may therefore extend beyond foundation models. High-quality experimental data, domain validation tools, accessible research facilities, and organizational skill in bringing discoveries to market may all become important complements. These are directions to observe. They carry no guarantee of returns for any asset class.

## 8. Sharing digital research capacity depends on access and organization

Making many copies of a model can suggest that research capacity will naturally become widespread. Resource allocation still stands between copying software and equal access to research.

Who can access the most valuable data? Who can use high-quality equipment? Who can independently check the conclusions? Who can afford failed exploration? These conditions determine how much real output the same model capability can produce.

A resource-constrained institution could expand its scope through a powerful computational assistant. It could also lack the experimental capacity to validate its best candidates. A well-resourced institution may connect models, data, and facilities more quickly.

Digital research capacity could thus spread opportunities or concentrate them further. Comparing these possibilities requires looking beyond model prices to shared facilities, public data, domain tools, and the development of researchers.

Education faces a specific question. If routine calculations become almost instantaneous, how will young researchers acquire the judgment to recognize errors? One possibility is to retain training in methods, assumptions, and failed results, and assess delivering an answer separately from explaining the reasons to trust it. This is our educational proposal, still to be tested as a general approach.

## 9. Building ahead and exercising restraint are compatible

Clark argues both for expanding infrastructure and for controlling risk. These goals can coexist because deciding which capabilities to build and deciding which autonomous permissions to grant agents are separate choices.

Improving experimental data, developing validation tools, and training researchers to supervise AI could be valuable across multiple capability trajectories. Delegating authority for experiments or releases with major external impacts requires more specific evidence and arrangements for accountability.

Timing matters. Infrastructure and training require investment in advance. Making that investment does not automatically justify granting high-risk autonomy.

In an official article from the same period, IMF Managing Director Kristalina Georgieva discussed productivity potential, conditions for adoption, and financial stability risks, emphasizing worker support and institutional adaptation. Hosting Clark’s lecture does not imply IMF endorsement of his specific claim that the singularity has begun. [IMF article, October 15, 2026](https://www.imf.org/en/blogs/articles/2026/10/15/the-world-cant-afford-to-get-ai-wrong)

For industry planning, distinguish which foundational investments are worth making early, which expansions need new evidence of adoption, and which autonomous actions must await stronger validation. That avoids committing to one endpoint while still allowing action under uncertainty.

## 10. Six signals to watch

Testing Clark’s central expectations requires indicators closer to actual work than product launches and leaderboards. We suggest the following.

1. **Reliability on scientific tasks.** Are results stable over repeated runs of one problem and reproducible on new tasks and under changed conditions, beyond a best run?
2. **Open-ended research ability.** Can agents identify valuable problems, change course effectively after failure, and reduce unproductive exploration?
3. **Externally confirmed discoveries.** Do candidate conclusions survive independent checks, experimental replication, or review by a relevant professional community?
4. **Transfer of AI contributions into AI R&D.** Do AI-assisted improvements enter successor systems and consistently shorten development cycles beyond adding code or more experiments?
5. **Adoption and organizational change.** Do companies and research institutions change their workflows, reduce human review costs, and keep using the results?
6. **Distribution of gains and risks.** Who benefits from growth, who pays transition costs, and how do access gaps and accountability change?

These signals need not follow one timetable. Some fields may automate research tasks quickly while others remain constrained by physical experiments and organizational conditions. Local breakthroughs can coexist with slow aggregate progress for a long time.

## Conclusion: Breaking a sweeping claim into testable links

Clark poses an important challenge. If AI can meaningfully increase the effective cognitive labor available for research, economic and national planning should reconsider historical assumptions about the growth of scientific capacity.

Moving from that challenge to declaring the singularity underway requires showing how capability crosses open-ended research, external validation, technological diffusion, and self-improvement. Current benchmarks document important progress, and economic scenarios show possible consequences. Neither completes the causal argument on its own.

For industry, the productive response is to expand applications with demonstrated effects while gathering evidence for the links still unestablished. Progress should be measured in validated research contributions, production processes that genuinely improve, and outcomes society can bear and share.

## Primary sources and where to find the evidence

- **Lecture venue.** [IMF event page](https://www.imf.org/en/meetings/2026/annual/schedule/2026/10/17/per-jacobsson-foundation-lecture-212473), October 17, 2026. Scheduled for 15:00–16:15 ICT.
- **Lecture text.** [Import AI 477](https://jack-clark.net/2026/10/19/import-ai-477-in-which-i-tell-the-imf-the-singularity-has-begun/), published October 19, 2026. See TheoPhysEval, “Science and growth,” and later passages on infrastructure and governance.
- **Research evaluation.** [TheoPhysEval, arXiv:2610.16733v1](https://arxiv.org/html/2610.16733v1), submitted October 9, 2026. Sections III, IV, and V cover capability, cost, and limitations respectively.
- **Economic model.** [Economic Scenarios for Transformative AI](https://www-cdn.anthropic.com/files/4zrzovbb/website/cf58f84d46a4a76bf5a5b039ac695fba6b80041c.pdf), September 2026. See sections 1 and 2.2 and Table 3. For dollar levels, see the [scenario tool](https://www.anthropic.com/institute/econ-scenarios).
- **Evidence limits.** We did not independently replicate the experiments or obtain verifiable official video captions. We therefore give no purportedly precise quotation times from third-party automatic transcripts. We have not examined Clark’s other examples of advances in mathematics, biology, and other areas individually. An example in a lecture should not be mistaken for an independently verified finding.
