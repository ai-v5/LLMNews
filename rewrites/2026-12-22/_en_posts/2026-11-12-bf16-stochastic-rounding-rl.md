---
title: "BF16 Stochastic Rounding: Why Compute Weights Stand Still After Master Weights Move"
date: 2026-11-12T05:39:00+08:00
summary: "An NVIDIA paper traces slower BF16 convergence in RL post-training to weight conversion: round-to-nearest swallows small FP32 updates. Stochastic rounding recovers per-iteration convergence speed in experiments, provided training and rollout coordinate weight versions; end-to-end GPU time still has to be measured separately."
last_modified_at: "2026-12-22"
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
permalink: /en/2026/11/12/bf16-stochastic-rounding-rl/
translated_on: "2026-12-22"
source_sha256: "e7c38cb7e23f5b860d2fda287f4a789b716d019605b6191ba9f9bc010457e3c4"
---

## Bottom line: the logs moved, the weights did not

Mixed-precision training typically keeps master weights and optimizer state in FP32, then casts weights down to a low-precision copy before compute. At low learning rates, that creates a subtle disconnect: optimizer logs show parameters changing while the low-precision weights actually running forward passes stay frozen.

NVIDIA researchers Mahdi Nazemi and colleagues call this **weight sticking**. In reinforcement learning with verifiable rewards (RLVR) at a low learning rate, small updates to FP32 master weights can fall short of a BF16 rounding boundary for step after step. They left the RL algorithm alone and focused on the cast inside mixed precision: switching to stochastic rounding let math RLVR runs match FP16 reward curves in a similar number of iterations, though production code has to keep training and rollout weight versions in sync.

