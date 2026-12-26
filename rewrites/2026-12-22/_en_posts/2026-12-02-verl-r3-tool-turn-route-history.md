---
title: "verl R3 Illustrated: Why a New Prefill Must Not Overwrite Old Tokens' Expert Routes After a Tool Call"
permalink: /en/2026/12/02/verl-r3-tool-turn-route-history/
date: 2026-12-02T05:37:00+08:00
last_modified_at: "2026-12-22"
summary: "Trace tokens, log-probs, and expert routes across two generate calls to see how repeated prefill overwrites history, how verl splices routes at the retained prefix, and in what order to isolate training-inference mismatch."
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
translated_on: "2026-12-22"
source_sha256: "1bffd240d7f8fabfee187091f43a6bfb84a14ac4bda28fbbaa45db85c4efed7d"
---

When a second `generate()` after a tool call repeats prefill, verl used to overwrite old tokens' recorded expert routes with the new snapshot while keeping the old log-probs—desynchronizing training and inference even with frozen weights and zero request retractions. verl #8721, merged into main on December 1, 2026 at 14:35 Beijing time, fixes this where AgentLoop saves results by splicing routes at the retained prefix. In public tests that flushed the cache between tool turns to force recomputation, K3 dropped by 60.9%–69.6%. It plugs the gap right after our [R3 and P/D cache replay explainer]({{ '/en/2026/11/29/moe-rl-r3-kv-route-replay/' | relative_url }}): serving has already returned results to AgentLoop, yet the multi-turn loop itself ended up rewriting history.

## 1. How does a fresh prefill change the training score of an earlier turn?

R3 feeds the MoE expert routes recorded during rollout into the training forward pass so both sides pick the same experts instead of drifting in log-prob space. Tool calls split a trajectory in two: pause generation A, run the tool, append its output to context, and launch a second `generate()` (B). If B prefills the old context again, the server can return a new route snapshot that covers earlier positions. The PR author reproduced this with fixed weights and no request retractions, so do not jump to blaming async weight updates when routes shift.

The old bug was straightforward: log-probs stayed from A's sampling run, while the entire route table got replaced with B's snapshot. Training then paired B's recomputed expert paths against A's sampled scores—two different computations attached to the same token position. The fix lives in how AgentLoop stores results, leaving the inference engine free to repeat prefill whenever it needs to. [Original issue](https://github.com/verl-project/verl/issues/6054) · [Code](https://github.com/verl-project/verl/commit/6d8eb08c5f09210aeaf4598229c99624d4084d10)

![Data flow across generation A, the tool and tokenization boundary, and generation B: retain earlier routes and append only new positions from the new snapshot]({{ '/assets/en/verl-r3-tool-turn-route-flow.svg' | relative_url }})

## 2. Splicing five route rows: align the token boundary, then append the suffix

Picture each row of the route tensor as the list of expert IDs picked across MoE layers at one token position. Suppose A has stored `[r0,r1,r2]` and B recomputes `[s0,s1,s2,s3,s4]`. As long as the prefix holds, training replays `[r0,r1,r2,s3,s4]`.

The implementation is simple: it slices B's suffix using the number of stored route rows rather than splitting by turn count or tool output. Newly appended rows can hold tool tokens plus the last token sampled in A, which A had not yet fed back through the model. Keep two ideas separate here: route-tensor rows line up with positions the model has actually processed, while a separate policy-loss mask decides which actions get scored. Sample counts and route row counts are inherently different numbers.

When Continuous Token merges tool-message boundaries, it can trim tokens off the end of the old sequence. In that case the code subtracts the removed token count from the old `prompt_ids` length to compute the retained upper bound, then slices the stored routes. If the trimmed trailing token never had a route row, slicing leaves every valid row intact. Say three rows were stored and only two prefix positions survive: keep `[r0,r1]` and append B's suffix starting at zero-based index 2. Routes, tokens, action masks, and log-probs can have different raw array lengths as long as all four align to the same retained boundary. [Merged diff](https://github.com/verl-project/verl/commit/6d8eb08c5f09210aeaf4598229c99624d4084d10)

## 3. Measurements: K3 fell 60%–70%, with testing scoped to R3 scoring

The test rig ran Qwen3.5-35B-A3B, SGLang 0.5.20, verl/Megatron TP1, and BF16. The author applied the equivalent production patch on the specified baseline, flushed the cache between tool turns to force a fresh prefill, and scored generated tokens with R3. Those numbers measure forced recomputation after manual cache flushes between turns; live gains depend on natural cache hit rates.

| Workload | Trajectories / scored tokens | K3, before → after | Log-prob MAE, before → after |
| --- | ---: | ---: | ---: |
| Bilingual queries | 96 / 29,382 | 0.001854 → 0.000564 (−69.6%) | 0.022825 → 0.012581 |
| Longer document checks | 12 / 49,630 | 0.001425 → 0.000557 (−60.9%) | 0.022401 → 0.014232 |

For each scored token, the author defines `d = train_logprob − rollout_logprob`, K3 as `mean(expm1(d) − d)`, and MAE as `mean(abs(d))`. When `d` is small, each K3 term approximates `d²/2`, so it reacts harder to outliers—if a handful of tokens drift, K3 jumps ahead of MAE. Both metrics dropped after the patch: K3 fell 69.6% on bilingual queries (MAE 0.022825 to 0.012581) and 60.9% on longer document checks (MAE 0.022401 to 0.014232), pulling training and rollout scores closer together. Residual mismatch remains above zero, and these experiments only tested R3 scoring consistency—reward, long-run convergence, and throughput were left untested. [Experiment notes](https://github.com/verl-project/verl/pull/8721)

## 4. Isolation order: fix one trajectory, change one layer at a time

To audit your own agentic RL pipeline, I recommend stepping through three checks in order:

1. **Verify splicing first.** Freeze tokens and weights, then log the old route, B's recomputed route, the final replay route, the action mask, and the log-prob at every position. Run all three boundary cases: no merge, token removal at the boundary, and a final token without a route row. Confirm B leaves retained positions untouched and supplies the new ones.
2. **Check caches and weights next.** Hold the verified splice constant and toggle cache retention versus recomputation to trace performance or numerical differences. Test recovery across a weight sync inside one generation request separately—that is a different scenario from two independent tool-turn `generate()` calls, and [#8701](https://github.com/verl-project/verl/pull/8701) does not replace this patch.
3. **Check parallelism last.** Freeze tokens, routes, and weights. Vary CP at fixed TP first, then vary TP alone. On the specific TE/FA4 path covered by [Megatron #9653](https://github.com/NVIDIA/Megatron-LM/pull/9653), cross-CP forward outputs support bitwise comparison while cross-CP gradients use tolerances. Before shipping, measure per-token log-probs and error quantiles under the combined production layout; running two unit tests in isolation misses end-to-end interactions.

In agentic RL, confirm that training reads the exact routes recorded at sampling time before chasing the remaining numerical drift. Flip the order and every hardware swap, parallelism tweak, or cache test risks comparing against history that was already overwritten.
