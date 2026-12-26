---
title: "What Is Recursive Self-Improvement? From Self-Play to AI Improving Its Successors"
permalink: /en/2026/11/15/recursive-self-improvement/v1/
date: 2026-11-15T10:52:31+08:00
summary: "Finding a better answer, leaving behind a stronger system, and accelerating the next round of research are three distinct achievements. AlphaZero, AlphaEvolve, Darwin Gödel Machine, and MASS show which feedback loops have actually closed."
section: explainer
label: "Recursive self-improvement"
tags: [RSI, self-improvement, agents, reinforcement learning, automated research]
demo: false
sources:
  - title: "I. J. Good, 1965: the original argument for an intelligence explosion"
    url: "https://doi.org/10.1016/S0065-2458%2808%2960418-0"
  - title: "Schmidhuber on Gödel Machine theory"
    url: "https://people.idsia.ch/~juergen/gmweb3/gmweb3.html"
  - title: "DeepMind: AlphaZero"
    url: "https://doi.org/10.1126/science.aar6404"
  - title: "DeepMind: AlphaEvolve"
    url: "https://deepmind.google/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/"
  - title: "Darwin Gödel Machine, paper v2"
    url: "https://arxiv.org/html/2505.22954v2"
  - title: "AIDE², paper v1"
    url: "https://arxiv.org/html/2609.26457v1"
  - title: "MASS, paper v1"
    url: "https://arxiv.org/html/2610.12176v1"
  - title: "RSI-Env, paper v1"
    url: "https://arxiv.org/html/2611.01736v1"
  - title: "METR's assessment of AI R&D acceleration at Anthropic"
    url: "https://metr.org/blog/2026-11-05-anthropic-ai-rd-acceleration-assessment/"
  - title: "The RSI Tax, paper v1"
    url: "https://arxiv.org/html/2611.13524v1"
  - title: "SelfImprove-Bench: evaluating generalization"
    url: "https://arxiv.org/abs/2611.02797"
  - title: "AI4AI-Bench: evaluating research on training algorithms"
    url: "https://arxiv.org/abs/2608.20318"
translated_on: "2026-12-03"
source_sha256: f3b2cb09adb3b8298f35e5a851d06c001e378c2839224085efefddad73eb1946
layout: post
lang: en
version_of: /en/2026/11/15/recursive-self-improvement/
alternate: /2026/11/15/recursive-self-improvement/v1/
---

**An AI can improve an artifact, improve itself, or become better at improving its successor. Each claim requires different evidence.** All three are often called RSI, which makes them easy to confuse.

Consider a coding agent that runs experiments overnight and discovers a faster training operator. The next day it resumes work with the same methods. That is automated research with a better product. Suppose it edits its own experiment scheduler and later versions keep using it. The system has retained an improvement. Only if the new version finds the next set of effective changes faster on unfamiliar tasks **at the same budget** do we have evidence that **its ability to make improvements has increased along with the quality of its output**.

This article was expanded and rechecked on **November 15, 2026**, Beijing time. Scores and efficiency figures come from the respective original sources. They do not form a common leaderboard or represent independent replications.

## 1. What counts as recursive self-improvement?

**Recursive self-improvement** (RSI) describes a class of feedback loops, independent of any particular model, training algorithm, or framework. **A system helps produce persistent changes to itself. The changed system then participates in producing further changes.** Recursion refers to that handoff. It requires neither recursive calls in the code nor exponential growth.

Two common definitions cover different ground.

