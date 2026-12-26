---
layout: post
permalink: /en/2026/11/27/molt-token-vs-flop-efficiency/v1/
title: "MoLT's cost accounts: why 42% fewer training tokens still cost 17% more compute"
date: 2026-11-27T05:30:46+08:00
last_modified_at: "2026-11-27"
summary: "U-MoLT reads 41.8% fewer tokens at the same validation loss, yet spends about 17% more theoretical FLOPs along the reported training trajectory. Comparing recurrent models requires separate accounts for weights, data, compute and inference latency."
section: explainer
label: "Recurrent Transformers and training costs"
tags: [MoLT, Loop Transformer, training compute, KV Cache, inference]
demo: false
sources:
  - title: "Mixture-of-Loops Transformer, arXiv v1"
    url: "https://arxiv.org/abs/2611.34923"
  - title: "Paper appendix A.1: 400B-token training comparison and compute costs"
    url: "https://arxiv.org/pdf/2611.34923v1#page=26"
  - title: "Authors' MoLT repository: inference breakdown and small-scale BlaGPT recipes"
    url: "https://github.com/hustvl/MoLT"
translated_on: "2026-12-03"
source_sha256: 1d26d22ed45abf344481fc1264f8318598921d7ffb2941f50a51fbf5ad795b9e
lang: en
version_of: /en/2026/11/27/molt-token-vs-flop-efficiency/
alternate: /2026/11/27/molt-token-vs-flop-efficiency/v1/
---

**Count shared weights once. Count each execution of a shared layer.** U-MoLT's 700M comparison puts numbers on that distinction. With only 1.5% more parameters, it reaches the baseline's final validation loss on 41.8% fewer tokens. Along the learning-rate trajectory actually run, it still spends about 17% more theoretical training FLOPs. The experiment demonstrates data efficiency, while training compute rises.

