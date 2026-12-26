---
title: "AI Daily: NVIDIA releases SoloSpec weights, and Ascend turns expert skew into a tunable knob"
date: 2026-12-13T05:37:00+08:00
summary: "Nemotron Lightning drafts and verifies with the same model; Megatron and TorchTitan update their pretraining starting points. Also: an EP skew benchmark, a faster video vision tower, and what the Hermes Agent release actually covers."
last_modified_at: "2026-12-22"
section: daily
label: "AI News"
tags: [Inference, Training, MoE, Agents]
demo: false
permalink: /en/2026/12/13/ai-daily-solospec-moe-load-megatron/
translated_on: "2026-12-22"
source_sha256: "13293aec2da8e1ce122957b2e1d6cd9fdd4b0554a9478117cc69061e9358c442"
sources:
  - title: "NVIDIA: Nemotron Lightning SoloSpec release model card"
    url: "https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-SoloSpec/tree/39f3dce71e774b4536bff9977cb1c730a43c2847"
  - title: "Megatron-LM: MiniMax-M3 text pretraining recipe"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/10421"
  - title: "Megatron-LM: Qwen3.8-Flash-Next text pretraining recipe"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/10431"
  - title: "Megatron-LM: Inkling 2 Small text pretraining recipe"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/10439"
  - title: "TorchTitan: Native Inkling 2 Small text decoder"
    url: "https://github.com/pytorch/torchtitan/pull/6494"
  - title: "vLLM Ascend: Benchmark control for EP assignment skew"
    url: "https://github.com/vllm-project/vllm-ascend/pull/25777"
  - title: "SGLang: Batch equal-length vision SDPA segments"
    url: "https://github.com/sgl-project/sglang/pull/57254"
  - title: "Nous Research: Hermes Agent v1.0.3"
    url: "https://github.com/NousResearch/hermes-agent/releases/tag/v1.0.3"
---

This issue covers December 12 at 05:37 to December 13 at 05:37 Beijing time (UTC+8), and all GitHub times are converted to Beijing time. The numbers below come from contributors' and vendors' own tests.

## 1. NVIDIA releases a SoloSpec adapter and scorer for Nemotron Lightning

**The model card gives December 12 as the release date; the paired files were committed on December 13 at 02:06 Beijing time.** The `litetree-v2` package contains a rank-512 LoRA and a matching LiteTree scorer, targeting Nemotron 3.5 Lightning 30B-A3B NVFP4.

The mechanism is neat. During drafting, LoRA is switched on and the model predicts several masked positions in parallel. During verification, LoRA is switched off and the proposals go back to the same frozen target model, which checks them one by one in causal order. The card also lists the matching target and adapter revisions, plus file checksums.

**Why it matters:** The downloadable adapter is the **5,000-step** one, while the paper's main performance curves use the **70,000-step** checkpoint. The paper's speedups belong to the latter; you have to measure what the released package actually gets you.

NVIDIA published one GB200 smoke test. A short Fibonacci case ran four rounds and accepted **24/28** draft tokens in total, and both greedy and fixed-seed sampled outputs matched autoregressive decoding. In a separate 48-token case, repeating the same sampled request occasionally changed the third token, and that persisted with prefix caching off and a warmed-up worker.

For acceptance I would test three things separately: output agreement on individual cases, correct sampling distribution, and token-by-token reproducibility under a fixed seed. This smoke test passed the first and exposed a problem with the third.

## 2. Megatron-LM adds native pretraining recipes, but the measured runs are far smaller than the targets

**Between 08:06 and 18:58 on December 12, Megatron-LM main merged text pretraining recipes for MiniMax-M3, Qwen3.8-Flash-Next, and Inkling 2 Small.** The recipes are ported from Megatron Bridge and can now be launched directly inside Megatron-LM.

MiniMax-M3 targets **256×H100 with TP2/PP4/EP32**. The comparison used to measure FP32 gradient-reduction overhead, however, ran on **32×H100 with 8 of 60 layers and EP8**. On that cut-down model, the mainline FP32 path averaged **740.8 ms/step** and the BF16 path with the Core fix averaged **713.3 ms/step**, a gap of about **3.8%**. That is the author's own two-run comparison.

