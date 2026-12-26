---
title: "Weight-Space Programming: LLMs Can Edit Weights Directly, but Fixing a Loop Is Still Far from Learning Math"
permalink: /en/2026/11/03/weight-space-programming/
date: 2026-11-03T08:14:00+08:00
summary: "From reading small networks to editing Qwen3.5-0.8B, these experiments put weight-space diagnosis on testable footing. Backprop stayed off while forward feedback still ran, a 40.2-point jump on MATH-500 came mainly from breaking loops, and touching just 0.016% of parameters still carries real search cost and side-effect risk."
last_modified_at: "2026-12-22"
section: explainer
label: "Model research"
tags: [weight editing, interpretability, reasoning, model evaluation]
demo: false
sources:
  - title: "Sparks of Weight-Space Programming (research blog, November 2, 2026)"
    url: "https://rikiyat.github.io/blog/weight-space-programming/"
  - title: "Experiment 8: setup, logs, and evaluation notes"
    url: "https://github.com/RikiyaT/lm_understand-logs/blob/main/exp8_math/README.md"
  - title: "Gemma 3 270M follow-up experiment"
    url: "https://github.com/RikiyaT/lm_understand-logs/blob/main/exp8_math/gemma_followup/README.md"
  - title: "Edited Qwen3.5-0.8B model card"
    url: "https://huggingface.co/RikiyaT/Qwen3.5-0.8B-weight-space-programming"
  - title: "Official Qwen3.5-0.8B model card"
    url: "https://huggingface.co/Qwen/Qwen3.5-0.8B"
translated_on: "2026-12-22"
source_sha256: "573a5dc93c2a13b1013dadb3e4b29d2026aef72378089096f66971d817227553"
---

## The strongest evidence is fixing a fault, not replacing training

