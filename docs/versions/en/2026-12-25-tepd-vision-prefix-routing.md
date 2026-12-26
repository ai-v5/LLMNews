---
title: "How can a serving engine skip an image before encoding it?"
date: 2026-12-25T05:34:00+08:00
summary: "Cloudflare separates tokenization, vision encoding, prefill, and decode. Cache boundaries, embedding traffic, and buffer ownership explain when skipping image computation pays off."
section: explainer
label: "Multimodal inference"
tags: [Cloudflare, DeepSeek, vLLM, Mooncake, TEPD]
demo: false
permalink: /en/2026/12/25/tepd-vision-prefix-routing/v1/
translated_on: "2026-12-25"
source_sha256: 445f8be2d5ce1f044e8b82ff1fefc5b0259a78b754fd07af3e0013504bd2fcc6
sources:
  - title: "Cloudflare TEPD engineering report (Dec 23)"
    url: "https://blog.cloudflare.com/tepd-disaggregation/"
  - title: "vLLM #72012: EC receive-buffer reclamation (merged Dec 17)"
    url: "https://github.com/vllm-project/vllm/pull/72012"
  - title: "vLLM Ascend EPD documentation"
    url: "https://docs.vllm.ai/projects/ascend/en/latest/user_guide/feature_guide/epd_disaggregation.html"
layout: post
lang: en
version_of: /en/2026/12/25/tepd-vision-prefix-routing/
alternate: /2026/12/25/tepd-vision-prefix-routing/v1/
---

**The main point:** A multimodal service need not turn every image into feature vectors before deciding where prefill should happen. Moving that decision earlier matters more than simply giving the vision encoder its own GPUs. An agent repeatedly questioning the same document may avoid substantial work; a stream of genuinely new images needs a different cost model.

Cloudflare's December 23 report describes its DeepSeek-V4.1-Flash-1214 deployment. Production P95 time to first token (TTFT) fell from 10.31 to 4.96 seconds, about 52%, while prompt-token throughput rose 24.2%. This was a before-and-after observation with changes in traffic and fleet size, not a controlled experiment at fixed hardware and load. Research cutoff: December 25, 2026, 05:34 Beijing time. All reported measurements come from public engineering records; we did not reproduce them independently.

## 1. Separating the encoder is not enough

Prefill/decode (P/D) disaggregation separates input processing from output generation. With images, there is also E (vision encoding), preceded by T (tokenization and input layout). If E runs before anyone knows whether P has cached the prefix, even an image already represented in historical KV can pass through E again.

Consider successive questions about the same contract PDF. Round one contains instructions, image A, image B, and question 1. Round two adds the previous answer and question 2. With compatible model, preprocessing, and position semantics, an identical prefix can reuse the per-layer keys and values already stored by P. New tokens in causal attention can read that history without regenerating every visual vector for A and B. **An identical image does not imply an identical prefix.** Change the earlier instructions and the image embedding itself may be reusable, but the language backbone's cached state differs. A file name, image dimensions, or session ID is not enough.

| Cached object | Work avoided on a hit | What it cannot replace |
| --- | --- | --- |
| Image metadata / preprocessing output | Input layout or repetitive image processing | Vision-tower matrices or language KV |
| Vision embedding | E computation | Prefill for unseen language context |
| Language KV | Backbone computation for the covered prefix, potentially all E work for an image | Backbone computation for newly admitted tokens |

TEPD lets the third kind of cache hit control whether the second kind of work happens at all; it is not just a four-stage pipeline.

## 2. Positions before vectors

![Two execution paths through TEPD]({{ '/assets/en/tepd-vision-prefix-routing.svg' | relative_url }})

*Figure 1. Original logical diagram: the upper path covers images fully represented in reusable KV; the lower path handles images not fully covered. KV loading and missing-image encoding can overlap. This is not Cloudflare's physical rack layout.*

The vision grid in Cloudflare's model can be derived from dimensions. Its example uses a 1024 × 768 image: a 19 × 25 grid gives 475 visual features and 496 positions including separators. T can therefore describe the positions without computing their vectors. The router receives text IDs, image identities, and placeholder spans; chained page hashes let it estimate each P worker's reusable prefix before invoking E. Missing vision embeddings travel directly from E to the chosen P, where the remaining language computation occurs; the resulting language KV then goes to D.

For a made-up sequence, suppose image A covers [100, 596) and image B covers [700, 1196). If H = 1024 prefix tokens are actually reusable, A is covered but B is not fully covered. Skipping all of B just because its first position hits would be incorrect. Unless the vision tower has a separately validated slicing mechanism, conservatively produce the required embeddings for B. The same applies if A spans a hit/miss page boundary.

