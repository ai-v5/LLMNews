---
title: "LoRA on FP8 Qwen4: Precision Setup and Debugging a Math Drop"
date: 2026-12-07T09:11:26+08:00
summary: "Train with mixed BF16 and FP32, serve in native FP8. One math regression shows how to separate training, merge, and inference precision."
last_modified_at: "2026-12-22"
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
permalink: /en/2026/12/07/qwen4-lora-precision-and-math-regression/
translated_on: "2026-12-22"
source_sha256: "35d6eb30eecd3ef50f954231f0fa6e3e83c58e9a14540827a25d6b5de300f314"
---

LoRA training for Qwen4-35B-A3B ran cleanly on eight Ascend 950DT devices, and the loss marched down. On 600 math problems, though, the native FP8 base answered 288 correctly while the fine-tuned model dropped to 199. The gut reaction is obvious: train in BF16, serve in FP8, blame the precision switch.

Testing it pinned the blame on training hyperparameters instead. Scores had already collapsed with the adapter unmerged and inference still in BF16. Sorting out regressions like this means separating four layers: on-disk weight layout, compute and update precision during training, export rounding, and inference kernels—plus checking whether the parser dropped answers or the model got the math wrong.

## Match precision to each operation

Start with the official checkpoint layout. Ordinary FP8 matrices share one scale per 128 × 128 block. If two blocks both store `2`, with scales of `0.1` and `0.01`, the real values are `0.2` and `0.02`. Cast `2` straight to BF16 and the original value is gone. Qwen4's PLE n-gram table is also stored in FP8, except one global scale covers the entire table. Both layouts need their own loading rules. [Official checkpoint](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8/tree/4d35041fcd017a5608bd83bb65388757919d029c)

Our rule is to let precision follow the operation across four stages:

| Stage | Precision | Engineering rationale |
| --- | --- | --- |
| Load base weights | Multiply FP8 values by their original scales in FP32, write BF16 | Decode stored values first before handing them to training. The resulting BF16 weights keep the original FP8 quantization values. |
| Main forward and backward | Frozen base in BF16; LoRA matrices temporarily cast to BF16 during projections | The base runs forward and passes gradients back to earlier LoRA layers, so BF16 handles the heavy matrix multiplies. |
| Parameter updates | FP32 for LoRA master weights, gradients, cross-rank reductions, cross-entropy, and both AdamW moments | Single-step updates are often small. Keeping them in FP32 limits rounding drift across steps while the base stays frozen. |
| Merge and serve | Compute and add the LoRA delta in FP32; round to BF16 only when writing the 80 original BF16 projections; keep all other tensors from the official file | The write set is fixed upfront. vLLM-Ascend stays on the native FP8 path, leaving the original FP8 weights and scales untouched. |

This setup leans on one convenient checkpoint fact: all 80 target attention projections are already BF16—two in each of 30 gated recurrent attention (GDN) layers and two in each of 10 sparse-attention layers. Each gets a pair of small matrices, A and B, whose output delta adjusts the projection. With updates confined to these 160 small matrices, FP32 goes strictly where it pays off. The table covers tensor and training-interface precision; internal accumulation follows each kernel's own implementation. [LoRA paper](https://arxiv.org/abs/2106.09685) [Training and export implementation](https://gitcode.com/Ascend/torchtitan-ascend/merge_requests/381)

Checking both ends closes the loop on plumbing:

- Training entry: on a fixed 67-token input against an independently dequantized Transformers reference, max logit difference is 0 and FP32 loss matches exactly.
- Export side: tensor-by-tensor diffing shows all 31,616 original FP8 weight tensors and 31,489 scale tensors are byte-for-byte identical, and serving logs confirm native FP8 execution—the base was never requantized.

