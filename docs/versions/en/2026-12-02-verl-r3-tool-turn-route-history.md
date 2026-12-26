---
title: "verl R3 Illustrated: Why Expert Routes for Old Tokens Must Survive a Tool Call"
permalink: /en/2026/12/02/verl-r3-tool-turn-route-history/v1/
date: 2026-12-02T05:37:00+08:00
last_modified_at: "2026-12-02"
summary: "Follow tokens, log probabilities, and expert routes across two generation calls to see how repeated prefill can overwrite the past, how verl splices routes at the retained prefix, and how to isolate the source of training–inference mismatch."
section: explainer
label: "Agentic RL illustrated"
tags: [verl, MoE, R3, Agentic RL, SGLang]
demo: false
sources:
  - title: "verl #8721: preserving routes across tool turns and the accompanying experiments"
    url: "https://github.com/verl-project/verl/pull/8721"
  - title: "verl #8721: diff merged into main"
    url: "https://github.com/verl-project/verl/commit/6d8eb08c5f09210aeaf4598229c99624d4084d10"
  - title: "verl #6054: original issue"
    url: "https://github.com/verl-project/verl/issues/6054"
  - title: "Megatron #9653: separate numerical controls for context parallelism"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/9653"
translated_on: "2026-12-03"
source_sha256: 206cb6556b0714cb62ae348fb5cc4d1110089e2f8902972fa45607b20b3ec902
layout: post
lang: en
version_of: /en/2026/12/02/verl-r3-tool-turn-route-history/
alternate: /2026/12/02/verl-r3-tool-turn-route-history/v1/
---

**Reporting cutoff: December 2, 2026 at 05:37 Beijing time.** This article uses verl #8721, merged into main December 1 at 14:35 Beijing time, and the PR author's public experiments. It follows our [R3 and P/D cache replay explainer]({{ '/en/2026/11/29/moe-rl-r3-kv-route-replay/' | relative_url }}). Here serving has already returned a result to AgentLoop, yet a later call can still overwrite earlier routes.

## 1. Why can a new prefill change the training-side score of an earlier turn?

R3 constrains the training forward pass with the MoE expert routes recorded during rollout, reducing mismatch from choosing different experts. When an agent calls a tool, it pauses generation, executes the tool, appends the result to context, and issues another `generate()`. If the later call prefills the old context again, the server may return a new route snapshot covering earlier positions. The author reproduced this with **fixed weights and no request retractions**. A route change alone therefore cannot be attributed to asynchronous weight updates.

The old logic kept previously sampled log probabilities but replaced all of A's routes with B's snapshot. Training then used historical expert routes recomputed during B to compare against log probabilities sampled during A, pairing different data at the same position. The fix changes how AgentLoop saves results and lets the inference engine repeat prefill when needed. [Original issue](https://github.com/verl-project/verl/issues/6054) · [Code](https://github.com/verl-project/verl/commit/6d8eb08c5f09210aeaf4598229c99624d4084d10)

![Data flow across generation A, the tool and tokenization boundary, and generation B: retain earlier routes and append only new positions from the new snapshot]({{ '/assets/en/verl-r3-tool-turn-route-flow.svg' | relative_url }})

## 2. Splicing five route rows: align the token boundary before appending

Think of each row as the list of expert IDs selected across the MoE layers at one token position. A has stored `[r0,r1,r2]`, and B recomputes `[s0,s1,s2,s3,s4]`. If the prefix is unchanged, training replays `[r0,r1,r2,s3,s4]`. The code uses the stored route row count to slice the suffix from the new snapshot. It does not count turns or split on tool output. Newly covered rows may include tool tokens and the last token sampled by A, which A had yet to process as a model input. **Route tensor rows align with positions processed by the model. A separate policy-loss mask determines which actions are scored.** The number of samples alone cannot determine the number of route rows.

Continuous Token merges tool message boundaries and may remove tokens at the old sequence end. The code subtracts the count removed from the old `prompt_ids` length to obtain the retained upper bound, then slices the stored routes. If the removed final token never had a route row, slicing does not discard an extra valid row. If three rows existed but only two prefix positions survive, keep `[r0,r1]` and take B's suffix starting at zero-based position 2. Routes, tokens, action masks, and log probabilities must agree on the retained boundary, though their original arrays need not have equal lengths. [Merged diff](https://github.com/verl-project/verl/commit/6d8eb08c5f09210aeaf4598229c99624d4084d10)

## 3. Measurements show closer scoring. RL speed and stability remain open

The setup used Qwen3.5-35B-A3B, SGLang 0.5.20, verl/Megatron TP1, and BF16. The experiment deliberately flushed the cache between tool turns to trigger prefill, then scored generated tokens with R3. The public test applied equivalent production changes to its specified baseline. The results do not describe natural online cache hit rates.

| Workload | Trajectories / scored tokens | K3, before → after | Log-probability MAE, before → after |
| --- | ---: | ---: | ---: |
| Bilingual queries | 96 / 29,382 | 0.001854 → 0.000564 (−69.6%) | 0.022825 → 0.012581 |
| Longer document checks | 12 / 49,630 | 0.001425 → 0.000557 (−60.9%) | 0.022401 → 0.014232 |

For each scored token, the author defines `d = train_logprob − rollout_logprob`, K3 as `mean(expm1(d) − d)`, and MAE as `mean(abs(d))`. At small differences each K3 term approximates `d²/2`, making larger discrepancies more influential. Both metrics fell, indicating closer training and rollout scores. No experiment established improved reward, long-run convergence, throughput, or complete elimination of mismatch. [Experiment notes](https://github.com/verl-project/verl/pull/8721)

## 4. Isolating the cause by changing one layer at a time on a fixed trajectory

1. **Check splicing first.** Fix tokens and weights. At each position record the old route, B's recomputed route, the final replay route, action mask, and log probability. Test an unchanged boundary, a boundary with token removal, and a final token without a route row. Verify that B does not overwrite retained positions and that new positions come from B.
2. **Then check caches and weights.** Keep the verified splice fixed and vary cache retention versus recomputation to locate performance or numerical differences. Separately test recovery across weight synchronization within one generation request. That differs from two independent tool-turn `generate()` calls. [#8701](https://github.com/verl-project/verl/pull/8701) cannot directly substitute for this patch.
3. **Check parallelism last.** Fix tokens, routes, and weights. Vary CP at constant TP, then vary TP alone. On the specific TE/FA4 path in [Megatron #9653](https://github.com/NVIDIA/Megatron-LM/pull/9653), forward results across CP settings can be compared bitwise, while cross-CP gradients use tolerance. Production still needs per-token log probabilities and discrepancy quantiles under the combined layout. Two independent unit tests cannot establish end-to-end equivalence.

For agentic RL, **first verify that training sees the routes used at sampling time, then explain the residual numerical drift**. Without this check, experiments changing hardware, parallelism, or caching may all compare against history that has already been overwritten.
