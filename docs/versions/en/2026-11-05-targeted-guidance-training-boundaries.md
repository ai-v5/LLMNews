---
permalink: /en/2026/11/05/targeted-guidance-training-boundaries/v1/
layout: post
section: explainer
title: "Targeted Guidance asks whether coding agents can learn new requirements and preserve task performance"
date: 2026-11-05T05:48:00+08:00
summary: "Cursor and Berkeley use textual feedback at the point of failure for self-distillation. The results address behavioral adaptation and training stability. Deployment still calls for independent evaluation, feedback quality tests and a noninferiority test on the main task."
label: "Post-training and agents"
tags: [reinforcement learning, self-distillation, coding agents]
demo: false
sources:
  - title: "Targeted Guidance v1 abstract and version history"
    url: "https://arxiv.org/abs/2611.05266v1"
  - title: "Targeted Guidance v1 full text"
    url: "https://arxiv.org/html/2611.05266v1"
  - title: "arXiv recent machine learning announcements"
    url: "https://arxiv.org/list/cs.LG/recent?show=2000"
  - title: "arXiv publication and announcement policy"
    url: "https://info.arxiv.org/help/availability.html"
  - title: "Original DeepSeekMath paper"
    url: "https://arxiv.org/abs/2402.03300"
translated_on: "2026-12-03"
source_sha256: c12fdaceda63ffd2137a3de652cb8f8769aafb4284863f273f692bb209fdb890
lang: en
version_of: /en/2026/11/05/targeted-guidance-training-boundaries/
alternate: /2026/11/05/targeted-guidance-training-boundaries/v1/
---

Adding a requirement to a coding agent’s prompt is often easy. Getting the model to follow it reliably is harder. A team may want output that is easier to review or tool calls that follow a new protocol while preserving its code-fix success rate. For a post-training team, those goals require two acceptance tests. Has the model learned the new behavior? Has it retained its existing ability?

“Stabilizing On-Policy Targeted Guidance in Agentic Reinforcement Learning,” from Cursor Research and UC Berkeley, offers an experiment worth reproducing. Its contribution concerns behavioral adaptation. It makes no claim to a new coding leaderboard record.

## What the paper establishes

Targeted Guidance takes trajectories sampled by the model itself, inserts a hint before a failed turn and uses the same weights with the hint as a teacher. It applies token-level KL distillation only to the failed turn and retains the individual RL rewards. The teacher supplies a probability distribution without generating an entire alternative trajectory. For Qwen3-Coder-30B after additional SFT, training-time Markdown compliance reached 0.85 ± 0.09, versus 0 for the GRPO control. Coding pass rates were 0.33 ± 0.05 and 0.33 ± 0.07, respectively. The ± values are standard deviations over the last 32 training steps, distinct from confidence intervals across seeds.

