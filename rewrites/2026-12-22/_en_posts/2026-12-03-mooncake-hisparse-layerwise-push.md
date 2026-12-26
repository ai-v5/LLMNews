---
title: "Prefill hit its cache. Why does decode still receive the KV?"
date: 2026-12-03T05:35:00+08:00
summary: "Breaking down Mooncake V2 layerwise Push in vLLM-Ascend: what each cache saves, where the data lands, and where that 86.3% drop comes from."
last_modified_at: "2026-12-22"
section: explainer
label: "Inference systems"
tags: [vLLM, Mooncake, HiSparse, KV Cache]
demo: false
permalink: /en/2026/12/03/mooncake-hisparse-layerwise-push/
translated_on: "2026-12-22"
source_sha256: "d5d22bccc590f44031931ccf5b911387af1420f639702b3eea2ab0b0944fe666"
sources:
  - title: "Mooncake V2 layerwise Push: PR and test report"
    url: "https://github.com/vllm-project/vllm-ascend/pull/23495"
  - title: "Merged implementation"
    url: "https://github.com/vllm-project/vllm-ascend/commit/438c1fe1ea00cb6279a522340149aa265c12ce55"
  - title: "HiSparse guide at the merged commit"
    url: "https://github.com/vllm-project/vllm-ascend/blob/438c1fe1ea00cb6279a522340149aa265c12ce55/docs/source/user_guide/feature_guide/hisparse.md"
  - title: "Separate Host RDMA bulk Pull PR"
    url: "https://github.com/vllm-project/vllm-ascend/pull/23446"
---

A prefill (P) cache hit saves recomputation. A decode (D) cache hit saves traffic on the P-to-D handoff. Conflate the two, and interconnect capacity planning easily overstates how much bandwidth you can save.

The [Mooncake V2 layerwise Push change](https://github.com/vllm-project/vllm-ascend/pull/23495) merged into vLLM-Ascend on December 2 illustrates this cleanly. In one batch, P recovered KV for 2,048 tokens from cache, yet D still received KV for 2,372 token positions, the same as a cold run. Received KV dropped to 324 only once D hit those same prefixes locally.

## Where the KV comes from and where it goes

Under P/D disaggregation, P reads the prompt and builds KV, then D takes over to generate. Caching KV on P still leaves D without a ready copy. On this Mooncake V2 Push path, D sets up destination addresses first, and P actively writes into them as each layer finishes.

![Layerwise Push: D advertises Host Source and device Indexer destinations; P assembles valid prefix and suffix rows, waits for WRITE completion, then sends DONE]({{ '/assets/en/mooncake-hisparse-push-flow.svg' | relative_url }})

1. **D advertises destinations first.** HiSparse Decode places the Main KV destination in its host-side Host Source pool and the Indexer destination on the device. The Indexer finds candidate historical positions for sparse attention and travels separately from the Main KV that attention reads. When multiple TP ranks share a Host pool, only rank 0 advertises the shared Main KV destination; Indexer data does not all go through rank 0.
2. **P stages each layer.** AscendStore restores hit prefix rows, compute fills in the new suffix, and layerwise Push packs the valid rows D still lacks into WRITE descriptors. Even when P reads a prefix from cache, P still has to send it if D lacks a copy.
3. **Wait for WRITE completion before reusing the buffer.** Recycle a source slot early and the next layer may overwrite data still in flight. P gates source-slot reuse on completion signals and sends Mooncake DONE after the handoff finishes to release D. Layerwise submission opens room to overlap communication with later work; actual overlap depends on dependencies and queuing and has to be measured on hardware.

The [merged implementation](https://github.com/vllm-project/vllm-ascend/commit/438c1fe1ea00cb6279a522340149aa265c12ce55) also coalesces safely mergeable ranges into long WRITEs: source and destination must both be contiguous within the same request, and matching descending page runs are supported too. Partial leading and trailing pages write valid rows only; page gaps and alignment padding break the run. Indexer keys and scales can be registered separately or packed. Keep two accounts separate: WRITE coalescing cuts descriptor count, while D prefix hits cut transferred data. Measure both wins separately.

## Why 2,048 hits did not save a handoff

The accounting in this test is clear: **KV handed off by P = all positions D needs − positions D can reuse locally**. P's hit count decides whether those rows are read from cache or recomputed, not how many positions D is still missing.

| Eight requests per phase | P external prefix hits (tokens) | D local prefix hits (tokens) | KV received by D (token positions) |
| --- | ---: | ---: | ---: |
| Both cold | 0 | 0 | 2,372 |
| P warm, D cold | 2,048 | 0 | 2,372 |
| P warm, D warm | 2,048 | 2,048 | 324 |

Phase three received 86.3% fewer KV token positions than phase one (`(2,372 − 324) / 2,372 = 86.3%`). That ratio counts token positions for this batch of test requests. Real link cost has to be tallied from valid bytes per layer and component, plus protocol overhead and queuing time; the position ratio approximates the payload ratio only while layout, precision, and other conditions stay unchanged.

Scheduling has to follow suit. Subject to load balance, I would route requests sharing a long prefix to a D replica that already holds it to save the handoff, while watching hot-replica queuing so a long queue does not eat the transfer savings. For a production comparison, track P recomputed tokens, D local hits, P-to-D payload and wire bytes, WRITE descriptors, wait time, TTFT, and TPOT together, splitting out p50 and p99.

## What has been verified, and what is still missing

- **Hardware correctness:** The PR reports a pre-merge feature patch run on one 950PR machine with two NPUs, TP1 P/D, and MemFabric `device_urma`, using an eight-layer DeepSeek-V3.2 configuration, BF16 KV, and dummy test weights. Across 160 requests (129–449 prompt tokens, 8 generated tokens each), all 1,280 generated token IDs matched a standalone greedy HiSparse Decode reference. That verifies output alignment on a small config with dummy weights; full DeepSeek-V3.2 quality and performance remain untested.
- **Address planning:** Later CPU verification covers partial pages, contiguous and fragmented pages, and destination padding, using sentinel values to confirm untouched positions stay intact. It validates the address-coalescing logic itself; hardware throughput needs on-device testing.
- **Enablement conditions:** Per the [HiSparse guide at the merged commit](https://github.com/vllm-project/vllm-ascend/blob/438c1fe1ea00cb6279a522340149aa265c12ce55/docs/source/user_guide/feature_guide/hisparse.md), P pairs AscendStore with Mooncake V2, D pairs HiSparse with Mooncake V2, both enable the layerwise MemFabric path, and D enables eager Host mirroring. P and D require matching TP, with `PP=PCP=DCP=1` on both ends. Real weights, cross-node runs, A3, and end-to-end throughput still have no public results.

One set of numbers is easy to misread. The still-open [PR #23446](https://github.com/vllm-project/vllm-ascend/pull/23446) logs an archived two-node, 560K-input / 8K-output, C32 capacity comparison for Host RDMA bulk Pull. Both arms used the same transport with zero D-local hits. Enabling HiSparse lifted peak active D requests from 16 to 32 and output throughput from 589 to 900.94 tok/s, and cut mean TTFT from 115.69 s to 28.98 s, at the cost of mean TPOT rising from 26.2 ms to 31.5 ms. Those numbers reflect higher Decode capacity and shorter queuing—separate from layerwise Push or reducing P-to-D handoff volume.

Before deploying, pin down the bottleneck. Three knobs solve three different problems: if D is queuing, look at capacity and concurrency; if P is spending heavily on recomputation, fix P prefix reuse; if the P/D link is tight, measure how much D can reuse locally first, then test whether WRITE coalescing and layerwise overlap actually make the link faster.
