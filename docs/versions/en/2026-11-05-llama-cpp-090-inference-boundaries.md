---
layout: post
permalink: /en/2026/11/05/llama-cpp-090-inference-boundaries/v1/
title: "llama.cpp 0.9.0: where unified KV, Gemma 4 prefill and multi-node communication improve inference"
date: 2026-11-05T05:52:00+08:00
summary: "llama.cpp 0.9.0 adds multi-sequence KV row indexing, Gemma 4 graph pruning and multi-node NCCL communication. Each removes a different cost. Their model coverage, concurrency requirements and comparison baselines preclude a single universal speedup."
section: explainer
label: "Open-source inference"
tags: [llama.cpp, ggml, inference optimization, KV cache, tensor parallelism]
demo: false
sources:
  - title: "Official llama.cpp v0.9.0 release notes"
    url: "https://github.com/ggml-org/llama.cpp/releases/tag/v0.9.0"
  - title: "v0.9.0 Release API: published_at"
    url: "https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/v0.9.0"
  - title: "Release record for nightly b12110 from the same source"
    url: "https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/b12110"
  - title: "PR #29510: multi-sequence Flash Attention KV row indices"
    url: "https://github.com/ggml-org/llama.cpp/pull/29510"
  - title: "PR #31356: Gemma 4 computation graph optimization"
    url: "https://github.com/ggml-org/llama.cpp/pull/31356"
  - title: "PR #28967: NCCL multi-node tensor parallelism"
    url: "https://github.com/ggml-org/llama.cpp/pull/28967"
  - title: "PR #27512: OCP FP8 E4M3"
    url: "https://github.com/ggml-org/llama.cpp/pull/27512"
  - title: "PR #30881: batched tensor copy API"
    url: "https://github.com/ggml-org/llama.cpp/pull/30881"
  - title: "Pinned source commit for v0.9.0"
    url: "https://github.com/ggml-org/llama.cpp/tree/cd959bae99ff4bed22bef2604f45241c09bbb8c8"
translated_on: "2026-12-03"
source_sha256: 3f4d3cd51cd65fd35e4d4f20398411347fb4fb5b7cbd198f1b5b86b77c08c434
lang: en
version_of: /en/2026/11/05/llama-cpp-090-inference-boundaries/
alternate: /2026/11/05/llama-cpp-090-inference-boundaries/v1/
---

Three changes in llama.cpp 0.9.0 remove different kinds of wasted inference work. A request need not pay the same attention cost for other sequences' KV. Upper layers that no longer produce KV need not process all prompt tokens. Cross-process tensor parallelism can use backend collectives.

All three can speed up inference, but they address different problems. Reading the release requires distinguishing **multi-request throughput, single-request prompt processing, generation speed and scaling from added hardware**.

## Version and publication timing: a new release incorporating earlier work

