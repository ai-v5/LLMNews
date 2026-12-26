---
title: "BubbleTea: Lending MoE Expert-Parallel Bubbles to LoRA Fine-Tuning"
date: 2026-11-20T05:30:00+08:00
summary: "Uses per-layer routing to estimate idle windows on each GPU and packs short fine-tuning chunks into expert-parallel wait time. Covers marginal bubble gains, tail-latency penalties when control slips, and three assumptions to test before scaling up."
last_modified_at: "2026-12-22"
section: explainer
label: "Inference and training colocation"
tags: [MoE, Expert parallelism, LoRA, Inference scheduling, vLLM]
demo: false
sources:
  - title: "BubbleTea paper v1: Harvesting Expert-Parallel Bubbles for Fine-Tuning"
    url: "https://arxiv.org/html/2611.24496v1"
  - title: "arXiv abstract and submission history"
    url: "https://arxiv.org/abs/2611.24496"
  - title: "arXiv cs.OS announcement list"
    url: "https://arxiv.org/list/cs.OS/recent"
permalink: /en/2026/11/20/bubbletea-moe-expert-parallel-bubbles/
translated_on: "2026-12-22"
source_sha256: "5bfdea105534545bff09bfa9471d325d5d55a4fcb1fc74d3533c909ed6553f9d"
---

I would trim the critical path on the slowest GPU before selling leftover bubbles to background fine-tuning. BubbleTea does turn short gaps in MoE expert parallelism (EP) into LoRA training throughput, though the bigger takeaway is how it reframes scheduling: down to each layer, each rank, and how much safe time remains before the next dependency, rather than chasing the 6× headline number.

Picture four GPUs running MoE prefill. Three ranks finish their local expert GEMMs while the fourth is still computing, leaving the faster three waiting to combine outputs. To the serving framework, the prefill iteration is still busy; at the per-GPU level, three ranks already have short idle windows. BubbleTea's pitch is straightforward: schedule bounded fine-tuning work on that rank inside that layer instead of waiting for the entire serving iteration to go idle.

