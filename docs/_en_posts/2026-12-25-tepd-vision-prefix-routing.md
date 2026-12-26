---
title: "How can a serving engine skip an image before encoding it?"
date: 2026-12-25T05:34:00+08:00
summary: "Cloudflare separates tokenization, vision encoding, prefill, and decode. Cache boundaries, embedding traffic, and buffer ownership explain when skipping image computation pays off."
section: explainer
label: "Multimodal inference"
tags: [Cloudflare, DeepSeek, vLLM, Mooncake, TEPD]
demo: false
permalink: /en/2026/12/25/tepd-vision-prefix-routing/
translated_on: '2026-12-26'
source_sha256: f8daf7d322447344d88742a03292579f04b2dfa9db4abdc18b02a17a632878ed
sources:
  - title: "Cloudflare TEPD engineering report (Dec 23)"
    url: "https://blog.cloudflare.com/tepd-disaggregation/"
  - title: "vLLM #72012: EC receive-buffer reclamation (merged Dec 17)"
    url: "https://github.com/vllm-project/vllm/pull/72012"
  - title: "vLLM Ascend EPD documentation"
    url: "https://docs.vllm.ai/projects/ascend/en/latest/user_guide/feature_guide/epd_disaggregation.html"
editorial_version: v2
last_modified_at: '2026-12-26'
---

An image can be skipped before encoding once the serving engine knows which language KV is reusable. That early decision gives TEPD an advantage beyond separating the vision encoder: agents repeatedly querying a document can save substantial computation and waiting, while a stream of changing images needs its own cost model.

Cloudflare's December 23 report on DeepSeek-V4.1-Flash-1214 records production P95 time to first token (TTFT) improving from 10.31 to 4.96 seconds, about 52%, with prompt-token throughput up 24.2%. Traffic and fleet size changed during that before-and-after observation, leaving matched-hardware, matched-load effects open. The public engineering records supply all measurements, without independent reproduction here; research cutoff was December 25, 2026, 05:34 Beijing time.

## 1. Language KV can save an encoder invocation

Prefill/decode (P/D) disaggregation puts input processing and generation on separate resources; images introduce E (vision encoding), preceded by T (tokenization and input layout). Let E run before checking P's cached prefix and the service may encode an image already represented in historical KV.

Imagine successive questions about the same contract PDF. Round one includes instructions, image A, image B and question 1; round two adds the previous answer and question 2. If the model, preprocessing and position semantics are compatible, P's per-layer keys and values for the shared prefix are already available to new tokens through causal attention, saving regeneration of A and B's visual vectors. Change earlier instructions, though, and reusable image embeddings can still yield different language-backbone KV. File names, image dimensions and session IDs alone tell little about the prefix.

| Cached object | Work avoided on a hit | What it cannot replace |
| --- | --- | --- |
| Image metadata / preprocessing output | Input layout or repetitive image processing | Vision-tower matrices or language KV |
| Vision embedding | E computation | Prefill for unseen language context |
| Language KV | Backbone computation for the covered prefix, potentially all E work for an image | Backbone computation for newly admitted tokens |

The third cache's hit controls whether the second kind of computation needs to run, giving TEPD more than a four-stage pipeline.

## 2. Locate the image tokens and route before encoding

![Two execution paths through TEPD]({{ '/assets/en/tepd-vision-prefix-routing.svg' | relative_url }})

*Figure 1. Original logical diagram, not Cloudflare's physical rack layout: the upper path skips images fully covered by reusable KV; the lower path handles the others. KV loading and missing-image encoding can overlap.*

Dimensions determine Cloudflare's model's vision grid: its example is a 1024 × 768 image, a 19 × 25 grid with 475 visual features. Separators bring the position count to 496. T can send text IDs, image identities and placeholder spans to the router without computing vectors. Chained page hashes estimate each P worker's reusable prefix ahead of E. After routing, E delivers missing vision embeddings directly to the chosen P, which finishes language computation and transfers the resulting KV to D.

Take a made-up sequence with A at [100, 596) and B at [700, 1196): when H = 1024 prefix tokens are actually reusable, A is covered and B only partly. B's first-position hit cannot justify skipping the entire image; conservatively generate its required embeddings unless the vision tower has a validated slicing mechanism, and do the same when A crosses a hit/miss page boundary.

H counts continuously reusable tokens from the start rather than scattered cached pages; model, positions, page boundaries, cache scope and versions also govern validity.