The editorial review closed at **05:30 Beijing time on November 27**. Version 1 was submitted at 18:58 UTC on November 25 and appeared in the [November 26 arXiv cs.LG announcement](https://arxiv.org/list/cs.LG/recent). Below we distinguish author measurements, conversions from the paper's figures and untested extrapolations.

## 1. What does the model loop over?

An ordinary deep Transformer executes each block once in sequence. A simple loop can run the same blocks again with first-pass hidden states as input. The MoLT family moves some cross-pass information into **KV memory**. Later positions can read memory formed by earlier ones without forcing the current token to rerun the entire stack unchanged at inference.

U-MoLT splits the stack in two. An encoder builds memory by combining local KV from the current pass with memory KV from the strict prefix. A decoder reads encoder outputs through causal cross-attention to produce representations for prediction. The strict prefix contains only earlier tokens, preventing cross-pass memory from exposing future answers. At Hybrid-2 inference, the prompt goes through two parallel-prefill passes. The distribution for the first continuation token comes from the last prefill position. Each later step runs the encoder and decoder once and extends the retained caches. This position-wise recurrence uses a different execution graph from putting every training token through two passes.

Performance models should account for at least three quantities separately.

- **Capacity.** Count weights, gradients and optimizer state by unique tensor and shard. Account for KV, activations and temporary buffers according to implementation. They need not shrink in proportion to shared weights.
- **Compute per token.** Count the blocks, attention, projections and prediction heads actually executed in each phase. Training adds backward passes and recomputation. A single 6N multiplier on unique parameters loses these distinctions.
- **Elapsed time.** In addition to FLOPs, measure compute throughput, communication, memory traffic and the critical path. For a different architecture's pipeline-stage placement of recurrent weights, see our [Loop-PP analysis]({{ '/en/2026/11/25/loop-pp-recurrent-training/' | relative_url }}).

## 2. What changes at equal tokens, equal loss and equal budget?

Both from-scratch runs in appendix A used 64 H20 GPUs, a 4,096-token context and the same 400B-token dataset. The baseline was a 38-layer OLMo3. U-MoLT splits 38 blocks into a 19-layer encoder and 19-layer decoder and executes two passes with shared parameters. Validation used only the final pass's output, allowing the first decoder pass to be skipped for 57 block executions.

| Full 400B-token training run | OLMo3 | U-MoLT | Change |
| --- | ---: | ---: | ---: |
| Unique trainable parameters | 700.53M | 711.02M | +1.50% |
| Block executions, training / paper's validation | 38 / 38 | 76 / 57 | 2.00× / 1.50× |
| Theoretical training FLOPs | 1.00× | 2.01× | Approximately doubled |
| Wall-clock time | 110.1 h | 219.2 h | 1.99× |
| Peak active GPU memory | 43.6 GiB | 58.4 GiB | 1.34× |
| Equally weighted validation cross-entropy across 11 domains | 2.598 | 2.553 | −0.045 |

**Equal tokens.** Validation loss fell, while compute and time nearly doubled. The loss difference implies a roughly 4.4% fall in geometric mean perplexity across domains. It does not imply a uniform 4.4-point increase in task accuracy.

**Equal loss.** Interpolating on measured validation curves, U-MoLT reached the baseline's 400B-token loss at 232.8B tokens, saving 167.2B data tokens. On the paper's theoretical FLOP account it had exhausted the baseline compute budget at 198.9B tokens. At fixed run settings, `232.8 / 198.9 ≈ 1.17`. With about twice the cost per token, the recipe would need roughly half the baseline's data to break even on compute. A 41.8% saving falls short.

**Equal budget.** The 198.9B point is partway through the full 400B cosine schedule. It has not been trained through annealing with an endpoint selected for equal total FLOPs. To inform a next-generation training decision, run complete recipes matched on FLOPs, wall time or GPU-hours, report loss and downstream scores and see whether the crossover moves across scales. These results also provide no measurement of [GLM-5.4]({{ '/en/2026/11/24/glm54-loop-kv-decode-budget/' | relative_url }}) costs.

## 3. Nearly equal total inference time conceals different upfront costs

The paper ran another comparison on small models of about 113M parameters. For a 4,096-token prefill followed by 64 single-token decode steps, the authors' repository breaks down total time as follows.

| Inference path | Prefill | Decode | Total |
| --- | ---: | ---: | ---: |
| OLMo3 single pass | 18.1 ms | 982.5 ms | 1,000.6 ms |
| U-MoLT fixed two passes | 24.5 ms | 1,443.0 ms | 1,467.5 ms |
| U-MoLT Hybrid-2 | 26.5 ms | 970.1 ms | 996.6 ms |

Hybrid-2 moves repeat execution out of each generation step. Compared with the single-pass baseline, prefill took about 46% longer and decode about 1.3% less time. Decode dominates this test, bringing totals close. **Similar total time does not establish similar time to first token.** The table measures compute phases, excluding production queues, dynamic batching and prefill/decode handoffs. The repository's same U-MoLT 4K table reports about 47.2 seconds for fully serial token-wise Mixture-of-Loops without parallel prefill. Scheduling matters alongside architecture.

A separate quality test compared inference schedules with the same checkpoint, a 128-token prefill and fixed continuation text. Table 6 reports perplexities of 26.58 for fixed two-pass U-MoLT and 26.56 for Hybrid-2. This supports similar predictive loss in that short test. Open-ended generation, long texts, concurrency and reasoning tasks need their own evaluations. The repository releases a minimal BlaGPT implementation, small-scale recipes and operators, only part of what is needed to reproduce 400B-token training on 64 cards.

## 4. Applying the results to model selection

To decide whether another pass is worthwhile, I would first ask for three curves: **validation loss against training tokens, FLOPs and actual accelerator-hours**. Then run inference on quality-matched checkpoints, breaking out TTFT, TPOT, effective concurrency, KV bytes per token and throughput by input and output length. Include both long prompts with short outputs and short prompts with long outputs. Accounting for both training and deployment costs shows whether an advantage comes from weight reuse, data utilization or genuinely less machine time.
