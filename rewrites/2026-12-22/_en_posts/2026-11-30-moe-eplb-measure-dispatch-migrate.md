---
layout: post
permalink: /en/2026/11/30/moe-eplb-measure-dispatch-migrate/
title: "MoE Inference Load Balancing: Which Layer to Measure, Where to Dispatch, and When to Move Weights"
date: 2026-11-30T04:40:00+08:00
last_modified_at: "2026-12-22"
summary: "EPLB breaks down into three independent controls: per-layer measurement, dispatch across existing replicas, and weight rearrangement. Public MI355X and Ascend experiments show why flatter load does not always mean higher throughput."
section: weekly
label: "Inference systems"
tags: [MoE, EPLB, SGLang, vLLM, Ascend, ROCm]
demo: false
sources:
  - title: "vLLM #70343: Decide whether synchronous EPLB updates are worthwhile by layer"
    url: "https://github.com/vllm-project/vllm/pull/70343"
  - title: "vLLM #70258: Dynamic EPLB for ROCm AITER MegaMoE"
    url: "https://github.com/vllm-project/vllm/pull/70258"
  - title: "SGLang #50975: Linear-programming dispatch on Ascend"
    url: "https://github.com/sgl-project/sglang/pull/50975"
  - title: "SGLang #49701: Move physical expert weights in place on Ascend"
    url: "https://github.com/sgl-project/sglang/pull/49701"
  - title: "SGLang #53290: Measured check intervals and online trials (proposal)"
    url: "https://github.com/sgl-project/sglang/pull/53290"
translated_on: "2026-12-22"
source_sha256: "c07c5ce9ac9a836615e33dd488dcbbad65cb12572feab7ba3941efb399e959cf"
---

Two GPUs can each process 16 expert assignments in total and still wait on a straggler at every single layer. My takeaway is straightforward: **start with per-layer observation and a fixed layout, then evaluate whether replica dispatch pays for its extra communication; enable online weight migration only when hotspot drift repeats with enough steps to pay back the move.**

Changes merged in vLLM and SGLang on November 29 separate EPLB into three distinct operations with very different timescales, costs, and payoffs: measure the real bottleneck, spread load across existing replicas, and rearrange physical weights.

![Data flow for three operations: from layer load to bottleneck measurement, from logical ID to existing replica, and from historical counts to a new weight layout]({{ '/assets/en/eplb-measure-dispatch-move.svg' | relative_url }})

[Open the diagram]({{ '/assets/en/eplb-measure-dispatch-move.svg' | relative_url }}). The numbers illustrate the mechanisms.

## 1. Which layer to measure: total route counts average away stragglers

Suppose two layers each make 16 expert assignments. In layer 1, the two GPUs handle 12 and 4; in layer 2, that flips to 4 and 12. The old metric sums per card across layers first, giving 16 and 16, and a max/mean of 1.0—looks balanced on paper.

In actual execution, GPU 0 stalls layer 1 and GPU 1 stalls layer 2. As long as each assignment costs roughly the same and layers run serially, the critical path scales with 12+12, noticeably longer than the 16 implied by the summed count.

