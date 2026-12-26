---
title: "AI Daily: Jensen Huang Reinstated as NVIDIA CEO, GLM-5.4 Launches, and Training and Inference Stacks Revisit Memory and Waits"
date: 2026-11-24T05:29:00+08:00
summary: "NVIDIA’s board reinstated Jensen Huang and Z.ai introduced the loop-based GLM-5.4. HyperParallel checks recovery donors, Megatron overlaps Muon communication, and vLLM and SGLang update weight residency and KV handling. Two preprints examine colocated training and inference and agent history pruning."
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
translated_on: '2026-12-26'
source_sha256: 3efdaac188034d1e4e94c84f27d2de5b330a09107aa41ad5f2296af4d6613681
editorial_version: v2
last_modified_at: '2026-12-26'
---


Sources checked through 05:29 Beijing time on November 24, 2026. This edition covers public announcements, upstream merges and arXiv announcements from the preceding 24 hours. A mainline merge does not establish inclusion in a stable release or public container. Performance figures come from the original upstream reports and paper configurations. We did not independently rerun them.

## 1. Jensen Huang returns as NVIDIA CEO and director

**At 21:57:54 on November 23, [SEC EDGAR](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000090/0001045810-26-000090-index.htm) accepted the 8-K.** The [filing](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000090/nvda-20261122.htm) records that the board decided on November 22 U.S. local time to reinstate Huang as president, CEO and director, effective immediately. The company [announced the decision](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Board-Reinstates-Jensen-Huang-as-President-CEO-and-Board-Director/default.aspx) on November 23 local time. Colette Kress stays on as CFO, and Harvey Jones stays on as board chair.

**Why it matters.** The leadership decision updates the picture of vendor governance. The announcement discloses no change to GPU roadmaps, supply arrangements or product specifications. It provides no basis for inferring changed delivery dates or export policy. Procurement plans still need separate product, delivery and regulatory disclosures.

## 2. Z.ai launches GLM-5.4, looping intermediate layers within a single answer

