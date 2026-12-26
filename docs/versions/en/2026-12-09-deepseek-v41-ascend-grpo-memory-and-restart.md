---
title: "DeepSeek-V4.1-Flash on 64 Ascend chips: what fits in memory, and why GRPO cannot resume"
date: 2026-12-09T05:36:00+08:00
summary: "A code walkthrough of a 100-step colocated GRPO pilot: packed tokens, model-owned CP4, a chunked vocabulary head and host-swapped Adam state."
section: explainer
label: "Training Systems"
tags: [DeepSeek, Ascend, GRPO, RL]
demo: false
permalink: /en/2026/12/09/deepseek-v41-ascend-grpo-memory-and-restart/v1/
translated_on: "2026-12-09"
source_sha256: 387d70fbc3e519bda04f27d828d0bb4837a91d814d556d2685dd7761b87acf5e
sources:
  - title: "verl PR #9104: reported validation"
    url: "https://github.com/verl-project/verl/pull/9104"
  - title: "Pinned launch recipe"
    url: "https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/examples/ascend_extras/grpo_trainer/run_deepseek_v4_1_flash_fsdp_turbo.sh"
  - title: "Pinned training engine"
    url: "https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/verl/workers/engine/fsdp/fsdp_turbo_dsv41_impl.py"
  - title: "Pinned optimizer"
    url: "https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/verl/workers/engine/fsdp/utils/dsv41_swap_optim.py"
layout: post
lang: en
version_of: /en/2026/12/09/deepseek-v41-ascend-grpo-memory-and-restart/
alternate: /2026/12/09/deepseek-v41-ascend-grpo-memory-and-restart/v1/
---

Public sources checked through December 9, 2026 at 05:36 Beijing time (UTC+8). Code review pinned to verl PR #9104 revision `b971505a`; the PR is open. The reported run is not an independently verified rerun of that revision.

**The most useful result is how a colocated 64-chip run makes room in memory, and where it stops short of being resumable.** A public verl proposal puts DeepSeek-V4.1-Flash training and generation on the same Ascend devices. The authors report 100 GRPO steps. The code explicitly disables training checkpoints in this recipe. This is a concrete pilot, not a long-running production configuration.

## 1. Why are there two sets of 64 ranks?

| What to check | What the public PR or script shows | What it does not establish |
| --- | --- | --- |
| Physical deployment | Four nodes with 16 Ascend chips each; trainer and rollout colocated on 64 physical chips | Two sets of 64 ranks are not two separate clusters or 128 chips for accelerator-hour accounting |
| Trainer ranks | FSDP 64, TP 1, EP 64 and KV-AllGather CP4 in the launcher | Do not multiply these settings to calculate the device count; the script does not show the physical traffic topology |
| Generation ranks | vLLM defaults to TP 8 × DP 8 and EP 64 on the same chips | These are not the trainer's parallelism settings |
| Workload | The authors report DAPO-Math-17K, training batch size 64, a maximum response length of 6,144 tokens and 100 GRPO steps. Launcher defaults also include a 2,048-token prompt cap and eight samples per prompt | 6,144 is a response allowance, not the longest observed response or the model context limit. Do not turn caps into measured training tokens |
| Validation | Authors report step-time and loss parity against their internal reference | No public absolute step time, full curves, accelerator-hours or peak memory; no defensible MFU or speed ranking |

Colocation means both workloads share one hardware pool. It does not give each workload 64 fully utilized chips all the time. Measure generation, reference-model log-prob calculation, actor updates and weight refresh separately. Look at overlaps and waits, and distinguish generated tokens from tokens contributing to the loss.

