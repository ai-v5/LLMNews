---
title: "What Is Recursive Self-Improvement? From Self-Play to AI Improving Its Successors"
permalink: /en/2026/11/15/recursive-self-improvement/
date: 2026-11-15T10:52:31+08:00
summary: "Finding a better answer, leaving behind a stronger system, and making the next round of improvements faster are three different things. From AlphaZero and AlphaEvolve to Darwin Gödel Machine and MASS, here is which link of recursive self-improvement has actually closed."
last_modified_at: "2026-12-22"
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
translated_on: "2026-12-22"
source_sha256: "af6bc56dc2f6facd0e442bdf8c309150c1916d79ba6c4e7a99c63a720f9ae080"
---

**Improving an artifact, leaving behind a stronger self, and getting better at improving the next generation are three very different achievements—yet they routinely get lumped together under RSI.**

Consider a coding agent that runs experiments overnight, uncovers a faster training operator, and goes right back to work the next morning using the same workflow. That is automated R&D: the artifact got better. If it rewrites its own experiment scheduler and every subsequent run adopts that scheduler, the system has kept a persistent upgrade. Go one step further: under the same budget, the new version finds the next batch of useful edits faster on unseen tasks. Only then do we have evidence that the ability to improve improved alongside the output.

This post was revised on November 15, 2026 (Beijing time). Scores and efficiency figures come from each project's original report, listed under its own experimental setup.

## 1. What counts as recursive self-improvement?

Recursive self-improvement (RSI) describes a class of feedback loops rather than a specific model, training algorithm, or framework: **a system helps produce persistent edits to itself, and the edited version enters the next round to help produce more edits.** “Recursive” refers to that version handoff—it requires no recursive function calls in code, and growth need not be exponential.

Start by separating the two meanings people commonly use:

