---
permalink: /en/2026/11/05/targeted-guidance-training-boundaries/
layout: post
section: explainer
title: "Targeted Guidance: When a coding agent learns a new rule, does the main task hold up?"
date: 2026-11-05T05:48:00+08:00
summary: "Cursor and Berkeley use textual feedback at failed turns for self-distillation, targeting behavioral adaptation and training stability. Production rollout still calls for independent evaluation, feedback-quality stress tests, and a main-task noninferiority check."
last_modified_at: "2026-12-22"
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
translated_on: "2026-12-22"
source_sha256: "a8d343fb2646ae666926ed992f7bee233696f414406f3d1a3154375bc1279ff4"
---

Putting a new rule in a coding agent’s prompt is easy. Getting the model to follow it reliably is much harder—say, making outputs easier to review or keeping tool calls on a new protocol without losing code-fix accuracy. For a post-training team, those are two separate bills to check: did the model learn the new behavior, and did it keep its old skills?

“Stabilizing On-Policy Targeted Guidance in Agentic Reinforcement Learning,” from Cursor Research and UC Berkeley, offers an experiment worth replicating. It focuses on behavioral adaptation rather than chasing a new coding leaderboard mark.

## What the paper establishes

The method is straightforward. On trajectories sampled by the model itself, Targeted Guidance inserts a hint right before a failed turn and uses the same weights, with that hint in context, as the teacher. Token-level KL distillation fires only on the failed turn, while all original RL rewards stay intact. Because the teacher emits a probability distribution directly, the trainer skips resampling a full alternative trajectory.

On Qwen3-Coder-30B after extra SFT, training-time Markdown compliance hit 0.85 ± 0.09, versus 0 for the GRPO control. Coding pass rates landed at 0.33 ± 0.05 and 0.33 ± 0.07, respectively. The ± tracks standard deviation over the last 32 training steps, measuring late-stage training jitter. On training data, the new rule stuck and the coding mean stayed flat. Confirming generalization to unseen problems and main-task noninferiority will still require an independent test set and cross-seed intervals.

