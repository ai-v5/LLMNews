---
layout: post
permalink: /en/2026/11/05/llama-cpp-090-inference-boundaries/
title: "llama.cpp 0.9.0 breakdown: where unified KV, Gemma 4 prefill, and multi-node NCCL actually gain speed"
date: 2026-11-05T05:52:00+08:00
summary: "llama.cpp 0.9.0 ships multi-sequence KV row indexing, Gemma 4 graph pruning, and multi-node NCCL collectives—cutting wasted attention, redundant token compute, and cross-node communication overhead respectively. Each targets a different concurrency regime, model architecture, and baseline, so evaluate them separately."
last_modified_at: "2026-12-22"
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
translated_on: "2026-12-22"
source_sha256: "beef72713d44710b3928bf1e64ac3e3567312c31af9c9f2bedb85fbd9d232090"
---

llama.cpp 0.9.0 is worth testing because it splits apart and trims three separate sources of inference waste: multi-sequence requests stop paying full attention cost over other sequences' KV, upper layers that no longer write KV skip irrelevant prompt tokens, and cross-process tensor parallelism can switch to backend collectives.

The three changes hit non-overlapping bottlenecks. Reading the numbers from this release means separating multi-request throughput, single-request prefill speed, decode speed, and scaling from added hardware.

## Release timeline: shipped November 4, PRs opened earlier

