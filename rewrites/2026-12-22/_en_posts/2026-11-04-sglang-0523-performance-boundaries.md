---
layout: post
permalink: /en/2026/11/04/sglang-0523-performance-boundaries/
title: "Inside SGLang v0.5.23: What Long Context, Fused Decoding, and Expert Paging Actually Save"
date: 2026-11-04T05:47:00+08:00
summary: "Tracing the original PRs and v0.5.23 source shows the real baselines behind long-prompt tail replay, persistent fused decoding, and MoE expert paging—where 1.5×, 44%, and 30× actually come from, plus the boundaries around numerical behavior, streaming tool calls, and PD upgrades."
last_modified_at: "2026-12-22"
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
translated_on: "2026-12-22"
source_sha256: "61533741474c1bd1285f63f7dd36784482fe5d2d735c70b97e106b068e0eb757"
---

SGLang shipped v0.5.23 at 06:14:10 Beijing time on November 3, 2026, tagged at commit `297e54fd105e974cdf401e5b4d20253a22c16f90`. The release rolls up 1,007 PRs from 257 contributors spanning models, speculative decoding, quantization, caching, multi-platform support, and serving APIs. Rather than reading the changelog front to back, deployment teams care about three things: which overhead actually disappears, where the cost moves, and which old assumptions break on upgrade.

Three tracks stand out in this release: decoder SWA bounded replay for long DeepSeek-V4.1 prompts, persistent fused kernels for small-batch decoding, and Paged Experts for MoEs that outgrow GPU memory. They cut row counts, operator/host dispatch gaps, and host-to-GPU weight traffic, respectively. Each targets a distinct budget, so measure them separately and treat them as non-interchangeable.

Every performance figure below comes from contributor reports in the linked PRs, measured on each PR’s own branch, hardware, and commit baseline. Read the numbers alongside their denominators.

## 1. Long context: cut late-layer rows first, then shrink dispatch overhead

### 1. Which rows bounded replay skips

Prefill scans the input tokens and builds model state for generation. On a long prompt, even if the request generates a single token, early and late layers alike still process every row.

DeepSeek-V4.1 decoder SWA bounded replay exploits the KV source layer layout so late layers process only the tail rows of each request’s current extend. In v0.5.23, `deepseek_v4.py` places the cutover at the last KV source layer: it writes compressed KV for the full input first, then switches subsequent layers to the tail. Code guards lock down the architecture—that source layer cannot carry Engram, and later layers cannot perform certain compression themselves—keeping the optimization out of models that break those invariants. [Model implementation](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/srt/models/deepseek_v4.py)

The tail length follows the SWA window, currently 128. For an ordinary request, `late_layer_tail_layout` keeps the latest `min(128, extend_len)` rows and sets an absolute start for the sliding window. Earlier tail rows stop reading window positions before that boundary. Compressed state for the full input stays intact, while local dependencies in the late layers change.

On supported CUDA configurations, v0.5.23 turns decoder bounded replay on by default for both prefill and decode roles in PD. Startup resolution decides whether a given run actually enables it.

That mechanism explains the core warning in the release notes: bounded replay is numerically inequivalent to full prefill. Truncation across multiple layers alters hidden states, so validation needs task quality, probability distributions, and your actual serving workload together. [Tail layout and window boundary code](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/kernels/ops/attention/dsv4/attn_metadata_kernels.py)

### 2. The conditions behind the 28% TTFT drop

