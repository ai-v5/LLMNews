---
title: "Terminal-Bench 2.1: Fix the tests, keep the model — how agent scores and rankings shift"
date: 2026-11-07T05:40:16+08:00
summary: "Using 28 task revisions and a 32x timeout experiment, a Terminal-Bench audit paper shows that agent leaderboards measure models, harnesses, environments, and resource budgets all at once. Overall ordering holds up, yet gaps of a few points between neighbors swing with the benchmark version."
last_modified_at: "2026-12-22"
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
translated_on: "2026-12-22"
source_sha256: "a8fc624074d38c7da512235d1e7a2fee5eab0853f1bb78c5b0f41acfc77f33a6"
---

Fix the test tasks without touching the model, and scores jump by more than ten percentage points. Keep the model fixed, swap the harness, and a roughly 20-point gap almost vanishes once timeouts open up. Before reading an agent leaderboard, figure out what it is actually measuring.

“Benchmarks as Software: Terminal-Bench and the Case for Continuous Benchmarks,” listed in the November 6 arXiv announcements, turns Terminal-Bench's maintenance history into a systematic audit. This [preprint v1](https://arxiv.org/html/2611.08417v1) by E. Kelly Buchanan, Crystal Zhou, Scott W. Linderman, and Christopher Ré of Stanford and Cornell (CC BY 4.0) separates task defects, execution efficiency, and model capability, then answers the practical question: after the fixes land, which rankings survive?

