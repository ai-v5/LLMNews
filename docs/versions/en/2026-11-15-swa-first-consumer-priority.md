---
title: "The inference graph is running. Why is the first layer still waiting?"
permalink: /en/2026/11/15/swa-first-consumer-priority/v1/
date: 2026-11-15T05:30:00+08:00
summary: "A vLLM-Ascend proposal moves two dependencies of first-layer sliding-window attention to the front of an auxiliary stream. Its controls explain why moving a local event forward by 488 microseconds does not save 488 microseconds per token."
section: explainer
label: "Inference systems"
tags: [vLLM, Ascend, DeepSeek, graph execution, performance analysis]
demo: false
sources:
  - title: "vLLM-Ascend #21896: implementation, controls and trace"
    url: "https://github.com/vllm-project/vllm-ascend/pull/21896"
  - title: "vLLM-Ascend #21172: phase-ordered auxiliary stream"
    url: "https://github.com/vllm-project/vllm-ascend/pull/21172"
  - title: "End-to-end checks for the reviewed revision of #21896"
    url: "https://github.com/vllm-project/vllm-ascend/actions/runs/43632639357"
translated_on: "2026-12-03"
source_sha256: 7ebabedc7de9dd4a1793b7c6e54fbf697522593c8a98c6f347ec0fe9daa86958
layout: post
lang: en
version_of: /en/2026/11/15/swa-first-consumer-priority/
alternate: /2026/11/15/swa-first-consumer-priority/v1/
---

vLLM-Ascend published [#21896](https://github.com/vllm-project/vllm-ascend/pull/21896) at **03:32 Beijing time on November 15**. **Keeping an auxiliary stream busy does little for the main stream if the two small tasks that the graph consumes first are still at the back of the queue.** In the author's eight-card A3 comparison, moving those tasks forward reduced time per output token (TPOT) at concurrency one by a further **1.35%** relative to phase ordering. The upstream proposal was still under review.

We checked material published over the preceding 24 hours through **05:30 Beijing time on November 15, 2026**. The revision examined was `46d97647`. Performance figures come from the author and were not independently reproduced.

## Why does work still queue on an auxiliary stream?

Each decode step needs attention metadata, including the history positions visible to the sliding window and the cache slot for the current token's K/V. DeepSeek-V4.1-Flash previously prepared these inputs before replaying the target full graph on its non-packed-cache path. Once the producers enter the target graph's auxiliary stream, the main stream can start first-layer projections in parallel. That still leaves the execution order on the auxiliary stream open.

Phase ordering queues a series of `PREPARE` tasks before attention metadata and other work. The first layer's ordinary sliding-window metadata only needs ready query positions, sequence lengths and window bounds. It has no dependency on that compressed-cache preparation. The first-layer KV write has its own slot mapping. **Moving only sliding-window metadata leaves the KV write waiting. Moving only the slot can leave attention waiting for metadata.**

## Changing submission order while preserving synchronization

The proposal submits SWA metadata as soon as its inputs are ready, then submits the SWA slot actually consumed by the first target layer. Ordinary tasks follow the existing phase rules. If the earliest target layer does not use SWA, scheduling respects that layer. The draft path is outside the reorder.

There are two independent conditions. **Writing KV requires a ready slot. Attention requires both ready window metadata and a completed KV write.** The implementation still records wait events by phase and cache group. C2 compression waits for its slot and compressed length, and buffer reuse follows the existing events. The reduction comes from time consumers spend queuing on the critical path. Automatic enablement covers native non-packed cache, `FULL_DECODE_ONLY` and `PCP=DCP=1`. Prefill and other layouts require separate evidence. [Implementation and tests](https://github.com/vllm-project/vllm-ascend/pull/21896)

## Which number matters, 488 microseconds or 1.35%?

| Comparison | Author measurement | What it measures |
| --- | --- | --- |
| Before-graph preparation → proposal, C1 | TPOT 12.3748 → 11.9083 ms, down 3.77% | Combined effect of moving work into the graph and prioritizing it |
| Phase-ordered auxiliary stream → proposal, C1 | TPOT 12.0492 → 11.8867 ms, down 1.35% | Closer to the net benefit of changing scheduling order alone |
| Separate first-layer trace, phase ordering → proposal | First post-attention `HcPost` started 488.04 µs earlier | A local event moved forward within the step |

The first two comparisons use different controls. **Neither adding nor directly subtracting them isolates the benefit of one change.** A trace locates one event. A longer dependency chain governs step completion, and the tail or another branch may still set the finish time after a local wait disappears. Relative to preparation before the graph, the author reported TPOT reductions of 3.47%/2.96% at C4/C8 and matching output tokens for paired samples. Tests used fixed prompts, greedy generation and deterministic HCCL. They cover a limited workload and accuracy check. [Original comparisons](https://github.com/vllm-project/vllm-ascend/pull/21896)

## How to apply this in a performance investigation

Locate the **first actual consumer** in the graph and follow event edges back to its producers. When the first layer stalls, record how much earlier the consumer runs and how much earlier the step ends. Compare moving work into the graph and changing its order separately under matching settings. Check event reuse, empty-token cases, draft isolation and different first-layer types. This distinguishes elapsed time saved from time moved elsewhere.

At the time of review, #21896 remained unmerged. Two CPU unit-test suites passed in the [upstream end-to-end checks](https://github.com/vllm-project/vllm-ascend/actions/runs/43632639357). Device jobs were skipped because a required maintainer label was missing, and the overall gate did not pass. The author's device experiments and upstream CI provide separate evidence.
