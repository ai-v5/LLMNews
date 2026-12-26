---
layout: post
title: "Sizing GPUs and CPUs for agentic RL: a three-pool GB300 model for DeepSeek-V4.1 and Kimi K3.1"
date: 2026-11-24T16:21:00+08:00
summary: "Using public inference, training, and sandbox numbers under one task contract, this post models NVL72 pool splits for both models—covering starting cluster sizes, usable groups per hour, policy-lag budgets, and bottleneck sensitivity, with a reproducible script and CSV."
last_modified_at: "2026-12-22"
section: explainer
label: "Reinforcement learning systems and cluster capacity"
tags: ["Agentic RL", "DeepSeek", "Kimi", "GB300", "Compute modeling", "Sandboxes"]
demo: false
sources:
  - title: "DeepSeek-V4.1-Flash model card and 1017 update"
    url: "https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash"
  - title: "Moonshot: Kimi K3.1 Pro model card"
    url: "https://huggingface.co/moonshotai/Kimi-K3.1-Pro"
  - title: "NVIDIA public inference benchmark data"
    url: "https://developer.nvidia.com/search-data/nv_inference_benchmark.json"
  - title: "Megatron-LM: Kimi K3/K3.1 training recipes and progress"
    url: "https://github.com/NVIDIA/Megatron-LM/issues/6872"
  - title: "Amazon: Sandman production environment traces"
    url: "https://arxiv.org/html/2610.39711"
  - title: "Tencent WeChat: WeEnv CPU sandbox measurements"
    url: "https://arxiv.org/html/2609.30766"
permalink: /en/2026/11/24/agentic-rl-gb300-capacity-model/
translated_on: "2026-12-22"
source_sha256: "0f2645ad87b4bad062c4a6111be3413d76271f4401b5cc69c4c79d8f783b4aaa"
---

For the same hypothetical coding-agent workload, a standalone baseline budget for DeepSeek-V4.1-Flash comes out to **360 rollout GPUs + 72 learner GPUs + 3,072 physical sandbox cores** (6 NVL72 racks). For Kimi K3.1 Pro it is **864 rollout GPUs + 288 learner GPUs + 2,304 physical sandbox cores** (16 NVL72 racks). Under that contract, the former produces about **6,376 complete usable groups per hour** and the latter about **4,666**, with modeled rollout/CPU/learner loads sitting near **80% / 62% / 78%** and **80% / 60% / 79%**.

Those are budgets for two separate jobs. If you interleave both models on one production line, keep separate model identities, versions, and data contracts. Share the CPU pool only after confirming that arrival spikes and tails are offset and that memory, image, and tenant isolation hold up.

Three shifts will most quickly break this ratio: generated tokens per attempt doubling, sandbox core-seconds multiplying, or tool responses stretching training sequences. The third is easy to miss because output tokens/s never moves. So I start by auditing the denominators on public numbers and turning changes into GPUs, cores, and queues—rather than copying a fixed 3:1 split from a single benchmark run.

[Download the calculation script]({{ '/assets/data/agentic-rl-gb300/model.py' | relative_url }}) · [Download the scenario CSV]({{ '/assets/data/agentic-rl-gb300/scenarios.csv' | relative_url }})

## 1. Where a trajectory spends its resources

| Resource pool | Actual work | First resource to saturate | Metrics to collect first |
|---|---|---|---|
| Rollout GPUs | Initial prefill; loop generating tool calls and reasoning tokens; append and re-prefill tool outputs; restore KV on long sessions; record behavior logprobs and policy version | Prefill compute and comms; decode weight/KV read bandwidth and EP; KV capacity while suspended | Assistant output tok/s at real sampling concurrency, uncached prefill tok/s, cache reuse/readback, TTFT/TPOT, per-turn queues and memory |
| Sandbox CPUs | Boot environments and restore projects/deps; run shell, build, and test steps; run final verifier regression; write back results and reclaim | Peak cores, RAM, image pulls/disk, network and admission; external tools may also hit QPS caps | Whole-trajectory core-seconds, active processes and peaks, image hits, start-to-stop wall time, container startup and verifier P95/P99 |
| Learner GPUs | Pack usable groups into batches; recompute old/ref logprobs as needed; policy forward/backward; gradient comms, optimizer step, checkpoint, and weight broadcast | Full-parameter state, long-sequence activations and CP, expert comms, weight conversion and publication | Sequence tok/s actually computed, effective loss tok/s, MFU definition, usable groups/s, stalls, version gap from weight publish to sample consumption |

