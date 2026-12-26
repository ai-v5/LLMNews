---
title: "BF16 Stochastic Rounding: Why Compute Weights Can Stay Still After the Master Weights Update"
date: 2026-11-12T05:39:00+08:00
summary: "An NVIDIA paper traces slower BF16 convergence in RL post-training to weight conversion: round-to-nearest can hide small FP32 updates. Stochastic rounding restored faster convergence by iteration in experiments, but training and rollout must coordinate weight versions, and fewer iterations do not directly imply a GPU speedup."
section: explainer
label: "Numerical precision in RL"
tags: [Reinforcement learning, BF16, Stochastic rounding, NVIDIA, Post-training]
demo: false
sources:
  - title: "Closing the BF16–FP16 Convergence Speed Gap in RL Post-Training with Stochastic Rounding, v1"
    url: "https://arxiv.org/abs/2611.13545v1"
  - title: "Full paper, CC BY 4.0"
    url: "https://arxiv.org/html/2611.13545v1"
  - title: "Official arXiv cs.LG announcement"
    url: "https://arxiv.org/list/cs.LG/recent"
  - title: "Official arXiv cs.LG RSS feed"
    url: "https://rss.arxiv.org/rss/cs.LG"
  - title: "arXiv announcement schedule"
    url: "https://info.arxiv.org/help/availability.html"
permalink: /en/2026/11/12/bf16-stochastic-rounding-rl/v1/
translated_on: "2026-12-03"
source_sha256: 80b22369f662389f6a8d7a1097850ece3cef413a36ada82b713ef31ef17e4d6d
layout: post
lang: en
version_of: /en/2026/11/12/bf16-stochastic-rounding-rl/
alternate: /2026/11/12/bf16-stochastic-rounding-rl/v1/
---

## A problem the logs can hide

Mixed-precision training commonly stores master weights and optimizer state in FP32, then converts the weights to a low-precision copy for computation. An optimizer log can therefore report a parameter update while many of the weights actually used for compute retain their old values.

NVIDIA researchers Mahdi Nazemi and colleagues call this **weight sticking**. In reinforcement learning with verifiable rewards (RLVR) at a low learning rate, small changes to FP32 master weights may fall short of a BF16 rounding boundary for several consecutive steps. The paper studies how conversion affects convergence within an existing RL algorithm.