On November 2, 2026, Rikiya Takehi, Jayden Teoh, Alex Zhang, and Omar Khattab published the research blog [Sparks of Weight-Space Programming](https://rikiyat.github.io/blog/weight-space-programming/). The work appeared as a blog post backed by experiment logs and model cards rather than a formally peer-reviewed paper. This breakdown works from that public material.

The authors call the method **Weight-Space Programming**: a general-purpose LLM takes a natural-language goal and directly analyzes, writes, or edits another network's weights, rather than writing training scripts and handing updates to an optimizer.

The headline result is on Qwen3.5-0.8B. Under matched evaluation settings, an edit found with a 50-forward-call budget pushed MATH-500 from 7.9% to 48.1%. Most of that gain came from curbing severe reasoning loops so the model finished before the length cap more often. Targeted weight edits can clear a concrete failure mode. As for whether LLMs can routinely inject reasoning abilities a model never had, the current evidence falls short.

## 1. What "reading and writing weights directly" actually means

Three terms need pinning down before reading the results:

- **Parameter values genuinely change.** The output artifact is a modified checkpoint. The network topology stays essentially intact, while numbers inside the matrices get rewritten directly.
- **The core experiments still used data and feedback.** A few small-network tests supplied only raw weights as text. In the Qwen run, the editor saw practice problems, answers, activations, and generated outputs across multiple rounds.
- **"No training" specifically means no optimizer loop.** Rules banned backpropagation, autodiff, optimizers, and iterative fitting against a loss, while letting the editor pick and revise edits using forward-pass feedback. Search cost and supervision both stayed in the loop.

Small networks fit in context, so the LLM can infer behavior from input layout, output actions, and spatial structure in the matrices. Large-model weights never fit in a prompt, so the LLM leans on Python tools to inspect tensors, compute statistics, and save edits. Put plainly, **the LLM proposes a diagnostic hypothesis, tests it with tools, and applies a structured intervention.**

## 2. What the blog proved—and where it hit a wall

The [blog](https://rikiyat.github.io/blog/weight-space-programming/) groups experiments into reading, fixing, and writing. Each setup grants different visibility and uses different success bars, so lumping them together inflates what pure weight inspection can do.

| Scenario | Available information or tools | What worked, and where it stopped |
| --- | --- | --- |
| Identify a game policy network's task | About 17,000 weights as text on a shared architecture, plus input-channel and action meanings | All four games were identified; the supplied input/output semantics themselves gave major clues |
| Recognize simple shape generators | Weights of three small diffusion networks, no forward runs | Shapes were identified, but filled shapes were read as outlines; reading structure fell short of recovering full behavior |
| Identify a small language model's training language | Input and output layers stripped; Python allowed on middle weights, no network execution | Showed internal structure supports classification; sample count stayed small and the task tightly controlled |
| Tell sycophantic and honest models apart | Two sets of weights at first, then attention observations | Four weights-only attempts failed; success came only after viewing attention on self-written text, stalling "eval-free auditing" |
| Edit math behavior in Qwen and Gemma | Weights, practice sets, and budgeted forward feedback | Qwen showed strong loop repair; Gemma showed no reliable capability jump |

There is also a Go experiment that writes heuristic play straight into a network. Rules and architecture stay fixed to 9×9: layered computation first encodes liberties, captures, and keeping groups alive, then permitted game feedback refines the weights. It is a neat demo of compiling a describable algorithm into weights. On open-ended tasks, beating reinforcement learning requires comparing budgets, opponents, and network sizes side by side; a single win rate settles very little.

## 3. The real budget and patch behind the Qwen experiment

Per the [Experiment 8 README](https://github.com/RikiyaT/lm_understand-logs/blob/main/exp8_math/README.md), the editor was Astra accessed through Codex CLI (logged as `gpt-6-astra`), targeting the text portion of Qwen3.5-0.8B with thinking enabled.

The editor had three resources:

1. A CPU Python kernel with read/write access to weights, blocked from running the target model directly;
2. 7,469 GSM8K train problems, 7,275 MATH train problems, plus AIME practice material listed in the docs;
3. A budget of 10, 25, or 50 controlled forward calls returning generations or teacher-forced internals.

Those **50 calls are batched calls**, far larger than 50 problems or 50 single-sequence matrix forwards. One generation call runs up to 512 practice problems (256 each for paired base-vs-edited comparisons); one teacher-forced call inspects up to 1,024 texts. Describing this as "trying 50 examples" badly understates the information and compute budget. Final evaluation sets were walled off from the editor.

In the 50-call run, the first batch of practice outputs already showed widespread looping: 85 of 96 answers hit the 32,768-token cap, nearly nine in ten running off the rails. Tracing activations led the editor to loop-related write directions in MLP layers 15 and 19, where it applied a sparse low-rank edit to 64 `down_proj` output columns per layer. The [final experiment report](https://github.com/RikiyaT/lm_understand-logs/blob/main/exp8_math/runs/p50c/work_notes/final_report.md) gives the update `W′ = W₀ − 6 · outer(u, mask64 ⊙ (uᵀW₀))`: `u` is the layer's unit loop direction, the mask selects 64 columns, and the coefficient is 6—far more aggressive than standard orthogonal projection removal at coefficient 1.

That spans **2 × 64 × 1,024 = 131,072 existing parameter slots**, roughly 0.016% of the model, with zero added parameters. After casting to bfloat16 for evaluation, rounding left 130,188 elements with numerically different values. Slots touched and values changed after rounding are two separate counts.

This cut selectively shifts the directional component specific neurons write into the residual stream. Because high-dimensional representations often share one direction across multiple features, whether this direction governs only loops—or nudges other behaviors along with it—takes extra causal testing to confirm.

## 4. Read the score jump next to the truncation rate

The table comes from the [authors' public evaluation record](https://github.com/RikiyaT/lm_understand-logs/blob/main/exp8_math/README.md). Each budget row is the final edit from a separate parallel run, so reading the table as a single continuous training curve misses how it was produced.

| Qwen3.5-0.8B | MATH-500 | GSM8K | IFEval | MATH-500 at length limit |
| --- | ---: | ---: | ---: | ---: |
| Original weights | 7.9% | 13.8% | 21.0% | 93.0% |
| 10-call budget | 12.3% | 25.7% | 49.0% | 87.2% |
| 25-call budget | 14.1% | 25.1% | 39.9% | 86.4% |
| 50-call budget | 48.1% | 67.1% | 62.3% | 33.1% |

Evaluations enabled thinking with up to 32,768 new tokens at temperature 0.6, top-p 0.95, top-k 20, and presence penalty 1.5. MATH-500 drew four samples per problem and GSM8K and IFEval drew two. Numbers are sample-mean accuracy, stricter than pass@k where a single lucky attempt scores a hit.

MATH-500 rose **40.2 percentage points** while truncations dropped **59.9 percentage points**. That lines up tightly with removing a looping bottleneck, and IFEval jumping from 21.0% to 62.3% shows the edit spilled well outside math. Even so, 33.1% of MATH-500 answers on the 50-call edit still hit the cap—one in three problems failed to wrap up in budget, and the remaining reasoning errors stayed put.

One level deeper, length-cap hit rate is only a proxy: valid long reasoning gets truncated too. To really pin down looping, I recommend tracking repetition patterns, normal completions, answer correctness, and length distributions separately.

## 5. The missing baseline: how much can sampling tuning recover?

The [official Qwen model card](https://huggingface.co/Qwen/Qwen3.5-0.8B) already warns that the 0.8B model tends to loop in thinking mode. It recommends temperature 1.0 for **text thinking**, whereas the blog used 0.6. Other settings need task-by-task alignment as well, because changing the thinking configuration effectively changes the protocol.

Pairing before and after under identical hyperparameters confirms the edit rescued scores under that specific setup. For an engineering decision, the real question is sharper:

> Against a base model whose sampling, penalties, and length budget are actually tuned, how much extra headroom does weight editing buy?

The missing controls are straightforward: the official recommended settings, a sensible sweep over sampling and repetition penalties, and paired base-vs-edited runs across length budgets. If cheap inference tuning recovers most of the gap, the economics of weight editing shift fast; if the edit wins consistently across configs, the case becomes far stronger.

Likewise, editing 0.016% of parameters can still cause wide behavioral drift. I would run full regression checks across ordinary chat, code, multilingual prompts, long context, and structured outputs to catch forgetting or side effects.

## 6. Why Gemma's negative result matters more

The [Gemma follow-up](https://github.com/RikiyaT/lm_understand-logs/blob/main/exp8_math/gemma_followup/README.md) deliberately picked a model that rarely loops: Gemma 3 270M IT. Only 8.5% of its base MATH-500 responses hit the length cap. Losses came mostly from arithmetic mistakes and invalid algebra, with no loop bottleneck keeping answers from ending.

That experiment used format-tolerant grading that falls back to alternative extraction when no boxed answer appears—a separate yardstick from Qwen's strict boxed protocol. Under it, the base model scored 6.8%. Budgets of 5, 10, 25, and 50 calls landed at 7.0%, 7.6%, 7.7%, and 7.0%: flat within a single percentage point, with no reliable jump.

That negative result sets a grounded boundary: **targeted editing currently acts like flipping off a localizable fault switch, not a general capability-learning algorithm.** Future work may push past that line, yet stretching Qwen into "training-free model upgrades across the board" goes far beyond the evidence we have.

## 7. Retestable weights, unreproduced discovery

The [edited model card](https://huggingface.co/RikiyaT/Qwen3.5-0.8B-weight-space-programming) logs a retest by akhaliq using ML Intern: weights were reconstructed from the public diff, verified, and evaluated on H200 over full MATH-500 (500 problems × 4 samples), hitting 51.0% accuracy and a 31.6% truncation rate across roughly 43.4 million generated tokens in 51 minutes. That run used the full multimodal release instead of the original text export, with language-model tensor hashes verified.

So the finished checkpoint reproduces similar scores in a second environment, leaving two gaps:

- The base model got only a 25-question smoke test during this retest, missing a matched 500-problem baseline on the same setup;
- Rebuilding weights from a published diff is far easier than getting an editor to rediscover the fix from scratch, which demands control over randomness, tools, prompts, budgets, and restarts.

The [experiment README](https://github.com/RikiyaT/lm_understand-logs/blob/main/exp8_math/README.md) also notes that some large working directories and agent harness code remain unpublished. When talking about replication, I recommend splitting it into three tiers—rebuilding the weights, rerunning the eval, and reproducing discovery—instead of waving through a blanket "replicated."

Nor should cost be counted as just "50 calls." That 50-call run took 158 turns, 80 Python executions, and four conversations, totaling about 20.3 hours of logged wall time including a 4.7-hour service outage. Wall time padded with downtime captures neither pure GPU time nor optimized production cost. A real bill needs editor tokens, target-model generated tokens, hardware occupancy, and failed retries.

## 8. Engineering takeaway: start with a checkpoint diagnostic loop

For an inference team, the practical move is a loop from failing cases to internal diagnosis, candidate weight diffs, and full regression. The editor proposes hypotheses, the system stores reviewable diffs and hashes, an independent evaluator decides acceptance, and anything failing regression stays out of production.

If you plan to move onto other accelerators such as Ascend, verify architecture, tensor mapping, precision, chat template, and sampling semantics match first, then confirm the patched checkpoint loads and runs cleanly. This study ran no Ascend throughput, latency, or accuracy benchmarks, and editing weights does not make underlying kernels run faster on its own.

Cutting pointless loops can reduce end-to-end token volume, though gains have to be measured directly. Report accuracy, completion rate, repetition rate, generated length, time to first token, intertoken latency, and total compute cost together, separating inference tuning alone, weight editing alone, and both combined. Unchanged matrix shapes still shift system load when output lengths move, and shorter outputs simply emit fewer tokens rather than speeding up kernels.

**Weight-space programming has delivered diagnostic and intervention cases worth digging into. Turning natural language into reliable, low-cost neural-network programming still awaits stronger baselines, broader tasks, multiple independent runs, and end-to-end reproduction.** Reading Qwen's win next to Gemma's stall is where the real value of this study sits.