- **A bounded research loop** can update model weights, agent code, long-term memory, tool-use policies, or workflows. People can still specify goals, budgets, and acceptance criteria, and the outer scheduler can remain fixed. Which changes persist? Who uses them and proposes further changes in the next round?
- **Strong RSI in frontier R&D** means an AI system autonomously designs, develops, and validates its successor, which takes over research. This spans the research hypothesis, data, algorithms, training, and evaluation. [Anthropic's 2026 definition and discussion](https://www.anthropic.com/institute/recursive-self-improvement)

**Self-modification can happen with frozen weights, and a weight update alone does not establish strong RSI.** Improvements can persist outside the model. Fine-tuning with entirely human-designed data, rewards, and updates does not demonstrate that the model can improve its own research methods. The relevant machinery outside the model is chiefly the harness, including tools, memory, permissions, search, and execution code.

### Drawing the boundary in a laboratory

Suppose an assistant improves the training recipe for a small model. It can make changes at three different levels, with very different implications.

| What the assistant does | What survives a restart | Interpretation |
| --- | --- | --- |
| Reflects twice, changes answers, and picks the best one within a round | The answer to this question. The next question inherits nothing. | Extra inference compute without persistent self-modification |
| Saves a higher-performing model training recipe | The recipe. The research assistant and its methods stay the same. | Automated R&D improves the product |
| Writes an experimental strategy that works across tasks into its own memory, workflow, or weights, then continues research with the new version | A reloadable research system that can produce further changes | A bounded recursive loop. Transfer and net benefit still require evidence. |
| Reliably designs and validates stronger successors at the same budget while assuming more of the research previously done by people | Evidence of research capability across generations and of the human steps actually replaced | Grounds to investigate strong RSI or compounding acceleration |

To decide what survives, **define the system boundary in advance**. A very broad boundary would turn routine company tooling upgrades into self-improvement. A very narrow one would miss a fixed model becoming more capable through changes to its toolchain. Identify who makes the change, what they change, who accepts it, who inherits it, and which components remain fixed.

**Continual learning and improving the learning method are different abilities.** AlphaZero's network changes, allowing better play and stronger opponents in the next round. Its policy changes while the human-written search, optimization, and reward rules stay fixed. Changing a search policy also says little about generalization. An assistant that remembers common paths in one repository may gain nothing in another. Cross-task transfer needs its own test.

## 2. Why now? Connecting the links in the feedback chain

In 1965, I. J. Good posed a thought experiment. If machines outperform people even at designing better machines, the designer itself can iterate, potentially producing an intelligence explosion. This was a **conditional argument**, with no proposed timetable. The Gödel Machine of the 2000s formalized self-modification. Given axioms, a utility function, and a resource model, it searches for a provably worthwhile modification before acting. It does not supply a general proof system for accepting open-ended experiments. Modern projects borrowing Gödel's name usually select candidates empirically and do not inherit its guarantees. [Good, 1965](https://doi.org/10.1016/S0065-2458%2808%2960418-0) · [Gödel Machine](https://people.idsia.ch/~juergen/gmweb3/gmweb3.html)

Three capabilities gradually came together.

1. **Generating experience.** AlphaZero used self-play and tree search to train a policy from game outcomes. The same algorithm was trained separately for each game, rather than producing a single model proficient at all three. STaR reused correct reasoning traces as training data, still relying on known answers. DeepSeek-R1-Zero started with a pretrained base and used RL with rule-based rewards, without preliminary reasoning SFT. On AIME 2024 the authors report pass@1 of **15.6% → 71.0%**. Voting yielded 86.7%, a different metric. This bootstraps learning experience. The model did not rewrite GRPO or skip pretraining. [AlphaZero, 2018](https://doi.org/10.1126/science.aar6404) · [STaR, 2022](https://arxiv.org/abs/2203.14465) · [R1, 2025, v1 §2.2](https://arxiv.org/html/2501.12948v1)
2. **Executing, verifying, and retaining candidates.** In 2023, FunSearch scored model-generated programs and selected parents from a program database to generate variants. In 2025, AlphaEvolve extended this to production algorithms. Karpathy's 2026 autoresearch made the workflow easy to follow: edit a training script, run for a fixed time, check validation metrics, then keep or revert the change. The training script can improve while the agent that writes it stays fixed. [FunSearch](https://deepmind.google/blog/funsearch-making-new-discoveries-in-mathematical-sciences-using-large-language-models/) · [Original autoresearch repository](https://github.com/karpathy/autoresearch)
3. **Installing improved components back into the research system.** If a model changes the research agent's code, training-data strategy, or weights, its research output can directly influence the next round of research. The hard question shifts from whether it can write code to whether a change really helps beyond the test used to choose it.

## 3. What changed in the leading examples, and how far does the evidence go?

| Case | What actually changed | How to read the result |
| --- | --- | --- |
| **AlphaZero (2017/2018)** | Self-play data and player weights | A learning loop. People supplied game rules, the learning algorithm, and the research pipeline. |
| **AlphaEvolve (2025)** | Algorithms, programs, and parts of the training infrastructure produced by evolutionary search | DeepMind reports a **23%** speedup in a key Gemini matrix multiplication kernel, reducing training time by about **1%**. This measures a real R&D gain. It does not establish 23% faster training overall or Gemini autonomously training its successor. |
| **Darwin Gödel Machine (2025)** | The agent edits its own file-editing and context-management code, and descendants can edit further | Paper v2 reports **20% → 50%** on a **200-problem SWE-bench Verified subset** and **14.2% → 30.7%** on full Polyglot. Weights were frozen. People designed the external archive and parent selection. Results over 80 rounds do not establish equal-cost gains or cross-domain transfer. |
| **AIDE² (2026)** | The inner AI research assistant's search methods, memory, and code | Seven improvements accepted in eight days, using a fixed outer improver in the main experiment. A separate “ignition” experiment with three seeds per group and 50 steps put intermediate version AIDE47 in the outer role. Final means were **0.780 vs 0.782**. It did not demonstrate more effective improvement of descendants. |
| **MASS (2026)** | Search over multi-agent workflows, followed by LoRA updates from selected traces. New weights take over solving, optimizing, and evaluating. | After two rounds with Qwen3.6-27B, **score per output token** on four open research tasks reached **1.2–1.6 times** baseline. Raw scores did not rise across the board, and the denominator excludes search and training. Terminal-Bench 2.0 went from **37.5 → 35.2** and SWE-bench Verified from **62.6 → 61.1**. |
| **RSI-Env (2026)** | The model, harness, and research state pass to the accepted system for the next round | Open-General Self improved GPQA Diamond from **65.2% → 73.2%** with unchanged weights, while SimpleQA went from **82% → 77.2%**. Another path updated weights and also had trade-offs. Controller acceptance does not guarantee monotonic capability gains. |

Original results: [AlphaEvolve](https://deepmind.google/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/) · [DGM v2](https://arxiv.org/html/2505.22954v2) · [AIDE² v1, especially §3.6](https://arxiv.org/html/2609.26457v1) · [MASS v1](https://arxiv.org/html/2610.12176v1) · [RSI-Env v1](https://arxiv.org/html/2611.01736v1)

### Search: why did results from FunSearch and AlphaEvolve reach production?

FunSearch pairs a creative proposer with a strict evaluator. People supply the problem, initial program, and scoring function. A language model generates variants of promising programs in a database. The evaluator runs them, and qualifying programs return to the database. The next round starts with better candidates while using the same base model. DeepMind used this approach for cap sets and bin packing. **The evaluator checks the constructed object or the program's actual behavior independently of the model's confidence.** [FunSearch account](https://deepmind.google/blog/funsearch-making-new-discoveries-in-mathematical-sciences-using-large-language-models/)

AlphaEvolve uses Gemini models, automated evaluation, and an evolutionary database to search for more complex programs. To be useful in practice, candidates must satisfy existing system constraints and improve the real objective. DeepMind reports that a scheduling heuristic deployed in Borg reclaimed an average of about **0.7% of its global compute resources**. The table above distinguishes the training kernel speedup from the overall training gain. Beyond the percentages, a model-generated artifact made it into real infrastructure. **Improving a tool used to build AI and using that tool to improve the researcher itself are distinct causal chains.** [AlphaEvolve account](https://deepmind.google/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/)

### Systems: DGM lets descendants edit code, and AIDE² tests whether they can take over

DGM puts the coding agent itself into a search archive. An external program chooses a parent from past versions. The parent inspects its weaknesses and edits its code. Tests help determine whether the descendant is retained for future branches. Potential changes include file-editing interfaces, context compression, retry behavior, and review after errors. **The same weights can perform tasks more effectively with different ways to observe, act, and remember.** Candidate lineages can branch, so a weak version in one round can preserve another direction for later exploration. [DGM paper v2](https://arxiv.org/html/2505.22954v2) · [Official account](https://sakana.ai/dgm/) · [Code](https://github.com/jennyzzt/dgm)

DGM also illustrates the limits of the best score. The authors screened candidates on 10 problems followed by an expanded set of 50, then evaluated the best SWE-bench candidate on 200, including the previous 60. **The rise from 20% to 50% was not a fully independent blind test.** The authors did test genuine cross-benchmark transfer. A version evolved on SWE-bench scored **28.9%** on Polyglot, against **14.2%** initially. Evolving directly on Polyglot produced the separate **30.7%** result. The authors estimate roughly **$22,000** for the full SWE search and **$10,000** for the baseline, so the scores alone do not establish an equal-budget advantage. Search and selection can be expensive even with frozen weights. The name “Gödel” signals an intellectual debt, with no mathematical proof that an edit improves the code.

AIDE² extends automated research. An inner assistant investigates, writes code, and runs experiments within a task budget. An outer assistant edits its search procedure, memory, and working code, selecting candidates through private evaluation. The main experiment fixed the outer improver and accepted seven changes in eight days. The authors separately report held-out benchmark results. The experiment shows that **a research assistant can be improved automatically**. It does not show that seven successes left the last generation better at designing successors. [AIDE² v1, §3](https://arxiv.org/html/2609.26457v1)

A cleaner follow-up started both groups with the same inner **AIDE47**. One used that **intermediate** version as outer improver. The other kept the original AIDE_human. Each ran three seeds for 50 steps with the same evaluation setup. The new outer improver reached the vicinity of its eventual score in about 20 steps on average, versus about 40 for the original. Final means were **0.780 and 0.782**. Given the variance and sample size, the authors did not claim higher sample efficiency. Equal steps and evaluation budgets also do not establish equal actual end-to-end spending. **The experiment makes two claims independently falsifiable: the assistant under improvement gets stronger, and the system responsible for improving it gets stronger.** [§3.6, Figure 7](https://arxiv.org/html/2609.26457v1#S3.SS6)

### Weights: from solving questions to posing and grading them

STaR presents a model with questions whose answers are known, prompts it to explain its reasoning using a few demonstrations, then fine-tunes on traces that reach the correct answer. For mistakes, the paper also supplies the answer and asks the model to reason backwards. The resulting model generates candidates in the next round. On the CommonsenseQA **development set**, GPT-J went from **60.0%** with direct answer fine-tuning to **72.5%**. This supports reducing the need for human-written solutions, while human labels remain. Answer checking filters only some bad data. Lucky guesses and post-hoc rationales can pass. [STaR, Table 1](https://arxiv.org/pdf/2203.14465)

[Self-Rewarding Language Models](https://arxiv.org/html/2401.10020v3) also brings the judge into the loop. Llama 2 70B generates candidate responses, uses model judgments to create preference data, and iterates DPO. It starts with human instruction data and judge examples filtered by human preferences. From M1 to M3, MT-Bench improved from **6.78 → 7.25**, and agreement with held-out human preferences rose from **78.7% → 81.7%**. Average responses also became substantially longer. The results leave room for learned evaluation behavior, length preferences, and self-confirmation. **When a model both competes and judges, agreement and actual performance need separate validation.**

DeepSeek-R1-Zero replaces some supervision with outcome rewards on math and code, without initial reasoning SFT. People still provide problems, verifiable rules, and GRPO. The later R1 adds cold-start data and multistage training, illustrating that readability and language consistency may not improve along with the observable reward. [Absolute Zero (AZR)](https://arxiv.org/html/2505.03335v1) brings the choice of practice exercises into the loop. The same pretrained model poses and solves problems, and an executor gives verifiable feedback on code behavior. For Qwen2.5-Coder-7B the authors report an equally weighted code and mathematics average of **50.4**, **10.2 percentage points** above the corresponding base. “Zero data” refers to external problems and answers during this post-training stage. Pretraining still used data, and people designed the environment and rewards. The model participates in curriculum construction while the larger learning system remains externally designed.

### Nested loops: what do MASS and RSI-Env pass to the next generation?

In MASS's inner loop, models propose, execute, and evaluate multi-agent workflows. They decide who checks facts, who solves the problem, and which intermediate information reaches the next step. The outer loop uses selected trajectories for LoRA fine-tuning. Updated models take over solving, optimizing, and evaluating. In principle, **methods discovered during search** can become reusable model behaviors. Transfer to an arbitrary new task still needs demonstration. MASS provides an [open implementation](https://github.com/SakanaAI/mass). Score per output token excludes parts of the R&D bill, and results fell on two familiar coding benchmarks. [MASS v1](https://arxiv.org/html/2610.12176v1)

The MLR-Bench subset in Appendix C clarifies the denominator. After two rounds, paper submissions rose from **31/60 → 50/60**, with zeros for missing papers. The mean for submitted papers went from **3.07 → 2.88** across different sets of completed tasks, so it cannot establish declining writing quality on the same tasks. A paired sign test across 12 task means gave **p=0.2266**, failing to support consistent cross-task benefits. None of 180 executions used the delegation tool, so delegation cannot explain the transfer result. **Completion rate, conditional quality, and resource efficiency each need their own measure.** [MASS, Appendix C](https://arxiv.org/html/2610.12176v1#A3)

RSI-Env emphasizes handoff. It preserves research state and allows harness edits or model training. Its Self setting passes versions that clear basic controller checks to the next round. The controller separates operability from capability. Open-General Self kept weights fixed and improved GPQA Diamond through harness changes while regressing on SimpleQA. Knowledge Self updated weights. The authors report SimpleQA avg@3 of **82% → 85% → 88%**, with no simultaneous improvement across every benchmark. **Version handoff is a mechanism. Overall improvement is an empirical claim.** Equal time limits also need not mean equal compute used. [RSI-Env v1](https://arxiv.org/html/2611.01736v1)

**AIDE² and MASS are particularly instructive side by side.** AIDE² separated a system that gets better from a system that gets better at making improvements. A separate control for the latter produced insufficient evidence. MASS linked search and weight updates and showed that a bounded experiment could hand over solving, optimization, and judging. A single model family in several roles may make correlated errors, and its efficiency metric covers only some research costs. AIDE² shows how to test the claim. MASS shows which components can change. Neither supports sustained autonomous acceleration of general intelligence.

Another easily confused claim is that **AI accelerates company R&D**. [METR's November 2026 assessment](https://metr.org/blog/2026-11-05-anthropic-ai-rd-acceleration-assessment/) estimated that Anthropic models' AECI scores had been growing about **1.9 times** as quickly since October 2025 as before (95% interval for the main fit, 1.5–2.8 times). This is a ratio of benchmark trend slopes. It does not mean model capability doubled or measure AI's causal contribution in a controlled experiment. The report considered alternative explanations, attribution remains uncertain, and much evidence is private. It signals **human–AI research acceleration** without demonstrating that one model independently produced the next.

### What evidence is missing between laboratory studies and real R&D?

When a team says AI wrote most of its code, it reports **adoption**. When a new hire completes a half-day task in two hours with assistance, that measures **local productivity**. When a company's released models improve faster, that is an **organizational output trend**. All three can hold at once while measuring different things. Line counts do not measure research contributions. Time saved by one researcher may move the wait to review or an experiment queue. Data, funding, staffing, choice of problems, and external tooling can all change an organization's trend.

Anthropic's 2026 essay [When AI builds itself](https://www.anthropic.com/institute/recursive-self-improvement) distinguishes tools already involved in research from systems able to design their successors. Several fixed tools and people can divide the former work without one model having every permission. The latter requires evidence that a system can identify new questions, plan tests of hypotheses, handle failures, select and train candidates, evaluate across multiple kinds of tasks, and pass results to a successor. If these steps are undocumented or inaccessible in a public case, the honest conclusion is “no public evidence.” Neither confirmed completion nor impossibility follows.

**Research automation can deliver value well before strong RSI.** Shorter queues for valuable experiments and automatic detection of performance regressions already produce measurable gains. The next question is whether successive systems expand the scope of effective experiments without proportionate increases in human judgment, compute, approval, and verification. Neither a single high score nor an impressive product launch can answer it.

## 4. How to test whether a system improves at improving

Call the system in round t **Sₜ**, comprising weights, harness, and retained research state. It proposes changes, a constrained environment runs candidates, and a verifier selects acceptable versions. Recording scores alone is insufficient. **Sₜ₊₁** must participate in the next round. From the start this process needs two scorecards.

- **Task performance.** How many new tasks can this generation solve at a fixed inference budget?
- **Improvement capability.** Give old and new versions **the same starting point**, **the same research budget**, and new tasks from the same distribution. Which delivers larger independently verified gains? Which finds the first acceptable change sooner?

Attribution becomes difficult if the new improver starts with a stronger target or quietly receives more parallel samples, a stronger judge, or longer runs. Freeze the old improver as a control. Separate model-only, harness-only, and combined changes. Record failed trials and human intervention. Iterate on development tasks and validate on an isolated holdout at predefined intervals. Report the median, variance, and regressions across seeds. Break out at least sampling, tool execution, evaluation, training, and human time. The final measure is **net gain per unit of total cost**, beyond the best score picked in a round.

### Running the loop without rewarding score chasing

A minimal loop has four stages.

1. **Propose.** The current version reads failure traces and constraints, then suggests a few attributable variants. Change scheduling first and try memory summaries next, for example, while avoiding simultaneous changes to model, data, judge, and budget.
2. **Execute.** Test under the same initial conditions and record seeds, software versions, tool calls, runtime, and failures. Keep timeouts, crashes, and failed reviews in the denominator.
3. **Select.** Choose candidates on development tasks, then check them on tasks held out of selection. Verify that success, cost, and regressions meet their thresholds together. If candidates can edit tests, distinguish changes in execution from changes to acceptance criteria. Recheck against an independent read-only copy where needed.
4. **Hand off.** Install only approved changes, retaining the baseline and a rollback point. Observe whether later tasks actually use and benefit from the changes. Without handoff, the system may have produced a pile of proposals that never enter another round.

Loops work more smoothly with fast, reliable feedback. Game outcomes, deterministic program outputs, and elapsed time under fixed constraints can be measured automatically. Complex research is different. A readable paper does not validate its hypothesis. A positive experiment may fail on different data. Two judges from one training lineage do not supply independent cross-validation. **The more open-ended the task, the more important it is to record outcomes separately from evaluator opinions.**

A system can retain several variants. Greedily keeping the highest scorer can produce an attractive but narrow lineage. A few different branches preserve approaches that underperform today but may complement others later. More branches mean more candidates and verification expense. Their value needs testing at a stated budget. Labels such as “evolutionary” or “open-ended” cannot settle it.

### Four controls for four questions

| Question | Appropriate control | Common misreading |
| --- | --- | --- |
| Did the improvement persist? | Compare the fixed original, original plus short notes, and persistent new version on new tasks with one inference budget | Longer prompts or more attempts are described as learning |
| Which layer explains the gain? | Four groups using old/new model × old/new harness on the same tasks and budget | Both change, yet all gains are attributed to weights |
| Did the improver get better? | Start both groups from the same target system and change only the outer improver. Fix evaluation and record actual costs and gains at each step | A higher starting score or more rounds is read as better improvement ability |
| How long does transfer last? | Evaluate this round's unseen tasks before releasing feedback into the next round. Keep another set entirely outside selection. | Repeated experience on the same questions turns memory hits into apparent general ability |

The third row matters especially. Plot independent acceptance scores against cumulative actual cost alongside any plot of best score against iteration count. One proposal can take seconds and another can require retraining, yet each counts as one step. Compare seeds and report curves, completion rates, and failure causes. An advantage that requires a new denominator or removing failures is hardly robust.

### Which gaps do newer benchmarks address?

[SelfImprove-Bench (November 2026)](https://arxiv.org/abs/2611.02797) places exploration, planning, and reasoning in reproducible games. Its G0–G4 levels measure how far performance transfers under changed conditions, beyond the original questions. The authors find uneven gains across generalization levels. This does not predict inevitable regressions in real science. It demonstrates a reporting practice: identify **the source and destination tasks of transfer** alongside any mean.

[AI4AI-Bench (August 2026)](https://arxiv.org/abs/2608.20318) takes a narrower view. Agents receive ten types of frozen training-research repositories and propose new training algorithms. A hidden evaluator runs submissions from scratch under the same procedure as the original algorithm. On its normalized scale, the original scored **0.10**, the benchmark-defined optimum is **1.00**, and the strongest tested system reached **0.25**. This is not 25% accuracy. Many submissions left the learning objective and update rule untouched. Making existing training cheaper and discovering better learning rules can both matter. A benchmark evaluating the latter must distinguish the two. Limited tasks and training budgets cannot establish the full capabilities of frontier labs.

Why look beyond the score? More candidates increase the chance that noise produces a winner. Repeated tuning on a holdout turns it into training data. A model posing questions, answering, and grading may cultivate a style its judge prefers. Agreement need not mean correctness. Games and deterministic unit tests offer relatively easy checks. The value, reproducibility, and side effects of long research projects emerge more slowly. **Verification quality and throughput often constrain the loop more than the speed of candidate generation.**

**Local gains need end-to-end accounting.** As an illustration, halving a stage that takes 30% of the R&D cycle reduces the total cycle by only 15% if everything else stays fixed. More gains may be smaller once human approval, resource queues, or long experiments become bottlenecks. Even gains in every round do not establish a rising rate of improvement across generations.

## 5. Where to start, and where to set boundaries

Practical starting points have **clear goals, inexpensive trials, and reversible changes**. Examples include local code optimization, compiler strategies, verifiable mathematics, and short-cycle training recipes. Keep a fixed control and independent judge before deciding whether to write selected traces into weights. In open-ended research, let AI propose hypotheses, experiments, and counterexamples, with people or independent verifiers deciding what the next generation inherits.

Governance should separate components the system may improve from **powers it cannot change**. Run candidates in isolated environments with bounded budgets. Keep acceptance criteria, holdouts, permissions, and deployment gates under external control, with version histories, rollback, and stopping conditions. Permission to write a candidate patch need not grant permission to change scoring, expand access, or deploy a new version. These distinctions protect both safety and experimental interpretation.

### Calculate payback before automating

Keep two accounts. **Research costs** cover proposals, trials, discarded candidates, retraining, and verification. **Operating returns** cover money and time saved per task after rollout, additional tasks solved, and new regressions. Infrequent work may never amortize research spending.

In a hypothetical example unrelated to any paper, search and verification cost 200,000 tokens once. If the new version saves 2,000 tokens per task at equal quality, it needs about 100 repetitions to break even on tokens alone, before tools, training, labor, and rollback. If the experience applies only 20 times, faster execution may not pay. Broad reuse across similar tasks, or savings in the scarcest experimental resource, can reverse the calculation. **Choose updates on expected reuse value as well as a candidate's score against yesterday's version.**

The November 2026 preprint [The RSI Tax](https://arxiv.org/html/2611.13524v1) provides an engineering comparison. The authors tested six methods and two base models on successive repository and terminal tasks, scoring each task before releasing feedback to the next round. A baseline with only **bounded-length notes** and no candidate search matched or exceeded three complex methods in observed accuracy. Averaged over four model–environment settings, it used **65.6%–71.0%** fewer total tokens. For those three methods, verification accounted for **74.8%–93.6%** of extra improvement-stage tokens. These results concern a specific experiment and exclude parts of the dollar cost. They do not establish universal superiority of notes. They do show the need to account for **failed candidates, changes never reused, and verification itself**. In practice, beat a cheap baseline such as the original system plus a page of notes before moving to complex outer search.

### Why a positive feedback loop does not establish an intelligence explosion

Separate R&D into proposals, verification, execution, and deployment. If AI cuts only proposal costs, it may generate more candidates without increasing the number that can be verified. Further downstream, elapsed experiment time, data quality, hardware supply, and release approval can become bottlenecks. A generation that also invents cheaper, reliable verification or systematically shortens experiments at constant quality could relieve several bottlenecks. **Where improvement occurs determines whether it can compound in the next round.**

Two symmetrical exaggerations are common. One takes a real local gain as proof of general autonomous research. The other dismisses local improvements because an end-to-end loop has yet to be demonstrated. Bounded loops already deliver deployable results. Whether the whole research system can repeatedly take over, reuse its gains, and accelerate calls for independent evidence across generations.

### Deployment starts with environments and permissions

First, use **shadow runs** in which the system proposes and explains candidates while the active version stays in place. Build a replayable failure set and verify that evaluation distinguishes real gains from luck. Second, allow short controlled trials in isolation. Permit edits only to listed components and prevent candidates from accessing the holdout or editing acceptance functions. Third, introduce bounded inheritance. The new version proposes candidates, an external gate approves versions, and rapid rollback remains available. Passing one unit test is no deployment authorization.

Set **both gain and regression thresholds**. Lower average latency can conceal more long-task timeouts, and higher QA scores can conceal less reliable tool calls. Pause handoff for substantial regressions, persistent budget overruns, an irreproducible environment, or a verifier that loses independence. The ability to stop preserves a trustworthy evidence trail.

**When the next headline says AI can evolve itself, ask three questions. What did it change? Did the revised version take over the next round? Is it better at making improvements in independent tests at the same budget?** The first distinguishes a good artifact from a good system. The second checks that the recursive loop closes. The third tests for evidence of accelerating improvement.