This piece reviews [the full v1 paper](https://arxiv.org/html/2611.13545v1) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Submitted on November 10, it appeared in the [November 11 arXiv cs.LG announcement](https://arxiv.org/list/cs.LG/recent). The [official RSS feed](https://rss.arxiv.org/rss/cs.LG) tags it `new` with a daily batch timestamp of 00:00 November 11 (UTC−5), which under the [arXiv announcement schedule](https://info.arxiv.org/help/availability.html) normally corresponds to going live at 20:00 U.S. Eastern time the evening before.

## Three weight tiers, two places to break

Break the update path into three steps:

1. The optimizer applies gradients to the FP32 master weights.
2. Those master weights are cast to BF16 or FP16 for training forward passes.
3. The converted weights are synchronized to the rollout engine, which generates new responses and reward samples.

Step 1 can move while step 2 sits still; step 2 can move before step 3 catches up. The paper targets the first gap. A production training system has to police both.

BF16 and FP16 both occupy 16 bits, just split differently. BF16 buys a wider exponent range and keeps 7 mantissa bits; FP16 keeps 10 mantissa bits. Inside their shared normal range, the gap between adjacent BF16 values at the same magnitude is typically 8 times wider than in FP16. Dynamic range comes at the cost of coarse resolution on small weight updates.

Round-to-nearest collapses an entire real interval onto one low-precision value. Starting from an exact BF16 weight, the low-precision copy will not budge until accumulated updates cross the midpoint. The update is still sitting safely inside the FP32 master weight—it just never reaches the policy running forward.

In RL, that hurts more than a tiny rounding error in one tensor. Rollouts sample from the active policy rather than a static dataset, so stalled compute weights skew the distribution of the next batch.

## A back-of-the-envelope example

Here is a constructed example to walk through the arithmetic, ignoring FP32 representation error.

Start at `1.5`, an exact BF16 value. Add an optimizer step of `0.001`, giving an FP32 target of `1.501`. The two neighboring BF16 values are `1.5` and `1.5078125`, a spacing of `0.0078125`. Round-to-nearest returns `1.5` and swallows the entire step.

Stochastic rounding rolls the dice based on where the master weight sits between the two endpoints:

- `1.5078125` with 12.8% probability.
- `1.5` with 87.2% probability.

The weighted mean lands on `1.501` exactly. Even an update far short of the midpoint raises the odds of stepping up to the next representable value.

That unbiasedness holds for the expectation of this single scalar cast. Every realized tensor still gets one endpoint, and a nonlinear network's expected output need not match its output at the expected weights. In practice, stochastic rounding trades extra casting variance to stop updates from systematically canceling out; whether that trade pays off has to be decided by training runs.

## Isolating conversion from backend mismatch

Training and inference engines frequently differ in kernels, reduction order, compiler optimizations, and batch shapes, producing different probabilities from identical weights and inputs. That train–inference numerical mismatch interacts with weight sticking, but it is a separate failure mode.

In part of their controlled experiments, the authors switched on batch-invariant kernels and aligned backend numerics so rollout and training produced bit-identical log-probabilities for the same weights and inputs, with deterministic repeats. Once that confounder was out of the way, BF16 still took more RL iterations than FP16 to hit comparable reward at the same learning rate.

Those aligned runs used 64 H100 GPUs; the remaining experiments ran on 64 B200s. Alignment slows throughput, making it a clean tool for attribution rather than a default production recipe.

The main experiments run verl, Dr. GRPO, AdamW, and FP32 master weights with a default learning rate of 10⁻⁶. Each iteration samples 8 responses for each of 512 prompts—4,096 sequences in total—split across 4 minibatches. **One RL iteration therefore contains 4 optimizer updates.** Check whether a convergence plot's x-axis counts iterations or optimizer steps before comparing speeds.

If you reproduce or port this setup, copy the full precision layout rather than matching weight storage dtype alone:

| Precision | Operations and state |
| --- | --- |
| FP32 | Attention accumulation, RMS normalization, log-softmax, optimizer state, gradient all-reduce |
| BF16 / FP16 | Matrix multiplies and their inputs, attention outputs, residual additions |

One practical engineering clue showed up alongside this: on the vLLM 0.12 through 0.17 builds tested, enabling TorchInductor triggered a specific BF16 reward collapse that vanished when turned off. The authors did not test the then-newer 0.33 build. If you are debugging clusters on those older releases, disabling TorchInductor is an easy A/B check.

## How strong the evidence is, and where it stops

In the first iteration on DeepSeek-R1-Distill-Qwen-1.5B with MATH-1460, after 4 optimizer updates, **98.84%** of BF16 quantized weights and **90.79%** of FP16 weights still matched the initial checkpoint. That comparison is anchored to the starting checkpoint: it tracks how many weights never moved across 4 steps, a different metric from the fraction of zero gradients per step, while FP32 master weights kept updating.

Next came two interventions: widening the mantissa of simulated formats, and raising the learning rate. Both cut sticking and sped up convergence per iteration, backing limited mantissa width as a core cause. Raising the BF16 learning rate also pushed KL divergence from the reference policy higher. Stochastic rounding reached a reward trajectory close to FP16 while holding KL divergence lower.

The main results cover 1.5B, 14B, and 30B-A3B models trained on MATH-1460 or DAPO-Math-17k, evaluated downstream with AIME 2024/2025 `mean@32`—mean accuracy across 32 sampled responses per problem, as distinct from `pass@32`, where a single correct sample out of 32 counts as a win.

Inside these math RLVR settings, the win is fewer iterations to target reward. Keep four boundaries in view before turning that into an infrastructure decision:

- The paper measures fewer iterations; wall-clock time per iteration and total GPU-hours depend on end-to-end throughput on your own hardware.
- Final capability ceilings sit close together: plain BF16 runs generally caught up on downstream scores later in training.
- Full evidence covers math RLVR; 397B-A17B agent runs and MXFP8 remain preliminary, and asynchronous training plus lower-bit formats still need full testing.
- KL tracks drift from the reference policy; checking for capability forgetting requires separate regression evals.

## Deploying it: nail down cast placement and weight versions

In the resampling ablation, drawing fresh random casts every forward pass matched the reward curve of casting once per optimizer update and reusing the result. Sharing a single cast is simpler to wire up, so the paper recommends it.

The recommended recipe: **after each optimizer update, stochastically round the FP32 master weights to BF16 once; until the next update, both training and rollout forward passes read that corresponding copy, while all other casts keep round-to-nearest.**

Where you cast matters. Running stochastic rounding only on the rollout side failed to recover the same reward curve, and extending it to backward weights or gradients added no further speedup. Think of it as targeting one conversion boundary rather than sprinkling noise everywhere.

That adds a layer of state worth tracking: the FP32 master version, the rounded weight version, and the version rollout actually ran. If training and sampling independently quantize the same master weights, they can end up holding different copies—log that separately from single-draw reuse. Asynchronous rollout layers policy staleness on top. Checkpoint save/restore and job retries also need an explicit policy: restore RNG state to replay the cast, or persist the converted weights directly.

Neither the paper nor its arXiv page currently links public code for the training changes. Before rolling this into your stack, I would run a small, attributable set of checks:

1. **Measure conversion loss.** Log FP32 update magnitude alongside the fraction of weights that change after casting, broken down by layer or tensor so model-wide averages do not hide stalled layers.
2. **Isolate backend drift first.** Fix weights and inputs to measure train-versus-rollout probability gaps before comparing rounding rules.
3. **Hold the budget fixed.** Keep task, data, sampling settings, and optimizer constant, and report iteration count, wall-clock time, generated tokens, and downstream scores together.
4. **Stress-test restore and sync.** Cover checkpoint save, restore, multidevice synchronization, and async version lag, keeping RNG calls traceable.
5. **Run multiple seeds.** Small updates, stochastic casts, and RL sampling all add variance; wait for consistent curves across seeds before flipping a production default.

## Practical takeaway for the training stack

The lasting contribution here is exposing an interface that "mixed precision" usually papers over: what the optimizer stores, what training computes with, and what the sampling policy sees all need separate checks.

When RL convergence drags, I would inspect whether updates are clearing the BF16 rounding threshold before reaching for a higher learning rate—it preserves the original training intent much better. Stochastic rounding earns a spot in your ablation matrix; turning it on by default comes down to weighing statistical efficiency, compute overhead, and policy synchronization together.