**[Z.ai announced GLM-5.4](https://z.ai/blog/glm-5.4) on November 23.** The company calls it its first flagship built with a Loop Transformer. Starting from GLM-5, it runs 28 layers twice and targets broad coding tasks including visual inputs. The [developer documentation](https://docs.z.ai/guides/llm/glm-5.4) confirms Coding Plan access, a 1M context window and 128K maximum output. General Model API availability remains under evaluation. The blog announces plans for a later open-weights release.

**Why it matters.** Sharing parameters can add computation depth per token without a proportional increase in weights. It guarantees neither equal throughput nor full KV sharing across passes. The vendor describes capabilities approaching a larger model. An independent, equal-budget comparison remains to be done. Measure actual layer executions, memory residency, per-token latency and task success separately.

## 3. HyperParallel MindIO: matching weights still need a matching optimizer donor

**[HyperParallel #1443](https://github.com/mindspore-ai/hyper-parallel/pull/1443) merged at 19:51 on November 23.** The process-level fast-recovery path checks replica coordinates for model weights, then subdivides ranks by actual optimizer-state ownership. Recovery needs a live donor with the complete state at the required version. Ranks with identical weights can hold different optimizer shards. [Merged code](https://github.com/mindspore-ai/hyper-parallel/commit/6ac182ef1e9401b88f08c9c0450bd63bf6ee0a86)

On one eight-card Ascend host with a reduced Qwen3 MoE, 2×4 HSDP and mixed Muon/AdamW, the authors report exact state and loss agreement after exits during forward or backward, two consecutive failures and four simultaneous rank exits. Faults injected during updates and metadata mirroring hit a PRELOCK timeout and exited without spawning replacement processes.

**Why it matters.** Determine coverage by whether each complete donor group retains a survivor in the expected failure domain. Counting two weight replicas is insufficient. Tests did not cover node or rack failures or silent corruption. Split acceptance into two gates as well: spawning a replacement process is one, and reaching the first correct training step is another.

## 4. vLLM trims H100 TP1 weight residency without touching the checkpoint

**[vLLM #69446](https://github.com/vllm-project/vllm/pull/69446) merged at 04:02 on November 24.** For DeepSeek V4.1 on H100, the previous automatic linear-layer path generated BF16 GEMM weights plus packed FP8 decode weights for eligible layers. At TP1 each rank holds entire dense layers. Distributing experts does not dilute their replicated cost. The new guard selects the platform’s existing MXFP8 path for this specific combination. TP2 and higher and explicit backend selections are outside the change.

Distinguish three numbers. The [original eight-GPU report](https://github.com/vllm-project/vllm/issues/68647) saw per-GPU resident weights rise **47.67→60.21 GiB** between nightly builds. The author’s TP1 comparison retained real dense shapes but used dummy weights, fewer experts and no Engram or MTP, recording **28.37→17.52 GiB**. **12.44 GiB** is an estimate from tensor headers for the full-feature configuration, separate from any post-patch full-model measurement. On speed, the reduced test generated 256 tokens from short prompts and divided total wall time by generation steps. Slowdowns were about 1.0% for one request and 0.6% for eight requests. These are distinct from online per-token latency.

**Why it matters.** Count every tensor actually resident on each rank after loading. Checkpoint bit width times parameter count misses copies. Lower weight residency may expand the KV pool, but available KV, concurrency ceilings and SLO-compliant throughput were not measured.

## 5. Megatron overlaps Muon communication around current compute

At 13:20 on November 23, [Megatron #9681](https://github.com/NVIDIA/Megatron-LM/pull/9681) merged. The new path kicks off shard gathers early for upcoming matrices; once data arrives, the current owner runs Newton–Schulz and asynchronously scatters updated shards back. Muon math and total communication bytes stay identical. The trade for overlap is more work in flight and longer buffer lifetimes.

On a 64×GB200, EP64, seven-layer DeepSeek V4 recipe, the authors tested lookahead 0 / 2 / 8 in the same new implementation and measured optimizer intervals of **1,217 / 986 / 848 ms**. The 0→8 interval falls about 30%. That reduction applies to the optimizer interval only. Each setting ran once with limited sampled ranks and steps. An 8×H100 small-model consistency test is separate evidence and does not demonstrate large-model convergence over long training.

**Why it matters.** Map the domain in which each matrix is reconstructed, then measure topology-dependent overlap of gather, compute and scatter, the slowest owner and peak in-flight memory. If the stage is 10% of a step, cutting its time 30% with all else fixed raises step throughput only about 3%.

## 6. SGLang splits two concerns: keeping prefetched pages and gating slot writes

**[Session references #49467](https://github.com/sgl-project/sglang/pull/49467) and [load ordering #49463](https://github.com/sgl-project/sglang/pull/49463) merged at 22:33–22:35 on November 23.** The first registers a session reference as soon as external KV prefetch enters the radix tree. This prevents premature eviction for a request still awaiting admission because its reference was missing. It gives retention priority without unconditional GPU memory pinning. The second resolves slot locations early only after the index is ready. Opening the get session and actual range gets still wait for the preceding forward fence, protecting slots still in use.

In the first 13 minutes of a 640-session replay on 24×B300 with 1P2D, the authors report that queue-time eviction fell from **1.5% to 0.0%** of matched tokens and mean TTFT from **2.27 to 2.08 s** in the prefetch comparison. Both arms included other prefetch changes outside that PR. In a separate layerwise test with batches of at least 2 GB, p50/p90 time from fence release to arrival of the first data group improved **19/63→15/49 ms**, combining location preparation with read-done changes. Both arms opened the get session earlier than mainline. Gains cannot be added, and neither test isolates the individual change against plain mainline.

**Why it matters.** Alongside successful storage reads and byte rate, track the contiguous prefix actually consumed at admission, matched tokens evicted while queued and time to first-layer readiness after the fence.

## 7. Ascend sparse KV: D2H moves into the forward window; retirement fence stays

**[vLLM-Ascend #20289](https://github.com/vllm-project/vllm-ascend/pull/20289) merged at 16:12 on November 23.** It freezes block, slot and generation information before a device-to-host copy. The copy stream waits for the previous round's real KV writes to finish, then overlaps the next forward pass. At the next execution boundary, necessary retirement completes before request changes or slot reuse. Only successfully copied prefixes of the matching generation may be promoted. A generation check cannot replace physical slot-lifetime protection. The path keeps the existing sparse copy with no new SDMA backend.

The authors’ cross-host comparison progresses from synchronous D2H to asynchronous D2H to a fused prolog. Output throughput is **1,310→1,388→1,506 tok/s**, and TPOT **22.6→21.2→19.6 ms**. Only the first change isolates copy overlap. The final roughly 15% throughput gain includes fusion. The public results do not cover broad workloads or tail latency and cannot generalize across Ascend configurations.

## 8. Two preprints: colocated training/inference and agent history pruning

**Both papers appeared in the [November 23 arXiv cs.DC announcement](https://arxiv.org/list/cs.DC/2026-11?show=2000) as v1 preprints submitted November 20.**

- [CTRL](https://arxiv.org/html/2611.27119v1) colocates learner and rollout on every GPU, sharing compute via CUDA MPS. Optimizer state resides on the host, training weights move through a bounded window, and publication of new policies is constrained by the oldest behavior version. On 8×H100, 512 trajectories and a configured lag limit of 2, the authors report a three-seed mean of **13,814 learner tokens/s**: **1.23×** stock verl asynchronous time-sharing and **1.10×** a 4+4 whole-GPU split with the same learner. These are prompt plus response tokens consumed by the learner per wall-clock second. They measure neither decode output throughput nor MFU. Memory swaps, repeated prefill and weight publication still have costs.
- [Contexture](https://arxiv.org/html/2611.26980v1) keeps an agent's full transcript and filters execution context by whether later actions supersede earlier tool results. Actual removal also considers shared KV pressure and recomputation after pruning the middle. Across eight replay configurations under a paper-defined 10× cap on session P90 slowdown, it completed **20%–73% more sessions/minute** than the best of four baselines: no pruning, harness compaction, AgentDiet, and Continuum. Completion means finishing within the task deadline, independent of passing task validation. Fully live throughput comparisons covered fewer settings, so the replay range cannot serve as a universal production gain.

## Today's takeaway

These updates all point back to the same rule: **separate extra memory held for fast paths from hard fences required for correctness, then measure end to end.** When comparing deployment options, prioritize three metrics: actual residency on the tightest rank, prefixes truly consumable at admission, and useful throughput under fixed SLO and quality budgets. Kernel, stage or weight-package measurements alone cannot replace these checks.
