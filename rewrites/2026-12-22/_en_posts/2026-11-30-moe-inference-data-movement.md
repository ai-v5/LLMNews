---
layout: post
permalink: /en/2026/11/30/moe-inference-data-movement/
title: "What Makes Frontier MoE Inference Expensive? Breaking Down Kimi K3 from Context and Routing to Rack Interconnects"
date: 2026-11-30T20:00:00+08:00
last_modified_at: "2026-12-22"
summary: "A close read of SemiAnalysis's MoE inference piece, working through Kimi K3's KV capacity, expert memory traffic, and cross-domain communication against public deployment data to see when P/D disaggregation or wider fast interconnects pay off."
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
translated_on: "2026-12-22"
source_sha256: "da5df7ddead9e608db218d584d1c3f4265c9b83725fbee533780d5ed82e9cce0"
---

Three things set the hardware mix for MoE inference: how many bytes each phase reads and from where, how many times those bytes get reused, and whether moving them blocks the next token. Higher cache hit rates, larger HBM, and wider expert-parallel domains each pay off on one traffic mix and stall out on another.

Take a typical agent turn. It resumes a 127k-token history, so the server only pushes 1k new tokens through the model—yet it still has to pull back the old state and let those new positions read relevant history. Once token-by-token generation starts, that long context lands right back on the attention critical path every step. In the expert layers, each token picks only a handful of experts, so throughput hinges on how many tokens share weights in a round and how many assignments hit the slowest receiving GPU.

