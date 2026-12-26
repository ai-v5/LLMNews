---
title: "How Far Can MoE Scale? The Evidence for 1K, 2K and 4K Experts"
date: 2026-12-05T12:00:00+08:00
last_modified_at: "2026-12-05"
summary: "2K experts have a trillion-parameter precedent. We trace the 4K and 8K evidence, then budget 10T-model activation, expert batch size, routing, and network traffic."
section: explainer
label: "Architecture & Systems"
tags: [MoE, Expert Parallelism, Training, Inference]
demo: false
permalink: /en/2026/12/05/moe-experts-1k-2k-4k/v1/
translated_on: "2026-12-05"
source_sha256: 8c967c029f5529bfeacccbeeac20510257164765def637177432e03af64d2095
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
layout: post
lang: en
version_of: /en/2026/12/05/moe-experts-1k-2k-4k/
alternate: /2026/12/05/moe-experts-1k-2k-4k/v1/
---

## The short answer

**A layer can have 1,024, 2,048, or 4,096 experts, but the evidence is not interchangeable.** Modern controlled language-model studies have reached 1K, and Google's 1.571T Switch-C checkpoint is a public 2K precedent. The 4K result goes back to a 2017 LSTM with two-stage routing. The recent MoRE language Transformer trained with 8,192 experts, but it used low-rank routing at 7.92B total parameters, not a production 10T system. Neither the claim that larger models must have more experts nor the claim that 4K is a hard ceiling follows from these results.

For a 10T design, **start with matched 512 and 1K baselines, keep 2K as a serious candidate, and treat 4K as a research track.** A small validation-loss gain is not enough if training to the same quality costs more and live decoding gets slower. Equally, the costs of a flat router and conventional small-matrix kernels today do not establish a permanent architectural limit.

## 1. What has actually been demonstrated?

Here, expert count means selectable routed experts **per MoE layer**. It excludes shared experts, replicas, retrieval keys, and combinations, and is not summed across layers. 1K/2K/4K mean 1,024/2,048/4,096.

