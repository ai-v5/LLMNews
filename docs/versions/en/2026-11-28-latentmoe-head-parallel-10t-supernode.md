---
layout: post
title: "Can MAGI-2's Head Parallelism Shrink the Supernode a 10T Model Needs?"
date: 2026-11-28T09:21:30+08:00
summary: "Multi-Head LatentMoE, MAGI-2 and Kimi K3 illustrate different ways to partition experts. We derive communication volume for HP×EP and work through state sharding at 10T–40T. Dynamic expert domains can shrink, while weights, gradients and long contexts still need the fastest interconnect."
section: explainer
label: "Training systems"
tags: ["LatentMoE", "Head Parallel", "Expert parallelism", "FSDP", "MAGI-2", "Supernodes"]
demo: false
sources:
  - title: "Cui et al., Multi-Head LatentMoE and Head Parallel"
    url: "https://arxiv.org/pdf/2602.04870"
  - title: "Public implementation accompanying the original HP paper"
    url: "https://github.com/kerner-lab/Sparse-GPT-Pretraining"
  - title: "Sand.ai official release of the 480B MAGI-2"
    url: "https://sand.ai/blog/magi-2/"
  - title: "Sand.ai on the MAGI-2 Preview architecture and training system"
    url: "https://sand.ai/blog/magi-2-preview/"
  - title: "Moonshot AI Kimi K3 technical report"
    url: "https://arxiv.org/abs/2607.24653"
  - title: "NVIDIA: Generalized Tensor Parallelism"
    url: "https://arxiv.org/abs/2611.32057"
permalink: /en/2026/11/28/latentmoe-head-parallel-10t-supernode/v1/
translated_on: "2026-12-03"
source_sha256: 7e3706f1bc632a742ee34b6b6e8043eed1f7efae71007e24ed5cee92239a0008
lang: en
version_of: /en/2026/11/28/latentmoe-head-parallel-10t-supernode/
alternate: /2026/11/28/latentmoe-head-parallel-10t-supernode/v1/
---

**My assessment is that small HP groups and moderate EP groups can shrink the dynamic expert domain requiring full-speed interconnection, without automatically shrinking the high-speed network needed for all of 10T+ training.** The assumption open to revision is that every card holding experts must exchange dynamic all-to-all traffic with every other such card. Expert-state sharding, long-sequence CP and concurrent communication groups still need bandwidth. The opportunity is to size each interconnect tier for its traffic and support multiple mappings in future supernodes.

One distinction matters at the outset. **Multi-head routing already has text-only pretraining evidence, and low-dimensional LatentMoE has reached multitrillion-parameter language models. Public data have yet to show that independent per-head expert banks plus HP are optimal for a 10T text model.** Kimi K3 and MAGI-2 establish different parts of that case.

This article uses public information verifiable as of November 28, 2026. The 10T–40T scales, precision, sharding and bandwidths below are independent hypothetical examples. They describe no vendor product or internal project.

## 1. Low-dimensional experts, independent MoE heads and head parallelism

![HP2 forward pass. Sources A/B each project down and split heads. Head 0 receives A₀ and B₀, head 1 receives A₁ and B₁. Each selects and combines experts, then a reverse exchange returns slices to the source cards for concatenation.]({{ '/assets/en/latentmoe-hp-module-flow.svg' | relative_url }})

*Follow each tensor to its destination. Total latent width is 2d. Only the routed branch is shown, with the head's experts fully resident or gathered before computation. Hybrid HP×EP inserts dynamic dispatch and return between per-head Top-k and combine.* [Full-size figure]({{ '/assets/en/latentmoe-hp-module-flow.svg' | relative_url }}).

