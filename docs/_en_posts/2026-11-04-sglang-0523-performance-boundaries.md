---
layout: post
permalink: /en/2026/11/04/sglang-0523-performance-boundaries/
title: "Inside SGLang v0.5.23: What Changes for Long Context, Fused Decoding, and Expert Paging?"
date: 2026-11-04T05:47:00+08:00
summary: "SGLang v0.5.23 advances long-prompt tail replay, persistent fused decoding, and MoE expert paging. The original PRs and tagged source reveal the baselines behind 1.5×, 44%, and 30×, and the production implications for numerical consistency, streaming tool calls, and coordinated PD upgrades."
section: explainer
label: "Open-source inference systems"
tags: ["SGLang", "Inference optimization", "MoE", "DeepSeek", "GPU", "Reinforcement learning"]
demo: false
sources:
  - title: "SGLang v0.5.23 Release"
    url: "https://github.com/sgl-project/sglang/releases/tag/v0.5.23"
  - title: "PR #44403: Decoder bounded replay enabled by default and paired experiments"
    url: "https://github.com/sgl-project/sglang/pull/44403"
  - title: "PR #45107: Tail graphs extended to prefill graphs and DP attention"
    url: "https://github.com/sgl-project/sglang/pull/45107"
  - title: "PR #45450: Host-side overhead on the NVIDIA megakernel path"
    url: "https://github.com/sgl-project/sglang/pull/45450"
  - title: "PR #44353: AMD monokernel integration"
    url: "https://github.com/sgl-project/sglang/pull/44353"
  - title: "PR #42557: Paged Experts design and comparisons"
    url: "https://github.com/sgl-project/sglang/pull/42557"
  - title: "PR #45787: More quantization formats for Paged Experts"
    url: "https://github.com/sgl-project/sglang/pull/45787"
  - title: "PR #44850: Prompt logprobs with replay"
    url: "https://github.com/sgl-project/sglang/pull/44850"
  - title: "PR #45075: PD attention defaults and the KV layout handshake"
    url: "https://github.com/sgl-project/sglang/pull/45075"
translated_on: '2026-12-26'
source_sha256: d56c3021b4b49688d8a31b73a6512a60d5eae9458e87c47fb5e9eb9572d0063f
editorial_version: v2
last_modified_at: '2026-12-26'
---


SGLang released v0.5.23 at 06:14:10 Beijing time on November 3, 2026. The release rolls up 1,007 PRs from 257 contributors spanning models, speculative decoding, quantization, caching, multi-platform support, and serving APIs. For deployment, the more useful questions are which overhead each change removes, where its costs land, and which existing assumptions an upgrade invalidates.

Three tracks stand out in this release: decoder SWA bounded replay for long DeepSeek-V4.1 prompts, persistent fused kernels for small-batch decoding, and Paged Experts for MoEs that outgrow GPU memory. They reduce, respectively, the number of rows computed, gaps between operators and host dispatches, and weight transfers from host to GPU. Their gains cannot simply be added or substituted for one another.

**This article uses the v0.5.23 release, the original PRs, and the tagged source. All performance figures are contributor-reported. We did not independently reproduce them on GPUs.** PR experiments often predate the final release. A development-branch comparison cannot establish a comprehensive v0.5.22 versus v0.5.23 speedup. The tag points to commit `297e54fd105e974cdf401e5b4d20253a22c16f90`.

## 1. Long context: cut late-layer rows first, then shrink dispatch overhead

### 1. Which rows bounded replay skips

Prefill scans the input tokens and builds model state for generation. For a long prompt, many layers process many rows. That preparation costs time even if the request subsequently generates just one token.

DeepSeek-V4.1 decoder SWA bounded replay exploits the KV source layer layout so late layers process only the tail rows of each request’s current extend. In v0.5.23, `deepseek_v4.py` sets the transition at the final KV source layer. It first writes compressed KV for the full input rows, then switches subsequent computation to the tail. The code constrains the architecture. For example, this source layer cannot carry Engram, and later layers cannot perform certain compression themselves. The optimization is limited to models that meet the requirements. [Model implementation](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/srt/models/deepseek_v4.py)

