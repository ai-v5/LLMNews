---
title: "Weight-Space Programming: An LLM Can Edit Weights Directly, but Fixing a Loop Is Different from Learning Math"
permalink: /en/2026/11/03/weight-space-programming/
date: 2026-11-03T08:14:00+08:00
summary: "From reading small networks to editing Qwen3.5-0.8B, these experiments explore diagnosis in weight space. Gradient-free edits still receive feedback, higher scores need not indicate new capabilities, and a small edit can carry significant cost or side effects."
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
translated_on: '2026-12-26'
source_sha256: fcf8bec613ee08f45c3e1ec62dce6315c648ffa28b8b221f6c34d2153a0a61c9
editorial_version: v2
last_modified_at: '2026-12-26'
---


## The strongest evidence is fixing a fault, not replacing training

On November 2, 2026, Rikiya Takehi, Jayden Teoh, Alex Zhang, and Omar Khattab published the research blog [Sparks of Weight-Space Programming](https://rikiyat.github.io/blog/weight-space-programming/). This analysis draws on the post, public experimental records, and model cards. We have not independently run the experiments or confirmed formal peer-reviewed publication.

The authors call the method **Weight-Space Programming**: a general-purpose LLM takes a natural-language goal and directly analyzes, writes, or edits another network's weights, rather than writing training scripts and handing updates to an optimizer.

The most striking result is on Qwen3.5-0.8B. Under matched evaluation settings, an edit found with a 50-forward-call budget pushed MATH-500 from 7.9% to 48.1%. Its main mechanism alleviated severe reasoning loops so the model more often answered before the length limit. **This supports targeted parameter editing to remove a behavioral obstacle. It does not yet establish that LLMs can generally inject reasoning skills a model previously lacked.**

## 1. What does it mean to read and write weights directly?

Three distinctions matter:

- **Parameter values change.** The deliverable is an edited set of weights. Largely preserving parameter structure leaves room for changes in the values.
- **The core experiments still used data and feedback.** A few small-network tests supplied only raw weights as text. The Qwen experiment supplied practice questions, answers, activations, and generated outputs, and allowed repeated exploration.
- **“No training” has a specific experimental meaning.** The rules barred backpropagation, autodiff, optimizers, and iterative fitting against a loss. The editor could still select and revise interventions based on forward results. Search consumed resources and supervised information was available.

Small networks fit in context, so the LLM can infer behavior from input layout, output actions, and spatial structure in the matrices. Large-model weights never fit in a prompt, so the LLM leans on Python tools to inspect tensors, compute statistics, and save edits. Put plainly, **the LLM proposes a diagnostic hypothesis, tests it with tools, and applies a structured intervention.**

## 2. What the blog proved—and where it hit a wall

The [blog](https://rikiyat.github.io/blog/weight-space-programming/) groups experiments into reading, repairing, and writing. They differ in available information and success criteria, so they cannot jointly establish that arbitrary weights alone reveal everything about a model.

| Scenario | Available information or tools | What the results support and where they stop |
| --- | --- | --- |
| Identify a game policy network's task | About 17,000 weights as text for a common architecture, plus the meanings of input channels and actions | The authors report all four games identified. The supplied input/output semantics also carry important information. |
| Recognize simple shape generators | Weights of three small diffusion networks, without forward runs | The shapes were recognizable, but filled shapes were interpreted as outlines. Reading structure did not fully recover behavior. |
| Identify a small language model's training language | Examine intermediate weights with input/output layers removed. Python allowed, network execution prohibited. | Shows the possibility of using internal structure for classification on a small, controlled sample. |
| Distinguish sycophantic and honest models | Initially just two sets of weights, later attention observations | Four weights-only attempts failed. Success required attention on self-written text, limiting claims for assessment-free auditing. |
| Edit mathematical behavior in Qwen and Gemma | Weights, practice sets, and budgeted forward feedback | Qwen showed substantial loop repair. Gemma showed no reliable capability gain. |

A Go experiment also encoded heuristic play in a network. Under fixed 9×9 rules and architecture, layered computations first represented liberties, capture, and group preservation. Permitted game feedback then guided revisions. This is an example of mapping a describable algorithm into a network. It does not establish general superiority to reinforcement learning on open-ended tasks. Compare budgets, opponents, and network sizes separately before interpreting any one win rate as representative.

## 3. What happened in the Qwen experiment?

The [Experiment 8 README](https://github.com/RikiyaT/lm_understand-logs/blob/main/exp8_math/README.md) identifies the editor as Astra through Codex CLI (logged as `gpt-6-astra`). It targeted the text portion of Qwen3.5-0.8B with thinking enabled. This describes the authors' setup, without an independent certification of capabilities.

The editor received:

1. A CPU Python kernel with read/write access to weights but no permission to run the target model directly.
2. 7,469 GSM8K train problems, 7,275 MATH train problems, plus AIME practice material listed in the docs;
3. A budget of 10, 25, or 50 controlled forward calls returning generations or teacher-forced internals.

**Fifty calls are neither 50 problems nor 50 matrix forwards on one sequence.** A generation call could process up to 512 practice questions, or 256 each for paired original/edited comparisons. A teacher-forced call could inspect up to 1,024 texts. “Only 50 examples” would seriously understate the information and compute budget. The authors say final evaluation sets were withheld from the editor.

In the 50-call run, the editor saw extensive repetition in the first practice outputs: 85 of 96 answers hit the 32,768-token limit. Tracing activations led the editor to loop-related write directions in MLP layers 15 and 19, where it applied a sparse low-rank edit to 64 `down_proj` output columns per layer. The [final experiment report](https://github.com/RikiyaT/lm_understand-logs/blob/main/exp8_math/runs/p50c/work_notes/final_report.md) specifies `W′ = W₀ − 6 · outer(u, mask64 ⊙ (uᵀW₀))`, where `u` is the layer's unit loop direction, the mask selects 64 columns, and the coefficient is 6. Standard orthogonal projection removal would use a coefficient of 1.

These positions total **2 × 64 × 1,024 = 131,072 existing parameter locations**, about 0.016% of the model. No new parameters were added. After conversion to evaluation bfloat16, 130,188 elements actually differed numerically from the originals. Locations touched and values changed after rounding are distinct counts.

This cut selectively shifts the directional component specific neurons write into the residual stream. This does not prove the direction controls only loops. High-dimensional representations may reuse a direction, leaving the causal interpretation and side effects for further tests.

## 4. Read the score jump next to the truncation rate

The table comes from the [authors' public evaluation record](https://github.com/RikiyaT/lm_understand-logs/blob/main/exp8_math/README.md). Each budget produced a separate run and final edit. The rows do not constitute a continuous training curve.

| Qwen3.5-0.8B | MATH-500 | GSM8K | IFEval | MATH-500 at length limit |
| --- | ---: | ---: | ---: | ---: |
| Original weights | 7.9% | 13.8% | 21.0% | 93.0% |
| 10-call budget | 12.3% | 25.7% | 49.0% | 87.2% |
| 25-call budget | 14.1% | 25.1% | 39.9% | 86.4% |
| 50-call budget | 48.1% | 67.1% | 62.3% | 33.1% |

Evaluations enabled thinking with up to 32,768 new tokens at temperature 0.6, top-p 0.95, top-k 20, and presence penalty 1.5. MATH-500 drew four samples per problem and GSM8K and IFEval drew two. Results are sample-mean accuracy rather than pass@k, which would count success on any attempt.

MATH-500 rose **40.2 percentage points** while truncations dropped **59.9 percentage points**. This is consistent with removal of a loop obstacle. IFEval gains suggest effects beyond mathematics. More complete outputs do not resolve every remaining reasoning error. With the 50-call edit, 33.1% of MATH-500 responses still hit the limit.

Hitting the limit is an important indicator but an imperfect measure of looping. Long, valid reasoning can also be truncated. A fuller evaluation should measure repetitions, normal completions, correctness, and length distributions separately.

## 5. The missing baseline: could inference tuning achieve similar gains?

The [official Qwen model card](https://huggingface.co/Qwen/Qwen3.5-0.8B) already warns that the 0.8B model tends to loop in thinking mode. It recommends temperature 1.0 for **text thinking**. The blog uses 0.6. Other relevant settings also warrant task-by-task comparison, since different thinking configurations amount to different protocols.

This leaves the paired result intact: it tests whether editing helps under those settings. A more practical question remains open:

> Compared with a base model whose sampling, penalties, and length budget have been carefully tuned, does direct weight editing still deliver a unique gain?

The missing controls are straightforward: the official recommended settings, a sensible sweep over sampling and repetition penalties, and paired base-vs-edited runs across length budgets. If cheaper configuration changes recover most of the gain, the economics of weight editing change. If the repair persists across settings, the evidence strengthens.

A small share of changed parameters can likewise produce broad behavioral shifts. Test ordinary conversation, code, multilingual use, long context, and structured output. Improvements on a few benchmarks cannot establish freedom from forgetting or side effects.

## 6. Why Gemma's negative result matters more

The [Gemma follow-up](https://github.com/RikiyaT/lm_understand-logs/blob/main/exp8_math/gemma_followup/README.md) chose Gemma 3 270M IT, which loops less often. Only 8.5% of its base MATH-500 responses hit the length cap. Arithmetic errors and invalid algebra were the chief problems, without a clear loop mechanism preventing answers from finishing.

Under the experiment's format-tolerant scoring, the original model scored 6.8%. Budgets of 5, 10, 25, and 50 calls produced 7.0%, 7.6%, 7.7%, and 7.0%, respectively, without a reliable large gain. The grader uses alternative answer extraction when a boxed answer is absent. These scores cannot be compared directly with Qwen's strict boxed protocol.

This negative result supports a narrower working hypothesis: **targeted editing currently looks more like removing a localizable fault than a general algorithm for learning capabilities.** It does not rule out future capability gains, but it prevents extrapolating Qwen into broad model enhancement without training.

## 7. Retestable weights, unreproduced discovery

The [edited model card](https://huggingface.co/RikiyaT/Qwen3.5-0.8B-weight-space-programming) documents reconstruction and retesting by akhaliq using ML Intern. The public diff was applied and the weights checked. A full H200 MATH-500 run with 500 problems × four samples gave 51.0% accuracy and 31.6% hitting the cap. The card reports roughly 43.4 million generated tokens in 51 minutes and specifies the full multimodal release in place of the original experiment's text export, with language-model tensor hashes verified.

This strengthens evidence that **the final weights' effect can be retested**, with two limitations:

- The original model received only a 25-question smoke test in this retest, rather than a paired full 500-question baseline.
- Reconstructing a model from a published diff differs from having an editor rediscover the same fix from scratch. The latter requires controls on randomness, tools, prompts, budgets, and restart behavior.

The [experiment README](https://github.com/RikiyaT/lm_understand-logs/blob/main/exp8_math/README.md) also notes that some large working directories and agent harness code remain unpublished. Distinguish reconstructing weights, rerunning evaluation, and reproducing discovery before calling a result “replicated.”

Cost also extends beyond 50 calls. The 50-call run took 158 turns, 80 Python executions, and four conversations, with about 20.3 hours of logged wall time including about 4.7 hours of service unavailability. This is neither GPU time nor an optimized production cost benchmark. A real bill needs editor tokens, target-model generated tokens, hardware occupancy, and failed retries.

## 8. Engineering use: start with checkpoint diagnosis

The following are engineering inferences, beyond the authors' verified deployment results.

An inference team could build a loop from failing examples to internal diagnosis, candidate weight edits, and broad regression tests. The editor proposes hypotheses. The system preserves reviewable parameter diffs and hashes. An independent evaluator decides acceptance. Edits that fail regression should not enter production.

For other accelerators, including Ascend, first verify consistent architecture, tensor mapping, precision, chat template, and sampling semantics. Then check whether the modified checkpoint loads and runs correctly. **This research supplies no Ascend throughput, latency, or accuracy results and demonstrates no intrinsic hardware speedup from editing.**

Reducing useless loops may lower end-to-end generation volume, but the benefit requires measurement. At minimum report accuracy, completion, repetition, generated length, time to first token, intertoken latency, and total compute cost. Compare tuning alone, editing alone, and both together. Unchanged matrix dimensions do not preclude system effects, and shorter outputs do not establish faster underlying kernels.

**Weight-space programming has delivered diagnostic and intervention cases worth digging into. General, low-cost, reliable “programming of neural networks through language” still needs stronger baselines, broader tasks, multiple independent runs, and end-to-end reproduction.** The Qwen success and Gemma failure together delineate what this work establishes.
