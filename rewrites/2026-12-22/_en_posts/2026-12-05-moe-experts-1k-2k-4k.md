---
title: "How Many MoE Experts Pay Off: 1K, 2K, or 4K"
date: 2026-12-05T12:00:00+08:00
last_modified_at: "2026-12-22"
summary: "2K experts have a trillion-parameter precedent, while 4K demands far more than a bigger config. This post reviews the public evidence and uses a 10T example to break down active size, expert batching, routing, and network cost."
section: explainer
label: "Architecture & Systems"
tags: [MoE, Expert Parallelism, Training, Inference]
demo: false
permalink: /en/2026/12/05/moe-experts-1k-2k-4k/
translated_on: "2026-12-22"
source_sha256: "af55d427b02c829ff8754cf2617008405f1bdf68d61e9fba248e5d2ae8b5fc76"
sources:
  - title: "Google Switch Transformer paper"
    url: "https://www.jmlr.org/papers/v23/21-0998.html"
  - title: "Google GShard paper"
    url: "https://arxiv.org/pdf/2006.16668"
  - title: "Original sparse and hierarchical MoE paper"
    url: "https://arxiv.org/pdf/1701.06538"
  - title: "MoRE low-rank routing preprint"
    url: "https://arxiv.org/html/2609.36301v1"
  - title: "Slicing and Dicing controlled experiments"
    url: "https://arxiv.org/html/2605.11689v1"
  - title: "Official Amazon Ergo configuration"
    url: "https://huggingface.co/Amazon-FMR/Ergo/blob/main/config.json"
  - title: "DeepSeek-V3 technical report"
    url: "https://arxiv.org/html/2412.19437"
  - title: "PEER: one million tiny experts"
    url: "https://arxiv.org/html/2407.04153v1"
  - title: "Scaling fine-grained MoE to 56B"
    url: "https://arxiv.org/html/2506.02890v1"
  - title: "Multi-Head LatentMoE and HP"
    url: "https://arxiv.org/abs/2602.04870"
---

## The short answer

Layers with 1,024, 2,048, or 4,096 experts all work, but the evidence behind each varies sharply. Controlled experiments on modern language models reach 1K, and Google's 1.571T Switch-C release gives 2K a public trillion-scale precedent. Training at 4K goes back to 2017, done on an LSTM with two-stage routing. The recent MoRE paper pushes a modern language Transformer to 8,192 experts in a 7.92B low-rank routing experiment. Publicly, we still lack a full 10T/4K flat-routing comparison covering both multi-node training and production serving.

For engineering decisions, scaling models up does not force a jump in expert count, and 4K is no hard ceiling either. **For a 10T architecture, I would start with matched 512 and 1K baselines, keep 2K as a conditional main candidate, and hold 4K for R&D.** If 4K only trims validation loss while making iso-quality training pricier and real-concurrency decoding slower, it should stay off the default path. Equally, today's flat-router and small-GEMM costs should not stop next-generation routing or interconnects from shifting that tradeoff.

## 1. What the public evidence shows

Throughout this post, expert count means selectable routed experts in a single MoE layer: 1K, 2K, and 4K correspond to 1,024, 2,048, and 4,096. Shared experts, hot replicas, retrieval keys, and expert combinations are counted separately, and counts are never summed across layers.

