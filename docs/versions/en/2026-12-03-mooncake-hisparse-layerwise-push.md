---
title: "The prefill cache hit. Why does decode still need the KV?"
date: 2026-12-03T05:35:00+08:00
summary: "A look at Mooncake V2 layerwise Push in vLLM-Ascend: what each cache saves, where the KV goes, and what the reported 86.3% reduction measures."
section: explainer
label: "Inference systems"
tags: [vLLM, Mooncake, HiSparse, KV Cache]
demo: false
permalink: /en/2026/12/03/mooncake-hisparse-layerwise-push/v1/
translated_on: "2026-12-03"
source_sha256: 6c17d818cb766a549854c355e1d6627719a43f62c1a0e81df1918c67c6e596e2
sources:
  - title: "Mooncake V2 layerwise Push: PR and test report"
    url: "https://github.com/vllm-project/vllm-ascend/pull/23495"
  - title: "Merged implementation"
    url: "https://github.com/vllm-project/vllm-ascend/commit/438c1fe1ea00cb6279a522340149aa265c12ce55"
  - title: "HiSparse guide at the merged commit"
    url: "https://github.com/vllm-project/vllm-ascend/blob/438c1fe1ea00cb6279a522340149aa265c12ce55/docs/source/user_guide/feature_guide/hisparse.md"
  - title: "Separate Host RDMA bulk Pull PR"
    url: "https://github.com/vllm-project/vllm-ascend/pull/23446"
layout: post
lang: en
version_of: /en/2026/12/03/mooncake-hisparse-layerwise-push/
alternate: /2026/12/03/mooncake-hisparse-layerwise-push/v1/
---

