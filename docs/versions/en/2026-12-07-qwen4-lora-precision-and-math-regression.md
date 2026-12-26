---
title: "Qwen4 LoRA in Practice: Training from FP8 and Diagnosing a Math Accuracy Drop"
date: 2026-12-07T09:11:26+08:00
summary: "Why mix BF16 and FP32 during training if Qwen4 still serves through native FP8? A math regression shows how to test training, merging, and inference precision separately."
section: explainer
label: "Model training"
tags: [Qwen4, LoRA, FP8, BF16, Ascend, FSDP2]
demo: false
sources:
  - title: "Official Qwen4-35B-A3B FP8 checkpoint"
    url: "https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8/tree/4d35041fcd017a5608bd83bb65388757919d029c"
  - title: "TorchTitan-Ascend integration, export, and tests"
    url: "https://gitcode.com/Ascend/torchtitan-ascend/merge_requests/381"
  - title: "Public LLMDeploy recipe and final evaluations"
    url: "https://github.com/ai-v5/LLMDeploy/pull/57"
  - title: "Original LoRA paper"
    url: "https://arxiv.org/abs/2106.09685"
  - title: "SemEval-2026 Task 11 definition and data"
    url: "https://github.com/neuro-symbolic-ai/semeval_2026_task_11"
  - title: "MMLU-Pro benchmark"
    url: "https://github.com/TIGER-AI-Lab/MMLU-Pro"
permalink: /en/2026/12/07/qwen4-lora-precision-and-math-regression/v1/
translated_on: "2026-12-07"
source_sha256: 35ae0b97bdd26a7ab0d82bd64e4284ef7357b8a952eacc3b5d218125cf04f846
layout: post
lang: en
version_of: /en/2026/12/07/qwen4-lora-precision-and-math-regression/
alternate: /2026/12/07/qwen4-lora-precision-and-math-regression/v1/
---

LoRA training for Qwen4-35B-A3B ran on eight Ascend 950DT devices, and the training loss fell. Then came the same 600 math problems. The native FP8 base answered **288** correctly. The fine-tuned model answered **199**. The obvious question was whether switching from BF16 training to native FP8 serving had erased the gains.

Answering it meant separating several operations. On-disk weights, training computation and parameter updates, rounding during export, and the kernels used at inference each have a precision of their own. We also had to see whether the grader was missing valid answers or the model was actually solving problems incorrectly.

## Where do FP8, BF16, and FP32 fit?

Start with the official checkpoint. Each **128 × 128** block in an ordinary FP8 matrix shares a scale. Suppose two blocks both store the number `2`. With scales of `0.1` and `0.01`, those entries represent `0.2` and `0.02`. Re-expressing `2` in BF16 does not tell you which value it represents. Qwen4's PLE n-gram table is also stored in FP8, with one global scale for the entire table. Each layout needs its own loading rule. [Official checkpoint](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8/tree/4d35041fcd017a5608bd83bb65388757919d029c)

We chose precision operation by operation.

| Stage | Precision used | Why |
| --- | --- | --- |
| Load the base weights | Multiply FP8 values by their original scales in FP32, then write BF16 weights | Interpret the stored values according to the checkpoint format before preparing them for training. The resulting BF16 values still reflect the original FP8 quantization. |
| Main forward and backward computation | The frozen base uses BF16. The LoRA matrices are temporarily cast to BF16 for the projections | The base still participates in the forward pass and propagates gradients to earlier adapters. BF16 handles most matrix computation. |
| Training updates | FP32 LoRA master parameters, their gradients and cross-rank gradient reductions, cross-entropy, and the first and second AdamW moments | Individual updates can be small. Keeping the update path in FP32 reduces rounding across steps. The base stays frozen. |
| Merge and serve | Compute and add the LoRA delta in FP32. Round to BF16 when writing the 80 original BF16 projections. Carry over the other tensors from the official checkpoint | The write set is known in advance. vLLM-Ascend continues to use native FP8, and the original FP8 weights and scales need no requantization. |