These three pools form a loop, not a one-way pipeline. An episode bounces between GPUs and sandbox until reward settles at the end; GRPO also waits for sibling trajectories from the same prompt. If a model scores rewards instead of a deterministic verifier, give it a fourth GPU capacity pool.

Sandbox core-seconds charge every attempt equally: timeouts, uniform-reward filtering, stale-version drops, and environment retries all burn CPU. A group entering training simply has distinguishable rewards, valid formatting, and no timeout—a different thing from the model getting the answer right. This baseline assumes coding and tool-use tasks rather than filling a 1M context on every request.

## 2. Calibrating public numbers: audit the denominator first

### Models and hardware

- DeepSeek-V4.1-Flash: the official report lists a 552B backbone + 196B Engram (separate from vision, DSpark, and other auxiliary modules), a 40-layer Causal Encoder–Decoder, ~8B active on prefill and ~16B on decode, and 1M context—distinct from the 1.6T V4-Pro. The 1017 update is a small post-training revision. The November 20 InferenceX point links to the [original configuration](https://github.com/SemiAnalysisAI/InferenceX/blob/1b1eec0/inferencex-e2e/configs/nvidia-master.yaml#L6820-L6881), which points at the base weights repo without pinning a SHA, so I account for it under the base repo. Stage-specific activation means you have to verify which path training executes and whether generated positions revisit decode; multiplying the 8B prefill number by 6 underestimates training FLOPs. [Technical report](https://arxiv.org/html/2609.19969v1) · [Model card](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash) · [1017 update](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017)
- Kimi K3.1 Pro: the public weight card lists 2.8T total parameters, 104B active, 93 layers (69 KDA + 24 gated DSA), 16 selected from 896 routed experts plus 2 shared experts, and 1,048,576 context. Official QAT uses MXFP4 forward weights and MXFP8 activations; gradients, master weights, and optimizer states stay in higher precision in this accounting. Moonshot reports more post-training compute than K3 without publishing its pool split or per-step resource breakdown. [Model card](https://huggingface.co/moonshotai/Kimi-K3.1-Pro#2-model-summary) · [Official release](https://www.kimi.ai/blog/kimi-k3-1-pro)
- GB300 NVL72: 36 Grace CPUs, 72 GPUs, and ~8 TB/s HBM bandwidth per card. Public specs show both a 288 GB nominal figure and 279 GB on the datasheet; I use 279 GB conservatively and check process-available bytes once deployed. The rack's 360 PFLOP/s is a sparse BF16 peak, or **2.5 PFLOP/s BF16 dense per card**. Judge BF16/mixed-precision learner efficiency against that dense baseline; structured-sparse or FP4 peaks inflate the number. [NVIDIA specifications](https://www.nvidia.com/en-us/data-center/gb300-nvl72/) · [Blackwell Ultra datasheet](https://resources.nvidia.com/en-us-blackwell-architecture/blackwell-ultra-datasheet?lx=AJq6FY) · [NVIDIA dense example](https://research.nvidia.com/labs/gear/gr00t-2/assets/gr00t2_whitepaper.pdf)

### Rollout anchors: start with output tokens

| Model and experiment | Numbers reproducible from public data | Operating boundary |
|---|---|---|
| DS-V4.1-Flash, GB300, MLPerf Endpoints, 4 cards | c128: 14,287 output tok/s (3,572/card), P90 TTFT 158 ms; c512: 35,185 (8,796/card), P90 TTFT 311 ms; c1024: 49,702, P90 TTFT 4.07 s | Short-output quantized path for the same model (~0.9–1.1K mean output); scaling 18×4 cards to a full rack needs its own run. [MLPerf run](https://results.mlcommons.org/endpoints/report?run=2089aadd-d1d0-4083-8d74-b059c10f4d31&source=phase2&submission=c0b99dd8-3157-4985-a669-acb2a6659c2a) |
| DS-V4.1-Flash, GB300, InferenceX AgentX, Nov 20 | 10P+32D: 151,371 output tok/s ÷ 42 = **3,604/allocated card**, P90 TTFT 2.41 s; 24P+32D: 424,594 ÷ 56 = **7,582/allocated card**, P90 TTFT 7.11 s | Computed as output total ÷ wall time ÷ (P+D). The latter reports ~13,252 **per D card** (which you cannot multiply by 56); per purchased rack GPU the points are ~2,102 / 5,897. The ~97% prefix hit rate comes from static replay without RL weight switches. [Raw data](https://developer.nvidia.com/search-data/nv_inference_benchmark.json) · [Run](https://github.com/SemiAnalysisAI/InferenceX/actions/runs/43089248484/attempts/2) |
| Kimi K3.1 Pro, GB300, AgentX | NVIDIA Dynamo without speculation: 8-card TP8/c32 **39.89 system output tok/s/card**; 24-card 2P1D/c48 **23.08**. A separate Nov 8 InferenceX/Dynamo vLLM run on 48/56/32 cards lists output fields of **148/228/286**, P90 TTFT 3.50/8.08/11.38 s | Two separate backends. The latter enables MTP, and raw rows omit total output and P/D card breakdowns, so keep those fields as reported references. The 19.2K/37.8K figures under the same case names count total tokens including input and cache. [Dynamo](https://docs.nvidia.com/dynamo/dev/recipes/kimi-k3-1-pro#performance-results) · [InferenceX](https://github.com/SemiAnalysisAI/InferenceX/actions/runs/42501370812) · [vLLM](https://vllm.ai/blog/2026-11-04-kimi-k31-pro) |
| Kimi K3.1 Pro, short math RL, 16 GB300s | Older single-step Inferact diagnostics: BI-consistent path 2,640 generated tok/s (~**165/card**); averaged across the full 1,336 s including actor stages ~**49.5/card**; ~45% truncation | 32 prompts ×8, ≤2K prompts, ≤6K responses, rank-32 LoRA, colocated. Useful as a weak calibration point. [Original record](https://github.com/Inferact/zero-mismatch-rl/blob/main/cases/kimi-k3.1/reports/bi0-bi1-claim-conditions.md) |

A third DS cross-check comes from the [October 23 vLLM chart](https://vllm.ai/blog-assets/interactive_pages/dsv41-pd-agentx-curve.html): at 64 active cards, the headline 954,146 counts total tok/s/card. Switching to output-only yields 6,866 output tok/active card, or ~439,418 system output/s at P90 TTFT 7.97 s. That two-orders-of-magnitude gap reflects how heavily input outweighs output in the replay.

Even within the AgentX family, requests, caching, quantization, P/D splits, and SLOs vary. Some realistic 4-card DS replays sit at just 51–386 output tok/card; moving to large batches and wide EP lands you on a different curve. AgentX replays coding-task length, arrival, and prefix-block structure using synthetic text, with no real tool execution and no RL weight updates.

So I plug in **DS 820 and Kimi 250 assistant tok/s per allocated rollout card** as planning assumptions to verify in the pilot. Those two figures reflect different concurrency, normalization, and sampling-consistency assumptions, and Kimi's 250 is optimistic: if real runs hold at only 165 or 40, the same GPU pool under the same contract drops to **3,079 or 747 usable groups/hour** while other pools sit idle. At 300, DS drops to roughly **2,333 groups/hour**. When per-card throughput misses target, adjust SLO, concurrency, topology, or learner size first—buying more CPUs fixes nothing.

### Learner and end-to-end references

- [Megatron-LM #6872](https://github.com/NVIDIA/Megatron-LM/issues/6872): on mock data with forced balanced routing, full 93-layer K3 hits ~964/655/266 sequence tok/s/card at 64K/256K/1M (on 256/256/512 cards). For K3.1, a 9-layer proxy on 64 GB300s with cuDNN measures ~703 TFLOP/s/card; the full 93-layer 256K recipe passed config validation with no public run data yet. Size capacity from full-model throughput—the 9-layer proxy only characterizes those layers. Notice that 64K and 1M differ by 3.6× in token rate while effective compute stays in 760–813 TFLOP/s: a token is not a constant unit of work.
- [MLPerf Training 6.1 Qwen3.5 RL logs and recalculation]({{ '/en/2026/11/17/mlperf-61-deepseek-mfu-qwen-rl/' | relative_url }}): the 1,000-GPU GB300 run splits **768 rollout / 256 actor**. Median time to target is ~827 s; over the first nine steps, actor time is ~296 s, exposed generation ~110 s, and weight sync ~32 s. The actor runs ~1,795 full-input tok/s/card, with full input ~5.4× effective loss tokens per step. That 3:1 split is tied to its recipe (sample filtering, no dynamic sampling, skipped reference logprobs, and no code sandbox).
- [AReaL](https://arxiv.org/html/2505.24298v5#S7.SS1) cut a fixed 250-step 1.5B math run from 41.0 h to 14.8 h. [AsyncFlow](https://arxiv.org/html/2507.01663v2#S7) averaged 1.59× over its adapted baseline on 7/32B math across 32–512 Ascend cards. Both show queuing, overlap, and controlled version tracking recover bubbles; measure the exact gain on these two models separately. Read [StreamRL](https://arxiv.org/html/2504.15930#S7)'s fixed-length trace separately from its quality runs.

Why model separate GPU pools? [DeepSeek report §5.2](https://arxiv.org/html/2609.19969v1) time-shares the same physical GPUs, keeps in-flight concurrency at the sample level, trains full groups, and reuses routing and KV across checkpoint segments. [Moonshot K3 report §5.3](https://arxiv.org/html/2607.24653v2#S5.SS3) ran hundreds-of-GPUs colocation with rolling continuation, host KV, and NVMe state offload (without disclosing K3.1's split). Separate pools let you size, scale, and instrument CPU independently and absorb tool tails on long overnight runs; colocation fits small-sample dev jobs where publishing and state swaps are cheap. Under ideal colocation, one GPU spends rollout and training GPU-seconds back to back—**add** them (plus real idle and swap overhead) rather than taking the max, and compare both layouts at equal useful data and quality.

### Sandbox anchors: peak cores, core-seconds, and wall time

In two [Amazon Sandman](https://arxiv.org/html/2610.39711) training workloads, model waits consumed 74–91% of rollout pod lifetime; a separate weighted sample of 198 pods used ~10.5% of requested CPU. That 10.5% is the mean requested-core usage of that sample, while active wall time and million-pod fleets require separate measurements. Start bursts are sharp: one workload launched 64 sandboxes within a second, another spiked to 132/s against a 1.8/s mean. Sizing for average cores without burst headroom for images and launches can starve GPUs while CPUs look idle.

[WeChat WeEnv](https://arxiv.org/html/2609.30766) measured 8K SWE-Smith Python tasks: per-task peak cores were ~1 at P50, 17.7 at P90, and 68.3 at P99, with P99 RAM ~7 GiB. On-demand container loading cut median startup from 32.5 s to 10.6 s and P95 from 83.5 s to 35.1 s. Those figures track peaks and init wall time; billed core-seconds come from cumulative CPU time. Elastic CPU quotas, cold-image prefetch, and a dedicated verifier queue beat reserving dozens of cores for every waiting episode.

In the [Miles/Harbor MI355X record](https://www.lmsys.org/blog/2026-10-22-miles-mi355x-agentic-rl/), 384 in-flight episodes / 24 rollout GPUs × 2 vCPU quota gives **32 requested vCPUs** per rollout GPU (a quota figure rather than 32 continuously busy physical cores). Normally completed trajectories spent ~77% / 22% of wall time in model / sandbox, with cloud startup P50 / P99 at 1.9 / 3.7 s. The [Miles Vera experiment](https://www.lmsys.org/blog/2026-11-13-miles-vera-sandboxes/) showed faster sandboxes also cut idle KV residency on a specific H200 job; re-verify before assuming the same on Grace.

## 3. Normalizing all three pools per attempt

Let `λ` be trajectory attempts started per second (including failures and retries), `O` mean assistant tokens generated per attempt, `D_CPU` cumulative physical core-seconds per attempt, `f` usable sibling slots consumed divided by all attempts, `S` mean learner-computed sequence tokens per admitted trajectory, and `G` group size. Compute numerators and denominators over the same steady-state window, subtracting start/end backlog deltas when queues move.

```text
A_roll = N_roll × d / O                 # d: output per allocated rollout card under the real mix
A_cpu  = C_phys / D_CPU                 # core-seconds from cumulative process/container CPU usage deltas
A_train= N_train × a / (f × S)          # a: sequence tokens/card per calendar second on the training pool
λ_plan = min(0.80×A_roll, 0.65×A_cpu, 0.80×A_train)
usable groups consumed/h = λ_plan × f × 3600 / G
pool load = λ_plan / A_i                # ratio of admitted rate to pool cap
```

`d` comes from a mixed-workload service curve rather than model architecture alone. For split P/D serving, add `λ×Pmiss ≤ uP×NP×p` and `λ×O ≤ uD×ND×dD`. `Pmiss` sums real prefill across new tool outputs, prefix misses, and post-update reconstructions without double-charging cache hits. Also check the shared link cut carrying KV transfer and weight broadcast. Initial P/D ratios follow resource-seconds per trajectory; if prefill and decode contend on the same card, use a 2D service curve. For example, at 9K measured uncached prefill tokens per attempt, DS at 19.68/s needs ~177k uncached input tok/s. If policy refreshes double reconstruction, that jumps to 354k/s while output stays at 236k/s. Check profiler output and P/D link limits before choosing extra P cards, fixing cache/version behavior, or switching to colocation.

On the learner side, `a ≈ 10^6 × F_eff(PF/s)/F_tok(GF) × U_calendar`. I approximate one linear forward/backward pass with `6×P_active`, plus headroom for attention/index/KDA, routing, and shapes; switch to per-sequence, per-component counts once running measurements. Keep `F_eff` and `F_tok` on one FLOP definition so recompute, padding, and optimizer comms are never counted in FLOPs and deducted from wall time twice. The baseline omits extra reference/old-policy forwards and a critic; add those passes if used, and run a same-weight distribution check before reusing rollout logprobs. With mixed lengths, track length-weighted stats like `ΣL²/ΣL`; account for long indices on DSA and separate recurrence, boundary state, and CP on KDA. Loss-masked prompt and tool tokens still enter compute via causal attention, so a single `6N` on 12K output falls short.

## 4. Worked example, memory floors, and rack boundaries

Common task contract: 8 siblings/group, mean 12K assistant output per attempt, 72% usable slots (shared here to align scale; remeasure each model online), and mean 18K learner sequence tokens per admitted trajectory. Sandbox cost is **96** core-seconds (an illustrative split: 9 tool calls × 4.5 s × 2 mean busy cores + 15 core-seconds for final verification and startup). Baseline sandbox wall time including model waits is 480 s for DS and 660 s for Kimi, at 0.5 GiB mean RAM per live session. Means feed the capacity formula only; validate P95/P99 and joint tails from traces.

| Item | DS-V4.1-Flash | Kimi K3.1 Pro |
|---|---:|---:|
| Effective training compute (assumed, per configured card) | 600 TF/s | 703 TF/s |
| Compute budget per training sequence token | 125 GF (16B active f/b base + ~30%) | 810 GF (104B f/b base + ~30%) |
| Training calendar availability (exposed sync/sched, no long checkpoint stall) | 95% | 95% |
| Calendar learner speed | 4,560 seq tok/s/card | 825 seq tok/s/card |
| GPU pool split / CPU resources | **360 / 72 / 3,072 cores** | **864 / 288 / 2,304 cores** |
| Standalone pool caps in raw trajectories/s (rollout / CPU / learner) | 24.60 / 32.00 / 25.33 | 18.00 / 24.00 / 18.32 |
| Admitted trajectories/s / complete usable groups/h | **19.68 / 6,376** | **14.40 / 4,666** |
| Load (rollout / CPU / learner) | **80.0% / 61.5% / 77.7%** | **80.0% / 60.0% / 78.6%** |
| Mean in-flight sessions (sandbox held for full lifetime) | ~9,446 (~4.61 TiB RAM) | ~9,504 (~4.64 TiB RAM) |

![Modeled pool configuration and load: DS 360+72 GPUs and 3,072 cores, Kimi 864+288 GPUs and 2,304 cores]({{ '/assets/agentic-rl-gb300-pools.svg' | relative_url }})

Keep the two denominators straight: DS emits 19.68 × 12,000 = 236,160 output tokens/s while the learner ingests 19.68 × 0.72 × 18,000 = 255,053 **input sequence** tokens/s. Keeping the full configuration allocated under this contract works out to **0.068 / 0.247 GPU-hours per usable group** (headroom included in both pools) and 0.48 / 0.49 physical core-hours per group, before adjusting for equal quality.

Kimi buys more GPUs yet uses fewer CPU cores solely because its target start rate is lower under the common contract. Push Kimi to DS's start rate and you need ~**2,907** usable sandbox cores at 65% load (~3,072 after host rounding), plus at least **1,181 rollout cards** and **387 configured learner cards**. Speeding up GPUs strips model wait out of sandbox wall time; core-seconds barely budge.

**Picking whole-rack splits.** Fix the budget and architectural gates, enumerate whole-rack combinations, and maximize the minimum admission rate before tuning cost or tail latency. Holding CPUs at table values with at least 1 DS learner rack and 4 Kimi learner racks: on 6 DS racks, 4R+2L hits only 15.74 attempts/s versus 19.68 for 5R+1L. On 16 Kimi racks, 11R+5L yields 13.20 versus 14.40 for 12R+4L, while 13R+3L misses the learner gate. Adding one standalone rollout rack adds only **+3.0% / +1.8%** before the learner caps throughput. Those results hold unit service curves constant; rerun the script with `--racks` for failed racks, group correlation, shared links, or new TP layouts.

**Clear the memory gate first.** Full-parameter training at 16 B/parameter (BF16 model and grad at 2 B each, FP32 master at 4 B, two FP32 Adam moments totaling 8 B) yields perfectly sharded static state of ~8.83 TB for the DS backbone, ~11.97 TB if all 196B Engram params update at 16 B, and ~44.8 TB for Kimi. Capping static state at 279 GB × 65% = 181.35 GB/card sets floors of **49 DS cards (backbone only) / 66 (with Engram), and 248 Kimi cards**—before PP/EP imbalance, replicated shared params, activations, comm buffers, recompute, host memory, or optimizer I/O. FP32 gradients, Muon, ZeRO/sharding, offload, and frozen weights shift that 16 B factor. With 64 active DS cards and all Engram parameters in HBM at 16 B, even perfect sharding exceeds the 65% budget by ~0.36 TB, so test a dedicated optimizer/offload or add active cards.

Never count idle rack slots as working cards. If **64 / 256** learner GPUs actively compute while **8 / 32** rack slots stay idle, meeting the table targets with 20% headroom demands **4,982 / 911** calendar seq tok/s per active card (**655 / 777** active TF/s). If real runs land at 600 / 703, throttle admissions. Full-parameter Kimi at ≥256K and 1M requires a fresh physical CP/PP/EP layout; public runs stop at 512 cards today, so 288 cards still need direct verification.

On rollout, skip the "total weights × 0.5 B" shortcut. Public serving starts at 4 cards for DS and 8 for Kimi. DS's official global cache runs ~890 B/logical token (~116.7 MB/trajectory at 128 Ki tokens) before SWA, replication, and fragmentation; budget per kernel format. Check actual weight files, per-rank TP/EP shares, unquantized modules, draft/MTP, activation workspace, and KV reservations before testing split P/D or homogeneous replicas. Kimi's [vLLM KV analysis](https://vllm.ai/blog/2026-11-04-kimi-k31-pro#kv-cache-footprint) puts 24 DSA layers at **FP8 16,992 B/token/card** (TP replicated), FP4 at ~10,080 B, plus 69 layers of per-session KDA state; DCP8 + FP4 lifts 1M concurrency on that 8-card test from ~3 to ~36 (an inference concurrency gain; training capacity is separate). Track `λ×E[lifetime KV byte-seconds]` instead of the active decode batch alone. Tier KV during tool waits with version isolation by default, comparing readback against re-prefill; evaluate cross-version reuse only when the recipe explicitly allows it and records prior segment state and behavior probabilities.

**Size CPUs as a separate physical cluster.** An illustrative layout is 24 / 18 hosts × 128 schedulable physical cores at a 512 GiB starting RAM tier, checking P95 load and system reservations per host. Core counts miss memory pressure: 9,500 live sessions at 2 GiB each already push 18.6 TiB before image cache and verifier peaks, alongside storage/writeback, timeout reclamation, NUMA, SSD IOPS, registry, network, and runtime quotas. The 2,592 Grace cores in [DGX GB300](https://www.nvidia.com/en-us/data-center/dgx-gb300/) are the whole rack's physical total—reserve host headroom for NCCL/data movement, offload, networking, and recovery first, and rebuild x86 project images for Arm where needed. Measure an independent CPU pool first, then move only light, compatibility-verified tasks close to GPUs.

## 5. Group tails, policy lag, and weight publication

**Group tails.** Requiring all 8 siblings means group completion follows the max of eight runs. Even at 95% single-trajectory timeliness, independence puts full-group timeliness at `0.95^8=66.3%`. Real traces couple through shared cold images, prompt difficulty, and execution correlation, so read timeliness straight off group traces. Taking only the fastest K distorts reward variance and hard-task coverage; benchmark against full groups on the same prompts across length, task type, and reward buckets. Uniform-reward groups depend on the algorithm: DAPO's [dynamic sampling](https://arxiv.org/html/2503.14476#S3.SS2) drops uninformative groups, though their compute still bills to all three pools and the filter rate is separate from benchmark accuracy.

**Version budget.** Log behavior policy version and logprob per token, then split lag by generation time, ready-queue wait, publication, and install. At table throughputs and 256 distinct usable trajectories per optimizer step (recalculate step cadence for multi-epoch or minibatch runs), step intervals are ~18.1 / 24.7 s. With a stress-test P95 start-to-consumption time of 900 / 1,200 s, publishing every step still leaves **~50 / 49 optimizer updates** of lag before installation skew.

If the contract caps lag at 4 optimizer steps, extra CPUs, bigger caches, or publishing every 16 steps cannot close that gap. Less frequent publishing trims comms and serving release-number gaps while the learner policy keeps shifting underneath. Combine levers: cap admission and ready-queue depth, shorten and bucket long trajectories, periodically freeze learner versions, allow slightly wider lag with corrections and convergence checks, or lower update cadence with more usable tokens per step. Never treat the initial version as valid for every subsequent turn. Keep a small synchronous baseline to clear quantization, kernel, and sampling mismatches before sweeping staleness. [AReaL algorithm monitoring](https://github.com/areal-project/AReaL/blob/main/docs/en/best_practices/algo_perf.md) · [Same-weight mismatch control](https://vllm.ai/blog/2026-11-06-zero-mismatch-async-rl) · [Two RLinf KV/weight boundaries](https://rlinf.readthedocs.io/en/latest/rst_source/guides/async_agentic.html)

**Publication and comms.** At an average 1 B/param published format for one copy, the DS backbone is 552 GB (748 GB with Engram) and Kimi is 2.8 TB. Across a 100 GB/s effective aggregate cut, lower bounds are 5.52 s (7.48 s with Engram) and 28 s—before quantization/packing, reshuffling, broadcast, install barriers, and cold KV. BF16 doubles the bytes. Publishing a full Kimi copy every 18–25 s already overflows the step interval on that single-copy cut.

Rollout replicas never get free multicast. Sum real fanout, tree replication, and concurrent EP/CP/I/O per link using goodput rather than NIC peaks. Reach for shard-to-shard or hierarchical broadcast, double-buffered versions, staggered updates, or lossless deltas/LoRA when the algorithm allows, then remeasure KV warmth and version lag. The 5.5 / 28 s single-copy bounds coexist with the baseline 5% exposed budget only if **overlap keeps actual exposure under 5%**; stop-the-world updates pull both baselines down. Keep low-latency EP/CP domains inside one NVL72 where possible, size cross-rack links on RDMA with verifiable counters, and keep 72-card NVLink bandwidth scoped to its rack. [SparseRL-Sync](https://arxiv.org/abs/2605.07330) explores smaller sync payloads; this model leaves its compression ratio out.

## 6. Holding resources fixed to watch the bottleneck shift

| Single change (baseline inputs in CSV) | DS usable groups/h (cap pool) | Kimi usable groups/h (cap pool) |
|---|---:|---:|
| Baseline | **6,376** / rollout | **4,666** / rollout |
| Actual rollout output/card −40% | 3,826 / rollout | 2,799 / rollout |
| Sandbox core-seconds 96→288 | 2,246 / CPU | 1,685 / CPU |
| Learner tokens per admitted trajectory 18K→36K | 3,283 / learner | 2,375 / learner |
| Output per attempt 12K→24K | 3,188 / rollout | 2,333 / rollout |
| Same generation cost, usable slots 72%→50% | 4,428 / rollout | 3,240 / rollout |
| Learner effective TF/s −25% | 4,925 / learner | 3,562 / learner |
| Usable slots 72%→85% | 6,566 / learner | 4,749 / learner |

![Usable group throughput under different pressures with cards and cores held fixed, baseline = 100]({{ '/assets/agentic-rl-gb300-sensitivity.svg' | relative_url }})

Each row isolates one shock; live workloads bundle longer outputs, lower cache hits, higher KV, and stale groups together. At fixed targets and per-card speed, doubling training tokens pushes configured learner needs to at least **~140 / 566 cards** (**2 / 8 racks**), and longer contexts usually slow per-card speed further. Tripling CPU core-seconds at a 65% cap demands **~8,720 / 6,381** usable cores; tripling in-sandbox threads rarely compensates once images, memory, I/O, and launch quotas bite. The 65% / 80% caps are negotiable too: on a fixed limiting pool, pushing load from 80% to 90% buys 12.5% raw throughput, yet if the usable fraction drops more than 11.1% relative, **usable groups decline**.

Before committing to 6 / 16 racks, I would run four checks:

1. **Capture multi-turn traces on the same tasks.** Bucket by text/code, context length, cold/warm images, and test intensity. Record CPU core-seconds, generated and uncached prefill tokens, peak KV and suspended byte-seconds, verifier time, retries, and policy version per episode and sibling. Keep cold starts, steady state, and extreme groups. Plug measured `O,S,f,D_CPU` into the model rather than multiplying independent averages.
2. **Pilot all three paths at small scale.** Start DS with one 4–8-card rollout unit plus rack-scale training validation; start Kimi with an 8-card rollout path and a ~256-active-card training recipe check. If full-parameter GPUs are unavailable, run LoRA or truncated layers to validate the data path, then run the full-parameter recipe before signing a full-parameter purchase. Test warm/cold, Kimi 160 / 250, and DS 300 / 820 points, measuring per-step use plus cross-rack transactional weight install and recovery.
3. **Sweep physical units and pick a Pareto point.** Fix the task contract and token/version caps, add or remove one real TP/EP unit or whole rack, and replay identical arrivals. Run at least four anonymized trace replays: steady state, sandbox bursts with cold images, a sequence-length step-up, and losing one rack. Track queue-depth slope and group P95 enqueue-to-consumption time; pick on usable groups/hour, GPU/CPU-hours per usable group, and held-out time-to-quality. If the ready queue keeps climbing or importance-weight tails, ESS, or coverage degrade, hold expansion even if tokens/s looks up.
4. **Grow the pool that matches the symptom.** High GPU tool-wait with low CPU core load: inspect queues, images, and verifiers before adding idle cores. Saturated rollout while training waits for data: add rollout or fix prefixes and routing. Rising ready queue with a busy learner: add learner capacity or tune packed training and the reference path. Both GPU pools idle with aging samples or heavy sync: fix versions, shared links, and the group barrier first. Difficulty shifts as training progresses, so re-size per stage.

Close on four numbers: **usable groups/hour and time to target for the cluster, generation throughput under the real request mix for rollout, core-seconds and per-environment tail latency for sandboxes, and full-sequence throughput plus training quality for the learner.** One pretty utilization chart from any single pool never tells you why the system is slow.
