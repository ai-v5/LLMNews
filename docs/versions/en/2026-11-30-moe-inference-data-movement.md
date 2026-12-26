---
layout: post
permalink: /en/2026/11/30/moe-inference-data-movement/v1/
title: "What Makes Frontier MoE Inference Expensive? Kimi K3 from Context and Expert Routing to Rack Interconnects"
date: 2026-11-30T20:00:00+08:00
last_modified_at: "2026-11-30"
summary: "A close reading of SemiAnalysis separates Kimi K3's KV capacity, expert memory traffic, and cross-domain communication. Public deployment results help identify when to split prefill and decode or expand a high-speed interconnect domain."
section: explainer
label: "Inference systems"
tags: [MoE, Kimi K3, KV Cache, expert parallelism, Blackwell, P/D disaggregation]
demo: false
sources:
  - title: "SemiAnalysis original English article, September 21, 2026"
    url: "https://newsletter.semianalysis.com/p/computation-and-data-movement-for"
  - title: "Moonshot AI, Kimi K3 technical report v2"
    url: "https://arxiv.org/html/2607.24653v2"
  - title: "LMSYS, Kimi K3 day-zero support and state management"
    url: "https://www.lmsys.org/blog/2026-07-27-kimi-k3-day0-support/"
  - title: "LMSYS, Unified Radix Cache, August 11, 2026"
    url: "https://www.lmsys.org/blog/2026-08-11-unified-radix-cache/"
  - title: "NVIDIA Dynamo, Kimi-K3 deployment recipe and public performance data"
    url: "https://docs.nvidia.com/dynamo/dev/recipes/kimi-k3#performance-results"
  - title: "NVIDIA HGX B200 and B300 node specifications"
    url: "https://docs.nvidia.com/enterprise-reference-architectures/hgx-ai-factory/latest/components.html"
  - title: "NVIDIA GB200 NVL72 specifications"
    url: "https://www.nvidia.com/en-us/data-center/gb200-nvl72/"
  - title: "USENIX OSDI 2024, DistServe"
    url: "https://www.usenix.org/conference/osdi24/presentation/zhong-yinmin"
  - title: "USENIX OSDI 2024, Sarathi-Serve"
    url: "https://www.usenix.org/conference/osdi24/presentation/agrawal"
  - title: "USENIX FAST 2025, Mooncake"
    url: "https://www.usenix.org/conference/fast25/presentation/qin"
  - title: "MegaScale-Infer, paper v2"
    url: "https://arxiv.org/html/2504.02263v2"
  - title: "SemiAnalysis InferenceX, AgentX workload and metric definitions"
    url: "https://inferencex.semianalysis.com/blog/agentx-inferencexv3-does-cuda-moat"
translated_on: "2026-12-03"
source_sha256: c6735dc6397c731e3467e109d02b769ea66ac56ba996e836dd50f733e67a113a
lang: en
version_of: /en/2026/11/30/moe-inference-data-movement/
alternate: /2026/11/30/moe-inference-data-movement/v1/
---

When an agent resumes a 127k-token history, the server may only need to send 1k new tokens through the model. It still has to recover the old state and let those 1k positions attend to relevant history. During subsequent token-by-token generation, long context repeatedly enters the attention critical path. At expert layers each token selects only a few experts. Throughput still depends on how many tokens share each expert's weights in a round and how many assignments the slowest receiving GPU must handle.

This is the most informative distinction in the SemiAnalysis article. **Hardware requirements depend on how many bytes each phase reads, where they come from, how often they can be reused, and whether movement stalls the next token.** High cache hit rates, more HBM, and wider expert-parallel domains can each pay off handsomely on one traffic mix and do little on another.

