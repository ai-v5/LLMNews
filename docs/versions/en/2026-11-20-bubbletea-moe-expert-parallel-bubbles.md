---
title: "BubbleTea: What Are the Fast GPUs in MoE Inference Waiting For? Lending Expert-Parallel Bubbles to LoRA Fine-Tuning"
date: 2026-11-20T05:30:00+08:00
summary: "Layer routing predicts idle windows per GPU that can accommodate short fine-tuning jobs. The important questions are the marginal gain from filling bubbles, the tail latency cost when control fails, and the conditions for transferring the method."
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
permalink: /en/2026/11/20/bubbletea-moe-expert-parallel-bubbles/v1/
translated_on: "2026-12-03"
source_sha256: a4ae750e1e8b44cd54942c231a828e1e444e1982dff97daa160c3ee9fea08625
layout: post
lang: en
version_of: /en/2026/11/20/bubbletea-moe-expert-parallel-bubbles/
alternate: /2026/11/20/bubbletea-moe-expert-parallel-bubbles/v1/
---

Four GPUs run MoE prefill together. Three ranks have finished local expert GEMMs but cannot proceed while the fourth is still computing. The server sees an unfinished prefill iteration. Each of the three faster GPUs already has a short window of spare capacity. BubbleTea’s idea is to **schedule bounded fine-tuning work on that GPU in that layer, before the entire inference iteration goes idle.**