Evidence: [PR validation](https://github.com/verl-project/verl/pull/9104) · [Pinned launcher](https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/examples/ascend_extras/grpo_trainer/run_deepseek_v4_1_flash_fsdp_turbo.sh).

## 2. What gets smaller on the path to the loss?

![Training data flow: packing, CP4, chunked log-probs and the training update; Adam state is swapped from host memory.]({{ '/assets/en/2026-12-09-dsv41-grpo-flow.svg' | relative_url }})

**Document-aware packing.** Think of TND here as one row of token positions with document boundaries attached. The model first rounds each document up to a multiple of its own compression unit; it does not pad every document to the same maximum. For an illustration, lengths 5 and 9 at alignment 4 become 8 and 12, or 20 positions in total. Padding both to the longest aligned length requires 24. The engine removes each document's padding tail before the loss, using the original offsets. This example shows the layout, not the actual compression multiple or measured savings.

**Model-owned CP4.** verl passes a packed stream with boundary metadata to the model's FSDP-Turbo runtime. That runtime decides the slice for each CP rank, and attention obtains the information it needs via KV AllGather. The engine enables a gradient-aware output gather to realign the results with training tokens. This is not an additional Ulysses group. The code also rejects image inputs in packed multi-rank CP; the vision path separately requires CP1. CP reduces the local token work per rank at a communication and alignment cost; CP4 does not imply fourfold memory savings or speed.

**Vocabulary scoring in chunks.** Normalizing the probability of a selected token still requires the vocabulary. Processing chunks of token positions avoids keeping scores for the entire microbatch in FP32 HBM at once. For 8,192 positions and a vocabulary of 129,280, the fully materialized tensor alone would be 8,192 × 129,280 × 4 bytes, or about **3.95 GiB**. That is illustrative tensor size, not measured memory saved per chip. CP, chunk size, activations and temporary operator buffers affect the peak. The chunked path also uses one temperature for the whole packed microbatch, not different per-sample temperatures.

Evidence: [Pinned training engine](https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/verl/workers/engine/fsdp/fsdp_turbo_dsv41_impl.py) · [Launcher and dependencies](https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/examples/ascend_extras/grpo_trainer/run_deepseek_v4_1_flash_fsdp_turbo.sh).

## 3. Why does saving memory not make the job resumable?

Parameters and gradients stay on the device. Adam's history, such as its first and second gradient moments, lives in host memory. The optimizer brings state over in batches for an update and writes it back. **This changes where optimizer state lives; it does not turn parameters, gradients or training math into 2-bit values.** Check host capacity, effective copy bandwidth, transient HBM, NUMA placement and stalls during updates.

This version associates authoritative host state with the live parameter objects. Restarting creates new objects; without a stable parameter and shard mapping, the history cannot be restored reliably. The device-side placeholders do not contain the true values. The optimizer therefore refuses save and load, and the launcher sets `trainer.save_freq` to `-1`. Even a separate model-weights snapshot would not let the same GRPO job continue faithfully.

**Refreshing vLLM weights is different from saving a training checkpoint.** The engine provides a colocated export path for local expert shards. It expects corresponding trainer and rollout ranks to own the same contiguous global expert IDs; incompatible shard shapes fall back to block-wise gather. Shape checks alone do not establish the actual placement. Validate the expert IDs on both sides in the live rank map.

Evidence: [Optimizer implementation](https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/verl/workers/engine/fsdp/utils/dsv41_swap_optim.py) · [Expert-weight export code](https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/verl/workers/engine/fsdp/fsdp_turbo_dsv41_impl.py).

## 4. Three gates before a long run

1. **Verify numerical behavior.** On the same fixed text batch, compare CP1 and CP4 loss, log-probs, gradients and unpadding boundaries. Include mixed lengths and documents near compression or CP partition boundaries. Test eager versus graph replay and same-version trainer versus rollout separately. Freeze the model, operator packages and FSDP-Turbo versions first.
2. **Look at the real resource use.** Track time and device-memory peaks for generation, reference model, actor forward/backward, optimizer step and rollout refresh. For host state swaps, record H2D/D2H bytes, non-overlapped time and host memory. Compare effective loss tokens/s and accelerator-hours to the same validation target at matched sampling and update settings.
3. **Prove interruption recovery.** Use a checkpointable optimizer or implement validated sharded state restoration. Save, kill the job and resume in a new process. Check model weights, Adam moments, steps, RNG, data cursor and the weights used for rollout. Compare the following updates against an uninterrupted run with the same seed. Only then does the 100-step pilot make a sound starting point for a longer run.

This is a review of the public PR and pinned code, not a rerun on hardware. The [same-day AI Daily](/LLMNews/en/2026/12/09/ai-daily-nano-banana-3-agent-isolation-specter3/) reports the news; this article explains how the pilot works and what is missing for recovery.