We also hit a memory snag along the way. Standard FSDP2 temporarily gathered the full PLE table before forward, and a real-weight run failed requesting roughly 38 GiB. Sharding rows across ranks and exchanging only lookup requests and results brought eight-device lookup error down to 0, after which the real model passed a 2,048-token forward and backward check. [Training and export recipe](https://github.com/ai-v5/LLMDeploy/pull/57)

## Test unmerged first: the drop happens before merging

The two initial math runs each had their own baseline: the BF16 path fell from 291/600 to 188/600, and the native FP8 path fell from 288/600 to 199/600. Both cratered about the same. Totals alone leave training, merging, generation, and grading tangled together.

The fastest way to split them is a same-base check using the **step-250 LoRA** from the native FP8 run. Unmerged, the forward pass computes `Wx` and the correction `sB(Ax)` separately, then sums them. Merged, it forms `W + sBA` and rounds back to BF16 before inference. Those match in exact math, while BF16 rounding can swallow a small delta next to a large weight. Running both on one base immediately shows whether the collapse starts before or after merging.

We locked down the diagnostic setup on one machine and serving image: identical prompts, prompt token IDs, greedy decoding, a 2,048-token cap, and integer scoring. We drew 32 problems each from SmallMath levels 3 and 4 of the existing eval set (64 total) to pinpoint the cause.

| Inference path | Level 3 | Level 4 | Both levels |
| --- | ---: | ---: | ---: |
| BF16 base | 25/32 | 8/32 | 33/64 |
| BF16 base + unmerged LoRA | 10/32 | 1/32 | **11/64** |
| BF16 base + merged LoRA | 10/32 | 1/32 | 11/64 |
| Native FP8 base | 23/32 | 12/32 | 35/64 |
| Native FP8 base + merged LoRA | 10/32 | 1/32 | 11/64 |

Row two settles it: **still unmerged and still in BF16, the score had already plunged from 33/64 to 11/64.** Of those 22 regressions, 16 ended normally with a parseable wrong integer, five hit the 2,048-token cap, and only one finished normally without a parseable answer—the model genuinely solved them wrong. Item by item, going from unmerged to BF16 merged flipped four problems right and four wrong, netting zero. Rounding and serving paths nudge individual borderline items; the bulk of the drop is baked into the adapter the moment it attaches.

## Lowering the learning rate recovers 80 problems; a new task verifies FP8 serving

With training isolated as the culprit, the next round held the base, 2,000 training examples, initialization, and LoRA placements fixed, varied only the learning rate, and compared checkpoints step for step. On the 28 held-out AIME screening items, the BF16 base answered 8 correctly.

| Training step | Learning rate `5e-5` | Learning rate `1e-5` |
| --- | ---: | ---: |
| 20 | 13/28 | 12/28 |
| 50 | 2/28 | 9/28 |
| 100 | 2/28 | 13/28 |
| 250 | 2/28 | 4/28 |

At step 100, dropping the learning rate from `5e-5` to `1e-5` gained 11 problems. Pushing `1e-5` out to step 250 sank it right back from 13/28 to 4/28. In the original setup, the run with lower training loss scored worse on held-out problems. Loss only tells you how well the model memorized training target tokens; unseen performance comes from unseen evals.

Exporting the `1e-5` step-100 checkpoint back to native FP8 brought full SmallMath to **279/600**—up 80 from the old step-250 run and nine shy of the 288/600 base. Level 3 climbed from 30 to 68 (base: 69); level 4 climbed from one to 16 (base: 23). This full retest changed both learning rate and stopping step together; isolating the effect of changing training data alone takes a separate controlled run.

Finally, we ran an independent acceptance test on English syllogisms: decide whether premises entail a conclusion. We removed two SemEval training records that duplicated official test text, held out 160 development items, and trained on 792. Using only the dev set, we picked step 99 over steps 24 and 60, then compared the base and merged models under identical native FP8 settings. [SemEval task and evaluation definition](https://github.com/neuro-symbolic-ai/semeval_2026_task_11)

| Independent test | Native FP8 base | Native FP8 with LoRA | Accuracy change |
| --- | ---: | ---: | ---: |
| SemEval syllogistic validity | 137/191 (71.73%) | **176/191 (92.15%)** | **+20.42 percentage points** |
| MMLU-Pro | 8,182/12,032 (68.00%) | 8,242/12,032 (68.50%) | +0.50 percentage points |

On SemEval, 48 items flipped right and nine flipped wrong. Even restricted to the 181 items both models answered in a parseable format, the net gain holds at +31. The table reports official test accuracy; the competition's formal ranking also factors in content bias. MMLU-Pro moved up 0.50 percentage points, below the 5% significance threshold on the overall paired test. [Public recipe and final evaluation](https://github.com/ai-v5/LLMDeploy/pull/57)

Freezing the base, running main compute in BF16, and updating LoRA in FP32 carries syllogism gains straight into native FP8 serving. Byte-level checks guard export integrity, while held-out evaluation during training catches regressions. Next time a fine-tune drops like this, I would run the same adapter unmerged before touching any quantization setting—it is faster and points straight at the real cause.