This analysis draws on [the full v1 paper](https://arxiv.org/html/2611.13545v1), with sources checked through **05:39 Beijing time on November 12, 2026**. The paper is available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This is the English edition of an independently organized Chinese analysis. We ran no RL training and found no author code link for the training changes. Experimental findings below are author-reported.

The date relevant to this edition is the [November 11 arXiv announcement](https://arxiv.org/list/cs.LG/recent), distinct from the November 10 v1 submission. The [official RSS feed](https://rss.arxiv.org/rss/cs.LG) marks the version `new` and timestamps its daily batch at 00:00 November 11 (UTC−5). The [announcement schedule](https://info.arxiv.org/help/availability.html) usually corresponds to 20:00 U.S. Eastern time the previous evening. Both batch conventions fall within the edition’s 24-hour window. RSS midnight is not an individual paper’s observed publication time.

## Master weights, compute weights and the sampling policy

Consider three steps:

1. The optimizer applies gradients to FP32 master weights.
2. The system converts master weights to BF16 or FP16 for training forward passes.
3. It synchronizes the converted weights to the rollout engine, which generates new responses and reward samples.

The first can change while the second stays fixed. The second can change before the third is synchronized. The paper focuses on the first gap. A production system must also manage the second.

BF16 and FP16 both use 16 bits, allocated differently. BF16 provides a wider exponent range and seven fraction bits. FP16 has ten fraction bits. Within their shared normal range, BF16 spacing at the same magnitude is typically eight times FP16 spacing. The wider range does not give BF16 equally fine resolution of parameter changes.

Round-to-nearest maps an interval of real numbers to a single low-precision value. If a weight starts at an exactly representable BF16 value, the copy stays fixed until accumulated updates cross the midpoint. The FP32 master retains the updates. They have yet to reach the policy used in computation.

This matters particularly in RL because rollouts are not a fixed dataset. The current policy determines the next batch. Conversion-induced stagnation can change later sampling as well as local tensor error.

## Stochastic rounding in a small example

We constructed this illustration of the rounding mechanism. It does not describe the model’s parameter distribution, and it ignores FP32 representation error.

Start at the exactly representable weight 1.5. An optimizer increment of 0.001 gives a master target of 1.501. Its BF16 neighbors are 1.5 and 1.5078125, separated by 0.0078125. Round-to-nearest still returns 1.5.

Stochastic rounding chooses an endpoint according to the master weight’s position between them:

- Return 1.5078125 with 12.8% probability.
- Return 1.5 with 87.2% probability.

Their weighted mean is exactly 1.501. An update too small to cross the deterministic midpoint still changes the probability of choosing the upper endpoint.

“Unbiased” applies only to the expectation of this scalar conversion. Each realization produces one rounded value. A nonlinear network’s average output need not equal its output at the average weight. Stochastic rounding exchanges systematic cancellation of updates for extra variance. The equation alone cannot establish whether that helps training.

## How the paper separates two sources of error

Different operators, reduction order, compiler optimizations and batch shapes can make training and inference engines compute different probabilities from identical weights and inputs. This train–inference numerical mismatch is related to, but distinct from, an unchanged low-precision copy after a master-weight update.

In some controlled experiments, the authors used batch-invariant kernels and aligned backend numerics so rollout and training produced bit-identical log-probabilities for the same weights and inputs, with deterministic repeated execution. Even after removing numerical mismatch as a confounder, BF16 needed more RL iterations to reach comparable reward at the same learning rate.

The controlled alignment runs used 64 H100 GPUs. Other experiments used 64 B200s. Alignment reduces throughput, so this setup cannot be taken directly as a deployment recommendation.

The main experiments use verl, Dr. GRPO, AdamW and FP32 master weights with a default learning rate of 10⁻⁶. Each iteration samples eight responses to each of 512 questions, giving 4,096 sequences split into four minibatches. **One RL iteration therefore contains four optimizer updates.** Specify which step count labels a convergence plot’s horizontal axis.

Attention accumulation, RMS normalization, log-softmax, optimizer state and gradient all-reduce stay in FP32. Matrix multiplies and their inputs, attention outputs and residual additions use BF16 or FP16. Preserve this precision inventory when transferring the experiment. Weight storage dtype alone gives an incomplete comparison.

On the vLLM 0.12 through 0.17 versions tested, the authors also observed a specific BF16 reward collapse with TorchInductor optimization enabled that disappeared when disabled. They explicitly did not test the then newer 0.33. This finding supports investigating the named older versions and settings. It cannot establish a general problem in current vLLM.

## What the evidence establishes and what remains open

In the first iteration on DeepSeek-R1-Distill-Qwen-1.5B and MATH-1460, after four optimizer updates, **98.84%** of BF16 quantized weights and **90.79%** of FP16 weights still matched the initial checkpoint. These are comparisons with the initial values. They do not imply that those fractions of gradients were zero at every step or that FP32 master weights remained fixed.

The authors then increased mantissa width in simulated formats and, separately, raised the learning rate. Both interventions reduced sticking and improved convergence by iteration, supporting limited mantissa precision as one cause. Raising the BF16 learning rate also increased KL divergence from the reference policy. In the reported experiments, stochastic rounding reached a reward trajectory near FP16 while keeping divergence lower.

Main results cover 1.5B, 14B and 30B-A3B models trained on MATH-1460 or DAPO-Math-17k, with downstream performance tracked by AIME 2024/2025 mean@32. This is average accuracy over 32 sampled answers per problem. It differs from pass@32, which asks whether at least one answer succeeds.

The evidence supports fewer iterations to target reward with stochastic rounding in these mathematical RLVR configurations. Other claims remain open:

- Faster iterations or a proportional drop in total GPU-hours.
- A higher ultimate capability ceiling. Ordinary BF16 downstream scores generally drew closer late in the paper’s runs.
- Verification across all agent tasks, asynchronous training and lower-bit formats. Agent and MXFP8 results on 397B-A17B remain preliminary.
- Absence of forgetting from lower KL alone. KL measures policy drift. Full capability regression testing is separate.

## Define conversion and synchronization before deployment

The authors compared resampling every forward pass with sampling once after each optimizer update and reusing the result. Both produced the same reward trajectory in this ablation. Sharing one conversion is their recommended simple implementation, with no claim that it is the only effective choice.

The paper recommends **stochastically rounding FP32 master weights to BF16 once after each optimizer update, using the corresponding copies for both training and rollout forward passes until the next update, and keeping round-to-nearest for other conversions.**

Applying stochastic rounding only on the rollout side did not recover the same reward trajectory. Applying it additionally to backward weights or gradients did not accelerate convergence further. Conversion location and sampling frequency both matter. Adding random noise everywhere is a misleading description.

Engineers therefore need to record three versions: FP32 master weights, rounded weights and the weights actually used for rollout. If training and sampling independently quantize the same master weights, they can obtain different copies. Document that separately from reusing one draw. Asynchronous rollout adds policy staleness. Checkpoint restoration and retries also need defined behavior for RNG state or already converted weights.

At the time of review, neither the paper nor its arXiv page linked public code for the training changes. To verify the effect locally, start with small, attributable comparisons:

1. **Measure conversion effects.** Record FP32 update magnitude and the fraction of weights changed after conversion. Inspect layers or tensors as well as model-wide means.
2. **Separate the two issues.** Check train/rollout probability differences at fixed weights and inputs before comparing rounding policies. BF16 alone need not explain backend mismatches.
3. **Fix the experimental budget.** Hold task, data, sampling and optimizer constant. Report iteration count, elapsed time, generated tokens and downstream performance.
4. **Check restoration and synchronization.** Test save, restore, multidevice synchronization and asynchronous version lag. RNG calls should leave traceable state.
5. **Check across seeds.** Small updates, stochastic casts and RL sampling all introduce variation. One curve is insufficient to choose a production default.

These are proposed engineering checks. Neither the paper nor this publication claims to have completed all of them.

## What this changes for the training stack

The work exposes an interface often hidden under “mixed precision.” Check the values maintained by the optimizer, used by training compute and seen by the sampling policy separately.

When RL convergence slows, inspecting how updates cross a format conversion can preserve the original training intent better than immediately raising the learning rate. Stochastic rounding is worth testing. A reliable benefit requires accounting for statistical efficiency, computational overhead and policy synchronization together.
