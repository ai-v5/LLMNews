---
layout: post
permalink: /en/2026/11/30/moe-eplb-measure-dispatch-migrate/v1/
title: "Balancing MoE Experts at Inference: Which Layer to Measure, Where to Dispatch and When to Move Weights"
date: 2026-11-30T04:40:00+08:00
last_modified_at: "2026-11-30"
summary: "Expert parallel load balancing has three controls: measure each layer, distribute traffic across existing replicas and rearrange weights. Public MI355X and Ascend experiments show why more even load need not mean faster inference."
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
translated_on: "2026-12-03"
source_sha256: bd56e565b7ad4f83a55bd052ddaedeba8f7fbab1867578b64a0afc858076f83e
lang: en
version_of: /en/2026/11/30/moe-eplb-measure-dispatch-migrate/
alternate: /2026/11/30/moe-eplb-measure-dispatch-migrate/v1/
---

**Two devices can each handle 16 expert assignments in total and still wait for a straggler at every layer.** Changes merged in vLLM and SGLang on November 29 clarify three separate decisions. Measure the bottleneck, determine whether existing replicas can share traffic, and only then decide whether to move entire expert weights. These operations have different costs and run on different timescales.

![Data flow for three operations: from layer load to bottleneck measurement, from logical ID to existing replica, and from historical counts to a new weight layout]({{ '/assets/en/eplb-measure-dispatch-move.svg' | relative_url }})

[Open the diagram]({{ '/assets/en/eplb-measure-dispatch-move.svg' | relative_url }}). The numbers illustrate mechanisms without comparing platform performance.

## 1. Which layer to measure: why total routing counts can mislead

Suppose each of two layers makes 16 expert assignments. The two devices handle 12 and 4 in the first layer, with roles reversed in the second. The old metric first sums across layers per device, giving 16 and 16, and a max/mean of 1.0. In execution, device 0 holds up layer one and device 1 holds up layer two. With equal cost per assignment and serial layers, the critical path is proportional to 12+12 rather than 16.