This write-up follows [BubbleTea paper v1](https://arxiv.org/abs/2611.24496), submitted at 14:24 UTC on November 18 and listed in the November 19 arXiv cs.OS announcement.

## EP bubbles and PP bubbles have different causes

Pipeline-parallel (PP) bubbles come from stage dependencies and microbatch scheduling. EP bubbles form inside a single MoE layer: routing splits tokens across experts on different GPUs, and ranks that finish local GEMMs early wait for output combination. Individual ranks still sit idle while the serving iteration as a whole stays packed.

Those gaps show up most clearly in long-prompt prefill, where expert compute lasts long enough for load imbalance to carve out kernel-sized windows. Decode runs unevenly too; the paper's long-window gains focus on long-prompt prefill, while short decode steps behave differently.

The paper estimates window size with a compact tile model. Let `M` be the grouped GEMM token-tile height and `n(e)` the tokens routed to expert `e`. Summing `ceil(n(e)/M)` across local experts gives `tiles(g)` for rank `g`. Because the heaviest rank sets when compute finishes:

```text
Estimated window(g) ≈ time per tile × [max rank tile count − this rank's tile count]
```

Take an illustrative four-GPU step with `[20, 20, 24, 36]` tiles at 8 μs per tile. Estimated windows come out to roughly `[128, 128, 96, 0]` μs. Stop admitting new work 60 μs early and the first three GPUs keep `[68, 68, 36]` μs of usable slack, while the fourth stays shut. Real budgets also lose time to live dependencies, kernel launch overhead, and shared resources.

Counting total tokens per GPU misses the rounding effect. Each expert rounds up on its own, so identical token totals can yield very different tile counts. [Paper §§2–3](https://arxiv.org/html/2611.24496v1#S3)

## Short chunks, device-side launch, and early closure

BubbleTea compiles the LoRA fine-tuning graph into chunks targeting roughly 50 μs or less, makes communication dependencies explicit, and pre-schedules CUDA Graphs. Keeping chunks short limits the overrun tail once a window shuts.

On memory, a separate fine-tuning process reads serving's loaded base weights over CUDA IPC, eliminating a second base-model copy. LoRA parameters, gradients, intermediates, and buffers still consume VRAM; for Qwen3-30B-A3B, the paper estimates skipping a duplicate base frees about 15 GB/GPU, which goes straight to KV cache.

Synchronization stays on the GPU. When expert compute ends, the serving stream sets a flag opening the window, and the training stream launches only after both the device-side gate and its input data are ready. Cross-GPU dependencies run through a device-side mailbox to skip CPU round trips on every chunk. Two training chains can interleave so one progresses while the other waits on data; when prefill dominated the past second, they serialize to curb bandwidth contention.

The hard constraint is preemption: once a chunk launches, closing the window stops future chunks rather than interrupting the running one. In this setup, the paper uses three guardrails: close admission 60 μs early, skip bubble filling for prefills shorter than 4k, and block new work on the heaviest rank. Predictor median error sits around 8.9 μs—tight on average, though SLO breaches come from the rare tail misses that blow past the safety margin. The 60 μs, 4k, and 70% thresholds were tuned on this testbed and need recalibration on new hardware or models. One subtle detail: a rank with no compute left can still be combining outputs, keeping HBM, links, and communication kernels busy. [Paper §§3.2–3.3](https://arxiv.org/html/2611.24496v1#S3.SS3)

## Separating whole-system gains from bubble filling

Experiments ran on one 4×A100-SXM4-80GB NVLink server using vLLM BF16 across Qwen3-30B-A3B, Qwen1.5-MoE-A2.7B, and DeepSeek-V2-Lite. Fine-tuning throughput is reported in `samples/s`, and serving latency uses p90 TTFT and p90 TPOT relative to serving alone. Controlled runs paired long prompts with 32 output tokens; two additional offline replays used ten-minute Azure production arrival traces.

| Comparison | Paper result | Engineering takeaway |
|:--|:--|:--|
| Full BubbleTea vs LLMStation, three models | Fine-tuning throughput 1.9–6.2×; both p90s within +10% of serving alone in 50 of 63 configs (vs 44 for LLMStation) | Clear end-to-end win, though fine-grained compilation and scheduling drive part of it alongside EP bubbles |
| Full system vs fine-grained Tea (decode/idle windows only), Qwen3 8k | +24%/+27% at medium/high load, −3% at low load | Isolates marginal prefill-bubble gain: worth enabling under heavy load, costs 3% when idle |
| EPLB on, Qwen3-30B-A3B, 16 redundant experts | Prefill bubble share drops 11–17%→8–13%; at high load, bubble filling still beats Tea by 12–23% fine-tuning throughput | Expert balancing and residual-window harvesting stack; the 8–13% figure tracks in-layer prefill bubble share |
| Two 10-minute arrival trace replays | Fine-tuning throughput 3.2–3.3× LLMStation; both p90s within +7% of serving alone | Holds tail latency steady across fluctuating arrivals inside the replay windows |

The baseline choices are transparent. Because LLMStation's original fused path lacked support for the tested EP MoEs, the authors ported it to current vLLM/PyTorch over a separate PyTorch/MPS path and picked the faster expert GEMM from their benchmarks. The uncoordinated baseline ran stock LoRA + MPS capped at a 40% SM share. Both are clean reference points, and production implementations still have room to push further. [Paper §4](https://arxiv.org/html/2611.24496v1#S4)

Two negative results tell you more about deployment than the peak speedup. In the high-load 4k ablation, unrestricted filling jumped fine-tuning throughput from Tea's 0.73 to 2.11 samples/s, yet blew p90 TTFT up to 5.03× serving alone. The full policy dialed throughput back to 1.00 samples/s and kept p90 TTFT / TPOT at 1.01× / 1.04×—the point where colocation becomes usable. Even with the same safeguards active, one medium-load EPLB point (16k, 1 req/s) hit 1.32× p90 TPOT. The real objective is more fine-tuning inside the serving SLO, which often means leaving part of the window empty. [Paper §§4.4–4.5](https://arxiv.org/html/2611.24496v1#S4.SS4)

## Three assumptions to test before moving to a supernode

Before porting this design to a larger cluster or supernode, run three checks first:

1. **Reconstruct the real critical path.** Log effective tokens, actual expert tiles, dispatch/combine start and end timestamps, HBM bytes, and link traffic per layer and per rank. Recompute the heaviest rank and plot p50/p95 windows alongside the prediction-error tail. Output combination inside single-node TP/EP works differently from cross-node EP All-to-All, where links and memory may stay saturated throughout communication waits—measure what is genuinely idle first.
2. **Ship Tea first, then turn on BubbleTea.** Hold model, kernels, parallelism topology, and arrival sequence constant, and compare serving-only, decode/idle filling, and prefill filling under both EPLB and congestion. Track p99 TTFT/TPOT, SLO goodput, fine-tuning throughput, HBM headroom, communication tails, and per-rank overrun rates alongside p90. Wire an automatic backoff into the scheduler so fine-tuning pulls out when prediction degrades, interconnects congest, or serving nears saturation.
3. **Account for energy and other resource costs.** The paper covers single-node LoRA colocation sharing a frozen base; energy draw, newer GPU generations, and full-parameter training sit outside those runs, and RL weight updates, optimizer-state sync, and cross-node bandwidth carry their own costs. At fixed serving quality, measure board/module joules (J) before and after filling, incremental energy per fine-tuning sample, peak power, and power swings on neighboring GPUs. On your target runtime, also pin down three hardware bounds: the shortest useful compiled chunk, communication-completion observability, and cross-stream isolation.

My recommendation is plain: **optimize the slow rank first, then price the remaining bubbles.** Shrinking the slowest rank's true critical path usually buys more serving headroom than packing idle gaps. Once experts are balanced and you hit high-load long prefill, reversible background fine-tuning lets you reclaim what is left. More valuable than the 6× peak is BubbleTea's shift in scheduling granularity—from average GPU utilization down to the safe time left on each layer and rank before its next dependency.
