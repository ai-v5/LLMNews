---
title: "AI Daily: SGLang recovers prefill headroom, and Megatron unifies CP layout boundaries"
date: 2026-12-14T05:31:00+08:00
summary: "Two memory regressions both come from mixing global and local values. Megatron sorts out CP layout boundaries for hybrid models, MiniMax-H3 gets a real-write probe across CPU sockets, and we also look at vLLM deep sleep, verl's A5 image, and Taiwan's compute plan."
last_modified_at: "2026-12-22"
section: daily
label: "AI Systems"
tags: [Inference, Training, Memory, Context parallelism]
demo: false
permalink: /en/2026/12/14/ai-daily-prefill-headroom-cp-budgets/
translated_on: "2026-12-22"
source_sha256: "1fa9bf28552077aaeb55acbfc102024c06899d8493a6660f5d6cdac692ecac7d"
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
---

This issue covers December 13 at 05:31 through December 14 at 05:31, Beijing time (UTC+8). GitHub merge times are also given in Beijing time. The measurements quoted here come from maintainers and contributors in the PRs themselves.

## 1. SGLang recovers 17.79 GiB of prefill headroom on B200

**SGLang #57689 merged to main on December 14 at 01:35.** Attention DP splits the global prefill chunk across ranks. An earlier change made automatic memory sizing read the smaller local value, so space that eager prefill needed for intermediates ended up in the KV pool.

One public CI case runs DeepSeek-V4 Flash FP4 on B200: a global chunk of **16,384** tokens is split across four ranks, leaving a local chunk of **4,096** tokens per rank. With the fix, free memory after the KV pool is built goes from **18.27 GiB to 36.06 GiB**. Before the fix, the test could not even allocate a **2 GiB** output buffer; at the fixed test revision, it passes.

**Why it matters:** What came back is temporary headroom outside the KV pool. Total memory and KV capacity are unchanged. Once a scheduler's local chunk parameter gets reused to budget a different stage, the OOM boundary can move outright. I'd track four numbers separately during acceptance: the global chunk, the local chunk, free memory after the pool is built, and the peak at the first real operator. Explicit memory fractions, decode-only sizing, and post-capture sizing still take their existing paths. This PR is about whether the case runs at all; throughput is outside its scope.

## 2. Megatron-LM unifies layout conversion for hybrid-model context parallelism

**Megatron-LM #9599 merged to main on December 13 at 20:29.** CP partitioning, metadata, and conversion are now handled by a single implementation. The residual backbone, along with any component that has no dedicated policy, uses the global boundary layout. Attention and linear mixers can run in their own compute layouts, then convert the result back to the boundary layout before it is added to the residual stream.

Default layouts: headwise linear attention uses zigzag and chunkwise uses contiguous; regular attention defaults to zigzag, except in a specific DeepSeek-V4 hybrid configuration.

**Why it matters:** The interface is unified, but cross-GPU traffic is still there. When building a CP performance model, I'd keep two separate ledgers: algorithmic communication inside the layer, and layout conversion on the way into and out of each module. Matching layouts or runtime CP=1 need no conversion. The PR reports CI at the final head commit: **58 H100 unit-test jobs, 19 GB200 unit-test jobs, and 11 functional jobs** passed. Those numbers count CI jobs; they say nothing about GPU counts or training throughput. Cross-layout CUDA Graph support is still limited, and THD packed-layout conversion cannot be captured yet.

## 3. MiniMax-H3 on Ulysses: CUDA says P2P works, but the peer may never get the write

**SGLang #57586 merged to main on December 13 at 23:25.** On **two RTX PRO 6000 GPUs** sitting on different CPU sockets, CUDA reported peer access, yet the tested peer write never arrived, and MiniMax-H3 Ulysses 2 hung in its first denoising warmup.

The new version runs a single real-write probe at startup, capped at **five seconds**, and the group agrees on the result: if any rank misses the expected write, the whole group falls back to the existing NCCL path. On that machine, the contributor reports **79.8 seconds** for warmup and **17.5 seconds** for one specified two-step request afterward; the old path never finished warmup within the 60-minute startup timeout. On a separate pair of NVLink-connected B200s, the fast path stays available, and warm probe initialization is **0.38 seconds** both before and after.

**Why it matters:** Topology discovery is only a first filter; end-to-end delivery is the real admission test. The improvement here takes requests from never completing to completing, so a speedup ratio doesn't apply. Real four- and eight-GPU topologies are not covered yet.

## 4. vLLM deep sleep: keeping sampling runtime state when weights are released

**vLLM #73765 merged to main on December 13 at 23:31.** Weight loading and the initialization that follows used to share one allocation context, so GPU state for objects such as the thinking budget and the sampler could land in the weights pool. When level-2 sleep discarded the weights, that state went with them, and reloading the weights did not necessarily rebuild it.

The change puts weights and runtime state in separate pools. The contributor reports verifying on GB200 with the real CuMemAllocator that thinking-budget tensors survive a "deep sleep → wake → reload" cycle.

**Why it matters:** Testing sleep by checking that the model reloads isn't enough; you also need to confirm that sampling behavior after wake matches what it was before. The public evidence covers these specific kinds of state and their regression tests. Custom logits processors, a full RL alternation flow, and memory savings each need their own verification.

## 5. verl merges an SGLang image pipeline for A5; keep publishing and on-device validation apart

**verl #9175 merged to main on December 13 at 21:17.** The goal is an image for Ascend A5 (950) with CANN 9.1.0 and SGLang 1.0.0. The workflow is designed to assemble one multi-architecture Quay tag only after both native ARM64 and AMD64 builds succeed.

The contributor reports that the ARM64 build and an import check without an NPU passed, and also records issues with the torch-npu version declaration and the FLA dependency. Three items listed in the PR are still open: a clean AMD64 build, testing on real A5 hardware, and the official publish. There is no evidence yet that any of the three has succeeded.

**Why it matters:** A merged image recipe, a published image, and a working RL rollout are three different milestones. For acceptance, first check image digests and dependencies for both architectures, then run a minimal weight-sync plus sampling loop on real hardware.

## 6. Taiwan's NSTC publishes details of its advanced-compute plan

**On December 13, Taiwan's NSTC published an explanation and attachment for the Taiwan Smart Nation Action Plan.** The plan was first announced on **December 11**. Officials aim to drive **$100 billion** of investment through public-private partnership over the next ten years and build at least **2 GW** of advanced computing infrastructure, with energy supply and operational resilience folded in. The text sets planning targets; they have not yet turned into approved budgets, signed contracts, or capacity available this year.

**Why it matters:** GW measures power, which is a different thing from compute FLOPS, and it doesn't convert into a count of usable GPUs. To turn the plan into a cluster estimate, wait for specific sites, delivery schedules, and power definitions, then break out facility power, IT load, accelerator procurement, and post-commissioning utilization separately.