The design uses a property of this checkpoint. The 80 selected attention projections were already BF16: two in each of 30 gated recurrent attention (GDN) layers and two in each of 10 sparse-attention layers. At each projection, two small matrices, A and B, compute a correction to the original output. Training updates these 160 small matrices, so FP32 can be concentrated where updates actually happen. The table describes tensor and training-interface precision. Internal accumulation depends on the kernel implementation. [LoRA paper](https://arxiv.org/abs/2106.09685) [Training and export implementation](https://gitcode.com/Ascend/torchtitan-ascend/merge_requests/381)

We verified both ends separately. With a fixed 67-token input, the training entry point matched an independently dequantized Transformers reference, with zero maximum logit difference and identical FP32 loss. After export, **31,616 original FP8 weight tensors and 31,489 scale tensors were byte-for-byte identical**, and serving logs confirmed native FP8. There was one memory issue along the way. Ordinary FSDP2 temporarily gathered the PLE table before the forward pass, and a real-weight run failed while requesting about 38 GiB. We kept rows on their owning devices and exchanged lookup requests and results. The eight-device lookup check matched exactly, and the full model then passed a 2,048-token forward and backward test. [Training and export recipe](https://github.com/ai-v5/LLMDeploy/pull/57)

## Leave LoRA unmerged and find where accuracy starts falling

The two initial math experiments each had their own baseline. The BF16 path went from **291/600 to 188/600**. The native FP8 path went from **288/600 to 199/600**. Both declines were large. Totals alone still left training, merging, and output or grading behavior entangled.

We ran a smaller comparison using **the same step-250 adapter** from the native FP8 experiment. With LoRA unmerged, the model computes the original output `Wx` and separately adds the adapter output `sB(Ax)`. Merging instead forms `W + sBA` and writes it back in BF16 for inference. These expressions agree in exact arithmetic. A small delta can round away when written back next to a larger weight. Comparing the two modes on the same base reveals whether the big regression had already happened before the merge.

On the same machine and serving image, we fixed the questions, prompt token IDs, greedy decoding, the 2,048-token generation limit, and integer scoring. We sampled 32 problems each from SmallMath levels 3 and 4. These 64 items came from the previous evaluation and served as a diagnostic panel.

| Inference path | Level 3 | Level 4 | Both levels |
| --- | ---: | ---: | ---: |
| BF16 base | 25/32 | 8/32 | 33/64 |
| BF16 base + **unmerged** LoRA | 10/32 | 1/32 | **11/64** |
| BF16 base + merged LoRA | 10/32 | 1/32 | 11/64 |
| Native FP8 base | 23/32 | 12/32 | 35/64 |
| Native FP8 base + merged LoRA | 10/32 | 1/32 | 11/64 |

The second row is decisive for this panel. **Accuracy was already down from 33 to 11 with the adapter unmerged and inference still in BF16.** Of the 22 newly wrong answers, 16 finished normally and returned a parseable but wrong integer, five hit the generation limit, and one finished without a parseable answer. Merging in BF16 did change individual outcomes: four became correct and four became wrong. Rounding and the serving path can matter for individual questions. Most of the net decline was present as soon as the adapter was attached.

## What did the learning-rate change recover, and what did the new task establish?

We held the base, 2,000 training examples, initialization, and LoRA placements fixed. We changed the learning rate and compared checkpoints at the same step. The BF16 base answered **eight** of the 28 held-out AIME items used for screening.

| Training step | Learning rate `5e-5` | Learning rate `1e-5` |
| --- | ---: | ---: |
| 20 | 13/28 | 12/28 |
| 50 | 2/28 | 9/28 |
| 100 | 2/28 | 13/28 |
| 250 | 2/28 | 4/28 |

At step 100, the lower learning rate answered 11 more questions. Continuing that run to step 250 took it from 13 correct back down to four. The original training configuration also achieved a lower training loss and worse held-out scores. Training loss measures how well the model fits the target tokens. Performance on unseen problems comes from testing those problems.

We exported the `1e-5` step-100 checkpoint to native FP8 and retested all of SmallMath. It reached **279/600**, 80 above the original step-250 result and nine below the base. On level 3 it recovered from 30 to 68 correct, versus 69 for the base. On level 4 it recovered from one to 16, versus 23 for the base. The full comparison changed both the learning rate and the stopping point. The independent effect of changing the training data remains unmeasured.

For the final experiment we chose a task with a clear held-out evaluation: decide whether the premises of an English syllogism entail its conclusion. We dropped two training records whose text duplicated official test items, held out 160 development examples, and trained on 792. We used only the development set to choose step 99 from steps 24, 60, and 99. Then we compared the original and merged models under identical native FP8 settings. [SemEval task and evaluation definition](https://github.com/neuro-symbolic-ai/semeval_2026_task_11)

| Independent test | Native FP8 base | Native FP8 with LoRA | Accuracy change |
| --- | ---: | ---: | ---: |
| SemEval syllogistic validity | 137/191 (71.73%) | **176/191 (92.15%)** | **+20.42 percentage points** |
| MMLU-Pro | 8,182/12,032 (68.00%) | 8,242/12,032 (68.50%) | +0.50 percentage points |

On SemEval, **48 answers became correct and nine became wrong**. Restricting the comparison to the 181 items that both models answered in a parseable format still left a net gain of 31. The table reports accuracy on the official test set. The competition's ranking also accounts for content bias. The smaller MMLU-Pro change did not meet the 5% significance threshold in the overall paired test. [Public recipe and final evaluation](https://github.com/ai-v5/LLMDeploy/pull/57)

Freezing the base, using BF16 for the main computation, and updating LoRA in FP32 carried the syllogism gains into native FP8 serving. The math experiment shows why even a byte-verified merge needs held-out evaluation during training. When a similar regression appears, running the same adapter unmerged is often a faster way to locate it than rebuilding the quantized checkpoint with new settings.
