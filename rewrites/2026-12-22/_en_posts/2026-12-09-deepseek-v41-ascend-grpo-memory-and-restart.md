---
title: "DeepSeek-V4.1-Flash on 64 Ascend chips: how memory is saved, and why it still cannot resume"
date: 2026-12-09T05:36:00+08:00
summary: "Breaking down a 100-step colocated GRPO recipe: what document packing, model-owned CP4, chunked vocab scoring, and host-swapped Adam state save, where the cost moves, and why checkpoints stay off."
last_modified_at: "2026-12-22"
section: explainer
label: "Training Systems"
tags: [DeepSeek, Ascend, GRPO, RL]
demo: false
permalink: /en/2026/12/09/deepseek-v41-ascend-grpo-memory-and-restart/
translated_on: "2026-12-22"
source_sha256: "5a9b8c36229d87e201c7d9c42439aba374e73c9e572a4b0bfd7c3df1f69ca842"
sources:
  - title: "verl PR #9104: reported validation"
    url: "https://github.com/verl-project/verl/pull/9104"
  - title: "Pinned launch recipe"
    url: "https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/examples/ascend_extras/grpo_trainer/run_deepseek_v4_1_flash_fsdp_turbo.sh"
  - title: "Pinned training engine"
    url: "https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/verl/workers/engine/fsdp/fsdp_turbo_dsv41_impl.py"
  - title: "Pinned optimizer"
    url: "https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/verl/workers/engine/fsdp/utils/dsv41_swap_optim.py"
---

verl PR #9104 packs DeepSeek-V4.1-Flash training and generation onto the same 64 Ascend chips, and the authors report completing 100 GRPO steps. Two details matter most here: how the recipe carves out headroom in memory, and why it stops short of supporting resume. The walkthrough below follows commit `b971505a` of the PR (still unmerged), while the 100-step run comes from the authors' report. The code explicitly turns off training checkpoints, so treat this as a concrete short-run sample; long-running unattended jobs still lack a critical piece.

## 1. Why are there two sets of 64 ranks on 64 chips?

| Dimension | What the PR or launcher configures | Key reading boundary |
| --- | --- | --- |
| Physical deployment | 4 nodes × 16 Ascend chips (64 total); trainer and rollout colocated | Both 64-rank groups share the same pool; bill accelerator-hours against 64 chips |
| Trainer processes | Launcher defaults to FSDP 64, TP 1, EP 64, plus KV-AllGather CP4 | These axes overlap on the same chips; the physical communication topology sits outside the script |
| Generation processes | vLLM defaults to TP 8 × DP 8, EP 64 on the same chips | This is the rollout-side layout, distinct from the trainer's parallelism settings |
| Workload | Authors report DAPO-Math-17K, batch size 64, response cap 6,144 tokens, and 100 completed steps. Launcher defaults to a 2,048-token prompt cap and 8 samples per prompt | 6,144 is the per-response generation budget (model context limit and observed max response are separate); multiplying the caps only yields an upper bound on tokens |
| Validation scope | Authors report step-time and loss parity with their internal reference | Absolute step time, full curves, accelerator-hours, and peak HBM are missing from public info; MFU and cross-framework speed rankings still need those numbers |

Colocation here means training and generation time-share one hardware pool. To judge efficiency, break timing into four stages: sampling, reference-model log-prob calculation, actor updates, and weight refresh. Watch which stages overlap and where chips sit idle. Even for step-time summaries, report generated tokens alongside tokens that actually enter the loss.