[vLLM #70343](https://github.com/vllm-project/vllm/pull/70343) changes the metric to:

`Σ(assignments on busiest rank per layer) / Σ(mean assignments per rank per layer)`

On the example above, that gives `(12+12)/(8+8) = 1.5`. Equivalently, it computes each layer's max/mean weighted by that layer's mean route count, giving bigger layers more weight.

This ratio works well for screening candidate layouts. In end-to-end latency, the real cost of an assignment still shifts with per-layer GEMM shapes, cross-domain traffic, deduplication, shared experts, padding, and compute/communication overlap—two GPUs with identical token counts still stall if one has to cross nodes over All-to-All.

The change lands on the ROCm synchronous rearrangement gate, keeping the existing 5% improvement threshold; the asynchronous path stays untouched. In two interleaved test rounds on 8×MI355X with Qwen3-30B-A3B, gating flipped behavior: the old code skipped every update after the first move, while the new code moved twice more, lifting observed balancedness from roughly 0.76 to 0.80 across both rounds. The PR also includes a DeepSeek replay estimate.

## 2. Where to dispatch: keep the logical expert, pick a physical replica

Follow one token: from activations `X[T,D]`, the router selects `[T,k]` logical expert IDs and their combine weights. Suppose it picks E7, and the current map holds identical-weight replicas of E7 at R0:S2 and R1:S4. The runtime sends that activation straight to R1:S4, executes the expert, returns the output to the originating rank, and combines it with the original weight. Only the execution slot changes; the logical expert stays E7, and no weights move.

[SGLang #50975](https://github.com/sgl-project/sglang/pull/50975) adds linear-programming (LP) dispatch at this layer on Ascend:

1. Count logical experts from the current batch's routed IDs.
2. All-reduce those counts across all EP ranks on a separate communication group, with empty ranks contributing zero.
3. From the existing physical map, the solver outputs selection probabilities across available replicas, samples physical slots, and dispatches.

Take an example: demand is 12 for E7 and 4 for E8; E8 lives only on R0, while E7 lives on both ranks. Sending 4 of E7's assignments to R0 and 8 to R1 sets the expected split to 8:8. At small batch sizes, probability sampling fluctuates and misses exact 4/8 splits, which is why actual rank tail needs its own metric. When replicas are missing or sit in the wrong topology domain, the solver works strictly within the existing map.

The PR's public benchmark runs DeepSeek-Coder-V2-Lite (4K input, TP8, 16 redundant experts) against its existing dynamic dispatch:

- Mean/max rank token count ratio: 0.91 → 0.97
- TTFT: 201 → 196 ms

This sample confirms the path works, though the performance section leaves out both the specific NPU model and the repeat count. In production, instrument per-layer counting, LP solving, and A2A separately; in small decode batches those three overheads stand out.

## 3. When to move weights: switch traffic only after target slots are ready

Online weight migration runs in a slow control loop: read route counts from the previous window, compute a candidate layout, and act once the gate clears. During a move, preserve the source weights, swap physical weights along with their quantization metadata, and align the map with physical contents at a safe boundary before subsequent tokens switch to the new table. The kernel pointer stays intact; switching always waits until the destination slots hold finished weights.

Loading a frozen layout at startup is a separate path suited for steady traffic, leaving online hotspot drift untouched. For context, see [earlier coverage of Ascend startup layouts]({{ '/en/2026/11/29/ai-daily-kv-lease-eplb-verify/' | relative_url }}).

Two recent PRs implement platform-specific migration paths:

- [vLLM AITER MegaMoE #70258](https://github.com/vllm-project/vllm/pull/70258): copies weights into existing expert-major storage over communication, keeping weight addresses stable for graph replay.
- [SGLang Ascend #49701](https://github.com/sgl-project/sglang/pull/49701): treats each expert as a contiguous byte span covering all physical storage, including NZ padding, removing the intermediate full-layer NZ→ND→NZ conversion; source and receive scratch buffers are still required.

In the AITER experiment (DeepSeek-V4.1-Flash, 8×MI355X DEP8, AgentX C512, incorporating the gate revision above), relative to EPLB off:

- `R=0`: +4.6% per-GPU throughput, +5.2% `1/p90 ITL`
- `R=8`: +2.0% per-GPU throughput, +6.4% `1/p90 ITL`

Here `R` counts redundant physical slots; `R=0` still permits reordering existing experts. Adding 8 redundant slots raised the `1/p90 ITL` gain by 1.2 percentage points while narrowing the per-GPU throughput gain by 2.6 percentage points. Each arm ran once for 1,200 seconds; both enabled arms ran 10 checks and 4 actual moves, taking 0.3–1 second per move.

Keep three measurement boundaries separate when reading those numbers: the per-GPU throughput here follows that run's reported metric, distinct from pure output throughput; a separate test that never moved weights saw EPLB buffers reduce KV pool capacity by 8%, which sits outside the AgentX latency run; and another submission changes both the static layout and the kernel at once, requiring an isolated control.

## 4. Checking too often slows you down: fixed-interval runs on 950DT

[SGLang #53290](https://github.com/sgl-project/sglang/pull/53290) remains a proposal. It runs three fixed-interval trials of DeepSeek-V4.1-Flash colocated on 8×950DT (C32, the same 384 requests), checking every 64, 128, and 64 target forwards in order:

| Metric | Every 64 steps (run 1) | Every 128 steps | Every 64 steps (repeat) |
| --- | ---: | ---: | ---: |
| Output throughput (tok/s) | 569.6 | 661.7 | 547.1 |
| Check count | 47 | 23 | 49 |
| Total check time (s) | 75.0 | 35.8 | 77.9 |
| Avg time per check (s, rough division) | ~1.60 | ~1.56 | ~1.59 |
| Avg accepted length | ~3.26 | ~3.26 | ~3.26 |

Per-check duration barely budged; halving total check time came from cutting the check **count** in half. The middle arm beat the first by 16.2%, while average accepted length held steady around 3.26 across all three runs. Still, the two 64-step runs differed by 22.5 tok/s on their own (569.6 vs. 547.1), so pinning down how much speedup came strictly from fewer checks takes multiple interleaved repeats.

Automatic online interval selection is a separate experiment in the proposal: it searches later traffic for comparable batch shapes, folds checking and migration costs into the tally, watches tail latency, and rolls back if things regress. In an independent mixed-request trial, it gathered only 68/256 matched samples—short of the 192 required—and stayed on the original interval. The longer interval stuck only in a smaller, steadier trial.

The 16.2% gain comes from fixed-interval colocated serving; the automatic mode kept the longer interval only in the steadier small trial, and P/D disaggregation is a separate deployment topology. Target forwards count batches, and the work per forward shifts with batch size, prefill chunk, and speculative verification shape.

## 5. How to decide before flipping it on

I would run these three checks before deciding whether EPLB pays for itself:

1. **Compare dispatch on a fixed layout.** Lock weights, physical slots, arrival trace, and KV resources, then compare existing dispatch against replica dispatch. Record per-layer rank assignments, actual expert kernel time and A2A time on the slowest rank, plus LP overhead.
2. **Compare rearrangement with dispatch fixed.** Replay the same request trace across a frozen layout, fixed-period checks, and gated checks. Time empty checks, actual moves, and the first run after each move separately, counting only exposed critical-path time that fails to overlap. The break-even math is direct: before the next traffic shift, cumulative per-step savings must beat exposed checking and migration overhead. As a quick ballpark, a 300 ms exposed move saving 0.5 ms per step needs roughly 600 steps just to break even—before empty checks, memory, and tail impact.
3. **Make the call on user-facing metrics.** Pull P50/P95/P99 TTFT, ITL, TPOT, completion rate, SLO goodput, effective KV slots, and preemption together, replaying prefill, decode, and mixed spikes separately. Run two resource controls: fixed KV slots to isolate scheduling gains, then a fixed total HBM budget to check whether redundant experts displacing KV still come out ahead. For MoE RL, keep saving logical expert IDs on the training side, separate from runtime physical slots.

For rollout order, start with per-layer observation and a fixed layout, then price out the extra communication for replica dispatch. Turn on online migration once hotspot drift reproduces reliably and the payback window is long enough. The biggest engineering risk is making one load ratio look good by surrendering KV capacity that long requests actually need.
