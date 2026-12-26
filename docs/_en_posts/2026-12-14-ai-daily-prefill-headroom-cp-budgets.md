---
title: "AI Daily: SGLang restores prefill headroom, and Megatron unifies CP layout boundaries"
date: 2026-12-14T05:31:00+08:00
summary: "Memory regressions expose a global-versus-local accounting problem. Megatron clarifies context-parallel layouts, MiniMax-H3 gets a cross-socket probe, and vLLM, verl, and Taiwan's compute plan each mark a different kind of readiness."
section: daily
label: "AI Systems"
tags: [Inference, Training, Memory, Context parallelism]
demo: false
permalink: /en/2026/12/14/ai-daily-prefill-headroom-cp-budgets/
translated_on: '2026-12-26'
source_sha256: 2f7e6e4d48275bb4666dd398dcaf854f3eb8426ca55e3e8b22ba49c336d773b6
sources:
  - title: "SGLang: Restore eager prefill headroom with attention DP"
    url: "https://github.com/sgl-project/sglang/pull/57689"
  - title: "Megatron-LM: Unify CP layout, metadata, and conversion"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/9599"
  - title: "SGLang: Probe actual peer writes before selecting Ulysses transport"
    url: "https://github.com/sgl-project/sglang/pull/57586"
  - title: "vLLM: Keep runtime state out of the weights pool in deep sleep"
    url: "https://github.com/vllm-project/vllm/pull/73765"
  - title: "verl: Add the SGLang image build pipeline for Ascend A5"
    url: "https://github.com/verl-project/verl/pull/9175"
  - title: "Taiwan NSTC: December 13 details on the advanced-compute plan"
    url: "https://www.nstc.gov.tw/folksonomy/detail/ee59a1b4-1289-484a-9d85-b2dab393b4a4?l=ch"
editorial_version: v2
last_modified_at: '2026-12-26'
---


Verification window: December 13 at 05:31 to December 14 at 05:31, Beijing time (UTC+8). GitHub merge times are also given in Beijing time. Maintainer and contributor measurements are not independent reproductions.

## 1. SGLang recovers 17.79 GiB of prefill headroom on B200

**SGLang #57689 merged to main on December 14 at 01:35.** Attention DP splits the global prefill chunk across ranks. An earlier change made automatic memory sizing read the smaller local value, so space that eager prefill needed for intermediates ended up in the KV pool. In a public DeepSeek-V4 Flash FP4 CI case on B200, a global chunk of **16,384** tokens was split four ways and the local chunk remained **4,096**. Free memory after pool allocation rose from **18.27 to 36.06 GiB** with the fix. An earlier run failed to allocate a **2 GiB** output buffer; the test passed at the PR's stated revision.

**Why it matters:** Headroom outside the KV pool increased, not physical memory or KV capacity. Once a scheduler's local chunk parameter gets reused to budget a different stage, the OOM boundary can move outright. Track the global chunk, local chunk, free memory after pool allocation, and peak at the first actual operation separately. Explicit memory fractions, decode-only sizing, and post-capture sizing still take their existing paths. The change does not establish a throughput gain.

## 2. Megatron-LM unifies layout conversion around hybrid-model CP boundaries

**Megatron-LM #9599 merged to main on December 13 at 20:29.** CP partitioning, metadata, and conversion are now handled by a single implementation. The residual backbone, along with any component that has no dedicated policy, uses the global boundary layout. Attention and linear mixers can run in their own compute layouts, then convert the result back to the boundary layout before it is added to the residual stream.

Default layouts: headwise linear attention uses zigzag and chunkwise uses contiguous; regular attention defaults to zigzag, except in a specific DeepSeek-V4 hybrid configuration.

**Why it matters:** A common interface does not remove cross-rank traffic. Model communication inside the layer separately from layout conversion at the module boundaries. Matching layouts or runtime CP=1 need no conversion. The PR reports CI at the final head commit: **58 H100 unit-test jobs, 19 GB200 unit-test jobs, and 11 functional jobs** passed. Those are CI jobs, not GPU counts or training throughput. Cross-layout CUDA Graph support is still limited, and THD packed-layout conversion cannot be captured yet.

## 3. MiniMax-H3 on Ulysses: a P2P capability bit does not guarantee delivery

**SGLang #57586 merged to main on December 13 at 23:25.** On **two RTX PRO 6000 GPUs** across CPU sockets, CUDA reported peer access but the tested write never arrived, leaving MiniMax-H3 Ulysses 2 stalled during its first denoising warmup. The new path probes delivery once with a **five-second** bound and reaches a group-wide decision. Any missing write falls back to the existing NCCL path. The contributor reports **79.8 seconds** for warmup and **17.5 seconds** for one specified two-step request on that host. Warmup previously did not finish within the 60-minute startup timeout. On a separate pair of NVLink-connected B200s, the fast path stays available, and warm probe initialization is **0.38 seconds** both before and after.

**Why it matters:** Topology discovery is only a first filter; end-to-end delivery is the real admission test. Moving from no completed request to a working request is not a speedup ratio. Real four- and eight-GPU topologies are not covered yet.

## 4. vLLM keeps sampling state when deep sleep discards weights

**vLLM #73765 merged to main on December 13 at 23:31.** Weight loading and the initialization that follows used to share one allocation context, so GPU state for objects such as the thinking budget and the sampler could land in the weights pool. Discarding weights in level-2 sleep could discard runtime state too, without weight reload recreating it. The fix separates weights and runtime allocations. The contributor reports a GB200 test with the actual CuMemAllocator that preserved thinking-budget tensors across deep sleep, wake, and weight reload.

**Why it matters:** A successful weight reload is not enough to test sleep; requests after wake should preserve sampling behavior too. Public evidence covers specific state and regression cases. It does not establish behavior for every custom logits processor, an entire RL alternation schedule, or memory savings.

## 5. verl adds an A5 SGLang image pipeline; release and device tests are separate

**verl #9175 merged to main on December 13 at 21:17.** The pipeline targets Ascend A5 (950) with CANN 9.1.0 and SGLang 1.0.0. The workflow is designed to assemble one multi-architecture Quay tag only after both native ARM64 and AMD64 builds succeed. The contributor reports an ARM64 build and imports without an NPU, while recording torch-npu version and FLA dependency issues. The PR lists a clean AMD64 build, an A5 hardware test, and a live publish as pending. This report has not verified success for those three steps.

**Why it matters:** A merged image recipe, a published image, and a working RL rollout are three different milestones. For acceptance, first check image digests and dependencies for both architectures, then run a minimal weight-sync plus sampling loop on real hardware.

## 6. Taiwan's NSTC publishes details of its advanced-compute plan

**On December 13, Taiwan's NSTC published an explanation and attachment for the Taiwan Smart Nation Action Plan.** The plan was first announced on **December 11**. Officials aim to drive **$100 billion** of investment through public-private partnership over the next ten years and build at least **2 GW** of advanced computing infrastructure, with energy supply and operational resilience folded in. The text sets planning targets; they have not yet turned into approved budgets, signed contracts, or capacity available this year.

**Why it matters:** GW describes power, not computing FLOPS or an available GPU count. To turn the plan into a cluster estimate, wait for specific sites, delivery schedules, and power definitions, then break out facility power, IT load, accelerator procurement, and post-commissioning utilization separately.
