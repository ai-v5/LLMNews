---
title: "AI Daily: NVIDIA releases SoloSpec weights, and Ascend makes expert skew a benchmark control"
date: 2026-12-13T05:37:00+08:00
summary: "Nemotron Lightning drafts and verifies with one model. Megatron and TorchTitan update their starting points for pretraining. Plus controlled EP skew, vision-tower timing, and the boundaries of a Hermes Agent release."
section: daily
label: "AI News"
tags: [Inference, Training, MoE, Agents]
demo: false
permalink: /en/2026/12/13/ai-daily-solospec-moe-load-megatron/v1/
translated_on: "2026-12-13"
source_sha256: 0f49da6041d6f37d5caebd8006c32367c03087723160e48be28f2c6d632d562b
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
layout: post
lang: en
version_of: /en/2026/12/13/ai-daily-solospec-moe-load-megatron/
alternate: /2026/12/13/ai-daily-solospec-moe-load-megatron/v1/
---

Verification window: December 12 at 05:37 to December 13 at 05:37 Beijing time (UTC+8). GitHub times below use Beijing time. Contributor and vendor measurements are not independent reproductions.

## 1. NVIDIA releases a SoloSpec adapter and scorer for Nemotron Lightning

**NVIDIA's model card dates the release December 12; the paired artifacts were committed on December 13 at 02:06 Beijing time.** The `litetree-v2` release contains rank-512 LoRA and a matched LiteTree scorer for the Nemotron 3.5 Lightning 30B-A3B NVFP4 target. Drafting enables LoRA to propose several masked positions in parallel. Verification disables LoRA and hands the proposals to the same frozen target to check causally. The card includes compatible revisions and file checksums.

**Why it matters:** The release contains the **5,000-step** adapter, whereas the paper's main performance curves use the **70,000-step** checkpoint. Do not attribute those speedups to the downloadable package. In NVIDIA's GB200 smoke test, a short Fibonacci prompt accepted **24/28** draft tokens in four rounds; greedy and fixed-seed sampled outputs matched autoregressive decoding. Repeating a different 48-token sampled case sometimes changed the third token, even on a primed worker with prefix caching disabled. Single-case agreement, distributional correctness, and token-by-token repeatability for a fixed seed are three different acceptance tests.

## 2. Megatron-LM adds native pretraining recipes; the measured runs are smaller

**Between 08:06 and 18:58 on December 12, Megatron-LM main received text pretraining recipes for MiniMax-M3, Qwen3.8-Flash-Next, and Inkling 2 Small.** Ported from Megatron Bridge, the recipes run within Megatron-LM. MiniMax-M3 targets **256×H100, TP2/PP4/EP32**; the comparison that measured the cost of FP32 gradient reduction used **32×H100, 8 of 60 layers, EP8**. In this cut-down run, the mainline FP32 path averaged **740.8 ms/step**, versus **713.3 ms/step** for BF16 with a Core fix, a difference of about **3.8%** across the contributor's two-run comparison.

**Why it matters:** A recipe gives parallelism, optimization, and initialization settings, not full-scale throughput, memory, or convergence results. The Qwen3.8-Flash-Next recipe targets **32×GB200 with BF16/Muon**, but its numerical comparison used **8×H100 and 4 of 48 layers**. Track target configurations, reduced-model measurements, and full-scale validation separately.

## 3. TorchTitan adds Inkling 2 Small with lower attention activation cost

**TorchTitan #6494 merged to main on December 12 at 16:25.** The native text decoder uses FlexAttention for learned positional bias, and recomputes the bias table during backward. It supports FSDP and all-to-all EP, but not TP, CP, or PP. For one BF16 attention layer on GB200 at 8K tokens, the contributor reports **174–176 ms / 51 GiB** with eager and **14.5–28 ms / 3.9–4.3 GiB** with Flex for forward and backward. This is layer-level, not full-model throughput. In a separate BF16 comparison with real embeddings, the output head, and one layer, logits differed from HF by **0.42% relative L2**, with identical top-1 at **16/16** tested positions.

**Why it matters:** The fast path changes rounding order. Matching top-1 does not establish gradient or long-run parity. Measure activation peaks, gradient differences, and model step time on the same batch instead of treating a layer-level gain as a whole-step gain.

## 4. Controlled EP skew on Ascend leaves throughput near flat but raises P95 TTFT by 19.2%

**vLLM Ascend #25777 merged to main on December 12 at 23:14.** An opt-in synthetic router can set the ratio of the busiest EP rank's received token-to-expert assignments to the mean over EP ranks for that layer and step. The **1.0** default stays evenly balanced; higher ratios shift assignments toward one rank. In a contributor test on **2×910C, Qwen3-30B-A3B BF16, EP2, eager**, with 256 input tokens, 64 outputs and concurrency 16, raising the ratio **from 1.0 to 2.0** sent all routed assignments to one rank. Output rate was **135.29→134.66 tok/s**, while the average of two runs' P95 TTFT rose from **462.43 to 551.00 ms (+19.2%)**. Assignment counters came from a separate short-request probe, not the timed runs.

**Why it matters:** Synthetic skew allows a sweep that holds topology and model fixed. The small test shows why acceptance should track assignment skew, local expert latency, and tail TTFT alongside output rate. It does not predict the penalty under real routing or wider EP.

## 5. SGLang batches equal-length video segments and avoids per-block index reads

**SGLang #57254 merged to main on December 12 at 15:04.** The Qwen3-VL-family vision tower's SDPA path reuses CPU-side segment offsets instead of copying GPU offsets back for each vision block. It combines equal-length segments into one call only when both the single-segment and batched routes select qualifying Flash SDPA. On one **RTX 5090**, the contributor reports that Qwen3.5-35B-A3B's vision tower took **1,796→1,580 ms (−12%)** for a video with **251,680 patches**, with bitwise-identical output and unchanged peak memory.

**Why it matters:** Host synchronization and many little launches can also bottleneck media encoding. The result is vision-tower time for a fixed patch layout, not end-to-end video TTFT. Mixed segment lengths, fallback SDPA backends, and other GPU paths need separate measurements.

## 6. Hermes Agent v1.0.3 drains the Windows background gateway before updating

**Nous Research published stable v1.0.3 on December 13 at 04:35.** The maintainers say the release brings together about **372 merged PRs** since v1.0.2 across desktop, CLI, Docker, and Hermes Cloud. More detailed curated notes are deferred to v1.1.0. Starting with v1.0.3, the Windows in-app updater winds down the background gateway before installation, addressing the older failure while the gateway remained active. The release notes disclose that one failed Linux desktop end-to-end test was waived at publication.

**Why it matters:** A resident agent can update successfully without resuming work that was in progress. For an agent expected to stay on duty, first test queues, connections, and recovery with a noncritical task. The stable tag does not mean every platform test passed.