In one batch, prefill recovered KV for **2,048 tokens** from its cache. Decode still received KV for **2,372 token positions**, just as in a cold run. The count dropped to **324** only when decode also had those prefixes locally. That is the most revealing result in the [Mooncake V2 layerwise Push change](https://github.com/vllm-project/vllm-ascend/pull/23495), merged into vLLM-Ascend on December 2.

A prefill hit saves **recomputation**. A decode hit can save **data on this prefill-to-decode handoff**. Mixing the two makes it easy to overestimate how much network capacity you can save.

*Sources checked through December 3, 2026, 05:35 Beijing time. The discussion distinguishes merged code, contributor-reported tests, and engineering inferences.*

## Where the KV comes from and where it goes

In disaggregated serving, prefill (P) reads the prompt and prepares its KV, and decode (D) takes over to generate. A cache entry on P does not imply D holds a usable copy. On this Mooncake V2 Push path, D prepares the destination addresses first, and P initiates writes as layers become ready.

![Layerwise Push: D advertises host and device destinations; P assembles valid prefix and suffix rows, waits for WRITE completion, then sends DONE]({{ '/assets/en/mooncake-hisparse-push-flow.svg' | relative_url }})

1. **D advertises destinations.** HiSparse Decode places Main KV in its host-side Host Source pool and the Indexer on the device. The latter helps sparse attention find candidate positions and is distinct from the Main KV that attention reads. If TP ranks share a host pool, only rank 0 advertises the shared Main KV destination. This does not imply that rank 0 receives all Indexer data.
2. **P prepares each layer.** AscendStore restores prefix rows while computation fills in the new suffix. Layerwise Push turns the valid rows D still needs into WRITE descriptors. Even if a prefix comes from P’s cache rather than its compute cores, P still needs to send it when D does not have it.
3. **Wait for WRITE completion before reusing the buffer.** If a source slot is recycled too early, the next layer may overwrite data still in flight. P gates source-slot reuse on completion and sends Mooncake DONE after the handoff to release D. Issuing writes layer by layer creates an opportunity for overlap. Real overlap depends on dependencies and queuing and cannot be read off the diagram.

The [merged implementation](https://github.com/vllm-project/vllm-ascend/commit/438c1fe1ea00cb6279a522340149aa265c12ce55) also coalesces ranges into larger WRITEs: source and destination must both be contiguous within the same request. Matching descending page runs are supported. Partial end pages contribute valid rows only; gaps and padding break a range. Indexer keys and scales can be registered separately or packed. **Coalescing reduces the number of descriptors. Decode prefix hits reduce the data to send.** Measure them separately.

## Why didn’t the 2,048 hits save a handoff?

In this test, **the KV positions P sends = all positions D needs minus those D can reuse locally**. P’s local hit count determines how many rows it reads back rather than recomputes, not directly how many rows D still needs.

| Eight requests per phase | P external prefix hits (tokens) | D local prefix hits (tokens) | KV received by D (token positions) |
| --- | ---: | ---: | ---: |
| Both cold | 0 | 0 | 2,372 |
| P warm, D cold | 2,048 | 0 | 2,372 |
| P warm, D warm | 2,048 | 2,048 | 324 |

The third phase received 86.3% fewer **KV token positions** than the first: `(2,372 − 324) / 2,372 = 86.3%`. This is a count for the tested requests, not a production hit rate or a measured reduction in wire bytes, bandwidth, or time to first token. To estimate link cost, account for valid bytes by layer and component, plus protocol overhead and queuing. The position ratio is a useful approximation for the payload ratio only if layout, precision, and other conditions stay the same.

This also changes scheduling. Subject to load balance, routing requests with a long shared prefix to a D replica that already has it can save a handoff. A hot replica can queue long enough to erase that gain. A production comparison should track **P recomputation tokens, D local hits, P-to-D payload and wire bytes, WRITE descriptors, wait time, TTFT, and TPOT**, and inspect p50 and p99 separately.

## What was validated, and what is still missing?

- **Hardware correctness:** The PR reports a pre-merge feature-patch run on one 950PR node with two NPUs, TP1 on P and D, MemFabric `device_urma`, an eight-layer DeepSeek-V3.2 configuration, BF16 KV, and dummy weights. It was not a quality or speed test of the full DeepSeek-V3.2 model. All 1,280 generated token IDs from 160 requests matched a standalone greedy HiSparse Decode reference. Prompts ranged from 129 to 449 tokens, with eight generated tokens per request.
- **Address planning:** Later CPU tests cover partial pages, contiguous and fragmented pages, destination padding, and related cases. Sentinel checks verify that bytes outside the intended destination ranges stay unchanged. That validates parts of the address coalescing logic, not hardware throughput.
- **Deployment conditions:** The [guide at the merged commit](https://github.com/vllm-project/vllm-ascend/blob/438c1fe1ea00cb6279a522340149aa265c12ce55/docs/source/user_guide/feature_guide/hisparse.md) uses AscendStore plus Mooncake V2 on P, and HiSparse plus Mooncake V2 on D. Enable the layerwise MemFabric path on both sides and eager Host mirroring on D. P and D require matching TP and PP=PCP=DCP=1 on both ends. The public result does not yet answer questions about real weights, cross-node execution, A3, or end-to-end throughput.

One set of numbers is easy to misread. The separate [open #23446 PR](https://github.com/vllm-project/vllm-ascend/pull/23446) records an archived two-node, 560K-input/8K-output, C32 capacity comparison for **Host RDMA bulk Pull**. Both arms used the same transport and had zero D-local hits. Enabling HiSparse took peak active D requests from 16 to 32 and aggregate output from 589 to 900.94 tok/s. Mean TTFT fell from 115.69 to 28.98 s while mean TPOT rose from 26.2 to 31.5 ms. That illustrates higher Decode capacity and reduced queuing. It is not a benchmark of layerwise Push or the speedup from transferring less KV.

**Start by locating the bottleneck.** If D is queuing, look at capacity and concurrency first. If P recomputation is costly, look at P prefix reuse. If the P/D link is tight, measure what D can reuse before testing whether WRITE coalescing and layerwise overlap improve the link in practice. Those are three different levers.