[vLLM #70343](https://github.com/vllm-project/vllm/pull/70343) uses `Σ(assignments on busiest rank per layer) / Σ(mean assignments per rank per layer)`, giving (12+12)/(8+8)=1.5. Equivalently, it weights each layer's max/mean by its mean route count. This ratio screens candidate layouts but does not measure latency. GEMM shapes, cross-domain traffic, deduplication, shared experts, padding and communication/compute overlap can all change the cost of one assignment. Equal token counts can still leave one rank a straggler if its All-to-All crosses machines.

The change affects only the ROCm **synchronous** rearrangement gate. The existing 5% improvement threshold stays in place, and asynchronous operation bypasses this gate. Two interleaved test rounds on 8×MI355X with Qwen3-30B-A3B reproduced different move/skip decisions. The old version skipped everything after the first move, while the new one moved twice more. Observed balancedness rose from about 0.76 to 0.80 across the two rounds. A separate DeepSeek replay provides an estimate rather than a throughput comparison.

## 2. Where to dispatch: the router selects a logical expert, the runtime selects a physical replica

Follow one token. From activations `X[T,D]`, the router selects `[T,k]` logical expert IDs and matching combine weights. Suppose it selects E7, with identical-weight replicas at R0:S2 and R1:S4. The runtime can dispatch the activation to R1:S4, run the expert, return the result to the originating rank and combine with the original weight. E7 remains E7 throughout. No model weights move.

[SGLang #50975](https://github.com/sgl-project/sglang/pull/50975) adds LP-based dispatch on Ascend. It counts logical experts from the current batch's routed IDs, then all EP ranks all-reduce those counts on a separate communication group, with empty ranks contributing zero. From the existing physical map, the solver produces selection probabilities for available replicas, samples physical slots and dispatches. For example, suppose demand is 12 for E7 and 4 for E8. E8 has a replica on R0 alone and E7 on both ranks. Assigning 4 E7 requests to R0 and 8 to R1 gives an expected total split of 8:8. In a small batch, probability sampling need not deliver exactly 4/8, hence the need to record actual rank tail latency. The solver cannot create destinations where replicas are absent or lie in the wrong topology domain.

The PR tests DeepSeek-Coder-V2-Lite with 4K input, TP8 and 16 redundant experts. Relative to its dynamic dispatch baseline, the mean/max rank token count ratio rises from 0.91 to 0.97 and TTFT drops from 201 to 196 ms. The performance section specifies neither NPU model nor repeat count. This demonstrates a functioning path with one public sample, without generalizing the gain to arbitrary models. Count per-layer statistics, solving and A2A separately, especially at small decode batches.

## 3. When to move weights: a new mapping is usable only after its destination is ready

A slower control loop reads counts from a past window, computes a candidate layout and tests whether expected gains justify a move. To move, preserve the source, exchange physical weights and associated quantization data, and align the map with physical contents at a safe boundary. Only subsequent tokens may use the new table. Kernel pointers can stay fixed, but an ID must never point to an unready slot. Loading a frozen layout at startup is another path, suitable for stable traffic and unable to adjust automatically to online drift. [Earlier coverage of Ascend startup layouts]({{ '/en/2026/11/29/ai-daily-kv-lease-eplb-verify/' | relative_url }})

In [vLLM AITER MegaMoE #70258](https://github.com/vllm-project/vllm/pull/70258), communication copies weights into existing expert-major storage, preserving addresses for graph replay. In [SGLang Ascend #49701](https://github.com/sgl-project/sglang/pull/49701), an expert is a byte span covering all physical storage, including NZ padding. This removes the intermediate full-layer NZ→ND→NZ conversion, although source and receive scratch space is still needed. These implementations illustrate two platform-specific migration paths.

The AITER DeepSeek-V4.1-Flash experiment on 8×MI355X DEP8 with AgentX C512 includes the gate revision above. Against EPLB off, R=0 reports +4.6% per-GPU throughput and +5.2% `1/p90 ITL`. R=8 gives +2.0% and +6.4%. R counts redundant physical slots, so R=0 still permits rearrangement. Each arm ran once for 1,200 seconds. Each enabled arm checked ten times and moved four times, at 0.3–1 second per move. A separate test that never moved weights reported an 8% reduction in KV pool capacity from EPLB buffers. Throughput here does not measure output alone. The 8% capacity figure cannot be subtracted from AgentX latency, and a separate submission changing both static layout and kernel cannot serve as a strict A/B.

## 4. Checking too often can slow the system: a fixed-interval 950DT experiment

[SGLang #53290](https://github.com/sgl-project/sglang/pull/53290) remains a proposal. Three fixed-interval runs used DeepSeek-V4.1-Flash colocated on 8×950DT, C32 and the same 384 requests. Checking every 64→128→64 target forwards yielded **569.6→661.7→547.1 output tok/s**, with 47→23→49 checks taking **75.0→35.8→77.9 seconds** total. That works out to about 1.60→1.56→1.59 seconds per check. The main difference is the **number** of checks. All three arms averaged about 3.26 in accepted length. The middle arm gained 16.2% over the first, while the two 64-interval arms themselves differed. Three runs fall short of multiple interleaved repetitions and cannot attribute every gain to fewer checks.

Online selection is a separate experiment. The proposal seeks comparable batch shapes in subsequent traffic, includes checking and migration costs, then checks tail latency and rolls back when necessary. A separate mixed-request trial found only 68/256 matched samples, short of the 192 required, and retained the original interval. Only a smaller, steadier trial retained the longer interval. The 16.2% figure does not measure automatic mode or P/D disaggregation. A target forward also differs from a token: batch, prefill chunk and speculative verification shape change the work per forward.

## 5. Deciding whether deployment pays off

1. **Compare dispatch at equal layout.** Fix weights, physical slots, arrival trace and KV resources. Compare current dispatch with replica distribution, recording assignments by layer and rank, actual expert-kernel and A2A times on the slowest rank and extra LP cost.
2. **Compare rearrangement with dispatch fixed.** Replay the same requests against a frozen layout, periodic checking and gated checking. Time checks without moves, actual moves and the first run after a move separately. Count only nonoverlapped critical-path time. To break even, cumulative step savings before the next traffic shift must exceed exposed checking and migration costs. For example, a 300 ms exposed migration saving 0.5 ms per step takes roughly 600 steps to break even before empty checks, memory and tail costs.
3. **Measure what users receive.** Report P50/P95/P99 TTFT, ITL, TPOT, completion rate, SLO goodput, effective KV slots and preemption. Replay prefill, decode and mixed spikes separately. Compare under two resource constraints: fixed KV slots to isolate scheduling, then fixed total HBM to see whether gains survive KV displacement by redundant experts. For MoE RL, save logical expert IDs, keeping physical runtime slots distinct from training routes.

Our judgment is to start with **per-layer observation and a fixed layout**, then decide whether replica dispatch merits extra per-layer communication. Online migration makes sense when hotspot drift can be reproduced and there is enough time to repay its costs. The largest engineering risk is improving a load ratio by giving up KV capacity needed for long requests.