**Why it matters:** A recipe tells you how to split parallelism, configure the optimizer, and restore weights; full-scale throughput, memory, and convergence need their own data. Qwen3.8-Flash-Next follows the same pattern: the target configuration is **32×GB200 with BF16/Muon**, but numerical alignment was done on **8×H100 with 4 of 48 layers**. When planning training runs, I recommend logging recipe parameters, reduced-model measurements, and target-scale validation in three separate columns.

## 3. TorchTitan adds an Inkling 2 Small text decoder, and FlexAttention cuts activation cost

**TorchTitan #6494 merged to main on December 12 at 16:25.** The new path expresses the learned positional bias with FlexAttention and recomputes the bias table in the backward pass. On the parallelism side it currently supports FSDP and all-to-all EP; TP, CP, and PP are not yet supported.

The author's per-component numbers: forward plus backward for one BF16 attention layer at 8K tokens on GB200 takes **174–176 ms / 51 GiB** in eager mode and **14.5–28 ms / 3.9–4.3 GiB** with Flex. These are single-layer attention numbers; full-model throughput has to be measured on its own.

For correctness there is a separate BF16 weight-slice test containing just one layer plus the real embedding and output head. Against the HF implementation, the logits differ by **0.42% relative L2**, and top-1 matches at all **16/16** tested positions.

**Why it matters:** The fast path changes the rounding order of intermediate results. Matching top-1 covers forward outputs only; gradients and long-run training parity need their own checks. Before rolling it out, I would compare activation peaks, gradient deviation, and full step time on the same batch, and keep single-layer gains and whole-step gains in separate records.

## 4. Controlled EP skew on Ascend: total throughput barely moves, P95 TTFT rises 19.2%

**vLLM Ascend #25777 merged to main on December 12 at 23:14.** A new parameter sets a ratio: for each layer and step, the number of token-to-expert assignments received by the busiest EP rank divided by the mean across ranks. A synthetic router tilts traffic toward one rank; the default of **1.0** remains the balanced baseline.

The author tested on **2×910C, Qwen3-30B-A3B BF16, EP2, eager**, with 256 input / 64 output tokens at concurrency 16. Raising the ratio **from 1.0 to 2.0** sent every expert assignment to the same rank. Output rate went from **135.29→134.66 tok/s**, essentially flat, while the mean of two runs' P95 TTFT went from **462.43→551.00 ms (+19.2%)**. Skew counts came from a separate short-request probe, run apart from the timed tests.

**Why it matters:** The value of synthetic skew is that topology and model stay fixed while you sweep a single variable, the peak-to-mean ratio of routed assignments. This small result shows that MoE inference acceptance based on output rate alone will miss problems; record the peak-to-mean ratio, local expert latency, and tail TTFT together. How large the penalty is under real routing distributions and wider EP is something to re-sweep on your own traffic.

## 5. SGLang vision tower: batch equal-length video segments and drop per-block readbacks

**SGLang #57254 merged to main on December 12 at 15:04.** There are two changes. First, the SDPA path of the Qwen3-VL-family vision tower reuses segment offsets already on the CPU, so each vision block no longer copies them back from the GPU. Second, equal-length segments are merged into a single call, provided that both the single-segment and batched routes land on a qualifying Flash SDPA kernel.

The contributor tested Qwen3.5-35B-A3B on one **RTX 5090** with a video made of **251,680 patches**. Vision-tower time went from **1,796→1,580 ms (−12%)**, with bitwise-identical output and unchanged peak memory.

**Why it matters:** Media encoding can also be dragged down by host synchronization and lots of small kernels, and this PR is a good example. The number is vision-tower time for a fixed patch layout; end-to-end video TTFT has to be measured separately. Mixed short and long segments, non-Flash backends, and other GPU paths need their own tests.

## 6. Hermes Agent v1.0.3: Windows updates now shut down the background gateway first

**Nous Research published stable v1.0.3 on December 13 at 04:35.** The maintainers say this release folds roughly **372 merged PRs** since v1.0.2 into the desktop app, CLI, Docker, and Hermes Cloud, with fully curated release notes deferred to v1.1.0. Starting with v1.0.3, the Windows in-app updater winds down the background gateway first, fixing the old problem where upgrades got stuck on a gateway that was still running. The release notes also state that one Linux desktop E2E test failed and was waived at release time.

**Why it matters:** When an agent lives in the background, a successful package update and a half-finished task that picks up where it left off are two different things. If you want it on duty long-term, validate queue, connection, and recovery behavior across an update with a noncritical task first. The stable tag has exceptions too: one Linux desktop test was waived to let it ship.
