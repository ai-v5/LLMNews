---
title: "Terminal-Bench 2.1: How fixing the tests changed agent scores and rankings"
date: 2026-11-07T05:40:16+08:00
summary: "Revisions to 28 tasks and experiments with time budgets show how agent evaluations depend on models, harnesses, environments and resources. Stable overall rankings can coexist with unreliable small gaps between adjacent products."
section: explainer
label: "Agent evaluation"
tags: ["Terminal-Bench","Agents","Evaluation","Software engineering","Benchmark maintenance"]
demo: false
sources:
  - title: "Benchmarks as Software, paper v1"
    url: "https://arxiv.org/html/2611.08417v1"
  - title: "Paper v1 PDF"
    url: "https://arxiv.org/pdf/2611.08417v1"
  - title: "Abstract and version history"
    url: "https://arxiv.org/abs/2611.08417v1"
  - title: "arXiv cs.AI recent announcements"
    url: "https://arxiv.org/list/cs.AI/recent"
  - title: "Terminal-Bench 2.1 README at a fixed revision"
    url: "https://github.com/harbor-framework/terminal-bench-2-1/blob/12b7565679ce5006230b820666353673a133db93/README.md"
  - title: "Terminal-Bench 2.1 revision discussion, PR #53"
    url: "https://github.com/harbor-framework/terminal-bench-2/pull/53"
  - title: "Official Terminal-Bench 2.1 release notes"
    url: "https://www.tbench.ai/news/terminal-bench-2-1"
permalink: /en/2026/11/07/terminal-bench-continuous-evaluation/
translated_on: '2026-12-26'
source_sha256: 55deb0e90faea071dc2144460abe091521804572425e87dac6107b0099851443
editorial_version: v2
last_modified_at: '2026-12-26'
---


**Information cutoff: November 7, 2026 at 05:40:16 Beijing time.**

The same model can gain more than ten percentage points when only the test tasks change. Two tool frameworks running the same model can show a roughly 20-point gap that almost disappears when the time budget increases. Both observations raise the same question: what does an agent leaderboard measure?

“Benchmarks as Software: Terminal-Bench and the Case for Continuous Benchmarks,” listed in the November 6 arXiv announcements, turns Terminal-Bench's maintenance history into a systematic audit. The paper distinguishes task defects, execution efficiency and model capability, and asks which comparisons survive repairs. This is preprint v1 by E. Kelly Buchanan, Crystal Zhou, Scott W. Linderman and Christopher Ré of Stanford and Cornell, licensed CC BY 4.0. This article analyzes the [paper](https://arxiv.org/html/2611.08417v1) and public code. We did not independently reproduce the experiments.

