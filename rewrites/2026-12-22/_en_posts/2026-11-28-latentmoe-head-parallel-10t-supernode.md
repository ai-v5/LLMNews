---
layout: post
title: "Can MAGI-2's Head Parallelism Shrink the Supernode a 10T Model Needs?"
date: 2026-11-28T09:21:30+08:00
summary: "A breakdown of Multi-Head LatentMoE, MAGI-2, and Kimi K3—covering HP×EP traffic math and 10T–40T state sharding. Dynamic expert domains can shrink, while weights, gradients, and long contexts still need the fastest interconnect."
last_modified_at: "2026-12-22"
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
permalink: /en/2026/11/28/latentmoe-head-parallel-10t-supernode/
translated_on: "2026-12-22"
source_sha256: "73ba1a37ae7a4a291fcfaf7f9c0a15ef57ac2e044c7949702fbee9dc2499430c"
---

Pairing small HP with moderate EP shrinks the dynamic expert domain that needs full-speed interconnect, yet it does not automatically cut the high-speed network demanded by 10T+ training as a whole. Only one old assumption falls away: that every card holding experts must run dynamic all-to-all with every other such card. Expert-state sharding, long-sequence CP, and aggregate bandwidth for concurrent communication groups all stay on the bill. For next-generation supernodes, the better move is to tier interconnect specs by traffic type and keep room for multiple mappings instead of treating one fixed giant domain as the template for every workload.

First, place the evidence cleanly. Multi-head routing already has text-only pretraining results, and low-dimensional LatentMoE has reached multitrillion-parameter language models. Whether independent per-head expert banks plus HP are optimal for a 10T text model remains an open question in public data. Kimi K3 and MAGI-2 each pin down a different end of that spectrum.

## 1. Three distinct pieces: low-dimensional experts, independent MoE heads, and Head Parallel

![HP2 forward pass: sources A and B each project down and split heads. Head 0 receives A₀ and B₀; head 1 receives A₁ and B₁. After selecting and combining experts within each head, a reverse exchange sends head slices back to their source cards for concatenation.]({{ '/assets/en/latentmoe-hp-module-flow.svg' | relative_url }})

*Follow each tensor to its destination. Total latent width is 2d. Only the routed branch is drawn, assuming each head's experts are already fully resident or gathered before compute. With hybrid HP×EP, dynamic dispatch and return sit between per-head Top-k and combine.* [Full-size figure]({{ '/assets/en/latentmoe-hp-module-flow.svg' | relative_url }}).

| Method | Dataflow | Where Top-k dynamic communication happens |
|---|---|---|
| Standard MoE + EP | Select experts on full-width tokens, send them to destination ranks, and combine weighted outputs | EP domain; copies bound for the same destination can be merged |
| Single-head LatentMoE + EP | Project the routed branch to a lower dimension, then run Top-k over one global expert bank; shared experts can stay full-width | Still in the EP domain, with a narrower payload per copy |
| Multi-Head LatentMoE + pure HP | Split the projection into subvectors, exchange by static head ownership, then select experts inside each head | With head experts resident or gathered beforehand, routing affects only local execution |
| Multi-Head LatentMoE + HP×EP | Exchange by head first, then shard experts across multiple ranks within each head | Dynamic EP remains inside each head slice; only outer HP is decoupled from Top-k |

Look at the tensor shapes in HP4. Each source rank holds N tokens projected to width Dℓ, and four ranks own one head shard each. A source sends **N × Dℓ/4** to every destination. Each destination receives **4N × Dℓ/4**, keeping the logical element count at **N × Dℓ**—fewer heads, with tokens gathered from every source. Once expert compute finishes, the reverse transpose stitches each token back together before the output projection.