Ablations sketch a few practical boundaries ([method, Table 1, and ablations](https://arxiv.org/html/2611.05266v1)):
- Feeding hints on every turn, or dropping the matching RL reward, can hurt coding performance.
- Pushing the distillation weight too high destabilizes training.
- Including thinking tokens in distillation reduces metric oscillation.
- The experiments test style and format rules in multi-turn software engineering, and the feedback still has to be designed by humans.

Replicating the run means matching the setup: 200 steps, 32 groups per batch, 32 rollouts per group, one epoch over tasks, and asynchronous RL. The trainer computes KL over the full vocabulary with stop-gradient on the teacher branch. Skipping a full alternative rollout saves generation work, though the trainer still pays one extra forward pass for the teacher distribution ([training setup and cost](https://arxiv.org/html/2611.05266v1)). Neither the paper nor the authors’ pages link to official code, trained weights, or complete reproduction data, so reproducing it means rebuilding from those hyperparameters.

## Separate what the model can do from what it usually does

Low compliance usually hides one of two distinct faults. Either the model does not know how to satisfy the rule, or it complies when reminded yet rarely chooses that behavior on its own. Both show the same ugly score, yet they need very different fixes.

Algorithmically, GRPO comes from DeepSeekMath ([original DeepSeekMath paper](https://arxiv.org/abs/2402.03300)), and this paper reuses it for policy optimization. In engineering work, a sharper question than the optimizer’s name is whether your training data holds enough successful trajectories or merely recycles similar failures.

Before burning training compute, I would run a quick diagnostic (an engineering check we added; the paper itself did not run it). Take one batch of held-out states and compare a normal prompt against an explicit corrective prompt:
- If the corrective prompt lifts compliance consistently without hurting code tests, that gap gives you a viable distillation signal.
- If even the explicit hint falls flat, hold off on distillation and fix tool documentation, base capability, or the feedback wording first.

Test for side effects too. Does “explain your changes” turn the agent into a commentator that stops editing code? Does “ask for approval first” stall tasks that are already authorized? Those two examples are test designs for probing rule boundaries; write explicit conditions of applicability into the rule so evaluation measures real behavior instead of counting phrases.

## Policy distributions and reward supervision do different jobs

Keep two signals distinct during training: reward answers how many points an action earned, while the policy distribution governs what the model tends to emit next. Under a hinted distribution, a more probable answer can simply be a more fluent mistake. Conversely, an episode-level score flags a bad result without pointing to the specific local phrasing that broke.

Seen that way, the rationale for gating distillation to failed turns is clear. An already compliant turn still shifts under a hint. Chasing that gap just pulls the model closer to its reminded self for no new task gain. Dropping that pressure concentrates optimization budget on turns that still miss the mark. Whether a given run actually converges stably still depends on the weights and shows up in the training curves.

Thinking tokens deserve a closer look. When a model plans before it answers, nudging only the final output while leaving planning alone creates internal friction. Extending the distillation signal into the planning phase lets multiple constraints shape the decision before text hits the output. That fits the smoother metrics; to nail down causality, I would run three controls—matched token budget, hidden planning text, and varied reasoning length—to separate planning changes from extra supervision and sequence length.

## Designing a replication that supports a launch decision

Here is the five-step validation plan I would schedule, not yet executed:

1. **Set the main-task regression line up front.** Lock in the acceptable drop before looking at results. On an independent test set, report compliance, coding success, and the joint rate where both pass. Two marginal averages hide cases where formatting improves while critical tasks quietly fail.
2. **Equalize budgets across controls.** Hold training data, inference budget, and tuning budget fixed when comparing the baseline, rewards alone, feedback learning alone, and both combined, so extra steps, prompt screening, or hyperparameter sweeps never masquerade as algorithmic gains. Report wall-clock time and GPU memory separately—far more useful than step counts when sizing hardware and deployment cost.
3. **Split task difficulty from behavioral complexity.** Start with machine-checkable argument formats, move to expression rules needing semantic judgment, and finish with rules that tug against task execution. Swap in unseen tasks and repositories at every tier to tell memorized formatting apart from transferable control.
4. **Stress-test with imperfect feedback.** Mix correct hints, irrelevant hints, and a small share of wrong ones to gauge sensitivity to grader noise. Online judges make mistakes too; if stability depends on near-perfect grading, that grader cost belongs in the deployment budget.
5. **Estimate uncertainty separately with multiple seeds and independent tasks.** Repeated runs measure training reproducibility; independent test problems measure task-distribution uncertainty. Report them apart, and group tasks from shared repositories so correlated examples are never counted as independent observations.

## Set the boundaries before chasing higher compliance

Start where the goal is concrete, failures are easy to pinpoint, and fixes are cheap to verify. If a requirement is fuzzy or fights task completion, clean up the rubric first rather than training harder against a moving target.

For deployment, treat this as a hard rule: behavioral learning handles instruction preferences, while execution-layer checks enforce access control. Gate outbound sending, deletion, and payment explicitly in code so system safety rests on runtime boundaries.

The core question worth following here is how far limited, verifiable hints can lower the tax that behavioral adaptation puts on the main task. The most convincing next evidence will come from cross-model, cross-task replications judged against prespecified main-task criteria.

## Publication timeline

This post covers arXiv v1, listed in the [official November 4 announcement batch](https://arxiv.org/list/cs.LG/recent?show=2000). Under the [official announcement policy](https://info.arxiv.org/help/availability.html), that batch corresponds to 20:00 US Eastern on November 3 (01:00 UTC on November 4), inferred from the batch and policy. The 17:54:33 UTC timestamp on November 3 shown on the abstract page records submission.

Checking the [Cursor blog](https://cursor.com/blog), [Kevin Frans’s homepage](https://kvfrans.com/), the [paper directory](https://kvfrans.com/publications/), and public search results through 21:37 UTC on November 4 turned up no earlier manuscript of the same study, placing the earliest verifiable public record inside this 24-hour window.