First, the timeline. The authors submitted v1 on November 5, 2026 at 18:18:39 UTC, and it hit the [arXiv cs.AI announcements](https://arxiv.org/list/cs.AI/recent) the next day. The TB2.1 revisions themselves had been public for months—[PR #53](https://github.com/harbor-framework/terminal-bench-2/pull/53) opened for discussion on March 11. What is new here is the paper's full write-up of the audit pipeline and experimental findings.

## An agent test task is running software

A static QA benchmark reduces to three pieces: a question, an answer, and a scoring rule. A terminal agent test stacks several more layers on top: natural-language instructions, a Docker environment, a reference solution, a grader, and CPU, memory, and runtime budgets. The agent touches all of them through a harness that supplies tools, manages context, and runs the execution loop.

So a single zero can hide four completely different failures: the model never found a solution; a working program ran out of time; a dependency update broke the environment; or a valid solution tripped an extra rule inside the grader. Final scores mash all four together.

The authors call the drift that piles up post-release “benchmark maintenance debt.” Pinning container images stops only part of it, because execution still hits software repositories, model downloads, and external APIs. Stronger models add another twist: they find legitimate solutions task authors overlooked, and shortcuts graders fail to block. The paper argues for running both tracks together—ship fresh tasks to blunt training contamination, and keep validating old ones. [Paper, sections 1–3](https://arxiv.org/html/2611.08417v1#S1)

## What the 28 revisions actually fixed

Out of 89 tasks, 28 were revised—about 31.5%. Sixteen involved instruction-verification mismatches, 12 post-release drift, and eight environment issues. One task can fall into more than one bucket, so those three counts overlap. The 28 deduplicated items combine an earlier Z.ai audit, community issues, and new findings surfaced by the pipeline. [Paper, section 5 and tables 2–3](https://arxiv.org/html/2611.08417v1#S5)

One count diverges across public sources: the paper and official release notes report 28 tasks, while the pinned [repository README](https://github.com/harbor-framework/terminal-bench-2-1/blob/12b7565679ce5006230b820666353673a133db93/README.md) and PR summary still list 26. The rest of this piece uses the paper's count of 28; public materials offer no explanation for the two-task gap, and the current repo may differ from the snapshot behind the paper's experiments.

Three examples show what changed in practice:

- `polyglot-c-py` asks for source code runnable in multiple languages, yet the old test insisted the directory contain only the named files. Normal compiler artifacts could trigger a fail. The PR replaced exact directory matching with a check that the target file exists, stripping out an unstated acceptance hurdle. [Revision discussion](https://github.com/harbor-framework/terminal-bench-2/pull/53)
- `mteb-retrieve` pinned an old `mteb` release, but rebuilding the image could pull in an incompatible `transformers 5.x`. The fix pinned a compatible version too. Failures there reflect a shifting dependency matrix rather than retrieval ability. [Dependency revision](https://github.com/harbor-framework/terminal-bench-2/pull/53)
- `query-optimize` (based on SQLite in the [pinned task description](https://github.com/harbor-framework/terminal-bench-2-1/blob/12b7565679ce5006230b820666353673a133db93/tasks/query-optimize/instruction.md)) went the other way. Its grader checks a database file hash, so an agent that edits the file and restores its logical contents can still miss byte-for-byte equality. The revision added an explicit “do not modify the database” rule to the instructions.

Whether to edit the test or tighten the prompt comes down to what the task meant to measure; loosening checks blindly just softens the benchmark.

## Automated audits gather evidence; humans make the call

The pipeline collects task files, past execution traces, and community reports, sends an audit agent to classify issues under uniform rules, and hands the output to a verification stage that challenges findings, inspects patches, and runs the reference solution. When a known-good solution cannot run or pass the grader, the environment and tests go straight to the top of the triage queue.

Resource revisions follow a minimum-feasibility bar: leave headroom for the reference solution and grader, setting tight resources near the original design or to at least 1.5× observed needs. That keeps changes traceable around the baseline of getting the reference solution through; budgets for alternative valid solutions and whether a single “fair budget” exists require separate judgment.

The pipeline proposes patches—up to five repair rounds in the paper's implementation—and maintainers make the final call. Retrospective precision is 57.1% and recall is 71.4%, measured on the final repair set the pipeline helped assemble. Two strong audit configurations agreed closely on primary labels, yet agreement remains a lead rather than a verdict. In practice, running the reference solution verifies one known path; valid solutions are hard to enumerate, and bad ones need their own checks to catch. Audit agents earn their keep organizing clues, reproducing bugs, and pre-reviewing patches, with humans signing off. [Paper, section 4 and appendix A](https://arxiv.org/html/2611.08417v1#S4)

An external check backs that up. From an 80-task snapshot of Harbor-Index v0.1 under development, the authors randomly sampled 34 tasks and had maintainers review every one manually. The pipeline flagged 14, and 12 turned out to have confirmed defects—about 86% precision. Human reviewers still caught misses: wrong reference answers, nondeterministic grading, and instructions allowing two reasonable answers. The pipeline transfers to a new benchmark, provided reruns, domain expertise, and human review stay in the loop. That 86% covers the 34-task Harbor-Index sample and sits separate from TB2.1's 57.1%. [Paper, section 7](https://arxiv.org/html/2611.08417v1#S7)

## Individual scores swing sharply, yet overall rankings hold up

Re-evaluating 19 agent configurations yielded a Spearman correlation of 0.958 between TB2.0 and TB2.1 rankings, with a task-bootstrap 95% confidence interval of [0.881, 0.979]. Still, individual scores moved by roughly 12 percentage points and ranks shifted by up to three spots. [Paper, sections 6.1 and 8](https://arxiv.org/html/2611.08417v1#S6.SS1)

Read both numbers together. The broad tiers hold—the top group is still roughly the same cast—yet comparing two neighboring products separated by a few points leaves you exposed to whichever benchmark version you picked.

Fixes also moved scores in both directions. In table 7, aggregate pass rate on `polyglot-c-py` jumped from 5.0% to 80.0%, while `overfull-hbox` dropped from 53.3% to 36.7%. In the second case, an earlier environment build failure deprived the grader of a real reference, letting failing outputs slip through. Proper repairs weed out false rejections and false acceptances alike. [Paper, appendix C.1](https://arxiv.org/html/2611.08417v1#A3.SS1)

Gains clustered heavily in a handful of tasks. Five tasks starting at 15% pass rate or below climbed past 50%, driving about 62.7% of the absolute pass-rate change across the modified subset. Nineteen of the 28 revised tasks carry a hard label. Stronger configurations were already closer to working answers, so clearing a broken check immediately converted into points; weaker ones got the same fixes and still fell short of the bar. Pinning a given jump to one specific defect still requires checking the per-task logs.

The official release notes separately report `Opus 4.6 + Claude Code` climbing from 58.0% to 70.1%, up 12.1 percentage points for that single configuration. Some task-level figures differ between the release page and the paper, so the two sets of aggregates stand separately. [Official release notes](https://www.tbench.ai/news/terminal-bench-2-1)

## Where did the 20-point harness gap go under a longer timeout?

The paper's most eye-opening experiment relaxes task timeouts to 32× their default for selected configurations. Figure 6 of TB2.1 reports these accuracies:

| Model and harness | Default timeout | 32× timeout |
|---|---:|---:|
| GPT 5.4 / Codex | 74.2% | 74.9% |
| GPT 5.4 / Terminus-2 | 53.9% | 75.3% |
| GPT 5.4 mini / Codex | 67.0% | 68.2% |
| GPT 5.4 mini / Terminus-2 | 37.1% | 62.9% |

GPT 5.4's 20.3-point default-budget harness gap essentially vanishes. The mini gap drops from 29.9 percentage points to 5.3. These numbers come straight from [figure 6 on PDF page 9](https://arxiv.org/pdf/2611.08417v1), measured inside one experimental setup.

The 32× multiplier raises the allowed timeout ceiling. Agents exit early once finished, so actual wall time, tokens, and API bills follow real execution. The run deliberately steps outside the default protocol and tests selected configurations as a sensitivity diagnostic.

The takeaway is plain: under default deadlines, completion speed and budget consumption drive a huge slice of the harness gap. In production, the harness still makes or breaks the workflow. If users will wait only ten minutes, finishing inside ten minutes is a core capability. If jobs can run overnight, evaluate a different cost-versus-success curve. Lock down your service constraint before picking a winner.

## Where these results stop

These findings cover the tasks, models, and configurations tested in the paper. Under the extended timeout, some smaller models still timed out, and some tasks stayed unsolved across every tested configuration.

Appendix C.2's failure breakdown keeps only runs classifiable as passed, completed-but-wrong, or agent timeout, filtering out about 27% of upstream infrastructure exceptions. States left behind at timeout are still graded, and 11.8% of them passed—so timeouts still turn out valid solutions. Estimating total production failure rates requires putting those filtered infrastructure errors back in, and because different harnesses ran different model sets, timeout rates reflect each pairing as a whole.

The authors' project site slated to host experimental snapshots was unreachable during inspection, and the actively maintained audit implementation keeps evolving past v1 of the paper.

## Five changes evaluation teams should make

If you run agent evaluations, start with these five moves:

1. **Publish run conditions with every score.** Log at least task version or digest, model ID, harness version, inference settings, CPU, memory, timeout, and backend. A model name beside a percentage supports neither reproduction nor fair comparison.
2. **Put reference solutions into continuous checks.** Rerun them after every image rebuild, dependency bump, and grader edit. Keep representative pass and fail cases alongside them so fixing false rejections never turns into false acceptances.
3. **Break out failure types.** Track service outages, sandbox faults, grader failures, wrong answers, and timeouts in separate buckets. Publish retry and filtering rules so data cleaning never quietly shifts what you measure.
4. **Add budget curves to close comparisons.** Whenever scores cluster tightly or timeouts spike, report success both at the business deadline and under a looser budget to separate “cannot solve” from “ran out of time.”
5. **Keep a version migration log.** Record whether each task changed its instructions, tests, or resources, why it changed, and which solution styles felt the impact. Plot old and new versions separately instead of stitching them into one progress line.

The paper pulls the maintenance work behind leaderboards into plain view. A trustworthy agent evaluation states whether its tasks still work, what conditions they ran under, and how failures were classified. When procurement, deployment, and R&D budgets are on the line, those details carry just as much weight as the number at the top.

## Versions and references

The paper is pinned to arXiv:2611.08417v1. Code was checked at commit `12b7565679ce5006230b820666353673a133db93`, the official repository HEAD at the time of inspection, which may differ from the commit used in the authors' experiments. The official release notes and PR #53 thread are live, mutable pages, and the discrepancy between 28 tasks in the paper and 26 in the README and PR summary has no public explanation.