This piece traces a Chinese summary archived from "6 Dian Guanji" on October 2, 2026 back to the September 21 English original by Tanj Bennett, Bryan Shan, Dylan Patel, and Lynn Shen, checked against the Kimi K3 technical report v2 and public implementations. The Blackwell curves below come from the authors' simulator, the capacity and communication numbers are reproducible calculations, and the deployment rows come from NVIDIA's public recipe. [English original](https://newsletter.semianalysis.com/p/computation-and-data-movement-for) · [Kimi K3 technical report v2](https://arxiv.org/html/2607.24653v2)

## 1. Same 128k input, three different jobs

A cold request sends 128k tokens at once. A continuation reuses a 127k cached prefix and appends 1k new tokens. A decode step faces that same long history while advancing each request by one token. Context length barely changes, yet the number of new positions processed in parallel shifts by orders of magnitude. SemiAnalysis splits decode further into attention and experts. [Original discussion of phases](https://newsletter.semianalysis.com/p/computation-and-data-movement-for)

| Phase | Main data or computation | Variables driving performance |
| --- | --- | --- |
| Cold prefill | Builds state for new input; many positions amortize weight reads | New tokens, chunk size, attention type, actual compute utilization |
| Midfill (continuation prefill) | Restores reusable prefix; new positions read history and append state | Prefix and new lengths, hit tier, whether restore overlaps compute |
| Decode attention | Advances each sequence by one or a few positions and reads request state | Effective scan length, KV precision, sharding and shared-prefix implementation |
| Decode experts | Dispatches activations each layer, reads expert weights, retrieves and combines outputs | Actual tokens per expert, busiest rank, exposed communication wait |

For global causal attention with prefix length `L` and new chunk length `m`, the new chunk covers about `m × L + m × (m + 1) / 2` query–key pairs. Plugging in 127,000 and 1,000 leaves roughly 127.5 million pairs per layer; a cold 128,000-token input is about 8.1921 billion pairs. Skipping the first 127k queries slashes compute, but the 1k new queries still read historical keys—so history access never goes away. That formula counts position pairs; actual HBM read bytes and TTFT (time to first token) shift further with kernel tiling, state compression, and parallel sharding.

The simulation section describes some layers' state savings in terms of local attention. K3's technical report actually uses 24 global MLA layers and 69 KDA layers. Global MLA still reaches back into history, while KDA steps forward from recurrent state. Modeling every layer as a full long-context scan overestimates KDA's history cost; treating KDA's fixed state as representative of the whole model understates MLA's growth with context. Give Midfill its own workload bucket and timer; whether it earns a separate worker pool depends on traffic share and handoff cost. [Kimi K3 technical report §2.1, Table 1](https://arxiv.org/html/2607.24653v2)

## 2. After a cache hit, check which state actually hit

LMSYS's day-zero K3 support splits allocation into two granularities. MLA appends per token. KDA updates its working state in place every step, so only snapshots taken at specific prefix positions are safe to reuse. When a request branches between two snapshots, the runtime rolls back to the previous snapshot and replays the gap. On models with sliding windows, you also need the in-window state intact. I would instrument three separate counters: prefix token match, recoverable state for each layer type, and data already resident on the target worker. [K3 state movement and checkpointing](https://www.lmsys.org/blog/2026-07-27-kimi-k3-day0-support/) · [Unified Radix Cache reuse rules](https://www.lmsys.org/blog/2026-08-11-unified-radix-cache/)

Start with capacity. K3 uses an MLA latent rank of 512 with NoPE. Counting one BF16 compressed vector per layer and position across 24 layers gives `24 × 512 × 2 = 24,576 B/token`, or 24 KiB/token. At 127,000 positions, that is 3.12 GB of logical MLA data—the floor for a single vector copy. Real backends layer quantization metadata, alignment, replication, and parallel sharding on top. LMSYS reports roughly 27 KB/token for MLA blocks and, at TP=8, roughly 54 MB/request for KDA state blocks across 69 layers. Those two figures cover different allocation scopes; confirm sharding and per-request residency in the implementation before tallying per-GPU memory. [Public checkpoint configuration](https://huggingface.co/moonshotai/Kimi-K3/blob/main/config.json) · [LMSYS allocation units](https://www.lmsys.org/blog/2026-07-27-kimi-k3-day0-support/)

Now look at restore time. If the target misses all 3.12 GB and the critical path delivers 40 GB/s effective aggregate bandwidth, moving those logical bytes takes at least about 78 ms—enough to noticeably stretch TTFT. With a compatible layout and only a 1,000-token MLA suffix missing, the transfer drops to 24.6 MB and about 0.61 ms, nearly off the critical path. Those floors cover pure logical MLA bytes; add KDA snapshots, page tables, queuing, and registration overhead, then subtract any overlap with compute. The real latency lever is missing bytes at the target: doubling bandwidth saves around 39 ms on a cold target, whereas keeping the prefix resident for in-place reuse eliminates most of the move.

Multi-tier caches keep multiple copies alive. HBM holds hot data in use or likely to be reused soon; host memory and remote storage absorb colder state. When routing a request, I would compare completion times for three paths: waiting on a local hot copy, restoring and running, or recomputing from a shorter available prefix and running. For SSD or remote DRAM, stop the clock only when the state is ready for compute. Mooncake's production results back tiered caching and cache-aware scheduling for raising capacity, with real gains tracking workload mix and reuse rate. [Mooncake, FAST 2025](https://www.usenix.org/conference/fast25/presentation/qin)

## 3. How sparse can experts get before batching stops helping?

K3 has 2.78 trillion total parameters and 104.2 billion active parameters. Each MoE layer picks 16 routed experts out of 896 per token, alongside shared experts. Few active parameters shrink ideal FLOPs per token, while total weight reads across a batch hinge on how much those picks overlap. [Kimi K3 technical report §2.3, Table 1](https://arxiv.org/html/2607.24653v2)

Take a reproducible baseline: each token independently and uniformly picks `k = 16` distinct experts from `E = 896`. A batch of `B` tokens hits an expected `E × [1 − (1 − k/E)^B]` distinct experts. Dividing total assignments `B × k` by that expectation gives the average number of tokens sharing one weight read.

| Tokens routed in one layer, B | Expected distinct experts | Total assignments ÷ expected distinct experts |
| ---: | ---: | ---: |
| 1 | 16 | 1.00 |
| 5 | 77.2 | 1.04 |
| 32 | 392.6 | 1.30 |
| 128 | 806.7 | 2.54 |
| 1,024 | About 896 | 18.29 |

The numbers are blunt: batching 5 short decode requests only lifts weight reuse to 1.04×, barely worth the batch. Jump to a 1k-token continuation and reuse climbs to 18.29×, giving Grouped GEMM a completely different execution profile. Using K3's routed expert dimensions (`d = 3584`, `m = 3072`), three linear projections at 2 FLOPs per multiply-add total about 66.1 MFLOPs/assignment. Reading 4-bit weights once ideally per batch costs about 16.5 MB/expert, yielding arithmetic intensity around `4 × n FLOPs/B` of weight traffic (`n` being tokens routed to that expert). In real runs, quantization scales, activations, outputs, and rereads pull that intensity down, while on-chip cache hits reshape actual HBM traffic. [K3 routed expert dimensions and structure](https://arxiv.org/html/2607.24653v2)

Production routing is correlated and skewed. Hotspots raise reuse on a few experts while piling assignments onto one rank. Log four things in production: per-layer expert histograms, distinct experts per GPU, max assignments received per rank, and Dispatch/Combine tail latency. Cap batch sizes against TPOT (average time per output token) and inter-token gap tails. With speculative decoding, track tokens entering verification separately from accepted output tokens.

There is a real counterexample to small batches losing out—it depends on how you deploy. MegaScale-Infer pools expert batches across multiple attention instances and hides communication behind microbatches. On an Ampere cluster running BF16 317B Scaled-MoE under a 150 ms TPOT target (median 571 input and 159 output tokens), it hit 1.90× decode throughput per GPU over TensorRT-LLM. That shows cross-instance aggregation can recover expert reuse; those numbers come from medium-length BF16 317B traffic, so K3's long-context interactive mix needs its own matching benchmark. [MegaScale-Infer v2, §7](https://arxiv.org/html/2504.02263v2)

## 4. Picking parallelism boundaries starts by counting crossings

| Parallelism | What is split | Communication to account for |
| --- | --- | --- |
| PP (pipeline parallelism) | Layer groups | Stage-boundary activations, cross-layer dependencies, last-stage dependency into the next decode step, pipeline bubbles |
| TP (tensor parallelism) | Tensors within a layer | Frequent collectives and their drag on small-batch step latency |
| EP (expert parallelism) | Routed expert weights | Dispatch/combine every MoE layer, hot ranks, fraction crossing domains |
| DCP (decode context parallelism) | Context reads and state during decode | Actual KV sharding or replication, partial attention reduction, load balance |

Run the byte math. Suppose each routed copy in K3 ships separately: dispatch carries a 3584-dim latent activation at 1 byte/element, and combine returns the same width at 2 bytes/element. Routed payload per token per MoE layer is `16 × 3584 × (1 + 2) = 172,032 B`. A PP boundary carrying one 7168-dim BF16 hidden state takes just 14,336 B/token. Under those assumptions, MoE routing moves 12× as many bytes—and repeats at every MoE layer. Keep 90% of routes inside the fast domain so only 10% exit, and cross-domain payload drops straight to about 17.2 kB/token/layer. Real systems also coalesce sends to the same destination or aggregate returns there. These numbers are logical payloads; when profiling live traffic, separate on-wire physical bytes from counters that sum sends and receives. [Kimi K3 Stable LatentMoE](https://arxiv.org/html/2607.24653v2)

K3 also breaks the habit of treating a PP boundary as one hidden vector. Block AttnRes lets later modules read earlier block representations. Before partitioning layers, check how the runtime keeps or forwards those states and measure the extra cross-stage bytes. Size HBM for the tightest rank and stage: splitting 93 layers four ways rarely splits MLA, KDA, experts, and embeddings evenly. [Kimi K3 technical report §2.2](https://arxiv.org/html/2607.24653v2)

That is what rack-scale interconnects buy you. HGX B200 and B300 are 8-GPU nodes; NVIDIA lists 180 GB and 288 GB HBM/GPU respectively, both rated up to 8 TB/s/GPU. GB200 NVL72 puts 72 GPUs in one NVLink domain, letting the partitioner spread experts across more cards while keeping cross-domain routing low. Rack aggregate bandwidth and per-GPU interface peaks in spec sheets are physical ceilings; real all-to-all bandwidth and latency depend on topology, routing skew, and the communication library. [HGX reference architecture](https://docs.nvidia.com/enterprise-reference-architectures/hgx-ai-factory/latest/components.html) · [GB200 NVL72 specifications](https://www.nvidia.com/en-us/data-center/gb200-nvl72/)

## 5. Recalculating the PP KV-capacity crossover

Put weights and state inside the same stage budget. Let `W` be total model weights and `P` the number of pipeline stages. For intuition, split weights and per-token state evenly across stages and keep one physical copy per logical prefix per stage. With `c` as whole-model linear cache bytes/token and `U(P)` as deduplicated active positions held by one stage:

```text
stage HBM ≈ W/P + c × U(P)/P
          + recurrent state and checkpoints + runtime buffers + transfer staging + headroom
```

If total in-flight load stays fixed, `U(P)` stays roughly flat and adding PP stages divides both weights and linear cache. If filling a deeper pipeline forces one more resident microbatch per added stage, `U(P)` scales with `P` and the linear cache term flattens out—more GPUs shrink weights without relieving KV memory. In real pipelines, queue design, state lifetimes, partial prefix sharing, destination page prefetch, retained KDA snapshots, replicated KV heads, and transfer chunking all shift that crossover.

Consider a hypothetical example: `W = 1,400 GB`, `c = 70 kB/token` (decimal), counting only weights and linear cache. The middle column fixes each stage at 2 million whole-model-equivalent positions. The right column adds one resident 2-million-position microbatch for each additional stage.

| PP | Per stage, U fixed at 2M | Per stage, U grows with PP |
| ---: | ---: | ---: |
| 4 | 350 + 35 = 385 GB | 350 + 140 = 490 GB |
| 8 | 175 + 17.5 = 192.5 GB | 175 + 140 = 315 GB |
| 16 | 87.5 + 8.75 = 96.25 GB | 87.5 + 140 = 227.5 GB |

SemiAnalysis's 140 GB falls right out of `70 kB × 2 million`. Applied to one stage, either 70 kB is already a per-stage number or the queue size has absorbed the layer-split factor. Their 280 GB further assumes two equally large state sets resident at once; small-chunk streaming only needs the extra concurrent chunks in flight. The resulting 400–500 GB reflects the original's capacity scenario; before buying hardware, pin down in-flight load, sharding, transfer windows, and runtime buffers. The "about 80 GB/GPU" figure elsewhere in the piece comes from a separate K3 simulated frontier with a different denominator. [Original §14 and Figure 28](https://newsletter.semianalysis.com/p/computation-and-data-movement-for)

## 6. Do Blackwell simulations and public K3 runs answer the same question?

The original simulates B200, B300, and GB200 across 16–64 GPU candidates. Cold 8k/32k prefill frontiers cluster at PP4. On the low-latency side of 127k-hit plus 1k midfill, GB200 surfaces PP1 with TP2/4. High-throughput 8k/32k decode leans toward wider EP and simpler attention instances. Later figures trace energy, HBM residency, and peak network traffic along those frontiers. Decode energy per 1,000 output tokens and the ~80 GB/GPU residency estimate across most frontier points sit on top of that simulated workload, capacity, and hardware model. [Original Blackwell simulations, Figures 26–29](https://newsletter.semianalysis.com/p/computation-and-data-movement-for)

Compare that with NVIDIA's public Dynamo + SGLang Kimi-K3 recipe. It replays a 15% subset of an agentic trace with synthetic speculative acceptance lengths. The table preserves vendor-reported numbers; GB300 here is the Grace Blackwell platform in that recipe, while the original separately simulated HGX B300.

| Platform and configuration | Concurrency | System output tok/s/GPU | User output tok/s, P50 | TTFT, P50 |
| --- | ---: | ---: | ---: | ---: |
| GB200, 2 aggregated workers | 28 | 32.9 | 56.1 | 0.828 s |
| GB200, 2P1D | 24 | 29.3 | 77.9 | 3.090 s |
| GB300, 2 aggregated workers | 36 | 91.3 | 55.6 | 0.486 s |
| GB300, 1P1D | 18 | 62.0 | 77.6 | 4.793 s |

All four rows run the same K3 generation at different parallel layouts and concurrencies. Moving GB200 from aggregated to 2P1D lifted median user output speed by about 39%, stretched median TTFT to 3.73×, and trimmed per-GPU system output by about 11%. Concurrency and parallelism shifted together across those four rows, and the recipe table publishes medians without tails or repeatability intervals. They show clearly that those three metrics move in opposite directions; isolating pure KV transfer overhead or validating a full simulated frontier calls for fixed-concurrency ablations. [NVIDIA Dynamo recipe and methodology](https://docs.nvidia.com/dynamo/dev/recipes/kimi-k3#performance-results)

Energy efficiency follows the same discipline: integrate wall power over a consistent sampling window, divide by SLO-compliant requests or output tokens, and include prefill GPUs, decode GPUs, and cache infrastructure. Multiplying rated GPU power by elapsed time works only as a rough proxy. For agent traffic, log total input, newly computed input, cached input, and effective output separately—otherwise two setups with similar total tok/s can hide huge gaps in user speed and cost. [AgentX request-level and cache-tier metrics](https://inferencex.semianalysis.com/blog/agentx-inferencexv3-does-cuda-moat)

## 7. What experiments should actually drive the cluster build?

I would benchmark aggregated chunked prefill, same-rack P/D disaggregation, and cross-domain P/D disaggregation side by side. DistServe defines goodput under joint TTFT and TPOT targets; Sarathi-Serve shows aggregated chunking and batching can also contain interference. Keep decode attention/FFN separation as a separate knob: it can add a round trip every layer in exchange for pooling expert batches across attention instances. [DistServe](https://www.usenix.org/conference/osdi24/presentation/zhong-yinmin) · [Sarathi-Serve](https://www.usenix.org/conference/osdi24/presentation/agrawal) · [MegaScale-Infer](https://arxiv.org/html/2504.02263v2)

| Decision | Minimum meaningful comparison | Observation justifying a change |
| --- | --- | --- |
| Dedicated midfill pool? | Fix input version and arrivals; sweep 8k/32k cold and 127k+1k continuation requests; rerun across HBM hits, host hits, and remote restores | Enough continuation volume, improved tails after isolation, and savings that survive restore and queuing overhead |
| Extend EP across fast domains? | Same model, precision, workload, and GPU count; compare stage-local EP with cross-domain EP and record real routes | Drops in expert HBM reads and slowest-rank compute outweigh added exposed dispatch/combine time |
| Add HBM capacity or bandwidth? | Sweep context length and available KV quota; log shards, hot GPUs, and restores for the actual layout | More capacity cuts swaps or lifts admitted concurrency; once the active set fits and decode saturates bandwidth, spend on bandwidth or backend optimization |
| Expand P/D pools? | Fix total resources and SLOs; sweep arrival rate and replay bursts or grouped tool returns | Requests/s/GPU meeting both TTFT and TPOT rise, with rejection rate, P95/P99, and cost inside budget |

Stress tests need synchronized request bursts, long outputs hogging decode slots, and slow external cache restores. Cap the ready queue on request count alone and a wave of long contexts will fill staging before downstream picks them up. A safer design tracks watermarks jointly on request count, ready-state bytes, and downstream free capacity. Handle local placement and admission on every scheduling tick, and scale pools with hysteresis over a window of backlog and service rate. Watch for the classic death spiral: prefill stalls dispatch → decode starves → restores surge all over again. [SemiAnalysis on scheduling feedback](https://newsletter.semianalysis.com/p/computation-and-data-movement-for) · [Mooncake overload handling](https://www.usenix.org/conference/fast25/presentation/qin)

Before buying hardware, measure three curves: active state growth with concurrency, exposed cross-domain communication per step, and completed requests/s/GPU at target latency. K3's hybrid state and sparse routing shift those inflection points. Find the one bottlenecking your service first, then spend on more memory, a wider interconnect domain, or simply reassigning the GPUs you already have across phases.