The tail length follows the SWA window, currently 128. For an ordinary request, `late_layer_tail_layout` keeps the latest `min(128, extend_len)` rows and sets an absolute start for the sliding window. Earlier tail rows no longer read window positions before that boundary. Compressed state for the full input stays intact, while local dependencies in the late layers change.

The release enables decoder bounded replay by default on supported CUDA configurations, including both prefill and decode roles in PD. Actual compatibility depends on the configuration resolved at startup.

This explains both the reduction in long-prefill cost and the release note that **bounded replay and full prefill are numerically inequivalent.** A sliding window alone does not guarantee equal hidden states after truncation across multiple layers. Correctness assessment must cover task quality, probability distributions, and the intended use. Broad similarity in the final text is insufficient. [Tail layout and window boundary code](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/kernels/ops/attention/dsv4/attn_metadata_kernels.py)

### 2. The conditions behind the 28% TTFT drop

The paired experiment in [#44403](https://github.com/sgl-project/sglang/pull/44403) ran on a single 4×GB300 node with DeepSeek-V4.1-Flash, TP4/EP4, FlashMLA, and DSpark block size 5. It used deterministic synthetic token IDs, disabled early EOS, flushed the radix cache, and measured after warm-up.

For one request generating a single token, client-observed TTFT came in at:

| Input length | TTFT, replay off | TTFT, replay on | Latency change |
|---|---:|---:|---:|
| 1,024 tokens | 42.89 ms | 42.92 ms | Essentially unchanged |
| 8,192 tokens | 174.50 ms | 172.54 ms | Down about 1.1% |
| 32,768 tokens | 480.92 ms | 346.89 ms | Down about 27.9% |
| 65,536 tokens | 974.77 ms | 700.62 ms | Down about 28.1% |

These are client-observed times to first token, rather than individual GPU kernel times. A separate run at concurrency 16 with fixed 128-token outputs increased output throughput at 32K input from 256.38 to 337.22 tokens/s, or 1.315×. That measures a different quantity from single-request TTFT.

Each case ran only three times, off first and on second, without counterbalancing. The experiment reused a post-fix environment rather than deploying the final PR head from scratch. Short single requests gained almost nothing. At 1K input with concurrency, TTFT rose from 163 ms to 184 ms. The distribution of request lengths will directly affect deployment results.

The quality evidence also falls short of demonstrating losslessness. The authors report 469/480 on AIME 2026 in both groups with no explicit output cap. DeepSWE moved from 78/113 to 77/113, and MMMU-Pro from 1152/1730 to 1147/1730. Those are finite, noisy samples. MMMU generation lengths differed substantially, and total time actually rose from about 7292 to 8636 seconds. A change in output tokens/s cannot establish a fixed-workload speedup there.

### 3. Tail graphs address a different bottleneck

Once each request retains at most 128 rows, late layers do less work. Launching kernels one at a time makes host dispatch overhead more visible. Follow-up PRs [#45059](https://github.com/sgl-project/sglang/pull/45059) and [#45107](https://github.com/sgl-project/sglang/pull/45107) pack those tail layers into CUDA graphs bucketed by row count.

The implementation does more than replay the complete prefill graph. `DecoderReplayTail` chooses the appropriate tail bucket. A larger prefill graph exits at the transition to the actual tail metadata, executes the tail graph, and passes the result to subsequent graph segments through bridge buffers. Under DP attention the ranks must select compatible buckets. Idle ranks participate so some ranks do not take a different communication path while others execute a graph. [v0.5.23 tail graph implementation](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/srt/models/deepseek_v4_replay_tail.py)

The release’s “up to 1.5× prefill throughput” traces back to #45107: GB300, DeepSeek-V4.1-Flash, DSpark, DP4 attention + TP MoE, eager prefill, 8K input, concurrency 64. Throughput rose from 93.7K to 140.9K tokens/s against main before #45059. A TP4 configuration with a breakable prefill graph rose from 59.9K to 82.1K, about 37%. DP4 with a prefill graph gained only about 12%.

These figures show how bottlenecks move. The same tail graph removes different gaps under different scheduling schemes. **Multiplying 1.5× by the 1.39× replay result would give a misleading release-wide speedup.** The experiments use different baselines, configurations, and metrics.

Graphs also cost VRAM. #45059 reports roughly 2.2 GiB/GPU extra for 16 buckets on GB300 TP4, outside existing KV sizing. Services already near capacity need to recheck headroom. `SGLANG_DSV4_DECODER_TAIL_GRAPH_MAX_ROWS=0` disables tail graphs. Disabling bounded replay is a separate control.

## 2. Fused decoding puts the CPU on the critical path once kernels get fast

### 1. Why small-batch decoding favors persistent fusion

Small-batch token-by-token decoding often struggles to keep a GPU full. One decoder layer breaks into a string of short tasks—projections, normalization, routing, MoE, TP reduction, next-layer prep. Matrix multiplication may already be fast while launch and synchronization gaps still consume considerable time.

The NVIDIA megakernel and AMD monokernel put multiple operations and some cross-device synchronization into a more continuous execution path. The public NVIDIA plugin design uses mailboxes and programmatic dependent launch for kernel handoffs. The AMD PR describes fitting most of a decoder layer, including TP all-reduce, into one or two launches. Fusion has shape and hardware limits. It does not mean one universal kernel now covers the whole model. [NVIDIA experimental version](https://github.com/sgl-project/sgl-nvidia-mega/blob/547bf4486e9/README.md) · [AMD integration PR](https://github.com/sgl-project/sglang/pull/44353)

SGLang checks plugin configuration, builds after loading, and dispatches forward passes. Covered steps take the plugin path, and other shapes follow the standard model path. The NVIDIA binding in v0.5.23 also checks for consistent build widths across TP ranks and verifies actual plugin coverage in captured decode graphs. This catches cases where the switch is on but no graph uses the plugin. [Tagged binding](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/srt/kernel_plugins/nvidia/binding.py)

These optimizations suit low-concurrency interaction. Single-user results alone cannot predict high-concurrency throughput. Larger batches change the relative costs of matrix computation, bandwidth, and resource occupancy, and with them the benefit of fusion.

### 2. What NVIDIA’s 44% and AMD’s 75% actually measured

[#45450](https://github.com/sgl-project/sglang/pull/45450) gives an instructive breakdown. With 4×GB300, DeepSeek-V4.1-Flash, TP4, AgentX, concurrency 1, and a 3600-second window, it compared the same 220 requests. Every row builds on main commit `f0b65907227` with #45421 (`7d9bc104932`) reverted to preserve normal acceptance sampling under synthetic acceptance: The baseline below is therefore modified main.

| Configuration | Per-user decode speed P50 |
|---|---:|
| Experimental baseline, main `f0b65907227` with #45421 reverted | 694.0 tokens/s |
| Baseline + first 18 host-side optimizations in PR | 709.7 tokens/s |
| Baseline + megakernel plugin with default slots | 762.2 tokens/s |
| Baseline + all 20 optimizations + plugin with 42 slots | 995.7 tokens/s |

The last row gains 43.5% over the first, corresponding to the release’s approximately 44% upper figure. It enables specific host optimizations and additional plugin slots. **Installing v0.5.23 with defaults does not reproduce that configuration.** Several optimizations remained off by default in the final PR.

Synthetic acceptance was fixed at 3.51 to control the accepted length in speculative decoding and isolate execution overhead. This does not establish equivalent improvements in real draft/target acceptance behavior or answer quality. The PR provides separate quality tests with real acceptance. These are different categories of evidence.

Another production limit concerns streaming tail latency. The PR reports that with both `NCCL_CUMEM_ENABLE=1` and `NCCL_MNNVL_ENABLE=1`, deferred context-KV commit can add a 45–105 ms pause before the last streamed token on requests over 256K tokens. One AgentX run saw it on 87/209 such requests. Neither variable was enabled for the table. Those speeds cannot rule out the risk.

The mechanism matters more than the peak figure. Host optimizations alone gain about 2.3%. With a faster GPU path, similar host work becomes conspicuous. Input preparation, verify metadata, acceptance accounting, and KV commit can move into graphs, be combined into fewer launches, or move off the critical path. An inference optimization may simply move the bottleneck from GPU computation to the CPU–GPU handoff.

AMD’s [#44353](https://github.com/sgl-project/sglang/pull/44353) reports MI350X, TP4, and real DSpark acceptance. Single-request throughput rose from 444.1 to 776.0 tokens/s, about 75%. At 4 and 8 requests the per-user gain was around 22%. A separate AgentX test with forced acceptance length reported roughly +34.9% P50. AMD’s real-acceptance single-stream test and NVIDIA’s synthetic-acceptance AgentX run cannot establish a hardware ranking.

### 3. RL rollout hits the weight-update wall

The tagged NVIDIA binding explicitly sets a rejection message for online weight updates. Captured kernels hold weight-derived state that ordinary updates cannot refresh. Paged Experts has a similar safeguard because GPU-resident experts could keep using old weights.

This matters for reinforcement learning. A static inference service can reuse built state for a long time. A rollout worker may receive new policy weights frequently. Passing an answer-quality test in a low-latency configuration does not establish compatibility with online weight synchronization. Verify how the framework rejects updates, how state is rebuilt, and whether each sampling round can amortize restart cost.

## 3. Paged Experts trades routing locality for lower PCIe traffic

### 1. Turning expert weights into a GPU working set

Each MoE layer holds E experts, yet one token only routes to the top-k. When adjacent tokens reuse overlapping experts, pulling every offloaded weight onto the GPU each step wastes bandwidth.

Paged Experts reserves K expert slots per layer on the GPU and keeps the full expert store in host RAM. After routing, it transfers only missing experts for the current step and runs all expert compute on the GPU. In v0.5.23, `LRUPolicy` pins experts needed for the current wave and evicts the least recently used remaining slots; demand past K executes across multiple waves. [Residency and wave planning](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/srt/layers/moe/paged_experts/residency.py)

Two paths handle different situations.

- `DeviceExecutor` builds the swap plan and gathers directly on the GPU with zero host sync, fitting single-wave steps where all routed entries fit inside K slots.
- `EagerExecutor` plans multiple waves on the host, swaps and runs each wave in order, and merges top-k outputs according to the runner convention.

Full decode CUDA graph capture is consequently limited to batches of at most `K // top_k`. This conservative condition ensures that even if every request picks different experts, the total entry count stays within K. Larger batches need a path outside the full graph. [Executors](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/srt/layers/moe/paged_experts/executor.py) · [Compatibility and capture limits](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/srt/layers/moe/paged_experts/method.py)

K competes with KV cache for GPU memory. Increasing K can reduce swaps. Reducing it makes room for longer contexts or other resident data. Size it jointly against concurrency, routing locality, PCIe bandwidth, context length, KV footprint, and model size.

### 2. Who “up to 30×” is actually compared against

In [#42557](https://github.com/sgl-project/sglang/pull/42557), 30× comes from single-stream Qwen3-30B-A3B FP8 decoding on an RTX 5070 Ti 16 GB with PCIe 5.0 x16. Paged Experts reached about 87.7 tokens/s versus 2.9 for SGLang `--cpu-offload-gb 18`. On-demand swapping substantially outperformed repeatedly transferring large amounts of offloaded weights in that setting.

The same PR gives a more modest comparison with tuned llama.cpp. A comparable-byte Q8_0 config reached about 45.2 tokens/s—roughly 1.94× slower than Paged Experts, across different quantization formats. In INT4 on a 16 GB GPU the figures were about 205.7 versus 194.4 tokens/s, a gap of only about 6%. The original PR explicitly corrects an earlier overstatement based on comparison only with all experts computing on CPU.

Short-prompt TTFT can even flip. Prefill touches many experts at once, leaving no continuous decode loop to amortize cold swaps. On short FP8 prompts, paging took about 284 ms versus about 226–235 ms for some llama.cpp configs; by 2K prompts, GPU compute swings the lead back to paging.

Small K and high concurrency can also cause repeated swaps. INT4 tests on an RTX 4070 Laptop 8 GB, PCIe 4.0 x8, K=26/128 reported about 30.6–32.9 tokens/s for one stream. With 4 requests, output throughput dropped to about 11–12 tokens/s versus about 41 in one tuned llama.cpp configuration. **Starting a model that fits in system memory leaves its competitiveness at the target concurrency to be established with real traffic.**

### 3. Quantization support hinges on auxiliary state and summation order

[#45787](https://github.com/sgl-project/sglang/pull/45787) expands Paged Experts to AWQ, compressed-tensors, MXFP4, NVFP4, W8A8, and more. More than the format list matters. Expert scales, zero points, bias, and padding must swap correctly with weights. Repacking must also work independently on groups of K experts.

The PR reports an AWQ control that intentionally skipped swapping zero points. Median logprob deviation rose from roughly 0.003 nats with normal paging to 1.67 nats. Marlin padding initialization for gpt-oss also once caused every answer to be truncated. The final implementation derives expert tensors from layer parameters and checks that chunked repacking is independent, turning nominal format support into a testable execution contract.

GPU computation alone does not guarantee bitwise equality across formats. BF16 and some FP8 paths were bitwise identical under the tested conditions. Marlin tiling and summation depend on batch shape, and some formats require a numerical tolerance. Some NVFP4 support uses Marlin W4A16, with 4-bit weights and 16-bit activation computation. It should not be credited with all throughput characteristics of native W4A4.

The current version also limits this feature to one GPU. Compatibility checks reject several parallel configurations, speculative decoding, and online weight updates. The host expert store requires sufficient page-lockable memory. It cannot be treated as a transparent replacement for a multinode MoE deployment. Compatibility with the new LoRA engine and every fusion path also needs testing.

## 4. Three upgrade behavior changes that are easy to miss

### Prompt logprobs are back, though RL alignment still wants full prefill

Early wording in #44403 said bounded replay did not support prompt logprobs. Final v0.5.23 includes [#44850](https://github.com/sgl-project/sglang/pull/44850). Requests reading prompt rows retain the whole extend in later layers and restore the ordinary sliding window for those rows. Tails exceeding graph capacity switch to eager. The tagged code implements that branch. [Backend logic](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/srt/layers/attention/deepseek_v4_backend.py)

It would therefore be inaccurate to repeat the early claim of no logprob support. Returning probabilities, however, does not establish alignment between rollout and trainer. The release recommends explicitly passing `--no-enable-decoder-swa-bounded-replay` to retain full prefill when RL rollout logprobs must match training. After disabling it, verify remaining differences from quantization, attention backend, sampling, and other paths.

### DeepSeek’s official codec changes client-facing protocol details

DeepSeek-V4/V4.1 chat now uses `deepseek-recipe` 0.2.0 for encoding. With the corresponding DeepSeek reasoning/tool-call parser configured, outputs are also parsed by the official implementation. The final [serving adapter](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/srt/entrypoints/openai/serving_deepseek_recipe.py) is a better reference for current behavior than intermediate PR descriptions of experimental switches.

Regression cases include streaming tool arguments changing from whole strings to incremental fragments. The first may contain empty `arguments`. Clients should concatenate by tool-call index before parsing JSON. Tool-call IDs use the official format. A `developer` message renders as system. Numeric V4 `reasoning_effort` returns 400, as does combining `tools` with `continue_final_message`. Native `/parse_function_call` can also return a call absent from the supplied `tools`, marked `tool_index=-1`.

All six touch agent tool dispatch and history replay. Applications should enforce their own tool allowlists and argument validation. Parser output alone does not authorize execution. The release notes that sgl-router and sglang-server temporarily retain Rust parsers, so testing one entry point cannot establish consistent behavior across the gateway. [Encoding PR](https://github.com/sgl-project/sglang/pull/45315) · [Output parsing PR](https://github.com/sgl-project/sglang/pull/45907) · [Native endpoint PR](https://github.com/sgl-project/sglang/pull/46219)

### PD upgrades must line up KV layout on both ends

On supported SM100/SM103 configurations, DeepSeek-V4.1 switches both PD ends to MegaAttention by default. FlashMLA and MegaAttention use different KV layouts. Checking dtype alone cannot ensure the peer can read the data correctly.

[#45075](https://github.com/sgl-project/sglang/pull/45075) adds the KV layout to the handshake. Decode reports an error on mismatch. Older decode builds cannot parse the new field, so upgrade prefill and decode together. To retain FlashMLA, explicitly set `--dsv4-attn-backend flashmla` on both ends as directed in the release notes. Check this setting when pairing different hardware as well.

The PD default does not apply to every aggregated service. Because MegaAttention’s 64-head tile can add padding after attention TP sharding, [#46263](https://github.com/sgl-project/sglang/pull/46263) keeps FlashMLA for those aggregated configs. The PR also flags sharing HiCache storage between services with different layouts. The described storage key omits layout. Check cache isolation and compatibility before release. A matching model name alone is insufficient grounds for reusing a cache.

## 5. Establishing auditable production gains

Two more updates deserve deployment attention. First, FlashInfer CUTLASS MoE aligns its autotune range with prefill sizes. For some models on H200, contributors report 30%–58% lower 8K TTFT, at the cost of longer cold starts and extra workspace. These results depend on the runner and configuration. [#43363](https://github.com/sgl-project/sglang/pull/43363) distinguishes a freshly started baseline from one that has served traffic, showing that the previous version’s tactic state affects the denominator.

The new plan-driven LoRA engine advances adapter serving for FP8 and NVFP4 quantized MoEs. It is a new, explicitly enabled execution path. The original merge PR did not run a separate new benchmark. Verify the target model, provider, adapter routing, and graph capture together. Supporting quantized MoE LoRA does not promise universal compatibility across formats and backends. [#45892](https://github.com/sgl-project/sglang/pull/45892)

For an existing production service, a reasonable evaluation order is:

1. **Lock semantics first.** Pin the checkpoint, tokenizer, full launch flags, and dependencies. Record the resolved backend rather than just `auto` from the startup script. Diff prompt token IDs, tool streams, stop conditions, and usage on the same requests.
2. **Isolate performance knobs.** Toggle replay, tail graphs, plugins, and host optimizations one by one. Record cold/hot cache, input/output lengths, concurrency, and real accepted lengths. Measure at least TTFT, ITL/TPOT, throughput, and peak memory together.
3. **Test the training contract separately.** For rollout, verify logprob alignment, policy-weight updates, and reconstruction of derived state. Answer accuracy cannot substitute for these tests.
4. **Walk deployment boundaries.** Test mixed old/new PD pairs, KV layout on both sides, persistent-cache isolation, cold-start warm-up time, and stability at your target max context and concurrency.

SGLang v0.5.23 makes concrete advances. Bounded late-layer replay can reduce work for long contexts, small-batch decoding can narrow operator and host gaps, and MoE can exploit routing locality to transfer fewer weights. It also clarifies how inference systems should be evaluated. **A reusable performance improvement comes with its configuration, quality, and lifecycle boundaries.** Measuring those boundaries is more valuable to a deployment team than repeating the largest speedup.

## Source scope and outstanding verification

We consulted these public primary materials on November 4, 2026, Beijing time. Code links point to v0.5.23 and experimental results retain the environments and baselines of their respective PRs. We did not independently verify the final release image across hardware, long-running production agents, RL convergence, all feature combinations, or cumulative gains across optimizations. The figures are starting points for reproduction, not capacity commitments.