H means the continuous reusable prefix from the beginning, not the sum of arbitrary cached pages. Validity also depends on the model, positions, page boundaries, cache scope, and versions.

## 3. Which GPU should get the request?

Maximizing cache hits alone can overload a busy P worker. A schematic cost model (our analysis, not Cloudflare's internal formula) is:

```text
C_j = Q_j + S_j + B_remote,j / BW_eff,j
      + P_j(N_new,j, H_j)
      + E_j + B_embedding,j / BW_E→P,j
```

Q is queue time, S fixed overhead such as scheduling and allocation, P remaining prefill, and E unavoidable vision encoding. Work can overlap, so adding these terms is not an exact TTFT prediction. This model highlights why a fast network read may still translate to a slow request. In an early Cloudflare experiment, the median Mooncake read was only 8 ms, but related requests took 486 ms to reach scheduling, compared with 11 ms for local hits. **A faster NIC does not erase scheduler waits.** A later connector change starts remote reads at page allocation and sends completion to the scheduler directly. The lookup index itself has a cost: the report describes roughly 745 million keys per replica, about 10 GiB RAM and 5 ms P95 lookup latency.

Routing information is predictive rather than authoritative. A prefix may initially cover image A, then lose the pages to another request before P begins. A placeholder must never stand in for a real embedding. The reported implementation retries upon detecting missing embeddings after a stale hit. Briefly retaining pages might make predictions more reliable, but longer retention can limit capacity for competing requests. Measure retention, retries, and queues together with hit rates.

## 4. Three experiments, three denominators

All measurements below are vendor-reported. They have different resource and metric boundaries. The [engineering report](https://blog.cloudflare.com/tepd-disaggregation/) describes the settings.

| Setting | Result | Conditions |
| --- | --- | --- |
| MP-DocVQA, C32 | 4.2× request throughput; about 3.1× per active GPU; P90 TTFT 3.16 → 0.49 s | 512 questions, 4–6 pages each, 8 output tokens, three repeats; 99.36% prompt reuse in both |
| QuALITY, C48 | L1 58.2% → 87.3%; L3 loads as a share of all prompt tokens 33.2% → 5.0% | Shared article prefixes; P50 TTFT unchanged |
| Dec 9–10 production cutover | P95 TTFT 10.31 → 4.96 s; P99 prefill queue 4.43 → 2.20 s | TEPD share about 0.8% → 89%; traffic and resources varied |

The first row is not a fourfold gain on the same 12 GPUs. Both have four H200s for P and eight for D; TEPD adds four H200s for E and four CPU tokenizer replicas. Normalizing nominal GPU count gives 4.2 × 12 / 16 = 3.15, consistent with the reported per-active-GPU result. It is not a datacenter power or TCO calculation: CPU consumption, idle capacity, networking and operations are missing.

At C32, the document test's encode count changed from 1,485 to 278: (1,485 − 278) / 1,485 = 81.3% fewer encodes relative to the PD baseline. This is not a proportional reduction in the number of submitted images or visual tokens.

During cutover, L1 hits moved from 34% to 51%, and L3 reuse conditional on missing L1 rose from 76% to 86%. Illustratively, for 100 tokens, the old L3 contribution is 66 × 0.76 = 50.16; the new one is 49 × 0.86 = 42.14. The portions uncovered by these two layers are 15.84 and 6.86. This simplified calculation uses conditional percentages and ignores rounding and other cache levels; it is not a complete production byte ledger. **Conditional hit rates can increase while absolute remote loading falls.** Nor can the reported 92.36% skipped encodes be applied to newly changing video frames.

Independent T scaling isolates a CPU bottleneck but adds a serialization path. The report's isolated tokenizer processed 5.25M tokens/s on one replica and 29.13M on six, each with three vCPUs. Yet end-to-end P50 TTFT for million-token warm inputs increased from 1.01 to 1.43 seconds. For one million 32-bit IDs, compact binary requires at least 4 MB; JSON with five decimal digits per ID and a comma would need around 6 MB before envelopes and metadata. This is our illustrative encoding estimate, not measured request bytes. Long input workloads may strain serialization, memory copies, and gateways before the vision tower.

## 5. Sizing the E-to-P network

Use a general capacity model rather than an undisclosed model width or vendor-specific telemetry. Suppose an image produces M embedding rows of width d, b bytes per element; R images arrive each second, fraction q actually require encoding and cross-node delivery, and f independent destinations receive each complete embedding. The one-way useful embedding payload is:

```text
B = R × q × M × d × b × f
```

For example, 100 streams at five frames/s, d=4096, BF16 (b=2), and f=1. Assume each frame needing E sends the full embedding. **These are not measured DeepSeek shapes or throughput.**

| Rows per frame M | q | E-to-P payload | Illustrative 2× peak budget |
| --- | ---: | ---: | ---: |
| 256 | 100% | 1.049 GB/s, 8.39 Gb/s | 16.78 Gb/s |
| 256 | 10% | 0.105 GB/s, 0.84 Gb/s | 1.68 Gb/s |
| 512 | 100% | 2.097 GB/s, 16.78 Gb/s | 33.55 Gb/s |

At 500 frames/s, raw 1920 × 1080 NV12 images take 1.555 GB/s or 12.44 Gb/s. Divide 3,110,400 raw bytes per frame by 8,192 bytes per embedding row to get a break-even around 380 rows. Whether embeddings are smaller or larger than pixels depends on their row count, width, and precision. Comparing compressed video traffic moves that threshold. Four independent full-tensor destinations would multiply traffic by four, but one cannot assume each TP rank needs a full copy.

P-to-D KV, L3-to-P restoration, and E-to-P embeddings are distinct flows. On a shared physical NIC, add simultaneous traffic and measure P99. For a 4 GiB receive pool, the 256-row example uses 2 MiB per image, allowing at most 2,048 frames in ideal packing. If 500 frames/s enter one pool and spend 0.5 seconds there on average, Little's law gives 250 frames and 500 MiB of average occupancy, before bursts, multiple ports, fragmentation, and delayed reclamation. The receive pool is not language KV and says little on its own about maximum long-session concurrency.

Moving E does not reduce the number of new visual tokens admitted to the language backbone. Without a separate change to compression, windowing, or filtering, the new-token KV budget is unchanged. The savings are redundant encoding and replicated vision-tower resources on P, not the entire model's computation.

## 6. Who reclaims an embedding that has already arrived?

Disaggregation introduces cross-service ownership. [vLLM PR #72012](https://github.com/vllm-project/vllm/pull/72012), merged December 17, addresses this case: a request has received image A, times out waiting for B, and never reaches engine scheduling. Previously such embeddings could pin EC receive slots indefinitely; the contributor reported about 1.9 GB held for more than 50 minutes.

A timeout alone is not grounds for removing all tensors. Another active request may need A; scheduled objects should remain under engine ownership; and a delayed completion from an earlier canceled transfer must not settle a newer transfer of the same image. The patch tracks active consumers, releases unneeded connector-owned objects that did not reach scheduling, and identifies each transfer generation by ID. The contributor's CPU regression used real scheduler/worker components with mocked transport: 43 passed, one deselected. That exercises lifecycle behavior, not GPU or network performance.

Track reservation, arrival before scheduling, engine ownership, and the final consumer's departure separately. Resource capacity depends on how quickly objects are released as well as how fast bytes arrive. Observability of each stage helps diagnose tail latency even when encoding itself is fast.

## 7. Can the same path be deployed on Ascend?

The [vLLM Ascend EPD documentation](https://docs.vllm.ai/projects/ascend/en/latest/user_guide/feature_guide/epd_disaggregation.html) describes A2 and A3 EC Store paths. A2 uses Ascend Direct RoCE; supported A3 HCCS domains can use HCCS for device-to-device E-to-PD transfer and FabricMem for Store host-memory access, or use operational RoCE. **The document explicitly says the A5/Atlas 950 has not been tested or adapted for this EC Store integration.** Other A5 Mooncake or P/D support does not establish this particular path. The traffic model here is an estimate, not a measured A5 performance result.

Suggested fixed-resource validation:

| Workload | Main checks |
| --- | --- |
| First upload, cold history | Whether E-to-P transport and queues offset disaggregation gains |
| Repeated multimodal prefixes | Encodes per correct result, new backbone tokens, L1/L3 bytes |
| Identical images with changed prefixes; partially covered images | Incorrect skips and answer agreement with baseline |
| Rapidly changing frames, eviction, cancellation, retry | Receive-pool high-water mark, lingering bytes, tail latency, correct completion rate |

Hold the checkpoint, sampling configuration, concurrency and available devices constant; interleave baseline and TEPD runs. Then test separately at expanded resource budgets. Measure CPU parsing and JSON times, actual encoded frames, transfer bytes, P/D utilization, P95/P99 TTFT and TPOT, and correct completions per second satisfying both latency targets. Speed without correctness is not delivered work.

**The trade-off:** When images recur, the language backbone is large, and P memory and queues are tight, try deciding before encoding. When images rarely repeat and E and P already share fast local memory, separation may cost more. The generalizable idea is allowing one cache layer to suppress redundant computation in another, not adopting a four-pool topology for its own sake.