| Public evidence | Per-layer count and result | What it establishes and what it does not |
| --- | --- | --- |
| [DeepSeek-V3](https://arxiv.org/html/2412.19437); [Amazon Ergo](https://huggingface.co/Amazon-FMR/Ergo/blob/main/config.json) | V3: 671B/37B and 8 of 256. [Ergo model card](https://huggingface.co/Amazon-FMR/Ergo): 1.1T/55B, also 8 of 256 plus 1 shared expert. | A trillion parameters need not imply a thousand experts. Ergo's 262,144 is vocabulary size, not expert count. The same routing count does not imply the same expert width, depth, or cost. |
| [Slicing and Dicing, 2026](https://arxiv.org/html/2605.11689v1) | Over 2,000 pretraining runs, up to 6.6B total parameters, spanning up to 1,024 experts and a 128× total-to-active expert-parameter ratio. | More total expert parameters still helped at fixed active scale within the sweep. Optimal expert width tracked active scale more closely. The measured optimum does not transfer directly to frontier sizes. |
| [GShard, 2020](https://arxiv.org/pdf/2006.16668) | Up to 2,048 experts, Top-2, over 600B, 2,048 TPU v3 chips and a reported four days. The illustrated MoE layer time grew about 1.7× from 128 to 2,048. | Physically sharded routing at this scale was trained. One expert per device was this setup's choice. This was multilingual translation; the paper's roofline percentages are not end-to-end MFU. |
| [Switch-C, 2022](https://www.jmlr.org/papers/v23/21-0998.html) / [public config](https://huggingface.co/google/switch-c-2048/blob/main/config.json) | 2,048 experts, Top-1, 1.571T total. | Strong trillion-scale 2K precedent, but encoder–decoder rather than a modern decoder-only Top-8 service. It does not establish throughput or general intelligence. |
| [Shazeer et al., 2017](https://arxiv.org/pdf/1701.06538), Appendix B | LSTM with 4,096 experts, 16 first-level groups, a Top-2 choice at each stage and four experts evaluated; about 1M weights each, synchronous training on 16 K40s. | Real 4K training, not just a config. It was neither 4K flat routing nor 4K-way EP. |
| [MoRE, 2026, preprint](https://arxiv.org/html/2609.36301v1), §5.2 | 40B-token comparison: flat MoE-1024 (1.27B) versus low-rank MoRE-8192 (7.92B); matched active arithmetic as defined in the paper, validation PPL 12.43→11.92; single-B200 prefill forward microbenchmark 105.4→104.0 ms. | Structured routing supports 8K small FFN experts in real language pretraining. The comparison changes the router and total parameters. In the largest pair, NQ was 8.75→8.68 and WinoGrande 53.67→51.70, not universal wins. Optimizer updates can still slow training at matched active FLOPs. The single-device forward test is not multi-node training or production TPOT. |
| [PEER, 2024](https://arxiv.org/html/2407.04153v1) / [Monet, 2025](https://github.com/dmis-lab/Monet) | PEER uses product keys to retrieve among more than a million tiny experts; Monet has a 262,144-entry product-key expert space. | Routing can target neuron-sized or decomposed components. These are not a million conventional wide FFNs or a million devices in one fabric. |

### Why don't the papers agree on one optimal count?

[Clark et al.](https://proceedings.mlr.press/v162/clark22a.html) saw diminishing returns from expert count within a sweep up to 512, with the result depending on base model size and routing. [Apple's sparsity study](https://machinelearning.apple.com/research/parameters-flops-scaling) treats fixed training compute, fixed model size and different training-token budgets as different optimization problems. Fine granularity can also make expert combinations more expressive: [DeepSeekMoE](https://arxiv.org/abs/2401.06066) separates segmentation and shared experts, and [a controlled study above 50B](https://arxiv.org/html/2506.02890v1) reports better validation results in its largest 56B/17B comparison. Neither is a trillion-scale isolation study. A lower pretraining loss is not automatically stronger reasoning, equal wall time, or cheaper serving.

First ask **which knob actually changed**. More experts at fixed width and Top-K adds capacity. Splitting experts at fixed total and active size increases how often each token calls an expert. Splitting at fixed total and Top-K reduces the FFN the token can actually use. The experiments answer different questions.

## 2. How many experts could the same 10T model have?

This is an **illustrative public-assumption calculation**, not any vendor configuration. Assume 80B non-routed parameters, a 9.92T routed pool, 96 MoE layers, model width d=12,288 and a SwiGLU expert of width m (about 3dm weights). Ignore router weights, biases, hardware alignment, and layer differences in this table. Let N be per-layer expert count and K the number used per token:

- Total ≈ 80B + 96 × N × 3dm.
- Active per token ≈ 80B + 9.92T × K/N. This is not exact FLOP accounting; routing, attention and other operators are separate.
- More layers, wider experts, or a mix of layer-specific expert counts can add capacity without increasing N everywhere. Each changes depth and synchronization, active work, or implementation complexity.

| Experts N | Expert width m (before alignment) | Matched-activation K | Approx. active parameters | Approx. active with K=8 |
| ---: | ---: | ---: | ---: | ---: |
| 512 | 5,475 | 6 | 196.25B | 235B |
| 1,024 | 2,737 | 12 | 196.25B | 157.5B |
| 2,048 | 1,369 | 24 | 196.25B | 118.75B |
| 4,096 | 684 | 48 | 196.25B | 99.375B |

Staying near 196B active from 1K to 4K raises K from 12 to 48. With K=8 instead, the same move reduces active size from 157.5B to 99.375B. **Do not attribute that whole quality change to expert count.** Constant K/N matches routed FFN and approximate active parameters here, not total arithmetic, memory, or quality.

## 3. Do experts get enough work? Look at the run, the microbatch, and the tail

Let D be tokens actually processed in training and B the real token batch seen by one routing operation/expert GEMM in one MoE layer and one EP replica. Do not substitute global batch, tokens across DP replicas, or gradient-accumulation totals. With uniform routing and no drops, the mean assignments per expert are D×K/N across the run, and B×K/N for one routing operation. Synchronizing replicas can increase the sample count contributing to an update without enlarging the expert's current GEMM. Assignments also need not be independent semantic samples.

| N | K=8: across 100T tokens / expert | K=8: 8,192-token microbatch / expert | K=8: 128-token decode step / expert | Experts touched per 128-token step |
| ---: | ---: | ---: | ---: | ---: |
| 512 | 1.5625T | 128 | 2 | 86.7% |
| 1,024 | 0.78125T | 64 | 1 | 63.4% |
| 2,048 | 0.390625T | 32 | 0.5 | 39.4% |
| 4,096 | 0.1953125T | 16 | 0.25 | 22.1% |

The last column is 1−(1−K/N)^B under independent tokens and uniform Top-K. Real routing is correlated and skewed. **Empty experts are not a free pass:** 22.1% of 4,096 is still about 907 distinct experts, versus about 649 for 63.4% of 1,024. Measure the weight bytes touched on each device, effective GEMM M, P99 hotspots, reuse and pressure on the KV cache. In the matched-activation configurations above, all rows instead yield 96 assignments per expert per training microbatch, 1.5 per decode step, 1.171875T across the run and about 77.9% of experts touched per 128-token step. The matrices get narrower, more distinct experts participate, and fan-out grows.

Expert starvation cannot be diagnosed with a mean. Track layer- and domain-level assignment percentiles, seldom used experts, effective sample diversity, gradient norms, routing entropy, drops or reroutes, and persistent hotspots. Auxiliary losses, auxiliary-loss-free dynamic bias, capacity limits, and dropless ragged kernels address different failure modes. Balanced average load does not imply balanced P99 device or link load. Hot replicas change placement and load, not the number of learned experts.

## 4. What breaks first: router, dispatch, or memory?

![Flat versus grouped routing: scoring, dispatch, expert kernels, and combine]({{ '/assets/en/moe-experts-1k-4k-flow.svg' | relative_url }})

### Router: the logit tensor can hurt before the matmul does

A linear router multiplies [B,d] by [d,N] for about 2BdN forward FLOPs, followed by scoring/Top-K, counting, indexing and packing. In this example, 1K→4K means about 25.2M→100.7M router FLOPs per token per layer. Fully materializing 8,192×N BF16 logits takes 16→64 MiB; FP32 doubles it. That is not resident KV, and the actual peak depends on fusion, recomputation and concurrent temporary buffers. A low-rank d→r→N projection cuts scoring arithmetic, but if it still enumerates all N logits, Top-K and materialization do not disappear. Fused tiled Top-K or candidate retrieval addresses that next step.

### Dispatch: K and actual remote destinations drive bytes, not N directly

With one full activation vector per assignment, balanced EP64 and no deduplication, per-token forward cross-device **TX payload** per layer is roughly 2×K×d×b×(1−1/64). The 2 represents dispatch plus combine, and b=2 bytes. Across 512/1K/2K/4K the matched-activation configs give **283.5 / 567 / 1,134 / 2,268 KiB per token per layer**. With K=8 all four cases are 378 KiB. For 128 tokens per rank and ideal sustained 200 GB/s in one direction, the payload-only serialization floor for 1K/4K is about **0.37/1.49 ms per layer in forward**. This does not double-count RX or include gradients, protocol, startup, congestion, padding, overlap, or hotspots; it is not a cross-node byte count. Backward sends gradients in both phases too. Deduplicating a token across experts on one destination node, placement constraints, and per-direction quantization change the totals.

[DeepSeek-V3](https://arxiv.org/html/2412.19437) uses node-limited routing, and [DeepEP](https://github.com/deepseek-ai/DeepEP) separates throughput-oriented training/prefill and latency-oriented decode paths. A grouped router selects groups before local experts, which can reduce expensive-domain destinations or copies. If the first stage has to wait for scores returned from remote groups, the design may add a round trip; an incorrect group choice can exclude the best expert. Validate group limits at matched quality rather than imposing a harder Top-K after training.

### EP size follows placement, throughput, and fabric requirements

At EP64, 1K means 16 experts per rank per layer, while 4K means 64. In this example the 4K experts are one-quarter as wide, so **each rank still holds about 1.615B routed weights, about 3.23 GB at BF16, for that layer**. This excludes other layers, gradients, optimizer state, caches and hot replicas, and promises no equal kernel efficiency. Using PP, expert TP, or training-state sharding to fit capacity is not the same as expanding EP to route tokens. Expert TP can add reductions, and state sharding can add weight prefetch. Draw the high-bandwidth and inter-node domains separately, then check measured fan-out, link percentiles and stragglers, not a one-expert-per-device rule.

### Four engineering paths, four different bottlenecks

1. **Group-local Top-K, low-rank scoring, or product keys:** narrow candidates or reduce scoring. Audit group bias, overflow and quality; do not count keys as independent wide experts.
2. **LatentMoE / Head Parallel:** communicate narrower latent inputs or map heads into dedicated parallel domains. [Multi-Head LatentMoE](https://arxiv.org/abs/2602.04870) makes its HP communication independent of K. This is an architecture and sharding change, not a switch for an old checkpoint, and it does not remove any outer EP cost automatically.
3. **Grouped GEMM, destination aggregation and overlap:** reduce padding and duplicate copies. Test real M distributions (especially small M and narrow m) and phase timings; [MegaBlocks](https://arxiv.org/abs/2211.15841) illustrates dropless computation, not a promise of perfectly balanced experts.
4. **Hot replication and serving by workload:** replay real traffic to evaluate hotspots, replication cost, displacement of KV, and tail latency. [vLLM Wide-EP](https://vllm-project.github.io/2025/12/17/large-scale-serving.html) and the [TensorRT-LLM MoE performance guide](https://nvidia.github.io/TensorRT-LLM/latest/developer-guide/moe-perf-guide.html) motivate tuning topology, load and routing together. Measure TPOT at low load and SLO-qualified goodput at high load, not just the best tokens/s figure.

## 5. How to decide whether 2K or 4K is worth it

| Comparison | Control variables | Decision metrics |
| --- | --- | --- |
| A: buy more capacity | Same backbone, expert width, K, data and training tokens; change only N. | Validation loss, long-tail knowledge, reasoning and coding at matched useful training FLOPs, then GPU hours to matched quality. |
| B: finer granularity at fixed capacity | Match total and active FFN budget and data; N↑, K↑, m↓. Recalculate after alignment. | Remote bytes, P99 layer routing and queueing, slowest rank, measured MFU and whether the capability gain outweighs system cost. |
| C: less activation at fixed capacity | Same total, K and backbone; N↑, m↓. | Quality at matched latency or cost, and whether larger batches recover small-GEMM efficiency. |
| D: router and placement ablation | Match N, K and expert width; compare flat, grouped, low-rank or latent variants and separately account for changes in architecture. | Separate the benefits of scoring, bytes, fewer remote destinations and fusion. Report quality, steady-state and failure fallback, plus low- and high-load results. |

Use multiple token budgets and seeds before selecting a point from early loss alone. On the system side, match precision, cluster budget, input and output sizes, scheduler and SLO. Measure prefill, decode and mixed traffic separately. **If 2K beats 1K neither in training cost to matched quality nor in serving cost at the same SLO, do not default to 2K. If 4K needs nearly four times the cross-domain payload for a small gain, change the router or placement before expanding the fast fabric.** Conversely, if grouped or latent designs substantially compress fan-out or communicated vectors, 4K does not mean EP must grow proportionally.

### Reproduction notes
{: #modeling-notes}

K counts distinct routed experts per token; shared experts count as non-routed parameters. B is one actual routed batch. B/T for parameter and token counts are decimal; KiB/MiB use 1,024/1,048,576 bytes; link GB/s is decimal. Example: 4K/Top-48 sends 2×48×12,288×2×63/64=2,322,432 bytes per token in forward. An EP64 batch of 8,192 is 128 tokens per rank, or 1.486 ms at 200×10⁹ B/s. Uniform routing is an idealization, not a throughput or quality claim. The scenario does not describe a commercial product, private topology, or training dataset.

Sources checked through December 5, 2026. This LLM-assisted analysis distinguishes documented results, author-reported experiments, estimates and recommendations. We found no controlled public 10T/4K flat-routing comparison spanning multi-node training and production serving. Absence of public evidence is not an engineering impossibility. This report does not represent the views of any organization or individual.