- **A bounded research loop** updates model weights, agent code, long-term memory, tool-use policies, or workflows. Humans can still fix the goal, budget, acceptance criteria, and outer scheduler. Three questions matter: which edits survived, who uses them next round, and who proposes the new edits.
- **Strong RSI in frontier R&D** means an AI system autonomously designs, builds, and validates its successor, which then takes over R&D. That spans hypotheses, data, algorithms, training, and evaluation—far beyond local tuning. [Anthropic's 2026 definition and discussion](https://www.anthropic.com/institute/recursive-self-improvement)

Persistent improvements can live completely outside the weights, chiefly in the harness wrapped around the model—tools, memory, permissions, search, and execution code. A system with frozen weights can still modify itself. Conversely, a fine-tuning run where humans design all the data, rewards, and update logic is just standard training; proving the model can improve its own research process requires separate evidence.

### Drawing the boundary in a laboratory

Say an assistant tunes training recipes for a small model. Its edits fall into distinct tiers with very different implications:

| What the assistant does | What survives a restart | How to classify it |
| --- | --- | --- |
| Reflects twice, revises its answer, and picks the best one within a single round | This task's answer; the next task starts fresh | Extra inference compute, paid per task |
| Saves a stronger training recipe for the model | The recipe; the assistant and its workflow stay the same | Automated R&D improving the artifact |
| Writes a cross-task experimental strategy back into long-term memory, workflow, or weights, and keeps researching with the new version | A reloadable research system able to generate further edits | Bounded recursive loop; transfer and net payoff tested separately |
| Reliably designs and validates stronger successors under the same budget, taking over more human R&D steps | Generational R&D capability and proof of specific human steps replaced | Strong enough to examine strong RSI or compounding acceleration |

Answering “what survives” requires a system boundary drawn up front. Draw it too wide and a company upgrading routine tooling counts as self-improvement; draw it too narrow and you miss a fixed model growing stronger by upgrading its toolchain. The cleanest framing spells out five items: who edits, what gets edited, who accepts, who inherits, and which components stay locked.

One more distinction often gets glossed over: continual learning and improving the learning method are separate capabilities. AlphaZero's network changes so the next round plays better games and supplies tougher opponents, yet only the policy moves—the human-written search, optimization, and reward rules stay frozen. Changing the search policy also requires its own transfer check: memorizing paths in one repository may be worthless in the next.

## 2. Why now? Connecting the links in the feedback chain

In 1965, I. J. Good floated a thought experiment: if machines surpass humans even at designing better machines, the designer itself iterates and may trigger an “intelligence explosion.” That is a conditional argument, with no timeline attached. In the 2000s, the Gödel Machine recast self-modification formally: given fixed axioms, a utility function, and a resource model, it executes a rewrite only after proving it worthwhile. Modern projects borrow Gödel's name, but they largely screen candidates empirically instead of via formal proofs. [Good, 1965](https://doi.org/10.1016/S0065-2458%2808%2960418-0) · [Gödel Machine](https://people.idsia.ch/~juergen/gmweb3/gmweb3.html)

Three pieces gradually clicked together to make real loops possible:

1. **Generating experience.** AlphaZero trained policies via self-play and tree search, with game outcomes supplying the signal; the same algorithm trained a separate model for each board game. STaR turned a model's own correct reasoning traces into training data, still anchored to known answers. DeepSeek-R1-Zero started from a pretrained base, skipped reasoning SFT, and ran RL with rule-based rewards; on AIME 2024 the authors report pass@1 rising **15.6% → 71.0%**, with majority voting at **86.7%** (tracked as a separate metric). What bootstrapped there was learning experience; humans still supplied the pretrained base and GRPO. [AlphaZero, 2018](https://doi.org/10.1126/science.aar6404) · [STaR, 2022](https://arxiv.org/abs/2203.14465) · [R1, 2025, v1 §2.2](https://arxiv.org/html/2501.12948v1)
2. **Executing, verifying, and keeping candidates.** In 2023, FunSearch fed model-generated programs to an evaluator and sampled strong parents from a program database to breed variants. In 2025, AlphaEvolve carried that pattern into production algorithms. In 2026, Karpathy's autoresearch distilled the workflow into something transparent: edit a training script, run for a fixed clock, inspect validation metrics, keep or revert. The script keeps improving while the agent writing it stays fixed. [FunSearch](https://deepmind.google/blog/funsearch-making-new-discoveries-in-mathematical-sciences-using-large-language-models/) · [Original autoresearch repository](https://github.com/karpathy/autoresearch)
3. **Installing upgraded components back into the research system.** Once the target becomes the research agent's code, training-data strategy, or weights, R&D output feeds straight into the next round of R&D. The bottleneck shifts from whether the model can write code to whether we can confirm a real gain that holds up on a different test.

## 3. Leading examples: what changed, and how far does the evidence go?

| Case | What actually changed | How to read the result |
| --- | --- | --- |
| **AlphaZero (2017/2018)** | Self-play data and player weights | A working learning loop; rules, learning algorithm, and research pipeline stayed human-written. |
| **AlphaEvolve (2025)** | Algorithms, programs, and parts of training infrastructure found by evolutionary search | DeepMind reports a **23%** speedup in a key Gemini matrix-multiplication kernel, cutting total training time by about **1%**. Real gains in a specific kernel; humans still trained the next Gemini. |
| **Darwin Gödel Machine (2025)** | The agent rewrites its own file-editing and context code, and descendants keep editing | Paper v2 reports **20% → 50%** on a **200-problem SWE-bench Verified subset** and **14.2% → 30.7%** on full Polyglot. Weights were frozen, and humans designed the archive and parent selection; these are cumulative 80-round gains, with equal-cost and cross-domain transfer accounted for separately. |
| **AIDE² (2026)** | The inner AI research assistant's search procedure, memory, and code | Main run kept the outer improver fixed and accepted seven edits in eight days. A separate “ignition” control (three seeds per group, 50 steps) promoted intermediate AIDE47 to the outer role and landed at **0.780 vs 0.782**—no separation in improvement ability. |
| **MASS (2026)** | Searches multi-agent workflows, writes selected traces back via LoRA, and hands solving, optimizing, and judging to the new weights | After two rounds on Qwen3.6-27B, **score per output token** across four open research tasks hit **1.2–1.6×** baseline. The denominator counts output tokens only, excluding search and training, and raw scores moved both ways. Terminal-Bench 2.0 went **37.5 → 35.2**; SWE-bench Verified went **62.6 → 61.1**. |
| **RSI-Env (2026)** | Passes model, harness, and research state together so accepted versions run the next round | Open-General Self froze weights, pushing GPQA Diamond **65.2% → 73.2%** while SimpleQA dropped **82% → 77.2%**. Another path updated weights and faced trade-offs too. The controller weeds out broken builds, leaving benchmark metrics to move in opposite directions. |

Original results: [AlphaEvolve](https://deepmind.google/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/) · [DGM v2](https://arxiv.org/html/2505.22954v2) · [AIDE² v1, especially §3.6](https://arxiv.org/html/2609.26457v1) · [MASS v1](https://arxiv.org/html/2610.12176v1) · [RSI-Env v1](https://arxiv.org/html/2611.01736v1)

### Search: why did FunSearch and AlphaEvolve make it into production?

FunSearch pairs a creative proposer with a stickler evaluator. Humans define the problem, initial program, and scoring function. An LLM mutates strong candidates from the database, the evaluator executes them, and passing code goes back into the pool. The next round starts from better code while the base model stays the same. DeepMind applied this to cap sets and bin packing; the evaluator did the heavy lifting by checking constructed objects and real program behavior, bypassing how confident the model sounded. [FunSearch account](https://deepmind.google/blog/funsearch-making-new-discoveries-in-mathematical-sciences-using-large-language-models/)

AlphaEvolve applies Gemini models, automated evaluation, and an evolutionary database to more complex programs. Making it into production meant candidates had to respect existing system constraints and beat the real objective. DeepMind reports a scheduling heuristic deployed in Borg that reclaimed roughly **0.7% of global compute** on average—at fleet scale, that is substantial recovered capacity. Meanwhile, the 23% training-kernel speedup translated to roughly 1% off end-to-end training time, a useful reminder to separate kernel wins from full-run numbers. Improving a tool used to build AI and using that tool to evolve the improver itself are two distinct causal chains. [AlphaEvolve account](https://deepmind.google/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/)

### Systems: DGM lets descendants edit code, and AIDE² tests the handoff

DGM places the coding agent itself inside the search archive. An external program picks a parent from history; the parent inspects its own flaws and edits its code; tests decide whether the descendant stays as a branch. Edits target file-editing interfaces, context compression, error retries, and review steps. The mechanism is straightforward: identical weights perform very differently when you change how they observe, act, and remember. Branching lineages also preserve weaker ideas today that may seed stronger paths later. [DGM paper v2](https://arxiv.org/html/2505.22954v2) · [Official account](https://sakana.ai/dgm/) · [Code](https://github.com/jennyzzt/dgm)

Still, look past DGM's headline score. The authors screened candidates on 10 problems, expanded to 50, and finally evaluated the top SWE-bench candidate on 200—which included the earlier 60, so **20% → 50%** overlaps with the selection set. Cross-benchmark transfer was cleaner: a lineage evolved on SWE-bench scored **28.9%** on Polyglot, up from **14.2%** at baseline, separate from the **30.7%** achieved by evolving directly on Polyglot. Then look at the bill: full SWE search cost roughly **$22,000** versus about **$10,000** for the baseline. Even with frozen weights, search and screening burn serious money. “Gödel” here reflects intellectual lineage; candidate edits win through empirical tests.

AIDE² pushes automated research one notch further. An inner assistant researches, writes code, and runs experiments inside a task budget. An outer assistant edits the inner's search procedure, memory, and code, selecting candidates via private evaluation. The main run kept the outer improver fixed, accepted seven edits over eight days, and separately reported held-out benchmark gains—solid proof that a research assistant can be improved automatically. [AIDE² v1, §3](https://arxiv.org/html/2609.26457v1)

To test whether the improver itself got sharper, the authors ran a clean control: both arms started from the same inner **AIDE47**. One promoted that intermediate version to outer improver; the other kept the original **AIDE_human**. Each ran three seeds for 50 steps under identical evaluation. The new outer improver reached its final score neighborhood around step 20 on average, compared to around step 40 for the original, yet final means came out **0.780 versus 0.782**. With that variance and sample size, a sample-efficiency advantage does not hold up, and equal steps and evaluation budgets still leave actual end-to-end cost unequal. What makes this experiment valuable is how cleanly it splits “the edited assistant improved” from “the improver got better at editing.” [§3.6, Figure 7](https://arxiv.org/html/2609.26457v1#S3.SS6)

### Weights: from solving questions to posing and grading them

STaR feeds a model questions with known answers, prompts reasoning traces via a few demonstrations, and fine-tunes on correct traces. For wrong answers, it hands the model the right answer and asks it to rationalize backwards, then uses the updated model for the next round. On the CommonsenseQA **development set**, GPT-J climbed from **60.0%** with direct-answer fine-tuning to **72.5%**. That cuts manual step-by-step trace authoring while human labels still anchor the signal—and checking final answers alone still lets lucky guesses and post-hoc rationalizations slip through. [STaR, Table 1](https://arxiv.org/pdf/2203.14465)

[Self-Rewarding Language Models](https://arxiv.org/html/2401.10020v3) pulls the judge into the loop too. Llama 2 70B generates candidate responses, scores them to build preference data, and iterates DPO, seeded with human instruction data and judge examples filtered by human preferences. From M1 to M3, MT-Bench rose **6.78 → 7.25**, and agreement with held-out human preferences climbed **78.7% → 81.7%**, alongside much longer average replies. Separating genuine judging skill from length bias and self-confirmation takes extra checks: whenever a model both competes and judges, agreement and actual performance have to be measured separately.

DeepSeek-R1-Zero trades part of its supervision for verifiable math and code outcome rewards, skipping reasoning SFT; humans still provide problems, verifiable rules, and GRPO. The full R1 release added cold-start data and multi-stage training, showing that chasing purely verifiable rewards leaves readability and language consistency behind. [Absolute Zero (AZR)](https://arxiv.org/html/2505.03335v1) moves curriculum choice into the loop as well: one pretrained model poses and solves problems while an executor returns verifiable code feedback. On Qwen2.5-Coder-7B, the authors report an equally weighted code-and-math average of **50.4**, **10.2 percentage points** above baseline. “Zero data” refers to zero external questions and answers in that post-training phase; pretraining data, execution sandboxes, and reward design remain human-built. The concrete step forward is the model helping construct its own curriculum.

### Nested loops: what do MASS and RSI-Env pass to the next generation?

MASS's inner loop lets models propose, run, and evaluate multi-agent workflows—deciding who verifies facts, who solves, and which intermediate notes pass forward. The outer loop LoRA-tunes on selected trajectories so updated weights take over solving, optimizing, and evaluating. In design terms, it turns tactics found during search into reusable model behavior, though performance on unfamiliar tasks still needs verification. The [open implementation](https://github.com/SakanaAI/mass) is public for inspection. Keep in mind that the table's score-per-output-token metric omits search and training overhead, and two familiar coding benchmarks dipped. [MASS v1](https://arxiv.org/html/2610.12176v1)

Appendix C's MLR-Bench subset makes the accounting crystal clear. After two rounds, submitted papers rose from **31/60 → 50/60** (missing papers scored zero), a real jump in completion. Mean score across submitted papers shifted from **3.07 → 2.88**, but across different sets of finished tasks—comparing those two means mixes task-difficulty shift into quality. A paired sign test over 12 task means returned **p=0.2266**, leaving cross-task gains statistically weak. Across 180 runs, the delegation tool fired zero times, so delegation explains none of the transfer. The engineering takeaway is simple: **track completion rate, conditional quality, and resource efficiency on separate lines.** [MASS, Appendix C](https://arxiv.org/html/2610.12176v1#A3)

RSI-Env centers on version handoff: it persists research state, allows harness edits or model training, and in its Self setting passes builds that clear basic controller checks to the next round. The controller separates “it runs” from “it improved.” Open-General Self froze weights and lifted GPQA Diamond through harness edits while SimpleQA slid; Knowledge Self updated weights and reported SimpleQA avg@3 of **82% → 85% → 88%**, with mixed moves across other benchmarks. Version handoff is a mechanism; across-the-board improvement is an empirical claim. Identical wall-clock caps can also mask very different compute consumption. [RSI-Env v1](https://arxiv.org/html/2611.01736v1)

**Put AIDE² and MASS side by side and the picture snaps into focus.** AIDE² shows how to split “the system improved” from “the system improved at improving,” and its handoff control came up short of clear gains. MASS actually connects search to weight updates, handing solving, optimization, and judging across rounds in a bounded setup—though sharing one model family correlates errors and its efficiency metric misses part of the R&D bill. One teaches how to measure the claim; the other shows how deep edits can go. Both remain far from sustained autonomous acceleration of general intelligence.

Another claim that often gets conflated is “AI accelerates company R&D.” [METR's November 2026 assessment](https://metr.org/blog/2026-11-05-anthropic-ai-rd-acceleration-assessment/) estimated that Anthropic models' AECI score growth rate since October 2025 ran at roughly **1.9×** its prior slope (95% CI for the main fit: **1.5–2.8×**). That figure is a ratio of benchmark trend slopes; the report weighs alternative explanations, attribution stays uncertain, and much underlying evidence is private. Treat it as a signal of **human–AI R&D acceleration**, well short of one generation independently building the next.

### What evidence is missing between laboratory studies and real R&D?

When a team says AI writes most of its code, that is **adoption**. When a new hire finishes a half-day task in two hours with an assistant, that is **local productivity**. When a company's model releases accelerate, that is an **organizational output trend**. All three can be true simultaneously while measuring completely different things. Line counts miss research impact; time saved by an individual often moves the wait to code review or experiment queues; and org-level slopes mix in data, funding, hiring, problem selection, and external tooling.

Anthropic's 2026 essay [When AI builds itself](https://www.anthropic.com/institute/recursive-self-improvement) draws a crisp line between “existing tools participate in R&D” and “a system designs its own successor.” The former works with several fixed tools plus human coordination. The latter requires seeing a system identify new questions, plan hypothesis tests, handle failures, pick and train candidates, evaluate across task families, and hand off to a successor. When public reports leave those links undocumented, I mark them “no public evidence”—neither claiming success nor ruling it out.

Fortunately, R&D automation pays for itself long before strong RSI arrives. Trimming queues for high-value experiments and catching performance regressions automatically already yield verifiable returns. The next milestone worth tracking is whether successive generations widen the scope of effective experiments without scaling human judgment, compute, approvals, and verification in lockstep. Single high scores and launch demos cannot answer that.

## 4. How to test whether a system improves at improving

Call round t's system **Sₜ** (weights, harness, and retained research state). It proposes edits, a sandboxed environment runs candidates, a verifier picks acceptable versions, and then **Sₜ₊₁** actually enters the next round. Track two scorecards from day one:

- **Task performance.** At a fixed inference budget, how many new tasks does this generation solve?
- **Improvement capability.** Give old and new versions the same starting point, the same R&D budget, and new tasks from the same distribution. Which produces larger independently verified gains? Which finds the first accepted edit faster?

Quietly handing the new version a stronger starting point, more parallel samples, a better judge, or longer runtimes breaks attribution immediately. Run the frozen old improver as a control. Factor model-only, harness-only, and combined changes into separate arms. Log every failed run and human intervention. Iterate on dev tasks, check an isolated holdout on a fixed cadence, and report medians, variance, and regressions across seeds. Split budgets into at least sampling, tool execution, evaluation, training, and human time. Judge the result by **net gain per unit of total cost**, not the single highest score of a run.

### Running the loop without rewarding score chasing

A minimal closed loop takes four stages:

1. **Propose.** The current version reads failure traces and constraints, then proposes a few attributable variants. Change scheduling first and memory summaries next—one variable at a time.
2. **Execute.** Run under identical initial conditions, recording seeds, software versions, tool calls, runtime, and failures. Keep timeouts, crashes, and rejected runs inside the denominator.
3. **Select.** Pick candidates on dev tasks, then test them on tasks excluded from selection; success rate, cost, and regressions must clear the bar together. If candidates can edit test code, check whether execution changed or acceptance criteria moved, verifying against an independent read-only copy when needed.
4. **Hand off.** Install only approved edits while keeping the baseline and a rollback point. Confirm later tasks actually invoke and benefit from the change. Without handoff, you just generated a stack of unread proposals.

Loops run cleanly where feedback is fast and deterministic: game outcomes, deterministic program outputs, runtime under fixed constraints. Open-ended research is messier. Fluent prose says nothing about whether a hypothesis holds; a positive run can collapse on fresh data; two judges from the same training lineage vote with correlated blind spots. The more open-ended the task, the more strictly you have to log real outcomes separately from judge opinions.

Keeping a single greedy winner also has a trade-off: it carves a tidy yet narrow path. Maintaining a few diverse branches preserves ideas that trail today and pay off later, at the cost of extra candidates and verification spend. Let a fixed-budget test settle which policy wins.

### Four controls for four questions

| Question | Appropriate control | Common misreading |
| --- | --- | --- |
| Did the improvement persist? | Compare the fixed original, original plus short notes, and persistent new version on new tasks under one inference budget | Longer prompts or more retries get billed as learning |
| Which layer explains the gain? | Run four arms on identical tasks and budgets: old/new model × old/new harness | Both layers change and weights get all the credit |
| Did the improver get better? | Start both arms from the same target system and swap only the outer improver; fix evaluation and log real cost and gain per step | Higher starting scores or extra rounds get read as better improvement ability |
| How long does transfer last? | Score this round's unseen tasks before feeding results forward; keep a separate set untouched by selection | Repeated hits on the same problems get mistaken for general capability |

Row three deserves special care. **Plot cumulative actual cost against independently verified score** alongside any best-score-versus-iteration chart. A proposal that takes seconds and a retraining run that takes hours both count as “one step,” hiding orders of magnitude in cost. Lay out multi-seed curves, completion rates, and failure causes; an edge that vanishes once failures stay in the denominator is fragile.

### Which gaps do newer benchmarks address?

[SelfImprove-Bench (November 2026)](https://arxiv.org/abs/2611.02797) puts exploration, planning, and reasoning inside reproducible games with G0–G4 generalization tiers, measuring how far skills carry as conditions shift. Existing methods show uneven gains across tiers. The practical habit to adopt from it is simple: report which source task transferred to which target task instead of publishing one headline average.

[AI4AI-Bench (August 2026)](https://arxiv.org/abs/2608.20318) narrows the lens to training-algorithm R&D. Agents get ten classes of frozen training repositories and propose new training algorithms; a hidden evaluator runs each submission from scratch under the same procedure as baseline. On the normalized scale, baseline scores **0.10**, the defined optimum is **1.00**, and the best tested system hit **0.25**—a normalized index far below optimum, distinct from 25% accuracy. Many submissions left the objective and update rule untouched. Cheaper training and better learning rules both matter, so benchmarks targeting the latter have to separate them. With limited tasks and compute budgets, this measures one well-scoped slice of frontier research.

Raw scores mislead easily. More candidates raise the odds of a lucky noise winner; peeking repeatedly at a holdout quietly turns it into training data; a model that poses, answers, and grades its own work optimizes for its judge's style, drifting away from correctness even as agreement climbs. In long-horizon research, value, reproducibility, and side effects take time to surface. Verification quality and throughput usually bottleneck the loop long before candidate generation speed does.

End-to-end accounting keeps percentages honest too. Suppose a stage takes **30%** of the R&D cycle and you cut it in half with everything else fixed: total cycle time drops just **15%**. Once human approvals, resource queues, or long training runs take over as the bottleneck, later gains shrink further. Improving every round and accelerating the rate of improvement across generations are separate claims.

## 5. Where to start, and where to set boundaries

Start where goals are **clear, trials are cheap, and edits are reversible**: local code optimization, compiler strategies, verifiable math, and short-cycle training recipes. Put fixed controls and independent judges in place first, then decide whether winning traces belong in the weights. For open-ended research, let AI draft hypotheses, experiments, and counterexamples while humans or independent verifiers decide what the next generation inherits.

On governance, split editable components from locked powers. Run candidates in isolated, budget-capped sandboxes; keep acceptance rules, holdouts, permissions, and deployment gates external; maintain full version histories, rollback paths, and stop conditions. Writing a candidate patch confers zero authority to alter scoring, widen permissions, or ship. That boundary serves both safety and clean experimental attribution.

### Calculate payback before automating

Keep two ledgers. The **R&D ledger** tracks proposals, trials, discarded runs, retraining, and verification. The **operating ledger** tracks per-task dollars and latency saved after rollout, extra tasks solved, and new regressions. Low-frequency workloads rarely pay back their R&D spend.

Take a rough back-of-the-envelope example (unrelated to any paper): search plus verification burns **200,000 tokens** once, and the new version saves **2,000 tokens** per task at equal quality. You need about **100 repetitions** just to break even on tokens, before tools, training, labor, and rollback. If the trick applies only **20 times**, faster execution loses money. Broad reuse across similar tasks—or freeing the scarcest experiment compute—flips that math. Judge an update on expected reuse value, rather than how many points it cleared yesterday's run.

The November 2026 preprint [The RSI Tax](https://arxiv.org/html/2611.13524v1) puts hard numbers on this trade-off. Across continuous repository and terminal task streams, the authors evaluated six methods and two base models, scoring each task before passing feedback forward. A baseline keeping only **bounded-length notes** with zero candidate search matched or beat three complex methods in observed accuracy while burning **65.6%–71.0%** fewer total tokens across four model–environment settings. For those three methods, verification alone swallowed **74.8%–93.6%** of extra improvement-stage tokens—nearly all of the overhead went into checking candidates. Those numbers cover token spend on continuous task streams (full dollar bills are tallied separately), and the engineering lesson is blunt: account for failed candidates, un-reused edits, and verification itself. My recommendation is to beat “baseline plus a one-page note” before paying for complex outer search.

### Why a positive feedback loop does not establish an intelligence explosion

Break end-to-end R&D into proposal, verification, execution, and deployment. If AI only drives down proposal costs, candidate volume spikes while verified throughput stalls; further downstream, wall-clock experiment time, data quality, hardware supply, and release approvals cap output. Conversely, a generation that invents cheaper, reliable verification—or cuts experiment time at constant quality—loosens several bottlenecks at once. Where a gain lands determines whether it compounds into the next round.

Watch out for two symmetric exaggerations: treating genuine local gains as proof of general autonomous R&D, or dismissing local wins because the full loop remains open. Today's reality sits between them. Bounded loops already ship deployable engineering value; whether the full research stack can repeatedly hand off, reuse, and accelerate still awaits cross-generational independent evidence.

### Deployment starts with environments and permissions

1. **Shadow runs.** Let the system propose edits and rationales without touching production. Build a replayable failure set and confirm evaluation separates real gains from luck.
2. **Short isolated trials.** Restrict edits to an explicit allowlist of components, locking the holdout and acceptance functions inside isolated short-cycle comparisons.
3. **Bounded inheritance.** Only then let the new version keep proposing candidates, behind an external approval gate with rapid rollback intact. Passing a unit test leaves the deployment gate unopened.

Enforce **both gain and regression thresholds**. Lower average latency can hide a spike in long-task timeouts; higher QA scores can hide brittle tool calls. Pause handoff immediately on clear regressions, chronic budget overruns, irreproducible runs, or compromised verifier independence. Stopping cleanly confirms the evidence trail still works.

**Next time a headline claims AI evolves itself, ask three questions: What did it change? Did the new version take over the next round? Under the same budget and independent tests, did it actually get better at improving?** The first separates a strong artifact from a stronger system, the second checks whether the recursive loop closes, and the third tests whether improvement is genuinely accelerating.