References: [PR validation](https://github.com/verl-project/verl/pull/9104) · [Pinned launcher](https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/examples/ascend_extras/grpo_trainer/run_deepseek_v4_1_flash_fsdp_turbo.sh).

## 2. Three places where memory gets trimmed from tokens to loss

![Training data flow: packing, CP4, chunked log-probs and the training update; Adam state is swapped from host memory.]({{ '/assets/en/2026-12-09-dsv41-grpo-flow.svg' | relative_url }})

**Document-boundary packing.** Think of TND here as one continuous strip of tokens carrying start and end offsets for every document. The model defines its own compression granularity, and each document rounds up to a multiple of that unit instead of padding the whole batch to one global max length. As a toy example, lengths 5 and 9 aligned to 4 become 8 and 12 (20 positions total); padding both to the aligned max of 12 would take 24. The real compression multiple and savings depend on the model and sample length distribution, and the code strips each document's padding tail using original offsets before computing the loss.

**Model-owned CP4.** verl hands the packed stream and boundary metadata straight to the model. The FSDP-Turbo runtime decides which slice each CP rank takes, and attention gathers context via KV AllGather. The engine also turns on a gradient-supporting output gather so results align back to training tokens. All of this stays inside the model with no extra Ulysses wrapper on top. The multi-rank packed CP path rejects image inputs outright; vision runs separately on CP1. Each rank processes fewer local tokens at the price of communication and alignment overhead, so scaling savings or speed linearly by CP=4 will overstate real gains.

**Chunked vocabulary scoring.** Computing log-probs for selected tokens still normalizes over the full vocabulary. Chunking by token avoids materializing the entire microbatch's FP32 logits in HBM at once. For the math: at 8,192 tokens and a 129,280-entry vocab, a full FP32 tensor alone is 8,192 × 129,280 × 4 bytes, roughly 3.95 GiB. Real per-chip peak memory also layers on CP sharding, chunk size, activations, and temporary operator buffers. The chunked path also applies one temperature across the whole microbatch, without mixed per-sample temperatures.

References: [Pinned training engine](https://github.com/verl-project/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/verl/workers/engine/fsdp/fsdp_turbo_dsv41_impl.py) · [Launcher and dependencies](https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/examples/ascend_extras/grpo_trainer/run_deepseek_v4_1_flash_fsdp_turbo.sh).

## 3. Why saving memory still leaves resume broken

Parameters and gradients stay on device; Adam's historical state (first and second gradient moments) moves to host memory. On each update, the optimizer streams needed batches into HBM, runs the step, and writes them back. That simply relocates optimizer state rather than applying 2-bit low-precision compression to parameters, gradients, or compute. The cost shifts rather than disappears: host RAM capacity, effective H2D/D2H bandwidth, transient HBM peaks during updates, NUMA placement, and copy wait time all still matter.

Resume gets stuck on how state is keyed. This implementation binds host state to live parameter objects in memory. A restart creates brand-new parameter objects; without stable parameter names and shard mappings, saved state has no reliable way to reattach. Device-side stand-in objects carry no actual history. The optimizer therefore refuses save and load, and the launcher sets `trainer.save_freq` to `-1`. Even saving model weights separately leaves you unable to resume the same GRPO job faithfully.

Also keep weight refresh separate from checkpointing. Pushing fresh weights to vLLM only syncs the inference side: the engine exposes a colocated expert-shard export path that assumes matching trainer and rollout ranks hold the same contiguous global expert IDs, falling back to chunked gather when shard shapes mismatch. Shape checks verify tensor dimensions; acceptance testing still needs to check live rank tables and verify expert IDs on both sides entry by entry.

References: [Optimizer implementation](https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/verl/workers/engine/fsdp/utils/dsv41_swap_optim.py) · [Expert-weight export path](https://github.com/menjiantong/verl/blob/b971505a4587694427fcb835a5fbba00fc10983e/verl/workers/engine/fsdp/fsdp_turbo_dsv41_impl.py).

## 4. Three acceptance gates before a long run

1. **Lock down numerical parity first.** Pin the model, operator packages, and FSDP-Turbo versions, then compare CP1 and CP4 on a fixed text batch across loss, log-probs, gradients, and unpadding boundaries. Cover mixed-length batches and documents straddling compression-alignment or CP shard boundaries. Keep eager versus graph-replay and same-version trainer versus rollout checks separate.
2. **Pin down the real resource bill.** Pull separate timelines and peak HBM figures for sampling, reference model, actor forward/backward, optimizer step, and weight refresh. For host-swapped Adam, add three extra metrics: per-step H2D/D2H bytes, copy time left uncovered by compute, and host RAM footprint. Compare effective loss tokens/s and total accelerator-hours to the same validation target under matched sampling and update settings.
3. **Prove interruption recovery works.** Move to a checkpointable optimizer or build stable sharded state restoration. Run a full save, process kill, and fresh-process restart; verify weights, Adam moments, step count, RNG state, data cursor, and the rollout weight version. Then compare the next several updates against an uninterrupted run with the same seed. Once that passes, the 100-step run becomes a real starting point for long training.

For broader news from the same day, see the [AI Daily](/LLMNews/en/2026/12/09/ai-daily-nano-banana-3-agent-isolation-specter3/).