Key ablations show that continuously applying feedback to every turn, or removing the corresponding reward, can hurt coding performance. Excessive distillation weights destabilized training, while including thinking tokens reduced metric oscillations. The experiments evaluated style and format requirements in multiround software engineering. The feedback still required human design. [Method, Table 1 and ablations](https://arxiv.org/html/2611.05266v1)

Replication also requires matching the training conditions. The authors ran 200 steps with 32 groups per batch and 32 rollouts per group, one epoch over tasks and asynchronous RL. The trainer calculates KL over the full vocabulary and stops gradients through the teacher branch. Avoiding a complete alternative rollout still requires an extra forward pass for the teacher distribution. [Training setup and cost](https://arxiv.org/html/2611.05266v1) At verification time, we found no explicit public link in the paper or on the authors’ websites to an official implementation, trained weights or complete reproduction data.

These results do not establish noninferiority on an independent test set. Variation over the final training steps and uncertainty about generalization to new problems are different quantities. Identical point estimates of 0.33 do not establish that coding capability was preserved.

## Test what the model can do and how often it does it

Two faults can produce the same low compliance rate. The model may lack the ability to meet the requirement, or it may succeed when explicitly reminded yet rarely choose that behavior during normal operation. Each fault may call for a different fix.

GRPO is an existing policy optimization method introduced by DeepSeekMath. The [original DeepSeekMath paper](https://arxiv.org/abs/2402.03300) provides the algorithmic background. Beyond choosing an optimizer, an engineering team should ask whether its training samples contain enough successful experiences or mainly repeat similar failures.

We propose a diagnostic that the paper has not validated. Test a normal prompt and an explicit corrective prompt on the same held-out states. If the latter consistently improves compliance without hurting code test results, the difference may provide a learning signal. If the hint still fails, investing in distillation may be premature. Tool documentation, underlying capabilities or the feedback itself may need work first.

Also test for side effects. Does “explain your changes” cause the agent to stop making edits? Does “ask for approval first” stall tasks that have already been authorized? These are test designs, separate from the failures reported in the paper. Behavioral requirements need explicit conditions of applicability. Counting occurrences of a phrase misses that distinction.

## Policy distributions and reward supervision have different jobs

A reward answers how many points an action earned. A policy distribution specifies what the model is likely to output next. Learning the distributional change caused by a hint does not establish that the final action is more accurate. A more probable answer may simply be a more fluent mistake. Conversely, a poor final score does not necessarily identify the local expression that needs changing.

This distinction suggests a rationale for gating distillation to failed turns. A compliant turn may still have a different probability distribution when prompted. Chasing that difference could merely make the model resemble its reminded self more closely without improving the task. Removing that learning pressure leaves optimization capacity for unmet requirements. This explains the motivation and makes no guarantee of convergence.

The role of thinking tokens also admits more than one explanation. If the model plans before answering, changing only the final answer while leaving the planning process untouched could create an inconsistency. Extending supervision into planning may allow multiple requirements to affect the decision before the answer is generated. The observations fit this interpretation but do not establish causality. A requirement’s appearance in a reasoning trace alone cannot explain the improved stability. Further controls could match token budgets, hide planning text and vary reasoning length to distinguish changes to planning from extra supervision or sequence length effects.

## A replication that could inform a deployment decision

The following is our proposed validation plan. We have not carried it out.

**Prespecify the acceptable loss on the main task.** Choose a tolerance before seeing results. Report compliance with the new requirement, coding task success and the proportion satisfying both on an independent test set. Two marginal averages can obscure cases where style improves but the more important tasks fail.

**Give controls equal budgets.** Hold training data, inference budget and tuning budget fixed when comparing a baseline, rewards alone, feedback learning alone and their combination. Longer training, more screened prompts or more hyperparameter trials can confound apparent algorithmic gains. Report elapsed time and memory use separately. Both inform purchasing and deployment decisions better than a step count alone.

**Separate task difficulty from behavioral complexity.** Start with machine-checkable argument formats, add expression rules requiring semantic judgments, then test requirements that can interfere with execution. Use unseen tasks and repositories at each level to distinguish memorized formatting from behavioral control that transfers to new settings.

**Include deliberately imperfect feedback.** Stress-test with correct hints, irrelevant hints and a small share of wrong ones to measure sensitivity to feedback quality. Feedback providers make mistakes. If stability requires nearly perfect judgments, that prerequisite belongs in the deployment cost.

**Use multiple seeds and independent problems to estimate uncertainty.** Repeated training measures reproducibility of the training process. Independent test problems measure uncertainty about the task distribution. Report the two separately and avoid treating highly correlated examples from shared repositories or similar tasks as independent observations.

## Where the method applies matters more than a higher compliance rate alone

This approach is most promising when the goal is specific, failures can be localized and corrections are easy to verify. If the requirement is ambiguous or compliance could interfere with completing the task, settle the evaluation criteria first. Otherwise training will simply pursue an ill-defined objective more aggressively.

Behavioral learning cannot substitute for access control. For actions such as external sending, deletion and payment, the execution layer should explicitly enforce product boundaries. Improved instruction following does not establish a system security guarantee. This is deployment advice, separate from the paper’s safety evidence.

The research asks whether limited, verifiable corrections can reduce the interference between behavioral adaptation and the main task. The most persuasive next evidence would be independent replication across models and tasks with prespecified acceptance criteria for the main task.

## When the work became public

This analysis uses arXiv v1. It appeared in the [official November 4 announcement batch](https://arxiv.org/list/cs.LG/recent?show=2000). Under the [official announcement rules](https://info.arxiv.org/help/availability.html), that corresponds to 20:00 US Eastern on November 3, or 01:00 UTC on November 4. We infer the announcement time from the batch and rules. The November 3 timestamp of 17:54:33 UTC on the abstract page records submission.

As of November 4 at 21:37 UTC, checks of the [Cursor blog](https://cursor.com/blog), [Kevin Frans’s homepage](https://kvfrans.com/), the [paper directory](https://kvfrans.com/publications/) and relevant public searches found no earlier manuscript of the same study. An earlier copy could still exist, but the earliest verifiable public evidence falls within this 24-hour window.
