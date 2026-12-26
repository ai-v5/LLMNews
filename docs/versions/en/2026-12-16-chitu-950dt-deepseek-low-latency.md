---
title: "How Chitu reaches 1,321 tokens/s on Ascend 950DT"
date: 2026-12-16T22:10:00+08:00
summary: "Dissecting Qingcheng’s eight-device Decode design, 843 tokens/s synthetic AgentX replay, and the Chitu and KernelMan work behind it."
section: explainer
label: "Inference systems"
tags: [Ascend, DeepSeek, Chitu, AgentX]
demo: false
last_modified_at: "2026-12-16"
permalink: /en/2026/12/16/chitu-950dt-deepseek-low-latency/v1/
translated_on: "2026-12-16"
source_sha256: 498cbd724b0ff8e5c82fb8340d756adfccd2163e2a131e0b1205d59064227a22
sources:
  - title: "Chitu 950DT image and experiments"
    url: "https://github.com/thu-pacman/chitu/blob/public-main/docs/zh/LOW_LATENCY_INFER_ON_950.md"
  - title: "Launch coverage and benchmark table"
    url: "https://mp.weixin.qq.com/s?__biz=MzA3MzI4MjgzMw==&mid=2651080768&idx=1&sn=14f7d9ba9ce2e2abde68f0630247962a"
  - title: "AgentX 1.0.7 release"
    url: "https://pypi.org/project/agentx-harness/1.0.7/"
  - title: "Chitu repository and timeline"
    url: "https://github.com/thu-pacman/chitu"
  - title: "CANN Bench 2 paper"
    url: "https://arxiv.org/html/2612.04382v1"
  - title: "Sugon scaleX40 announcement"
    url: "https://www.sugon.com/product/storage/news_detail/3087?cate_p_id="
layout: post
lang: en
version_of: /en/2026/12/16/chitu-950dt-deepseek-low-latency/
alternate: /2026/12/16/chitu-950dt-deepseek-low-latency/v1/
---

*Evidence cutoff: December 16, 2026, 22:10 Beijing time.*

## The short version

On one **8× Ascend 950DT** server, Qingcheng.ai reported two kinds of single-stream DeepSeek-V4.1-Flash results: **1,055–1,321 tokens/s** for four natural prompts, and about **843 output tokens/s per user** in AgentX trace replay with speculative acceptance fixed at **0.502**. The former illustrates generation speed on high-acceptance prompts; the latter stress-tests serving under a controlled acceptance assumption, **not whether an agent actually solves its tasks**. The public artifact is a standalone Apptainer binary image with launch documentation and some test details. It is not evidence that these kernels have shipped in Chitu mainline, and the exact tested model revision is not pinned publicly.

The engineering is the interesting part: **leave the FP4 weights packed and split smaller activations; let eight devices share each expert and rotate channel assignments to avoid padding work; fuse compute, collective handoffs and sampling.** This design specializes in low-batch latency. A concurrency curve at matched quality and latency targets is still needed for multi-tenant sizing.

## 1. Two different kinds of speed

| Experiment | Disclosed settings | Result | What it shows |
| --- | --- | ---: | --- |
| One prompt: recite four classical prose pieces | Unbatched, thinking off, temperature=1, top_p=1 | 4.25/5 accepted; 1,321 tokens/s | Best of four disclosed cases, not a traffic average |
| One prompt: reproduce four long poems | Same | 3.75/5; 1,191 tokens/s | One run on the real sampling path |
| One prompt: write ten Python algorithm templates | Same | 3.60/5; 1,156 tokens/s | A coding prompt, not verified executable code |
| One prompt: tabulate three classes of commands | Same | 3.20/5; 1,055 tokens/s | Lower acceptance still gave a fast stream here |
| AgentX Harness 1.0.7 | `semianalysis_cc_traces_weka_062126`, concurrency setting 1, fixed acceptance 0.502 | Mean output/user 843.01, effective decode/user 843.51, active decode/user 846.80 tokens/s; mean/P99 ITL 1.19/1.58 ms | Synthetic replay performance, not agent success, production QPS or end-to-end task time |