Starting from an archived Chinese account published by “6 Dian Guanji” on October 2, 2026, we traced the discussion to the September 21 English original by Tanj Bennett, Bryan Shan, Dylan Patel, and Lynn Shen. We check it against the **Kimi K3** technical report v2 and public implementations. The original Blackwell curves are the authors' simulations. Our capacity and communication numbers are reproducible estimates. The deployment numbers come from NVIDIA's public recipe. We did not independently benchmark GPUs or reproduce the simulator. [English original](https://newsletter.semianalysis.com/p/computation-and-data-movement-for) · [Kimi K3 technical report v2](https://arxiv.org/html/2607.24653v2)

## 1. How can the same 128k input yield three different workloads?

A cold request submits 128k tokens at once. A continuation reuses a 127k cached prefix and adds 1k tokens. One decode step can face an equally long history while advancing each request by a single position. Context length is similar, yet the number of new positions available in parallel differs by orders of magnitude. SemiAnalysis also distinguishes the two decode costs below. [Original discussion of phases](https://newsletter.semianalysis.com/p/computation-and-data-movement-for)

| Phase | Main data or computation | Performance variables |
| --- | --- | --- |
| Cold prefill | Creates state for new inputs. Many positions amortize weight reads. | New tokens, chunk size, attention type, actual compute utilization |
| Midfill (continuation prefill) | Restores a reusable prefix. New positions read history and append state. | Prefix and suffix lengths, hit tier, overlap of restore and compute |
| Decode attention | Advances each sequence by one or a few positions and reads request-specific state | Effective scan length, KV precision, sharding, shared-prefix implementation |
| Decode experts | Dispatches activations at each layer, reads expert weights, retrieves and combines outputs | Actual tokens per expert, busiest rank, exposed time waiting on communication |

With global causal attention, a cached prefix of length `L` and new block of length `m` require roughly `m × L + m × (m + 1) / 2` query–key position pairs for the block. At 127,000 and 1,000 that is still about **127.5 million pairs** per layer, versus **8.1921 billion pairs** for a cold 128,000-token input. Prefix reuse skips the previous 127k queries. New queries still depend on historical keys. Position pairs alone cannot predict HBM bytes or TTFT (time to first token). Tiling, state compression, and parallel partitioning change elapsed time.

Part of the simulation discussion uses local attention to describe state savings. The model report specifies **24 global MLA layers and 69 KDA layers**. Global MLA still accesses history. KDA can continue from recurrent state. Treating every layer as a long-context full scan overstates KDA cost. Representing the entire model with KDA's fixed state understates MLA's growth. Midfill merits a separate workload and timer. A separate worker pool depends on traffic and handoff costs. [Kimi K3 technical report §2.1, Table 1](https://arxiv.org/html/2607.24653v2)

## 2. When the cache hits, which state did it find?

The LMSYS day-zero implementation describes two distinct allocation units. **MLA** appends per token. **KDA** updates working state each step and can safely reuse snapshots at particular prefix positions. A request branching between snapshots can restore the last one and replay the gap. For other models with sliding windows, the required window state must also be available. Count matching prefix tokens, actually recoverable state of each kind, and data already on the target worker separately. [K3 state movement and checkpointing](https://www.lmsys.org/blog/2026-07-27-kimi-k3-day0-support/) · [Unified Radix Cache reuse rules](https://www.lmsys.org/blog/2026-08-11-unified-radix-cache/)

**Capacity estimate.** K3's MLA latent rank is 512 with NoPE. Counting one BF16 compressed vector per layer and position gives `24 × 512 × 2 = 24,576 B/token`, or **24 KiB/token** across 24 layers. At 127,000 positions that is **3.12 GB** of logical MLA data. This counts one copy of that representation. Quantization metadata, alignment, replication, and parallel sharding depend on the backend. LMSYS describes MLA blocks on the order of **27 KB/token** and, at TP=8, KDA state blocks covering 69 layers on the order of **54 MB/request**. Verify the allocation scope of each before adding them as per-GPU usage. [Public checkpoint configuration](https://huggingface.co/moonshotai/Kimi-K3/blob/main/config.json) · [LMSYS allocation units](https://www.lmsys.org/blog/2026-07-27-kimi-k3-day0-support/)

**Restore estimate.** If the target lacks all 3.12 GB and the critical path delivers 40 GB/s effective aggregate bandwidth, transferring those logical bytes takes at least **78 ms**. With a compatible reuse layout and only a 1,000-token MLA suffix missing, the same model needs **24.6 MB, about 0.61 ms**. Both exclude KDA snapshots, page tables, queuing, and registration and take no credit for compute overlap. The controllable quantity is missing bytes at the target. Doubling bandwidth saves about 39 ms in the first example. Reusing a resident prefix may remove most of the transfer from the request path.

A cache may retain several copies. Reserve HBM for data in use or likely to be reused soon, with host memory and remote storage holding colder state. Routing should compare completion times for **waiting for a local hot copy**, **restoring then running**, and **recomputing then running**. Recomputation can start from a shorter available prefix. For SSD or remote DRAM, measure time until state is ready for compute. Mooncake's production experience supports tiering and cache-aware scheduling to increase capacity, with gains depending on workload and reuse. [Mooncake, FAST 2025](https://www.usenix.org/conference/fast25/presentation/qin)

## 3. How sparse must experts be before batching loses its benefit?

K3 has **2.78 trillion total parameters and 104.2 billion active parameters**. Each MoE layer selects 16 of 896 routed experts per token, in addition to shared experts. Fewer active parameters reduce ideal compute per token. The number of expert weight sets touched by a whole batch depends on overlapping selections. [Kimi K3 technical report §2.3, Table 1](https://arxiv.org/html/2607.24653v2)

For a reproducible baseline, assume each token independently and uniformly chooses `k = 16` distinct experts from `E = 896`. Then `B` tokens touch an expected `E × [1 − (1 − k/E)^B]` distinct experts. Divide total assignments `B × k` by that expectation to approximate the number of tokens over which one weight read is amortized.

| Tokens routed in one layer, B | Expected distinct experts | Total assignments ÷ expected distinct experts |
| ---: | ---: | ---: |
| 1 | 16 | 1.00 |
| 5 | 77.2 | 1.04 |
| 32 | 392.6 | 1.30 |
| 128 | 806.7 | 2.54 |
| 1,024 | About 896 | 18.29 |

Even batching five short-step requests yields little weight reuse. A 1k-token continuation can give Grouped GEMM quite a different workload. For K3 routed experts with `d = 3584` and `m = 3072`, three linear projections at two FLOPs per multiply-add yield about **66.1 MFLOPs/assignment**. Counting only the 4-bit weight payload and ideally reading each expert once per batch gives **16.5 MB/expert**, or about **4 × n FLOPs/B** of weight traffic for `n` tokens assigned to it. Quantization scales, activations, outputs, and rereads lower this arithmetic intensity. Chip cache hits change HBM traffic. [K3 routed expert dimensions and structure](https://arxiv.org/html/2607.24653v2)

Real routing is correlated and uneven. Hotspots can improve reuse for a few experts while overloading a rank. Record per-layer expert histograms, distinct experts per GPU, maximum assignments received per rank, and dispatch/combine tails. Set batching limits using TPOT (average time per output token) and tail inter-token gaps. Speculation changes how many tokens get verified each round. Only accepted tokens belong in effective output throughput.

A public counterexample shows how deployment shapes small-batch results. MegaScale-Infer pools expert batches from multiple attention instances and overlaps communication with microbatches. On an Ampere cluster with BF16 and a 150 ms TPOT constraint, its 317B Scaled-MoE reported **1.90× decode throughput per GPU** versus TensorRT-LLM. Median input and output were 571 and 159 tokens. Cross-instance aggregation can improve expert reuse. The gain for long-context K3 interaction still needs a matching workload. [MegaScale-Infer v2, §7](https://arxiv.org/html/2504.02263v2)

## 4. Choosing a parallelism boundary starts with counting crossings

| Parallelism | What is split | Communication to account for |
| --- | --- | --- |
| PP (pipeline parallelism) | Layer groups | Stage-boundary activations, cross-layer dependencies, dependency from the last stage to the next decode, and pipeline bubbles |
| TP (tensor parallelism) | Tensors within a layer | Frequent collectives and their effect on small-batch step latency |
| EP (expert parallelism) | Routed expert weights | Dispatch and combine at every MoE layer, hot ranks, fraction crossing domains |
| DCP (decode context parallelism) | Context reads and state during decode | Actual KV sharding or replication, reduction of partial attention results, load balance |

**Byte estimate.** For K3, assume every route copy is sent separately, dispatch uses a 3584-dimensional latent activation at 1 byte/element, and combine returns a vector of the same width at 2 bytes/element. Routed payload per token per MoE layer is `16 × 3584 × (1 + 2) = 172,032 B`. A PP boundary carrying only a 7168-dimensional BF16 hidden state uses **14,336 B/token**. The former is **12×** under these assumptions and can recur every MoE layer. If only 10% of route copies leave the high-speed domain, cross-domain payload falls to about **17.2 kB/token/layer**. Systems may coalesce sends to the same destination or aggregate returns there. These are logical payloads. Distinguish on-wire bytes from counters that add sends and receives. [Kimi K3 Stable LatentMoE](https://arxiv.org/html/2607.24653v2)

A PP boundary need not carry just one hidden vector. K3's Block AttnRes lets later modules access earlier block representations. Inspect how the implementation retains or forwards them as layers are partitioned, then measure additional cross-stage payload. Budget capacity for the tightest rank and stage. Splitting 93 layers four ways need not distribute MLA, KDA, experts, and embeddings equally. [Kimi K3 technical report §2.2](https://arxiv.org/html/2607.24653v2)

This gives rack-wide interconnects a concrete role. HGX B200/B300 are eight-GPU nodes. NVIDIA lists **180 GB and 288 GB HBM/GPU**, respectively, both at up to **8 TB/s/GPU**. GB200 NVL72 places **72 GPUs** in one NVLink domain. A larger fast domain allows the partitioner to place experts on more GPUs while limiting cross-domain traffic. Rack aggregate bandwidth and per-GPU interface peaks are physical specifications. Effective all-to-all bandwidth and latency also depend on topology, routing distribution, and implementation. [HGX reference architecture](https://docs.nvidia.com/enterprise-reference-architectures/hgx-ai-factory/latest/components.html) · [GB200 NVL72 specifications](https://www.nvidia.com/en-us/data-center/gb200-nvl72/)

## 5. Recalculating the pipeline KV capacity crossover

Put weights and state within the same stage boundary. Let model weights total `W` across `P` pipeline stages. To illustrate the mechanism, assume equal weights and per-token state across stages, counting only the unique physical copy of each logical prefix within a stage. Let `c` denote linear cache bytes per token summed over the model and `U(P)` the deduplicated active state positions retained by this stage. This gives the approximation below.

```text
stage HBM ≈ W/P + c × U(P)/P
          + recurrent state and checkpoints + runtime buffers + transfer staging + headroom
```

With fixed in-flight load, `U(P)` can remain approximately constant and PP continues to divide the linear cache. If deeper pipelines require resident microbatches to rise with `P`, then `U(P)` can scale roughly with `P`, flattening the per-stage linear cache term. Real pipelines depend on queues and state lifetimes. Partial prefix sharing, prefetched destination pages, retained KDA snapshots, replicated KV heads, and transfer chunking all move the crossover.

In this **hypothetical example**, set `W = 1,400 GB` and `c = 70 kB/token`, in decimal units. The middle column fixes the per-stage load at two million whole-model-equivalent positions. The right column adds one resident microbatch of two million positions per additional stage to fill the pipeline. Both count only weights and linear cache.

| PP | Per stage, U fixed at 2 million | Per stage, U grows with PP |
| ---: | ---: | ---: |
| 4 | 350 + 35 = 385 GB | 350 + 140 = 490 GB |
| 8 | 175 + 17.5 = 192.5 GB | 175 + 140 = 315 GB |
| 16 | 87.5 + 8.75 = 96.25 GB | 87.5 + 140 = 227.5 GB |

The original article's **140 GB** follows from `70 kB × 2 million`. For a single stage, either 70 kB must already be a per-stage figure or the active queue size must absorb the layer partition factor. **280 GB** additionally requires two equally large state sets resident at once. For streaming in small chunks, count the extra concurrent chunks. The resulting **400–500 GB** is a scenario in the original. Hardware selection needs actual in-flight load, sharding, transfer windows, and buffers. Its “about 80 GB/GPU” comes from a different K3 simulated frontier with a different denominator. [Original §14 and Figure 28](https://newsletter.semianalysis.com/p/computation-and-data-movement-for)

## 6. Do simulated Blackwell curves and public K3 tests answer the same question?

The original simulated B200, B300, and GB200 across 16–64 GPU candidates. For 8k/32k cold prefill, the frontier clustered at PP4. On the low-latency side of 127k-hit plus 1k midfill, GB200 included PP1 candidates with TP2/4. High-throughput 8k/32k decode favored wider EP and simpler attention instances. Later figures examine energy, HBM residency, and peak network traffic along these latency–throughput frontiers. Decode energy per 1,000 output tokens and estimated residency of about 80 GB/GPU at most frontier points depend on the simulated workload, capacity, and hardware model. [Original Blackwell simulations, Figures 26–29](https://newsletter.semianalysis.com/p/computation-and-data-movement-for)

For a separate reference, NVIDIA's **Dynamo + SGLang Kimi-K3** recipe replays a 15% subset of an agentic trace with synthetic speculative acceptance lengths. The table retains the vendor's metrics. GB300 denotes the Grace Blackwell platform in that recipe. The original separately simulated HGX B300.

| Platform and configuration | Concurrency | System output tok/s/GPU | User output tok/s, P50 | TTFT, P50 |
| --- | ---: | ---: | ---: | ---: |
| GB200, 2 aggregated workers | 28 | 32.9 | 56.1 | 0.828 s |
| GB200, 2P1D | 24 | 29.3 | 77.9 | 3.090 s |
| GB300, 2 aggregated workers | 36 | 91.3 | 55.6 | 0.486 s |
| GB300, 1P1D | 18 | 62.0 | 77.6 | 4.793 s |

All four points use the same K3 generation with different deployments and concurrency. Going from the aggregated to the disaggregated GB200 point raised median user output speed by **about 39%**, multiplied median TTFT by **3.73**, and reduced per-GPU system output by **about 11%**. Concurrency and parallelism changed together. The recipe gives no tails or repeatability intervals for these four rows. The three metrics can move in different directions, but the table cannot isolate the causal effect of KV transfer or validate an entire simulated frontier. [NVIDIA Dynamo recipe and methodology](https://docs.nvidia.com/dynamo/dev/recipes/kimi-k3#performance-results)

Measure energy efficiency by integrating wall power across a consistent sampling boundary and dividing by SLO-compliant requests or output tokens. Include prefill GPUs, decode GPUs, and cache infrastructure. Rated GPU power multiplied by elapsed time is a proxy. For agents, separately count input, newly computed input, cached input, and effective output. Similar total tok/s can hide large differences in user output speed and cost. [AgentX request-level and cache-tier metrics](https://inferencex.semianalysis.com/blog/agentx-inferencexv3-does-cuda-moat)

## 7. What experiments should guide cluster design?

Compare **aggregated chunked prefill, same-rack P/D disaggregation, and cross-domain P/D disaggregation** in one experiment. DistServe measures goodput under joint TTFT and TPOT targets. Sarathi-Serve shows that aggregated chunking and batching can also control interference. Treat decode attention/FFN separation as a distinct variable. It can add a round trip at every layer and pool expert batches across attention instances. [DistServe](https://www.usenix.org/conference/osdi24/presentation/zhong-yinmin) · [Sarathi-Serve](https://www.usenix.org/conference/osdi24/presentation/agrawal) · [MegaScale-Infer](https://arxiv.org/html/2504.02263v2)

| Decision | Minimum meaningful comparison | Observation supporting a change |
| --- | --- | --- |
| Dedicated midfill pool? | Fix input version and arrivals. Sweep 8k/32k cold and 127k+1k continuation requests. Repeat for HBM hits, host hits, and remote restores. | Enough continuation traffic, better tails after isolation, and savings that survive restore and queuing costs |
| Extend EP across fast domains? | Same model, precision, workload, and GPU count. Compare stage-local EP with cross-domain EP and record actual routes. | Lower expert HBM reads and slowest-rank compute outweigh additional exposed dispatch/combine time |
| More HBM capacity or bandwidth? | Sweep context length and available KV quota, recording shards, hot GPUs, and restores for the actual layout | More capacity reduces swaps or raises admitted concurrency. If the active set fits and decode saturates bandwidth, bandwidth or backend optimization is likelier to help. |
| Expand P/D pools? | Fix total resources and SLOs. Sweep arrivals and replay peaks or grouped tool returns. | More requests per second per GPU meet both TTFT and TPOT, with acceptable rejection, P95/P99, and cost |

Stress tests should include synchronized request returns, long outputs monopolizing decode slots, and external cache slowdowns. A ready queue capped only by request count can exhaust staging with long contexts before downstream workers accept them. Set watermarks for **request count, ready state bytes, and downstream capacity** together. Make placement and admission decisions each scheduling step. Scale pools with hysteresis from backlog and service rates over a longer interval. Check for a cycle in which prefill stops dispatching, decode starves, and restores surge again. [SemiAnalysis on scheduling feedback](https://newsletter.semianalysis.com/p/computation-and-data-movement-for) · [Mooncake overload handling](https://www.usenix.org/conference/fast25/presentation/qin)

Before purchasing, measure **how active state grows with concurrency, exposed cross-domain communication per step, and completed requests per second per GPU at the latency target**. K3's hybrid state and sparse routing move the inflection points. Identify which one constrains service before adding memory, widening the interconnect domain, or reassigning the same GPUs among phases.