## 3. Schedule against queue delay and cache locality

The P worker with the most prefix hits may already be busy. A schematic cost model of our own, separate from Cloudflare's internal formula, is:

```text
C_j = Q_j + S_j + B_remote,j / BW_eff,j
      + P_j(N_new,j, H_j)
      + E_j + B_embedding,j / BW_E→P,j
```

With Q for queue time, S fixed scheduling and allocation overhead, P remaining prefill and E unavoidable vision encoding, the expression exposes bottlenecks while allowing overlap, so its sum is only a schematic TTFT estimate. Cloudflare measured median Mooncake reads of just 8 ms in an early experiment, yet those requests took 486 ms to reach scheduling, against 11 ms for local hits—no NIC upgrade erases that wait. A later connector change starts remote reads at page allocation and reports completion directly to the scheduler. The report also puts lookup-index overhead at roughly 745 million keys per replica, around 10 GiB RAM and 5 ms P95 latency.

Even if a predicted prefix covers A, another request may evict the pages before P begins. The reported implementation retries when a stale hit leaves missing embeddings so the model never sees a placeholder in place of its real embedding. Short page retention might improve prediction reliability at the expense of competing-request capacity if retained too long. Measure retention, retries and queues alongside hit rates.

## 4. Document throughput, cache reuse and production latency use different denominators

The vendor's measurements use distinct resource and metric boundaries; the [engineering report](https://blog.cloudflare.com/tepd-disaggregation/) gives the settings.

| Setting | Result | Conditions |
| --- | --- | --- |
| MP-DocVQA, C32 | 4.2× request throughput; about 3.1× per active GPU; P90 TTFT 3.16 → 0.49 s | 512 questions, 4–6 pages each, 8 output tokens, three repeats; 99.36% prompt reuse in both |
| QuALITY, C48 | L1 58.2% → 87.3%; L3 loads as a share of all prompt tokens 33.2% → 5.0% | Shared article prefixes; P50 TTFT unchanged |
| Dec 9–10 production cutover | P95 TTFT 10.31 → 4.96 s; P99 prefill queue 4.43 → 2.20 s | TEPD share about 0.8% → 89%; traffic and resources varied |

The first row's baseline has 12 GPUs: four H200s for P and eight for D; TEPD adds four H200s for E and four CPU tokenizer replicas. Normalizing GPU count gives 4.2 × 12 / 16 = 3.15, consistent with the reported per-active-GPU result. Datacenter power and TCO require CPU consumption, idle capacity, networking and operations too.

At C32, (1,485 − 278) / 1,485 = 81.3% measures the reduction in encode count relative to PD, from 1,485 to 278, independent of how many images were submitted or visual tokens supplied.

In production cutover, L1 hits rose from 34% to 51%, and conditional L3 reuse on L1 misses from 76% to 86%. Illustratively, per 100 tokens the old L3 contribution is 66 × 0.76 = 50.16 and the new contribution 49 × 0.86 = 42.14, leaving 15.84 and 6.86 uncovered by the two layers. The estimate uses conditional percentages, ignores rounding and other cache levels, and stops short of a full production byte ledger. It illustrates how conditional hits can rise while absolute remote loading falls. The reported 92.36% skipped encodes applies to that workload; changing video frames need fresh measurement.

Separate T scaling can resolve CPU bottlenecks while adding serialization. Isolated tokenizer throughput grew from 5.25M tokens/s on one replica to 29.13M on six, each using three vCPUs. Yet million-token warm-input P50 TTFT rose from 1.01 to 1.43 seconds. One million 32-bit IDs need at least 4 MB in compact binary or about 6 MB in JSON with five decimal digits per ID and a comma, before envelopes and metadata. These are illustrative encoding sizes, with measured request bytes still unknown; serialization, memory copies and gateways may constrain long inputs before the vision tower.

## 5. Dimension E-to-P delivery by missing images

Avoid assuming undisclosed model width or vendor-specific telemetry: let each image produce M embedding rows of width d and b bytes per element, with R arrivals per second. Fraction q needs both encoding and cross-node delivery, and f independent destinations receive each complete embedding, so the one-way useful payload is:

```text
B = R × q × M × d × b × f
```

Take 100 streams at five frames/s, d=4096, BF16 (b=2) and f=1, each frame needing E delivering its whole embedding. These are illustrative shapes and throughput, with actual DeepSeek measurements unreported here.

