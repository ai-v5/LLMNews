---
title: "The inference graph is running. Why is the first layer still waiting?"
permalink: /en/2026/11/15/swa-first-consumer-priority/
date: 2026-11-15T05:30:00+08:00
summary: "vLLM-Ascend #21896 moves two dependencies of first-layer sliding-window attention to the front of the auxiliary stream, cutting single-concurrency TPOT by another 1.35% over phase ordering. The local first-layer event moves up by 488 microseconds, while the full-step gain is much smaller."
last_modified_at: "2026-12-22"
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
translated_on: "2026-12-22"
source_sha256: "9b91422e49d57043d9ce89d8031e88fad7cb382dbca096533faa2baa82d191bc"
---

Keeping an auxiliary stream busy buys you nothing if the two small tasks the graph consumes first are still stuck at the back of the queue—the main stream ends up waiting anyway. That ordering bug is what vLLM-Ascend [#21896](https://github.com/vllm-project/vllm-ascend/pull/21896) (revision `46d97647`), opened at 03:32 Beijing time on November 15, fixes. In the author's eight-card A3 comparison, moving those two dependencies to the front cuts single-concurrency TPOT by another 1.35% on top of phase ordering. Getting producers onto the auxiliary stream is only half the job; which task runs first decides whether the main stream stalls. The proposal is still under review and unmerged.

## Why does work still queue on an auxiliary stream?

Every decode step has to prepare attention metadata: which historical positions the sliding window reads, and which cache slot holds the current token's K/V. On DeepSeek-V4.1-Flash's non-packed-cache path, that data used to be prepared before the target full graph replayed. Moving the producers onto the target graph's auxiliary stream let the main stream kick off first-layer projections in parallel, yet left the execution order inside the auxiliary stream unaligned with consumer order.

Phase ordering runs a batch of `PREPARE` tasks before getting to attention metadata and other work. The first layer's ordinary sliding-window metadata only needs query positions, sequence lengths and window bounds that are already ready; it has no dependency on that compressed-cache preparation. The first-layer KV write also has its own slot mapping. That leaves two chains stalled: move sliding-window metadata forward by itself and the KV write still waits; move only the slot forward and attention can still stall on metadata. Both have to move up before the first layer can proceed.

## Reorder submission, keep every sync

#21896 makes a minimal change: the auxiliary stream submits input-ready SWA metadata first, submits the SWA slot actually consumed by the first target layer immediately after, and then falls back to the existing phase rules for ordinary tasks. When the earliest target layer does not use SWA, the scheduler leaves it alone rather than jumping ahead with sliding-window work; the draft path stays outside the reorder as well.

Think of it as two independent release gates: a ready slot unlocks the KV write, and ready window metadata plus a finished KV write unlock attention. Existing wait events recorded by phase and cache group stay intact. The C2 compressed path still waits for its slot and compressed length, and buffer reuse remains guarded by the original events. Arithmetic work is unchanged; the win comes from trimming consumer queue time on the critical path. Automatic enablement covers native non-packed cache, `FULL_DECODE_ONLY` and `PCP=DCP=1`. Prefill and other cache layouts need separate validation. [Implementation and tests](https://github.com/vllm-project/vllm-ascend/pull/21896)

## Which number matters, 488 microseconds or 1.35%?

| Comparison | Author measurement | Engineering takeaway |
| --- | --- | --- |
| Before-graph preparation → proposal, C1 | TPOT 12.3748 → 11.9083 ms, down 3.77% | Combined gain from moving work into the graph and prioritizing it |
| Phase-ordered auxiliary stream → proposal, C1 | TPOT 12.0492 → 11.8867 ms, down 1.35% | Closer to the net gain from changing scheduling order alone |
| Separate first-layer trace, phase ordering → proposal | First post-attention `HcPost` started 488.04 µs earlier | Local event lead time; full-step end time is set by a longer dependency chain |

Do not add or subtract the first two rows directly—they use different baselines: one compares against before-graph preparation, the other against a phase-ordered auxiliary stream already inside the graph. Isolating a single change requires running separate controls under matching settings.

The 488.04 µs trace figure is also easy to overread. It shows that the first post-attention `HcPost` started earlier, confirming the first-layer stall cleared. What actually finishes a decode step, though, is the longest chain in the graph. Once a local wait disappears, the tail or another branch can still pin the end time in place.

At higher concurrency, relative to before-graph preparation, the author reports TPOT drops of 3.47% at C4 and 2.96% at C8—slightly lower than the 3.77% at C1—with matching output tokens across paired samples. The runs used fixed prompts, greedy generation and deterministic HCCL. [Original comparisons](https://github.com/vllm-project/vllm-ascend/pull/21896)

## How I would inspect the graph for this

In a performance investigation, I would start at the first real consumer in the graph and trace event edges back to its producers. When the first layer stalls, record two numbers: how much earlier the consumer fires, and how much earlier the whole step ends. Split "move into the graph" and "change the order" into separate comparisons under the same config, and check event reuse, empty-token cases, draft isolation and different first-layer types along the way. That is how you tell time genuinely saved from waiting pushed somewhere else.

As for #21896 itself, revision `46d97647` remains unmerged. Its [upstream E2E run](https://github.com/vllm-project/vllm-ascend/actions/runs/43632639357) passed both CPU unit-test suites, but device jobs were skipped for lack of a maintainer label, leaving the overall gate failed. Right now the device-side performance numbers come from the author's control runs; upstream CI has not executed on devices yet.
