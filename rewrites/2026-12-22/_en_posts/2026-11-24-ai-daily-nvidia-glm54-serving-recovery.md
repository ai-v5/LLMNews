---
title: "AI Daily: Jensen Huang Returns as NVIDIA CEO, GLM-5.4 Launches, and Training and Serving Stacks Rethink Memory and Waits"
date: 2026-11-24T05:29:00+08:00
summary: "NVIDIA's board reinstated Jensen Huang and Z.ai released the loop-based GLM-5.4. HyperParallel tightens recovery-donor checks, Megatron overlaps Muon communication, and vLLM, SGLang, and vLLM-Ascend rework weight residency and KV paths. Two preprints examine colocated training/inference and agent history pruning."
last_modified_at: "2026-12-22"
section: daily
layout: post
label: "AI news"
tags: [NVIDIA, GLM, HyperParallel, Megatron, vLLM, SGLang, Ascend]
demo: false
sources:
  - title: "NVIDIA: Board reinstates Jensen Huang"
    url: "https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Board-Reinstates-Jensen-Huang-as-President-CEO-and-Board-Director/default.aspx"
  - title: "NVIDIA 8-K: board decision and EDGAR acceptance time"
    url: "https://www.sec.gov/Archives/edgar/data/1045810/000104581026000090/0001045810-26-000090-index.htm"
  - title: "Z.ai: GLM-5.4 release"
    url: "https://z.ai/blog/glm-5.4"
  - title: "HyperParallel #1443: MindIO process-level recovery"
    url: "https://github.com/mindspore-ai/hyper-parallel/pull/1443"
  - title: "vLLM #69446: DeepSeek V4.1 H100 TP1 resident weights"
    url: "https://github.com/vllm-project/vllm/pull/69446"
  - title: "Megatron #9681: overlapping FSDP Muon communication"
    url: "https://github.com/NVIDIA/Megatron-LM/pull/9681"
  - title: "SGLang #49467 / #49463: KV session references and load ordering"
    url: "https://github.com/sgl-project/sglang/pull/49467"
  - title: "vLLM-Ascend #20289: asynchronous sparse KV D2H"
    url: "https://github.com/vllm-project/vllm-ascend/pull/20289"
  - title: "CTRL and Contexture: November 23 arXiv cs.DC announcement"
    url: "https://arxiv.org/list/cs.DC/2026-11?show=2000"
permalink: /en/2026/11/24/ai-daily-nvidia-glm54-serving-recovery/
translated_on: "2026-12-22"
source_sha256: "e65239a9a4a0047f36dedfef0597a310d756105a492b06aa22c57bfffc6a7ed4"
---

This issue rounds up public announcements, mainline merges, and arXiv listings from the 24 hours before 05:29 Beijing time on November 24, 2026. Performance figures come from the original upstream reports and paper configurations.

## 1. Jensen Huang returns as NVIDIA CEO and director

At 21:57:54 on November 23, [SEC EDGAR](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000090/0001045810-26-000090-index.htm) accepted NVIDIA's 8-K. The [filing](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000090/nvda-20261122.htm) records that the board decided on November 22 U.S. local time to reinstate Jensen Huang as president, CEO, and director, effective immediately; the company [announced the move](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Board-Reinstates-Jensen-Huang-as-President-CEO-and-Board-Director/default.aspx) on November 23 local time. Colette Kress stays on as CFO, and Harvey Jones stays on as board chair.

The filing covers governance and leadership only, with no mention of changes to GPU roadmaps, supply arrangements, product specs, or export policy. For procurement planning, keep tracking delivery timelines and policy shifts through separate product, supply, and regulatory disclosures.

## 2. Z.ai launches GLM-5.4: looping intermediate layers instead of regenerating the answer