[Paper v1](https://arxiv.org/abs/2611.24496) was submitted at 14:24 UTC on November 18 and appeared in the November 19 arXiv cs.OS announcement. This article uses materials available by 05:30 Beijing time on November 20. The experiments come from the paper and provide no deployment guarantee.

## 1. EP and PP bubbles have different causes

Pipeline-parallel bubbles arise from dependencies between stages and the microbatch schedule. Here the bubble occurs **inside one MoE layer**. Routing sends tokens to experts on different GPUs. Ranks finishing expert computation early wait for outputs to combine. An individual rank can have idle compute while the serving iteration stays busy. Long-prompt prefill is especially promising because expert work lasts long enough for an imbalance to create a kernel-sized window. Decode can also be imbalanced, but these long-window gains do not generalize to short decode steps.

The paper uses a simple tile estimator. Let M be the token-tile height of a grouped GEMM and n(e) the tokens routed to expert e. Estimate rank g’s work as the sum of ceil(n(e)/M) across local experts, denoted tiles(g). The busiest rank in the group determines when the compute phase finishes, giving:

```text
Estimated window(g) ≈ time per tile × [maximum rank tile count − this rank’s tile count]
```

For example, four GPUs with [20, 20, 24, 36] tiles at an assumed 8 μs/tile yield estimated windows of [128, 128, 96, 0] μs. Stop admitting work 60 μs early and the first three windows shrink to [68, 68, 36] μs. The fourth stays closed. These are illustrative values. Dependencies, kernel launch and shared resources also affect the actual budget. **Per-GPU token counts are insufficient.** Work is rounded up separately for each expert, so the same total tokens can produce different tile counts. [Paper §§2–3](https://arxiv.org/html/2611.24496v1#S3)

## 2. Filling bubbles with short tasks, device-side launch and early closure

BubbleTea compiles a LoRA fine-tuning graph into chunks targeting at most about 50 μs, makes communication dependencies explicit and schedules CUDA Graphs in advance. A separate fine-tuning process reads serving’s loaded base weights through CUDA IPC, avoiding a second base model. LoRA parameters, gradients, intermediates and buffers still need memory. The paper estimates a second Qwen3-30B-A3B base would need about 15 GB/GPU, space that can instead hold KV. After expert compute, the serving stream sets a flag opening the window. The training stream waits for both a device-side gate and ready data. A device-side mailbox coordinates GPUs without a CPU round trip per chunk. Two training chains allow one to advance while the other waits for data, but execute serially when prefill occupied a large fraction of the preceding second, limiting bandwidth contention.

A crucial limit is that **closing the window cannot preempt an already launched chunk**. In this configuration, the paper closes admission 60 μs early, skips bubble filling for prefill shorter than 4k and forbids new work on the busiest rank. Median prediction error is about 8.9 μs. It gives no tail guarantee, and the thresholds of 60 μs, 4k and 70% require retesting elsewhere. A compute-idle rank may still be combining outputs, using HBM, links or communication kernels. [Paper §§3.2–3.3](https://arxiv.org/html/2611.24496v1#S3.SS3)

## 3. How much comes from the whole system, and how much from bubbles?

The authors ran Qwen3-30B-A3B, Qwen1.5-MoE-A2.7B and DeepSeek-V2-Lite in vLLM BF16 on one 4×A100-SXM4-80GB NVLink server. Fine-tuning is measured in samples/s and serving by p90 TTFT and p90 TPOT relative to serving alone. Controlled loads used long prompts and 32 output tokens. Two additional replays used ten-minute Azure production arrival traces. No live production traffic was served in those replays.

| Comparison | Paper result | What it answers |
|:--|:--|:--|
| Full BubbleTea vs LLMStation, three models | Fine-tuning throughput 1.9–6.2×. In 50 of 63 configurations both p90s were within +10% of serving alone, vs 44 for LLMStation | Whole-system benefit, including fine-grained compilation and scheduling. EP bubbles account for only part |
| Full system vs fine-grained Tea using only decode/idle windows, Qwen3 8k | +24%/+27% at medium/high load, −3% at low load | Largely isolates marginal prefill bubble benefit. Low load may favor leaving it off |
| EPLB on, Qwen3-30B-A3B, 16 redundant experts | Reported prefill bubble fraction 11–17%→8–13%. At high load, bubble filling delivered 12–23% more fine-tuning throughput than Tea | Expert balancing and reclaiming residual windows can coexist. The 8–13% is separate from long-run whole-system idle fraction |
| Replays of two short arrival traces | Fine-tuning throughput 3.2–3.3× LLMStation. Both p90s within +7% of serving alone | Evidence for these replay scenarios. Long-term production SLOs remain untested |

The baselines have implementation tradeoffs. The authors ported LLMStation to current vLLM/PyTorch. Its original fused path did not support the tested EP MoEs, so they used a separate PyTorch/MPS path with the faster expert GEMM in their tests. The uncoordinated baseline used stock LoRA + MPS limited to a 40% SM share. These disclosed baselines invite comparison with other production implementations. [Paper §4](https://arxiv.org/html/2611.24496v1#S4)

**Failure cases are more informative for deployment than the peak gain.** In a high-load 4k ablation, unrestricted filling raised fine-tuning from Tea’s 0.73 to 2.11 samples/s but pushed p90 TTFT to 5.03× serving alone. The full policy backed off to 1.00 samples/s and held p90 TTFT / TPOT to 1.01× / 1.04×. At another medium-load point with EPLB, 16k and 1 req/s, p90 TPOT reached 1.32×. Even the same safeguards can miss. The goal is more fine-tuning at a fixed serving SLO, which can require leaving windows partly empty. [Paper §§4.4–4.5](https://arxiv.org/html/2611.24496v1#S4.SS4)

## 4. Three assumptions to test before porting to a supernode

1. **Reconstruct the critical path.** For each layer and rank, record useful tokens, actual expert tiles, dispatch/combine start and finish, HBM bytes and link traffic. Recompute the heaviest rank and plot p50/p95 windows and the prediction-error tail. Output combination in single-node TP/EP differs from cross-node EP All-to-All. Communication waits are not automatically usable windows.
2. **Establish Tea before enabling BubbleTea.** With model, kernels, topology and arrivals fixed, compare serving alone, filling only decode/idle windows, and adding prefill filling. Also compare with EPLB and congestion. Report p99 TTFT/TPOT, SLO goodput, fine-tuning throughput, HBM headroom, communication tails and per-rank overrun rates. The policy needs to withdraw fine-tuning automatically when prediction degrades, interconnects get busy or serving approaches saturation.
3. **Account for both resource budgets.** The paper did not test energy use, newer hardware or full-parameter training. It verifies colocated LoRA on a shared frozen base. RL weight updates, optimizer-state synchronization and cross-node bandwidth still cost resources. At fixed serving quality, measure board/module joules before and after filling, incremental energy per fine-tuning sample, peak power and power changes on adjacent GPUs. Minimum useful compiled chunk size, observability of communication completion and cross-stream isolation all require device/runtime measurements.

My assessment is to **optimize the slow rank first, then value the remaining bubbles**. Shortening the true critical path on the slowest rank often helps serving more than filling gaps. For long prefill at high load after balancing, reversible background fine-tuning can recover residual capacity. BubbleTea’s contribution extends beyond a 6× figure. It moves the scheduling question from average GPU utilization to the safe time remaining on each layer and rank before its next dependency.