The paired experiment in [#44403](https://github.com/sgl-project/sglang/pull/44403) ran on a single 4×GB300 node with DeepSeek-V4.1-Flash, TP4/EP4, FlashMLA, and DSpark block size 5. It used deterministic synthetic token IDs, disabled early EOS, flushed the radix cache, and measured after warm-up.

For one request generating a single token, client-observed TTFT came in at:

| Input length | TTFT, replay off | TTFT, replay on | Latency change |
|---|---:|---:|---:|
| 1,024 tokens | 42.89 ms | 42.92 ms | Essentially unchanged |
| 8,192 tokens | 174.50 ms | 172.54 ms | Down about 1.1% |
| 32,768 tokens | 480.92 ms | 346.89 ms | Down about 27.9% |
| 65,536 tokens | 974.77 ms | 700.62 ms | Down about 28.1% |

That is end-to-end time to first token. The ~28% win only kicks in once prompts hit 32K and beyond; at 1K and 8K the difference barely registers. In a separate run at concurrency 16 with fixed 128-token outputs, 32K-input output throughput climbed from 256.38 to 337.22 tokens/s (1.315×)—a concurrency throughput metric tracked separately from single-stream TTFT.

Three test conditions shape how to read the table: each point ran three times, always off first and on second without counterbalancing, and the run reused a preserved post-fix environment rather than a clean deploy from the final PR head. Short prompts also hit extra overhead: concurrent 1K-input TTFT rose from 163 ms to 184 ms. Your mix of short and long prompts decides whether enabling replay pays off.

Quality checks are likewise modest. With no explicit output cap, AIME 2026 scored 469/480 in both arms. DeepSWE moved from 78/113 to 77/113, and MMMU-Pro from 1152/1730 to 1147/1730. Those are finite, noisy samples. On MMMU, generation lengths diverged enough that total runtime actually climbed from roughly 7,292 s to 8,636 s—so measure real speedups against fixed work.

### 3. Tail graphs tackle a different layer of overhead

Once each request shrinks to at most 128 tail rows, late layers do little compute, making per-kernel host launches stand out. Follow-up PRs [#45059](https://github.com/sgl-project/sglang/pull/45059) and [#45107](https://github.com/sgl-project/sglang/pull/45107) pack those tail layers into CUDA graphs bucketed by row count.

They avoid replaying the entire prefill graph. `DecoderReplayTail` picks the right bucket; a larger prefill graph exits at the cutover into real tail metadata, executes the tail graph, and hands results to subsequent graph segments over bridge buffers. Under DP attention, ranks choose compatible buckets and idle ranks participate too, avoiding split communication paths. [v0.5.23 tail graph implementation](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/srt/models/deepseek_v4_replay_tail.py)

The release’s “up to 1.5× prefill throughput” traces back to #45107: GB300, DeepSeek-V4.1-Flash, DSpark, DP4 attention + TP MoE, eager prefill, 8K input, concurrency 64. Throughput rose from 93.7K to 140.9K tokens/s against main before #45059. Switching to TP4 with a breakable prefill graph moved throughput from 59.9K to 82.1K (about +37%), while DP4 with a prefill graph gained about +12%.

The spread makes sense once you look at scheduling: the more eager dispatch gaps a baseline carries, the more tail graphs recover. That 1.5× and the earlier 1.39× replay figure come from different baselines, configs, and metrics—track them separately rather than multiplying them together.

Graphs also cost VRAM. #45059 reports roughly 2.2 GiB/GPU extra for 16 buckets on GB300 TP4, outside existing KV sizing. Recheck headroom if your cluster runs tight on memory. Set `SGLANG_DSV4_DECODER_TAIL_GRAPH_MAX_ROWS=0` to disable tail graphs independently of bounded replay.

## 2. Fused decoding puts the CPU on the critical path once kernels get fast

### 1. Why small-batch decoding favors persistent fusion

Small-batch token-by-token decoding struggles to saturate modern GPUs. One decoder layer breaks into a string of short tasks—projections, normalization, routing, MoE, TP reduction, next-layer prep. Even when each GEMM is quick, launch and synchronization gaps eat a big chunk of step time.

NVIDIA’s megakernel and AMD’s monokernel take the same angle: fold multiple ops and part of cross-GPU sync into a tighter execution flow. The public NVIDIA plugin design passes control between kernels via mailboxes and programmatic dependent launch; the AMD PR fits most of a decoder layer plus TP all-reduce into one or two launches. Both cover specific shapes and hardware, and uncovered steps drop back to the standard path. [NVIDIA experimental README](https://github.com/sgl-project/sgl-nvidia-mega/blob/547bf4486e9/README.md) · [AMD integration PR](https://github.com/sgl-project/sglang/pull/44353)

SGLang handles plugin checks, post-load builds, and forward dispatch. The v0.5.23 NVIDIA binding also verifies matching build widths across TP ranks and confirms captured decode graphs actually hit the plugin, blocking the silent failure where a flag is on but no graph uses it. [Tagged binding](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/srt/kernel_plugins/nvidia/binding.py)

Fusion targets low-concurrency interaction. Once batch sizes grow, the balance of compute, bandwidth, and occupancy shifts, so re-measure at your production concurrency.

### 2. What NVIDIA’s 44% and AMD’s 75% actually measured

[#45450](https://github.com/sgl-project/sglang/pull/45450) lays out a clean ablation on 4×GB300, DeepSeek-V4.1-Flash, TP4, AgentX, concurrency 1, over a 3,600-second window covering the same 220 requests. Every row builds on main commit `f0b65907227` with #45421 (`7d9bc104932`) reverted to preserve normal acceptance sampling under synthetic acceptance:

| Configuration | Per-user decode speed P50 |
|---|---:|
| Experimental baseline, main `f0b65907227` with #45421 reverted | 694.0 tokens/s |
| Baseline + first 18 host-side optimizations in PR | 709.7 tokens/s |
| Baseline + megakernel plugin with default slots | 762.2 tokens/s |
| Baseline + all 20 optimizations + plugin with 42 slots | 995.7 tokens/s |

The bottom row is 43.5% faster than the baseline—that is the ~44% figure in the release notes. Getting there required enabling multiple host optimizations that stayed off by default in the final PR and raising plugin slots to 42.

Synthetic acceptance was pinned at 3.51 to hold speculative accepted length steady and isolate execution overhead. Real-acceptance quality checks live in a separate part of the PR; read the two groups apart.

One production hazard sits outside the table. The PR notes that with both `NCCL_CUMEM_ENABLE=1` and `NCCL_MNNVL_ENABLE=1`, deferred context-KV commit can pause requests longer than 256K tokens for 45–105 ms right before the last streamed token; one AgentX run hit this on 87 of 209 such requests. Both flags were off for the numbers above, so watch streaming tail latency specifically if you enable them.

The real takeaway is how the bottleneck moved. Host optimizations alone delivered just 2.3%. Once the GPU path sped up, previously small CPU chores—input prep, verify metadata, acceptance bookkeeping, KV commit—became dominant, pushing them into graphs, merged launches, or off the critical path. The faster the GPU gets, the more CPU–GPU handoffs bite.

Over on AMD, [#44353](https://github.com/sgl-project/sglang/pull/44353) reports MI350X, TP4, with real DSpark acceptance: single-stream decode jumped from 444.1 to 776.0 tokens/s (about +75%), tapering to about +22% per user at 4 and 8 requests. A separate AgentX test with forced acceptance length reported roughly +34.9% P50. One run measures single-stream real acceptance and the other measures AgentX with synthetic acceptance; read each against its own baseline.

### 3. RL rollout hits the weight-update wall

The tagged NVIDIA binding explicitly rejects online weight updates: captured kernels bake in state derived from weights, and a normal update leaves that state stale. Paged Experts carries a matching guard so GPU-resident experts never serve old weights.

Static serving builds state once and reuses it for hours. RL rollout workers pull fresh policy weights constantly. Before putting these fast paths into a training loop, I would verify how updates are rejected, how derived state rebuilds, and whether each rollout round generates enough samples to amortize a restart.

## 3. Paged Experts trades routing locality for lower PCIe traffic

### 1. Turning expert weights into a GPU working set

Each MoE layer holds E experts, yet one token only routes to the top-k. When adjacent tokens reuse overlapping experts, pulling every offloaded weight onto the GPU each step wastes bandwidth.

Paged Experts reserves K expert slots per layer on the GPU and keeps the full expert store in host RAM. After routing, it transfers only missing experts for the current step and runs all expert compute on the GPU. In v0.5.23, `LRUPolicy` pins experts needed for the current wave and evicts the least recently used remaining slots; demand past K executes across multiple waves. [Residency and wave planning](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/srt/layers/moe/paged_experts/residency.py)

Two executors split the workload:

- `DeviceExecutor` builds the swap plan and gathers directly on the GPU with zero host sync, fitting single-wave steps where all routed entries fit inside K slots.
- `EagerExecutor` plans multiple waves on the host, swaps and runs each wave in order, and merges top-k outputs according to the runner convention.

Full decode CUDA graph capture is capped at batch size `K // top_k`: even if every request picks disjoint experts, total entries stay within K. Larger batches drop outside the full-graph path. [Executors](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/srt/layers/moe/paged_experts/executor.py) · [Compatibility and capture limits](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/srt/layers/moe/paged_experts/method.py)

K fights KV cache for the same VRAM—larger K cuts swaps, smaller K frees room for longer context. Size it jointly against concurrency, routing locality, PCIe bandwidth, context length, KV footprint, and model size.

### 2. Who “up to 30×” is actually compared against

The 30× figure in [#42557](https://github.com/sgl-project/sglang/pull/42557) comes from an RTX 5070 Ti 16 GB over PCIe 5.0 x16 running single-stream Qwen3-30B-A3B FP8 decode: Paged Experts hit roughly 87.7 tokens/s against 2.9 tokens/s for SGLang `--cpu-offload-gb 18`. Compared with repeatedly dragging large offloaded weights across PCIe, on-demand paging wins by more than an order of magnitude.

Against tuned llama.cpp the gap narrows fast. A comparable-byte Q8_0 config reached about 45.2 tokens/s—roughly 1.94× slower than Paged Experts, across different quantization formats. On INT4 with a 16 GB card, the gap shrank to about 6% (205.7 vs. 194.4 tokens/s). The PR itself corrected an earlier inflated comparison against all-CPU expert execution.

Short-prompt TTFT can even flip. Prefill touches many experts at once, leaving no continuous decode loop to amortize cold swaps. On short FP8 prompts, paging took about 284 ms versus about 226–235 ms for some llama.cpp configs; by 2K prompts, GPU compute swings the lead back to paging.

Small K under concurrency triggers swap thrashing. On an RTX 4070 Laptop 8 GB over PCIe 4.0 x8 with K=26/128 and INT4, single-stream decode ran around 30.6–32.9 tokens/s. At 4 requests, output throughput fell to about 11–12 tokens/s, trailing a tuned llama.cpp setup at roughly 41 tokens/s. Getting a model to fit in host RAM and boot is step one; beating your baseline at target concurrency takes real traffic.

### 3. Quantization support hinges on auxiliary state and summation order

[#45787](https://github.com/sgl-project/sglang/pull/45787) expands Paged Experts to AWQ, compressed-tensors, MXFP4, NVFP4, W8A8, and more. The hard part lies in the metadata riding alongside the weights: scales, zero points, bias, and padding must swap in sync, and repacking must run independently in K-expert chunks.

The PR documents two vivid bugs: skipping zero-point swaps in an AWQ control sent median logprob drift from ~0.003 nats to 1.67 nats, and a gpt-oss Marlin padding init bug once truncated every answer. The merged implementation derives expert tensors straight from layer parameters and asserts chunked-repack independence, turning format support into a testable contract.

Numerical behavior depends on the path. Tested BF16 and some FP8 paths matched bitwise; Marlin tiling and summation vary with batch shape, introducing numerical tolerance. Part of NVFP4 runs through Marlin W4A16 (4-bit weights, 16-bit activations), delivering W4A16 throughput characteristics.

Current support is single-GPU only. Compatibility checks reject several parallel modes, speculative decoding, and online weight updates, and the host store needs ample page-lockable memory. Plan a dedicated test run before pairing Paged Experts with multinode MoEs, the new LoRA engine, or any fused path.

## 4. Three upgrade behavior changes that are easy to miss

### Prompt logprobs are back, though RL alignment still wants full prefill

Early text in #44403 claimed bounded replay lacked prompt logprobs, but v0.5.23 ships [#44850](https://github.com/sgl-project/sglang/pull/44850). Requests reading prompt rows keep the whole extend in late layers and restore the normal sliding window for them; tails exceeding graph capacity fall back to eager. The tagged backend implements that branch directly. [Backend logic](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/srt/layers/attention/deepseek_v4_backend.py)

Returning probabilities solves API support; matching a trainer takes full prefill. The release advises RL rollouts that need trainer-aligned logprobs to pass `--no-enable-decoder-swa-bounded-replay` explicitly, and then continue checking drift from quantization, attention backends, and sampling.

### DeepSeek’s official codec changes client-facing protocol details

DeepSeek-V4/V4.1 chat now encodes with `deepseek-recipe` 0.2.0, and pairing the matching DeepSeek reasoning/tool-call parser routes output parsing through the official implementation too. For current behavior, read the merged [serving adapter](https://github.com/sgl-project/sglang/blob/v0.5.23/python/sglang/srt/entrypoints/openai/serving_deepseek_recipe.py) rather than experimental flags described in intermediate PRs.

Six client regression items matter right away:

- Streaming tool arguments switch from whole strings to incremental deltas, and the first chunk can carry empty `arguments`; clients must concatenate by tool-call index before parsing JSON.
- Tool-call IDs adopt the official format.
- `developer` messages render as system.
- Numeric V4 `reasoning_effort` returns 400.
- Combining `tools` with `continue_final_message` returns 400.
- Native `/parse_function_call` can emit calls absent from the supplied `tools`, tagged `tool_index=-1`.

All six touch agent tool dispatch and history replay. Keep tool allowlists and argument validation in the application layer—the parser only unpacks text. The release also notes that `sgl-router` and `sglang-server` temporarily retain Rust parsers, so test every gateway entry point separately. [Encoding PR](https://github.com/sgl-project/sglang/pull/45315) · [Output parsing PR](https://github.com/sgl-project/sglang/pull/45907) · [Native endpoint PR](https://github.com/sgl-project/sglang/pull/46219)

### PD upgrades must line up KV layout on both ends

On supported SM100/SM103 configurations, DeepSeek-V4.1 switches both PD ends to MegaAttention by default. FlashMLA and MegaAttention store different KV layouts, even at the same dtype.

[#45075](https://github.com/sgl-project/sglang/pull/45075) puts KV layout into the handshake so decode errors out on mismatch. Older decode builds cannot parse the new field, so upgrade prefill and decode together. To stay on FlashMLA, set `--dsv4-attn-backend flashmla` explicitly on both sides as directed in the release notes, and double-check that flag in cross-hardware pairs.

Aggregated serving picks a different default. Because MegaAttention’s 64-head tile can add padding after attention TP sharding, [#46263](https://github.com/sgl-project/sglang/pull/46263) keeps FlashMLA for those aggregated configs. It also flags a cache pitfall: when services with different layouts share HiCache, the described storage key omits layout. Enforce cache isolation before shipping so identical model names never read each other’s entries.

## 5. Turning v0.5.23 into auditable production gains

Two extra changes belong on a deployment checklist. First, FlashInfer CUTLASS MoE aligns its autotune range with prefill sizes. Contributors report 30%–58% lower 8K TTFT for some models on H200, trading off longer cold starts and extra workspace. [#43363](https://github.com/sgl-project/sglang/pull/43363) separates a cold-started baseline from one that has already served traffic, highlighting how stale tactic state shifts the denominator.

Second, the new plan-driven LoRA engine moves FP8 and NVFP4 quantized MoE adapter serving forward. It is an opt-in path, and the merge PR ships without a standalone new benchmark. Before enabling it, I would run the exact combination of target model, provider, adapter routing, and graph capture end to end to map which formats and backends work cleanly. [#45892](https://github.com/sgl-project/sglang/pull/45892)

For an existing production service, I would evaluate in this order:

1. **Lock semantics first.** Pin the checkpoint, tokenizer, full launch flags, and dependencies. Record the resolved backend rather than just `auto` from the startup script. Diff prompt token IDs, tool streams, stop conditions, and usage on the same requests.
2. **Isolate performance knobs.** Toggle replay, tail graphs, plugins, and host optimizations one by one. Hold cold/hot cache state, input/output lengths, concurrency, and real accepted length steady, and capture TTFT, ITL/TPOT, throughput, and peak memory together.
3. **Verify the training contract separately.** For RL rollout, check logprob alignment, policy-weight updates, and derived-state rebuilds directly—answer accuracy stands in for none of those.
4. **Walk deployment boundaries.** Test mixed old/new PD pairs, KV layout on both sides, persistent-cache isolation, cold-start warm-up time, and stability at your target max context and concurrency.

SGLang v0.5.23 delivers concrete engineering progress: bounded late-layer replay cuts long-context work, fused decoding and host tuning squeeze small-batch gaps, and Paged Experts exploits routing locality to cut weight transfers. The gains worth keeping are the ones tied to clear configuration, quality, and lifecycle boundaries—mapping those beats repeating the biggest headline multiplier.
