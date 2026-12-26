---
layout: post
permalink: /en/2026/11/27/molt-token-vs-flop-efficiency/
title: "MoLT's three accounts: 42% fewer training tokens, yet 17% more compute"
date: 2026-11-27T05:30:46+08:00
last_modified_at: "2026-12-22"
summary: "At the same validation loss, U-MoLT reads 41.8% fewer tokens yet still spends about 17% more theoretical FLOPs along the reported training run. Separate weights, data, compute and inference latency to compare recurrent models fairly."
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
translated_on: "2026-12-22"
source_sha256: "ab06a86c03484f589fb138b76a0117fa0a0d66e85a751659b3ac5fdd2cb73cf3"
---

Shared weights take memory once, while every execution of a shared layer is billed each time it runs. U-MoLT's 700M comparison puts numbers on that split. With only 1.5% more parameters, it matches the baseline's final validation loss on 41.8% fewer tokens, yet along the learning-rate run the paper actually executed it still spends about 17% more theoretical training FLOPs. In this experiment, it saves data and spends more compute.

Paper v1 was submitted at 18:58 UTC on November 25 and appeared in the [November 26 arXiv cs.LG announcement](https://arxiv.org/list/cs.LG/recent).

## 1. What does the model loop over?

A standard deep Transformer runs each block once in order. The simplest loop feeds first-pass hidden states back into the same blocks for another pass. The MoLT family moves part of that cross-pass state into KV memory: later positions can read memory left behind by earlier ones, sparing the current token from rerunning the entire stack unchanged during inference.

U-MoLT splits the stack in two. The encoder builds memory by combining local KV from the current pass with memory KV from the strict prefix. The decoder reads encoder outputs through causal cross-attention to produce representations for prediction. Because the strict prefix holds only earlier tokens, cross-pass memory sees only the past. Under Hybrid-2 inference, the prompt runs two parallel-prefill passes, and the first continuation token's distribution comes from the last prefill position. Every step after that runs the encoder and decoder once while extending the retained caches. Training puts the entire batch of tokens through two passes; Hybrid-2 inference switches to position-wise recurrence, so the two sides use different execution graphs.

Any performance model needs to keep at least three accounts separate:

- **Capacity**: count weights, gradients and optimizer state by unique tensor and shard. Account for KV cache, activations and temporary buffers by implementation; weight sharing leaves that memory unreduced.
- **Compute per token**: tally the blocks, attention, projections and prediction heads actually run in each phase, plus backward passes and recomputation in training. Multiplying unique parameters by `6N` misses the repeated passes.
- **Elapsed time**: beyond FLOPs, track compute throughput, communication, memory traffic and the critical path. Placing recurrent weights across PP stages is a scheduling problem for a different architecture; see our [Loop-PP]({{ '/en/2026/11/25/loop-pp-recurrent-training/' | relative_url }}) write-up.

## 2. Equal tokens, equal loss, equal budget: how do the numbers land?

Both from-scratch runs in appendix A used 64 H20 GPUs, a 4,096-token context and the same 400B-token dataset. The baseline is a 38-layer OLMo3. U-MoLT splits 38 blocks into a 19-layer encoder and a 19-layer decoder, executing two passes with shared parameters. Validation keeps only the final pass's output and skips the first decoder pass, giving 57 block executions.

| Full 400B-token training run | OLMo3 | U-MoLT | Change |
| --- | ---: | ---: | ---: |
| Unique trainable parameters | 700.53M | 711.02M | +1.50% |
| Block executions, training / paper's validation | 38 / 38 | 76 / 57 | 2.00× / 1.50× |
| Theoretical training FLOPs | 1.00× | 2.01× | About doubled |
| Wall-clock time | 110.1 h | 219.2 h | 1.99× |
| Peak active GPU memory | 43.6 GiB | 58.4 GiB | 1.34× |
| Equally weighted validation cross-entropy across 11 domains | 2.598 | 2.553 | −0.045 |

**Equal tokens**: validation loss drops by 0.045, while compute and wall-clock time nearly double and peak active memory climbs to 1.34×. That −0.045 works out to roughly 4.4% lower geometric-mean perplexity across the 11 domains. Downstream task accuracy will not jump a uniform 4.4 points alongside it; each task has to be evaluated on its own.

**Equal loss**: interpolating along the completed validation curves, U-MoLT hits the baseline's 400B-token loss at 232.8B tokens, saving 167.2B tokens. On the paper's theoretical FLOP ledger, however, it burns through the baseline's total budget back at 198.9B tokens. Under fixed run settings, `232.8 / 198.9 ≈ 1.17`—17% more compute. The arithmetic is blunt: when each token costs twice as much, data usage has to drop by half to break even, and a 41.8% saving falls short.

**Equal budget**: 198.9B sits partway through a 400B cosine schedule, before annealing finishes for an endpoint picked at equal FLOPs. Before deciding whether to add recurrence to a next-generation run, rerun complete schedules matched on FLOPs, wall-clock time or GPU-hours, report both loss and downstream scores, and check how the crossover moves across scales. As for [GLM-5.4]({{ '/en/2026/11/24/glm54-loop-kv-decode-budget/' | relative_url }}), that is a separate model and budget and needs its own measurement.

## 3. Nearly identical total inference time, different upfront cost

The paper also ran a separate inference comparison on small models of about 113M parameters. For a 4,096-token prefill plus 64 single-token decode steps, the authors' repository reports this breakdown:

| Inference path | Prefill | Decode | Total |
| --- | ---: | ---: | ---: |
| OLMo3 single pass | 18.1 ms | 982.5 ms | 1,000.6 ms |
| U-MoLT fixed two passes | 24.5 ms | 1,443.0 ms | 1,467.5 ms |
| U-MoLT Hybrid-2 | 26.5 ms | 970.1 ms | 996.6 ms |

Hybrid-2 moves the repeated pass out of each decode step. Against the single-pass baseline, prefill takes about 46% longer and decode takes about 1.3% less time. Total time looks flat only because decode dominates this test. On short-output traffic sensitive to initial response, that extra 46% on prefill goes straight into time to first token. The table covers pure compute time; production queuing, dynamic batching and prefill/decode handoffs stack on top. The same table in the authors' repository tests fully serial, token-wise Mixture-of-Loops without parallel prefill, where total U-MoLT 4K time jumps to about 47.2 seconds—scheduling matters just as much as architecture.

A separate quality check compares schedules on the same checkpoint with a 128-token prefill and fixed continuation text. Table 6 reports perplexities of 26.58 for fixed two-pass U-MoLT and 26.56 for Hybrid-2, nearly indistinguishable on that short text. Open-ended generation, long contexts, concurrency and reasoning tasks call for separate evaluations. The repository releases a minimal BlaGPT implementation, small-scale recipes and operators; the full reproduction artifacts for the 64-GPU, 400B-token training run are not in it.

## 4. Putting this to work in model selection

When the question is whether another pass pays off, I would ask for three curves first: validation loss against training tokens, against FLOPs and against actual GPU-hours. With quality-matched checkpoints in hand, benchmark inference by breaking out TTFT, TPOT, effective concurrency, KV bytes per token and throughput across input and output lengths—covering both long prompts with short outputs and short prompts with long outputs. Lining up training and serving costs tells you whether the gain comes from weight reuse, data efficiency or genuinely less machine time.