| Method | Dataflow | Where Top-k causes dynamic communication |
|---|---|---|
| Standard MoE + EP | Select experts for full-width tokens, send tokens to destination ranks and combine weighted outputs. | In the EP domain. Copies for the same destination can be merged. |
| Single-head LatentMoE + EP | Project the routed branch to a lower dimension, then select Top-k from a global expert bank. Shared experts can remain full-width. | Still in the EP domain, with a narrower payload per copy. |
| Multi-Head LatentMoE + pure HP | Split the projection into subvectors, exchange by static head ownership and select experts within each head. | Routing changes local execution only when a head's experts are resident or materialized before computation. |
| Multi-Head LatentMoE + HP×EP | Exchange by head, then distribute experts and execute across the ranks of each head. | Each head slice still has dynamic EP. Only outer HP is independent of Top-k. |

Consider HP4. Each source rank has N tokens projected to width Dℓ. Four ranks own four head shards. Each source sends **N × Dℓ/4** to each destination. Each destination receives **4N × Dℓ/4**, preserving **N × Dℓ** logical elements. It owns fewer heads but sees tokens from every source. After expert computation, the system reverses the transpose, reassembles each token and applies the output projection.

The [public code](https://github.com/kerner-lab/Sparse-GPT-Pretraining/blob/e9ea58cc83c8cca1f9f336c16b4085ceb0bdfab6/src/model/modules/ffwd/mh_moe_hp_nrt.py) orders projected tensors by destination rank, passes equal split sizes explicitly to all-to-all and requires the head count to be divisible by the HP rank count. Its [collective wrapper](https://github.com/kerner-lab/Sparse-GPT-Pretraining/blob/e9ea58cc83c8cca1f9f336c16b4085ceb0bdfab6/src/model/ops/all_to_all.py) swaps input and output splits in the backward pass. The prototype uses the default world group. The paper's claim of composability does not amount to a production HP×EP implementation in this repository. With uneven valid token counts across sources, a system also needs alignment, static padding or variable-sized buckets. A routing rule cannot determine physical network queues, and deterministic shapes do not establish bitwise determinism for the model.

**The paper's O(1) is relative to Top-k.** Bytes still scale with N and Dℓ. More participants change startup cost, bisection bandwidth and interference between tenants. Fixed shape does not eliminate expert hot spots. With pure HP, each head receives the same number of tokens and total assignments can be fixed, but individual experts' M dimensions still vary. Small GEMMs, temporary buffers and routing sorts affect rank completion times. With EP inside a head, hot spots can again create traffic imbalance across ranks.

### Multi-head routing changes the model as well as communication

Each head has a router and experts that choose freely only within its own subspace. Spare capacity in one head cannot directly absorb another head's excess. Input/output projections and shared branches can remix cross-head signals, but they do not recover the original model's full-width experts. This changes the function family, sparsity, routing distribution, effects of expert quantization and learning on math, code and long contexts. A system-configuration change alone cannot deliver it.

Ignoring biases, take E SwiGLU experts per head, head width d, expert intermediate width m, M heads and k selections per head. **Routed parameters are approximately 3·M·E·d·m, active parameters 3·M·k·d·m.** Total projected width Dℓ=M·d. At fixed Dℓ and m, adding heads does not multiply a layer's routed parameters by M, but it creates more independent expert units and fragments kernels. Restoring a parameter budget after reducing Dℓ may require more intermediate width, experts or layers. Communication savings are only one side of the calculation. The original paper rewrites expert computation with on-chip streaming top-k and block-sparse FlexAttention. MAGI-2 uses a fused router, compact reordering and grouped SwiGLU. Neither measures the other's operator library.

## 2. What MAGI-2 demonstrated and how far language models have gone

| Public evidence | Demonstrated use | Limits |
|---|---|---|
| [Cui et al., original HP paper](https://proceedings.mlr.press/v306/cui26c.html) | H100/NVLink, 12-layer text-only decoder, 2K context, 10B FineWebEdu tokens. At 4.2B total/0.2B active, standard EP took 55.34 h and MH-HP 34.41 h. PPL was 15.01/15.02 and the five-task mean 45.30/45.17. A finer-grained variant took 50.04 h at 14.82 PPL. | The 1.61× compares complete architectures and implementations. It neither isolates HP nor tests cross-host 10T training or equivalence across all capabilities. |
| [MAGI-2 Preview](https://sand.ai/blog/magi-2-preview/) | 114B/6B active, model width 3072, 12×256, 256 experts and Top-6 per head, 36 sparse layers. Static head slices travel over inter-host IB, and intra-host NVLink carries ZeRO/FSDP-style state sharding. | The disclosed intra-host communication gathers and reshards state. It does not demonstrate moderate dynamic EP. Preview head count and parallelism cannot be extrapolated to the flagship. |
| [MAGI-2 flagship](https://sand.ai/blog/magi-2/) | Officially 480B/28B active, 4T pretraining data, HP+MagiFSDP, MagiMoE and MagiMuon. The authors report about 22% higher training speed than **single-head LatentMoE** at equal total FLOPs and each model's best configuration. | The release omits detailed configuration, HP group size, EP/FSDP sizes, network counters and a reproducible training package. An eight-head loss ablation does not reveal the production topology. |
| [Kimi K3](https://arxiv.org/abs/2607.24653) / [Nemotron 3 Ultra](https://research.nvidia.com/labs/nemotron/Nemotron-3-Ultra/) | K3 has 2.78T/104.2B active, projects 7168→3584, and uses 896 routed experts/Top-16 in one routed latent space. MoonEP dynamically replicates experts to balance work per rank. Ultra has 550B/55B active and uses LatentMoE. | This demonstrates a latent bottleneck in large language backbones. It does not establish independent multi-head expert banks with HP. K3's Per-Head Muon applies to attention projections. |

Preview's scale offers a quick check. Its 3,072 expert units are narrower than full-width experts. At 3×256×1280 parameters per unit, 36 sparse layers contain about **108.7B** routed weights. Each token uses 12×6=72 small expert units, or about **2.55B** routed parameters, excluding attention, full-width shared paths and other modules. At 10T, first ask how much weight each head and layer owns and where it materializes. A large expert count alone cannot determine EP slots.

MAGI-2's training partition is more informative than a peak figure. **It sends static activation exchanges over IB and frequent within-layer state gathers over NVLink.** This topology does not put all traffic on slow links or restrict intra-host communication to expert all-to-all. It assigns different collective types to different network tiers. MagiMoE seeks to overlap shared experts, recomputation and weight gradients with communication. MagiMuon distributes orthogonalization over small head×expert matrices, avoiding one giant matrix of all experts. Efficiency still depends on whether sharding cuts through Muon matrices and on runtime scheduling. The name alone does not remove FP32 master weights or optimizer communication.

**Prospects for language models.** Single-head LatentMoE, stable routing and lightweight grouping are likely to spread first, followed by multi-head routing in selected layers. If high Top-k, cross-island communication, long sequences and small active fractions become more prevalent, MH-HP in intermediate layers looks attractive. Text-only research such as [early MH-MoE](https://arxiv.org/abs/2404.15045) already points in that direction. Video DiTs commonly process large token batches. High-concurrency language training and low-concurrency autoregressive decode have different shapes. In the latter, each head's expert GEMMs fragment further, while HP must contact every head owner. A successful training design may be slower at inference. A **layerwise hybrid** may be easier to deploy first, retaining global experts or a full-width shared path in critical layers and using low-dimensional heads elsewhere. Language quality at equal compute needs measurement.

## 3. Outer and inner traffic: HP8×EP128 still uses EP

![HP8×EP128 exchanges static head slices across islands and keeps dynamic expert traffic within each EP128 island. The 1,024 logical positions are separate from a single dynamic EP domain.]({{ '/assets/en/latentmoe-hp-traffic.svg' | relative_url }})

*The figure uses the article's H×E logical grid. It does not represent a disclosed MAGI-2 physical network.* [Full-size figure]({{ '/assets/en/latentmoe-hp-traffic.svg' | relative_url }}).

Let N be local tokens per rank before HP, D the model width, Dℓ the total latent width across heads, b transmitted bytes per element, H the HP degree and E the EP degree per head slice. Take an **H×E grid of ranks (h,e)**:

1. Exchange along h. At fixed e, send the corresponding head slice across H ranks.
2. Route along e. At fixed h, send tokens within the head to experts across E ranks.
3. Combine in reverse order. The backward pass has two corresponding exchanges. Count collectives replayed during activation recomputation separately.

Count one-way remote logical bytes injected per rank. Exclude self-transfers, message metadata, forwarding, alignment and temporary moves. Under uniform routing with no deduplication by destination rank, one direction costs:

- **Ordinary EP of degree P:** N·k·D·b·(1−1/P). Substitute Dℓ for single-head LatentMoE.
- **Outer HP of degree H:** N·Dℓ·b·(1−1/H).
- **Inner EP of degree E:** a rank owns H times as many tokens of width Dℓ/H each, giving approximately N·k_head·Dℓ·b·(1−1/E). If a rank owns multiple heads, sum their widths.

Thus **per-card bytes for inner EP are not divided by H again**. Gains come from narrower latents and confining dynamic communication to a smaller island. Optimized flat EP need not send k network payloads to reach k experts. If k destinations are approximately uniform and independent across P ranks, the expected number of distinct remote ranks is (P−1)·[1−(1−1/P)^k]. Node-level deduplication, node-limited routing, hierarchical relays and low-precision transfer change actual bytes. Under congestion check peak traffic per rank, fabric ingress and bisection bandwidth. Averages hide contention.

**Example.** N=4096, D=8192, Dℓ=4096, k=k_head=8 and BF16 communication. Each row gives one direction in its own group. Do not add the rows directly as physical link traffic. The simple forward+backward estimate counts four directions at the same precision with no recomputation.

| Exchange | Group size | Per rank, one direction | F+B, four directions |
|---|---:|---:|---:|
| Flat standard EP | 1024 | 511.5 MiB | 2046 MiB |
| Flat single-head latent EP | 1024 | 255.75 MiB | 1023 MiB |
| Outer static exchange in HP8 | 8 | 28 MiB | 112 MiB |
| Inner EP128 in the hybrid | 128 | 254 MiB | 1016 MiB |

A physical mapping can put eight EP128 islands in separate high-speed domains and run HP8 across matching e positions. Then **1,024 devices belong to one stage's expert-ownership grid, without forming one 1,024-device dynamic EP domain**. The two collective directions incur launches, reordering, synchronization and latency. Whether the eight islands' EP ports and cross-island HP compete for injection, or compete with CP, depends on mapping and fabric. This describes parallel groups and interconnect tiers without assuming isolated network rails or equating independent parallel groups with network planes.

## 4. A 10T state budget: smaller expert domains can mean larger weight exchanges

![In the 10T scenario, four mappings have 256 sharding ranks and 58.59 GB persistent state per card. One weight all-gather costs 2.93 GB/card with EP8/Z4 and 30.27 GB/card with pure HP8/Z32.]({{ '/assets/en/latentmoe-hp-state.svg' | relative_url }})

*Calculated using 12 bytes per parameter and BF16 weights as described below. AG means all-gather. Figures count one transfer's one-way equivalent bytes and are estimates.* [Full-size figure]({{ '/assets/en/latentmoe-hp-state.svg' | relative_url }}).

Distinguish the domains involved in training:

- **Routing domain.** Ranks participating in dynamic dispatch/combine. In the hybrid, the size is E.
- **Unique weight ownership domain.** Within a pipeline stage, logical owners of MoE heads and experts span H×E. For Z>1, owner weights are further physically partitioned.
- **State-sharding domain.** Shard an owner's weights, gradients and optimizer state over a group of size Z. In this model each Z-slice rank still performs a set of activation computations, temporarily restoring parameters by AG. H×E×Z is the logical placement size in the table. It does not require full-speed connectivity among all three axes or give the total model's device count.
- **Sequence communication domain.** CP/TP/PP/DP correspond to different traffic and synchronization times. They may reuse rank axes or need independent resources. We do not mechanically multiply them into these examples.

Start with a reproducible idealization. Approximate 10T weights as evenly sharded along the routed path, across 80 equal layers and PP8, or ten layers per stage. **Assume 12 bytes of persistent state per parameter**: 2 bytes BF16 working weights + 2 bytes BF16 gradients + 4 bytes FP32 master weights + 4 bytes FP32 single momentum. Precision, optimizer and gradient residency vary in practice. Dense/shared paths, repeat buffers, activations and temporary full weights need separate accounting. **This is not a proof of memory feasibility.** Per-card routed persistent state is approximately:

`12 × P_total / (PP × H × E × Z)`

Let W be the parameter count owned by one owner for **one layer**. Here W=(10T/80)/(H×E). For Z>1 with immediate resharding after forward, gather BF16 weights once each in forward and backward and reduce-scatter BF16 weight gradients once. Ideal equivalent ring bytes per rank per direction are `2W·(1−1/Z)`, or `6W·(1−1/Z)` across three operations. Some implementations keep weights in HBM and skip the second gather. FP32 gradients, recomputation, hierarchical communication and packet overhead also change the figures.

| Mapping per PP stage | Routing EP | Sharding ranks | Persistent state/card | Full single-layer owner weights for this rank (BF16) | Equivalent injection/card for one AG |
|---|---:|---:|---:|---:|---:|
| Standard EP256, Z1 | 256 | 256 | 58.59 GB | 0.98 GB | No Z-axis AG |
| HP8×EP32, Z1 | 32 | 256 | 58.59 GB | 0.98 GB | No Z-axis AG |
| HP8×EP16, Z2 | 16 | 256 | 58.59 GB | 1.95 GB | 0.98 GB |
| HP8×EP8, Z4 | 8 | 256 | 58.59 GB | 3.91 GB | 2.93 GB |
| Pure HP8, Z32 | None | 256 | 58.59 GB | 31.25 GB | 30.27 GB |

**At the same 58.59 GB of persistent state, dynamic EP can fall from 256 to 32, then to 8, or disappear. The system costs differ substantially.** The first reduction mainly comes from independent head-weight ownership. Further cuts through Z increasingly move large weights per layer. For pure HP8/Z32, assuming effective injection of 200 GB/s per card, one 30.27 GB AG alone has a transfer lower bound around **151 ms** before considering exposed time, congestion and temporary memory peaks. HP8×EP8/Z4 takes **about 14.6 ms**, a very different design. **Module sharding, tiled materialization, weight reuse across microbatches, interlayer prefetch or ETP** can change the result, but require new measurements of peak memory, slowest rank and critical path. MAGI-2 alone cannot establish that this scenario can eliminate dynamic EP economically.

If 64 GB per card is reserved exclusively for the routed persistent state, with PP8 fixed, the minimum rounded-up H×E×Z at **10T/20T/40T** is **235/469/938**. Illustrative power-of-two groups are **256/512/1024**. With HP8 and Z1 these correspond to **EP32/64/128**. At 16 bytes per parameter, the minima rise to **313/625/1250**, or illustrative powers of two **512/1024/2048**. These are stage-sharding lower bounds. Real designs must account for the heaviest stage, sharding alignment, extra buffers and recovery redundancy. **An eightfold reduction in the dynamic EP domain does not reduce the physical high-speed domain, stage size or total card count eightfold.** If hiding AG/RS requires returning more Z ranks to the fast pool, it may approach the original large domain's size.

Long-context CP is an independent requirement. Splitting the FFN into heads does not shrink attention/KDA/MLA parallelism, state exchanges or long-sequence activations. On a different 2T model, [NVIDIA GTP](https://arxiv.org/abs/2611.32057) treats exposed expert weight gathers and cross-NVLink-domain CP separately. At 8K and fixed EP64, the paper scaled to 12,288 GB300s without creating a 12,288-device EP group in every layer. Its metrics do not transfer to this scenario, but they illustrate how total job size, fastest-network reach and dynamic expert-domain size differ. [Meta GEM](https://engineering.fb.com/2026/08/03/ml-applications/training-gem-at-llm-scale-meta-ads-recommendation-foundation-model/) chose intra-host activation parallelism and cross-host FSDP for a recommendation model, a different hierarchy from MAGI-2 Preview. It also found that cross-host parameter exchanges for large modules could not be fully hidden. Choose tiers by byte volumes and prefetch windows rather than hard-coding a single placement for each collective.

## 5. Design supernodes for large jobs and make full-domain, full-speed EP optional

| Design area | Capability worth retaining | Acceptance data for sizing |
|---|---|---|
| First-tier high-bandwidth islands | Prioritize dynamic EP and the most frequent AG/RS. Support concurrent small groups and combinations on the same devices, allowing for contention. | With real token skew at EP32/64/128, measure slowest rank, bandwidth with interleaved AG/RS, HBM pressure and p99 exposed time. |
| Second-tier supernode | Connect multiple islands with high bisection bandwidth and remappable groups. Static HP can be hierarchical. Choose the tier for CP or frequent weight communication from measurements. | Fixed-shape HP topologies, cross-island CP and bisection under simultaneous egress from all islands. A single group's test cannot characterize concurrent groups. |
| Scale-out and failure domains | Support paced DP/PP, cross-system checkpoints and degraded communication modes. Ordinary workloads need no global expert routing. | Compute and model-state recovery, isolation of slow islands, inter-data-center link saturation and multi-tenant tails. Expand dynamic EP when quality or capacity requires it. |
| Software and chips | Fixed-split all-to-all, collective overlap and reliable AG/RS. Small-M low-dimensional grouped GEMM and fused routing deserve first-class support. | With identical FP16/BF16/low-precision data and routing, measure kernel duration, empty experts, metadata, scale packing and tile fill. Peak bandwidth alone is insufficient. |

**If planning today, I would retain large supernodes and evaluate them on more than one thousand-card dynamic EP target.** I would test three mappings in parallel:

1. **Traditional and single-head latent baselines.** Compare standard EP and LatentMoE with the same backbone. Determine necessary EP sizes and FSDP designs after node limiting and deduplication. Retain this mapping for compatibility with mainstream frontier text models.
2. **HP4/HP8 × EP32/64.** Hold stage weight-shard count and total cards fixed. On the same topology, measure fixed HP and dynamic EP separately, then inspect the critical path under load. Include concurrent CP, shared experts and backward AG/RS alongside isolated small-group tests.
3. **A falsification test with less EP and more Z.** Run EP8/16 at several Z settings. Determine whether weight gathers fit the adjustable prefetch window and whether extra temporary storage displaces activations. If AG becomes the main bottleneck when dynamic EP shrinks, change sharding or network mapping. The interconnect problem remains.

When projecting system gains, count only **time exposed on the critical path** as recoverable. Suppose dynamic EP occupies 20% of an original step and optimization halves that time, while new HP, reordering and gathers add 6% of the original step. The step shrinks only 4%, raising throughput by about 4.2% at fixed tokens/step. If added exposed time exceeds 10%, the step slows even with much less dynamic cross-island traffic. Conversely, smaller islands may eliminate extreme stragglers, free HBM and permit larger batches, exceeding this fixed-batch estimate. Size supernodes using **training tokens meeting target per card-hour** and failure recovery, alongside individual collective peaks.

To distinguish model and system gains, first run **mapping-equivalence tests on one MH checkpoint**. Fix expert routes and compare outputs, loss and step times across H/E/Z. Then run **architecture comparisons** of single-head, four/eight-head and partially multi-head designs at equal training FLOPs, samples and tokens and comparable active/total parameter budgets. Examine cross-entropy and real applications, and list any conditions that cannot be matched. Record step time with profiling off, exposed communication, true token distribution per head/expert and parallel occupancy. Finish with long context, low-batch decode and different topologies. **Reducing dedicated high-speed coverage for dynamic EP is justified only if text capability holds and stress tests show that large-Z transfers have not simply moved the bottleneck.**

The next model's head count matters less than whether it publishes three tables that line up: **quality versus training FLOPs, HP/EP/Z topology, and exposed time and peak memory for each collective**. MAGI-2 has made tiering by traffic a public engineering case. A 10T+ supernode should support that remapping while leaving model architecture choices open.