The official GitHub Release records `published_at` as **2026-11-04 13:08:06 UTC, or November 4 at 21:08:06 Beijing time**. This timestamp comes from the Release API rather than tag creation or commit time. v0.9.0 corresponds to source commit `cd959bae99ff4bed22bef2604f45241c09bbb8c8`. This analysis uses that revision and excludes later nightly changes. The companion ggml version in the release notes is v0.29.0. [Release record](https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/v0.9.0), [release notes](https://github.com/ggml-org/llama.cpp/releases/tag/v0.9.0)

Nightly **b12110, built from the same commit, shipped on November 4 at 12:52:04 UTC (20:52:04 Beijing time)**, 16 minutes 02 seconds before the numbered release. Both are within this coverage window. We use the v0.9.0 numbered release to date the update, without presenting it as the first availability of the source or counting the nightly separately. [b12110 release record](https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/b12110)

The **software release** qualifies for this news window. The PRs analyzed below had already appeared publicly. The KV row index PR was opened September 27, the NCCL PR September 15 and the Gemma 4 PR October 29. The new November 4 event was their inclusion in an official numbered release.

We cross-checked the release notes, public PRs and pinned source. **We did not repeat the tests on the GPUs, mobile hardware or two-node devices concerned.** Performance figures are contributor reports. Ratios we recomputed are identified.

## 1. Unified KV: sharing storage without charging requests for unrelated tokens

A KV cache retains keys and values for historical tokens, avoiding recomputation when generating the next token. Unified KV manages multiple sequences' state in one pool. A given query may still attend only to its own valid history.

One cost of the old path was constructing a dense mask over a larger unified cache to exclude other sequences' tokens. PR #29510 adds `ggml_flash_attn_ext_rows`. K/V still share storage, while each query slice carries compact integer `kv_rows` indices pointing to the K/V rows it needs. The interface defines negative row numbers as padding, whose mask must be negative infinity. [PR description](https://github.com/ggml-org/llama.cpp/pull/29510), [pinned interface definition](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/ggml/include/ggml.h#L2518-L2535)

Think of a common warehouse with a compact pick list for each request. The list avoids work over unrelated cache ranges. It neither summarizes context lossily nor drops relevant history based on importance.

### What the author measured

Both RTX Pro 6000 tests used Q8_0 models with Flash Attention and unified KV enabled. Each used **four parallel sequences, each with 99,936 prompt tokens and 64 generated tokens**. Context capacity was 400,000, with batch and ubatch both 2,048.

| Model | Original master aggregate prompt throughput | PR aggregate prompt throughput | Throughput ratio calculated here | Aggregate generation throughput, old→new |
|---|---:|---:|---:|---:|
| Gemma 4 26B-A4B Q8_0 | 2,982.14 tokens/s | 8,625.75 tokens/s | About 2.89× | 273.42→288.11 tokens/s |
| Qwen3.8-27B Q8_0 | 1,106.13 tokens/s | 2,778.22 tokens/s | About 2.51× | 90.29→102.08 tokens/s |

The denominator matters. For unshared prompts, `S_PP` in `llama-batched-bench` divides **total prompt tokens across all parallel sequences by prompt-phase elapsed time**. The test processed 399,744 prompt tokens and counted 256 generated tokens in total. The 8,625.75 tokens/s figure measures neither single-user generation speed nor time to first token. [Counting formula in benchmark source](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/tools/batched-bench/batched-bench.cpp)

Prompt-phase times were 134.046→46.343 seconds for Gemma and 361.390→143.885 seconds for Qwen. Generation throughput rose about 5.4% and 13.1% respectively, much less than prompt-phase throughput. The PR author described performance approaching that of non-unified KV while keeping unified-cache benefits. The direct table compares the PR with master at the time. It cannot establish a 2.89× lead over all non-unified implementations. [Full experiment record](https://github.com/ggml-org/llama.cpp/pull/29510)

### The code sets the applicability conditions

The pinned version detects backend support, and row indexing requires unified KV and Flash Attention. Source comments describe fallback to the unified dense-mask path when unsupported. `LLAMA_KV_ROWS_DISABLE` disables the optimization for diagnosis or controls. [Path selection](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/src/llama-context.cpp#L396-L407), [detection and fallback](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/src/llama-context.cpp#L717-L723)

Backend support in llama.cpp overall does not establish support for this optimization. For example, the pinned SYCL and Vulkan implementations explicitly reject operations with K/V row lists. Individual optimizations have narrower platform coverage. [SYCL check](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/ggml/src/ggml-sycl/ggml-sycl.cpp#L7655-L7657), [Vulkan check](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/ggml/src/ggml-vulkan/ggml-vulkan.cpp#L15684-L15690)

## 2. Gemma 4 prefill: ending some upper-layer processing early

A separate change applies to Gemma 4 E2B/E4B. Contributors observed that some upper layers reuse earlier KV and write no new state. The old graph nevertheless processed every prompt token through them.

Before the first shared-KV layer, the new graph keeps only rows whose outputs are required. In ordinary prompt processing that requests only the last position's output, these upper layers can skip tokens for intermediate ubatches and process just the required row in the final ubatch. The PR also simplifies scaling and layout in per-layer embedding projections. [PR #31356](https://github.com/ggml-org/llama.cpp/pull/31356)

The improvement requires a specific model structure. The author reports the largest benefit for E2B, followed by E4B. For 26B, all layers participate in KV writes, so this layer pruning does not apply.

| M4 Pro, Metal, 10 threads, official Google QAT Q4_0 | Original master | PR | Ratio calculated here |
|---|---:|---:|---:|
| E2B, pp512 | 1,613.78 tokens/s | 4,603.18 tokens/s | About 2.85× |
| E4B, pp512 | 805.91 tokens/s | 1,318.62 tokens/s | About 1.64× |
| E2B, tg128 | 109.65 ± 1.86 tokens/s | 110.98 ± 0.55 tokens/s | Mean about 1.01× |
| E4B, tg128 | 63.39 ± 0.22 tokens/s | 63.62 ± 0.21 tokens/s | Mean about 1.004× |

`pp512` tests 512-token prompt processing. `tg128` tests 128-token generation. The generation rows retain the original PR's reported variation. Their small mean differences cannot establish a consistent generation speedup. The change mainly removes prompt-processing work, so pp512 ratios do not describe a whole chat. The baseline is the PR author's contemporary master. **We did not run a complete v0.8.0 versus v0.9.0 regression.** [Original hardware, variation and other lengths](https://github.com/ggml-org/llama.cpp/pull/31356)

The pinned version has more specific conditions than “Gemma 4 gets faster.” Pruning requires `n_seq_max == 1`, excludes embedding output mode and checks whether relevant layers must retain intermediate representations. The PR also limits layer pruning to unified KV. [v0.9.0 Gemma 4 source](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/src/models/gemma4.cpp#L200-L231)

Section 1 concerns **multi-sequence cache access**. The core pruning here has a **single-sequence condition**. Their gains cannot be multiplied into a total llama.cpp speedup. The author reported input/output checks for text, images and audio, as well as long-prompt tests. These PR checks do not prove equivalence across every input and configuration.

## 3. Multi-node NCCL tensor parallelism: separating more hardware from better communication

PR #28967 adds a backend collective communication interface for ranks in different processes, implements it with NCCL in CUDA and lets the RPC server select it when supported. Bootstrap exchanges setup information, after which collectives run between backends. [PR #28967](https://github.com/ggml-org/llama.cpp/pull/28967), [CUDA implementation](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/ggml/src/ggml-cuda/ggml-cuda.cu#L1406-L1488)

Cross-node tensor parallelism can now use specialized collectives. The ranks still jointly execute the model and exchange results for each request. They are not independent request replicas.

The author provided single-node, two-node pairwise and two-node NCCL DGX Spark results with `-r 3` repetitions. The following pp512/tg128 figures exclude the added 8,192-token history condition, making the comparisons clearer:

| Configuration | pp512 | tg128 |
|---|---:|---:|
| Single node | 846.54 tokens/s | 13.02 tokens/s |
| Two nodes, pairwise | 961.61 tokens/s | 22.33 tokens/s |
| Two nodes, NCCL | 1,348.29 tokens/s | 23.51 tokens/s |

Two-node NCCL therefore delivers about **1.59× prompt throughput and 1.81× generation throughput** relative to one node. Isolating the change from pairwise to NCCL requires equal hardware counts, yielding about **1.40× prompt throughput and 1.05× generation throughput**. Attributing the former figures entirely to NCCL would include gains from adding a device.

The source has an unresolved labeling discrepancy. The command references `Qwen3.8-27B-GGUF:UD-Q4_K_M`, while the results table labels the model internally as `qwen35 27B Q4_K - Medium`. We cannot explain the difference from the public material. Reproduction needs the exact GGUF file and hash, source commit, NCCL build and interconnect, beyond the model shorthand. The tests also leave scaling to more nodes unproven. [Three original comparisons](https://github.com/ggml-org/llama.cpp/pull/28967)

The source selects this path only when every rank has a backend communicator. Otherwise it uses the old pairwise path, whose fallback covers only two ranks. NCCL functions are gated by build options. Detection, build settings and fallback limits matter when connecting other machines. [RPC negotiation and two-rank fallback](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/ggml/src/ggml-rpc/ggml-rpc.cpp#L2338-L2387)

## 4. Other updates: validating formats, APIs and models separately

v0.9.0 also introduces the OCP FP8 E4M3 data type and corresponding model-file type, using saturation mode. The original PR explicitly leaves KV cache, CUDA/Vulkan support and scale handling to separate work. A new FP8 representation and interface do not establish a complete FP8 inference path on every backend or unchanged model quality. [FP8 PR](https://github.com/ggml-org/llama.cpp/pull/27512)

The new `ggml_backend_tensor_set_n/get_n/copy_n` functions copy batches of tensors. Metal and CUDA implement batch hooks. Other backends can fall back to the old two-dimensional path or per-tensor operations. The API also supports saving and loading contexts. It reduces calls and duplicated data-movement logic, although the PR reports no general end-to-end multiplier. [Batched copy PR](https://github.com/ggml-org/llama.cpp/pull/30881)

Listed model additions include Clover AR mode, Limite, Metis-1.6 and Mistral Large 4. Audio-related additions include Chatterbox TTS and Nemotron 3.5 Transcribe. New architecture or interface support can justify an upgrade test. File compatibility, usable features and resource needs should be checked for the target model. [Full release notes](https://github.com/ggml-org/llama.cpp/releases/tag/v0.9.0)

## Our analysis: match upgrade tests to the bottleneck

These changes let the software express which work is necessary more precisely. Unified-cache capacity management can be separated from attention's access range, layer structure can guide graph pruning and specialized backends can handle cross-node communication.

For a deployment, choose comparisons that match the bottleneck instead of combining the three tables into a single headline:

1. **Long prompts and concurrent requests.** Confirm that KV row indexing is active. Measure total throughput, per-request TTFT and tail latency while holding cache settings and request length distributions fixed.
2. **Single-request Gemma 4 E2B/E4B interaction.** Record prompt processing and generation separately. If the application needs embeddings, intermediate layer representations or multi-sequence execution, check whether pruning still qualifies.
3. **Two-node deployments.** With the same model file, compare one node, two-node old communication and two-node NCCL. Record network and build settings. Weigh gains from extra hardware alongside cost, power and operational complexity.
4. **Applications using the C/C++ API or audio interfaces.** Check compilation, interfaces and functional regressions before assessing performance. New types, APIs and native backend support have distinct acceptance criteria.

These suggestions derive from public code and test designs. **Unknowns include gains in our environment, tail latency across a full production request distribution, scaling beyond two nodes and generalization across models and backends.** Pinned versions, models and reproducible workloads are needed to answer them.
