---
title: "Jack Clark’s IMF Lecture: The Singularity Claim, Scientific Agents, and the $44.4 Trillion Assumptions"
permalink: /en/2026/11/03/jack-clark-science-growth-scenarios/
date: 2026-11-03T13:23:00+08:00
summary: "Reading TheoPhysEval alongside Anthropic’s economic model clarifies the real transmission chain across research gains, growth, infrastructure bottlenecks, and self-improvement."
last_modified_at: "2026-12-22"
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
translated_on: "2026-12-22"
source_sha256: "9bb818ccf399015acc9e6736cda0a72f1f2866b1b3f1dee2333aea348d7369dc"
---

On October 17, 2026, Anthropic co-founder Jack Clark told the Per Jacobsson Foundation lecture in Bangkok that AI has entered a stage where it can accelerate scientific progress. Two days later, he published the lecture text in Import AI under a headline declaring that the singularity had begun. [IMF event page](https://www.imf.org/en/meetings/2026/annual/schedule/2026/10/17/per-jacobsson-foundation-lecture-212473) · [Clark’s lecture text](https://jack-clark.net/2026/10/19/import-ai-477-in-which-i-tell-the-imf-the-singularity-has-begun/)

Up front: AI progress on parts of scientific work is real enough that you should not dismiss it just because you dislike the word “singularity.” Clark’s lecture ties together three topics usually treated separately: how model capability enters research, how expanded research output drives growth, and what countries should build ahead of time. Those claims rest on very different kinds of material. Benchmark scores are observations, “the singularity has begun” is Clark’s interpretation, and 2030 GDP is a model output driven by specific assumptions. Each link from task scores to rapid growth to recursive self-improvement needs its own evidence.

## 1. Clark wants to rewrite assumptions about the supply of research labor

Clark pushes AI’s role beyond coding assistance into science and robotics. Human researchers take years to train, whereas digital research capacity can scale with compute. His policy prescriptions are explicit: build power, data centers, lab equipment, and robotics ahead of demand, while keeping oversight and restraint on high-risk research and AI R&D itself. Those are trend judgments and policy proposals. [Lecture text](https://jack-clark.net/2026/10/19/import-ai-477-in-which-i-tell-the-imf-the-singularity-has-begun/)

As a growth mechanism, that thesis is far more aggressive than saving employees a few hours. Ordinary automation raises efficiency on existing tasks. Once automation works in R&D, it shapes which tools, materials, drugs, and production methods exist tomorrow. One lifts current output; the other shifts the technological frontier.

Agent replication costs are falling, yet turning extra agents into effective research requires five complements: research direction, reliable data, usable tools, validation methods, and experimental resources. Without those complements, spinning up more agents will likely repeat the same calculations, surface similar candidates, and pile up the human review queue. A better question than arguing whether a single score shows AI beating scientists is closer to industry reality: which slice of research labor is already cheap to copy, and which part still paces the whole pipeline?

## 2. Four levels of scientific capability, each cleared separately

To unpack the lecture’s evidence, I split capability into four levels (this is our analytical framework):

- **Level 1: Knowledge and computational tasks.** The problem and success criteria are clear. Systems retrieve facts, derive expressions, write code, or run calculations. Clean benchmarks are feasible here.
- **Level 2: Organizing open-ended research.** Systems choose which questions are worth pursuing, pivot after failures, and decide which uncertainty the next experiment should resolve. Right answers often do not exist yet, and experts judge the task’s value.
- **Level 3: Producing and validating new discoveries.** Candidate conclusions have to survive independent checks, physical experiments, or other external tests, proving they add something beyond known results.
- **Level 4: Sustained, accelerating self-improvement.** AI contributions to its own R&D must consistently yield stronger successor models, with feedback fast enough to compress the entire development cycle. An occasional training script falls well short of closing that loop.

Gains at one level raise the odds at the next. Clark connects all four into a single view of the future; for engineering and industry evaluation, I check whether each handoff actually holds.

## 3. TheoPhysEval’s 98%: read the score with the test conditions

TheoPhysEval collects 50 unpublished theoretical physics problems with verifiable answers. With internet access and local tools, GPT-6-Astra paired with Codex solved 49 (98%), and Opus 5.5 paired with Claude Code solved 46. Offline, both pairs solved 46. Each setup completed one full run. At API pricing, Astra’s online run cost $116.28, or about $2.33 per problem, covering the model API call portion of the work. [TheoPhysEval paper, sections III and IV](https://arxiv.org/html/2610.16733v1)

Those numbers matter because the systems did real work rather than guessing multiple-choice answers. Theoretical physics routinely turns assumptions from the literature into calculations, picks a method, and runs code or symbolic tools. Taking on well-defined computation with reasonable reliability at about $2.33 a problem materially lowers the cost of probing a new idea. That is a concrete signal that some expert-level computation is becoming callable at scale.

Putting the experimental setup plainly makes the result clearest: the benchmark covers 50 specific problems, evaluates model-plus-harness pairs across a single run, and grades the final answer. A three-problem gap between 49 and 46 leaves room for run-to-run variance, and correct final answers still call for checking intermediate reasoning steps. Unpublished prompts can also rely on methods and background already present in training data. Recombining known methods to crack a new problem is genuinely valuable, and it belongs in a different bucket from inventing a new scientific framework.

The authors express reservations about problem selection, research taste, and dynamic pivots, noting those views come from experiential observation and remain unquantified. Leave that reservation where it belongs without stretching it into a claim that AI will permanently lack research creativity. [Paper, section V](https://arxiv.org/html/2610.16733v1)

In my view, the nearest-term shift will be a redistribution of work inside research jobs. Teams will offload well-defined calculations to run more approaches in parallel, concentrating human effort on picking what to compute, catching errors, and interpreting results. Even if automation pauses there, research organizations will already operate differently.

## 4. Benchmark curves help, but they cannot price the pace of economic payoff

Clark cites evaluations including Humanity’s Last Exam (HLE). Anthropic’s published HLE score of 67.7% for Opus 5.5 is a self-reported vendor score with tools enabled. [Model release page](https://www.anthropic.com/claude-opus-5-5)

Whenever a number like that lands, I ask five things: dataset version, allowed tools, reasoning budget, scoring rules, and who ran it. HLE itself keeps moving. After the original set approached its noise ceiling, the site released HLE-Diamond in September 2026. Leaderboard numbers only make sense next to dataset version and question quality. [HLE official site](https://www.lastexam.ai/)

In industry analysis, benchmarks earn their keep in two practical ways. First, they retire overly pessimistic assumptions once a system completes tasks it previously failed. Second, they help teams pick the best pilots. Moving from there to when industry profits rise or when a given occupation sheds headcount pulls in adoption speed, workflows, verification costs, liability, customer demand, and legacy capital. Fast research progress and flat macro data can easily exist side by side. Dismissing capability over lagging aggregates—or skipping deployment friction because a curve looks steep—both misread the timing.

## 5. Read $44.4 trillion alongside all three scenarios

Clark mentions US GDP possibly reaching roughly $44 trillion by 2030. Anthropic’s accompanying scenario tool puts the extreme case at $44.4 trillion in 2025 dollars, alongside $34.1 trillion and $36.3 trillion in the other two scenarios. The tool separates capability improvement, adoption speed, and autonomous execution as distinct inputs. [Anthropic economic scenarios tool](https://www.anthropic.com/institute/econ-scenarios)

The accompanying technical report compares those assumptions side by side without assigning probabilities. Its default scenarios yield:

| 2030 measure | Modest scenario | Substantial-change scenario | Extreme scenario |
| --- | ---: | ---: | ---: |
| GDP increase relative to no-AI path | 1.6% | 8.3% | 32.4% |
| Annual GDP growth rate | 2.4% | 5.4% | 15.4% |
| Cognitive-worker unemployment rate | 2.9% | 4.5% | 17.9% |
| Labor share of total income | 59.4% | 56.1% | 45.2% |

Source: [Economic Scenarios for Transformative AI, Table 3](https://www-cdn.anthropic.com/files/4zrzovbb/website/cf58f84d46a4a76bf5a5b039ac695fba6b80041c.pdf). Values use the report’s beginning-of-2030 convention, annual growth is the log change over the preceding twelve months, and unemployment covers cognitive workers only.

That table tells you far more than a headline GDP figure. It puts growth and distribution right next to each other: higher total output does not pull up income, employment, and bargaining power for every group together. Inside a company, lower costs, rising demand, and headcount shifts happen simultaneously, so higher output per employee never fixes final team size on its own. For policymakers, a bigger economy leaves transition income gaps, retraining, and opportunity distribution unresolved.

Those unemployment figures are outputs under specified assumptions. What deserves contingency planning is the underlying mechanism: whenever task displacement outruns worker mobility and new-task creation, growth gains and transition costs land on different groups.

## 6. The crucial technical detail: no endogenous “research singularity” in the model

The technical report states plainly that new knowledge does not feed back endogenously into AI capability gains; recursive self-improvement is folded into exogenous scenario parameters instead. By 2030, labor productivity growth from the innovation channel stays below 1% across every scenario. The explosive research feedback imagined in other theories simply does not occur inside this model. [Technical report, sections 1 and 2.2](https://www-cdn.anthropic.com/files/4zrzovbb/website/cf58f84d46a4a76bf5a5b039ac695fba6b80041c.pdf)

That single detail defines how to use $44.4 trillion. It calculates what task automation and economic adjustment might produce assuming capability and adoption follow a strong path. It never demonstrates inside the model that scientific self-acceleration is underway or destined to push the economy there. Treating the input assumption as the output conclusion turns the argument circular.

Omitting a feedback loop leaves Clark’s scientific intuition unrefuted, though that loop still lacks independent quantitative proof. I recommend future AI growth analyses break out three separate ledgers: the basis for the capability path, the concrete production tasks altered by the technology, and any extra contribution from research feedback. Lump them together and readers cannot tell whether a big number came from new evidence or bolder assumptions.

## 7. The next infrastructure race may shift to validation and translation

Clark pulls attention from compute to lab facilities, raising a practical industry question: as digital research output scales up, can the physical world absorb the flood of candidate discoveries?

Four implications stand out:

- **More candidates make screening quality drive returns.** Generating a thousand proposals quickly only burns cash if every one enters an expensive experiment. Upfront filtering, experimental design, and result checking determine whether incremental compute pays off.
- **Physical constraints differ sharply by field.** Parts of mathematics allow formal verification, and software changes can run through tests. Materials research needs sample synthesis and characterization, and clinical value takes far more involved validation. Progress curves from digital environments fail to transfer to physical timelines.
- **Full parallelism leaves sequential steps intact.** Certain experiments must wait on prior outcomes, physical processes take elapsed clock time, and key decisions need accountable owners. Adding agents lowers cognitive overhead while waiting, yet leaves those external cycles just as long.
- **Data infrastructure gains leverage.** Research relies on failed experiments, measurement conditions, versions, and error sources alongside successes. Without reliable aggregation, models re-explore lookalike ideas and teams lose track of what actually drove an improvement.

Looked at that way, future defensible value may extend well past foundation models. High-quality experimental data, domain validation tools, accessible research facilities, and organizations able to turn discoveries into products could all become core complements. Those are the areas worth watching next.

## 8. Whether research opportunity spreads or concentrates depends on complements

Cheap model copies make it easy to picture scientific capability spreading everywhere automatically. Resource allocation sits between copying software and equal research opportunity: who accesses the most valuable data? Who gets time on top equipment? Who can independently verify model claims? Who can afford failed bets? The same model yields vastly different output depending on the setup around it.

A resource-constrained lab gains real reach from a strong compute assistant, yet may stall at validation without experimental capacity. Better-funded organizations wire models, data, and facilities together into a loop far faster. Digital research capacity can widen access or sharpen concentration. Judging which way it breaks requires looking past model prices to shared lab facilities, public datasets, domain tools, and talent supply.

Education faces a concrete version of the same shift. When routine calculations finish instantly, how do junior researchers build the judgment to catch errors? I recommend keeping training centered on methods, assumptions, and failed runs, and grading “delivering an answer” separately from “explaining why it deserves trust.” That proposal still needs classroom testing.

## 9. Building ahead and exercising restraint fit together

Clark calls for scaling infrastructure and controlling risk in the same breath, and the two positions coexist cleanly. Deciding which capabilities to build and deciding which autonomous permissions to grant agents are separate choices.

Better experimental data, validation tools, and researchers trained to supervise AI pay off across many capability trajectories. Handing autonomous systems authority over experiments or releases with major external consequences demands stronger evidence and clear accountability. Mind the timing gap here: infrastructure and training require upfront investment, and sunk investment provides zero reason to unlock high-risk autonomy early.

In an official article from the same period, IMF Managing Director Kristalina Georgieva framed AI around productivity potential, adoption prerequisites, and financial stability risks, centering worker support and institutional adaptation. Hosting Clark’s lecture is one thing; the IMF’s official tone is noticeably more cautious. [IMF article, October 15, 2026](https://www.imf.org/en/blogs/articles/2026/10/15/the-world-cant-afford-to-get-ai-wrong)

For industry planning, split decisions into three buckets: foundational capabilities worth building early, expansions that wait for adoption evidence, and autonomous actions that wait for stronger validation. That keeps teams from betting on one endpoint while avoiding paralysis under uncertainty.

## 10. Six signals worth tracking next

Checking whether Clark’s expectations are materializing demands metrics closer to real R&D workflows than launches and leaderboards. I recommend tracking six:

1. **Task reliability.** Whether repeated runs on the same problem stay consistent and transfer to new tasks and changed conditions, looking past a single best run.
2. **Open-ended research ability.** Whether agents spot worthwhile problems, pivot cleanly after failures, and cut unproductive exploration.
3. **Externally confirmed discoveries.** Whether candidate findings pass independent checks, experimental replication, or review by a professional community.
4. **Actual carryover into AI R&D.** Whether AI-assisted improvements enter successor systems and consistently shorten development cycles, rather than inflating code or experiment counts.
5. **Adoption and workflow change.** Whether companies and labs reshape workflows, lower human review costs, and keep using the outputs.
6. **Distribution of gains and risks.** Who captures the upside, who absorbs transition costs, and how access gaps and accountability shift.

Those signals run on separate clocks. Some fields will automate research tasks quickly while others stay pinned by physical experiments and organizational friction. Local breakthroughs and slow aggregate progress can run in parallel for a long time.

## Conclusion: break a sweeping claim into testable links

Clark raises a serious challenge: if AI sharply expands the effective cognitive labor available for research, economic and national planning should stop extrapolating strictly from past research-supply growth rates.

Getting from that challenge to “the singularity has begun” still requires proof across open-ended research, external validation, technological diffusion, and self-improvement. Today’s benchmarks record meaningful progress, and economic scenarios outline plausible consequences. Neither side completes the chain on its own.

The pragmatic move for the industry is straightforward: scale the uses already delivering results, and keep gathering evidence on the links still open. Judge progress by three yardsticks—validated research contributions, production processes that genuinely improve, and outcomes society can bear and share.

## Primary sources and where to find the evidence

- **Lecture venue.** [IMF event page](https://www.imf.org/en/meetings/2026/annual/schedule/2026/10/17/per-jacobsson-foundation-lecture-212473), October 17, 2026; scheduled for 15:00–16:15 ICT.
- **Lecture text.** [Import AI 477](https://jack-clark.net/2026/10/19/import-ai-477-in-which-i-tell-the-imf-the-singularity-has-begun/), published October 19, 2026. Relevant sections: TheoPhysEval, “Science and growth,” and later passages on infrastructure and governance.
- **Research evaluation.** [TheoPhysEval, arXiv:2610.16733v1](https://arxiv.org/html/2610.16733v1), submitted October 9, 2026. Capability, cost, and limitations appear in sections III, IV, and V respectively.
- **Economic model.** [Economic Scenarios for Transformative AI](https://www-cdn.anthropic.com/files/4zrzovbb/website/cf58f84d46a4a76bf5a5b039ac695fba6b80041c.pdf), September 2026; see sections 1 and 2.2 and Table 3. For dollar levels, see the [scenario tool](https://www.anthropic.com/institute/econ-scenarios).