According to the GitHub Release API, v0.9.0 carries a `published_at` timestamp of 2026-11-04 13:08:06 UTC (November 4 at 21:08:06 Beijing time). It maps to source commit `cd959bae99ff4bed22bef2604f45241c09bbb8c8` and pairs with ggml v0.29.0. Every source check below pins to that commit. [Release record](https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/v0.9.0), [release notes](https://github.com/ggml-org/llama.cpp/releases/tag/v0.9.0)

Nightly build b12110 from the exact same commit went out 16 minutes 02 seconds earlier, on November 4 at 12:52:04 UTC (20:52:04 Beijing time). We date this update by the numbered release and count both as a single event. [b12110 release record](https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/b12110)

The underlying code had already been public in PRs: the KV row-index PR opened September 27, the NCCL PR September 15, and the Gemma 4 PR October 29. What changed on November 4 is that they landed in the numbered release. All performance figures below come from contributor runs inside those PRs; ratios recomputed from the raw tables are called out explicitly.

## 1. Unified KV: shared pool, compact row indices

A KV cache stores historical keys and values so decoding skips recomputation. Unified KV packs multiple sequences into one pool, while each query still attends strictly to its own valid history.

The old path built a dense mask across the larger unified cache to blank out other sequences' tokens. PR #29510 introduces `ggml_flash_attn_ext_rows`: K/V stay in shared storage, while each query slice carries a compact integer `kv_rows` index pointing directly to the K/V rows it needs. Negative row numbers mark padding and receive a negative-infinity mask. [PR description](https://github.com/ggml-org/llama.cpp/pull/29510), [pinned interface definition](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/ggml/include/ggml.h#L2518-L2535)

Think of one shared warehouse where every request gets its own pick list. Every historical token stays intact; the savings come strictly from skipping unrelated cache ranges.

### Contributor benchmark numbers

The contributor ran two Q8_0 models on an RTX Pro 6000 with Flash Attention and unified KV enabled. The workload used 4 parallel sequences, each with 99,936 prompt tokens and 64 generated tokens, a 400,000-token context capacity, and batch and ubatch both set to 2,048.

| Model | Original master aggregate prompt throughput | PR aggregate prompt throughput | Recomputed throughput ratio | Aggregate generation throughput, old→new |
|---|---:|---:|---:|---:|
| Gemma 4 26B-A4B Q8_0 | 2,982.14 tokens/s | 8,625.75 tokens/s | About 2.89× | 273.42→288.11 tokens/s |
| Qwen3.8-27B Q8_0 | 1,106.13 tokens/s | 2,778.22 tokens/s | About 2.51× | 90.29→102.08 tokens/s |

Check the denominator first. For unshared prompts, `S_PP` in `llama-batched-bench` divides total prompt tokens across all parallel sequences by prompt-phase wall time. This run processed 399,744 prompt tokens and generated 256 tokens total, so 8,625.75 tokens/s measures aggregate prefill throughput across 4 concurrent requests—a separate metric from single-user decode speed or time to first token (TTFT). [Counting formula in benchmark source](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/tools/batched-bench/batched-bench.cpp)

In wall-clock terms the drop is sharp: Gemma prefill fell from 134.046 s to 46.343 s, and Qwen fell from 361.390 s to 143.885 s, cutting batch-prefill queuing down substantially. Aggregate generation throughput rose about 5.4% and 13.1% respectively, far less than prefill. The PR author describes performance as approaching non-unified KV while keeping the unified pool; the baseline in the table is contemporary master. [Full experiment record](https://github.com/ggml-org/llama.cpp/pull/29510)

### Code-level activation guards

v0.9.0 probes backend support for row indexing at runtime and requires both unified KV and Flash Attention. Source comments note automatic fallback to the unified dense-mask path when unsupported. Set `LLAMA_KV_ROWS_DISABLE` to turn it off for debugging or A/B controls. [Path selection](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/src/llama-context.cpp#L396-L407), [detection and fallback](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/src/llama-context.cpp#L717-L723)

Backend coverage for an individual optimization is narrower than llama.cpp as a whole. At this pinned commit, both SYCL and Vulkan explicitly reject ops carrying K/V row lists, so deployments on those backends stay on the old path. [SYCL check](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/ggml/src/ggml-sycl/ggml-sycl.cpp#L7655-L7657), [Vulkan check](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/ggml/src/ggml-vulkan/ggml-vulkan.cpp#L15684-L15690)

## 2. Gemma 4 prefill: pruning upper layers that stop writing KV

PR #31356 targets Gemma 4 E2B and E4B. Some upper layers in those models reuse KV from earlier layers instead of writing new state, yet the old compute graph still pushed every prompt token through them.

The new graph prunes before the first shared-KV layer, keeping only the rows whose outputs are required. For standard prefill that only reads logits at the final position, intermediate ubatches skip those upper layers outright and the final ubatch runs just the output row. The PR also simplifies scaling and data layout in per-layer embedding projections. [PR #31356](https://github.com/ggml-org/llama.cpp/pull/31356)

Gains follow layer topology strictly: E2B gains the most, E4B comes second, and 26B writes KV in every layer so it gets zero layer-pruning benefit.

| M4 Pro, Metal, 10 threads, official Google QAT Q4_0 | Original master | PR | Recomputed ratio |
|---|---:|---:|---:|
| E2B, pp512 | 1,613.78 tokens/s | 4,603.18 tokens/s | About 2.85× |
| E4B, pp512 | 805.91 tokens/s | 1,318.62 tokens/s | About 1.64× |
| E2B, tg128 | 109.65 ± 1.86 tokens/s | 110.98 ± 0.55 tokens/s | Mean about 1.01× |
| E4B, tg128 | 63.39 ± 0.22 tokens/s | 63.62 ± 0.21 tokens/s | Mean about 1.004× |

`pp512` measures 512-token prefill; `tg128` measures 128-token decode. E2B prefill jumps to 2.85× and E4B to 1.64×, noticeably trimming wait time to the first token. Decode barely moves inside the reported error bands, so the end-to-end speedup across a chat scales with the prompt-to-output ratio. The baseline here is the PR's contemporary master branch. [Original hardware, variation and other lengths](https://github.com/ggml-org/llama.cpp/pull/31356)

The code guards are specific: pruning requires `n_seq_max == 1`, excludes embeddings output mode, and checks that the relevant layers need no retained intermediate representations. The PR notes also scope layer pruning to unified KV. [v0.9.0 Gemma 4 source](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/src/models/gemma4.cpp#L200-L231)

In short, Section 1 pays off in multi-sequence cache access while the core pruning here pays off in single-sequence prefill. Their workloads are disjoint, so count the gains separately. The PR author also logged text, image, and audio I/O checks alongside long-prompt tests.

## 3. Multi-node NCCL tensor parallelism: separating extra hardware from better collectives

PR #28967 adds a backend collective communication interface across processes, implements it with NCCL on CUDA, and lets the RPC server use it when available. Bootstrap exchanges setup metadata; after that, collectives run directly between backends. [PR #28967](https://github.com/ggml-org/llama.cpp/pull/28967), [CUDA implementation](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/ggml/src/ggml-cuda/ggml-cuda.cu#L1406-L1488)

This is cross-node tensor parallelism: all ranks collaborate on the same request and exchange activations using dedicated collective primitives.

The author posted three DGX Spark runs with `-r 3`. Below are the pp512/tg128 rows without the added 8,192-token history condition:

| Configuration | pp512 | tg128 |
|---|---:|---:|
| Single node | 846.54 tokens/s | 13.02 tokens/s |
| Two nodes, pairwise | 961.61 tokens/s | 22.33 tokens/s |
| Two nodes, NCCL | 1,348.29 tokens/s | 23.51 tokens/s |

Splitting the two effects makes the tradeoff clear: two-node NCCL reaches about 1.59× prefill and 1.81× decode over a single node. Holding hardware constant at two nodes, swapping pairwise for NCCL yields about 1.40× prefill and 1.05× decode. Most of the decode jump comes from adding the second machine; NCCL's own payoff is primarily that 40% prefill lift.

One discrepancy to watch when reproducing: the command specifies `Qwen3.8-27B-GGUF:UD-Q4_K_M`, while the results table's internal model label reads `qwen35 27B Q4_K - Medium`. Pin the actual GGUF file and hash, source commit, NCCL build flags, and interconnect topology instead of copying the shorthand name. The published runs cover two nodes. [Three original comparisons](https://github.com/ggml-org/llama.cpp/pull/28967)

Code-level gates apply here too: every rank must expose a backend communicator to enter the NCCL path. Otherwise execution falls back to the legacy pairwise path, which covers only two ranks, and NCCL symbols remain gated by build flags. Check both build options and per-node probing before bringing a pair of machines online. [RPC negotiation and two-rank fallback](https://github.com/ggml-org/llama.cpp/blob/cd959bae99ff4bed22bef2604f45241c09bbb8c8/ggml/src/ggml-rpc/ggml-rpc.cpp#L2338-L2387)

## 4. Other updates: FP8 format, batched copies, and new models

v0.9.0 adds the OCP FP8 E4M3 data type and matching model-file type using saturation mode. The PR splits KV cache, CUDA/Vulkan support, and scale handling into separate work, so this release lands the representation and interface layer first. [FP8 PR](https://github.com/ggml-org/llama.cpp/pull/27512)

`ggml_backend_tensor_set_n/get_n/copy_n` adds a batched tensor copy API, also wired into context save and load. Metal and CUDA implement the batch hooks; other backends use the legacy 2D path or per-tensor operations. It trims call overhead and duplicated copy logic; the PR ships no end-to-end speedup numbers. [Batched copy PR](https://github.com/ggml-org/llama.cpp/pull/30881)

On the model side, the release adds Clover AR mode, Limite, Metis-1.6, and Mistral Large 4, plus audio support including Chatterbox TTS and Nemotron 3.5 Transcribe. Verify file compatibility, supported features, and memory footprint for each target model before upgrading. [Full release notes](https://github.com/ggml-org/llama.cpp/releases/tag/v0.9.0)

## Upgrade advice: benchmark your actual bottleneck

The unifying thread in 0.9.0 is letting the runtime express which work is actually required: separating unified-cache pool management from attention range, using layer topology to prune graphs, and handing cross-node collectives to the backend.

I would pick validation tests directly by bottleneck:

1. Long prompts with concurrent requests: confirm KV row indexing actually activates, then hold cache settings and length distributions fixed while tracking aggregate throughput, per-request TTFT, and tail latency.
2. Single-request Gemma 4 E2B/E4B interaction: record prefill and decode separately; if you need embeddings, intermediate layer states, or multi-sequence serving, check the pruning guards first.
3. Two-node deployments: run single-node, two-node pairwise, and two-node NCCL on the exact same model weights, log network and build flags, and weigh the compute gain against hardware cost, power, and ops overhead.
4. C/C++ API or audio callers: clear compilation, interface, and functional regressions before measuring speed, treating new types, new APIs, and native backend support as three separate gates.

For tail latency on production traffic, scaling beyond two nodes, and gains on your specific models and backends, run a reproducible benchmark against the pinned release and weights.