The timing matters. The authors submitted v1 on **November 5, 2026 at 18:18:39 UTC**, and it appeared in the [November 6 announcements](https://arxiv.org/list/cs.AI/recent). The TB2.1 revisions themselves had been public for months—[PR #53](https://github.com/harbor-framework/terminal-bench-2/pull/53) opened for discussion on March 11. The new contribution is the paper's systematic analysis of the audit and experiments. Neither the first discovery of the problems nor the initial TB2.1 release occurred on the announcement date.

## An agent test task is running software

A static QA test can be approximated as a question, an answer and a scoring rule. A terminal agent test stacks several more layers on top: natural-language instructions, a Docker environment, a reference solution, a grader, and CPU, memory, and runtime budgets. The agent touches all of them through a harness that supplies tools, manages context, and runs the execution loop.

Failure can have different causes. The model may lack a solution, a correct program may finish too late, an updated dependency may break the environment, or a legitimate solution may violate an extra condition imposed by the grader. A final zero does not distinguish them.

The authors call the accumulated divergence after release “benchmark maintenance debt.” Pinning container images cannot eliminate it because execution may access software repositories, model downloads or external APIs. More capable agents may also find legal solutions that task authors overlooked or shortcuts that graders fail to catch. The paper advocates continuously validating existing tasks alongside adding new ones to reduce training contamination. [Paper, sections 1–3](https://arxiv.org/html/2611.08417v1#S1)

## What the 28 revisions represent

Of 89 tasks, 28 needed revision, about 31.5%. Sixteen involved instruction-verification mismatches, 12 post-release drift, and eight environment issues. Categories can overlap, so their counts cannot be added to get the number of affected tasks. The 28 are deduplicated findings from a previous Z.ai audit, community reports and new discoveries. The new process did not discover them all first. [Paper, section 5 and tables 2–3](https://arxiv.org/html/2611.08417v1#S5)

A discrepancy remains in public sources. The paper and official release notes count 28. The pinned [repository README](https://github.com/harbor-framework/terminal-bench-2-1/blob/12b7565679ce5006230b820666353673a133db93/README.md) still says 26, as does the PR summary. This article follows the paper's count. The available evidence cannot say whether document lag, version changes or counting rules explain the gap. The current repository is not assumed to be the experiment snapshot.

In polyglot-c-py, the task asks for source runnable in different languages. The old test also required that the directory contain only the named files. Normal compiler by-products could trigger failure. The revision changed exact directory matching to a check for the target file. It removed an unstated acceptance restriction while leaving the programming work to the agent. [Revision discussion](https://github.com/harbor-framework/terminal-bench-2/pull/53)

Other failures concerned dependencies. The mteb-retrieve task pinned an old mteb, but rebuilding the environment could pull incompatible transformers 5.x. The revision pinned a compatible version. Failure in that environment cannot be read directly as inability to solve a retrieval task. [Dependency revision](https://github.com/harbor-framework/terminal-bench-2/pull/53)

The query-optimize task took a different approach. Its grader checks a database file hash. An agent could alter the database, restore its logical contents and still leave different bytes. The revision explicitly prohibited modifying the database in the instructions. The [pinned task description](https://github.com/harbor-framework/terminal-bench-2-1/blob/12b7565679ce5006230b820666353673a133db93/tasks/query-optimize/instruction.md) uses SQLite. Some repairs change tests and others clarify constraints. The choice depends on what the task originally intended to measure, so accepting more solutions is not a universal objective.

## An automated audit proposes evidence for review

The process gathers task files, execution traces and community reports, then uses an audit agent to classify issues under common rules. A verification phase challenges findings, checks revisions and runs the reference solution. If a known correct solution cannot run or pass, the environment and tests merit priority investigation.

Resource revisions set a minimum feasibility standard. They leave headroom for the reference solution and grader, adjusting binding resources near the original design or to at least 1.5 times observed needs. This makes changes traceable. It cannot guarantee sufficient resources for every reasonable solution or identify a unique fair budget.

The process remains advisory. The implementation permits up to five repair rounds and maintainers review the result. The authors report retrospective precision of 57.1% and recall of 71.4%. They acknowledge that the process helped form the final repair set, precluding a blind test against an independent gold standard. Two strong audit configurations agreed fairly often on primary labels, but agreement alone cannot establish correctness. [Paper, section 4 and appendix A](https://arxiv.org/html/2611.08417v1#S4)

Running a reference solution detects some failures without enumerating every legal path or proving that every wrong solution will fail. Audit agents can help maintainers organize evidence, reproduce problems and review patches. Final judgment still requires oversight.

An external check offers additional evidence. The authors randomly sampled 34 tasks from an 80-task snapshot of Harbor-Index v0.1 under development. Maintainers manually reviewed all 34. The pipeline flagged 14, and 12 turned out to have confirmed defects—about 86% precision. Human review also found missed defects: incorrect reference answers, nondeterministic scoring and instructions allowing two plausible answers. This supports transferability while showing the need for reruns, domain expertise and human inspection. The 86% on this smaller sample cannot be pooled with TB2.1's 57.1% as one audit accuracy figure. [Paper, section 7](https://arxiv.org/html/2611.08417v1#S7)

## Substantial score changes with a broadly stable ranking

The authors compared 19 agent configurations again. TB2.0 and TB2.1 rankings had a Spearman correlation of 0.958, with a task-bootstrap 95% confidence interval of [0.881,0.979]. Overall ordering remained strongly correlated, yet individual scores moved around 12 percentage points and ranks by up to three positions. [Paper, sections 6.1 and 8](https://arxiv.org/html/2611.08417v1#S6.SS1)

Both conclusions matter. High correlation leaves room for consequential repairs, and an individual configuration's gains need not invalidate the entire old leaderboard. Broad strength differences may persist while a few points between adjacent products depend on benchmark version.

Repairs affected configurations in different directions. In table 7, aggregate pass rate for polyglot-c-py rose from 5.0% to 80.0%. For overfull-hbox it fell from 53.3% to 36.7%. In the second case, an earlier environment build failure deprived the grader of a real reference, letting failing outputs slip through. Repairs can reduce both false rejections and false acceptances. [Paper, appendix C.1](https://arxiv.org/html/2611.08417v1#A3.SS1)

Much of the increase came from a few tasks. Five tasks initially passing at 15% or less rose above 50%, accounting for roughly 62.7% of absolute pass-rate change in the modified subset. Of the 28 revised tasks, 19 were labeled hard. Strong configurations may already have been closer to correct solutions, so repairing acceptance boundaries could award them more points. Weaker configurations may still fall short after identical repairs. This is a plausible reading of the distribution, without attributing every gain to an individual defect.

The official release gives Opus 4.6 + Claude Code rising from 58.0% to 70.1%, a 12.1-percentage-point gain for that configuration. It is not an average across models. Some task-level figures differ between the release page and the paper, so the two sets of aggregates stand separately. [Official release notes](https://www.tbench.ai/news/terminal-bench-2-1)

## Why did a 20-point framework gap disappear with more time?

In the time-budget experiment, the authors increased task timeouts to 32 times their original limit for selected configurations. Figure 6 of TB2.1 reports these accuracies:

| Model and harness | Default timeout | 32× timeout |
|---|---:|---:|
| GPT 5.4 / Codex | 74.2% | 74.9% |
| GPT 5.4 / Terminus-2 | 53.9% | 75.3% |
| GPT 5.4 mini / Codex | 67.0% | 68.2% |
| GPT 5.4 mini / Terminus-2 | 37.1% | 62.9% |

GPT 5.4's 20.3-point default-budget harness gap essentially vanishes. The mini gap shrinks from 29.9 to 5.3 points. These figures come from [figure 6 on PDF page 9](https://arxiv.org/pdf/2611.08417v1), avoiding subtraction across different leaderboard versions.

The 32× factor applies to the allowed timeout. Agents can exit early, so it does not imply 32 times the time, tokens or API expense. The extension deliberately departs from the official default protocol and covers only selected configurations. It diagnoses sensitivity rather than supplying a new default leaderboard.

A reasonable interpretation is that completion speed and budget use account for much of the default framework gap. Harnesses still matter. If users will wait only ten minutes, finishing inside ten minutes is a core capability. With an overnight deadline, a different cost-success curve may matter. Define service constraints before comparing systems.

## What the paper leaves open

First, the results cover only the tested tasks, models and configurations. They establish neither that any harness can catch up at any budget nor that more time always helps. Under the extended timeout, some smaller models still timed out, and some tasks stayed unsolved across every tested configuration.

Second, failure proportions have a bounded sample. Appendix C.2's failure breakdown keeps only runs classifiable as passed, completed-but-wrong, or agent timeout, filtering out about 27% of upstream infrastructure exceptions. The state left at timeout is still graded and 11.8% of those runs passed. A timeout therefore need not entail failure. A filtered distribution cannot estimate the overall deployment failure rate. Different harnesses cover different sets of models, so direct comparisons of timeout proportions cannot isolate a causal harness effect.

Finally, an open repository is only a starting point for reproduction. We checked the paper, release materials and files at a pinned commit. We did not rerun the 19 configurations. The authors' project site said to host experimental snapshots was inaccessible during verification. The paper also notes that the continuously maintained audit implementation may differ from its published version.

## Five changes for evaluation teams

These engineering suggestions follow from the evidence. They have not been validated as universal standards by the authors.

1. **Publish run conditions with every score.** Log at least task version or digest, model ID, harness version, inference settings, CPU, memory, timeout, and backend. A model name and percentage alone are insufficient for reproducible, fair comparisons.
2. **Continuously check reference solutions.** Rerun them after environment rebuilds, dependency changes and grader revisions. Keep examples that should pass and examples that should fail to avoid trading false rejections for false acceptances.
3. **Break out failure types.** Track service outages, sandbox faults, grader failures, wrong answers, and timeouts in separate buckets. Publish retry and filtering rules so cleaning cannot silently change what the benchmark measures.
4. **Add budget curves for important comparisons.** Especially for close scores or many timeouts, report success at the business deadline and with a wider budget to distinguish inability from insufficient time under current conditions.
5. **Record version migrations.** Track which tasks changed their instructions, tests or resources, why they changed and how they affected different solutions. Scores on old and new versions cannot simply form one model-progress curve.

The paper pulls the maintenance work behind leaderboards into plain view. A trustworthy agent evaluation states whether its tasks still work, what conditions they ran under, and how failures were classified. When procurement, deployment, and R&D budgets are on the line, those details carry just as much weight as the number at the top.

## Sources and versions

The paper is pinned to arXiv:2611.08417v1. Code was checked at `12b7565679ce5006230b820666353673a133db93`, the official repository HEAD at the time of verification. The authors' experimental commit may differ. The release page and PR discussion can change, and the 26/28 discrepancy remains unexplained. All numerical results are author-reported. We make no claim of independent reproduction.