The four natural-prompt rows come from the [image README](https://github.com/thu-pacman/chitu/blob/public-main/docs/zh/LOW_LATENCY_INFER_ON_950.md). The [launch coverage](https://mp.weixin.qq.com/s?__biz=MzA3MzI4MjgzMw==&mid=2651080768&idx=1&sn=14f7d9ba9ce2e2abde68f0630247962a) disclosed the AgentX table and replay instructions. Mean and P99 time to the second token were 4.47 and 5.01 ms; that is not TTFT. The report says prefill was not optimized in this version. User throughput, token gaps, first-token wait and task time use different denominators. The concurrency knob counts sessions or request trees; that setting alone does not rule out overlapping child requests. See the [AgentX methodology](https://github.com/SemiAnalysisAI/agentx-harness/blob/master/docs/benchmark-modes/semianalysis-agentx-faq.md) and the [pinned release](https://pypi.org/project/agentx-harness/1.0.7/).

Fixed acceptance can be a reasonable performance control. Anonymized traces preserve workload shape, but synthetic text may not preserve acceptance in the original tasks. A fixed mean does not establish a matched **distribution** of accepted lengths, and outputs need not retain meaning. [InferenceX Golden AL](https://github.com/SemiAnalysisAI/InferenceX/blob/main/inferencex-e2e/infx/golden_al_distribution/README.md) distinguishes model and speculation settings; the [vLLM recipe](https://github.com/vllm-project/recipes/blob/main/models/deepseek-ai/DeepSeek-V4.1-Flash.yaml) lists five-token DSpark and 3.51 golden length. Assuming five candidates plus one target token per round, `1 + 5 × 0.502 = 3.51`. The [Golden YAML](https://github.com/SemiAnalysisAI/InferenceX/blob/main/inferencex-e2e/infx/golden_al_distribution/deepseek-v4.1-flash__dspark__native__probabilistic-block.yaml) distinguishes 3.51 for K=5 thinking-on/high and 4.07 for thinking-off. The numerical match does not establish the same distribution, verifier behavior or official leaderboard eligibility. The README states that the synthetic knob ignores EOS and produces incorrect content; leave it off for real tasks.

**A check readers can reproduce:** if the table's accepted length excludes the extra target token, `(accepted length + 1) / output rate` yields about **3.97, 3.99, 3.98 and 3.98 ms per round** across the four prompts. With the same assumptions, `3.51 / 843.01 ≈ 4.16 ms per round` for AgentX. High tokens/s is consistent with releasing multiple tokens after a round. This is not a profiler measurement, a sub-millisecond forward pass or a 0.76 ms wait for every stream chunk. The launch coverage claims 2.6× over DeepInfer and 5.3× over vLLM-Ascend. Without matched revisions, weights, sampler, cache and request-level artifacts, that is not a general engine ranking. [DeepInfer's public Ascend deployment](https://github.com/deepseek-ai/DeepInfer) is not the disclosed baseline configuration for this comparison.

## 2. What gets faster inside the round?

![Decode dataflow: activation decomposition, weight sharding, fused execution and verification]({{ '/assets/en/chitu-950dt-decode-flow.svg' | relative_url }})

### Keep FP4 weights packed; move conversion to activations

At low batch, an expert's large matrices feed very few tokens per fetch. In the reference path described by the release coverage, packed MXFP4 weights are expanded to FP8 for matrix compute. [DeepGEMM-Ascend](https://github.com/deepseek-ai/DeepGEMM-Ascend/blob/main/README.md) accepts an FP8×FP4 interface, which does not specify the internal Cube input format. Qingcheng keeps those weights packed and expresses MXFP8 activations as six scaled FP4 components. Cube multiplies each component by the same weights, then Vector combines the results in FP32. Absorbing the scales into the symbols gives `W·x = Σ_i W·x_i`. The report's 1.625 example illustrates exact representation of the activation by components; it does not establish bit-for-bit model, reduction or sampling equivalence. Six component products also do not imply six times the elapsed matrix time: the report describes tile reuse and prefetch, but does not provide an instruction, active-cycle or HBM-counter breakdown.

A win requires saved weight movement and conversion time to exceed the unhidden cost of more Cube math, Vector reduction and synchronization. A wider batch amortizes weight reads independently, so the benefit can shrink or move to a different bottleneck. Both designs can read packed weights from HBM; avoiding expansion does not imply halving HBM traffic. Record actual HBM bytes, Cube and Vector activity, and collective wait separately. Peak FP4 FLOPs and total checkpoint size do not establish MFU or MBU.

### Eight-way TP rotates work, not weights

Expert placement alone can concentrate work when one token selects only six routed experts. Sharding every expert's intermediate channels across eight devices lets all eight contribute. A 2,304-channel expert divides into 288 channels per device, but the disclosed Down projection alignment is 64. Padding each slice to 320 would execute 2,560 channels for 2,304 useful channels, **11.1% extra** relative to the useful work.

Pair the devices: each stores 256 private channels and a copy of 64 shared channels. For one expert one device computes 320 and the other 256, then they exchange assignments for the next expert. With six experts each device does three wide and three narrow slices. Per expert and pair that is 576 channels rather than 640 padded channels, 10% fewer than that padded baseline; the shared weights remain resident and only the assignment rotates. Replication costs memory and collective reduction remains. This arithmetic describes the affected expert slices, not all layers or model peak memory. Mixed batches still need balance measurements with real routes.

### Fusion targets boundaries where work waits

| Disclosed fusion | Dataflow | What to measure next |
| --- | --- | --- |
| MoE and TP communication | Expert projections, activations and local weighted merge feed an in-kernel eight-device sum | Layer elapsed time and collective tail; communication still occurs |
| Attention reuse layers | Reuse sparse indices and combine normalization, Q projection, sliding-window KV writes and sparse attention | Index/KV reads and long-context tails; not every layer skips selection |
| Attention output and communication | Finish both local output projections before the cross-device sum | Removed intermediate synchronization and bytes; final sum remains |
| Sharded-vocabulary sampling | Score and filter local shards, then exchange the data needed to sample | Sampling and stop-condition correctness; no full-logit gather does not mean zero traffic |

These are disclosed design choices, not an audit of the image's source. No per-component ablation apportions 843 or 1,321 across the four fusions. The value is co-designing small kernels, device handoffs and HBM round trips in a latency-sensitive loop.

## 3. Where it fits in Qingcheng's earlier work

| Public milestone | Problem it tackled | What it tells us about this release |
| --- | --- | --- |
| March–April 2025, Chitu v0.1.0–0.3.0 | On-the-fly FP8→BF16 and FP4→FP8/BF16 compatibility; heterogeneous CPU/GPU path addressed memory limits | Earlier work translated storage formats for compatibility; this kernel keeps weights compressed where FP4 compute exists |
| June–December 2025, v0.3.5–0.5.0 | Ascend 910B, more hardware and cluster deployment | Shows public engine progress, not mainline integration of this image |
| July 2026, v0.6.0 | Multi-node, multi-instance and P/D separation via `chitu.run` | Placement and KV handoff differ from shortening every single-node decode round |
| 2026, CANN Bench / KernelMan | Generate candidates, compile, check accuracy, time on hardware and feed results back | Helps search operator shapes and schedules; operator scores are not serving throughput |
| December 2026, 950DT image | Demonstrate low-concurrency decoding on a fixed eight-device host | Runnable binary; kernel merge, concurrent service and longevity still need validation |

The timeline follows the [Chitu repository](https://github.com/thu-pacman/chitu) and [company launch announcement](https://www.qc-ai.cn/news/te7upl2wkvqrey3703yl6c4x). Related Tsinghua PACMAN work includes [FastDecode](https://arxiv.org/abs/2403.11421), which moves memory-bound KV attention to distributed CPUs, and [FasterMoE](https://pacman.cs.tsinghua.edu.cn/~zjd/projects/fastermoe/), which explores MoE scheduling and compute/communication overlap. They are academic projects with related systems questions, not evidence for which code is in the image or how fast it runs.

Two contemporary projects illustrate other objectives. [Sugon's scaleX40 announcement](https://www.sugon.com/product/storage/news_detail/3087?cate_p_id=) reports Chitu with Kimi K3.1 Pro on about 85K input tokens, at matched TTFT criteria: **20.26M input tokens/min**, claimed roughly 19% ahead of an unnamed comparison. That is long-prompt input throughput, not single-user output speed. Chitu's roadmap also lists [heterogeneous clusters for cost](https://mp.weixin.qq.com/s/0EYaYTapomicdG_f0jQDJg): put P and D on different hardware, and get KV format, transfer and capacity ratios right. Public details are insufficient to recompute total cost. The [Chitu CLI](https://github.com/thu-pacman/chitu/blob/public-main/docs/en/CLI.md#argument-multi_instpd_disaggregationkv_transfer_backend) documents independent P/D parallelism and Mooncake/NCCL transport options, not the exact deployment configurations of those vendor tests. The three branches target fluid generation, long-input capacity and hardware mix, so their headline numbers cannot be multiplied. The [DeepInfer speculation FAQ](https://github.com/deepseek-ai/DeepInfer/blob/main/doc/inference_deployment_qa.md#speculative-decoding) illustrates load dependence in a different EP64/DP64 system: estimated fixed-to-dynamic verification throughput changes of −1.5%/+5.4%/+11.0% at 16/60/96 sequences per rank. It is not an eight-device head-to-head.

The clearest description of KernelMan is **a hardware feedback loop for searching kernels**: propose, compile, check multiple shapes, time on device and iterate. [CANN Bench 2](https://arxiv.org/html/2612.04382v1) uses tiered tests and hardware-anchored scores to uncover candidates tuned just for public examples, but does not prove end-to-end robustness, resource contention or portability. A dated leaderboard claim is not a current first-place claim and does not quantify contribution to the serving result. More useful follow-up evidence would include pinned kernel interfaces, test shapes and error tolerances, and ablations with fusion disabled and a human-written baseline.

## 4. Run two lines of tests before sizing production

1. **Replay first, then do real tasks.** The aarch64 SIF includes CANN 9.2.2. The README uses 8×96 GB, specified host drivers/libraries, and separately mounted weights. Pin image hash, weights revision, driver, harness and trace. Replay fixed acceptance 0.502 with raw request logs and the accepted-length distribution. Then turn it off and measure real accuracy, tool outcomes, long-sequence stopping and natural acceptance. The image name contains 20261211; that establishes neither 1017 nor 1214 as the tested checkpoint. The weight hash would answer it.
2. **Start at C1 and sweep to the capacity limit.** Vary request length, cache temperature, concurrency and arrival rate. Separate queuing, TTFT, stream-chunk and P99 token gaps, tool time, retries and end-to-end completion. On the same hardware and weights, compare MTP on/off, reference versus six-component compute, and fused versus unfused paths before comparing replica layouts. Record HBM capacity and read bytes, power and link use. Compare **verified tasks finished within TTFT/ITL SLO per node-hour**, not single-user output speed as sellable multi-tenant throughput.

The release is a good starting point for validating a **low-latency service tier**. Scaling the same mechanism to higher concurrency, lower acceptance or longer agent sessions depends on how many verification rounds are avoided, how much weight traffic was already amortized and what happens to cross-device tail latency. Measure complete requests before changing node and interconnect budgets.
