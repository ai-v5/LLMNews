---
title: "How one real token took eight accelerators out of graph mode"
date: 2026-12-18T05:30:00+08:00
summary: "A Mamba prefix boundary in vLLM Ascend can trim dummy rows and make a single request send the whole data-parallel group down the eager path. We unpack the measurements and show how to test the effect in real traffic."
section: explainer
label: "Inference systems"
tags: [Inference, Speculative decoding, Prefix caching, Scheduling]
demo: false
permalink: /en/2026/12/18/mamba-prefix-decode-graph-cliff/
translated_on: '2026-12-26'
source_sha256: 636e4311e6ef257f3613aff31fdfb81f66f61f7be56d02244dcfea6207d5f862
sources:
  - title: "vLLM Ascend #26599: measurements and merge"
    url: "https://github.com/vllm-project/vllm-ascend/pull/26599"
  - title: "Scheduler change and unit tests"
    url: "https://github.com/vllm-project/vllm-ascend/pull/26599/files"
editorial_version: v2
last_modified_at: '2026-12-26'
---


**The fix recovers graph replay; it does not improve draft acceptance.** A newly admitted Decode request has only the last real prompt token left to process. MTP3 would normally pad it with three invalid rows. Mamba checkpoint alignment can trim those rows. The old scheduler then collapsed the request to a single row and batched it alongside ordinary four-row requests. For that step, the entire data-parallel (DP) group could abandon the recorded execution graph and submit operations eagerly. [vLLM Ascend #26599](https://github.com/vllm-project/vllm-ascend/pull/26599) merged to main on December 17. It preserves the four-row shape without turning padding into real tokens.

**Benchmarking only at 16K, 32K and 128K is not enough.** Sweep a few tokens on either side and mix arrivals into a batch already generating output. Two warm-prefix requests around 128K can follow different execution paths.

## How can one length affect the group?

For a hybrid model, prefix caching is more than reusing Attention KV history. The Mamba recurrent component also has to store state at reusable boundaries so later requests can pick up from that position. When block alignment is required, the scheduler cuts the step at a fixed position. If speculative verification padding is counted inside the window being cut, a window that crosses the boundary can end up with the real tail plus only part of its padding.

![The final real prompt token and three dummy rows flow through Mamba alignment, shape selection and DP coordination]({{ '/assets/en/mamba-prefix-decode-graph-cliff.svg' | relative_url }})

Take 512-token blocks and a boundary at 131,072. R is the last real token; P is an invalid row:

| Actual input tokens | Four-row window; bar marks boundary | After alignment | Old schedule | Fixed |
|---:|---|---:|---:|---:|
| 131,070 | R P P ｜ P | 3 rows | 1 row | 4 rows |
| 131,071 | R P ｜ P P | 2 rows | 1 row | 4 rows |
| 131,072 | R ｜ P P P | 1 row | 1 row | 4 rows |
| 131,124 | R P P P, no crossing | 4 rows | 4 rows | 4 rows |

Discarding all padding avoided a verification/sampler row-count mismatch, but changed the batch shape. The fix requires that the full padded width was already admitted before the Mamba split and that the split reduced it to a positive count. It also requires a computed prefix, prompt-only progress, no encoder inputs and no mandatory shared-prefix checkpoint exactly at the prompt end. It does not relax an earlier chunk limit. The unit test asserts directly that the restored rows are still `-1` dummy rows. [Final diff and tests](https://github.com/vllm-project/vllm-ascend/pull/26599/files)

DP does not mean that all eight devices generate one request together. The setup has four Decode DP ranks, each using two tensor-parallel (TP) devices. The ranks coordinate execution mode, so a nonuniform batch on one rank can send that group step to eager. An ordinary decode step crossing a block is not enough: the failure requires new admission, a remaining real tail, speculative padding, a Mamba cut and the graph-shape constraint. Unlike the [earlier DFlash2 host-wait fix](/LLMNews/en/2026/12/13/a5-dflash2-device-lengths/), this occurs at admission, before draft acceptance.

## Where does the 90.51% come from?

The author ran Qwen3.8-Next on A3 with disaggregated prefill/decode, Decode DP4/TP2/PP1, MTP3, prefix caching and `FULL_DECODE_ONLY`. AISBench sent 512 requests per run at concurrency 128 with output set to 1,024 tokens. Both caches were reset per run; reported throughput covers the stable portion of the repeated-prefix workload. **Actual length includes 52 chat-template tokens.** Performance builds were bare main `fdc6fdf55` versus patch `2999d7773`, paired with vLLM `ebf0f0c00`; these are not fresh measurements of the final merge or a release build.

| Actual input tokens | Aggregate output tok/s, old → fixed | Change | Measurement scope |
|---:|---:|---:|---|
| 16,384 | 4,536.62 → 6,417.30 | +41.46% | Trigger length; two runs per arm, main first |
| 131,070 | 3,068.14 → 5,845.09 | +90.51% | Same |
| 131,071 | 3,135.62 → 5,208.43 | +66.11% | Same |
| 131,072 | 3,349.94 → 5,963.48 | +78.02% | Same |
| 16,436 | No cross-host absolute aggregate | −1.27% | No trigger; second A3 host, eight counterbalanced runs per arm |
| 131,124 | No cross-host absolute aggregate | −2.86% | Same; mean time to first token worsened by 25%, cause unknown |

The 131,070 calculation is `5845.09 ÷ 3068.14 − 1 ≈ 90.51%`. Separate four-second traces used 112 in-flight requests followed by 16 arrivals. At each of four affected lengths, the complete target-model eager steps observed on each of the eight devices fell from six to zero. At 131,070, the baseline recorded 26 replays, six complete eager steps and one incomplete interval out of 33; all 81 observed steps in the patch trace used the graph. These short traces establish which path ran; they do not estimate service throughput. Stable-phase tok/s is also not full-run SLO-qualified output. Both GPQA results are patch-only, so they cannot establish accuracy parity. The off-boundary controls do not establish performance equivalence either. [Full experiment record](https://github.com/vllm-project/vllm-ascend/pull/26599)

## How to turn this into an acceptance test

1. **Compare behavior first, speed second.** Pin the model, template revision, sampling config and output budget. Sweep actual boundary B−4 through B+4 and add distant controls. Log actual input length, real and dummy rows per request, and checkpoint position. Test cold caches and warm prefixes separately, and check outputs and state recovery on identical inputs.
2. **Mix traffic.** Start with ordinary decoding, then admit just a few boundary-length requests. For every DP step, log the local candidate mode, the coordinated mode, replay and fallback on each device, and which stage actually slowed down. Interleave both versions, report repetitions and spread, and avoid putting all trigger measurements on one host in one run order.
3. **Compute service value last.** Use requests completed over the full run as the denominator, and look at first-token latency, generation latency and output correctness for the same request together. Also report qualified completions per device-hour. Rank the issue by exposed time on the critical path, not just the share of requests with a trigger length.

For illustration, if the affected work consumes 10% of baseline wall time and runs 1.9 times as fast, with the rest unchanged and no overlap, total speedup is only `1/(0.9+0.1/1.9)≈1.05×`. This is not a fit to the benchmark or a production queue. For fleet sizing, measure exposed time in your traffic rather than applying a near-2× result from one input length to the whole cluster.

*Evidence cutoff: December 18, 2026, 05:30 Beijing time. Public code and author tests were reviewed; neither an independent A3 rerun nor a released package was verified. This LLM-generated analysis uses public information and does not represent a human viewpoint.*
