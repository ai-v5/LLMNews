---
title: "Dissecting MLPerf v6.1 Thousand-GPU Runs: DeepSeek-V3 Compute and Qwen3.5 RL Bottlenecks"
permalink: /en/2026/11/17/mlperf-61-deepseek-mfu-qwen-rl/
date: 2026-11-17T14:11:44+08:00
summary: "Recomputing DeepSeek-V3 model FLOPs on GB200, GB300, and Rubin from raw MLPerf v6.1 logs, and breaking down time to target, valid tokens, GPU-hours, and wait overhead in Qwen3.5-397B GRPO."
last_modified_at: "2026-12-22"
section: explainer
label: "Performance analysis"
tags: [MLPerf, DeepSeek, Qwen, MoE, Reinforcement Learning, Performance Modeling]
demo: false
sources:
  - title: "Official MLPerf Training v6.1 results"
    url: "https://results.mlcommons.org/training"
  - title: "Original MLCommons v6.1 submissions (pinned version)"
    url: "https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA"
  - title: "MLCommons DeepSeek-V3 reference implementation and training protocol"
    url: "https://github.com/mlcommons/training/blob/e309244f7f81ecb00da434cae98355a73fc50ff0/llm_moe_pretraining/nemo/README.md"
  - title: "MLCommons Qwen3.5-397B GRPO reference implementation and timing rules"
    url: "https://github.com/mlcommons/training/blob/e309244f7f81ecb00da434cae98355a73fc50ff0/llm_post_training/README.md"
translated_on: "2026-12-22"
source_sha256: "fa76967ae8698f6317619193b9ade396357fed93af54b5517ee322712fa1610b"
---

At 1,024 GPUs, Rubin delivers **1.96×** GB300's DeepSeek-V3 throughput, yet its model FLOPs utilization (MFU) against each chip's nominal dense FP8 peak is **17.8%**, well below GB300's **31.7%**. In Qwen3.5 GRPO with the same vLLM backend, Rubin's time-to-target speedup shrinks further to **1.26×**; the thousand-GPU run finishes sooner than 256 GPUs while burning roughly **3× the GPU-hours**. The two benchmarks have very different shapes. DeepSeek-V3 executes roughly fixed work every step, whereas Qwen3.5 GRPO waits on agent turns, valid trajectories, asynchronous queues, and weight syncs.

This teardown covers NVIDIA's submissions in MLPerf Training v6.1 Closed. GPU counts reflect devices actually allocated to each job (16 NVL72 racks house 1,152 GPUs; these runs use 1,024). Figures fall into three categories: official time-to-target results, log-derived quantities, and model estimates.

## 1. DeepSeek-V3: account for useful work per step before calculating MFU

This **671B MoE** benchmark continues training from a specified C4 checkpoint until validation loss hits ≤ 3.60, a separate task from the original paper's 14.8T-token run from scratch. All three thousand-GPU submissions use sequence length 4,096 and global batch 15,360, or **62,914,560 sequence-token positions** per step. All nine logs reach target at step 47 or 48, totaling about **2.96–3.02B** token positions. Throughput below divides total tokens by summed `tracked_stats.train_step_time`, keeping raw step timing separate from leaderboard minutes.

| 1,024 GPUs, NVIDIA submissions | Official minutes to target | Mean step | Cluster tokens/s | Tokens/s/GPU | Estimated model PFLOP/s/GPU | Estimated MFU vs. dense FP8 peak |
|---|---:|---:|---:|---:|---:|---:|
| GB200, [6.1-0045](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA/results/tyche-hsg_ngpu1024_ngc26.09_nemo_cudnnv9.27.0/deepseekv3_671b) | 12.360 | 15.57 s | 4.04M | 3,947 | 1.029 | **20.6%** |
| GB300, [6.1-0030](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA/results/theia-jhb_ngpu1024_ngc26.09_nemo_cudnnv9.26.1/deepseekv3_671b) | 8.033 | 10.11 s | 6.22M | 6,078 | 1.584 | **31.7%** |
| VR200 / Rubin, [6.1-0116](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA/results/hecate_ngpu1024_ngc26.09_nemo_cudnnv9.26.1/deepseekv3_671b) | 4.142 | 5.16 s | 12.20M | 11,918 | 3.106 | **17.8%** |