On November 23, [Z.ai launched GLM-5.4](https://z.ai/blog/glm-5.4), calling it the company's first flagship built on a Loop Transformer. Starting from GLM-5, it runs 28 layers twice and targets broad coding tasks including visual inputs. The [developer docs](https://docs.z.ai/guides/llm/glm-5.4) confirm Coding Plan access with a 1M context window and 128K max output. General Model API access is still under evaluation, and the blog only notes plans to open weights later.

Parameter sharing trades compute for parameter count, adding depth per token without scaling weights proportionally; actual throughput and how much KV carries across the two passes still have to be tested separately. The company compares its capability to a larger model, and an independent equal-budget evaluation is still missing. When benchmarking it, I would separate four numbers: actual layer executions, memory residency, per-token latency, and task success rate.

## 3. HyperParallel MindIO: matching weights still need a matching optimizer donor

At 19:51 on November 23, [HyperParallel #1443](https://github.com/mindspore-ai/hyper-parallel/pull/1443) merged ([merged code](https://github.com/mindspore-ai/hyper-parallel/commit/6ac182ef1e9401b88f08c9c0450bd63bf6ee0a86)). Beyond checking weight-replica coordinates, this process-level fast-recovery path subdivides ranks by actual optimizer-state ownership. Recovery has to find a live donor holding complete state at the matching version; two ranks with identical weights can still carry different optimizer shards.

Tests ran on a single eight-card Ascend host with a reduced Qwen3 MoE, 2×4 HSDP, and mixed Muon/AdamW. Exits during forward or backward, two consecutive failures, and four simultaneous rank exits all recovered to exact state and loss alignment. Faults injected during updates and metadata mirroring hit a PRELOCK timeout and exited without spawning replacement processes.

When sizing fault coverage, count whether each full donor group still keeps a live member inside the target failure domain; estimating from "two weight replicas" overstates reliability. These tests cover single-host process exits, so node-level, rack-level, and silent corruption faults still need their own tests. Split acceptance into two gates as well: spawning a replacement process is one, and reaching the first correct training step is another.

## 4. vLLM trims H100 TP1 weight residency without touching the checkpoint

At 04:02 on November 24, [vLLM #69446](https://github.com/vllm-project/vllm/pull/69446) merged. For DeepSeek V4.1 on H100, the previous automatic linear-layer path built BF16 GEMM weights and added packed FP8 decode weights on eligible layers. At TP1 each rank holds the entire dense stack, so spreading experts leaves that dense-replica bill on every GPU. The new guard routes this H100 TP1 combination onto the platform's existing MXFP8 path, leaving TP2+ and explicit backend choices untouched.

Three numbers from different sources come up around this fix, and each reflects a different setup:

- **47.67→60.21 GiB**: per-GPU resident weights observed across nightly builds in the [original eight-GPU report](https://github.com/vllm-project/vllm/issues/68647).
- **28.37→17.52 GiB**: the author's TP1 comparison using real dense shapes, dummy weights, fewer experts, and Engram and MTP turned off.
- **12.44 GiB**: an estimate calculated from tensor headers for the full-feature configuration.

On speed, the reduced test generated 256 tokens from short prompts and divided total wall time by generation steps. It ran roughly 1.0% slower at one request and 0.6% slower at eight—that tracks whole-run throughput overhead, while online per-token latency needs its own measurement.

When budgeting GPU memory, track every tensor actually resident on each rank after load; multiplying checkpoint bit width by parameter count misses runtime copies like these. Smaller weight residency opens headroom for the KV pool, though usable KV, concurrency caps, and SLO-compliant throughput still wait on a full-model run.

## 5. Megatron overlaps Muon communication around current compute

At 13:20 on November 23, [Megatron #9681](https://github.com/NVIDIA/Megatron-LM/pull/9681) merged. The new path kicks off shard gathers early for upcoming matrices; once data arrives, the current owner runs Newton–Schulz and asynchronously scatters updated shards back. Muon math and total communication bytes stay identical. The trade for overlap is more work in flight and longer buffer lifetimes.

On a 64×GB200, EP64, seven-layer DeepSeek V4 recipe, the authors tested lookahead 0 / 2 / 8 in the same new implementation and measured optimizer intervals of **1,217 / 986 / 848 ms**. Moving lookahead from 0 to 8 cuts the optimizer interval by about 30%. Scaled to a full step, if that stage is 10% of step time and everything else stays flat, end-to-end step throughput rises by only about 3%. Each setting ran once with limited sampled ranks and steps. A separate 8×H100 small-model test verified numerical consistency; long-run convergence on large models still needs separate validation.

Before trying similar pipelining, map each matrix's actual reconstruction domain first, then measure gather/compute/scatter overlap on your topology along with the slowest owner and peak in-flight memory.

## 6. SGLang splits two concerns: keeping prefetched pages and gating slot writes

Between 22:33 and 22:35 on November 23, SGLang merged [session references #49467](https://github.com/sgl-project/sglang/pull/49467) and [load ordering #49463](https://github.com/sgl-project/sglang/pull/49463). The first registers a session reference as soon as external KV prefetch lands in the radix tree, giving waiting requests retention priority so they avoid premature eviction for missing a reference—it sets priority rather than hard GPU pinning, so pages can still be evicted under memory pressure. The second resolves slot locations early once the index is ready, while keeping `get session` and actual range gets behind the prior forward fence so active slots stay untouched.

Two separate test setups produced the reported numbers:

- In the first 13 minutes of a 640-session replay on 24×B300 with 1P2D, the prefetch comparison cut queue-time eviction from **1.5% to 0.0%** of matched tokens and lowered mean TTFT from **2.27 s to 2.08 s**. Both arms carried unmerged prefetch changes outside #49467.
- A separate layer-wise test (batches of at least 2 GB) combined location prep with read-done changes, cutting p50/p90 time from fence release to first data arrival from **19/63 ms to 15/49 ms**. Both arms also opened `get session` earlier than mainline.

Because those results come from different paths and baselines, adding them together or reading either as a pure-mainline gain skews the picture. Beyond storage read success and byte rate, track the contiguous prefix actually consumed at admission, matched tokens evicted while queued, and time to first-layer readiness after the fence.

## 7. Ascend sparse KV: D2H moves into the forward window; retirement fence stays

At 16:12 on November 23, [vLLM-Ascend #20289](https://github.com/vllm-project/vllm-ascend/pull/20289) merged. It freezes block, slot, and generation metadata before starting a device-to-host copy. The copy stream waits for the previous round's real KV writes to finish, then overlaps the next forward pass. Before the next execution mutates requests or reuses slots, necessary retirement finishes first. Only successfully copied prefixes with a matching generation get promoted; generation checks and physical slot-lifetime protection each cover a distinct invariant. The path keeps the existing sparse copy with no new SDMA backend.

In a cross-host progression from synchronous D2H to asynchronous D2H to a fused prolog, the authors measured output throughput of **1,310 → 1,388 → 1,506 tok/s** and TPOT of **22.6 → 21.2 → 19.6 ms**. Only the first step (1,310→1,388 tok/s, 22.6→21.2 ms) isolates copy overlap; the final roughly 15% gain already includes operator fusion. Public coverage is narrow, so tail latency and broader Ascend workloads still need testing.

## 8. Two preprints: colocated training/inference and agent history pruning

On November 23, two papers appeared in the [arXiv cs.DC announcement](https://arxiv.org/list/cs.DC/2026-11?show=2000), both v1 preprints submitted November 20.

- [CTRL](https://arxiv.org/html/2611.27119v1) colocates learner and rollout on every GPU, sharing compute via CUDA MPS. Optimizer state sits on the host, training weights move through a bounded window, and new policy publication is bounded by the oldest behavior version. On 8×H100 with 512 trajectories and a lag cap of 2, the three-seed mean reached **13,814 learner tokens/s**—**1.23×** stock verl async time-sharing and **1.10×** a 4+4 whole-GPU split with the same learner. That unit counts prompt plus response tokens consumed by the learner per wall-clock second (distinct from decode output throughput and MFU), and memory swaps, repeated prefill, and weight publication all still carry cost.
- [Contexture](https://arxiv.org/html/2611.26980v1) keeps an agent's full transcript and filters execution context by whether later actions supersede earlier tool results. Before removing entries, it weighs shared KV pressure and the recomputation cost of cutting out the middle. Across eight replay configurations under a paper-defined 10× cap on session P90 slowdown, it completed **20%–73% more sessions/minute** than the best of four baselines: no pruning, harness compaction, AgentDiet, and Continuum. Here "completed" means finishing inside the task time limit, separate from task-validation pass rate. Fully live throughput tests cover fewer setups, so leave extra margin when sizing production gains against that replay range.

## Today's takeaway

These updates all point back to the same rule: **separate extra memory held for fast paths from hard fences required for correctness, then measure end to end.** When comparing deployment options, prioritize three metrics: actual residency on the tightest rank, prefixes truly consumable at admission, and useful throughput under fixed SLO and quality budgets. Numbers from a single kernel, stage, or checkpoint package never replace those three checks.