| Rows per frame M | q | E-to-P payload | Illustrative 2× peak budget |
| --- | ---: | ---: | ---: |
| 256 | 100% | 1.049 GB/s, 8.39 Gb/s | 16.78 Gb/s |
| 256 | 10% | 0.105 GB/s, 0.84 Gb/s | 1.68 Gb/s |
| 512 | 100% | 2.097 GB/s, 16.78 Gb/s | 33.55 Gb/s |

At 500 frames/s, raw 1920 × 1080 NV12 images occupy 1.555 GB/s or 12.44 Gb/s, and 3,110,400 bytes per raw frame divided by 8,192 bytes per embedding row yields a break-even around 380 rows. Row count, width and precision determine whether embeddings outweigh pixels. Compressed video changes the threshold. Four independent full-tensor destinations would multiply traffic by four, though TP ranks may need less than a full copy each.

P-to-D KV, L3-to-P restores and E-to-P embeddings are distinct flows; sum simultaneous traffic on a shared physical NIC and measure P99. In the 256-row example, a 4 GiB receive pool with 2 MiB per image fits at most 2,048 frames with ideal packing; 500 frames/s arriving in one pool and staying an average of 0.5 seconds implies 250 frames and 500 MiB of average occupancy by Little's law, before bursts, multiple ports, fragmentation and delayed reclamation. Maximum long-session concurrency additionally depends on the separate language KV pool.

The language backbone still admits new visual tokens after moving E, with its new-token KV budget fixed unless compression, windowing or filtering separately changes. The saved work comes from redundant encoding and fewer replicated vision-tower resources on P; remaining model computation continues.

## 6. Reclaim received embeddings without invalidating active transfers

[vLLM PR #72012](https://github.com/vllm-project/vllm/pull/72012), merged December 17, addresses an ownership problem across services: image A arrives, its request times out waiting for B before engine scheduling, and embeddings can pin EC receive slots indefinitely. A contributor reported around 1.9 GB held for more than 50 minutes.

Another active request may still need A; the engine may own a scheduled object. In either case a timeout cannot justify blanket deletion. The patch tracks active consumers and releases unneeded unscheduled connector-owned objects; transfer-generation IDs ensure completion from a canceled earlier transfer cannot settle a newer transfer of the same image. CPU regression with real scheduler/worker components and mocked transport gave 43 passed, one deselected, according to the contributor. This tests lifecycle behavior, leaving GPU and network performance to separate measurements.

Track reservation, arrival before scheduling, engine ownership and final-consumer departure independently. With resource capacity governed by both arrival and release rates, stage-level observability helps expose tail latency even after encoding gets fast.

## 7. Validate Ascend transport and correctness before rollout

The [vLLM Ascend EPD documentation](https://docs.vllm.ai/projects/ascend/en/latest/user_guide/feature_guide/epd_disaggregation.html) describes EC Store paths on A2 and A3: Ascend Direct RoCE on A2, and HCCS for device-to-device E-to-PD traffic in supported A3 HCCS domains with FabricMem access to Store host memory, or operational RoCE. **For A5/Atlas 950, the document explicitly leaves this EC Store integration untested or unadapted.** Other A5 Mooncake or P/D support leaves that path unresolved. The traffic model estimates capacity and A5 performance still needs measurement.

Suggested tests at constant resources:

| Workload | Main checks |
| --- | --- |
| First upload, cold history | Whether E-to-P transport and queues offset disaggregation gains |
| Repeated multimodal prefixes | Encodes per correct result, new backbone tokens, L1/L3 bytes |
| Identical images with changed prefixes; partially covered images | Incorrect skips and answer agreement with baseline |
| Rapidly changing frames, eviction, cancellation, retry | Receive-pool high-water mark, lingering bytes, tail latency, correct completion rate |

Fix checkpoint, sampling configuration, concurrency and available devices, interleave baseline and TEPD, and test expanded resource budgets separately. Track CPU parsing and JSON times, actual encoded frames, transfer bytes, P/D utilization, P95/P99 TTFT and TPOT, plus correct completions per second within both latency targets. Validate correctness before counting performance improvements.

Try routing before encoding when images recur, the language backbone is large and P's memory and queues are tight. Where images rarely recur and E and P already share fast local memory, separation may increase cost. A four-pool topology is optional; the transferable idea is suppressing redundant computation by letting cache layers inform one another.