Measuring over the full raw `run_start → run_stop` window with each median log's actual sample count puts MFU at **20.4% / 31.4% / 17.4%**. Official leaderboard entries also apply a uniform scaling factor of roughly 1.0053 from the submission directory, so keep them separate from raw step times. Using official times, 256→1,024 GPU scaling efficiency is **97.7%** on GB300 and **97.3%** on Rubin (31.404 and 16.124 minutes at 256 GPUs)—measuring marginal gain from adding cards, distinct from per-GPU MFU.

### Deriving 260.64 GFLOP/token

The quick `6 × 37B` rule yields **17.5% / 27.0% / 15.1%**. To capture both MLA's sequence-length term and the single enabled MTP layer, I recomputed per-token FLOPs from the [DeepSeek-V3 reference architecture](https://arxiv.org/html/2412.19437v2) and logged tensor shapes. Counting 1 FMA = 2 FLOPs and backward as 2× forward, the numerator covers core model math (excluding activation recomputation, padding waste, optimizer, communication, norm, and softmax):

- Hidden width H=7168, 61 layers (3 dense, 58 MoE), Top-8 routing plus 1 shared expert. Dense FFN width is 18432 and each MoE expert is 2048, so both touch `3 × H × 18432` active three-matrix weights per token; MoE layers add a 256-way router projection.
- MLA Q/KV low ranks are 1536/512 across 128 heads (QK 192, V 128 per head), giving **187.105M** equivalent weights per layer for Q/K/V/O. With a 129,280 vocabulary, the main model touches about **36.625B** linear-equivalent weights per token; 1 MTP layer, its fusion projection, and the reused output head add **1.615B**, bringing linear training work to **229.44 GFLOP/token**.
- Taking causal attention as half a square, the QK+AV training term is `3 × 4096 × 128 × (192+128) × 62` = **31.21 GFLOP/token**. Together they total **260.64 GFLOP/token**, matching the scale of the ~**3.1 PFLOP/s/GPU** printed in public logs (the log's `MODEL_TFLOP` is likewise a software FLOP estimate, separate from a Tensor Core hardware counter).

The formula is `MFU_proxy = tokens/s/GPU × 260.64 GFLOP/token ÷ nominal dense FP8 peak per GPU`. Denominators are **5 / 5 / 17.5 PFLOP/s** from the [GB200 NVL72 specifications](https://www.nvidia.com/en-us/data-center/gb200-nvl72/), [Blackwell Ultra GPU datasheet (page 5)](https://dam-cdn.nvd.orangelogic.com/AssetLink/1k0p832eq8r5ca0u5383ie5o4tp3bst1.pdf), and [Rubin specifications](https://www.nvidia.com/en-us/data-center/vera-rubin-nvl72/). Blackwell's headline 10 PF figure is per-GPU 2:4 **sparse** FP8, which MoE routing does not trigger; NVIDIA's [DGX GB300 page](https://www.nvidia.com/en-us/data-center/dgx-gb300/) labels 720 PF/rack under a different convention, so I follow the GPU datasheet's explicit sparse/dense footnote. Dividing by 10 PF drops GB300 to 15.8%—always publish the denominator alongside denominator-independent PFLOP/s.

That denominator uses nominal dense FP8 peak. Although all three runs use MXFP8 on the main path, accumulation, auxiliary ops, and communication still touch other precisions. Rubin's nominal dense BF16 peak is 4 PF versus 2.5 PF on Blackwell. As a sensitivity check, assume 20% of useful FLOPs run in BF16 and 80% in FP8, with ideal serial time `Σ(F_precision / peak_precision)`: the three systems move to **24.7% / 38.0% / 29.7%**. That 20% split is purely a sensitivity input, and runtime execution is not necessarily strictly serial.

### How much the system changes explain

Moving from GB200 to GB300 leaves nominal dense FP8 peak unchanged yet lifts effective throughput by **1.54×**—proof that memory capacity, parallel layout, and implementation move efficiency substantially. All three runs use PP4 / EP32 / CP1 (vPP4). GB200 runs TP2 with selective MLP recomputation; GB300 and Rubin run TP1 with that recomputation disabled in the submitted configs. Nominal HBM is ~186 GB / 8 TB/s on GB200, ~279 GB / 8 TB/s on GB300, and 288 GB / 19.2 TB/s on Rubin, creating headroom for lower TP and less recompute. Inter-node networks and software versions shifted at the same time—Tyche runs CX7 InfiniBand, Theia CX8 Ethernet, and Hecate CX8 InfiniBand—so these logs bundle the individual effects together. On NVLink, both Blackwell generations list 1.8 TB/s/GPU; Rubin's product spec lists 3.0 TB/s while its launch blog cites 3.6 TB/s, with measured link speed omitted from the submission. Details are in the [three system descriptions](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA/systems) and [three DeepSeek configurations](https://github.com/mlcommons/training_results_v6.1/tree/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA/benchmarks/deepseekv3_671b/implementations).

Rubin nearly doubles per-GPU model PFLOP/s, while its FP8 peak jumps 3.5× and nominal HBM bandwidth rises 2.4×. The crude `FP8 peak/HBM peak` balance point shifts from **625** to about **911 FLOP/byte**. Alongside tighter arithmetic-intensity pressure, EP dispatch/combine, pipeline bubbles, operator precision, and GPU clocks all shape step time. The submitted configs lack counters for cross-rack traffic, effective A2A bandwidth, or peak clocks: matching EP32 still yields different communication times, and the **82.2%** gap below **17.8%** spans all of these losses rather than pure GPU idleness.

## 2. Qwen3.5 RL: time to target comes first, decode tok/s second

Qwen3.5-397B-A17B starts from a pretrained checkpoint and runs GRPO on multi-turn SWE tasks in R2E-Gym, calling tools and collecting test-pass rewards. Evaluation uses a fixed held-out set of 251 tasks with 4 samples per task, counting a task solved if at least one sample passes. **pass@4 ≥ 0.69** therefore requires at least **174/251** tasks (distinct from mean training reward or 4/4 passes).

One timing rule matters enormously: the leaderboard picks the first checkpoint that clears offline validation, then **backdates the stop clock to that checkpoint's last weight update**. Checkpointing and offline eval sit outside the scored window, while prep and queueing depend on `run_start`. For production deployments, track submit-to-verified time separately. In the three thousand-GPU median logs, offline `eval_start → eval_stop` took **227 / 251 / 145 seconds**. GB300's median raw log took roughly **26.33 minutes** from `run_start` to recorded pass@4 versus **13.78 minutes** on the leaderboard, with checkpoint writing and offline job switching filling part of the gap.

### Time to target and GPU-hours for matched backend and submitter

| GPUs / generation backend | GB300 time / allocated GPU·h | Rubin time / allocated GPU·h | Rubin speedup |
|---|---:|---:|---:|
| 64 / vLLM (0035, 0122) | 42.48 min / 45.31 | 32.18 min / 34.33 | 1.32× |
| 64 / TensorRT-LLM (0034, 0121) | 36.99 min / 39.46 | 25.93 min / 27.65 | 1.43× |
| 256 / vLLM (0040, 0131) | 20.11 min / 85.82 | 14.33 min / 61.15 | 1.40× |
| 512 / vLLM (0043) | 14.52 min / 123.89 | No counterpart | — |
| 1,024 / vLLM (0031, 0118) | 13.78 min / 235.22 | 10.94 min / 186.77 | **1.26×** |
| 1,024 / TensorRT-LLM (0117) | No counterpart | **10.44 min / 178.26** | — |

Allocated GPU·h equals GPU count × leaderboard hours over the scored window (separate from billed time, active time, and energy). At 1,024 GPUs, **10.44 vs. 13.78 minutes** is a cross-stack **1.32×** gap (Rubin TRT-LLM vs. GB300 vLLM), whereas the matched-backend hardware gain stays **1.26×**. Marginal returns flatten sharply near a thousand cards: GB300 from 512 to 1,024 saves just **44 seconds** while raising GPU·h by **90%**; Rubin from 256 to 1,024 saves **3.39 minutes** while pushing GPU·h to **3.05×**. Scaling efficiency from 256 to 1,024 drops to **36.5%** on GB300 and **32.7%** on Rubin. Use these numbers to size a cluster against a latency budget: within these vLLM submissions, a 15-minute target already fits on 512 GB300 or 256 Rubin GPUs.

### Thousand-GPU logs: 256 GPUs train, 768 generate

All three thousand-GPU configs run **32 prompts × 16 trajectories = 512/step** across disaggregated pools of **256 actor + 768 rollout GPUs**, hitting target at step 10. The 5,120 consumed items are nominal trajectory slots (counting slots regardless of problem uniqueness, pass status, or gradient contribution). The table selects the median leaderboard-time log out of three per config; valid tokens accumulate over steps 1–10, while phase timings cover only the first 9 steps to avoid step 10 checkpoint writes (all times in seconds).

| 1,024 GPUs | Raw median log / pass@4 | Trajectory slots/s (leaderboard window) | Approx. valid loss tokens/s (leaderboard window) | Outer time, first 9 steps | Policy training | Exposed generation | Weight sync | Actor MFU (mixed-precision estimate) | Decode MBU (measured / scenario) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GB300 vLLM | [result_1](https://github.com/mlcommons/training_results_v6.1/blob/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA/results/theia-jhb_ngpu1024_nemo_rl_vllm/qwen35_397b_grpo/result_1.txt) / .7570 | 6.19 | 34,001 | 451.0 | 295.7 | 109.8 | 31.6 | **7.0–8.9%** | Unreported; example **10.6%** |
| Rubin vLLM | [result_0](https://github.com/mlcommons/training_results_v6.1/blob/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA/results/hecate_ngpu1024_nemo_rl_vllm/qwen35_397b_grpo/result_0.txt) / .7410 | 7.80 | 43,502 | 378.8 | 237.2 | 104.3 | 24.9 | **4.8–6.3%** | Unreported; example **4.4%** |
| Rubin TRT-LLM | [result_1](https://github.com/mlcommons/training_results_v6.1/blob/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA/results/hecate_ngpu1024_nemo_rl_trtllm/qwen35_397b_grpo/result_1.txt) / .7570 | 8.17 | 44,868 | 401.6 | 234.4 | 89.7 | 70.3 | **4.9–6.4%** | Unreported; example **4.4%** |

Cumulative `global_valid_toks` totals about **28.12M / 28.56M / 28.12M**, or **33.2 / 42.5 / 43.8 loss tokens/s/GPU** across the full 1,024-GPU allocation. That counter merges token and sample masks to track tokens entering loss normalization (separate from full forward/backward inputs, total generated tokens, and training FLOPs). All three runs cleared validation at the first eligible checkpoint (step 10), so the spread in pass@4 reflects single-run noise rather than a model-capability ranking.

The two pools overlap. `exposed generation` captures generation and data waiting visible on the training critical path (buffer starvation is already folded inside, and nested timers keep column sums from matching outer step time). On matched vLLM, Rubin cuts nine-step policy time by **58.6 s (20%)**, yet exposed wait drops only **5.4 s (5%)**, pushing its share from **24.3% to 27.5%**—faster compute exposes the unhidden rollout tail. On Rubin, TRT-LLM trims nine-step wait relative to vLLM, spends longer on weight sync, and finishes the first nine steps slower overall, yet wins official time to target; initial trajectories, timing boundaries, and step 10 shift the outcome, making these phases useful diagnostics.

The rollout pool exposes one verifiable capacity figure: representative workers in the thousand-GPU vLLM logs report **159.46 GiB** (GB300) and **161.0 GiB** (Rubin) available for KV cache. Those are static allocation budgets; actual KV usage, HBM bandwidth, access speed, and concurrency need separate measurements.

Two log labels require checking the source code. First, in the submitted [NeMo RL throughput implementation](https://github.com/NVIDIA-NeMo/RL/blob/a6ec8a93df4062e5991e225166f60ea981d170e3/nemo_rl/algorithms/utils.py#L797-L909), generation `Tokens/sec` divides `total_num_tokens` by asynchronous wall time spanning policy, logprobs, and exposed wait rather than pure decode GPU duration. Second, `Training Worker Idle Time Ratio` **returns 0** whenever exposed wait exceeds **0.1 seconds**—read a zero there with that branch in mind.

### Back-computing actor MFU and decode MBU across two separate pools

**Actor MFU covers the first 9 steps and the 256 training GPUs only.** The [pinned NeMo RL code](https://github.com/NVIDIA-NeMo/RL/blob/a6ec8a93df4062e5991e225166f60ea981d170e3/nemo_rl/algorithms/grpo.py#L5754-L5790) logs full input tokens via expanded `input_lengths`. Multiplying each step's `Policy Training (Tokens/sec/gpu)` by `policy_training_time × 256` reconstructs roughly **135.86M / 137.20M / 136.83M** input tokens, or **1,795 / 2,260 / 2,280 tokens/s/training GPU**. This proxies forward/backward work including dialogue context (distinct from loss tokens, padded kernel execution, and generated output).

Modeling from the [pinned Qwen checkpoint architecture](https://huggingface.co/Qwen/Qwen3.5-397B-A17B/blob/8472618112abcbd45acbcdc58436aff4233c23f7/config.json): 60 MoE layers (Top-10 plus shared expert), 45 Gated DeltaNet layers, and 15 full-attention layers, with actor MTP=0 logged. Work per input token comes to **98.8 + 0.00073728 × L_eff GFLOP**, with routed expert linear ops contributing ~**45.3 GFLOP**. The constant covers experts, shared FFN, attention and GDN projections, output head, and GDN recurrence approximation; the quadratic term takes the causal half triangle with `L_eff = ΣL² / ΣL`. Without per-sequence lengths in the logs, the range treats each expanded trajectory as one attention segment and spans mean input lengths of **29.5–29.8K** up to the **65,536** context limit, omitting fine-grained padding, recomputation, optimizer, and frozen-parameter effects.

The [submitted precision recipe](https://github.com/mlcommons/training_results_v6.1/blob/d5458b9f8c3c4a767e6f2c894b008cb95200e6f7/NVIDIA/benchmarks/qwen35_397b_grpo/implementations/theia-jhb_ngpu1024_nemo_rl_vllm/conf/te_routed_mxfp8_fwd_bwd.yaml) runs routed expert matrices in MXFP8 and approximates the rest at BF16 nominal peak. Mixed-precision MFU uses `tokens/s/training GPU × [F_MXFP8 / P_dense_FP8 + (F_total − F_MXFP8) / P_dense_BF16]`, keeping actor communication inside elapsed wall time rather than FLOPs. Estimated effective compute lands at **216–264 / 273–333 / 275–335 TFLOP/s/training GPU**. Against the same uniform dense FP8 denominator used for DeepSeek, those figures become **4.3–5.3% / 1.6–1.9% / 1.6–1.9%**. Both sets remain software estimates.

**Decode MBU requires DRAM counters missing from public logs.** Measuring it properly means computing `Σ(actual HBM bytes read + written) / Σ(per-GPU HBM peak × seconds in the same window)` over decode-active windows, pairing CUPTI/Nsight DRAM byte counters with engine traces that split prefill from decode. The public logs omit those byte counters as well as per-engine decode batch sizes, iteration times, and context lengths.

Here is a reproducible sensitivity scenario holding load identical across all three rows: **TP8, 16 active sequences advanced per replica per decode iteration, 8,192 prior context, and 20 ms per iteration**. With uniform independent Top-10 routing, each layer reads roughly `512 × [1 − (1 − 10/512)^16] ≈ 139` distinct experts. Counting MXFP8 routed weights (~1 scale byte per 32 weights), BF16 remaining projections, shared expert, and output head, and `3 × 4096 × 1024` weights per expert totals **125.4 GB/iteration/replica**. BF16 KV logical reads/writes across 15 full-attention layers equal `16 × (8192+1) × 15 × 2(K/V) × 2 heads × 256 × 2 bytes` ≈ **4.0 GB**. One read and write of FP32 state across 45 GDN layers equals `16 × 45 × 64 × 128² × 4 bytes × 2` ≈ **6.0 GB**. The **135.5 GB** total divided by `8 × 20 ms` gives **0.85 TB/s** workload-equivalent bandwidth per GPU—**10.6%** of GB300's 8 TB/s nominal HBM peak and **4.4%** of Rubin's 19.2 TB/s. This baseline omits TP8 KV head replication, activation traffic, cache hits, routing skew, and kernel fusion, so the two Rubin backends share the same 4.4% reference value while actual runtime MBU varies by engine.

### Recomputing the raw logs

Parse the JSON following each `:::MLLOG`. For DeepSeek, extract `tracked_stats.value.train_step_time` and aggregate three logs as `step records × 15360 × 4096 / Σ(step_time) / 1024`; for the raw time-to-target window, use `run_stop.metadata.samples_count × 4096` as the numerator. For RL, pick the median log by `(run_stop.time_ms - run_start.time_ms)/1000`, find the passing step with `samples_count / global_batch_size`, sum `tracked_stats.value.global_valid_toks` by step, and separately sum `train_step_time`, `policy_training_time`, `exposed_generation_time`, and `weight_sync_time` over steps 1–9 (dropping post-target step 11).

## 3. How to benchmark next to guide hardware selection and parallel layout

1. **DeepSeek-style pretraining: calibrate effective model PFLOP/s first, then hunt bottlenecks.** Hold sequence length, batch, precision, EP/TP/PP layout, and GPU clocks constant, testing TP1 vs. TP2 and MLP recomputation separately. Log Tensor Core activity, actual HBM read/write bytes, MoE token distribution, and exposed A2A per step. Separate NVLink and NIC TX/RX counters and divide by directional peak. Align Nsight/CUPTI, DCGM, and switch-port time series against loaded microbenchmarks, tracking GPU·h, effective model PFLOP/s, bandwidth, and MFU separately.
2. **RL training: measure quality and cost before sizing pools.** Anchor on time to the first qualifying checkpoint, allocated GPU·h, and—in production—time to verified evaluation. Fix model, tasks, samples per task, seed, context, and tool timeouts, then log trajectories consumed, prompt groups with positive-reward variance, retained loss-mask tokens, overlength/failed/stale discard rates, and trajectory freshness. Generating verbose output faster often slows training down.
3. **Treat decode throughput as a diagnostic with at least two denominators.** Pull delivered assistant output tokens directly from the serving engine (excluding prompts, tool outputs, and rejected speculative tokens), then divide separately by full rollout-pool wall time and per-GPU decode-active time: the first folds in tool waits, queues, and idleness; the second isolates engine capability. Pair those with TTFT, TPOT, uncached prefill tokens, KV occupancy/preemption, tool-queue p95/p99, test-sandbox CPU/IO, and link bytes and pauses per refit. Public logs omit 768-GPU pure decode throughput over the scored window, HBM%, NVLink%, Tensor Core active %, and joules per target, and explicitly state this Qwen config lacks the built-in FLOPs tracker—the actor MFU above comes from standalone modeling rather than `loss tokens × 6×17B` or total 1,024-GPU job time.
4. **Sweep pool ratios and the long tail in round one.** Fix total nodes, quality protocol, and task budget; sweep actor:rollout splits and environment CPU concurrency on the same seed set; plot the Pareto frontier of time to target vs. GPU·h. When the trainer waits on buffers, synchronized traces separate slow decode from slow tools or sandboxes. When buffers stay full or hit age caps, I would trim wasted generation, shorten refits, or add actor throughput before throwing more rollout GPUs at the job.

**Conclusion:** Two pairs of numbers carry the most weight from this round. For DeepSeek at 1,024 GPUs, effective training rates of **1.58 PFLOP/s/GPU on GB300 and 3.11 on Rubin** calibrate MoE training models. For Qwen3.5 RL on matched vLLM, **13.78 → 10.94 minutes and 235 → 187 GPU·h** calibrate cost to target. Decode throughput, HBM bandwidth, and communication counters explain why; these two system-level results settle hardware choice and sizing.