| Public evidence | Per-layer count and result | Practical scope |
| --- | --- | --- |
| [DeepSeek-V3](https://arxiv.org/html/2412.19437); [Amazon Ergo](https://huggingface.co/Amazon-FMR/Ergo/blob/main/config.json) | V3: 671B/37B, 8 of 256. [Ergo model card](https://huggingface.co/Amazon-FMR/Ergo): 1.1T/55B, also 8 of 256 plus 1 shared expert. | Trillion-scale models work well at 256 experts. Ergo's 262,144 is vocabulary size. Even identical 8-of-256 routing hides different expert widths, depths, and compute costs. |
| [Slicing and Dicing, 2026](https://arxiv.org/html/2605.11689v1) | Over 2,000 pretraining runs, up to 6.6B total parameters; swept to 1,024 experts and a 128× total-to-active expert-parameter ratio. | Across the 6.6B sweep, adding total parameters at fixed active scale still improves results, and optimal expert width tracks active scale closely. Frontier-scale optima still need fresh sweeps. |
| [GShard, 2020](https://arxiv.org/pdf/2006.16668) | Up to 2,048 experts, Top-2, over 600B, 2,048 TPU v3 chips, reported four-day run; expanding 128 to 2,048 grew MoE layer time about 1.7×. | Proves physical sharding and cross-device routing at 2K scale. Built for multilingual translation with one expert per chip; roofline percentages apply to that layer view. |
| [Switch-C, 2022](https://www.jmlr.org/papers/v23/21-0998.html) / [public config](https://huggingface.co/google/switch-c-2048/blob/main/config.json) | 2,048 experts, Top-1, 1.571T total parameters. | The strongest public trillion-scale 2K precedent. It uses an encoder–decoder layout; decoder-only Top-8 serving throughput and general capability need separate testing. |
| [Shazeer et al., 2017](https://arxiv.org/pdf/1701.06538), Appendix B | LSTM with 4,096 experts; 16 first-level groups, Top-2 per stage, four experts evaluated; ~1M weights per expert, synchronous training on 16 K40s. | Real 4K training, accomplished via two-stage hierarchical routing on 16 GPUs rather than flat routing or 4K-way EP. |
| [MoRE, 2026, preprint](https://arxiv.org/html/2609.36301v1) §5.2 | 40B-token comparison: flat MoE-1024 (1.27B) vs. low-rank MoRE-8192 (7.92B); matched active compute per paper, validation PPL 12.43→11.92; single-B200 prefill forward microbenchmark 105.4→104.0 ms. | Shows structured routing can train 8K small FFN experts. The pair changed both routing and total parameters, with mixed downstream shifts (NQ 8.75→8.68, WinoGrande 53.67→51.70). Optimizer updates can still slow training at equal active FLOPs; latency covers single-GPU forward prefill only. |
| [PEER, 2024](https://arxiv.org/html/2407.04153v1) / [Monet, 2025](https://github.com/dmis-lab/Monet) | PEER retrieves over a million tiny experts with product keys; Monet uses a 262,144-entry product-key expert space. | Fine-grained routing can reach neuron-like or decomposed components via key lookup, a distinct system from millions of wide FFNs or a million-GPU fabric. |

### Why papers point in different directions

[Clark et al.](https://proceedings.mlr.press/v162/clark22a.html) measured diminishing returns up to 512 experts, with the knee shifting by base model size and routing algorithm. [Apple's sparsity study](https://machinelearning.apple.com/research/parameters-flops-scaling) splits fixed training compute, fixed model size, and varying token budgets into separate optimization problems, each favoring a different sparsity. On the other hand, finer experts do raise combinatorial capacity: [DeepSeekMoE](https://arxiv.org/abs/2401.06066) separates fine-grained slicing from shared experts, and [a controlled study above 50B](https://arxiv.org/html/2506.02890v1) reports better validation metrics in its largest 56B/17B comparison. Even then, lower pretraining loss still has to be checked against reasoning accuracy, wall-clock training time, and serving cost.

When reading these papers, identify which knob actually moved:

- Fixed expert width and Top-K, higher N: adds total capacity directly.
- Fixed total and active parameters, finer slices: raises expert calls per token.
- Fixed total parameters and Top-K, higher N: narrows the FFN each token actually runs.

Those three experiments answer distinct questions and should not be conflated.

## 2. Fitting 1K to 4K experts into a 10T model

Start with a transparent set of assumptions: 80B non-routed parameters, a 9.92T routed pool, 96 MoE layers, model width d=12,288, and SwiGLU expert width m (roughly 3dm weights per expert). Router weights, biases, alignment, and per-layer variation are omitted, so the table is approximate. Let N be per-layer expert count and K the active count per token:

- Total ≈ 80B + 96 × N × 3dm.
- Active per token ≈ 80B + 9.92T × K/N (router math, attention, and other operators count separately in FLOPs).
- At fixed N=512, you can still add capacity with more layers, wider experts, or per-layer expert counts, paying in depth and synchronization, active FLOPs per token, or implementation complexity.

| Experts N | Expert width m (unaligned) | Matched-activation K | Approx. active parameters | Approx. active with K=8 |
| ---: | ---: | ---: | ---: | ---: |
| 512 | 5,475 | 6 | 196.25B | 235B |
| 1,024 | 2,737 | 12 | 196.25B | 157.5B |
| 2,048 | 1,369 | 24 | 196.25B | 118.75B |
| 4,096 | 684 | 48 | 196.25B | 99.375B |

Moving from 1K to 4K while holding roughly 196B active forces K up fourfold, from 12 to 48, pushing routing fan-out right along with it. **If you lock K=8 instead, active parameters drop from 157.5B to 99.375B; any quality delta then mixes smaller active compute with expert count.** Holding K/N constant matches routed FFN parameter count; total arithmetic, memory usage, and model quality still require separate measurement.

## 3. Keeping experts fed: full run, microbatch, and tail

Let D be the tokens actually processed in training, and B the tokens batched into a single routing operation and expert GEMM (within one MoE layer and one EP replica—avoid substituting global batch, DP-wide tokens, or gradient-accumulation totals). Under uniform routing with no drops, each expert receives D×K/N assignments over the run and B×K/N per routing step. Synchronizing replicas grows the sample count behind each optimizer step while leaving the individual small GEMM shape untouched; repeated assignments can also carry overlapping semantics.

| N | K=8: 100T tokens total / expert | K=8: 8,192-token microbatch / expert | K=8: 128-token decode step / expert | Experts touched per 128-token step |
| ---: | ---: | ---: | ---: | ---: |
| 512 | 1.5625T | 128 | 2 | 86.7% |
| 1,024 | 0.78125T | 64 | 1 | 63.4% |
| 2,048 | 0.390625T | 32 | 0.5 | 39.4% |
| 4,096 | 0.1953125T | 16 | 0.25 | 22.1% |

The final column assumes independent tokens and uniform Top-K: `1−(1−K/N)^B`. Real routing is correlated, skewed, and heavy-tailed. **A low hit rate still burns memory bandwidth**: 22.1% of 4,096 touches roughly 907 distinct experts per 128-token step, more than 63.4% of 1,024 (~649 experts). What governs efficiency is weight bytes read per GPU, effective GEMM M, P99 hotspots, in-batch reuse, and KV cache pressure. Under the matched-activation configs above, every row yields 96 rows per training microbatch, 1.5 rows per decode step, 1.171875T total assignments, and about 77.9% of experts touched per 128-token step—same average load, with narrower matrices, more active experts, and wider fan-out.

Averages hide starved experts. At minimum, track layer- and domain-level assignment quantiles, zero- or low-count experts, effective distinct data coverage, gradient norms, routing entropy, dropped or rerouted tokens, and persistent hotspots. Auxiliary losses, auxiliary-loss-free dynamic bias, capacity limits, and dropless ragged kernels each address a different failure mode. Even flat averages can hide P99 link or expert hotspots. Hot-expert replicas during serving change placement and load while keeping the learned expert count unchanged.

## 4. Where the bill lands: router, dispatch, and memory

![Flat versus grouped routing: scoring, dispatch, expert kernels, and combine]({{ '/assets/en/moe-experts-1k-4k-flow.svg' | relative_url }})

### Router: the logit tensor can bite before the matmul

A standard linear router computes `[B,d] × [d,N]` for about `2BdN` forward FLOPs, followed by scoring/Top-K, counting, indexing, and packing. In this 10T example, going from 1K to 4K raises router work from ~25.2M to ~100.7M FLOPs per token per layer. Fully materializing the `8,192×N` logit tensor in BF16 grows from 16 MiB to 64 MiB, and FP32 doubles that. It is transient scratch space; actual peak usage depends on fusion, recomputation, and concurrent buffers. A low-rank `d→r→N` projection shrinks the scoring matmul, yet enumerating all N logits keeps Top-K and materialization costs intact. Tiled fused Top-K or candidate retrieval solves that next layer.

### Dispatch: K and remote fan-out drive bytes, not N

Sending one full activation vector per assignment under uniform EP64 with no deduplication gives a per-token forward cross-rank **TX payload** per layer of roughly `2×K×d×b×(1−1/64)`, where 2 covers dispatch plus combine and b=2 bytes. Matched-activation configs at 512 / 1K / 2K / 4K hit **283.5 / 567 / 1,134 / 2,268 KiB/token/layer**. At fixed K=8, every row stays at 378 KiB. With 128 tokens per rank and an ideal sustained 200 GB/s unidirectional payload bandwidth, the serialization floor alone for 1K and 4K reaches roughly **0.37 / 1.49 ms/layer in forward**. That floor counts one-way forward payload bytes; backward gradient dispatch and combine, RX traffic, protocol overhead, launch latency, congestion, padding, imperfect overlap, hotspots, and inter-node hops all push real latency higher. Node-level deduplication, topology limits, and directional quantization pull the bytes back down.

[DeepSeek-V3's report](https://arxiv.org/html/2412.19437) uses node-limited routing, and [DeepEP](https://github.com/deepseek-ai/DeepEP) separates high-throughput training/prefill from low-latency decode rather than blasting every token across every GPU. Grouped routing picks groups before local experts, cutting copies and destinations over expensive links. The tradeoff is concrete: waiting for remote group scores adds a round trip, and picking the wrong group early locks out the best expert. Lock in group caps through matched-quality training runs instead of clamping Top-K after the fact.

### EP size tracks memory, throughput, and fabric

At EP64, 1K places 16 experts per rank per layer, and 4K places 64. Because each 4K expert in this example is one-quarter as wide, **every rank holds about 1.615B routed weights (roughly 3.23 GB in BF16) for that layer in both cases**. That covers single-layer routed weights alone; other layers, gradients, optimizer state, KV cache, and hot replicas add on top, and kernel efficiency shifts with matrix shape. Using PP, expert TP, or training-state sharding to fit parameters is a separate lever from scaling EP to route tokens: expert TP can introduce extra reductions, and state sharding can add weight prefetch. Before growing EP, sketch the intra-node high-bandwidth and inter-node domains separately and inspect measured fan-out, link percentiles, and stragglers rather than chasing one expert per GPU.

### Four ways around the bottleneck

1. Group-local Top-K, low-rank scoring, or product keys: shrink candidate sets and scoring traffic. Audit group bias, overflow, and quality, and keep key count separate from wide-expert count.
2. LatentMoE / Head Parallel: project inputs into a narrower latent space before routing, or place heads on dedicated parallel domains. [Multi-Head LatentMoE](https://arxiv.org/abs/2602.04870) turns cross-device communication's dependence on K into a constant in its HP design. This changes both architecture and sharding—best suited for training from scratch—while outer EP cost still requires its own budget.
3. Grouped GEMM, cross-rank aggregation, and compute–comm overlap: trim padding and duplicate copies. Measure real M distributions (especially small M and narrow m) and per-phase latency. [MegaBlocks](https://arxiv.org/abs/2211.15841) shows a dropless computation path; expert load balance still needs separate handling.
4. Hot-expert replication and workload-specific serving: replay live traffic to estimate hotspots, replication overhead, KV displacement, and routing tail latency. Both [vLLM's Wide-EP benchmarks](https://vllm-project.github.io/2025/12/17/large-scale-serving.html) and the [TensorRT-LLM MoE performance guide](https://nvidia.github.io/TensorRT-LLM/latest/developer-guide/moe-perf-guide.html) point toward co-tuning topology, load, and sparsity. Track TPOT at low concurrency and SLO-qualified goodput at high concurrency instead of cherry-picking peak tok/s.

## 5. How to test whether 2K or 4K pays off

| Comparison | Control variables | Decision metrics |
| --- | --- | --- |
| A: buy more capacity | Same backbone, expert width, K, data, and training tokens; vary only N | Validation loss, long-tail knowledge, reasoning, and coding at matched useful training FLOPs, plus GPU hours to matched quality |
| B: finer slicing at fixed capacity | Same total parameters, routed active budget, and data; N↑, K↑, m↓, re-accounted after alignment | Cross-domain TX bytes, P99 layer routing and queueing, slowest rank, measured MFU, and whether capability gains outweigh system overhead |
| C: less activation at fixed capacity | Same total parameters, K, and backbone; N↑, m↓ | Quality at matched latency or cost, and whether larger batches win back small-GEMM efficiency |
| D: router and placement ablation | Same N, K, and expert width; compare flat, grouped, low-rank, or latent variants with architecture deltas tracked separately | Isolate gains from fewer scores, fewer bytes, fewer remote hops, and fusion; report quality, steady-state vs. degraded fallback, and low-/high-concurrency numbers |

Sweep multiple training-token budgets and random seeds instead of calling the winner from early loss curves. On the systems side, lock precision, cluster budget, input/output lengths, scheduler, and SLO, separating prefill, decode, and mixed traffic. **If 2K beats 1K on neither iso-quality training cost nor iso-SLO serving cost, stay on 1K. If 4K takes nearly four times the cross-domain payload for a marginal gain, fix routing or placement before expanding the high-bandwidth fabric.** Conversely, once grouped or latent routing shrinks fan-out or communicated vectors, scaling to 4K no longer forces EP to double alongside it.

### Calculation notes
{: #modeling-notes}

K counts distinct routed experts per token, with shared experts placed in the non-routed pool; B is one actual routed batch. Parameter and token counts use decimal B/T; payloads use 1 KiB=1,024 B and 1 MiB=1,048,576 B; link GB/s is decimal. Example: 4K/Top-48 forward sends `2×48×12,288×2×63/64 = 2,322,432 B/token`. Across EP64 with 8,192 tokens total (128 per rank), dividing by `200×10⁹ B/s` yields `1.486 ms`. These figures model uniform routing across generic architectural parameters to establish order-of-magnitude budgets.