In the [public code](https://github.com/kerner-lab/Sparse-GPT-Pretraining/blob/e9ea58cc83c8cca1f9f336c16b4085ceb0bdfab6/src/model/modules/ffwd/mh_moe_hp_nrt.py), projected tensors are arranged by destination rank, equal splits go straight into all-to-all, and the head count must be divisible by the HP rank count; the [collective wrapper](https://github.com/kerner-lab/Sparse-GPT-Pretraining/blob/e9ea58cc83c8cca1f9f336c16b4085ceb0bdfab6/src/model/ops/all_to_all.py) swaps input and output splits in backward. This prototype runs on the default world group, and the HP×EP composition discussed in the paper has yet to land as a production implementation in the repository. When valid token counts vary across sources, an implementation also needs alignment, static padding, or variable-length buckets. Routing fixes only logical shapes; physical network queueing and full-model bitwise determinism still require separate mechanisms.

The paper's O(1) claim is relative to Top-k. Total bytes still grow with N and Dℓ, and adding participants raises launch cost, tightens bisection bandwidth, and magnifies multi-tenant interference. Fixed shapes do not erase expert hot spots either. Under pure HP, each head receives the same token count and total assignments stay fixed, yet per-expert M inside a head still swings; fine-grained small GEMMs, temporary buffers, and routing sorts spread out rank completion times. Shard a head across EP, and hot spots turn right back into uneven cross-rank traffic.

### Multi-head routing is not a lossless communication switch

Each head carries its own router and expert bank, choosing strictly within its own subspace; spare capacity in one head cannot absorb overflow from another. Input/output projections and shared branches remix cross-head signals, yet they do not recover the original full-width experts. Switching to multi-head alters the model itself—its function family, sparsity, routing distribution, expert quantization behavior, and results on math, code, and long contexts—well beyond a systems-config tweak.

Ignoring biases, with E SwiGLU experts per head, head width d, expert intermediate width m, M heads, and k selections per head, routed parameters run roughly **3·M·E·d·m** and active parameters **3·M·k·d·m**, with total projected width Dℓ=M·d. Fixing Dℓ and m, adding heads does not multiply a layer's routed parameters by M, but it creates more independent expert units and worsens kernel fragmentation. Recovering parameter budget after shrinking Dℓ takes wider intermediates, more experts, or more layers, so put that cost on the same ledger as communication savings. Operator implementations also diverge: the original paper rewrites expert compute with on-chip streaming top-k and block-sparse FlexAttention, while MAGI-2 uses a fused router, compact reordering, and grouped SwiGLU. Each set of numbers is bound to its own operator stack.

## 2. What MAGI-2 actually proved, and where language models stand

| Public evidence | Demonstrated | Scope and limits |
|---|---|---|
| [Cui et al., original HP paper](https://proceedings.mlr.press/v306/cui26c.html) | H100/NVLink; 12-layer text-only decoder, 2K context, 10B FineWebEdu tokens. At 4.2B total/0.2B active: standard EP 55.34 h, MH-HP 34.41 h; PPL 15.01/15.02; five-task mean 45.30/45.17. Fine-grained variant: 50.04 h, 14.82 PPL | The 1.61× reflects combined architecture and implementation gains; experiments stay on single-node H100 and 10B tokens, with cross-node 10T and full capability parity still unverified |
| [MAGI-2 Preview](https://sand.ai/blog/magi-2-preview/) | 114B/6B active, width 3072, 12×256, 256 experts Top-6 per head, 36 sparse layers; static head slices over inter-host IB, ZeRO/FSDP-style state sharding over intra-host NVLink | Intra-host traffic is state gather/reshard rather than dynamic EP; this head count and parallelism apply to Preview |
| [MAGI-2 flagship](https://sand.ai/blog/magi-2/) | 480B/28B active, 4T pretraining tokens, HP+MagiFSDP, MagiMoE, MagiMuon. At equal total FLOPs and each model's best config, authors report about +22% training speed over single-head LatentMoE | The post omits detailed config, HP/EP/FSDP group sizes, network counters, and a reproducible package; the 8-head loss curve is an ablation config |
| [Kimi K3](https://arxiv.org/abs/2607.24653) / [Nemotron 3 Ultra](https://research.nvidia.com/labs/nemotron/Nemotron-3-Ultra/) | K3: 2.78T/104.2B active, 7168→3584, 896 routed/Top-16 in one routed latent space; MoonEP dynamically replicates experts to balance per-rank work. Ultra: 550B/55B active with LatentMoE | Both validate a single-head latent bottleneck in large language backbones; K3's Per-Head Muon targets attention projections, separate from MoE Head Parallel |

Quick arithmetic on Preview makes the scale clear: 3,072 expert units weigh far less than 3,072 full-width experts. At 3×256×1280 parameters per unit, 36 sparse layers hold roughly **108.7B** routed weights; each token activates 12×6=72 small units, or about **2.55B** routed parameters (excluding attention, full-width shared paths, and other modules). Scaling toward 10T, asking how much weight each head and layer owns and where it materializes beats assigning EP slots off a headline expert count.

More instructive than that headline speedup is how MAGI-2 splits its traffic: static activation exchanges go over IB, while frequent within-layer state gathers stay on NVLink. The logic is straightforward—route different collective classes to different network tiers. MagiMoE attempts to overlap shared experts, recomputation, and wgrad with communication. MagiMuon distributes orthogonalization over small head×expert matrices instead of forming one giant matrix across all experts. Delivered efficiency still hinges on whether sharding slices through Muon matrices and how the runtime schedules work; FP32 master weights and optimizer communication remain in the budget.

For language models, single-head LatentMoE, stable routing, and lightweight grouping will likely spread first, followed by multi-head routing in selected layers. If high Top-k, cross-island communication, long sequences, and low active fractions keep rising, MH-HP in middle layers becomes very attractive, backed by text-only precedents such as [early MH-MoE](https://arxiv.org/abs/2404.15045). Video DiTs, however, usually run large token batches, whereas high-concurrency language training and low-concurrency autoregressive decode have completely different shapes. In decode, per-head expert GEMMs fragment further while HP still has to reach every head owner, so winning in training does not automatically translate to faster inference. A layerwise hybrid is easier to ship first: keep global experts or a full-width shared path in critical layers and split other layers into low-dimensional heads, then measure whether equal-compute language quality holds.

## 3. Accounting for outer and inner bytes: HP8×EP128 still has EP

![HP8×EP128 exchanges static head slices across islands while keeping dynamic expert traffic inside each EP128 island; the 1,024 logical positions no longer form a single dynamic EP domain.]({{ '/assets/en/latentmoe-hp-traffic.svg' | relative_url }})

*Drawn on this article's H×E logical grid to illustrate parallel topology and traffic tiering.* [Full-size figure]({{ '/assets/en/latentmoe-hp-traffic.svg' | relative_url }}).

Let N be local tokens per rank before HP, D the model width, Dℓ the total latent width across heads, b wire bytes per element, H the HP degree, and E the EP degree per head slice. Arrange ranks in an H×E 2D grid (h,e):

1. Exchange along h: fix e and send each head slice across H ranks.
2. Route along e: fix h and dispatch in-head tokens to experts across E ranks.
3. Combine in reverse order. Backward runs two matching exchanges; collectives replayed under activation recomputation are counted separately.

Count only one-way remote logical payload injected per rank, assuming uniform routing with no deduplication by destination rank (leaving out self-transfers, message metadata, link forwarding, alignment, and temporary copies). One direction costs:

- Ordinary EP P: N·k·D·b·(1−1/P). Single-head LatentMoE replaces D with Dℓ.
- Outer HP H: N·Dℓ·b·(1−1/H).
- Inner EP E: each rank holds H times as many tokens at width Dℓ/H, coming back to roughly N·k_head·Dℓ·b·(1−1/E). Sum widths if a rank holds multiple heads.

Inner-EP bytes per card are therefore not divided by H a second time. Savings come from the narrower latent and from trapping dynamic traffic inside smaller islands. Optimized flat EP also avoids sending k separate payloads for k experts every time: if k destinations land roughly uniformly and independently over P ranks, the expected distinct remote ranks are (P−1)·[1−(1−1/P)^k]. Node deduplication, node-limited routing, hierarchical relays, and low-precision transport shift the real numbers. Once links saturate, watch per-rank peaks, switch ingress, and bisection bandwidth; averages hide congestion.

Plug in concrete numbers: N=4096, D=8192, Dℓ=4096, k=k_head=8, BF16 transport. Each row shows one direction inside its own group; physical link totals when groups overlap must be summed separately. F+B uses a four-direction estimate at matching precision with no recomputation.

| Exchange | Group size | Per rank, one direction | F+B, four directions |
|---|---:|---:|---:|
| Flat standard EP | 1024 | 511.5 MiB | 2046 MiB |
| Flat single-head latent EP | 1024 | 255.75 MiB | 1023 MiB |
| Outer static exchange in HP8 | 8 | 28 MiB | 112 MiB |
| Inner EP128 in the hybrid | 128 | 254 MiB | 1016 MiB |

Physically, eight EP128 islands can sit inside separate high-speed domains while HP8 connects matching e positions across islands. Those 1,024 cards form one stage's expert-ownership grid instead of a single 1,024-card dynamic EP domain. The trade-off is overhead in both directions—launches, reordering, synchronization, and latency. Whether EP ports and cross-island HP contend for the same injection ports, or fight CP for bandwidth, depends on mapping and fabric layout. H and E here describe logical parallel groups and interconnect tiers; in hardware they may share network planes or ride isolated rails.

## 4. The 10T state ledger: smaller expert domains can trigger huge weight transfers

![In the 10T example, all four mappings use 256 sharding ranks and 58.59 GB persistent state per card. One weight AG is 2.93 GB/card for EP8/Z4, climbing to 30.27 GB/card for pure HP8/Z32.]({{ '/assets/en/latentmoe-hp-state.svg' | relative_url }})

*Estimated from the 12 B/parameter and BF16 weight model below. AG means all-gather; values are one-way equivalent bytes for a single transfer.* [Full-size figure]({{ '/assets/en/latentmoe-hp-state.svg' | relative_url }}).

Separate the four domains involved in training:

- Routing domain: ranks running dynamic dispatch/combine—E in the hybrid layout.
- Unique weight ownership domain: within one pipeline stage, logical owners of MoE heads and experts span H×E, split further physically when Z>1.
- State-sharding domain: a Z-sized group shards each owner's weights, gradients, and optimizer state. Each Z-slice rank still executes activation compute and recovers parameters temporarily via AG. H×E×Z in the table gives the logical routed placement size for one stage; the three axes can sit on links of different speeds, and the full model adds the remaining modules on top.
- Sequence communication domain: CP/TP/PP/DP carry their own traffic and sync points, sometimes sharing rank axes and sometimes requiring separate resources. The state table below isolates routed parameters.

Use a reproducible back-of-the-envelope model. Spread 10T weights evenly along the routed path across 80 equal layers and PP8 (10 layers per stage). Assume **12 B/parameter** of persistent state: 2 B BF16 working weights + 2 B BF16 gradients + 4 B FP32 master weights + 4 B FP32 single momentum. Real clusters budget dense/shared layers, repeat buffers, activations, and temporary full weights on top; this formula tracks only the routed persistent-state baseline. Per-card routed persistent state is roughly:

`12 × P_total / (PP × H × E × Z)`

Let W be the single-layer parameter count owned by one owner, here W=(10T/80)/(H×E). With Z>1 and immediate resharding after forward, BF16 weights gather once each in forward and backward and BF16 weight gradients reduce-scatter once. Ideal per-rank ring-equivalent bytes are `2W·(1−1/Z)` per direction, totaling `6W·(1−1/Z)` across all three ops. Keeping weights in HBM skips the second gather by paying in memory; FP32 gradients, recomputation, hierarchical communication, and protocol overhead all alter the bill.

| Mapping per PP stage | Routing EP | Sharding ranks | Persistent state/card | Full single-layer owner weights for this rank (BF16) | Equivalent injection/card per AG |
|---|---:|---:|---:|---:|---:|
| Standard EP256, Z1 | 256 | 256 | 58.59 GB | 0.98 GB | No Z-axis AG |
| HP8×EP32, Z1 | 32 | 256 | 58.59 GB | 0.98 GB | No Z-axis AG |
| HP8×EP16, Z2 | 16 | 256 | 58.59 GB | 1.95 GB | 0.98 GB |
| HP8×EP8, Z4 | 8 | 256 | 58.59 GB | 3.91 GB | 2.93 GB |
| Pure HP8, Z32 | None | 256 | 58.59 GB | 31.25 GB | 30.27 GB |

Holding the same 58.59 GB of persistent state, dynamic EP can drop from 256 to 32, down to 8, or vanish altogether—at starkly different system costs. The first cut to EP32 comes largely from independent head-weight ownership with minimal extra movement. Pushing EP lower through Z turns into hauling heavy weights every layer. For pure HP8/Z32, even at 200 GB/s effective injection per card, a single 30.27 GB AG hits a transfer floor near **151 ms** before counting exposed fraction, congestion, and temporary peaks. Compare that with roughly **14.6 ms** for HP8×EP8/Z4—two fundamentally different designs. Module sharding, tiled materialization, weight reuse across microbatches, interlayer prefetch, or ETP can change those figures, provided you re-measure peak HBM, slowest rank, and critical path. In this 10T scenario, copying MAGI-2 to eliminate dynamic EP outright does not pay off.

Scale out to 40T: with PP8 fixed and 64 GB per card earmarked for that routed persistent state, the rounded-up minimum H×E×Z is **235/469/938** at 10T/20T/40T. Aligned to powers of two, that is **256/512/1024**, or **EP32/64/128** under HP8 and Z1. Switch to 16 B/parameter and the floor jumps to **313/625/1250** (powers of two: **512/1024/2048**). Those are single-stage sharding floors; production adds slack for the heaviest stage, alignment, extra buffers, and recovery redundancy. The takeaway is blunt: shrinking the dynamic EP domain 8× does not shrink the physical fast domain, stage size, or total GPU count 8×. Pulling more Z ranks back into one fast pool to hide AG/RS pushes the pool right back toward the original giant domain.

Long-context CP is another independent constraint. Splitting the FFN into heads trims zero bytes from attention/KDA/MLA parallelism, state exchange, or long-sequence activations. On a 2T model, [NVIDIA GTP](https://arxiv.org/abs/2611.32057) treats exposed expert weight gathers and cross-NVLink-domain CP as separate problems: at 8K context and fixed EP64, it scales to 12,288 GB300s without building a 12,288-card EP group per layer. Those absolute metrics belong to its own configuration, yet they reinforce the same point: total training scale, fastest-interconnect reach, and dynamic expert domain are three distinct numbers. Meanwhile, [Meta GEM](https://engineering.fb.com/2026/08/03/ml-applications/training-gem-at-llm-scale-meta-ads-recommendation-foundation-model/) picks a different hierarchy for a recommendation model—intra-host activation parallelism with cross-host FSDP—and finds cross-host parameter exchanges for large modules still cannot be hidden. Pick tiers from byte volumes and prefetch windows instead of hard-coding one permanent home for every collective.

## 5. Supernode sizing recommendations: keep large-scale capability, make full-domain full-speed EP optional

| Design area | Capability I recommend keeping | Acceptance data for sizing |
|---|---|---|
| Tier-1 high-bandwidth islands | Prioritize dynamic EP and the most frequent AG/RS; support concurrent small groups and same-device composition with headroom for contention | Real token skew at EP32/64/128: measure slowest rank, bandwidth with interleaved AG/RS, HBM pressure, and p99 exposed time |
| Tier-2 supernode | Preserve multi-island reachability, high bisection bandwidth, and remapping; static HP can be tiered, while CP and frequent weight traffic pick Tier-1 or Tier-2 from data | Fixed-shape HP topologies, cross-island CP, and bisection under simultaneous egress from all islands; test concurrency, since single-group microbenchmarks hide congestion |
| Scale-out and failure domains | Support paced DP/PP, cross-system checkpoints, and degraded communication; ordinary workloads skip global routing | Compute/state recovery, slow-island isolation, inter-DC link saturation, and multi-tenant tails; widen dynamic EP when quality or capacity demands it |
| Software and silicon | Fixed-split all-to-all, collective overlap, reliable AG/RS; treat small-M low-dimensional grouped GEMM and fused routing as first-class primitives | Identical FP16/BF16/low-precision data and routing: measure kernel time, empty experts, metadata, scale packing, and tile fill; rely on measured duration, since peak bandwidth says little about small-M efficiency |

If I had to lock a plan today, I would neither scrap large supernodes nor make them justify themselves on a single thousand-card dynamic EP KPI. I would validate three mappings in parallel:

1. Traditional / single-head latent baseline: run standard EP and LatentMoE on the same backbone to pin down EP sizes and FSDP layouts after node limiting and deduplication, preserving compatibility with the mainstream frontier-text track.
2. HP4/HP8 × EP32/64: hold stage weight-shard count and total cards constant on one topology, isolate fixed HP from dynamic EP, and inspect the critical path under load. Stack CP, shared experts, and backward AG/RS on top of isolated small-group runs.
3. Less-EP, more-Z falsification test: run EP8/16 across multiple Z settings to see whether weight gathers fit inside an adjustable prefetch window and whether extra temporary memory crowds out activations. If shrinking dynamic EP makes AG the top bottleneck, rework sharding or network mapping rather than assuming the interconnect problem is solved.

When tallying system wins, count only time exposed on the critical path. Say dynamic EP takes 20% of the baseline step and optimization cuts it in half, while new HP, reordering, and parameter gathers add 6% of the baseline step: net step time falls only 4%, lifting throughput at fixed tokens/step by roughly **+4.2%**. Once added exposure tops 10%, the step slows down even if cross-island dynamic bytes plummet. Conversely, if smaller islands suppress extreme stragglers, free HBM, and allow larger batches, real gains can beat that fixed-batch calculation. Size supernodes by qualifying training tokens per card-hour and failure recovery, not isolated collective peaks.

To keep model gains and system gains cleanly separated, run two stages. First run mapping-equivalence tests on one MH checkpoint: lock expert routes and compare outputs, loss, and step time across H/E/Z. Next run architecture comparisons—single-head, 4/8-head, and partial-layer multi-head—at equal training FLOPs, samples, token counts, and comparable active/total parameter budgets, tracking cross-entropy and real tasks while itemizing any conditions that cannot be matched. Log profiling-off step time, exposed communication, actual per-head/expert token distribution, and parallel occupancy. Finish with long-context, low-batch decode, and multi-topology sweeps. Only when text capability holds and stress tests confirm large-Z transfers have not merely relocated the bottleneck do we have grounds to trim high-speed interconnect reserved specifically for dynamic EP.

How many MoE heads the next model ships matters far less than whether it publishes three tables that line up: **quality versus training FLOPs, HP/EP/Z topology, and exposed time plus peak memory for each collective**. MAGI-2 turned traffic-tiering from an idea into a public engineering case; 10T+ planning should build that remappability into the supernode instead of betting early on one model layout.
